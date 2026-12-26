"""Echo's ten victory moves: two springs that want somebody to play with. Everything goes in threes, and the ears tell the truth.
See v2/docs/VICTORY.md. Ears and lids are keyed in EARS; heel springs and latches follow the boots."""
import layers
own = layers.own('echo/own.py')                             # her stance first
from base import *                                          # noqa: E402,F403
import numpy as np                                          # noqa: E402

TABLE = dict(threehops=dict(mood='big', without='cd'), flip=dict(mood='big', without='cd', more=dict(p=4)), airguitar=dict(mood='big', without='ab'), again=dict(mood='medium'), copycat=dict(mood='medium', without='ab'), eartrouble=dict(mood='medium', without='abh'),
             highfive=dict(mood='medium', without='ab', more=dict(w=5)), footforgotten=dict(mood='small', without='cd'), listenout=dict(mood='small', more=dict(t=6)), halfhop=dict(mood='small', more=dict(c=6)))
CAMERA = dict(threehops=[(0, 0, 5.0, 1.24, 1.0, 0), (44, 0, 5.6, 1.44, .9, -.10), (76, 0, 5.6, 1.40, .9, -.25), (100, 0, 4.8, 1.26, 1.05, 0)], flip=[(0, 0, 5.6, 1.34, .9, 0), (44, 0, 5.4, 1.30, .95, 0), (60, 0, 4.8, 1.20, 1.0, 0), (92, 0, 4.8, 1.14, .95, 0), (112, 0, 4.4, .88, .85, 0)],
              airguitar=[(0, 0, 4.7, 1.16, 1.1, 0), (24, 0, 4.5, 1.12, 1.1, 0), (76, 0, 4.2, 1.14, 1.1, 0), (92, 0, 4.7, 1.26, 1.1, 0)], again=[(0, 0, 5.2, 1.36, 1.0, 0), (48, 0, 5.2, 1.36, 1.0, 0), (72, 10, 4.7, 1.28, 1.1, .06)],
              copycat=[(0, 0, 4.7, 1.26, 1.1, 0), (84, 0, 4.7, 1.26, 1.1, 0), (100, 0, 4.4, 1.20, 1.1, 0)], eartrouble=[(0, 0, 4.7, 1.32, 1.2, 0), (24, 0, 3.7, 1.52, 1.4, 0), (66, 0, 3.7, 1.52, 1.4, 0), (80, 0, 4.7, 1.34, 1.15, 0)],
              highfive=[(0, 8, 5.0, 1.30, 1.05, .05), (76, 8, 5.0, 1.30, 1.05, .05), (96, 0, 4.7, 1.30, 1.1, 0)], footforgotten=[(0, 0, 4.7, 1.24, 1.05, 0)], listenout=[(0, 0, 4.7, 1.26, 1.1, 0), (60, 0, 4.2, 1.34, 1.2, 0)], halfhop=[(0, 0, 4.7, 1.24, 1.0, 0), (54, 0, 4.3, 1.30, 1.15, 0)])
UP, REST, BACK, SAD, FLOP = (34, -8, -4), (8, 6, 8), (30, 40, 26), (20, 46, 52), (14, 30, 96)
EARS = dict(threehops=dict(L=[(0, *REST), (18, *BACK), (28, *UP), (38, *BACK), (50, *UP), (60, *BACK), (74, 14, -14, -18), (80, 14, 30, 46), (100, *UP)]), flip=dict(L=[(0, *REST), (16, *BACK), (30, 30, 50, 24), (38, 20, 20, 24), (46, 42, -14, -10), (86, 40, -12, -8), (96, *BACK), (106, 14, -16, -20), (111, 14, 36, 60), (124, *SAD)], R=[(0, *REST), (16, *BACK), (30, 30, 52, 26), (39, 20, 24, 28), (47, 42, -14, -10), (86, 40, -12, -8), (96, *BACK), (106, 14, -16, -20), (112, 14, 36, 60), (124, *UP)]),
            airguitar=dict(L=[(0, *REST), (20, 20, 20, 24), *[(24 + 8 * i, 20, 20 + (14 if i % 2 else -10), 24 + (16 if i % 2 else -14)) for i in range(7)], (84, 34, 30, 20), (90, *UP)], lid=[(0, 0), (20, 0), (26, 38), (80, 38), (84, 0)]),
            again=dict(L=[(0, *REST), (14, *BACK), (24, 14, -14, -16), (34, *BACK), (44, *UP), (84, *UP), (96, *SAD)], R=[(0, *REST), (14, *BACK), (25, 14, -14, -16), (34, *BACK), (45, *UP), (98, *UP), (112, *SAD)], lid=[(0, 0), (88, 0), (110, 12)]),
            copycat=dict(L=[(0, *REST), (24, *UP), (50, *UP), (58, 34, 4, 10), (80, 34, -10, -6), (86, 14, 40, 60), (96, *BACK), (106, *UP)], lid=[(0, 0), (24, 6), (34, 30), (48, 30), (52, 6), (62, 34), (80, 38), (85, 0), (94, 0), (98, 26), (120, 26)]),
            eartrouble=dict(L=[(0, *REST), (6, 14, 30, 60), (12, *FLOP), (28, *FLOP), (31, 14, 12, 66), (36, *FLOP), (42, 14, 8, 60), (47, *FLOP), (56, 24, -4, 4), (62, 24, -4, 4), (67, *FLOP), (78, *FLOP), (82, 34, -20, -30), (86, 34, 4, 10), (90, *UP), (102, *UP)], R=[(0, *REST), (14, *UP), (66, *UP), (72, 24, 20, 20), (82, 24, 20, 20), (90, *UP)], lid=[(0, 0), (18, 14), (62, 14), (68, 26), (78, 26), (81, 0)]),
            highfive=dict(L=[(0, *REST), (24, *UP), (56, *UP), (66, 20, 24, 30), (76, 20, 24, 30), (82, *BACK), (90, *UP)], R=[(0, *REST), (24, *UP), (48, *UP), (58, 20, 30, 44), (74, 20, 30, 44), (82, *BACK), (91, *UP)]),
            footforgotten=dict(L=[(0, *REST), (24, *UP), (50, 44, -6, 0), (58, *BACK), (70, *BACK), (84, *SAD)], R=[(0, *REST), (28, 0, 10, 14), (46, 0, 10, 14), (52, *UP), (58, *BACK), (84, *REST)]),
            listenout=dict(L=[(0, *REST), (14, *UP), (28, 0, -10, -6), (42, 0, -10, -6), (54, 45, -10, -6), (68, 45, -10, -6), (76, *SAD), (82, *UP), (90, *UP), (102, *SAD)], R=[(0, *REST), (14, *UP), (28, 45, -10, -6), (42, 45, -10, -6), (54, 0, -10, -6), (68, 0, -10, -6), (78, *SAD), (83, *UP), (102, *UP)]),
            halfhop=dict(L=[(0, *REST), (16, *BACK), (24, *UP), (34, 14, 40, 60), (44, *UP), (54, *UP), (60, 20, 24, 30), (84, 20, 20, 26)], lid=[(0, 0), (54, 0), (60, 28), (84, 26)]))
