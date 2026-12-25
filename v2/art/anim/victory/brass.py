"""Brass's ten victory moves: company, noise, pressure. The belly leads, the arms follow late, the needle tells the truth.
See v2/docs/VICTORY.md. The gauges, flywheel, eye hoods and stacks are keyed in GEARS."""
import os
import sys
import importlib.util
from base import *                                          # noqa: F403
import numpy as np
_sp = importlib.util.spec_from_file_location('brass_body', os.path.join(SRC, 'brass.py')); BODY = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(BODY); sys.modules['brass_body'] = BODY

TABLE = dict(whistle=dict(mood='big'), drumroll=dict(mood='big', without='ab'), valves=dict(mood='big', without='ab', more=dict(p=3)), bellylaugh=dict(mood='medium'), warmhands=dict(mood='medium', without='ab'),
             cantear=dict(mood='medium', without='ab'), crank=dict(mood='medium', without='ab'), knockgauge=dict(mood='small', without='ab', more=dict(t=4)), quietfire=dict(mood='small', weight=.6, more=dict(c=7)), sitsteam=dict(mood='small'))
CAMERA = dict(whistle=[(0, 4, 5.0, 1.24, 1.05, 0), (60, 4, 5.0, 1.24, 1.05, 0), (90, -6, 4.4, 1.34, 1.15, 0)], drumroll=[(0, 0, 4.9, 1.20, 1.1, 0), (96, 0, 4.9, 1.20, 1.1, 0), (118, 6, 4.4, 1.28, 1.15, .04)],
              valves=[(0, 0, 4.8, 1.20, 1.1, 0), (30, 0, 4.8, 1.20, 1.1, 0), (62, 0, 3.9, 1.26, 1.2, 0), (92, 0, 3.9, 1.26, 1.2, 0), (106, 0, 5.0, 1.24, 1.05, 0)], bellylaugh=[(0, 0, 4.8, 1.22, 1.05, 0), (62, 0, 4.8, 1.24, 1.05, 0), (78, 0, 5.0, 1.16, 1.0, 0), (104, 6, 4.4, 1.10, 1.0, 0)],
              warmhands=[(0, -4, 4.5, 1.12, 1.15, 0), (70, -4, 4.5, 1.12, 1.15, 0), (96, 14, 4.8, 1.14, 1.1, .12)], cantear=[(0, 0, 4.6, 1.26, 1.15, 0), (28, 0, 4.6, 1.26, 1.15, 0), (44, -8, 4.1, 1.34, 1.25, 0), (72, 0, 4.6, 1.26, 1.15, 0)],
              crank=[(0, 0, 5.2, 1.30, 1.0, 0), (64, 0, 5.2, 1.34, 1.0, 0), (90, -6, 4.3, 1.24, 1.15, 0)], knockgauge=[(0, 4, 4.4, 1.26, 1.2, 0), (24, 6, 3.7, 1.34, 1.3, 0), (48, 6, 3.7, 1.34, 1.3, 0), (68, 0, 4.4, 1.26, 1.15, 0)],
              quietfire=[(0, 2, 5.0, 1.20, 1.0, 0), (90, 2, 4.0, 1.24, 1.05, 0)], sitsteam=[(0, 8, 4.8, 1.08, 1.05, 0), (100, 14, 4.6, 1.02, 1.0, 0)])
# p pressure, q water 0..1, lid the eye hoods in degrees (over 0 shuts), stack tilt of both stacks, turns of the flywheel
GEARS = dict(whistle=dict(p=[(0, .42), (30, .62), (40, .80), (62, .58), (78, .84), (112, .60), (132, .56)], lid=[(0, 0), (30, -8), (40, 16), (62, 4), (78, 18), (110, 6), (132, 8)], stack=[(38, 1), (41, -1), (44, 1), (47, -1), (50, 0), (76, -1), (79, 1), (82, -1), (85, 1), (90, 0)], turns=5),
             drumroll=dict(p=[(0, .42), (30, .5), (104, .9), (119, 1), (124, .5), (138, .55)], lid=[(0, 0), (100, 6), (112, -14), (119, 34), (124, 30), (130, -6), (138, 4)], beat=.10, turns=6),
             valves=dict(p=[(0, .42), (14, .55), (40, .93), (97, .99), (101, .30), (144, .42)], lid=[(0, 0), (34, -12), (84, -22), (97, -22), (101, 26), (112, -10), (144, 6)], tremble=(30, 98, .035), turns=8),
             bellylaugh=dict(p=[(0, .42), (24, .55), (62, .78), (72, .48), (134, .66)], lid=[(0, 0), (20, 24), (60, 28), (63, -20), (86, -14), (94, 28), (134, 24)], beat=.09, turns=4), warmhands=dict(p=[(0, .42), (40, .30), (90, .44), (120, .46)], lid=[(0, 0), (30, 16), (74, 18), (88, -6), (120, 6)], turns=3),
             cantear=dict(p=[(0, .42), (30, .60), (44, .36), (56, .58), (70, .44), (108, .52)], lid=[(0, 0), (28, 18), (62, 20), (68, -10), (84, 8), (108, 14)], turns=5), crank=dict(p=[(0, .42), (30, .56), (56, .62), (76, .52), (84, .22), (116, .30)], lid=[(0, 0), (20, 8), (70, -16), (80, -16), (92, 20), (116, 16)], turns=3),
             knockgauge=dict(p=[(0, .12), (34, .12), (36, .16), (41, .13), (43.5, .80), (47, .56), (50, .66), (54, .60), (84, .60)], lid=[(0, 0), (16, 12), (34, 14), (43, -16), (54, 10), (84, 12)], turns=2),
             quietfire=dict(p=[(0, .42), (18, .16), (94, .14), (98, .52), (108, .36), (120, .38)], lid=[(0, 0), (18, -4), (44, -14), (92, -16), (98, 20), (120, 12)], turns=1), sitsteam=dict(p=[(0, .42), (30, .74), (96, .40), (102, .40)], lid=[(0, 0), (30, 6), (60, 30), (102, 32)], turns=2))
