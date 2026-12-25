"""Second pass over RONIN's solved clips, on his own shape. own.py hangs it behind clips.solved, so every tool sees the result.

1. rail   Where the hand is at home it is bolted to the leather: fixed in the space of the hips, fingers closed by contact.
2. arms   Both arms look for a way round his own chest, head, hat, thighs and rail: the elbow swivels, the wrist gives way.
          Frames in which a hand is pinned to the opponent keep that hand exactly where it was.
Everything is measured on ronin.glb (rigs/ronin_hull.npz and mesh_ronin.npz) and on RAIL in trunk.py."""
import ast
import hashlib
import math
import os
import pickle
import re
import numpy as np
import clips as K
import solver as S

HERE = os.path.dirname(os.path.abspath(__file__))
R, I, mv, T, unit = S.RIG, S.RIG.i, S.mv, S.T, S.unit
_t = open(os.path.join(HERE, 'trunk.py')).read()
RAIL = np.array(ast.literal_eval(re.search(r'^RAIL = (\[.*?\])', _t, re.M).group(1)))
LEATHER = ast.literal_eval(re.search(r'^LEATHER = (\(.*?\))', _t, re.M).group(1))
_d = np.load(S.WORK + '/mesh_ronin.npz')
_p, _b = _d['P'].reshape(-1, 3), _d['B'].reshape(-1, 2)[:, 0]


def verts(n, most=None, seed=1):
    v = np.unique(np.round(_p[_b == I[n]], 4), axis=0)
    return v if most is None or len(v) <= most else v[np.random.default_rng(seed).permutation(len(v))[:most]]


# ------------------------------------------------------------------ the rail as a tube
def _dense(p, k=40):
    t = np.linspace(0, len(p) - 1, (len(p) - 1) * k + 1)
    q = np.stack([S.curve([(i, tuple(x)) for i, x in enumerate(p)], t)[:, a] for a in range(3)], 1)
    for _ in range(30):
        q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
    return q


LINE = _dense(RAIL)
_s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(LINE, axis=0), axis=1))]


def at(t):
    return np.array([np.interp(t * _s[-1], _s, LINE[:, a]) for a in range(3)])


GRIP_T = .150                                                                     # middle of the hand on the rail, share of its length
AX = unit(at(GRIP_T - .06) - at(GRIP_T + .06))                                    # towards the mouth
UPR = unit(np.array([0, 0, 1.]) - AX * AX[2])
OUT = np.cross(UPR, AX)                                                           # sideways across the tube
OUT = OUT * np.sign(OUT[1])


def tube(p, a=LEATHER[0], b=LEATHER[1]):
    """Signed distance of points (hips rest space) to the grip, an oval tube."""
    q = p - at(GRIP_T)
    x, y = q @ UPR / a, q @ OUT / b
    r = np.sqrt(x * x + y * y) + 1e-9
    g = np.sqrt((x / a) ** 2 + (y / b) ** 2) + 1e-9                                # first order distance to the oval
    return r * (r - 1) / g


# ------------------------------------------------------------------ the closed hand on it
FING = ('index', 'middle', 'ring', 'pinky')