_T = [('toe_L', .05, 0, -.13, 0, 1, 0), ('toe_R', .05, 0, .13, 0, 1, 0)]; land = lambda f, v: [('stamp', f, f + 1, 0, v, *q) for q in _T]
AIR = dict(threehops=land(27, .2) + land(43, .4) + land(67, .9) + land(94, .3), flip=land(38, .8) + [('stamp', 109, 110, 0, .9, 'hips', -.1, 0, 0, 0, 1, 0)], again=land(26, .4) + land(44, .4), eartrouble=land(82, .4), highfive=land(94, .3), halfhop=land(27, .15))


def extra(eye):
    return []


def post(glb):
    layers.echo(glb, EARS)


bounce, arc = own.bounce, own.arc
LOOSE = dict(hL=(.16, .40, -.44, 1), hR=(.14, .41, -.44, 1), eL=(-.5, .9, -.5), eR=(-.5, .9, -.5), tL=10, tR=10, bL=(0, 0), bR=(0, 0), gL=.4, gR=.4, uL=(2, 0), uR=(2, 0))
LEFT, RIGHT = [{k: v for k, v in LOOSE.items() if k[-1] == q} for q in 'LR']
STAND = dict(hip=(.0, -.01, -.045), pel=(-62, 1, 0), chest=(-66, 2, 0), head=(-66, -2, 0)); IN = dict(L=(.14, .0, -44, 6), R=(-.14, -.05, -88, 12))
TWO = dict(eL=(-.1, 1, -.1), eR=(-.1, 1, -.1), tL=70, tR=70, gL=.0, gR=.0, uL=(2, 20), uR=(2, 20))


def hops(c, J, b, f0, f1, dx=lambda f: 0., deep=.055):
    """The trunk on its springs from f0 to f1; J = [(take-off, landing, height)]."""
    y = bounce(J, c.n, deep); v = np.gradient(y)
    for f in range(f0, f1 + 1, 2):
        z = float(y[f]); c.k(f, hip=add(b['hip'], (dx(f), 0, z)), pel=add(b['pel'], (0, -30 * z, 0)), chest=add(b['chest'], (0, -34 * z + 190 * float(v[max(0, f - 3)]), 0)))


def boots(c, J, spots):
    """Both boots leave and meet the floor with every hop. spots: per hop dict(L=(x, y, yaw, heel), R=...)."""
    for (a, d, h), at in zip(J, spots):
        for s in 'LR':
            c.hold(s, a, heel=50); q = c.last(s, a)[1]; x, y, w, e = at[s]; c.fk(s, (a + d) / 2, (q[0] + x) / 2, (q[1] + y) / 2, SOLE + h * (1 if s == 'L' else .92), (q[3] + w) / 2, 62 if s == 'L' else 54); c.fk(s, d, x, y, SOLE, w, 24, m='hit'); c.hold(s, d + 4, heel=e)
        c.event(a, 'spring', min(1, .35 + 1.6 * h)).event(d, 'land', min(1, .3 + 1.6 * h))


shift = lambda at, x: {s: (v[0] + x, *v[1:]) for s, v in at.items()}


