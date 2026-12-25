"""Volt's power switch on the home page: three collapses and the way up from each of them.
A click on his core takes the current away. What follows is falls.py: 14 heavy parts under gravity, whose muscles
let go one after the other (legs first, then the trunk, the arms, the neck). Each clip goes on with the get-up from
exactly the place and pose in which the fall left him; the page plays it in two halves (info['rest'] = the frame between).
   KB_ANIM_WORK=... python3 power.py OUT.js            writes v2/ui/app/alive/falls.js
   KB_ANIM_WORK=... python3 power.py --sheet OUT.jpg name [--frames 0,4,8 --view side|front|back|q --cols 8]
"""
import math
import os
import sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, 'tools')]
import solver as S
import falls
from solver import Clip, SOLE

cs = lambda a, b, c: (a, b, c, 1)
# the posture "front" of ui/app/alive/body.js: every fall starts in it and every get-up ends in it
FRONT = dict(hip=(-.03, 0, -.03), pel=(-2, 2, 0), chest=(0, 3, 0), head=(0, 4, 0), hL=cs(.13, .40, -.47), hR=cs(.13, .40, -.47), eL=(-.7, .9, -.5), eR=(-.7, .9, -.5), tL=(30,), tR=(18,), bL=(0, 0), bR=(0, 0), gL=(.75,), gR=(.72,), uL=(3, 1), uR=(3, 1), kfL=0, kfR=0, lie=(0, 0, 0), jaw=0)
FOOT = dict(L=(.05, .185, 10), R=(-.05, -.185, -16))
SAG = dict(hip=(-.03, 0, -.07), pel=(-2, 6, 0), chest=(0, 14, 2), head=(4, 30, 6), hL=cs(.10, .33, -.56), hR=cs(.10, .33, -.56), gL=.45, gR=.45, uL=(8, -8), uR=(8, -8))
CLIPS = {}
KN = 20                                                     # kneeling: from here the trunk is as free as the limbs
KNEE_TONE = {20: {'': .4, 'thigh': .02, 'shin': .01, 'foot': .05, 'upperarm': .04, 'forearm': .04, 'neck': .08}, 32: {'': .3, 'thigh': .012, 'shin': .006, 'foot': .05, 'upperarm': .03, 'forearm': .03, 'neck': .05}, 46: .05, 60: .012, 110: .012}
KNEE_FALL = dict(v0=(-0.0356, 0.0222, -0.0038), spin=(-1.7484, -1.8492, 0.3722), stiff=2, mu=2.2048)


def clip(fn):
    CLIPS[fn.__name__] = fn
    return fn


def start(name, n, rest, note):
    c = Clip(name, n, start=False, end=False, cells=24, note=note, body=True, rest=rest)
    c.k(0, loose=0, **{**FRONT, **SAG})
    for s in 'LR':
        x, y, w = FOOT[s]; c.fk(s, 0, x, y, SOLE, w, 0)
    return c


def legs(c, f, L, R):
    for s, q in (('L', L), ('R', R)):
        c.legkey(s, f, *q)


def limp(c, f0, f1=None):
    """The feet are no longer on the floor by agreement: legs hang on the pelvis."""
    for s in 'LR':
        c.k(f0, **{'kf' + s: 0}); c.k(f0 + 2, **{'kf' + s: 1})


