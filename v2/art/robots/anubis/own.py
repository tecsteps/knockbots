"""ANUBIS's own clips on top of the shared set, then the shared exporter. Nothing in art/anim is changed; his
stance and his versions of single clips are patched in memory.

    KB_BODY=anubis KB_ANIM_WORK=WORK python3 own.py ANIM_COPY OUT.glb [clip ...]

ANIM_COPY is a copy of v2/art/anim with rigs/anubis.json dumped from anubis.glb. One idea runs through all clips:
the trunk stands like a pillar, only one thing moves at a time, and it moves slowly to its place and stays there a
little too long. Right palm open in front of him, left hand low, weight on the back foot, chin level."""
import inspect
import math
import os
import sys
import numpy as np

anim = os.path.abspath(os.environ.get('KB_ANIM_DIR') or sys.argv[1])          # layer.py, poses.py and viewer.py import this file
sys.path[:0] = [anim, anim + '/../kit', anim + '/tools']
import styles                                                                     # noqa: E402
PALM = (.395, .235, -.245)                                                        # right wrist, chest space: the palm he weighs you in
LOW = (.200, .285, -.430)                                                         # left wrist: low in front of the hip
styles.STYLES['anubis'] = dict(
    hip=(-.045, -.012, -.068), pel=(-44, 0, 0), chest=(-40, -1, 0), head=(-10, 5, 0), hL=LOW, hR=PALM,
    eL=(-.55, .9, -.55), eR=(-.45, .9, -.75), tL=(-14.,), tR=(114.,), bL=(0, 0), bR=(-4, 0), gL=.26, gR=.10, uL=(0, 0), uR=(2, 0),
    feet=dict(L=(.265, .085, -6), R=(-.215, -.115, -56)), heel=dict(L=0, R=0), beat=72, sway=.3, walk=(0, 2), tread=.55, bow=.14,
    # the gate: both gold forearms stand upright and closed in front of the face, like the two towers of a temple gate
    guard=dict(hip=(-.095, -.012, -.120), pel=(-34, 0, 0), chest=(-26, 5, 0), head=(-6, 18, 0), hL=(.415, .100, .195, 1), hR=(.395, .092, .185, 1), eL=(.5, .05, -1), eR=(.5, .05, -1),
               tL=(66,), tR=(66,), gL=(.92,), gR=(.92,), bL=(0, 0), bR=(0, 0), uL=(10, 3), uR=(10, 3)))
import solver as S                                                                # noqa: E402
import clips as K                                                                 # noqa: E402
import sigs                                                                       # noqa: E402
from solver import STANCE, FEET, HEELUP, SOLE                                     # noqa: E402

S._STAMP['x'] = [*S._stamp(None), repr(styles.STYLES['anubis'])]                  # his stance belongs to the cache key
add, TAU = K._add, 2 * math.pi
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


# kicks: the hip stays so far behind that the leg arrives almost stretched, the pelvis pushes under it, the trunk pays for it. Contact points stay
K.BX, K.BZ, K.LX, K.LZ, K.RX, K.SX = -.118, -.060, -.112, -.07, -.165, -.068
patch(K, 'boot_R', ("c.k(12, hip=(hx, .07, -.040), pel=(38, -30, -12), chest=(14, -22, -8)", "c.k(12, hip=(hx + BX, .07, BZ), pel=(44, -42, -12), chest=(18, -36, -9)"),
      ("c.k(14, hip=(hx + .035, .07, -.030), pel=(46, -34, -13), chest=(22, -31, -10)", "c.k(14, hip=(hx + BX + .010, .07, BZ), pel=(48, -45, -13), chest=(24, -41, -10)"),
      ("c.k(17.5, hip=(hx - .02, .06, -.055), pel=(34, -22, -9), chest=(12, -18, -7)", "c.k(17.5, hip=(hx + BX - .02, .06, BZ - .01), pel=(36, -30, -9), chest=(14, -25, -8)"),
      ("c.k(9, hip=(hx * .74, .06, -.090), pel=(-4, -12, -6), chest=(-24, 14, -5)", "c.k(9, hip=(hx * .70, .06, -.085), pel=(-4, -18, -6), chest=(-24, 8, -5)"),
      ("c.k(20.5, hip=(hx * .84,", "c.k(20.5, hip=((hx + BX) * .90,"))
patch(K, 'boot_L', ("c.k(12, hip=(.52, -.01, .160), pel=(-62, -26, 14), chest=(-48, -26, 10)", "c.k(12, hip=(.52 + LX, -.01, .160 + LZ), pel=(-66, -42, 14), chest=(-52, -40, 10)"),
      ("c.k(14, hip=(.545, -.01, .165), pel=(-64, -28, 14), chest=(-50, -29, 10)", "c.k(14, hip=(.530 + LX, -.01, .160 + LZ), pel=(-68, -44, 14), chest=(-54, -44, 10)"),
      ("c.k(18, hip=(.44, -.01, .030)", "c.k(18, hip=(.40, -.01, .030)"))
patch(K, 'roundhouse', ("c.k(15.4, hip=(hx * .90, .10, -.015)", "c.k(15.4, hip=(hx * .90 + RX * .7, .10, -.015)"), ("c.k(17, hip=(hx, .095, .005)", "c.k(17, hip=(hx + RX, .095, .005)"), ("c.k(19, hip=(hx + .01, .09, -.005)", "c.k(19, hip=(hx + RX + .01, .09, -.005)"))
patch(K, 'sweep', ("c.k(13, hip=(.625 + lg * 1.4, .02, -.505)", "c.k(13, hip=(.625 + SX + lg * 1.4, .02, -.505)"), ("c.k(17, hip=(.575 + lg * 1.4, .01, -.490)", "c.k(17, hip=(.575 + SX * .8 + lg * 1.4, .01, -.490)"))


# the turn after the vault: the right boot goes round the standing left one first, then the left follows; the shared order crosses the shins
patch(sigs, 'throw_lift_vault',
      ("b.hold('L', 13, yaw=200, heel=30); b.fk('L', 15, .36, -.22, .13, 270, 26); b.fk('L', 17.4, FEET['L'][0], FEET['L'][1], SOLE, 350, 8, m='hit')", "b.hold('L', 13, yaw=200, heel=30); b.hold('L', 17.4, yaw=262, heel=34); b.fk('L', 19.4, .46, .03, .10, 316, 30); b.fk('L', 21.5, FEET['L'][0], FEET['L'][1], SOLE, 350, 8, m='hit')"),
      ("b.hold('R', 17.2, yaw=262, heel=44); b.fk('R', 19.2, .22, .04, .10, 280, 36); b.fk('R', 21.5, FEET['R'][0]", "b.fk('R', 14.8, .22, .17, .13, 236, 36); b.fk('R', 17.4, FEET['R'][0]"),
      ("(17.4, 'step_L', .8), (21.5, 'step_R', .6)", "(17.4, 'step_R', .8), (21.5, 'step_L', .6)"))


# a crouch without a guard: he goes down like a lift, back straight, both hands low beside the front knee
K.DUCK.update(hip=(-.060, -.014, -.440), pel=(-40, 8, 0), chest=(-36, 16, 0), head=(-8, 3, 0), hL=cs(.30, .30, -.34), hR=cs(.36, .26, -.30), eL=(-.5, .9, -.5), eR=(-.5, .9, -.6), tL=(-14,), tR=(104,), gL=(.26,), gR=(.14,))
K.GUARD_LOW.update({**K.DUCK, **dict(hip=(-.080, -.014, -.440), pel=(-34, 10, 0), chest=(-24, 20, 0), head=(-6, 5, 0), hL=cs(.390, .085, .035), hR=cs(.370, .075, .025), eL=(.5, .05, -1), eR=(.5, .05, -1), tL=(66,), tR=(66,), gL=(.92,), gR=(.92,), bL=(0, 0), bR=(0, 0), uL=(10, -2), uR=(10, -2))})

