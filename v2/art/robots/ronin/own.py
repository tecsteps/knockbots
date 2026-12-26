"""RONIN's own clips on top of the shared set, then the shared exporter. Nothing in art/anim is changed; his
stance and his versions of single clips are patched in memory.

    KB_BODY=ronin KB_ANIM_WORK=WORK python3 own.py ANIM_COPY OUT.glb [clip ...]

ANIM_COPY is a copy of v2/art/anim with rigs/ronin.json dumped from ronin.glb. One idea runs through all clips:
he is already finished moving. Side on, left hand on the leather of the rail, the hips slide at one height, every
gesture stops dead. Only the thumb gives him away."""
import inspect
import math
import os
import sys
import numpy as np

anim = os.path.abspath(os.environ.get('KB_ANIM_DIR') or sys.argv[1])          # layer.py, poses.py and viewer.py import this file
sys.path[:0] = [anim, anim + '/../kit', anim + '/tools']
import styles                                                                     # noqa: E402
RAIL = (.135, .235, -.335)                                                        # wrist on the grip of the rail, chest space
styles.STYLES['ronin'] = dict(
    hip=(-.015, -.010, -.155), pel=(-60, 4, 0), chest=(-58, 6, 0), head=(-8, 5, 0), hL=RAIL, hR=(.30, .19, -.335),
    eL=(-.75, .9, -.35), eR=(-.55, .9, -.55), tL=-10., tR=24., bL=(16, 0), bR=(-4, 0), gL=.72, gR=.40, uL=(-4, 2), uR=(0, -3),
    feet=dict(L=(.335, .055, -8), R=(-.325, -.095, -80)), heel=dict(L=0, R=0), beat=72, sway=.4, walk=(4, 6), tread=.35,
    # sword block: the blade arm stands upright in front of the face, the open left palm braces it from inside
    guard=dict(hip=(-.085, -.010, -.215), pel=(-44, 3, 0), chest=(-34, 8, 0), head=(-6, 20, 0), hR=(.37, .055, .27, 1), hL=(.315, .120, .12, 1), eL=(.6, -.1, -1), eR=(.6, -.1, -1), tL=(50,), tR=(6,), gL=(.12,), gR=(.95,), uL=(12, 12), uR=(14, 15)))
import solver as S                                                                # noqa: E402
import clips as K                                                                 # noqa: E402
import sigs                                                                       # noqa: E402
from solver import STANCE, FEET, HEELUP, SOLE                                     # noqa: E402

HAT_REST = .165                                                                   # when he lies, the hat holds the skull off the floor: a disc of this radius joins the hull of the head
if 'head' in getattr(S, 'HULL', {}):
    _t = np.linspace(0, 2 * np.pi, 20, endpoint=False)
    S.HULL['head'] = np.concatenate([S.HULL['head'], S.RIG.h[S.RIG.i['head']] + np.c_[HAT_REST * np.cos(_t), HAT_REST * np.sin(_t), np.full(20, .150)]])
    S.HULL['forearm_R'] = np.concatenate([S.HULL['forearm_R'], [(-.129, -.328, 1.407), (-.139, -.365, 1.350), (-.139, -.42, 1.250)]])      # the folded blade: he does not lie through it
S._STAMP['x'] = [*S._stamp(None), repr(styles.STYLES['ronin']), HAT_REST, 'blade']                     # his stance belongs to the cache key
add, TAU = K._add, 2 * math.pi
cs = lambda a, b, c: (a, b, c, 1)
RAILK = dict(hL=cs(*RAIL), eL=(-.75, .9, -.35), tL=(-10,), bL=(16, 0), gL=(.72,), uL=(-4, 2))        # the hand at home on the rail
SRC = {}


def patch(mod, name, *pairs):
    """A shared clip with a few numbers changed; fails loudly when the shared text has moved on."""
    t = SRC.setdefault((mod, name), inspect.getsource(getattr(mod, name)))
    for a, b in pairs:
        assert a in t, (name, a)
        t = t.replace(a, b)
    SRC[mod, name] = t
    exec(compile(t, mod.__file__, 'exec'), mod.__dict__)


# a crouch without a guard: he kneels behind his front knee, the hand never leaves the rail
K.DUCK.update(hip=(-.055, -.012, -.420), pel=(-52, 12, 0), chest=(-48, 26, 0), head=(-7, 6, 0), hL=cs(.17, .235, -.325), hR=cs(.36, .16, -.33), eL=(-.8, .9, -.1), eR=(-.5, .9, -.5))
K.GUARD_LOW.update({**K.DUCK, **dict(hip=(-.075, -.012, -.420), pel=(-40, 12, 0), chest=(-30, 26, 0), head=(-6, 8, 0), hR=cs(.41, .075, .03), hL=cs(.36, .135, -.06), eL=(.6, -.1, -1), eR=(.6, -.1, -1), tL=(50,), tR=(6,), gL=(.12,), gR=(.95,), bL=(0, 0), uL=(10, -4), uR=(11, 4))})

PATS = (92, 104, 111, 226, 236, 243, 249)                                         # frames of the thumb in the idle loop; layer.py moves the thumb there
LOOSEN = (168, 172, 196, 199)                                                     # the blade leaves its rail by a thumb's width and goes home; layer.py turns it


