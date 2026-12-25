"""Volt's ten victory moves: vain, proud, good-hearted, never admits a mishap. See v2/docs/VICTORY.md."""
from base import *                                          # noqa: F403

# losses: a, b arms (left, right), c, d legs, h head. Kinds of win: p perfect, c close, t on time, w with a throw.
TABLE = dict(photocall=dict(mood='big', without='ab'), everyside=dict(mood='big', without='cd'), wetfloor=dict(mood='big', without='cd'),
             polish=dict(mood='medium', without='abh'), thankyou=dict(mood='medium', without='abh'), stillthere=dict(mood='medium', without='bcdh'), bow=dict(mood='medium', more=dict(p=2)),
             goodside=dict(mood='small', more=dict(p=3, t=2)), notired=dict(mood='small', weight=.4, more=dict(ct=8)), dusted=dict(mood='small', without='ab', weight=.7, more=dict(w=5)))


# Camera after the win, keys (frame, yaw, distance, height of the target, height of the lens, aside): yaw 0 looks at him from the front of the
# stage, positive from the loser's side; aside moves the target towards the loser. One move in at the start, at most one more at the beat with the joke.
CAMERA = dict(photocall=[(0, 6, 4.7, 1.24, 1.15, 0), (88, 6, 4.7, 1.24, 1.15, 0), (112, 0, 3.9, 1.30, 1.25, 0)], everyside=[(0, 4, 5.4, 1.26, 1.0, 0)],
              wetfloor=[(0, 0, 5.4, 1.20, 1.05, -.05), (92, 0, 5.4, 1.20, 1.05, -.12), (120, 0, 4.2, .98, .95, -.14)], polish=[(0, -4, 4.4, 1.25, 1.25, 0), (28, -4, 4.4, 1.25, 1.25, 0), (56, -18, 3.4, 1.42, 1.45, 0), (92, -18, 3.4, 1.42, 1.45, 0), (118, -4, 3.9, 1.30, 1.25, 0)],
              thankyou=[(0, 4, 3.9, 1.32, 1.35, 0)], stillthere=[(0, 32, 4.3, 1.12, .95, .12), (84, 32, 4.3, 1.12, .95, .12), (118, 16, 4.0, 1.28, 1.15, .08)], bow=[(0, 0, 4.6, 1.14, .85, 0), (62, 0, 4.6, 1.14, .85, 0), (80, 0, 3.8, 1.08, .85, 0), (96, 0, 3.8, 1.08, .85, 0), (118, 0, 4.4, 1.16, 1.0, 0)],
              goodside=[(0, 2, 4.2, 1.26, 1.20, 0), (50, 2, 4.2, 1.26, 1.20, 0), (74, 2, 3.6, 1.36, 1.30, 0)], notired=[(0, 0, 4.4, 1.12, .95, 0), (92, 0, 4.4, 1.12, .95, 0), (108, 0, 4.1, 1.24, 1.15, 0)], dusted=[(0, 5, 4.1, 1.27, 1.25, 0)])


def extra(eye):
    """The two shutters of his lens, as in ui/app/alive/eye.js."""
    return [f'bone x_shutter_01 {f} 0 {-(u - .34) * .050:.4f} 0 0 0 {-t}' for f, u, l, t in eye] + [f'bone x_shutter_02 {f} 0 {(l - .05) * .024:.4f} 0 0 0 {t * .4:.1f}' for f, u, l, t in eye]


BICEPS = dict(hL=(.10, .47, .22, 1), hR=(.10, .47, .22, 1), eL=(-.1, 1, -.30), eR=(-.1, 1, -.30), tL=-30, tR=-30, uL=(-4, 14), uR=(-4, 14))