L, R = ('x_stack_L', -.252, 1.95, -.281, -.10, .98, -.2), ('x_stack_R', -.262, 2.054, .205, -.10, .98, .12)      # mouths of the stacks: bone, place, direction
CHEST, FEET_ = ('spine_03', .30, 1.05, 0, .6, .5, 0), (('toe_L', .1, 0, -.12, 0, 1, 0), ('toe_R', .1, 0, .12, 0, 1, 0))
LAUGH = [32, 38, 44, 50, 55, 60]; AGAIN = [97, 103, 109, 115, 121]
AIR = dict(whistle=[('jet', 40, 64, 0, 1.0, *L), ('jet', 78, 113, 0, 1.25, *R), ('puff', 142, 145, 60, .3, *L)], drumroll=[('puff', f, f + 3, 0, .5, *(L if i % 2 else R)) for i, f in enumerate((32, 46, 58, 68, 76, 84, 92, 96))] + [('jet', 119, 128, 0, 1.0, *L), ('jet', 119, 128, 0, 1.0, *R)],
           valves=[('leak', 30, 45, 0, 1, *L), ('leak', 56, 65, 0, 1.2, *R), ('leak', 74, 99, 0, 1.3, *CHEST), ('jet', 100, 124, 0, 1.6, *L), ('jet', 100, 124, 0, 1.6, *R), ('cloud', 100, 112, 0, .8, 'spine_03', 0, 1.7, 0, 0, 1, 0)],
           bellylaugh=[('puff', f, f + 3, 0, .7 + .05 * i, *q) for i, f in enumerate(LAUGH + AGAIN) for q in (L, R)] + [('puff', 134, 137, 20, .8, *L), ('puff', 134, 137, 20, .8, *R), ('rivet', 63, 64, 0, 1, 'spine_03', .33, 1.35, .10, .75, .75, .3), ('stamp', 75, 76, 0, .7, *FEET_[1])],
           warmhands=[('leak', 34, 74, 0, .5, *CHEST), ('puff', 80, 83, 0, .6, *L)], cantear=[('puff', f, f + 3, 0, .8, *q) for f, q in ((44, L), (52, R), (57, L), (62, R))], crank=[('jet', 76, 100, 0, .55, 'forearm_R', -.02, 1.02, .52, -.3, .9, .3), ('puff', 24, 27, 0, .5, *L)],
           knockgauge=[('jet', 44, 50, 0, .7, *L), ('puff', 64, 67, 0, .7, *R)], quietfire=[('puff', 96, 99, 0, 1.3, *L), ('puff', 97, 100, 0, 1.3, *R), ('leak', 103, 114, 0, .7, *CHEST)],
           sitsteam=[('leak', 34, 51, 0, .8, *CHEST), *[('cloud', 51, 67, 0, 1.15, 'hips', -.25, .22, z, -.4, .45, 1.6 * z) for z in (-.5, .5)], ('jet', 52, 100, 0, .8, *L), ('jet', 58, 104, 0, .7, *R), ('stamp', 51, 52, 0, 1.1, *FEET_[0]), ('stamp', 51, 52, 0, 1.1, *FEET_[1])])
FIRE = dict(whistle=[(0, 1), (32, .8), (40, 1.8), (64, 1.2), (78, 2.1), (113, 1.4), (132, 1.2)], drumroll=[(0, 1), (30, 1.1), (100, 2.0), (119, 2.6), (128, 1.3)], valves=[(0, 1), (30, 1.4), (98, 2.8), (102, .8), (144, 1.3)],
            bellylaugh=[(0, 1)] + [q for i, f in enumerate(LAUGH) for q in ((f - 2, 1.0 + .08 * i), (f + 1, 1.7 + .12 * i))] + [(68, 1.0), (92, 1.0)] + [q for f in AGAIN for q in ((f - 2, 1.2), (f + 1, 2.2))] + [(134, 1.5)],
            warmhands=[(0, 1), (30, 1.7), (74, 2.0), (120, 1.5)], cantear=[(0, 1), (42, 1), (45, 1.6), (50, 1), (53, 1.7), (56, 1), (58, 1.7), (61, 1), (63, 1.8), (70, 1.1)], crank=[(0, 1), (28, 1), (60, 1.8), (84, .8)], knockgauge=[(0, .7), (42, .7), (46, 1.9), (60, 1.4)],
            quietfire=[(0, 1), (22, .35), (92, .30), (97, 2.2), (108, 1.1)], sitsteam=[(0, 1), (34, 1.3), (52, 1.9), (100, .7)])
_gears = BODY.gears


