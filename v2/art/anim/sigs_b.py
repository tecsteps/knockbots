"""The signature moves with a decision: Titan, Viper, Echo. New clips and new timings beside those of sigs.py (version 1).
   KB_BODY=titan python3 export_sigs.py sigs_b        writes export/sig/titan_sig.glb; engine/src/anim/cook_clips.py puts them into the robot's set.
Every robot brings its own stance and habits: robots/<name>/own.py runs first. Startup, active and duration come from the rules (engine/src/gen/rules.h). What plays when: engine/src/anim/sig/titan_viper_echo.h.
A clip that begins in the middle of a move counts its frames from there; `cut` is the frame on which the rules turn his face."""
import math
import os
import re
import numpy as np
import solver as S
from solver import Clip, SOLE, FEET, STANCE
import clips as K
from clips import contact, sole_at, flipped

cs = lambda a, b, c: (a, b, c, 1)                    # chest space, y outwards
OWN = {}
_ROWS = [tuple(int(v) for v in q.split(',')) for q in re.findall(r'\{(\d+, \d+, \d+), ', open(os.path.join(S.HERE, '../../engine/src/gen/rules.h')).read())]
RULE = dict(titan=_ROWS[19], viper=_ROWS[20], echo=_ROWS[21])      # startup, active, duration
TIMING = {}


def own(robot, blow=None):
    def f(fn):
        OWN.setdefault(robot, []).append(fn.__name__); K.CLIPS[fn.__name__] = fn
        if blow:
            TIMING[fn.__name__] = blow
        return fn
    return f


def path(points, n):
    x, y = zip(*points); return np.interp(np.arange(n + 1.0), x, y)


# ------------------------------------------------------------------- Titan
T0, TA, TD = RULE['titan']                           # 17, 18, 50
UP = dict(eL=(.6, 1, .2), eR=(.6, 1, .2))


def _windup(c, step=False):
    """Down to the load, up with the whole back, one breath at the top. Shared by all of his versions, so it says nothing yet."""
    x = (lambda f, v: (v[0] - (.10 if step and 4 < f < 12 else 0), *v[1:]))
    c.k(5, hip=x(5, (-.02, -.01, -.330)), pel=(-46, 26, 0), chest=(-44, 52, 0), head=(-10, 22, 0))
    c.k(10.2, hip=x(10.2, (-.05, -.01, -.150 if not step else -.215)), pel=(-50, -6, 0), chest=(-52, -14, 0), head=(-14, -10, 0))
    c.k(13.2, hip=(-.09, -.01, -.075), pel=(-50, -13, 0), chest=(-52, -30, 0), head=(-14, -12, 0))
    c.k(5, hL=cs(.36, .10, -.44), hR=cs(.36, .10, -.44), eL=(-.2, 1, -.1), eR=(-.2, 1, -.1), tL=70, tR=70)
    c.k(8, hL=cs(.50, .12, .12), hR=cs(.50, .12, .12), uL=(4, 10), uR=(4, 10)); c.k(10.8, hL=cs(.16, .10, .62), hR=cs(.16, .10, .62), uL=(0, 24), uR=(0, 24), **UP)
    c.k(13.2, hL=cs(-.08, .11, .56), hR=cs(-.08, .11, .56), uL=(-4, 26), uR=(-4, 26))


def _shut(c, until):
    """His hands are open unless they hit."""
    for g in ('gL', 'gR'):
        c.k(5, **{g: 1.0}); c.k(T0, **{g: 1.02}); c.k(until, **{g: 1.0})


def _feet(c):
    c.step('L', 3.6, 8.6, x=.40, y=.20, yaw=-14, ref=0, lift=.06, land='heel', peel=14, heel=0); c.hold('L', 13.2, heel=-8); c.hold('L', T0, heel=0)
    c.hold('R', 5, heel=26).hold('R', 11, heel=0).hold('R', 14, heel=0)


@own('titan', RULE['titan'])
def sig_aftershock():
    """The wave: both fists through the floor on the first tick of the blow. Straightens like a crane."""
    c = Clip('sig_aftershock', TD, np.zeros(TD + 1), marks=[T0], active=(T0, T0 + TA), dist=2.4, note='TITAN; the ground wave leaves here')
    _windup(c); a = T0
    c.k(a, hip=(.13, .0, -.375), pel=(-10, 36, 0), chest=(-3, 63, 0), head=(-3, 36, 0), m='hit')
    c.k(a + 2.5, hip=(.14, .0, -.350), pel=(-10, 34, 0), chest=(-3, 59, 0), head=(-3, 26, 0)); c.k(a + 5.5, hip=(.135, .0, -.380), pel=(-10, 37, 0), chest=(-3, 65, 0), head=(-3, 22, 0)); c.k(a + 11, hip=(.13, .0, -.370), pel=(-10, 35, 0), chest=(-3, 61, 0), head=(-3, 16, 0))
    c.k(a + 19, hip=(.08, -.01, -.280), pel=(-32, 20, 0), chest=(-26, 44, 0), head=(-7, 12, 0))
    c.k(a, eL=(-.2, 1, .1), eR=(-.2, 1, .1), uL=(14, -4), uR=(14, -4), tL=(70, 'hit'), tR=(70, 'hit')); c.k(a + 12, tL=70, tR=70, uL=(12, -2), uR=(12, -2)); c.k(a + 19, hL=(.32, .22, -.26), hR=(.18, -.24, -.30), eL=(-.2, .8, -.8), eR=(-.3, .8, -.8), tL=18, tR=18, uL=(4, 2), uR=(3, 2))
    for s, o in (('L', 1), ('R', -1)):
        c.strike(s, [(0, (.4, .2 * o, 1.2)), (13.2, (-.1, .1 * o, 2.1)), (15, (.52, .12 * o, 1.92)), (16.1, (.92, .16 * o, 1.05)), (a, (.78, .20 * o, .012), 'lin'), (a + 2, (.78, .20 * o, .060)), (a + 4, (.78, .20 * o, .026)), (a + 11, (.77, .20 * o, .026)), (a + 13, (.75, .20 * o, .12)), (a + 19, (.6, .2 * o, .6))], [(13.6, 0), (15.3, 1), (a + 11, 1), (a + 17, 0)])
    c.settle(41.5, 1.3, 5); _feet(c)
    c.hold('L', 34); c.step('L', 34.5, 40.5, lift=.04, land='ball', peel=14)
    c.hold('R', a, heel=46, yaw=-40).hold('R', a + 12, heel=44, yaw=-40).hold('R', 39.5, heel=22); c.step('R', 40.5, 45.5, lift=.02, peel=30)
    c.ring(a, 'chest', (0, -4, 0), 7, .20)
    c.events += [(8, 'servo', .8), (a, 'slam', 1.0), (a, 'wave', 1.0), (42, 'vent', .8)]
    contact(c, a, 'fistR', (.78, -.20, .012), a + 1); _shut(c, a + 14)
    return c