def pat(c, *frames):
    for f in frames:
        c.k(f - 3, bL=(16, 0)); c.k(f - 1, bL=(13.5, 0)); c.k(f, bL=(16.5, 0)); c.k(f + 3, bL=(16, 0)); c.events.append((f, 'pat', .5))


def idle():
    """Three seconds of nothing but breath. The brim lifts, the thumb: pat. Pat, pat. He takes his weight onto the rear leg, loosens the
    blade by a thumb's width, thinks better of it, click. And comes forward again. Then the thumb once more, and faster."""
    n = 264; b = STANCE
    c = S.Clip('idle', n, loop=True, cells=12, note='loop: breath; thumb at 92, 104, 111 and 226 to 249; weight back at 150; blade a thumb open 172 to 196')
    for ch in c.ch:
        c.ch[ch] = []
    c.k(0, **b)
    # what lies over the breath: (frame, hip x y z, pelvis, chest yaw pitch, right hand)
    over = lambda f, t: np.array([np.interp(f, [q[0] for q in t], [q[k] for q in t]) for k in range(1, len(t[0]))])
    T = ((0, 0, 0, 0, 0, 0, 0, 0, 0, 0), (118, 0, 0, 0, 0, 0, 0, 0, 0, 0), (146, -.055, -.012, -.022, -7, -7, 1.0, 0, 0, 0), (158, -.050, -.012, -.018, -6, -5, 1.5, 0, 0, 0),
         (170, -.050, -.012, -.018, -6, -3, 2.0, .075, .02, .060), (196, -.050, -.012, -.018, -6, -3, 2.0, .075, .02, .060), (202, -.050, -.012, -.022, -6, -5, 1.0, .02, .0, .0), (222, .004, .002, -.004, 0, 1, 1.0, 0, 0, 0), (232, 0, 0, 0, 0, 0, 0, 0, 0, 0), (264, 0, 0, 0, 0, 0, 0, 0, 0, 0))
    for f in range(0, n, 6):                                                      # three breaths per loop: a centimetre in the hips, two degrees in the ribs
        w = math.sin(3 * TAU * f / n - 1.1) + math.sin(1.1); o = over(f, T) if f else np.zeros(9)
        c.k(f, hip=add(b['hip'], (o[0], o[1], -.0052 * w + o[2])), pel=add(b['pel'], (o[3], 0, 0)), chest=add(b['chest'], (o[4], 1.15 * w + o[5], 0)))
        c.k(f, hR=(b['hR'][0] + o[6], b['hR'][1] + o[7], b['hR'][2] - .0055 * w + o[8], *b['hR'][3:]))
    y, p, r = b['head']
    for f, a, v in ((0, 0, 0), (84, 0, 0), (91, 0, -6), (116, 0, -6), (124, 0, 0), (150, 5, 2), (164, 5, 2), (172, 9, 9), (194, 9, 9), (201, 3, -3), (214, 0, 0), (218, 0, 0), (225, 0, -6), (252, 0, -6), (263, 0, 0)):      # the brim lifts; with the blade he looks down at it, once
        c.k(f, head=(y + a, p + v, r))
    pat(c, *PATS)
    c.events += [(LOOSEN[0] + 2, 'click', .5), (LOOSEN[3], 'click', .7)]
    for s in 'LR':
        c.foot[s] = []; c.place(s, 0)
    return c


def slide(fn, d):
    """The shared walk as he does it: feet stay near the floor, hips at one height, trunk and hands do not take part."""
    def make():
        c = fn(); B = STANCE
        c.ch['hip'] = [(f, (B['hip'][0] + (v[0] + .03 * (d < 0) - .03 * (d > 0)) * .5, B['hip'][1] + v[1] * .35, -.140 + .22 * (v[2] + .152)), m) for f, v, m in c.ch['hip']]
        c.ch['pel'] = [(f, (-46 + (v[0] + 30) * .75, 4 + (v[1] - 4) * .3, v[2] * .3), m) for f, v, m in c.ch['pel']]
        c.ch['chest'] = [(f, (-54 + (v[0] + 33) * .18, 6 + (v[1] - v[1]) * 0 + (2.5 if d > 0 else -1.5), 0), m) for f, v, m in c.ch['chest']]
        c.ch['head'] = [(f, (-8, 5, 0), m) for f, v, m in c.ch['head']]
        for f, v, m in list(c.ch['hR']):
            c.k(f, **RAILK, hR=cs(.30, .19, -.335 + .006 * math.cos(2 * TAU * f / 26 - 2)), uR=(0, -3))
        for ch in ('gR', 'bR', 'tR', 'eR'):
            c.ch[ch] = [(0, B[ch], '')]
        for s, u in (('L', 1), ('R', -1)):
            up = lambda x: min(1, max(0, (x[2] - SOLE) / .08))                                    # the free foot passes a hand's width further out, toes forward
            c.foot[s] = [(f, (x[0], u * (.100 + .036 * up(x)), SOLE + (x[2] - SOLE) * .34, -8 if s == 'L' else -34 + 14 * up(x), x[4] * (.42 if x[4] > 0 else .3), 0), m) for f, x, m in c.foot[s]]
        c.add = []
        return c
    return make


UP = dict(hip=(.0, -.01, -.022), pel=(-24, 0, 0), chest=(-20, 0, 0), head=(-8, 3, 0), hR=cs(.05, .325, -.545), eR=(-.8, .9, -.2), tR=(0,), bR=(0, 0), gR=(.30,), uR=(-2, -4))      # upright, arm at the seam