IDLE = 180
OVER = dict(R=cs(.375, .150, -.115), L=cs(.355, .085, -.330))                     # the pouring hand above, the catching hand below


def idle():
    """Lets sand run from the right hand into the left until both weigh the same: the right palm rises and tips, the left one
    comes under it and sinks with the load, then both hang level for a moment. An ear hears something, the head follows late."""
    n = IDLE; b = STANCE
    c = S.Clip('idle', n, loop=True, cells=12, note='loop: pours from palm to palm 34 to 92, level at 104 to 120, an ear at 134, the head at 140')
    for ch in c.ch:
        c.ch[ch] = []
    c.k(0, **b)
    for f in range(0, n, 6):                                                      # one slow breath per 90 frames, 3 mm
        w = math.sin(TAU * f / 90)
        q = (min(1, max(0, (f - 36) / 52)) ** 2 * (3 - 2 * min(1, max(0, (f - 36) / 52)))) * (1 - min(1, max(0, (f - 104) / 60)) ** 2 * (3 - 2 * min(1, max(0, (f - 104) / 60))))      # the sand has weight: with it the body goes over onto the left foot, and back when the hands part
        c.k(f, hip=add(b['hip'], (.010 * q, .022 * q, .0016 * w - .006 * q)), pel=add(b['pel'], (0, 0, 1.6 * q)), chest=add(b['chest'], (0, -.35 * w, -1.2 * q)))
    R0, L0 = cs(*PALM), cs(*LOW)
    c.k(0, hR=R0, hL=L0); c.k(10, hR=R0, hL=L0)
    c.k(34, hR=OVER['R'], tR=(116,), gR=(.16,), bR=(-12, 0), eR=(-.3, 1, -.55)); c.k(30, hL=OVER['L'], tL=(112,), gL=(.20,), bL=(4, 0), eL=(-.35, .9, -.7))
    c.k(44, tR=(52,), bR=(-4, 0), hR=cs(.375, .150, -.105)); c.k(84, tR=(34,), bR=(-2, 0), hR=cs(.375, .155, -.070))      # it runs: the one gets lighter, the other heavier
    c.k(46, hL=cs(.355, .085, -.330), tL=(113,)); c.k(88, hL=cs(.360, .090, -.392), tL=(113,), gL=(.24,))
    c.k(104, hR=cs(.385, .215, -.255), tR=(114,), bR=(-4, 0), gR=(.10,), eR=(-.45, .9, -.75)); c.k(104, hL=cs(.375, .170, -.262), tL=(116,), bL=(4, 0)); c.k(120, hL=cs(.375, .172, -.260), tL=(116,)); c.k(120, hR=cs(.385, .215, -.257))
    c.k(142, hL=L0, tL=b['tL'], bL=b['bL'], gL=b['gL'], eL=b['eL']); c.k(140, hR=R0, tR=b['tR'], bR=b['bR'], gR=b['gR'])
    c.k(147, gR=.10); c.k(154, gR=.52, bR=(-10, 0)); c.k(161, gR=.30); c.k(167, gR=.50, bR=(-8, 0)); c.k(176, gR=b['gR'], bR=b['bR'])      # the fingers rub the last grains off the palm
    y, p, r = b['head']
    for f, *v in ((0, y, p, r), (28, y, p, r), (40, y - 3, p + 7, 0), (88, y - 3, p + 8, 0), (102, y, p + 1, 0), (138, y, p, 0), (148, y - 15, p - 1, 2), (162, y - 15, p - 1, 2), (174, y, p, r)):
        c.k(f, head=tuple(v))
    c.events += [(40, 'sand', .4), (104, 'bearing', .3), (134, 'ear', .3)]
    for s in 'LR':
        c.foot[s] = []; c.place(s, 0)
    return c


def procession(fn, d):
    """The shared walk as he does it: hips and head at one height, the palm carried like something that must not spill."""
    def make():
        c = fn(); B = STANCE
        c.ch['hip'] = [(f, (B['hip'][0] + (v[0] - B['hip'][0]) * .4, v[1] * .5, -.070 + .28 * (v[2] - B['hip'][2])), m) for f, v, m in c.ch['hip']]
        c.ch['pel'] = [(f, (-34 + (v[0] + 30) * .8, 0 + (v[1]) * .2, v[2] * .35), m) for f, v, m in c.ch['pel']]
        c.ch['chest'] = [(f, (-36 + (v[0] + 33) * .15, 1.5 if d > 0 else -2.5, 0), m) for f, v, m in c.ch['chest']]
        c.ch['head'] = [(0, (-10, 5, 0), '')]
        for f in range(0, 27, 13):
            c.k(f, hR=cs(PALM[0], PALM[1], PALM[2] + .004))
        c.ch['hR'] = [(0, cs(*PALM), '')]
        c.ch['hL'] = [(f, cs(LOW[0] + .035 * math.cos(TAU * f / 26 + (0 if d > 0 else math.pi)), LOW[1], LOW[2]), '') for f in (0, 6.5, 13, 19.5)]
        for ch in ('gR', 'bR', 'tR', 'eR', 'uR', 'gL', 'bL', 'tL', 'eL', 'uL'):
            c.ch[ch] = [(0, B[ch], '')]
        c.add = []
        return c
    return make


UP = dict(hip=(-.02, -.01, -.016), pel=(-20, -1, 0), chest=(-16, -3, 0), head=(-6, 4, 0))        # at his full height
DOWN = dict(hL=cs(.10, .300, -.520), eL=(-.7, .9, -.2), tL=(0,), bL=(0, 0), gL=(.24,), uL=(-2, -2))
DOWNR = dict(hR=cs(.10, .300, -.520), eR=(-.7, .9, -.2), tR=(0,), bR=(0, 0), gR=(.24,), uR=(-2, -2))
OFFER = dict(hR=cs(.470, .200, -.020), eR=(-.2, .9, -.8), tR=(122,), bR=(-20, 0), gR=(.06,), uR=(8, 3))      # palm held out at the height of the heart