HIT = 1.14                                           # the contact of the rules at an authored distance of 1.40


def _fists(c):
    """Both fists over the top and down on collar and shoulders."""
    a = T0
    c.k(a, hip=(.19, .0, -.200), pel=(-22, 20, 0), chest=(-12, 40, 0), head=(-6, 22, 0), m='hit')
    c.k(a, eL=(.1, 1, .1), eR=(.1, 1, .1), uL=(14, 6), uR=(14, 6), tL=(70, 'hit'), tR=(70, 'hit'))
    _feet(c)


@own('titan', RULE['titan'])
def sig_aftershock_fists():
    """Close: the same wind-up, but the fists come down on him, not on the floor. They drive on to belt height with the whole
    weight behind them. Then he sees what he has done: one open hand goes out, slowly, and is taken back."""
    c = Clip('sig_aftershock_fists', TD, np.zeros(TD + 1), marks=[T0], active=(T0, T0 + 4), dist=1.40, note='TITAN; close, no wave')
    _windup(c); _fists(c); a = T0
    c.k(a + 3.4, hip=(.20, .0, -.365), pel=(-14, 34, 0), chest=(-4, 64, 0), head=(-4, 34, 0)); c.k(a + 6, hip=(.20, .0, -.335), pel=(-15, 32, 0), chest=(-5, 58, 0), head=(-4, 18, 0)); c.k(a + 9.5, hip=(.19, .0, -.350), pel=(-17, 32, 0), chest=(-7, 60, 0), head=(-5, 8, 0))
    c.k(a + 16, hip=(.14, -.01, -.250), pel=(-30, 16, 0), chest=(-40, 32, 0), head=(-4, 10, 0)); c.k(a + 21, hip=(.12, -.01, -.235), pel=(-32, 15, 0), chest=(-44, 31, 0), head=(-2, 14, 0))
    c.k(a + 8, tL=70, tR=70, uL=(12, -2), uR=(12, -2)); c.k(a + 9, hR=cs(.50, .20, -.42), hL=cs(.50, .20, -.42), eL=(-.1, 1, -.2), eR=(-.1, 1, -.2))
    c.k(a + 16, hL=cs(.60, .10, -.10), hR=cs(.30, .40, -.52), eL=(-.2, .7, -1), eR=(-.4, 1, -.6), tL=-40, tR=22, gL=.35, uL=(10, 4), uR=(3, 1)); c.k(a + 21, hL=cs(.62, .10, -.06), hR=cs(.32, .41, -.50), tL=-48, tR=22, gL=.15)
    for s, o in (('L', 1), ('R', -1)):
        c.strike(s, [(0, (.4, .2 * o, 1.2)), (13.2, (-.1, .1 * o, 2.1)), (14.8, (.40, .13 * o, 2.24)), (16.1, (.94, .13 * o, 1.98)), (a, (HIT, .13 * o, 1.42), 'lin'), (a + 1.2, (1.12, .13 * o, 1.05)), (a + 3.2, (.95, .15 * o, .52)), (a + 5.4, (.93, .16 * o, .62)), (a + 9, (.92, .16 * o, .56)), (a + 14, (.85, .2 * o, .8))], [(13.6, 0), (15.0, 1), (a + 7, 1), (a + 13, 0)])
    c.settle(41.5, 1.2, 4)
    c.hold('L', 34); c.step('L', 38.6, 43.5, lift=.03, land='ball', peel=12)
    c.hold('R', a, heel=34, yaw=-38).hold('R', a + 10, heel=36, yaw=-38).hold('R', 34, heel=10); c.hold('R', 44, heel=0)
    c.ring(a, 'chest', (0, -5, 0), 7, .22)
    c.events += [(8, 'servo', .8), (a, 'slam', 1.0), (42, 'vent', .6)]
    contact(c, a, 'fistL', (HIT, .13, 1.42), a + 2); contact(c, a, 'fistR', (HIT, -.13, 1.42), a + 2); _shut(c, a + 9)
    return c


@own('titan')
def sig_aftershock_bounce():
    """Close and guarded: counted from the blow. The guard does not give, the fists do: they jump back up, pull his chest
    open and make him take the weight on the rear foot before he finds his stance again."""
    n = TD - T0; c = Clip('sig_aftershock_bounce', n, np.zeros(n + 1), dist=1.40, note='TITAN; counted from the blow')
    c.k(0, hip=(.19, .0, -.200), pel=(-22, 20, 0), chest=(-12, 40, 0), head=(-6, 22, 0), eL=(.1, 1, .1), eR=(.1, 1, .1), uL=(14, 6), uR=(14, 6), tL=70, tR=70, m='go')
    c.k(4, hip=(.04, .0, -.130), pel=(-32, 0, 0), chest=(-30, -6, 0), head=(-12, 4, 0)); c.k(8.5, hip=(-.10, -.01, -.170), pel=(-36, -7, 0), chest=(-36, -18, 2), head=(-10, 2, 0))
    c.k(15, hip=(-.10, -.01, -.265), pel=(-30, 10, 0), chest=(-26, 22, 0), head=(-6, 8, 0))
    c.k(4.5, hL=cs(.42, .30, .42), hR=cs(.36, .34, .44), eL=(.2, 1, -.2), eR=(.2, 1, -.2), uL=(2, 20), uR=(2, 20), tL=50, tR=50); c.k(9, hL=cs(.26, .56, .16), hR=cs(.14, .60, .12), eL=(-.2, 1, -.5), eR=(-.3, 1, -.5), uL=(2, 12), uR=(2, 12), gL=.6, gR=.6, tL=30, tR=30)
    c.k(15.5, hL=cs(.44, .42, -.30), hR=cs(.32, .50, -.36), uL=(4, 2), uR=(3, 2), gL=1, gR=1)
    for s, o in (('L', 1), ('R', -1)):
        c.strike(s, [(0, (HIT, .13 * o, 1.42), 'go'), (4, (.90, .22 * o, 1.92)), (8, (.6, .4 * o, 1.8))], [(0, 1), (1.2, 1), (5, 0)])
    c.settle(22, 1.1, -5)
    c.foot['L'] = []; c.foot['R'] = []; c.fk('L', 0, .40, .20, SOLE, -14, 0); c.hold('L', 3, heel=-4); c.hold('L', 9, heel=-13); c.hold('L', 14, heel=0); c.step('L', 17, 22.5, lift=.04, land='ball', peel=12)
    c.fk('R', 0, FEET['R'][0], FEET['R'][1], SOLE, -38, 34); c.hold('R', 2.6, heel=22); c.step('R', 3, 8, x=FEET['R'][0] - .13, lift=.05, land='ball', peel=30, ref=0, heel=0); c.hold('R', 22.8); c.step('R', 23, 28.5, lift=.04, peel=24)
    c.ring(0, 'chest', (0, 6, 0), 8, .2)
    c.events += [(8, 'step_R', .9), (23, 'vent', .5)]
    return c


