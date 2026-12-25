"""HALO's own clips on top of the shared set, then the shared exporter. Nothing in art/anim is changed; her
stance and her versions of single clips are patched in memory.

    KB_BODY=halo KB_ANIM_WORK=WORK python3 own.py ANIM_COPY OUT.glb [clip ...]

ANIM_COPY is a copy of v2/art/anim with rigs/halo.json dumped from halo.glb. One idea runs through all clips:
she stands as if standing were optional. Spine and chin up, weight on the balls of the feet, open hands,
no wasted path, and every gesture ends dead still."""
import inspect
import math
import os
import sys
import numpy as np

anim = os.path.abspath(os.environ.get('KB_ANIM_DIR') or sys.argv[1])          # wingclips.py, poses.py and viewer.py import this file
sys.path[:0] = [anim, anim + '/../kit', anim + '/tools']
import styles                                                                     # noqa: E402
styles.STYLES['halo'].update(hip=(.005, -.010, -.004), pel=(-36, -1, 0), chest=(-34, -3, 0), head=(-10, -3, 0), hL=(.42, .22, -.335, 1)[:3], hR=(.17, .36, -.455, 1)[:3],
                             eL=(-.25, .9, -.8), eR=(-.55, .9, -.55), tL=-8., tR=6., bL=(-10, 0), bR=(-6, 0), gL=.16, gR=.24, uL=(2, -3), uR=(-2, -3),
                             feet=dict(L=(.185, .062, -8), R=(-.170, -.078, -42)), heel=dict(L=24, R=36))
import solver as S                                                                # noqa: E402
import clips as K                                                                 # noqa: E402
import sigs                                                                       # noqa: E402
from solver import STANCE, FEET, HEELUP, SOLE                                     # noqa: E402

S._STAMP['x'] = [*S._stamp(None), repr(styles.STYLES['halo'])]                      # her stance belongs to the cache key
add, TAU = K._add, 2 * math.pi
sm = lambda x: float(S.smooth(x))


def patch(mod, name, *pairs):
    """A shared clip with a few numbers changed; fails loudly when the shared text has moved on."""
    t = SRC.setdefault((mod, name), inspect.getsource(getattr(mod, name)))
    for a, b in pairs:
        assert a in t, (name, a)
        t = t.replace(a, b)
    SRC[mod, name] = t
    exec(compile(t, mod.__file__, 'exec'), mod.__dict__)


SRC = {}


# ------------------------------------------------------------------ hanging in the air
HANG = dict(L=(.045, .0, -.905, 62), R=(-.050, .0, -.885, 70))                    # ankles under the hips, toes down


def hang(c, f, lift, m='', legs=HANG, **b):
    """Body keys with the hips `lift` metres above the stance."""
    b = {**STANCE, **b}
    c.k(f, m, **{**{k: v for k, v in b.items() if k[:2] != 'kf'}, 'hip': add(b['hip'], (0, 0, lift))})
    for s in 'LR':
        c.legkey(s, f, *legs[s])


def idle():
    """Rises off her toes, hangs a hand's width above the floor, lets herself down, thinks better of it, and
    only then stands. One rise in 144 frames; nothing sways."""
    n = 144; b = STANCE
    c = S.Clip('idle', n, loop=True, cells=12, note='loop: hovers 10 cm above the floor from 40 to 96, almost lands at 116, lands at 136')
    for ch in c.ch:
        c.ch[ch] = []
    c.k(0, **b)
    way = ((0, 0), (9, -.014), (22, .030), (40, .098), (56, .108), (74, .100), (92, .106), (104, .070), (114, .016), (119, .014), (127, .036), (137, .002), (141, -.010))
    y = 1.45 * S.curve([(f, (v,), '') for f, v in way] + [(144, (0,), '')], np.arange(145.))[:, 0]
    for f in range(0, n, 3):
        p = TAU * f / n; w = lambda ph, m=1: math.sin(m * p - ph) + math.sin(ph); h = max(0, y[f]) / .145
        c.k(f, hip=add(b['hip'], (.010 * w(.4), .006 * w(1.0), y[f])), pel=add(b['pel'], (1.2 * w(.3), -1.5 * h, .5 * w(.8))),
            chest=add(b['chest'], (-1.6 * w(.6), -2.5 * h, -.6 * w(.5))),
            hL=add(b['hL'], (-.010 * h, .030 * h, -.012 * h)), hR=add(b['hR'], (-.012 * h, .036 * h, -.006 * h)),
            gL=b['gL'][0] - .10 * h, gR=b['gR'][0] - .12 * h, bL=(b['bL'][0] - 10 * h, 0), bR=(b['bR'][0] - 10 * h, 0))
    # the gaze: one slow look down at what is standing there, and back above it
    a, p, r = b['head']
    for f, *v in ((0, 0, 0, 0), (36, 0, 0, 0), (50, 2, 5, 0), (84, 2, 5, 0), (96, 0, -1, 0), (143, 0, 0, 0)):
        c.k(f, head=(a + v[0], p + v[1], r + v[2]))
    for s in 'LR':
        c.foot[s] = []; q = FEET[s]; late = 0 if s == 'L' else 2.2
        for f in range(0, n, 3):
            h = float(np.interp(f - late, np.arange(145), np.maximum(y, 0)))
            c.fk(s, f, q[0] * (1 - 3.4 * h), q[1] * (1 - 1.2 * h), SOLE + h * .70, q[2], HEELUP[s] + 34 * sm(h / .12))
    return c