@move('threehops', 122, hold=(1.2, 40, [(20, 0, 0, 0), (30, 56, 6, 8), (60, 56, 6, 8), (74, 0, 0, 0)]))
def threehops(c):
    """One. Two. Three, much too high, with a clap over her head, and lands far too much to the side. Hops back into the picture: ta-da."""
    J = [(15, 27, .10), (31, 43, .18), (48, 67, .40), (83, 94, .10)]; dx = lambda f: float(-.52 * S.smooth((f - 48) / 19) + .52 * S.smooth((f - 83) / 11)); hops(c, J, STAND, 10, 122, dx, .065); boots(c, J, [IN, IN, shift(IN, -.52), IN]); c.k(8, hip=(.0, -.01, -.10), pel=(-48, 4, 0))
    for a, m_, d, o, h in ((13, 21, 27, .44, -.10), (30, 37, 43, .50, .18)): c.k(a, **LOOSE); c.k(m_, hL=(.20, o, h, 1), hR=(.20, o, h, 1), eL=(-.3, 1, -.4), eR=(-.3, 1, -.4)); c.k(d, hL=(.24, .42, -.34, 1), hR=(.24, .42, -.34, 1))
    c.k(47, hL=(.10, .50, -.40, 1), hR=(.10, .50, -.40, 1)); c.k(54, hL=(.18, .46, .34, 1), hR=(.18, .46, .34, 1), **TWO); c.k(58, 'hit', hL=(.20, .055, .53, 1), hR=(.20, .055, .53, 1)); c.event(58, 'clap', 1); c.k(61, hL=(.20, .16, .50, 1), hR=(.20, .16, .50, 1))
    c.k(18, head=(-60, 0, 6)); c.k(35, head=(-74, -2, -6)); c.k(56, head=(-66, -14, 0)); c.k(67, head=(-70, 12, 0)); W = dict(eL=(-.2, .9, -.3), eR=(-.2, .9, -.3), gL=.1, gR=.1, tL=0, tR=0)
    c.k(70, hL=(.10, .54, .34, 1), hR=(.30, .54, -.10, 1), **W); c.k(74, chest=(-66, -6, 22), pel=(-62, 0, 10), head=(-60, 4, 14)); c.k(76, hL=(.34, .54, -.06, 1), hR=(.10, .54, .36, 1)); c.k(80, chest=(-66, 6, -10), pel=(-62, 2, -4), hL=(.24, .48, -.20, 1), hR=(.24, .48, -.20, 1)); c.event(72, 'squeak', .7)
    H = dict(hL=(.14, .60, .24, 1), hR=(.14, .60, .24, 1), eL=(-.1, 1, -.4), eR=(-.1, 1, -.4), tL=-60, tR=-60, gL=.02, gR=.02, uL=(0, 14), uR=(0, 14)); c.k(90, head=(-66, 0, 0)); E = {**STAND, 'chest': (-66, -8, 0), 'head': (-66, -6, 10)}; c.k(100, 'hit', **H); c.event(100, 'tada', .6); c.k(110, **E); c.k(122, **E, **H)