STEP = [0.0] * 5                                     # the root of the rules: .0622 a tick in the frames 5 to 13, then it runs out
for _f in range(5, 18):
    STEP.append(STEP[-1] + (.56 / (T0 - 8) if _f <= T0 - 4 else .56 / (T0 - 8) * .84 ** (_f - T0 + 4)))


@own('titan')
def sig_aftershock_step():
    """Forward: while the fists go up the front boot swings out low and comes down with all his weight, the rear one is pulled
    after it and stands before the blow. Only up to the blow; the rest is one of the other two."""
    c = Clip('sig_aftershock_step', T0, np.array(STEP[:T0 + 1]), end=False, dist=1.40, note='TITAN; up to the blow')
    _windup(c, True); a = T0
    c.k(7.4, hip=(-.13, -.02, -.245)); c.k(a, hip=(.19, .0, -.270), pel=(-22, 26, 0), chest=(-12, 52, 0), head=(-6, 28, 0), m='hit'); c.k(a, eL=(.1, 1, .1), eR=(.1, 1, .1), uL=(14, 6), uR=(14, 6), tL=(70, 'hit'), tR=(70, 'hit'))
    for s, o in (('L', 1), ('R', -1)):
        c.strike(s, [(0, (.4, .2 * o, 1.2)), (13.2, (-.1, .1 * o, 2.1)), (14.8, (.40, .13 * o, 2.24)), (16.1, (.94, .13 * o, 1.90)), (a, (1.0, .13 * o, 1.2), 'lin')], [(13.6, 0), (15.0, 1), (a, 1)])
    c.hold('L', 4.2, heel=8); c.step('L', 4.4, 10.4, x=.40, y=.20, yaw=-14, ref=a, lift=.17, land='heel', peel=26, heel=0); c.hold('L', a)
    c.hold('R', 5, heel=12); c.hold('R', 10.4, heel=46); c.step('R', 10.6, 15.6, x=FEET['R'][0], ref=a, lift=.05, land='ball', peel=48, heel=14); c.hold('R', a, heel=26, yaw=-38)
    c.ring(10.4, 'chest', (0, 5, 0), 8, .3); c.ring(10.4, 'hip', (0, 0, -.028), 8, .3)
    _shut(c, a); c.events += [(8, 'servo', .8), (10.4, 'step_L', 1.0), (15.6, 'step_R', .7)]
    return c


# ------------------------------------------------------------------- Viper
V0, VA, VD = RULE['viper']                           # 12, 10, 41
SLIDE = [.105 * f for f in range(V0 + 1)]
for _f in range(V0 + 1, VD + 1):
    SLIDE.append(SLIDE[-1] + .105 * .84 ** (_f - V0))
LOW = dict(hip=(.42, .02, -.722), pel=(-7, -55, -11), chest=(-26, -38, -8), head=(-4, 3, -4))      # on the hip behind the boot


BACKW = dict(eL=(-.6, 1, .2), eR=(-.6, 1, .3), gL=.1, gR=.1, tL=-30, tR=-30, uL=(-10, 6), uR=(-10, 10))


