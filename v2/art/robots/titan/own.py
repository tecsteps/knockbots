"""TITAN's own clips on top of the shared set, then the shared exporter. Nothing in art/anim is changed; his
stance, his trunk and his versions of single clips are patched in memory.

    KB_BODY=titan KB_ANIM_WORK=WORK python3 own.py ANIM_COPY OUT.glb [clip ...]

ANIM_COPY is a copy of v2/art/anim with rigs/titan.json dumped from titan.glb (README). One idea runs through all
of them: 900 kg of recovery vehicle that is afraid of breaking something. The engine shakes him, joints stick
before they move, the hands are open unless they hit, and every big gesture is taken back halfway."""
import inspect
import math
import os
import sys
import numpy as np

anim = os.path.abspath(os.environ.get('KB_ANIM_DIR') or sys.argv[1])
sys.path[:0] = [anim, anim + '/../kit', anim + '/tools']
import styles                                                                     # noqa: E402
styles.STYLES['titan'].update(hip=(-.035, -.01, -.105), pel=(-22, 9, 0), chest=(-17, 22, 0), head=(-5, 3, 0),
                              hL=(.34, .43, -.455), hR=(.22, .49, -.505), eL=(-.35, 1, -.45), eR=(-.5, 1, -.4), tL=-14., tR=-8., bL=(-6, 0), bR=(-4, 0), gL=.34, gR=.40, uL=(4, -2), uR=(4, -3),
                              feet=dict(L=(.270, .262, -2), R=(-.250, -.285, -32)), heel=dict(L=0, R=4), beat=72, sway=.8, walk=(9, 25), tread=1.35, bow=.30, lunge=.05,
                              boot_z=1.18, round_z=1.30, guard=dict(hip=(-.075, -.012, -.190), pel=(-24, 10, 0), chest=(-18, 22, 0), head=(-6, 14, 0), hL=(.500, .125, .270, 1), hR=(.520, .110, .225, 1), eL=(.4, .35, -1), eR=(.4, .35, -1),
                                         tL=(24,), tR=(24,), gL=(.95,), gR=(.95,), uL=(12, 12), uR=(12, 12)))
import solver as S                                                                # noqa: E402

# the hull is a box with a winch under it: gloves and forearms go around it (half depth and half width by height above spine_03)
S.BELLY['titan'] = dict(z=(-.20, -.17, -.12, -.05, .03, .10, .16, .24, .30, .36, .44, .52, .56), rx=(.16, .24, .270, .300, .285, .325, .368, .374, .335, .300, .235, .200, .12), ry=(.10, .17, .200, .212, .225, .262, .285, .280, .275, .250, .225, .200, .12),
                        x=(0,) * 13, wrist=dict(L=.118, R=.118), fore=dict(L=(.100, .128, .118), R=(.100, .128, .118)), upper=.085, step=.170)
_t = inspect.getsource(S.around)
_a = "for t in ((.10, .28, .46, .64) if q == 'R' else ())"                        # that cylinder belongs to Brass
assert _a in _t
exec(compile(_t.replace(_a, 'for t in ()'), S.__file__, 'exec'), S.__dict__)
S.FOLLOW = .36                                                                    # the shoulder blocks rock with the arm, they do not dance ...
_t = inspect.getsource(S.swing)
_a = "a * w)"                                  # ... but they get out of the way of a raised arm
assert _a in _t
exec(compile(_t.replace(_a, "a * (w + .34 * smooth((a - 40) / 60)))"), S.__file__, 'exec'), S.__dict__)
_t = inspect.getsource(S._solve)
_a = "(.35 if c.name.startswith('throw_lift') else 1)"                            # his hands reach across his flat front, a boiler's do not
assert _a in _t
_b = ".15 + .17 * smooth((.20 - q_[:, 2]) / .22) + (.09 if s == 'R' else .03) * smooth((.02 - q_[:, 2]) / .12)"
assert _b in _t
_c = "gap = .255 if s == 'L' else .275"                                          # his fists are narrower than Brass's buckets: they close in front of the face
assert _c in _t
exec(compile(_t.replace(_a, '1').replace(_b, '-.02').replace(_c, 'gap = GAP'), S.__file__, 'exec'), S.__dict__)
S.GAP = .150
import clips as K                                                                 # noqa: E402
import sigs                                                                       # noqa: E402
import falls                                                                      # noqa: E402
from solver import STANCE, FEET, HEELUP, SOLE                                     # noqa: E402

S._STAMP['x'] = [*S._stamp(None), repr(styles.STYLES['titan']), repr(S.BELLY['titan']), S.FOLLOW, S.GAP]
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


# he falls as a wide body: thighs, boots and arms keep the distance his plates need
patch(falls, 'fall', *[(f"'{a}', .{b})", f"'{a}', .{c})") for a, b, c in (('shin_R', '20', '26'), ('thigh_R', '19', '25'), ('foot_R', '20', '25'), ('head', '26', '30'))]) if 'fall' in dir(falls) and "'shin_R', .20)" in inspect.getsource(falls.fall) else None

K.DUCK.update(hip=(-.045, -.015, -.345), pel=(-28, 24, 0), chest=(-22, 50, 0), head=(-5, 6, 0), hL=(.36, .36, -.45), hR=(.24, -.42, -.46))           # short thick legs: he folds in the waist, not in the knee
K.GUARD_LOW.update(hip=(-.065, -.015, -.340), pel=(-26, 22, 0), chest=(-18, 42, 0), hL=(.44, .16, -.02, 1), hR=(.38, .16, -.04, 1))
OPEN = dict(gL=.18, gR=.18)
HOLD = dict(hL=cs(.405, .010, -.385), eL=(-.05, 1, -.25), tL=(45,), bL=(0, 0), gL=(.60,),                     # the left fist in front of the winch ...
            hR=cs(.455, .165, -.275), eR=(-.05, 1, .05), tR=(80,), bR=(14, 0), gR=(.60,))                      # ... and the right palm over its wrist



def shake(f, a=1.0):
    """The diesel at idle: two cylinders fire, one is late."""
    return a * (math.sin(TAU * f / 9) + .45 * math.sin(TAU * f / 4.5 + 1.1))


COUGH = 214                                                                      # the frame of the long idle on which the old engine misses two beats