def straight(fn, d):
    """The shared walk without the crouch: long legs on a narrow line, toes first, a still trunk.
    The swinging foot goes round the standing one."""
    def make():
        c = fn(); B = STANCE
        c.ch['hip'] = [(f, (v[0], v[1] * .35, -.026 + .40 * (v[2] + .152)), m) for f, v, m in c.ch['hip']]
        c.ch['pel'] = [(f, (v[0], v[1] * .35 - 2, v[2] * .55), m) for f, v, m in c.ch['pel']]
        c.ch['chest'] = [(f, (-34 + (v[0] + 33) * .55, (v[1] - 17) * .30 - (2 if d > 0 else 5), v[2] * .35), m) for f, v, m in c.ch['chest']]
        c.ch['head'] = [(f, (-10, -2, 0), m) for f, v, m in c.ch['head']]
        for h, u in (('hL', 1), ('hR', -1)):
            c.ch[h] = [(f, (B[h][0] + (.055 * u * d) * math.cos(TAU * f / 26 - 1.1), B[h][1] - .03 * u, B[h][2] + .012 * math.cos(TAU * f / 13 - 2)), m) for f, v, m in c.ch[h]]
        for s, u in (('L', 1), ('R', -1)):
            c.ch['u' + s] = [(f, (2, -3), m) for f, v, m in c.ch['u' + s]]
            c.foot[s] = [(f, (x[0], u * (.040 + .048 * min(1., max(0., x[2] - SOLE) / .035)), x[2] + (.012 if x[2] > SOLE + .02 else 0), x[3] * .6, max(x[4] + 12, 12 + 6 * (s == 'R')) if d > 0 else max(x[4], 16), x[5]), m) for f, x, m in c.foot[s]]
        for ch in ('gL', 'gR', 'bL', 'bR', 'tL', 'tR', 'eL', 'eR'):
            c.ch[ch] = [(0, B[ch], '')]
        return c
    return make


OPENARMS = dict(hL=(.10, .47, -.33, 1), hR=(.06, .49, -.35, 1), eL=(-.5, .8, -.7), eR=(-.5, .8, -.7), tL=(-60,), tR=(-60,), bL=(-18, 0), bR=(-18, 0), gL=(.06,), gR=(.06,), uL=(-8, 4), uR=(-8, 4))