def intro():
    """Walks in with two sliding steps, stops, bows. He is up again a little before you could have answered."""
    c = S.Clip('intro', 70, start=False, cells=12, note='two steps in, bow at 34; ends in idle frame 0', cz=1.05)
    c.k(0, **{**STANCE, **RAILK, **UP, 'hip': (-.86, -.01, -.045), 'pel': (-14, 2, 0), 'chest': (-12, 3, 0)})
    c.fk('L', 0, -.60, .075, SOLE, -4, 0); c.fk('R', 0, -1.02, -.075, SOLE, -10, 24)
    c.step('R', 1, 9, x=-.28, y=-.075, yaw=-10, ref=0, lift=.035, heel=0, land='heel', peel=36)
    c.k(5, hip=(-.62, -.02, -.040)); c.k(9, hip=(-.40, -.02, -.052), pel=(-30, 2, 0))
    c.hold('L', 9, heel=20); c.step('L', 10, 18, x=.115, y=.075, yaw=-6, ref=0, lift=.035, heel=0, land='heel', peel=38)
    c.k(14, hip=(-.20, .01, -.040), pel=(-22, 2, 0)); c.k(18, hip=(-.05, .01, -.050), pel=(-12, 2, 0))
    c.hold('R', 18, heel=18); c.step('R', 18.5, 25, x=-.02, y=-.085, yaw=-26, ref=0, lift=.03, heel=0, land='flat', peel=30)
    c.k(24, hip=(.01, -.01, -.030), pel=(-16, 0, 0), chest=(-12, 1, 0)); c.k(28, **{k: v for k, v in UP.items() if k in ('hip', 'hR', 'eR', 'tR', 'gR', 'uR')}, pel=(-14, 0, 0), chest=(-10, 0, 0), head=(-6, 3, 0))
    c.k(31, hip=(.0, -.01, -.022), pel=(-14, 1, 0), chest=(-10, 1, 0), head=(-6, 4, 0))
    c.k(37, hip=(-.075, -.01, -.040), pel=(-14, 20, 0), chest=(-10, 38, 0), head=(-6, 40, 0)); c.k(41, hip=(-.075, -.01, -.040), pel=(-14, 20, 0), chest=(-10, 38, 0), head=(-6, 40, 0))
    c.k(47, hip=(.0, -.01, -.024), pel=(-15, 0, 0), chest=(-11, 0, 0), head=(-6, 1, 0))
    c.k(50, hip=(.0, -.01, -.024), pel=(-16, 0, 0), chest=(-12, 0, 0), head=(-6, 1, 0))
    c.hold('R', 48); c.step('R', 49, 57, lift=.03, land='ball', peel=20); c.hold('L', 54); c.step('L', 55, 62, lift=.03, land='flat', peel=14)
    c.k(57, hip=add(STANCE['hip'], (-.03, 0, .040)), pel=(-48, 4, 0), chest=(-46, 5, 0)); c.k(63, hip=add(STANCE['hip'], (.0, 0, -.006)), pel=STANCE['pel'], chest=add(STANCE['chest'], (0, 1, 0)), hR=STANCE['hR'], eR=STANCE['eR'], tR=STANCE['tR'], gR=STANCE['gR'], uR=STANCE['uR'])
    c.events += [(31, 'bow', .5), (63, 'tick', .5)]
    return c


# after the win. A: side on, blade away, upright. B: back in his own silence, hat drawn down.
WIN_A = dict(STANCE, **{**RAILK, **UP, 'hip': (.0, -.01, -.024), 'pel': (-34, 0, 0), 'chest': (-30, 0, 0), 'head': (-22, 6, 0)})
WIN_B = dict(STANCE, **{**RAILK, **UP, 'hip': (.0, -.01, -.030), 'pel': (-84, 1, 0), 'chest': (-90, 2, 0), 'head': (-84, 12, 0)})


