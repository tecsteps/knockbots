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
    """Stands as if standing were optional, and never does the same thing twice in a row. 432 frames:
    0    rises off her toes, hangs a hand's width above the floor, lets herself down toe first, and stands
    150  two fingers brush something off the other forearm, twice; she looks at the speck, not at you
    250  the feathers stretch one after the other. The bent one sticks; she glances at it and turns that side away
    336  one toe tests the floor in front of her, twice, and is taken back. Then nothing at all"""
    n = 432; b = STANCE; cs = lambda a, b_, cc: (a, b_, cc, 1)
    c = S.Clip('idle', n, loop=True, cells=12, note='loop: hovers 10 cm above the floor from 40 to 96, lands at 127; brushes her forearm at 172 and 186; feathers 250 to 320; toe test 350 to 392')
    for ch in c.ch:
        c.ch[ch] = []
    c.k(0, **b)
    way = ((0, 0), (9, -.014), (22, .030), (40, .098), (56, .108), (74, .100), (92, .106), (106, .074), (118, .030), (127, .004), (132, -.012), (141, -.003), (149, .0))
    y = np.concatenate([1.45 * S.curve([(f, (v,), '') for f, v in way] + [(156, (0,), '')], np.arange(157.))[:, 0], np.zeros(n - 156)])
    bump = lambda f, a0, a1, b0, b1: sm((f - a0) / (a1 - a0)) * (1 - sm((f - b0) / (b1 - b0)))
    air = lambda f, ph, m=1: math.sin(TAU * m * (f - 30) / 44 - ph)                 # she rides on the air: a slow roll from the hips, shins and hands swing after it
    for f in range(0, n, 3):
        p = TAU * f / 144; w = lambda ph, m=1: math.sin(m * p - ph) + math.sin(ph); h = max(0, y[f]) / .145
        q = bump(f, 156, 168, 190, 204); g = bump(f, 268, 284, 304, 324); t = bump(f, 336, 350, 388, 404); calm = 1 - .6 * max(q, g, t)
        c.k(f, hip=add(b['hip'], (.010 * w(.4) * calm - .012 * t, .006 * w(1.0) * calm + .004 * q - .034 * t, y[f] + .016 * h * air(f, 0, 2) - .010 * q + .012 * g)), pel=add(b['pel'], (1.2 * w(.3) * calm + 5 * g + 4 * q - 4 * h * air(f, .8), -1.5 * h - 3 * h * air(f, 0) - 1.0 * g, .5 * w(.8) * calm + 2.0 * t)),
            chest=add(b['chest'], (-1.6 * w(.6) * calm + 15 * g + 7 * q + 5 * h * air(f, 1.2), -2.5 * h + 4 * h * air(f, .5) + 3.5 * q - 3.5 * g + 2 * t, -.6 * w(.5) * calm - 1.5 * t)))
    # the gaze: down at what is standing there, at the speck, at the feather, at the toe; always back above it
    a, p, r = b['head']
    for f, *v in ((0, 0, 0, 0), (36, 0, 0, 0), (50, 2, 5, 0), (84, 2, 5, 0), (96, 0, -1, 0), (154, 0, -1, 0), (164, 24, 26, 5), (190, 24, 25, 5), (203, 0, -2, 0), (256, 0, -2, 0), (266, 44, 5, -5), (290, 46, 6, -5), (303, 0, -3, 0), (338, 0, 0, 0), (350, 9, 27, 3), (384, 9, 27, 3), (398, 0, -2, 0), (n - 1, 0, 0, 0)):
        c.k(f, head=(a + v[0], p + v[1], r + v[2]))
    # hands: they rise a little with her, then the right one brushes along the left forearm and flicks it away
    for f in range(0, 156, 6):
        h = max(0, y[f]) / .145
        c.k(f, hL=add(b['hL'], (-.010 * h, .060 * h, -.012 * h + .034 * h * air(f, 1.4))), hR=add(b['hR'], (-.012 * h, .066 * h, -.006 * h - .034 * h * air(f, 1.8))), gL=b['gL'][0] - .10 * h, gR=b['gR'][0] - .12 * h, bL=(b['bL'][0] - 10 * h, 0), bR=(b['bR'][0] - 10 * h, 0))
    still = ('hL', 'hR', 'eL', 'eR', 'tL', 'tR', 'bL', 'bR', 'gL', 'gR')
    c.k(156, **{k: b[k] for k in still}); fore = dict(hL=cs(.40, .16, -.17), eL=(-.1, .9, -.75), tL=(16,), gL=.10, bL=(-4, 0))
    c.k(166, **fore); c.k(192, **fore)
    for t0 in (168, 183):
        c.k(t0, hR=cs(.37, .10, -.12), eR=(-.2, 1, -.4), tR=(24,), bR=(18, 0), gR=.10); c.k(t0 + 6, hR=cs(.43, .04, -.10), eR=(-.2, 1, -.4), tR=(18,), bR=(-20, 0), gR=.03)
    c.k(176, hR=cs(.40, .09, -.05), bR=(4, 0)); c.k(194, hR=cs(.40, .22, -.16), eR=(-.3, 1, -.5), tR=(4,), bR=(-26, 0), gR=.0)
    for f in (208, 262, n - 1):
        c.k(f, **{k: b[k] for k in still})
    c.k(284, hL=add(b['hL'], (-.05, .05, .03)), hR=add(b['hR'], (.02, .03, .01)), gL=.04, gR=.06, bL=(-18, 0), bR=(-14, 0)); c.k(304, hL=add(b['hL'], (-.05, .05, .03)), hR=add(b['hR'], (.02, .03, .01)), gL=.04, gR=.06, bL=(-18, 0), bR=(-14, 0)); c.k(328, **{k: b[k] for k in still})
    c.k(352, hL=add(b['hL'], (-.02, .05, -.01)), hR=add(b['hR'], (.0, .05, .0)), gL=.05, gR=.05, bL=(-22, 0), bR=(-22, 0)); c.k(386, hL=add(b['hL'], (-.02, .05, -.01)), hR=add(b['hR'], (.0, .05, .0)), gL=.05, gR=.05, bL=(-22, 0), bR=(-22, 0)); c.k(406, **{k: b[k] for k in still})
    toe = [(0, 0, 0), (338, 0, 0), (346, .5, .060), (353, 1, .030), (358, 1, .0), (363, 1.05, .034), (369, 1.05, .0), (380, .86, .0), (388, .55, .050), (397, 0, .0), (n, 0, 0)]
    path_ = S.curve([(f, (u, v), '') for f, u, v in toe], np.arange(n + 1.))
    for s in 'LR':
        c.foot[s] = []; q = FEET[s]; late = 0 if s == 'L' else 2.2
        for f in range(0, n, 3):
            h = float(np.interp(f - late, np.arange(n + 1), np.maximum(y, 0))); u, v = path_[f] if s == 'L' else (0, 0); u, v = max(u, 0), max(v, 0)
            k = sm(h / .145 * 1.7 - .7) * math.sin(TAU * (f - 30) / 44 - (1.3 if s == 'L' else 2.5))
            c.fk(s, f, q[0] * (1 - 3.4 * h) + .10 * u + .040 * k, q[1] * (1 - 1.2 * h) - .012 * u, SOLE + h * .70 + v + .010 * max(k, 0), q[2] + 4 * u, HEELUP[s] + 34 * sm(h / .12) + 26 * min(1, u) - 10 * k)
    c.events += [(127, 'step_L', .15), (171, 'brush', .4), (186, 'brush', .4), (358, 'step_L', .15), (369, 'step_L', .15)]
    return c


