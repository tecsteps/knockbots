"""Adds TITAN's own moving parts to his solved clips: rain flaps, engine hatches, visor flaps, heel spades, beacon.

    KB_BODY=titan KB_ANIM_WORK=W python3 gears.py ANIM_COPY titan.glb CLIPS.glb OUT.glb

ANIM_COPY as for own.py. Angles are degrees about stage axes of the rest pose; positive lifts flaps and hatches,
lowers the visor and folds the spades down. Exhaust stacks and hook have no tracks: the engine springs them."""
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
AXIS = dict(x_flap=(0, 1, 0), x_hatch=(0, 1, 0), x_visor=(0, 1, 0), x_brace=(0, -1, 0), x_beacon=(0, 0, 1))
turn = lambda d: (math.sin(math.radians(d)), math.cos(math.radians(d)), 0)
AXIS.update(x_visor_R=turn(27), x_visor_L=turn(-10))                                # the lamps squint outwards (refine.py), their lids with them
LYING = ('ko', 'tripped', 'thrown', 'hit_launch', 'no_legs')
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
    c, s = clips.solved(n); m = len(s['Q']) - 1; t = np.arange(m + 1.); k = lambda f: np.sin(2 * np.pi * f / 9) + .45 * np.sin(4 * np.pi * f / 9 + 1.1)
    whole = c.loop and m % 9 == 0; lie = n.startswith(LYING); info = getattr(c, 'info', {}); ev = [e for e in getattr(c, 'events', []) if e[0] <= m]; hit = c.contacts[0]['frame'] if getattr(c, 'contacts', None) else None
    q = k(t) if whole or not c.loop else np.sin(2 * np.pi * t * round(m / 9) / m)
    # engine speed: idles, revs into a blow, falls back to a guilty idle
    rev = np.zeros(m + 1)
    if hit: rev = gate(t, 0, hit * .8, hit + 2, hit + 10)
    if n == 'intro': rev = gate(t, 30, 38, 40, 52)
    if n == 'win_a': rev = gate(t, 16, 30, 34, 48)
    if n == 'sig_aftershock': rev = gate(t, 3, 12, 22, 34)
    if n.startswith('throw_lift'): rev = gate(t, 0, 5, 14, 24)
    base = 0 if n in ('ko', 'ko_floor', 'ko_floor_over', 'ko_trip', 'ko_air') else 1
    run = np.full(m + 1, float(base)) if base else np.maximum(gate(t, -1, 0, 4, 30), .8 * gate(t, 38, 40, 41, 46))      # the engine dies, tries once more, dies
    C = own.COUGH
    if n == 'idle': run = run - gate(t, C, C + 3, C + 13, C + 14); rev = 1.3 * gate(t, C + 13, C + 15, C + 18, C + 44)      # two beats missed, flaps shut; then it blows them open
    o = {}
    for z, d in (('L', 0), ('R', 2.6)):
        p = np.abs(np.roll(q, int(round(d))) if whole else k(t + d)) if not c.loop or whole else np.abs(q)
        o['x_flap_' + z] = run * (7 + 5 * p + rev * (34 + 9 * p))
    lid = np.zeros(m + 1)
    if not lie:
        for f, e, v in ev:
            if e.startswith('step_') and v >= .3 or e in ('stamp', 'slam', 'land', 'gloves'):
                lid = np.maximum(lid, bump(t, f, 26 * min(1, v) if e != 'slam' else 52))
        if hit and n != 'sig_aftershock': lid = np.maximum(lid, bump(t, hit, 15))
        if n.startswith(('hit_', 'guard_break', 'block_hit', 'block_low_hit', 'land')): lid = np.maximum(lid, bump(t, -.5, 30 if 'block' not in n else 14))
        if n == 'sig_aftershock': lid = np.maximum(lid, 30 * gate(t, 26, 32, 40, 50) + 4 * np.abs(q) * gate(t, 26, 32, 40, 50))
    if n == 'idle': lid = bump(t, C + 14, 34) * (1 - gate(t, C + 50, C + 62))
    if c.loop: lid = lid + (0 if not n.startswith('walk') else 0)
    close = np.ones(m + 1)
    if info.get('air') is None and not c.loop and c.has['end']: close = 1 - gate(t, m - 5, m)
    o['x_hatch_L'], o['x_hatch_R'] = lid * close, np.interp(t - 1.5, t, lid) * .72 * close
    # eyebrows: down for a blow, shut when it hurts, up when he is sorry
    b = np.zeros(m + 1); tilt = np.zeros(m + 1)
    if hit: b = 13 * gate(t, 0, hit * .6, hit + 6, max(hit + 12, m - 4))
    if n.startswith(('block', 'throw')): b = np.full(m + 1, 9.) if n.startswith('block') else 11 * gate(t, 0, 4, m - 14, m - 4)
    if n.startswith(('hit_', 'guard_break', 'trip', 'thrown', 'land_hard')): b = 26 * gate(t, -2, 0, 7, min(m - 3, 20))
    if n == 'hit_high': b = 28 * gate(t, -2, 0, 5, 9) - 12 * gate(t, 10, 14, 19, 26)               # shut, then both brows up: who was that
    if n == 'hit_low': b = b * (t < 9) - 8 * gate(t, 9, 13, 18, 25)
    if n.startswith('ko'): b = 27 * gate(t, -2, 0, 9, 20) + 22 * gate(t, 34, 52); tilt = 6 * gate(t, 34, 52)
    if n in ('win_a',): b = -17 * gate(t, 42, 54); tilt = -5 * gate(t, 42, 54)
    if n == 'win_a_hold': b = np.full(m + 1, -17.); tilt = np.full(m + 1, -5.)
    if n == 'win_b': b = -12 * gate(t, 54, 64) + 8 * gate(t, 100, 110, 126, 138)
    if n == 'win_b_hold': b = np.full(m + 1, -12.)
    if n == 'intro': b = 8 * gate(t, -1, 0, 30, 36) - 18 * gate(t, 36, 41, 50, 58)
    if n == 'select': b = -16 * gate(t, 50, 66, 140, 156) + 20 * (gate(t, 86, 88, 89, 92) + gate(t, 95, 97, 98, 101) + gate(t, 20, 22, 23, 26))
    if n == 'taunt': b = -9 * gate(t, 8, 14, 60, 70)
    if n == 'idle': b = -8 * gate(t, 24, 30, 48, 56) + 18 * (gate(t, 68, 70, 71, 74) + gate(t, 78, 80, 81, 84) + gate(t, 150, 152, 153, 157) + gate(t, 262, 264, 265, 268))
    if n == 'idle': b = b + 11 * gate(t, C + 2, C + 9, C + 13, C + 15) - 15 * gate(t, C + 15, C + 18, C + 42, C + 54) - 7 * gate(t, 168, 176, 196, 206)
    if n.startswith('one_leg') or n.startswith('no_legs'): b = np.full(m + 1, 5.)
    o['x_visor_L'], o['x_visor_R'] = np.clip(b + tilt, -20, 30), np.clip(b * .85 - tilt, -20, 30)
    # spades
    sp = {'L': np.zeros(m + 1), 'R': np.zeros(m + 1)}
    if n == 'hit_heavy': sp['R'] = 118 * gate(t, 6, 11, 18, 20)
    if n == 'sig_aftershock': sp['L'] = 128 * gate(t, 11, 17, 37, 39)
    if n == 'throw_lift': sp['L'] = sp['R'] = 0 * t
    o['x_brace_L'], o['x_brace_R'] = sp['L'], sp['R']
    turns = {'taunt': 3, 'intro': 2, 'sig_aftershock': 2}.get(n, 0)
    o['x_beacon_01'] = 360. * turns * (sm(t / m) if turns else 0 * t)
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
            g = np.array(AXIS.get(b) or AXIS[b.rsplit('_', 1)[0]], float); ax = (C @ world(b)).T @ g; a = np.radians(np.asarray(a, float))
            q = pack.mul(np.array(node[b].get('rotation', [0, 0, 0, 1]))[None], np.concatenate([ax * np.sin(a / 2)[:, None], np.cos(a / 2)[:, None]], -1))
            for f in range(1, len(q)):
                q[f] *= -1 if q[f] @ q[f - 1] < 0 else 1
            an['samplers'].append(dict(input=t, output=put(q), interpolation='LINEAR')); an['channels'].append(dict(sampler=len(an['samplers']) - 1, target=dict(node=base[b], path='rotation')))
    grow = K['asset'].get('extras', {}).get('refined', 1)                          # the clips are made with the body before refine.py: hips and joints up to the size of the model
    for x in J['nodes']:
        if x['name'] in node and not x['name'].startswith('x_') and 'translation' in x: x['translation'] = [grow * v for v in x['translation']]
    flat = b''.join(bins); hips = {an['samplers'][c['sampler']]['output'] for an in J['animations'] for c in an['channels'] if c['target']['path'] == 'translation'}
    for i in sorted(hips): a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; put(np.frombuffer(flat, '<f4', a['count'] * 3, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, 3) * grow); n = J['accessors'].pop(); J['accessors'][i] = {**a, 'bufferView': n['bufferView'], 'byteOffset': 0}; a = None
    data = b''.join(bins); J.pop('skins', None); J['buffers'] = [dict(byteLength=len(data))]
    js = json.dumps(J, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    with open(OUT, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(data)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(data), b'BIN\0') + data)
    print(OUT, len(J['animations']), 'clips', len(data) + len(js), 'bytes')


if __name__ == '__main__':
    main()