def win_a():
    """Draws the hand along the blade, one flick, puts it away. Then he turns to the loser and bows."""
    c = S.Clip('win_a', 150, end=False, cells=12, note='wipes the blade 24 to 50, folds it at 62, bows at 104; holds the last frame', cz=1.06)
    c.k(10, hip=add(STANCE['hip'], (0, 0, .015)), head=(-10, 8, 0))
    c.step('L', 8, 17, x=.17, y=.075, yaw=-22, ref=0, lift=.03, land='flat', peel=14); c.step('R', 18, 27, x=-.15, y=-.085, yaw=-70, ref=0, lift=.03, land='flat', peel=16)
    c.k(20, hip=(.0, -.01, -.085), pel=(-52, 2, 0), chest=(-54, 4, 0), hR=cs(.40, .20, -.10), eR=(-.1, 1, -.15), tR=(70,), gR=(.9,), uR=(6, 4)); c.k(22, head=(-50, 18, 0))
    # the left hand leaves the rail and strokes from the wrist outwards
    c.k(16, **RAILK); c.k(26, hL=cs(.44, .02, -.06), eL=(-.1, 1, -.35), tL=(60,), gL=(.22,), bL=(0, 0), uL=(8, 2)); c.k(29, hL=cs(.45, .03, -.055)); c.k(48, hL=cs(.36, .30, -.02), gL=(.25,), tL=(50,), uL=(8, 6)); c.k(29, chest=(-56, 5, 0)); c.k(48, chest=(-50, 4, 0))
    c.k(54, **RAILK)
    # the flick
    c.k(50, hR=cs(.40, .20, -.10)); c.k(55, hR=cs(.36, .10, -.02), tR=(76,)); c.k(58.5, hR=cs(.40, .36, -.20), tR=(40,), m='hit'); c.k(64, hR=cs(.38, .38, -.22)); c.k(58.5, chest=(-44, 5, 0)); c.k(64, chest=(-44, 5, 0))
    c.k(74, **{k: v for k, v in UP.items() if k in ('hR', 'eR', 'tR', 'gR', 'uR', 'bR')}); c.k(70, head=(-46, 8, 0))
    c.k(76, hip=(.0, -.01, -.030), pel=(-46, 0, 0), chest=(-46, 0, 0)); c.k(84, head=(-14, 6, 0)); c.k(92, pel=(-14, 0, 0), chest=(-8, 0, 0), hip=(.0, -.01, -.026)); c.k(97, pel=(-14, 1, 0), chest=(-8, 1, 0), head=(-6, 5, 0), hip=(.0, -.01, -.026))
    c.hold('L', 80); c.step('L', 80, 88, x=.05, y=.085, yaw=2, ref=0, lift=.03, land='flat', peel=14); c.hold('R', 86); c.step('R', 87, 95, x=-.02, y=-.090, yaw=-16, ref=0, lift=.03, land='flat', peel=16)
    for f in (106, 120):
        c.k(f, hip=(-.105, -.01, -.045), pel=(-14, 26, 0), chest=(-8, 47, 0), head=(-6, 52, 0))
    c.k(131, hip=(.0, -.01, -.024), pel=(-15, 0, 0), chest=(-10, 0, 0), head=(-7, 2, 0))
    c.k(134, pel=(-15, 0, 0), chest=(-10, 0, 0)); c.k(141, head=(-10, 3, 0)); c.k(150, **{**WIN_A, 'pel': (-16, 0, 0), 'chest': (-12, 0, 0), 'head': (-10, 3, 0)})
    c.hold('L', 150); c.hold('R', 150)
    c.events += [(28, 'wipe', .5), (58, 'swish', .7), (66, 'sheathe', .6), (100, 'bow', .5)]
    return c


def win_b():
    """Has already turned away. Two fingers draw the brim down; the thumb still waits for a better one."""
    c = S.Clip('win_b', 150, end=False, cells=12, note='the brim at 62, thumb at 112 and 120; holds the last frame', cz=1.06)
    c.k(12, hip=add(STANCE['hip'], (0, 0, .012)), head=(-8, 10, 0)); c.k(26, head=(-8, 10, 0))
    c.step('R', 14, 24, x=-.13, y=-.10, yaw=-104, ref=0, lift=.03, land='flat', peel=16); c.step('L', 26, 36, x=.115, y=.04, yaw=-70, ref=0, lift=.03, land='flat', peel=14)
    c.k(30, hip=(.0, -.01, -.075), pel=(-70, 2, 0), chest=(-72, 3, 0)); c.k(42, hip=WIN_B['hip'], pel=WIN_B['pel'], chest=WIN_B['chest']); c.k(46, head=(-84, 3, 0))
    c.k(40, hR=cs(.20, .34, -.36), eR=(-.3, 1, -.5), gR=(.35,)); c.k(54, hR=cs(.300, .125, .235), eR=(.1, .8, -.8), tR=(30,), bR=(18, 0), gR=(.30,), uR=(8, 14)); c.k(58, hR=cs(.300, .120, .245), gR=(.45,)); c.k(60, head=(-84, 3, 0))
    c.k(66, hR=cs(.305, .120, .205), head=(-84, 14, 0)); c.k(76, hR=cs(.305, .120, .205))
    c.k(90, **{k: v for k, v in UP.items() if k in ('hR', 'eR', 'tR', 'gR', 'uR', 'bR')}); c.k(92, head=(-84, 12, 0))
    pat(c, 112, 120)
    c.k(150, **WIN_B); c.hold('L', 150); c.hold('R', 150)
    c.events += [(58, 'brim', .4)]
    return c


def hold(name, b, src, pats):
    """Behind a win: he does not move. The thumb does."""
    n = 120; c = S.Clip(name, n, loop=True, start=False, end=False, cells=12, note='loop after ' + name[:5], cz=1.06)
    s_, _ = K.solved(src)
    for ch in c.ch:
        c.ch[ch] = [(0, max(s_.ch[ch], key=lambda q: q[0])[1], '')]
    h, t = c.ch['hip'][0][1], c.ch['chest'][0][1]
    for f in range(0, n, 6):
        w = math.sin(TAU * f / n); c.k(f, hip=add(h, (0, 0, .0025 * w)), chest=add(t, (0, .5 * w, 0)))
    for s in 'LR':
        c.foot[s] = [(0, max(s_.foot[s], key=lambda q: q[0])[1], '')]
    pat(c, *pats)
    return c


SEL = dict(STANCE, **{**RAILK, **UP, 'hip': (.0, -.01, -.040), 'pel': (-40, 1, 0), 'chest': (-36, 1, 0), 'head': (-30, 9, 0)})


