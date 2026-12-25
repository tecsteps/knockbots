"""RONIN, the samurai. Contract entry points: skeleton(), PALETTE, build(S).

    v2/tools/blender.sh v2/art/robots/ronin/make.py            full export
    v2/tools/blender.sh v2/art/robots/ronin/preview.py OUT ... source previews
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lac import *
from lac import PALETTE          # noqa: F401  part of the contract
from arms import arms, PIV
from trunk import trunk, frames, RAIL
from head import head, hat_frame, HAT
from legs import legs
from wound import stump, neck, hang

UA, FA, TH, SH, ANK, HIP_W, SPREAD = .300, .290, .435, .435, .115, .108, 32.0


def skeleton():
    base = dict(ankle=ANK, shin=SH, thigh=TH, hip_w=HIP_W, foot_w=.125, knee_x=.010, toe_x=.142, toe_z=.028, toe_len=.112,
                pelvis=.050, spine_1=.070, spine_2=.080, spine_3=.085, chest=.355, neck=.066, head=.235, head_x=.014,
                shoulder_w=.240, shoulder_z=.262, clav_y=.070, upperarm=UA, forearm=FA, palm=.098, finger=.112, finger_spread=.0275, thumb=.090)
    acts = {'shoulder': ((-.066, .150, .150), (-.038, .006, UA * .34)),
            'elbow': ((-.058, 0, UA * .34), (-.058, 0, FA * .17)),
            'waist': ((-.050, .070, .022), (-.066, .080, -.004)),
            'knee': ((-.070, 0, TH * .42), (-.066, 0, SH * .20)),
            'ankle': ((-.052, 0, SH * .52), (-.062, 0, .0))}
    P0 = Skeleton(acts=acts, **base)                                     # plain skeleton: the extra bones are placed from its joints
    fr = frames(P0)
    sec_ = []
    for n, par, l in (('x_tasset_F', 'hips', .235), ('x_tasset_B', 'hips', .215), ('x_tasset_L', 'hips', .250)):
        m = {k: v for k, v in fr.values()}[n]
        o = m @ Vector((.030, 0, -.004))
        z, x = m.to_3x3().col[2], m.to_3x3().col[0]
        sec_.append((n, par, o, o + z * l, x))
        sec_.append((f'x_brace_{n[2:]}', n, o + z * l * .96, o + z * (l * .96 + .03), x))            # no geometry: the engine takes it as the lever, so the lower edge of the panel meets the thigh
    U, F = P0.frame('upperarm_L'), P0.frame('forearm_R')
    for i, z in enumerate((.022, .096, .164)):
        h = U @ Vector((0, -.092 - .008 * i, z + .004))
        sec_.append((f'x_sode_{i + 1:02d}_L', 'pauldron_L' if not i else f'x_sode_{i:02d}_L', h, h + U.to_3x3().col[2] * .078, (1, 0, 0)))
    n = Vector((-.118, .040, P0.head('neck').z - .030))
    d = [Vector(v) for v in ((-.30, .16, -1), (-.26, .16, -1), (-.20, .14, -1), (-.15, .12, -1), (-.12, .10, -1), (-.10, .08, -1), (-.09, .06, -1), (-.08, .05, -1))]
    for i, v in enumerate(d):
        q = n + v.normalized() * .088
        sec_.append((f'x_scarf_{i + 1:02d}', 'spine_03' if not i else f'x_scarf_{i:02d}', n, q, (0, 1, 0)))
        n = q
    for k, (a, dx, dy) in enumerate(((Vector((.132, -.052, 1.078)), .10, .10), (Vector((.130, -.074, 1.078)), .11, -.16))):
        l = (.115, .135) if k == 0 else (.095, .125)
        v = Vector((dx, dy, -1)).normalized()
        q = a + v * l[0]
        sec_ += [(f'x_rope_{2 * k + 1:02d}', 'hips', a, q, (1, 0, 0)), (f'x_rope_{2 * k + 2:02d}', f'x_rope_{2 * k + 1:02d}', q, q + v * l[1], (1, 0, 0))]
    H = hat_frame(P0)
    sec_.append((HAT, 'head', H.translation, H @ Vector((0, 0, .10)), (1, 0, 0)))
    pv = F @ Vector((PIV[0], .009, FA * PIV[2]))
    sec_.append(('x_fang_blade_R', 'forearm_R', pv, pv - F.to_3x3().col[2] * .12, (1, 0, 0)))
    return Skeleton(secondary=sec_, acts=acts, **base)


def damage(r, S):
    sj, hj, n = S.head('upperarm_L'), S.head('thigh_L'), S.head('neck')

    def put(name, bone, xf, size, seed, fn):
        with coarse(*((40, .7) if fn == r.cap else (30, .9))):
            fn(name, bonded(stump(*size, seed, name.split('_')[0], fn == r.cap).xf(xf), bone))
    put('arm_L', 'clavicle_L', M((0, sj.y - .040, sj.z), (-90, 0, 0)), (.058, .060), 3, r.wound)
    with coarse(30, .9):
        r.wound('leg_L', bonded(Group().add(stump(.066, .066, 5, 'leg').xf(M((.004, hj.y - .002, hj.z + .002), (-148, 0, 0)))).add(hang(hj)), 'hips'))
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


# the sign "wave" (the first half of the word ronin): strokes as (x, y, half width) in a unit box
NAMI = [[(.06, .93, .020), (.15, .87, .046), (.23, .79, .030)], [(.00, .67, .020), (.09, .61, .046), (.17, .53, .028)], [(.04, .02, .046), (.11, .16, .040), (.24, .40, .008)],
        [(.57, 1.0, .018), (.64, .93, .040), (.68, .87, .024)], [(.42, .83, .036), (.42, .45, .032), (.41, .10, .036)], [(.40, .06, .040), (.50, .13, .032), (.62, .24, .006)],
        [(.42, .825, .026), (.65, .84, .026), (.88, .83, .036)], [(.87, .84, .032), (.87, .64, .030), (.86, .44, .030)], [(.42, .635, .022), (.86, .645, .022)], [(.42, .445, .024), (.87, .455, .024)],
        [(.88, .37, .034), (.80, .28, .024), (.70, .22, .006)], [(.55, .44, .018), (.70, .22, .036), (.88, .06, .052), (1.0, .02, .010)]]


def brush(S, u, v, size, h, rot=180.0):
    pts, faces = [], []
    for st in NAMI:
        q = np.array(st)
        k = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q[:, :2], axis=0), axis=1))]
        t = np.linspace(0, k[-1], max(3, int(k[-1] * size / .0115) + 2))
        p, w = np.c_[np.interp(t, k, q[:, 0]), np.interp(t, k, q[:, 1])], np.interp(t, k, q[:, 2])
        d = np.gradient(p, axis=0)
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        nn = np.c_[-d[:, 1], d[:, 0]]
        b = len(pts)
        for i in range(len(p)):
            pts += [p[i] + nn[i] * w[i], p[i] - nn[i] * w[i]]
        faces += [(b + 2 * i, b + 2 * i + 1, b + 2 * i + 3, b + 2 * i + 2) for i in range(len(p) - 1)]
    return on_surface(S, u, v, (np.array(pts) - .5) * size, faces, h, rot)


def marks(r, S):
    """Few marks: the wave sign on the left shoulder, a small type line on the rail side of the thigh."""
    d = r.lofts['d']
    r.decal(brush(d, .52, .750, .082, .0148), 'pauldron_L', both=True)
    r.decal(stencil(r.lofts['g'], .70, -.250, 'R-04', .0125, .0108, rot=-90), 'forearm_L', both=True)
    settle(r)


def build(S, cls=Robot):
    r = cls("ronin", S)
    r.lofts = {}
    trunk(r, S), head(r, S), arms(r, S), legs(r, S), marks(r, S), damage(r, S)
    return r