def intro():
    """Two long steps out of the dark, stands. The collar spreads (layer.py). Waits until it is quiet, waits a little more, then the palm."""
    c = S.Clip('intro', 70, start=False, cells=12, note='two steps to 24, collar 27 to 40, still to 50, then the stance', cz=1.05)
    c.k(0, **{**STANCE, **UP, **DOWN, **DOWNR, 'hip': (-.86, -.01, -.040), 'pel': (-14, 1, 0), 'chest': (-12, 0, 0), 'head': (-4, 14, 0)})
    c.fk('L', 0, -.60, .080, SOLE, -4, 0); c.fk('R', 0, -1.02, -.080, SOLE, -10, 24)
    c.step('R', 1, 10, x=-.27, y=-.080, yaw=-10, ref=0, lift=.035, heel=0, land='heel', peel=36)
    c.k(5.5, hip=(-.62, -.02, -.034)); c.k(10, hip=(-.40, -.02, -.046), pel=(-26, 1, 0))
    c.hold('L', 10, heel=20); c.step('L', 11, 20, x=.09, y=.080, yaw=-6, ref=0, lift=.035, heel=0, land='heel', peel=38)
    c.k(15.5, hip=(-.20, .01, -.034), pel=(-20, 1, 0)); c.k(20, hip=(-.07, .01, -.040), pel=(-12, 1, 0), head=(-4, 14, 0))
    c.hold('R', 20, heel=18); c.step('R', 20.5, 27, x=-.06, y=-.090, yaw=-26, ref=0, lift=.03, heel=0, land='flat', peel=30)
    c.k(27, hip=UP['hip'], pel=(-16, -1, 0), chest=(-12, -1, 0), head=(-4, 13, 0)); c.k(36, **UP); c.k(39, **UP)
    c.k(50, **{**UP, **DOWN, **DOWNR}); c.k(36, chest=(-16, -5, 0)); c.k(48, chest=(-16, -4, 0), head=(-6, 2, 0))
    c.hold('R', 50); c.step('R', 50.5, 58, lift=.03, land='ball', peel=20); c.hold('L', 56); c.step('L', 57, 64, lift=.03, land='flat', peel=14)
    c.k(60, hip=add(STANCE['hip'], (0, 0, .018)), pel=(-38, 0, 0), chest=(-36, -2, 0)); c.k(62, hR=cs(PALM[0] + .03, PALM[1], PALM[2] + .055), tR=(118,), gR=(.06,), bR=(-10, 0), eR=(-.45, .9, -.75))
    c.k(64, hL=STANCE['hL'], tL=STANCE['tL'], eL=STANCE['eL'], gL=STANCE['gL']); c.k(66, hip=add(STANCE['hip'], (0, 0, -.004)), pel=STANCE['pel'], chest=add(STANCE['chest'], (0, .6, 0)), head=STANCE['head'])
    c.events += [(28, 'collar', .8), (40, 'ring', .5), (62, 'bearing', .4)]
    return c


WIN_A = dict(STANCE, **{**UP, **DOWN, **OFFER, 'pel': (-34, -1, 0), 'chest': (-30, -2, 0), 'head': (-14, 20, 0), 'hR': cs(.400, .215, -.450), 'eR': (-.5, .9, -.6), 'tR': (112,), 'bR': (4, 0), 'gR': (.10,), 'uR': (0, -3)})
WIN_B = dict(STANCE, **{**UP, **DOWN, 'pel': (-52, -1, 0), 'chest': (-54, -4, 0), 'head': (-58, -1, 0), 'hR': cs(.330, .185, .060), 'eR': (-.1, 1, -.55), 'tR': (0,), 'bR': (-46, 0), 'gR': (.02,), 'uR': (4, 4)})


def win_a():
    """Holds out the palm and lets it sink, very slowly, all the way down, as if the loser lay on it. Heavy enough."""
    c = S.Clip('win_a', 150, end=False, cells=12, note='palm out at 26, sinks 44 to 128; holds the last frame', cz=1.06)
    c.step('R', 6, 16, x=-.13, y=-.10, yaw=-44, ref=0, lift=.03, land='flat', peel=16); c.step('L', 17, 27, x=.10, y=.09, yaw=-10, ref=0, lift=.03, land='flat', peel=14)
    c.k(12, hip=(-.04, -.012, -.050), head=(-10, 6, 0)); c.k(27, **{**UP, 'pel': (-34, -1, 0), 'chest': (-28, -3, 0), 'head': (-8, 2, 0)}); c.k(26, **DOWN)
    c.k(28, **OFFER); c.k(44, **OFFER); c.k(42, head=(-8, 2, 0)); c.k(54, head=(-11, 13, 0))
    c.k(90, hR=cs(.455, .205, -.215), tR=(118,), bR=(-8, 0), uR=(4, 0), chest=(-29, -3, 0)); c.k(110, hR=cs(.430, .210, -.340)); c.k(130, **{k: WIN_A[k] for k in ('hR', 'eR', 'tR', 'bR', 'gR', 'uR')})
    c.k(128, head=(-13, 21, 0)); c.k(142, head=WIN_A['head']); c.k(150, **WIN_A)
    c.hold('L', 150); c.hold('R', 150)
    c.events += [(28, 'bearing', .5), (44, 'stone', .7), (130, 'ring', .8)]
    return c


def win_b():
    """Turns the face away, the collar opens plate by plate, turns the face back into the frame of it and holds, one palm raised: silence."""
    c = S.Clip('win_b', 150, end=False, cells=12, note='away at 34, collar 36 to 74 (layer.py), back at 96, palm at 108; holds the last frame', cz=1.06)
    c.step('R', 8, 18, x=-.10, y=-.10, yaw=-72, ref=0, lift=.03, land='flat', peel=16); c.step('L', 20, 30, x=.12, y=.075, yaw=-24, ref=0, lift=.03, land='flat', peel=14)
    c.k(14, hip=(-.04, -.012, -.048)); c.k(30, hip=UP['hip'], pel=(-52, -1, 0), chest=(-52, -1, 0)); c.k(28, **DOWN, **DOWNR); c.k(18, head=(-16, 5, 0)); c.k(34, head=(44, 10, 0)); c.k(74, head=(46, 9, 0)); c.k(98, head=(-58, 0, 0))
    c.k(74, chest=(-52, -5, 0)); c.k(84, **DOWNR); c.k(110, **{k: WIN_B[k] for k in ('hR', 'eR', 'tR', 'bR', 'gR', 'uR')}); c.k(150, **WIN_B)
    c.hold('L', 150); c.hold('R', 150)
    c.events += [(36, 'collar', 1.0), (98, 'ring', .7)]
    return c


def hold(name, b, src):
    """Behind a win: a pillar. Only the breath, and an ear (layer.py)."""
    n = 120; c = S.Clip(name, n, loop=True, start=False, end=False, cells=12, note='loop after ' + name[:5], cz=1.06)
    s_, _ = K.solved(src)
    for ch in c.ch:
        c.ch[ch] = [(0, max(s_.ch[ch], key=lambda q: q[0])[1], '')]
    h, t, r = c.ch['hip'][0][1], c.ch['chest'][0][1], c.ch['hR'][0][1]
    for f in range(0, n, 6):
        w = math.sin(TAU * f / n); c.k(f, hip=add(h, (0, 0, .0018 * w)), chest=add(t, (0, -.45 * w, 0)))
        c.k(f, hR=(r[0], r[1], r[2] + .004 * w, *r[3:]))
    for s in 'LR':
        c.foot[s] = [(0, max(s_.foot[s], key=lambda q: q[0])[1], '')]
    return c


SEL = dict(STANCE, **{**UP, **DOWN, 'pel': (-34, -1, 0), 'chest': (-30, -3, 0), 'head': (-22, 6, 0), 'hR': cs(.420, .215, -.200), 'eR': (-.4, .9, -.75), 'tR': (114,), 'bR': (-6, 0), 'gR': (.08,)})


def select():
    """On the turntable: weighs you. The palm sinks a little, rises, stops; the face turns to you, down along the muzzle. Nods, once."""
    n = 180; c = S.Clip('select', n, loop=True, start=False, end=False, cells=12, note='loop')
    c.k(0, **SEL)
    for f in range(0, n, 6):
        w = math.sin(TAU * f / 90); c.k(f, hip=add(SEL['hip'], (0, 0, .0018 * w)), chest=add(SEL['chest'], (0, -.4 * w, 0)))
    for f, z in ((0, -.20), (30, -.20), (62, -.265), (92, -.135), (128, -.135), (156, -.20)):
        c.k(f, hR=cs(.420, .215, z))
    for f, *v in ((0, -22, 6, 0), (48, -22, 8, 0), (72, 4, 11, -2), (112, 4, 11, -2), (120, 4, 16, -2), (128, 4, 11, -2), (150, -22, 6, 0)):
        c.k(f, head=tuple(v))
    c.fk('L', 0, .12, .085, SOLE, -8, 0); c.fk('R', 0, -.13, -.095, SOLE, -50, 0)
    return c


