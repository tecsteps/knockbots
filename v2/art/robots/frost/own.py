"""FROST's own clips on top of the shared set, then the shared exporter. Nothing in art/anim is changed; his
stance, his trunk and his versions of single clips are patched in memory.

    KB_BODY=frost KB_ANIM_WORK=WORK FROST_JSON=frost.json python3 own.py ANIM_COPY OUT.glb [clip ...]

ANIM_COPY is a copy of v2/art/anim with rigs/frost.json dumped from frost.glb (README). One idea runs through all
of them: an inspector. The trunk turns in one piece, both elbows stand at the same angle, every gesture has a
beginning, an end and a pause between, and what he sees is entered on the slate of his left forearm. The fingertip
is solved onto the slate (write()), it does not wave in front of it."""
import inspect
import json
import math
import os
import sys
import numpy as np

anim = os.path.abspath(os.environ.get('KB_ANIM_DIR') or sys.argv[1])
sys.path[:0] = [anim, anim + '/../kit', anim + '/tools']
import styles                                                                     # noqa: E402
styles.STYLES['frost'].update(hip=(-.02, -.005, -.082), pel=(-13, 3, 0), chest=(-13, 6, 0), head=(-3, 3, 0),
                              hL=(.375, .385, -.345), hR=(.375, .385, -.345), eL=(-.45, 1, -.55), eR=(-.45, 1, -.55), tL=0., tR=0., bL=(0, 0), bR=(0, 0), gL=1., gR=1., uL=(2, 0), uR=(2, 0),
                              feet=dict(L=(.275, .222, -3), R=(-.165, -.232, -22)), heel=dict(L=0, R=0), beat=72, sway=.45, walk=(2, 7), tread=.8, bow=.16, lunge=.05,
                              guard=dict(hip=(-.060, -.005, -.165), pel=(-12, 6, 0), chest=(-10, 11, 0), head=(-2, 13, 0), hL=(.470, .125, .085, 1), hR=(.470, .125, .085, 1), eL=(.45, .30, -1), eR=(.45, .30, -1),
                                         tL=(12,), tR=(12,), uL=(10, 8), uR=(10, 8)))
import solver as S                                                                # noqa: E402

# the cabinet: half depth and half width by height above spine_03; wider than it is, because the solver thinks in ellipses and he has corners
S.BELLY['frost'] = dict(z=(-.20, -.15, -.06, .02, .06, .15, .30, .42, .48, .52, .56), rx=(.12, .14, .15, .200, .255, .270, .270, .262, .235, .19, .12), ry=(.12, .15, .16, .215, .265, .280, .280, .272, .235, .19, .12),
                        x=(0, 0, 0, .012, .018, .018, .018, .012, .01, .01, .01), wrist=dict(L=.112, R=.112), fore=dict(L=(.092, .118, .120), R=(.092, .118, .120)), upper=.080, step=.150)


def source(obj, *pairs):
    """A solver function with a few lines changed; fails loudly when the shared text has moved on."""
    t = inspect.getsource(obj)
    for a, b in pairs:
        assert a in t, (obj.__name__, a)
        t = t.replace(a, b)
    exec(compile(t, S.__file__, 'exec'), S.__dict__)


source(S.around, ("for t in ((.10, .28, .46, .64) if q == 'R' else ())", 'for t in ()'))             # that cylinder belongs to Brass
S.FOLLOW = .34                                                                    # the shoulder boxes rock with the arm ...
source(S.swing, ("a * w)", "a * (w + .30 * smooth((a - 40) / 60)))"))             # ... and get out of the way of a raised one
source(S._solve, ("(.35 if c.name.startswith('throw_lift') else 1)", '1'),        # his front is flat, hands reach across it
       (".15 + .17 * smooth((.20 - q_[:, 2]) / .22) + (.09 if s == 'R' else .03) * smooth((.02 - q_[:, 2]) / .12)", '-.13'),
       ("gap = .255 if s == 'L' else .275", 'gap = GAP'))
S.GAP = .125
import clips as K                                                                 # noqa: E402
import sigs                                                                       # noqa: E402
import falls                                                                      # noqa: E402
from solver import STANCE, FEET, HEELUP, SOLE                                     # noqa: E402

S._STAMP['x'] = [*S._stamp(None), repr(styles.STYLES['frost']), repr(S.BELLY['frost']), S.FOLLOW, S.GAP]
add, TAU = K._add, 2 * math.pi
sm = lambda x: float(S.smooth(x))
cs = lambda a, b, c: (a, b, c, 1)                                                 # hand key in chest space: forward, outward, up from the shoulder line
SRC = {}
SLATE = json.load(open(os.environ['FROST_JSON']))['controls']['slate']
P0, ALONG, OUT = (np.array(SLATE[k], float) for k in ('point', 'along', 'out'))
ACROSS = np.cross(OUT, ALONG)
TIP = np.array(SLATE['fingertip'], float) * (1, -1, 1)


def patch(mod, name, *pairs):
    """A shared clip with a few numbers changed; fails loudly when the shared text has moved on."""
    t = SRC.setdefault((mod, name), inspect.getsource(getattr(mod, name)))
    for a, b in pairs:
        assert a in t, (name, a)
        t = t.replace(a, b)
    SRC[mod, name] = t
    exec(compile(t, mod.__file__, 'exec'), mod.__dict__)


# ------------------------------------------------------------------------- writing
DESK = dict(hL=cs(.530, .030, -.215), eL=(.15, 1, -.55), tL=(62,), bL=(0, 0), gL=(1,), uL=(8, 0))         # left forearm level in front of the door, slate up
PEN = dict(eR=(-.35, .8, -1), tR=(40,), bR=(-30, 0), gR=(.92,), uR=(6, 2))


def place(s, f, bone, p):
    i = S.RIG.i[bone]
    return s['X'][f, i] + s['G'][f, i] @ S.RIG.R[i].T @ (np.asarray(p, float) - S.RIG.h[i])


def slate(s, f, a, b, lift):
    """Point on the slate: a along the forearm, b across (metres from its middle), lift above the glass."""
    return place(s, f, 'forearm_L', P0 + ALONG * a + ACROSS * b + OUT * lift)


def smoothly(keys, t):
    """Values of (frame, ...) keys at times t, resting at every key: a pen stops at the end of each stroke."""
    K_ = np.array(keys, float)
    i = np.clip(np.searchsorted(K_[:, 0], t, 'right') - 1, 0, len(K_) - 2)
    u = S.smooth(np.clip((t - K_[i, 0]) / np.maximum(K_[i + 1, 0] - K_[i, 0], 1e-6), 0, 1))[:, None]
    return K_[i, 1:] * (1 - u) + K_[i + 1, 1:] * u


