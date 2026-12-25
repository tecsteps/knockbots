"""Viper's ten victory moves: patience with claws. Low, level, close; the hood says what she means.
See v2/docs/VICTORY.md. Hood, fangs, jaw and tail are keyed in PARTS."""
import layers
own = layers.own('viper/own/own.py')                        # her stance first
from base import *                                          # noqa: E402,F403

TABLE = dict(listen=dict(mood='big'), hoodrise=dict(mood='big', without='h', more=dict(p=4)), signature=dict(mood='big', without='cd'), count=dict(mood='medium', without='ab'), cleanclaw=dict(mood='medium', without='ab'), tuckin=dict(mood='medium', without='ab'),
             pointnext=dict(mood='medium', without='b', more=dict(t=4)), tailtap=dict(mood='small'), snapshut=dict(mood='small', without='h', weight=.8, more=dict(c=6)), coil=dict(mood='small'))
CAMERA = dict(listen=[(0, 10, 4.6, 1.05, 1.0, 0), (50, 16, 4.3, .92, .75, .12), (112, 16, 3.6, .88, .72, .10)], hoodrise=[(0, 0, 4.6, 1.00, 1.0, 0), (30, 0, 3.8, .95, .60, 0), (92, 0, 4.2, 1.34, .85, 0)],
              signature=[(0, 0, 5.0, .98, 1.15, 0), (28, 0, 5.2, .92, 1.45, 0), (96, 0, 5.2, .90, 1.45, 0), (122, -6, 4.0, .84, .95, 0)], count=[(0, 0, 4.5, 1.12, 1.1, 0), (30, 6, 3.7, 1.26, 1.2, 0), (78, 6, 3.7, 1.26, 1.2, 0), (104, 0, 3.4, 1.32, 1.25, 0)],
              cleanclaw=[(0, 0, 4.5, 1.10, 1.1, 0), (32, 4, 3.7, 1.18, 1.15, 0), (100, 0, 3.6, 1.22, 1.15, 0)], tuckin=[(0, 8, 4.7, 1.02, 1.1, 0), (36, 14, 4.8, .92, 1.0, .20), (112, 12, 4.4, .96, .95, .14)],
              pointnext=[(0, 0, 4.6, 1.12, 1.05, 0), (34, 0, 4.2, 1.16, .85, 0), (80, 0, 3.6, 1.22, .85, 0)], tailtap=[(0, 14, 4.8, 1.06, 1.0, 0), (30, 20, 4.6, .98, .85, -.06), (82, 20, 4.4, 1.0, .85, -.06)],
              snapshut=[(0, 0, 4.5, 1.12, 1.05, 0), (28, 0, 3.6, 1.34, 1.2, 0), (78, 0, 3.6, 1.34, 1.2, 0)], coil=[(0, 8, 4.7, 1.0, 1.0, 0), (60, 10, 4.4, .74, .75, 0), (100, 10, 4.0, .68, .62, 0)])


def curl(keys, spread=1.0):
    """Tail: extra yaw and pitch per link in degrees, [(frame, yaw, pitch)], growing towards the tip."""
    def at(f, i):
        k = keys[0]
        for a, b in zip(keys, keys[1:]):
            if f >= a[0]:
                u = max(0, min(1, (f - a[0]) / (b[0] - a[0]))); u = u * u * (3 - 2 * u); k = (f, a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u)
        w = (i / 7) ** spread; return k[1] * w, k[2] * w
    return at


