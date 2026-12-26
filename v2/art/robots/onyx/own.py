"""ONYX's own clips on top of the shared set, then the shared exporter. Nothing in art/anim is changed; its
stance, its trunk and its versions of single clips are patched in memory.

    KB_BODY=onyx KB_ANIM_WORK=WORK python3 own.py ANIM_COPY OUT.glb [clip ...]

ANIM_COPY is a copy of v2/art/anim with rigs/onyx.json dumped from onyx.glb (README). One idea runs through all of
them: it was built to walk upright and never learned it. It hangs forward from the hips, the claws reach the knees,
it rocks as if it were still chained, and nothing it does is meant for anybody watching."""
import inspect
import math
import os
import sys
import numpy as np

anim = os.path.abspath(os.environ.get('KB_ANIM_DIR') or sys.argv[1])
sys.path[:0] = [anim, anim + '/../kit', anim + '/tools']
import styles                                                                     # noqa: E402
styles.STYLES['onyx'].update(hip=(-.070, -.02, -.190), pel=(-34, 24, 0), chest=(-26, 47, 3), head=(-8, 6, -3),
                             hL=(.520, .400, -.215), hR=(.470, .430, -.330), eL=(-.35, 1, -.25), eR=(-.45, 1, -.2), tL=(24,), tR=(18,), bL=(10, 0), bR=(8, 0), gL=.26, gR=.30, uL=(10, 2), uR=(8, 4),
                             feet=dict(L=(.340, .190, -6), R=(-.320, -.235, -46)), heel=dict(L=0, R=14), beat=48, sway=1.0, walk=(24, 46), tread=1.25, lunge=.05,
                             guard=dict(hip=(-.090, -.012, -.225), pel=(-28, 14, 0), chest=(-18, 26, 0), head=(-6, 26, 0), hL=(.500, .125, .230, 1), hR=(.500, .110, .200, 1), eL=(.4, .30, -1), eR=(.4, .30, -1),
                                        tL=(30,), tR=(30,), bL=(0, 0), bR=(0, 0), gL=(.80,), gR=(.80,), uL=(12, 12), uR=(12, 12)))
import solver as S                                                                # noqa: E402

# trunk by height above spine_03: two breast slabs, wide under the arm, narrow at the bellows (half depth, half width)
S.BELLY['onyx'] = dict(z=(-.20, -.16, -.10, -.02, .06, .13, .21, .28, .35, .42, .50, .57), rx=(.10, .125, .125, .140, .165, .185, .195, .190, .180, .165, .130, .08), ry=(.10, .135, .135, .150, .205, .242, .246, .232, .205, .180, .145, .08),
                       x=(0, 0, 0, 0, .004, .002, -.004, -.014, -.036, -.068, -.10, -.11), wrist=dict(L=.092, R=.092), fore=dict(L=(.078, .092, .086), R=(.078, .092, .086)), upper=.078, step=.150)
_t = inspect.getsource(S.around)
_a = "for t in ((.10, .28, .46, .64) if q == 'R' else ())"                        # that cylinder belongs to Brass
assert _a in _t
exec(compile(_t.replace(_a, 'for t in ()'), S.__file__, 'exec'), S.__dict__)
_t = inspect.getsource(S.swing)
_a = "a * w)"                                                                     # the furnace gets out of the way of a raised arm
assert _a in _t
exec(compile(_t.replace(_a, "a * (w + .30 * smooth((a - 40) / 60)))"), S.__file__, 'exec'), S.__dict__)
_t = inspect.getsource(S._solve)
_a = "(.35 if c.name.startswith('throw_lift') else 1)"
_b = ".15 + .17 * smooth((.20 - q_[:, 2]) / .22) + (.09 if s == 'R' else .03) * smooth((.02 - q_[:, 2]) / .12)"
_c = "gap = .255 if s == 'L' else .275"
assert _a in _t and _b in _t and _c in _t
exec(compile(_t.replace(_a, '1').replace(_b, '-.02').replace(_c, 'gap = GAP'), S.__file__, 'exec'), S.__dict__)
S.GAP = .125
import clips as K                                                                 # noqa: E402
import sigs                                                                       # noqa: E402
import falls                                                                      # noqa: E402,F401
from solver import STANCE, FEET, HEELUP, SOLE                                     # noqa: E402

S._STAMP['x'] = [*S._stamp(None), repr(styles.STYLES['onyx']), repr(S.BELLY['onyx']), S.GAP]
add, TAU = K._add, 2 * math.pi
sm = lambda x: float(S.smooth(x))
cs = lambda a, b, c: (a, b, c, 1)                                                 # hand key in chest space: forward, outward, up from the shoulder line
SRC = {}