def write(c, keys, attitude=24, fade=9):
    """keys: (frame, along, across, lift) on the slate. Solves the clip, then sets the right arm exactly: the finger comes
    down on the glass at `attitude` degrees, shoulder and side of the elbow stay as solved. Returns clip and solution."""
    c.k(keys[0][0], hR=cs(.44, .33, -.16))
    c.k(keys[-1][0], hR=cs(.44, .33, -.16))
    r = S.RIG
    c, s = K.off_floor(*K.meet(c))
    I, G, X, Q = r.i, s['G'].copy(), s['X'].copy(), s['Q'].copy()
    n = len(Q)
    t = np.arange(n, dtype=float)
    t0, t1 = keys[0][0], keys[-1][0]
    W = S.smooth((t - t0 + fade) / fade) * S.smooth((t1 + fade - t) / fade)
    k = smoothly(keys, np.clip(t, t0, t1))
    ti = lambda a: np.swapaxes(a, -1, -2)
    fa, ha, fi = I['forearm_L'], I['hand_R'], I['index_03_R']
    D = G[:, fa] @ r.R[fa].T
    want = X[:, fa] + S.mv(D, P0 + ALONG * k[:, :1] + ACROSS * k[:, 1:2] + OUT * k[:, 2:] - r.h[fa])
    out, along = S.mv(D, OUT), S.mv(D, ALONG)
    # the finger comes from the right and down into the slate. From where exactly, and how high the elbow stands, is chosen
    # once for the whole clip: the arm that stays clearest of the cabinet with a wrist that a wrist can do
    sh = X[:, I['upperarm_R']]
    e = math.radians(attitude)
    Dc = G[:, I['spine_03']] @ r.R[I['spine_03']].T
    B3 = S.BELLY['frost']
    l1, l2 = r.arm

    def arm(ox, oy, swivel, w):
        flat = want - (sh + S.mv(Dc, np.array([ox, -oy, 0.])))
        flat = S.unit(flat - out * np.sum(flat * out, 1)[:, None])
        aim = flat * math.cos(e) - out * math.sin(e)
        now = G[:, fi, :, 1]
        ax = np.cross(now, aim)
        sn = np.linalg.norm(ax, axis=1)
        turn = S.rot(ax / np.maximum(sn, 1e-6)[:, None], np.degrees(np.arctan2(sn, np.sum(now * aim, 1))) * w)
        Gh = turn @ G[:, ha]
        tip = X[:, ha] + S.mv(turn, X[:, fi] + S.mv(G[:, fi] @ r.R[fi].T, TIP - r.h[fi]) - X[:, ha])
        end = X[:, ha] + (want - tip) * w[:, None]
        d = end - sh
        L = np.linalg.norm(d, axis=1)
        miss = np.maximum(0, L - (l1 + l2) * .9985)
        u = d / L[:, None]
        L = np.clip(L, abs(l1 - l2) + .06, (l1 + l2) * .9985)
        q = X[:, I['forearm_R']] - sh
        side = S.unit(q - u * np.sum(q * u, 1)[:, None])
        side = S.mv(S.rot(u, np.full(n, swivel) * w), side)
        cc = ((l1 * l1 + L * L - l2 * l2) / (2 * l1 * L))[:, None]
        mid = sh + (u * cc + side * np.sqrt(np.maximum(1 - cc * cc, 0))) * l1
        ax_ = -np.cross(u, side)
        end = sh + u * L[:, None]
        return S.hinge(mid - sh, ax_), S.hinge(end - mid, ax_), Gh, mid, end, miss

    full, some = np.ones(n), [int(q[0]) for q in keys if q[3] < .004][::3]
    best = (9e9,)
    for ox in (-.05, .05, .15, .25):
        for oy in (0, .10, .20, .30):
            for sw in range(-80, 81, 10):
                Gu, Gf, Gh, mid, end, miss = arm(ox, oy, sw, full)
                pen = 0
                for t_, m in ((.0, .080), (.3, .100), (.6, .105), (.9, .100)):
                    p = S.mv(ti(Dc[some]), (mid + (end - mid) * t_)[some] - X[some, I['spine_03']])
                    rx_, ry_, x0, _ = S._belly(p)
                    rad = np.hypot((p[:, 0] - x0) / (rx_ + m), p[:, 1] / (ry_ + m))
                    pen = max(pen, float((np.maximum(0, 1 - rad) * (rx_ + m)).max()))
                bend = float(np.degrees(np.arccos(np.clip(np.sum(Gf[some, :, 1] * Gh[some, :, 1], 1), -1, 1))).max())
                cost = pen * 1000 + max(0, bend - 45) * 1.2 + float(miss[some].max()) * 3000 + abs(sw) * .10
                if cost < best[0]:
                    best = (cost, ox, oy, sw, pen, bend)
    Gu, Gf, Gh, mid, end, miss = arm(*best[1:4], W)
    miss = miss * (W > .999)
    on = W > 1e-6
    for b, g in (('upperarm_R', Gu), ('forearm_R', Gf), ('hand_R', Gh)):
        i = I[b]
        p = r.parent[i]
        G[on, i] = g[on]
        Q[on, i] = S.m2q(ti(r.rel[i]) @ ti(G[on, p]) @ G[on, i])
    s = falls.finish(c, s, Q, s['hips'].copy())
    f = np.nonzero((W > .999) & (k[:, 2] < .004))[0]
    err = max(float(np.linalg.norm(place(s, g, 'index_03_R', TIP) - want[g])) for g in f)
    bend = np.degrees(np.arccos(np.clip(np.sum(s['G'][f, I['forearm_R'], :, 1] * s['G'][f, ha, :, 1], 1), -1, 1))).max()
    c.info['pen_mm'] = round(err * 1000, 1)
    print(c.name, 'fingertip on the slate within', c.info['pen_mm'], 'mm in', len(f), 'frames; forearm', round(best[4] * 1000), 'mm inside his (too wide) body volume; wrist bent at most', round(float(bend)), 'deg, arm short by', round(float(miss.max()) * 1000), 'mm')
    return c, s


def lines(f0, rows, w=.040, dt=3.0):
    """Handwriting: rows of short strokes. Returns keys for write()."""
    out, f = [], f0
    for r, n in enumerate(rows):
        b = .030 - r * .0205
        for i in range(n):
            a = -w + 2 * w * i / max(n - 1, 1)
            out.append((f, a, b + (.006 if i % 2 else -.006), .001))
            f += dt
        out.append((f, w * .6, b - .004, .022))
        f += dt * 1.3
    return out, f