TAP = [(0, 0, 0), (22, 0, 0), (30, 0, 26), (34, 0, 0), (40, 0, 0), (47, 0, 28), (51, 0, 0), (58, 0, 0), (67, 0, 34), (82, 0, 33)]
PARTS = dict(listen=dict(hood=[(0, .95), (30, .95), (72, .40), (138, .45)], jaw=[(0, 3)], tail=curl([(0, 0, 0), (30, 0, 0), (84, 22, 0), (138, 24, 0)]), wave=.4),
             hoodrise=dict(hood=[(0, .95), (14, .04, .04, .04), (36, .04, .04, .04), (52, 1.0, .06, .04), (66, 1.0, 1.0, .08), (80, 1.0, 1.0, 1.0), (120, 1, 1, 1)], flare=[(0, 0), (78, 0), (86, 1.1), (104, .25), (120, .2)], jaw=[(0, 3), (78, 3), (87, 15), (106, 4), (120, 3)]),
             signature=dict(hood=[(0, .95), (24, .55), (96, .55), (112, .95), (132, .95)], jaw=[(0, 3)]), count=dict(hood=[(0, .95), (28, .70), (84, .70), (96, 1.05), (114, .95)], flare=[(0, 0), (86, 0), (96, .7), (114, .2)]),
             cleanclaw=dict(hood=[(0, .95), (24, .60), (84, .60), (100, .95), (108, .95)], jaw=[(0, 3)]), tuckin=dict(hood=[(0, .95), (30, .60), (120, .55)], jaw=[(0, 3)], wave=.5), pointnext=dict(hood=[(0, .95), (24, .55), (38, 1.05), (90, 1.0)], flare=[(0, 0), (32, 0), (40, .9), (60, .15), (90, .15)], jaw=[(0, 3), (36, 3), (42, 12), (62, 4), (90, 4)]),
             tailtap=dict(hood=[(0, .95)], jaw=[(0, 3)], tail=curl(TAP, 2.2), wave=.15), snapshut=dict(hood=[(0, .95), (24, 1.0), (27, .03, .03, .03), (42, .03, .03, .03), (54, .95, .04, .03), (64, .97, .95, .06), (74, 1, 1, 1), (78, 1, 1, 1)], jaw=[(0, 3), (24, 3), (28, 9), (44, 3), (78, 3)]),
             coil=dict(hood=[(0, .95), (24, .80), (62, .12), (102, .10)], jaw=[(0, 3), (102, 0)], tail=curl([(0, 0, 0), (20, 0, 0), (88, 34, 0), (102, 34, 0)], .6), wave=.3, breath=.015))
_T = ('toe_L', .05, 0, -.10, 0, 1, 0)
AIR = dict(signature=[('stamp', f, f + 1, 0, .22, 'x_tail_08', 0, 0, 0, 0, 1, 0) for f in range(34, 94, 4)] + [('stamp', 113, 114, 0, .30, 'hand_R', 0, 0, 0, 0, 1, 0)], tailtap=[('stamp', f, f + 1, 0, .28, 'x_tail_08', 0, 0, 0, 0, 1, 0) for f in (34, 51)], coil=[('stamp', 72, 73, 0, .35, 'hips', 0, 0, 0, 0, 1, 0)])


def extra(eye):
    return []


def post(glb):
    layers.viper(glb, PARTS)


CLAW = dict(gL=.10, gR=.10); FOLD = dict(hL=(.37, .09, -.05, 1), hR=(.27, .08, -.23, 1), eL=(-.4, 1, -.5), eR=(-.4, 1, -.5), tL=20, tR=20, gL=.8, gR=.8, uL=(10, 4), uR=(10, 4))
HANG = dict(hL=(.20, .42, -.47, 1), hR=(.12, .44, -.50, 1), eL=(-.7, .9, -.5), eR=(-.7, .9, -.5), tL=0, tR=0, gL=.10, gR=.10, uL=(-6, 6), uR=(-6, 6), bL=(0, 0), bR=(0, 0))
LOW = dict(hip=(-.02, -.02, -.190), pel=(-58, 8, 2), chest=(-60, 14, 4), head=(-62, 0, 6)); TALL = dict(hip=(.0, -.02, -.080), pel=(-58, 0, 2), chest=(-60, 1, 4), head=(-62, 2, 6))


def slide(c, f=6, xL=.22, yL=.02, wL=-34, xR=-.24, yR=-.10, wR=-80, low=-.200):
    """Two gliding steps; the head does not rise by a millimetre."""
    c.step('R', f, f + 11, x=xR, y=yR, yaw=wR, ref=0, lift=.030, heel=8, land='ball', peel=30); c.step('L', f + 12, f + 23, x=xL, y=yL, yaw=wL, ref=0, lift=.030, heel=6, land='ball', peel=28); c.k(f + 8, hip=(-.03, -.02, low - .02), pel=(-52, 10, -2), chest=(-54, 18, -3)); c.k(f + 24, hip=(-.02, -.02, low), pel=(-58, 8, 2), chest=(-60, 14, 4))