def patch(mod, name, *pairs):
    """A shared clip with a few numbers changed; fails loudly when the shared text has moved on."""
    t = SRC.setdefault((mod, name), inspect.getsource(getattr(mod, name)))
    for a, b in pairs:
        assert a in t, (name, a)
        t = t.replace(a, b)
    SRC[mod, name] = t
    exec(compile(t, mod.__file__, 'exec'), mod.__dict__)


def c0(v, sg):
    """A chest-space key in the axes of the stance, for mixing with stance keys."""
    return tuple(S.ypr(np.array(STANCE['chest'], float)) @ np.array([v[0], v[1] * sg, v[2]]))


def mix3(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(a, b))


gate = lambda f, a, b, c, d: sm((f - a) / (b - a)) * sm((d - f) / (d - c))
K.DUCK.update(hip=(-.060, -.015, -.415), pel=(-34, 34, 0), chest=(-28, 62, 0), head=(-7, 14, 0), hL=cs(.52, .36, -.10), hR=cs(.46, .38, -.16), eL=(-.3, 1, .0), eR=(-.4, 1, .0))      # the crouch it is at home in: claws just above the floor
K.GUARD_LOW.update(hip=(-.075, -.015, -.400), pel=(-30, 24, 0), chest=(-20, 42, 0), hL=(.47, .130, .06, 1), hR=(.45, .115, .04, 1))
SCRAPE = [(56, .300, .260, -.360), (64, .330, .215, -.440), (68, .275, .140, -.464), (72, .285, .110, -.463), (76, .330, .110, -.450), (83, .430, .240, -.360)]     # the right claws go down the thigh of the leg in front; solved against the mesh, contact from 64 to 76


def idle():
    """Three rocks against a chain that is not there any more. Rock one runs into the end of it. In rock two the right
    claws scrape down the thigh of the front leg. In rock three it only looks, and the jaw hangs open."""
    n = 144; b = STANCE
    c = S.Clip('idle', n, loop=True, cells=12, note='loop, three rocks of 48 frames; the chain ends at 26; claws on the own thigh from 64 to 76')
    for ch in c.ch:
        c.ch[ch] = []
    c.k(0, **b)
    for f in range(0, n, 3):
        p = TAU * f / 48; a = 1.0 + .75 * gate(f, 4, 20, 28, 45) + .55 * gate(f, 93, 106, 128, 143.9); u = gate(f, 98, 104, 107, 113) + gate(f, 114, 120, 123, 130); w = lambda ph, m=1: (math.sin(m * p - ph) + math.sin(ph)) * a
        jerk = -.062 * gate(f, 21, 26, 26.5, 38); h = gate(f, 46, 57, 76, 90)
        c.k(f, hip=add(b['hip'], (.044 * w(0) + jerk, .020 * w(.5), -.016 * (1 - math.cos(2 * p)) * a - .020 * h - .022 * u)), pel=add(b['pel'], (2.5 * w(.2), 1.8 * w(.4) + 3 * u, 2.6 * w(0))),
            chest=add(b['chest'], (-5.5 * w(.8) + 5 * h, 3.6 * w(.9) + 230 * jerk + 3 * h - 5 * u, -4.5 * w(.6) - 4 * h)), hL=add(b['hL'], (.034 * w(1.4), .010 * w(1.2), .016 * w(1.3, 2))), uL=add(b['uL'], (2 * w(1.2), 3 * w(1.3, 2) + 11 * u)), uR=add(b['uR'], (2 * w(1.4), 3 * w(1.6, 2) + 13 * u)),
            jaw=9 * u + 3 * gate(f, 98, 112, 126, 140) + 3 * gate(f, 22, 26, 30, 40))
        if not 46 < f < 92:
            c.k(f, hR=add(b['hR'], (.030 * w(1.7), .012 * w(1.4), .014 * w(1.6, 2))))
    for f, x, y, z in SCRAPE:
        c.k(f, hR=cs(x, y, z))
    c.k(46, eR=b['eR'], tR=b['tR'], gR=b['gR'], bR=b['bR']); c.k(58, eR=(-.6, 1, .1), tR=(62,), gR=(.34,), bR=(16, 0)); c.k(74, eR=(-.6, 1, .1), tR=(62,), gR=(.30,), bR=(12, 0)); c.k(92, eR=b['eR'], tR=b['tR'], gR=b['gR'], bR=b['bR'])
    c.k(58, gL=.30); c.k(100, gL=.26); c.k(106, gL=.62); c.k(112, gL=.20); c.k(124, gL=.26)
    a, p, r = b['head']                                                           # never away from you, only the angle changes
    for f, *v in ((0, 0, 0, 0), (20, 1, 4, 3), (27, -4, -13, -6), (33, 2, 5, 2), (44, 0, 0, 0), (60, 2, 5, 4), (78, 2, 4, 5), (92, 0, 0, 0), (104, -5, -2, -15), (126, -6, -3, -17), (138, 0, 0, 0)):
        c.k(f, head=(a + v[0], p + v[1], r + v[2]))
    for s in 'LR':
        c.foot[s] = []
    for f in range(0, n, 6):
        w = math.sin(TAU * f / 48)
        c.place('L', f, heel=0); c.place('R', f, heel=HEELUP['R'] + 7 * max(0, w))
    c.events += [(26, 'chain', .6), (64, 'claw', .4), (72, 'claw', .3)]
    return c


