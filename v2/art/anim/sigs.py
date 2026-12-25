"""The other nine signature moves. Each one is solved on its own robot's skeleton
(KB_BODY=<robot>), with the engine's own root path, and exported next to it.
Imported by clips.py; every clip registers itself in clips.CLIPS."""
import math
import numpy as np
import solver as S
from solver import Clip, SOLE, FEET, STANCE
import clips as K
from clips import clip, contact, sole_at, CLIPS

cs = lambda a, b, c: (a, b, c, 1)                    # chest space, y outwards
OWNER = dict(sig_circuit_breaker='volt', sig_crimson_arc='ronin', sig_ascension='halo', sig_aftershock='titan', sig_sidewinder='viper',
             sig_rebound='echo', sig_cold_snap='frost', sig_gravity_well='anubis', sig_boiler_punch='brass', sig_rift_claw='onyx')


@clip
def sig_crimson_arc():
    """RONIN. Drops behind the hip with the hand on the hilt side, one held breath, then
    the draw: a flat arc from the left hip across the whole front at 14, frozen long at
    the end of the cut while the blade wave runs."""
    c = Clip('sig_crimson_arc', 46, 'sig_ronin', marks=[14], active=(14, 34), dist=2.6, react='hit_heavy', stun=20, cx=.40, cells=12, note='RONIN; the wave leaves at 14')
    c.k(5, hip=(-.06, -.02, -.330), pel=(-72, 14, 0), chest=(-112, 30, 4), head=(-10, 12, 0))
    c.k(10, hip=(-.075, -.02, -.352), pel=(-76, 15, 0), chest=(-119, 32, 5), head=(-10, 13, 0))
    c.k(14, hip=(.24, .0, -.300), pel=(-20, 16, 0), chest=(8, 26, 0), head=(-3, 10, 0), m='hit')
    c.k(17, hip=(.27, .0, -.310), pel=(-4, 15, 0), chest=(42, 22, -4), head=(-2, 9, 0))
    c.k(25, hip=(.26, .0, -.318), pel=(-5, 16, 0), chest=(40, 25, -4), head=(-2, 10, 0))
    c.k(31, hip=(.14, .0, -.260), pel=(-26, 11, 0), chest=(-10, 20, 0), head=(-6, 9, 0))
    # sword hand: hilt at the left hip, elbow tight, then one flat circle
    c.k(5, hR=cs(.26, -.17, -.36), eR=(.1, .9, -.4), tR=70, gR=.85); c.k(10, hR=cs(.25, -.20, -.37), gR=1.0, tR=70)
    c.k(12.4, hR=cs(.46, -.20, -.20), eR=(.2, .9, -.4)); c.k(14, hR=cs(.54, .16, .12), eR=(-.2, .8, -.6), tR=(60, 'hit'), uR=(12, 4), m='hit')
    c.k(17, hR=cs(.22, .56, .16), eR=(-.6, .8, -.6), uR=(-8, 9)); c.k(25, hR=cs(.20, .57, .13), tR=60, uR=(-8, 6))
    c.k(31, hR=cs(.40, .18, -.16), eR=(-.2, .7, -1), uR=(3, 2), tR=40)
    # the other hand holds the sheath and rips it back
    c.k(5, hL=cs(.12, .17, -.44), eL=(-.8, .8, .0), tL=40, gL=.9); c.k(11, hL=cs(.14, .17, -.44)); c.k(15, hL=cs(-.16, .30, -.40), eL=(-1, .5, .1), uL=(-8, 2)); c.k(25, hL=cs(-.14, .31, -.40), eL=(-1, .5, .1)); c.k(32, hL=(.30, .16, -.18), eL=(-.2, .6, -1), tL=18, uL=(4, 2))
    c.settle(37, 1.1, 5)
    c.step('L', .5, 5, x=.24, y=.10, yaw=-16, ref=0, lift=.03, land='flat', peel=12)
    c.hold('L', 11); c.step('L', 11, 13.8, x=.66, y=.13, yaw=-4, ref=0, lift=.06, land='heel', peel=24, heel=0); c.hold('L', 27); c.step('L', 27.5, 34, lift=.05, land='ball', peel=18)
    c.hold('R', 4, heel=20, yaw=-60).hold('R', 11.5, heel=30, yaw=-56).hold('R', 15, heel=58, yaw=-20).hold('R', 26, heel=56, yaw=-20); c.hold('R', 34, heel=22, yaw=-48); c.step('R', 34.5, 38, lift=.02, peel=30)
    c.ring(14, 'chest', (3, 0, 0), 9, .22)
    c.events += [(3, 'grip', .6), (13, 'whoosh', 1.0), (14, 'wave', 1.0), (33, 'sheathe', .6)]
    return c


@clip
def sig_ascension(dist=1.35):
    """HALO. Folds to the floor, then the whole length unwinds behind one fist: 360
    degrees around the body's axis on the way up, arms and legs drawn to a line,
    opens at the top and floats down onto the toes."""
    c = Clip('sig_ascension', 43, 'sig_halo', marks=[9], active=(9, 21), dist=dist, react='hit_launch', stun=24, cx=.42, cells=12, cz=1.35, zoom=.80, note='HALO; the engine lifts off at 6, lands at 36')
    H = c.H; x = dist - .23; z = 1.60; T = 360
    c.k(3.6, hip=(.03, -.02, -.420), pel=(-70, 20, 0), chest=(-104, 42, 0), head=(-10, 2, 0))
    c.k(6, hip=(.16, -.01, -.190), pel=(-40, 8, 0), chest=(-56, 18, 0), head=(-6, -12, 0))
    c.k(9, hip=(.33, .0, .02), pel=(6, -4, 2), chest=(22, -6, 8), head=(-2, -18, 4), m='hit')
    c.k(14, hip=(.33, .0, .05), pel=(130, -3, 0), chest=(158, -7, 5), head=(150, -26, 0), m='lin')
    c.k(21, hip=(.24, .0, .04), pel=(262, -2, 0), chest=(286, -5, 4), head=(330, -14, 0))
    c.k(28, hip=(.10, .0, .02), pel=(T - 46, 2, 0), chest=(T - 44, 4, 0), head=(T - 8, 18, 0))
    c.k(35.6, hip=(.02, -.01, -.06), pel=(T - 38, 5, 0), chest=(T - 32, 12, 0), head=(T - 7, 20, 0))
    c.k(38.6, hip=(-.02, -.012, -.300), pel=(T - 40, 14, 0), chest=(T - 33, 30, 0), head=(T - 7, 9, 0))
    c.k(43, hip=STANCE['hip'], pel=(T - 40, 8, 0), chest=(T - 34, 18, 0), head=(T - 7, 12, 0))
    c.k(3.6, hR=cs(.10, .20, -.44), eR=(-1, .4, -.4), tR=40, hL=cs(.36, -.10, .02), eL=(.1, .7, -.8))
    c.k(9, eR=(.1, .5, -1), tR=(-60, 'hit'), uR=(8, 18)); c.k(14, hR=cs(.10, .10, .60), eR=(.2, 1, -.3), uR=(4, 24), tR=-40); c.k(21, hR=cs(.08, .12, .60), uR=(4, 24), tR=-40)
    c.k(9, hL=cs(.10, .30, -.34), eL=(-.8, .7, -.3)); c.k(14, hL=cs(.02, .20, -.52), eL=(-.6, .9, -.2)); c.k(21, hL=cs(.02, .24, -.50))
    c.k(28, hR=cs(.16, .52, .22), hL=cs(.14, .54, .02), eR=(-.3, 1, -.2), eL=(-.3, 1, -.2), gL=.4, gR=.5, uR=(3, 6), tR=18); c.k(36, hR=cs(.20, .46, .00), hL=cs(.24, .44, .0), gL=.8, gR=.8)
    c.k(39.5, hL=(.36, .13, -.14), hR=(.11, -.19, -.13), eL=(-.1, .6, -1), eR=(-.25, .6, -1), gL=1, gR=1, uR=(3, 2))
    c.strike('R', [(0, (.3, -.2, .9)), (4, (.32, -.24, .80)), (6.8, (.78, -.12, 1.05)), (9, (x, 0, z), 'lin'), (10.5, (x - .02, .02, z + .22)), (13, (x - .20, .04, z + .40))], [(3, 0), (5, 1), (9, 1), (10, 1), (13, 0)])
    c.step('L', .3, 3, x=.42, y=.08, yaw=-20, ref=0, lift=.02, land='flat', peel=8)
    c.hold('L', 5, heel=30); c.fk('L', 7, .40, .08, SOLE + .06, -10, 60); c.hold('R', 3, heel=36); c.hold('R', 5, heel=62); c.fk('R', 6.6, -.10, -.12, SOLE + .06, -20, 72)
    for s in 'LR':
        c.fk(s, 20, .3, 0, 1.2); c.fk(s, 34, FEET[s][0] * 1.0, FEET[s][1], SOLE + .19, FEET[s][2] + T, 46, ref=43); c.fk(s, 35.9, FEET[s][0], FEET[s][1], SOLE, FEET[s][2] + T, 34, ref=43, m='hit')
        c.hold(s, 39, heel=6 if s == 'L' else 26); c.hold(s, 43, heel=0 if s == 'L' else 12)
        c.k(5.5, **{'kf' + s: 0}); c.k(8.5, **{'kf' + s: 1}); c.k(30, **{'kf' + s: 1}); c.k(34.4, **{'kf' + s: 0})
    c.legkey('L', 0, .10, .02, -.80, 40); c.legkey('L', 9, .30, .03, -.36, 60); c.legkey('L', 14, .12, .0, -.80, 66); c.legkey('L', 21, .02, .0, -.88, 70); c.legkey('L', 29, .20, .02, -.78, 48)
    c.legkey('R', 0, -.2, .02, -.80, 60); c.legkey('R', 9, -.12, .02, -.90, 70); c.legkey('R', 14, .0, .0, -.92, 74); c.legkey('R', 21, .08, .02, -.72, 74); c.legkey('R', 29, -.14, .03, -.78, 62)
    contact(c, 9, 'fistR', (x, 0, z), 10)
    c.events += [(6, 'launch', 1.0), (36, 'step_L', .8), (36.4, 'step_R', .8)]
    return c