@move('listen', 138, hold=(.7, 120, [(30, 0, 0, 0), (54, -5, 2, 4), (90, 4, -2, -4), (114, 0, 0, 0)]))
def listen(c):
    """Sinks down where she stands, folds the claws and holds the head towards the loser until it is quiet. Then one small nod."""
    c.k(16, head=(-4, 8, -8)); c.k(32, hip=(-.05, -.03, -.330), pel=(-54, 20, 2), chest=(-58, 34, 0), head=(-4, 8, 2)); c.k(50, hip=(-.06, -.02, -.440), pel=(-60, 25, 3), chest=(-68, 44, 6)); c.k(46, **{k: v for k, v in FOLD.items() if k[-1] == 'L'}); c.k(54, **{k: v for k, v in FOLD.items() if k[-1] == 'R'})
    c.k(62, head=(-6, 15, 25)); c.k(70, hip=(-.06, -.02, -.455), pel=(-62, 24, 3), chest=(-70, 46, 6)); c.event(66, 'servos_down', .6); c.k(100, head=(-6, 16, 26), chest=(-69, 45, 6)); c.k(109, head=(-4, 24, 20)); c.k(116, head=(-6, 13, 17)); c.event(108, 'nod', .4)
    c.k(138, hip=(-.06, -.02, -.450), pel=(-62, 24, 3), chest=(-70, 44, 6), head=(-6, 15, 19), **FOLD)


@move('hoodrise', 120, hold=(1.2, 120, [(24, 0, 0, 0), (46, 22, 0, 0), (76, -22, 0, 0), (104, 0, 0, 0)]))
def hoodrise(c):
    """Shut and low; then the hood opens rib by rib while the body rises out of the coil. One level sway over everybody."""
    slide(c, 2, low=-.300); c.k(24, chest=(-62, 40, 2), head=(-62, 18, 0), **FOLD); c.k(34, hip=(-.04, -.02, -.430), pel=(-60, 26, 2), chest=(-64, 52, 2), head=(-62, 26, 0)); c.k(40, hip=(-.04, -.02, -.430), pel=(-60, 26, 2), chest=(-64, 52, 2), head=(-62, 26, 0))
    c.k(52, hip=(-.02, .02, -.330), pel=(-58, 14, 5), chest=(-58, 34, -4), head=(-62, 12, 4)); c.k(64, hip=(.01, -.05, -.210), pel=(-58, 5, -3), chest=(-64, 15, 6), head=(-62, 4, -4)); c.k(78, hip=(.0, -.02, -.055), pel=(-58, -5, 1), chest=(-60, -7, 3), head=(-62, -5, 0))
    for f, n in ((46, 1), (59, 2), (73, 3)): c.event(f, f'rib_{n}', .4 + .2 * n)
    c.k(56, **FOLD); c.k(74, hL=(.24, .52, -.22, 1), hR=(.20, .53, -.24, 1), eL=(-.5, 1, -.6), eR=(-.5, 1, -.6), tL=-30, tR=-30, gL=.05, gR=.05, uL=(0, 6), uR=(0, 6)); c.k(88, head=(-62, -3, 0)); c.k(97, head=(-46, -2, 0), hip=(.02, -.02, -.062)); c.k(110, head=(-106, -2, 0), hip=(-.02, -.02, -.062))
    c.k(120, hip=(.0, -.02, -.060), pel=(-60, -4, 1), chest=(-66, -5, 3), head=(-70, -3, 0), hL=(.24, .52, -.24, 1), hR=(.20, .53, -.26, 1))