FLOOR = dict(f=[0, 5, 10, 14, 19, 24, 28, 32, 36, 40, 44, 48], R=[.142, .15, .188, .195, .188, .185, .174, .170, .170, .170, .172, .172], L=[.196, .186, .160, .153, .215, .197, .203, .206, .207, .208, .208, .208])      # solved on the mesh: tips 2 mm above the floor


def intro():
    """Comes on all fours out of the dark: claw, claw, foot, foot. The head comes up first and finds you. It stands up,
    and stops halfway. That is as far as it goes."""
    c = S.Clip('intro', 70, start=False, cells=12, note='ends in idle frame 0', cz=.9)
    c.k(0, **STANCE)
    c.k(0, hip=(-.56, -.02, -.400), pel=(-14, 56, 0), chest=(-10, 84, 0), head=(-4, 66, 0), eL=(-.5, 1, .2), eR=(-.5, 1, .2), tL=40, tR=40, bL=(-30, 0), bR=(-30, 0), gL=.12, gR=.12, uL=(14, 6), uR=(14, 6))
    c.k(12, hip=(-.42, .035, -.385), pel=(-26, 55, 5), chest=(-32, 84, 6), head=(-6, 60, 4))
    c.k(24, hip=(-.27, -.040, -.395), pel=(-14, 54, -5), chest=(6, 85, -6), head=(-4, 58, -4))
    c.k(33, hip=(-.19, -.01, -.390), pel=(-24, 50, 0), chest=(-16, 82, 0), head=(-6, 40, 6)); c.k(40, head=(-7, 4, 9)); c.k(46, hip=(-.175, -.01, -.400), pel=(-26, 48, 0), chest=(-18, 80, 0), head=(-7, 2, 11), jaw=0)
    c.k(42, jaw=9); c.k(52, jaw=7); c.k(62, jaw=0)
    c.k(55, hip=(-.09, -.015, -.235), pel=(-33, 28, 0), chest=(-25, 52, 2), head=(-8, 2, 4)); c.k(61, hip=(-.070, -.02, -.176), pel=(-34, 21, 0), chest=(-26, 42, 3), head=(-8, 4, -2))
    r, l = (lambda f: float(np.interp(f, FLOOR['f'], FLOOR['R']))), (lambda f: float(np.interp(f, FLOOR['f'], FLOOR['L'])))      # wrist height at which the claw tips stand on the floor
    c.strike('R', [(0, (.10, -.25, r(0))), (4, (.14, -.32, .20)), *[(f, (.50, -.31, r(f)), 'hit' if f == 11 else '') for f in range(11, 48, 4)], (54, (.36, -.34, .30))], [(0, 1), (47, 1), (56, 0)])
    c.strike('L', [*[(f, (.28, .25, l(f))) for f in (0, 5, 10, 14)], (18, (.40, .26, .17)), *[(f, (.66, .23, l(f)), 'hit' if f == 24 else '') for f in range(24, 46, 4)], (53, (.46, .32, .34))], [(0, 1), (46, 1), (55, 0)])
    c.k(50, eL=(-.5, 1, .1), eR=(-.5, 1, .1), gL=.10, gR=.10, bL=(-20, 0), bR=(-20, 0)); c.k(64, eL=STANCE['eL'], eR=STANCE['eR'], gL=STANCE['gL'], gR=STANCE['gR'], bL=STANCE['bL'], bR=STANCE['bR'], tL=STANCE['tL'], tR=STANCE['tR'])
    for s in 'LR':
        c.foot[s] = []
    c.fk('L', 0, -.42, .19, SOLE, -8, 40); c.fk('R', 0, -.80, -.22, SOLE, -14, 44)
    c.hold('L', 8, heel=28); c.step('L', 8, 17, x=FEET['L'][0] - .30, y=.19, yaw=-8, ref=0, lift=.12, heel=30, land='ball', peel=22); c.hold('L', 26, heel=34); c.step('L', 27, 35, lift=.06, land='ball', heel=0, peel=30)
    c.hold('R', 18, heel=48); c.step('R', 18, 28, x=-.40, y=-.23, yaw=-26, ref=0, lift=.07, heel=46, land='ball', peel=46); c.hold('R', 48, heel=48); c.step('R', 49, 57, lift=.03, heel=HEELUP['R'], land='ball', peel=48)
    c.hold('L', 70); c.hold('R', 70)
    c.events += [(11, 'claw', .5), (24, 'claw', .6), (35, 'step_L', .5), (42, 'servo', .5), (57, 'step_R', .5)]
    return c


