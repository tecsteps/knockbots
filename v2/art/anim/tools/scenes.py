"""Short fights for the review, played by the shipped fight.cpp and the engine's own
animation runtime (tools/scene.cc).   python3 tools/scenes.py ENGDIR   writes ENGDIR/scenes.bin
Keys per tick: held until the next line. P1 faces right."""
import json
import os
import subprocess
import sys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import numpy as np

L, R, UP, DN, P, K, G, BL, SP = 1, 2, 4, 8, 16, 32, 64, 128, 256
IDS = ['volt', 'ronin', 'halo', 'titan', 'viper', 'echo', 'frost', 'anubis', 'brass', 'onyx']


def tap(*ts):
    """[(tick, key, hold)] to key lines."""
    e = {}
    for t, k, n in ts:
        e.setdefault(t, 0); e.setdefault(t + n, 0)
    return {t: sum(k for a, k, n in ts if a <= t < a + n) for t in sorted(e)}


def scene(p1, p2=(), dist=1.45, ticks=90, hp=(150, 150), **kw):
    return dict(p1=tap(*p1), p2=tap(*p2), dist=dist, ticks=ticks, hp=hp, **kw)


SCENES = dict(
    string=scene([(2, P, 2), (14, P, 2), (30, P, 2)], dist=1.35, ticks=80),
    jab_to_boot=scene([(2, P, 2), (14, K, 2)], dist=1.35, ticks=70),
    walk_into_jab=scene([(2, R, 28), (30, P, 2)], dist=3.0, ticks=70),
    guard_then_hit=scene([(4, P, 2), (40, K, 2)], [(0, BL, 24)], dist=1.40, ticks=90, both=True),
    jump_forward=scene([(4, UP | R, 3)], dist=2.9, ticks=70),
    jump_dive=scene([(4, UP | R, 3), (22, K, 2)], dist=2.7, ticks=80),
    sweep_trip=scene([(4, DN | K, 3)], dist=1.5, ticks=90, both=True),
    launch=scene([(4, DN | R | P, 3)], dist=1.3, ticks=90, both=True),
    press_throw=scene([(4, G, 2)], dist=1.2, ticks=100, both=True),
    roundhouse=scene([(4, L | K, 2)], dist=1.8, ticks=76, both=True),
    headbutt=scene([(4, L | P, 2)], dist=1.25, ticks=60, both=True),
    shoulder_throw=scene([(4, G, 2)], dist=1.2, ticks=100, both=True, bodies=('ronin', 'volt')),
    vault_throw=scene([(4, G, 2)], dist=1.2, ticks=100, both=True, bodies=('echo', 'volt')),
    breaker=scene([(4, SP, 2)], dist=1.5, ticks=80, both=True),
    knock_out_air=scene([(4, DN | R | P, 3)], dist=1.3, ticks=230, hp=(150, 5), both=True),
    knock_out_trip=scene([(4, DN | K, 3)], dist=1.5, ticks=230, hp=(150, 5), both=True),
    knock_out=scene([(4, K, 2)], dist=1.6, ticks=230, hp=(150, 5), both=True),
)
_t = lambda: ('titan', 'viper'); _v = lambda: ('viper', 'titan')
for n, k, d in (('jab', [(4, P, 2)], 1.45), ('boot', [(4, K, 2)], 1.75), ('roundhouse', [(4, L | K, 2)], 1.8), ('sweep', [(4, DN | K, 3)], 1.6), ('uppercut', [(4, DN | R | P, 3)], 1.3), ('headbutt', [(4, L | P, 2)], 1.25)):
    SCENES[n + '_titan'] = scene(k, dist=d, ticks=60, bodies=_t(), both=True); SCENES[n + '_viper'] = scene(k, dist=d, ticks=60, bodies=_v(), both=True)
SCENES['throw_titan'] = scene([(4, G, 2)], dist=1.2, ticks=90, bodies=_t(), both=True)