@move('signature', 132, hold=(.8, 120, [(30, 0, 0, 0), (52, -4, -22, 6), (90, -4, -22, 6), (110, 0, 0, 0)]))
def signature(c):
    """One low turn on small steps: the tail draws the circle. Then one claw exactly on the join."""
    Y0 = -58; c.k(14, hip=(-.02, -.02, -.300), pel=(Y0, 14, 0), chest=(Y0, 24, 0), head=(-52, 6, 0)); W = dict(hL=(.26, .46, -.28, 1), hR=(.22, .46, -.30, 1), eL=(-.6, 1, -.4), eR=(-.6, 1, -.4), tL=-20, tR=-20, gL=.15, gR=.15); c.k(18, **W); c.step('R', 4, 13, x=-.20, y=-.07, yaw=Y0 - 14, ref=0, lift=.035, heel=8, land='ball', peel=28)
    n, st, t0 = 10, 7, 24
    for i in range(n):
        q = 'R' if i % 2 == 0 else 'L'; a = Y0 - 36 * (i + 1); w = a + (90 if q == 'L' else -90); r = math.radians(w); f = t0 + i * st
        c.step(q, f, f + 6, x=.22 * math.cos(r), y=-.03 + .22 * math.sin(r), yaw=a + (14 if q == 'L' else -14) - (8 if i < n - 1 else 0), ref=0, lift=.045, heel=8, land='ball', peel=24); s = math.radians(w + 180)
        c.k(f + 3, hip=(.05 * math.cos(s), -.03 + .05 * math.sin(s), -.300)); c.k(f + 5, pel=(a + 14, 14, 0), chest=(a + 2, 24, 0), head=(a - 26, 14, 0))      # the head leads, the tail comes after
    c.event(30, 'scratch', .8); c.event(94, 'circle_closed', .5); Z = Y0 - 360; c.k(98, hip=(.0, -.03, -.300), pel=(Z, 14, 0), chest=(Z, 26, 0), head=(Z - 6, 24, 0), **W); c.k(100, hR=(.40, .30, -.34, 1), eR=(-.5, 1, -.3), gR=.2)
    c.k(113, 'hit', hip=(.02, -.03, -.470), pel=(Z + 4, 28, -3), chest=(Z + 8, 62, -10), hR=(.26, .44, -.62, 1), eR=(-.5, 1, -.1), tR=0); c.point = {'R': [(100, 0), (108, 1), (132, 1)]}; c.k(113, head=(Z, 34, 0)); c.event(112, 'claw_down', .7); c.k(126, head=(Z - 2, 4, 6))
    c.k(132, hip=(.02, -.03, -.470), pel=(Z + 4, 28, -3), chest=(Z + 8, 62, -10), head=(Z - 2, 4, 6), hR=(.26, .44, -.62, 1), eR=(-.5, 1, -.1), hL=(.16, .44, -.36, 1), eL=(-.6, 1, -.3), gL=.4)


@move('count', 114, hold=(.8, 120, [(30, 0, 0, 0), (48, 0, 16, 10), (84, 0, 16, 10), (104, 0, 0, 0)]))
def count(c):
    """One claw counts along her own arm: wrist, elbow, shoulder. It stays there. Then she looks at yours."""
    slide(c, 2); c.k(26, hL=(.50, .22, -.06, 1), eL=(-.1, 1, -.7), tL=-50, gL=.15, uL=(8, 4), head=(-44, 14, 4)); c.k(28, hR=(.46, .10, .10, 1), eR=(-.1, 1, -.2), tR=20, gR=.8, uR=(8, 6)); c.point = {'R': [(22, 0), (30, 1), (114, 1)]}
    for i, (f, h) in enumerate(((38, (.44, -.12, .02, 1)), (55, (.30, -.24, .0, 1)), (74, (.16, -.10, .09, 1)))):
        c.k(f - 7, hR=add(h, (.06, .04, .10, 0))); c.k(f, 'hit', hR=h); c.k(f + 5, hR=h); c.k(f, head=((-40, -34, -30)[i], (18, 16, 10)[i], (4, 6, 8)[i])); c.event(f, 'tap', .5)
    c.k(82, head=(-30, 10, 8)); c.k(92, head=(-78, 0, 10)); c.event(90, 'look', .4); E = {**LOW, 'chest': (-60, 12, 5), 'head': (-70, 0, 12)}; c.k(96, **E); c.k(114, **E, hR=(.16, -.10, .09, 1), hL=(.48, .22, -.10, 1))