@move('flip', 132, hold=(1.0, 40, [(20, 0, 0, 0), (32, 40, -4, 0), (56, 40, -4, 0), (70, 0, 0, 0)]))
def flip(c):
    """A perfect backflip. She cannot believe it, checks both boots, wants to show it again and lands on her seat."""
    T = -360; o = lambda v: (v[0], v[1] + T, v[2]); c.k(8, hip=(.0, -.01, -.13), pel=(-16, 10, 0), chest=(-14, 20, 0), head=(-10, 2, 0)); c.k(14, hip=(-.02, -.01, -.33), pel=(-14, 20, 0), chest=(-12, 40, 0), head=(-8, 6, 0), hL=(.02, .42, -.44, 1), hR=(.0, .42, -.44, 1), eL=(-.6, .8, -.4), eR=(-.6, .8, -.4))
    for f, x, h, p in ((18, .03, 1.12, -6), (22, .0, 1.52, -80), (26, -.05, 1.68, -170), (30, -.09, 1.60, -262), (34, -.12, 1.32, -330)): c.k(f, hip=(x, -.01, h - 1.085), pel=(-14, p, 0), chest=(-12, p + (-6 if f < 20 else 14), 0), head=(-8, p + (-14 if f < 20 else 10), 0))
    c.k(18, hL=(.20, .32, .46, 1), hR=(.20, .32, .46, 1), eL=(-.2, 1, -.2), eR=(-.2, 1, -.2), uL=(2, 18), uR=(2, 18), gL=.3, gR=.3); c.k(25, hL=(.34, .28, -.24, 1), hR=(.34, .28, -.24, 1), uL=(6, 0), uR=(6, 0)); c.k(33, hL=(.20, .54, .10, 1), hR=(.20, .54, .10, 1)); c.event(15, 'spring', 1).event(38, 'land', 1)
    c.k(38, hip=(-.12, -.01, -.14), pel=o((-24, 8, 0)), chest=o((-26, 20, 0)), head=o((-22, 10, 0))); c.k(41, hip=(-.12, -.01, -.30), pel=o((-34, 16, 0)), chest=o((-36, 36, 0)), hL=(.34, .50, .0, 1), hR=(.34, .50, .0, 1))
    c.k(50, hip=(-.12, -.01, -.03), pel=o((-60, -2, 0)), chest=o((-64, -10, 0)), head=o((-66, -8, 0))); V = dict(hL=(.14, .56, .40, 1), hR=(.14, .56, .40, 1), eL=(-.1, 1, -.1), eR=(-.1, 1, -.1), gL=.02, gR=.02, tL=-20, tR=-20, uL=(0, 18), uR=(0, 18)); c.k(50, 'hit', **V); c.event(50, 'tada', .7); c.k(56, head=o((-66, -8, 0)), **V)
    for s in 'LR':
        x, y, w, e = shift(IN, -.12)[s]; c.hold(s, 12, heel=20); c.hold(s, 15, heel=54); c.fk(s, 25, -.05, 0, 1.2, -14, 0); c.fk(s, 36, x, y, SOLE + .08, w, 24); c.fk(s, 38, x, y, SOLE, w, 18, m='hit'); c.hold(s, 42, heel=e)
        c.k(15, **{'kf' + s: 0}); c.k(18, **{'kf' + s: 1}); c.k(33, **{'kf' + s: 1}); c.k(37, **{'kf' + s: 0})
        for f, a, z, p in ((0, -.05, -.84, 50), (18, -.05, -.84, 56), (23, .24, -.42, 30), (29, .28, -.40, 30), (35, .10, -.74, 20)): c.legkey(s, f, a, .03, z, p)
    # did you see that? This boot? Or that one?
    A = dict(hL=(.26, .48, -.14, 1), hR=(.26, .48, -.14, 1), eL=(-.4, 1, -.5), eR=(-.4, 1, -.5), gL=.1, gR=.1, tL=0, tR=0, uL=(2, 2), uR=(2, 2)); c.k(62, **A)
    c.hold('L', 57); c.fk('L', 64, .12, -.16, SOLE + .30, -50, 6); c.fk('L', 69, .12, -.16, SOLE + .30, -50, -4); c.fk('L', 74, .02, .0, SOLE, -44, 8, m='hit'); c.hold('R', 73); c.fk('R', 80, -.30, -.20, SOLE + .30, -84, 6); c.fk('R', 85, -.30, -.20, SOLE + .30, -84, -4); c.fk('R', 90, -.26, -.05, SOLE, -88, 12, m='hit')
    c.k(64, hip=(-.20, -.01, -.06), head=o((-44, 32, 0)), chest=o((-60, 8, -6)), pel=o((-60, 2, -4))); c.k(70, head=o((-44, 32, 0))); c.k(80, hip=(-.03, -.01, -.06), head=o((-88, 32, 0)), chest=o((-66, 8, 6)), pel=o((-62, 2, 4))); c.k(86, head=o((-88, 32, 0))); c.event(66, 'boot_l', .3).event(82, 'boot_r', .3)
    # once more!
    c.k(92, hip=(-.12, -.02, -.10), pel=o((-70, 4, 0)), chest=o((-72, 4, 0)), head=o((-76, -4, 0))); c.k(96, hip=(-.12, -.02, -.28), pel=o((-74, 16, 0)), chest=o((-76, 34, 0)), hL=(.04, .44, -.40, 1), hR=(.04, .44, -.40, 1)); c.event(98, 'spring', .6)
    c.k(102, hip=(-.12, .06, .06), pel=o((-80, -30, 0)), chest=o((-80, -34, 0)), head=o((-80, -24, 0)), hL=(.16, .50, .40, 1), hR=(.16, .50, .40, 1)); c.k(109, 'hit', hip=(-.12, .20, -.97), pel=o((-80, -24, 0)), chest=o((-80, -10, 0)), head=o((-80, 8, 0))); c.event(109, 'bump', 1).event(107, 'squeak', .8)
    for s, x in (('L', .12), ('R', -.36)): w = -64 if s == 'L' else -98; c.hold(s, 98, heel=50); c.fk(s, 103, x, -.34, SOLE + .34, w, 0); c.fk(s, 109, x * 1.1, -.62, SOLE + .34, w, -40); c.fk(s, 115, x * 1.1, -.66, SOLE + .07, w, -44, m='hit'); c.hold(s, 132)
    E = dict(hip=(-.12, .20, -.985), pel=o((-80, -20, 0)), chest=o((-80, 4, 0)), head=o((-76, -2, 14))); H = dict(hL=(-.06, .48, -.58, 1), hR=(-.06, .48, -.58, 1), eL=(-.6, .9, .1), eR=(-.6, .9, .1), tL=60, tR=60, bL=(-40, 0), bR=(-40, 0), gL=.05, gR=.05, uL=(-4, 4), uR=(-4, 4)); c.k(113, chest=o((-80, 14, 0)), **H); c.k(122, **E); c.k(132, **E, **H)


