"""ECHO, the rabbit kicker. Contract entry points: skeleton(), PALETTE, build(S).

    v2/tools/blender.sh v2/art/robots/echo/make.py            full export
    v2/tools/blender.sh v2/art/robots/echo/preview.py OUT ... source previews
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import rig as _rig
_rig.PARENT.update({f'{n}_{s}': f'{p}_{s}' if p != 'head' else p for s in 'LR' for n, p in
                    (('x_ear_01', 'head'), ('x_ear_02', 'head'), ('x_ear_03', 'head'), ('x_shutter', 'head'), ('x_heel', 'foot'), ('x_damper', 'shin'))})      # which module they leave with
from shape import *
from shape import PALETTE          # noqa: F401  part of the contract
from arms import arms
from trunk import trunk, VC
from legs import legs
from boots import KX, KZ

UA, FA, TH, SH, AN = .285, .275, .421, .415, .165 * KZ


def skeleton():
    z = AN + SH + TH + .045 + .070 + .075 + .075 + .270 + .060              # head bone
    ear = Vector((-.004, .047, z + .226))
    d = Vector((-.20, .23, 1)).normalized()
    f = (.62, .78, 0)
    e1, e2, e3 = ear + d * .046, ear + d * .250, ear + d * .478
    lid = Vector((.012 + VC.x, 0, z + VC.z))
    hy = .134
    kn = Vector((.012, .107 + (hy - .107) * TH / (TH + SH), AN + SH))
    ax = (Vector((0, hy, AN)) - kn).normalized()
    c = kn + ax * (SH * .33) + Vector((-.1270, 0, 0))
    sec_ = [('x_ear_01_L', 'head', ear, e1, f), ('x_ear_02_L', 'x_ear_01_L', e1, e2, f), ('x_ear_03_L', 'x_ear_02_L', e2, e3, f),
            ('x_shutter_L', 'head', lid, lid + Vector((0, .05, 0)), (1, 0, 0)),
            ('x_damper_L', 'shin_L', c, c + ax * .12, (1, 0, 0)),
            ('x_heel_L', 'foot_L', (-.092 * KX, hy, .120 * KZ), (-.150 * KX, hy, .070 * KZ), (0, 0, 1))]
    acts = {'shoulder': ((-.050, .135, .150), (-.028, .006, UA * .34)),
            'elbow': ((-.030, 0, UA * .36), (-.034, 0, FA * .13)),
            'waist': ((-.040, .074, -.002), (-.052, .082, .070)),
            'knee': ((-.060, 0, TH * .34), (-.066, 0, SH * .14)),
            'ankle': ((-.062, 0, SH * .40), (-.076, 0, .020))}
    return Skeleton(secondary=sec_, acts=acts, ankle=AN, shin=SH, thigh=TH, hip_w=.107, foot_w=hy, knee_x=.012, toe_x=.150 * KX, toe_z=.040 * KZ, toe_len=.105 * KX,
                    pelvis=.045, spine_1=.070, spine_2=.075, spine_3=.075, chest=.270, neck=.060, head=.248, head_x=.012,
                    shoulder_w=.212, shoulder_z=.210, clav_y=.056, upperarm=UA, forearm=FA, palm=.092, finger=.104, finger_spread=.0250, thumb=.084)


def damage(r, S):
    sj, hj, n = S.head('upperarm_L'), S.head('thigh_L'), S.head('neck')

    def put(name, bone, xf, size, seed, fn):
        with coarse(*((60, .5) if fn == r.cap else (60, .5))):
            fn(name, bonded(torn(*size, seed, name.split('_')[0], fn == r.cap).xf(xf), bone))
    put('arm_L', 'clavicle_L', M((0, sj.y - .030, sj.z), (-90, 0, 0)), (.050, .060), 3, r.wound)
    put('leg_L', 'hips', M((0, hj.y - .010, hj.z + .006), (-125, 0, 0)), (.062, .064), 5, r.wound)
    put('head', 'spine_03', M(n + Vector((0, 0, .008))), (.048, .055), 8, r.wound)
    put('arm_L', 'upperarm_L', look(sj + Vector((0, .006, -.002)), (0, -1, .35)), (.038, .046), 11, r.cap)
    put('leg_L', 'thigh_L', look(hj + Vector((0, -.006, .014)), (0, -.45, 1)), (.052, .052), 13, r.cap)
    put('head', 'head', M(S.head('head') + Vector((-.006, 0, -.018)), (180, 0, 0)), (.040, .045), 17, r.cap)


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
                if b == bone and m in ('armor', 'white') and len(q.f) and not k.startswith(('cap', 'wound')):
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


def flat(S, u, v, w=.16):
    """Plane that touches the body at (u, v): lettering near the pole of a dome keeps its shape, settle() lays it on."""
    c, n, x = S.point(u, v), S.normal(u, v), S.jac(u, v)[1]
    x = x / np.linalg.norm(x)
    y = np.cross(n, x)
    return Loft.from_fn(lambda a, b: c + np.outer(b - .5, x) * w - np.outer(a - .5, y) * w * -1, 1)


def marks(r, S):
    zc = S.head('spine_03').z
    c = r.lofts['c']
    uz = lambda z: float(np.interp(z, (c.P[:, 0, 2] - zc), np.linspace(0, 1, c.NU)))
    r.decal(stencil(c, uz(.180), 0, 'E-05', .0275, .0106), 'spine_03')
    r.decal(stencil(flat(r.lofts['p'], .800, .25), .5, .5, '05', .0250, .0082, rot=0, mat='decal2'), 'pauldron_L', both=True)
    r.decal(stencil(r.lofts['t'], .735, -.020, 'KEEP CLEAR', .0125, .0120, rot=180, mat='decal2'), 'thigh_L', both=True)
    settle(r)


def build(S, cls=Robot):
    r = cls("echo", S)
    r.lofts = {}
    trunk(r, S), arms(r, S), legs(r, S), marks(r, S), damage(r, S)
    return r