@clip
def sig_aftershock():
    """TITAN. Heaves both fists overhead with the whole back, hangs there, then drops
    everything through the floor at 22. Straightens like a crane."""
    c = Clip('sig_aftershock', 55, 'sig_titan', marks=[22], active=(22, 40), dist=2.4, react='hit_heavy', stun=20, cx=.38, cells=12, note='TITAN; the ground wave leaves at 22')
    c.k(6, hip=(-.02, -.01, -.330), pel=(-46, 26, 0), chest=(-44, 52, 0), head=(-10, 22, 0))
    c.k(13, hip=(-.05, -.01, -.120), pel=(-50, -8, 0), chest=(-52, -18, 0), head=(-14, -12, 0))
    c.k(16.4, hip=(-.09, -.01, -.075), pel=(-50, -13, 0), chest=(-52, -28, 0), head=(-14, -14, 0))
    c.k(22, hip=(.16, .0, -.420), pel=(-22, 40, 0), chest=(-14, 78, 0), head=(-6, 44, 0), m='hit')
    c.k(24.5, hip=(.17, .0, -.405), pel=(-22, 38, 0), chest=(-14, 74, 0), head=(-6, 34, 0)); c.k(33, hip=(.165, .0, -.425), pel=(-22, 40, 0), chest=(-14, 79, 0), head=(-5, 26, 0))
    c.k(41, hip=(.08, -.01, -.280), pel=(-32, 20, 0), chest=(-26, 44, 0), head=(-7, 12, 0))
    c.k(6, hL=cs(.36, .10, -.44), hR=cs(.36, .10, -.44), eL=(-.2, 1, -.1), eR=(-.2, 1, -.1), tL=70, tR=70)
    c.k(10, hL=cs(.50, .12, .12), hR=cs(.50, .12, .12), uL=(4, 10), uR=(4, 10)); c.k(13.5, hL=cs(.16, .10, .62), hR=cs(.16, .10, .62), eL=(.6, 1, .2), eR=(.6, 1, .2), uL=(0, 24), uR=(0, 24)); c.k(16.4, hL=cs(-.08, .11, .56), hR=cs(-.08, .11, .56), uL=(-4, 26), uR=(-4, 26))
    c.k(22, eL=(-.2, 1, .1), eR=(-.2, 1, .1), uL=(14, -4), uR=(14, -4), tL=(70, 'hit'), tR=(70, 'hit')); c.k(34, tL=70, tR=70, uL=(12, -2), uR=(12, -2)); c.k(41, hL=(.32, .22, -.26), hR=(.18, -.24, -.30), eL=(-.2, .8, -.8), eR=(-.3, .8, -.8), tL=18, tR=18, uL=(4, 2), uR=(3, 2))
    for s, o in (('L', 1), ('R', -1)):
        c.strike(s, [(0, (.4, .2 * o, 1.2)), (16.4, (-.1, .1 * o, 2.1)), (19.2, (.52, .12 * o, 1.92)), (20.8, (.86, .12 * o, 1.05)), (22, (.80, .125 * o, .115), 'lin'), (24, (.80, .13 * o, .16)), (26, (.80, .125 * o, .115)), (36, (.79, .13 * o, .115)), (41, (.6, .2 * o, .6))], [(17, 0), (19.6, 1), (33, 1), (39, 0)])
    c.settle(46, 1.3, 5)
    c.step('L', 5, 10.5, x=.40, y=.20, yaw=-14, ref=0, lift=.05, land='heel', peel=14, heel=0); c.hold('L', 17.5, heel=-10); c.hold('L', 22, heel=0); c.hold('L', 38); c.step('L', 38.5, 45, lift=.04, land='ball', peel=14)
    c.hold('R', 6, heel=26).hold('R', 14, heel=0).hold('R', 18, heel=0); c.hold('R', 22, heel=46, yaw=-40).hold('R', 34, heel=44, yaw=-40).hold('R', 44, heel=22); c.step('R', 45, 50, lift=.02, peel=30)
    c.ring(22, 'chest', (0, -4, 0), 7, .20)
    c.events += [(10, 'servo', .8), (22, 'slam', 1.0), (22, 'wave', 1.0), (47, 'vent', .8)]
    contact(c, 22, 'fistR', (.80, -.125, .115), 23)
    return c