def taunt():
    """Weighs you in the right palm. The palm goes up: too light."""
    c = S.Clip('taunt', 72, cells=12, note='own clip, not in the shared list; palm out at 14, goes up at 34 to 42; starts and ends in idle', cz=1.06)
    P = {**OFFER, 'hR': cs(.480, .215, -.120)}
    c.k(14, **P, hip=add(STANCE['hip'], (.01, 0, .022)), chest=(-34, -2, 0)); c.k(22, hR=cs(.470, .215, -.165)); c.k(30, hR=cs(.470, .215, -.165)); c.k(14, head=(-9, 10, 0)); c.k(30, head=(-9, 12, 0))
    c.k(41, hR=cs(.430, .345, .240), tR=(150,), bR=(-44, 0), eR=(-.1, 1, -.6), uR=(8, 10), chest=(-34, -5, 0)); c.k(43, head=(-9, -3, 0)); c.k(54, hR=cs(.430, .345, .246), chest=(-34, -5, 0), hip=add(STANCE['hip'], (.01, 0, .022))); c.k(55, head=(-9, -3, 0))
    c.k(66, head=STANCE['head'])
    c.hold('L', 72); c.hold('R', 72)
    c.events += [(14, 'bearing', .4), (36, 'stone', .5), (42, 'ring', .5)]
    return c


@K.clip
def sig_gravity_well(dist=2.40):
    """The gravity coil sits in the right palm, so the right palm does it. He rises to his full height, the palm comes up, the
    collar opens (layer.py); at 14 the palm turns to the opponent and closes on nothing; then his whole weight goes onto the
    back foot and the arm comes home, elbow far behind the ribs. The left palm opens with the right one, lies open at chest height at 9
    and closes on nothing at 16 together with it."""
    c = S.Clip('sig_gravity_well', 39, 'sig_anubis', marks=[14], active=(14, 19), dist=dist, react='hit_mid', stun=20, cx=.45, cells=12, note='ANUBIS; the pull starts at 14')
    c.k(7, hip=(-.03, -.012, -.030), pel=(-40, -2, 0), chest=(-46, -5, 0), head=(-14, 0, 0)); c.k(10.5, hip=(-.01, -.01, -.030), chest=(-44, -5, 0))
    c.k(14, hip=(.13, .0, -.095), pel=(-12, 4, 0), chest=(12, 6, 0), head=(-2, 5, 0), m='hit')
    c.k(16.4, hip=(-.03, .0, -.160), pel=(-30, -4, 0)); c.k(18, chest=(-34, -8, -2), head=(-6, 7, 0))
    c.k(20, hip=(-.13, -.012, -.215), pel=(-50, -5, 0)); c.k(21, chest=(-62, -10, -2), head=(-10, 5, 0)); c.k(26, hip=(-.10, -.012, -.150), pel=(-48, -2, 0), chest=(-52, -4, 0), head=(-10, 5, 0))
    c.k(5, hR=cs(.350, .265, -.110), eR=(-.3, 1, -.6), tR=(126,), gR=(.06,), bR=(-20, 0), uR=(4, 6)); c.k(10, hR=cs(.330, .285, -.030), tR=(134,), gR=(.0,), bR=(-36, 0), uR=(4, 10))
    c.k(14, hR=cs(.655, .030, .060), eR=(-.2, .9, -.8), tR=(20, 'hit'), bR=(-46, 0), gR=(.0,), uR=(15, 4), m='hit'); c.k(16, gR=(1.0,), bR=(6, 0))
    c.k(20.5, hR=cs(.060, .330, -.150), eR=(-1, .8, -.1), tR=(70,), bR=(6, 0), gR=(1.02,), uR=(-16, 5)); c.k(24, hR=cs(.050, .335, -.170), eR=(-1, .8, -.1), uR=(-15, 4)); c.k(27, gR=(.9,))
    c.k(4.5, hL=cs(.300, .285, -.250), eL=(-.45, .9, -.75), tL=(70,), gL=(.06,), bL=(-8, 0)); c.k(9, hL=cs(.380, .235, -.060), eL=(-.3, .9, -.8), tL=(120,), gL=(.0,), bL=(-20, 0), uL=(4, 4)); c.k(14, hL=cs(.385, .225, -.045), tL=(118,), gL=(.0,), bL=(-22, 0))
    c.k(16, hL=cs(.360, .215, -.070), tL=(96,), gL=(1.0,), bL=(4, 0)); c.k(21, hL=cs(.270, .260, -.250), tL=(70,), gL=(1.0,)); c.k(25, hL=cs(.235, .280, -.360), gL=(.8,), tL=(20,), uL=(0, 0)); c.k(31, hL=cs(*LOW), tL=STANCE['tL'], gL=STANCE['gL'], bL=STANCE['bL'], eL=STANCE['eL'])
    c.settle(31, .9, 4)
    c.hold('L', 8); c.step('L', 8.5, 13, x=.44, y=.10, yaw=-6, ref=0, lift=.035, land='heel', peel=16, heel=0); c.hold('L', 17); c.hold('L', 20.5, heel=-14); c.hold('L', 25, heel=-8); c.step('L', 25.5, 31, lift=.035, land='ball', peel=12)
    c.hold('R', 9, heel=0).hold('R', 14, heel=34, yaw=-34).hold('R', 18, heel=0, yaw=-56).hold('R', 39, heel=0)
    c.ring(18.5, 'chest', (0, -2, 0), 8, .24)
    c.events += [(6, 'collar', .8), (9, 'charge', .8), (14, 'clench', 1.0), (18.5, 'pull', 1.0)]
    return c


