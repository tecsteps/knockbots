"""BRASS only: a boiler with a round belly, short legs and a steam cylinder on the right forearm. Hooked into
clips.solved (keys) and export_clips (the bones of his gauges, flywheel, lids and chimneys). No other robot reads this."""
import math
import numpy as np
import solver as S

NAME = 'brass'


def _near(keys, f):
    return min(keys, key=lambda q: abs(q[0] - f))


def keys(c):
    """After the common keys, before the solver."""
    if S.BODY != NAME or not hasattr(c, 'ch') or c.info.get('additive'):
        return c
    n = c.name
    # the belly leads: no brawler's hunch over a round boiler. What the common clips lean forward is taken back in part
    if not c.info.get('air') and not c.info.get('body') and n[:5] not in ('throw', 'tripp', 'ko', 'ko_tr') and n[:7] not in ('no_legs', 'one_leg') and not n.startswith(('ko', 'hit_launch', 'sweep')):
        STC, STP = S.STANCE['chest'][1], S.STANCE['pel'][1]
        for ch, ref, k in (('chest', STC, .34), ('pel', STP, .25)):
            c.ch[ch] = [(f, (v[0], v[1] - k * max(0, min(v[1], 60) - max(ref, 0)), *v[2:]), m) for f, v, m in c.ch[ch]]
    # 260 kg of boiler arrive after the bones: belly and shoulders run on and swing back, slower than on a wiry frame
    for a in c.contacts[:1]:
        f = a['frame']; y = [q for q in c.ch['chest'] if q[0] <= f + .01]; back = [q for q in y if q[0] <= f - 3]
        turn = np.clip((y[-1][1][0] - back[-1][1][0]) / 60, -1, 1) if back else 0
        c.ring(f + 2, 'chest', (3.6 * turn, 2.4, 1.6 * turn), 4.6, .13).ring(f + 1, 'pel', (1.6 * turn, 1.2, 1.0 * turn), 4.2, .15)
    for f, e, v in [q for q in c.events if q[1].startswith('step_') and q[2] >= .5][:4]:
        if not c.loop:
            c.ring(f + .6, 'chest', (0, 2.0 * v, 0), 5.0, .17)
    # two buckets of 30 cm hide a small head: until the blow lands no fist passes in front of his face
    if c.contacts and not c.info.get('air') and not n.startswith(('throw', 'low_', 'sweep')):
        t0 = c.contacts[0]['frame']; e_ = c.contacts[0]['effector']
        for q in 'LR':
            stop = t0 - 1.5 if e_ == 'fist' + q else c.n
            c.ch['h' + q] = [(f, ((v[0], max(v[1], .24), min(v[2], -.13), *v[3:]) if 0 < f < stop and len(v) > 3 and v[0] > .16 and abs(v[1]) < .34 and v[2] > -.13 else v), m) for f, v, m in c.ch['h' + q]]
    if n.startswith(('low_', 'block_low')):                         # his boots are long: a heel that high drives the toe into the floor
        c.foot['R'] = [(f, (*v[:4], min(v[4], 34), *v[5:]), m) for f, v, m in c.foot['R']]
    if n == 'sig_boiler_punch':                                     # the left arm is a gunsight: straight at him, one finger out
        for ch in ('hL', 'eL', 'gL', 'tL', 'uL'):
            c.ch[ch] = [q for q in c.ch[ch] if not 2 < q[0] < 17]
        c.k(3, hL=(.42, .22, -.16), eL=(-.1, .9, -.7), gL=.9, tL=20); c.k(6.5, hL=(.86, .02, -.10), eL=(-.05, .8, -.8), gL=1, tL=60, uL=(16, 6)); c.k(8, hL=(.84, .02, -.13), gL=1, tL=60, uL=(15, 5))
        c.k(10, hL=(.87, .0, -.09), gL=1, tL=60); c.k(14, hL=(.86, .0, -.10), gL=1, tL=60, uL=(16, 6)); c.point = {'L': [(3.4, 0), (5.4, 1), (14.2, 1), (16, 0)]}
        c.ch['head'] = [(f, (v[0] + 2, v[1], v[2]) if 5 <= f <= 14 else v, m) for f, v, m in c.ch['head']]
    if n in ('select', 'win_b'):
        (_knock if n == 'select' else _drum)(c)
    return c


def _clear(c, a, b, chs):
    for ch in chs:
        c.ch[ch] = [q for q in c.ch[ch] if not a < q[0] < b]