@clip
def knees():
    """Straight down on both knees, a moment upright on them, then over onto his left side.
    The trunk is keyed as far as the point of no return (a free fall, the thud, the tilt); from there it is as free as the limbs are all along."""
    c = start('knees', 110, 94, 'onto the knees, then over to the side')
    for f in range(2, 12):                                     # the knees no longer carry him: free fall
        c.k(f, hip=(-.03 + .22 * ((f - 2) / 10) ** 1.5, 0, -.07 - .0045 * (f - 2) ** 2))
    c.k(12, 'hit', hip=(.19, 0, -.405)); c.k(14.5, hip=(.185, 0, -.390)); c.k(17, hip=(.17, .004, -.41)); c.k(22, hip=(.16, .02, -.41))
    c.k(12, pel=(-2, 2, 0), chest=(0, 6, 2)); c.k(15, pel=(-2, 10, 0), chest=(0, 26, 3), head=(4, 52, 6)); c.k(19, pel=(-2, 4, -1), chest=(0, 13, 0), head=(6, 40, 0)); c.k(23, pel=(-3, 4, -4), chest=(0, 14, -5), head=(8, 46, -10))
    c.k(30, hip=(.16, .05, -.41), pel=(-3, 4, -14), chest=(0, 14, -18), head=(8, 46, -22))
    side = dict(pel=(-4, 4, -84), chest=(-6, 12, -88), head=(0, 26, -80), hL=cs(.36, .30, -.30), hR=cs(.40, .16, -.36), gL=.4, gR=.4)
    c.k(12, hL=cs(.10, .34, -.55), hR=cs(.10, .34, -.55)); c.k(46, hip=(.05, .62, -.72), **side); c.k(110, hip=(.05, .62, -.72), **side)
    for s, x, y, w in (('L', .02, .185, 10), ('R', -.06, -.185, -16)):
        c.fk(s, 4, *FOOT[s][:2], SOLE, w, 8); c.fk(s, 12, -.04, y, SOLE, w * .5, 62); c.fk(s, 30, -.05, y, SOLE, w * .5, 64)
        c.k(33, **{'kf' + s: 0}); c.k(37, **{'kf' + s: 1})
    legs(c, 36, (-.30, .02, -.44, 66), (-.24, .02, -.48, 60)); legs(c, 110, (-.22, .02, -.50, 55), (-.02, .0, -.54, 40))
    s = S.solve(c)
    sim = falls.simulate(s, KN, 110, KNEE_TONE, **KNEE_FALL)
    return c, falls.on_floor(c, knelt(c, s, sim), 4, 110)


def knelt(c, s, sim):
    """The simulated boot is one stiff piece: standing on its toes it starts too high. Let the body down by that much
    and leave the toes bent until he tips over: given back while he still kneels, it would lift him."""
    D, X = sim; X = X.copy(); n = len(X); w = 1 - S.smooth(np.clip((np.arange(n) - 16) / 14, 0, 1)); X[:, :, 2] -= (w * (X[1, 0, 2] - s['X'][KN, S.RIG.i['hips'], 2]))[:, None]; X[0] = X[1]
    o = falls.replace(c, s, KN, 110, (D, X), 4, 0); Q = o['Q'].copy()
    for q in 'LR':
        i = S.RIG.i['toe_' + q]; Q[KN:, i] = S.m2q(S.mix(S.q2m(Q[KN:, i]), S.q2m(np.repeat(s['Q'][KN:KN + 1, i], 111 - KN, 0)), w))
    return falls.finish(c, o, Q, o['hips'].copy())


@clip
def seat():
    """The knees give, he lands on his seat, sits for a breath and rolls out onto his back."""
    c = start('seat', 100, 84, 'onto the seat, then onto the back')
    sit = dict(hip=(-.42, 0, -.74), pel=(-2, -14, 0), chest=(0, 14, 2), head=(6, 34, 6), hL=cs(.10, .40, -.50), hR=cs(.10, .40, -.50), gL=.4, gR=.4)
    c.k(14, **sit); c.k(26, **sit)
    lie = dict(hip=(-.40, 0, -.75), pel=(-4, -88, 0), chest=(-2, -84, 2), head=(-16, -70, 6), hL=cs(.14, .70, -.10), hR=cs(.10, .72, -.14), gL=.35, gR=.35)
    c.k(46, **lie); c.k(100, **lie); limp(c, 2)
    legs(c, 0, (0, .02, -.76, -4), (0, .02, -.76, -4)); legs(c, 14, (.50, .08, -.30, 0), (.48, .10, -.34, 0)); legs(c, 26, (.52, .08, -.34, 0), (.50, .10, -.38, 0)); legs(c, 46, (.40, .12, -.62, 10), (.22, .16, -.68, 20)); legs(c, 100, (.40, .12, -.62, 10), (.22, .16, -.68, 20))
    s = S.solve(c)
    sim = falls.simulate(s, 1, 100, {1: {'': .5, 'thigh': .05, 'shin': .02, 'foot': .10, 'upperarm': .2, 'forearm': .2}, 14: {'': .45, 'thigh': .10, 'shin': .04, 'foot': .05, 'upperarm': .2, 'forearm': .2, 'neck': .08}, 20: {'': .35, 'thigh': .02, 'shin': .02, 'upperarm': .2, 'forearm': .2, 'neck': .05}, 34: {'': .06, 'thigh': .02, 'shin': .02, 'upperarm': .2, 'forearm': .2}, 46: {'': .02, 'upperarm': .1, 'forearm': .1}, 60: .01, 100: .01},
                         v0=(-0.0118, 0.0018, -0.0024), spin=(0.4968, -0.9785, -0.9781), mu=2.0883)
    return c, falls.on_floor(c, falls.replace(c, s, 1, 100, sim, 3, 0), 4, 100)