def feet(c, n):
    for s in 'LR':
        c.foot[s] = []
        for f in range(0, n + 1, 12):
            c.place(s, f, heel=0)


def compressor(f):
    """The old compressor under the dewars: a short, uneven shiver."""
    return math.sin(TAU * f / 6) * (.6 + .4 * math.sin(TAU * f / 54))


def base(c, n, b, amp=1.0, skip=()):
    """Standing life: weight, breath of the bellows, compressor. Loops."""
    for f in range(0, n, 4):
        p = TAU * f / n; w = lambda ph, m=1: math.sin(m * p - ph) + math.sin(ph); q = compressor(f) if f else 0
        k = dict(hip=add(b['hip'], (.004 * w(.2) * amp, .012 * w(.0) * amp, -.004 * w(.4, 2) + .0006 * q)), pel=add(b['pel'], (.6 * w(.3), .3 * w(.2, 2), .8 * w(0) * amp)), chest=add(b['chest'], (-.8 * w(.5), .9 * w(.4, 2) + .10 * q, -.8 * w(.2) * amp)))
        c.k(f, **{a: v for a, v in k.items() if a not in skip})


def idle():
    """The form: forearm up, three lines, reads them over, breathes on them, looks at you: noted. Back to duty."""
    n = 144; b = STANCE; T = .8                                               # keys on a clock of 180, the set wants 144
    c = S.Clip('idle', n, loop=True, cells=12, note='loop: writes from 34 to 78, reads to 93, breathes at 98, looks up at 112')
    for ch in c.ch:
        c.ch[ch] = []
    c.k(0, **b)
    base(c, n, b)
    c.k(8 * T, **{k: b[k] for k in ('hL', 'eL', 'tL', 'bL', 'uL', 'hR', 'eR', 'tR', 'bR', 'gR', 'uR')})
    c.k(28 * T, **DESK); c.k(150 * T, **DESK)
    c.k(170 * T, **{k: b[k] for k in ('hL', 'eL', 'tL', 'bL', 'uL', 'hR', 'eR', 'tR', 'bR', 'gR', 'uR')})
    c.k(34 * T, **PEN); c.k(108 * T, **PEN); c.k(152 * T, **{k: b[k] for k in ('eR', 'tR', 'bR', 'uR')})
    c.point = {'R': [(q * T, v) for q, v in ((0, 0), (20, 0), (32, 1), (128, 1), (146, 0), (180, 0))]}
    L, f = lines(42, (6, 5, 4), dt=3.0)
    L = [(36, -.050, .030, .030), *L, (104, .020, -.040, .055), (118, .030, -.050, .075)]
    L += [(128, .034, -.020, .020), (131, .034, -.018, .001), (134, .034, -.020, .028)]                          # the full stop
    y, p, r = b['head']                                                           # looks at the form, at you, at the form
    for f, *v in ((0, 0, 0, 0), (14, 0, 0, 0), (28, 4, 25, 0), (98, 3, 27, 0), (104, 7, 26, 0), (116, 0, 27, 0), (122, 3, 33, 0), (127, 3, 31, 0), (134, 3, 26, 0), (141, 0, -1, 0), (150, 0, -1, 0), (155, 0, 6, 0), (160, 0, 0, 0), (178, 0, 0, 0)):
        c.k(f * T, head=(y + v[0], p + v[1], r + v[2]))
    feet(c, n)
    c.events += [(round(q * T), e, v) for q, e, v in ((42, 'scratch', .4), (60, 'scratch', .4), (80, 'scratch', .4), (122, 'breath', .7), (131, 'scratch', .6), (155, 'knock', .5))]
    return write(c, [(q * T, *v) for q, *v in L])


def intro():
    """Two measured steps in, forearm up, enters the time, underlines it, looks up: you may begin."""
    c = S.Clip('intro', 70, start=False, cells=12, note='ends in idle frame 0', cz=1.0)
    B = {**STANCE, 'hip': (-.02, 0, -.055), 'pel': (-10, 1, 0), 'chest': (-10, 2, 0)}
    c.k(0, **B); c.k(0, hip=(-.40, -.02, -.055), hL=cs(.26, .37, -.44), hR=cs(.34, .37, -.38))
    c.k(8, hip=(-.24, .03, -.070)); c.k(14, hip=(-.10, -.02, -.055), hL=cs(.36, .37, -.36), hR=cs(.26, .37, -.44)); c.k(20, hip=(-.02, .0, -.070))
    c.k(26, **DESK); c.k(54, **DESK); c.k(28, **PEN); c.k(50, **PEN)
    c.point = {'R': [(0, 0), (16, 0), (25, 1), (50, 1), (60, 0), (70, 0)]}
    c.k(16, head=(-3, 2, 0)); c.k(25, head=(2, 28, 0)); c.k(46, head=(2, 29, 0)); c.k(52, head=(-3, -4, 0)); c.k(58, head=(-3, 4, 0))
    c.k(30, hip=(-.02, 0, -.062), chest=(-11, 4, 0)); c.k(50, hip=(-.02, 0, -.062), chest=(-11, 4, 0))
    c.k(70, **STANCE)
    for s in 'LR':
        c.foot[s] = []
    c.fk('R', 0, -.60, -.225, SOLE, -16, 18); c.fk('L', 0, -.20, .22, SOLE, -3, 0); c.hold('L', 6)
    c.step('R', 1, 9, x=-.165, y=-.232, lift=.08, land='flat', peel=20, heel=0); c.hold('L', 10, heel=10); c.step('L', 10, 18, lift=.08, land='flat', peel=20, heel=0)
    c.hold('L', 70); c.hold('R', 70)
    c.ring(9, 'chest', (0, 1.2, -.5), 7, .22).ring(18, 'chest', (0, 1.4, .5), 7, .22)
    c.events += [(9, 'step_R', .7), (18, 'step_L', .7), (30, 'scratch', .5), (43, 'scratch', .7), (52, 'knock', .6)]
    return write(c, [(27, -.045, .012, .030), (30, -.040, .012, .001), (32.5, -.036, -.008, .001), (35, -.010, .012, .001), (37, .004, -.008, .001), (39, .024, .010, .001), (41, .030, -.012, .018), (43, -.040, -.024, .001), (47, .040, -.024, .001), (50, .044, -.020, .045)])