def select():
    """On the turntable: waits. The brim lifts, he has seen you, the brim comes down. The thumb is not calm at all."""
    n = 180; c = S.Clip('select', n, loop=True, start=False, end=False, cells=12, note='loop')
    c.k(0, **SEL)
    for f in range(0, n, 6):
        w = math.sin(TAU * f / 90); c.k(f, hip=add(SEL['hip'], (0, 0, .0025 * w)), chest=add(SEL['chest'], (0, .5 * w, 0)))
    for f, *v in ((0, -30, 9, 0), (52, -30, 9, 0), (62, -8, -4, 0), (96, -8, -4, 0), (108, -30, 9, 0), (179, -30, 9, 0)):
        c.k(f, head=tuple(v))
    pat(c, 22, 122, 134, 143, 150, 156)
    c.fk('L', 0, .17, .080, SOLE, -10, 0); c.fk('R', 0, -.15, -.085, SOLE, -60, 0)
    return c


def taunt():
    """Loosens the blade by a thumb's width, looks at you, pushes it back."""
    c = S.Clip('taunt', 72, cells=12, note='own clip, not in the shared list; blade open 18 degrees from 16 to 44; starts and ends in idle', cz=1.06)
    P = dict(hip=add(STANCE['hip'], (.015, 0, .050)), chest=(-50, 3, 0), hR=cs(.42, .20, -.13), eR=(-.1, 1, -.25), tR=(64,), gR=(.85,), uR=(4, 3))
    c.k(12, **P); c.k(15, **P); c.k(26, head=(-8, -3, 0)); c.k(18, head=(-8, 5, 0)); c.k(42, head=(-8, -3, 0)); c.k(43, **{k: P[k] for k in ('hip', 'chest', 'hR', 'eR', 'tR', 'gR', 'uR')}); c.k(50, head=(-8, 5, 0))
    c.k(58, **{k: STANCE[k] for k in ('hip', 'chest', 'hR', 'eR', 'tR', 'gR', 'uR')})
    pat(c, 64)
    c.hold('L', 72); c.hold('R', 72)
    c.events += [(16, 'click', .6), (44, 'click', .8)]
    return c


# the last thing his hands do: the hat is set straight, then he goes
patch(K, 'ko', ("hL=cs(.40, .54, -.10), hR=cs(.28, .60, -.14), jaw=4", "hL=cs(.30, .46, -.20), hR=cs(.29, .15, .24), eR=(.1, .9, -.7), gR=.35, jaw=4"),
      ("39: .13, 40.5: .02", "37.6: {'': .012, 'thigh': .004, 'shin': .003, 'foot': .01}, 39: {'': .11, 'thigh': .004, 'shin': .003, 'foot': .01}, 40.5: {'': .02, 'thigh': .004, 'shin': .003, 'foot': .01}"),
      ("hL=cs(.36, .60, -.16), hR=cs(.24, .66, -.20)", "hL=cs(.32, .52, -.22), hR=cs(.28, .20, .22)"))
# and he sinks onto his side, not onto his back: the hand still at the brim, then nothing holds it
patch(K, 'ko', ("hL=cs(.50, .40, -.02), hR=cs(.38, .46, -.06), eL=(-.3, 1, -.5), eR=(-.3, 1, -.5), gL=.4, gR=.4)", "hL=cs(.36, .42, -.12), hR=cs(.33, .24, .16), eL=(-.3, 1, -.5), eR=(.0, 1, -.6), gL=.4, gR=.4); c.k(6, hR=cs(.29, .15, .24), eR=(.1, .9, -.7), gR=.35)"),
      ("'upperarm': .10}, 13: {'': .14, 'thigh': .03, 'shin': .01, 'upperarm': .04}", "'upperarm_L': .10, 'upperarm_R': .9, 'forearm_R': .9}, 14: {'': .14, 'thigh': .03, 'shin': .01, 'upperarm_L': .04, 'upperarm_R': .15, 'forearm_R': .15}"),
      ("v0=(-.022, .0, -.006), spin=(0, -1.0, 0)", "v0=(-.016, -.010, -.006), spin=(4.4, .4, .35), mu=1.1, stiff=2.5"),
      ("lie = dict(hip=(-.7, -.02, -.74), pel=(-14, -90, 0), chest=(-12, -82, 0), head=(-14, -66, 4),", "lie = dict(hip=(-.7, -.02, -.74), pel=(-14, -90, 0), chest=(-12, -82, 0), head=(-14, -66, 4), lie=(62, 70, 70),"))