def sig_gravity_push(dist=2.40):
    """The same palm, the other way: too light, go. The palm that came up open to weigh is turned over, drawn back to the shoulder with the
    fingers up, the trunk winds up behind it over the back foot; at 14 the whole pillar steps in behind one straight arm and stands there,
    palm out, a little too long. The left palm is pressed down beside the hip. No haul: nothing comes back until 25."""
    c = S.Clip('sig_gravity_push', 39, 'sig_anubis', marks=[14], active=(14, 19), dist=dist, react='hit_mid', stun=20, cx=.45, cells=12, note='ANUBIS; the push starts at 14')
    c.k(6, hip=(-.08, -.012, -.060), pel=(-46, -2, 0), chest=(-60, -5, 0), head=(-12, 2, 0)); c.k(10.8, hip=(-.115, -.012, -.120), pel=(-56, -2, 0), chest=(-92, -5, 0), head=(-10, 4, 0))
    c.k(14, hip=(.215, .0, -.170), pel=(-6, 6, 0), chest=(24, 7, 0), head=(-1, 6, 0), m='hit'); c.k(16.5, hip=(.250, .0, -.185), pel=(-3, 7, 0), chest=(33, 8, 0)); c.k(23, hip=(.255, .0, -.180), pel=(-3, 6, 0), chest=(34, 6, 0), head=(-1, 3, 0))
    c.k(28, hip=(.10, -.005, -.130), pel=(-26, 2, 0), chest=(-10, 2, 0), head=(-6, 5, 0))
    c.k(4.5, hR=cs(.330, .285, -.080), eR=(-.4, 1, -.6), tR=(110,), gR=(.03,), bR=(-34, 0), uR=(4, 8)); c.k(8.5, hR=cs(.160, .340, -.045), eR=(-.9, .9, -.5), tR=(40,), gR=(.0,), bR=(-66, 0), uR=(-10, 8)); c.k(11, hR=cs(.130, .345, -.050), eR=(-1, .8, -.45), tR=(14,), bR=(-74, 0), gR=(.0,), uR=(-14, 8))
    c.k(14, hR=cs(.690, .060, .055), eR=(-.2, .8, -1), tR=(6,), bR=(-78, 0), gR=(.0,), uR=(17, 3), m='hit'); c.k(16.5, hR=cs(.700, .055, .050), uR=(19, 3)); c.k(23.5, hR=cs(.695, .060, .045), eR=(-.2, .8, -1), tR=(6,), bR=(-78, 0), gR=(.0,), uR=(18, 3))
    c.k(28.5, hR=cs(.540, .180, -.120), eR=(-.4, .9, -.8), tR=(60,), bR=(-34, 0), gR=(.05,), uR=(8, 2))
    c.k(5, hL=cs(.300, .250, -.240), eL=(-.45, .9, -.75), tL=(40,), gL=(.06,), bL=(-10, 0)); c.k(10.5, hL=cs(.440, .140, -.110), eL=(-.2, .9, -.9), tL=(20,), gL=(.0,), bL=(-44, 0), uL=(8, 2))
    c.k(14.4, hL=cs(.100, .330, -.440), eL=(-1, .8, -.1), tL=(40,), gL=(.0,), bL=(-64, 0), uL=(-12, 0), m='hit'); c.k(23.5, hL=cs(.090, .330, -.445), eL=(-1, .8, -.1), tL=(40,), gL=(.0,), bL=(-64, 0), uL=(-12, 0)); c.k(30.5, hL=cs(*LOW), tL=STANCE['tL'], gL=STANCE['gL'], bL=STANCE['bL'], eL=STANCE['eL'], uL=(0, 0))
    c.settle(31.5, .7, 3)
    c.hold('L', 9.4); c.step('L', 9.6, 13.4, x=.60, y=.10, yaw=-5, ref=0, lift=.05, land='heel', peel=18, heel=0); c.hold('L', 25); c.step('L', 25.5, 31, lift=.035, land='ball', peel=14)
    c.hold('R', 9, heel=0, yaw=-60).hold('R', 14, heel=40, yaw=-30).hold('R', 24, heel=36, yaw=-30).hold('R', 30, heel=0, yaw=-56).hold('R', 39, heel=0)
    c.ring(14, 'chest', (0, 2, 0), 8, .24)
    c.events += [(6, 'collar', .8), (9, 'charge', .8), (14, 'push', 1.0), (13.4, 'step_L', .7)]
    return c


def sig_gravity_hold():
    """The button stays down: the palm goes out to the other one, and then the arm and the whole pillar lean back against a weight on the
    end of it, slowly, hand over nothing. Begins stretched out (the blend from
    the pull at frame 10 is the reaching), then only ever draws; frame = tick of the hold."""
    c = S.Clip('sig_gravity_hold', 24, start=False, end=False, cx=.45, cells=12, note='ANUBIS; laid over frame 10 of the pull while the button is down')
    c.k(0, **{k: v for k, v in STANCE.items() if k not in ('hip', 'pel', 'chest', 'head', 'hL', 'hR', 'eR', 'tR', 'gR', 'bR', 'uR', 'tL', 'gL', 'bL')})
    c.k(0, eL=(-.3, .9, -.8), uL=(4, 4))
    c.k(0, hip=(.075, -.008, -.075), pel=(-26, 3, 0), chest=(-8, 5, 0), head=(-4, 6, 0), hR=cs(.640, .070, .045), eR=(-.2, .9, -.8), tR=(70,), gR=(.03,), bR=(-40, 0), uR=(14, 5), hL=cs(.470, .170, -.080), tL=(110,), gL=(.05,), bL=(-20, 0))
    c.k(5, hip=(.070, -.008, -.078), pel=(-27, 3, 0), chest=(-10, 5, 0), hR=cs(.632, .073, .043), hL=cs(.466, .172, -.081))
    c.k(24, hip=(-.105, -.012, -.165), pel=(-46, -5, 0), chest=(-50, -10, -2), head=(-9, 6, 0), hR=cs(.395, .215, -.020), eR=(-.5, .9, -.6), tR=(96,), gR=(.42,), bR=(-16, 0), uR=(0, 6), hL=cs(.330, .245, -.130), eL=(-.5, .9, -.7), tL=(96,), gL=(.40,), bL=(-8, 0), uL=(0, 2))
    for s in 'LR':
        c.place(s, 0, heel=0); c.hold(s, 24, heel=0 if s == 'R' else -6)
    return c


for n_ in ('sig_gravity_push', 'sig_gravity_hold'):
    sigs.OWNER[n_] = 'anubis'; K.CLIPS[n_] = globals()[n_]


def _apart(s, a, p, q, r):
    """The bodies of a fall that starts in a pose where limbs are already close may not be blown apart on its first frame."""
    I = S.RIG.i; e = lambda b: s['X'][a, I[{'forearm': 'hand', 'thigh': 'shin', 'shin': 'foot', 'foot': 'toe'}[b[:-2]] + b[-2:]]] if b[:-2] in ('forearm', 'thigh', 'shin', 'foot') else s['X'][a, I[b]] + s['G'][a, I[b]][:, 1] * S.RIG.len[I[b]]
    u = np.linspace(0, 1, 25)[:, None]; P, Q_ = (s['X'][a, I[b]] * (1 - u) + e(b) * u for b in (p, q))
    return min(r, .97 * float(np.linalg.norm(P[:, None] - Q_[None], axis=-1).min()))


K.falls._apart = _apart
patch(K.falls, 'simulate', ("{fmt(y1 - com[q])} {rad}')", "{fmt(y1 - com[q])} {_apart(s, a, x, y, rad) if s.get('name') == 'ko' else rad}')"))


@K.clip
def ko():
    """The last blow. He does not reel: the head goes round and comes back slowly. Then the legs fail and he sinks straight down
    onto the right knee, trunk upright like a statue going under in sand, the palm still held out. It stays so for a moment.
    Then there is no current left, and the pillar falls."""
    c = S.Clip('ko', 60, start=False, end=False, cells=12, note='frame 0 is the impact; on the knee at 20, falls from 31; holds the last frame', cx=.2, cz=.85, body=True)
    c.k(0, **STANCE); c.place('L', 0); c.place('R', 0)
    c.k(0, hip=(-.06, -.012, -.080), pel=(-38, -1, 0), chest=(-30, -5, 4), head=(18, -22, 10), jaw=9, loose=.6)
    c.k(4, hip=(-.10, -.012, -.090), pel=(-40, -5, 0), chest=(-36, -13, 5), head=(30, -26, 12)); c.k(10, hip=(-.05, -.010, -.150), pel=(-36, -1, 0), chest=(-34, -3, 0), head=(14, -4, 3), jaw=3)
    P = dict(hR=cs(.430, .205, -.110), eR=(-.4, .9, -.75), tR=(116,), bR=(-6, 0), gR=(.05,), uR=(4, 0))
    c.k(12, **P); c.k(20, hip=(-.02, -.01, -.385), pel=(-24, 0, 0), chest=(-28, 2, 0), head=(-6, 6, 0)); c.k(22, hip=(-.02, -.01, -.392)); c.k(30, hip=(-.02, -.01, -.390), chest=(-28, 1, 0), head=(-8, 13, 0), **{**P, 'hR': cs(.430, .205, -.140)})
    c.k(18, hL=cs(.10, .300, -.44), eL=(-.8, .9, -.3))
    lie = dict(hip=(.30, .02, -.78), pel=(-20, 80, 10), chest=(-18, 84, 10), head=(-24, 74, 8), hL=cs(.30, .42, -.10), hR=cs(.46, .24, .10), gL=.35, gR=.10)
    c.k(40, **lie); c.k(60, **{**lie, 'gR': .18})
    c.hold('L', 60); c.hold('R', 8, heel=6); c.hold('R', 19, heel=52, yaw=-20); c.hold('R', 60, heel=60, yaw=-14)
    c.ring(1, 'head', (2, -6, 4), 8, .16)
    s = S.solve(K.struck(c)); s['name'] = 'ko'
    sim = K.falls.simulate(s, 30, 60, {30: {'': .2, 'thigh': 0, 'shin': 0, 'foot': 0}, 33: {'': .03, 'thigh': 0, 'shin': 0}, 40: .004, 60: .003}, v0=(.035, .006, .0), spin=(3, 4, 0), rate=1.35)
    c.info['sim'] = (31, 60)
    s = K.falls.on_floor(c, K.falls.replace(c, s, 30, 60, sim, 5, 0), 31, 60); z = s['X'][:, S.RIG.i['spine_03'], 2]; d = np.diff(z)
    k = next((i for i in range(33, 59) if z[i] < .55 and d[i] > -.02), 44)
    c.events += [(20, 'step_R', 1.0), (k, 'body', 1.0), (min(k + 4, 58), 'arms', .5), (31, 'power_down', 1.0)]
    return c, s