def _knock(c):
    """He does not trust the needle: bends his neck, raps the glass three times, listens, is content."""
    _clear(c, 54, 122, ('hL', 'eL', 'gL', 'tL', 'uL')); _clear(c, 50, 126, ('head',)); full = lambda x, y, z: (x, y, z, 1)
    c.k(54, hL=(.174, .42, -.44, 1), eL=(-.7, .9, -.5), gL=.72); c.k(66, hL=full(.56, .30, -.10), eL=(-.05, 1, -.55), gL=1, tL=10, uL=(6, 2))
    for f in (72, 78, 86):
        c.k(f - 2.4, hL=full(.58, .29, -.05)); c.k(f, hL=full(.50, .255, -.055), m='hit'); c.k(f + 1.6, hL=full(.535, .27, -.05)); c.event(f, 'gauge_knock', .5)
        c.ring(f, 'chest', (0, .8, 0), 9, .3)
    c.k(104, hL=full(.52, .33, -.10), gL=1); c.k(122, hL=(.174, .42, -.44, 1), eL=(-.7, .9, -.5), gL=.72, tL=18, uL=(3, 1))
    _clear(c, 72, 144, ('hR', 'gR')); r = [q for q in c.ch['hR'] if q[0] == 72][0][1]                # the big fist waits below, the dials stay in sight
    c.k(108, hR=r, gR=.75); c.ch['tR'] = [(q[0], (min(q[1][0], 24),), q[2]) for q in c.ch['tR']]
    for f, *v in ((50, 24, 6, 3), (62, 2, 34, 6), (84, 0, 36, 6), (92, 6, 30, 16), (108, 8, 26, 18), (118, -20, 8, -2), (126, -28, 14, -3)):
        c.k(f, head=tuple(v))


def _drum(c):
    """Win: drums a march on his own belly, throws the head back and blows the whistle."""
    n = c.n
    for ch in c.ch:
        c.ch[ch] = [q for q in c.ch[ch] if q[0] == 0]
    c.w = {'L': [], 'R': []}; c.add, c.events = [], []
    for s in 'LR':
        c.foot[s] = [q for q in c.foot[s] if q[0] == 0]
    base = dict(hip=(.0, -.02, -.075), pel=(-56, -5, 0), chest=(-58, -12, 0), head=(-48, 4, 0), eL=(-.25, 1, -.35), eR=(-.25, 1, -.35), gL=.25, gR=.35, tL=24, tR=24, uL=(4, 2), uR=(4, 2))
    c.step('R', 6, 15, x=-.24, y=-.17, yaw=-86, ref=0, lift=.05, heel=0, land='heel', peel=22); c.step('L', 16, 24, x=.27, y=.02, yaw=-34, ref=0, lift=.05, heel=0, land='heel', peel=22)
    up, dn = (.60, .34, -.10, 1), (.50, .24, -.21, 1); c.k(26, **base, hL=up, hR=up)
    beats = [(34, 'L'), (42, 'R'), (50, 'L'), (54, 'R'), (58, 'L'), (66, 'R'), (74, 'L'), (78, 'R'), (82, 'L'), (90, 'R')]
    for i, (f, s) in enumerate(beats):
        o = 1 if s == 'L' else -1; h = 'h' + s
        c.k(f - 4, **{h: up}); c.k(f, 'hit', **{h: dn}); c.k(f + 2, **{h: (.545, .27, -.16, 1)}); c.event(f, 'belly', .5 + .05 * i); c.ring(f, 'chest', (1.6 * o, -1.2, 1.4 * o), 7, .22)
        c.k(f, hip=(.0, -.02 + .018 * o, -.095), pel=(-56, -5, 3 * o), chest=(-58, -12, -3 * o), head=(-46 + 4 * o, 3, 5 * o)); c.k(f + (3 if i in (2, 3, 6, 7) else 5), hip=(.0, -.02, -.070))
    c.k(100, hip=(-.01, -.02, -.170), pel=(-58, 6, 0), chest=(-60, 10, 0), head=(-52, 18, 0), hL=(.40, .44, -.32, 1), hR=(.40, .44, -.32, 1), gL=.8, gR=.8)
    P = dict(hip=(.03, -.02, -.040), pel=(-58, -6, 0), chest=(-60, -16, 0), head=(-52, -20, 0), hL=(.20, .66, .02, 1), hR=(.20, .66, .02, 1), eL=(-.3, 1, -.5), eR=(-.3, 1, -.5), tL=-40, tR=-40, gL=.15, gR=.15, uL=(-4, 10), uR=(-4, 10))
    c.k(110, 'hit', **P); c.event(110, 'whistle', 1.0); c.k(122, hip=(.03, -.02, -.055), chest=(-60, -13, 0)); c.k(132, hip=(.03, -.02, -.038), chest=(-60, -17, 0)); c.k(n, **{**P, 'head': (-50, -12, 0)})
    c.hold('L', n); c.hold('R', n); c.ring(110, 'chest', (0, -2.4, 0), 6, .16)


# ---------------------------------------------------------------- the small bones
def _env(n, pts):
    f, v = zip(*sorted(pts)); t = np.arange(n + 1.0); i = np.clip(np.searchsorted(f, t, 'right') - 1, 0, len(f) - 2) if len(f) > 1 else None
    if i is None:
        return np.full(n + 1, v[0])
    f, v = np.array(f, float), np.array(v, float); u = np.clip((t - f[i]) / np.maximum(f[i + 1] - f[i], 1e-6), 0, 1); return v[i] + (v[i + 1] - v[i]) * u * u * (3 - 2 * u)