@clip
def sig_sidewinder(dist=1.39):
    """VIPER. Drops under everything and slides in on one hip behind an outstretched
    boot; legs, pelvis and the lean of the spine tell the whole story, so it still
    reads with both arms gone. Coils and springs up off the planted knee."""
    c = Clip('sig_sidewinder', 37, 'sig_viper', marks=[8], active=(8, 18), dist=dist, react='hit_low', stun=19, cx=.30, cells=12, cz=.80, note='VIPER; the engine slides the root from 0 to 12')
    x = dist - .20; z = .24; c.info['skid'] = [('L', 3, 30), ('R', 3, 30)]
    c.k(3, hip=(-.10, .0, -.400), pel=(-36, -8, 0), chest=(-44, 18, 2), head=(-8, 18, 0))
    c.k(8, hip=(.40, .02, -.715), pel=(-8, -52, -10), chest=(-24, -34, -8), head=(-4, 4, -4), m='hit')
    c.k(13, hip=(.42, .02, -.722), pel=(-7, -55, -11), chest=(-26, -38, -8), head=(-4, 3, -4)); c.k(18, hip=(.36, .02, -.715), pel=(-10, -50, -9), chest=(-28, -32, -6), head=(-5, 4, -3))
    c.k(22.5, hip=(.18, .01, -.640), pel=(-26, -14, -4), chest=(-34, 6, -2), head=(-7, 14, 0))
    c.k(26, hip=(.05, .0, -.430), pel=(-36, 18, 0), chest=(-34, 42, 0), head=(-7, 10, 0))
    c.k(3, hL=(.20, .30, -.16), hR=(.28, -.20, -.02)); c.k(8, hL=(-.20, .34, -.36), eL=(-1, .7, .0), gL=.3, hR=(.36, -.26, .16), eR=(-.1, .9, -.6)); c.k(18, hL=(-.20, .34, -.36), hR=(.34, -.28, .12)); c.k(23, hL=(-.04, .34, -.40), gL=.4); c.k(26.5, hL=(.30, .20, -.20), eL=(-.2, .7, -1), gL=1, hR=(.14, -.24, -.16))
    c.w['L'] = [(8, (c.R(8) - .12, .42, .06), ''), (13, (c.R(13) - .10, .42, .06), ''), (18, (c.R(18) - .12, .42, .06), ''), (22, (c.R(22) - .10, .40, .06), ''), (26, (c.R(26) + .1, .3, .3), '')]
    for f, w in ((5, 0), (8, 1), (21, 1), (25, 0)):
        c.k(f, kL=w)
    c.settle(29.5, 1.3, -5)
    P = sole_at((x, 0, z), 4, -76); P2 = sole_at((x + .02, 0, z), 4, -76); P3 = sole_at((x - .05, 0, z - .03), 4, -72)
    c.fk('R', 3, .06, -.12, .16, -12, -20); c.fk('R', 8, *P, 4, -76, m='hit'); c.fk('R', 13, *P2, 4, -76); c.fk('R', 18, *P3, 4, -72)
    c.fk('R', 22, .50, -.10, .16, -10, -20); c.fk('R', 26.5, -.12, -.16, SOLE + .05, -44, 36); c.fk('R', 29.5, *FEET['R'][:2], SOLE, FEET['R'][2], 34, ref=37, m='hit'); c.hold('R', 37, heel=12)
    c.fk('L', 3, .16, .13, SOLE, 10, 30); c.fk('L', 8, .10, .30, SOLE + .02, 84, 20); c.fk('L', 13, .12, .30, SOLE + .02, 86, 20); c.fk('L', 18, .10, .29, SOLE + .02, 80, 20); c.fk('L', 21, .22, .24, SOLE + .034, 34, 5, ref=37); c.fk('L', 26, FEET['L'][0], .10, SOLE, -10, 8, ref=37); c.hold('L', 37, heel=0)
    c.kpole['L'] = [(0, (1, .2, .2), ''), (8, (.5, 1, .5), ''), (18, (.5, 1, .5), ''), (24, (1, .4, .2), ''), (37, (1, .2, .2), '')]
    c.ring(8, 'chest', (0, -2.4, 0), 9, .25)
    contact(c, 8, 'soleR', (x, 0, z), 9)
    c.events += [(4, 'slide', 1.0), (26, 'step_L', .6), (29.5, 'step_R', .6)]
    return c


@clip
def sig_rebound(dist=1.72):
    """ECHO. A flash kick: bends the knees, throws the chest back and whips a straight
    leg up through the target at 12 while the body goes over backwards; tucks,
    comes round and lands on both boots at 28."""
    c = Clip('sig_rebound', 38, 'sig_echo', marks=[12], active=(12, 21), dist=dist, react='hit_launch', stun=20, cx=.42, cells=12, cz=1.25, zoom=.85, end=False, note='ECHO; the engine lifts off at 3, lands at 28')
    x = dist - .24; z = 1.42 - c.H(12); T = -360; o = lambda v: (v[0], v[1] + T, v[2])
    c.k(2.6, hip=(-.02, -.01, -.360), pel=(-40, 20, 0), chest=(-36, 42, 0), head=(-8, 4, 0))
    c.k(6.5, hip=(.20, .0, -.12), pel=(-26, -14, 0), chest=(-24, -20, 0), head=(-6, -10, 0))
    c.k(12, hip=(.66, .0, -.20), pel=(4, -66, -4), chest=(2, -88, 0), head=(0, -58, 0), m='lin')
    c.k(17, hip=(.40, .0, .10), pel=(-2, -188, -2), chest=(-4, -196, 0), head=(-4, -190, 0)); c.k(22, hip=(.10, .0, .10), pel=(-20, -290, 0), chest=(-18, -282, 0), head=(-6, -300, 0))
    c.k(27.4, hip=(-.02, -.01, -.110), pel=(-36, T + 4, 0), chest=(-30, T + 18, 0), head=(-7, T + 22, 0))
    c.k(30.6, hip=(-.02, -.012, -.330), pel=o((-38, 16, 0)), chest=o((-31, 36, 0)), head=o((-7, 10, 0))); c.k(34.5, hip=(-.02, -.01, -.150), pel=o((-40, 7, 0)), chest=o((-34, 17, 0)))
    c.k(38, hip=STANCE['hip'], pel=o(STANCE['pel']), chest=o(STANCE['chest']), head=o(STANCE['head']), **{k: v for k, v in STANCE.items() if k not in ('hip', 'pel', 'chest', 'head')})
    c.k(2.6, hL=(.20, .26, -.34), hR=(-.04, -.32, -.34), eL=(-.6, .8, -.5), eR=(-.6, .8, -.5)); c.k(7, hL=cs(.20, .40, .36), hR=cs(.14, .42, .36), eL=(-.3, 1, -.2), eR=(-.3, 1, -.2), uL=(4, 12), uR=(4, 12))
    c.k(12, hL=cs(.0, .50, .22), hR=cs(-.04, .50, .20), gL=.5, gR=.5); c.k(18, hL=cs(.30, .30, -.10), hR=cs(.30, .30, -.10)); c.k(26, hL=cs(.24, .46, .04), hR=cs(.18, .48, .04), gL=.8, gR=.8, uL=(4, 2), uR=(3, 2)); c.k(31.5, hL=(.36, .13, -.16), hR=(.11, -.20, -.14), eL=(-.1, .6, -1), eR=(-.25, .6, -1), gL=1, gR=1)
    P = sole_at((x, 0, z), 0, -118); c.foot['R'] = c.foot['R'][:1]
    c.hold('R', 2, heel=30); c.fk('R', 3.6, -.22, -.13, SOLE + .05, -40, 66); c.fk('R', 12, *P, 0, -118, m='lin', air=True); c.fk('R', 14, P[0] - .06, P[1], P[2] + .30, 0, -140, air=True)
    c.hold('L', 2, heel=20); c.fk('L', 3.6, .32, .10, SOLE + .05, -10, 60)
    for s in 'LR':
        c.fk(s, 20, .3, 0, 1.2); c.fk(s, 27, FEET[s][0], FEET[s][1], SOLE + .05, FEET[s][2], 24, ref=38); c.fk(s, 28.2, FEET[s][0], FEET[s][1], SOLE, FEET[s][2], 20 if s == 'R' else 6, ref=38, m='hit'); c.hold(s, 38, heel=0 if s == 'L' else 12)
        c.k(23.5, **{'kf' + s: 1}); c.k(27, **{'kf' + s: 0})
    c.k(2, kfL=0, kfR=0); c.k(5, kfL=1, kfR=1); c.k(8, kfR=1); c.k(12, kfR=(0, 'hit')); c.k(13.2, kfR=0); c.k(18.5, kfR=1)
    c.legkey('R', 0, -.2, .02, -.74, 60); c.legkey('R', 5, -.28, .02, -.70, 66); c.legkey('R', 9, .12, .01, -.80, 50); c.legkey('R', 12, .62, .0, -.64, 40); c.legkey('R', 16, .60, .02, -.60, 46); c.legkey('R', 20, .26, .04, -.36, 40); c.legkey('R', 25, .10, .03, -.62, 26)
    c.legkey('L', 0, .10, .02, -.74, 50); c.legkey('L', 5, .06, .02, -.80, 60); c.legkey('L', 10, .02, .02, -.76, 60); c.legkey('L', 13, .10, .04, -.52, 76); c.legkey('L', 18, .30, .04, -.40, 50); c.legkey('L', 25, .28, .03, -.62, 10)
    contact(c, 12, 'soleR', (x, 0, z), 12)
    c.events += [(3, 'launch', 1.0), (28, 'step_L', 1.0), (28, 'step_R', 1.0)]
    return c