# ------------------------------------------------------------------ being hit
# The blow itself has full weight: hips, ribs and feet are those of the shared clips, the knees give and catch her. Hers is what the
# rest does with it: open hands that trail like the wings instead of fists, heels that never touch the floor, and the gaze. While
# the other one still watches her face she already looks at the place that was touched; then she stops dead, where others swing out.
AJAR = dict(eL=(-.4, .9, -.7), eR=(-.5, .9, -.6), tL=(-24,), tR=(-24,), bL=(-20, 0), bR=(-20, 0), gL=.05, gR=.05)
ARMS = [a + s for a in 'hetbgu' for s in 'LR']
cs = lambda a, b, c: (a, b, c, 1)


def hers(name, arms, gaze, stop, toes=26):
    """The shared reaction with her arms, her gaze from frame `gaze[0][0]` on, her toes, and a dead stop at frame `stop`."""
    c = SHARED[name]()
    for ch in ARMS + ['jaw']:
        c.ch[ch] = []
    c.k(0, **{**{k: STANCE[k] for k in ARMS}, 'jaw': 0, **AJAR, **arms[0][1]})
    for f, v in arms[1:]:
        c.k(f, **v)
    c.ch['head'] = [k for k in c.ch['head'] if k[0] < gaze[0][0]]
    for f, v in gaze:
        c.k(f, head=v)
    for ch in ('pel', 'chest', 'hip'):
        c.ch[ch] = [k for k in c.ch[ch] if k[0] < stop - 2]
    c.k(stop, **{k: STANCE[k] for k in ARMS + ['pel', 'chest']}); c.k(stop - 1, hip=add(STANCE['hip'], (0, 0, .003))); c.k(stop + 2, head=STANCE['head'], loose=1)
    for s in 'LR':
        c.foot[s] = [(f, (*x[:4], max(x[4], toes), *x[5:]), m) for f, x, m in c.foot[s]]
    return c


