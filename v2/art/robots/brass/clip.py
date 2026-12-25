"""Range check: which rigid parts run into each other in a pose but not at rest?

    v2/tools/blender.sh v2/art/robots/brass/clip.py [pose,pose]
Prints pairs of bones, the deepest vertex penetration (mm) and where it is."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build import *
import make
import pose as PO
from kit.rig import Flex
from mathutils.bvhtree import BVHTree

reset()
S = skeleton()
with quality('game', **make.GAME):
    r = build(S)
arm = S.armature('brass_rig')
GROUP = {}
for g, m, b, mod in r.items:
    if isinstance(b, Flex) or mod.startswith(('wound', 'cap', 'decal')) or m in ('black', 'glass'):
        continue
    if b.startswith('act_') or b.startswith('x_'):
        continue
    b = {'index': 'fist', 'middle': 'fist', 'ring': 'fist', 'pinky': 'fist', 'thumb': 'fist'}.get(b.split('_')[0], b[:-2] if b[-2:] in ('_L', '_R') else b) + (b[-2:] if b[-2:] in ('_L', '_R') else '')
    src = next(x for x in [b] if True)
    GROUP.setdefault(b, []).append(g)
PARTS = {}
for b, gs in GROUP.items():
    if b.startswith('fist'):
        continue
    q = gs[0]
    for g in gs[1:]:
        q = q + g
    f = [t for p in q.f for t in ((p[0], p[i], p[i + 1]) for i in range(1, len(p) - 1))]
    PARTS[b] = (q.v, f)


def state():
    out = {}
    for b, (v, f) in PARTS.items():
        pb = arm.pose.bones[b]
        m = np.array(pb.matrix @ pb.bone.matrix_local.inverted())
        w = v @ m[:3, :3].T + m[:3, 3]
        out[b] = (w, BVHTree.FromPolygons(w.tolist(), f))
    return out


def hits(st):
    res = {}
    names = sorted(st)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            pairs = st[a][1].overlap(st[b][1])
            if pairs:
                ia = {p[0] for p in pairs}
                pts = st[a][0][list({k for q in ia for k in PARTS[a][1][q]})]
                res[a, b] = (len(pairs), pts.mean(0), np.ptp(pts, axis=0).max(), pairs)
    return res


PO.clear(arm)
base = hits(state())
for p in (args()[0].split(',') if args() else ['guard', 'open', 'punch', 'kick', 'crouch']):
    PO.POSES[p](arm)
    PO.solve(arm)
    print('==', p)
    for k, (n, c, size, pairs) in sorted(hits(state()).items(), key=lambda x: -x[1][0]):
        old = base.get(k)
        new = len(set(pairs) - set(old[3])) if old else n
        if new > 6:
            print(f'   {k[0]:>14} x {k[1]:<14} new {new:5d} (rest {old[0] if old else 0:4d})  at {np.round(c, 2)}  extent {size * 1000:.0f} mm')
