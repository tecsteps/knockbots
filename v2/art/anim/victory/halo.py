"""Halo's ten victory moves: no wasted path, every gesture ends dead still, and the floor is for others.
See v2/docs/VICTORY.md. Wings and ring are keyed in WINGS and RING."""
import layers
own = layers.own('halo/own.py')                             # her stance first
from base import *                                          # noqa: E402,F403
import numpy as np                                          # noqa: E402

TABLE = dict(ascend=dict(mood='big', without='cd', more=dict(p=4)), curtain=dict(mood='big'), halospin=dict(mood='big', without='bh'), featheraway=dict(mood='medium', without='ab'), thirdleft=dict(mood='medium', without='ab', more=dict(c=5)),
             twofingers=dict(mood='medium', without='b'), noground=dict(mood='medium', without='cd'), clean=dict(mood='small', without='b', more=dict(p=3)), endstill=dict(mood='small', more=dict(t=6)), onefoot=dict(mood='small', weight=.6, more=dict(c=7)))
CAMERA = dict(ascend=[(0, 6, 4.8, 1.24, .95, 0), (34, 6, 5.0, 1.28, .95, 0), (66, 2, 5.7, 1.86, .80, 0), (104, -4, 5.8, 1.84, .70, 0)], curtain=[(0, 0, 4.8, 1.16, 1.1, 0), (46, 0, 4.8, 1.16, 1.1, 0), (66, 0, 4.6, 1.38, 1.2, 0), (92, 0, 4.6, 1.38, 1.2, 0), (112, 0, 4.9, 1.30, 1.1, 0)],
              halospin=[(0, 0, 4.4, 1.30, 1.2, 0), (24, 0, 3.7, 1.52, 1.35, 0), (110, 0, 3.7, 1.52, 1.35, 0), (128, 4, 4.0, 1.46, 1.25, 0)], featheraway=[(0, 0, 4.6, 1.22, 1.15, 0), (30, 0, 4.1, 1.38, 1.3, -.12), (68, 0, 4.1, 1.50, 1.3, -.18), (106, 0, 4.4, 1.04, 1.0, -.10)],
              thirdleft=[(0, 0, 4.6, 1.22, 1.15, 0), (28, 4, 3.8, 1.34, 1.3, 0), (74, 4, 3.8, 1.34, 1.3, 0), (92, 0, 4.3, 1.26, 1.2, 0)], twofingers=[(0, 4, 4.6, 1.20, 1.15, 0), (52, 10, 4.9, 1.16, 1.1, .15), (90, 6, 4.4, 1.24, 1.15, 0)],
              noground=[(0, 0, 4.8, 1.16, 1.0, 0), (24, 0, 4.9, 1.20, .8, 0), (62, -6, 5.1, 1.36, .62, 0), (76, -6, 5.1, 1.36, .62, 0), (92, -2, 5.4, 1.44, .75, 0)], clean=[(0, 0, 4.4, 1.26, 1.2, 0), (34, 4, 3.6, 1.40, 1.32, 0)],
              endstill=[(0, 0, 4.7, 1.22, 1.1, 0), (40, 0, 4.5, 1.26, 1.05, 0), (66, 0, 3.8, 1.36, 1.15, 0)], onefoot=[(0, 0, 4.8, 1.18, 1.0, 0), (46, 0, 4.6, 1.18, 1.0, 0), (96, 4, 4.3, 1.20, 1.0, 0)])