@clip
def sig_cold_snap():
    """FROST. Gathers both palms at the rear hip and leans the whole mass behind them:
    a slow, planted two-handed push that keeps pushing while the ice front travels."""
    c = Clip('sig_cold_snap', 45, 'sig_frost', marks=[13], active=(13, 32), dist=2.6, react='hit_heavy', stun=20, cx=.40, cells=12, note='FROST; the ice front leaves at 13')
    c.k(6, hip=(-.10, -.02, -.300), pel=(-70, 10, 0), chest=(-104, 22, 0), head=(-9, 10, 0)); c.k(9, hip=(-.11, -.02, -.315), pel=(-72, 11, 0), chest=(-108, 24, 0), head=(-9, 10, 0))
    c.k(13, hip=(.28, .0, -.300), pel=(-10, 22, 0), chest=(-2, 22, 0), head=(-2, 8, 0), m='hit'); c.k(16, hip=(.30, .0, -.315), pel=(-9, 21, 0), chest=(-1, 17, 0), head=(-2, 9, 0))
    for f in range(19, 31, 3):                                 # it takes strength to hold the front
        c.k(f, hip=(.31 + .004 * (f - 19) / 3, .0, -.318), chest=(-1 + (1.2 if f % 2 else -1.2), 19 + (f - 19) * .5, 0), pel=(-9, 22, 0), head=(-2, 9, 0))
    c.k(35, hip=(.16, -.01, -.240), pel=(-28, 12, 0), chest=(-22, 20, 0), head=(-7, 10, 0))
    c.k(7, hL=cs(.36, -.10, -.28), hR=cs(.02, .30, -.34), eL=(.0, .9, -.6), eR=(-1, .6, -.1), gL=.15, gR=.15, bL=(-40, 0), bR=(-40, 0), tL=0, tR=0, uR=(-10, 2)); c.k(9.4, hL=cs(.34, -.10, -.28), hR=cs(.0, .30, -.34))
    c.k(13, hL=cs(.54, .06, .14), hR=cs(.54, .06, .12), eL=(-.2, 1, -.5), eR=(-.2, 1, -.5), gL=.02, gR=.02, bL=(-62, 0), bR=(-62, 0), uL=(15, 4), uR=(15, 4), m='hit'); c.k(16, hL=cs(.49, .07, .12), hR=cs(.49, .07, .10))
    c.k(30, hL=cs(.55, .06, .16), hR=cs(.55, .06, .14), gL=.02, gR=.02, bL=(-62, 0), bR=(-62, 0), uL=(16, 4), uR=(16, 4)); c.k(35.5, hL=(.40, .16, -.14), hR=(.24, -.20, -.18), eL=(-.1, .7, -1), eR=(-.2, .7, -1), gL=.8, gR=.8, bL=(0, 0), bR=(0, 0), uL=(4, 2), uR=(3, 2), tL=18, tR=18)
    c.settle(38, 1.1, -4)
    for ch in ('bL', 'bR'):
        c.k(45, **{ch: (0, 0)})
    c.step('L', .5, 5.5, x=.22, y=.12, yaw=-24, ref=0, lift=.03, land='flat', peel=12); c.hold('L', 9.4); c.step('L', 9.5, 12.8, x=.68, y=.15, yaw=-4, ref=0, lift=.06, land='heel', peel=22, heel=0); c.hold('L', 31); c.step('L', 31.5, 37.5, lift=.05, land='ball', peel=18)
    c.hold('R', 5, heel=8, yaw=-62).hold('R', 9.4, heel=20, yaw=-60).hold('R', 14, heel=54, yaw=-24).hold('R', 31, heel=50, yaw=-24).hold('R', 37, heel=24, yaw=-46); c.step('R', 37.5, 41.5, lift=.02, peel=30)
    c.ring(13, 'chest', (0, 3, 0), 8, .24)
    c.events += [(8, 'charge', .8), (13, 'wave', 1.0)]
    return c


@clip
def sig_gravity_well(dist=2.40):
    """ANUBIS. Both palms come up from the hips and open wide towards the opponent, the
    trunk leans out behind them; at 14 all ten fingers close on nothing and the whole
    machine throws itself backwards like a man on a rope: hips first, then the ribs,
    the elbows last, far past the hips. Two hauls: the second one takes him."""
    c = Clip('sig_gravity_well', 39, 'sig_anubis', marks=[14], active=(14, 19), dist=dist, react='hit_mid', stun=20, cx=.45, cells=12, note='ANUBIS; the pull starts at 14')
    c.k(4, hip=(-.09, -.02, -.260), pel=(-46, 14, 0), chest=(-42, 26, 0), head=(-10, 2, 0)); c.k(9, hip=(.16, .0, -.150), pel=(-14, 10, 0), chest=(-6, 6, 0), head=(-4, -6, 0)); c.k(12.6, hip=(.24, .0, -.170), pel=(-10, 18, 0), chest=(-2, 22, 0), head=(-2, 2, 0))
    c.k(14, hip=(.20, .0, -.205), pel=(-14, 16, 0), chest=(-4, 24, 0), head=(-2, 8, 0), m='hit')
    c.k(16.4, hip=(-.06, .0, -.300), pel=(-26, -10, 0)); c.k(17.4, chest=(-16, -16, -2), head=(-6, 10, 0))
    c.k(18.6, hip=(-.13, -.02, -.330), pel=(-34, -14, 0)); c.k(20, chest=(-34, -26, -3), head=(-9, 2, 0)); c.k(22.4, hip=(-.10, -.02, -.300), pel=(-38, -4, 0)); c.k(24, chest=(-40, -4, 0), head=(-9, 6, 0))
    for s, d in (('L', 0), ('R', .5)):
        h, e, g, t, b, u = (q + s for q in 'heгtbu'.replace('г', 'g'))
        c.k(4 + d, **{h: cs(.10, .44, -.42), e: (-.8, 1, -.2), g: .3, t: 20}); c.k(8.5 + d, **{h: cs(.40, .66, .04), e: (-.2, 1, -.5), g: .0, t: -30, b: (-24, 0), u: (4, 8)}); c.k(12.6 + d, **{h: cs(.60, .42, .12), g: .0, t: -34, b: (-34, 0), u: (14, 8)})
        c.k(14 + d * .6, **{h: cs(.58, .38, .08), g: (1.03, 'hit'), t: (-10, 'hit'), b: (16, 0), u: (14, 5)}, m='hit'); c.k(18 + d, **{h: cs(.12, .52, -.22), e: (-1, 1, -.1), t: -40, b: (8, 0), g: 1.03, u: (-14, 6)}); c.k(20.6 + d, **{h: cs(.02, .54, -.28), e: (-1, .9, .0), u: (-18, 4)})
        c.k(24.5 + d, **{h: cs(.22, .46, -.30), e: (-.8, 1, -.5), t: 0, b: (0, 0), g: 1, u: (-6, 0)}); c.k(29, **{b: (0, 0)})
    c.settle(29.5, 1.2, 5)
    c.hold('L', 3.6); c.step('L', 4, 8.5, x=.54, y=.16, yaw=-6, ref=0, lift=.05, land='heel', peel=16, heel=0); c.hold('L', 14); c.hold('L', 17.5, heel=-24); c.hold('L', 21, heel=-20); c.step('L', 21.5, 27.5, lift=.05, land='ball', peel=12)
    c.hold('R', 4, heel=6).hold('R', 9, heel=44, yaw=-34).hold('R', 14, heel=44, yaw=-34).hold('R', 17.5, heel=0, yaw=-58).hold('R', 25, heel=4, yaw=-58); c.step('R', 26, 31, lift=.02, peel=24)
    c.ring(18.5, 'chest', (0, -3, 0), 8, .24)
    c.events += [(9, 'charge', .8), (14, 'clench', 1.0), (18.5, 'pull', 1.0)]
    return c