@clip
def face():
    """He tips forward like a tree, the knees fold at the last moment, and the chest hits the floor."""
    c = start('face', 100, 84, 'face down')
    tip = dict(hip=(.02, 0, -.20), pel=(-4, 24, 0), chest=(-4, 34, 3), head=(6, 60, 10), hL=cs(.10, .36, -.54), hR=cs(.10, .36, -.54), gL=.4, gR=.4)
    c.k(14, **tip)
    lie = dict(hip=(.30, 0, -.74), pel=(-4, 86, 0), chest=(-4, 88, 3), head=(40, 80, 10), hL=cs(.10, .55, .16), hR=cs(.02, .42, -.52), gL=.35, gR=.35)
    c.k(34, **lie); c.k(100, **lie); limp(c, 2)
    legs(c, 0, (0, .02, -.76, -4), (0, .02, -.76, -4)); legs(c, 14, (-.14, .04, -.66, 20), (-.20, .05, -.62, 26)); legs(c, 34, (-.06, .06, -.74, 60), (-.16, .10, -.70, 60)); legs(c, 100, (-.06, .06, -.74, 60), (-.16, .10, -.70, 60))
    s = S.solve(c)
    sim = falls.simulate(s, 1, 100, {1: {'': .6, 'thigh': .20, 'shin': .12, 'foot': .02, 'upperarm': .03, 'forearm': .03}, 14: {'': .6, 'thigh': .30, 'shin': .12, 'foot': .02, 'upperarm': .03, 'forearm': .03, 'neck': .06}, 24: {'': .30, 'thigh': .15, 'shin': .03, 'upperarm': .03, 'forearm': .03, 'neck': .04}, 34: {'': .03, 'upperarm': .015, 'forearm': .015}, 46: .01, 100: .01},
                         v0=(0.0083, -0.0073, -0.0003), spin=(-0.4628, 2.4015, -0.0125), kicks=[(12, 'spine_03', (.04, .004, 0), None)], mu=1.9055)
    return c, falls.on_floor(c, falls.replace(c, s, 1, 100, sim, 3, 0), 4, 100)


def lying(c, name, at, keep, fade):
    """The get-up begins in the very pose in which the fall `name` left him: that pose is laid over the first frames of the
    keyed clip and fades into it. at: stage x, y of the pelvis; the fall is turned so that the trunk points as keyed."""
    f, s = fallen(name); n = keep + fade; o = S.solve(c); I = S.RIG.i; D, X = s['D'], s['X0']
    head = lambda x: math.atan2(*(x[I['spine_03']] - x[I['hips']])[[1, 0]]); a = head(o['X'][0]) - s['way']; T = S.rz(np.array(math.degrees(a)))
    p = X[0].copy(); X = (X - p * [1, 1, 0]) @ T.T + np.array([*(o['X'][0, I['hips'], :2] if at is None else at), 0]); c.info['turn'] = math.degrees(a)
    m = n + 1; o = falls.replace(c, o, 0, n, (np.repeat((T @ D)[None], m, 0), np.repeat(X[None], m, 0)), 0, fade)
    return c, falls.on_floor(c, o, 0, c.n - 14)