CAMERA['curtain'] += [(172, -42, 4.9, 1.3, 1.5, 0)]      # the last look: round to the side where the face is free
W0 = (0, -.10)
WINGS = dict(ascend=[W0, (22, -.35), (38, -.95), (54, .30), (70, .50), (104, 1), (135, 1)], halospin=[W0, (24, -.45), (132, -.45)],
             curtain=dict(L=[(0, -.10, 22), (14, -.3, 26), (22, .45, 84), (34, .75, 150), (45, .80, 224), (62, .80, 224), (72, .80, 186), (84, .80, 186), (90, .80, 224), (120, .80, 224)], R=[(0, -.10, 22), (14, -.3, 26), (22, .45, 84), (36, .75, 150), (48, .80, 226), (120, .80, 226)]),
             featheraway=dict(L=[W0, (24, -.7), (114, -.7)], R=[W0, (12, -.2), (28, .55, 84), (62, .55, 84), (80, -.8), (114, -.8)]), thirdleft=dict(L=[W0, (12, -.2), (28, .62, 86), (76, .62, 86), (92, .35, 84), (108, .35, 84)], R=[W0, (24, -.7), (74, -.7), (84, .3, 90), (92, .5, 140), (108, .5, 140)]),
             twofingers=[W0, (34, .1), (50, .30), (72, -.95), (90, -1)], noground=[W0, (22, -.7), (34, .7), (50, .45), (66, .15), (76, .1), (84, .95), (98, .45), (114, .45)], clean=[W0, (30, -.8), (72, -.8)],
             endstill=[W0, (22, .35), (34, .95), (36, 1), (66, 1)], onefoot=[W0, (12, -.7), (24, .6), (36, .5), (40, -.4), (47, .95), (62, .55), (76, .40), (96, .40)])
RING = dict(halospin=[(0, 0, 0), (20, 0, 0), (32, 20, 22), (44, 150, 27), (74, 1230, 26), (90, 1530, 15), (98, 1556, 0), (102, 1560, 0), (132, 1560, 0)],
            thirdleft=[(0, 0, 0), (58, 12, 0), (62, 12, 5), (74, 12, 5), (90, 0, 0), (108, 0, 0)], endstill=[(0, 0, 0), (34, 116, 0), (36, 120, 0), (66, 120, 0)], onefoot=[(0, 0, 0), (32, 40, 0), (38, 44, 10), (46, 100, -6), (60, 120, 0), (96, 120, 0)])
_T = [('toe_L', .05, 0, -.10, 0, 1, 0), ('toe_R', .05, 0, .10, 0, 1, 0)]
AIR = dict(ascend=[('stamp', 45, 46, 0, 1.2, *q) for q in _T], noground=[('stamp', 33, 34, 0, .7, *q) for q in _T] + [('stamp', 73, 74, 0, .15, *_T[0]), ('stamp', 80, 81, 0, .5, *_T[0])], endstill=[('stamp', 34, 35, 0, .9, *q) for q in _T], onefoot=[('stamp', 21, 22, 0, .6, *_T[0]), ('stamp', 45, 46, 0, .7, *_T[0])])
BONES = {}


def extra(eye):
    return []


def post(glb):
    """Wings and ring, then the plucked feather, which leaves the body for good."""
    layers.halo(glb, WINGS, RING); c, s = solved('featheraway'); C = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0.]]); h = S.RIG.i['hand_R']; H = s['X'][:, h] @ C.T; keep = {}
    a, b, z = 44, 66, 106                                     # plucked, let go, on the floor

    def way(f, X, R):
        if f == a - 4: keep['R'] = R
        if f < a - 4: return X, R
        up = turn((0, 1, 0), -20) @ turn((1, 0, 0), 8); u = min(1, (f - a + 4) / 12); u = u * u * (3 - 2 * u); held = lerp_rot(keep['R'], up, u)      # held by its quill
        if f <= b:
            p = H[f] + np.array((0, .03, .05)); g = min(1, (f - a + 4) / 5); keep['p'] = X * (1 - g) + p * g; return keep['p'], held
        t = min(f, z) - b; w = t / (z - b); y0 = keep['p'][1]; y = y0 + (.030 - y0) * w; k = math.sin(w * 12.5) * (1 - w * .7); x = keep['p'][0] - .20 * k; q = keep['p'][2] + .22 * w     # sails down beside her in wide arcs, its face to the camera until it lies
        l = max(0, (w - .84) / .16); flat = turn((0, 0, 1), -52 * math.cos(w * 12.5) * (1 - w * .5) * min(1, w * 6) * (1 - l)) @ turn((0, 1, 0), -20) @ turn((1, 0, 0), 8 - 98 * l); return np.array((x, y, q)), flat
    CH = solved('curtain')[1]['X']; U = [S.RIG.i['upperarm_' + q] for q in 'LR']; BONES['curtain'] = []
    for q, o in (('L', 1), ('R', -1)):                      # a curtain hangs in front: the wings leave the back and close before her
        def front_of(f, X, R, q=q, o=o):
            u = max(0, min(1, (f - 18) / 20)); u = u * u * (3 - 2 * u); L = CH[min(f, len(CH) - 1), U[0]] - CH[min(f, len(CH) - 1), U[1]]; L[2] = 0; L = L / np.linalg.norm(L); F = np.array((L[1], -L[0], 0)); return X + C @ (F * (.32 if o > 0 else .38) + L * o * .27) * u, R
        for b_ in ['x_wing_' + q] + [f'x_feather_{i:02d}_{q}' for i in range(1, 7)]: BONES['curtain'] += layers.loose(glb, 'curtain', b_, front_of)
    BONES['featheraway'] = layers.loose(glb, 'featheraway', 'x_feather_03_R', way)


