"""VIPER's own clips on top of the shared set, then the shared exporter.

    KB_BODY=viper KB_ANIM_WORK=WORK python own.py ANIM_COPY OUT.glb [clip ...]

ANIM_COPY is a copy of v2/art/anim with VIPER's rig in it (dry/rig.py). Nothing shared is changed: her
stance is patched into the table in memory, and idle, intro, select, taunt and both win poses are
replaced here. One idea runs through all of them: the head hangs still like a lamp, everything below
it moves as one slow wave from the skull to the tail."""
import math
import os
import sys
import numpy as np

anim = os.path.abspath(sys.argv[1])
sys.path[:0] = [anim, anim + '/../kit', anim + '/tools']
import styles                                                                     # noqa: E402
styles.STYLES['viper'].update(hip=(-.04, -.03, -.255), pel=(-50, 14, 2), chest=(-48, 27, 4), head=(-4, 1, -3),
                              hL=(.52, .24, .05), hR=(.36, .30, -.03), eL=(-.25, .95, -.9), eR=(-.5, 1, -.6), gL=.30, gR=.35, beat=72)
import solver as S                                                                # noqa: E402
import clips as K                                                                 # noqa: E402
import falls                                                                      # noqa: E402
# the shared fall keeps thighs and arms apart for a frame of Volt's width; hers is slim, the same distances hold her legs in the air
_src = open(anim + '/falls.py').read()
for a_, b_ in (("'shin_R', .20)", "'shin_R', .12)"), ("'thigh_R', .19)", "'thigh_R', .10)"), ("'thigh_L', .22)", "'thigh_L', .15)"), ("'thigh_R', .22)", "'thigh_R', .15)"), ("'foot_R', .20)", "'foot_R', .13)"),
               ("'spine_03', .30)", "'spine_03', .20)"), ("'head', .26)", "'head', .20)")):
    assert a_ in _src, a_
    _src = _src.replace(a_, b_)
exec(compile(_src, anim + '/falls.py', 'exec'), falls.__dict__)
from solver import STANCE, FEET                                                   # noqa: E402

add = K._add
TAU = 2 * math.pi


def lamp(c, share=.9, ref=None, fade=0):
    """Hold the head where it is while the trunk moves: solve once, give the way of the head back to the hips."""
    s = S.solve(c)
    h = s['X'][:, S.RIG.i['head']] - s['root']
    d = -(h - (h[0] if ref is None else ref)) * share
    d[:, 2] *= .8
    if fade:
        t = np.arange(c.n + 1)
        d *= (S.smooth(t / fade) * S.smooth((c.n - t) / fade))[:, None]
    if c.loop:
        d[-1] = d[0]
    c.fit = d
    return c


def weave(c, n, b, per, amp=1.0, skip=()):
    """One wave runs down the body: neck and ribs lead, the pelvis answers a third of a turn later on
    a flat circle, the arms drift behind it."""
    for f in range(0, n, 3):
        if any(i < f < j for i, j in skip):
            continue
        p = TAU * f / per
        w = lambda ph, m=1: (math.sin(m * p - ph) + math.sin(ph)) * amp                # zero at frame 0
        q = lambda ph: (math.cos(p - ph) - math.cos(ph)) * amp
        c.k(f, hip=add(b['hip'], (.034 * w(.0), .040 * q(.0), -.014 * w(.6, 2))),
            pel=add(b['pel'], (5.0 * w(2.1), 6.5 * w(2.0), 3.0 * w(1.6))),
            chest=add(b['chest'], (-7.0 * w(.3), 7.0 * w(.0), -4.5 * w(.2))),
            hL=add(b['hL'], (.034 * w(2.6), .020 * w(2.0), .030 * w(2.9))),
            hR=add(b['hR'], (.026 * w(3.4), .024 * w(2.4), .034 * w(3.6))),
            uL=add(b['uL'], (2 * w(1.2), 3 * w(1.5))), uR=add(b['uR'], (2 * w(2.2), 3 * w(2.4))))


# the shared crouch hangs the forearms through her long thighs: claws in front of the knee instead
K.DUCK.update(hL=(.47, .24, -.36), hR=(.25, -.40, -.36))