@move('airguitar', 132, hold=(.6, 60, [(24, 0, 0, 0), (34, 34, 4, 0), (60, 34, 4, 0), (74, 0, 0, 0)]))
def airguitar(c):
    """Drums on her knees and on nothing, faster and faster, and one last cymbal that is not there. She stops it with two fingers. Tss."""
    J = [(5, 16, .05)]; hops(c, J, STAND, 2, 18); boots(c, J, [dict(L=(.24, .02, -38, 4), R=(-.24, -.02, -100, 4))]); B = dict(hip=(.0, -.01, -.30), pel=(-68, 18, 0), chest=(-70, 34, 0)); c.k(23, **B); c.k(20, eL=(-.2, 1, -.5), eR=(-.2, 1, -.5), gL=.85, gR=.85, tL=40, tR=40, uL=(4, 4), uR=(4, 4)); beat = [26, 33, 40, 46, 51, 55, 59, 62, 65, 68, 71, 74, 77]
    spot = [(.44, .26, -.36), (.44, .26, -.36), (.52, .30, .02), (.50, .10, -.04)]
    for i, f in enumerate(beat):                             # right, left, right ... the whole rabbit goes with it
        s, z = ('R', 'L') if i % 2 == 0 else ('L', 'R'); p = spot[i % 4]; k = min(5, f - (beat[i - 1] if i else 20)); c.k(f - k * .5, **{'h' + s: (p[0] - .06, p[1] + .06, p[2] + .24, 1)}); c.k(f, 'hit', **{'h' + s: (*p, 1)}); o = 1 if s == 'R' else -1
        c.k(f, hip=(.02 * o, -.01, -.32), chest=(-70 + 7 * o, 36, 5 * o), head=(-70 + 6 * o, 16 + (6 if i % 2 else -2), 8 * o)); c.event(f, 'rubber', .4 + .04 * i); c.k(f - k * .5, hip=(.0, -.01, -.27))
    for f in (26, 40, 51, 59, 65, 71, 77): c.hold('R', f - 3, heel=26); c.hold('R', f, heel=4)
    c.k(83, hL=(.30, .50, .30, 1), hR=(.20, .40, .56, 1), chest=(-60, -8, 4), hip=(.0, -.01, -.07), head=(-84, -10, 0), uL=(0, 12), uR=(0, 18)); c.k(87, 'hit', hR=(.30, .66, .20, 1), chest=(-88, 2, -6), head=(-104, -4, -4)); c.event(87, 'tss', 1); c.k(91, hR=(.28, .62, .34, 1), hL=(.16, .52, .0, 1))
    c.k(97, hR=(.28, .62, .34, 1)); c.k(103, 'hit', hR=(.32, .64, .20, 1), gR=.45, tR=30, bR=(0, 0)); c.event(103, 'choke', .7); E = dict(hip=(-.03, -.01, -.06), pel=(-68, 0, -3), chest=(-82, -4, -5), head=(-100, -4, -8)); H = dict(hL=(.06, .38, -.40, 1), eL=(-.6, 1, .1), tL=30, gL=.6, uL=(-4, 4), hR=(.32, .64, .20, 1), eR=(-.1, 1, -.5), gR=.45, tR=30, uR=(4, 12)); c.k(108, **E, **H); c.k(118, head=(-64, -6, 10)); c.k(132, **{**E, 'head': (-64, -6, 10)}, **H)


@move('again', 126, hold=(.5, 120, [(30, 0, 0, 0), (46, -58, -6, -6), (78, -58, -6, -6), (96, 0, 0, 0)]))
def again(c):
    """Jump, clap, jump, clap: again! She looks at the loser, both ears up. The ears sink, one at a time."""
    J = [(12, 26, .20), (31, 44, .16)]; hops(c, J, STAND, 8, 54, deep=.06); boots(c, J, [IN, IN]); c.k(8, **LOOSE); C1 = dict(hL=(.20, .055, .53, 1), hR=(.20, .055, .53, 1))
    c.k(15, hL=(.18, .44, .30, 1), hR=(.18, .44, .30, 1), **TWO); c.k(19, 'hit', **C1); c.k(23, hL=(.18, .40, .30, 1), hR=(.18, .40, .30, 1)); c.k(30, hL=(.16, .52, .0, 1), hR=(.16, .52, .0, 1)); c.k(34, hL=(.18, .42, .34, 1), hR=(.18, .42, .34, 1)); c.k(38, 'hit', **C1); c.event(19, 'clap', 1).event(38, 'clap', 1)
    c.k(18, head=(-60, -12, 8)); c.k(37, head=(-72, -12, -8)); c.k(46, hL=(.26, .12, .20, 1), hR=(.26, .12, .20, 1)); c.k(50, head=(-60, 0, 0)); c.k(56, 'hit', head=(-6, 12, 0)); c.event(56, 'silence', .8)
    A = dict(hip=(.05, -.02, -.10), pel=(-34, 8, 0), chest=(-22, 16, 0)); H = dict(hL=(.34, .06, -.10, 1), hR=(.34, .06, -.10, 1), eL=(-.3, 1, -.5), eR=(-.3, 1, -.5), tL=60, tR=60, gL=.1, gR=.1, uL=(8, 6), uR=(8, 6)); c.k(66, **A, **H, head=(-4, 12, 14)); c.k(86, **A, **H, head=(-4, 12, 14)); c.event(94, 'ear_sinks', .4).event(108, 'ear_sinks', .5)
    E = dict(hip=(.0, -.02, -.085), pel=(-42, 4, 0), chest=(-38, 22, 0), head=(-8, 24, 6)); L_ = dict(hL=(.30, .10, -.36, 1), hR=(.30, .10, -.36, 1), eL=(-.5, 1, -.4), eR=(-.5, 1, -.4), tL=40, tR=40, gL=.4, gR=.4, uL=(2, -8), uR=(2, -8)); c.k(114, **E, **L_); c.k(126, **E, **L_)