def select():
    """Inspects whoever is choosing: turns the cabinet to you, looks, enters it, and holds up one finger: moment."""
    n = 180; b = STANCE
    c = S.Clip('select', n, loop=True, start=False, end=False, cells=12, note='loop: writes 60 to 92, looks at you, one finger at 112')
    b = {**b, 'hip': (-.01, 0, -.050), 'pel': (-14, 1, 0), 'chest': (-16, 2, 0)}
    c.k(0, **b); base(c, n, b, .8, skip=('chest',))
    for f, yaw, pit in ((0, 0, 0), (14, 0, 0), (26, -20, 1), (128, -20, 1), (142, 0, 0), (179, 0, 0)):
        c.k(f, chest=add(b['chest'], (yaw, pit, 0)))
    arm = ('hL', 'eL', 'tL', 'bL', 'uL')
    c.k(28, **{k: b[k] for k in arm}); c.k(46, **DESK); c.k(148, **DESK); c.k(166, **{k: b[k] for k in arm})
    c.k(40, **{k: b[k] for k in ('hR', 'eR', 'tR', 'bR', 'uR', 'gR')}); c.k(54, **PEN); c.k(96, **PEN)
    c.k(112, hR=cs(.36, .35, .09), eR=(0, .8, -1), tR=(40,), bR=(6, 0), gR=(1,)); c.k(134, hR=cs(.36, .35, .10), eR=(0, .8, -1), tR=(40,), bR=(6, 0), gR=(1,)); c.k(158, **{k: b[k] for k in ('hR', 'eR', 'tR', 'bR', 'uR', 'gR')})
    c.point = {'R': [(0, 0), (44, 0), (54, 1), (138, 1), (150, 0), (180, 0)]}
    y, p, r = b['head']
    for f, *v in ((0, 0, 0, 0), (20, 0, 0, 0), (28, -8, -2, 0), (46, -8, -2, 0), (54, 0, 25, 0), (92, 0, 26, 0), (100, -8, -2, 0), (138, -8, -2, 0), (148, 0, 2, 0), (176, 0, 0, 0)):
        c.k(f, head=(y + v[0], p + v[1], r + v[2]))
    c.fk('L', 0, .15, .222, SOLE, 2, 0); c.fk('R', 0, .02, -.226, SOLE, -14, 0)
    L, f = lines(60, (5, 4), dt=3.0)
    c.events += [(60, 'scratch', .4), (78, 'scratch', .4), (112, 'knock', .5)]
    return write(c, [(56, -.050, .030, .025), *L[:-1], (93, .020, -.010, .030)])


CROSS = dict(hL=cs(.385, -.050, -.245), eL=(.0, .35, -1), tL=(80,), bL=(0, 0), hR=cs(.450, -.060, -.045), eR=(.1, .9, -.7), tR=(80,), bR=(0, 0), uL=(6, 0), uR=(16, 4))          # both forearms level across the door, one over the other, elbows down: two boards nailed over an entrance
WIN_A = {**STANCE, **CROSS, 'hip': (-.01, 0, -.040), 'pel': (-14, -1, 0), 'chest': (-14, -3, 0), 'head': (-2, 2, 0), 'gL': (.8,), 'gR': (.8,)}
SHOW = dict(hL=cs(.47, .205, -.040), eL=(.7, .25, -1), tL=(12,), bL=(0, 0), uL=(10, 8))
WIN_B = {**STANCE, **SHOW, 'hip': (-.01, 0, -.045), 'pel': (-34, 0, 0), 'chest': (-56, 0, 0), 'head': (-22, 2, 0), 'hR': cs(.33, .385, -.37)}


def win_a():
    """Approved. The trunk turns to the loser and back like a cupboard, both forearms close across the door, one above the other,
    and he nods. Once."""
    c = S.Clip('win_a', 150, end=False, cells=12, note='arms closed at 44, one nod at 62; holds the last frame', cz=1.08)
    c.step('R', 6, 15, x=-.05, y=-.228, yaw=-12, ref=0, lift=.04, heel=0, land='flat', peel=10)
    c.k(10, hip=(-.03, -.01, -.085), chest=(-12, 5, 0)); c.k(20, hip=(-.01, 0, -.045), pel=(-14, -1, 0), chest=(-14, -2, 0), head=(-3, 16, 0))
    c.k(22, hL=STANCE['hL'], hR=STANCE['hR'], eL=STANCE['eL'], eR=STANCE['eR'], tL=STANCE['tL'], tR=STANCE['tR'], uL=STANCE['uL'], uR=STANCE['uR'], gL=1, gR=1)
    c.k(33, hL=cs(.50, .10, -.330), hR=cs(.52, .26, -.08)); c.k(44, **CROSS, gL=.8, gR=.8)
    c.k(50, head=(-3, 1, 0)); c.k(57, head=(-3, 1, 0)); c.k(62, head=(-3, 17, 0)); c.k(68, head=(-3, 1, 0)); c.k(129, head=(-3, 1, 0))
    for f in range(72, 146, 8):
        c.k(f, hip=(-.01, .004 * math.sin(f / 9), -.041 - .003 * math.sin(f / 7)), chest=(-14, -3 + .5 * math.sin(f / 6), 0))
    c.k(150, **WIN_A)
    c.hold('L', 150); c.hold('R', 150)
    c.ring(44, 'chest', (0, 1.0, 0), 7, .22).ring(62, 'head', (0, 2.0, 0), 8, .25)
    c.events += [(15, 'step_R', .5), (44, 'plates', .5), (62, 'knock', .8)]
    return c