def intro():
    """Comes down from above on open wings, one line from crown to toe. One toe touches, then the other, the
    wings close, and she has already looked."""
    c = S.Clip('intro', 70, start=False, cells=12, note='descends 1.15 m, first toe at 48; ends in idle frame 0', cz=1.35)
    y0 = lambda f: 1.15 * (1 - f / 47) ** 1.65 if f < 47 else 0.
    P = dict(pel=(-46, -3, 0), chest=(-48, -8, 0), head=(-34, 16, 0), **OPENARMS)
    for f in range(0, 46, 3):
        w = math.sin(TAU * f / 46)
        hang(c, f, y0(f) + .035, legs=dict(L=(.030 + .02 * w, .0, -.895, 66), R=(-.075, .0, -.850 + .01 * w, 78)), **{**P, 'hL': add(P['hL'], (0, .02 * w, .10 - .10 * f / 45)), 'hR': add(P['hR'], (0, .02 * w, .10 - .10 * f / 45))})
    c.k(20, head=(-24, 18, 0)); c.ch['head'] = [q for q in c.ch['head'] if q[0] in (0, 20, 70)]; c.k(44, head=(-10, 7, 0)); c.k(60, head=(-10, -3, 0))
    c.k(49, hip=add(STANCE['hip'], (0, 0, .016)), pel=(-40, -2, 0), chest=(-41, -5, 0))
    c.k(54, hip=add(STANCE['hip'], (0, 0, -.040)), pel=(-37, 2, 0), chest=(-36, 2, 0), hL=(.24, .43, -.30, 1), hR=(.12, .46, -.38, 1), tL=(-36,), tR=(-30,), gL=(.05,), gR=(.05,))
    c.k(61, hip=add(STANCE['hip'], (0, 0, .004)), chest=add(STANCE['chest'], (0, -1, 0)), pel=STANCE['pel'])
    c.k(64, **{k: STANCE[k] for k in ('hL', 'hR', 'eL', 'eR', 'tL', 'tR', 'bL', 'bR', 'uL', 'uR', 'gL', 'gR')})
    for s, t in (('L', 47), ('R', 51)):
        q = FEET[s]; c.foot[s] = []
        c.fk(s, 0, q[0], q[1], SOLE + 1.1, q[2], 70); c.fk(s, t - 6, q[0], q[1], SOLE + .10, q[2], 66); c.fk(s, t, q[0], q[1], SOLE, q[2], 62, m='hit'); c.hold(s, t + 8, heel=HEELUP[s]); c.hold(s, 70)
        c.k(0, **{'kf' + s: 1}); c.k(t - 11, **{'kf' + s: 1}); c.k(t - 3, **{'kf' + s: 0}); c.k(70, **{'kf' + s: 0})
    c.events += [(0, 'descend', 1.0), (47, 'step_L', .3), (51, 'step_R', .3)]
    return c


# back to the camera, which stands at -y: chest yaw +88
WIN_A = dict(STANCE, hip=(.02, .0, .33), pel=(84, -3, 0), chest=(88, -9, 0), head=(92, -13, 0), hL=(.02, .56, -.30, 1), hR=(.02, .56, -.30, 1), eL=(-.6, .8, -.6), eR=(-.6, .8, -.6), tL=(-70,), tR=(-70,),
             bL=(-20, 0), bR=(-20, 0), gL=(.05,), gR=(.05,), uL=(-10, 4), uR=(-10, 4), kfL=(1,), kfR=(1,))
WLEG = dict(L=(.020, .0, -.905, 70), R=(-.055, .0, -.865, 80))
WIN_B = dict(STANCE, hip=(.01, -.01, .012), pel=(-58, -2, 1), chest=(-62, -6, 2), head=(-74, -9, 0), hL=(.080, .35, -.49, 1), hR=(.055, .36, -.495, 1), eL=(-.8, .8, -.3), eR=(-.8, .8, -.3), tL=(0,), tR=(0,),
             bL=(-6, 0), bR=(-6, 0), gL=(.18,), gR=(.18,), uL=(-4, -4), uR=(-4, -4))