def hit_high():
    """The face is driven aside, the knees give. The head comes back only half way: first she looks at the hand that did it, and two fingers go to her cheek."""
    return hers('hit_high', [(0, dict(hL=cs(.44, .26, -.22), hR=cs(.28, .36, -.24))), (4, dict(hL=cs(.36, .46, -.20), hR=cs(.18, .54, -.18))), (9, dict(hL=cs(.34, .34, -.34), hR=cs(.26, .34, -.14))),
                             (14, dict(hR=cs(.27, .16, .10), eR=(-.3, .8, -1), tR=(10,), bR=(-10, 0))), (17, dict(hR=cs(.28, .17, .08), hL=cs(.36, .30, -.32)))], [(11, (20, 22, 6)), (16, (16, 19, 5))], 22)


def hit_mid():
    """Folds deep over the fist. Then the head hangs a moment longer: is it scratched? One flat hand wipes the place."""
    return hers('hit_mid', [(0, dict(hL=cs(.50, .26, -.26), hR=cs(.38, .32, -.28))), (4, dict(hL=cs(.50, .46, -.16), hR=cs(.38, .54, -.14))), (10, dict(hL=cs(.36, .38, -.36), hR=cs(.29, .04, -.36), eR=(-.4, .9, -.5), tR=(0,))),
                            (14, dict(hR=cs(.29, .22, -.38), bR=(-24, 0))), (17.5, dict(hR=cs(.30, .42, -.36)))], [(9, (-10, 42, 2)), (15, (-10, 38, 0))], 22)


def hit_low():
    """The leg is knocked out from under her; she sinks over it with both arms out like a bird that lost its branch, looks down at the shin, and rises without a hand on the floor."""
    return hers('hit_low', [(0, dict(hL=cs(.44, .28, -.24), hR=cs(.28, .40, -.24))), (4.6, dict(hL=cs(.30, .58, -.16), hR=cs(.10, .64, -.02))), (9, dict(hL=cs(.26, .60, -.22), hR=cs(.08, .64, -.04))),
                            (14, dict(hL=cs(.32, .46, -.34), hR=cs(.16, .52, -.26)))], [(8, (-6, 36, 6)), (14, (-6, 36, 2)), (18, (-8, 24, 0))], 23)


def hit_heavy():
    """Thrown back in one long bow, wings and arms wide; the wings brake, the knees take the rest. She looks at the plate before she looks at you."""
    return hers('hit_heavy', [(0, dict(hL=cs(.56, .30, -.14), hR=cs(.46, .36, -.16), uL=(12, 2), uR=(12, 2))), (2.4, dict(hL=cs(.62, .32, .02), hR=cs(.56, .36, .0))), (6, dict(hL=cs(.44, .54, .16), hR=cs(.36, .58, .14), eL=(-.3, 1, -.4), eR=(-.3, 1, -.4), uL=(8, 10), uR=(8, 10), bL=(-26, 0), bR=(-26, 0))),
                              (9.5, dict(hL=cs(.18, .66, .10), hR=cs(.08, .68, .08))), (14, dict(hL=cs(.18, .60, -.20), hR=cs(.08, .62, -.22), uL=(3, -4), uR=(3, -4))), (19, dict(hL=cs(.32, .42, -.36), hR=cs(.20, .46, -.40)))], [(14, (-8, 40, 0)), (19, (-9, 36, 0)), (22, (-8, 20, 0))], 25)


def straight(fn, d):
    """The shared walk without the crouch: long legs on a narrow line, toes first, a still trunk.
    The swinging foot goes round the standing one, and at every step the hip drops over the free leg: the weight is seen there and
    nowhere above it."""
    def make():
        c = fn(); B = STANCE
        c.ch['hip'] = [(f, (v[0], v[1] * .75, -.034 + .85 * (v[2] + .152)), m) for f, v, m in c.ch['hip']]
        c.ch['pel'] = [(f, (v[0], v[1] * .35 - 2, v[2] * 1.25), m) for f, v, m in c.ch['pel']]
        c.ch['chest'] = [(f, (-34 + (v[0] + 33) * .55, (v[1] - 17) * .45 - (2 if d > 0 else 5), v[2] * .75), m) for f, v, m in c.ch['chest']]
        c.ch['head'] = [(f, (-10, -2, 0), m) for f, v, m in c.ch['head']]
        for h, u in (('hL', 1), ('hR', -1)):
            c.ch[h] = [(f, (B[h][0] + (.095 * u * d) * math.cos(TAU * f / 26 - 1.1), B[h][1] - .03 * u, B[h][2] + .020 * math.cos(TAU * f / 13 - 2)), m) for f, v, m in c.ch[h]]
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