@clip
def sig_boiler_punch(dist=1.88):
    """BRASS. Swings the piston arm once around like a crank, screws himself down on the
    rear boot, points at the target with the other hand, then one enormous stride and
    the ram goes off at 18. It carries him past his own balance."""
    c = Clip('sig_boiler_punch', 48, 'sig_brass', marks=[18], active=(18, 23), dist=dist, react='hit_heavy', stun=26, cx=.45, cells=12, note='BRASS')
    x = dist - .24; z = 1.26
    c.k(5, hip=(.02, -.01, -.130), pel=(-46, -2, 0), chest=(-52, -6, 6), head=(-8, 4, 0)); c.k(10, hip=(-.12, -.02, -.340), pel=(-72, 14, 0), chest=(-112, 26, -8), head=(-10, 8, 0)); c.k(13.6, hip=(-.14, -.02, -.360), pel=(-74, 15, 0), chest=(-117, 28, -9), head=(-10, 8, 0))
    c.k(18, hip=(.56, .0, -.320), pel=(-2, 20, 2), chest=(34, 30, 6), head=(-1, 10, 2), m='hit'); c.k(20, hip=(.61, .0, -.335), pel=(2, 21, 2), chest=(42, 33, 7), head=(-1, 10, 2))
    c.k(26, hip=(.62, .0, -.350), pel=(8, 28, 2), chest=(54, 50, 8), head=(-2, 20, 0)); c.k(33, hip=(.44, .0, -.290), pel=(-18, 18, 0), chest=(4, 34, 2), head=(-5, 14, 0))
    c.k(2.5, hR=cs(.36, .22, .20), eR=(-.1, .9, -.6)); c.k(5, hR=cs(.10, .26, .60), eR=(.2, 1, .0), uR=(2, 22)); c.k(7.6, hR=cs(-.34, .44, .26), eR=(-.5, 1, .2), uR=(-10, 12)); c.k(10.5, hR=cs(-.30, .32, -.32), eR=(-1, .5, .2), uR=(-15, 2), tR=20); c.k(13.8, hR=cs(-.34, .30, -.32), eR=(-1, .4, .3), uR=(-16, 2))
    c.k(18, eR=(-.1, .8, -.7), tR=(84, 'hit'), uR=(15, 3)); c.k(24, tR=84, uR=(15, 3)); c.k(30, hR=cs(.38, .16, -.24), eR=(-.4, .8, -.8), tR=30, uR=(4, 2))
    c.strike('R', [(0, (.3, -.2, 1.2)), (14.5, (.10, -.30, 1.10)), (16.4, (.86, -.16, 1.20)), (18, (x, 0, z), 'lin'), (19.4, (x - .03, 0, z)), (20.4, (x + .05, 0, z)), (23, (x + .02, .0, z - .03)), (28, (x - .3, .05, z - .3))], [(14.2, 0), (17, 1), (23, 1), (28, 0)])
    c.k(5, hL=(.34, .20, -.14)); c.k(10, hL=(.54, .02, .06), eL=(-.1, .8, -.8), gL=.5, tL=50, uL=(10, 4)); c.k(13.8, hL=(.55, .02, .06), gL=.4, tL=50); c.k(18, hL=cs(-.10, .32, -.26), eL=(-1, .6, -.2), gL=1, tL=10, uL=(-8, 2)); c.k(26, hL=cs(-.06, .36, -.20), eL=(-1, .7, -.2)); c.k(33, hL=(.30, .20, -.18), eL=(-.2, .7, -1), tL=18, uL=(4, 2))
    c.settle(38.5, 1.4, 7)
    c.hold('L', 4); c.step('L', 5, 10, x=.20, y=.10, yaw=-24, ref=0, lift=.05, land='flat', peel=14); c.hold('L', 14, heel=0); c.step('L', 14.1, 17.6, x=.98, y=.14, yaw=-4, ref=0, lift=.10, land='heel', peel=26, heel=0); c.hold('L', 31); c.step('L', 31.5, 38, lift=.05, land='ball', peel=20)
    c.hold('R', 5, heel=4).hold('R', 10, heel=10, yaw=-70).hold('R', 13.8, heel=16, yaw=-70); c.step('R', 14.6, 18, x=.14, y=-.16, yaw=-20, ref=0, lift=.02, heel=54, peel=56); c.hold('R', 24, heel=58, yaw=-20)
    c.step('R', 24.5, 29.5, x=.06, y=-.30, yaw=-30, ref=0, lift=.06, heel=20, peel=50); c.hold('R', 36.5, heel=20); c.step('R', 37, 42.5, lift=.04, peel=30)
    c.ring(18, 'chest', (-3.4, 0, -1), 10, .26).ring(20.4, 'chest', (-3.4, 1, 0), 10, .26)
    contact(c, 18, 'fistR', (x, 0, z), 19)
    c.events += [(5, 'crank', .8), (12, 'pressure', 1.0), (17.6, 'step_L', 1.0), (20, 'recoil', 1.0), (30, 'vent', 1.0)]
    return c


@clip
def sig_rift_claw(dist=1.46):
    """ONYX. Sinks onto all fours, springs flat over the floor when the engine fires the
    root at 7, and rakes twice: the right claw up across the body at 11, the left one
    down behind it at 15."""
    c = Clip('sig_rift_claw', 42, 'sig_onyx', marks=[11], active=(11, 19), dist=dist, react='hit_heavy', stun=20, cx=.42, cells=12, note='ONYX; the engine fires the root at 7')
    x = dist - .24; z = 1.30; c.info['skid'] = [('L', 7, 30), ('R', 7, 30)]; claw = dict(gL=.36, gR=.36)
    c.k(5.5, hip=(-.12, -.02, -.470), pel=(-44, 40, 0), chest=(-58, 72, 0), head=(-10, 26, 0), **claw); c.k(7, hip=(-.10, -.02, -.450), pel=(-42, 38, 0), chest=(-60, 68, 0), head=(-10, 24, 0))
    c.k(11, hip=(.28, .0, -.190), pel=(-4, 14, 2), chest=(26, 18, 8), head=(-2, 8, 2), m='hit'); c.k(13, hip=(.30, .0, -.170), pel=(4, 8, 3), chest=(48, 6, 10), head=(0, 4, 3))
    c.k(15.5, hip=(.31, .0, -.260), pel=(-46, 20, -2), chest=(-66, 38, -8), head=(-4, 14, -2)); c.k(19, hip=(.31, .0, -.300), pel=(-56, 24, -2), chest=(-90, 48, -8), head=(-6, 18, -2)); c.k(25, hip=(.18, .0, -.270), pel=(-46, 16, 0), chest=(-52, 32, 0), head=(-7, 13, 0))
    c.k(5.5, hR=cs(-.24, .36, -.34), eR=(-1, .7, .2), hL=(.40, .14, -.46), eL=(-.2, .9, -.3), tR=-10, tL=60); c.k(7.2, hR=cs(-.28, .36, -.30), hL=(.38, .14, -.44))
    c.k(9.6, tR=-20); c.k(11, eR=(.0, .8, -.8), tR=-40, uR=(14, 8)); c.k(14.5, hR=cs(.10, -.02, .46), eR=(.4, 1, -.1), uR=(6, 16)); c.k(19, hR=cs(-.20, .34, -.16), eR=(-1, .7, .0), uR=(-10, 4), tR=20); c.k(26, hR=(.13, -.20, -.14), eR=(-.2, .6, -1), uR=(3, 2), tR=18)
    c.strike('R', [(0, (.3, -.2, .8)), (8, (.10, -.46, .70)), (9.6, (.72, -.34, .92)), (11, (x, -.02, z), 'lin'), (12.2, (x - .06, .22, z + .22)), (14, (x - .36, .34, z + .50))], [(7.6, 0), (9.6, 1), (11.8, 1), (14, 0)])
    c.k(10.5, hL=cs(.0, .44, .10), eL=(-.6, 1, .2), uL=(-10, 14)); c.k(13, hL=cs(.10, .40, .46), eL=(-.2, 1, .3), uL=(0, 20), tL=20); c.k(15.5, hL=cs(.54, .04, .06), eL=(-.1, .9, -.3), uL=(14, 4), tL=50, m='hit'); c.k(18.5, hL=cs(.30, -.14, -.36), eL=(.1, 1, -.1), uL=(10, -4)); c.k(26, hL=(.34, .14, -.14), eL=(-.1, .6, -1), uL=(4, 2), tL=18)
    c.k(22, **claw); c.k(28, gL=1, gR=1)
    c.settle(31, 1.2, -6)
    c.step('L', .5, 5, x=.24, y=.14, yaw=-10, ref=0, lift=.02, land='flat', peel=12, heel=20); c.hold('L', 7, heel=30); c.fk('L', 9, .40, .12, SOLE + .10, -6, 6); c.fk('L', 11, .66, .12, SOLE, -4, -14, m='hit'); c.fk('L', 13, .66, .12, SOLE, -4, 0); c.fk('L', 18, .62, .12, SOLE, -4, 0); c.fk('L', 24, .55, .12, SOLE, -4, 0); c.hold('L', 26); c.step('L', 26.2, 31.5, lift=.04, land='ball', peel=16)
    c.hold('R', 5, heel=48, yaw=-40).hold('R', 7, heel=64, yaw=-30); c.fk('R', 9.4, -.46, -.18, SOLE + .16, -20, 78); c.fk('R', 12, -.18, -.18, SOLE, -16, 54, m='hit'); c.fk('R', 18, -.22, -.18, SOLE, -26, 48); c.fk('R', 24, -.24, -.18, SOLE, -40, 36); c.hold('R', 31); c.step('R', 31.2, 35.5, lift=.02, peel=36)
    c.ring(11, 'chest', (3, 0, 1), 10, .24)
    contact(c, 11, 'fistR', (x, -.02, z), 11)
    c.events += [(7, 'launch', 1.0), (11, 'claw', 1.0), (15, 'claw', .8), (11, 'step_L', .8)]
    return c