def idle():
    """Two slow circles. Nothing in her is in a hurry; only the head corrects itself, twice, in two ticks."""
    n = 144
    c = S.Clip('idle', n, loop=True, cells=12, note='loop, two circles of 72 frames; the head stays level')
    for ch in c.ch:
        c.ch[ch] = []
    b = STANCE
    c.k(0, **b)
    weave(c, n, b, 72)
    y, p, r = b['head']
    for f, *v in ((0, 0, 0, 0), (40, 0, 0, 0), (43, 0, 0, 9), (92, 0, 0, 9), (95, 3, 2, -7), (134, 3, 2, -7), (138, 0, 0, 0)):
        c.k(f, head=(y + v[0], p + v[1], r + v[2]))
    for s in 'LR':
        c.foot[s] = []
    for f in range(0, n, 6):
        w = math.sin(TAU * f / 72)
        c.place('L', f, heel=3 * max(0, -w))
        c.place('R', f, heel=S.HEELUP['R'] + 5 * w)
    return lamp(c)


COIL = dict(hip=(-.07, -.02, -.440), pel=(-58, 26, 3), chest=(-66, 50, 4), head=(-20, 14, 0), hL=(.30, .10, -.12, 1), hR=(.26, .14, -.16, 1), eL=(-.5, 1, -.5), eR=(-.5, 1, -.5), tL=20, tR=20, gL=.75, gR=.75, uL=(10, 6), uR=(10, 6))


def intro():
    """Already there: coiled on the floor, claws folded. She rises without lifting the head's gaze, the hood
    opens rib by rib (own track in dry/moves.py), then the claws unfold one after the other."""
    c = S.Clip('intro', 70, start=False, cells=12, note='ends in idle frame 0', cz=.95)
    c.k(0, **{**STANCE, **COIL})
    c.k(9, chest=add(COIL['chest'], (0, 2, 0)), hip=add(COIL['hip'], (0, 0, -.008)), head=(-20, 14, 0))
    c.k(14, head=(-6, 6, 10))
    c.k(24, pel=(-60, 8, 4), hip=(-.10, .02, -.385), chest=(-62, 46, 2), hL=(.31, .11, -.10, 1), hR=(.27, .15, -.14, 1))
    c.k(34, pel=(-46, 4, -3), hip=(-.03, -.05, -.300), chest=(-66, 28, -3), head=(-6, 4, 10), gL=.7, gR=.75)
    c.k(42, pel=(-44, 18, 0), hip=(.01, -.04, -.215), chest=(-44, 12, 6), head=(-6, -2, -8), hL=(.38, .30, .04, 1), eL=(-.2, .9, -.8), gL=.1)
    c.k(47, hR=(.24, .40, -.02, 1), eR=(-.5, 1, -.6), gR=.1)
    c.k(52, pel=(-52, 19, 3), hip=(-.02, -.02, -.235), chest=(-42, 20, 6), head=(-5, 2, -8), hL=(.58, .22, .02, 1), gL=.2)
    c.k(58, pel=(-53, 15, 2), hip=(-.05, -.03, -.285), chest=(-52, 34, 3), head=(-4, 3, -3), hR=(.40, .30, -.06, 1), gR=.2)
    c.k(62, hL=(.52, .16, -.10, 1))
    for s in 'LR':
        c.foot[s] = []
        c.place(s, 0)
        c.hold(s, 70)
    c.events += [(47, 'hood', .8)]
    return c


def select():
    """On the turntable: upright, weaving, she counts the claws of one hand along her own forearm, then the
    head swings round to you and stays there while the body goes on moving."""
    n = 180
    c = S.Clip('select', n, loop=True, start=False, end=False, cells=12, note='loop')
    b = dict(STANCE, hip=(-.05, -.03, -.150), pel=(-36, 6, 3), chest=(-30, 14, 5), head=(-8, 2, 0), hL=(.35, .10, -.20, 1), hR=(.31, .06, -.02, 1), eL=(-.4, 1, -.45), eR=(-.2, 1, .10), tL=(60,), tR=(75,), gL=(.35,), gR=(.35,), uL=(6, 2), uR=(6, 6))
    c.k(0, **b)
    weave(c, n, b, 90, .85)
    # the counting hand walks from the wrist up to the elbow and back
    c.ch['hR'] = []
    for f in range(0, n, 6):
        u = .5 - .5 * math.cos(TAU * f / 90)
        c.k(f, hR=(.33 - .14 * u, -.02 + .13 * u, -.03 - .06 * u + .012 * math.sin(TAU * f / 15), 1))
    for f, *v in ((0, -8, 2, 0), (48, -8, 6, 6), (58, -58, 0, 12), (112, -58, 0, 12), (118, -58, 1, -10), (150, -56, 1, -10), (164, -8, 2, 0)):
        c.k(f, head=tuple(v))
    c.fk('L', 0, .24, .12, S.SOLE, -4, 0)
    c.fk('R', 0, -.24, -.15, S.SOLE, -52, 0)
    return lamp(c, .75)


