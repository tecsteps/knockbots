"""Titan's ten victory moves: 900 kg that would rather have carried him. Every big gesture is taken back, every step asks the floor first.
See v2/docs/VICTORY.md. Flaps, hatches, visor, spades and beacon are keyed in GEARS."""
import layers
own = layers.own('titan/own.py')                            # his stance first
from base import *                                          # noqa: E402,F403
import numpy as np                                          # noqa: E402

TABLE = dict(halfcheer=dict(mood='big', without='ab', more=dict(p=2)), hazard=dict(mood='big'), snapped=dict(mood='big', without='ab'), handout=dict(mood='medium', without='b'), tieup=dict(mood='medium', without='ab'),
             backaway=dict(mood='medium', without='cd', more=dict(w=5)), measure=dict(mood='medium', without='ab', more=dict(w=5)), wristhold=dict(mood='small', without='ab'), sitdown=dict(mood='small', more=dict(c=6)), nodthanks=dict(mood='small'))
CAMERA = dict(halfcheer=[(0, 0, 5.2, 1.22, 1.0, 0), (30, 0, 5.4, 1.34, .9, 0), (60, 6, 4.8, 1.20, 1.0, .05)], hazard=[(0, 0, 5.4, 1.20, 1.0, 0), (40, 0, 5.4, 1.20, 1.0, .10)],
              snapped=[(0, 0, 5.2, 1.18, 1.05, 0), (38, 0, 5.2, 1.18, 1.05, 0), (62, 0, 4.3, 1.20, 1.1, 0)], handout=[(0, 8, 5.2, 1.16, 1.0, 0), (30, 16, 5.0, 1.08, .95, .15), (120, 10, 4.6, 1.10, 1.0, .10)],
              tieup=[(0, 0, 5.0, 1.16, 1.05, 0), (36, 0, 3.0, 1.56, 1.4, -.24), (74, 0, 3.0, 1.56, 1.4, -.24), (100, 10, 5.0, 1.18, 1.05, .12)], backaway=[(0, 0, 5.4, 1.14, .85, 0), (28, 0, 5.4, 1.14, .85, -.15), (88, 0, 5.4, 1.14, .85, -.50)],
              measure=[(0, 0, 5.1, 1.10, 1.0, 0), (30, 0, 5.1, 1.10, 1.0, 0), (54, 0, 5.4, 1.28, .9, 0)], wristhold=[(0, 0, 4.7, 1.18, 1.1, 0), (50, 0, 4.1, 1.18, 1.1, 0)],
              sitdown=[(0, 6, 5.3, 1.10, .95, 0), (44, 6, 5.3, 1.00, .90, 0), (96, 10, 4.7, .86, .85, 0)], nodthanks=[(0, 6, 5.0, 1.14, 1.0, 0), (48, 0, 4.5, 1.18, 1.05, 0)])
# The last look: round to his front, where no shoulder covers the face.
for _m, _k in dict(halfcheer=[(92, 6, 4.8, 1.2, 1, 0.05), (142, 28, 4.8, 1.2, 1, 0.05)], hazard=[(98, 0, 5.4, 1.2, 1, 0.1), (148, 12, 5.4, 1.2, 1.1, 0.1)], snapped=[(86, 0, 4.3, 1.2, 1.1, 0), (140, 20, 4.3, 1.2, 1.95, 0)], handout=[(176, 40, 4.6, 1.12, 1.6, 0.1)], tieup=[(168, 55, 5, 1.22, 2.0, 0.12)], backaway=[(140, 30, 5.4, 1.14, 1.6, -0.5)], measure=[(74, 0, 5.4, 1.28, 0.9, 0), (124, 26, 5.4, 1.28, 1.5, 0)], wristhold=[(96, 7, 4.1, 1.18, 2.0, 0)], nodthanks=[(94, 10, 4.5, 1.18, 1.6, 0)]).items():
    CAMERA[_m] += _k