def win_b():
    """The matter is closed: enters the result, reads it, stamps it with the fist, turns the slate so that everybody can see it."""
    c = S.Clip('win_b', 150, end=False, cells=12, note='writes 30 to 62, stamp at 88, shows the slate from 112; holds the last frame', cz=1.05)
    c.step('R', 5, 14, x=-.06, y=-.228, yaw=-14, ref=0, lift=.04, heel=0, land='flat', peel=10)
    c.k(12, hip=(-.03, 0, -.080)); c.k(22, hip=(-.01, 0, -.050), pel=(-14, 1, 0), chest=(-14, 3, 0))
    c.k(8, **{k: STANCE[k] for k in ('hL', 'eL', 'tL', 'bL', 'uL', 'eR', 'tR', 'bR', 'uR', 'gR')})
    c.k(20, **DESK); c.k(96, **DESK); c.k(24, **PEN); c.k(66, **PEN)
    c.point = {'R': [(0, 0), (12, 0), (22, 1), (68, 1), (76, 0), (150, 0)]}
    c.k(14, head=(-2, 6, 0)); c.k(22, head=(2, 26, 0)); c.k(62, head=(2, 27, 0)); c.k(70, head=(5, 24, 0)); c.k(80, head=(2, 26, 0)); c.k(88, head=(2, 28, 0)); c.k(100, head=(2, 24, 0)); c.k(114, head=(-22, 2, 0))
    # the stamp: fist up, a beat, down on the slate, and off again
    c.k(80, hR=cs(.44, .17, .13), eR=(-.1, 1, -.2), tR=(62,), bR=(0, 0), gR=1, uR=(6, 12)); c.k(84, hR=cs(.44, .17, .14), uR=(6, 13), tR=(62,), bR=(0, 0), eR=(-.1, 1, -.2)); c.k(88, hR=cs(.455, .140, .015), uR=(8, 0), tR=(62,), bR=(0, 0), eR=(-.1, 1, -.2), m='hit'); c.k(94, hR=cs(.455, .140, -.008), uR=(8, 0)); c.k(102, hR=cs(.40, .28, -.12), tR=(40,))
    c.k(84, chest=(-14, 0, 0)); c.k(88, chest=(-14, 7, 0), hip=(-.01, 0, -.066), m='hit'); c.k(95, chest=(-14, 4, 0), hip=(-.01, 0, -.052)); c.k(100, pel=(-14, 1, 0), chest=(-14, 4, 0))
    c.k(114, **{k: WIN_B[k] for k in ('hL', 'eL', 'tL', 'bL', 'uL', 'pel', 'chest', 'hip', 'hR', 'eR', 'tR', 'bR', 'uR')}); c.k(124, hL=add(SHOW['hL'][:3], (.03, 0, .012)) + (1,)); c.k(134, hL=SHOW['hL'])
    c.k(150, **WIN_B)
    c.hold('L', 150); c.hold('R', 150)
    c.ring(88, 'chest', (0, 1.6, 0), 7, .20)
    c.events += [(14, 'step_R', .5), (30, 'scratch', .5), (46, 'scratch', .5), (88, 'thud', 1.0), (114, 'knock', .6)]
    L, f = lines(29, (5, 4), dt=3.0)
    return write(c, [(26, -.050, .030, .025), *L[:-1], (63, .030, -.012, .040)])


def hold(name, b):
    """Loop behind a win clip: still, the compressor shivers, the eyes go once to the loser."""
    n = 120; c = S.Clip(name, n, loop=True, start=False, end=False, cells=12, note='loop after ' + name[:5], cz=1.05)
    c.k(0, **b); src = K.solved(name[:5])[0]; y, p, r = b['head']
    base(c, n, b, .35)
    for f, *v in ((0, 0, 0, 0), (50, 0, 0, 0), (58, 0, 12, 0), (80, 0, 12, 0), (88, 0, 0, 0), (118, 0, 0, 0)):
        c.k(f, head=(y + v[0], p + v[1], r + v[2]))
    for s in 'LR':
        c.foot[s] = [(0, max(src.foot[s], key=lambda q: q[0])[1], '')]
    return c


def taunt():
    """A flat hand: stop. Then one finger: first warning. And a small nod, for the record."""
    c = S.Clip('taunt', 72, cells=12, note='flat hand from 13 to 28, one finger from 36 to 58; starts and ends in idle', cz=1.0)
    U = dict(eR=(.0, .8, -1), uR=(12, 12))
    c.k(6, hR=cs(.24, .42, -.06), eR=(-.4, 1, -.6)); c.k(13, **U, hR=cs(.505, .400, .060), tR=(82,), bR=(70, 0), gR=.02, m='hit'); c.k(16, hR=cs(.495, .400, .055)); c.k(28, **U, hR=cs(.500, .400, .060), tR=(82,), bR=(70, 0), gR=.02)       # beside the head, clear of it, straight at the other one
    c.k(36, **U, hR=cs(.36, .43, .150), tR=(40,), bR=(6, 0), gR=1.0); c.k(56, **U, hR=cs(.36, .43, .155), tR=(40,), bR=(6, 0), gR=1.0)
    for f, d in ((42, 14), (46, -4), (50, 12)):
        c.k(f, bR=(6 + d, 0))
    c.point = {'R': [(0, 0), (29, 0), (30, 1), (57, 1), (66, 0), (72, 0)]}
    c.k(13, hip=(-.01, 0, -.070), chest=(-4, 6, 0), pel=(-10, 3, 0)); c.k(56, hip=(-.01, 0, -.070), chest=(-4, 6, 0), pel=(-10, 3, 0))
    c.k(12, head=(-2, -1, 0)); c.k(50, head=(-2, -1, 0)); c.k(54, head=(-2, 13, 0)); c.k(60, head=(-3, 1, 0))
    c.hold('L', 72); c.hold('R', 72)
    c.ring(13, 'chest', (0, 1.2, 0), 7, .22)
    c.events += [(13, 'plates', .4), (36, 'servo', .4), (54, 'knock', .7)]
    return c


def ko():
    """The blow lands; he locks where he stands, frozen through. Nothing for a moment. Then the whole cupboard tips over
    backwards in one piece, hits the floor with the dewars, rocks once on them and lies."""
    n = 60; c = S.Clip('ko', n, start=False, end=False, cells=12, note='locks at 5, tips from 14, falls flat at 36, holds the last frame', cx=-.75, cz=.85)
    P = dict(pel=(-13, -2, 0), chest=(-13, -4, 0), head=(-3, -8, 0), hL=cs(.36, .40, -.25), hR=cs(.36, .40, -.25))
    c.k(0, **STANCE); c.k(0, hip=(-.045, 0, -.080), **P, loose=0); c.k(3, chest=(-13, -9, 0), head=(-3, -20, 0), hip=(-.075, 0, -.070)); c.k(5, **P, hip=(-.075, 0, -.062)); c.k(60, **P, loose=0)
    c.place('L', 0, heel=0); c.place('R', 0, heel=0); c.hold('L', 60); c.hold('R', 60)
    c.ring(5, 'chest', (0, 1.2, 0), 9, .20)
    s = S.solve(K.struck(c))
    # from here on he is one rigid piece: everything turns about the edge of the rear heel, then about the dewars
    r = S.RIG; s = dict(s); G, X = s['G'].copy(), s['X'].copy(); f0 = 13
    G0, X0 = G[f0].copy(), X[f0].copy(); root = s['root']
    hull = []
    for b, q in S.HULL.items():
        i = r.i[b]; hull.append(X0[i] + (q - r.h[i]) @ (G0[i] @ r.R[i].T).T)
    H = np.concatenate(hull)
    foot = np.concatenate([h for h, b in zip(hull, S.HULL) if b == 'foot_R']); heel = np.array([foot[:, 0].min() + .012, 0, 0.])
    turn = lambda a: np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])              # negative: backwards
    low = lambda a: ((H - heel) @ turn(a).T)[:, 2]
    top = H[:, 2] > .85
    flat = next(a for a in np.radians(np.arange(-20, -110, -.25)) if low(a)[top].min() <= .002)                       # the angle at which the dewars touch
    # inverted pendulum with a slow start: 480 kg hardly notice at first
    A = np.zeros(n + 1); t1 = 36
    for f in range(f0, n + 1):
        u = (f - f0) / (t1 - f0)
        A[f] = flat * (math.sinh(3.1 * u) - 3.1 * u * .55) / (math.sinh(3.1) - 3.1 * .55) if u < 1 else flat
    for f, d in ((t1 + 1, 2.0), (t1 + 2, 3.6), (t1 + 3, 4.5), (t1 + 4, 4.7), (t1 + 5, 4.2), (t1 + 6, 3.0), (t1 + 7, 1.2), (t1 + 9, .7), (t1 + 10, .5)):
        A[f] = flat + math.radians(d)                                             # one rebound off the dewars
    Q, hips, h, p = s['Q'].copy(), s['hips'].copy(), r.i['hips'], r.parent[r.i['hips']]
    for f in range(f0, n + 1):
        R = turn(A[f]); lift = max(0, -((H - heel) @ R.T)[:, 2].min())
        Q[f] = Q[f0]; g = R @ G0[h]
        Q[f, h] = S.m2q((r.rel[h].T @ s['G'][f, p].T @ g)[None])[0]
        hips[f] = heel + R @ (X0[h] - heel) + [0, 0, lift] - root[f]
    c.info['sim'] = (f0, n)
    s = falls.finish(c, s, Q, hips)
    c.events += [(5, 'freeze', 1.0), (t1, 'body', 1.0), (t1 + 8, 'arms', .4), (52, 'power_down', 1.0)]
    return c, s