def _hand():
    """World rotation and wrist of the hand on the rail in the rest space of the hips, local quaternions of the fingers."""
    best = None
    h = I['hand_L']
    HV = (verts('hand_L') - R.h[h]) @ R.R[h]                                      # hand frame
    HV = HV[HV[:, 1] > .015]
    FV = {n: (verts(n) - R.h[I[n]]) @ R.R[I[n]] for f in FING for n in (f'{f}_01_L', f'{f}_02_L', f'{f}_03_L')}
    for roll in np.arange(-40, 41, 8.0):                                          # round the tube
        for pitch in (-6., 0., 6.):
            c, s = math.cos(math.radians(roll)), math.sin(math.radians(roll))
            y = -(UPR * c + OUT * s)
            z = AX * math.cos(math.radians(pitch)) + y * math.sin(math.radians(pitch))
            y = unit(y - z * (y @ z))
            G = np.stack([np.cross(y, z), y, z], 1)                               # palm (+X) looks at the tube
            for yy in (.058, .066, .074):
                lo, hi = -.02, .12
                for _ in range(22):                                               # the palm comes up until it touches
                    m = (lo + hi) / 2
                    w = at(GRIP_T) - G[:, 0] * m - G[:, 1] * yy
                    lo, hi = (m, hi) if tube(w + HV @ G.T).min() < 0 else (lo, m)
                w = at(GRIP_T) - G[:, 0] * hi - G[:, 1] * yy
                Q, gap, touch = {}, [], 0
                for f in FING:
                    Gp, Xp = G, w
                    for j, most in ((1, 95), (2, 105), (3, 75)):
                        n = f'{f}_{j:02d}_L'
                        i = I[n]
                        X = Xp + Gp @ R.off[i]
                        best_a = 0.
                        for a in np.arange(0, most, 2.):
                            Gi = Gp @ R.rel[i] @ S.rz(-a)
                            if tube(X + FV[n] @ Gi.T).min() < -.0004 and a > 0:
                                break
                            best_a = a
                        Gi = Gp @ R.rel[i] @ S.rz(-best_a)
                        d = tube(X + FV[n] @ Gi.T).min()
                        gap.append(d)
                        Q[n] = S.m2q(S.rz(np.array([-best_a])))[0]
                        Gp, Xp = Gi, X
                gap = np.array(gap).reshape(4, 3)
                cost = np.abs(gap.min(1)).sum() + .5 * np.abs(gap).sum() + .00006 * abs(roll) + .0001 * abs(pitch)
                if best is None or cost < best[0]:
                    best = cost, G, w, Q, gap, roll, pitch, yy
    _, G, w, Q, gap, *how = best
    # thumb: along the rail to the collar, pad on the metal
    n = 'thumb_01_L'
    tv = {k: (verts(k) - R.h[I[k]]) @ R.R[I[k]] for k in ('thumb_01_L', 'thumb_02_L', 'thumb_03_L')}
    tb = None
    r1, r2, r3 = (I[f'thumb_{j:02d}_L'] for j in (1, 2, 3))
    X1 = w + G @ R.off[r1]
    for yaw in np.arange(-60, 61, 12.):
        for pit in np.arange(-60, 61, 12.):
            for tw in (-40., 0., 40.):
                L1 = S.ypr(np.array([yaw, tw, pit]))
                G1 = G @ R.rel[r1] @ L1
                a = tube(X1 + tv['thumb_01_L'] @ G1.T).min()
                if a < -.002:
                    continue
                X2 = X1 + G1 @ R.off[r2]
                for c2 in (-40., -20., 0., 20.):
                    G2 = G1 @ R.rel[r2] @ S.rx(c2)
                    b = tube(X2 + tv['thumb_02_L'] @ G2.T).min()
                    if b < -.002:
                        continue
                    X3 = X2 + G2 @ R.off[r3]
                    for c3 in (-40., -20., 0.):
                        G3 = G2 @ R.rel[r3] @ S.rx(c3)
                        p = X3 + tv['thumb_03_L'] @ G3.T
                        d = tube(p)
                        if d.min() < -.0015:
                            continue
                        tip = p[d.argmin()]
                        run = (p.mean(0) - at(GRIP_T)) @ AX                         # how far forward it lies
                        cost = abs(d.min()) * 6 + abs(run - .062) + .25 * abs(np.clip(b, 0, None)) + .0002 * (abs(yaw) + abs(pit) + abs(tw)) * .1
                        if tb is None or cost < tb[0]:
                            tb = cost, d.min(), run, S.m2q(L1[None])[0], S.m2q(S.rx(np.array([c2])))[0], S.m2q(S.rx(np.array([c3])))[0]
    for k, q in zip((n, 'thumb_02_L', 'thumb_03_L'), tb[3:]):
        Q[k] = q
    return dict(G=G, w=w, Q=Q, gap=gap, how=how, thumb=tb[1:3])


def _cached(key, fn):
    f = os.path.join(S.WORK, 'fit', key + '.pkl')
    if os.path.exists(f):
        with open(f, 'rb') as h:
            return pickle.load(h)
    o = fn()
    os.makedirs(os.path.dirname(f), exist_ok=True)
    with open(f + str(os.getpid()), 'wb') as h:
        pickle.dump(o, h)
    os.replace(f + str(os.getpid()), f)
    return o


_src = open(os.path.abspath(__file__)).read()
sha = lambda *a: hashlib.sha1(repr(a).encode()).hexdigest()[:20]
_key = sha(_src[:_src.index('# ==== arms')], RAIL.tolist(), LEATHER, [verts(n).tobytes() for n in ('hand_L', 'index_02_L', 'thumb_03_L')])
HAND = _cached('hand_' + _key, _hand)
HAND['w'] = HAND['w'] - AX * .0012                                                 # index finger and thumb lie against the edge of the gilt collar, not in it