GEARS = dict(halfcheer=dict(rev=[(0, 0), (12, .2), (28, 1), (42, 1), (56, 0)], brow=[(0, 0, 0), (26, -16, 0), (44, -16, 0), (56, -14, -6), (138, -14, -6)], lid=[(31, .8)]),
             hazard=dict(rev=[(0, 0), (20, .4), (40, .1)], brow=[(0, 0, 0), (20, 9, 0), (120, 9, 0), (132, -8, 0), (144, -8, 0)], beacon=4, spade=[(0, 0), (22, 0), (30, 1), (144, 1)]),
             snapped=dict(rev=[(0, 0), (30, .8), (37, 1), (46, 0)], brow=[(0, 0, 0), (28, -14, 0), (36, -14, 0), (39, 30, 0), (58, 30, 0), (68, -18, -4), (132, -14, -5)], lid=[(37, 1.1)]),
             handout=dict(rev=[(0, 0), (120, 0)], brow=[(0, 0, 0), (34, -14, 0), (72, -10, -4), (84, 16, 0), (104, 18, 0), (120, 10, -4)], lid=[(112, .3)]),
             tieup=dict(brow=[(0, 0, 0), (24, -12, 0), (44, 16, 7), (64, 16, 7), (72, -14, 0), (126, -16, 0)], lid=[(26, .4)]),
             backaway=dict(rev=[(0, 0), (108, 0)], brow=[(0, 0, 0), (14, -18, 0), (32, -18, 0), (36, 26, 0), (42, -16, 0), (54, -18, 0), (58, 26, 0), (64, -16, 0), (78, 26, 0), (86, -12, -4), (108, -12, -4)], lid=[(32, .5), (54, .5), (76, .7)]),
             measure=dict(rev=[(0, 0), (24, .2), (44, 1), (56, .4), (70, .9), (80, 0)], brow=[(0, 0, 0), (20, 12, 0), (44, 12, 0), (58, -18, 0), (114, -10, 0)], lid=[(72, .5)]),
             wristhold=dict(rev=[(0, .3), (10, .9), (40, 1), (56, 0)], brow=[(0, 0, 0), (12, 14, 0), (46, 14, 0), (60, -8, 0), (84, 4, 0)], lid=[(8, .5), (17, .6), (26, .6), (35, .7), (44, .4)]),
             sitdown=dict(rev=[(0, 0), (30, .5), (62, .3), (78, 0)], brow=[(0, 0, 0), (24, -10, 0), (58, -16, 0), (74, 20, 0), (100, 13, 0), (132, 13, 0)], lid=[(64, .8)]),
             nodthanks=dict(rev=[(0, 0), (22, 0), (27, .8), (33, 0), (60, 0), (65, .8), (71, 0)], brow=[(0, 0, 0), (18, 14, 0), (30, 14, 0), (44, -6, 0), (58, 16, 0), (78, 2, 0)], lid=[(28, .25), (66, .25)]))
EX = ('x_exhaust_L', -.228, 1.88, -.135, -.24, .97, 0), ('x_exhaust_R', -.228, 1.88, .135, -.24, .97, 0); HA = ('spine_03', -.125, 1.63, -.074, 0, 1, 0), ('spine_03', -.125, 1.63, .074, 0, 1, 0)
FT = dict(L=('toe_L', .05, 0, -.26, 0, 1, 0), R=('toe_R', .05, 0, .26, 0, 1, 0)); both = lambda k, a, b, r, s, w: [(k, a, b, r, s, *q) for q in w]
AIR = dict(halfcheer=both('smoke', 28, 31, 0, 1.4, EX) + both('smoke', 34, 37, 0, 1.2, EX) + [('smoke', 58, 61, 0, .5, *EX[0]), ('stamp', 30, 31, 0, .6, *FT['L'])], hazard=both('leak', 24, 34, 0, 1.2, [('foot_L', -.235, .03, -.262, 0, 1, 0), ('foot_R', -.235, .03, .262, 0, 1, 0)]) + both('smoke', 30, 33, 40, .7, EX),
           snapped=both('stamp', 37, 38, 0, 1.3, FT.values()) + both('smoke', 37, 40, 0, 1.6, EX) + [('cloud', 37, 45, 0, .8, 'spine_03', .5, 1.45, 0, 0, 1, 0)], handout=[('leak', 78, 92, 0, 1, *HA[0]), ('smoke', 112, 115, 0, .5, *EX[1])],
           tieup=[('rivet', 26, 27, 0, 1, 'spine_01', .34, 1.0, .04, .6, .8, .2), ('smoke', 98, 101, 0, .6, *EX[0])], backaway=[('stamp', f, f + 1, 0, .9 + .15 * i, *FT[q]) for i, (f, q) in enumerate(((32, 'R'), (54, 'L'), (76, 'R')))] + [('stamp', 84, 85, 0, .4, *FT['L'])],
           measure=both('smoke', 40, 43, 0, 1.1, EX) + both('smoke', 48, 51, 0, 1.1, EX) + both('leak', 82, 96, 0, 1, HA) + [('stamp', 90, 91, 0, .5, *FT['L'])], wristhold=[('smoke', f, f + 3, 0, .8, *EX[i % 2]) for i, f in enumerate((8, 17, 26, 35, 44))],
           sitdown=both('leak', 28, 62, 0, 1.1, HA) + both('stamp', 63, 64, 0, 1.2, [('hips', -.15, 0, -.3, 0, 1, 0), ('hips', -.15, 0, .3, 0, 1, 0)]) + [('cloud', 63, 73, 0, .7, 'hips', -.1, .5, 0, 0, .4, 1)], nodthanks=both('smoke', 27, 30, 0, 1.4, EX) + both('smoke', 65, 68, 0, 1.4, EX))