def idle():
    """Two rolls of the weight in 288 frames and two habits. First the engine shakes the loose left arm until the right
    hand comes over, takes it by the wrist and keeps it still. Then the engine coughs: it misses two beats, 900 kg sag
    into the knees, it catches again with a jolt that runs through crates and skull, and he listens to it for a moment."""
    n = 288; b = STANCE; C = COUGH
    c = S.Clip('idle', n, loop=True, cells=12, note='loop: the right hand holds the rattling left wrist from 52 to 104; the engine misses at %d and catches at %d' % (C, C + 14))
    for ch in c.ch:
        c.ch[ch] = []
    c.k(0, **b)
    env = lambda f: sm((f - 26) / 22) * sm((124 - f) / 18)                     # hands together
    lead = lambda f: sm((f - 20) / 20) * sm((128 - f) / 18)
    dead = lambda f: sm((f - C) / 5) * sm((C + 16 - f) / 3)                    # no engine
    back = lambda f: max(0., 1 - (f - C - 14) / 40.) ** 2 if f >= C + 14 else 0.   # it runs again, too fast at first
    HL, HR = c0(HOLD['hL'], 1), c0(HOLD['hR'], -1)
    for f in sorted({*range(0, n, 3), *range(C - 2, C + 40, 2)}):
        p = TAU * f / 144; w = lambda ph, m=1: math.sin(m * p - ph) + math.sin(ph); u = dead(f); v = back(f); q = shake(f) * (1 - u) * (1 + 2.2 * v); h = env(f); g = lead(f); j = shake(f + 2) * (1 - h) * (1 - u) * (1 + 1.6 * v)
        t = f - C - 14; jolt = math.exp(-t / 7.) * math.cos(TAU * t / 11.) if t >= 0 else 0.
        c.k(f, hip=add(b['hip'], (.014 * w(.2) - .012 * u, .050 * w(.0), -.013 * w(.4, 2) - .012 * h + .0012 * q - .046 * u + .030 * jolt)),
            pel=add(b['pel'], (2.4 * w(.3), .8 * w(.2, 2) + 4 * u - 3 * jolt, 3.0 * w(.0))), chest=add(b['chest'], (-3.0 * w(.7) + 3 * h, 1.8 * w(.5, 2) + 2.5 * h + .28 * q + 11 * u - 7 * jolt, -2.6 * w(.5) + 1.5 * u + 2.5 * jolt)),
            hL=mix3(add(b['hL'], (.012 * w(.9) + .006 * j, .010 * w(.4) + .03 * max(0, jolt), .010 * w(1.1, 2) + .005 * j - .03 * u + .05 * jolt)), HL, g), hR=mix3(add(b['hR'], (.012 * w(1.3), .010 * w(.7) + .03 * max(0, jolt), .010 * w(1.4, 2) + .002 * j - .03 * u + .04 * jolt)), HR, h),
            eL=mix3(b['eL'], HOLD['eL'], g), eR=mix3(b['eR'], HOLD['eR'], h), tL=b['tL'][0] + (35 - b['tL'][0]) * g, tR=b['tR'][0] + (75 - b['tR'][0]) * h, bL=(b['bL'][0] * (1 - g) + 2.2 * j, 1.2 * j), bR=(b['bR'][0] * (1 - h) + 8 * h, 0),
            gL=b['gL'][0] + .21 * g - .14 * u, uL=add(b['uL'], (6 * g, 2 * w(.5) - 4 * u + 5 * jolt)), uR=add(b['uR'], (8 * h, 2 * w(.9) - 4 * u + 5 * jolt)))
    for f, g in ((0, .40), (30, .30), (44, .16), (53, .62), (104, .62), (110, .14), (128, .40), (C, .40), (C + 10, .24), (C + 15, .70), (C + 30, .40)):
        c.k(f, gR=g)
    a, p, r = b['head']                                                           # looks at the rattling hand, then back at you, chin first; later he listens to his own chest
    for f, *v in ((0, 0, 0, 0), (18, 0, 0, 0), (27, 4, 15, 3), (50, 4, 16, 3), (62, 0, 1, 0), (110, 0, 1, 0), (124, -2, 5, -2), (138, 0, 0, 0), (166, 0, 0, 0), (176, 3, 2, 5), (196, 3, 2, 5), (206, 0, 0, 0),
                  (C, 0, 0, 0), (C + 8, 1, 17, 2), (C + 13, 1, 20, 2), (C + 16, -1, -9, -4), (C + 21, 0, 4, 0), (C + 26, 5, 11, 7), (C + 46, 5, 11, 7), (C + 58, 0, 0, 0)):
        c.k(f, head=(a + v[0], p + v[1], r + v[2]))
    for s in 'LR':
        c.foot[s] = []
    for f in range(0, n, 6):
        w = math.sin(TAU * f / 144)
        c.place('L', f, heel=0); c.place('R', f, heel=HEELUP['R'] + 4 * max(0, w))
    c.events += [(53, 'hand', .4)]
    return c


def c0(v, sg):
    """A chest-space key in the axes of the stance, for mixing with stance keys."""
    return tuple(S.ypr(np.array(STANCE['chest'], float)) @ np.array([v[0], v[1] * sg, v[2]]))


def mix3(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(a, b))


def intro():
    """Comes in under a door that is not there: hands up to feel for the frame, bent double, one careful boot and
    then the other. Stands up too early, stops, looks up at it, and only then lets himself down into the stance."""
    c = S.Clip('intro', 70, start=False, cells=12, note='ends in idle frame 0', cz=1.0)
    c.k(0, **{**STANCE, **OPEN})
    c.k(0, hip=(-.17, -.03, -.235), pel=(-14, 26, 0), chest=(-14, 56, 0), head=(-4, 34, 0), hL=cs(.40, .42, .30), hR=cs(.10, .50, -.42), eL=(-.1, 1, -.6), eR=(-.5, 1, -.3), tL=60, bL=(-30, 0), gL=.05, gR=.3, uL=(4, 12))
    c.k(9, hip=(-.13, .03, -.255), pel=(-24, 28, 3), chest=(-22, 58, -2), head=(0, 30, 3), hL=cs(.36, .42, .34))
    c.k(20, hip=(-.04, .02, -.265), pel=(-14, 28, -3), chest=(-6, 60, 3), head=(-6, 32, -3), hL=cs(.18, .46, .36))
    c.k(28, hip=(-.01, -.01, -.215), pel=(-20, 20, 0), chest=(-18, 44, 0), head=(-6, 20, 0), hL=cs(.10, .48, .28), hR=cs(.16, .50, -.44), bL=(-20, 0), uL=(0, 12))
    c.k(35, hip=(-.02, -.02, -.050), pel=(-24, 0, 0), chest=(-20, 2, 2), head=(-10, -4, 0), hL=cs(.14, .50, -.10), eL=(-.4, 1, -.4), tL=10, bL=(0, 0), gL=.25, uL=(0, 4))
    c.k(39, head=(-14, -28, 6), chest=(-21, -2, 3)); c.k(49, head=(-14, -29, 7), chest=(-21, -2, 3), hip=(-.025, -.02, -.046))
    c.k(47, hL=cs(.22, .47, -.45), hR=cs(.16, .50, -.46))
    c.k(55, head=(-8, 6, 0), chest=(-18, 12, 0)); c.k(60, hip=(-.035, -.01, -.135), pel=(-22, 12, 0), chest=(-17, 27, 0), head=(-5, 7, 0))
    for s in 'LR':
        c.foot[s] = []
    c.fk('R', 0, -.42, -.27, SOLE, -26, 0); c.fk('L', 0, -.12, .26, SOLE, -4, 0); c.hold('L', 3)
    c.step('L', 3, 13, lift=.13, land='flat', peel=10, heel=0); c.hold('R', 17, heel=16); c.step('R', 17, 27, lift=.11, land='flat', peel=20, heel=HEELUP['R'])
    c.hold('L', 70); c.hold('R', 70)
    c.ring(13, 'chest', (0, 1.8, .8), 6, .20).ring(27, 'chest', (0, 1.8, -.8), 6, .20)
    c.events += [(13, 'stamp', .7), (27, 'stamp', .7), (39, 'servo', .5)]
    return c


