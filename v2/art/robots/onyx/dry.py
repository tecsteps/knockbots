"""Build, pose and look at the robot without Blender (stub bpy, mathutils from PyPI, own rasteriser).
For shape work and for checking every shared clip; the real pictures come from review.py.

    python dry.py OUT.png pose view[,view] [quality] [WxH]        views: front34 side ... or shots of preview.SHOT
"""
import math
import os
import subprocess
import sys
import types
import numpy as np
import mathutils
from mathutils import Matrix, Quaternion, Vector
HERE = os.path.dirname(os.path.abspath(__file__))
sys.modules['mathutils.geometry'], sys.modules['mathutils.bvhtree'] = mathutils.geometry, types.ModuleType('mathutils.bvhtree')



def _cdt(pts, edges, faces, kind, eps):
    import triangle
    P_ = np.array([p[:2] for p in pts], float)
    E = np.array(edges, int)
    d = triangle.triangulate(dict(vertices=P_, segments=E), 'p')
    V, T = d['vertices'], d['triangles']
    c = V[T].mean(1)
    L = P_[faces[0]]
    a, b = L, np.roll(L, -1, 0)
    y = (a[None, :, 1] > c[:, None, 1]) != (b[None, :, 1] > c[:, None, 1])
    with np.errstate(divide='ignore', invalid='ignore'):
        x = a[:, 0] + (c[:, None, 1] - a[:, 1]) * (b[:, 0] - a[:, 0]) / (b[:, 1] - a[:, 1])
    T = T[(np.count_nonzero(y & (c[:, None, 0] < x), 1) % 2) == 1]
    q = V[T]
    neg = (q[:, 1, 0] - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1]) - (q[:, 1, 1] - q[:, 0, 1]) * (q[:, 2, 0] - q[:, 0, 0]) < 0
    T[neg] = T[neg][:, ::-1]
    return [Vector(v) for v in V], [], [tuple(int(i) for i in t) for t in T], [[i] if i < len(P_) else [] for i in range(len(V))], [], []


def _tess(loops):
    P_ = np.array(loops[0], float)
    n = np.cross(P_ - P_.mean(0), np.roll(P_, -1, 0) - P_.mean(0)).sum(0)
    x = np.cross(n, (1, 0, 0) if abs(n[0]) < abs(n[2]) + abs(n[1]) else (0, 1, 0))
    x /= max(np.linalg.norm(x), 1e-12)
    y = np.cross(n, x)
    y /= max(np.linalg.norm(y), 1e-12)
    k = len(P_)
    try:
        return _cdt(np.c_[P_ @ x, P_ @ y] * 100, [(i, (i + 1) % k) for i in range(k)], [list(range(k))], 1, 0)[2]
    except Exception:
        return [(0, i, i + 1) for i in range(1, k - 1)]


mathutils.geometry.delaunay_2d_cdt = _cdt
mathutils.geometry.tessellate_polygon = _tess


class _Any(types.ModuleType):
    def __getattr__(self, k):
        if k.startswith('__'):
            raise AttributeError(k)
        return _Any(k)

    def __call__(self, *a, **k):
        return _Any('x')


bpy = _Any('bpy')
bpy.types = types.SimpleNamespace(NodeSocket=type('NodeSocket', (), {}))
sys.modules['bpy'] = bpy
sys.path[:0] = [HERE, os.path.join(HERE, '../..')]
from build import *                                       # noqa: E402,F403
from kit import scene                                     # noqa: E402
import pose as PO                                         # noqa: E402


class PB:
    def __init__(self, arm, name, parent, rest, tail):
        self.arm, self.name, self.parent = arm, name, parent
        self.bone = types.SimpleNamespace(name=name, matrix_local=rest, head_local=rest.translation.copy(), tail_local=tail, parent=parent and parent.bone)
        self.constraints = []
        self._b, self._m, self._v = Matrix.Identity(4), None, -1
        self.off = (parent.bone.matrix_local.inverted() @ rest) if parent else rest

    rotation_quaternion = property(lambda s: s.matrix_basis.to_quaternion(), lambda s, q: s._set(q=q))
    location = property(lambda s: s.matrix_basis.translation.copy(), lambda s, v: s._set(v=v))

    def _set(self, q=None, v=None):
        m = (q.to_matrix().to_4x4() if q is not None else self.matrix_basis.to_3x3().to_4x4())
        m.translation = Vector(v) if v is not None else self.matrix_basis.translation
        self.matrix_basis = m

    @property
    def matrix_basis(self):
        return self._b

    @matrix_basis.setter
    def matrix_basis(self, m):
        self._b = m
        self.arm.clock += 1

    @property
    def base(self):
        return self.parent.matrix @ self.off if self.parent else self.off

    @property
    def matrix(self):
        if self._v != self.arm.clock:                    # nothing moved since: keep it
            self._m, self._v = self.base @ self._b, self.arm.clock
        return self._m.copy()

    @matrix.setter
    def matrix(self, m):
        self.matrix_basis = self.base.inverted() @ m

    head = property(lambda s: s.matrix.translation)