@own('viper', RULE['viper'])
def sig_sidewinder(dist=1.39):
    """Sinks into the coil first, all servos silent, the head level. Pushes off the front claw, swings the rear boot through and
    slides in behind it on one hip, the near claw braced on the floor behind her."""
    c = Clip('sig_sidewinder', VD, np.array(SLIDE), marks=[V0], active=(V0, V0 + VA), dist=dist, note='VIPER; the rules slide the root until the contact')
    x = dist - .20; z = .24; a = V0; c.info['skid'] = [('L', 6, 34), ('R', 3, 34)]
    c.k(3, hip=(-.10, -.02, -.400), pel=(-48, 18, 4), chest=(-54, 42, 8), head=(-7, 2, -5)); c.k(6, hip=(-.10, .0, -.470), pel=(-40, 2, 0), chest=(-50, 30, 4), head=(-7, 4, -4))
    c.k(9, hip=(.14, .02, -.640), pel=(-20, -34, -7), chest=(-34, -10, -4), head=(-6, 5, -4))
    c.k(a, m='hit', **{**LOW, 'hip': (.40, .02, -.715), 'pel': (-8, -52, -10), 'chest': (-24, -34, -8)})
    c.k(a + 5, **LOW); c.k(a + 10, hip=(.36, .02, -.715), pel=(-10, -50, -9), chest=(-28, -32, -6), head=(-5, 4, -3))
    c.k(a + 14.5, hip=(.18, .01, -.640), pel=(-26, -14, -4), chest=(-34, 6, -2), head=(-7, 14, 0))
    c.k(a + 18, hip=(.05, .0, -.430), pel=(-36, 18, 0), chest=(-34, 42, 0), head=(-7, 10, 0))
    c.k(3, hL=cs(.26, .36, -.30), hR=cs(.20, .40, -.30)); c.k(8, hL=cs(-.10, .56, -.10), hR=cs(-.14, .52, .06), **BACKW)      # nothing crosses the one long line from the skull to the sole
    c.k(a, hL=cs(-.22, .56, .02), hR=cs(-.42, .24, -.43), m='hit'); c.k(a + 10, hL=cs(-.20, .57, -.04), hR=cs(-.42, .24, -.43), **BACKW); c.k(a + 15, hL=cs(.10, .46, -.30), hR=cs(.06, .46, -.26))
    c.settle(33.5, 1.3, -5)
    P = sole_at((x, 0, z), 4, -76); P2 = sole_at((x + .02, 0, z), 4, -76); P3 = sole_at((x - .05, 0, z - .03), 4, -72); n = VD
    c.hold('R', 2.4, heel=34); c.fk('R', 6, -.16, -.16, .20, -30, 30); c.fk('R', 9, .42, -.10, .22, -6, -30); c.fk('R', a, *P, 4, -76, m='hit'); c.fk('R', a + 5, *P2, 4, -76); c.fk('R', a + 10, *P3, 4, -72)
    c.fk('R', a + 14, .50, -.10, .16, -10, -20); c.fk('R', a + 18.5, -.12, -.16, SOLE + .05, -44, 36); c.fk('R', 33.5, *FEET['R'][:2], SOLE, FEET['R'][2], 34, ref=n, m='hit'); c.hold('R', n, heel=12)
    c.hold('L', 5.6, heel=26, yaw=14); c.fk('L', 8, -.08, .24, SOLE + .02, 50, 30); c.fk('L', a, .10, .30, SOLE + .02, 84, 20); c.fk('L', a + 5, .12, .30, SOLE + .02, 86, 20); c.fk('L', a + 10, .10, .29, SOLE + .02, 80, 20); c.fk('L', a + 13, .22, .24, SOLE + .034, 34, 5, ref=n); c.fk('L', a + 18, FEET['L'][0], .10, SOLE, -10, 8, ref=n); c.hold('L', n, heel=0)
    c.kpole['L'] = [(0, (1, .2, .2), ''), (5, (1, .4, .2), ''), (a, (.5, 1, .5), ''), (a + 10, (.5, 1, .5), ''), (a + 16, (1, .4, .2), ''), (n, (1, .2, .2), '')]
    c.ring(a, 'chest', (0, -2.4, 0), 9, .25)
    contact(c, a, 'soleR', (x, 0, z), a + 1)
    c.events += [(6, 'slide', 1.0), (a + 18, 'step_L', .6), (33.5, 'step_R', .6)]
    return c


WAY, THRU, CUT = 2.38, 14, 20                        # her way in the rules at the authored distance, its ticks, the frame of the change of face


@own('viper')
def sig_sidewinder_through():
    """Forward after the hit, counted from the choice. The boot lets go of the shin, she makes herself flat and shoots through
    under him on hip and shoulder. Behind him the other claw digs in: the boot whips round low over the floor, the head comes
    round first and stays on him, and she comes up out of the coil at his back."""
    a = Clip('sig_sidewinder_through', CUT, path([(0, 0), (THRU, WAY), (CUT, WAY)], CUT), start=False, end=False)
    go = lambda f: .42 + (WAY - .46) * (1 - (1 - min(1, f / 18.5)) ** 2.0)      # the hips in the hall: off like a shot, then braked by the claw
    hip = lambda f, y, z: (go(f) - a.R(f), y, z)
    B = dict(hip=(-.10, -.02, -.500), pel=(-52, 20, 3), chest=(-56, 44, 6), head=(-6, -4, -4), hL=cs(.44, .34, .06), hR=cs(.26, .46, -.02), eL=(-.2, 1, -.4), eR=(-.4, 1, -.4), gL=.1, gR=.1, tL=(20,), tR=(20,), uL=(4, 6), uR=(2, 6), bL=(0, 0), bR=(0, 0))
    a.k(0, **{**STANCE, **LOW, **BACKW, 'hL': cs(-.21, .56, .0), 'hR': cs(-.42, .24, -.43)}); a.k(0, hip=hip(0, .02, -.722))
    a.k(3, hip=hip(3, .0, -.770), pel=(-3, -72, -16), chest=(-12, -68, -14), head=(-6, -36, -6)); a.k(8, hip=hip(8, .0, -.785), pel=(-4, -78, -18), chest=(-16, -74, -16), head=(-10, -44, -8))
    a.k(11, hip=hip(11, .0, -.745), pel=(-26, -56, -12), chest=(-52, -36, -10), head=(-74, -10, -6)); a.k(14, hip=hip(14, -.01, -.650), pel=(-70, -14, -4), chest=(-104, 14, -4), head=(-146, 4, 2))
    E = flipped(B, -360); a.k(17, hip=hip(17, .0, -.560), pel=(-112, 16, -2), chest=(-138, 40, -6), head=(-172, -2, 4)); a.k(CUT, m='lin', **E)
    a.k(3, hL=cs(-.16, .30, -.44), hR=cs(-.16, .30, -.42), eL=(-.8, 1, .1), eR=(-.8, 1, .1), loose=.4); a.k(8, hL=cs(-.14, .30, -.46), hR=cs(-.10, .30, -.46), eL=(-.8, 1, .1), eR=(-.8, 1, .1), uL=(-6, 0), uR=(-6, 0), gL=.1, gR=.1)
    a.k(10, loose=1); a.k(14, hL=cs(-.10, .60, -.10), hR=cs(.36, .30, -.10), eL=(-.4, 1, 0), eR=(-.2, 1, -.4), gL=.1, gR=.2)
    # boots: together and flat through the gap; then the left claw stands and the right boot goes round it
    end = WAY; P = sole_at((1.21, 0, .24), 4, -76); fk = lambda s, f, x, y, z, yaw, pit, m='': a.fk(s, f, x, y, z, yaw, pit, m=m, ref=THRU)
    a.foot['R'] = []; a.foot['L'] = []; a.fk('R', 0, *P, 4, -76); g = lambda f: go(f) - end
    fk('R', 3, g(3) + .86, -.05, .17, 0, -64); fk('R', 8, g(8) + .88, -.06, .14, -4, -60); fk('R', 11, g(11) + .84, -.20, .15, -26, -40); fk('R', 13.4, .74, -.46, .13, -70, -10); fk('R', 15.4, .22, -.60, .12, -122, 12); fk('R', 17.2, -.26, -.24, .10, -162, 22); fk('R', 18.6, -.42, .12, SOLE, -172, 12, 'hit'); a.hold('R', CUT, heel=0)
    a.fk('L', 0, .12, .30, SOLE + .02, 86, 20); fk('L', 3, g(3) + .74, .12, .13, 8, -56); fk('L', 8, g(8) + .72, .13, .11, 6, -50); fk('L', 10.6, .46, .02, .09, -10, -14); fk('L', 12.4, .38, -.10, SOLE, -40, 6, 'hit'); a.hold('L', 15, yaw=-84, heel=16); a.hold('L', CUT, yaw=-120, heel=26)
    a.kpole['L'] = [(0, (.5, 1, .5), ''), (3, (.4, .5, 1), ''), (9, (.4, .5, 1), ''), (12, (1, .3, .6), ''), (CUT, (1, .3, .2), '')]; a.kpole['R'] = [(0, (.4, .4, 1), ''), (9, (.4, .3, 1), ''), (13, (1, .3, .6), ''), (CUT, (1, .3, .2), '')]
    a.events += [(1, 'slide', 1.0), (12.4, 'step_L', .7), (18.6, 'step_R', .6)]; a.info['skid'] = [('L', 0, 12), ('R', 0, 18)]
    n = 8; b = Clip('sig_sidewinder_through', n, np.zeros(n + 1), start=False, end=True); b.k(0, **STANCE); b.k(0, m='lin', **B)
    b.k(3.4, hip=(-.01, -.02, -.395), pel=(-49, 12, 3), chest=(-48, 24, 5), head=(-6, 0, -4), hL=cs(.46, .44, .10), hR=cs(.28, .54, .04), gL=.0, gR=.0); b.k(5.6, hip=(-.02, -.03, -.275), chest=(-44, 24, 5), pel=(-47, 11, 3))
    b.fk('L', 0, .42, .12, SOLE, -8, 0); b.hold('L', n, heel=0); b.fk('R', 0, FEET['R'][0], FEET['R'][1], SOLE, -60, 26); b.hold('R', n, heel=12)
    return _joined('sig_sidewinder_through', a, b, CUT, 'VIPER; counted from the choice, the face turns at 20')