def select():
    """On the turntable he does not pose. He holds his wrist, notices you, bends down to see you better, and
    lifts one huge hand: hello."""
    n = 180
    c = S.Clip('select', n, loop=True, start=False, end=False, cells=12, note='loop')
    b = {**STANCE, **HOLD, 'hip': (-.03, -.01, -.060), 'pel': (-20, 6, 0), 'chest': (-16, 16, 0), 'head': (-6, 4, 0), 'uL': (8, 0), 'uR': (10, 0)}
    c.k(0, **b)
    dn = lambda f: sm((f - 40) / 26) * sm((150 - f) / 26); wv = lambda f: sm((f - 74) / 14) * sm((134 - f) / 18)
    for f in range(0, n, 3):
        p = TAU * f / n; w = lambda ph, m=1: math.sin(m * p - ph) + math.sin(ph); d = dn(f); v = wv(f); q = shake(f)
        c.k(f, hip=add(b['hip'], (.010 * w(.2) - .045 * d, .026 * w(0), -.006 * w(.4, 2) - .075 * d + .001 * q)), pel=add(b['pel'], (2 * w(.3) - 18 * d, 8 * d, 1.4 * w(0))),
            chest=add(b['chest'], (-2.4 * w(.6) - 32 * d, 1.4 * w(.4, 2) + 25 * d + .25 * q, -1.6 * w(.5) + 4 * d)), head=add(b['head'], (-26 * d, -20 * d, 13 * d)),
            hR=(*mix3(b['hR'], (.33, .46, .16), v)[:3], 1), eR=mix3(b['eR'], (-.1, .55, -1), v), tR=75 + (15 - 75) * v, bR=(8 - 10 * v, 24 * v * math.sin(TAU * f / 20)),
            gR=(.62 * (1 - v) + .04 * v,), hL=add(b['hL'], (.0, .02 * v, .008 * w(.8))), uR=(10 - 12 * v, 10 * v))
    c.fk('L', 0, .17, .27, SOLE, 6, 0); c.fk('R', 0, -.15, -.285, SOLE, -30, 0)
    return c


WIN_A = {**STANCE, **dict(hip=(-.02, -.01, -.085), pel=(-46, 7, 0), chest=(-44, 21, 0), head=(8, 20, 4), hL=cs(.44, .33, -.34), hR=cs(.37, .40, -.40), eL=(-.3, 1, -.45), eR=(-.4, 1, -.4), tL=(68,), tR=(62,), bL=(-22, 0), bR=(-20, 0),
                          gL=(.06,), gR=(.08,), uL=(4, 0), uR=(3, 0))}                                       # both palms pat the air: sorry
WIN_B = {**STANCE, **dict(hip=(.055, .0, -.180), pel=(-10, 16, 0), chest=(6, 36, 0), head=(-6, 6, 0), hR=cs(.60, .16, -.10), hL=cs(.14, .47, -.47), eR=(-.2, 1, -.6), eL=(-.6, 1, -.3), tR=(-70,), tL=(0,), bR=(-12, 0),
                          gR=(.10,), gL=(.40,), uR=(14, 0), uL=(-4, -2))}                                   # one hand reached out to the loser


def win_a():
    """The half cheer: both arms start up, he sees who is lying there, the arms stop, sink, and pat the air."""
    c = S.Clip('win_a', 150, end=False, cells=12, note='holds the last frame', cz=1.12)
    c.k(12, hip=(-.05, -.01, -.215), pel=(-30, 16, 0), chest=(-30, 36, 0), head=(-8, 10, 0), hL=cs(.30, .42, -.44), hR=cs(.26, .44, -.46))
    c.step('R', 6, 16, x=-.20, y=-.285, yaw=-58, ref=0, lift=.05, heel=0, land='flat', peel=10)
    c.k(31, hip=(-.02, -.01, -.035), pel=(-48, -3, 0), chest=(-48, -9, 0), head=(-34, -10, 0), hL=cs(.18, .60, .18), hR=cs(.18, .60, .20), eL=(-.2, 1, -.5), eR=(-.2, 1, -.5), tL=-10, tR=-10, gL=.55, gR=.55, uL=(-2, 16), uR=(-2, 16))
    c.k(35, hL=cs(.18, .60, .205), hR=cs(.18, .60, .225)); c.k(37, head=(-34, -10, 0)); c.k(45, head=(8, 14, 0))
    c.k(54, hL=cs(.20, .60, .17), hR=cs(.20, .60, .19), chest=(-47, -5, 0), hip=(-.02, -.01, -.040), uL=(-2, 14), uR=(-2, 14))
    c.k(80, **{**WIN_A, 'hL': cs(.42, .36, -.30), 'hR': cs(.35, .43, -.36)}); c.k(80, gL=.06, gR=.08)
    for f, d in ((86, -.06), (94, .02), (102, -.055), (110, .015), (118, -.035)):
        c.k(f, hL=cs(.44, .34, -.32 + d), hR=cs(.37, .41, -.38 + d), chest=add(WIN_A['chest'], (0, -14 * d, 0)))
    c.k(96, head=WIN_A['head']); c.k(120, head=(4, 26, 5)); c.k(150, **WIN_A)
    c.hold('L', 150, yaw=-6); c.hold('R', 150)
    c.ring(35, 'chest', (0, 1.2, 0), 6, .18)
    c.events += [(16, 'step_R', .5), (31, 'servo', .8), (80, 'vent', .8)]
    return c