def on_rail(A_hips, t_hips):
    """Wrist position and rotation for a pose of the hips."""
    return mv(A_hips, HAND['w']) + t_hips, A_hips @ HAND['G']


# ==== arms
from scipy.spatial import ConvexHull                                              # noqa: E402

VOL = ('spine_03', 'spine_02', 'spine_01', 'hips', 'neck', 'head', 'thigh_L', 'thigh_R', 'kneecap_L', 'kneecap_R')


def _planes(n):
    v = verts(n)
    if n == 'spine_03':                                                           # the straps and scarf ring are soft: the hull ends under them
        v = v[v[:, 2] < 1.60]
    if n == 'hips':                                                               # without rail, rope and hinges
        v = v[(np.abs(v[:, 1]) < .135) & (np.abs(v[:, 0]) < .14)]
    if len(v) < 8:
        return None
    try:
        e = ConvexHull(v).equations
    except Exception:
        return None
    return e[np.unique(np.round(e, 3), axis=0, return_index=True)[1]]


HULLS = {n: e for n in VOL if n in I for e in [_planes(n)] if e is not None}
# the hat: ball joint and axis in the rest space of the head
_C = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0.]])
_o = next(q for q in __import__('json').load(open(os.path.join(S.HERE, 'rigs', 'ronin.json')))['own'] if q['name'] == 'x_brace_hat')
_W = _C.T @ R.R[I['head']]
PV = _C @ (_W @ np.array(_o['translation'])) + R.h[I['head']]
UP = _C @ (_W @ S.q2m(np.array(_o['rotation'], float)[None][:, [3, 0, 1, 2]])[0])[:, 1]


def hat(q, r, inv=False):
    """Depth of balls (rest space of the head) in the sheet of the hat."""
    d = q - PV
    z = d @ UP
    a = np.sqrt(np.maximum((d * d).sum(-1) - z * z, 0))
    lo = np.interp(a, [0, .05, .10, .15, .20, .277], [.100, .095, .072, .044, .019, -.006]) - r
    hi = np.interp(a, [0, .05, .118, .196, .277], [.150, .128, .078, .034, .006]) + r
    return np.maximum(0, np.minimum(np.minimum(z - lo, hi - z), .277 + r - a))


# balls on the arm: (part, share of its length, radius, metres towards the back of the forearm)
def _balls(s):
    o = [('u', .50, .056, 0), ('u', .75, .056, 0), ('u', 1., .060, 0), ('f', .18, .060, 0), ('f', .38, .058, 0), ('f', .58, .054, 0), ('f', .80, .046, 0), ('h', .055, .040, 0), ('h', .100, .038, 0)]
    return o + ([('f', -.35, .018, .095), ('f', .05, .018, .100), ('f', .40, .018, .095)] if s == 'R' else [])