LOW = {**STANCE, **dict(hip=(-.075, -.015, -.330), pel=(-32, 34, 0), chest=(-26, 62, 0), head=(-8, -6, 8), hL=cs(.55, .37, -.12), hR=cs(.48, .40, -.20), eL=(-.3, 1, .0), eR=(-.4, 1, .0), gL=(.16,), gR=(.18,))}


def select():
    """On the turntable it does not know that it is being shown. It rocks low, the head turns after a sound, too far, comes back, and stops at you."""
    n = 180
    c = S.Clip('select', n, loop=True, start=False, end=False, cells=12, note='loop')
    b = LOW; c.k(0, **b)
    for f in range(0, n, 3):
        p = TAU * f / 60; k = 1 - .75 * gate(f, 96, 112, 160, 176); w = lambda ph, m=1: (math.sin(m * p - ph) + math.sin(ph)) * k
        c.k(f, hip=add(b['hip'], (.040 * w(0), .030 * w(.4), -.012 * w(.3, 2))), pel=add(b['pel'], (3 * w(.2), 1.5 * w(.4), 3 * w(0))), chest=add(b['chest'], (-7 * w(.7), 3 * w(.8), -5 * w(.5))),
            hL=(b['hL'][0] + .030 * w(1.3), b['hL'][1], b['hL'][2] + .020 * w(1.2, 2), 1), hR=(b['hR'][0] + .030 * w(1.6), b['hR'][1], b['hR'][2] + .020 * w(1.5, 2), 1), jaw=6 * gate(f, 112, 124, 150, 166))
    a, p, r = b['head']
    for f, *v in ((0, 0, 0, 0), (20, 8, 4, -4), (32, 62, 6, -10), (52, 66, 4, -12), (62, -58, 6, 14), (84, -62, 2, 16), (100, 0, 0, 0), (118, 0, -3, 22), (150, 0, -3, 24), (170, 0, 0, 0)):
        c.k(f, head=(a + v[0], p + v[1], r + v[2]))
    c.fk('L', 0, .24, .21, SOLE, 2, 0); c.fk('R', 0, -.20, -.25, SOLE, -34, 10)
    return c


WIN_A = {**LOW, 'hip': (.090, -.01, -.285), 'pel': (-22, 32, 0), 'chest': (-12, 58, 0), 'head': (-4, -10, 13), 'jaw': (8,)}                 # it has seen you
WIN_B = {**LOW, 'hip': (-.120, -.015, -.400), 'pel': (-24, 38, 0), 'chest': (-16, 70, 0), 'head': (-6, -4, -12), 'hL': cs(.50, .30, .02), 'hR': cs(.44, .32, -.06), 'jaw': (6,)}