def _joined(name, a, b, cut, note):
    n = cut + b.n; c = Clip(name, n, start=False, end=False, cut=cut, note=note, dist=1.1, body=True); c.info.update({k: v for k, v in a.info.items() if k in ('air', 'skid')})
    c.events = a.events + [(cut + f, e, v) for f, e, v in b.events]; c.parts = [(a, 0, cut), (b, cut, n)]; one = lambda p: S.solve(p) if p.info.get('air') else K.off_floor(p, S.solve(p))[1]
    return c, S.join(one(a), one(b), cut)


# ------------------------------------------------------------------- Echo
OFF = dict(pel=(4, -64, -4), chest=(2, -72, 0), head=(0, -40, 0), hL=cs(-.06, .66, .16), hR=cs(-.10, .66, .14), eL=(-.3, 1, -.2), eR=(-.3, 1, -.2), gL=.2, gR=.2, uL=(-4, 6), uR=(-4, 6))      # lying on the air, the sole on him
KNEES = dict(L=(.10, .05, -.40, 80), R=(.64, .0, -.52, -14))


def _air(name, n, x, y, note, **info):
    c = Clip(name, n, np.asarray(x), ry=np.asarray(y), start=False, end=False, air=True, dist=1.5, note=note, **info); c.k(0, **{**STANCE, **OFF, 'hip': (.54, .0, -.70)})
    for s in 'LR':
        c.foot[s] = [] ; c.fk(s, 0, *FEET[s][:2]); c.k(0, **{'kf' + s: 1}); c.legkey(s, 0, *KNEES[s])
    return c


def _legs(c, L, R):
    for s, k in (('L', L), ('R', R)):
        for q in k:
            c.legkey(s, *q)


def _thrown(c, end, h1, xs, g=.0071, cut=0):
    """The hips fly on one parabola from the kick at 1.00 m to h1 over the floor on frame `end` (cut: frame at which this part begins). xs: their way ahead of the root."""
    c.ch['hip'] = []; v = (h1 - 1.0) / end + g / 2 * end; fx, x = zip(*xs)
    for f in [*np.arange(cut, min(end, cut + c.n), 1.5), min(end, cut + c.n)]:
        c.k(f - cut, hip=(float(np.interp(f, fx, x)), 0, 1.0 + v * f - g / 2 * f * f - S.RIG.hipz - c.H(f - cut)), m='lin')


BACK = [(0, .66), (3, .88), (6, 1.03), (9, 1.10), (12, 1.10), (15, 1.02), (18, .86), (21, .63), (24, .32), (27, 0), (99, 0)]