def win_a():
    """One look down at the loser. Then she rises, opens the wings and turns her back to all of it: dead still
    from frame 104 on."""
    c = S.Clip('win_a', 150, end=False, cells=12, note='rises 0.38 m, back to the camera from 92, still from 104; holds the last frame', cz=1.35)
    c.k(12, head=(-8, 14, 0), hip=add(STANCE['hip'], (0, 0, .010)))
    c.k(30, head=(-6, 19, 0), chest=(-30, 1, 0), pel=(-34, 0, 0), hip=add(STANCE['hip'], (0, 0, .006)), hL=STANCE['hL'], hR=STANCE['hR'])
    c.k(38, hip=add(STANCE['hip'], (0, 0, -.075)), chest=(-28, 6, 0), pel=(-34, 4, 0), hL=(.26, .30, -.44, 1), hR=(.14, .36, -.47, 1), gL=(.10,), gR=(.10,)); c.k(40, head=(-8, 6, 0))
    c.k(54, hip=(.0, .0, .070), pel=(-22, -4, 0), chest=(-20, -9, 0), hL=(.16, .52, -.24, 1), hR=(.10, .54, -.26, 1), tL=(-50,), tR=(-50,), eL=WIN_A['eL'], eR=WIN_A['eR'], bL=(-18, 0), bR=(-18, 0))
    c.k(60, head=(-8, 4, 0)); c.k(74, head=(30, -4, 0)); c.k(66, pel=(12, -4, 0)); c.k(69, chest=(6, -10, 0))
    over = {k: WIN_A[k] for k in ('hL', 'hR', 'eL', 'eR', 'tL', 'tR', 'bL', 'bR', 'gL', 'gR', 'uL', 'uR')}
    c.k(76, **over); c.k(78, hip=(.02, .0, .26)); c.k(90, pel=WIN_A['pel']); c.k(94, chest=WIN_A['chest']); c.k(100, head=WIN_A['head']); c.k(104, hip=WIN_A['hip'])
    c.k(128, hip=add(WIN_A['hip'], (0, 0, .012)))
    c.k(150, **WIN_A)
    for s, t in (('L', 47), ('R', 43)):
        c.hold(s, 36); c.hold(s, t, heel=66); q = c.last(s, t)[1]; c.fk(s, 60, .0, q[1], SOLE + .15, 0, 70); c.fk(s, 150, .0, q[1], SOLE + .4, 80, 70)
        c.k(0, **{'kf' + s: 0}); c.k(t, **{'kf' + s: 0}); c.k(t + 12, **{'kf' + s: 1}); c.k(150, **{'kf' + s: 1})
        for f in (0, 44, 60, 100, 150):
            c.legkey(s, f, *WLEG[s])
    c.events += [(46, 'rise', 1.0), (94, 'pose', 1.0)]
    return c


def win_b():
    """Brushes the loser aside with two fingers, closes the wings, looks away."""
    c = S.Clip('win_b', 150, end=False, cells=12, note='the flick at 62, wings shut at 100; holds the last frame', cz=1.06)
    c.k(14, hip=(.0, -.01, -.006), pel=(-44, -2, 0), chest=(-46, -5, 0), head=(-18, 10, 0))
    c.step('R', 14, 24, x=-.10, y=-.085, yaw=-66, ref=0, lift=.035, heel=30, land='ball', peel=44); c.step('L', 27, 36, x=.12, y=.02, yaw=-26, ref=0, lift=.035, heel=20, land='ball', peel=40)
    c.k(30, hR=(.05, .32, -.50, 1), eR=(-.8, .8, -.3), tR=(0,), hL=(.30, .28, -.30, 1)); c.k(36, head=(-10, 14, 0))
    c.k(50, hL=(.43, .10, -.03, 1), eL=(-.1, .9, -.6), tL=(40,), bL=(24, 0), gL=(.12,), uL=(6, 4), chest=(-52, -5, 1)); c.k(57, hL=(.42, .08, -.02, 1), bL=(34, 0), tL=(44,))
    c.k(62, hL=(.46, .22, .0, 1), bL=(-34, 0), tL=(20,), gL=(.02,), m='hit'); c.k(72, hL=(.45, .25, -.02, 1), bL=(-26, 0), tL=(16,))
    c.k(62, chest=(-49, -5, 1)); c.k(70, head=(-10, 12, 0)); c.k(84, head=(-40, -4, 0))
    c.k(94, **{k: WIN_B[k] for k in ('hL', 'eL', 'tL', 'bL', 'gL', 'uL', 'hR', 'eR', 'tR', 'bR', 'gR', 'uR')}); c.k(90, pel=WIN_B['pel'], hip=WIN_B['hip']); c.k(98, chest=WIN_B['chest']); c.k(106, head=WIN_B['head'])
    c.k(150, **WIN_B); c.hold('L', 150); c.hold('R', 150)
    c.events += [(62, 'flick', .6)]
    return c


def hold(name, b, src):
    """Behind a win: she does not move. A breath of the turbine, 8 mm, and nothing else."""
    n = 120; c = S.Clip(name, n, loop=True, start=False, end=False, cells=12, note='loop after ' + name[:5], cz=1.2)
    c.k(0, **b); up = name[4] == 'a'; s_, _ = K.solved(src)
    for f in range(0, n, 6):
        w = math.sin(TAU * f / n)
        c.k(f, hip=add(b['hip'], (0, 0, (.012 if up else .003) * w)), chest=add(b['chest'], (0, (.8 if up else .5) * w, 0)))
    for s in 'LR':
        c.foot[s] = [(0, max(s_.foot[s], key=lambda q: q[0])[1], '')]
        if up:
            c.legkey(s, 0, *WLEG[s])
    if not up:                                                                    # once per loop the head considers you
        for f, v in ((0, b['head']), (52, b['head']), (62, (-58, -3, 0)), (92, (-58, -3, 0)), (106, b['head'])):
            c.k(f, head=v)
    return c