def gears(c, s):
    n = c.name; b = n[:-5] if n.endswith('_hold') else n
    if b not in GEARS:
        return _gears(c, s)
    o = _gears(c, s); g = GEARS[b]; m = len(s['Q']) - 1; t = np.arange(m + 1.); w = 2 * math.pi * t / m; hold = c.loop; Y, X, Z = (0, 1, 0), (1, 0, 0), (0, 0, 1)
    p = BODY._env(m, g['p']) if not hold else g['p'][-1][1] + .02 * np.sin(2 * w) + .008 * np.sin(7 * w); lid = BODY._env(m, g['lid']) if not hold else g['lid'][-1][1] + np.zeros(m + 1)
    if hold:
        for f in (.30 * m, .82 * m):
            lid = lid + 34 * np.exp(-((t - f) / 1.9) ** 2)
    if 'tremble' in g and not hold:
        a, z, k = g['tremble']; p = p + k * np.sin(t * 2.4) * np.clip((t - a) / 12, 0, 1) * (t < z)
    if 'beat' in g and not hold:                             # the needle hops with every blow and every chuff
        for f, e, v in c.events:
            if e in ('belly', 'chuff'):
                p = p + g['beat'] * np.where(t >= f, np.exp(-(t - f) / 3) * np.cos((t - f) * 1.2), 0)
    p = np.clip(p, 0, 1); turns = max(1, round(g.get('turns', 2) * (1 if not hold else .4))); o['x_gauge_L'] = Y, -(p - .42) * 264; o['x_lid_L'] = X, lid * 1.1; o['x_lid_R'] = X, lid * .85; o['x_flywheel'] = Y, 360 * turns * t / m
    if 'stack' in g and not hold:
        k = BODY._env(m, [(0, 0), *g['stack'], (m, 0)]) * 2.2; o['x_stack_L'] = Z, k * (t < 62); o['x_stack_R'] = Z, k * (t >= 62)
    return o


def extra(eye):
    return []


import brass as _plain                                      # noqa: E402  export_clips asks the module `brass` for the small bones: that is this file
_plain.gears = gears; _plain.keys = lambda c: c

UP, DN = (.60, .34, -.08, 1), (.50, .24, -.21, 1)          # over the boiler, on the boiler
DOWN = dict(hL=(.16, .45, -.43, 1), hR=(.14, .46, -.43, 1), eL=(-.6, .9, -.5), eR=(-.6, .9, -.5), tL=20, tR=20, gL=.8, gR=.8, uL=(2, 0), uR=(2, 0))
HIP = dict(hL=(.06, .47, -.40, 1), hR=(.06, .47, -.40, 1), eL=(-.7, 1, .1), eR=(-.7, 1, .1), tL=30, tR=30, gL=1, gR=1, uL=(-4, 4), uR=(-4, 4))
STAND = dict(hip=(.0, -.02, -.070), pel=(-66, -4, 0), chest=(-70, -10, 0), head=(-68, 2, 0))


def open_up(c, f=8, xL=.28, xR=-.26, wL=-44, wR=-92):
    """Two rolling steps to the front; the boiler arrives after the boots."""
    c.k(f - 2, hip=(-.02, -.01, -.150), chest=(-50, 6, 0), head=(-44, 6, 0)); front(c, f, xL=xL, xR=xR, wL=wL, wR=wR); c.k(f + 25, **STAND);
    c.ring(f + 10, 'chest', (0, 1.6, 2.0), 5, .17); c.ring(f + 21, 'chest', (0, 1.8, -2.0), 5, .17)


def chuff(c, f, a=1.0, e='chuff', lean=0):
    """One stroke of the boiler: the whole trunk jumps and falls back."""
    c.k(f, 'hit', hip=(.0, -.02, -.060 + .030 * a), chest=(-70 + lean, -14 - 5 * a, 1.5 * a)); c.k(f + 4, hip=(.0, -.02, -.078 - .016 * a), chest=(-70 + lean, -9 + 5 * a, -1.0 * a)); c.event(f, e, .4 + .4 * a)


@move('whistle', 132, hold=(1.4, 40, [(16, 0, 0, 0), (26, 30, 2, 5), (50, 30, 2, 5), (64, -16, -4, -4), (92, -16, -4, -4), (106, 0, 0, 0)]))
def whistle(c):
    """Fists on the hips. The left stack whistles, then the right one, nearly in tune, and that one gets a conductor."""
    open_up(c, 6); c.k(18, **DOWN); c.k(30, **HIP); P = dict(hip=(.0, -.05, -.058), pel=(-66, -7, 0), chest=(-72, -17, 0), head=(-74, -10, 0))
    c.k(34, hip=(.0, -.02, -.115), pel=(-66, 0, 0), chest=(-70, 0, 0), head=(-70, 12, 0)); c.k(40, 'hit', hip=P['hip'], pel=P['pel']); c.k(42, 'hit', chest=(-72, -20, 4), head=(-60, -14, 10)); c.k(60, chest=(-72, -17, 4), head=(-56, -16, 12), hip=P['hip'], pel=P['pel']); c.event(40, 'whistle_L', .8); c.ring(41, 'chest', (0, 1.2, 1.6), 9, .10)
    c.k(66, head=(-96, 0, -4)); c.k(72, hip=(.0, -.02, -.100), chest=(-72, -4, 0), head=(-104, 2, -8)); c.k(78, 'hit', hip=P['hip'], pel=P['pel']); c.k(80, 'hit', chest=(-74, -20, -4)); c.k(82, head=(-108, -18, -8)); c.event(78, 'whistle_R', 1.0); c.ring(79, 'chest', (0, 1.2, -1.6), 9, .10)
    up = dict(eR=(-.1, 1, -.7), tR=-20, gR=.95, uR=(4, 6)); c.k(66, **{k: HIP[k] for k in ('hR', 'eR', 'gR', 'tR', 'uR')}); c.k(74, hR=(.34, .58, -.12, 1), **up)
    for i, f in enumerate((80, 87, 94, 101, 108)):            # a thumb for a baton
        c.k(f, hR=(.36 if i % 2 else .32, .56 + (.09 if i % 2 else -.05), -.02 - .03 * i, 1), chest=(-74, -19, -3 + (1.5 if i % 2 else -1.5)))
    E = dict(hip=P['hip'], pel=P['pel'], chest=(-72, -14, 0), head=(-80, -6, 5)); c.k(114, head=(-88, -6, 0)); c.k(118, hR=HIP['hR'], eR=HIP['eR'], tR=30, uR=HIP['uR'], gR=1); c.k(124, **E); c.k(132, **E, **HIP)