_fallen = {}


def fallen(name):
    """Last pose of a fall as the 14 simulated parts."""
    if name not in _fallen:
        c, s = CLIPS[name](); f = c.info['rest']; r = S.RIG; I = r.i; s = dict(s)
        s['D'] = np.stack([s['G'][f, I[b[0]]] @ r.R[I[b[0]]].T for b in falls.BODIES]); s['X0'] = np.stack([s['X'][f, I[b[0]]] for b in falls.BODIES])
        v = s['X'][f, I['spine_03']] - s['X'][f, I['hips']]; s['way'] = math.atan2(v[1], v[0]); _fallen[name] = c, s
    return _fallen[name]


END = .42                                                   # he stands this far in front of the spot on which he knelt


def rise(c, t, n):
    """From both knees: the right boot goes in front, a glove pushes on that knee, the hips come up, the left boot follows."""
    k = lambda f, **kw: c.k(t + f, **kw)
    k(0, hip=(.17, 0, -.50), pel=(0, 8, 0), chest=(0, 18, 0), head=(2, 24, 0), hL=cs(.16, .34, -.52), hR=cs(.16, .34, -.52), gL=.5, gR=.5)
    c.fk('L', t, -.05, .185, SOLE, 6, 60); c.fk('R', t, -.06, -.185, SOLE, -6, 60)
    c.fk('L', t + 24, -.05, .185, SOLE, 6, 60)
    k(6, hip=(.16, .06, -.49), pel=(4, 6, -7), chest=(4, 16, -4), head=(4, 16, 2), hL=cs(.18, .38, -.50), hR=cs(.26, .34, -.44))
    c.fk('R', t + 3, -.06, -.19, SOLE + .10, -10, 58); c.fk('R', t + 6, .02, -.21, SOLE + .20, -10, 36); c.fk('R', t + 9, .18, -.23, SOLE + .20, -10, 14); c.fk('R', t + 14, END - .05 + .05, -.185, SOLE, -16, 0, m='hit')
    k(14, hip=(.17, .03, -.49), pel=(0, 14, -2), chest=(0, 28, 0), head=(2, 14, 0), hR=cs(.34, .22, -.46), hL=cs(.20, .38, -.50), eR=(-.5, .9, -.3))
    k(20, hip=(.20, .0, -.47), pel=(0, 22, 0), chest=(0, 42, 0), head=(2, 26, 0), hR=cs(.36, .20, -.40), hL=cs(.22, .38, -.48), gR=.8)
    k(30, hip=(.30, -.02, -.24), pel=(0, 26, 2), chest=(0, 44, 2), head=(2, 26, 0), hR=cs(.34, .22, -.46), hL=cs(.16, .40, -.50))
    c.fk('L', t + 28, -.05, .185, SOLE, 10, 50); c.fk('L', t + 31, .04, .20, SOLE + .10, 10, 40); c.fk('L', t + 35, .28, .21, SOLE + .13, 10, 8); c.fk('L', t + 40, END + .05, .185, SOLE, 10, 0, m='hit')
    c.fk('R', t + 40, END, -.185, SOLE, -16, 0)
    k(42, hip=(END - .05, 0, -.11), pel=(-1, 12, 0), chest=(0, 22, 1), head=(0, 18, 0), hR=cs(.18, .38, -.50), hL=cs(.15, .40, -.48))
    e = dict(FRONT); e['hip'] = (END - .03, 0, -.03); k(56, **e); k(n - t, **e)
    c.fk('L', n, END + .05, .185, SOLE, 10, 0); c.fk('R', n, END - .05 + .05, -.185, SOLE, -16, 0)