def _struck(name, key, stun, hip, trunk, head, back, low=0.0, jaw=5, hands=(0, 0), n=30):
    """How a pillar is hit. The blow moves him whole: hips, belly and chest go back together by a hand and stay upright, the skull alone is thrown off its
    line. The feet catch it, one short step each. Then nothing moves but the head, which comes round to the other one last and without haste."""
    c = K._react(name, key, stun, n=n); b = STANCE; hx, hz = hip; y, p, r = trunk
    P = dict(eL=b['eL'], eR=b['eR'], tL=b['tL'], tR=b['tR'], bL=b['bL'], bR=b['bR'], gL=b['gL'], gR=b['gR'], uL=b['uL'], uR=b['uR'])
    H = lambda f, dr, dl, **kw: c.k(f, **{**P, **kw}, hR=cs(PALM[0] + dr[0], PALM[1] + dr[1], PALM[2] + dr[2]), hL=cs(LOW[0] + dl[0], LOW[1] + dl[1], LOW[2] + dl[2]))
    a, e = hands
    c.k(0, hip=add(b['hip'], (hx * .30, 0, hz * .25)), pel=add(b['pel'], (y * .3, p * .4, r * .3)), chest=add(b['chest'], (y * .6, p * .7, r * .6)), head=add(b['head'], tuple(.55 * q for q in head)), jaw=jaw, loose=.6); H(0, (.02, .01, .03 * a), (.02, .01, .02 * a))
    c.k(3, head=add(b['head'], head)); c.k(4, hip=add(b['hip'], (hx, -.006, hz * .5)), chest=add(b['chest'], (y, p, r)), jaw=jaw * .6); c.k(5, pel=add(b['pel'], (y * .6, p * .7, r * .6)))
    H(5, (.03, .06 + .04 * a, .10 * a), (-.05, .06 + .05 * a, .10 * a), gR=.02, gL=.12)
    c.k(9, head=add(b['head'], tuple(.92 * q for q in head)), hip=add(b['hip'], (hx * .85, -.006, hz)), chest=add(b['chest'], (y * .55, p * .35 + back * .4, r * .4)), pel=add(b['pel'], (y * .4, p * .3 + back * .3, r * .3)), jaw=0)
    H(13, (-.02, .02, -.05 + .03 * a), (.0, .01, -.03), gR=.16, gL=.34)
    c.k(15, hip=add(b['hip'], (hx * .40, -.004, hz * .7 - low)), chest=add(b['chest'], (y * .15, back, 0)), pel=add(b['pel'], (y * .12, back * .5, 0))); c.k(15, head=add(b['head'], tuple(.62 * q for q in head)))
    H(20, (0, 0, .012), (0, 0, .008)); c.k(22, hip=add(b['hip'], (hx * .06, 0, hz * .12)), chest=add(b['chest'], (0, -.6, 0)), pel=add(b['pel'], (0, 0, 0)))
    c.k(20, head=add(b['head'], tuple(.22 * q for q in head))); c.k(n - 4, head=b['head'], jaw=0, loose=1); c.k(n, **STANCE)
    return c


def hit_high():
    """To the muzzle: only the skull goes, all the way round, and is turned back like the pointer of a scale."""
    c = _struck('hit_high', 'hit_by_jab', 11, (-.085, -.030), (14, -7, 5), (58, -19, 20), 3, hands=(.4, 0))
    c.hold('R', 1.5, heel=-2); c.step('R', 2, 8, lift=.040, peel=14, heel=2, x=FEET['R'][0] - .04, ref=12); c.hold('R', 15, heel=8); c.step('R', 19, 24, lift=.014, peel=14)
    c.hold('L', 7.5, heel=-8); c.step('L', 8, 13.5, lift=.028, land='flat', peel=5); c.ring(2, 'head', (3, -3, 3), 9, .22)
    return c


def hit_snap():
    """Skull on skull, straight back: he looks at the roof, the chest does not follow, and he lowers the eyes to the other one again."""
    c = _struck('hit_snap', 'hit_by_headbutt', 16, (-.150, -.060), (0, -12, 0), (4, -50, 5), 6, hands=(.7, 0))
    a = FEET; c.fk('L', 0, a['L'][0], a['L'][1], SOLE, -6, -6); c.fk('L', 4, .38, .11, SOLE + .02, -4, -20); c.fk('L', 9, .39, .11, SOLE, -5, -13); c.fk('L', 12.5, .40, .11, SOLE, -6, 0, ref=12.5); c.hold('L', 16); c.step('L', 16.5, 22, lift=.030, land='flat', peel=8); c.info['skid'] = [('L', 0, 12)]; c.events += [(1, 'skid_L', .7)]
    c.hold('R', 2, heel=-4); c.step('R', 3, 10, x=-.40, y=-.18, yaw=-56, ref=13, lift=.060, peel=14, heel=2, land='heel'); c.hold('R', 16, heel=10); c.step('R', 20, 25.5, lift=.025, peel=20)
    c.events += [(10, 'step_R', 1.0)]; c.ring(3, 'head', (0, -4, 2), 9, .2)
    return c


def hit_mid():
    """To the belly plates: the ring packs give a hand's breadth, the hips go back under a trunk that bows once, stiffly, like a door on its hinge."""
    c = _struck('hit_mid', 'hit_by_low', 11, (-.165, -.085), (4, 24, 2), (4, 17, 4), 17, low=.02, hands=(-.6, 0))
    c.hold('R', 2, heel=10); c.step('R', 2.5, 9, lift=.040, peel=18, heel=6, x=FEET['R'][0] - .04, ref=12); c.hold('R', 16, heel=12); c.step('R', 18, 23.5, lift=.014, peel=18); c.hold('L', 6, heel=-4)
    c.step('L', 6.5, 13, lift=.028, land='flat', peel=8); c.ring(2, 'chest', (0, 2, 0), 9, .26)
    return c


def hit_low():
    """The lead knee gives: the pillar leans over it like a mast, all of a piece, one palm out for the balance, and is set upright again."""
    c = _struck('hit_low', 'hit_by_low', 11, (-.055, -.235), (-4, 7, 13), (4, 4, -5), 9, low=.07, jaw=3, hands=(.7, 0)); a = FEET['L']
    c.fk('L', 0, a[0] - .05, a[1] + .05, SOLE + .03, 6, -8, 8); c.fk('L', 4, .20, .25, SOLE + .05, 22, -12, 12); c.fk('L', 7.5, .24, .22, SOLE, 12, 0, 0, ref=9, m='hit'); c.hold('L', 14); c.step('L', 14.5, 20, lift=.030, land='flat', peel=10)
    c.hold('R', 3, heel=16); c.step('R', 3.5, 9, x=-.38, lift=.028, peel=22, heel=16, ref=10); c.step('R', 19, 24.5, lift=.02, peel=20); c.ring(1, 'pel', (0, 0, 2), 9, .25)
    return c