@own('echo')
def sig_rebound_back():
    """Plain, counted from the kick-off. The leg on him straightens like a released spring, then one long stretched backflip,
    arms wide, toes pointed: the boots draw a big circle. Spots him early and reaches for the floor."""
    n = 28; c = _air('sig_rebound_back', n, [-.05 * f for f in range(n + 1)], path(BACK, n), 'ECHO; counted from the kick-off')
    _thrown(c, 27, .94, [(0, .54), (3, .42), (8, .20), (14, .06), (28, -.02)]); c.k(n, hip=(-.02, -.012, -.170)); c.k(3, pel=(2, -98, -2), chest=(0, -120, 0), head=(0, -112, 0)); c.k(8, pel=(0, -168, 0), chest=(0, -196, 0), head=(0, -206, 0))
    c.k(13, pel=(-4, -238, 0), chest=(-4, -262, 0), head=(-2, -282, 0)); c.k(18, pel=(-16, -312, 0), chest=(-14, -318, 0), head=(-4, -340, 0))
    c.k(23, pel=(-32, -354, 0), chest=(-28, -338, 0), head=(-6, -338, 0)); c.k(n, pel=(-38, -350, 0), chest=(-32, -336, 0), head=(-7, -344, 0))
    c.k(3, hL=cs(-.06, .56, .20), hR=cs(-.10, .56, .18), gL=.2, gR=.2); c.k(9, hL=cs(.02, .58, .12), hR=cs(-.02, .58, .10), eL=(-.5, 1, -.1), eR=(-.5, 1, -.1), uL=(4, 14), uR=(4, 14), gL=.1, gR=.1); c.k(15, hL=cs(.16, .54, .06), hR=cs(.10, .55, .04))
    c.k(21, hL=cs(.26, .52, .16), hR=cs(.16, .54, .16), eL=(-.3, 1, -.4), eR=(-.3, 1, -.4), gL=.5, gR=.5); c.k(n, hL=cs(.34, .40, -.10), hR=cs(.22, .44, -.12), gL=.9, gR=.9, uL=(4, 4), uR=(3, 4))
    _legs(c, [(3, .30, .03, -.76, 66), (6.5, .02, .02, -.93, 82), (12, -.12, .02, -.92, 84), (17, .02, .03, -.86, 66), (21, .22, .03, -.76, 24), (25, .24, .03, -.86, 8), (n, .24, .02, -.80, 4)],
          [(2.4, .84, .0, -.42, 30), (6.5, .30, .01, -.88, 74), (12, -.06, .02, -.93, 84), (17, -.04, .03, -.84, 70), (21, .06, .03, -.74, 34), (25, -.06, .04, -.84, 26), (n, -.16, .04, -.78, 28)])
    c.events += [(0, 'launch', 1.0), (27, 'step_L', 1.0), (27, 'step_R', 1.0)]
    return c


SHORT = [(0, .66), (1, .74), (4, .94), (7, 1.06), (10, 1.11), (13, 1.08), (16, .97), (19, .79), (22, .53), (25, .20), (27, 0), (99, 0)]


@own('echo')
def sig_rebound_short():
    """Off a guard there is no way to go: a hasty tight ball almost on the spot, turned too far. She comes down on her heels,
    sits deep, saves herself with both arms and one step, and stands there open."""
    n = 39; c = _air('sig_rebound_short', n, [-.006 * min(f, 27) for f in range(n + 1)], path(SHORT, n), 'ECHO; counted from the kick-off')
    A = -360
    _thrown(c, 27, 1.0, [(0, .54), (3, .34), (8, .08), (14, .0), (27, -.10)]); c.k(3, pel=(2, -118, -2), chest=(0, -122, 0), head=(0, -100, 0)); c.k(7, pel=(0, -196, 4), chest=(0, -172, 4), head=(0, -146, 0))
    c.k(12, pel=(-6, -286, 6), chest=(-6, -258, 8), head=(-4, -236, 0)); c.k(17, pel=(-20, A + 2, 6), chest=(-16, A + 14, 8), head=(-6, A + 8, 0))
    c.k(22, pel=(-34, A - 12, 2), chest=(-26, A - 12, 4), head=(-6, A + 10, 0)); c.k(27, pel=(-40, A - 14, 0), chest=(-34, A - 10, 0), head=(-6, A + 14, 0))
    c.k(30, hip=(-.17, -.012, -.440), pel=(-42, A - 6, 0), chest=(-34, A + 26, -4), head=(-6, A + 14, 0)); c.k(33.4, hip=(-.12, -.012, -.300), pel=(-40, A + 10, 0), chest=(-36, A + 30, 3), head=(-7, A + 6, 0))
    o = lambda v: (v[0], v[1] + A, v[2]); c.k(n, **{**STANCE, 'pel': o(STANCE['pel']), 'chest': o(STANCE['chest']), 'head': o(STANCE['head'])})
    c.k(4, hL=cs(.34, .22, -.30), hR=cs(.34, .22, -.32), eL=(-.4, 1, -.2), eR=(-.4, 1, -.2), gL=1, gR=1, uL=(6, 0), uR=(6, 0)); c.k(13, hL=cs(.36, .16, -.36), hR=cs(.36, .16, -.38)); c.k(20, hL=cs(.16, .54, .26), hR=cs(.08, .54, .30), eL=(-.4, 1, -.3), eR=(-.4, 1, -.3), gL=.2, gR=.2, uL=(4, 14), uR=(4, 14))
    c.k(27, hL=cs(.10, .56, .30), hR=cs(.38, .36, .34), uL=(4, 14), uR=(6, 14)); c.k(30.4, hL=cs(.44, .40, .10), hR=cs(-.10, .56, .10), uL=(6, 8), uR=(0, 8)); c.k(34, hL=cs(.24, .50, -.10), hR=cs(.30, .44, -.16), uL=(4, 4), uR=(4, 3), gL=.6, gR=.6)
    for s in 'LR':
        c.k(21, **{'kf' + s: 1}); c.k(25.5, **{'kf' + s: 0}); c.k(n, **{'kf' + s: 0})
    _legs(c, [(3, .34, .03, -.60, 50), (7, .44, .04, -.34, 46), (13, .44, .04, -.32, 40), (18, .34, .04, -.50, 20), (22, .40, .03, -.74, -6), (27, .4, .03, -.8, -6)], [(2.4, .76, .0, -.44, 40), (7, .40, .04, -.36, 50), (13, .42, .04, -.34, 44), (18, .22, .04, -.56, 26), (22, .10, .04, -.80, 6), (27, .1, .03, -.8, 0)])
    c.foot['L'] = []; c.foot['R'] = []; f0 = FEET; c.fk('L', 0, f0['L'][0], f0['L'][1]); c.fk('R', 0, f0['R'][0] + .2, f0['R'][1])
    c.fk('L', 24, .34, .13, SOLE + .30, -12, -24, ref=27); c.fk('L', 27, .34, .13, SOLE + .02, -12, -22, ref=27, m='hit'); c.fk('L', 28.4, .34, .13, SOLE, -12, 0, ref=27); c.hold('L', 32.5, heel=0); c.fk('L', 34.4, .32, .125, SOLE + .06, -12, 14, ref=27); c.fk('L', 36.6, *f0['L'][:2], SOLE, f0['L'][2], 14, ref=27, m='hit'); c.hold('L', n, heel=12)
    c.fk('R', 24, .06, -.16, SOLE + .34, -44, -10, ref=27); c.fk('R', 27.4, .02, -.16, SOLE, -44, -6, ref=27, m='hit'); c.hold('R', 28.4, heel=20); c.fk('R', 30, -.20, -.16, SOLE + .08, -48, 34, ref=27); c.fk('R', 31.8, f0['R'][0] - .04, f0['R'][1], SOLE, f0['R'][2], 30, ref=27, m='hit'); c.hold('R', n, heel=26)
    c.events += [(0, 'launch', .8), (27, 'step_L', 1.0), (27.4, 'step_R', 1.0), (31.8, 'step_R', .7)]
    return c


