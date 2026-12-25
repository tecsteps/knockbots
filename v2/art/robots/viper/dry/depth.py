"""How deep plates sink into each other: depth.py CLIPS.glb [step=3] [min=12] [clip ...]

check.py finds contacts; overlapping scales always touch. This one asks for every pair of limbs that
do not hang on each other how far the vertices of one lie inside closed parts of the other (mm)."""
import collections
import sys
sys.argv, ARG = [sys.argv[0], sys.argv[1], 'raw', 'idle'], sys.argv
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy.spatial import cKDTree
import dry as D
import moves as M
import sheet

step = next((int(a[5:]) for a in ARG if a.startswith('step=')), 3)
least = next((float(a[4:]) for a in ARG if a.startswith('min=')), 12.0)
S, parts = sheet.model()
arm = D.Arm(S)
C = M.Clips(ARG[1], arm)
P = arm.pose.bones
LIMB = ('forearm', 'hand', 'thigh', 'shin', 'foot', 'head', 'jaw', 'x_hood', 'x_tail', 'x_fang', 'upperarm', 'pauldron')
G = collections.defaultdict(list)
for V, T, N, m, b, mod in parts:
    if isinstance(b, tuple) or b.startswith('act_') or '_twist' in b or m in ('black', 'glass', 'rubber', 'cable') or mod.startswith(('decal', 'wound', 'cap')) or len(T) < 24:
        continue
    G[b].append((V, T))


def near(a, b):
    for x, y in ((a, b), (b, a)):
        p = P[x].parent
        for _ in range(2):
            if p is not None and p.name == y:
                return True
            p = p.parent if p is not None else None
    return P[a].parent is P[b].parent or {a[:6], b[:6]} in ({'x_hood'}, {'x_tail'}, {'x_hood', 'neck'}, {'x_hood', 'head'})


def inside(p, V, T):
    """Ray parity along a skew direction."""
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


import clear                                                                      # noqa: E402
SOLID = {b: [q for q in L if clear.closed(*q)] for b, L in G.items()}
print('closed parts', {b: f'{len(SOLID[b])}/{len(L)}' for b, L in G.items() if b[-2:] != '_R'})
names = list(G)
pairs = [(a, b) for i, a in enumerate(names) for b in names[i + 1:] if (a.startswith(LIMB) or b.startswith(LIMB)) and not near(a, b)]
allp = [n for n in sys.argv[3:]] and [a for a in ARG[2:] if '=' not in a] or sorted(C.anim)
for name in allp:
    if name.endswith('_add'):
        continue
    gone = {'one_leg_L': 'R', 'one_leg_R': 'L', 'no_legs': 'LR'}.get(name.removesuffix('_f').removesuffix('_b') if name[:3] in ('one', 'no_') else name, '')
    cut = lambda b: b.startswith(('thigh', 'shin', 'foot', 'toe', 'kneecap')) and b[-1] in gone
    c = C.get(name)
    worst = {}
    for f in range(0, len(c['@hips']), step):
        C.pose(c, f)
        M.driven(arm)
        X = D.fast(arm)
        W = {b: [(v @ X[b][:3, :3].T + X[b][:3, 3], t) for v, t in L] for b, L in G.items() if not cut(b)}
        box = {b: (np.min([v.min(0) for v, _ in L], 0), np.max([v.max(0) for v, _ in L], 0)) for b, L in W.items()}
        for a, b in pairs:
            if a not in W or b not in W or (box[a][0] > box[b][1] - .008).any() or (box[b][0] > box[a][1] - .008).any():
                continue
            for x, y in ((a, b), (b, a)):
                q = np.concatenate([v for v, _ in W[x]])
                for (V, T), (V0, _) in zip(W[y], G[y]):
                    if not any(V0 is q[0] for q in SOLID[y]):
                        continue
                    lo, hi = V.min(0), V.max(0)
                    if (hi - lo).min() < .01:
                        continue
                    p = q[((q > lo + .004) & (q < hi - .004)).all(1)]
                    if not len(p):
                        continue
                    p = p[inside(p, V, T)]
                    if len(p):
                        cent = np.concatenate([V, V[T].mean(1)])
                        dep = float(cKDTree(cent).query(p)[0].max()) * 1000
                        if dep > worst.get((a, b), (0, 0))[0]:
                            worst[(a, b)] = (dep, f)
    print(f'{name:20}', ', '.join(f'{a} x {b} {d:.0f}@{f}' for (a, b), (d, f) in sorted(worst.items(), key=lambda q: -q[1][0]) if d >= least), flush=True)