class Bones(dict):
    __iter__ = lambda s: iter(s.values())


class Arm:
    def __init__(self, S):
        self.clock, B = 0, Bones()
        for n, par in S.bones:
            h, t = S.J[n]
            y = (t - h).normalized()
            f = S.F[n]
            z = (f - y * f.dot(y)).normalized()
            m = Matrix((y.cross(z), y, z)).transposed().to_4x4()
            m.translation = h
            B[n] = PB(self, n, B.get(par), m, t.copy())
        self.pose = types.SimpleNamespace(bones=B)
        self.data = types.SimpleNamespace(bones=Bones({n: b.bone for n, b in B.items()}))


def skin(arm):
    return {n: np.array(b.matrix @ b.bone.matrix_local.inverted()) for n, b in arm.pose.bones.items()}


def fast(arm):
    """All matrices parents first (the property walks the chain every time)."""
    W, out = {}, {}
    for n, b in arm.pose.bones.items():
        W[n] = (W[b.parent.name] @ b.off if b.parent else b.off) @ b.matrix_basis
        out[n] = np.array(W[n] @ b.bone.matrix_local.inverted())
    return out


def mesh(r, hide=()):
    """[(V, triangles, corner normals, material, bone, module)]"""
    out = []
    for g, m, b, mod in r.items:
        base = mod.split('@')[-1]
        if not g.f or mod.startswith('decal_flip') or (mod.startswith(('wound_', 'cap_')) and not (mod.startswith('wound_') and mod[6:] in hide)) or m == 'glass':
            continue
        if any(base == h or (h[:3] == 'arm' and base == 'pauldron_' + h[-1]) or (h[:3] == 'leg' and base == 'shin_' + h[-1]) for h in hide):
            continue
        T = scene.triangulate(g.v, g.f)
        i, n = scene._flat(T)
        out.append((g.v, i.reshape(-1, 3), scene.corner_normals(g.v, i, n, 40.0 if g.smooth else .5).reshape(-1, 3, 3), m, b, mod))
    return out


def deform(part, X):
    V, T, N, m, b, mod = part
    f = lambda M_, v, w=1: v @ M_[:3, :3].T + M_[:3, 3] * w
    if isinstance(b, tuple):
        w = b.weights(V)[:, None]
        P_ = f(X[b[0]], V) * (1 - w) + f(X[b[1]], V) * w
        wc = w[T]
        NN = (N @ X[b[0]][:3, :3].T) * (1 - wc) + (N @ X[b[1]][:3, :3].T) * wc
    else:
        P_, NN = f(X[b], V), N @ X[b][:3, :3].T
    return P_, NN


def look_of(m):
    s = PALETTE.get(m) or {}
    s = s if isinstance(s, dict) else {}
    c, k = s.get('color', (.5, .5, .5)), s.get('kind', '')
    if m in ('chrome',):
        return (.7, .7, .7), .12, 1, 0
    if m == 'copper':
        return (.86, .42, .27), .3, 1, 0
    if m in ('black', 'burnt'):
        return (.01, .01, .01), .9, 0, 0
    if k == 'glow':
        return c, .5, 0, 1.6
    if k == 'onyx_forge':
        return tuple(x * 1.5 for x in c), s['rough'], float(not s['enamel']), 0
    if k == 'onyx_blade':
        return (.38, .375, .37), .28, 1, 0
    if m == 'lattice':
        return (.16, .155, .15), .45, 1, 0
    return c, s.get('rough', .4), float('metal' in k or 'strike' in k or 'torn' in k), 0


def exe():
    p = os.path.join(os.environ.get('KB_DRY', os.environ.get('TMPDIR', '/tmp')), 'ras')
    if not os.path.exists(p) or os.path.getmtime(p) < os.path.getmtime(HERE + '/ras.cc'):
        subprocess.run(['clang++', '-O3', '-std=c++20', '-w', '-ffast-math', HERE + '/ras.cc', '-o', p], check=True)
    return p


def picture(parts, X, cam, tgt, foc, size, out, floor=True):
    rows = []
    for p in parts:
        V, N = deform(p, X)
        c, r, m, e = look_of(p[3])
        T = p[1]
        k = len(T)
        rows.append(np.concatenate([V[T].reshape(k, 9), N.reshape(k, 9), np.broadcast_to(np.array([*c, r, m, e]), (k, 6))], 1))
    if floor:
        q, z = 9, 0.0
        for t in (((-q, -q, z), (q, -q, z), (q, q, z)), ((-q, -q, z), (q, q, z), (-q, q, z))):
            rows.append(np.array([[*np.array(t).ravel(), *(0, 0, 1) * 3, .05, .05, .054, .5, 0, 0]]))
    D = np.concatenate(rows).astype('<f4')
    cam, tgt = Vector(cam), Vector(tgt)
    f = (tgt - cam).normalized()
    r = f.cross(Vector((0, 0, 1))).normalized()
    u = r.cross(f)
    tmp = out + '.bin'
    with open(tmp, 'wb') as q:
        q.write(np.array([size[0], size[1], len(D)], '<i4').tobytes() + np.array([*cam, *r, *u, *f, foc], '<f4').tobytes() + D.tobytes())
    subprocess.run([exe(), tmp, out + '.ppm'], check=True)
    from PIL import Image
    Image.open(out + '.ppm').save(out)
    os.remove(tmp), os.remove(out + '.ppm')