BONES = {}
AIR = {k: [(*e[:6], *(1.12 * x for x in e[6:9]), *e[9:]) for e in v] for k, v in AIR.items()}      # points of the rest pose: the game's body is 1.12 times the one the clips are made with (art/robots/titan/refine.py)


def extra(eye):
    return []


def post(glb):
    """His gears, then the steel hook he takes off his own winch and holds up between two fingers."""
    layers.titan(glb, GEARS); c, s = solved('tieup'); C = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0.]]); I = S.RIG.i; tip = lambda b: s['X'][:, I[b]] @ C.T; A, B = tip('index_03_R'), tip('index_03_R'); keep = {}

    def way(f, X, R):
        if f < 24: return X, R
        keep.setdefault('R', R); u = min(1, (f - 24) / 5); u = u * u * (3 - 2 * u); return X * (1 - u) + ((A[f] + B[f]) / 2 + np.array((0, -.12, .06))) * u, keep['R']
    BONES['tieup'] = layers.loose(glb, 'tieup', 'x_hook_01', way)


HANG = dict(hL=(.24, .56, -.50, 1), hR=(.22, .57, -.50, 1), eL=(-.5, 1, -.4), eR=(-.5, 1, -.4), tL=0, tR=0, bL=(-6, 0), bR=(-6, 0), gL=.34, gR=.34, uL=(2, -3), uR=(2, -3))
LEFT, RIGHT = [{k: v for k, v in HANG.items() if k[-1] == q} for q in 'LR']
STAND = dict(hip=(.0, -.02, -.085), pel=(-60, 4, 0), chest=(-64, 10, 0), head=(-62, 4, 0))
GRIP = dict(hL=(.50, .26, .12, 1), eL=(-.1, 1, -.5), tL=20, bL=(0, 0), gL=.35, uL=(6, 4), hR=(.60, -.20, -.03, 1), eR=(-.1, 1, -.2), tR=60, bR=(10, 0), gR=.60, uR=(12, 4))      # the right hand round the left wrist, both in front of him
PALMS = dict(eL=(-.1, 1, -.7), eR=(-.1, 1, -.7), tL=80, tR=80, bL=(-56, 0), bR=(-56, 0), gL=.03, gR=.03)


def plant(c, f=4, xL=.27, yL=.02, wL=-44, xR=-.26, yR=-.14, wR=-86):
    """Two careful steps, one after the other: the weight goes first, the boot asks, the floor answers."""
    c.k(f, hip=(.05, .02, -.13)); c.step('R', f, f + 10, x=xR, y=yR, yaw=wR, ref=0, lift=.06, heel=0, land='flat', peel=12); c.k(f + 11, hip=(-.07, -.03, -.13), pel=(-44, 6, 0)); c.step('L', f + 13, f + 23, x=xL, y=yL, yaw=wL, ref=0, lift=.06, heel=0, land='flat', peel=12); c.k(f + 25, hip=(.0, -.02, -.10))


