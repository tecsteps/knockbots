"""Bend between neighbouring tail links (degrees) in every clip: tailcheck.py CLIPS.glb"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import dry as D
import moves as M
arm = D.Arm(D.skeleton())
C = M.Clips(sys.argv[1], arm)
N = [f'x_tail_{i:02d}' for i in range(1, 9)]
B = arm.data.bones
top = []
for name in sorted(C.anim):
    if name.endswith('_add'):
        continue
    c, w = C.get(name), np.zeros(7)
    for f in range(0, len(c['@hips']), 3):
        C.pose(c, f)
        X = D.fast(arm)
        d = [X[n][:3, :3] @ np.array((B[n].tail_local - B[n].head_local).normalized()) for n in N]
        w = np.maximum(w, [np.degrees(np.arccos(np.clip(a @ b, -1, 1))) for a, b in zip(d, d[1:])])
    top.append((w.max(), name, w.round().astype(int).tolist()))
for t in sorted(top, reverse=True)[:14] + [t for t in top if t[1] in ('idle', 'walk_f')]:
    print(round(t[0]), t[1], t[2])