VIEWS = {'front': 0, 'front34': -38, 'side': -90, 'back34': -142, 'back': 180, 'far34': 38, 'far': 90, 'top': -38}
SHOT = {'head': ('head', (1.05, -.62, .22), (.0, 0, .10), 2.3), 'headtop': ('head', (.75, -.60, .75), (.0, 0, .12), 2.3), 'headside': ('head', (.10, -1.2, .10), (-.02, 0, .10), 2.3), 'headfront': ('head', (1.2, -.05, .06), (.0, 0, .08), 2.0), 'neck': ('neck', (.65, -.65, .05), (0, 0, .04), 2.6),
        'handR': ('hand_R', (.62, -.72, .22), (.02, 0, .0), 2.2), 'torso': ('spine_03', (1.35, -1.05, .10), (.04, 0, .04), 1.7), 'waist': ('spine_01', (1.0, -.95, .05), (.0, 0, .04), 2.0), 'hip': ('hips', (1.15, -1.10, .05), (0, 0, .02), 1.7), 'foot': ('foot_L', (.95, -.80, .35), (.04, 0, .02), 1.9),
        'knee': ('shin_R', (.6, -1.1, .15), (0, 0, 0), 1.7), 'kneeback': ('shin_R', (-.8, -.9, .15), (0, 0, 0), 1.7), 'shoulder': ('upperarm_R', (.50, -1.15, .30), (0, 0, 0), 1.7), 'back_': ('spine_03', (-1.5, -.9, .45), (-.05, 0, .16), 1.7), 'jet': ('spine_03', (-.75, -.70, .0), (-.10, -.06, .05), 2.4),
        'wound': ('upperarm_R', (-.30, -1.0, .24), (.0, .06, .0), 2.8), 'woundleg': ('thigh_R', (.30, -1.1, -.10), (.0, .06, .0), 2.6), 'woundhead': ('neck', (.95, -.75, .50), (0, 0, .03), 2.6), 'wing': ('spine_03', (-1.7, -1.5, .3), (-.30, -.25, -.05), 1.15)}


def view(parts, arm, v, out, size, H=2.05, X=None):
    X = X or fast(arm)
    if v in SHOT:
        b, c, t, f = SHOT[v]
        p = Vector(X[b][:3, :3] @ np.array(arm.data.bones[b].head_local) + X[b][:3, 3])
        return picture(parts, X, p + Vector(c), p + Vector(t), f, size, out)
    a, e = math.radians(VIEWS[v]), math.radians(35 if v == 'top' else 5)
    d = 7.2
    picture(parts, X, (d * math.cos(a) * math.cos(e), d * math.sin(a) * math.cos(e), H / 2 + d * math.sin(e)), (0, 0, H / 2), d / (H * 1.10), size, out)


if __name__ == '__main__':
    a = sys.argv[1:]
    S = skeleton()
    q = a[3] if len(a) > 3 else 'game'
    with quality(q, **(dict(turn=24, span=.17, small=.012, radial=.46) if q == 'game' else {})):
        r = build(S)
    st = r.stats()
    from collections import Counter
    cnt, by = Counter(), Counter()
    for g, m, b, mod in r.items:
        if not mod.startswith(('wound', 'cap', 'decal_flip')):
            k = sum(len(f) - 2 for f in g.f); cnt[m] += k; by[(b if isinstance(b, str) else b[0]).replace('_R', '').replace('_L', '')[:12], m] += k
    print(cnt.most_common(12)); print(by.most_common(40))
    print('TRIS', sum(v for k, v in st.items() if not k.startswith(('wound', 'cap', 'decal_flip'))), {k: v for k, v in st.items() if not k.endswith('_R')}, 'height', round(S.height, 3))
    w, h = (int(x) for x in (a[4] if len(a) > 4 else '760x950').split('x'))
    arm = Arm(S)
    hide = a[5].split(',') if len(a) > 5 else ()
    parts = mesh(r, hide)
    from PIL import Image
    ims = []
    for p in a[1].split(','):
        PO.POSES[p](arm)
        PO.solve(arm)
        for v in a[2].split(','):
            t = f'{a[0]}.{p}.{v}.png'
            view(parts, arm, v, t, (w, h))
            ims.append(Image.open(t).copy())
            os.remove(t)
    o = Image.new('RGB', (w * len(ims), h))
    for i, m in enumerate(ims):
        o.paste(m, (i * w, 0))
    o.save(a[0])