def win_b():
    """Reaches a hand out to the loser and waits. Nobody takes it. He closes it, carefully, round nothing, and opens it again."""
    c = S.Clip('win_b', 150, end=False, cells=12, note='holds the last frame', cz=1.0)
    c.k(14, hip=(-.05, -.01, -.075), pel=(-20, 4, 0), chest=(-18, 10, 0), head=(-6, 12, 0))
    c.step('R', 12, 26, x=-.13, y=-.29, yaw=-24, ref=0, lift=.06, heel=6, land='flat', peel=16)
    c.k(40, **{k: v for k, v in WIN_B.items() if k in ('hip', 'pel', 'chest', 'hL', 'eL', 'uL', 'tL', 'gL')}); c.k(34, hR=cs(.42, .34, -.34), tR=-30, gR=.3, eR=(-.3, 1, -.4)); c.k(50, **{k: WIN_B[k] for k in ('hR', 'eR', 'tR', 'bR', 'gR', 'uR')}); c.k(44, head=(-6, 12, 0))
    c.k(60, head=WIN_B['head']); c.k(74, head=(-4, 2, 9)); c.k(92, head=(-4, 2, 9))
    c.k(88, gR=.10); c.k(108, gR=.80, hR=cs(.55, .18, -.13)); c.k(104, head=(-6, 16, 0)); c.k(124, gR=.80, hR=cs(.55, .18, -.13), head=(-6, 17, 0)); c.k(138, gR=.10, hR=WIN_B['hR'])
    c.k(74, hip=add(WIN_B['hip'], (.008, 0, -.010)), chest=add(WIN_B['chest'], (1, 2, 0))); c.k(120, hip=WIN_B['hip'], chest=WIN_B['chest'])
    c.k(150, **WIN_B)
    c.hold('L', 150); c.hold('R', 150, heel=6)
    c.events += [(50, 'hand', .7), (108, 'servo', .4)]
    return c


def hold(name, b):
    """Loop behind a win clip. The engine shakes him, he breathes, looks from the loser to you and back."""
    n = 120; c = S.Clip(name, n, loop=True, start=False, end=False, cells=12, note='loop after ' + name[:5], cz=1.05)
    c.k(0, **b); A = name[4] == 'a'; src = K.solved(name[:5])[0]; y, p, r = b['head']
    for f in range(0, n, 3):
        q = TAU * f / n; w = lambda ph, m=1: math.sin(m * q - ph) + math.sin(ph); k = shake(f) if f else 0; t = .02 * (1 - math.cos(TAU * f / 30)) * (f < 60) if A else 0
        c.k(f, hip=add(b['hip'], (.008 * w(.3), .014 * w(0), -.006 * w(.2, 2) + .001 * k)), pel=add(b['pel'], (1.0 * w(.2), .5 * w(.1, 2), .8 * w(0))), chest=add(b['chest'], (-1.6 * w(.5), 1.5 * w(.4, 2) + .22 * k, -.8 * w(.4))),
            hL=add(b['hL'], (.004 * w(.9), .004 * w(.4), .008 * w(.8, 2) - t)), hR=add(b['hR'], (.004 * w(.9), .004 * w(.7), .008 * w(1, 2) - t)))
    for f, *v in ((0, y, p, r), (56, y, p, r), (68, y - 44, p - 10, -r), (96, y - 44, p - 10, -r), (110, y, p, r)):
        c.k(f, head=tuple(v))
    for s in 'LR':
        c.foot[s] = [(0, max(src.foot[s], key=lambda q: q[0])[1], '')]
    return c


def taunt():
    """Waves you back out of the danger area, like a man behind a lorry: both palms up, push, push, and stop."""
    c = S.Clip('taunt', 72, cells=12, note='own clip, not in the shared list; starts and ends in idle', cz=.95)
    P = dict(eL=(-.1, 1, -.7), eR=(-.1, 1, -.7), tL=(80,), tR=(80,), bL=(-56, 0), bR=(-56, 0), gL=(.03,), gR=(.03,))
    c.k(9, hip=(-.07, -.01, -.150), chest=(-18, 12, 0), head=(-5, 4, 0)); c.k(13, **P, hL=cs(.34, .38, .02), hR=cs(.30, .40, .0), uL=(4, 6), uR=(4, 6))
    for f in (20, 34):
        c.k(f, hL=cs(.60, .26, .06), hR=cs(.56, .28, .04), chest=(-16, 23, 0), hip=(.0, -.01, -.125), uL=(14, 4), uR=(14, 4)); c.k(f + 7, hL=cs(.40, .36, .06), hR=cs(.36, .38, .04), chest=(-18, 12, 0), hip=(-.05, -.01, -.130), uL=(4, 6), uR=(4, 6))
    c.k(48, hL=cs(.60, .26, .08), hR=cs(.56, .28, .06), chest=(-15, 22, 0), hip=(.0, -.01, -.130)); c.k(56, **P, hL=cs(.60, .26, .08), hR=cs(.56, .28, .06), chest=(-15, 23, 0), hip=(.0, -.01, -.130))
    c.k(18, head=(-12, 0, -4)); c.k(28, head=(6, 0, 4)); c.k(38, head=(-12, 0, -4)); c.k(48, head=(-4, 4, 0)); c.k(56, head=(-4, 9, 0))
    c.hold('L', 72); c.hold('R', 72)
    c.events += [(48, 'servo', .8)]
    return c


# --- 900 kg on one leg: he sinks before he lifts, the standing knee stays bent, the boot goes to the belly and not to the head, and the floor gets it all back
patch(K, 'boot_R', ("hip=(-.02, -.02, -.300)", "hip=(-.045, -.02, -.345)"), ("hip=(hx * .42, .03, -.235)", "hip=(hx * .42, .03, -.300)"), ("hip=(hx * .74, .06, -.090)", "hip=(hx * .74, .06, -.145)"), ("hip=(hx, .07, -.040)", "hip=(hx, .07, -.088)"),
      ("hip=(hx + .035, .07, -.030)", "hip=(hx + .030, .07, -.080)"), ("hip=(hx - .02, .06, -.055)", "hip=(hx - .02, .06, -.115)"), ("hip=(hx * .84, .045, -.085)", "hip=(hx * .84, .045, -.165)"), ("hip=(hx * .43, .01, -.235)", "hip=(hx * .33, .01, -.320)"), ("hip=(hx * .18, -.01, -.205)", "hip=(hx * .18, -.01, -.280)"),
      ("c.settle(31, .9, 5)", "c.settle(31, 1.3, 7)"), ("ring(24, 'chest', (0, 2.2, 0), 8, .24)", "ring(24, 'chest', (0, 3.6, 1.0), 8, .17)"), ("chest=(14, -22, -8)", "chest=(12, -15, -7)"), ("chest=(22, -31, -10)", "chest=(20, -21, -9)"),
      ("c.fk('R', 22, hx * .55 + .0, -.19, .40", "c.fk('R', 22, hx * .55 - .16, -.25, .42"), ("FEET['R'][0] + .07, -.205, SOLE", "FEET['R'][0] - .01, -.31, SOLE"), ("c.fk('R', 25.2,", "c.fk('R', 23.9, FEET['R'][0] + .02, -.30, SOLE + .10, -34, 20, ref=36); c.fk('R', 25.2,"))      # wide plates want a wide stand: he puts it down further back and out