@move('photocall', 118, hold=(.7, 60, [(14, 0, 0, 0), (22, 34, 2, 4), (44, 34, 2, 4), (54, -30, 2, -4), (78, -30, 2, -4), (90, 0, 0, 0)]))
def photocall(c):
    """Three poses for three photographers: left, right, and the one in front."""
    c.k(8, hip=(-.02, -.01, -.16), head=(-30, 8, 0)); front(c, 8, xL=.27, xR=-.27); c.k(20, **{**EASY, 'hip': (-.05, -.02, -.08), 'chest': (-70, 10, 0), 'head': (-120, 6, 0), 'hL': (.20, .43, -.36, 1), 'hR': (.17, .42, -.40, 1)})
    # one: double biceps, for the left side
    c.k(27, hip=(-.02, -.02, -.12), pel=(-84, 6, 0), chest=(-88, 20, 0), head=(-128, 10, 0), hL=(.34, .26, -.34, 1), hR=(.34, .26, -.34, 1), eL=(-.2, 1, -.4), eR=(-.2, 1, -.4), uL=(8, -4), uR=(8, -4))
    a = dict(hip=(-.06, -.02, -.055), pel=(-90, -2, -4), chest=(-100, -9, -7), head=(-140, -8, -6)); c.k(35, 'hit', hip=a['hip'], pel=a['pel']); c.k(37, 'hit', chest=(-102, -13, -8), head=(-142, -11, -7)); c.k(39, 'hit', **{**BICEPS, 'hL': (.10, .50, .26, 1), 'hR': (.10, .50, .26, 1)})
    c.k(44, **a, **BICEPS); c.k(54, **{**a, 'chest': (-100, -12, -7)}, **BICEPS); c.event(38, 'servo', .8).event(45, 'flash', 1)
    # two: the good shoulder and what hangs on it, for the right one
    c.k(60, hip=(.0, -.02, -.13), pel=(-66, 7, 0), chest=(-70, 20, 3), head=(-70, 10, 0), hR=(.36, .16, -.40, 1), hL=(.20, .42, -.34, 1), eR=(-.1, 1, -.5), eL=(-.5, 1, -.2), tL=20, tR=20, uL=(4, 0), uR=(10, -6))
    b = dict(hip=(.055, -.02, -.070), pel=(-54, -1, 5), chest=(-44, -6, 10), head=(-24, -8, 8)); arm = dict(hR=(.16, .52, .22, 1), eR=(.35, 1, -.35), tR=-40, uR=(8, 10), hL=(.05, .40, -.42, 1), eL=(-.7, 1, .1), tL=30, uL=(-8, 4))
    c.k(67, 'hit', hip=b['hip'], pel=b['pel']); c.k(69, 'hit', chest=(-41, -10, 11), head=(-21, -11, 9)); c.k(71, 'hit', **{**arm, 'hR': (.15, .54, .26, 1)}); c.k(76, **b, **arm); c.k(85, **{**b, 'chest': (-44, -10, 10)}, **arm); c.event(70, 'servo', .8).event(76, 'flash', 1)
    # three: you
    c.k(91, hip=(.0, -.02, -.13), pel=(-66, 7, 0), chest=(-74, 18, -4), head=(-74, 12, 0), hL=(.24, .30, -.30, 1), hR=(.24, .30, -.30, 1), eL=(-.4, 1, -.3), eR=(-.4, 1, -.3), tL=30, tR=30, uL=(6, -4), uR=(6, -4))
    d = dict(hip=(.0, -.05, -.045), pel=(-72, -2, 0), chest=(-82, -8, 4), head=(-90, -5, 10)); e = dict(HIPS)
    c.k(98, 'hit', hip=d['hip'], pel=d['pel']); c.k(100, 'hit', chest=(-83, -12, 5), head=(-91, -8, 11)); c.k(102, 'hit', **{**e, 'uL': (-10, 6), 'uR': (-10, 6)}); c.k(107, **d, **e); c.k(118, **d, **e); c.event(101, 'servo', .8).event(108, 'flash', 1)
    for f, *v in ((20, .1), (36, .34, .2), (56, .1), (70, .34, .2), (88, .1), (100, .05), (107, .05), (110, .95, .8), (114, .3, .15)): lids(c, f, *v)


@move('everyside', 149, hold=(.9, 60, [(20, 0, 0, 0), (32, 40, 2, 0), (58, 40, 2, 0), (72, -26, 2, 0), (92, -26, 2, 0), (106, 0, 0, 0)]))
def everyside(c):
    """Both fists up, one full turn in small heavy steps, so that every side gets a look. The lens finds you again over the shoulder."""
    up = dict(hL=(.13, .40, .54, 1), hR=(.13, .40, .54, 1), eL=(.1, 1, -.2), eR=(.1, 1, -.2), tL=-20, tR=-20, uL=(0, 20), uR=(0, 20)); Y0 = -70
    c.k(8, hip=(-.02, -.01, -.17), chest=(-44, 18, 0)); c.k(15, hip=(-.02, -.02, -.20), pel=(-62, 10, 0), chest=(-66, 26, 0), head=(-60, 14, 0), hL=(.32, .24, -.36, 1), hR=(.32, .24, -.36, 1), eL=(-.3, 1, -.5), eR=(-.3, 1, -.5), uL=(4, -6), uR=(4, -6))
    c.step('R', 6, 14, x=-.20, y=-.07, yaw=Y0 - 10, ref=0, lift=.05, heel=0, land='heel', peel=24); c.k(24, 'hit', hip=(.0, -.02, -.03), pel=(Y0, -2, 0)); c.k(26, 'hit', chest=(Y0, -8, 0), head=(Y0 - 4, -8, 0)); c.k(29, 'hit', **{**up, 'hL': (.13, .38, .60, 1), 'hR': (.13, .38, .60, 1)}); c.k(34, **up)
    c.event(28, 'fists_up', 1)
    import math as m
    n, st, t0 = 10, 9, 32
    for i in range(n):                                       # turning towards his right: the right boot opens, the left one follows
        q = 'R' if i % 2 == 0 else 'L'; a = Y0 - 36 * (i + 1); o = (-1 if q == 'R' else 1) * .20; w = a + (90 if q == 'L' else -90); r = m.radians(w)
        f = t0 + i * st + (12 if i > 4 else 0); c.step(q, f, f + 8, x=.235 * m.cos(r), y=-.03 + .235 * m.sin(r), yaw=a + (12 if q == 'L' else -12) - (10 if i < n - 1 else 0), ref=0, lift=.115, heel=0, land='flat', peel=26)
        s = m.radians(w + 180); k = .085; c.k(f + 3, hip=(k * m.cos(s), -.03 + k * m.sin(s), -.030)); c.k(f + 9, hip=(k * .4 * m.cos(r), -.03 + k * .4 * m.sin(r), -.105))
        g = 8 * (1 if q == 'L' else -1); c.k(f + 4, pel=(a + 22, 2, g * .6), chest=(a + 10, -3, -g)); c.k(f + 5, hL=add(up['hL'], (0, 0, -.09, 0)), hR=add(up['hR'], (0, 0, -.09, 0)))
        c.k(f + 9, hL=up['hL'], hR=up['hR'])
    B = Y0 - 180; c.k(83, 'hit', chest=(B, -13, 0), hip=(.0, -.03, -.035), pel=(B, -3, 0), hL=add(up['hL'], (0, .05, .06, 0)), hR=add(up['hR'], (0, .05, .06, 0))); c.k(88, chest=(B, -10, 0), hip=(.0, -.03, -.04), pel=(B, -2, 0), **up); c.event(82, 'servo', .8)      # and this is the back
    # the head stays with the crowd as long as it can, then whips round
    for f, y, p, r in ((40, -80, -4, 0), (56, -118, 0, 4), (64, -128, 2, 6), (72, -240, 0, 0), (84, -262, -6, 0), (92, -300, 0, -6), (102, -390, 2, -8), (112, -418, 2, -6), (126, -442, 0, 0)): c.k(f, head=(y, p, r))
    Z = Y0 - 360; c.k(140, 'hit', hip=(.0, -.03, -.03), pel=(Z, -2, 0), chest=(Z - 2, -9, 0)); c.k(149, hip=(.0, -.03, -.035), pel=(Z, -1, 0), chest=(Z, -6, 0), head=(Z - 14, -4, 3), **up)
    for f, *v in ((28, .05), (60, .3, .2), (92, .1), (132, .1), (143, .36, .22)): lids(c, f, *v)


