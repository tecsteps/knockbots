"""Keeps plates apart after the shared solver: per frame the smallest turn of a shoulder, a hood rib,
the head or the root of the tail that takes it out of the body, then smoothed over time.

A striking arm is left alone from the wind-up to the end of its contact. Used by moves.py."""
import collections
import math
import numpy as np
from scipy.spatial import cKDTree
from mathutils import Quaternion, Vector
import dry as D

DEEP = .009                                                                       # a touch is allowed: overlapping plates


def inside(p, V, T):
    d = np.array([.531, .347, .773])
    a, e1, e2 = V[T[:, 0]], V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]
    h = np.cross(d, e2)
    k = (e1 * h).sum(1)
    k = np.where(np.abs(k) < 1e-12, 1e-12, k)
    s = p[:, None] - a[None]
    u = (s * h).sum(2) / k
    q = np.cross(s, e1)
    v = (q @ d) / k
    t = (q * e2).sum(2) / k
    return ((u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-6)).sum(1) % 2 == 1


def closed(V, T):
    """Inside and outside only exist for a closed skin; light scale chips have no back."""
    _, i = np.unique(np.round(V, 5), axis=0, return_inverse=True)
    t = i.reshape(-1)[T]
    t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 2] != t[:, 0])]
    e = np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1)
    n = np.unique(e, axis=0, return_counts=True)[1]
    return (n % 2 == 0).mean() > .97


class Body:
    """Closed plates per bone in rest space, and thinned test points."""
    def __init__(self, parts):
        G = collections.defaultdict(list)
        for V, T, N, m, b, mod in parts:
            if isinstance(b, tuple) or b.startswith('act_') or '_twist' in b or m in ('black', 'glass', 'rubber', 'cable') or mod.startswith(('decal', 'wound', 'cap')) or len(T) < 24:
                continue
            G[b].append((V, T, cKDTree(np.concatenate([V, V[T].mean(1)]))))
        self.S = {b: [q for q in L if closed(q[0], q[1])] for b, L in G.items()}
        self.G = dict(G)
        self.P = {}
        for b, L in G.items():                                                    # one test point per 7 mm cell
            V = np.concatenate([V for V, _, _ in L])
            self.P[b] = V[np.unique(np.round(V / .007).astype(int), axis=0, return_index=True)[1]]
        self.box = {b: (np.min([V.min(0) for V, _, _ in L], 0) + .004, np.max([V.max(0) for V, _, _ in L], 0) - .004) for b, L in G.items()}

    def depth(self, p, b, Xi):
        """Deepest of the stage points p inside bone b; Xi: inverse skin matrix of b."""
        q = p @ Xi[:3, :3].T + Xi[:3, 3]
        q = q[((q > self.box[b][0]) & (q < self.box[b][1])).all(1)]
        o = 0.0
        if not len(q):
            return o
        for V, T, tree in self.S[b]:
            lo, hi = V.min(0), V.max(0)
            if (hi - lo).min() < .01:
                continue
            k = q[((q > lo + .004) & (q < hi - .004)).all(1)]
            if len(k):
                k = k[inside(k, V, T)]
                if len(k):
                    o = max(o, float(tree.query(k)[0].max()))
        return o


FINGER = ('index', 'middle', 'ring', 'pinky', 'thumb')


def jobs(body, name, m, ex, gone):
    B = list(body.G)
    has = lambda *p: [b for b in B if b.startswith(p) and not (b.startswith(('thigh', 'shin', 'foot', 'toe', 'kneecap')) and b[-1] in gone)]
    s, a = ex.get('kb_startup'), ex.get('kb_active')
    z, x, y = Vector((0, 0, 1)), Vector((1, 0, 0)), Vector((0, 1, 0))
    J = []
    # the head gives way first: the long snout lifts and turns off the shoulder
    if s or name.startswith(('hit', 'throw')):
      J.append((['head'], has('head', 'jaw'), has('pauldron', 'upperarm', 'clavicle', 'spine_03', 'forearm'), [(((0, 1, 0), -p), ((0, 0, 1), w)) for p in (0, 6, 12, 18, 24) for w in (0, -9, 9, -18, 18)], None))
    for q, k in (('L', 1), ('R', -1)):
        hold = None
        if s and (name.endswith('_' + q) or (name in ('upper', 'throw', 'throw_lift_shoulder') and (q == 'R' or name != 'upper'))) and not name.startswith(('boot', 'dive')):
            hold = (max(1, s - 3), s + a + 1)
        if name.startswith('throw_lift'):
            hold = None
        J.append(([f'upperarm_{q}'], [f'forearm_{q}', f'hand_{q}', f'x_fang_{q}'] + [b for b in B if b.startswith(FINGER) and b.endswith(q)],
                  has('thigh', 'shin', 'kneecap', 'head', 'jaw', 'spine', 'hips', 'neck') + [f'forearm_{"R" if q == "L" else "L"}', f'hand_{"R" if q == "L" else "L"}'] + [b for b in B if b.startswith(FINGER) and b[-1] != q],
                  [(((0, 0, 1), k * w), ((0, 1, 0), -u)) for r in (0, 7, 14, 21, 28, 36, 48, 62) for w, u in ((r, 0), (0, r), (r * .7, r * .7), (-r * .7, r * .7), (r * .8, -r * .4), (r * .5, r))], hold))
    for q, k in (('L', 1), ('R', -1)):
        for i in (3, 2, 1):
            J.append(([f'x_hood_{i:02d}_{q}'], [f'x_hood_{i:02d}_{q}'], has(f'pauldron_{q}', f'upperarm_{q}', f'clavicle_{q}', 'forearm', 'hand'),
                      [(((1, 0, 0), k * u), ((0, 0, 1), k * w)) for u, w in ((0, 0), (5, 0), (10, 0), (10, 9), (16, 6), (16, 16), (22, 10), (22, 24), (28, 18), (10, 30), (30, 34), (20, 45), (42, 20), (42, 50), (0, 65), (60, 30))], None))
    J.append((['x_tail_01'], has('x_tail_02', 'x_tail_03', 'x_tail_04', 'x_tail_05', 'x_tail_06'), has('thigh', 'shin', 'foot'), [(((0, 0, 1), w), ((0, 1, 0), -u)) for r in (0, 7, 13, 18) for w, u in ((r, 0), (-r, 0), (r, r * .6), (-r, r * .6), (0, r))], None))
    return J