patch(K, 'ko_air', ("spin=(.3, -2.1, .2), stiff=3.0)", "spin=(.3, -2.1, .2), stiff=3.0, mu=1.1)"))
# a dead leg sinks slowly against its joint damping and hung in the air when the clip was over: the simulation runs
# on for `more` frames and is played faster from frame f0, easing in and out; kicks of current stay on their frame
def settling(more, f0, legs=None, calm=0, stand=0):
    def simulate(s, a, b, tone, **kw):
        x = np.arange(a, b + 1.)
        u = x + more * S.smooth(np.clip((x - f0) / (b - f0), 0, 1))                  # frame of the simulation shown at frame x
        u -= np.clip(x - (b - 10), 0, None) ** 2 / 20.                                # and comes to a full stop on the last frame
        n = b + more + 1
        back = np.r_[np.arange(a), np.interp(np.arange(a, n), u, x)].round().astype(int)
        q = {**s, 'G': s['G'][back], 'X': s['X'][back]}
        soft = lambda v: {'': v, **legs} if np.isscalar(v) else {**v, **legs}
        if stand:                                                                      # the push takes the trunk, not the feet he stands on
            I_ = S.RIG.i
            c0 = sum(m * s['X'][a, I_[b_[0]]] for m, b_ in zip(K.falls.MASS, K.falls.BODIES)) / sum(K.falls.MASS)
            kw['kicks'] = [(a, b_, -k_ * (np.array(kw['v0'], float) + np.cross(np.radians(kw['spin']), s['X'][a, I_[b_]] - c0)), None)
                           for q_ in 'LR' for b_, k_ in ((f'foot_{q_}', stand), (f'shin_{q_}', stand * .75), (f'thigh_{q_}', stand * .4))]
        D, X = K.falls.simulate(q, a, n - 1, {float(np.interp(k, x, u)): soft(v) if legs and k > f0 else v for k, v in tone.items()} if not calm else {float(np.interp(k, x, u)): soft(v * calm if np.isscalar(v) else {p: w_ * calm for p, w_ in v.items()}) if k > f0 else v for k, v in tone.items()}, **kw)
        i = np.minimum(np.floor(u - a).astype(int), len(D) - 2)
        w = u - a - i
        return S.mix(D[i], D[i + 1], w[:, None]) if D.ndim == 4 else D, X[i] + (X[i + 1] - X[i]) * w[:, None, None]
    return simulate


K.settling = settling
DEAD = dict(thigh=.001, shin=.001, foot=.004)
patch(K, 'ko', ("sim = falls.simulate(", "sim = settling(70, 28, %r, .4, 1.)(" % DEAD))
patch(K, 'ko_trip', ("sim = falls.simulate(", "sim = settling(25, 26, %r, .4)(" % DEAD))
# Crimson Arc: the left hand rips along the rail and comes back to it
patch(sigs, 'sig_crimson_arc', ("c.k(5, hL=cs(.12, .17, -.44), eL=(-.8, .8, .0), tL=40, gL=.9); c.k(11, hL=cs(.14, .17, -.44))", "c.k(5, **RAILK); c.k(11, **RAILK)"),
      ("c.k(25, hL=cs(-.14, .31, -.40), eL=(-1, .5, .1)); c.k(32, hL=(.30, .16, -.18), eL=(-.2, .6, -1), tL=18, uL=(4, 2))", "c.k(25, hL=cs(-.14, .31, -.40), eL=(-1, .5, .1)); c.k(34, **RAILK)"),
      ("gR=1.0, tR=70)", "gR=1.0, tR=70)"))
sigs.RAILK = RAILK
patch(sigs, 'sig_crimson_arc')

for f_ in (idle, intro, select, win_a, win_b, taunt):
    K.CLIPS[f_.__name__] = f_
K.CLIPS['win_a_hold'] = lambda: hold('win_a_hold', WIN_A, 'win_a', (70, 84))
K.CLIPS['win_b_hold'] = lambda: hold('win_b_hold', WIN_B, 'win_b', (40, 52, 60, 66))
K.CLIPS['walk_f'], K.CLIPS['walk_b'] = slide(K.CLIPS['walk_f'], 1), slide(K.CLIPS['walk_b'], -1)
K.CLIPS['ko'], K.CLIPS['ko_air'], K.CLIPS['ko_trip'] = K.ko, K.ko_air, K.ko_trip
K.CLIPS['sig_crimson_arc'] = sigs.sig_crimson_arc


# ------------------------------------------------------------------ paths of the arms around his own trunk and thighs
patch(K, '_upper', ("chest=(-104, 36, -18)", "chest=(-74, 30, -12)"), ("chest=(-78, 32, -14)", "chest=(-56, 26, -10)"),
      ("c.k(4.4, **{h: cs(.10, .34, -.50), e: (-1, .5, -.2), t_: 50, u: (-8, -8)})", "c.k(4.4, **{h: cs(.16, .46, -.44) if R else cs(.10, .34, -.50), e: (-.8, 1.2, -.1) if R else (-1, .5, -.2), t_: 50, u: (-8, -8)})"),
      ("(4.8, (.18, .40 * o, .62)), (6.8, (.62, .24 * o, .90))", "(4.8, (.18, .40 * o, .62) if not R else (.10, -.56, .66)), (6.8, (.62, .24 * o, .90) if not R else (.56, -.42, .92))"))
patch(K, '_low', ("c.k(13, **{h: cs(.44, .12, -.20), t_: 30, e: B[e], u: B[u]}); c.k(17, **{h: B[h]})",
                  "c.k(11 if L else 13, **{h: cs(.44, .34, -.06) if L else cs(.44, .12, -.20), t_: 30, e: (-.1, 1.3, .1) if L else B[e], u: B[u]})\n    if L:\n        c.k(15.5, **{h: cs(.24, .42, -.16), e: (-.6, 1.3, .1)}); c.k(20.5, **{h: B[h], e: B[e]})\n    else:\n        c.k(17, **{h: B[h]})"))