@move('copycat', 126, hold=(1.6, 24, [(30, 0, 0, 0), (44, 40, -6, 6), (70, 40, -6, 6), (88, 0, 0, 0)]))
def copycat(c):
    """Volt's great biceps pose, on arms like broom handles, trembling with effort. Then the air comes out and she cannot stop laughing."""
    J = [(5, 17, .06)]; hops(c, J, STAND, 2, 20); boots(c, J, [dict(L=(.22, .0, -40, 4), R=(-.22, -.05, -96, 6))]); c.k(18, hL=(.34, .20, -.24, 1), hR=(.34, .20, -.24, 1), chest=(-70, 18, 0)); one = dict(eL=(-.1, 1, -.30), eR=(-.1, 1, -.30), tL=-30, tR=-30, gL=1, gR=1, uL=(-4, 16), uR=(-4, 16))
    a = dict(hip=(-.06, -.02, -.050), pel=(-74, -4, -5), chest=(-86, -14, -8), head=(-122, -10, -8)); c.k(28, 'hit', **a, hL=(.08, .42, .24, 1), hR=(.08, .42, .24, 1), **one); c.event(28, 'strain', .8)
    two = dict(hip=(.06, -.02, -.12), pel=(-48, 0, 6), chest=(-40, -6, 14), head=(-20, -10, 10)); arm = dict(hR=(.14, .46, .30, 1), eR=(.30, 1, -.35), tR=-40, uR=(8, 14), hL=(.05, .36, -.38, 1), eL=(-.7, 1, .1), tL=30, uL=(-8, 4)); c.k(54, hL=(.30, .24, -.20, 1), hR=(.30, .24, -.20, 1), chest=(-60, 12, 0), hip=(.0, -.02, -.12)); c.k(62, 'hit', **two, **arm); c.event(62, 'strain', 1)
    for f in range(34, 50, 2): j = 1 if f % 4 else -1; k = (f - 32) / 18; c.k(f, hL=(.08, .42 + .012 * j * k, .24 + .035 * j * k, 1), hR=(.08, .42 - .012 * j * k, .24 - .035 * j * k, 1), chest=(-86 + 1.6 * j * k, -14, -8 + 1.4 * j * k))
    for f in range(68, 84, 2): j = 1 if f % 4 else -1; k = (f - 66) / 16; c.k(f, hR=(.14, .46, .30 + .045 * j * k, 1), chest=(-40 + 2 * j * k, -6, 14 + 1.6 * j * k), head=(-20 + 2.4 * j * k, -10, 10)); c.hold('R', f, heel=6 + 5 * k)
    c.k(89, 'hit', hip=(.0, -.02, -.20), pel=(-60, 20, 0), chest=(-62, 48, 0), head=(-60, 40, 0), hL=(.34, .34, -.46, 1), hR=(.34, .34, -.46, 1), gL=.3, gR=.3, uL=(4, -8), uR=(4, -8), eL=(-.4, 1, -.4), eR=(-.4, 1, -.4)); c.event(85, 'air_out', 1); c.k(94, chest=(-62, 46, 0), head=(-60, 40, 0))
    H = dict(hL=(.30, .02, -.32, 1), hR=(.32, .04, -.26, 1), eL=(-.2, 1, -.4), eR=(-.2, 1, -.4), tL=30, tR=30, gL=.3, gR=.3, uL=(6, 2), uR=(6, 2)); E = dict(hip=(.0, -.02, -.10), pel=(-62, 4, 0), chest=(-66, 8, 0), head=(-64, -8, 8)); c.k(102, **H)
    for f in range(98, 124, 6): c.k(f, chest=(-66, 16, 3), hip=(.0, -.02, -.12), head=(-64, 0, 8)); c.k(f + 3, chest=(-66, 6, -2), hip=(.0, -.02, -.09), head=(-64, -14, 6)); c.event(f + 2, 'giggle', .6)
    c.k(126, **E, **H)


@move('eartrouble', 114, hold=(.8, 60, [(24, 0, 0, 0), (34, 30, 0, 8), (60, 30, 0, 8), (74, 0, 0, 0)]))
def eartrouble(c):
    """One ear has folded over. She blows it up, it falls. Lifts it by hand, it falls. Hops once: it stands."""
    J = [(5, 15, .04), (72, 82, .13)]; hops(c, J, STAND, 2, 18); hops(c, J, STAND, 66, 96, deep=.07); boots(c, J, [IN, IN]); c.k(16, **LOOSE); c.event(11, 'flop', .6)
    H = dict(hL=(.06, .36, -.38, 1), hR=(.06, .36, -.38, 1), eL=(-.6, 1, .1), eR=(-.6, 1, .1), tL=30, tR=30, gL=.7, gR=.7, uL=(-4, 4), uR=(-4, 4)); c.k(24, **H, head=(-60, -16, -12), chest=(-66, -2, 0)); c.k(29, head=(-60, -20, -12), chest=(-66, -8, 0)); c.k(32, 'hit', chest=(-66, 4, 0), head=(-60, -14, -10)); c.k(40, head=(-60, -20, -12), chest=(-66, -10, 0)); c.k(43, 'hit', chest=(-66, 6, 0), head=(-60, -12, -10)); c.event(31, 'puff', .5).event(42, 'puff', .8)
    c.k(55, hL=(-.18, .33, .50, 1), eL=(-.1, 1, .1), tL=0, gL=.15, uL=(0, 24)); c.k(48, hL=(.10, .44, .22, 1)); c.k(62, hL=(-.18, .33, .53, 1), gL=.7, head=(-62, -6, -6)); c.event(56, 'lifts', .3); c.k(68, hL=(.18, .44, .10, 1), gL=.4, uL=(2, 6)); c.event(67, 'flop', .8); c.k(68, head=(-66, 6, 0)); c.k(71, **LOOSE)
    c.k(77, hL=(.16, .50, .0, 1), hR=(.16, .50, .0, 1)); c.k(83, **LOOSE); c.event(83, 'pop', 1); T_ = H; c.k(86, head=(-62, -8, -6)); c.k(94, 'hit', **T_); E = {**STAND, 'chest': (-66, -6, 0), 'head': (-64, -8, -10)}; c.k(98, **E); c.k(114, **E, **T_)