@move('wetfloor', 142, hold=(.6, 60, [(20, 0, 0, 0), (30, 26, -2, -4), (62, 26, -2, -4), (76, 0, 0, 0)]))
def wetfloor(c):
    """The big victory stomp. The floor is wet. What you see now was planned."""
    front(c, 6, xL=.22, yL=-.02, wL=-66, xR=-.20, yR=-.06, wR=-104)
    c.k(18, **{**EASY, 'hip': (.0, -.02, -.06)}); c.k(28, hip=(-.03, -.02, -.12), pel=(-78, 5, 0), chest=(-80, 14, 0), head=(-86, 6, 0), hR=(.26, .34, -.34, 1), hL=(.22, .38, -.38, 1))
    # knee and fist go up together
    c.step('R', 30, 47, x=-.24, y=-.12, yaw=-100, ref=0); c.foot['R'] = [q for q in c.foot['R'] if q[0] <= 30]
    c.fk('R', 34, -.16, -.12, .16, -98, 26); c.fk('R', 41, -.14, -.22, .46, -96, 4); c.fk('R', 45, -.14, -.22, .47, -96, 0)
    c.k(41, hip=(.115, -.02, -.030), pel=(-84, -6, 6), chest=(-84, -12, 8), head=(-88, -10, 4), hR=(.13, .34, .58, 1), eR=(.1, 1, -.3), tR=-20, uR=(2, 20), hL=(.10, .42, -.36, 1), eL=(-.8, .9, -.2)); c.k(45, hip=(.115, -.02, -.026), chest=(-84, -13, 8), hR=(.13, .34, .60, 1)); c.event(40, 'servo', .7)
    # down it comes, and away it goes
    c.fk('R', 50, -.24, -.12, SOLE, -100, 0, m='hit'); c.event(50, 'stomp', .8).event(52, 'slip', 1)
    c.fk('R', 56, -.42, -.13, SOLE, -108, -3); c.fk('R', 66, -.62, -.12, SOLE, -116, 0); c.fk('R', 75, -.76, -.12, SOLE, -122, 0, m='flat'); c.info['skid'] = [('R', 50, 75)]
    c.k(50, hip=(.02, -.03, -.12), pel=(-84, 6, 0), chest=(-84, 12, 0), head=(-86, 8, 0), hR=(.30, .40, .10, 1))
    c.k(55, chest=(-80, -12, 18), head=(-86, 18, 10), hR=(.10, .52, .28, 1), hL=(.20, .54, .10, 1), eR=(-.2, .6, -.8), eL=(-.2, .6, -.8), gL=.1, gR=.1, tL=-20, tR=-20)
    c.k(58, hip=(-.05, -.03, -.22), pel=(-88, -6, 8)); c.k(62, chest=(-92, 30, -24), head=(-92, -16, -14), hR=(.34, .46, .36, 1), hL=(-.06, .50, .28, 1), uL=(0, 16), uR=(0, 16))
    c.k(66, hip=(-.10, -.03, -.35), pel=(-88, 8, -4)); c.k(68, chest=(-80, -8, 20), head=(-88, 14, 10), hR=(-.06, .50, .30, 1), hL=(.34, .46, .40, 1)); c.k(73, chest=(-90, 16, -14), head=(-92, -4, -8), hR=(.32, .50, .16, 1), hL=(.06, .54, .18, 1))
    c.k(77, 'hit', hip=(-.11, -.03, -.475), pel=(-88, 10, 4), chest=(-86, 20, -4), head=(-90, 2, -2), hR=(.26, .52, -.08, 1), hL=(.26, .52, -.04, 1)); c.event(77, 'thud', .7)
    c.k(82, hip=(-.115, -.03, -.455), pel=(-88, 8, 4), chest=(-86, 11, -2), head=(-92, -3, -2), hR=(.24, .53, -.02, 1), hL=(.24, .53, -.02, 1)); c.k(93, hip=(-.115, -.03, -.458), chest=(-86, 11, -2), head=(-92, -3, -2), hR=(.24, .53, -.03, 1), hL=(.24, .53, -.03, 1))
    # nobody move. The floor, was it? ...This is a pose.
    c.k(95, head=(-92, -3, -2)); c.k(99, 'hit', head=(-126, 40, 6)); c.k(105, head=(-126, 40, 6)); c.k(110, 'hit', head=(-90, 0, 0))
    e = dict(hip=(-.02, -.03, -.450), pel=(-88, 16, -8), chest=(-92, 34, -20), head=(-94, 2, -8), hL=(.38, .12, .09, 1), eL=(.45, .55, -1), tL=-60, gL=1, bL=(0, 0), uL=(10, 0), hR=(.10, .47, -.30, 1), eR=(-.6, 1, .1), tR=30, gR=1, uR=(-8, 4))
    c.k(111, hip=(-.09, -.03, -.46), chest=(-88, 18, -6), hL=(.36, .38, -.10, 1), hR=(.18, .50, -.26, 1), gL=1, gR=1, eL=(.1, .7, -1), eR=(-.5, 1, -.1), uL=(4, 6), uR=(0, 4)); c.k(121, 'hit', **{**e, 'chest': (-92, 37, -21)}); c.k(128, **e); c.k(142, **e); c.event(121, 'clank', .5)
    for f, *v in ((40, .3, .1), (50, .1), (54, 0, 0, -8), (94, 0, 0, -8), (97, 1, .9), (101, .1), (118, .36, .2), (136, .4, .25)): lids(c, f, *v)