def win_a():
    """Goes on looking for something to hit: left, right, turns the head further than it should, and sees you. One step nearer."""
    c = S.Clip('win_a', 150, end=False, cells=12, note='holds the last frame', cz=1.0)
    c.k(12, hip=(-.06, .02, -.300), pel=(-10, 30, 3), chest=(26, 54, 4), head=(52, 10, -6), hR=cs(.60, .28, -.02), eR=(-.2, 1, -.1), gR=.08, hL=cs(.42, .44, -.20)); c.k(22, head=(58, 8, -9), chest=(30, 55, 4))
    c.k(32, hip=(-.05, -.05, -.310), pel=(-52, 31, -3), chest=(-86, 56, -5), head=(-104, 12, 8), hL=cs(.60, .26, -.02), eL=(-.2, 1, -.1), gL=.08, hR=cs(.40, .46, -.22), gR=.3); c.k(46, head=(-116, 8, 12), chest=(-90, 57, -5))
    c.k(52, head=(-116, 8, 12)); c.k(60, hip=(-.07, -.02, -.320), pel=(-34, 33, 0), chest=(-28, 60, 0), head=(-6, 4, 0), hL=LOW['hL'], hR=LOW['hR'], gL=.2, gR=.2); c.k(74, head=(-6, -4, 2)); c.k(96, head=(-6, -6, 12), hip=(-.075, -.015, -.335), chest=(-26, 62, 0), jaw=2)
    c.k(112, hip=(.02, .015, -.300), pel=(-26, 32, 2), chest=(-18, 59, 2)); c.k(124, **WIN_A); c.k(150, **WIN_A)
    c.hold('L', 100); c.step('L', 100, 115, x=.500, y=.19, yaw=-4, ref=0, lift=.07, heel=0, land='heel', peel=24); c.hold('L', 150)
    c.hold('R', 118, heel=30); c.hold('R', 150, heel=34)
    c.events += [(32, 'servo', .8), (60, 'servo', .4), (115, 'step_L', .8)]
    return c


def win_b():
    """Drives both claws into the floor and pulls four furrows towards itself, slowly, with a look at nobody. Then it looks up."""
    c = S.Clip('win_b', 150, end=False, cells=12, note='holds the last frame', cz=.9)
    c.k(16, hip=(-.10, -.01, -.120), pel=(-32, 8, 0), chest=(-28, 20, 0), head=(-6, 24, 0), hL=cs(.26, .58, .24), hR=cs(.22, .60, .28), eL=(-.4, 1, -.3), eR=(-.4, 1, -.3), gL=.05, gR=.05, uL=(0, 14), uR=(0, 14), jaw=10)
    c.k(26, hip=(-.02, -.012, -.390), pel=(-26, 48, 0), chest=(-20, 84, 0), head=(-6, 62, 0), gL=.42, gR=.42, eL=(-.4, 1, .2), eR=(-.4, 1, .2), bL=(-24, 0), bR=(-24, 0), jaw=(0, 'hit'))
    c.k(36, hip=(-.03, -.012, -.400), pel=(-26, 48, 0), chest=(-20, 85, 0), head=(-6, 64, 0)); c.k(96, hip=(-.200, -.012, -.420), pel=(-26, 44, 0), chest=(-18, 80, 0), head=(-6, 58, 0), gL=.55, gR=.55)
    c.k(66, chest=(-24, 84, 5), head=(-8, 62, 4)); c.k(110, hip=(-.150, -.015, -.410), chest=(-17, 74, 0), head=(-6, 40, -4)); c.k(128, **WIN_B); c.k(150, **WIN_B)
    z = .030
    c.strike('L', [(0, (.4, .3, .8)), (18, (.62, .34, 1.30)), (26, (.78, .20, z), 'hit'), (36, (.78, .20, z)), (96, (.36, .24, z)), (104, (.34, .26, .06)), (118, (.36, .30, .26))], [(16, 0), (24, 1), (98, 1), (118, 0)])
    c.strike('R', [(0, (.3, -.3, .8)), (18, (.58, -.36, 1.30)), (26, (.72, -.22, z), 'hit'), (38, (.72, -.22, z)), (98, (.28, -.27, z)), (106, (.27, -.29, .06)), (120, (.30, -.32, .26))], [(16, 0), (24, 1), (100, 1), (120, 0)])
    c.hold('L', 150); c.hold('R', 20, heel=20); c.hold('R', 30, heel=42); c.hold('R', 150, heel=42)
    c.ring(26, 'chest', (0, 2.0, 0), 7, .2)
    c.events += [(26, 'slam', .8), (40, 'claw', .6), (60, 'claw', .6), (80, 'claw', .6), (128, 'servo', .4)]
    return c