@move('drumroll', 138, hold=(1.4, 40, [(16, 0, 0, 0), (24, 0, 10, 8), (48, 0, 10, 8), (60, 0, 0, 0)]))
def drumroll(c):
    """Plays his own boiler, plate by plate, faster and faster, and ends with the head on a bell that is not there."""
    open_up(c, 4); c.k(20, hL=UP, hR=UP, eL=(-.25, 1, -.35), eR=(-.25, 1, -.35), gL=.3, gR=.4, tL=24, tR=24, uL=(4, 2), uR=(4, 2))
    B = [(32, 'L', -.21), (39, 'R', -.30), (46, 'L', -.12), (53, 'R', -.21), (58, 'L', -.30), (63, 'R', -.12), (68, 'L', -.21), (72, 'R', -.21), (76, 'L', -.21), (80, 'R', -.21), (84, 'L', -.12), (88, 'R', -.12), (92, 'L', -.30), (96, 'R', -.30)]
    for i, (f, s, z) in enumerate(B):
        o = 1 if s == 'L' else -1; h = 'h' + s; g = 5 if i < 4 else 3; c.k(f - g, **{h: add(UP, (0, 0, .05 if i < 4 else -.02, 0))}); c.k(f, 'hit', **{h: (.50, .24, z, 1)}); c.event(f, 'belly', .45 + .035 * i); c.ring(f, 'chest', (1.4 * o, -1.0, 1.2 * o), 7, .22)
        if i % 2 == 0 or i < 6: c.k(f, hip=(.0, -.02 + .020 * o, -.092), pel=(-66, -5, 3 * o), chest=(-70, -11, -3 * o), head=(-72 + 5 * o, 8, 6 * o))
    c.k(104, hip=(-.02, .03, -.125), pel=(-68, -4, 0), chest=(-74, -22, 0), head=(-78, -26, 0), hL=(.30, .52, -.10, 1), hR=(.30, .52, -.10, 1), gL=.9, gR=.9); c.k(110, hip=(-.02, .035, -.130), chest=(-74, -24, 0), head=(-78, -30, 0))
    c.k(119, 'hit', hip=(.0, -.10, -.150), pel=(-74, 10, 0), chest=(-78, 26, 0), head=(-80, 30, 0), hL=(.06, .56, -.24, 1), hR=(.06, .56, -.24, 1)); c.event(119, 'bell', 1); c.ring(120, 'chest', (0, 3.2, 0), 8, .09); c.ring(120, 'head', (3, 0, 2), 10, .08)
    E = dict(hip=(.0, -.03, -.066), pel=(-68, -6, 0), chest=(-74, -14, 0), head=(-82, -4, -6)); c.k(125, hip=(.0, -.09, -.140), chest=(-78, 22, 0), head=(-80, 26, 4)); c.k(134, **E); c.k(138, **E, **{**HIP, 'hL': (.10, .48, -.36, 1), 'hR': (.10, .48, -.36, 1)})


