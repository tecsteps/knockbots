"""Adds FROST's own moving parts to his solved clips: handwheel, eyelid, ice ridge.

    KB_BODY=frost KB_ANIM_WORK=W python3 gears.py ANIM_COPY frost.glb CLIPS.glb OUT.glb

ANIM_COPY as for own.py. Angles are degrees about stage axes of the rest pose; a positive eyelid closes. The tags on the
hip have no track: the engine springs them."""
import json
import math
import os
import struct
import sys
import numpy as np

import own                                                                          # noqa: F401  his stance and clips; puts ANIM_COPY on the path
import clips
import pack
import solver as S

C = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0.]])                                 # glTF to stage axes
TILT = math.radians(16.0)
AXIS = dict(x_valve=(0, math.cos(TILT), math.sin(TILT)), x_shutter=(0, 1, 0), x_crest=(0, 1, 0))
sm = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))


def gate(t, a, b, c=None, d=None):
    """0 to 1 between a and b, back to 0 between c and d."""
    y = sm((t - a) / max(b - a, 1e-6))
    return y if c is None else y * sm((d - t) / max(d - c, 1e-6))


def jolt(t, f, amp, late=0.):
    """A slab of ice that is knocked at frame f, grinds and sits again."""
    u = t - f - late
    return np.where(u >= 0, amp * np.sin(u * .95 + .5) * np.exp(-np.maximum(u, 0) * .16), 0)


REST = 7.                                                                          # the eyelid on duty: a third down


def solve(n):
    c, s = clips.solved(n); m = len(s['Q']) - 1; t = np.arange(m + 1.); info = getattr(c, 'info', {}); ev = [e for e in getattr(c, 'events', []) if e[0] <= m]; hit = c.contacts[0]['frame'] if getattr(c, 'contacts', None) else None
    o = {}
    # the ridge: every hard stop goes through it, front slab first
    j = np.zeros((3, m + 1)); amp = (1.0, 1.4, 1.8)
    knocks = [(f, min(1, v) * (.35 if e.startswith('step') else 1)) for f, e, v in ev if e.startswith('step') and v >= .4 or e in ('stamp', 'slam', 'body', 'land', 'thud', 'freeze')]
    if hit: knocks.append((hit, .8))
    if n.startswith(('hit_', 'guard_break', 'land')): knocks.append((0, 1.2))
    if n.startswith('block') and 'hit' in n: knocks.append((0, .5))
    for f, v in knocks:
        for k in range(3):
            j[k] += jolt(t, f, amp[k] * v, k * .8)
    close = np.ones(m + 1)
    if n == 'idle':      # the blow on his own door, then the machine starts: the ridge clatters
        j[:] = 0
        for f, v in ((194, .9), (199, 1.3)):
            for k in range(3): j[k] += jolt(t, f, amp[k] * v, k * .8)
    elif c.loop: j[:] = 0
    elif c.has['end']: close = 1 - gate(t, m - 5, m)
    if c.has['start'] and not n.startswith(('hit_', 'guard_break', 'land', 'block')): close = close * gate(t, 0, 2)
    for k in range(3):
        o[f'x_crest_{k + 1:02d}'] = np.clip(j[k] * close, -2.4, 2.4)
    # the eyelid: he blinks rarely and slowly, narrows for a blow, opens when something is against the rules
    b = np.full(m + 1, REST)
    if hit: b = REST + 8 * gate(t, 0, hit * .6, hit + 6, max(hit + 12, m - 4))
    if n.startswith('block') and 'hit' not in n: b = np.full(m + 1, 12.)
    if n.startswith(('hit_', 'guard_break', 'trip', 'thrown', 'land_hard')): b = REST - 7 * gate(t, -2, 0, 12, max(m - 3, 16))      # he is astonished every time
    if n == 'ko': b = np.where(t < 5, REST - 7 * gate(t, -1, 0), 0) + 24 * gate(t, 50, 58)
    elif n.startswith('ko'): b = 24 * gate(t, 40, 54)
    if n == 'intro': b = REST + 5 * gate(t, 18, 26, 46, 52) + 17 * gate(t, 55, 57, 58, 62)
    if n == 'idle': b = REST + 5 * gate(t, 18, 24, 90, 95) + 17 * (gate(t, 118, 120, 121, 124) + gate(t, 8, 10, 11, 14) + gate(t, 216, 218, 219, 223)) - 7 * gate(t, 163, 166, 172, 178) + 7 * gate(t, 180, 186, 205, 212)
    if n == 'select': b = REST - 7 * gate(t, 22, 28, 46, 52) + 5 * gate(t, 54, 60, 92, 98) - 7 * gate(t, 98, 102, 136, 144) + 17 * gate(t, 160, 162, 163, 167)
    if n == 'taunt': b = REST - 7 * gate(t, 8, 13, 50, 54) + 6 * gate(t, 52, 55, 58, 64)
    if n == 'win_a': b = REST + 17 * gate(t, 59, 62, 64, 69) - 7 * gate(t, 72, 76, 112, 118)
    if n == 'win_b': b = REST + 5 * gate(t, 22, 30, 64, 70) - 7 * gate(t, 110, 116)
    if n == 'win_b_hold': b = np.zeros(m + 1)
    if n == 'win_a_hold': b = REST + 17 * gate(t, 96, 98, 100, 104)
    o['x_shutter_01'] = np.clip(b, 0, 24)
    # the handwheel: opened for Cold Snap, closed again afterwards; it creeps under heavy work
    w = np.zeros(m + 1)
    if n in ('sig_cold_snap', 'sig_cold_near'): w = 300 * gate(t, 0, 10, 26, 43)
    if n.startswith('throw_lift'): w = 40 * gate(t, 0, 8, m - 12, m - 2)
    if n == 'guard_break': w = -70 * gate(t, 0, 3, 14, max(20, m - 4))
    if n in ('hit_high', 'hit_mid', 'hit_heavy', 'hit_low'):      # a hard blow knocks the wheel round, it runs back by itself
        turn = dict(hit_high=60, hit_mid=80, hit_heavy=170, hit_low=35)[n]; w = turn * gate(t, 0, 5) * np.exp(-np.maximum(t - 6, 0) / 7) * close
    if n == 'idle': w = 130 * gate(t, 161, 166) - 130 * gate(t, 198, 203)      # the wheel falls shut as the compressor cuts out, and is thrown open as it starts: heard as 'lid' (audio/mix/moves.mjs)
    o['x_valve_L'] = w
    if c.loop:
        for v in o.values():
            v[-1] = v[0]
    return m, o


def main():
    MODEL, SRC, OUT = [os.path.abspath(a) for a in sys.argv[2:5]]
    J, blob = pack.read(SRC); K, _ = pack.read(MODEL); names = [x['name'] for x in K['nodes']]; par = {names[c]: x['name'] for x in K['nodes'] for c in x.get('children', [])}; node = {x['name']: x for x in K['nodes']}
    q2 = lambda q: S.q2m(np.array(q, float)[None][:, [3, 0, 1, 2]])[0]

    def world(n):
        o = q2(node[n].get('rotation', [0, 0, 0, 1])); return world(par[n]) @ o if n in par else o
    mine = [b for b in names if b.startswith('x_')]; base = {x['name']: i for i, x in enumerate(J['nodes'])}; bins = [blob]; size = [len(blob)]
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
