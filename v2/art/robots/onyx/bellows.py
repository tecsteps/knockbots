"""Adds ONYX's bellows lids to its solved clips.

    KB_BODY=onyx KB_ANIM_WORK=W python3 bellows.py ANIM_COPY onyx.glb CLIPS.glb OUT.glb

ANIM_COPY as for own.py. Degrees about a stage axis of the rest pose; positive opens the lid. The shoulder lames (hinges)
and the torn chain (spring) have no tracks: the engine moves them."""
import json
import math
import os
import struct
import sys
import numpy as np

import own                                                                          # noqa: F401  its stance and clips; puts ANIM_COPY on the path
import clips
import pack
import solver as S

C = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0.]])                                 # glTF to stage axes
AXIS = dict(x_vent=(0, 1, 0))
sm = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))


def gate(t, a, b, c=None, d=None):
    """0 to 1 between a and b, back to 0 between c and d."""
    y = sm((t - a) / max(b - a, 1e-6))
    return y if c is None else y * sm((d - t) / max(d - c, 1e-6))


def bump(t, f, amp, hz=5.0, decay=.13):
    """A lid that jumps at frame f, falls shut and bounces."""
    u = t - f
    return np.where(u > 0, amp * np.abs(np.sin(math.pi * hz * u / 60 * 1.6)) * np.exp(-np.maximum(u, 0) * decay), 0)


def solve(n):
    """The bellows on its shoulder blades. They pump at rest, one breath per rock; before a blow they suck shut, and after it
    they stand wide open. Hurt, they flap once. Knocked out, they draw two more breaths, each shorter."""
    c, s = clips.solved(n); m = len(s['Q']) - 1; t = np.arange(m + 1.)
    hit = c.contacts[0]['frame'] if getattr(c, 'contacts', None) else None
    per = m / max(1, round(m / 48)) if c.loop else 48
    if n.startswith('walk'): per = m
    b = 7 + 6 * np.sin(2 * np.pi * t / per - .8)
    if n in ('win_a_hold', 'win_b_hold'): b = 11 + 10 * np.sin(2 * np.pi * t / 40 - .8)
    if hit:
        b = b * (1 - gate(t, 0, hit * .5, hit + 1, hit + 3)) + 24 * gate(t, hit, hit + 5, hit + 9, max(hit + 22, m - 2))
    if n.startswith(('hit_', 'guard_break', 'land', 'block_hit', 'block_low_hit')): b = b + bump(t, -.5, 18 if 'block' not in n else 8)
    if n == 'intro': b = 5 + 4 * np.sin(2 * np.pi * t / 24) + 18 * gate(t, 38, 46, 50, 64)
    if n in ('win_a', 'win_b'): b = 11 + 9 * np.sin(2 * np.pi * t / 30 - .8) * (1 - gate(t, 118, 126) * .3)
    if n.startswith('ko'):
        b = 22 * gate(t, 0, 5, 8, 16) + 16 * gate(t, 20, 27, 28, 36) + 14 * gate(t, 39, 42, 43, 50) + 5 * gate(t, 51, 54, 55, m)
    if not c.loop and c.has['start']: b = b * sm(t / 6) + (7 + 6 * math.sin(-.8)) * (1 - sm(t / 6))
    if not c.loop and c.has['end']: b = b * sm((m - t) / 8) + (7 + 6 * math.sin(-.8)) * (1 - sm((m - t) / 8))
    b = np.clip(b, 0, 26); o = dict(x_vent_L=b, x_vent_R=np.clip(np.interp(t - 1.5, t, b) * .85, 0, 26))
    if c.loop:
        o['x_vent_R'] = b * .85
        for v in o.values():
            v[-1] = v[0]
    return m, o


def main():
    MODEL, SRC, OUT = [os.path.abspath(a) for a in sys.argv[2:5]]
    J, blob = pack.read(SRC); K, _ = pack.read(MODEL); names = [x['name'] for x in K['nodes']]; par = {names[c]: x['name'] for x in K['nodes'] for c in x.get('children', [])}; node = {x['name']: x for x in K['nodes']}
    q2 = lambda q: S.q2m(np.array(q, float)[None][:, [3, 0, 1, 2]])[0]

    def world(n):
        o = q2(node[n].get('rotation', [0, 0, 0, 1])); return world(par[n]) @ o if n in par else o
    mine = [b for b in names if b.startswith('x_vent')]; base = {x['name']: i for i, x in enumerate(J['nodes'])}; bins = [blob]; size = [len(blob)]
    for b in sorted(mine, key=lambda b: par[b].startswith('x_')):
        i = len(J['nodes']); J['nodes'].append({k: v for k, v in node[b].items() if k in ('name', 'rotation', 'translation')}); base[b] = i; J['nodes'][base[par[b]]].setdefault('children', []).append(i)

    def put(x):
        x = np.ascontiguousarray(x, '<f4'); J['bufferViews'].append(dict(buffer=0, byteOffset=size[0], byteLength=x.nbytes)); bins.append(x.tobytes()); size[0] += x.nbytes
        J['accessors'].append(dict(bufferView=len(J['bufferViews']) - 1, componentType=5126, count=len(x), type='VEC4')); return len(J['accessors']) - 1
    for an in J['animations']:
        n = an['name']
        if n.endswith('_add'):
            continue
        m, o = solve(n); t = next(s['input'] for s in an['samplers'] if J['accessors'][s['input']]['count'] == m + 1)
        for b, a in o.items():
            g = np.array(AXIS[b.rsplit('_', 1)[0]], float); ax = (C @ world(b)).T @ g; a = np.radians(np.asarray(a, float))
            q = pack.mul(np.array(node[b].get('rotation', [0, 0, 0, 1]))[None], np.concatenate([ax * np.sin(a / 2)[:, None], np.cos(a / 2)[:, None]], -1))
            for f in range(1, len(q)):
                q[f] *= -1 if q[f] @ q[f - 1] < 0 else 1
            an['samplers'].append(dict(input=t, output=put(q), interpolation='LINEAR')); an['channels'].append(dict(sampler=len(an['samplers']) - 1, target=dict(node=base[b], path='rotation')))
    data = b''.join(bins); J.pop('skins', None); J['buffers'] = [dict(byteLength=len(data))]
    js = json.dumps(J, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    with open(OUT, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(data)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(data), b'BIN\0') + data)
    print(OUT, len(J['animations']), 'clips', len(data) + len(js), 'bytes')


if __name__ == '__main__':
    main()