@move('valves', 144, hold=(1.6, 40, [(16, 0, 0, 0), (28, 26, 0, 6), (50, 26, 0, 6), (64, -26, 0, -6), (88, -26, 0, -6), (104, 0, 0, 0)]))
def valves(c):
    """Pure joy drives the needle into the red. One finger on a valve, a second, then he runs out of fingers. Boom. Did you see that?"""
    open_up(c, 4); c.k(20, **DOWN); c.k(32, **{**DOWN, 'gL': .9}); c.k(32, hip=(.0, -.03, -.055), chest=(-70, -14, 0), head=(-62, 20, 6)); c.event(30, 'shriek_1', .5)
    c.k(36, head=(-62, 26, 8)); c.k(40, hL=(.60, .40, -.04, 1), eL=(-.05, 1, -.5), tL=10, uL=(6, 4)); c.k(45, 'hit', hL=(.50, .22, -.05, 1)); c.k(46, head=(-66, 26, 0), chest=(-69, -8, 2)); c.point = {'L': [(34, 0), (39, 1), (98, 1), (101, 0)], 'R': [(54, 0), (59, 1), (98, 1), (101, 0)]}; c.event(45, 'plug', .4)
    c.k(54, head=(-74, 24, -6)); c.event(56, 'shriek_2', .7); c.k(58, 'hit', head=(-84, 30, -10)); c.k(60, hR=(.62, .32, -.16, 1), eR=(-.05, 1, -.5), tR=10, uR=(6, 4)); c.k(65, 'hit', hR=(.49, .20, -.28, 1)); c.k(66, chest=(-72, -5, -3), hip=(.0, -.02, -.085)); c.event(65, 'plug', .4)
    c.k(72, head=(-72, 10, 0)); c.event(74, 'shriek_3', 1); c.k(77, 'hit', head=(-48, 26, 14)); c.k(83, head=(-48, 26, 14)); c.k(86, 'hit', head=(-96, 26, -14)); c.k(91, head=(-94, 26, -14)); c.k(94, 'hit', head=(-76, -6, 0))      # left, right... you?
    for f in range(68, 98, 4):                                # he shakes with it
        k = (f - 64) / 34; c.k(f, hip=(.010 * (1 if f % 8 else -1) * k, -.02, -.085 + .012 * k), chest=(-72, -5 - 6 * k, 2.5 * k * (1 if f % 8 else -1)))
    c.k(97, hL=(.50, .22, -.05, 1), hR=(.49, .20, -.28, 1)); W = dict(hL=(.26, .70, .14, 1), hR=(.26, .70, .14, 1), eL=(-.35, 1, -.5), eR=(-.35, 1, -.5), tL=-50, tR=-50, gL=.1, gR=.1, uL=(-6, 12), uR=(-6, 12))
    P = dict(hip=(.0, -.06, -.052), pel=(-68, -8, 0), chest=(-74, -20, 0), head=(-78, -14, 0)); c.k(101, 'hit', hip=(.0, .02, -.030), pel=P['pel']); c.k(102, 'hit', chest=(-74, -28, 0), head=(-78, -30, 0)); c.k(104, 'hit', **{**W, 'hL': (.22, .72, .24, 1), 'hR': (.22, .72, .24, 1)}); c.event(100, 'boom', 1); c.ring(102, 'chest', (0, 4, 0), 5, .12)
    c.k(118, **P); c.k(118, **W); c.k(126, head=(-76, -2, 8)); c.k(134, **{**P, 'head': (-80, -8, 5)}); c.k(144, **{**P, 'head': (-80, -8, 5)}, **W)


@move('bellylaugh', 134, hold=(3.4, 20, [(20, 0, 0, 0), (36, 0, 16, 7), (52, 0, 16, 7), (70, 0, -4, -5), (96, 0, -4, -5), (110, 0, 0, 0)]))
def bellylaugh(c):
    """Head back, arms wide, laughs with the whole boiler until a rivet pops off and he loses his balance. Catches himself on his knees and laughs at that."""
    open_up(c, 4, xL=.31, xR=-.29); c.k(18, **DOWN); c.k(26, hip=(.0, -.01, -.115), chest=(-70, 8, 0), head=(-70, 18, 0))
    W = dict(eL=(-.4, 1, -.7), eR=(-.4, 1, -.7), tL=-60, tR=-60, gL=.1, gR=.1); c.k(29, hL=(.30, .60, -.40, 1), hR=(.30, .60, -.40, 1), **W)
    for i, f in enumerate(LAUGH):                            # every "ha" throws the belly up and out
        o = 1 if i % 2 else -1; g = 1 + .12 * i; c.k(f, 'hit', hip=(.02 * o, -.05 - .006 * i, -.030), pel=(-66, -8 * g, 0), chest=(-70 + 4 * o, -19 - 2.4 * i, 4 * o), hL=(.22, .66, -.22 + .05 * i, 1), hR=(.22, .66, -.22 + .05 * i, 1), uL=(2, 12), uR=(2, 12))
        c.k(f + 3, hip=(.02 * o, -.03, -.105), pel=(-66, -2, 0), chest=(-70 + 4 * o, -8 - 2.4 * i, 1 * o), hL=(.26, .62, -.32 + .05 * i, 1), hR=(.26, .62, -.32 + .05 * i, 1), uL=(2, 0), uR=(2, 0)); c.k(f + 1, head=(-72, -22 - 2 * i, 6 * o)); c.event(f, 'chuff', .5 + .08 * i); c.ring(f, 'chest', (0, 3.4, 0), 6, .13)
    c.event(63, 'rivet', 1); c.k(66, 'hit', hip=(-.02, .06, -.055), pel=(-66, -14, 0), chest=(-68, -32, 6)); c.k(68, head=(-58, -34, 6))
    c.k(66, hL=(.05, .74, .06, 1), hR=(.05, .74, -.05, 1)); c.k(70, hL=(-.02, .70, .30, 1), hR=(.20, .72, -.10, 1)); c.k(74, hL=(.26, .68, .20, 1), hR=(-.05, .70, .30, 1)); c.k(79, hL=(.34, .66, -.16, 1), hR=(.30, .66, .15, 1))      # windmills
    c.step('R', 67, 75, x=-.36, y=.10, yaw=-104, ref=0, lift=.10, heel=0, land='heel', peel=20); c.k(76, 'hit', hip=(-.05, .08, -.170), pel=(-68, 2, 0), chest=(-72, -8, -6)); c.k(76, head=(-66, -6, -6)); c.ring(76, 'chest', (0, 3, 3), 6, .13); c.k(84, hip=(-.03, .04, -.110), chest=(-72, 6, -2), head=(-70, 0, 0))
    K_ = dict(hL=(.40, .42, -.44, 1), hR=(.40, .42, -.44, 1), eL=(-.5, 1, .1), eR=(-.5, 1, .1), tL=20, tR=20, gL=.5, gR=.5, uL=(6, 2), uR=(6, 2)); c.k(92, hip=(-.02, .02, -.205), pel=(-70, 16, 0), chest=(-72, 28, 0), head=(-72, -6, 0)); c.k(92, **K_); c.event(91, 'pat', .5)
    for i, f in enumerate(AGAIN):
        o = 1 if i % 2 else -1; c.k(f, 'hit', hip=(-.02, .02, -.160), pel=(-70, 12, 0), chest=(-72 + 2 * o, 17, 5 * o), uL=(4, 14), uR=(4, 14), head=(-72 + 3 * o, -16, 9 * o)); c.k(f + 3, hip=(-.02, .02, -.220), pel=(-70, 18, 0), chest=(-72 + 2 * o, 31, 1 * o), uL=(8, 0), uR=(8, 0)); c.k(f + 4, head=(-72 + 3 * o, 2, 4 * o)); c.event(f, 'chuff', .95 - .06 * i); c.ring(f, 'chest', (0, 3.0, 0), 6, .13)
    c.k(134, hip=(-.02, .02, -.195), pel=(-70, 15, 0), chest=(-72, 25, 0), head=(-74, -8, 5), **K_)