# ------------------------------------------------------------------- the other two throw styles
def _over(name, other, style, path, arm=None):
    """Victim of the two rolling throws: goes head first over the thrower, a full turn,
    lands on his back at 24 and lets the rest of the turn carry him to his feet."""
    x_, y = K.victim_root(np.arange(45), style=style); hz = S.RIG.hipz
    loc = lambda f, X, Z, sg: (sg * (X - float(np.interp(f, np.arange(45), x_))), 0, Z - hz - float(np.interp(f, np.arange(45), y)))
    a = Clip(name, 12, ry=y[:13], start=False, end=False); a.k(0, **STANCE)
    a.k(0, hip=(-.02, -.01, -.150), pel=(-34, 6, 0), chest=(-20, 12, 0), head=(-4, 6, 0), hL=(.30, .26, .02), hR=(.24, -.26, .0), eL=(-.4, 1, -.3), eR=(-.4, 1, -.3), gL=.6, gR=.6, loose=.5, jaw=8)
    for f, X, Z, pit in [q for q in path if 0 < q[0] < 12]:
        w = float(S.smooth(f / 7)); a.k(f, hip=loc(f, X, Z, -1), pel=(-34 * (1 - w), pit, 0), chest=(-20 * (1 - w), pit + 12, 0), head=(-4, pit + 2, 0))
    X, Z, pit = [q[1:] for q in path if q[0] == 12][0]
    T = dict(hip=loc(12, X, Z, -1), pel=(0, pit, 0), chest=(0, pit + 10, 0), head=(0, pit + 24, 0), hL=cs(.30, .42, .30), hR=cs(.26, .44, .24), eL=(-.3, 1, .0), eR=(-.3, 1, .0), gL=.3, gR=.3)
    a.k(5, hL=cs(.34, .36, .20), hR=cs(.36, .30, .24)); a.k(12, m='lin', **T)
    LA = {'L': ((0, .30, .02, -.60, 10), (3.5, .10, .03, -.76, 46), (7, -.12, .06, -.74, 62), (12, .22, .10, -.60, 46)), 'R': ((0, -.26, .02, -.60, 40), (3.5, -.10, .03, -.74, 60), (7, .04, .06, -.76, 58), (12, .02, .10, -.76, 60))}
    for s, k in LA.items():
        for q in k:
            a.legkey(s, *q)
        a.k(0, **{'kf' + s: 0}); a.k(3, **{'kf' + s: 1}); a.k(12, **{'kf' + s: 1}); a.place(s, 0); a.hold(s, 1.5, heel=30); a.hold(s, 12, heel=40)
    b = Clip(name, 12, ry=y[12:25], start=False, end=False); b.k(0, **STANCE); b.k(0, m='lin', **K.flipped(T)); b.k(0, loose=.6, kfL=1, kfR=1)
    for f, X, Z, pit in [q for q in path if 12 < q[0] <= 24]:
        b.k(f - 12, 'lin' if f == 24 else '', hip=loc(f, X, Z, 1), pel=(180, pit, 0), chest=(180, pit + (10 if f < 24 else 2), 0), head=(180, pit + (20 if f < 24 else -8), 0))
    b.k(5, hL=cs(.16, .50, .28), hR=cs(.10, .52, .34)); b.k(12, hL=cs(.10, .56, .10), hR=cs(.10, .56, .12), gL=.5, gR=.5, jaw=(9, 'hit'))
    for s, k in (('L', ((0, *LA['R'][-1][1:]), (5, .30, .08, -.64, 30), (9, .46, .08, -.54, 6), (12, .42, .08, -.56, 4))), ('R', ((0, *LA['L'][-1][1:]), (5, .14, .10, -.72, 40), (9, .34, .10, -.62, 14), (12, .52, .10, -.48, 4)))):
        for q in k:
            b.legkey(s, *q)
        b.place(s, 0)
    if arm:                                                    # the arm he is pulled by; right before the flip, left after it
        a.w['R'] = [(f, (float(np.interp(f, np.arange(45), x_)) - X, Y, Z), '') for f, X, Y, Z in arm if f <= 12]
        b.w['L'] = [(f - 12, (X - float(np.interp(f, np.arange(45), x_)), Y, Z), '') for f, X, Y, Z in arm if f >= 12]
        a.k(0, kR=0); a.k(3.5, kR=.9); a.k(12, kR=.9); b.k(0, kL=.9); b.k(2.5, kL=.9); b.k(5.5, kL=0)
    d = Clip(name, 20, start=False, end=False); d.k(0, **STANCE); d.k(0, kfL=1, kfR=1, loose=.6)
    e = lambda yw, p, r=0: (yw, 360 + p, r)
    X, Z, _ = [q[1:] for q in path if q[0] == 24][0]; h0 = loc(24, X, Z, 1)
    d.k(0, hip=h0, pel=e(180, -90), chest=e(180, -87), head=e(180, -90), hL=cs(.10, .56, .10), hR=cs(.10, .56, .12), eL=(-.1, .7, -.9), eR=(-.1, .7, -.9), gL=.5, gR=.5, jaw=9, m='go')
    d.k(1.8, hip=(h0[0], 0, h0[2] + .055), pel=e(180, -97), chest=e(180, -92), head=e(180, -84)); d.k(4.2, hip=(h0[0] - .01, 0, h0[2]), pel=e(180, -84), chest=e(180, -66), head=e(180, -40), hL=cs(.10, .50, -.20), hR=cs(.10, .52, -.20), jaw=0)
    d.k(7.5, hip=(-.10, 0, -.640), pel=e(186, -34), chest=e(190, 8), head=e(196, 14), hL=cs(.34, .30, -.20), hR=cs(.30, .34, -.22), eL=(-.2, .9, -.5), eR=(-.2, .9, -.5), gL=.8, gR=.8)
    d.k(10.5, hip=(-.13, .02, -.430), pel=e(216, 18), chest=e(230, 44), head=e(262, 16), hL=cs(.32, .20, -.22), hR=cs(.26, .26, -.26)); d.k(14, hip=(-.03, .0, -.330), pel=e(284, 16), chest=e(304, 38), head=e(346, 12), hL=(.38, .14, -.14), hR=(.10, -.22, -.14), gL=1, gR=1)
    d.k(17.2, hip=(-.02, -.01, -.180), pel=e(317, 9), chest=e(326, 22), head=e(353, 10), eL=(-.05, .42, -1), eR=(-.15, .5, -1))
    d.k(20, hip=STANCE['hip'], pel=e(320, 8), chest=e(326, 18), head=e(353, 12), **{k: v for k, v in STANCE.items() if k not in ('hip', 'pel', 'chest', 'head')})
    for s, k in (('L', ((0, .42, .08, -.56, 4), (3, .24, .08, -.66, 14), (5, .34, .05, -.42, 10), (8, .42, .04, -.36, 0))), ('R', ((0, .52, .10, -.48, 4), (3, .36, .10, -.56, 14), (5, .40, .06, -.36, 14), (8, .44, .04, -.30, 0)))):
        for q in k:
            d.legkey(s, *q)
        d.foot[s] = []; d.k(5.5, **{'kf' + s: 1}); d.k(7.6, **{'kf' + s: 0})
    d.fk('L', 0, -.40, -.12, SOLE, 190, 0); d.hold('L', 9.6, yaw=196, heel=16); d.fk('L', 11.6, .02, -.26, .13, 268, 26); d.fk('L', 13.8, FEET['L'][0], FEET['L'][1], SOLE, 350, 10, m='hit'); d.hold('L', 20, heel=0)
    d.fk('R', 0, -.34, .16, SOLE, 172, 10); d.hold('R', 11, yaw=210, heel=30); d.hold('R', 13.6, yaw=258, heel=36); d.fk('R', 15.2, -.28, .0, .08, 286, 34); d.fk('R', 17, FEET['R'][0], FEET['R'][1], SOLE, 308, 30, m='hit'); d.hold('R', 20, heel=12)
    d.events = [(6, 'step_L', .6), (13.8, 'step_L', .7), (17, 'step_R', .6)]
    return K._thrown_clip(name, other, style, y, a, b, d)