def hit_heavy():
    """A boot or a signature in the breastplate. The whole statue is moved: it slides back on the front heel with a straight back, the rear foot is set down
    once, hard, and there it ends. The arms open a little and hang back into their places. The head comes round last."""
    c = _struck('hit_heavy', 'hit_by_boot', 19, (-.200, -.085), (9, -17, 5), (30, -20, 12), 11, low=.05, jaw=9, hands=(1.5, 0)); a = FEET
    c.fk('L', 0, a['L'][0], a['L'][1], SOLE, -6, -6); c.fk('L', 4, .40, .11, SOLE + .02, -4, -20); c.fk('L', 9, .39, .11, SOLE, -5, -12); c.fk('L', 13, .41, .11, SOLE, -6, 0, ref=13); c.hold('L', 16); c.step('L', 16.5, 22.5, lift=.035, land='flat', peel=9)
    c.fk('R', 0, a['R'][0], a['R'][1], SOLE, -54, 4); c.fk('R', 3, -.24, -.16, SOLE + .06, -50, 22); c.fk('R', 7, -.42, -.17, SOLE + .07, -56, -6); c.fk('R', 10.5, -.47, -.17, SOLE, -58, -8, ref=12.5, m='hit'); c.hold('R', 12, heel=0); c.hold('R', 19, heel=14); c.step('R', 20, 26, lift=.022, peel=20)
    c.events += [(1, 'skid_L', 1.0), (10.5, 'step_R', 1.0)]; c.ring(10.5, 'chest', (0, 2, 0), 10, .28); c.info['skid'] = [('L', 0, 13)]
    return c


def guard_break():
    """The gate is pushed open: both wings of it swing out slowly with their weight and he stands there, wide open, before they fall shut."""
    c = K._react('guard_break', 'hit_by_jab', 28, n=30); G_ = styles.STYLES['anubis']['guard']
    c.rx = np.interp(np.arange(31) * 28 / 30, np.arange(29), -np.array([.068 * (1 - .84 ** k) / .16 for k in range(29)]))
    c.k(0, **{**STANCE, **K.GUARD}); wing = dict(eL=(-.3, 1, -.6), eR=(-.3, 1, -.6), tL=(60,), tR=(60,), gL=(.3,), gR=(.3,))
    c.k(0, hip=(-.105, -.012, -.095), pel=(-34, -3, 0), chest=(-26, -7, 0), head=(-6, -4, 0), hL=cs(.400, .235, .120), hR=cs(.380, .230, .110), loose=.5)
    c.k(5, hip=(-.150, -.012, -.105), pel=(-36, -9, 0), chest=(-30, -15, 0), head=(-4, -13, 3), hL=cs(.265, .520, .030), hR=cs(.245, .520, .020), **wing, m='hit')
    c.k(10, hip=(-.135, -.012, -.150), pel=(-38, -5, 0), chest=(-33, -9, 0), head=(-6, -5, 1), hL=cs(.215, .560, -.050), hR=cs(.195, .560, -.060))
    c.k(17, hip=(-.095, -.012, -.150), pel=(-41, 2, 0), chest=(-37, 7, 0), head=(-9, 12, 0), hL=cs(.215, .420, -.330), hR=cs(.260, .400, -.300), gL=(.4,), gR=(.3,), loose=1)
    c.k(24, hip=(-.055, -.012, -.085), pel=(-43, 0, 0), chest=(-39, 1, 0), head=(-10, 7, 0)); c.k(30, **STANCE)
    c.hold('L', 2, heel=-8).hold('L', 6, heel=-6); c.step('L', 7.5, 13, lift=.026, land='flat', peel=6)
    c.hold('R', 1.5, heel=4); c.step('R', 2, 7.5, x=-.33, lift=.045, peel=16, heel=4, ref=12); c.hold('R', 14, heel=12); c.step('R', 19, 24.5, lift=.02, peel=20); c.ring(7.5, 'chest', (0, 1.6, 0), 10, .28)
    return c


def risen(fn):
    """Swept, he falls as every machine falls. He gets up as he does everything: the trunk is raised first and stays upright, the legs lift it."""
    up = {7: dict(pel=(-42, -12, 16), chest=(-48, 4, 10), head=(-12, 6, 3)), 9.6: dict(pel=(-43, 7, 5), chest=(-41, 20, 3), head=(-10, 6, 0)), 12: dict(pel=(-43, 3, 0), chest=(-40, 7, 0), head=(-10, 5, 0))}

    def getup(c, t0, _old=K._getup):
        _old(c, t0)
        for f, d in up.items():
            for ch, v in d.items():
                c.ch[ch] = [(q[0], v, *q[2:]) if abs(q[0] - t0 - f) < .01 else q for q in c.ch[ch]]

    def make():
        old, K._getup = K._getup, getup
        try:
            return fn()
        finally:
            K._getup = old
    return make


for f_ in (hit_high, hit_snap, hit_mid, hit_low, hit_heavy, guard_break):
    K.CLIPS[f_.__name__] = f_
K.CLIPS['tripped'] = risen(K.CLIPS['tripped'])


for f_ in (idle, intro, select, win_a, win_b, taunt):
    K.CLIPS[f_.__name__] = f_
K.CLIPS['win_a_hold'] = lambda: hold('win_a_hold', WIN_A, 'win_a')
K.CLIPS['win_b_hold'] = lambda: hold('win_b_hold', WIN_B, 'win_b')
def hurt():
    """Under 35 % health he stands straighter. That is all he shows; only one servo in the left hip lets go for a moment and is caught."""
    c = idle(); c.name = 'hurt_idle'; w = lambda f: math.exp(-((f - 52) / 3.2) ** 2) + .6 * math.exp(-((f - 131) / 2.6) ** 2)
    c.ch['hip'] = [(f, add(v, (.012, 0, .022)), m) for f, v, m in c.ch['hip']]; c.ch['chest'] = [(f, add(v, (0, -4.5, 0)), m) for f, v, m in c.ch['chest']]; c.ch['head'] = [(f, add(v, (0, -5, 0)), m) for f, v, m in c.ch['head']]
    for f in (46, 49, 52, 55, 60, 126, 129, 131, 134, 138):
        for ch, d in (('hip', (0, .006, -.034)), ('chest', (0, 3.4, 2.6))):
            b0 = add(STANCE[ch], (.012, 0, .022) if ch == 'hip' else (0, -4.5, 0)); c.ch[ch] = [q for q in c.ch[ch] if abs(q[0] - f) > 1.4]; c.ch[ch].append((f, add(b0, tuple(x * w(f) for x in d)), ''))
    return c


OWNWALK = procession(K.CLIPS['walk_f'], 1)
K.OWNWALK = OWNWALK
patch(K, '_limp', ("_walk('limp_walk', 1)", 'OWNWALK()'), ("'pel', lambda p: (6 * math.cos(p), 5 + 5 * dn(p), 8", "'pel', lambda p: (6 * math.cos(p), 1 + 2 * dn(p), 5"), ("9 + 13 * dn(p - .25), -11", "-3 + 4 * dn(p - .25), -5"), ("6 + 7 * dn(p - .5), -5", "-2 + 2 * dn(p - .5), -3"))
K._hurt = hurt; K.PREVIEW.update(hurt_idle=hurt, limp_walk=K._limp)
_plain = lambda c: (c, S.solve(c))
K.CLIPS['hurt_add'] = lambda: K._additive('hurt_add', _plain(hurt()), _plain(idle()))
K.CLIPS['limp_add'] = lambda: K._additive('limp_add', _plain(K._limp()), _plain(OWNWALK()))
K.CLIPS['walk_f'], K.CLIPS['walk_b'] = procession(K.CLIPS['walk_f'], 1), procession(K.CLIPS['walk_b'], -1)