def run(C, c, name, body, driven, log=None):
    arm = C.arm
    P = arm.pose.bones
    m = len(c['@hips'])
    ex = C.anim[name].get('extras', {})
    gone = {'one_leg_L': 'R', 'one_leg_R': 'L', 'no_legs': 'LR'}.get(name.removesuffix('_f').removesuffix('_b') if name[:3] in ('one', 'no_') else name, '')
    left = {}
    for bones, move, block, cand, hold in jobs(body, name, m, ex, gone):
        move = [b for b in move if b in body.P]
        want = np.zeros((m, 2))
        axes = [Vector(cand[0][0][0]), Vector(cand[0][1][0])]
        local = lambda b: b.startswith('x_hood')
        pick = sorted({*range(0, m, 2 if ex else 3), m - 1})
        for f in pick:
            C.pose(c, f)
            driven(arm)
            X = D.fast(arm)
            Xi = {b: np.linalg.inv(X[b]) for b in block}
            pts = {b: body.P[b] @ X[b][:3, :3].T + X[b][:3, 3] for b in move}
            piv = np.array([X[b][:3, :3] @ np.array(P[b].bone.head_local) + X[b][:3, 3] for b in bones])
            best = None
            nk = X['neck'][:3, :3]                                                 # rest axes of the neck in the stage: the hood is hinged there
            for n, ((ax, u), (bx, v)) in enumerate(cand):
                R = np.array((Quaternion(Vector(ax), math.radians(u)) @ Quaternion(Vector(bx), math.radians(v))).to_matrix())
                if local(bones[0]):
                    R = nk @ R @ nk.T
                worst = 0.0
                for b in move:
                    p = pts[b]
                    if n:
                        for o in piv:
                            p = (p - o) @ R.T + o
                    lo, hi = p.min(0), p.max(0)
                    for t in block:
                        if b == t:
                            continue
                        worst = max(worst, body.depth(p, t, Xi[t]))
                        if best is not None and worst >= best[0]:
                            break
                if best is None or worst < best[0] - .002:
                    best = worst, (u, v)
                if best[0] < DEEP:
                    break
            want[f] = best[1]
            if best[0] > .015:
                left[bones[0]] = max(left.get(bones[0], (0, 0)), (round(best[0] * 1000), f))
        if not want.any():
            continue
        want = np.stack([np.interp(np.arange(m), pick, want[pick, j]) for j in (0, 1)], 1)
        if hold:
            want[hold[0]:hold[1] + 1] = 0
        # hold each correction two frames around, then smooth
        w = np.stack([want[np.clip(np.arange(m) + d, 0, m - 1)] for d in (-2, -1, 0, 1, 2)])
        i = np.abs(w).sum(2).argmax(0)
        w = w[i, np.arange(m)]
        k = np.array([1, 2, 3, 2, 1]) / 9
        pad = np.concatenate([w[-3:-1], w, w[1:3]] if np.allclose(c['@hips'][0], c['@hips'][-1]) and name not in ('win_a', 'win_b') and not ex and not name.startswith(('hit', 'land', 'ko', 'throw', 'trip')) else [w[:1], w[:1], w, w[-1:], w[-1:]])
        w = np.stack([np.convolve(pad[:, j], k, 'valid') for j in (0, 1)], 1)
        if hold:
            f_ = np.arange(m)
            w *= np.clip(np.maximum(hold[0] - f_, f_ - hold[1]) / 4, 0, 1)[:, None]
        ends = name.startswith(('hit', 'land', 'boot', 'jab', 'upper', 'round', 'back', 'head', 'intro', 'taunt', 'throw', 'guard', 'trip', 'sig'))
        if ends and bones[0].startswith(('upper', 'head')):                         # clips chain in the stance: no offset on the last frame
            w *= np.clip((m - 1 - np.arange(m)) / 5, 0, 1)[:, None]
        for b in bones:
            c[b] = list(c[b])
        for f in range(m):
            if not np.abs(w[f]).max() > .05:
                continue
            R0 = Quaternion(axes[0], math.radians(w[f, 0])) @ Quaternion(axes[1], math.radians(w[f, 1]))
            for b in bones:
                C.pose(c, f)
                pb = P[b]
                L = pb.bone.matrix_local.to_quaternion()
                W = pb.parent.matrix.to_quaternion() @ (pb.parent.bone.matrix_local.to_quaternion().inverted() @ L)
                R = R0
                if local(b):
                    nq = P['neck'].matrix.to_quaternion() @ P['neck'].bone.matrix_local.to_quaternion().inverted()
                    R = nq @ R0 @ nq.inverted()
                c[b][f] = W.inverted() @ R @ W @ c[b][f]
    if left and log is not None:
        log[name] = left
    return c
