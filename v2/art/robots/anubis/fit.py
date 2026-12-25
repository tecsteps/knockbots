"""Second pass over ANUBIS's solved clips, on his own shape. own.py hangs it behind clips.solved, so every tool sees the result.

Both arms look for a way round his own chest, head, belt and thighs: the elbow swivels, the wrist gives way.
Frames in which a hand is pinned to the opponent keep that hand exactly where it was.
Everything is measured on anubis.glb (rigs/anubis_hull.npz and mesh_anubis.npz)."""
import hashlib
import math
import os
import pickle
import numpy as np
import clips as K
import solver as S

HERE = os.path.dirname(os.path.abspath(__file__))
R, I, mv, T, unit = S.RIG, S.RIG.i, S.mv, S.T, S.unit
_d = np.load(S.WORK + '/mesh_anubis.npz')
_p, _b = _d['P'].reshape(-1, 3), _d['B'].reshape(-1, 2)[:, 0]


def verts(n, most=None, seed=1):
    v = np.unique(np.round(_p[_b == I[n]], 4), axis=0)
    return v if most is None or len(v) <= most else v[np.random.default_rng(seed).permutation(len(v))[:most]]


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


# ==== arms
from scipy.spatial import ConvexHull                                              # noqa: E402

VOL = ('spine_03', 'spine_02', 'spine_01', 'hips', 'head', 'thigh_L', 'thigh_R', 'kneecap_L', 'kneecap_R')


def _planes(n):
    v = verts(n)
    if n == 'spine_03':                                                           # the ring of the collar stands above the shoulders, the cape bar behind them
        v = v[(v[:, 2] < R.h[I['neck']][2] - .05) & (v[:, 0] > -.135)]
    if n == 'hips':
        v = v[np.abs(v[:, 1]) < .150]
    if len(v) < 8:
        return None
    try:
        e = ConvexHull(v).equations
    except Exception:
        return None
    return e[np.unique(np.round(e, 3), axis=0, return_index=True)[1]]


HULLS = {n: e for n in VOL if n in I for e in [_planes(n)] if e is not None}
# balls on the arm: (part, share of its length, radius, metres towards the back of the forearm)
def _balls(s):
    o = [('u', .50, .052, 0), ('u', .75, .046, 0), ('u', 1., .050, 0), ('f', .12, .072, 0), ('f', .30, .064, 0), ('f', .55, .056, 0), ('f', .82, .044, 0), ('h', .055, .036, 0), ('h', .100, .034, 0)]
    return o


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
    back = unit(side - fd * (side * fd).sum(-1, keepdims=True))                      # the outside of the elbow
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
        for n, e in HULLS.items():
            if j == 0 and n == 'spine_03':
                continue
            p = np.einsum('nji,nkj->nki', A[:, I[n]], q - t[:, None, I[n]])
            d = r - (p @ e[:, :3].T + e[:, 3]).max(-1)
            d = np.clip(d, 0, .12)
            pen += d
            worst = np.maximum(worst, d)
            if parts is not None:
                parts[n] = max(parts.get(n, 0), round(float(d.max()) * 1000))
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


WISH = {}                                                                         # clip -> (side, contact frame, half width, direction the back of the forearm looks to); own.py fills it
REPORT = {}


def refit(name, c, s):
    if name.endswith('_add') or c.info.get('additive'):
        return s
    k = sha(_src, S._stamp(None), name, s['Q'].tobytes(), WISH.get(name), str(c.loop))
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
    air = c.info.get('air')
    low = X[:, I['hips'], 2].min() < .55
    for q in 'LR':
        sg = 1 if q == 'L' else -1
        sh, el, wr = (X[:, I[n + q]] for n in ('upperarm_', 'forearm_', 'hand_'))
        Gh = G[:, I['hand_' + q]].copy()
        lock = np.zeros(N)
        old = wr.copy()
        V = None
        if name.startswith('throw_lift') and name != 'throw_lift_anubis' and last is None:                                            # frames 1 to 11: he holds an arm of the opponent, the one place that stays in front of him
            V = other(name, N)
            wr, hold_side = _hold(q, sh, wr, el, A, t, V)
            held = (np.arange(N) > 0) & (np.arange(N) < 12)
        d = unit(wr - sh)
        sd = el - sh
        sd = sd - d * (sd * d).sum(1, keepdims=True)
        side = unit(sd)
        if V is not None:
            side[held] = hold_side[held]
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