def turn(axis, deg):
    a = math.radians(deg); x, y, z = axis; K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0.]]); return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * (K @ K)


def lerp_rot(A, B, u):
    U, _, V = np.linalg.svd(A * (1 - u) + B * u); D = np.diag((1, 1, np.linalg.det(U @ V))); return U @ D @ V


OPENH = dict(gL=.06, gR=.06, tL=-60, tR=-60, bL=(-14, 0), bR=(-14, 0))
SIDE = dict(hL=(.085, .36, -.49, 1), hR=(.06, .37, -.495, 1), eL=(-.8, .8, -.3), eR=(-.8, .8, -.3), tL=0, tR=0, bL=(-6, 0), bR=(-6, 0), gL=.18, gR=.18, uL=(-3, -4), uR=(-3, -4))
LEFT, RIGHT = [{k: v for k, v in SIDE.items() if k[-1] == q} for q in 'LR']
STAND = dict(hip=(.01, -.01, .010), pel=(-58, -2, 1), chest=(-62, -6, 2), head=(-70, -8, 0)); LEG = dict(L=(.030, .0, -.900, 66), R=(-.045, .0, -.870, 76))


def face_us(c, f=8, x=.12, y=-.10, wL=-34, wR=-74):
    """Two small steps on the balls of the feet."""
    c.k(f + 2, hip=(.0, -.01, -.012), pel=(-44, -2, 0)); c.step('R', f, f + 9, x=y, y=-.080, yaw=wR, ref=0, lift=.035, heel=30, land='ball', peel=44); c.step('L', f + 11, f + 19, x=x, y=.02, yaw=wL, ref=0, lift=.035, heel=20, land='ball', peel=40); c.k(f + 8, chest=(-50, -5, 0)); c.k(f + 22, hip=STAND['hip'], pel=STAND['pel'])


def rise(c, f, h, end, legs=LEG, x=.02, dip=.06, yaw=-60):
    """Leaves the floor at f and hangs h above it from f + 22 to the end."""
    c.k(f - 8, hip=(x, .0, -dip)); c.k(f + 8, hip=(x, .0, h * .55)); c.k(f + 20, hip=(x, .0, h * 1.03)); c.k(f + 27, hip=(x, .0, h)); c.k(end, hip=(x, .0, h))
    for s, t in (('L', f + 1), ('R', f - 2)):
        c.hold(s, f - 9); c.hold(s, t, heel=60); q = c.last(s, t)[1]; c.fk(s, t + 12, q[0], q[1], SOLE + h * .5, yaw, 66); c.fk(s, end, q[0], q[1], SOLE + h, yaw, 66); c.k(0, **{'kf' + s: 0}); c.k(t, **{'kf' + s: 0}); c.k(t + 12, **{'kf' + s: 1}); c.k(end, **{'kf' + s: 1})
        for k in (0, f, f + 14, end): c.legkey(s, k, *legs[s])