def world(c, s, pts):
    """Glove on the floor: [(frame, x, y, z, weight)]"""
    c.w[s] = [(f, (x, y, z), '') for f, x, y, z, _ in pts]
    for f, x, y, z, w in pts:
        c.k(f, **{'k' + s: w})


@clip
def knees_up():
    """From the side: the near glove finds the floor, pushes the trunk up over the knees, he kneels for a moment and stands up."""
    t = 40; n = t + 62; c = Clip('knees_up', n, start=False, end=False, cells=24, note='from the side', body=True, end_x=END)
    c.k(0, loose=0, **{**FRONT, **dict(hip=(.12, .30, -.72), pel=(-4, 6, -78), chest=(-4, 14, -84), head=(0, 24, -70), hL=cs(.40, .30, -.20), hR=cs(.30, .24, -.40))})
    c.k(12, hip=(.12, .28, -.70), pel=(-4, 10, -72), chest=(-2, 20, -70), head=(0, 26, -46), hL=cs(.40, .34, -.16), hR=cs(.40, .16, -.34))
    c.k(24, hip=(.12, .20, -.62), pel=(0, 16, -50), chest=(4, 34, -42), head=(4, 30, -20), hL=cs(.38, .34, -.40), hR=cs(.42, .20, -.40))
    c.k(33, hip=(.15, .06, -.51), pel=(0, 16, -14), chest=(2, 34, -14), head=(4, 34, -4), hL=cs(.30, .36, -.50), hR=cs(.36, .26, -.46))
    world(c, 'L', [(8, .46, .80, .05, 0), (14, .46, .78, .045, 1), (31, .46, .70, .045, 1), (37, .40, .55, .20, 0)])
    for s, y in (('L', .185), ('R', -.185)):
        c.fk(s, 0, -.05, y, SOLE + .04, 0, 62); c.k(0, **{'kf' + s: 1}); c.k(20, **{'kf' + s: 1}); c.k(33, **{'kf' + s: 0})
    legs(c, 0, (.10, .02, -.40, 60), (.16, .02, -.44, 50)); legs(c, 20, (.02, .03, -.30, 72), (.06, .03, -.32, 70)); legs(c, 34, (-.10, .04, -.31, 60), (-.12, .04, -.31, 60))
    rise(c, t, n)
    return lying(c, 'knees', None, 4, 26)


@clip
def face_up():
    """A push-up: both gloves under the shoulders, the chest comes off the floor, the hips go back over the knees, he stands up."""
    t = 48; n = t + 62; c = Clip('face_up', n, start=False, end=False, cells=24, note='from the front', body=True, end_x=END)
    c.k(0, loose=0, **{**FRONT, **dict(hip=(.56, 0, -.76), pel=(0, 88, 0), chest=(0, 90, 0), head=(10, 78, 0), hL=cs(.10, .42, -.30), hR=cs(.10, .42, -.30))})
    c.k(14, hip=(.56, 0, -.76), pel=(0, 88, 0), chest=(0, 84, 0), head=(6, 56, 0), hL=cs(.30, .42, -.10), hR=cs(.30, .42, -.10), eL=(-.8, .7, .3), eR=(-.8, .7, .3), gL=.4, gR=.4)
    c.k(25, hip=(.54, 0, -.70), pel=(0, 74, 0), chest=(0, 60, 0), head=(4, 34, 0), hL=cs(.44, .32, -.20), hR=cs(.44, .32, -.20))
    c.k(34, hip=(.36, 0, -.54), pel=(0, 50, 0), chest=(0, 56, 0), head=(2, 44, 0), hL=cs(.46, .30, -.26), hR=cs(.46, .30, -.26))
    c.k(42, hip=(.18, 0, -.49), pel=(0, 22, 0), chest=(0, 38, 0), head=(2, 40, 0), hL=cs(.30, .32, -.46), hR=cs(.30, .32, -.46))
    for s, y in (('L', .40), ('R', -.40)):
        world(c, s, [(8, .90, y, .06, 0), (15, .90, y, .045, 1), (35, .90, y, .045, 1), (43, .57, y, .22, 0)])
    for s, y in (('L', .185), ('R', -.185)):
        c.fk(s, 0, -.05, y, SOLE + .04, 0, 62); c.k(0, **{'kf' + s: 1}); c.k(26, **{'kf' + s: 1}); c.k(38, **{'kf' + s: 0})
    legs(c, 0, (0, .04, -.77, 70), (0, .04, -.77, 70)); legs(c, 16, (.02, .04, -.75, 60), (.02, .04, -.75, 60)); legs(c, 27, (.08, .04, -.56, 30), (.08, .04, -.56, 30)); legs(c, 38, (-.02, .04, -.34, 40), (-.02, .04, -.34, 40))
    rise(c, t, n)
    return lying(c, 'face', None, 4, 14)