@move('highfive', 114, hold=(1.4, 24, [(24, 0, 0, 0), (36, 50, 6, 0), (60, 50, 6, 0), (76, 0, 0, 0)]))
def highfive(c):
    """Holds a hand up for the loser. Waits. Waits. Gives it to herself, and it was a good one."""
    at = dict(L=(.18, .10, -14, 4), R=(-.16, -.08, -54, 14)); J = [(5, 17, .07), (84, 94, .10)]; B = dict(hip=(.02, -.01, -.045), pel=(-40, 0, 0), chest=(-44, -4, 0), head=(-6, 6, 0)); hops(c, J[:1], B, 2, 22); boots(c, J, [at, IN]); c.k(12, **LOOSE)
    U = dict(hR=(.34, .44, .38, 1), eR=(-.1, 1, -.2), tR=60, bR=(0, 0), gR=.0, uR=(4, 20)); c.k(24, 'hit', **U); c.event(24, 'hand_up', .8); c.k(30, **B, hL=(.06, .36, -.38, 1), eL=(-.6, 1, .1), tL=30, gL=.7); c.ring(24, 'chest', (0, 1.6, 0), 7, .16)
    c.k(40, hR=(.40, .42, .40, 1), hip=(.05, -.01, .0), head=(-6, 8, 8)); c.k(48, hR=(.34, .44, .38, 1), hip=(.02, -.01, -.045), head=(-6, 8, 8)); c.k(56, hR=(.40, .42, .40, 1), hip=(.05, -.01, .0)); c.k(66, hR=(.32, .42, .32, 1), hip=(.01, -.01, -.07), head=(-8, 18, 10), chest=(-44, 6, 0)); c.event(62, 'waits', .4)
    c.k(72, 'hit', head=(-46, -18, 0)); c.k(76, hR=(.24, .14, .46, 1), hL=(.24, .50, .20, 1), eL=(-.1, 1, -.1), tL=60, gL=.0, uL=(4, 14), chest=(-52, -2, 0), pel=(-48, 0, 0)); c.k(80, 'hit', hR=(.22, .055, .50, 1), hL=(.22, .055, .50, 1), chest=(-58, -8, 0), hip=(.0, -.01, -.03)); c.event(80, 'clap', .7)
    for f in range(84, 100, 2): z = float(bounce(J[1:], c.n, .055)[f]); c.k(f, hip=(.0, -.01, -.045 + z), pel=(-62, 0, 0), chest=(-66, -6, 0))
    V = dict(hL=(.14, .52, .40, 1), hR=(.14, .52, .40, 1), eL=(-.1, 1, -.1), eR=(-.1, 1, -.1), gL=1, gR=1, tL=-20, tR=-20, uL=(0, 18), uR=(0, 18)); c.k(88, 'hit', **V); c.k(90, head=(-66, -10, 0)); E = {**STAND, 'chest': (-66, -8, 0), 'head': (-64, -8, 8)}; c.k(102, **E); c.k(114, **E, **V)


@move('footforgotten', 90, hold=(.5, 120, [(30, 0, 0, 0), (44, 40, -10, 0), (72, 40, -10, 0), (90, 0, 0, 0)]))
def footforgotten(c):
    """Listens into the hall on one leg. The other one is still up there. She notices, and puts it down very, very quietly."""
    J = [(5, 16, .06)]; hops(c, J, STAND, 2, 18); boots(c, J, [IN]); c.hold('L', 17, heel=30); U = dict(hip=(-.09, -.03, .0), pel=(-60, -4, 8), chest=(-62, -4, -8)); c.fk('L', 26, .10, -.22, SOLE + .50, -40, 26); c.fk('L', 50, .10, -.22, SOLE + .52, -40, 30); c.k(27, **U); c.k(26, hL=(.12, .54, -.10, 1), hR=(.22, .26, .22, 1), eL=(-.3, 1, -.4), eR=(-.1, 1, -.2), gL=.1, gR=.1, tL=0, tR=40, uL=(0, 6), uR=(4, 14)); c.event(28, 'listens', .4)
    c.k(28, head=(-10, -4, 12)); c.k(42, head=(-10, -4, 12)); c.k(48, head=(-70, -4, 0)); c.k(54, 'hit', head=(-58, 34, 0)); c.event(54, 'notices', .5); c.k(50, **U); c.k(60, hL=(.18, .56, .10, 1), hR=(.18, .56, .10, 1), eR=(-.3, 1, -.4), uL=(0, 14), uR=(0, 14)); c.k(62, head=(-58, 34, 0))
    c.fk('L', 58, .11, -.20, SOLE + .46, -40, 20); c.fk('L', 66, .13, -.06, SOLE + .20, -42, 16); c.fk('L', 74, .14, .0, SOLE, -44, 8); c.event(74, 'squeak', .5); E = {**STAND, 'hip': (.0, -.01, -.075), 'chest': (-66, 6, 0), 'head': (-66, 4, -6)}; c.k(76, **{**E, 'head': (-60, 30, 0)}); H = dict(LOOSE, hR=(.34, .02, .20, 1), eR=(-.2, 1, -.6), tR=20, gR=.85, uR=(8, 4)); c.point = {'R': [(70, 0), (80, 1), (90, 1)]}; c.k(82, **H); c.k(84, **E); c.k(90, **E, **H)