@move('polish', 126, hold=(.6, 60, [(24, 0, 0, 0), (34, -34, -10, -6), (70, -34, -10, -6), (84, 0, 0, 0)]))
def polish(c):
    """A speck on the good shoulder. He breathes on it, polishes it with the glove, leans back to look, presents it."""
    c.step('R', 6, 15, x=-.25, y=-.12, yaw=-66, ref=0, lift=.05, heel=0, land='heel', peel=24); c.step('L', 17, 26, x=.24, y=.05, yaw=-20, ref=0, lift=.05, heel=0, land='heel', peel=22)
    low = dict(hL=(.18, .42, -.40, 1), hR=(.14, .41, -.43, 1), eL=(-.7, .8, -.5), eR=(-.7, .8, -.5), tL=20, tR=20, uL=(3, 0), uR=(3, 0))
    c.k(8, hip=(.03, -.01, -.13)); c.k(20, hip=(-.02, -.02, -.055), pel=(-48, 0, 0), chest=(-44, -3, 0), head=(-46, 0, 0), **low)
    c.k(26, head=(-46, 0, 0)); c.k(31, 'hit', head=(-104, 18, 8)); c.k(38, hip=(-.02, -.02, -.055), pel=(-48, 0, 0), chest=(-44, -3, 0), head=(-104, 18, 8), **low); c.event(31, 'servo', .4)            # ...what is that?
    c.k(46, chest=(-40, -10, -3), head=(-100, 6, 4), uR=(6, 8)); c.k(53, chest=(-36, 6, 9), head=(-104, 30, 16), uR=(12, 18), hR=(.16, .42, -.40, 1)); c.k(58, chest=(-36, 8, 9), head=(-104, 32, 16)); c.event(44, 'inhale', .6).event(53, 'breath', .8)
    c.k(53, hL=(.24, .32, -.20, 1), eL=(.1, 1, -.4)); on = (.36, -.15, .0, 1)
    r = dict(eL=(.75, .7, -.1), tL=70, bL=(-10, 0), uL=(24, 6), gL=.85); c.k(62, chest=(-46, 5, 8), head=(-100, 24, 12), hL=on, uR=(12, 16), **r)
    for i in range(6):                                       # small quick circles, the whole trunk helps
        f = 62 + i * 5; d = 1 if i % 2 else -1; c.k(f + 2.5, hL=add(on, (.02 * d, .10 * d, .05, 0)), chest=(-46 - 4 * d, 5, 8 + d), hip=(-.02 + .012 * d, -.02, -.06)); c.k(f + 5, hL=add(on, (-.02 * d, .02 * d, -.05, 0)))
        if i % 2 == 0: c.event(f + 2, 'rub', .4)
    c.k(92, hL=on, **r); c.k(92, chest=(-46, 5, 8), head=(-100, 24, 12), hip=(-.02, -.02, -.06))
    c.k(100, hL=(.40, .30, -.16, 1), eL=(-.1, 1, -.6), tL=30, bL=(0, 0), uL=(3, 0), gL=1, chest=(-34, -8, -6), head=(-108, 6, -10), hip=(.03, -.02, -.05)); c.k(108, chest=(-34, -8, -6), head=(-108, 8, 12), hL=(.28, .36, -.32, 1))      # looks at it from both sides
    e = dict(hip=(-.03, -.03, -.045), pel=(-50, -1, -3), chest=(-46, -7, -5), head=(-84, -6, -5), hR=(.08, .39, -.46, 1), uR=(10, 10), hL=(.07, .40, -.44, 1), eL=(-.6, 1, .1), tL=30, uL=(-6, 3))
    c.k(117, 'hit', **{**e, 'chest': (-43, -10, -6)}); c.k(126, **e); c.event(116, 'ting', .6)
    for f, *v in ((28, .1), (31, .42, .3), (44, .3, .2), (62, .2, .15), (98, .1), (106, .1), (116, .36, .25)): lids(c, f, *v)