def select():
    """On the turntable: hangs with the wings half open, looks past you, lowers one toe to the floor as if testing
    whether it is clean, and takes it back."""
    n = 180; c = S.Clip('select', n, loop=True, start=False, end=False, cells=12, note='loop, hovers')
    b = dict(STANCE, hip=(.0, .0, .070), pel=(-22, -3, 0), chest=(-18, -7, 0), head=(-14, -6, 0), hL=(.20, .38, -.40, 1), hR=(.12, .42, -.40, 1), eL=(-.5, .9, -.6), eR=(-.5, .9, -.6), tL=(-30,), tR=(-34,), bL=(-16, 0), bR=(-14, 0), gL=(.08,), gR=(.10,), kfL=(1,), kfR=(1,))
    c.k(0, **b)
    for f in range(0, n, 6):
        p = TAU * f / n; w = lambda ph, m=1: math.sin(m * p - ph) + math.sin(ph); t = math.exp(-((f - 104) / 17) ** 2)
        c.k(f, hip=add(b['hip'], (.006 * w(.3), .006 * w(1.), .014 * w(0, 2) - .050 * t)), pel=add(b['pel'], (3 * w(.4), .6 * w(.2, 2), .8 * w(.9))), chest=add(b['chest'], (-4 * w(.7), 1.0 * w(.4, 2), -.8 * w(.6))),
            hL=add(b['hL'], (.012 * w(1.0), .012 * w(.6, 2), .010 * w(.9, 2))), hR=add(b['hR'], (.012 * w(1.4), .012 * w(.9, 2), .010 * w(1.2, 2))))
        c.legkey('L', f, .050 + .05 * t, .0, -.900 - .012 * t, 60 + 12 * t); c.legkey('R', f, -.055 - .03 * t, .0, -.870 + .05 * t, 74 + 8 * t)
    for f, *v in ((0, -14, -6, 0), (34, -14, -6, 0), (50, 16, -4, 0), (82, 16, -4, 0), (96, 2, 16, 0), (120, 2, 16, 0), (136, -40, -7, 0), (160, -40, -7, 0), (174, -14, -6, 0)):
        c.k(f, head=tuple(v))
    c.fk('L', 0, .05, .08, SOLE + .1, -4, 60); c.fk('R', 0, -.05, -.08, SOLE + .1, -30, 70)
    return c


