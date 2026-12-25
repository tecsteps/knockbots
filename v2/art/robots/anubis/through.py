"""Plate through plate: how deep forearm and hand vertices sit inside thigh, chest, pelvis and head, and the boots in the other leg, in every clip.
    python3 through.py anubis.glb poses.npz [every]      depth in mm against the solid of the other part (radial profile measured on the mesh)"""
import json
import os
import sys
import numpy as np
import sheet
C = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0.]])


class Solid:                                                                 # radius over height and angle about the axis of a bone, from its own vertices
    def __init__(s, bone, a, b, src, V):
        s.bone = bone; p = np.concatenate([V[x] for x in src if x in V]); s.a = a; s.L = np.linalg.norm(b - a); s.d = (b - a) / s.L
        x = np.cross(s.d, (0, 1, 0)); s.x = x / np.linalg.norm(x); s.y = np.cross(s.d, s.x); h, an, r = s.co(p); s.t = np.zeros((14, 16))
        for i in range(14):
            for j in range(16):
                m = (np.abs(h * 14 - i - .5) < .8) & (np.abs((an * 16 - j - .5 + 8) % 16 - 8) < .9)
                s.t[i, j] = np.quantile(r[m], .85) if m.sum() > 2 else 0
    def co(s, p):
        q = p - s.a; h = q @ s.d; u, v = q @ s.x, q @ s.y; return h / s.L, np.arctan2(v, u) / (2 * np.pi) % 1, np.hypot(u, v)
    def depth(s, p):
        h, an, r = s.co(p); ok = (h > .04) & (h < .96); i, j = np.clip((h * 14).astype(int), 0, 13), (an * 16).astype(int) % 16; return np.where(ok, s.t[i, j] - r, 0)


def solids(glb):
    """(solids by name, up to 260 points by bone), both in rest position on stage axes."""
    J, parts = sheet.load(glb); V = {}
    for P, N, ji, w, t, c, nm in parts:
        if 'decal' not in nm:
            b = ji[np.arange(len(ji)), w.argmax(1)]
            for k in np.unique(b):
                V.setdefault(J[k], []).append(P[(b == k) & (w.max(1) > .9)])
    V = {k: np.concatenate(v) for k, v in V.items()}; side = {b['name']: b for b in json.load(open(os.path.splitext(glb)[0] + '.json'))['bones']}
    hd = lambda n: C @ np.array(side[n]['head']); S = {}
    for q in 'LR':
        S['thigh_' + q] = Solid('thigh_' + q, hd('thigh_' + q), hd('shin_' + q), ['thigh_' + q, 'thigh_twist_' + q], V); S['shin_' + q] = Solid('shin_' + q, hd('shin_' + q), hd('foot_' + q), ['shin_' + q, 'shin_twist_' + q], V)
    for n, b, top in (('chest', 'spine_03', 9), ('pelvis', 'hips', 9), ('head', 'head', .26)):
        z = V[b]; x, z0 = z[:, 0].mean(), z[:, 2].min(); S[n] = Solid(b, np.array([x, 0, z0]), np.array([x, 0, min(z[:, 2].max(), z0 + top)]), [b], V)
    rng = np.random.default_rng(1)
    return S, {k: v[rng.permutation(len(v))[:260]] for k, v in V.items()}


ARM = lambda q: ['forearm_' + q, 'forearm_twist_' + q, 'hand_' + q]
PAIR = [(ARM(q), ['thigh_L', 'thigh_R', 'chest', 'pelvis', 'head']) for q in 'LR'] + [(['foot_L', 'shin_L'], ['shin_R', 'thigh_R']), (['foot_R', 'shin_R'], ['shin_L', 'thigh_L'])]


def main():
    S, pick = solids(sys.argv[1]); D = np.load(sys.argv[2]); names = list(D['names']); step = int(sys.argv[3]) if len(sys.argv) > 3 else 2
    for n in sorted(k[2:] for k in D.files if k.startswith('c_')):
        M = D['c_' + n]; out = []
        if n.endswith('_add'): continue
        for A, B in PAIR:
            for b in B:
                s = S[b]; best = (0, 0, '')
                for f in range(0, len(M), step):
                    Ti = np.linalg.inv(M[f][names.index(s.bone)])
                    for a in A:
                        if a not in pick: continue
                        T = Ti @ M[f][names.index(a)]; e = np.sort(s.depth(pick[a] @ T[:3, :3].T + T[:3, 3]))[-4]         # a few points: no single stray vertex
                        if e > best[0]: best = (e, f, a)
                if best[0] > .018: out.append(f'{best[2]} in {b} {best[0] * 1000:.0f} f{best[1]}')
        if out: print(f'{n:18}', '; '.join(out), flush=True)


if __name__ == '__main__':
    main()