@move('warmhands', 120, hold=(1.2, 60, [(20, 0, 0, 0), (32, -70, 0, 6), (54, -70, 0, 6), (68, 0, 0, 0)]))
def warmhands(c):
    """Both hands over his own firebox, a good rub, and one held out to the loser: want some?"""
    open_up(c, 4); c.k(16, **DOWN); F = dict(hL=(.60, .22, -.20, 1), hR=(.60, .22, -.24, 1), eL=(-.1, 1, -.5), eR=(-.1, 1, -.5), tL=-20, tR=-20, gL=.05, gR=.05, uL=(8, 2), uR=(8, 2)); c.k(32, **F); c.k(32, hip=(.0, -.02, -.100), pel=(-68, 0, 0), chest=(-72, 2, 0), head=(-74, 26, 0)); c.event(30, 'crackle', .6)
    c.k(40, hL=add(F['hL'], (.02, .02, .02, 0)), hR=add(F['hR'], (.02, .02, -.01, 0))); c.k(48, hL=(.58, .11, -.14, 1), hR=(.58, .11, -.17, 1), gL=.2, gR=.2, chest=(-72, 4, 0), head=(-74, 28, 4))
    for i in range(6):
        f = 52 + i * 4; d = 1 if i % 2 else -1; c.k(f, hL=(.58 + .035 * d, .105, -.14 + .02 * d, 1), hR=(.58 - .035 * d, .105, -.17 - .02 * d, 1), chest=(-72 + 2 * d, 4, 1.5 * d), uL=(8, 6), uR=(8, 6))
        if i % 2 == 0: c.event(f, 'rub', .4)
    c.k(76, hL=(.60, .20, -.18, 1), hR=(.60, .20, -.22, 1), gL=.05, gR=.05); c.k(74, head=(-72, 26, 0)); c.k(82, head=(-14, 14, 0)); c.k(80, chest=(-70, 0, 0), hip=(.0, -.02, -.085))
    E = dict(hip=(.05, -.03, -.085), pel=(-54, 0, 0), chest=(-42, -1, 4), head=(-16, 12, 12)); c.step('L', 78, 87, x=.34, y=.03, yaw=-22, ref=0, lift=.05, heel=0, land='heel', peel=22); c.k(94, **E); c.k(98, 'hit', hL=(.76, .20, -.10, 1), eL=(-.2, 1, -.7), tL=-70, gL=.05, uL=(14, 4)); c.k(98, hR=(.42, .40, -.30, 1)); c.event(96, 'servo', .5)
    c.k(108, hL=(.74, .20, -.13, 1)); c.k(120, **E, hL=(.75, .20, -.11, 1), eL=(-.2, 1, -.7), tL=-70, gL=.05, uL=(14, 4), hR=(.42, .40, -.30, 1), eR=(-.3, 1, -.4), gR=.4, tR=0, uR=(4, 2))


