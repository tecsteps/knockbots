"""Rest skeleton, contact hull and measuring mesh for art/anim straight from the source model
(same files as anim/tools/dump_glb.py writes from a GLB): rig.py ANIM_COPY WORKDIR"""
import json
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy.spatial import ConvexHull
import dry as D
import sheet

anim, work = sys.argv[1:3]
S, parts = sheet.model()
arm = D.Arm(S)
B = [b for b in arm.pose.bones if not b.name.startswith(('x_', 'mch_'))]
names = [b.name for b in B]
I = {n: i for i, n in enumerate(names)}


def up(n):
    while n not in I:
        n = arm.pose.bones[n].parent.name
    return I[n]


ln = [float((b.bone.tail_local - b.bone.head_local).length) for b in B]
json.dump(dict(names=names, parent=[I[b.parent.name] if b.parent else -1 for b in B], rest=[np.array(b.bone.matrix_local).tolist() for b in B], length=ln,
               tail=[[float(x) for x in b.bone.tail_local] for b in B], props=dict(head=ln[I['head']], pauldron_follow=[[f'pauldron_{s}', f'upperarm_{s}', D.PO.FOLLOW] for s in 'LR']), body='viper', source='viper/build.py'),
          open(f'{anim}/rigs/viper.json', 'w'))
P, N, BB, W, C, OWN = [], [], [], [], [], []
for V, T, nn, m, b, mod in parts:
    if mod.startswith('decal'):
        continue
    if isinstance(b, tuple):
        w = b.weights(V)
        w2, b2 = np.stack([1 - w, w], 1), np.array([up(b[0]), up(b[1])])
        own = not (b[0].startswith('x_') or b[1].startswith('x_'))
    else:
        w2, b2, own = np.tile([1., 0.], (len(V), 1)), np.array([up(b), up(b)]), not b.startswith('x_')
    P.append(V[T]), N.append(nn), W.append(w2[T]), BB.append(np.tile(b2, (len(T), 3, 1))), C.append(np.tile(D.look_of(m)[0], (len(T), 1))), OWN.append(np.full((len(T), 3), own))
P, N, BB, W, C, OWN = (np.concatenate(x) for x in (P, N, BB, W, C, OWN))
hull = {}
for i, n in enumerate(names):
    q = np.unique(np.round(P.reshape(-1, 3)[(BB.reshape(-1, 2)[:, 0] == i) & OWN.ravel()], 4), axis=0)
    if len(q) >= 8 and not n.startswith('act_'):
        if n in ('hips', 'neck') or n.startswith('spine'):        # crest and back spikes are no feet to balance on: the fall uses the bare back
            q[:, 0] = np.maximum(q[:, 0], np.array(B[i].bone.head_local)[0] - .125)
        if n == 'head':
            q = q[q[:, 0] > np.array(B[i].bone.head_local)[0] - .11]
        h = q[ConvexHull(q, qhull_options='QJ').vertices]
        if len(h) > 40:
            k = np.arange(90) + .5
            ph, th = np.arccos(1 - 2 * k / 90), np.pi * (1 + 5 ** .5) * k
            h = h[np.unique((h @ np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)])).argmax(0))]
        hull[n] = h
np.savez(f'{anim}/rigs/viper_hull.npz', **hull)
os.makedirs(work, exist_ok=True)
np.savez(f'{work}/mesh_viper.npz', P=P.astype('f4'), N=N.astype('f4'), B=BB.astype('i4'), W=W.astype('f4'), C=C.astype('f4'), own=OWN)
print('bones', len(names), 'tris', len(P), 'hull', sum(map(len, hull.values())), 'low', P[..., 2].min())