@clip
def thrown_shoulder():
    return _over('thrown_shoulder', 'throw_lift_shoulder', 'shoulder', [(3, 1.04, .90, 22), (5.5, .66, 1.05, 52), (8.5, .36, 1.42, 104), (12, -.02, 1.66, 164), (16, -.90, 1.60, 214), (20, -1.62, .96, 250), (24, -1.98, .176, 270)], ARM)


@clip
def thrown_vault():
    return _over('thrown_vault', 'throw_lift_vault', 'vault', [(3.5, 1.00, .92, 24), (6, .72, 1.00, 52), (8.5, .42, 1.18, 88), (12, -.10, 1.74, 150), (16, -1.04, 1.92, 204), (20, -1.66, 1.22, 248), (24, -1.98, .176, 270)])


ARM = [(0, .62, -.16, 1.25), (3, .46, -.14, 1.30), (5.5, -.06, -.10, 1.24), (8.5, -.46, -.06, .96), (12, -.62, -.03, .66), (14.5, -.72, .0, .52), (18, -.9, .0, .5)]


@clip
def throw_lift_shoulder():
    """Shoulder throw of the fast frames. Clamp one arm, spin in with the back to the
    opponent and the hips under his belt, legs straighten, trunk folds: he is levered over
    the shoulder on his own arm."""
    a = Clip('throw_lift_shoulder', 12, start=False, end=False); a.k(0, **STANCE); G = dict(gL=.7, gR=.7)
    a.k(0, hip=(.24, .0, -.225), pel=(-14, 17, 0), chest=(-6, 35, 0), head=(-3, 6, 0), eL=(-.1, 1, -.5), eR=(-.1, 1, -.5), tL=30, tR=30, uL=(12, 2), uR=(12, 2), loose=0, **G)
    a.k(2, uL=(12, 2)); a.k(4, uL=(14,-4)); a.k(3, hip=(.26, .0, -.330), pel=(-88, 12, 0), chest=(-80, 20, 0), head=(-64, 8, 0)); a.k(5.6, hip=(.22, .0, -.390), pel=(-168, 20, 0), chest=(-172, 30, 0), head=(-164, 14, 0), uL=(22, -8), uR=(8, 6))
    a.k(8.5, hip=(.18, .0, -.210), pel=(-180, 40, 0), chest=(-182, 66, 0), head=(-180, 40, 0), uL=(20, -20), uR=(8, 4))
    T = dict(hip=(.18, .0, -.150), pel=(-180, 62, 0), chest=(-180, 98, 0), head=(-180, 66, 0), eL=(-.4, 1, -.1), eR=(-.4, 1, -.1), uL=(10, 0), uR=(10, 0), tL=(30,), tR=(30,)); a.k(12, m='lin', **T)
    for s, o in (('L', 1), ('R', -1)):
        far = lambda f: float(S.smooth(f / 4) * (1 - S.smooth((f - 9) / 3))) if s == 'L' else 0          # the near glove takes the wrist first, then slides up beside the other
        a.w[s] = [(f, (X + (.10 if s == 'R' else -.08) * float(S.smooth(f / 4)) - .15 * far(f), Y + (.16 * o) * (1 - float(S.smooth(f / 5))) + .03 * o + .10 * far(f), Z), '') for f, X, Y, Z in ARM if f <= 12]
        a.w[s][0] = (0, tuple(K._on('thrown_shoulder', 0, 'spine_03', (.115, .185 * o, S.RIG.h[S.RIG.i['spine_03']][2] + .18))), ''); a.k(0, **{'k' + s: 1}); a.k(12, **{'k' + s: 1})
    a.fk('L', 0, .50, .12, SOLE, -10, 0); a.hold('L', 2.4, yaw=-50, heel=20); a.fk('L', 4, .30, -.08, .10, -120, 26); a.fk('L', 5.6, .16, -.17, SOLE, -176, 10, m='hit'); a.hold('L', 12, yaw=-180, heel=6)
    a.fk('R', 0, -.20, -.16, SOLE, -36, 40); a.hold('R', .8, heel=50); a.fk('R', 2, .10, -.06, .10, -84, 40); a.fk('R', 3.4, .34, .10, SOLE, -140, 20, m='hit'); a.hold('R', 5.6, yaw=-176, heel=14); a.hold('R', 12, yaw=-182, heel=10)
    b = Clip('throw_lift_shoulder', 29, start=False, end=True); b.k(0, **STANCE); b.k(0, m='lin', **K.flipped(T, -360)); b.k(0, loose=0, **G)
    b.k(3.4, hip=(-.24, .0, -.240), pel=(2, 66, 0), chest=(6, 112, 4), head=(-4, 70, 0)); b.k(8, hip=(-.20, .0, -.330), pel=(-8, 46, 0), chest=(4, 82, 0), head=(-4, 44, 0), hL=(.36, .24, -.44), hR=(.30, -.22, -.48), eL=(-.4, 1, -.2), eR=(-.4, 1, -.2), gL=.4, gR=.4)
    b.k(13, hip=(-.04, .0, -.290), pel=(-16, 32, 0), chest=(-6, 60, 0), head=(-4, 26, 0), hL=(.28, .28, -.34), hR=(.18, -.28, -.40), loose=1, tL=18, tR=18); b.k(17.5, hip=(.02, -.01, -.210), pel=(-32, 16, 0), chest=(-22, 32, 0), head=(-6, 12, 0), hL=(.34, .18, -.16), hR=(.13, -.22, -.18), eL=(-.1, .6, -1), eR=(-.25, .6, -1), gL=1, gR=1, uL=(4, 2), uR=(3, 2))
    b.settle(20.5, 1.1, -5)
    for s, q in (('L', 'R'), ('R', 'L')):
        o = 1 if s == 'L' else -1
        b.w[s] = [(f - 12, (-X - (.10 if q == 'R' else -.08), Y - .03 * o, Z), '') for f, X, Y, Z in ARM if f >= 12]; b.k(0, **{'k' + s: 1}); b.k(3, **{'k' + s: 1}); b.k(6, **{'k' + s: 0})
    b.fk('L', 0, -.34, .10, SOLE, 2, 10); b.hold('L', 4.4); b.step('L', 4.6, 9.4, x=.42, y=.12, yaw=-6, ref=0, lift=.07, land='heel', peel=30, heel=0); b.hold('L', 19); b.step('L', 19.4, 24, lift=.03, land='ball', peel=12)
    b.fk('R', 0, -.16, -.17, SOLE, 0, 6); b.hold('R', 9, yaw=-26, heel=30); b.hold('R', 12, yaw=-40, heel=34); b.step('R', 12.4, 17.5, lift=.04, peel=36)
    return K._lift_clip('throw_lift_shoulder', 'thrown_shoulder', 'shoulder', 'shoulder throw (ronin, viper, frost, onyx); release at 16, slam at 24', a, b, 16)


