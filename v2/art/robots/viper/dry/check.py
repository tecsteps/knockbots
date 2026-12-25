"""Every clip against every plate: which rigid groups run into each other, and what sinks into the floor.

    python check.py CLIPS.glb [step=4] [raw] [clip ...]
Contacts within 75 mm of the joint that two neighbours share are the hinge itself and do not count."""
import collections
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fcl
import numpy as np
import dry as D
import moves as M
import sheet

args = [a for a in sys.argv[1:] if '=' not in a and a != 'raw']
step = next((int(a[5:]) for a in sys.argv if a.startswith('step=')), 4)
S, parts = sheet.model()
arm = D.Arm(S)
C = M.Clips(args[0], arm)
P = arm.pose.bones


def group(b):
    s = b[-2:] if b[-2:] in ('_L', '_R') else ''
    k = b.split('_')[0]
    return 'fingers' + s if k in ('index', 'middle', 'ring', 'pinky', 'thumb') else b


G = collections.defaultdict(list)
for V, T, N, m, b, mod in parts:
    if isinstance(b, tuple) or b.startswith('act_') or m in ('black', 'glass') or mod.startswith('decal'):
        continue
    G[b].append((V, T))
obj, lowv = {}, {}
for b, L in G.items():
    n = np.cumsum([0] + [len(v) for v, _ in L])
    V, T = np.concatenate([v for v, _ in L]), np.concatenate([t + k for (_, t), k in zip(L, n)])
    q = fcl.BVHModel()
    q.beginModel(len(V), len(T))
    q.addSubModel(V, T)
    q.endModel()
    obj[b] = fcl.CollisionObject(q)
    lowv[b] = V
names = [b for b in obj if group(b)[:7] != 'fingers' or b[:6] in ('middle', 'index_', 'thumb_')]


def near(a, b):
    """The shared joint if one hangs on the other (possibly with a helper bone between)."""
    for x, y in ((a, b), (b, a)):
        p = P[x].parent
        for _ in range(2):
            if p is None:
                break
            if p.name == y:
                return x
            p = p.parent
    if P[a].parent is P[b].parent:
        return a
    return None


def test(X):
    box = []
    for b in names:
        obj[b].setTransform(fcl.Transform(X[b][:3, :3], X[b][:3, 3]))
        lo, hi = lowv[b].min(0), lowv[b].max(0)
        c, e = X[b][:3, :3] @ ((lo + hi) / 2) + X[b][:3, 3], np.abs(X[b][:3, :3]) @ ((hi - lo) / 2)
        box.append((c - e, c + e))
    lo, hi = (np.array(q) for q in zip(*box))
    hit = (lo[:, None] < hi[None]).all(2) & (lo[None] < hi[:, None]).all(2)
    out = {}
    for i, k in zip(*np.nonzero(np.triu(hit, 1))):
        A, B = names[i], names[k]
        a, b = obj[A], obj[B]
        if group(A) == group(B) or {group(A)[:7], group(B)[:5]} == {'fingers', 'hand_'} or {group(A)[:5], group(B)[:7]} == {'fingers', 'hand_'}:
            continue
        r = fcl.CollisionResult()
        if not fcl.collide(a, b, fcl.CollisionRequest(num_max_contacts=400, enable_contact=True), r):
            continue
        p = np.array([c.pos for c in r.contacts])
        j = near(A, B)
        if j:
            h = X[j][:3, :3] @ np.array(P[j].bone.head_local) + X[j][:3, 3]
            p = p[np.linalg.norm(p - h, axis=1) > .075]
        if len(p):
            out[tuple(sorted((A, B)))] = (len(p), float(np.ptp(p, axis=0).max()) * 1000)
    return out


M.PO.clear(arm)
base = test(D.fast(arm))
print('REST', {k: (n, round(e)) for k, (n, e) in base.items()}, flush=True)
total = collections.defaultdict(list)
for name in args[1:] or sorted(C.anim):
    c = C.get(name) if 'raw' in sys.argv else M.add(C, name)
    if name.endswith('_add'):
        continue
    m = len(c['@hips'])
    low, bad = (0, '', 0), {}
    for f in range(0, m, step):
        C.pose(c, f)
        M.driven(arm)
        X = D.fast(arm)
        for b, V in lowv.items():
            z = float((V @ X[b][2, :3]).min() + X[b][2, 3])
            if z < low[0]:
                low = (z, b, f)
        for k, (n, e) in test(X).items():
            if k in base and e <= base[k][1] * 1.2 + 8:
                continue
            if e > bad.get(k, (0, 0))[0]:
                bad[k] = (e, f)
    print(f'{name:22} floor {low[0] * 1000:6.1f} mm {low[1]}@{low[2]}  ', ', '.join(f'{a} x {b} {e:.0f}mm@{f}' for (a, b), (e, f) in sorted(bad.items(), key=lambda q: -q[1][0]) if e > 12), flush=True)
    for k, (e, f) in bad.items():
        total[k].append((e, name, f))
print('\nPAIRS')
for k, L in sorted(total.items(), key=lambda q: -sum(e for e, *_ in q[1])):
    L.sort(reverse=True)
    if L[0][0] > 12:
        print(f'{k[0]:>14} x {k[1]:<14} {len(L):3d} clips, worst {L[0][0]:.0f} mm in {L[0][1]}@{L[0][2]}')