@move('cleanclaw', 108, hold=(.8, 60, [(20, 0, 0, 0), (34, -4, 14, -4), (74, -4, 14, -4), (92, 0, 0, 0)]))
def cleanclaw(c):
    """Draws the claws one at a time through the crook of the other arm, like an instrument that will be needed again."""
    slide(c, 2); c.k(24, hL=(.40, .06, .02, 1), eL=(-.1, 1, -.5), tL=30, gL=.55, uL=(8, 6), head=(-52, 18, 5)); c.k(28, hR=(.44, .02, .13, 1), eR=(-.1, 1, .0), tR=-20, gR=.12, uR=(8, 8))
    for i, f in enumerate((36, 47, 58, 69, 80)):             # laid in, drawn out
        c.k(f, hR=(.33, -.13, .10 - .01 * i, 1), tR=-20 + 8 * i); c.k(f + 6, hR=(.40, .16, .07 - .01 * i, 1), chest=(-62, 15, 2)); c.k(f + 2, chest=(-57, 15, 5)); c.event(f + 1, 'scrape', .4)
    c.k(82, head=(-50, 18, 6)); c.k(94, hR=(.36, .50, .09, 1), eR=(-.1, 1, -.4), tR=-60, gR=.0); c.k(94, head=(-84, -2, 8)); E = {**LOW, 'chest': (-62, 11, 3), 'head': (-70, 0, 10)}; c.k(98, **E); c.k(108, **E, hR=(.36, .52, .06, 1), eR=(-.1, 1, -.4), tR=-60, gR=.02, hL=(.34, .10, -.14, 1), gL=.4)


@move('tuckin', 120, hold=(.8, 120, [(30, 0, 0, 0), (50, 0, 4, 10), (84, 0, 4, 10), (104, 0, 0, 0)]))
def tuckin(c):
    """Smooths a blanket over the place where the loser lies, from three metres away, and tucks in the edge."""
    c.k(14, head=(-4, 14, 6)); c.step('L', 6, 17, x=.32, y=.05, yaw=-10, ref=0, lift=.03, heel=6, land='ball', peel=28); c.k(26, hip=(.04, -.02, -.300), pel=(-34, 22, 0), chest=(-30, 40, 0), head=(-4, 14, 8)); P_ = dict(eL=(-.2, 1, -.1), eR=(-.2, 1, -.1), tL=80, tR=80, gL=.04, gR=.04, bL=(-24, 0), bR=(-24, 0), uL=(10, 2), uR=(10, 2)); c.k(26, hL=(.46, .06, -.10, 1), hR=(.46, .06, -.14, 1), **P_)
    for i, f in enumerate((36, 56)):                         # two long strokes, outwards
        c.k(f, hL=(.56, .06, -.22 - .02 * i, 1), hR=(.52, .06, -.26 - .02 * i, 1), chest=(-28, 46, 0)); c.k(f + 13, hL=(.52, .46, -.24 - .02 * i, 1), hR=(.44, .46, -.28 - .02 * i, 1), chest=(-32, 42, 0), hip=(.05, -.02, -.320)); c.event(f + 2, 'smooth', .4)
    c.k(60, head=(-4, 18, 10)); c.k(78, hL=(.56, .30, -.16, 1), hR=(.50, .30, -.20, 1), head=(4, 18, 6))
    for f, y in ((86, 14), (97, -22)):                       # and the edge, twice
        c.k(f, 'hit', hL=(.58, .22, -.32, 1), hR=(.52, .22, -.36, 1), gL=.35, gR=.35, chest=(-30 + y, 50, y * .15)); c.k(f + 5, hL=(.52, .24, -.22, 1), hR=(.46, .24, -.26, 1), gL=.1, gR=.1, chest=(-30 + y * .5, 44, 0)); c.event(f, 'tuck', .5)
    E = dict(hip=(.0, -.02, -.280), pel=(-44, 16, 2), chest=(-42, 26, 5), head=(-6, 13, 14)); c.k(112, **E); c.k(120, **E, **FOLD)


@move('pointnext', 90, hold=(1.0, 120, [(24, 0, 0, 0), (44, 0, -12, -20), (80, 0, -12, -20), (104, 0, 0, 0)]))
def pointnext(c):
    """Points at your knee, through the camera. Tilts the head: that one?"""
    slide(c, 2, wL=-46, wR=-86); c.k(20, head=(-86, 10, 0)); c.k(24, hR=(.24, .30, -.10, 1), eR=(-.5, 1, -.3), gR=.7); c.point = {'R': [(26, 0), (34, 1), (90, 1)]}; H = dict(eR=(-.2, 1, -.5), tR=-10, gR=.8, uR=(14, 2), bR=(8, 0)); c.k(38, 'hit', hR=(.66, .26, -.10, 1), **H); c.k(38, chest=(-72, 22, -2), pel=(-68, 10, 0)); c.event(37, 'point', .7); c.k(44, head=(-88, 14, 0)); c.k(48, hR=(.62, .26, -.13, 1))
    c.k(26, hL=(.14, .42, -.42, 1), eL=(-.7, .9, -.4), tL=0, gL=.3); c.k(56, head=(-88, 14, 0)); c.k(68, head=(-74, 6, 22)); c.event(64, 'tilt', .4); E = dict(hip=(-.02, -.02, -.200), pel=(-68, 9, 0), chest=(-74, 18, -2), head=(-74, 6, 22)); c.k(74, **E); c.k(90, **E, hR=(.63, .26, -.125, 1))