def hold(name, b):
    """Loop behind a win clip: the bellows pump, the stare does not move."""
    n = 120; c = S.Clip(name, n, loop=True, start=False, end=False, cells=12, note='loop after ' + name[:5], cz=.95)
    c.k(0, **b); src = K.solved(name[:5])[0]
    for f in range(0, n, 3):
        q = TAU * f / 60; w = lambda ph, m=1: math.sin(m * q - ph) + math.sin(ph)
        c.k(f, hip=add(b['hip'], (.014 * w(0), .010 * w(.4), -.010 * w(.2, 2))), pel=add(b['pel'], (1.2 * w(.3), 1.0 * w(0), 1.0 * w(0))), chest=add(b['chest'], (-2.0 * w(.7), 2.6 * w(.4), -1.6 * w(.5))),
            hL=(b['hL'][0] + .010 * w(1.2), b['hL'][1], b['hL'][2] + .010 * w(1.0), 1), hR=(b['hR'][0] + .010 * w(1.4), b['hR'][1], b['hR'][2] + .010 * w(1.2), 1), jaw=b['jaw'][0] + 1.5 * w(.6))
    y, p, r = b['head']; g = 1 if r > 0 else -1
    for f, *v in ((0, 0, 0, 0), (40, 0, 1, -g * 4), (80, 0, -2, g * 7), (108, 0, 0, 0)):
        c.k(f, head=add((y, p, r), v))
    for s in 'LR':
        c.foot[s] = [(0, max(src.foot[s], key=lambda q: q[0])[1], '')]
    return c


def taunt():
    """No taunt. It takes one step nearer, hangs there a hand's breadth too close, tilts the head, and drags itself back."""
    c = S.Clip('taunt', 72, cells=12, note='own clip, not in the shared list; starts and ends in idle', cz=.95)
    c.k(12, hip=(.05, .0, -.215), pel=(-26, 26, 2), chest=(-14, 50, 3), head=(-6, 0, 0)); c.k(24, hip=(.16, .0, -.270), pel=(-20, 30, 0), chest=(-6, 56, 0), head=(-3, -8, 10), hL=cs(.52, .40, -.14), hR=cs(.46, .43, -.24), gL=.06, gR=.06, jaw=4)
    c.k(44, hip=(.175, .0, -.285), chest=(-5, 58, 0), head=(-3, -10, 24), jaw=10, gL=.06, gR=.06); c.k(50, head=(-3, -10, 24), jaw=9)
    c.step('L', 5, 17, x=.500, y=.19, yaw=-4, ref=0, lift=.06, heel=0, land='heel', peel=20); c.hold('L', 52); c.step('L', 53, 64, lift=.02, peel=8, land='flat')
    c.hold('R', 14, heel=26); c.hold('R', 48, heel=36); c.hold('R', 64, heel=HEELUP['R']); c.hold('R', 72, heel=HEELUP['R'])
    c.events += [(17, 'step_L', .7), (44, 'servo', .4), (58, 'claw', .3)]
    return c


for f_ in (idle, intro, select, win_a, win_b, taunt):
    K.CLIPS[f_.__name__] = f_
K.CLIPS['win_a_hold'] = lambda: hold('win_a_hold', WIN_A)
K.CLIPS['win_b_hold'] = lambda: hold('win_b_hold', WIN_B)

# falls, gets one claw under itself, falls again
_K = "'chest': (-14, -58, 4), 'head': (-10, -34, 0), 'hR': cs(.44, .40, .10), 'hL': cs(.36, .58, .06), 'gR': 1.0"
patch(K, 'ko', (_K, "'chest': (-6, -40, 16), 'pel': (-10, -76, 8), 'head': (-4, -14, 8), 'hR': cs(-.06, .46, -.34), 'hL': cs(.42, .50, .12), 'gR': .1"), ("39: .13", "39: .22"))