@move('cantear', 108, hold=(1.4, 40, [(18, 0, 0, 0), (28, 24, 2, 10), (52, 24, 2, 10), (66, 0, 0, 0)]))
def cantear(c):
    """A hand behind the ear trumpet for the applause. All he hears is his own boiler. He shrugs and claps himself."""
    open_up(c, 4); c.k(18, **DOWN); c.k(26, hip=(.02, -.05, -.090), pel=(-72, 2, -2), chest=(-84, 4, -6), head=(-40, 8, -12))
    c.k(26, hR=(.26, .52, .10, 1)); c.k(33, 'hit', hR=(.16, .36, .24, 1), eR=(-.2, 1, -.1), tR=-50, bR=(-10, 0), gR=.05, uR=(4, 16)); c.k(33, hL=(.10, .47, -.38, 1), eL=(-.7, 1, .1), tL=30, gL=1); c.k(46, chest=(-86, 7, -9), head=(-36, 10, -16), hip=(.03, -.07, -.100)); c.event(44, 'chuff', .5)
    for f in (52, 57, 62): c.event(f, 'chuff', .8); c.ring(f, 'chest', (0, 1.6, 0), 9, .2)
    c.k(60, chest=(-86, 7, -9), head=(-36, 10, -16), hip=(.03, -.07, -.100)); c.k(60, hR=(.16, .36, .24, 1)); c.k(66, 'hit', head=(-76, 2, 0)); c.k(69, chest=(-72, -8, 0), hip=(.0, -.02, -.075))
    S_ = dict(eL=(-.3, 1, -.7), eR=(-.3, 1, -.7), tL=-70, tR=-70, gL=.05, gR=.05); c.k(72, 'hit', hL=(.36, .56, -.12, 1), hR=(.36, .56, -.12, 1), uL=(4, 18), uR=(4, 18), bR=(0, 0), **S_); c.k(74, head=(-80, -2, 14)); c.k(79, hL=(.36, .56, -.14, 1), hR=(.36, .56, -.14, 1), uL=(4, 14), uR=(4, 14)); c.event(72, 'servo', .6)
    for f in (88, 95, 102):                                   # bravo
        c.k(f - 3, hL=(.62, .32, -.20, 1), hR=(.62, .32, -.26, 1), uL=(6, 4), uR=(6, 4), tL=10, tR=10); c.k(f, 'hit', hL=(.62, .115, -.24, 1), hR=(.62, .115, -.28, 1), eL=(-.1, 1, -.5), eR=(-.1, 1, -.5), gL=.15, gR=.25); c.event(f, 'clap', .8); c.ring(f, 'chest', (0, 1.2, 0), 8, .2)
    c.k(86, head=(-78, 6, 6)); E = dict(hip=(.0, -.03, -.068), pel=(-68, -5, 0), chest=(-74, -13, 0), head=(-82, -6, 7)); c.k(104, **E); c.k(108, **E, hL=(.62, .125, -.24, 1), hR=(.62, .125, -.28, 1))


@move('crank', 116, hold=(1.4, 60, [(24, 0, 0, 0), (34, -30, 10, -6), (60, -30, 10, -6), (74, 0, 0, 0)]))
def crank(c):
    """Winds the piston arm up for one more: three huge circles, slower and slower, and it stops above his head. Nothing left. It whistles out and drops. She has earned a pat."""
    open_up(c, 2, xL=.34, xR=-.32, wL=-8, wR=-46); c.k(16, **DOWN); c.k(17, pel=(-20, 2, 0)); c.k(20, hL=(.14, .60, -.26, 1), eL=(-.5, 1, -.5), tL=-10, gL=.8); n = [18, 21.5, 25, 28.5, 32, 35.5, 39, 43, 47, 51.5, 56, 62, 69]; c.k(18, eR=(-.4, 1, -.4), gR=1, tR=0)
    for i, f in enumerate(n):                                # down, back, up, front ... the whole boiler goes with it
        a = -math.pi / 2 - i * math.pi / 2; x, z = math.cos(a), math.sin(a); f = round(f); c.k(f, hR=(.10 + .50 * x, .52 - .06 * abs(x), .02 + .56 * z, 1), chest=(-16 + 8 * x, -8 + 9 * x, -5 * z), hip=(.06 * x, -.02, -.085 + .045 * z), head=(-46, -2 - 8 * z, 5 * z)      # side on, so that the circle stands in the picture
             , uR=(4 * x, 4 + 9 * z), hL=(.14, .60, -.26 - .06 * z, 1))
        if i % 4 == 0: c.event(f, 'crank', .9 - .15 * i / 4)
    c.k(66, hip=(.0, -.04, -.035), chest=(-22, -14, 8)); c.k(70, hR=(.08, .50, .60, 1), chest=(-22, -13, 8), pel=(-20, 0, 0), head=(-98, -26, -8)); c.k(76, hR=(.08, .50, .60, 1), head=(-98, -26, -8)); c.event(76, 'whistle_out', .7)      # stuck up there; he looks up at it
    c.k(82, 'hit', hR=(.16, .52, -.44, 1), eR=(-.5, 1, -.3), gR=.25, uR=(4, -10), chest=(-40, 2, -11), hip=(-.02, -.02, -.120)); c.k(84, head=(-104, 22, -12)); c.ring(83, 'chest', (0, 2, 3), 6, .12); c.event(82, 'clank', .6); c.k(88, hR=(.12, .50, -.47, 1))
    c.k(90, hL=(.56, .10, -.12, 1), eL=(-.1, 1, -.4), tL=30, gL=.1, uL=(12, 6))
    for f in (95, 102):
        c.k(f, 'hit', hL=(.42, -.30, -.25, 1)); c.k(f + 3, hL=(.47, -.26, -.15, 1)); c.event(f, 'pat', .5); c.ring(f, 'chest', (0, 0, 1.4), 7, .2)
    E = dict(hip=(-.02, -.02, -.095), pel=(-66, -2, 0), chest=(-70, -4, -10), head=(-102, 14, -14)); c.k(110, hL=(.42, -.30, -.245, 1)); c.k(104, **E); c.k(116, **E, hL=(.42, -.30, -.245, 1), hR=(.12, .50, -.47, 1), eR=(-.5, 1, -.3), gR=.25, uR=(4, -10))