# ------------------------------------------------------------------ shared clips with her manners
def dive(name, side, dist=1.61):
    """Her best move. Gathers high, then the whole body tips forward over one straight leg and goes down with it:
    trunk 30 degrees ahead, rear knee tucked, arms and wings swept back."""
    c = K._airbase(name, 30, cells=12, marks=[13], active=(13, 21), dist=dist, react='hit_heavy', stun=16, cx=.45, note='root height belongs to the engine; may enter at frame 8')
    R = side == 'R'; q = 'L' if R else 'R'; y = 1 if R else -1; o = -y; x = dist - .20; z = .70; cs = lambda a, b, cc: (a, b, cc, 1)
    open_ = dict(gL=.10, gR=.10)
    c.k(0, hip=(-.02, -.01, .02), pel=(-36, 2, 0), chest=(-32, 4, 0), head=(-8, 6, 0), hL=K.RISE['hL'], hR=K.RISE['hR'], **open_)
    c.k(5, hip=(.02, -.01, .20), pel=(-22 if R else -46, 14, 0), chest=(-34 if R else -28, 24, 0), head=(-6, 16, 0))
    c.k(9.5, hip=(.26, .0, .34), pel=(-2 if R else -52, 16, -3 * y), chest=(-8 if R else -46, 30, -2 * y), head=(-4, 14, 0))
    c.k(13, hip=(.52, .0, .335), pel=(16 if R else -56, 22, -5 * y), chest=(18 if R else -58, 34, -4 * y), head=(-3, 10, 0), m='hit')
    c.k(16, hip=(.56, .0, .29), pel=(18 if R else -58, 22, -5 * y), chest=(21 if R else -62, 35, -4 * y), head=(-3, 10, 0))
    c.k(21, hip=(.44, .0, .16), pel=(6 if R else -52, 18, -3 * y), chest=(6 if R else -52, 32, -3 * y), head=(-4, 12, 0))
    c.k(26, hip=(.12, -.01, .03), pel=(-26 if R else -42, 6, 0), chest=(-24 if R else -36, 16, 0))
    c.k(30, hip=(-.02, -.01, .0), pel=(-36, 2, 0), chest=(-30, 6, 0), head=(-7, 14, 0), **K.FALL); c.k(30, **open_)
    c.k(0, kfL=1, kfR=1); c.k(9, **{'kf' + side: 1}); c.k(13, **{'kf' + side: (0, 'hit')}); c.k(18, **{'kf' + side: 0}); c.k(24, **{'kf' + side: 1}); c.k(30, kfL=1, kfR=1)
    pitch = -34; P = K.sole_at((x, 0, z), 4 * -o, pitch); c.foot[side] = []
    c.fk(side, 0, *P, 4 * -o, pitch); c.fk(side, 13, *P, 4 * -o, pitch); c.fk(side, 15, *K.sole_at((x + .010, 0, z - .035), 4 * -o, pitch + 2), 4 * -o, pitch + 2); c.fk(side, 21, *K.sole_at((x - .10, 0, z - .16), 4 * -o, pitch + 8), 4 * -o, pitch + 8)
    rise = ((.20, .02, -.700, 50), (-.24, .02, -.70, 66)); fall = ((.20, .02, -.740, 20), (-.18, .03, -.72, 44))
    a, b = (rise[1], rise[0]) if R else rise; a1, b1 = (fall[1], fall[0]) if R else fall
    c.legkey(side, 0, *a); c.legkey(side, 5, .30, .03, -.36, 40); c.legkey(side, 9.5, .52, .03, -.42, 10); c.legkey(side, 21, .50, .02, -.72, -10); c.legkey(side, 26, .30, .02, -.76, 6); c.legkey(side, 30, *a1)
    c.legkey(q, 0, *b); c.legkey(q, 5, .16, .03, -.48, 50); c.legkey(q, 10, .02, .06, -.42, 96); c.legkey(q, 14, -.10, .06, -.36, 122); c.legkey(q, 18, -.12, .05, -.40, 118); c.legkey(q, 23, -.12, .04, -.62, 74); c.legkey(q, 30, *b1)
    c.kpole[side] = [(0, (1, .2, .1), ''), (9, (1, .1, .5), ''), (14, (.8, .1, .9), ''), (30, (1, .2, .1), '')]; c.kpole[q] = [(0, (1, .2, .1), ''), (14, (1, .20, -.10), ''), (30, (1, .2, .1), '')]
    for s, k in (('L', .02), ('R', 0)):                                           # both arms swept back, palms in
        c.k(6, **{'h' + s: cs(.28, .34, -.30)}); c.k(10.5, **{'h' + s: cs(-.02 + k, .46, -.42), 'e' + s: (-.9, .7, .1), 'u' + s: (-12, 4), 't' + s: (0,)}); c.k(14, **{'h' + s: cs(-.24 + k, .40, -.42), 'e' + s: (-1, .6, .2), 'u' + s: (-16, 6)}); c.k(18, **{'h' + s: cs(-.24 + k, .42, -.38)}); c.k(25, **{'h' + s: cs(.16, .54, -.10), 'e' + s: (-.4, 1, -.4), 'u' + s: (0, 6)})
    c.ring(13, 'chest', (0, 1.6, 0), 9, .28)
    K.contact(c, 13, 'sole' + side, (x, 0, z), 15)
    return c