@clip
def seat_up():
    """From the back: chin in, the left heel is dragged in, he rolls over the right hip onto his elbow (the side that is seen), hangs there for a breath of effort,
    pushes the trunk up over the glove, sits, draws the right boot in, rocks forward over both and stands up. One glove and one boot are always on the floor."""
    n = 126; c = Clip('seat_up', n, start=False, end=False, cells=24, note='from the back', body=True, end_x=0)
    c.k(0, loose=0, **{**FRONT, **dict(hip=(-.44, 0, -.76), pel=(0, -88, 0), chest=(0, -84, 0), head=(0, -66, 0), hR=cs(.14, .60, -.20), hL=cs(.14, .60, -.20))})
    c.k(10, hip=(-.44, 0, -.76), pel=(0, -87, 2), chest=(0, -80, 3), head=(0, -46, 0), hR=cs(.10, .52, -.34), hL=cs(.14, .56, -.30))
    c.k(17, hip=(-.44, -.01, -.76), pel=(-2, -78, 7), chest=(-4, -66, 12), head=(-2, -34, 6), hL=cs(.32, .40, -.30))
    c.k(25, hip=(-.44, -.02, -.758), pel=(-5, -64, 13), chest=(-9, -46, 20), head=(-4, -14, 8), hR=cs(-.06, .48, -.44), hL=cs(.36, .26, -.42))
    c.k(31, hip=(-.44, -.02, -.758), pel=(-5, -62, 13), chest=(-9, -43, 19), head=(-4, -6, 8), hL=cs(.36, .26, -.44))
    c.k(36, hip=(-.44, -.02, -.758), pel=(-5, -65, 14), chest=(-9, -47, 21), head=(-6, -18, 10), hL=cs(.36, .27, -.42), gR=.9)
    c.k(47, hip=(-.43, -.01, -.756), pel=(-7, -36, 8), chest=(-12, -12, 12), head=(-4, 2, 4), hR=cs(-.10, .50, -.42), hL=cs(.38, .25, -.42))
    c.k(55, hip=(-.42, 0, -.755), pel=(-8, -20, 2), chest=(-10, 8, 3), head=(-6, 20, -2), hR=cs(-.06, .50, -.44), hL=cs(.38, .24, -.34))
    c.k(63, hip=(-.41, 0, -.75), pel=(-6, -16, 0), chest=(-8, 14, 0), head=(-2, 14, 0), hL=cs(.36, .26, -.38))
    c.k(73, hip=(-.33, -.01, -.64), pel=(-4, 24, 0), chest=(-6, 50, 0), head=(-2, 26, 0), hR=cs(.06, .46, -.48), hL=cs(.40, .24, -.36), eL=(-.5, .9, -.3))
    c.k(82, hip=(-.13, .0, -.44), pel=(-2, 38, 0), chest=(-2, 62, 0), head=(-2, 34, 0), hR=cs(.30, .36, -.46), hL=cs(.36, .26, -.42), gL=.8)
    c.k(90, hip=(-.07, 0, -.30), pel=(0, 34, 0), chest=(0, 54, 0), head=(-2, 30, 0), hR=cs(.30, .34, -.48), hL=cs(.34, .30, -.46))
    c.k(104, hip=(-.05, 0, -.08), pel=(1, 10, 0), chest=(0, 18, 0), head=(0, 14, 0), hR=cs(.15, .40, -.48), hL=cs(.15, .40, -.48))
    c.k(118, **FRONT); c.k(n, **FRONT)
    world(c, 'R', [(8, -.62, -.54, .08, 0), (18, -.64, -.54, .045, 1), (72, -.64, -.54, .045, 1), (79, -.36, -.52, .16, 0)])
    legs(c, 0, (.24, .14, -.70, 14), (.30, .10, -.66, 10)); legs(c, 12, (.40, .10, -.50, 8), (.40, .10, -.64, 8)); legs(c, 24, (.40, .06, -.26, 14), (.44, .06, -.30, 10))
    x = FOOT['L'][0]; c.fk('L', 0, .34, .19, SOLE + .02, 10, -14); c.fk('L', 8, .30, .19, SOLE + .02, 10, -14); c.fk('L', 20, .04, .19, SOLE + .01, 10, -8, m='hit'); c.fk('L', 24, .03, .19, SOLE, 10, 0, m='hit')
    c.fk('L', 62, .03, .19, SOLE, 10, 0); c.fk('L', 65, 0, .187, SOLE + .05, 10, 3); c.fk('L', 69, x, .185, SOLE, 10, 0, m='hit'); c.fk('L', n, x, .185, SOLE, 10, 0); c.k(0, kfL=1); c.k(4, kfL=1); c.k(12, kfL=0)
    x = FOOT['R'][0]; c.fk('R', 0, .40, -.20, SOLE + .03, -12, -22); c.fk('R', 48, .40, -.20, SOLE + .03, -12, -22); c.fk('R', 53, .24, -.19, SOLE + .06, -14, -6); c.fk('R', 59, x, -.185, SOLE, -16, 0, m='hit'); c.fk('R', n, x, -.185, SOLE, -16, 0); c.k(0, kfR=1); c.k(4, kfR=1); c.k(14, kfR=0)
    return lying(c, 'seat', None, 4, 14)