@move('halfcheer', 138, hold=(1.0, 60, [(16, 0, 0, 0), (28, -58, -8, -4), (62, -58, -8, -4), (76, 0, 0, 0)]))
def halfcheer(c):
    """The greatest cheer of the night starts, sees the loser, stops halfway, sinks and pats the air: sorry."""
    plant(c, 2); c.k(18, hip=(-.02, -.02, -.24), pel=(-56, 16, 0), chest=(-60, 36, 0), head=(-60, 16, 0), hL=(.30, .50, -.50, 1), hR=(.28, .52, -.50, 1), gL=.8, gR=.8); c.event(22, 'rev', 1)
    U = dict(hL=(.12, .60, .44, 1), hR=(.12, .60, .44, 1), eL=(-.1, 1, -.1), eR=(-.1, 1, -.1), tL=-20, tR=-20, gL=1, gR=1, uL=(-2, 20), uR=(-2, 20)); c.k(29, 'hit', hip=(.0, -.02, -.020), pel=(-64, -6, 0)); c.k(31, 'hit', chest=(-68, -18, 0), head=(-70, -20, 0), **U); c.event(31, 'cheer', 1); c.ring(31, 'chest', (0, 2, 0), 6, .18)
    c.k(41, chest=(-68, -17, 0), head=(-70, -20, 0), hip=(.0, -.02, -.024), **U); c.k(47, 'hit', head=(2, 14, 0)); c.event(46, 'sees', .6); c.k(54, chest=(-64, -10, 0), **{**U, 'gL': .5, 'gR': .5, 'hL': (.16, .60, .38, 1), 'hR': (.16, .60, .38, 1)}); c.k(58, head=(4, 16, 4))
    E = dict(hip=(.03, -.02, -.120), pel=(-46, 10, 0), chest=(-34, 26, 0), head=(6, 18, 8)); H = dict(hL=(.60, .30, -.16, 1), hR=(.56, .34, -.20, 1), eL=(-.2, 1, -.4), eR=(-.2, 1, -.4), tL=70, tR=70, bL=(-30, 0), bR=(-30, 0), gL=.05, gR=.05, uL=(8, 2), uR=(8, 2)); c.k(80, **E, **H); c.event(70, 'idle_down', .8)
    for f in (88, 102, 116): c.k(f, hL=(.60, .30, -.30, 1), hR=(.56, .34, -.34, 1), chest=(-34, 30, 0)); c.k(f + 7, hL=(.60, .30, -.16, 1), hR=(.56, .34, -.20, 1), chest=(-34, 25, 0)); c.event(f, 'pat', .4)
    c.k(138, **E, **H)


@move('hazard', 144, hold=(.8, 60, [(20, 0, 0, 0), (32, 70, 6, 0), (62, 70, 6, 0), (78, 0, 0, 0)]))
def hazard(c):
    """Secures the scene: beacon on, one arm across the loser, the other palm waves the traffic past."""
    plant(c, 2, xL=.32, xR=-.32); c.k(20, head=(-30, 6, 0), **HANG); c.event(24, 'relay', 1); c.k(26, hip=(.0, -.02, -.19), pel=(-66, 6, 0), chest=(-70, 6, 0))
    c.k(34, 'hit', hL=(.10, .80, -.02, 1), eL=(-.3, .8, -.6), tL=60, bL=(-46, 0), gL=.03, uL=(0, 10)); c.k(38, hR=(.30, .66, .10, 1), eR=(-.1, 1, -.6), tR=60, bR=(-30, 0), gR=.03, uR=(4, 8)); c.event(34, 'arm_out', .8)
    c.k(42, head=(0, 8, 0)); c.k(48, head=(0, 8, 0)); c.k(56, head=(-130, 4, 0)); c.k(66, head=(-130, 4, 0)); c.k(76, head=(-10, 8, 0)); c.k(88, head=(-10, 8, 0)); c.k(98, head=(-92, 0, 0))
    for f in (52, 80, 108): c.k(f, hR=(.20, .74, .22, 1), chest=(-76, 4, -5), bR=(-30, 10)); c.k(f + 12, hR=(.62, .18, -.16, 1), chest=(-62, 8, 4), bR=(-30, -20)); c.event(f + 6, 'wave_on', .5)
    for f in (40, 68, 96, 124): c.event(f, 'beep', .4)
    c.k(132, hR=(.44, .52, .30, 1), eR=(-.1, 1, -.7), tR=80, bR=(-56, 0), chest=(-70, 2, 0)); c.k(134, head=(-92, -4, 0)); c.k(144, hip=(.0, -.02, -.17), chest=(-70, 2, 0), head=(-92, -4, 0), hL=(.10, .80, -.02, 1), hR=(.44, .52, .30, 1), pel=(-66, 5, 0))