patch(K, 'boot_L', ("c.settle(", "c.ring(24.5, 'chest', (0, 3.0, -.8), 8, .18); c.settle("))
patch(K, 'roundhouse', ("hip=(-.10, -.03, -.230)", "hip=(-.10, -.03, -.290)"), ("hip=(.0, .0, -.300)", "hip=(.0, .0, -.350)"), ("hip=(hx * .42, .05, -.200)", "hip=(hx * .42, .05, -.265)"), ("hip=(hx * .72, .09, -.075)", "hip=(hx * .72, .09, -.135)"),
      ("hip=(hx * .90, .10, -.015), pel=(38, 2, -46), chest=(-8, 0, -34)", "hip=(hx * .90, .10, -.085), pel=(38, 2, -38), chest=(-8, 6, -24)"), ("hip=(hx, .095, .005), pel=(80, 5, -52), chest=(48, 2, -46)", "hip=(hx, .095, -.065), pel=(80, 5, -42), chest=(48, 8, -31)"),
      ("hip=(hx + .01, .09, -.005), pel=(112, 7, -50), chest=(96, 4, -44)", "hip=(hx + .01, .09, -.075), pel=(112, 7, -40), chest=(96, 10, -29)"), ("hip=(hx - .02, .08, -.040), pel=(144, 9, -38), chest=(136, 9, -32)", "hip=(hx - .02, .08, -.115), pel=(144, 9, -30), chest=(136, 14, -22)"),
      ("hip=(hx * .62, .045, -.190)", "hip=(hx * .62, .045, -.260)"), ("hip=(hx * .28, .0, -.270)", "hip=(hx * .28, .0, -.340)"), ("c.settle(35, 1.25, 10, yaw=T0)", "c.settle(35.5, 1.8, 11, yaw=T0)"), ("ring(30.4, 'chest', (0, 2.4, 0), 8, .22)", "ring(30.4, 'chest', (0, 3.8, 1.2), 8, .16)"))
# the rescue lift: he turns away with the load only when it is up; the right hand then never has to reach round his own hull
patch(K, 'throw_lift', ("hip=(.34, .0, -.400), pel=(-36, 20, 0), chest=(-34, 34, 0)", "hip=(.22, .0, -.355), pel=(-18, 16, 0), chest=(-10, 24, 0)"), ("pel=(-66, 4, 0), chest=(-68, -4, 0)", "pel=(-42, 6, 0), chest=(-34, 0, 0)"), ("pel=(-82, 2, 0), chest=(-84, -6, 0)", "pel=(-72, 3, 0), chest=(-68, -4, 0)"))
_FLANK = (-.02, -.28, .12)                                                         # while the two hulls are breast to breast the right glove lifts at the flank; under the breastplate it goes when there is room for it
patch(K, '_grip', ("b = _on('thrown', f, 'spine_03', (.135, -.03, z + .06)); w = float(S.smooth(f / 5.5))\n        return a * (1 - w) + b * w",
                   "b = _on('thrown', f, 'spine_03', (.135, -.03, z + .06)); m_ = _on('thrown', f, 'spine_03', (%g, %g, z + %g)); w = float(S.smooth(f / 3.2)); v = float(S.smooth((f - 6.5) / 4))\n        return (a * (1 - w) + m_ * w) * (1 - v) + b * v" % _FLANK))
patch(K, 'sweep', ("hip=(.625 + lg * 1.4, .02, -.505)", "hip=(.735 + lg * 1.4, .02, -.485)"), ("hip=(.575 + lg * 1.4, .01, -.490)", "hip=(.665 + lg * 1.4, .01, -.475)"), ("x=.38 + lg, y=.19", "x=.46 + lg, y=.17"),
      ("instep_at((x, 0, z), 4, -14, -88); c.fk('R', 13, *P, 4, -14, -88", "instep_at((x, 0, z), 4, -4, -62); c.fk('R', 13, *P, 4, -4, -62"), ("instep_at((x - .050, .22, z), 20, -14, -88); c.fk('R', 15, *P, 20, -14, -88)", "instep_at((x - .050, .22, z), 20, -4, -62); c.fk('R', 15, *P, 20, -4, -62)"))   # a boot this wide lies flatter to get down to the ankle
patch(K, '_guard_hit', ("-.045 if low else -.075", "-.006 if low else -.075"))                           # short legs: a low guard has no more way down
patch(K, '_turned', ("c.step('L', 3, 10, x=.26, y=.30, yaw=-74", "c.step('L', 3, 10, x=.12, y=.27, yaw=-66"))
patch(K, '_land', ("hip=(.02, -.012, -.480)", "hip=(.02, -.012, -.430)"), ("hip=(.02, -.012, -.470)", "hip=(.02, -.012, -.425)"))
# Aftershock: both shoulders square over the fists, the arms are posts, the knuckles go into the floor
patch(sigs, 'sig_aftershock', ("c.k(22, hip=(.16, .0, -.420), pel=(-22, 40, 0), chest=(-14, 78, 0), head=(-6, 44, 0), m='hit')", "c.k(22, hip=(.13, .0, -.375), pel=(-10, 36, 0), chest=(-3, 63, 0), head=(-3, 36, 0), m='hit')"),
      ("c.k(24.5, hip=(.17, .0, -.405), pel=(-22, 38, 0), chest=(-14, 74, 0), head=(-6, 34, 0)); c.k(33, hip=(.165, .0, -.425), pel=(-22, 40, 0), chest=(-14, 79, 0), head=(-5, 26, 0))",
       "c.k(24.5, hip=(.14, .0, -.350), pel=(-10, 34, 0), chest=(-3, 59, 0), head=(-3, 26, 0)); c.k(28, hip=(.135, .0, -.380), pel=(-10, 37, 0), chest=(-3, 65, 0), head=(-3, 22, 0)); c.k(33, hip=(.13, .0, -.370), pel=(-10, 35, 0), chest=(-3, 61, 0), head=(-3, 16, 0))"),
      ("(20.8, (.86, .12 * o, 1.05)), (22, (.80, .125 * o, .115), 'lin'), (24, (.80, .13 * o, .16)), (26, (.80, .125 * o, .115)), (36, (.79, .13 * o, .115))", "(20.8, (.92, .16 * o, 1.05)), (22, (.78, .20 * o, .012), 'lin'), (24, (.78, .20 * o, .060)), (26, (.78, .20 * o, .026)), (34, (.77, .20 * o, .026)), (36, (.75, .20 * o, .12))"),
      ("(.80, -.125, .115), 23", "(.78, -.20, .012), 23"),
      ("c.settle(46, 1.3, 5)", "c.k(6, gL=1.0, gR=1.0); c.k(9, gL=1.02, gR=1.02); c.k(35, gL=1.02, gR=1.02); c.k(41, gL=1, gR=1)\n    c.settle(46, 1.3, 5)"))      # fists shut tight on the way down