WIN_A = dict(STANCE, hip=(-.06, -.02, -.450), pel=(-62, 24, 3), chest=(-70, 44, 6), head=(-6, 16, 24), hL=(.37, .09, -.05, 1), hR=(.27, .08, -.23, 1), eL=(-.4, 1, -.5), eR=(-.4, 1, -.5), tL=(20,), tR=(20,), gL=(.80,), gR=(.80,), uL=(10, 4), uR=(10, 4))
WIN_B = dict(STANCE, hip=(.0, -.02, -.090), pel=(-56, 0, 2), chest=(-58, 2, 5), head=(-54, 2, 10), hL=(.20, .42, -.47, 1), hR=(.12, .44, -.50, 1), eL=(-.7, .9, -.5), eR=(-.7, .9, -.5), tL=(0,), tR=(0,), gL=(.10,), gR=(.10,), uL=(-6, 6), uR=(-6, 6))


def win_a():
    """Sinks down where she stands, folds the claws, turns an ear to the loser and listens."""
    c = S.Clip('win_a', 150, end=False, cells=12, note='holds the last frame', cz=.95)
    c.k(10, hip=add(STANCE['hip'], (-.01, 0, .03)), head=(-4, 0, 0))
    c.k(26, chest=(-54, 40, 2), hL=(.44, .26, -.10, 1), hR=(.32, .34, -.14, 1), gL=.1, gR=.1)
    c.k(40, hip=(-.10, -.05, -.350), pel=(-50, 10, 5), chest=(-56, 48, -4), head=(-4, 4, 4))
    c.k(56, hip=(-.03, .01, -.420), pel=(-64, 30, -1), chest=(-72, 40, 8), hL=(.36, .10, -.06, 1), gL=.45)
    c.k(64, hR=(.31, .13, -.13, 1), gR=.45)
    c.k(72, **{k: WIN_A[k] for k in ('hip', 'pel', 'chest', 'hL', 'eL', 'gL', 'uL', 'tL')})
    c.k(80, **{k: WIN_A[k] for k in ('hR', 'eR', 'gR', 'uR', 'tR')})
    c.k(78, head=(-4, 6, 4)); c.k(86, head=(-6, 16, 24))
    c.k(108, hip=add(WIN_A['hip'], (.008, .006, .010)), chest=add(WIN_A['chest'], (2, -3, 0)), head=(-6, 16, 24))
    c.k(112, head=(-2, 18, 20)); c.k(130, hip=WIN_A['hip'], chest=WIN_A['chest'])
    c.k(150, **WIN_A)
    c.hold('L', 150); c.hold('R', 150)
    c.events += [(86, 'listen', .5)]
    return c