@move('snapped', 132, hold=(.7, 120, [(24, 0, 0, 0), (38, 50, -6, 0), (70, 50, -6, 0), (86, 0, 0, 0)]))
def snapped(c):
    """Wants to clap for the other one, too. One clap. The hall shakes. He holds his own hands still."""
    plant(c, 2); c.k(20, head=(-20, 8, 4)); W = dict(eL=(-.3, 1, -.3), eR=(-.3, 1, -.3), tL=0, tR=0, bL=(0, 0), bR=(0, 0), gL=.0, gR=.0); c.k(30, hL=(.22, .84, .10, 1), hR=(.22, .84, .10, 1), uL=(-8, 6), uR=(-8, 6), chest=(-66, -10, 0), hip=(-.02, -.02, -.08), head=(-60, 0, 0), **W); c.k(33, hL=(.18, .85, .12, 1), hR=(.18, .85, .12, 1), chest=(-66, -13, 0))
    c.k(37, 'hit', hL=(.62, .075, .02, 1), hR=(.62, .075, .02, 1), uL=(14, 2), uR=(14, 2), chest=(-66, 14, 0), head=(-64, 20, 0), hip=(.0, -.02, -.17)); c.event(37, 'clang', 1); c.ring(37, 'chest', (0, 5, 3), 9, .10); c.ring(37, 'head', (0, 4, 4), 11, .10)
    c.k(42, hL=(.56, .30, .10, 1), hR=(.56, .30, .10, 1), chest=(-66, -6, 0), hip=(-.03, -.02, -.13), pel=(-60, 0, 0)); c.k(60, chest=(-66, -4, 0), head=(-64, 12, 0))
    for f in range(44, 82, 2): j = (1 if f % 4 else -1) * .035 * (1 - (f - 44) / 60); c.k(f, hL=(.56, .30, .10 + j, 1), hR=(.56, .30, .10 - j, 1))      # they ring on, and he looks at one and at the other
    c.k(68, head=(-40, 18, 0)); c.k(78, head=(-90, 18, 0)); c.event(44, 'ringing', .8)
    c.k(84, hR=(.62, .06, -.10, 1), gR=.05, tR=60); c.k(94, **GRIP); c.event(94, 'hush', .5)
    E = dict(hip=(.0, -.02, -.15), pel=(-60, 8, 0), chest=(-64, 14, 0), head=(-84, 10, -8)); c.k(104, **E); c.k(132, **E, **GRIP)


@move('handout', 126, hold=(.8, 120, [(30, 0, 0, 0), (46, -70, -10, 0), (74, -70, -10, 0), (92, 0, 0, 0)]))
def handout(c):
    """Goes down on one knee for the loser and holds out a hand. Waits. Closes it carefully round nothing and takes the nothing along."""
    c.k(8, hip=(.0, -.02, -.14), chest=(-14, 14, 0), head=(-4, 10, 0)); c.step('R', 8, 22, x=-.34, y=-.20, yaw=-30, ref=0, lift=.05, heel=30, land='ball', peel=20); c.k(14, hL=(.20, .56, -.46, 1), gL=.3)
    K = dict(hip=(.04, -.02, -.38), pel=(-14, 22, 0), chest=(-2, 34, 0)); c.k(36, **K, head=(-4, 6, 0)); c.k(38, 'hit', hR=(.74, .20, -.02, 1), eR=(-.2, 1, -.6), tR=-80, bR=(-14, 0), gR=.03, uR=(18, 2)); c.k(34, hL=(.46, .44, -.42, 1), eL=(-.3, 1, -.2), tL=30, gL=.5); c.event(37, 'hand_out', .8); c.ring(38, 'chest', (0, 1.4, 0), 5, .16)
    c.k(56, head=(-4, 6, 0), hR=(.74, .20, -.03, 1)); c.k(66, head=(-4, 2, 14), hR=(.78, .18, .0, 1), chest=(0, 37, 0)); c.k(78, head=(-4, 4, 14), hR=(.78, .18, .0, 1), gR=.03); c.event(80, 'sigh', .7); c.k(92, gR=.80, hR=(.74, .18, -.05, 1), head=(-6, 20, 0)); c.event(90, 'closes', .4)
    E = dict(hip=(.0, -.02, -.22), pel=(-30, 10, 0), chest=(-34, 16, 0), head=(-30, 26, 4)); H = dict(hR=(.46, .10, -.06, 1), eR=(-.2, 1, -.4), tR=40, bR=(0, 0), gR=.85, uR=(6, 4), hL=(.50, .02, -.20, 1), eL=(-.2, 1, -.5), tL=-30, gL=.25, bL=(0, 0), uL=(6, 0)); c.k(114, **E, **H); c.k(126, **E, **H)