@move('ascend', 135, hold=(.5, 120, []))
def ascend(c):
    """Rises a man's height, opens the wings one feather after the other and turns her back to all of it."""
    c.k(12, head=(-8, 15, 0)); c.k(28, head=(-6, 20, 0), chest=(-30, 0, 0), pel=(-34, 0, 0), hip=(.0, -.01, .0), hL=STANCE['hL'], hR=STANCE['hR']); c.event(36, 'thrust', .7)
    c.k(36, chest=(-28, 6, 0), pel=(-34, 4, 0), hL=(.24, .32, -.46, 1), hR=(.14, .36, -.47, 1), gL=.1, gR=.1); c.k(40, head=(-8, 4, 0)); rise(c, 44, .78, 135, x=.0, dip=.085)
    A = dict(hL=(.02, .56, -.30, 1), hR=(.02, .56, -.30, 1), eL=(-.6, .8, -.6), eR=(-.6, .8, -.6), tL=-70, tR=-70, bL=(-20, 0), bR=(-20, 0), gL=.05, gR=.05, uL=(-10, 4), uR=(-10, 4))
    c.k(54, chest=(-20, -10, 0), pel=(-22, -4, 0), hL=(.14, .50, -.28, 1), hR=(.10, .52, -.28, 1)); c.k(64, head=(-6, 6, 0)); c.k(80, head=(34, -4, 0)); c.k(74, pel=(14, -4, 0)); c.k(77, chest=(10, -10, 0)); c.k(84, **A); c.event(66, 'feathers', .8)
    E = dict(pel=(84, -3, 0), chest=(88, -9, 0), head=(92, -13, 0)); c.k(100, pel=E['pel']); c.k(104, chest=E['chest']); c.k(110, head=E['head']); c.k(135, **E, **A)


@move('curtain', 120, hold=(.3, 120, []))
def curtain(c):
    """Folds both wings in front of herself like a curtain. Opens them a crack: still there. Shuts them again."""
    face_us(c, 4); c.k(22, chest=(-66, -5, 0), head=(-66, 4, 0)); c.k(28, hL=(.12, .44, -.36, 1), hR=(.12, .44, -.36, 1), eL=(-.6, .8, -.4), eR=(-.6, .8, -.4), tL=-40, tR=-40, gL=.05, gR=.05); H = dict(hL=(.30, .20, -.34, 1), hR=(.30, .20, -.37, 1), eL=(-.3, 1, -.7), eR=(-.3, 1, -.7), tL=20, tR=20, gL=.1, gR=.1, bL=(10, 0), bR=(10, 0)); c.k(44, **H); c.event(44, 'fan_shut', .8)
    c.k(48, head=(-74, 0, 0)); c.k(66, head=(-74, 0, 0)); c.k(73, 'hit', head=(-34, 14, 4)); c.k(86, head=(-34, 14, 4)); c.event(70, 'fan_open', .4); c.event(89, 'fan_shut', .8); c.k(93, 'hit', head=(-78, -8, 0))
    c.k(66, hL=(.30, .20, -.34, 1), hR=(.30, .20, -.37, 1)); c.k(73, hL=(.33, .25, -.30, 1)); c.k(86, hL=(.33, .25, -.30, 1)); c.k(91, hL=(.30, .20, -.34, 1)); E = {**STAND, 'chest': (-70, -5, 0), 'head': (-78, -8, 0)}; c.k(100, **E); c.k(120, **E, **H)


@move('halospin', 132, hold=(.3, 120, []))
def halospin(c):
    """The ring tilts, spins up; one finger lifts it and sets it exactly level. The finger stays there."""
    face_us(c, 2); c.k(24, chest=(-68, -4, 0), head=(-70, -6, 0), **LEFT); c.k(30, head=(-70, -22, -6)); c.event(28, 'ring_tilt', .5); c.event(40, 'ring_spin', .8)
    c.point = {'R': [(30, 0), (38, 1), (132, 1)]}; U = dict(eR=(.1, 1, .1), tR=-10, gR=.9, uR=(2, 14)); c.k(36, hR=(.26, .50, .02, 1), eR=(-.2, 1, -.4)); c.k(48, hR=(-.20, .22, .30, 1), **U); c.k(52, chest=(-72, -7, 5), hip=(.01, .0, .016)); c.k(80, hR=(-.20, .22, .30, 1), chest=(-72, -7, 5), head=(-70, -24, -8))
    c.k(88, hR=(-.21, .22, .33, 1)); c.k(98, hR=(-.25, .215, .265, 1), head=(-72, -20, -5)); c.k(101, 'hit', hR=(-.25, .215, .27, 1)); c.event(100, 'ring_set', .7); c.k(114, head=(-78, -8, 0)); E = {**STAND, 'chest': (-72, -7, 4), 'head': (-78, -8, 0)}; c.k(118, **E)
    c.k(132, **E, hR=(-.25, .215, .27, 1), **U)