# the uppercut stays a rising line: no lean backwards, and the forearm stands on the fist
patch(K, '_upper', ("chest=(74, -18, 22), head=(4, -20, 9)", "chest=(70, -5, 12), head=(4, -12, 4)"), ("chest=(64, -12, 16), head=(0, -12, 5)", "chest=(60, -4, 9), head=(0, -8, 2)"),
      ("pel=(44, -10, 12)", "pel=(42, -4, 7)"), ("pel=(38, -6, 8)", "pel=(36, -3, 5)"),
      ("chest=(-118, -16, -21), head=(-6, -20, -8)", "chest=(-112, -5, -12), head=(-6, -12, -4)"), ("chest=(-108, -11, -15), head=(-4, -12, -5)", "chest=(-103, -4, -9), head=(-4, -8, -2)"),
      ("pel=(-88, -10, -10)", "pel=(-86, -4, -6)"), ("pel=(-80, -6, -7)", "pel=(-78, -3, -4)"),
      ("(13.5, (x - .16, -.12 * o, z + .40)), (17, (x - .30, -.10 * o, z + .24))", "(13.5, (x - .10, -.06 * o, z + .46)), (17, (x - .20, -.06 * o, z + .30))"))
# Ascension: the free arm stays outside while the fist passes, legs closed to a line, arms wide on the way down
patch(sigs, 'sig_ascension', ("tR=40, hL=cs(.36, -.10, .02), eL=(.1, .7, -.8))", "tR=40, hL=cs(.34, .30, -.10), eL=(-.2, .9, -.6)); c.k(6, hL=cs(.22, .42, -.24), eL=(-.6, .9, -.3))"),
      ("hL=cs(.10, .30, -.34), eL=(-.8, .7, -.3)", "hL=cs(.06, .36, -.42), eL=(-.8, .8, -.2)"), ("hL=cs(.02, .20, -.52), eL=(-.6, .9, -.2)", "hL=cs(.02, .24, -.52), eL=(-.6, .9, -.2), gL=.1"),
      ("hR=cs(.16, .52, .22), hL=cs(.14, .54, .02)", "hR=cs(.10, .60, .12), hL=cs(.10, .60, .02)"), ("gL=.4, gR=.5", "gL=.05, gR=.1"), ("gL=.8, gR=.8", "gL=.1, gR=.1"), ("gL=1, gR=1, uR=(3, 2)", "uR=(3, 2)"),
      ("hL=(.36, .13, -.14), hR=(.11, -.19, -.13), eL=(-.1, .6, -1), eR=(-.25, .6, -1),", "hL=cs(.34, .34, -.32), hR=cs(.16, .42, -.40), eL=(-.3, .9, -.7), eR=(-.5, .9, -.5),"))

for f_ in (idle, intro, select, win_a, win_b):
    K.CLIPS[f_.__name__] = f_
K.CLIPS['win_a_hold'] = lambda: hold('win_a_hold', WIN_A, 'win_a')
K.CLIPS['win_b_hold'] = lambda: hold('win_b_hold', WIN_B, 'win_b')
K.CLIPS['walk_f'], K.CLIPS['walk_b'] = straight(K.CLIPS['walk_f'], 1), straight(K.CLIPS['walk_b'], -1)
for s_ in 'LR':
    K.CLIPS['dive_' + s_] = lambda s_=s_: dive('dive_' + s_, s_)
if 'sig_ascension' in K.CLIPS:
    K.CLIPS['sig_ascension'] = sigs.sig_ascension


def fist(fn):
    """Her open hands close for the blow and open right after it."""
    def make():
        c = fn()
        for a in c.contacts:
            if a['effector'].startswith('fist'):
                g = 'g' + a['effector'][-1]; f = a['frame']; c.ch[g] = [q for q in c.ch[g] if not 0 < q[0] < min(f + 12, c.n)]
                c.k(max(1.5, f * .55), **{g: .95}); c.k(f, **{g: .97}); c.k(f + 4, **{g: .95}); c.k(min(f + 11, c.n - 1), **{g: STANCE[g][0]})
        return c
    return make


for n_ in list(K.CLIPS):
    if n_.startswith(('jab_', 'low_', 'airjab', 'upper', 'backfist', 'sig_asc')):
        K.CLIPS[n_] = fist(K.CLIPS[n_])


# her porcelain soles grip: with the shared friction a leg shoots away under her while she sinks
LIGHT = "{{'': {}, 'thigh': .010, 'shin': .010}}"                                   # the failed restarts jerk through arms and chest, not through her light legs
for n_, kicks_ in (('ko', (('39', '.13'), ('50.6', '.09'))), ('ko_floor', ()), ('ko_floor_over', ()), ('ko_air', (('50', '.12'),))):
    patch(K, n_, ('v0=', 'mu=1.1, v0='), *((f'{f_}: {v_}', f'{f_}: {LIGHT.format(v_)}') for f_, v_ in kicks_))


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