@move('tieup', 126, hold=(.8, 60, [(20, 0, 0, 0), (32, -76, -4, 6), (62, -76, -4, 6), (76, 0, 0, 0)]))
def tieup(c):
    """Something comes off with a ping. He holds the little steel hook up between two giant fingers, looks at himself, then at the loser: is this yours?"""
    plant(c, 2); c.k(18, hR=(.46, .10, -.34, 1), eR=(-.3, 1, -.3), tR=40, gR=.3, **LEFT); c.k(22, head=(-60, 34, 0), chest=(-62, 20, 0)); c.k(24, hR=(.44, .04, -.30, 1), gR=.6); c.event(25, 'ping', 1); c.k(30, hR=(.50, .20, -.16, 1))
    P = dict(eR=(-.1, 1, -.6), tR=30, bR=(0, 0), gR=.42, uR=(6, 12)); c.k(42, 'hit', hR=(.46, .74, .26, 1), **P); c.k(42, chest=(-70, -6, -5), hip=(.0, -.02, -.07), head=(-104, -14, 10)); c.k(58, hR=(.46, .70, .24, 1), head=(-102, -14, -10), **P); c.event(50, 'hm', .4)
    c.k(66, 'hit', head=(-60, 38, 0)); c.k(76, head=(-60, 38, 0), hR=(.46, .74, .26, 1), chest=(-68, 2, 0)); c.k(82, 'hit', head=(-4, 8, 0))
    E = dict(hip=(.05, -.02, -.13), pel=(-36, 8, 0), chest=(-22, 14, 0), head=(-2, 8, -10)); H = dict(hR=(.70, .10, .16, 1), eR=(-.1, 1, -.6), tR=30, bR=(0, 0), gR=.42, uR=(16, 6)); c.k(96, **E, **H); c.event(94, 'offer', .5); c.k(126, **E, **H, **LEFT)


@move('backaway', 108, hold=(.6, 120, [(20, 0, 0, 0), (34, 30, 30, 0), (60, 30, 30, 0), (78, 0, 0, 0)]))
def backaway(c):
    """Three careful steps back, on tiptoe, hands up. The floor cracks at every one of them."""
    U = dict(hL=(.34, .56, .24, 1), hR=(.32, .58, .24, 1), uL=(2, 14), uR=(2, 14), **PALMS); c.k(6, hip=(-.02, -.01, -.15)); c.k(15, 'hit', **U); c.k(15, chest=(-58, 0, 0), pel=(-46, 2, 0), head=(-6, 10, 0), hip=(.02, .0, -.09)); c.event(15, 'hands_up', .7)
    x, y, w = dict(L=.27, R=-.25), dict(L=.24, R=-.24), dict(L=-20, R=-54); at = 0
    for q, a, b, to in (('R', 20, 32, -.50), ('L', 42, 54, -.22), ('R', 64, 76, -.82)):
        c.hold(q, a, heel=26); c.fk(q, a + 5, x[q] * .55 + to * .45, y[q], SOLE + .20, w[q], 34); c.fk(q, b - 2, to, y[q], SOLE + .05, w[q], 30); c.fk(q, b, to, y[q], SOLE, w[q], 22, m='hit'); c.hold(q, b + 5, heel=0); o = 1 if q == 'L' else -1; mid = (to + x['R' if q == 'L' else 'L']) / 2
        c.k(a + 5, hip=(at - .03, -.10 * o, -.04), chest=(-62, -4, 9 * o), hL=(.34, .60, .30, 1), hR=(.32, .62, .30, 1)); c.k(b, hip=(mid + .02, .02 * o, -.10), chest=(-60, 4, -4 * o)); c.k(b + 3, hip=(mid, .03 * o, -.18), chest=(-58, 14, -3 * o), hL=(.38, .56, .16, 1), hR=(.36, .58, .16, 1)); c.k(b - 3, head=(-20, 34, 5 * o)); c.k(b + 5, head=(-20, 34, 5 * o)); c.event(b, 'boom', .6 + .2 * (a > 50)); at = mid; x[q] = to
    c.step('L', 82, 90, x=-.32, y=.20, yaw=-30, ref=0, lift=.04, heel=0, land='flat', peel=14); E = dict(hip=(-.56, -.02, -.13), pel=(-50, 4, 0), chest=(-62, 4, 0), head=(-20, 6, 0)); c.k(92, **E); c.k(94, hL=(.36, .58, .20, 1), hR=(.34, .60, .20, 1)); c.k(108, **E, **{**U, 'hL': (.36, .58, .20, 1), 'hR': (.34, .60, .20, 1)})