@move('featheraway', 114, hold=(.3, 120, []))
def featheraway(c):
    """Finds one bent feather, plucks it, holds it out, lets go, and looks away before it lands."""
    face_us(c, 2); c.k(24, head=(-128, 6, -4), chest=(-68, -4, -3)); c.k(30, **LEFT); c.k(28, hR=(.20, .50, -.24, 1), eR=(-.2, 1, -.5), gR=.2, tR=-20)
    c.k(38, hR=(-.04, .52, -.06, 1), eR=(-.3, 1, -.2), gR=.10, tR=-50, uR=(-8, 8)); c.k(42, head=(-130, 4, -6), hR=(-.05, .52, -.05, 1), gR=.8); c.k(45, 'hit', hR=(.12, .60, .0, 1)); c.event(43, 'snap', .7)
    c.k(54, head=(-106, 4, 0)); c.k(55, 'hit', hR=(.24, .62, .12, 1), eR=(-.1, 1, -.5), tR=-30, gR=.8, uR=(2, 12), chest=(-62, -8, 5)); c.k(64, hR=(.24, .62, .12, 1), gR=.8, head=(-106, -4, 6)); c.k(67, 'hit', hR=(.23, .64, .16, 1), gR=.0); c.k(76, hR=(.23, .63, .13, 1), gR=.02); c.k(78, head=(-104, 8, 6)); c.k(86, 'hit', head=(-48, -10, 0)); c.event(66, 'let_go', .3)
    c.k(94, **{**RIGHT, 'hR': (.14, .48, -.36, 1)}); E = {**STAND, 'chest': (-62, -6, 0), 'head': (-44, -12, 0)}; c.k(102, hR=SIDE['hR'], **E); c.k(114, **E, **SIDE)


@move('thirdleft', 108, hold=(.3, 120, []))
def thirdleft(c):
    """The same inspection on the left wing. It is bent. The other wing covers it. You saw nothing."""
    face_us(c, 2, wL=-46, wR=-96); c.k(24, chest=(-78, -4, 3), pel=(-68, -2, 0), head=(-22, 6, 4)); c.k(30, **RIGHT); T_ = dict(eL=(-.2, 1, -.4), gL=.45, tL=-30, uL=(-2, 8)); c.point = {'L': [(24, 0), (32, 1), (74, 1), (80, 0)]}
    for i, f in enumerate((34, 43, 53)):                     # one, two, three
        c.k(f, hL=(.10 - .02 * i, .60, .16 - .11 * i, 1), **T_); c.k(f + 5, hL=(.10 - .02 * i, .60, .15 - .11 * i, 1)); c.k(f, head=(-22 + 2 * i, -4 + 6 * i, 4)); c.event(f, 'feather_tick', .3)
    c.k(60, 'hit', head=(-20, 12, 10), hL=(.09, .57, -.06, 1)); c.event(59, 'waver', .5); c.k(72, head=(-20, 12, 10), hL=(.09, .57, -.06, 1)); c.k(76, 'hit', head=(-84, -3, 0)); c.k(84, chest=(-84, -5, 0)); c.k(82, hL=(.14, .46, -.34, 1)); c.event(86, 'fan_shut', .6)
    E = dict(hip=STAND['hip'], pel=(-70, -2, 0), chest=(-84, -6, 0), head=(-88, -8, 0)); c.k(92, **E, **LEFT); c.k(108, **E, **SIDE)