PARTS = [('knee', 'kneecap_', .9), ('knee', 'shin_', .7), ('hip', 'thigh_', .6), ('seat', 'hips', 1.2), ('back', 'spine_0', 1.4), ('shoulder', 'pauldron_', 1.0), ('shoulder', 'upperarm_', .9), ('forearm', 'forearm_', .6), ('hand', 'hand_', .4), ('head', 'head', .9), ('foot', 'foot_', .4)]


def contacts(c, s, a=1):
    """[frame, part, side, strength, stage x forward, y left]: a part that comes down and stays reaches the floor. Strength from its speed and weight."""
    r = S.RIG; o = []
    for part, stem, w in PARTS:
        for q in ('L', 'R') if stem.endswith('_') else ('',):
            bs = [b for b in S.HULL if b in r.i and (b == stem + q or not q and b.startswith(stem))]
            if not bs:
                continue
            z = np.full(len(s['G']), 9.); at = np.zeros((len(z), 2))
            for b in bs:
                i = r.i[b]; P = s['X'][:, i][:, None] + np.einsum('nij,kj->nki', s['G'][:, i] @ r.R[i].T, S.HULL[b] - r.h[i]); k = P[..., 2].argmin(1); y = P[np.arange(len(z)), k]; at = np.where((y[:, 2] < z)[:, None], y[:, :2], at); z = np.minimum(z, y[:, 2])
            v = np.concatenate([[0], z[:-1] - z[1:]])           # downward speed
            for f in range(max(a, 2), len(z) - 1):
                w0 = max(v[f], v[f - 1], v[f - 2]); w1 = v[f + 1]
                if z[f] < (.11 if part == 'knee' else .075) and w0 > .010 and w1 < .35 * w0 and v[f] > w1 and z[max(0, f - 8):f].max() > z[f] + .03:
                    o.append([f, part, q, round(float(np.clip(w0 * 13 * w + .06, .06, 1)), 2), *at[f].round(2).tolist()])
    o.sort(key=lambda e: e[0]); keep = []
    for e in o:                                                # one thud per part and moment
        if e[1] == 'back' and c.name == 'face': e[1] = 'chest'
        if not any(k[1:3] == e[1:3] and e[0] - k[0] < 7 for k in keep): keep.append(e)
    return keep