@move('measure', 120, hold=(1.0, 60, [(20, 0, 0, 0), (32, 62, 4, 0), (60, 62, 4, 0), (76, 0, 0, 0)]))
def measure(c):
    """Lifts the load once more, without a load: down, winch, up over his head, weighs it, nods. That was easier than planned."""
    plant(c, 2, xL=.32, xR=-.32); P = dict(eL=(-.3, 1, -.5), eR=(-.3, 1, -.5), tL=-80, tR=-80, bL=(-10, 0), bR=(-10, 0), gL=.12, gR=.12)
    c.k(28, hip=(-.03, -.02, -.33), pel=(-66, 24, 0), chest=(-68, 44, 0), head=(-68, 14, 0), hL=(.54, .40, -.42, 1), hR=(.54, .40, -.42, 1), **P); c.k(33, hip=(-.03, -.02, -.34), hL=(.56, .38, -.44, 1), hR=(.56, .38, -.44, 1)); c.event(32, 'winch_up', 1)
    c.k(44, hip=(.0, -.02, -.20), chest=(-68, 10, 0), hL=(.56, .36, -.06, 1), hR=(.56, .36, -.06, 1)); c.k(56, 'hit', hip=(.0, -.02, -.030), pel=(-66, -4, 0), chest=(-68, -14, 0), head=(-68, -22, 0), hL=(.24, .56, .46, 1), hR=(.24, .56, .46, 1), uL=(2, 20), uR=(2, 20)); c.event(56, 'top', .6); c.ring(56, 'chest', (0, 1.6, 0), 6, .16)
    for f in (62, 72): c.k(f, hL=(.26, .56, .36, 1), hR=(.26, .56, .36, 1), hip=(.0, -.02, -.09), chest=(-68, -8, 0)); c.k(f + 5, hL=(.24, .56, .47, 1), hR=(.24, .56, .47, 1), hip=(.0, -.02, -.030), chest=(-68, -14, 0))
    c.k(74, head=(-68, -22, 0)); c.k(82, 'hit', head=(-14, 6, 0)); c.event(82, 'winch_down', .8); E = dict(hip=(.0, -.02, -.10), pel=(-62, 4, 0), chest=(-62, 4, 0)); H = dict(hL=(.50, .46, -.14, 1), hR=(.50, .46, -.14, 1), uL=(6, 2), uR=(6, 2)); c.k(98, **E, **H, **P)
    c.k(96, head=(-24, -2, 0)); c.k(103, head=(-24, 22, 0)); c.k(110, head=(-24, 4, 0)); c.event(103, 'nod', .4); c.k(120, **E, **H, **P, head=(-24, 4, 0))


@move('wristhold', 90, hold=(.6, 120, []))
def wristhold(c):
    """The engine shakes him, the arm rattles like a loose door. He takes it by the wrist until it is quiet."""
    plant(c, 0); c.k(12, chest=(-66, 4, 0), head=(-46, 14, 0), **RIGHT)
    for f in range(8, 52, 2): j = math.sin(f * 2.4) * min(1, (f - 6) / 8) * (1 if f < 44 else (52 - f) / 8); c.k(f, hL=(.46, .56 + .05 * j, -.06 + .10 * j, 1), bL=(22 * j, 12 * j), uL=(6, 4 + 6 * j)); c.k(f, chest=(-66 + 1.5 * j, 4, 2.4 * j))
    c.k(8, eL=(-.1, 1, -.4), gL=.4, tL=20); c.event(8, 'rattle', 1); c.k(24, head=(-20, 26, 0)); c.k(34, hR=(.54, .46, -.20, 1), eR=(-.1, 1, -.3), gR=.05, tR=50); 
    c.k(47, hR=(.64, .04, -.12, 1), gR=.05); c.k(56, **GRIP); c.event(54, 'grip', .8); c.event(56, 'quiet', 1); E = dict(hip=(.0, -.02, -.115), pel=(-60, 6, 0), chest=(-64, 14, 0)); c.k(64, **E, head=(-60, 26, 0)); c.k(72, head=(-60, 26, 0)); c.k(80, **E, head=(-84, 4, -8)); c.k(90, **E, **GRIP, head=(-84, 4, -8))