# its arms are longer than the shared body's: folded over a blow they go beside the thigh, not through it
patch(K, 'hit_mid', ("hL=cs(.40, .10, -.36), hR=cs(.36, .12, -.40)", "hL=cs(.48, .26, -.22), hR=cs(.44, .27, -.26)"), ("hL=cs(.42, .10, -.40), hR=cs(.36, .14, -.44)", "hL=cs(.48, .27, -.24), hR=cs(.44, .28, -.28)"))
patch(K, 'hit_low', ("hL=cs(.40, .26, -.48)", "hL=cs(.44, .50, -.34)"), ("hL=cs(.38, .28, -.52)", "hL=cs(.42, .52, -.38)"))
patch(K, 'hit_heavy', ("hL=cs(.40, .36, -.40), hR=cs(.30, .42, -.46)", "hL=cs(.52, .46, -.24), hR=cs(.42, .52, -.30)"))
patch(K, '_land', ("hL=(.46, .26, -.26), hR=(.23, -.32, -.24)", "hL=(.48, .40, -.24), hR=(.26, -.42, -.24)"), ("hL=(.5, .23, -.175), hR=(.22, -.285, -.12)", "hL=(.5, .36, -.20), hR=(.24, -.40, -.18)"))
patch(K, 'hit_launch', ("(10, .44, .09, -.58, 40), (14, .40, .11, -.36, 34), (18, .38, .10, -.30, 24)", "(10, .44, .15, -.58, 40), (14, .42, .19, -.36, 34), (18, .38, .15, -.30, 24)"), ("(10, .28, .12, -.64, 50), (14, .38, .13, -.42, 44), (18, .30, .12, -.36, 40)", "(10, .28, .17, -.64, 50), (14, .34, .21, -.42, 44), (18, .30, .17, -.36, 40)"))
patch(sigs, 'thrown_shoulder', ("(24, -1.98, .176, 270)], ARM", "(24, -1.98, .240, 270)], ARM"))
patch(K, '_touch', ("hL=cs(.44, .32, -.44), hR=cs(.18, .42, -.46)", "hL=cs(.46, .48, -.34), hR=cs(.22, .56, -.40)"), ("hL=(.575, .215, -.085), hR=(.265, -.345, -.125)", "hL=add(B['hL'], (.02, .01, .05)), hR=add(B['hR'], (.02, -.02, .05))"),
      ("hL=(.553, .20, -.145), hR=(.238, -.345, -.185)", "hL=B['hL'], hR=B['hR']"), ("pel=(-35, 5, 0), chest=(-31, 9, 0)", "pel=add(B['pel'], (0, -4, 0)), chest=add(B['chest'], (0, -7, 0))"), ("chest=(-32.4, 17, 0)", "chest=B['chest']"))
K.__dict__['add'] = lambda a, b: tuple(np.add(a[:3], b)) + tuple(a[3:])
# Rift Claw: the first rake ends beside the horn and not in the face, the claw then hangs behind the shoulder
patch(sigs, 'sig_rift_claw', ("hR=cs(.10, -.02, .46)", "hR=cs(.26, .26, .46)"), ("hR=cs(-.20, .34, -.16)", "hR=cs(-.10, .52, -.02)"), ("(14, (x - .36, .34, z + .50))", "(14, (x - .34, .10, z + .52))"),
      ("(12.2, (x - .06, .22, z + .22))", "(12.2, (x - .06, .14, z + .24))"))
# Shoulder throw: while it spins in, elbows and claws go round its own chest and head, the foot steps over the other. Shifts found by a search over depth inside its own body
sigs.PP = dict(L=(.026, -.160, -.359), R=(-.120, -.079, -.134))
sigs.GG = lambda f: sm((f - 1) / 3) * (1 - sm((f - 9) / 3))
sigs.WIDE = [-.043]
THROW = [-.017, -.116, -.091]
sigs.HH = lambda f: sm((f - 8) / 4) * (1 - sm((f - 17) / 3))
patch(sigs, 'throw_lift_shoulder', ("Y - .03 * o, Z)", "Y - .03 * o - WIDE[0] * o * HH(f), Z)"), (" - .15 * far(f)", " - .15 * far(f) + PP[s][0] * GG(f)"), ("+ .10 * far(f), Z)", "+ .10 * far(f) + PP[s][1] * GG(f) + WIDE[0] * o * HH(f), Z + PP[s][2] * GG(f))"),
      ("a.fk('L', 4, .30, -.08, .10, -120, 26)", "a.fk('L', 4, .38, -.095, .331, -120, 26)"), ("a.fk('R', 2, .10, -.06, .10, -84, 40)", "a.fk('R', 2, .088, -.086, .10, -84, 40)"))
_arm, _throw = list(sigs.ARM), sigs.throw_lift_shoulder


def throw_lift_shoulder():
    """The shared shoulder throw, with the grip pulled aside and down to where its head is not in the way."""
    w = lambda f: sm((f - 1) / 4) * (1 - sm((f - 17) / 3))
    sigs.ARM[:] = [(f, x + THROW[0] * w(f), y + THROW[1] * w(f), z + THROW[2] * w(f)) for f, x, y, z in _arm]
    try:
        return _throw()
    finally:
        sigs.ARM[:] = _arm


K.CLIPS['throw_lift_shoulder'] = throw_lift_shoulder