def gears(c, s):
    """name -> (local axis, degrees per frame). Pressure, flywheel, lids, chimneys, weather valves. In an additive
    clip the angles come on top of whatever runs below."""
    n = len(s['Q']) - 1; t = np.arange(n + 1.0); nm = c.name; X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1); w = 2 * math.pi * t / max(n, 1); o = {}
    lo, wa, turns, lid = .42, .42, max(1, round(n / 60 * .9)), np.zeros(n + 1)
    p = lo + .020 * np.sin(2 * w) + .008 * (np.sin(7 * w)); q = wa + .012 * np.sin(w)
    if nm.startswith('sig_'):
        p = _env(n, [(0, .42), (5, .55), (13.8, .97), (17, .99), (20, .30), (27, .24), (n, .42)]) + .012 * np.sin(t * 2.3) * _env(n, [(0, 0), (12, 1.6), (18, 0), (n, 0)]); turns = 3; lid = _env(n, [(0, 0), (6, 13), (18, 15), (24, -14), (32, -6), (n, 0)])
    elif c.contacts:
        f = c.contacts[0]['frame']; p = _env(n, [(0, .42), (max(1, f - 1), .66), (f + 5, .34), (n, .42)]); lid = _env(n, [(0, 0), (max(1, f - 1), 11), (f + 5, 6), (n, 0)]); turns = max(1, turns + 1)
    elif nm.startswith(('hit', 'guard_b', 'tripped', 'thrown')):
        p = np.clip(.42 + _env(n, [(0, 0), (3, .30), (12, .10), (n, 0)]) + .16 * np.exp(-t / 7) * np.sin(t * 1.7), 0, 1); lid = _env(n, [(0, 0), (2, -20), (10, 10), (n, 0)])
    elif nm.startswith('ko'):
        p = _env(n, [(0, .42), (4, .92), (max(8, n * .8), .03), (n, .02)]) if not c.loop and n > 10 else np.full(n + 1, .02); turns = 0; lid = _env(n, [(0, 0), (6, -16), (max(10, n * .7), 24), (n, 24)]) if not c.loop and n > 10 else np.full(n + 1, 24.)
    elif nm.startswith('block'):
        p = p + .05; lid = np.full(n + 1, 8.)
    elif nm == 'select':
        p = _env(n, [(0, .42), (66, .42), (71, .42), (73, .58), (77, .55), (79, .70), (85, .66), (87, .44), (93, .47), (n, .42)]); q = q + .02 * np.sin(5 * w)
    elif nm == 'win_b':
        p = _env(n, [(0, .42), (30, .5), (96, .93), (108, .96), (118, .35), (n, .42)]) + .02 * np.sin(t * .8); turns = 4; lid = _env(n, [(0, 0), (100, 6), (112, -16), (n, -6)])
    if nm == 'hurt_add':
        p = lo + .33 + .03 * np.sin(3 * w) + .02 * np.sin(11 * w); q = wa - .22 + 0 * t; turns = 0; lid = np.full(n + 1, 7.)
    if nm == 'limp_add':
        p, q, turns, lid = lo + 0 * t, wa + 0 * t, 0, 0 * t
    if c.loop and nm in ('idle', 'hurt_idle', 'select'):                  # blinks, once with one eye only
        for f, k in ((.24 * n, 1), (.71 * n, 1)):
            lid = lid + 46 * np.exp(-((t - f) / 1.9) ** 2)
    o['x_gauge_L'] = Y, -(p - lo) * 264; o['x_gauge_R'] = Y, -(q - wa) * 264
    if turns:
        e = t / n if c.loop else _env(n, [(0, 0), (n, 1)]) * .35 + .65 * t / n
        o['x_flywheel'] = Y, 360 * turns * e
        o['x_valve_01'] = Y, 60 * np.sin(w) * (1 if c.loop else 0)
    o['x_lid_L'] = X, lid; o['x_lid_R'] = X, lid * (1 if nm != 'select' else .55)
    if nm not in ('hurt_add', 'limp_add'):                               # chimneys rattle on their elbows
        G, P = s['G'][:, S.RIG.i['spine_03']], s['X'][:, S.RIG.i['neck']]; D = G @ S.RIG.R[S.RIG.i['spine_03']].T
        a = np.zeros_like(P); a[1:-1] = np.diff(P, 2, axis=0); a = S.mv(S.T(D), a)
        if c.loop:
            a[0] = a[-1] = (a[1] + a[-2]) / 2; a3 = np.concatenate([a[:-1]] * 3 + [a[-1:]])
        else:
            a3 = a
        for b, hz, sg in (('x_stack_L', 5.4, 1), ('x_stack_R', 4.3, -1)):
            y = S.spring(np.stack([a3[:, 1] * 150, a3[:, 0] * 150], -1), hz, .12); y = y[n:2 * n + 1] if c.loop else y; y = 2.6 * np.tanh(y / 2.6)
            if not c.loop:
                y = y * np.clip((n - t) / 6, 0, 1)[:, None]
            o[b] = Z, y[:, 0]; o[b + '.x'] = X, y[:, 1]
    return o