# --- how 900 kg are hit: the hull hardly moves, everything that hangs on it does. Nothing here throws him back, the engine's path does; both boots plough.
def struck(name, key, stun):
    c = K._react(name, key, stun); c.gain.update(pauldron=1.6)
    return c


def plough(c, a, b, L, R, yl=-2, yr=-32):
    """Both soles stay flat on the floor and are pushed back with the body from frame a to b."""
    for f in np.linspace(a, b, 5):
        w = sm((f - a) / (b - a)); q = lambda g, h: g + (h - g) * w
        c.fk('L', f, q(FEET['L'][0], L), FEET['L'][1], SOLE, yl, 0); c.fk('R', f, q(FEET['R'][0], R), FEET['R'][1], SOLE, yr, 0)
    c.info['skid'] = [('L', a, b), ('R', a, b)]


def hit_high():
    """A fist in the visor: a gong. The skull turns a hand's breadth, the crates jump, and then he lowers his face to
    see who knocked."""
    c = struck('hit_high', 'hit_by_jab', 11)
    c.k(0, hip=(-.040, -.012, -.120), pel=(-21, 7, -1), chest=(-13, 15, 4), head=(9, -7, 12), hL=cs(.36, .40, -.43), hR=cs(.26, .46, -.47), jaw=8, uL=(2, 8), uR=(2, 8))
    c.k(2.4, head=(15, -13, 16), uL=(0, 12), uR=(0, 12)); c.k(3.6, chest=(-9, 9, 6), hip=(-.075, -.018, -.128)); c.k(5, pel=(-20, 7, -2), hL=cs(.42, .38, -.37), hR=cs(.33, .44, -.41), gL=.6, gR=.6)
    c.k(6.5, head=(10, -6, 10), chest=(-12, 14, 4)); c.k(9, hip=(-.070, -.016, -.168), pel=(-23, 12, 0), uL=(4, -6), uR=(4, -6), jaw=0)
    c.k(12, head=(-3, 14, -5), chest=(-17, 27, 0), hL=cs(.36, .42, -.47), hR=cs(.25, .48, -.51)); c.k(17, head=(-4, 15, -6), hip=(-.045, -.012, -.135), chest=(-17, 25, 0))
    c.settle(22, .8, 2)
    plough(c, 0, 9, .285, -.27); c.hold('L', 17); c.hold('R', 14)
    c.step('R', 15, 21, lift=.022, peel=8, land='flat'); c.step('L', 20, 25.5, lift=.02, land='flat', peel=4)
    c.ring(1, 'head', (2.5, -3, 3), 11, .16).ring(1, 'chest', (0, 1.6, .8), 10, .2); c.events += [(21, 'step_R', .5)]
    return c


def hit_mid():
    """A fist in the winch: he folds round it no further than the plate lets him and looks at the place, more puzzled than hurt."""
    c = struck('hit_mid', 'hit_by_low', 11)
    c.k(0, hip=(-.070, -.012, -.135), pel=(-24, 17, 0), chest=(-17, 32, 2), head=(-4, 8, 0), hL=cs(.44, .34, -.42), hR=cs(.36, .38, -.44), jaw=7, uL=(10, -4), uR=(10, -4))
    c.k(3.4, hip=(-.125, -.016, -.160), pel=(-25, 23, 0), chest=(-15, 43, 3)); c.k(5, head=(-3, 24, 3), hL=cs(.47, .27, -.45), hR=cs(.42, .30, -.47), uL=(14, -8), uR=(14, -8), gL=.7, gR=.7)
    c.k(9.5, hip=(-.105, -.016, -.215), pel=(-25, 21, 0), chest=(-17, 44, 0), head=(-4, 25, 4)); c.k(15, head=(-3, 22, 5), chest=(-17, 38, 0), hip=(-.070, -.012, -.190), jaw=0)
    c.k(20, hip=(-.045, -.012, -.140), pel=(-22, 13, 0), chest=(-17, 27, 0), head=(-5, 6, 0))
    c.settle(23, .9, 0)
    plough(c, 0, 9, .285, -.275); c.hold('L', 18); c.hold('R', 15)
    c.step('R', 15.5, 21.5, lift=.022, peel=8, land='flat'); c.step('L', 20.5, 26, lift=.02, land='flat', peel=4)
    c.ring(1, 'chest', (0, 3.0, 0), 9, .18); c.events += [(21.5, 'step_R', .5)]
    return c


def hit_low():
    """The lead leg is struck. It does not fly, it gives: the hull tips over the knee, the left palm lands on the thigh and
    pushes it straight again."""
    c = struck('hit_low', 'hit_by_low', 11)
    c.k(0, hip=(-.025, .020, -.165), pel=(-25, 11, 7), chest=(-17, 26, 4), head=(-5, 12, 0), hL=cs(.40, .32, -.44), hR=cs(.26, .50, -.40), jaw=5)
    c.k(4, hip=(-.040, .045, -.262), pel=(-28, 17, 12), chest=(-22, 40, 10), head=(-8, 24, 6), hL=cs(.42, .24, -.53), hR=cs(.18, .60, -.26), eL=(-.4, 1, -.3), uR=(0, 10), uL=(8, -8), gL=.15)
    c.k(9, hip=(-.050, .040, -.300), pel=(-28, 20, 11), chest=(-21, 45, 9), head=(-8, 27, 5), jaw=0); c.k(12, hL=cs(.41, .24, -.56), hR=cs(.17, .60, -.30))
    c.k(17, hip=(-.045, .012, -.205), pel=(-24, 14, 4), chest=(-18, 32, 3), head=(-5, 12, 0), hL=cs(.39, .32, -.50), hR=cs(.22, .52, -.45), uL=(4, -2), uR=(4, -2))
    c.settle(22.5, 1.0, 3)
    c.fk('L', 0, .245, .285, SOLE + .010, 4, -4, 5); c.fk('L', 4, .200, .300, SOLE + .015, 12, -4, 7); c.fk('L', 7.5, .230, .290, SOLE, 8, 0, 0, ref=9, m='hit'); c.hold('L', 18)
    c.step('L', 18.5, 24.5, lift=.024, land='flat', peel=5)
    c.fk('R', 0, *FEET['R'][:2], SOLE, -32, 4); c.fk('R', 4, *FEET['R'][:2], SOLE, -32, 2); c.fk('R', 9, *FEET['R'][:2], SOLE, -32, 0, ref=9); c.hold('R', 24); c.step('R', 24.5, 28.5, lift=.012, peel=6, land='flat')
    c.info['skid'] = [('R', 0, 9)]; c.events += [(7.5, 'step_L', .8)]
    c.ring(1, 'pel', (0, 0, 2.0), 8, .22)
    return c