@move('thankyou', 126, hold=(.8, 60, [(16, 0, 0, 0), (26, 22, 10, 4), (46, 22, 10, 4), (58, -20, 10, -4), (80, -20, 10, -4), (94, 0, 0, 0)]))
def thankyou(c):
    """Looks at the left glove, kisses it. Looks at the right glove, kisses that one too. Shows you both."""
    front(c, 6); c.k(17, **{**EASY, 'hip': (.0, -.02, -.065)}); low = dict(hL=EASY['hL'], hR=EASY['hR'], eL=EASY['eL'], eR=EASY['eR'])
    look = (.40, .30, -.02, 1); kiss = (.37, .13, .10, 1)

    def dear(f, q, y, side):
        """Holds the glove out and looks at it, then glove and mouth meet halfway; the lens closes."""
        A = 'h' + q; c.k(f, 'hit', **{A: add(look, (0, 0, .05, 0)), 'e' + q: (-.1, .8, -.9), 't' + q: -40, 'u' + q: (6, 4), 'g' + q: 1}); c.k(f + 4, **{A: look}); c.k(f + 2, head=(y, 16, 5 * side)); c.event(f - 2, 'servo', .4)
        c.k(f + 12, **{A: look}); c.k(f + 12, chest=(-70 + 6 * side, -5, 2 * side), head=(y, 12, 7 * side), hip=(.03 * side, -.02, -.055), pel=(-66 + 2 * side, 0, 2 * side))
        c.k(f + 19, 'hit', **{A: kiss, 'e' + q: (-.2, 1, -.6), 't' + q: -20}); c.k(f + 19, 'hit', chest=(-72 + 3 * side, 12, 2 * side)); c.k(f + 20, 'hit', head=(-80 + 6 * side, 27, 6 * side)); c.event(f + 20, 'kiss', .7)
        c.k(f + 29, **{A: kiss}); c.k(f + 29, chest=(-72 + 3 * side, 13, 2 * side), head=(-80 + 6 * side, 28, 6 * side)); lids(c, f + 2, .2); lids(c, f + 18, .9, .7); lids(c, f + 29, .9, .7); lids(c, f + 34, .15)
    dear(24, 'L', -48, 1); c.k(62, hL=low['hL'], eL=low['eL'], tL=20, uL=(3, 0)); c.k(50, hR=low['hR'], eR=low['eR'], tR=20, uR=(3, 0))
    dear(63, 'R', -108, -1)
    e = dict(hip=(.0, -.04, -.045), pel=(-70, -1, 0), chest=(-78, -5, 0), head=(-88, -2, 5), hL=(.36, .36, -.12, 1), hR=(.36, .36, -.12, 1), eL=(-.2, .9, -.8), eR=(-.2, .9, -.8), tL=-50, tR=-50, gL=1, gR=1, uL=(6, 4), uR=(6, 4))
    c.k(92, hL=(.22, .40, -.34, 1)); c.k(109, 'hit', **{**e, 'chest': (-78, -9, 0), 'hL': (.38, .36, -.08, 1), 'hR': (.38, .36, -.08, 1)}); c.k(118, **e); c.k(126, **e); c.event(107, 'servo', .5); lids(c, 118, .3, .2)