patch(K, '_low', ("c.k(15, **{'h' + q: off('h' + q, 0, -.03 if L else .02, -.05)})", "c.k(11, **{'h' + q: cs(.36, .26, .02)}); c.k(15.5, **{'h' + q: cs(.34, .32, -.10)}); c.k(18, **{'h' + q: cs(.34, .28, -.22)})"))
patch(K, '_backfist', ("c.k(5, **{h: cs(.40, .0, -.10), e: (.0, 1, -.6), t_: 30}); c.k(10, **{h: cs(.38, .10, -.02), e: (.2, 1, -.2)})",
                       "c.k(5, **{h: cs(.40, .0, -.10) if R else cs(.40, .16, -.10), e: (.0, 1, -.6), t_: 30}); c.k(10, **{h: cs(.38, .10, -.02) if R else cs(.46, .26, .0), e: (.2, 1, -.2)})"),
      ("c.k(24, **{h: cs(.34, .34, -.18), e: (-.2, .8, -.9), t_: 28, u: (3, 1)})", "c.k(24, **{h: cs(.34, .34, -.18), e: (-.2, .8, -.9), t_: 28, u: (3, 1)}); c.k(33, **{h: cs(.26, .36, -.22)}) if not R else None"))


def fist(fn):
    """The open right hand closes for the blow and opens after it; the left hand goes home to the rail."""
    def make():
        c = fn()
        if not any(a['effector'] in ('fistL', 'gloveL') for a in c.contacts):         # one hand at the hip: only the arm that strikes leaves its place
            home = {**RAILK, **{k: K.DUCK[k] for k in ('hL', 'eL') if k in K.DUCK}} if c.name.startswith('low_') else RAILK      # deep in the crouch the thigh comes up to the rail
            for ch, v in home.items():
                c.ch[ch] = [(0, v, '')]
            if c.name == 'low_R':                                                      # the left thigh comes up under the straight: the hand floats over it and goes home
                up = dict(hL=cs(.30, .36, -.10), eL=(-.5, 1.2, .1))
                c.k(3, **up); c.k(15.5, **up); c.k(20.5, hL=home['hL'], eL=home['eL'])
        for a in c.contacts:
            if a['effector'].startswith('fist'):
                s = a['effector'][-1]; g = 'g' + s; f = a['frame']; c.ch[g] = [q for q in c.ch[g] if not 0 < q[0] < min(f + 12, c.n)]
                c.k(max(1.5, f * .55), **{g: .97, 'b' + s: (0, 0)}); c.k(f, **{g: .99, 'b' + s: (0, 0)}); c.k(f + 4, **{g: .97, 'b' + s: (0, 0)}); c.k(min(f + 11, c.n - 1), **{g: STANCE[g][0], 'b' + s: STANCE['b' + s]})
        return c
    return make


for n_ in list(K.CLIPS):
    if n_.startswith(('jab_', 'low_', 'airjab', 'upper', 'backfist', 'boot', 'roundhouse', 'sweep', 'headbutt')):
        K.CLIPS[n_] = fist(K.CLIPS[n_])


# ------------------------------------------------------------------ how he is hit: a reed
VOLTS = dict(hip=(-.020, -.015, -.150), pel=(-36, 7, 0), chest=(-32, 15, 0), head=(-8, 6, 0))      # the stance the shared reactions are drawn around


def reed(fn, hand=True, back=20., lean=1.0, fold=.38):
    """The blow of the shared clip on his body: no arms in the air, no hunched stagger. The feet do what the way back asks for, above them he
    gives way in one line from ankle to brim, further than anybody else, swings through once and stands on his mark, still, while others still shake.
    hand: the left hand never leaves the rail. back: frame at which he is upright again. lean, fold: how much of the backward and the forward bend is his."""
    def make():
        r = fn(); c = r[0] if isinstance(r, tuple) else r; B = STANCE; n = c.n; q = c.ch
        when = lambda f: f if f < 7 else 7 + (f - 7) * (back - 7) / 13.                             # the return is quicker than the shared one
        def turn(ch, f, v):
            d = [a - b for a, b in zip(v, VOLTS[ch])]; k = lean if d[1] < 0 else fold
            return (B[ch][0] + d[0] * (.62 if ch != 'head' else .85), B[ch][1] + d[1] * k, d[2] * .7)
        was = {ch: [x for x in q[ch] if x[0] <= 13.5] for ch in ('hip', 'pel', 'chest', 'head', 'hR')}
        for ch in ('pel', 'chest', 'head'):
            q[ch] = [(when(f), turn(ch, f, v), m) for f, v, m in was[ch]]
        q['hip'] = [(when(f), (B['hip'][0] + (v[0] - VOLTS['hip'][0]) * 1.05, B['hip'][1] + (v[1] - VOLTS['hip'][1]) * .8, B['hip'][2] + (v[2] - VOLTS['hip'][2]) * (.45 if v[2] < VOLTS['hip'][2] else .8)), m) for f, v, m in was['hip']]
        # one line: what the chest leans back the pelvis takes over by half
        for f, v, m in list(q['chest']):
            if v[1] < B['chest'][1] and f > 0:
                c.k(f + .8, pel=(B['pel'][0] + (v[0] - B['chest'][0]) * .6, B['pel'][1] + (v[1] - B['chest'][1]) * .55, v[2] * .4))
        q['pel'] = sorted({round(x[0], 2): x for x in q['pel']}.values(), key=lambda x: x[0])
        for ch in ('hL', 'hR', 'eL', 'eR', 'tL', 'tR', 'bL', 'bR', 'gL', 'gR', 'uL', 'uR'):
            q[ch] = [(0, B[ch], '')]
        c.k(0, **RAILK)
        if not hand:                                                                                # a kick tears it off the leather; it finds back without being looked for
            c.k(2, hL=cs(.24, .30, -.34), eL=(-.6, 1, -.4), gL=(.45,)); c.k(6.5, hL=cs(.40, .34, -.20), eL=(-.3, 1, -.5), uL=(6, 4)); c.k(12, hL=cs(.30, .32, -.32)); c.k(17.5, **RAILK)
        c.k(3.4, hR=cs(.40, .24, -.22), eR=(-.3, 1, -.6), gR=(.75,)); c.k(8, hR=cs(.36, .30, -.24)); c.k(14, hR=cs(.26, .22, -.38), eR=B['eR']); c.k(18, gR=B['gR'])      # the blade arm swings out in front as the counterweight
        c.k(back - 1, hip=add(B['hip'], (.016, 0, -.010)), pel=add(B['pel'], (2, 2, 0)), chest=add(B['chest'], (2, 5, 0)), head=add(B['head'], (0, 9, 0)), hR=add(B['hR'][:3], (.02, 0, -.01)) + tuple(B['hR'][3:]))
        c.k(back + 3.5, hip=B['hip'], pel=B['pel'], chest=add(B['chest'], (0, -1.2, 0)), head=add(B['head'], (0, -2, 0)), hR=B['hR'])
        c.k(back + 6, chest=B['chest'], head=B['head']); c.k(n, hip=B['hip'], pel=B['pel'], chest=B['chest'], head=B['head'], hR=B['hR'])
        c.add = []
        c.ring(1, 'head', (0, -5, 0), 8, .3)
        return (c, *r[1:]) if isinstance(r, tuple) else c
    return make