def tread(fn, back):
    """Its walk: the claws hang and swing late, the hump rolls over the foot that carries, the head stays on the target. The right side goes first."""
    def make():
        c = fn(); n = c.n; d = -1 if back else 1
        for ch in ('hL', 'hR', 'head'):
            c.ch[ch] = []
        for f in range(0, n, 2):
            p = TAU * f / n; q = 2 * p
            c.k(f, hL=cs(.52 + .11 * d * math.cos(p - .9), .395, -.200 + .020 * math.cos(q - 1.8)), hR=cs(.48 - .11 * d * math.cos(p - 1.0), .420, -.290 + .020 * math.cos(q - 2.0)),
                head=(-7 + 2 * math.cos(p - .6), 5 + 2.6 * math.cos(q - 1.7), -2 + 3.5 * math.sin(p - .2)))
        low = lambda f: .066 + .016 * math.cos(2 * TAU * (f / n) - 1.1)
        c.ch['hip'] = [(f, (v[0] - .010 * d, v[1] * 1.35, v[2] - low(f)), m) for f, v, m in c.ch['hip']]
        c.ch['chest'] = [(f, (v[0] * 1.0 + 7 * d * math.sin(TAU * f / n - .5), v[1] + 11 + 4.0 * math.cos(2 * TAU * f / n - 1.9), v[2] + 6.5 * math.sin(TAU * f / n - .35)), m) for f, v, m in c.ch['chest']]
        for f, e, v in list(c.events):
            if e.startswith('step'):
                c.ring(f, 'hip', (0, 0, -.007), 7, .30).ring(f + 1, 'chest', (0, 1.6, .6), 8, .22)
        for s, k in (('L', .055), ('R', -.075)):
            c.foot[s] = [(f, (v[0], v[1] + k, *v[2:]), m) for f, v, m in c.foot[s]]
        return c
    return make


K.CLIPS['walk_f'], K.CLIPS['walk_b'] = tread(K.CLIPS['walk_f'], False), tread(K.CLIPS['walk_b'], True)


def claw(fn):
    """It does not punch. The claws open on the way, hook shut on the plate they meet and tear out half closed."""
    def make():
        c = fn()
        for a in getattr(c, 'contacts', []):
            if a['effector'].startswith('fist'):
                g = 'g' + a['effector'][-1]; f = a['frame']; c.ch[g] = [q for q in c.ch[g] if not 0 < q[0] < min(f + 14, c.n)]
                c.k(max(1.5, f * .55), **{g: .10}); c.k(f, **{g: .80}); c.k(f + 5, **{g: .88}); c.k(min(f + 13, c.n - 1), **{g: .30}); c.k(c.n, **{g: STANCE[g][0]})
        return c
    return make


def hunch(fn, lean):
    """The shared blows are a boxer's: upright, both fists shut. Away from the moment of contact it falls back into its own bend, and the idle hand stays a claw."""
    def make():
        c = fn(); own_ = isinstance(c, tuple); q = c[0] if own_ else c
        hit = [a for a in getattr(q, 'contacts', [])]; f0 = hit[0]['frame'] if hit else -99
        arm = {a['effector'][-1] for a in hit if a['effector'].startswith('fist')}
        for s in 'LR':
            if s not in arm:
                q.ch['g' + s] = [(f, (min(v[0], .36),), m) for f, v, m in q.ch['g' + s]]
        w = lambda f: (1 - math.exp(-((f - f0) / 5.5) ** 2)) * sm(f / 5) * sm((q.n - f) / 5)
        q.ch['chest'] = [(f, (v[0], v[1] + lean * w(f), *v[2:]), m) for f, v, m in q.ch['chest']]
        return c
    return make


K.PATCH = patch
K.UNLIKE = hunch, claw
import strikes                                                                    # noqa: E402  its own blows, signature and one-leg hops

for n_ in list(K.CLIPS):
    if n_ in strikes.OWN:
        continue
    if n_.startswith(('jab_', 'low_', 'airjab', 'upper')):
        K.CLIPS[n_] = claw(K.CLIPS[n_])
    if n_.startswith(('jab_', 'low_', 'upper', 'backfist', 'boot', 'headbutt')):
        K.CLIPS[n_] = hunch(K.CLIPS[n_], 13)
    elif n_.startswith(('roundhouse', 'sweep', 'dive', 'airjab', 'jump', 'land', 'one_leg', 'hit_', 'guard_break')) and not n_.endswith('_add') and n_ != 'hit_launch':
        K.CLIPS[n_] = hunch(K.CLIPS[n_], 0)

import manner                                                                     # noqa: E402,F401  how it takes a blow, falls and gets up

if __name__ == '__main__':
    import export_clips as X
    if len(sys.argv) > 3:
        X.names = lambda body, want=tuple(sys.argv[3:]): list(want)
    X.main(sys.argv[2])
    if len(sys.argv) == 3:
        import report
        report.main(sys.argv[2], os.path.dirname(os.path.abspath(sys.argv[2])))