@move('tailtap', 82, hold=(.5, 120, []))
def tailtap(c):
    """Stands still, head level. Only the tip of the tail taps: one, two. On three it stays up."""
    slide(c, 2, xL=.16, yL=.06, wL=2, xR=-.20, yR=-.10, wR=-48); E = dict(hip=(-.02, -.02, -.190), pel=(-26, 10, 1), chest=(-34, 16, 2), head=(-76, 2, 0)); c.k(26, **E, **HANG); c.k(82, **E, **HANG); c.event(34, 'tail_tap', .5); c.event(51, 'tail_tap', .5); c.event(66, 'tail_up', .3)


@move('snapshut', 78, hold=(.8, 120, [(30, 0, 0, 0), (50, 0, -8, 6), (90, 0, -8, 6), (108, 0, 0, 0)]))
def snapshut(c):
    """The hood claps shut by itself. For a moment she is only a thin machine. It opens again, slowly: that did not count."""
    slide(c, 0); c.k(20, **{**TALL, 'head': (-62, -4, 4)}, **HANG); c.event(26, 'clack', 1); c.k(27, 'hit', head=(-60, 34, -4), hip=(-.04, -.02, -.300), chest=(-60, 34, 0), pel=(-58, 16, 0)); U = dict(hL=(.20, .20, .30, 1), hR=(.18, .22, .28, 1), eL=(-.1, 1, -.1), eR=(-.1, 1, -.1), tL=60, tR=60, gL=.15, gR=.15, uL=(6, 20), uR=(6, 20)); c.k(30, 'hit', **U)      # ducks, both hands over the bare head
    c.k(33, head=(-60, 30, -4)); c.k(37, 'hit', head=(6, 6, 6), chest=(-46, 22, 0), hip=(-.03, -.02, -.240)); c.k(41, head=(6, 6, 6)); c.k(45, 'hit', head=(-128, 6, -6), chest=(-72, 20, 0), hip=(-.03, -.02, -.220)); c.k(49, head=(-128, 6, -6)); c.k(56, head=(-64, 4, 0)); 
    for f, n in ((48, 1), (58, 2), (68, 3)): c.event(f, f'rib_{n}', .5)
    c.k(48, **U); E = {**TALL, 'chest': (-60, 0, 3), 'head': (-70, 7, 8)}; c.k(68, **E); c.k(78, **E, **HANG)


@move('coil', 102, hold=(1.0, 120, []))
def coil(c):
    """Winds herself down into a low coil and lays the chin on her own arm. Finished for today."""
    c.step('R', 4, 15, x=-.22, y=-.10, yaw=-84, ref=0, lift=.03, heel=10, land='ball', peel=30); c.step('L', 17, 28, x=.20, y=.06, yaw=-20, ref=0, lift=.03, heel=10, land='ball', peel=28); c.k(16, head=(-60, 2, 8), chest=(-54, 22, -8)); c.k(30, hip=(-.05, .02, -.340), pel=(-66, 18, 8), chest=(-52, 38, -10), head=(-66, 6, 6))
    c.k(48, hip=(-.07, -.04, -.450), pel=(-74, 26, -4), chest=(-88, 50, 10), head=(-70, 16, -4)); D_ = dict(hL=(.34, .02, -.12, 1), hR=(.32, .04, -.22, 1), eL=(-.3, 1, -.3), eR=(-.3, 1, -.4), tL=30, tR=30, gL=.7, gR=.7, uL=(10, 8), uR=(10, 8)); c.k(54, **D_); E = dict(hip=(-.08, -.02, -.500), pel=(-66, 28, 4), chest=(-60, 62, 4), head=(-74, 30, 22)); c.k(70, **E); c.event(72, 'servos_down', .7)
    c.k(84, head=(-74, 34, 26)); c.k(102, **{**E, 'head': (-74, 34, 26)}, **D_)
