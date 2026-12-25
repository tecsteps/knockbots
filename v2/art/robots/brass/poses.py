"""Frames of solved clips as world deformation matrices, for review.py shots c:CLIP:FRAME:VIEW.
    KB_BODY=brass KB_ANIM_WORK=WORK python3 poses.py ANIM_DIR OUT.npz clip:frame ..."""
import sys
import numpy as np
anim, out, *want = sys.argv[1:]
sys.path[:0] = [anim, anim + '/tools']
import clips
import solver as S
r, D = S.RIG, {'names': np.array(S.RIG.names)}
for w in want:
    n, f = w.split(':')
    c, s = clips.solved(n)
    G, X = S.driven(r, s['G'][[int(f)]], s['X'][[int(f)]] - s['root'][[int(f)]][:, None])
    A = G @ S.T(r.R)
    M = np.zeros((len(r.names), 4, 4))
    M[:, :3, :3], M[:, :3, 3], M[:, 3, 3] = A[0], (X - S.mv(A, r.h))[0], 1
    D[w] = M
np.savez(out, **D)