SHARED = {n: K.CLIPS[n] for n in ('hit_high', 'hit_mid', 'hit_low', 'hit_heavy')}
for f_ in (idle, intro, select, win_a, win_b, hit_high, hit_mid, hit_low, hit_heavy):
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


# the air punch comes from high up on her wings: with the shared legs her front boot is beside the other one's helmet before the fist is. She folds both under her
def folded(fn):
    def make():
        c = fn()
        for s, keys in (('L', ((6, .39, .05, -.36, 22), (11, .02, .06, -.40, 74), (15, -.10, .06, -.44, 84), (20, .04, .05, -.54, 48))), ('R', ((6, -.36, .04, -.53, 90), (11, -.36, .05, -.45, 96), (15, -.38, .06, -.46, 92), (20, -.32, .05, -.58, 62)))):
            c.leg[s] = [q for q in c.leg[s] if not 3 < q[0] < 22]
            for q in keys:
                c.legkey(s, *q)
        return c
    return make


for s_ in 'LR':
    K.CLIPS['airjab_' + s_] = folded(K.CLIPS['airjab_' + s_])


# her porcelain soles grip: with the shared friction a leg shoots away under her while she sinks
LIGHT = "{{'': {}, 'thigh': .010, 'shin': .010}}"                                   # the failed restarts jerk through arms and chest, not through her light legs
for n_, kicks_ in (('ko', (('39', '.13'), ('50.6', '.09'))), ('ko_floor', ()), ('ko_floor_over', ()), ('ko_air', (('50', '.12'),))):
    patch(K, n_, ('v0=', 'mu=1.1, v0='), *((f'{f_}: {v_}', f'{f_}: {LIGHT.format(v_)}') for f_, v_ in kicks_))


# the knockout: no stagger. She comes up on her toes, folds everything, looks at the place, bows her head over it, and goes down inside her own height
patch(K, 'ko', ("c.k(3.6, hip=(-.17, -.02, -.130), pel=(-24, -14, -3), chest=(-2, -36, 9), head=(28, -58, 18), hL=cs(.50, .40, -.02), hR=cs(.38, .46, -.06), eL=(-.3, 1, -.5), eR=(-.3, 1, -.5), gL=.4, gR=.4)",
                 "c.k(3.6, hip=(-.13, -.02, STANCE['hip'][2] + .022), pel=(-28, -8, -2), chest=(-14, -20, 6), head=(20, -26, 14), hL=cs(.36, .46, -.20), hR=cs(.24, .52, -.22), eL=(-.4, .9, -.6), eR=(-.4, .9, -.6), gL=.05, gR=.05)"),
      ("c.k(8, hip=(-.36, -.03, -.205), pel=(-28, -10, 1), chest=(-12, -22, 7), head=(12, -20, 14), hL=cs(.40, .54, -.10), hR=cs(.28, .60, -.14), jaw=4)",
       "c.k(8, hip=(-.24, -.03, STANCE['hip'][2] - .020), pel=(-31, 0, 0), chest=(-24, 4, 3), head=(0, 28, 5), hL=cs(.26, .34, -.44), hR=cs(.16, .36, -.46), gL=.12, gR=.12)"),
      ("c.k(12, hip=(-.52, -.03, -.300), pel=(-28, -12, 1), chest=(-14, -20, 7), head=(8, 0, 12), hL=cs(.36, .60, -.16), hR=cs(.24, .66, -.20))",
       "c.k(12, hip=(-.32, -.03, -.200), pel=(-32, 2, 0), chest=(-28, 14, 3), head=(-6, 44, 4), hL=cs(.24, .32, -.46), hR=cs(.14, .34, -.48))"))


import sigs_a                                                                     # noqa: E402, F401  the added clips of the signature with a decision
sigs_a.hook()


if __name__ == '__main__':
    import export_clips as X
    if len(sys.argv) > 3:
        X.names = lambda body, want=tuple(sys.argv[3:]): list(want)
    X.main(sys.argv[2])
    import report
    report.main(sys.argv[2], os.path.dirname(os.path.abspath(sys.argv[2])))                 # clipcook needs its events and roots, for single clips too