def bake(out):
    import base64
    import json
    import export_clips as E
    r = S.RIG; N = r.names; C = E.C
    W = [np.linalg.inv(np.block([[C, np.zeros((3, 1))], [np.zeros((1, 3)), 1]])) @ np.block([[r.R[i], r.h[i][:, None]], [np.zeros((1, 3)), 1]]) for i in range(len(N))]
    L = [W[i] if r.parent[i] < 0 else np.linalg.inv(W[r.parent[i]]) @ W[i] for i in range(len(N))]; use = [i for i, b in enumerate(N) if not E.driven(b)]; res = {}
    for n in ('knees', 'seat', 'face', 'knees_up', 'seat_up', 'face_up'):
        c, s = CLIPS[n](); m = c.info.get('rest', c.n) + 1; tr, buf = [], []
        if n.endswith('_up'):                                  # the stage frame of the fall, in which this get-up begins
            f, g = _fallen[n[:-3]]; h = g['X0'][0]; p = s['X'][0, S.RIG.i['hips']]
        for i in use:
            q = S.m2q(L[i][:3, :3][None] @ S.q2m(s['Q'][:m, i]))
            for k in range(1, m):
                if (q[k] * q[k - 1]).sum() < 0: q[k] *= -1
            still = np.abs(q - q[0]).max() < 1.5e-3; tr.append(0 if still else 1); buf.append(np.round((q[:1] if still else q)[:, [1, 2, 3, 0]] * 32767).astype('<i2').ravel())
        H = s['X'][:m, r.i['hips']] @ C; H = np.stack([H[:, 0], H[:, 1], H[:, 2]], 1)
        d = dict(n=m - 1, moving=tr, hips=np.round(H, 4).ravel().tolist(), hits=contacts(c, s, 1) if 1 else [], data=base64.b64encode(np.concatenate(buf).tobytes()).decode())
        if n.endswith('_up'):
            a = -math.radians(c.info['turn']); T = S.rz(np.array(math.degrees(a))); o = h - T @ p                  # get-up stage -> stage of the fall
            d.update(turn=round(math.degrees(a), 2), off=[round(float(o[0]), 4), round(float(o[1]), 4)], end=c.info['end_x'])
        d['hits'] = [e for e in d['hits'] if e[0] < m]; res[n] = d; print(n, m, 'moving', sum(tr), 'of', len(tr), 'hits', d['hits'])
    with open(out, 'w') as f:
        f.write('// Made by art/anim/power.py: his collapses and the way up again, 30 pictures a second, 16 bit local rotations (x y z w), hips in the frame of the root.\nexport const BONES = ' + json.dumps([N[i] for i in use]).replace('"', "'") + '\nexport const FALLS = {\n' + ',\n'.join(f"  {k}: {json.dumps(v, separators=(',', ':'))}" for k, v in res.items()) + '\n}\n')
    print(os.path.getsize(out), 'bytes')


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] != '--sheet':
        bake(a[0])
    else:
        import preview; o = dict(zip([q[2:] for q in a[3::2]], a[4::2])); c, s = CLIPS[a[2]]()
        preview.sheet([(c, s, None)], cols=int(o.get('cols', 8)), w=int(o.get('w', 300)), h=250, ppm=float(o.get('ppm', 88)), out=a[1], view=o.get('view'), frames=[int(x) for x in o['frames'].split(',')] if 'frames' in o else None, cx=float(o.get('cx', 0)), cz=.75)
        X = s['X']; I = S.RIG.i
        for f in range(0, c.n + 1, 6): print(f, 'hips', X[f, I['hips']].round(2), 'chest', X[f, I['spine_03']].round(2), 'head', X[f, I['head']].round(2))