@move('sitdown', 132, hold=(1.4, 60, [(24, 0, 0, 0), (40, 56, 4, 6), (76, 56, 4, 6), (92, 0, 0, 0)]))
def sitdown(c):
    """Lowers 900 kg on to the floor as if it were asleep, waits whether it bears him, and folds his hands."""
    plant(c, 2, xL=.36, yL=-.10, wL=-60, xR=-.32, yR=-.20, wR=-104); c.k(20, head=(-20, 30, 0), **HANG); c.k(34, hip=(.0, .06, -.24), pel=(-80, 16, 0), chest=(-82, 30, 0), head=(-60, 26, 0), hL=(.40, .66, -.34, 1), hR=(.40, .66, -.34, 1), gL=.1, gR=.1, tL=60, tR=60, bL=(-40, 0), bR=(-40, 0)); c.event(28, 'hiss', 1)
    c.k(54, hip=(.0, .22, -.56), pel=(-82, 8, 0), chest=(-82, 36, 0), hL=(.36, .72, -.20, 1), hR=(.36, .72, -.20, 1)); c.k(63, hip=(.0, .28, -.72), pel=(-82, -6, 0), chest=(-82, 14, 0), head=(-82, 22, 0)); c.event(63, 'thud', 1); c.ring(64, 'chest', (0, 3, 0), 5, .14)
    c.k(56, hL=(.36, .72, -.10, 1), hR=(.36, .72, -.10, 1)); c.k(74, hL=(.36, .72, .02, 1), hR=(.36, .72, .02, 1), head=(-34, 26, 0), chest=(-82, 8, 0)); c.k(84, head=(-130, 26, 0), hL=(.36, .72, .02, 1), hR=(.36, .72, .02, 1)); c.event(80, 'creak', .5)
    c.k(66, hip=(.0, .28, -.72), pel=(-82, -6, 0)); E = dict(hip=(.0, .28, -.72), pel=(-82, -4, 0), chest=(-82, 16, 0), head=(-86, 12, 6)); H = dict(hL=(.56, .10, -.34, 1), hR=(.60, .08, -.30, 1), eL=(-.2, 1, -.3), eR=(-.2, 1, -.3), tL=40, tR=40, bL=(0, 0), bR=(0, 0), gL=.4, gR=.35, uL=(6, -4), uR=(6, -4)); c.k(108, **E, **H); c.k(132, **E, **H)
    for s_ in 'LR': c.fk(s_, 56, .30 if s_ == 'L' else -.28, -.34, SOLE, -72 if s_ == 'L' else -108, 0); c.fk(s_, 64, .32 if s_ == 'L' else -.30, -.42, SOLE + .06, -72 if s_ == 'L' else -108, -34); c.hold(s_, 132)


@move('nodthanks', 84, hold=(1.0, 120, []))
def nodthanks(c):
    """One slow bow to the loser, one slower to you, a hand on the engine. The exhaust puffs at the end of each."""
    plant(c, 0); M = dict(hR=(.42, .02, -.06, 1), eR=(-.2, 1, -.4), tR=60, gR=.10, bR=(0, 0), uR=(6, 2)); c.k(14, **M, **LEFT); c.k(12, chest=(-34, -2, 0), head=(-6, 0, 0), pel=(-42, 0, 0)); c.k(25, hip=(-.02, -.02, -.15), pel=(-36, 18, 0), chest=(-22, 38, 0), head=(-6, 40, 0)); c.k(31, chest=(-22, 38, 0), head=(-6, 40, 0)); c.event(27, 'cough', .8)
    c.k(44, hip=(.0, -.02, -.08), pel=(-60, 0, 0), chest=(-68, 0, 0), head=(-88, 0, 0)); c.k(50, chest=(-70, -2, 0), head=(-90, -2, 0)); c.k(64, hip=(-.02, -.02, -.16), pel=(-64, 20, 0), chest=(-72, 42, 0), head=(-90, 44, 0)); c.k(69, chest=(-72, 42, 0), head=(-90, 44, 0)); c.event(65, 'cough', .8)
    E = dict(hip=(.0, -.02, -.10), pel=(-62, 4, 0), chest=(-70, 8, 0), head=(-88, 4, 5)); c.k(80, **E); c.k(84, **E, **M, **LEFT)