patch(K, '_low', ('ref=5, lift=.02, heel=50, peel=48', 'ref=5, lift=.012, heel=42, peel=37'), ("c.hold('R', 1, heel=44)", "c.hold('R', 1, heel=36)"))                   # long square toes: lift them clear of the floor
for f_ in (idle, intro, select, win_a, win_b, taunt):
    K.CLIPS[f_.__name__] = f_
K.CLIPS['win_a_hold'] = lambda: hold('win_a_hold', WIN_A)
K.CLIPS['win_b_hold'] = lambda: hold('win_b_hold', WIN_B)
K.CLIPS['ko'] = ko


def tread(fn, back):
    """The shared walk as he does it: feet on two rails, trunk in one piece, elbows at a fixed angle; only the boots work."""
    def make():
        c = fn(); n = c.n; d = -1 if back else 1
        for ch in ('hL', 'hR', 'head'):
            c.ch[ch] = []
        for f in range(0, n, 2):
            p = TAU * f / n; q = 2 * p
            c.k(f, hL=cs(.36 + .050 * d * math.cos(p - .8), .385, -.36 + .012 * math.cos(q - 1.8)), hR=cs(.36 - .050 * d * math.cos(p - .8), .385, -.36 + .012 * math.cos(q - 1.8)), head=(-3, 3 + .8 * math.cos(q - 1.7), 0))
        c.ch['pel'] = [(f, (-13 + (v[0] + 30) * .45, 2 + (v[1] - 2) * .5, v[2] * .55), m) for f, v, m in c.ch['pel']]
        c.ch['chest'] = [(f, (-13 + (v[0] + 33) * .16, 5 + (v[1] - 7) * .30, v[2] * .35), m) for f, v, m in c.ch['chest']]
        c.ch['hip'] = [(f, (v[0], v[1] * .85, v[2] + .052), m) for f, v, m in c.ch['hip']]
        for f, e, v in list(c.events):
            if e.startswith('step'):
                c.ring(f + 1, 'chest', (0, .9, .3), 8, .24)
        for s, k in (('L', .115), ('R', -.115)):
            c.foot[s] = [(f, (v[0], v[1] + k, v[2], -3 if s == 'L' else -16, v[4] * .8, 0), m) for f, v, m in c.foot[s]]
        return c
    return make


K.CLIPS['walk_f'], K.CLIPS['walk_b'] = tread(K.CLIPS['walk_f'], False), tread(K.CLIPS['walk_b'], True)


def sig_cold_snap():
    """The official notice. Both palms go up beside the head, the cabinet leans back with them in one piece; one long step, the
    hips drop, and both straight arms push the cold down and out along the floor. He leans on it as on a door until it is shut."""
    c = S.Clip('sig_cold_snap', 45, 'sig_frost', marks=[13], active=(13, 32), dist=2.6, react='hit_heavy', stun=20, cx=.40, cells=12, note='FROST; the ice front leaves at 13')
    p = dict(gL=.05, gR=.05, tL=(75,), tR=(75,), bL=(50, 0), bR=(50, 0))
    # gathers it high: both flat hands beside the head, the cabinet stands up and leans back
    c.k(6, hip=(-.10, -.01, -.060), pel=(-18, -4, 0), chest=(-22, -10, 0), head=(-4, 0, 0)); c.k(9, hip=(-.115, -.01, -.045), pel=(-18, -6, 0), chest=(-22, -13, 0), head=(-4, 2, 0))
    c.k(6, hL=cs(.200, .400, .200), hR=cs(.200, .400, .200), eL=(-.3, 1, -.35), eR=(-.3, 1, -.35), uL=(-4, 26), uR=(-4, 26), gL=.05, gR=.05, tL=(60,), tR=(60,), bL=(40, 0), bR=(40, 0)); c.k(9, hL=cs(.170, .405, .235), hR=cs(.170, .405, .235), eL=(-.4, 1, -.3), eR=(-.4, 1, -.3), uL=(-6, 30), uR=(-6, 30))
    # and drops it: the hips fall, the cabinet comes down over the lead boot, both arms go straight at the floor in front of him
    c.k(13, hip=(.26, 0, -.345), pel=(-5, 24, 0), chest=(-2, 41, 0), head=(-1, 14, 0), m='hit'); c.k(15.5, hip=(.275, 0, -.372), pel=(-5, 25, 0), chest=(-2, 43, 0), head=(-1, 13, 0)); c.k(18.5, hip=(.275, 0, -.350), pel=(-5, 24, 0), chest=(-2, 40, 0), head=(-1, 13, 0))
    H = dict(eL=(-.1, 1, -.1), eR=(-.1, 1, -.1), gL=.02, gR=.02, tL=(82,), tR=(82,), bL=(46, 0), bR=(46, 0), uL=(18, -4), uR=(18, -4))
    c.k(13, hL=cs(.615, .215, -.130), hR=cs(.615, .215, -.130), **H, m='hit'); c.k(15.5, hL=cs(.605, .215, -.140), hR=cs(.605, .215, -.140), **H)
    for f in range(20, 31, 3):                                                    # it takes strength to hold the cold in one direction
        c.k(f, hip=(.278 + .004 * (f - 19) / 3, 0, -.352), pel=(-5, 24, 0), chest=(-2 + (.8 if f % 2 else -.8), 40 + (f - 19) * .15, 0), head=(-1, 13, 0))
    c.k(30, hL=cs(.615, .215, -.125), hR=cs(.615, .215, -.125), **H)
    c.k(35, hip=(.16, 0, -.190), pel=(-10, 9, 0), chest=(-10, 12, 0), head=(-2, 6, 0)); c.k(36, hL=cs(.43, .36, -.22), hR=cs(.43, .36, -.22), gL=.8, gR=.8, tL=(15,), tR=(15,), bL=(8, 0), bR=(8, 0), uL=(6, 1), uR=(6, 1))
    c.settle(38, .8, 0)
    c.k(45, bL=(0, 0), bR=(0, 0), tL=(0,), tR=(0,), gL=1, gR=1)
    c.hold('L', 9.4); c.step('L', 9.5, 12.8, x=.66, y=.215, yaw=-2, ref=0, lift=.06, land='heel', peel=22, heel=0); c.hold('L', 31); c.step('L', 31.5, 37.5, lift=.05, land='ball', peel=18, heel=0)
    c.hold('R', 5, heel=4).hold('R', 9.4, heel=8).hold('R', 14, heel=48, yaw=-14).hold('R', 31, heel=46, yaw=-14).hold('R', 37, heel=18, yaw=-20); c.step('R', 37.5, 41.5, lift=.02, peel=26, heel=0)
    c.ring(13, 'chest', (0, 2.6, 0), 8, .24)
    c.events += [(8, 'charge', .8), (13, 'wave', 1.0)]
    return c