def win_b():
    """Uncoils to her full height, claws hang open; the hood snaps wide and only then the head comes round."""
    c = S.Clip('win_b', 150, end=False, cells=12, note='holds the last frame', cz=1.06)
    c.k(16, hip=(-.08, -.04, -.370), pel=(-54, 24, 2), chest=(-60, 46, 4), head=(-4, 10, 0), hL=(.42, .14, -.10, 1), hR=(.30, .20, -.16, 1))
    c.k(34, hip=(-.08, .02, -.260), pel=(-60, 2, 5), chest=(-46, 34, -5), head=(-4, 4, 0))
    c.k(48, hip=(.02, .0, -.150), pel=(-44, 8, -3), chest=(-60, 8, 6), head=(-6, -2, 0), hL=(.34, .42, -.24, 1), eL=WIN_B['eL'], gL=.05)
    c.k(54, hR=(.26, .46, -.28, 1), eR=WIN_B['eR'], gR=.05)
    c.k(62, hip=(.02, -.02, -.075), pel=(-56, -4, 2), chest=(-58, -6, 5), head=(-6, -6, 0), m='hit')
    c.k(72, **{k: WIN_B[k] for k in ('hip', 'pel', 'chest', 'hL', 'hR', 'uL', 'uR', 'tL', 'tR', 'gL', 'gR')})
    c.k(80, head=(-6, 0, 0)); c.k(90, head=WIN_B['head'])
    c.k(110, chest=add(WIN_B['chest'], (0, 4, 1)), hip=add(WIN_B['hip'], (0, .01, -.012)))
    c.k(122, head=WIN_B['head']); c.k(125, head=(-54, 4, -8)); c.k(140, head=(-54, 4, -8)); c.k(143, head=WIN_B['head'])
    c.k(150, **WIN_B)
    c.hold('L', 150); c.hold('R', 150)
    c.events += [(62, 'hood', 1.0)]
    return c


def hold(name, b, alt):
    n = 120
    c = S.Clip(name, n, loop=True, start=False, end=False, cells=12, note='loop after ' + name[:5], cz=1.0)
    c.k(0, **b)
    weave(c, n, b, 120, .42 if name[4] == 'a' else .75)
    for f, v in ((0, b['head']), (44, b['head']), (48, alt), (94, alt), (99, b['head'])):
        c.k(f, head=v)
    for s in 'LR':
        c.place(s, 0)
    return lamp(c, .8)


def taunt():
    """Points at your knee and tilts the head: that one next."""
    c = S.Clip('taunt', 72, cells=12, note='own clip, not in the shared list; starts and ends in idle', cz=.95)
    P = dict(hip=(-.02, -.02, -.330), pel=(-56, 20, 3), chest=(-70, 40, 6), hL=(.66, .10, -.10, 1), eL=(-.1, .8, -.7), tL=(60,), gL=(.10,), hR=(.20, .30, -.24, 1), gR=(.6,), uL=(14, 2))
    c.k(10, hip=(-.07, -.03, -.310), chest=(-42, 34, 2), hL=(.34, .20, -.06, 1), gL=.5, head=(-4, 4, 0))
    c.k(20, **{**P, 'hL': (.68, .10, -.08, 1)}, m='hit'); c.k(24, **P)
    c.k(26, head=(-4, 16, 0)); c.k(31, head=(-4, 16, 26)); c.k(38, hL=(.62, .11, -.13, 1)); c.k(42, hL=(.67, .10, -.10, 1)); c.k(47, hL=(.62, .11, -.13, 1)); c.k(51, hL=(.67, .10, -.10, 1))
    c.k(54, **{k: P[k] for k in P if k != 'hL'}); c.k(55, head=(-4, 16, 26)); c.k(60, head=(-4, 4, 0))
    c.hold('L', 72); c.hold('R', 72)
    return c


def low(fn, dz=-.075, dp=8):
    """The shared walk on her own height: deeper, the ribs hang forward, less swing in the shoulders."""
    def make():
        c = fn()
        c.ch['hip'] = [(f, add(v, (0, 0, dz)), m) for f, v, m in c.ch['hip']]
        c.ch['chest'] = [(f, (v[0] * .8 - 10, v[1] + dp, v[2]), m) for f, v, m in c.ch['chest']]
        c.ch['head'] = [(f, (v[0], v[1] - 8, v[2]), m) for f, v, m in c.ch['head']]
        for s, k in (('L', .022), ('R', -.022)):                                  # and wider: long feet pass each other
            c.foot[s] = [(f, (v[0], v[1] + k, *v[2:]), m) for f, v, m in c.foot[s]]
        return c
    return make


for f_ in (idle, intro, select, win_a, win_b, taunt):
    K.CLIPS[f_.__name__] = f_
K.CLIPS['win_a_hold'] = lambda: hold('win_a_hold', WIN_A, (-2, 18, -16))
K.CLIPS['win_b_hold'] = lambda: hold('win_b_hold', WIN_B, (-54, 4, -8))
for q_ in ('walk_f', 'walk_b'):
    K.CLIPS[q_] = low(K.CLIPS[q_])