@move('twofingers', 90, hold=(.3, 120, [(30, 0, 0, 0), (44, 46, 8, 0), (74, 46, 8, 0), (90, 0, 0, 0)]))
def twofingers(c):
    """Brushes the loser out of the picture with two fingers, from across the stage. The place looks better."""
    face_us(c, 2, wL=-20, wR=-62); c.k(20, head=(-12, 13, 0), chest=(-44, -4, 0), pel=(-42, -2, 0)); c.k(28, **LEFT); c.k(34, hR=(.36, .26, -.12, 1), eR=(-.3, 1, -.5), gR=.35, tR=10, bR=(20, 0)); c.k(42, hR=(.46, .10, .02, 1), eR=(-.1, 1, -.4), bR=(34, 0), tR=30, gR=.30, chest=(-36, -5, 2)); c.k(44, head=(-10, 13, 0))
    c.k(48, 'hit', hR=(.56, .36, .03, 1), bR=(-34, 0), tR=10, gR=.12, uR=(8, 4)); c.k(49, chest=(-44, -5, 0)); c.event(47, 'brush', .8); c.k(60, hR=(.54, .38, .0, 1), bR=(-28, 0)); c.k(56, head=(-10, 13, 0)); c.k(62, head=(-10, 14, 6)); c.k(74, head=(-10, 13, 6))
    E = {**STAND, 'pel': (-52, -2, 0), 'chest': (-58, -6, 0), 'head': (-66, -8, 0)}; c.k(80, **E, **RIGHT); c.k(90, **E, **SIDE)


@move('noground', 114, hold=(1.0, 120, []))
def noground(c):
    """Lets herself down, tests the floor with a toe, thinks better of it and hangs above it again."""
    face_us(c, 2, x=.06, y=-.06, wL=-56, wR=-66); c.k(22, chest=(-64, -5, 0), head=(-66, -4, 0), **SIDE); rise(c, 32, .24, 114, x=.0, dip=.05); A = dict(hL=(.10, .50, -.38, 1), hR=(.08, .51, -.38, 1), eL=(-.6, .8, -.5), eR=(-.6, .8, -.5), **OPENH); c.k(42, **A)
    c.k(56, head=(-58, 20, 5)); c.k(62, hip=(.0, .0, .115)); c.k(70, hip=(.0, .0, .062)); c.k(76, hip=(.0, .0, .060)); c.k(80, hip=(.0, .0, .085)); c.k(94, hip=(.0, .0, .265)); c.k(104, hip=(.0, .0, .24))
    for f, x, z, p in ((60, .10, -.88, 62), (70, .12, -.915, 62), (76, .12, -.905, 62), (82, .05, -.78, 40), (96, .03, -.90, 62)): c.legkey('L', f, x, .0, z, p)
    for f, x, z in ((60, -.10, -.76), (76, -.10, -.75), (96, -.045, -.87)): c.legkey('R', f, x, .0, z, 78)
    c.event(72, 'toe', .3); c.k(74, head=(-58, 22, 5)); c.k(80, 'hit', hL=(.16, .56, -.26, 1), hR=(.14, .57, -.26, 1), chest=(-64, -9, 0)); c.event(79, 'thrust', .6); c.k(92, head=(-72, -8, 0)); E = dict(pel=(-60, -3, 0), chest=(-66, -7, 0), head=(-74, -10, 0)); c.k(98, **E, **A); c.k(114, **E, **A)


@move('clean', 72, hold=(.3, 120, []))
def clean(c):
    """Turns one hand over, looks at the knuckles, blows once. Nothing was on them."""
    face_us(c, 2, wL=-40, wR=-80); c.k(20, chest=(-66, -5, 0), **LEFT); K_ = dict(eR=(-.4, 1, -.6), gR=.22, uR=(4, 2)); c.k(24, hR=(.36, .46, -.06, 1), tR=-60, bR=(-10, 0), **K_); c.k(26, head=(-108, 6, 4)); c.k(33, 'hit', hR=(.36, .46, .02, 1), tR=70, bR=(-24, 0)); c.k(40, head=(-110, 7, 6))
    c.k(43, head=(-108, 2, 6)); c.k(46, 'hit', head=(-111, 10, 6)); c.event(45, 'breath', .5); c.k(52, head=(-110, 7, 6)); E = {**STAND, 'chest': (-66, -6, 0), 'head': (-76, -7, 0)}; c.k(62, **E); c.k(72, **E, hR=(.35, .47, -.01, 1), tR=62, bR=(-20, 0), **K_)