def hit_heavy():
    """A boot or a signature in the breastplate. The plate goes back over the heels, skull and buckets swing past it, the
    boots plough; then he leans INTO it, low, one spade in the floor, until there is no speed left."""
    c = struck('hit_heavy', 'hit_by_boot', 19)
    c.k(0, hip=(-.095, -.01, -.132), pel=(-22, 7, 0), chest=(-16, 9, 3), head=(-3, 13, 4), hL=cs(.52, .40, -.34), hR=cs(.44, .44, -.38), jaw=11, uL=(14, 4), uR=(14, 4))
    c.k(2.8, hip=(-.205, -.014, -.140), pel=(-21, 0, 0), chest=(-14, -3, 5), head=(-2, 19, 6), hL=cs(.62, .40, -.14), hR=cs(.56, .44, -.18), gL=.15, gR=.15)
    c.k(6.8, hip=(-.262, -.014, -.190), pel=(-21, -2, -1), chest=(-14, -8, 4), head=(-2, 8, 4), hL=cs(.54, .50, -.22), hR=cs(.46, .54, -.26), eL=(-.2, 1, -.3), eR=(-.3, 1, -.3), uL=(8, 6), uR=(8, 6), jaw=6)
    c.k(9.6, hip=(-.200, -.010, -.262), pel=(-23, 14, 0), chest=(-17, 20, 1), head=(-3, 2, 0), uL=(6, 0), uR=(6, 0), jaw=3)
    c.k(13, hip=(-.050, -.008, -.322), pel=(-23, 30, 0), chest=(-17, 55, 0), head=(-4, 4, 0), hL=cs(.36, .50, -.55), hR=cs(.28, .54, -.57), gL=.75, gR=.75)
    c.k(16.5, hip=(-.015, -.008, -.330), pel=(-23, 32, 0), chest=(-17, 57, 0), head=(-4, 2, 0)); c.k(17.5, hL=cs(.35, .50, -.55), hR=cs(.27, .54, -.57))
    c.k(21.5, hip=(-.035, -.010, -.205), pel=(-22, 17, 0), chest=(-17, 36, 0), head=(-5, 6, 0), jaw=0, gL=STANCE['gL'][0], gR=STANCE['gR'][0])
    c.settle(25, 1.1, 4)
    plough(c, 0, 14, .330, -.330, -4, -28); c.hold('L', 20); c.hold('R', 18)
    c.step('R', 18.5, 24, lift=.03, peel=10, land='flat'); c.step('L', 22.5, 28, lift=.022, land='flat', peel=5)
    c.events += [(1, 'skid_L', 1.0), (24, 'step_R', .7)]
    c.ring(1, 'chest', (0, 3.5, 1), 8, .16).ring(13.5, 'hip', (0, 0, -.012), 7, .2).ring(13.5, 'chest', (0, 2, 0), 7, .2)
    return c


# The last blow does not throw him. He stands and looks down at himself, takes one short step back, the engine is off, and then he goes over
# like a wardrobe: hips and knees keep a little stiffness on the way, so the whole hull arrives at once.
patch(K, 'ko', ("hip=(-.06, -.01, -.175), pel=(-32, 0, 0), chest=(-20, -4, 5), head=(14, -30, 13), hL=cs(.50, .18, -.16), hR=cs(.36, .30, -.14)", "hip=(-.055, -.01, -.130), pel=(-22, 7, 0), chest=(-15, 13, 4), head=(6, -6, 10), hL=cs(.44, .40, -.40), hR=cs(.36, .46, -.42)"),
      ("hip=(-.17, -.02, -.130), pel=(-24, -14, -3), chest=(-2, -36, 9), head=(28, -58, 18), hL=cs(.50, .40, -.02), hR=cs(.38, .46, -.06)", "hip=(-.11, -.02, -.120), pel=(-20, 2, -2), chest=(-12, 4, 5), head=(8, 4, 9), hL=cs(.40, .46, -.42), hR=cs(.32, .50, -.44)"),
      ("hip=(-.36, -.03, -.205), pel=(-28, -10, 1), chest=(-12, -22, 7), head=(12, -20, 14), hL=cs(.40, .54, -.10), hR=cs(.28, .60, -.14)", "hip=(-.30, -.03, -.165), pel=(-22, -4, 1), chest=(-14, -4, 4), head=(-4, 22, 5), hL=cs(.26, .52, -.52), hR=cs(.18, .56, -.53)"),
      ("hip=(-.52, -.03, -.300), pel=(-28, -12, 1), chest=(-14, -20, 7), head=(8, 0, 12), hL=cs(.36, .60, -.16), hR=cs(.24, .66, -.20)", "hip=(-.44, -.03, -.200), pel=(-22, -14, 1), chest=(-14, -14, 4), head=(-4, 18, 6), hL=cs(.24, .56, -.50), hR=cs(.16, .60, -.50)"),
      ("lift=.07, peel=22, heel=4", "lift=.045, peel=12, heel=2"), ("{'': .4, 'thigh': .06, 'shin': .02, 'foot': .10, 'upperarm': .10}, 13: {'': .14, 'thigh': .03, 'shin': .01, 'upperarm': .04}", "{'': .5, 'thigh': .16, 'shin': .10, 'foot': .16, 'upperarm': .05}, 14: {'': .30, 'thigh': .10, 'shin': .05, 'upperarm': .03}"),
      ("c.ring(1, 'head', (2, -6, 4), 8, .16)", "c.ring(1, 'head', (2, -3, 3), 11, .16)"))