@move('listenout', 108, hold=(.5, 120, []))
def listenout(c):
    """Both ears up, turned to one side, turned to the other. Nobody. Taps the floor with a toe, so that there is something to hear."""
    J = [(5, 15, .04)]; hops(c, J, STAND, 2, 18); boots(c, J, [IN]); c.k(16, **LOOSE); a = dict(pel=(-44, 2, 4), chest=(-34, 2, 8), head=(4, -4, 16), hip=(.06, -.01, -.06)); b = dict(pel=(-80, 2, -4), chest=(-98, 2, -8), head=(-140, -4, -16), hip=(-.06, -.01, -.06))
    c.k(28, 'hit', **a, hL=(.18, .34, .24, 1), eL=(-.1, 1, -.1), gL=.1, tL=40, uL=(2, 16)); c.k(42, **a, hL=(.18, .34, .24, 1), gL=.1); c.event(28, 'nothing', .3); c.k(54, 'hit', **b, **LEFT, hR=(.18, .34, .24, 1), eR=(-.1, 1, -.1), gR=.1, tR=40, uR=(2, 16)); c.k(68, **b, hR=(.18, .34, .24, 1), gR=.1); c.event(54, 'nothing', .3)
    c.k(78, **RIGHT, hip=(-.05, -.01, -.075), pel=(-62, 4, 3), chest=(-66, 14, 0), head=(-60, 26, 4)); c.hold('L', 74); c.fk('L', 80, .16, -.10, SOLE + .07, -44, -26); c.fk('L', 83, .16, -.10, SOLE, -44, 4, m='hit'); c.event(83, 'tap', .8); c.hold('L', 86, heel=4); E = dict(hip=(-.04, -.01, -.075), pel=(-62, 3, 3), chest=(-66, 14, 0), head=(-66, 14, 10)); c.k(86, head=(-60, 26, 4)); c.k(96, **E); c.k(108, **E, **LOOSE)


@move('halfhop', 90, hold=(1.6, 24, [(30, 0, 0, 0), (42, 34, 0, 6), (66, 34, 0, 6), (84, 0, 0, 0)]))
def halfhop(c):
    """Winds up for the great hop. A hand's width, and a creak. She looks at her own springs, then at you, and giggles without a sound."""
    c.step('R', 2, 9, x=-.14, y=-.05, yaw=-88, ref=0, lift=.03, heel=12); c.step('L', 9, 15, x=.14, y=.0, yaw=-44, ref=0, lift=.03, heel=6); c.k(17, hip=(.0, -.01, -.36), pel=(-62, 20, 0), chest=(-66, 40, 0), head=(-64, 8, 0), hL=(-.02, .46, -.36, 1), hR=(-.02, .46, -.36, 1), eL=(-.6, .8, -.2), eR=(-.6, .8, -.2), gL=.7, gR=.7); c.k(19, hip=(.0, -.01, -.37)); c.event(12, 'winds', .5)
    c.k(24, hip=(.0, -.01, .02), pel=(-62, -4, 0), chest=(-66, -10, 0), head=(-66, -12, 0), hL=(.18, .44, .44, 1), hR=(.18, .44, .44, 1), eL=(-.1, 1, -.1), eR=(-.1, 1, -.1), gL=.1, gR=.1, uL=(2, 18), uR=(2, 18)); c.event(21, 'spring', .3).event(27, 'creak', 1)
    for s in 'LR': x, y, w, e = IN[s]; c.hold(s, 17, heel=e + 10); c.hold(s, 21, heel=50); c.fk(s, 24, x, y, SOLE + .055, w, 50); c.fk(s, 27, x, y, SOLE, w, 26, m='hit'); c.hold(s, 32, heel=e)
    c.k(31, hip=(.0, -.01, -.17), chest=(-66, 14, 0), pel=(-62, 8, 0), hL=(.18, .54, .22, 1), hR=(.18, .54, .22, 1)); c.k(36, head=(-66, 34, 0), hip=(.0, -.01, -.09), chest=(-66, 16, 0)); c.k(44, head=(-66, 34, 0)); c.k(50, 'hit', head=(-66, -6, 0)); c.k(46, hL=(.24, .54, .0, 1), hR=(.24, .54, .0, 1), tL=-60, tR=-60)
    H = dict(hL=(.34, .05, .10, 1), hR=(.34, .05, .06, 1), eL=(-.3, 1, -.6), eR=(-.3, 1, -.6), tL=20, tR=20, gL=.3, gR=.3, uL=(8, 8), uR=(8, 8)); E = dict(hip=(.0, -.01, -.085), pel=(-62, 4, 0), chest=(-66, 10, 0), head=(-64, 2, 10)); c.k(58, **H)
    for f in range(58, 84, 6): c.k(f, chest=(-66, 14, 2), hip=(.0, -.01, -.10), head=(-64, 8, 10), uL=(8, 4), uR=(8, 4)); c.k(f + 3, chest=(-66, 7, -1), hip=(.0, -.01, -.075), head=(-64, -2, 9), uL=(8, 12), uR=(8, 12)); c.event(f + 1, 'giggle', .4)
    c.k(90, **E, **H)
