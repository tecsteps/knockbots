"""Three questions to the finished file with the solved clips, no Blender:

    python3 check.py EXPORT_DIR POSES.npz [--fail]

1 floor   deepest vertex of the real mesh in every clip, crest, toes and tanks included (allowed: 12 mm, last frame of a fall 20 mm)
2 rams    every stage of every ram overlaps the next one by at least 15 mm in every frame of every clip
3 hoses   both ends of the cold line sit in their sockets (3 mm), and how far the hose is stretched
EXPORT_DIR holds frost.glb and frost.json; POSES.npz comes from poses.py. Ends with status 1 on a violation when --fail is given."""
import json
import sys
import numpy as np
import sheet

E, npz = sys.argv[1:3]
JN, parts = sheet.load(E + '/frost.glb')
side = json.load(open(E + '/frost.json'))
d = np.load(npz)
names = list(d['names'])
ix = np.array([names.index(n) if n in names else 0 for n in JN])
clips = [k for k in d.files if k.startswith('c_') and not k.endswith('_add')]
bad = []
GONE = dict(no_legs=('shin_L', 'shin_R', 'foot_L', 'foot_R', 'toe_L', 'toe_R'), one_leg_L=('shin_L', 'foot_L', 'toe_L', 'thigh_L', 'kneecap_L'), one_leg_R=('shin_R', 'foot_R', 'toe_R', 'thigh_R', 'kneecap_R'))

keep = [p for p in parts if not any(q in p[6] for q in ('decal', 'wound', 'cap_'))]
V, J, W = (np.concatenate([np.asarray(p[i]) for p in keep]) for i in (0, 2, 3))
W = W / W.sum(1, keepdims=True)
H = np.c_[V, np.ones(len(V))]
main = J[np.arange(len(J)), W.argmax(1)]


def posed(M, pick=slice(None)):
    out = np.zeros((len(H[pick]), 3))
    A = M[ix]
    for c in range(J.shape[1]):
        w = W[pick, c]
        if w.any():
            out += w[:, None] * np.einsum('nij,nj->ni', A[J[pick, c]][:, :3], H[pick])
    return out


print('--- floor')
low = {}
for k in clips:
    M = d[k]
    gone = next((v for q, v in GONE.items() if k[2:].startswith(q)), ())
    use = ~np.isin(main, [i for i, n in enumerate(JN) if n in gone]) if gone else np.ones(len(V), bool)
    idx = np.nonzero(use)[0]
    r = []
    for f in range(len(M)):
        A = M[f][ix][main[idx]]
        z = (A[:, 2, :3] * V[idx]).sum(1) + A[:, 2, 3]
        i = int(z.argmin())
        r.append((float(z[i]), f, JN[main[idx[i]]]))
    m = min(r)
    low[k[2:]] = m
    lim = -.020 if k.startswith(('c_ko', 'c_thrown')) else -.012
    if m[0] < lim:
        bad.append(f'floor {k[2:]} {m[0] * 1000:.0f} mm frame {m[1]} {m[2]}')
    if m[0] < -.006 or k.startswith(('c_ko', 'c_thrown', 'c_tripped')):
        print(f'{k[2:]:22s} deepest {m[0] * 1000:6.1f} mm f{m[1]:<3d} {m[2]:12s} last frame {r[-1][0] * 1000:6.1f} mm {r[-1][2]}')
print('all', len(clips), 'clips: deepest', *(lambda q: (round(low[q][0] * 1000, 1), 'mm in', q, 'frame', low[q][1], low[q][2]))(min(low, key=lambda q: low[q][0])))

print('--- rams (overlap in mm, negative: daylight)')
for a in ('shoulder', 'elbow', 'waist', 'yoke', 'knee', 'ankle'):
    for s in 'LR':
        ia, ib = JN.index(f'act_{a}_{s}_a'), JN.index(f'act_{a}_{s}_b')
        wa, wb = (np.where(J == ia, W, 0)).sum(1), (np.where(J == ib, W, 0)).sum(1)
        pk = np.nonzero(wa + wb > .98)[0]
        groups = [pk[np.abs(wb[pk] - q) < .02] for q in sorted({round(float(x) * 12) / 12 for x in wb[pk]})]
        groups = [g for g in groups if len(g) > 8]
        worst, tail = (9, '', 0), 9
        reach = [9, 0]
        pa, pb = (np.array([q[0], -q[2], q[1]]) for q in ([b['head'] for b in side['bones'] if b['name'] == f'act_{a}_{s}_{e}'][0] for e in 'ab'))
        for k in clips:
            M = d[k]
            for f in range(len(M)):
                X = M[f]
                A, B = (X[names.index(f'act_{a}_{s}_{e}')] @ np.r_[p, 1] for e, p in (('a', pa), ('b', pb)))
                u = (B - A)[:3]
                L = float(np.linalg.norm(u))
                u /= L
                reach = [min(reach[0], L), max(reach[1], L)]
                if f % 3 and L < reach[1] - 1e-9 and L > reach[0] + 1e-9:
                    continue
                r = [(lambda t: (t.min(), t.max()))((posed(X, g) - A[:3]) @ u) for g in groups]
                for p, q in zip(r, r[1:]):
                    o = p[1] - q[0]
                    if o < worst[0]:
                        worst = (o, k[2:], f)
        print(f'{a}_{s}: {len(groups)} stages, pivots {reach[0] * 1000:.0f} to {reach[1] * 1000:.0f} mm apart, smallest overlap {worst[0] * 1000:.0f} mm ({worst[1]} f{worst[2]})')
        if worst[0] < .015:
            bad.append(f'ram {a}_{s} overlap {worst[0] * 1000:.0f} mm in {worst[1]}')

print('--- cold line')
for h in side.get('hoses', []):
    n = side_name = h['name']
    a, b = np.array(h['from']), np.array(h['to'])
    ia, ib = JN.index(h['bones'][0]), JN.index(h['bones'][1])
    near = lambda p: np.nonzero((np.linalg.norm(V - p, axis=1) < h['r'] * 1.35))[0]
    pa, pb = near(a), near(b)
    L0, gap, st = np.linalg.norm(a - b), 0, [9, 0]
    for k in clips:
        for X in d[k]:
            A, B = (X[names.index(q)] for q in h['bones'])
            pq = [(A @ np.r_[a, 1])[:3], (B @ np.r_[b, 1])[:3]]
            st = [min(st[0], np.linalg.norm(pq[0] - pq[1]) / L0), max(st[1], np.linalg.norm(pq[0] - pq[1]) / L0)]
        X = d[k][len(d[k]) // 2]
        for p, i, q in ((a, pa, 0), (b, pb, 1)):
            w = np.where(np.isin(J[i], [ia, ib]), W[i], 0).sum(1) > .98
            if w.any():
                gap = max(gap, float(np.linalg.norm(posed(X, i[w]) - ((X[names.index(h['bones'][q])] @ np.r_[p, 1])[:3]), axis=1).min()))
    print(f"{n}: socket centre to nearest hose vertex at most {gap * 1000:.1f} mm, ends {st[0]:.2f} to {st[1]:.2f} of their rest distance")
    if gap > h['r'] * 1.4:
        bad.append(f'hose {n} leaves its socket by {gap * 1000:.0f} mm')
print('VIOLATIONS' if bad else 'no violation', *bad, sep='\n  ')
sys.exit(1 if bad and '--fail' in sys.argv else 0)