for n_, kw in dict(hit_high={}, hit_snap=dict(lean=.85), hit_mid=dict(fold=.55), hit_low=dict(fold=.6), hit_turn_out={}, hit_turn_in={}, hit_heavy=dict(hand=False, back=21.)).items():
    K.CLIPS[n_] = reed(K.CLIPS[n_], **kw)
# he rises over the knee with a straight back, the hand at the rail before he stands
_shared = K._getup      # the throw clips keep the shared one
patch(K, '_getup', ("k(7, pel=(-42, -8, 24), chest=(-52, 18, 16), head=(-12, 10, 4)", "k(7, pel=(-46, -14, 20), chest=(-56, -6, 12), head=(-10, 2, 3)"),
      ("k(9.6, pel=(-42, 17, 8), chest=(-40, 45, 6), head=(-9, 10, 0), hip=(-.03, -.03, -.310), hL=(.5, .25, -.17)", "k(9.6, pel=(-56, 6, 5), chest=(-56, 10, 3), head=(-8, 6, 0), hip=(-.03, -.03, -.310), hL=(*RAIL_, 1)"),
      ("k(12, pel=(-40, 10, 0), chest=(-35, 24, 1), head=(-7, 9, 0), hip=(-.03, -.012, -.185), hL=(.5, .24, -.18)", "k(12, pel=(-60, 4, 0), chest=(-58, 6, 0), head=(-8, 5, 0), hip=(-.02, -.012, -.185), hL=(*RAIL_, 1)")) if '_getup' in vars(K) else None
K.RAIL_ = RAIL
_own = K._getup
K._getup = lambda c, t0: (_own if c.name == 'tripped' else _shared)(c, t0)


S.STYLES_RAIL = RAIL
import fit                                                                        # noqa: E402  second pass: hand bolted to the rail, arms round his own body
_first = fit._solved


def _wrapped(name):
    """A loop ends where it began: the stance key the shared code leaves on its last frame would send the hand home there."""
    c, s = _first(name)
    if c.loop and hasattr(c, 'ch') and c.ch.get('hL') and len(c.ch['hL']) > 1:
        k0 = min(c.ch['hL'], key=lambda q: q[0])
        c.ch['hL'] = [q for q in c.ch['hL'] if q[0] < c.n] + [(c.n, *k0[1:])]
    return c, s


fit._solved = _wrapped
_fit, _flat = K.solved, {}


def solved(name):
    """Bodies that fall: the arms may have moved in the second pass, so hands and body come off the floor once more."""
    if name not in _flat:
        c, s = _fit(name)
        if 'sim' in c.info:
            s = K.falls.arms_clear(c, s, 0, c.n)
            s = K.falls.on_floor(c, s, *c.info['sim'])
        _flat[name] = c, s
    return _flat[name]


K.solved = solved
fit.WISH['backfist_R'] = ('R', 14, 3., (0, -1, -.15))                             # the edge of the folded blade goes first round the turn

import sigs_a                                                                     # noqa: E402, F401  the added clips of the signature with a decision
sigs_a.hook()


if __name__ == '__main__':
    import export_clips as X
    if len(sys.argv) > 3:
        X.names = lambda body, want=tuple(sys.argv[3:]): list(want)
    X.main(sys.argv[2])
    if len(sys.argv) == 3:
        import report
        report.main(sys.argv[2], os.path.dirname(os.path.abspath(sys.argv[2])))