@move('stillthere', 126, hold=(.8, 60, [(20, 0, 0, 0), (32, 80, 10, 0), (52, 80, 10, 0), (66, 0, 0, 0)]))
def stillthere(c):
    """Good-hearted: bends down towards the loser, a glove behind the ear. Still running? Good. A thumb for him, and a shrug for the camera."""
    c.k(10, hip=(.0, -.01, -.13), pel=(-40, 6, 0), chest=(-38, 10, 0), head=(-10, 8, 0), hL=(.24, .36, -.30, 1), hR=(.16, .38, -.40, 1)); c.k(17, hip=(-.02, -.02, -.07), chest=(-44, -2, 0), head=(-6, 10, 0), hL=(.13, .39, -.45, 1), hR=(.13, .39, -.46, 1), eL=(-.7, .8, -.5), eR=(-.7, .8, -.5), tL=20, tR=20)
    c.step('R', 16, 25, x=-.10, y=-.17, yaw=-58, ref=0, lift=.05, heel=4, land='heel', peel=28); c.step('L', 28, 38, x=.44, y=.08, yaw=-14, ref=0, lift=.06, heel=0, land='heel', peel=26)
    c.k(28, hip=(.10, -.02, -.055), pel=(-36, 3, 0), chest=(-36, 6, 0), head=(-6, 20, 0))
    d = dict(hip=(.16, -.03, -.20), pel=(-30, 24, 2), chest=(-34, 48, 6), head=(-38, 26, 16)); ear = dict(hR=(.20, .42, .25, 1), eR=(.0, 1, -.2), tR=-60, bR=(-14, 0), gR=.08, uR=(2, 14), hL=(.38, .30, -.22, 1), eL=(-.2, 1, -.2), tL=60, gL=.5, uL=(8, 0))
    c.k(44, 'hit', hip=d['hip'], pel=d['pel']); c.k(47, **ear); c.k(48, chest=(-34, 51, 7), head=(-38, 28, 18)); c.k(53, **d); c.event(38, 'servo', .5)
    c.k(62, chest=(-34, 52, 8), head=(-36, 30, 20)); c.k(70, **{**d, 'head': (-38, 28, 19)}); c.k(72, **ear)                       # listens. Long.
    c.event(72, 'loser_hum', .3); c.k(78, head=(-34, 24, 6)); c.k(82, head=(-34, 33, 4)); c.k(86, head=(-34, 20, 2))                       # yes. There it is
    c.k(90, hip=(.10, -.03, -.10), pel=(-42, 5, 0), chest=(-46, 8, 0), hR=(.22, .38, -.26, 1), eR=(-.4, 1, -.4), tR=20, bR=(0, 0), gR=.6, uR=(3, 4), hL=(.30, .32, -.24, 1), eL=(-.3, .9, -.6), tL=10); c.k(96, chest=(-46, -4, 0), uL=(3, 10), uR=(3, 10)); c.k(103, chest=(-48, 3, 0), uL=(3, -2), uR=(3, -2)); c.event(94, 'sigh', .7)
    e = dict(hip=(.08, -.03, -.075), pel=(-50, 0, 2), chest=(-54, -2, 4), head=(-84, 4, 9), hL=(.46, .26, .0, 1), eL=(-.1, .7, -1), tL=-70, gL=1, uL=(6, 6), hR=(.13, .39, -.45, 1), eR=(-.7, .8, -.5), tR=20, gR=1, uR=(3, 0))
    c.k(108, head=(-14, 12, 0)); c.k(112, 'hit', **{k: v for k, v in e.items() if k != 'head'}); c.k(112, hL=(.48, .25, .04, 1)); c.k(118, 'hit', **{'head': e['head']}); c.k(126, **e); c.event(111, 'thumb', .5)
    for f, *v in ((20, .1), (30, 0, 0, -8), (76, 0, 0, -8), (84, .3, .2), (98, .9, .7), (104, .2), (120, .3, .2)): lids(c, f, *v)


@move('bow', 135, hold=(.7, 60, [(20, 0, 0, 0), (32, 26, 6, 0), (54, 26, 6, 0), (66, -26, 6, 0), (88, -26, 6, 0), (102, 0, 0, 0)]))
def bow(c):
    """Entrance, act, bow. A deep one, held for the applause. Only the lens comes up: are they still...? Then down again, a little deeper."""
    front(c, 6, xL=.21, xR=-.21, yL=-.05, yR=-.08, wL=-62, wR=-104)
    c.k(18, hip=(.0, -.02, -.055), pel=(-82, 0, 0), chest=(-84, -3, 0), head=(-86, 0, 0), hL=(.13, .39, -.462, 1), hR=(.13, .39, -.462, 1), eL=(-.7, .8, -.5), eR=(-.7, .8, -.5), tL=20, tR=20)
    c.k(27, hip=(.0, -.05, -.04), pel=(-86, -3, 0), chest=(-88, -12, 0), head=(-88, -10, 0), hR=(.22, .56, .12, 1), eR=(-.4, .7, -.7), tR=-60, gR=.1, hL=(.24, .46, -.12, 1), eL=(-.2, 1, -.3), gL=.4, uR=(-4, 10)); c.event(25, 'servo', .6)
    d = dict(hip=(.0, .085, -.115), pel=(-88, 28, 0), chest=(-88, 74, 0), head=(-88, 66, 0)); arm = dict(hR=(-.12, .52, .02, 1), eR=(-.6, .6, .4), tR=-60, gR=.1, uR=(-10, 6), hL=(.42, .06, -.16, 1), eL=(-.1, 1, -.3), tL=60, gL=1, uL=(8, 0))
    c.k(42, 'hit', hip=d['hip'], pel=d['pel']); c.k(44, chest=(-88, 77, 0)); c.k(46, **arm); c.k(47, head=(-88, 70, 0)); c.k(52, **d); c.k(64, **{**d, 'chest': (-88, 73, 0)}, **arm); c.event(44, 'bow', .7)
    c.k(68, chest=(-88, 72, 0), head=(-88, 66, 0)); c.k(74, 'hit', chest=(-88, 68, 0), head=(-90, 12, 0)); c.k(80, head=(-66, 14, 6)); c.k(87, head=(-112, 14, -6)); c.k(92, head=(-90, 14, 0), chest=(-88, 68, 0)); c.k(92, **{k: d[k] for k in ('hip', 'pel')}); c.k(92, **arm)
    c.k(100, 'hit', hip=(.0, .10, -.15), pel=(-88, 32, 0), chest=(-88, 82, 0)); c.k(102, 'hit', head=(-88, 76, 0)); c.k(100, hR=(-.16, .50, .06, 1), hL=(.46, .10, -.08, 1)); c.k(106, chest=(-88, 80, 0), head=(-88, 74, 0), hR=(-.14, .50, .04, 1)); c.event(99, 'bow', .5)
    e = dict(hip=(.0, -.05, -.04), pel=(-84, -2, 0), chest=(-86, -9, 0), head=(-88, -7, 4), hR=(.20, .54, -.16, 1), hL=(.20, .54, -.16, 1), eR=(-.5, .7, -.6), eL=(-.5, .7, -.6), tR=-70, tL=-70, gR=.1, gL=.1, uR=(-4, 6), uL=(-4, 6))
    c.k(119, 'hit', **{**e, 'chest': (-86, -12, 0)}); c.k(128, **e); c.event(117, 'servo', .5)
    for f, *v in ((40, .2), (50, .8, .6), (68, .8, .6), (74, 0, 0, -6), (94, 0, 0, -6), (100, .8, .6), (114, .1), (124, .3, .2)): lids(c, f, *v)