@clip
def throw_lift_vault():
    """Sacrifice throw of the acrobats: he sits down under the opponent, plants a boot in
    his belt, kicks him over his own head at 12, rolls backwards over the shoulders and
    comes up turning."""
    a = Clip('throw_lift_vault', 12, start=False, end=False); a.k(0, **STANCE); G = dict(gL=.62, gR=.62)
    a.k(0, hip=(.24, .0, -.225), pel=(-14, 17, 0), chest=(-6, 35, 0), head=(-3, 6, 0), eL=(-.1, 1, -.5), eR=(-.1, 1, -.5), tL=30, tR=30, uL=(12, 2), uR=(12, 2), loose=0, **G)
    a.k(3.4, hip=(.20, .0, -.400), pel=(-12, -2, 0), chest=(-8, 24, 0), head=(-3, 14, 0)); a.k(6.2, hip=(.13, .0, -.720), pel=(-6, -50, 0), chest=(-4, -28, 0), head=(-2, 4, 0)); a.k(8.8, hip=(.12, .0, -.765), pel=(-2, -84, 0), chest=(-1, -76, 0), head=(0, -44, 0))
    T = dict(hip=(.12, .0, -.690), pel=(0, -106, 0), chest=(0, -92, 0), head=(0, -70, 0), hL=cs(.42, .30, .30), hR=cs(.42, .30, .30), eL=(-.2, 1, -.2), eR=(-.2, 1, -.2), uL=(8, 4), uR=(8, 4), tL=(30,), tR=(30,)); a.k(12, m='lin', **T)
    z = S.RIG.h[S.RIG.i['spine_03']][2]
    for s, o in (('L', 1), ('R', -1)):
        a.w[s] = [(f, tuple(K._on('thrown_vault', f, 'spine_03', (.115, .185 * o, z + .18))), '') for f in range(0, 11)]; a.k(0, **{'k' + s: 1}); a.k(8, **{'k' + s: 1}); a.k(10.4, **{'k' + s: 0})
        a.k(5, **{'kf' + s: 0}); a.k(7.6, **{'kf' + s: 1})
    a.fk('L', 0, .50, .12, SOLE, -10, 0); a.hold('L', 5.2); a.hold('L', 12); a.fk('R', 0, -.20, -.16, SOLE, -36, 40); a.hold('R', 1.6, heel=50); a.fk('R', 3.8, .46, -.12, .20, -10, 6); a.fk('R', 6.4, .66, -.08, .52, 0, -50); a.hold('R', 12)
    a.legkey('L', 0, .3, .04, -.60, 0); a.legkey('L', 8, .54, .06, -.40, 0); a.legkey('L', 12, .52, .08, -.44, 10); a.legkey('R', 0, .3, .02, -.5, 0); a.legkey('R', 7, .50, .02, -.36, -10); a.legkey('R', 9, .70, .0, -.28, -16); a.legkey('R', 12, .775, .0, -.10, 10)
    b = Clip('throw_lift_vault', 29, start=False, end=False); b.k(0, **STANCE); b.k(0, m='lin', **K.flipped(T)); b.k(0, loose=0, kfL=1, kfR=1, **G)
    e = lambda yw, p: (yw, p - 360, 0)
    b.k(3, hip=(.12, .0, -.480), pel=(180, -142, 0), chest=(180, -112, 0), head=(180, -76, 0), hL=cs(.16, .36, .34), hR=cs(.16, .36, .34), eL=(.2, 1, .2), eR=(.2, 1, .2), gL=.4, gR=.4)
    b.k(6, hip=(.24, .0, -.080), pel=(180, -194, 0), chest=(180, -160, 0), head=(180, -108, 0), hL=cs(.20, .33, .22), hR=cs(.20, .33, .22), gL=.95, gR=.95)
    b.k(8.6, hip=(.38, .0, -.105), pel=(182, -248, 0), chest=(182, -236, 0), head=(182, -200, 0), hL=cs(.26, .36, .12), hR=cs(.26, .36, .12), gL=.95, gR=.95); b.k(11.8, hip=(.46, .0, -.470), pel=e(190, 40), chest=e(194, 66), head=e(206, 44), hL=cs(.34, .30, -.20), hR=cs(.40, .26, -.14), eL=(-.2, 1, -.2), eR=(-.2, 1, -.2))
    b.k(15, hip=(.34, .0, -.400), pel=e(236, 24), chest=e(252, 50), head=e(296, 18), hL=cs(.34, .22, -.16), hR=cs(.28, .26, -.20), gL=.9, gR=.9, tL=18, tR=18, loose=.6); b.k(19, hip=(.10, .0, -.300), pel=e(296, 14), chest=e(314, 32), head=e(350, 10), hL=(.38, .14, -.12), hR=(.10, -.20, -.12), eL=(-.1, .6, -1), eR=(-.25, .6, -1), gL=1, gR=1, uL=(4, 2), uR=(3, 2))
    b.k(23.5, hip=(-.012, -.01, -.140), pel=e(321, 7), chest=e(329, 16), head=e(353, 10)); b.k(29, hip=STANCE['hip'], pel=e(320, 8), chest=e(326, 18), head=e(353, 12), **{k: v for k, v in STANCE.items() if k not in ('hip', 'pel', 'chest', 'head')})
    for s, k in (('L', ((0, .775, .0, -.10, 10), (3, .52, .04, -.40, 30), (6, .50, .06, -.44, 34), (8.2, .60, .07, -.26, 20), (11, .62, .07, -.10, 10))), ('R', ((0, .52, .08, -.44, 10), (3, .46, .06, -.40, 30), (6, .42, .06, -.44, 34), (8.2, .56, .07, -.28, 20), (11, .62, .07, -.10, 10)))):
        for q in k:
            b.legkey(s, *q)
        b.foot[s] = []; b.k(7, **{'kf' + s: 1}); b.k(9.8, **{'kf' + s: 0}); b.kpole[s] = [(0, (1, .2, .2), ''), (6, (.7, .25, 1), ''), (12, (.7, .25, 1), ''), (17, (1, .2, .2), '')]
    b.fk('L', 0, .50, -.12, SOLE, 186, 40); b.hold('L', 13, yaw=200, heel=30); b.fk('L', 15, .36, -.22, .13, 270, 26); b.fk('L', 17.4, FEET['L'][0], FEET['L'][1], SOLE, 350, 8, m='hit'); b.hold('L', 29, heel=0)
    b.fk('R', 0, .60, .14, SOLE, 176, 40); b.hold('R', 12.4, yaw=196, heel=44); b.hold('R', 17.2, yaw=262, heel=44); b.fk('R', 19.2, .22, .04, .10, 280, 36); b.fk('R', 21.5, FEET['R'][0], FEET['R'][1], SOLE, 308, 30, m='hit'); b.hold('R', 29, heel=12)
    b.events += [(9.4, 'step_R', .6), (17.4, 'step_L', .8), (21.5, 'step_R', .6)]
    return K._lift_clip('throw_lift_vault', 'thrown_vault', 'vault', 'sacrifice throw (halo, echo, anubis); release at 11, slam at 24', a, b, 11)