OVER = [(0, .66), (3, .99), (6, 1.24), (9, 1.41), (12, 1.51), (15, 1.54), (18, 1.48), (21, 1.35), (24, 1.14), (27, .86), (30, .50), (33, .08), (34, 0), (99, 0)]
OCUT = 26


@own('echo')
def sig_rebound_over():
    """Forward, counted from the kick-off. She does not push away but pulls herself up on the boot that stands on his chest, runs
    on over his shoulder with the other one, dives, and uses him as a gym horse: both hands on his head, legs together straight
    up, half a turn on the hands, and down behind him, eyes on him."""
    a = _air('sig_rebound_over', OCUT, [.094 * f for f in range(OCUT + 1)], path(OVER, OCUT), 'ECHO')
    a.k(0, lie=(0, 0, 0)); a.k(9, lie=(0, 0, 0)); a.k(OCUT, lie=(-141, -141, -166)); a.k(14, lie=(-28, -30, -20)); a.k(20, lie=(-112, -116, -110))
    XS = [(0, .54), (3, .50), (6, .36), (10, .20), (17, .08), (26, -.04)]; _thrown(a, 34, .95, XS, .0107); a.k(2.6, pel=(2, -34, -2), chest=(0, -22, 0), head=(0, -10, 0)); a.k(5, pel=(0, 6, 0), chest=(0, 34, 0), head=(0, 26, 0))
    a.k(9, pel=(0, 74, 0), chest=(0, 104, 0), head=(0, 86, 0)); a.k(13, pel=(0, 146, 0), chest=(0, 162, 0), head=(0, 138, 0))
    a.k(17, pel=(0, 194, 0), chest=(0, 192, 0), head=(0, 172, 0)); a.k(21.5, pel=(0, 262, 0), chest=(0, 252, 0), head=(0, 246, 0)); a.k(OCUT, pel=(0, 330, 0), chest=(0, 318, 0), head=(0, 330, 0), m='lin')
    # his head goes down under the blow: her arms give way with it and push off again, or the hands stand in the air above the helmet
    sag = lambda f: float(np.interp(f, (10.5, 12, 13.5, 15, 16.5, 18.5, 21, 23), (0, .08, .18, .22, .19, .10, .03, 0)))
    a.ch['hip'] = [(f, (v[0], v[1], v[2] - sag(f)), *m) for f, v, *m in a.ch['hip']]
    a.k(3, hL=cs(.30, .40, .10), hR=cs(.30, .40, .10), gL=.4, gR=.4); a.k(6, hL=cs(.46, .28, .20), hR=cs(.46, .28, .20), eL=(-.1, 1, -.2), eR=(-.1, 1, -.2), gL=.0, gR=.0, uL=(8, 14), uR=(8, 14)); a.k(10, hL=cs(.34, .20, .44), hR=cs(.34, .20, .44), uL=(4, 26), uR=(4, 26))
    a.k(13, hL=cs(.10, .19, .50), hR=cs(.10, .19, .50), eL=(.2, 1, 0), eR=(.2, 1, 0)); a.k(17.5, hL=cs(.02, .20, .52), hR=cs(.02, .20, .52)); a.k(22, hL=cs(.10, .50, .28), hR=cs(.06, .52, .28), eL=(-.3, 1, -.2), eR=(-.3, 1, -.2), gL=.3, gR=.3, uL=(4, 14), uR=(4, 14)); a.k(OCUT, hL=cs(.18, .56, .06), hR=cs(.12, .57, .06), uL=(4, 8), uR=(4, 8))
    _legs(a, [(2.6, .56, .02, -.30, 10), (5, .62, .0, -.56, 0), (7.4, .16, .0, -.90, 34), (11, -.20, .01, -.92, 74), (14.5, -.02, .0, -.95, 86), (17.5, .06, .0, -.95, 86), (21.5, .44, .02, -.58, 50), (24, .50, .04, -.48, 34), (OCUT, .46, .04, -.54, 24)],
          [(2.6, .50, .0, -.70, 30), (5, .10, .0, -.84, 50), (8, -.30, .0, -.84, 76), (11.5, -.16, .0, -.93, 84), (14.5, .0, .0, -.95, 86), (17.5, .04, .0, -.95, 86), (21.5, .30, .02, -.66, 60), (24, .30, .04, -.56, 50), (OCUT, .24, .04, -.60, 40)])
    a.events += [(0, 'launch', 1.0), (5, 'step_L', 1.0), (14, 'pat', .6)]
    last = {k: (v[-1][1] if isinstance(v[-1][1], tuple) else (v[-1][1],)) for k, v in ((c, sorted(a.ch[c], key=lambda z: z[0])) for c in a.ch) if v}; B0 = flipped(last, 0)
    n = 8; b = Clip('sig_rebound_over', n, [-.094 * f for f in range(n + 1)], ry=path([(0, .96), (1, .86), (4, .50), (7, .08), (8, 0)], n), start=False, end=False, air=True); b.k(0, **STANCE); b.k(0, m='lin', **B0)
    _thrown(b, 34, .95, [(26, .04), (34, -.02)], .0107, OCUT)
    b.k(n, pel=(180, 356, 0), chest=(180, 346, 0), head=(180, 354, 0), lie=(141, 141, 170), hL=cs(.34, .42, -.08), hR=cs(.22, .46, -.08), eL=(-.3, 1, -.5), eR=(-.3, 1, -.5), gL=.9, gR=.9, uL=(4, 4), uR=(3, 4))
    for s in 'LR':
        o = 'R' if s == 'L' else 'L'; e = a.leg[o][-1]; b.foot[s] = []; b.fk(s, 0, *FEET[s][:2]); b.k(0, **{'kf' + s: 1}); b.legkey(s, e[0] - OCUT, *e[1])
    _legs(b, [(5, .22, .03, -.86, 10), (n, .24, .02, -.82, 4)], [(5, .0, .04, -.80, 26), (n, -.14, .04, -.78, 26)])
    b.events += [(n - .5, 'step_L', 1.0), (n - .5, 'step_R', 1.0)]
    return _joined('sig_rebound_over', a, b, OCUT, 'ECHO; counted from the kick-off, the face turns at 26')