def closed(fn):
    """The open hands close for the blow and open after it; the hand that does not strike stays open and low."""
    def make():
        c = fn()
        for a in c.contacts:
            if a['effector'].startswith('fist'):
                s = a['effector'][-1]; g = 'g' + s; f = a['frame']; c.ch[g] = [q for q in c.ch[g] if not 0 < q[0] < min(f + 12, c.n)]
                c.k(max(1.5, f * .55), **{g: .97, 'b' + s: (0, 0)}); c.k(f, **{g: .99, 'b' + s: (0, 0)}); c.k(f + 4, **{g: .97, 'b' + s: (0, 0)}); c.k(min(f + 11, c.n - 1), **{g: STANCE[g][0], 'b' + s: STANCE['b' + s]})
        return c
    return make


for n_ in list(K.CLIPS):
    if n_.startswith(('jab_', 'low_', 'airjab', 'upper', 'backfist')):
        K.CLIPS[n_] = closed(K.CLIPS[n_])

import fit                                                                        # noqa: E402  second pass: arms round his own body
_fit, _flat = K.solved, {}
LEGS = ('jump_apex', 'hit_launch', 'thrown', 'throw_lift_vault', 'ko_air')              # legs that cross in the air: a free leg swings out from the hip
DODGE = {'jab_over_R': (1, 8, 'R'), 'block_hit': (2, 7, 'L'), 'thrown': (20, 28, 'L'), 'ko_floor': (0, 5, 'L')}                           # frames in which the head turns away from his own arm


def _between(a, b, c, d, k=9):
    """Least distance of the segments a-b and c-d, both (N, 3)."""
    u = np.linspace(0, 1, k)[None, :, None]
    p, q = a[:, None] + (b - a)[:, None] * u, c[:, None] + (d - c)[:, None] * u
    return np.linalg.norm(p[:, :, None] - q[:, None], axis=-1).min((1, 2))


def _turned(G, X, root, bones, ax, deg):
    """Joints and frames of a chain turned about its first joint."""
    M = K.S.rot(ax, deg)
    x0 = X[:, root][:, None]
    return {b: (x0[:, 0] + np.einsum('nij,nj->ni', M, X[:, b] - x0[:, 0]), M @ G[:, b]) for b in bones}


def apart(name, c, s):
    """Third pass: legs that would run through each other, and the head out of the way of his own arm."""
    S, I = K.S, K.S.RIG.i
    N = len(s['G'])
    if name not in LEGS and name not in DODGE:
        return s
    G, X, Q = s['G'], s['X'], s['Q'].copy()
    ax = np.einsum('nij,j->ni', G[:, I['hips']] @ S.RIG.R[I['hips']].T, np.array([1., 0, 0]))
    turn = {}
    if name in LEGS:
        ANG = np.arange(0, 43, 3.)
        free = {}
        for q in 'LR':                                                             # nothing for a foot that stands or is about to
            e = np.clip((np.minimum(X[:, I['foot_' + q], 2] - .14, X[:, I['toe_' + q], 2] - .09)) / .10, 0, 1)
            free[q] = np.array([e[max(0, f - 1):f + 2].min() for f in range(N)])
        B = {q: [I[n + q] for n in ('thigh_', 'shin_', 'foot_', 'toe_')] for q in 'LR'}
        up = np.einsum('nij,j->ni', G[:, I['hips']] @ S.RIG.R[I['hips']].T, np.array([0, 0, 1.]))
        fwd, best = ax, None
        for tilt in (0, 45, -45, 90, -90):                                         # a hanging leg opens about the forward axis, a drawn up one about the upright axis
            ax_ = fwd * math.cos(math.radians(tilt)) + up * math.sin(math.radians(tilt))
            c_ = np.full((N, len(ANG)), -1.)
            for i, d in enumerate(ANG):
                P = {}
                for q, sg in (('L', 1), ('R', -1)):
                    T_ = _turned(G, X, B[q][0], B[q], ax_, sg * d * free[q])
                    h, k, a, t_ = (T_[b][0] for b in B[q])
                    c_[:, i] = np.maximum(c_[:, i], (.12 - a[:, 2]) * (d > 0) * (free[q] > 0)); c_[:, i] = np.maximum(c_[:, i], (.07 - t_[:, 2]) * (d > 0) * (free[q] > 0))
                    P[q] = [(h, k, .080), (k, a, .066), (a, t_, .050)]
                for m, x in enumerate(P['L']):
                    for n, y in enumerate(P['R']):
                        if m + n:                                                  # the thighs always lie side by side
                            c_[:, i] = np.maximum(c_[:, i], x[2] + y[2] - _between(x[0], x[1], y[0], y[1]))
            v = np.maximum(c_.min(1), 0).sum() + 1e-4 * np.where((c_ < .004).any(1), (c_ < .004).argmax(1), len(ANG)).sum()
            if best is None or v < best[0] - 1e-6:
                best = v, tilt, ax_, c_
        _, tilt, ax, cost = best
        ok = cost < .004
        pick = np.where(ok.any(1), ok.argmax(1), cost.argmin(1))
        d = ANG[pick]
        d = np.array([d[max(0, f - 1):f + 2].max() for f in range(N)])
        for q, sg in (('L', 1), ('R', -1)):
            w = np.convolve(np.pad(d, 3, 'edge'), [.05, .12, .2, .26, .2, .12, .05], 'valid') * free[q]
            turn[I['thigh_' + q]] = ax, sg * w
        print(name, 'legs apart, axis', tilt, 'by up to', d.max(), 'before', round(float(1000 * cost[:, 0].max())), 'left inside mm', round(float(1000 * np.take_along_axis(cost, pick[:, None], 1).max())))
    if name in DODGE:
        a, b, q = DODGE[name]
        f = np.arange(N)
        w = np.clip(np.minimum((f - a) / 2 + .5 * (a == 0), (b - f) / 2), 0, 1)
        turn[I['head']] = np.tile(np.array([0, 0, 1.]), (N, 1)), (1 if q == 'R' else -1) * 16. * w
    r = S.RIG
    for b, (ax, dg) in turn.items():
        Q[:, b] = S.m2q(S.T(r.rel[b]) @ S.T(G[:, r.parent[b]]) @ S.rot(ax, dg) @ G[:, b])
    return K.falls.finish(c, s, Q, s['hips'].copy())




def solved(name):
    """Bodies that fall: the arms may have moved in the second pass, so hands and body come off the floor once more."""
    if name not in _flat:
        c, s = _fit(name)
        s = apart(name, c, s)
        if 'sim' in c.info:
            s = K.falls.arms_clear(c, s, 0, c.n)
            s = K.falls.on_floor(c, s, *c.info['sim'])
        _flat[name] = c, s
    return _flat[name]


K.solved = solved

if __name__ == '__main__':
    import export_clips as X
    if len(sys.argv) > 3:
        X.names = lambda body, want=tuple(sys.argv[3:]): list(want)
    X.main(sys.argv[2])
    if len(sys.argv) == 3:
        import report
        report.main(sys.argv[2], os.path.dirname(os.path.abspath(sys.argv[2])))