@move('knockgauge', 84, hold=(1.2, 60, [(20, 0, 0, 0), (30, 18, 24, 6), (50, 18, 24, 6), (62, 0, 0, 0)]))
def knockgauge(c):
    """The needle hangs. Two knocks on the glass, it jumps. A thumb for himself."""
    open_up(c, 2); c.k(14, **DOWN); c.k(24, head=(-58, 34, 8), chest=(-68, -4, 0)); c.k(27, hL=(.60, .33, -.04, 1), eL=(-.05, 1, -.5), gL=1, tL=10, uL=(6, 2))
    for f in (34, 42):
        c.k(f - 3, hL=(.60, .32, .0, 1)); c.k(f, 'hit', hL=(.50, .255, -.05, 1)); c.k(f + 2, hL=(.55, .28, -.03, 1)); c.event(f, 'gauge_knock', .6); c.ring(f, 'chest', (0, .9, 0), 9, .3)
    c.k(30, head=(-56, 36, 10)); c.k(44, head=(-56, 36, 10)); c.k(47, 'hit', head=(-62, 26, -6)); c.event(44, 'tick', .5); c.k(52, hL=(.44, .38, -.24, 1)); c.k(55, head=(-64, 24, -6)); c.k(62, head=(-80, -4, 0))
    c.k(54, hR=(.34, .46, -.20, 1)); T_ = dict(hR=(.40, .56, -.20, 1), eR=(-.1, 1, -.7), tR=-10, gR=.95, uR=(8, 6)); E = dict(hip=(.0, -.03, -.062), pel=(-66, -6, 0), chest=(-74, -14, 0), head=(-84, -6, 8)); c.k(64, 'hit', **{**T_, 'hR': (.42, .57, -.14, 1)}); c.k(68, **T_); c.k(70, **E); c.event(63, 'thumb', .5)
    c.k(84, **E, **T_, **{k: HIP[k] for k in ('hL', 'eL', 'tL', 'gL', 'uL')})


@move('quietfire', 120, hold=(.7, 120, [(30, 0, 0, 0), (44, 20, 4, 0), (76, 20, 4, 0), (92, 0, 0, 0)]))
def quietfire(c):
    """The noise stops. He hears the wind and his own rivets cooling, and looks round. One chuff. Relief."""
    open_up(c, 4); c.k(16, **DOWN); q = dict(hip=(.0, -.02, -.082), pel=(-66, -2, 0), chest=(-70, -3, 0)); c.k(30, **q, head=(-68, 8, 0), **DOWN); c.event(26, 'silence', 1)
    c.k(38, head=(-68, 8, 0)); c.event(42, 'tick', .4); c.k(45, 'hit', head=(-34, 2, 4)); c.k(58, head=(-32, 2, 4)); c.k(50, chest=(-66, -3, 0)); c.event(62, 'tick', .3); c.k(65, 'hit', head=(-104, 0, -4)); c.k(76, chest=(-72, -3, 0)); c.k(80, head=(-106, 0, -5)); c.k(88, head=(-80, -4, 0), chest=(-70, -4, 0), hip=(.0, -.02, -.080)); c.k(80, hL=(.18, .46, -.40, 1), hR=(.16, .47, -.40, 1), gL=.4, gR=.5)
    c.k(93, hip=(.0, -.02, -.078)); c.k(97, 'hit', hip=(.0, -.02, -.040), chest=(-70, -18, 0), head=(-80, -12, 0)); c.k(98, uL=(2, 14), uR=(2, 14)); c.event(96, 'chuff', 1); c.k(104, hip=(.0, -.02, -.096), chest=(-70, 0, 0), head=(-80, 10, 0)); c.k(108, uL=(2, -4), uR=(2, -4), **{k: DOWN[k] for k in ('hL', 'hR')}); c.event(103, 'exhale', .7)
    E = dict(hip=(.0, -.02, -.078), pel=(-66, -4, 0), chest=(-71, -8, 0), head=(-80, 0, 5)); c.k(115, **E); c.k(120, **E, **{**DOWN, 'uL': (2, -2), 'uR': (2, -2)})


@move('sitsteam', 102, hold=(1.8, 60, [(20, 0, 0, 0), (36, 22, 6, 8), (64, 22, 6, 8), (84, 0, 0, 0)]))
def sitsteam(c):
    """Leans back into an armchair that is not there, belly first, and lets off steam for a long, long time."""
    front(c, 4, xL=.34, xR=-.32, yL=-.10, yR=-.12, wL=-52, wR=-120); c.k(20, hip=(.0, -.02, -.090), pel=(-76, -2, 0), chest=(-80, -6, 0), head=(-76, 6, 0), **DOWN)
    c.k(30, hip=(.0, -.06, -.110), pel=(-82, 6, 0), chest=(-84, 6, 0), head=(-80, 14, 0), hL=(.24, .50, -.30, 1), hR=(.24, .50, -.30, 1)); c.event(34, 'steam', 1)
    A = dict(hL=(.34, .56, -.50, 1), hR=(.34, .56, -.50, 1), eL=(-.4, 1, -.6), eR=(-.4, 1, -.6), tL=0, tR=0, gL=.5, gR=.5, uL=(0, 4), uR=(0, 4)); P = dict(hip=(.0, .10, -.330), pel=(-88, -22, 0), chest=(-88, -34, 0), head=(-88, -20, 0))
    c.k(50, 'hit', hip=(.0, .10, -.345), pel=P['pel']); c.k(53, 'hit', chest=(-88, -38, 0), head=(-88, -12, 0)); c.k(54, 'hit', **A); c.event(51, 'clank', .6); c.ring(52, 'chest', (0, 2.4, 0), 4, .14); c.k(66, hip=(.0, .10, -.322), chest=(-88, -32, 1), head=(-88, -30, 4)); c.k(80, **{**P, 'head': (-86, -30, 6)}); c.k(102, **{**P, 'head': (-86, -30, 6)}, **A)