K.CLIPS['sig_cold_snap'] = sig_cold_snap


def sig_cold_near():
    """The same notice, served at his own feet: he holds back during the wind-up. The hands go up as before, but there is no stride and no
    push. He goes down on the right knee, the cabinet folds over the lead boot, and both flat palms are set on the floor close in front of him.
    He looks up over them while the ice grows between his hands: up to here."""
    c = S.Clip('sig_cold_near', 45, 'sig_frost', marks=[13], active=(13, 32), dist=2.6, react='hit_heavy', stun=20, cx=.40, cells=12, note='FROST; ice close in front of him; the front leaves at 13')
    c.k(6, hip=(-.10, -.01, -.060), pel=(-18, -4, 0), chest=(-22, -10, 0), head=(-4, 0, 0)); c.k(9, hip=(-.105, -.01, -.060), pel=(-18, -4, 0), chest=(-22, -10, 0), head=(-4, 4, 0))
    c.k(6, hL=cs(.200, .400, .200), hR=cs(.200, .400, .200), eL=(-.3, 1, -.35), eR=(-.3, 1, -.35), uL=(-4, 26), uR=(-4, 26), gL=.05, gR=.05, tL=(60,), tR=(60,), bL=(40, 0), bR=(40, 0)); c.k(9, hL=cs(.190, .400, .235), hR=cs(.190, .400, .235), uL=(-4, 30), uR=(-4, 30))
    c.k(13, hip=(.02, 0, -.440), pel=(-6, 34, 0), chest=(-3, 62, 0), head=(-1, 26, 0), m='hit'); c.k(15.5, hip=(.035, 0, -.475), pel=(-6, 36, 0), chest=(-3, 66, 0), head=(-1, 22, 0)); c.k(19, hip=(.030, 0, -.455), pel=(-6, 35, 0), chest=(-3, 63, 0), head=(-1, 4, 0))
    for f in range(22, 31, 4):                                                    # he keeps his weight on it until it is dry
        c.k(f, hip=(.030, 0, -.458), pel=(-6, 35, 0), chest=(-3 + (.6 if f % 8 else -.6), 64, 0), head=(-1, 2, 0))
    H = dict(eL=(-.5, 1, .1), eR=(-.5, 1, .1), gL=.0, gR=.0, tL=(86,), tR=(86,), bL=(-62, 0), bR=(-62, 0), uL=(14, -6), uR=(14, -6))
    c.k(13, **H, m='hit'); c.k(30, **H)
    for q, o in (('L', 1), ('R', -1)):
        c.strike(q, [(0, (.3, .3 * o, 1.2)), (10.2, (.42, .40 * o, 1.62)), (11.6, (.72, .32 * o, 1.00)), (13, (.74, .24 * o, .105), 'lin'), (15.5, (.75, .24 * o, .095)), (30, (.75, .24 * o, .095)), (33.5, (.60, .30 * o, .42))], [(9.6, 0), (11.8, 1), (30.5, 1), (34.5, 0)])
    c.k(35, hip=(.02, 0, -.230), pel=(-10, 12, 0), chest=(-10, 20, 0), head=(-2, 6, 0)); c.k(36.5, hL=cs(.43, .36, -.24), hR=cs(.43, .36, -.24), gL=.8, gR=.8, tL=(15,), tR=(15,), bL=(8, 0), bR=(8, 0), uL=(6, 1), uR=(6, 1))
    c.settle(38.5, .8, 0)
    c.k(45, bL=(0, 0), bR=(0, 0), tL=(0,), tR=(0,), gL=1, gR=1)
    c.hold('L', 9.4); c.step('L', 9.5, 12.8, x=.40, y=.235, yaw=-2, ref=0, lift=.05, land='flat', peel=14, heel=0); c.hold('L', 33); c.step('L', 33.5, 38.5, lift=.03, land='ball', peel=14, heel=0)
    c.hold('R', 5, heel=4).hold('R', 9.6, heel=16).hold('R', 13, heel=60, yaw=-12).hold('R', 31, heel=60, yaw=-12).hold('R', 37, heel=18, yaw=-20); c.step('R', 37.5, 41.5, lift=.02, peel=26, heel=0)
    c.ring(13, 'chest', (0, 2.4, 0), 8, .24)
    c.events += [(8, 'charge', .8), (13, 'wave', 1.0), (13, 'step_R', .5)]
    return c


K.CLIPS['sig_cold_near'] = sig_cold_near; sigs.OWNER['sig_cold_near'] = 'frost'


