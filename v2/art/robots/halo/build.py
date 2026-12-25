"""HALO, the angel. Contract entry points: skeleton(), PALETTE, build(S).

    v2/tools/blender.sh v2/art/robots/halo/make.py            full export
    v2/tools/blender.sh v2/art/robots/halo/preview.py OUT ... source previews
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import rig as _rig
if 'neck' not in _rig.ACTS:                                                  # a fifth ram pair, aimed like the shared ones; must stand before the other imports
    _rig.ACTS['neck'] = ('spine_03', 'head')
    _new = [(f'act_neck_{s}_{e}', p) for s in 'LR' for e, p in zip('ab', ('spine_03', 'head'))]
    _rig.HIERARCHY.extend(_new)
    _rig.PARENT.update(_new)
from organic import *
from organic import PALETTE          # noqa: F401  part of the contract
from arms import arms
from trunk import trunk, RC, RT, RR, RP
from legs import legs
from wings import wings, feather_bones
from wound import stump

UA, FA, TH, SH = .305, .300, .470, .460


def skeleton():
    ring_ax = Vector((-math.cos(RT), 0, -math.sin(RT)))
    fl = Vector((.012 * .352 - .048, .1038, .130 + SH * .352))                  # top edge of the calf flap: 64.8 % down the shin
    sec_ = [('x_brace_ring', 'spine_03', RP, RP + Vector((-.02, 0, .06)), (1, 0, 0)),       # hinge of the three roller arms
            ('x_ring', 'x_brace_ring', RC, RC + ring_ax * .06, (0, 0, 1)),
            ('x_brace_axis', 'x_ring', RC + ring_ax * 1.5, RC + ring_ax * 1.56, (0, 0, 1)),     # no geometry: the long lever makes the engine's spring on x_ring stiff
             *feather_bones(),
            ('x_flap_L', 'shin_L', fl, fl + Vector((-.012, 0, -.05)))]
    acts = {'shoulder': ((-.052, .150, .175), (-.030, .006, UA * .34)),
            'elbow': ((-.030, 0, UA * .36), (-.034, 0, FA * .12)),
            'waist': ((-.040, .055, .020), (-.050, .058, .010)),
            'neck': ((-.047, .079, .314), (-.044, .0445, -.010)),
            'knee': ((-.044, 0, TH * .42), (-.046, 0, SH * .10)),
            'ankle': ((-.040, 0, SH * .56), (-.046, 0, .004))}
    return Skeleton(secondary=sec_, acts=acts, ankle=.130, shin=SH, thigh=TH, hip_w=.098, foot_w=.105, knee_x=.012, toe_x=.128, toe_z=.030, toe_len=.112,
                    pelvis=.050, spine_1=.075, spine_2=.085, spine_3=.085, chest=.335, neck=.085, head=.262, head_x=.012,
                    shoulder_w=.225, shoulder_z=.250, clav_y=.060, upperarm=UA, forearm=FA, palm=.094, finger=.106, finger_spread=.0245, thumb=.084)


def damage(r, S):
    sj, hj, n = S.head('upperarm_L'), S.head('thigh_L'), S.head('neck')

    def put(name, bone, xf, size, seed, fn):
        with coarse(*((40, .7) if fn == r.cap else (30, .9))):
            fn(name, bonded(stump(*size, seed, name.split('_')[0], fn == r.cap).xf(xf), bone))
    put('arm_L', 'clavicle_L', M((0, sj.y - .030, sj.z), (-90, 0, 0)), (.054, .062), 3, r.wound)
    put('leg_L', 'hips', M((0, hj.y - .004, hj.z + .004), (-125, 0, 0)), (.064, .066), 5, r.wound)
    put('head', 'spine_03', M(n + Vector((0, 0, .004))), (.050, .055), 8, r.wound)
    put('arm_L', 'upperarm_L', look(sj + Vector((0, .006, -.002)), (0, -1, .35)), (.040, .048), 11, r.cap)
    put('leg_L', 'thigh_L', look(hj + Vector((0, -.004, .012)), (0, -.45, 1)), (.046, .050), 13, r.cap)
    put('head', 'head', M(S.head('head') + Vector((-.004, 0, -.012)), (180, 0, 0)), (.040, .045), 17, r.cap)


def settle(r, off=.0007):
    """Cast every mark onto the finished shell below it, so that no letter sinks in or floats. Runs on the final copies:
    the lettering of the other side is turned in place and lies on a different part of the curve."""
    try:
        from mathutils.bvhtree import BVHTree
    except ImportError:                                                      # the dry preview has no ray casts
        return
    from kit import scene
    trees = {}
    for g, _, bone, mod in r.items:
        if not mod.startswith('decal'):
            continue
        if bone not in trees:
            V, T, n0 = [], [], 0
            for q, m, b, k in r.items:
                if b == bone and m == 'armor' and len(q.f) and not k.startswith(('cap', 'wound')):
                    V.append(np.asarray(q.v)), T.append(np.asarray(scene.triangulate(q.v, q.f))[:, :3] + n0)
                    n0 += len(q.v)
            trees[bone] = BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate(T).tolist()) if V else None
        if trees[bone] is None:
            continue
        v = np.array(g.v, float)
        a = sum((np.cross(v[f[1]] - v[f[0]], v[f[2]] - v[f[0]]) for f in g.f), np.zeros(3))
        a /= np.linalg.norm(a)
        for i, p in enumerate(v):
            h, _, _, _ = trees[bone].ray_cast(Vector(p + a * .02), Vector(-a), .04)
            if h is not None:
                v[i] = np.array(h) + a * off
        g.v = v


def marks(r, S):
    """Small navy service marks; every one exists as decal and decal_flip."""
    r.decal(stencil(r.lofts['p'], .50, -.112, 'H-03', .0150, .0088, rot=-90), 'pauldron_L', both=True)
    r.decal(stencil(r.lofts['t'], .800, -.050, '180 KG', .0105, .0122, rot=180), 'thigh_L', both=True)
    r.decal(stencil(r.lofts['w'], .20, .25, 'NO STEP', .0085, .0028, rot=90), 'x_feather_01_L', module='core', both=True)
    settle(r)


def build(S, cls=Robot):
    r = cls("halo", S)
    r.lofts = {}
    trunk(r, S), arms(r, S), legs(r, S), wings(r, S), marks(r, S), damage(r, S)
    return r
