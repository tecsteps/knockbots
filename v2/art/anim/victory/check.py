"""Ground penetration, foot sliding, reach and self-intersection of victory moves.  python3 check.py [move ...]"""
import importlib
import os
import sys
importlib.import_module(os.environ.get('KB_BODY', 'volt'))            # KB_BODY=<robot>: his moves
import base as B
from importlib.util import module_from_spec, spec_from_file_location
sp = spec_from_file_location('kbmeasure', os.path.join(B.SRC, 'tools/measure.py')); M = module_from_spec(sp); sp.loader.exec_module(M)


def through(s, step=2):
    """Deepest a glove, forearm or shin gets into another part (convex hulls, so hollow armour counts as full): (mm, frame, part, other part)."""
    import numpy as np; from scipy.spatial import ConvexHull
    S = B.S; r = S.RIG; hull = {k: h for k, h in S.HULL.items() if k in r.i}; eq = {k: ConvexHull(h).equations for k, h in hull.items()}; worst = {}
    core = ['head', 'spine_01', 'spine_02', 'spine_03', 'hips']; hand = lambda q: [k for k in hull if k.startswith(('forearm_', 'hand_', 'index', 'middle', 'ring', 'pinky', 'thumb')) and k.endswith('_' + q)]
    pairs = [(a, b) for q, o in ('LR', 'RL') for a in hand(q) for b in core + ['pauldron_' + o, 'upperarm_' + o, 'thigh_L', 'thigh_R', 'shin_L', 'shin_R'] + (hand(o) if q == 'L' else [])] + [(a, b) for a in ('shin_L', 'foot_L', 'toe_L') for b in ('shin_R', 'foot_R', 'toe_R')]
    for f in range(0, len(s['G']), step):
        M = {k: (s['G'][f, r.i[k]] @ r.R[r.i[k]].T, s['X'][f, r.i[k]], r.h[r.i[k]]) for k in hull}; W = {k: (h - M[k][2]) @ M[k][0].T + M[k][1] for k, h in hull.items()}; mid = {k: w.mean(0) for k, w in W.items()}; rad = {k: np.linalg.norm(w - mid[k], axis=1).max() for k, w in W.items()}
        for a, b in pairs:
            if np.linalg.norm(mid[a] - mid[b]) > rad[a] + rad[b]: continue
            A, t, o = M[b]; p = (np.concatenate([W[a], W[a] * .5 + mid[a] * .5]) - t) @ A + o; d = (-(p @ eq[b][:, :3].T + eq[b][:, 3]).max(1)).max()
            if d > worst.get((a, b), (0, 0))[0]: worst[a, b] = (d, f)
    return sorted(((round(v[0] * 1000), v[1], *k) for k, v in worst.items()), reverse=True)


for n in sys.argv[1:] or B.names():
    c, s = B.solved(n); o = M.one(c, s)
    print(f"{n:18s}", c.n, 'pen', o['penetration_mm'], o['penetration_at'], 'slide', o['slide_mm'], 'miss', o['reach_miss_mm'], 'height', o['height'], 'through', through(s)[:4])