# the two failed restarts jerk through arms and chest only: on her light legs the shared kick ends with a foot in the air
import inspect                                                                    # noqa: E402
for fn_, a_, b_ in (('ko', '39: .13', "39: {'': .13, 'thigh': .010, 'shin': .010}"), ('ko', '50.6: .09', "50.6: {'': .09, 'thigh': .010, 'shin': .010}"),
                    ('ko_floor', '29: .12', "29: {'': .12, 'thigh': .010, 'shin': .010}"), ('ko_floor', '45.6: .08', "45.6: {'': .08, 'thigh': .010, 'shin': .010}"),
                    ('ko_floor_over', '29: .12', "29: {'': .12, 'thigh': .010, 'shin': .010}"), ('ko_trip', '38: .12', "38: {'': .12, 'thigh': .010, 'shin': .010}"),
                    ('ko_air', '50: .12', "50: {'': .12, 'thigh': .010, 'shin': .010}")):
    t_ = _KO.setdefault(fn_, inspect.getsource(getattr(K, fn_))) if '_KO' in globals() else None
    if t_ is None:
        _KO = {fn_: inspect.getsource(getattr(K, fn_))}
        t_ = _KO[fn_]
    assert a_ in t_, (fn_, a_)
    _KO[fn_] = t_.replace(a_, b_)
for t_ in _KO.values():
    exec(compile(t_, anim + '/clips.py', 'exec'), K.__dict__)


def ankles(name):
    """Height of both ankles on the last frame."""
    s = K.solved(name)[1]
    return [round(float(s['X'][-1, S.RIG.i['foot_' + q], 2]), 3) for q in 'LR']


# open claws in every blow with the hand: hooked fingers, the wrist cocked back so that the forearm fang leads
_open = lambda n: n.startswith(('jab_', 'low_', 'airjab', 'upper', 'backfist'))
_solved = K.solved


def slide(fn):
    """Her Sidewinder: both arms are thrown back and up behind the hood, so that nothing crosses the one long line from the skull to the sole."""
    def make():
        c = fn()
        for ch in ('hL', 'hR', 'eL', 'eR', 'uL', 'uR', 'gL', 'gR', 'tL', 'tR'):
            c.ch[ch] = [q for q in c.ch[ch] if not 0 < q[0] < 25]
        for ch in ('wL', 'kL'):
            if ch in c.ch: c.ch[ch] = [q for q in c.ch[ch] if q[0] == 0]
        c.w['L'] = []
        c.k(2.5, hL=(.26, .36, -.30, 1), hR=(.20, .40, -.30, 1)); c.k(6, hL=(-.10, .56, -.10, 1), hR=(-.14, .52, .06, 1), eL=(-.6, 1, .2), eR=(-.6, 1, .3), gL=.1, gR=.1, tL=-30, tR=-30, uL=(-10, 6), uR=(-10, 10))
        c.k(9, hL=(-.22, .56, .02, 1), hR=(-.26, .46, .24, 1), m='hit'); c.k(18, hL=(-.20, .57, -.04, 1), hR=(-.24, .48, .18, 1), eL=(-.6, 1, .2), eR=(-.6, 1, .3), gL=.1, gR=.1, tL=-30, tR=-30, uL=(-10, 6), uR=(-10, 10)); c.k(22.5, hL=(.10, .46, -.30, 1), hR=(.06, .46, -.26, 1))
        return c
    return make


if 'sig_sidewinder' in K.CLIPS:
    K.CLIPS['sig_sidewinder'] = slide(K.CLIPS['sig_sidewinder'])


if __name__ == '__main__':
    import export_clips as X
    if len(sys.argv) > 3:
        X.names = lambda body, want=tuple(sys.argv[3:]): list(want)
    X.main(sys.argv[2])
    print('ankles on the last frame', {n: ankles(n) for n in K.CLIPS if n.startswith('ko') and n in K._cache})
    if len(sys.argv) == 3:
        import report
        report.main(sys.argv[2], os.path.dirname(os.path.abspath(sys.argv[2])))