DIRS = unit(np.array([(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if (x, y, z) != (0, 0, 0)], float))
OFFS = np.concatenate([[[0, 0, 0]], DIRS * .035, DIRS * .08, DIRS * .14])
SWIV = np.arange(-165, 181, 15.)
STATE = np.array([(a, *o) for a in SWIV for o in OFFS])
_dA = np.abs(STATE[:, None, 0] - STATE[None, :, 0])
_dA = np.minimum(_dA, 360 - _dA)
_dO = np.linalg.norm(STATE[:, None, 1:] - STATE[None, :, 1:], axis=-1)
MOVE = (_dA / 22) ** 2 + (_dO / .035) ** 2
MOVE = (MOVE + 60 * np.maximum(_dA - 46, 0) / 15).astype('f4')


def frames(sh, wr, side, D, rot_h, s):
    """Balls of an arm for shoulders, wrists (.., 3) and bend directions."""
    l1, l2 = R.arm
    d = wr - sh
    L = np.linalg.norm(d, axis=-1, keepdims=True)
    u = d / np.maximum(L, 1e-6)
    Lc = np.clip(L, abs(l1 - l2) + .06, (l1 + l2) * .9985)
    c = np.clip((l1 * l1 + Lc * Lc - l2 * l2) / (2 * l1 * Lc), -1, 1)
    mid = sh + (u * c + side * np.sqrt(1 - c * c)) * l1
    end = sh + u * Lc
    fd = unit(end - mid)
    back = unit(side - fd * (side * fd).sum(-1, keepdims=True))                      # the outside of the elbow, where the blade lies
    o = []
    for p, t, r, b in _balls(s):
        q = sh + (mid - sh) * t if p == 'u' else mid + (end - mid) * t + back * b if p == 'f' else end + rot_h * t
        o.append((q, r))
    return mid, end, o


def bad(balls, A, t, s, locked, floor, parts=None):
    """Summed depth (metres) of the balls in his own body. A, t: skin transforms (N, bones); balls (N, K, 3)."""
    N, k_ = balls[0][0].shape[:2]
    pen = np.zeros((N, k_))
    worst = np.zeros((N, k_))
    for j, (q, r) in enumerate(balls):
        blade = j >= 9
        for n, e in HULLS.items():
            if j == 0 and n == 'spine_03':
                continue
            p = np.einsum('nji,nkj->nki', A[:, I[n]], q - t[:, None, I[n]])
            d = r - (p @ e[:, :3].T + e[:, 3]).max(-1)
            d = np.clip(d, 0, .12)
            pen += d * (.5 if blade else 1)
            worst = np.maximum(worst, d * (not blade))
            if parts is not None:
                parts[n] = max(parts.get(n, 0), round(float(d.max()) * 1000))
        p = np.einsum('nji,nkj->nki', A[:, I['head']], q - t[:, None, I['head']])
        d = hat(p, r * .8)
        pen += .6 * d
        worst = np.maximum(worst, .5 * d * (not blade))
        if parts is not None:
            parts['hat'] = max(parts.get('hat', 0), round(float(d.max()) * 1000))
        if not blade and (s == 'R' or j > 2):                                         # the rail
            p = np.einsum('nji,nkj->nki', A[:, I['hips']], q - t[:, None, I['hips']])
            d = np.clip(r + .020 - np.linalg.norm(p[:, :, None] - LINE[None, None, ::8], axis=-1).min(-1), 0, .06) * (1 - locked)[:, None]
            pen += d
            if parts is not None:
                parts['rail'] = max(parts.get('rail', 0), round(float(d.max()) * 1000))
        if floor is not None:
            pen += 2 * np.clip(r * .8 - q[..., 2] + floor, 0, .1)
    return pen, worst


HOLDS = {n: ConvexHull(verts(n)).equations for n in ('spine_01', 'spine_02', 'spine_03', 'hips', 'upperarm_L', 'upperarm_R', 'forearm_L', 'forearm_R', 'thigh_L', 'thigh_R')}


def other(name, N):
    """Skin transforms of the opponent in a throw, in the space of the thrower, for the frames before the flip."""
    c, _ = K.solved(name)
    oc, o = _solved(c.info['other'])
    A = o['G'] @ T(R.R)
    t = o['X'] - mv(A, R.h)
    k = np.minimum(np.arange(N), oc.n)
    W = np.array([np.diag([oc.info['faces'](f), 1., 1.]) for f in k])
    return W[:, None] @ A[k], np.einsum('nij,nbj->nbi', W, t[k]) + np.array([[[oc.info['worldx'](f), 0, 0]] for f in k])


def gap(q, V, z):
    """Distance (metres, negative inside) of points (N, K, 3) to the body of the opponent."""
    o = np.full(q.shape[:2], 9.)
    for n, e in HOLDS.items():
        p = np.einsum('nji,nkj->nki', V[0][z, I[n]], q - V[1][z, None, I[n]])
        o = np.minimum(o, (p @ e[:, :3].T + e[:, 3]).max(-1))
    return o


def _hold(q, sh, wr0, el, A, t, V):
    """Wrist and elbow direction for the frames of a lift: a place on an arm of the opponent he can reach without his own arm in his head or chest."""
    N = len(sh)
    sg = 1 if q == 'L' else -1
    P_, rad = [], []
    for n, m, r0 in (('upperarm_', 'forearm_', .055), ('forearm_', 'hand_', .050)):
        for x in 'LR':
            a, b = R.h[I[n + x]], R.h[I[m + x]]
            for u in (.15, .4, .65, .9):
                P_.append(mv(V[0][:, I[n + x]], a + (b - a) * u) + V[1][:, I[n + x]])
                rad.append(r0)
    P_, rad = np.stack(P_, 1), np.array(rad)
    K_ = P_.shape[1]
    an = np.radians(np.arange(0, 360, 15.))
    out, sides = wr0.copy(), np.zeros((N, 3))
    F = range(1, 12)
    C, W_, S_ = [], [], []
    for f in F:
        d = P_[f] - sh[f]
        l = np.linalg.norm(d, axis=1)
        d = d / l[:, None]
        l2 = np.clip(l - rad - .062, S.FOLD - .03, sum(R.arm) * .995)
        w = sh[f] + d * l2[:, None]
        x = unit(np.cross(d, A[f, I['spine_03']] @ np.array([0, 0, 1.])))
        y = np.cross(d, x)
        sd = x[:, None] * np.cos(an)[None, :, None] + y[:, None] * np.sin(an)[None, :, None]
        wq = np.repeat(w[:, None], len(an), 1).reshape(1, -1, 3)
        sd = sd.reshape(1, -1, 3)
        z = slice(f, f + 1)
        mid, end, B = frames(sh[z, None], wq, sd, None, np.repeat(d[:, None], len(an), 1).reshape(1, -1, 3), q)
        pen, wo = bad(B, A[z], t[z], q, np.zeros(1), 0.)
        g = np.abs(gap(end + unit(end - mid) * .075, V, z)[0] - .028)
        nat = A[f, I['spine_03']] @ np.array([-.2, .8 * sg, -.5])
        C.append(2600 * np.maximum(pen[0] - .004, 0) + 3000 * np.maximum(wo[0] - .015, 0) + (g / .02) ** 2 + 1.5 * (1 - sd[0] @ unit(nat)) ** 2 + .3 * (np.linalg.norm(wq[0] - wr0[0], axis=1) / .1) ** 2 * (f < 2))
        W_.append(wq[0]); S_.append(sd[0])
    a, B = C[0], []
    for k in range(1, len(C)):
        m = np.linalg.norm(W_[k - 1][:, None] - W_[k][None], axis=-1)
        u = 1 - S_[k - 1] @ S_[k].T
        x = a[:, None] + (m / .09) ** 2 + 2.5 * u + 400 * np.maximum(m - .26, 0)
        B.append(x.argmin(0))
        a = x.min(0) + C[k]
    i = [int(a.argmin())]
    for b in B[::-1]:
        i.append(int(b[i[-1]]))
    i = i[::-1]
    for k, f in enumerate(F):
        out[f], sides[f] = W_[k][i[k]], S_[k][i[k]]
    return out, sides


def _path(cost, loop):
    F, n = cost.shape
    a = cost[0].astype('f4')
    s0 = None
    if loop:
        s0 = int(cost.mean(0).argmin())
        a = np.full(n, 1e9, 'f4')
        a[s0] = cost[0, s0]
    B = np.zeros((F, n), int)
    for f in range(1, F):
        t = a[:, None] + MOVE
        B[f] = t.argmin(0)
        a = t.min(0) + cost[f]
    o = [s0 if loop else int(a.argmin())]
    for f in range(F - 1, 0, -1):
        o.append(int(B[f, o[-1]]))
    return np.array(o[::-1])


def _ease(x, loop, sig=1.3):
    r = 4
    g = np.exp(-.5 * (np.arange(-r, r + 1) / sig) ** 2)
    g /= g.sum()
    y = x[:-1] if loop else x
    y = np.stack([np.convolve(np.pad(y[:, k], r, mode='wrap' if loop else 'edge'), g, 'valid') for k in range(x.shape[1])], 1)
    return np.concatenate([y, y[:1]]) if loop else y


def at_home(c, s):
    """Weight over time with which the left hand sits on the rail, from the keys of its path."""
    N = len(s['Q'])
    if c.name.startswith(('thrown', 'ko', 'hit_launch', 'no_', 'getup', 'throw', 'land_hard')) or not hasattr(c, 'ch') or not c.ch.get('hL'):
        ks = None if not hasattr(c, 'ch') else c.ch.get('hL')
        if not ks or c.name.startswith('throw'):
            return np.zeros(N)
    G = s['G'][:, I['spine_03']] @ R.R[I['spine_03']].T
    home = np.array(S.STYLES_RAIL)
    k = []
    for f, v, *m in sorted(c.ch['hL'], key=lambda q: q[0]):
        v = np.array(v, float)
        x = v[:3] if len(v) == 4 else G[min(int(round(f)), N - 1)].T @ v
        k.append((f, 1.0 if np.linalg.norm(x - home) < .13 else 0.0))
    w = np.zeros(N)
    t = np.arange(N, dtype=float)
    x, y = np.array(k).T
    w[:] = y[-1]
    w[t <= x[0]] = y[0]
    for i in range(len(x) - 1):
        q = (t >= x[i]) & (t <= x[i + 1])
        a = (t[q] - x[i]) / max(x[i + 1] - x[i], 1e-6)
        w[q] = y[i] + (y[i + 1] - y[i]) * S.smooth(a)
    if c.name.startswith('ko') or c.name.startswith(('thrown', 'hit_launch')):          # struck out of his stance: the hand opens and does not come back
        z = np.nonzero(w < .98)[0]
        if len(z):
            w[z[0]:] = np.minimum.accumulate(w[z[0]:])
    return w


WISH = {}                                                                         # clip -> (side, contact frame, half width, direction the back of the forearm looks to); own.py fills it
REPORT = {}


def refit(name, c, s):
    if name.endswith('_add') or c.info.get('additive'):
        return s
    k = sha(_src, S._stamp(None), name, s['Q'].tobytes(), WISH.get(name), HAND['w'].tolist(), repr(c.ch.get('hL')), str(c.loop))
    o, rep = _cached(f'{name}_{k}', lambda: _refit(name, c, s))
    REPORT[name] = rep
    return o


def _refit(name, c, s):
    """Up to three rounds: a long way round is found in steps."""
    o, rep = _once(name, c, s)
    for k in range(2):
        if max(rep.get('L_worst', [0] * 4)[3], rep.get('R_worst', [0] * 4)[3]) < 12:
            break
        o2, r2 = _once(name, c, o, last=rep)
        if sum(r2.get(q + '_worst', [0] * 4)[3] for q in 'LR') >= sum(rep.get(q + '_worst', [0] * 4)[3] for q in 'LR') - 2:
            break
        o, rep = o2, {**r2, 'L_before': rep.get('L_before'), 'R_before': rep.get('R_before')}
    return o, rep


def _once(name, c, s, free=None, last=None):
    r = R
    G, X, Q = s['G'].copy(), s['X'].copy(), s['Q'].copy()
    N = len(G)
    A = G @ T(r.R)
    t = X - mv(A, r.h)
    rep = {}
    w = at_home(c, s)
    if free is not None:
        w = w * free
    tg, Gg = on_rail(A[:, I['hips']], t[:, I['hips']])
    air = c.info.get('air')
    low = X[:, I['hips'], 2].min() < .55
    for q in 'LR':
        sg = 1 if q == 'L' else -1
        sh, el, wr = (X[:, I[n + q]] for n in ('upperarm_', 'forearm_', 'hand_'))
        Gh = G[:, I['hand_' + q]].copy()
        lock = w if q == 'L' else np.zeros(N)
        old = wr.copy()
        L = np.linalg.norm(tg - sh, axis=1)
        if q == 'L' and lock.max() > 0:
            rep['reach'] = round(float((L / sum(r.arm))[lock > .5].max(initial=0)), 3)
            rep['home'] = round(float((lock > .999).mean()), 2)
            wr = wr + (tg - wr) * lock[:, None]
            Gh = S.mix(Gh, Gg, lock)
        V = None
        if name.startswith('throw_lift') and last is None:                                            # frames 1 to 11: he holds an arm of the opponent, the one place that stays in front of him
            V = other(name, N)
            wr, hold_side = _hold(q, sh, wr, el, A, t, V)
            held = (np.arange(N) > 0) & (np.arange(N) < 12)
        d = unit(wr - sh)
        sd = el - sh
        sd = sd - d * (sd * d).sum(1, keepdims=True)
        side = unit(sd)
        if V is not None:
            side[held] = hold_side[held]
        if q == 'L':
            nat = mv(A[:, I['spine_03']], np.array([-.55, .75, -.35]))               # hand on the hip: elbow out and back
            nat = unit(nat - d * (nat * d).sum(1, keepdims=True))
            side = unit(side + (nat - side) * lock[:, None])
        side = unit(side - d * (side * d).sum(1, keepdims=True))
        pw = s['ch'].get('k' + q)
        pw = np.zeros(N) if pw is None or len(pw) != N else np.clip(pw[:, 0], 0, 1)
        for a in getattr(c, 'contacts', []):
            if a['effector'].endswith(q) and a['effector'].startswith(('fist', 'glove', 'elbow', 'forearm')):
                pw = np.maximum(pw, (np.abs(np.arange(N) - a['frame']) < 1.5) * 1.)
        turn = np.zeros(N)
        if name in WISH and WISH[name][0] == q and last is None:
            _, f0, hw, dr = WISH[name]
            v = np.array(dr, float)
            v = v - d * (d @ v)[:, None]
            v = unit(v)
            a = np.degrees(np.arctan2((np.cross(side, v) * d).sum(1), (side * v).sum(1)))
            turn = a[f0] * np.exp(-.5 * (np.maximum(np.abs(np.arange(N) - f0) - 1.5, 0) / hw) ** 2)
            side = mv(S.rot(d, turn), side)
        mid, end, B = frames(sh, wr, side, None, Gh[:, :, 1], q)
        B = [(b[:, None], r_) for b, r_ in B]
        fl = None if air else 0.
        was = {}
        p0, w0 = bad(B, A, t, q, lock, None, was)
        rep[q + '_before'] = {k: v for k, v in was.items() if v > 3}
        need = w0[:, 0] > .006
        if q == 'L' and free is None and ((w0[:, 0] > .018) & (lock > .1)).any():       # the knee comes up to the rail: the hand gives way and goes home again
            m = np.pad((w0[:, 0] > .018) & (lock > .1), 7, mode='wrap' if c.loop else 'edge')
            g = np.array([m[k + 3:k + 12].any() for k in range(N)], float)
            return _once(name, c, s, 1 - _ease(_ease(g[:, None], c.loop, 1.6), c.loop, 1.6)[:, 0])
        if V is not None:
            need &= ~held
        off = np.zeros((N, 3))
        phi = np.zeros(N)
        if need.any() and N > 2:
            fixed = np.zeros(N)
            for a in getattr(c, 'contacts', []):
                fixed = np.maximum(fixed, (np.abs(np.arange(N) - a['frame']) < .8) * pw)
            fixed = np.maximum(fixed, lock)
            soft = pw * 1.5
            v = np.cross(d, side)
            Dc = A[:, I['spine_03']]
            an = np.radians(STATE[:, 0])
            cost = np.zeros((N, len(STATE)))
            for a in range(0, N, 24):
                z = slice(a, min(N, a + 24))
                m = z.stop - a
                sd = side[z, None] * np.cos(an)[None, :, None] + v[z, None] * np.sin(an)[None, :, None]
                wq = wr[z, None] + np.einsum('nij,kj->nki', Dc[z], STATE[:, 1:]) * np.array(1.)
                dd = wq - sh[z, None]
                l = np.linalg.norm(dd, axis=-1)
                du = dd / np.maximum(l, 1e-6)[..., None]
                sd = unit(sd - du * (sd * du).sum(-1, keepdims=True))
                _, _, B = frames(sh[z, None], wq, sd, None, Gh[z, None, :, 1], q)
                pen, wo = bad(B, A[z], t[z], q, lock[z], fl)
                o2 = (STATE[:, 1:] ** 2).sum(1)
                cost[z] = 2600 * np.maximum(pen - .004, 0) + 3000 * np.maximum(wo - .02, 0) + (STATE[:, 0] / 55) ** 2 + (o2 / .05 ** 2) + (fixed[z, None] ** 2 * 1e6 + soft[z, None] * 900) * o2[None] \
                    + 900 * np.maximum(S.FOLD - .02 - l, 0) + 2000 * np.maximum(l - sum(r.arm) * .997, 0)
            if not c.loop:                                                          # the ends belong to the neighbours
                for e, on in ((0, c.has['start']), (N - 1, c.has['end'])):
                    if on:
                        cost[e] += 40 * ((STATE[:, 0] / 15) ** 2 + (STATE[:, 1:] ** 2).sum(1) / .03 ** 2)
            if V is not None:
                cost[held] += 1e5 * (np.abs(STATE).sum(1) > 0)
            i = _path(cost, c.loop)
            st = STATE[i]
            ph = np.degrees(np.unwrap(np.radians(st[:, 0])))
            z = np.concatenate([ph[:, None], st[:, 1:]], 1)
            z = _ease(z, c.loop)
            g = np.pad(need, 6, mode='wrap' if c.loop else 'edge')
            g = np.array([g[k:k + 13].any() for k in range(N)], float)
            g = _ease(g[:, None], c.loop, 2.0)
            z = z * g
            if V is not None:
                z[held] = 0
            phi, off = z[:, 0], np.einsum('nij,nj->ni', Dc, z[:, 1:]) * (1 - fixed)[:, None]
        wr = wr + off
        d2 = unit(wr - sh)
        side = mv(S.rot(d, phi), side)
        side = unit(side - d2 * (side * d2).sum(1, keepdims=True))
        mid, end, B = frames(sh, wr, side, None, Gh[:, :, 1], q)
        if V is not None:
            rep[q + '_grip_mm'] = (1000 * (gap((end + unit(end - mid) * .075)[:, None], V, slice(None))[:, 0] - .028)).round()[1:12].tolist()
        now = {}
        p1, w1 = bad([(b[:, None], r_) for b, r_ in B], A, t, q, lock, None, now)
        rep[q + '_after'] = {k: v for k, v in now.items() if v > 3}
        rep[q + '_worst'] = [int(w0[:, 0].argmax()), round(float(w0.max()) * 1000), int(w1[:, 0].argmax()), round(float(w1.max()) * 1000)]
        change = np.linalg.norm(end - old, axis=1).max() > 5e-4 or np.linalg.norm(mid - el, axis=1).max() > 5e-4
        if not change:
            continue
        u = unit(end - sh)
        ax = -np.cross(u, side)
        Gu, Gf = S.hinge(mid - sh, ax), S.hinge(end - mid, ax)
        rel = T(G[:, I['forearm_' + q]]) @ Gh
        keep = np.maximum(pw, lock)
        if V is not None:                                                             # the wrist is straight while he pulls
            k = np.clip(np.minimum(np.arange(N) / 2, (12 - np.arange(N)) / 2), 0, 1)
            rel = S.mix(rel, np.repeat((S.ry(-20. * sg))[None], N, 0), k)
            keep = keep * (1 - k)
        Gn = S.mix(Gf @ rel, Gh, S.smooth(keep * 1.5))                               # a free hand goes with its forearm, a pinned one stays as it is
        Gpa = G[:, I['pauldron_' + q]]
        cl = A[:, I['clavicle_' + q]]
        Pa = S.swing(r, q, cl, mid - sh, S.FOLLOW) @ T(S.swing(r, q, cl, el - sh, S.FOLLOW)) @ Gpa
        for n, M in (('upperarm_', Gu), ('forearm_', Gf), ('hand_', Gn), ('pauldron_', Pa)):
            G[:, I[n + q]] = M
        for n in ('upperarm_', 'pauldron_', 'forearm_', 'hand_'):
            b = I[n + q]
            Q[:, b] = S.m2q(T(r.rel[b]) @ T(G[:, r.parent[b]]) @ G[:, b])
        if q == 'L' and lock.max() > 0:                                             # fingers: closed on the leather, open before the hand has left it
            g = S.smooth((lock - .80) / .20)
            for n, x in HAND['Q'].items():
                b = I[n]
                a = Q[:, b]
                x = np.where((a @ x)[:, None] < 0, -x, x)
                op = np.array([1., 0, 0, 0])
                op = np.where((a @ op)[:, None] < 0, -op, op)
                z = a + (op - a) * (.75 * np.exp(-((lock - .55) / .28) ** 2) * (lock > 0) * (lock < 1))[:, None]
                z = z * (1 - g)[:, None] + x * g[:, None]
                Q[:, b] = z / np.linalg.norm(z, axis=1, keepdims=True)
    for k in range(1, N):
        Q[k] *= np.where((Q[k] * Q[k - 1]).sum(-1, keepdims=True) < 0, -1, 1)
    G, X = S.fk(r, Q, s['hips'])
    s = dict(s)
    s['Q'], s['G'], s['X'] = Q, G, X + s['root'][:, None]
    s['info'] = dict(s['info'])
    for q in 'LR':
        s['info']['knuckle' + q] = s['X'][:, I['hand_' + q]] + G[:, I['hand_' + q]][:, :, 1] * S.FISTS[q] * c.info.get('hold', 1.0)
    return s, rep


_solved, _done = K.solved, {}


def solved(name):
    if name not in _done:
        c, s = _solved(name)
        _done[name] = c, s                                                            # while idle is being made, nobody waits for it twice
        _done[name] = c, refit(name, c, s)
    return _done[name]


K.solved = solved