# ------------------------------------------------------------------- moving parts of the robots, over the general rule of their own scripts
def _ramp(f, *k):
    return np.stack([np.interp(f, [q[0] for q in k], [q[i] for q in k]) for i in range(1, len(k[0]))], 1)


def _ears(*keys, lids):
    """Echo's ears: (frame, turn, back at the fork, back at the hinge), 58 behind and 18 hanging: flying back in the wind, -14: pricked up. Lids: (frame, closed)."""
    def f(old, n, c, m):
        t = np.arange(m + 1.); L, w = old(n, c, m); e = _ramp(t, *keys); late = _ramp(np.maximum(t - 1, 0), *keys); lid = _ramp(t, *lids); return np.stack([e, late], 1), np.repeat(lid, 2, 1)
    return f


def _gears(rev, lid, brow, spade):
    """Titan: engine speed, hatches, eyebrows (down: angry, up: sorry), the heel spade that holds him: (frame, value) each."""
    def f(old, n):
        m, o = old(n); t = np.arange(m + 1.); q = lambda k: _ramp(t, *k)[:, 0]; k = np.abs(np.sin(2 * np.pi * t / 9)); r = q(rev)
        o['x_flap_L'], o['x_flap_R'] = 7 + 5 * k + r * (34 + 9 * k), 7 + 5 * np.roll(k, 3) + r * (34 + 9 * np.roll(k, 3)); o['x_hatch_L'] = q(lid); o['x_hatch_R'] = .72 * np.interp(t - 1.5, t, o['x_hatch_L'])
        o['x_visor_L'], o['x_visor_R'] = q(brow), .85 * q(brow); o['x_brace_L'], o['x_brace_R'] = q(spade), 0 * t; o['x_beacon_01'] = 720 * np.clip(t / TD, 0, 1) ** 2 * (3 - 2 * np.clip(t / TD, 0, 1)) if m == TD else 0 * t; return m, o
    return f


_REV = [(0, 0), (12, 1), (18, 1), (30, 0)]; _WOBBLE = [(20, 0), (T0, 0), (T0 + 1.5, 48), (T0 + 4, 4), (T0 + 6, 22), (T0 + 8, 0)][1:]
PARTS = dict(
    sig_aftershock=_gears(_REV, [(0, 0), *_WOBBLE, (30, 26), (38, 26), (46, 0)], [(0, 0), (10, 13), (20, 13), (34, 0)], [(0, 0), (9, 0), (13, 128), (33, 128), (35, 0)]),
    sig_aftershock_fists=_gears(_REV, [(0, 0), *_WOBBLE, (48, 0)], [(0, 0), (10, 13), (20, 13), (27, -16), (42, -16), (48, 0)], [(0, 0), (9, 0), (13, 128), (32, 128), (35, 0)]),
    sig_aftershock_bounce=_gears([(0, 1), (12, 0)], [(0, 0), (4, 30), (7, 2), (9, 40), (12, 0)], [(0, 13), (3, -18), (14, -18), (24, 0)], [(0, 128), (13, 128), (15, 0)]),
    sig_aftershock_step=_gears(_REV[:3], [(0, 0), (10.4, 0), (12, 26), (14, 2), (15, 12), (17, 0)], [(0, 0), (10, 13)], [(0, 0), (11, 0), (14, 128)]),
    sig_rebound_back=_ears((0, 34, 40, 22), (7, 30, 56, 26), (16, 24, 40, 26), (22, 18, -8, -10), (28, 16, -14, -18), lids=((0, 28), (14, 18), (20, 0), (28, 0))),
    sig_rebound_short=_ears((0, 34, 40, 22), (7, 34, 58, 30), (18, 26, 40, 26), (26, 12, -14, -18), (29.5, 14, 30, 40), (33, 42, -14, -8), (39, 8, 6, 8), lids=((0, 28), (18, 10), (23, 0), (28, 0), (30, 40), (32, 0), (39, 0))),
    sig_rebound_over=_ears((0, 34, 40, 22), (5, 30, 50, 30), (14, 26, 30, 20), (20, 24, 50, 26), (28, 18, -8, -10), (34, 16, -14, -18), lids=((0, 28), (6, 0), (13, 0), (16, 30), (20, 0), (34, 0))))


def _hood(keys, fangs, jaw):
    """Viper: how far the hood is open, the fangs on the forearms, the jaw in degrees."""
    def f(old, m, ex, track):
        H, fl, fa, j, w = old('idle', m, {}); h = track(m, keys); t = np.arange(m); H = np.stack([np.interp(np.clip(t - d, 0, m - 1), t, h) for d in (0, .5, 1.)], 1); fl = np.clip(H[:, 0] - 1, 0, 1) * 5; return np.minimum(H, 1.05), fl, track(m, fangs)[:, None] * np.ones((1, 2)), track(m, jaw), w
    return f


HOOD = dict(sig_sidewinder=_hood([(0, .95), (5, .5), (9, .06), (13, .06), (20, .30), (28, .6), (36, 1.05), (41, .95)], [(0, 0), (11, 1), (22, 1), (30, 0), (41, 0)], [(0, 3), (12, 16), (20, 6), (41, 3)]),
            sig_sidewinder_through=_hood([(0, .10), (9, .04), (15, .10), (20, .55), (24, 1.15), (28, .95)], [(0, 1), (6, 0), (28, 0)], [(0, 10), (6, 3), (18, 3), (23, 20), (28, 5)]))