@move('goodside', 116, hold=(.35, 120, [(24, 0, 0, 0), (32, 48, -4, -5), (82, 48, -4, -5), (90, 0, 0, 0)]))
def goodside(c):
    """Dry. Drops the guard, turns the good shoulder to you, corrects it by a hand's width, twice, looks nobly into the distance. One glance: did you see it?"""
    c.k(10, hip=(-.02, -.02, -.09), chest=(-50, 3, 0), head=(-60, 4, 0)); low = dict(hL=(.13, .39, -.462, 1), hR=(.13, .39, -.462, 1), eL=(-.7, .8, -.5), eR=(-.7, .8, -.5), tL=20, tR=20, uL=(3, 0), uR=(3, 0)); c.k(16, **low); c.event(12, 'relay', 1)
    c.k(18, hip=(-.02, -.02, -.045), pel=(-70, 0, 0), chest=(-82, -1, 0), head=(-88, 0, 0)); c.k(28, hip=(-.02, -.02, -.045), pel=(-70, 0, 0), chest=(-84, -2, 0), head=(-90, 0, 4), **low)
    c.step('R', 7, 15, x=-.23, y=-.12, yaw=-82, ref=0, lift=.05, heel=0, land='heel', peel=24)
    c.step('L', 32, 40, x=.21, y=.06, yaw=-8, ref=0, lift=.04, heel=0, land='heel', peel=20); c.step('R', 43, 51, x=-.17, y=-.13, yaw=-52, ref=0, lift=.04, heel=0, land='flat', peel=20)
    c.k(36, hip=(-.05, -.03, -.05)); c.k(45, 'hit', pel=(-30, -1, 0), hip=(.02, -.01, -.045)); c.k(48, 'hit', chest=(-32, -7, 4), uR=(8, 8)); c.k(44, head=(-88, 0, 2)); c.k(56, hip=(-.01, -.03, -.045), pel=(-30, -1, 0), chest=(-32, -7, 4), head=(-86, -2, 2), uR=(8, 8), hR=(.13, .39, -.46, 1)); c.event(47, 'servo', .5)
    c.k(63, chest=(-32, -7, 4), head=(-86, -2, 2)); c.k(66, 'hit', chest=(-20, -8, 5), pel=(-27, -1, 0)); c.k(73, chest=(-20, -8, 5), head=(-82, -4, 0)); c.k(76, 'hit', chest=(-18, -9, 6), pel=(-26, -1, 0), uR=(10, 12)); c.event(65, 'servo', .3).event(75, 'servo', .2)
    c.k(78, head=(-80, -4, 0)); c.k(86, 'hit', head=(-36, -9, -3)); c.k(100, head=(-36, -9, -3)); c.k(106, 'hit', head=(-84, -5, 2)); c.k(116, hip=(-.01, -.03, -.045), pel=(-26, -1, 0), chest=(-18, -9, 6), head=(-84, -5, 2), uR=(10, 12), hR=(.13, .39, -.46, 1), hL=(.10, .40, -.46, 1))
    for f, *v in ((20, .1), (58, .1), (62, .3, .1), (78, .3, .1), (86, .5, .3), (101, .5, .3), (105, .05), (112, .4, .25)): lids(c, f, *v)