def _up(c, t0):
    """14 frames from flat on the back to the stance, the way a loader gets out of a ditch. He heaves the hull off the floor and
    it sinks back; the second heave has the right fist under it. Then he stays low, both fists on the ground, gathers
    the boots, and the legs press the hull up last."""
    k = lambda f, **kw: c.k(t0 + f, **kw); n = t0 + 14
    k(1, pel=(-14, -90, 6), chest=(-18, -70, 8), head=(-8, -38, 0), hip=(.05, .0, -.662), hL=cs(.34, .56, .02), hR=cs(.02, .60, -.30), lie=(-4, -8, -4), eL=(-.4, 1, .2), eR=(-.8, .7, .1), gR=.9)
    k(2.6, pel=(-22, -70, 12), chest=(-30, -40, 14), head=(-10, -10, 3), hip=(.045, -.02, -.650)); k(3.8, pel=(-22, -74, 12), chest=(-28, -47, 13), head=(-10, -22, 3))
    k(6.6, pel=(-34, -20, 18), chest=(-42, 12, 13), head=(-10, 4, 3), hip=(.03, -.05, -.545), hL=cs(.46, .34, -.30), hR=cs(.10, .52, -.50), lie=(0, 0, 0), eR=(-.9, .7, .0), eL=(-.2, 1, -.5), gL=.9, jaw=0)
    k(9.2, pel=(-36, 26, 8), chest=(-30, 58, 5), head=(-8, 16, 0), hip=(.00, -.03, -.410), hL=cs(.38, .36, -.52), hR=cs(.30, .42, -.54), gR=.95)
    k(11.4, pel=(-26, 32, 0), chest=(-20, 60, 0), head=(-6, 14, 0), hip=(-.02, -.012, -.335), hL=cs(.37, .42, -.54), hR=cs(.28, .47, -.56))
    k(14, **STANCE)
    c.w['R'] = [q for q in c.w['R'] if q[0] < t0] + [(t0 + f, (c.R(n) - .30, -.48, .055), '') for f in (4, 7.2)] + [(t0 + 10.5, (c.R(n) + .06, -.44, .50), '')]
    for f, w in ((3.2, 0), (5, 1), (7.4, 1), (9.4, 0)):
        c.k(t0 + f, kR=w)
    for s, Q in (('L', ((1.5, .20, .08, -.52, 24), (3, .12, .06, -.42, 40), (4.2, .06, .05, -.32, 52), (6, .06, .05, -.32, 38))), ('R', ((2, .40, .06, -.36, 6), (5, .36, .12, -.30, 6), (7, .20, .22, -.24, 16), (9, .02, .26, -.24, 16)))):
        for f, *q in Q:
            c.legkey(s, t0 + f, *q)
        c.foot[s] = [q for q in c.foot[s] if q[0] < t0]
    c.k(t0 + 1.6, kfL=1); c.k(t0 + 4.8, kfL=0); c.k(t0 + 6, kfR=1); c.k(t0 + 8.6, kfR=0)
    c.fk('L', t0 + 4.8, *FEET['L'][:2], SOLE, FEET['L'][2], 0, ref=n); c.hold('L', n)
    c.fk('R', t0 + 6.8, .02, -.44, .20, -40, 16, ref=n); c.fk('R', t0 + 8.6, -.17, -.36, .11, -38, 14, ref=n)
    c.fk('R', t0 + 10.4, FEET['R'][0], FEET['R'][1], SOLE, -32, 10, ref=n, m='hit'); c.hold('R', n, heel=HEELUP['R'])
    c.kpole['L'] = [(0, (1, .2, .2), ''), (n, (1, .2, .2), '')]; c.kpole['R'] = [(0, (1, .3, .2), ''), (n, (1, .3, .2), '')]
    c.ring(t0 + 10.4, 'chest', (0, 2.0, .8), 7, .25)
    c.events += [(t0 + 5, 'hand_R', .8), (t0 + 5, 'step_L', .7), (t0 + 10.4, 'step_R', .9)]


def bar(cs_):
    """The first of the two rolls of the idle: the layer for a badly hurt frame lies on that clock of 144."""
    c, s = cs_; s = {k: v[:145] if isinstance(v, np.ndarray) and len(v) == 289 else v for k, v in s.items()}; return c, s


K.CLIPS['hurt_add'] = lambda: K._additive('hurt_add', (lambda c: (c, S.solve(c)))(K._hurt()), bar(K.solved('idle')))
_tripped = K.CLIPS['tripped']


def tripped():
    """The shared fall, his own way up. (_getup itself stays as it is: the throws use it.)"""
    keep = K._getup; K._getup = _up
    try:
        return _tripped()
    finally:
        K._getup = keep


for f_ in (hit_high, hit_mid, hit_low, hit_heavy, tripped, idle, intro, select, win_a, win_b, taunt):
    K.CLIPS[f_.__name__] = f_
K.CLIPS['win_a_hold'] = lambda: hold('win_a_hold', WIN_A)
K.CLIPS['win_b_hold'] = lambda: hold('win_b_hold', WIN_B)


def tread(fn, back):
    """The shared walk in his own manner: arms hang and swing from the shoulder like buckets, the hull rocks over the
    boot that carries, and half a frame's worth of stiction holds the knee before it lets go."""
    def make():
        c = fn(); n = c.n; B = STANCE
        for ch in ('hL', 'hR', 'head'):
            c.ch[ch] = []
        for f in range(0, n, 2):
            p = TAU * f / n; q = 2 * p; d = -1 if back else 1
            c.k(f, hL=cs(.25 + .13 * d * math.cos(p - .9), .46 - .012 * math.cos(q), -.49 + .030 * math.cos(q - 1.8)), hR=cs(.25 - .13 * d * math.cos(p - 1.0), .47 - .012 * math.cos(q), -.49 + .030 * math.cos(q - 2.0)),
                head=(-6 + 1.5 * math.cos(p - .6), 7 + 2.6 * math.cos(q - 1.7), 3.0 * math.sin(p - .2)))
        c.ch['chest'] = [(f, (v[0], v[1], v[2] * .8), m) for f, v, m in c.ch['chest']]
        # every step arrives: the hips sink a little further, stop short, and a tremor runs up through hull and head before the next leg lets go
        for f, e, v in list(c.events):
            if e.startswith('step'):
                o = -1 if e.endswith('L') else 1
                c.ring(f, 'hip', (0, 0, -.021), 5, .26).ring(f + 1, 'chest', (0, 2.6, 1.3 * o), 6, .20).ring(f + 2, 'head', (0, 2.8, .8 * o), 7, .20).ring(f + 1, 'uL', (0, -4), 6, .2).ring(f + 1, 'uR', (0, -4), 6, .2)
        for s, k in (('L', .125), ('R', -.125)):
            c.foot[s] = [(f, (v[0], v[1] + k, v[2] + ((.044 if v[2] > SOLE + .055 else .030) if v[2] > SOLE + .025 else 0), *v[3:]), m) for f, v, m in c.foot[s]]      # the boot is carried high and level, then the floor gets it
        return c
    return make


K.CLIPS['walk_f'], K.CLIPS['walk_b'] = tread(K.CLIPS['walk_f'], False), tread(K.CLIPS['walk_b'], True)


def fist(fn):
    """The open hands close for the blow and open right after it, as if they were sorry."""
    def make():
        c = fn()
        for a in getattr(c, 'contacts', []):
            if a['effector'].startswith('fist'):
                g = 'g' + a['effector'][-1]; f = a['frame']; c.ch[g] = [q for q in c.ch[g] if not 0 < q[0] < min(f + 14, c.n)]
                c.k(max(1.5, f * .5), **{g: 1.0}); c.k(f, **{g: 1.0}); c.k(f + 5, **{g: .98}); c.k(min(f + 13, c.n - 1), **{g: .12}); c.k(c.n, **{g: STANCE[g][0]})
        return c
    return make


for n_ in list(K.CLIPS):
    if n_.startswith(('jab_', 'low_', 'airjab', 'upper', 'backfist', 'sig_after')):
        K.CLIPS[n_] = fist(K.CLIPS[n_])


if __name__ == '__main__':
    import export_clips as X
    if len(sys.argv) > 3:
        X.names = lambda body, want=tuple(sys.argv[3:]): list(want)
    X.main(sys.argv[2])
    import report
    report.main(sys.argv[2], os.path.dirname(os.path.abspath(sys.argv[2])))