WIDE, HALF = (4, 480, 330), (6, 320, 330)
_b = lambda rows: [(f'{a}_{b}', '', [t - max(2, c // 3), t, t + 9 + c // 3]) for a, t, c in rows for b in ('titan', 'viper')]
# sheet: (title, (columns, cell width, cell height), [(scene, note, ticks)])
SHEETS = {
    '41_strings': ('As the game plays it: t counts engine ticks, hit stop included', WIDE, [
        ('string', 'jab, hook, overhand: each cancels the last one eight frames in', [4, 7, 13, 17, 19, 24, 31, 35]),
        ('jab_to_boot', 'the jab is cancelled into the rear boot', [5, 7, 12, 15, 18, 22, 26, 38])]),
    '42_walk_guard': ('As the game plays it: walk into jab, guard into hit', WIDE, [
        ('walk_into_jab', 'the stride is cut off by the punch', [10, 18, 26, 30, 32, 33, 35, 46]),
        ('guard_then_hit', 'a jab is blocked, the guard drops, the boot lands', [4, 9, 16, 30, 41, 47, 54, 66])]),
    '43_hit_tick': ('The tick of the hit and the three after it, hit stop included: the victim takes the blow on the tick it lands', WIDE, [
        ('roundhouse', '', 'hit'), ('headbutt', '', 'hit'), ('launch', '', 'hit'), ('sweep_trip', '', 'hit')]),
    '44_jumps': ('As the game plays it: jump, and dive kick with its landing', WIDE, [
        ('jump_forward', 'dip, take-off, tuck, reach, landing', [5, 8, 14, 22, 30, 37, 41, 46]),
        ('jump_dive', 'the dive comes out of the jump, lands hard, returns to the stance', [5, 12, 22, 25, 27, 40, 43, 48])]),
    '45_trip_launch': ('As the game plays it: sweep and uppercut, with the get-up and the fall', WIDE, [
        ('sweep_trip', '', [14, 17, 28, 34, 40, 48, 54, 62]),
        ('launch', '', [9, 13, 24, 28, 33, 38, 42, 50])]),
    '46_throws': ('As the game plays it: the three throws, both bodies', HALF, [
        ('press_throw', '', [9, 11, 17, 22, 28, 40]), ('shoulder_throw', 'ronin throws volt', [9, 11, 17, 22, 28, 40]), ('vault_throw', 'echo throws volt', [9, 11, 17, 22, 28, 40])]),
    '47_knock_out': ('As the game plays it: the last blow', HALF, [('knock_out', '', [16, 30, 45, 60, 90, 200]), ('knock_out_air', '', [13, 30, 45, 60, 90, 200]), ('knock_out_trip', '', [17, 30, 45, 60, 90, 200])]),
    '48_other_bodies_1': ('The heaviest and the slimmest robot, each with its own clips: wind-up, contact, recovery', HALF, _b((('jab', 9, 5), ('boot', 16, 12), ('roundhouse', 21, 17)))),
    '49_other_bodies_2': ('The heaviest and the slimmest robot, each with its own clips: wind-up, contact, recovery', HALF, _b((('sweep', 17, 13), ('uppercut', 13, 9), ('headbutt', 16, 12)))),
}


def bones(body, path):
    import solver as S
    r = S.Rig(os.path.join(S.HERE, 'rigs', body + '.json')); C = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0.]])
    d = np.load(S.WORK + f'/mesh_{body}.npz'); c = r.i['spine_03']; k = d['B'].reshape(-1, 2)[:, 0] == c; x = d['P'].reshape(-1, 3)[k, 0] - r.h[c][0]
    with open(path, 'w') as f:
        f.write(f'{-np.percentile(x, 1):.4f} {np.percentile(x, 99):.4f}\n')
        for i, n in enumerate(r.names):
            p = r.parent[i]; G, h = (C @ r.R[i], C @ r.h[i]) if p < 0 else (r.R[p].T @ r.R[i], r.R[p].T @ (r.h[i] - r.h[p])); q = S.m2q(G)
            f.write(f'{n} {p} ' + ' '.join(f'{v:.7f}' for v in (*h, q[1], q[2], q[3], q[0])) + '\n')
    return path


def play(eng):
    o = []; sk = {}
    for n, s in SCENES.items():
        b = s.get('bodies', ('volt', 'volt')); f = []
        for x in b:
            if x != 'volt' and x not in sk:
                sk[x] = bones(x, os.path.join(eng, f'bones_{x}.txt'))
            f.append(sk.get(x, '-'))
        o.append(f"scene {n} {IDS.index(b[0])} {IDS.index(b[1])} {s['dist']} {s['hp'][0]} {s['hp'][1]} {s['ticks']} {f[0]} {f[1]}")
        ts = sorted({*s['p1'], *s['p2']}); at = lambda d, t: d[max((q for q in d if q <= t), default=None)] if any(q <= t for q in d) else 0
        o += [f"{t} {at(s['p1'], t)} {at(s['p2'], t)}" for t in ts] + ['end']
    subprocess.run([os.path.join(eng, 'scene'), os.path.join(eng, 'shared.kba'), os.path.join(eng, 'scenes.bin')], input='\n'.join(o) + '\n', text=True, check=True)


if __name__ == '__main__':
    play(sys.argv[1])
    import lib as LB
    A = {0: 'Idle', 1: 'Walk', 2: 'Air', 3: 'Duck', 4: 'Block', 5: 'Jab', 6: 'Boot', 7: 'Throw', 8: 'Low', 9: 'Sweep', 10: 'Dive', 11: 'Hit', 12: 'Thrown', 13: 'KO', 14: 'Win', 15: 'Upper', 16: 'Sig', 26: 'AirJab', 27: 'Round', 28: 'Head', 29: 'Backf', 30: 'Trip'}
    for n, T in LB.scenes(os.path.join(sys.argv[1], 'scenes.bin')).items():
        s = ''; last = None
        for t, (fr, ev, sd) in enumerate(T):
            k = (sd[0]['act'], sd[1]['act'])
            if k != last or any(q['contact'] for q in sd) and not hit:
                s += f" t{t}:{A[k[0]]}{sd[0]['frame']:.0f}/{A[k[1]]}{sd[1]['frame']:.0f}" + ('*%.0fmm' % (max(q['gap'] for q in sd) * 1000) if any(q['contact'] for q in sd) else '')
            last = k; hit = any(q['contact'] for q in sd)
        print(n, s)