@move('notired', 135, hold=(2.1, 30, [(40, 0, 0, 0), (50, 24, 4, 0), (64, 24, 4, 0), (76, 0, 0, 0)]))
def notired(c):
    """After a close one. Out of breath, gloves on the knees. Notices you. Stands to attention: tired? Who? One knee disagrees."""
    front(c, 8, xL=.23, xR=-.23, yL=-.05, yR=-.08, wL=-58, wR=-104); c.k(14, hip=(-.03, -.02, -.09), chest=(-60, 12, 5), head=(-50, 22, 6)); c.k(22, hip=(.02, -.02, -.12), pel=(-74, 8, 0), chest=(-74, 24, -6), head=(-66, 30, -6), hL=(.32, .34, -.30, 1), hR=(.32, .34, -.30, 1), eL=(-.4, 1, -.3), eR=(-.4, 1, -.3))
    K = dict(hip=(.0, .10, -.205), pel=(-86, 30, 0), chest=(-86, 60, 0), head=(-84, 58, 0)); H = dict(hL=(.30, .30, -.12, 1), hR=(.30, .30, -.12, 1), eL=(.0, 1, .1), eR=(.0, 1, .1), tL=50, tR=50, uL=(4, 10), uR=(4, 10), gL=.7, gR=.7)
    c.k(32, 'hit', hip=(.0, .10, -.225), pel=(-86, 32, 0)); c.k(33, 'hit', chest=(-86, 65, 0), **H); c.k(35, head=(-84, 66, 0)); c.k(38, **K, **H); c.event(32, 'clank', .7)
    for i, f in enumerate((38, 53, 68)):                      # three breaths that lift the whole frame
        c.k(f + 6, chest=(-86, 47, 1.5), hip=(.0, .085, -.175), uL=(4, 20), uR=(4, 20), head=(-84, 48 - 4 * i, 0)); c.k(f + 12, 'hit', chest=(-86, 63, -1), hip=(.0, .10, -.212), uL=(4, 6), uR=(4, 6), head=(-84, 62 - 6 * i, 0)); c.event(f + 1, 'inhale', .6).event(f + 7, 'exhale', .9)
    c.k(84, head=(-86, 46, 0), chest=(-86, 60, 0)); c.k(88, 'hit', head=(-90, 8, 0)); c.k(92, chest=(-86, 60, 0), head=(-90, 8, 0), **{k: K[k] for k in ('hip', 'pel')}, **H)      # you are still here
    e = dict(hip=(.0, -.045, -.030), pel=(-86, -4, 0), chest=(-88, -14, 0), head=(-90, -12, 0)); c.k(95, hip=(.0, .10, -.235), pel=(-86, 31, 0), chest=(-86, 65, 0)); c.k(101, 'hit', hip=(.0, -.05, -.022), pel=e['pel']); c.k(103, 'hit', chest=(-88, -18, 0), head=(-90, -15, 0)); c.k(105, 'hit', **{**HIPS, 'uL': (-10, 10), 'uR': (-10, 10), 'gL': 1, 'gR': 1}); c.event(98, 'servo', 1)
    c.k(108, **e); c.k(109, hip=e['hip'], pel=e['pel']); c.k(112, 'hit', hip=(.055, -.04, -.115), pel=(-84, 2, 9), chest=(-88, -6, 4), head=(-88, -4, 0)); c.k(117, 'hit', hip=(-.004, -.045, -.026), pel=(-86, -4, -1), chest=(-88, -16, 0), head=(-90, -14, 0)); c.k(128, **e, **HIPS); c.event(111, 'knee', .6)
    for f, *v in ((30, .6, .4), (84, .5, .3), (88, 0, 0, -8), (96, .1), (111, 0, 0, -8), (118, .3, .2)): lids(c, f, *v)


@move('dusted', 88, hold=(.7, 60, [(24, 0, 0, 0), (36, 66, 12, 0), (56, 66, 12, 0), (70, 0, 0, 0)]))
def dusted(c):
    """After a throw. That's that: slaps the dust off both gloves, up and down, flicks one last grain away."""
    c.step('R', 6, 14, x=-.24, y=-.12, yaw=-84, ref=0, lift=.05, heel=0, land='heel', peel=24); c.step('L', 16, 24, x=.22, y=-.01, yaw=-34, ref=0, lift=.04, heel=0, land='heel', peel=22)
    c.k(12, hip=(-.02, -.02, -.10), pel=(-54, 3, 0), chest=(-58, 4, 0), head=(-30, 16, 0)); b = dict(hip=(.0, -.02, -.055), pel=(-62, 0, 0), chest=(-68, 5, 0), head=(-72, 26, 0)); c.k(24, **b)
    w = dict(eL=(-.1, 1, -.3), eR=(-.1, 1, -.3), tL=0, tR=0, gL=.15, gR=.15, uL=(12, 4), uR=(12, 4)); hi, lo = (.40, .18, -.06, 1), (.38, .18, -.36, 1); c.k(20, hL=(.38, .24, -.04, 1), hR=(.36, .24, -.34, 1), **w)
    for i, f in enumerate((26, 36, 46)):                     # the palms strike past each other
        A, B = ('L', 'R') if i % 2 == 0 else ('R', 'L'); c.k(f - 3, **{'h' + A: add(hi, (0, .05, .05, 0)), 'h' + B: add(lo, (0, .05, -.05, 0))}); c.k(f, 'lin', **{'h' + A: (.40, .175, -.16, 1), 'h' + B: (.40, .175, -.25, 1)}); c.k(f + 3, **{'h' + A: add(lo, (0, .05, -.05, 0)), 'h' + B: add(hi, (0, .05, .05, 0))}); c.event(f, 'clap', .7); c.k(f, chest=(-68 + (4 if i % 2 else -4), 6, 0), head=(-72, 27, 0))
    c.k(53, **w); c.k(56, hL=(.36, .30, -.14, 1), hR=(.36, .30, -.14, 1)); c.k(58, head=(-10, 18, 0), chest=(-62, 2, 0)); c.k(66, head=(-10, 18, 0))
    e = dict(hip=(.0, -.03, -.045), pel=(-62, -1, 0), chest=(-68, -7, 3), head=(-84, -3, 6)); c.k(70, 'hit', **HIPS); c.k(70, gL=1, gR=1); c.k(72, 'hit', chest=(-68, -10, 4)); c.k(76, 'hit', head=e['head']); c.k(88, **e, **HIPS); c.event(69, 'clank', .4)
    for f, *v in ((20, .15), (54, .1), (60, .25, .1), (74, .1), (84, .36, .25)): lids(c, f, *v)