@move('endstill', 66, hold=(0, 120, []))
def endstill(c):
    """Half way through a gesture she stops, and does not move again."""
    face_us(c, 2); c.k(18, chest=(-60, -4, 0), head=(-58, 0, 0)); c.k(24, hL=(.24, .46, -.26, 1), hR=(.18, .42, -.36, 1), eL=(-.4, .9, -.5), eR=(-.5, .9, -.5), **OPENH); E = {**STAND, 'hip': (.0, .0, .018), 'chest': (-68, -9, -3), 'head': (-80, -9, 0)}; G = dict(hL=(.24, .60, .13, 1), hR=(.10, .48, -.32, 1), eL=(-.3, 1, -.5), eR=(-.6, .8, -.4), gL=.05, gR=.05, tL=-66, tR=-50, bL=(-26, 0), bR=(-14, 0))
    c.k(35, **E, **G); c.event(35, 'stop', 1); c.k(66, **E, **G)


@move('onefoot', 96, hold=(.4, 120, []))
def onefoot(c):
    """A thruster stutters, she comes down on one foot and holds it as if it had been meant."""
    face_us(c, 0, x=.02, y=-.04, wL=-58, wR=-70); c.k(18, chest=(-62, -5, 0), head=(-66, -6, 0), hip=(.0, .02, -.05)); c.k(27, hip=(.0, .02, .20)); c.k(32, hip=(.0, .02, .23)); c.k(36, hip=(.01, .02, .19)); c.k(39, hip=(-.01, .02, .21)); c.k(46, 'hit', hip=(.01, .045, -.045)); c.k(56, hip=(.01, .040, .012)); c.k(68, hip=(.01, .040, .004)); c.event(22, 'thrust', .6); c.event(35, 'stutter', .8)
    c.hold('L', 20, heel=50)
    for f, z, h in ((28, .20, 62), (38, .20, 62), (45, 0, 34), (49, 0, 14), (58, 0, 26), (96, 0, 26)): c.fk('L', f, .02, .035, SOLE + z, -58, h)
    p = c.last('R', 16)[1]; c.hold('R', 16, heel=50); c.fk('R', 28, p[0], p[1], SOLE + .3, -70, 70); c.fk('R', 96, p[0], p[1], SOLE + .3, -70, 70); c.k(0, kfR=0); c.k(16, kfR=0); c.k(26, kfR=1); c.k(96, kfR=1)
    for f, k in ((0, (-.03, .0, -.86, 74)), (28, (-.04, .0, -.84, 74)), (44, (.10, .02, -.70, 60)), (62, (.21, -.035, -.60, 62)), (96, (.21, -.035, -.60, 62))): c.legkey('R', f, *k)
    c.k(28, hL=(.14, .46, -.38, 1), hR=(.14, .46, -.38, 1), **OPENH); c.k(37, 'hit', chest=(-60, -4, -7), head=(-66, 0, 4)); c.k(41, 'hit', hL=(.10, .64, -.02, 1), hR=(.20, .60, -.24, 1), eL=(-.3, 1, -.4), eR=(-.3, 1, -.4)); c.k(47, chest=(-64, 4, 5), head=(-66, 4, -3)); A = dict(hL=(.18, .58, .10, 1), hR=(.06, .48, -.36, 1), eL=(-.3, 1, -.5), eR=(-.6, .8, -.4), gL=.05, gR=.08, tL=-66, tR=-50, bL=(-26, 0), bR=(-12, 0))
    E = dict(hip=(.01, .040, .004), pel=(-64, -3, 0), chest=(-68, -7, 0), head=(-78, -9, 0)); c.k(62, chest=E['chest'], pel=E['pel'], hL=(.17, .57, .08, 1)); c.k(70, hR=A['hR']); c.k(74, head=E['head']); c.k(80, 'hit', **A); c.k(96, **E, **A)
