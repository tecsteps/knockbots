"""ANUBIS, the pharaoh. Contract entry points: skeleton(), PALETTE, build(S).

    v2/tools/blender.sh v2/art/robots/anubis/make.py            full export
    v2/tools/blender.sh v2/art/robots/anubis/preview.py OUT ... source previews
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from temple import *
from temple import PALETTE          # noqa: F401  part of the contract
from arms import arms, palm_frame
from trunk import trunk, collar_frame, leaf_length, LEAVES
from head import head, eye_axis, EAR, EAR_DIR, EAR_L
from legs import legs
from wound import stump, neck

UA, FA, TH, SH, ANK, HIP_W, SPREAD = .305, .300, .460, .445, .115, .106, 32.0


def skeleton():
    base = dict(ankle=ANK, shin=SH, thigh=TH, hip_w=HIP_W, foot_w=.122, knee_x=.010, toe_x=.144, toe_z=.028, toe_len=.112,
                pelvis=.050, spine_1=.072, spine_2=.080, spine_3=.082, chest=.365, neck=.088, head=.250, head_x=.012,
                shoulder_w=.236, shoulder_z=.268, clav_y=.068, upperarm=UA, forearm=FA, palm=.102, finger=.120, finger_spread=.0265, thumb=.096)
    acts = {'shoulder': ((-.062, .140, .160), (-.036, .006, UA * .34)),
            'elbow': ((-.055, 0, UA * .34), (-.055, 0, FA * .17)),
            'waist': ((-.052, .072, .010), (-.066, .084, .062)),
            'knee': ((-.068, 0, TH * .42), (-.064, 0, SH * .20)),
            'ankle': ((-.050, 0, SH * .54), (-.062, 0, .0))}
    P0 = Skeleton(acts=acts, **base)                                     # plain skeleton: the extra bones are placed from its joints
    sec_ = []
    h = P0.head('head') + Vector(EAR)
    sec_.append(('x_ear_L', 'head', h, h + Vector(EAR_DIR).normalized() * EAR_L, Vector((math.cos(.72), math.sin(.72), 0))))      # the cups look 41 degrees outwards: broad from the front and from the side
    c, ax = eye_axis(P0)                                                 # eyes: a ball bearing each, two lids that turn about the line from corner to corner
    side = Vector((1, 0, 0)); side = (side - ax * side.dot(ax)).normalized()
    sec_.append(('x_eye_L', 'head', c, c + ax * .030, Vector((0, 0, 1))))
    for n_ in ('x_shutter_01_L', 'x_shutter_02_L'):
        sec_.append((n_, 'head', c, c + side * .030, Vector((0, 0, 1))))
    for i in range(LEAVES):
        a = math.pi * (i + .5) / LEAVES
        m = collar_frame(P0, a)
        o, x, z = m.translation, m.to_3x3().col[0], m.to_3x3().col[2]
        sec_.append((f'x_collar_{i + 1:02d}_L', 'spine_03', o, o + x * leaf_length(a), z))
    z = P0.head('hips').z
    q, zz = Vector((.106, 0, z - .012)), [.088, .092, .095, .097, .098]    # loin panel: five links down the front
    d = Vector((.07, 0, -1)).normalized()
    for i, l in enumerate(zz):
        sec_.append((f'x_loin_{i + 1:02d}', 'hips' if not i else f'x_loin_{i:02d}', q, q + d * l, (1, 0, 0)))
        q = q + d * l
    z = P0.head('spine_03').z + .306
    q = Vector((-.170, .118, z - .008))                                      # cape: one chain per half, from the bar at the shoulder blades
    out = Vector((-.90, .44, 0)).normalized()
    for i, l in enumerate((.190, .195, .200, .200, .200)):
        d = (Vector((0, 0, -1)) + out * (.05, .07, .09, .10, .10)[i]).normalized()
        sec_.append((f'x_cape_{i + 1:02d}_L', 'spine_03' if not i else f'x_cape_{i:02d}_L', q, q + d * l, out))
        q = q + d * l
    return Skeleton(secondary=sec_, acts=acts, **base)


def damage(r, S):
    sj, hj, n = S.head('upperarm_L'), S.head('thigh_L'), S.head('neck')

    def put(name, bone, xf, size, seed, fn):
        with coarse(*((40, .7) if fn == r.cap else (30, .9))):
            fn(name, bonded(stump(*size, seed, name.split('_')[0], fn == r.cap).xf(xf), bone))
    put('arm_L', 'clavicle_L', M((0, sj.y - .040, sj.z), (-90, 0, 0)), (.058, .060), 3, r.wound)
    put('leg_L', 'hips', M((.004, hj.y - .002, hj.z + .002), (-148, 0, 0)), (.066, .066), 5, r.wound)
    with coarse(30, .9):
        r.wound('head', bonded(neck(S), 'spine_03'))
    put('arm_L', 'upperarm_L', look(sj + Vector((0, .006, -.002)), (0, -1, .35)), (.044, .048), 11, r.cap)
    put('leg_L', 'thigh_L', look(hj + Vector((0, -.004, .012)), (0, -.45, 1)), (.050, .050), 13, r.cap)
    put('head', 'head', M(S.head('head') + Vector((-.004, 0, -.040)), (180, 0, 0)), (.044, .045), 17, r.cap)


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
    """Few marks, let in as gold wire: his number on the thigh, the measure of weight on the forearm."""
    r.decal(stencil(r.lofts['g_leg'], .53, -.176, 'A-08', .0150, .0098, rot=-90), 'thigh_L', both=True)
    settle(r)


def build(S, cls=Robot):
    r = cls("anubis", S)
    r.lofts = {}
    trunk(r, S), head(r, S), arms(r, S), legs(r, S), marks(r, S), damage(r, S)
    return r