# ------------------------------------------------------------- 480 kg behind a fist
def heavy_blow(fn, f0, f1, end, late=3.0, drop=.035, drop_at=(3, 13)):
    """The shared blow the way a cupboard does it: pelvis and shoulders turn as one block, the hips drop with the fist, and
    what is moving needs `late` frames longer to stop: he stays in the blow and only then comes back."""
    def make():
        c = fn(); n = c.n
        assert not isinstance(c, tuple)
        ps = sorted(c.ch['pel'], key=lambda q: q[0])
        at = lambda f: np.array([np.interp(f, [q[0] for q in ps], [q[1][i] for q in ps]) for i in range(3)])
        cs_ = sorted(c.ch['chest'], key=lambda q: q[0])
        ct = lambda f: np.array([np.interp(f, [q[0] for q in cs_], [q[1][i] for q in cs_]) for i in range(3)])
        c.ch['pel'] = [(f, (v[0] + .45 * (ct(f)[0] - v[0]), v[1] + .15 * (ct(f)[1] - v[1]), v[2] + .4 * (ct(f)[2] - v[2])) if 0 < f < n else v, m) for f, v, m in c.ch['pel']]
        c.ch['chest'] = [(f, (v[0] - .10 * (v[0] - at(f)[0]), v[1], v[2] * .8) if 0 < f < n else v, m) for f, v, m in c.ch['chest']]
        c.ch['hip'] = [(f, (v[0], v[1], v[2] - (drop if drop_at[0] < f < drop_at[1] else 0)), m) for f, v, m in c.ch['hip']]
        w = lambda f: f + late * sm((f - f0) / (f1 - f0)) * (1 - sm((f - f1) / (end - f1)))
        for ch in c.ch:
            c.ch[ch] = [(w(f), v, m) for f, v, m in c.ch[ch]]
        for s in 'LR':
            if c.w[s]:
                c.w[s] = [(w(f), v, m) for f, v, m in c.w[s]]
        return c
    return make


for _n in ('jab_L', 'jab_R', 'jab_hook_L', 'jab_hook_R', 'jab_over_L', 'jab_over_R'):
    K.CLIPS[_n] = heavy_blow(K.CLIPS[_n], 7.0, 10.0, 20.5)
patch(K, '_dive', ('c.legkey(q, 23, -.04, .06, -.66, 44)', 'c.legkey(q, 23, -.02, .06, -.60, 26)'))           # the free foot unfolds later: his toe is long
patch(K, '_backfist', ('cs(.40, .0, -.10)', 'cs(.48, .10, -.10)'), ('cs(.38, .10, -.02)', 'cs(.54, .16, -.02)'))           # the folded arm stays in front of the door
patch(K, '_upper', ("(4.8, (.18, .40 * o, .62)), (6.8, (.62, .24 * o, .90))", "(4.8, (.22, .54 * o, .66)), (6.8, (.60, .40 * o, .92))"), ("cs(.10, .34, -.50), e: (-1, .5, -.2)", "cs(.16, .46, -.44), e: (-1, .9, -.2)"))
for _n in ('upper', 'upper_L'):
    K.CLIPS[_n] = heavy_blow(K.CLIPS[_n], 13.0, 17.0, 32.0, drop=.03, drop_at=(3, 7))
# the shoulder throw with half a metre of cabinet: he turns in further away, so that the arm he pulls lies on the shoulder box and not in the door
_Y = .20                                                                                          # and to the side: the shared path of the arm runs through his neck. Moved over, it lies on the left shoulder
patch(sigs, 'throw_lift_shoulder', ("a.k(3, hip=(.26, .0, -.330), pel=(-88, 12, 0), chest=(-80, 20, 0)", f"a.k(3, hip=(.06, {_Y * .6}, -.330), pel=(-70, 12, 0), chest=(-60, 20, 0)"), ("a.k(5.6, hip=(.22, .0, -.390)", f"a.k(5.6, hip=(.06, {_Y}, -.440)"),
      ("a.k(8.5, hip=(.18, .0, -.210)", f"a.k(8.5, hip=(.08, {_Y}, -.300)"), ("T = dict(hip=(.18, .0, -.150)", f"T = dict(hip=(.10, {_Y}, -.200)"),
      ("a.fk('L', 4, .30, -.08, .10, -120, 26); a.fk('L', 5.6, .16, -.17, SOLE", f"a.fk('L', 4, .16, {_Y - .19}, .10, -120, 26); a.fk('L', 5.6, .16, {_Y - .17}, SOLE"),
      ("a.fk('R', 2, .10, -.06, .10, -84, 40); a.fk('R', 3.4, .34, .10, SOLE", f"a.fk('R', 2, .10, {_Y * .5 - .06}, .10, -84, 40); a.fk('R', 3.4, .34, {_Y + .10}, SOLE"),
      ("b.k(3.4, hip=(-.24, .0, -.240)", f"b.k(3.4, hip=(-.24, {-_Y}, -.260)"), ("b.k(8, hip=(-.20, .0, -.330)", f"b.k(8, hip=(-.20, {-_Y * .6}, -.330)"),
      ("b.fk('L', 0, -.34, .10, SOLE", f"b.fk('L', 0, -.34, {.10 - _Y}, SOLE"), ("b.fk('R', 0, -.16, -.17, SOLE", f"b.fk('R', 0, -.16, {-.17 - _Y}, SOLE"),
      ("a.k(0, **{'k' + s: 1}); a.k(12, **{'k' + s: 1})\n    a.fk", "a.k(0, **{'k' + s: 1})\n    a.k(3, kR=1); a.k(5.2, kR=0, hR=cs(.44, .33, -.10), eR=(-.1, 1, -.5)); a.k(8.5, hR=cs(.50, .27, -.04)); a.k(9.2, kL=1); a.k(11.6, kL=0, hL=cs(.52, .24, .06))\n    a.fk"),          # the right arm lets go before it would have to reach through the door, the left one pulls until he hangs over
      ("b.k(0, loose=0, **G)\n    b.k(3.4, hip=(-.24", "b.k(0, loose=0, kL=0, kR=0, **G)\n    b.k(3.4, hip=(-.24"), ("tL=(30,), tR=(30,)); a.k(12, m='lin', **T)\n    for s, o in (('L', 1), ('R', -1)):\n        far", "tL=(30,), tR=(30,), hL=cs(.52, .24, .06), hR=cs(.52, .24, .02)); a.k(12, m='lin', **T)\n    for s, o in (('L', 1), ('R', -1)):\n        far"),
      ("b.k(0, **{'k' + s: 1}); b.k(3, **{'k' + s: 1}); b.k(6, **{'k' + s: 0})\n    b.fk('L', 0, -.34, ", "b.k(0, **{'k' + s: 0})\n    b.fk('L', 0, -.34, "))


if __name__ == '__main__':
    import export_clips as X
    if len(sys.argv) > 3:
        X.names = lambda body, want=tuple(sys.argv[3:]): list(want)
    X.main(sys.argv[2])
    if len(sys.argv) == 3:
        import report
        report.main(sys.argv[2], os.path.dirname(os.path.abspath(sys.argv[2])))
