"""Small polygon builder for the arena. Engine coordinates: x right, y up, z to the
camera, metres. Every face carries its own UVs, so tiling and atlas materials mix freely."""
import math
import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector

B = lambda p: (p[0], -p[2], p[1])                      # engine -> Blender
V3 = Vector


def rot(deg, axis='Y'):
    return Matrix.Rotation(math.radians(deg), 3, axis)


class Mesh:
    """parts[material] = [verts, faces, loop uvs]; uv None = box projection in metres / tile size."""

    def __init__(self, tiles):
        self.tiles, self.groups = tiles, {}
        self.stack = [Matrix.Identity(4)]

    # ---- transform stack
    def at(self, loc=(0, 0, 0), ry=0.0, rx=0.0, rz=0.0, s=1.0):
        m = Matrix.Translation(loc) @ (rot(ry) @ rot(rx, 'X') @ rot(rz, 'Z')).to_4x4() @ Matrix.Diagonal((s, s, s, 1))
        self.stack.append(self.stack[-1] @ m)
        return self

    def __enter__(self):
        return self

    def __exit__(self, *e):
        self.stack.pop()
        return False

    def add(self, group, mat, V, F, uv=None):
        m = self.stack[-1]
        V = [m @ Vector(v) for v in V]
        self.groups.setdefault(group, {}).setdefault(mat, []).append((V, F, uv))

    # ---- shapes
    def quad(self, g, mat, a, b, c, d, uv=None):
        """a b c d counter-clockwise seen from the front. uv: (u0, v0, u1, v1) for a..c."""
        self.add(g, mat, (a, b, c, d), [(0, 1, 2, 3)], uv and [[(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])]])

    def box(self, g, mat, c, s, bevel=0.0, ry=0.0, skip='', cell=None, cells=None):
        """Box, optional chamfer. skip: faces to leave out, from 'xXyYzZ' (capital = +).
        cell: atlas rectangle for all sides; cells: {'Z': rect} per side."""
        h = [q / 2 for q in s]
        b = min(bevel, min(h) * .45)
        R = rot(ry) if ry else None
        T = (lambda p: R @ Vector(p) + Vector(c)) if ry else (lambda p: Vector((p[0] + c[0], p[1] + c[1], p[2] + c[2])))
        F, V, U = [], [], []
        sides = [('x', 0, -1), ('X', 0, 1), ('y', 1, -1), ('Y', 1, 1), ('z', 2, -1), ('Z', 2, 1)]
        for name, ax, sg in sides:
            if name in skip:
                continue
            u, v = ((2, 1), (0, 2), (0, 1))[ax]
            su = {'x': 1, 'X': -1, 'y': 1, 'Y': 1, 'z': -1, 'Z': 1}[name]
            sv = {'x': 1, 'X': 1, 'y': 1, 'Y': -1, 'z': 1, 'Z': 1}[name]
            o = len(V)
            for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                p = [0, 0, 0]
                p[ax], p[u], p[v] = sg * h[ax], su * i * (h[u] - b), sv * j * (h[v] - b)
                V.append(T(p))
            F.append((o, o + 1, o + 2, o + 3))
            r = (cells or {}).get(name, cell)
            U.append([(r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])] if r else None)
        if b > 0 and not skip:
            P = {}
            for ax in range(3):
                for i in range(8):
                    sg = [1 if i >> k & 1 else -1 for k in range(3)]
                    P[i, ax] = len(V)
                    V.append(T([sg[k] * (h[k] if k == ax else h[k] - b) for k in range(3)]))
            cen = Vector(c)

            def out(f):
                n = (V[f[1]] - V[f[0]]).cross(V[f[2]] - V[f[0]])
                return f if n.dot((V[f[0]] + V[f[2]]) / 2 - cen) > 0 else f[::-1]
            for ax in range(3):
                q, w = [k for k in range(3) if k != ax]
                for a in range(2):
                    for e in range(2):
                        i = a << q | e << w
                        j = i | 1 << ax
                        F.append(out((P[i, q], P[j, q], P[j, w], P[i, w])))
                        U.append(None)
            for i in range(8):
                F.append(out((P[i, 0], P[i, 1], P[i, 2])))
                U.append(None)
            if cell or cells:
                r = cell or next(iter(cells.values()))
                m = ((r[0] + r[2]) / 2, r[1] + (r[3] - r[1]) * .04)
                U = [q or [m] * len(f) for q, f in zip(U, F)]
        self.add(g, mat, V, F, U if any(U) else None)

    def tube(self, g, mat, pts, r, seg=8, caps=False, cell=None, closed=False):
        """Pipe along points; the frame is carried along, so it does not twist."""
        P = [Vector(p) for p in pts]
        n = len(P)
        T = []
        for i in range(n):
            a = P[i] - P[i - 1] if (i or closed) else P[1] - P[0]
            b = P[(i + 1) % n] - P[i] if (i < n - 1 or closed) else a
            t = a.normalized() + b.normalized()
            T.append(t.normalized() if t.length > 1e-6 else a.normalized())
        x = T[0].orthogonal().normalized()
        V, L, acc = [], [], 0.0
        for i in range(n):
            x = (x - T[i] * x.dot(T[i])).normalized()
            y = T[i].cross(x)
            k = 1.0
            if 0 < i < n - 1 or closed:
                c = T[i].dot((P[i] - P[i - 1]).normalized())
                k = 1 / max(c, .5)
            rr = r[i] if isinstance(r, (list, tuple)) else r
            V += [P[i] + (x * math.cos(q) + y * math.sin(q)) * rr * (1 + (k - 1) * .5) for q in [2 * math.pi * j / seg for j in range(seg)]]
            acc += (P[i] - P[i - 1]).length if i else 0
            L.append(acc)
        s = self.tiles.get(mat, 1.0)
        rr = r if not isinstance(r, (list, tuple)) else max(r)
        F, U = [], []
        for i in range(n if closed else n - 1):
            k = (i + 1) % n
            for j in range(seg):
                F.append((i * seg + j, i * seg + (j + 1) % seg, k * seg + (j + 1) % seg, k * seg + j))
                if cell:
                    m = ((cell[0] + cell[2]) / 2, (cell[1] + cell[3]) / 2)
                    U.append([m] * 4)
                else:
                    a, b = j / seg * 2 * math.pi * rr / s, (j + 1) / seg * 2 * math.pi * rr / s
                    U.append([(a, L[i] / s), (b, L[i] / s), (b, L[k] / s if k else (L[i] + .1) / s), (a, L[k] / s if k else (L[i] + .1) / s)])
        if caps and not closed:
            for f in (tuple(range(seg))[::-1], tuple(range((n - 1) * seg, n * seg))):
                F.append(f)
                U.append([((cell[0] + cell[2]) / 2, (cell[1] + cell[3]) / 2)] * seg if cell else [(math.cos(2 * math.pi * j / seg) * rr / s, math.sin(2 * math.pi * j / seg) * rr / s) for j in range(seg)])
        self.add(g, mat, V, F, U)

    def lathe(self, g, mat, prof, seg=24, cell=None):
        """Profile [(r, y)] from bottom to top, around the local y axis."""
        V, F, U = [], [], []
        s = self.tiles.get(mat, 1.0)
        n = len(prof)
        for r, y in prof:
            V += [(r * math.cos(2 * math.pi * j / seg), y, -r * math.sin(2 * math.pi * j / seg)) for j in range(seg)]
        L = [0]
        for (a, b), (c, d) in zip(prof, prof[1:]):
            L.append(L[-1] + math.hypot(c - a, d - b))
        R = max(r for r, _ in prof)
        for i in range(n - 1):
            for j in range(seg):
                k = (j + 1) % seg
                f = [i * seg + j, i * seg + k, (i + 1) * seg + k, (i + 1) * seg + j]
                a, b = j / seg * 2 * math.pi * R / s, (j + 1) / seg * 2 * math.pi * R / s
                u = [(a, L[i] / s), (b, L[i] / s), (b, L[i + 1] / s), (a, L[i + 1] / s)]
                if cell:
                    u = [((cell[0] + cell[2]) / 2, (cell[1] + cell[3]) / 2)] * 4
                if prof[i][0] < 1e-6:
                    f, u = [f[0], f[2], f[3]], [u[0], u[2], u[3]]
                elif prof[i + 1][0] < 1e-6:
                    f, u = f[:3], u[:3]
                F.append(tuple(f))
                U.append(u)
        self.add(g, mat, V, F, U)

    def bar(self, g, mat, a, b, w, d, up=(0, 1, 0), bevel=0.0, cell=None):
        """Rectangular bar from a to b, w across, d along up."""
        a, b = Vector(a), Vector(b)
        z = (b - a).normalized()
        u = Vector(up)
        if abs(z.dot(u)) > .99:
            u = Vector((1, 0, 0))
        x = u.cross(z).normalized()
        y = z.cross(x)
        m = Matrix((x, y, z)).transposed().to_4x4()
        m.translation = (a + b) / 2
        self.stack.append(self.stack[-1] @ m)
        self.box(g, mat, (0, 0, 0), (w, d, (b - a).length), bevel, cell=cell)
        self.stack.pop()

    def angle(self, g, mat, a, b, w, t=.012, up=(0, 1, 0), side=1):
        """L section: two thin bars, reads as rolled steel."""
        a, b, u = Vector(a), Vector(b), Vector(up)
        z = (b - a).normalized()
        if abs(z.dot(u)) > .99:
            u = Vector((0, 0, 1))
        x = u.cross(z).normalized() * side
        y = z.cross(x) * side
        self.bar(g, mat, a + x * w / 2, b + x * w / 2, w, t, y)
        self.bar(g, mat, a + y * w / 2, b + y * w / 2, t, w, y)

    def ibeam(self, g, mat, a, b, w, d, up=(0, 1, 0), t=.016):
        a, b, u = Vector(a), Vector(b), Vector(up)
        z = (b - a).normalized()
        if abs(z.dot(u)) > .99:
            u = Vector((0, 0, 1))
        y = z.cross(u.cross(z).normalized())
        self.bar(g, mat, a + y * (d / 2 - t / 2), b + y * (d / 2 - t / 2), w, t, u)
        self.bar(g, mat, a - y * (d / 2 - t / 2), b - y * (d / 2 - t / 2), w, t, u)
        self.bar(g, mat, a, b, t, d - 2 * t, u)

    def cable(self, g, mat, a, b, sag, r=.012, n=10, seg=5, cell=None):
        a, b = Vector(a), Vector(b)
        self.tube(g, mat, [a.lerp(b, i / n) - Vector((0, sag * 4 * (i / n) * (1 - i / n), 0)) for i in range(n + 1)], r, seg, cell=cell)

    def text(self, g, mat, string, font, height, depth=.05, tube=None, cell=None, res=3, spacing=1.0):
        """Lettering from a system font: solid channel letters, or neon tube when tube = radius.
        Centred on the local origin, facing +z. Returns the width."""
        c = bpy.data.curves.new('t', 'FONT')
        c.body, c.font, c.size = string, font, 1.0
        c.align_x, c.align_y, c.space_character = 'CENTER', 'CENTER', spacing
        c.resolution_u = res
        if tube:
            c.fill_mode, c.bevel_depth, c.bevel_resolution = 'NONE', tube / height, 1
        else:
            c.fill_mode, c.extrude = 'BOTH' if depth else 'FRONT', depth / height / 2
        o = bpy.data.objects.new('t', c)
        me = o.to_mesh()
        co = np.empty(len(me.vertices) * 3, 'f4')
        me.vertices.foreach_get('co', co)
        co = co.reshape(-1, 3) * height
        if len(co):
            co[:, :2] -= (co[:, :2].min(0) + co[:, :2].max(0)) / 2
        F = [tuple(p.vertices) for p in me.polygons]
        m = cell and ((cell[0] + cell[2]) / 2, (cell[1] + cell[3]) / 2)
        self.add(g, mat, [tuple(map(float, v)) for v in co], F, cell and [[m] * len(f) for f in F])
        o.to_mesh_clear()
        bpy.data.objects.remove(o)
        bpy.data.curves.remove(c)
        return float(np.ptp(co[:, 0])) if len(co) else 0

    # ---- output
    def build(self, group, mats, name=None, smooth=40, weld=False):
        items = self.groups[group]
        names = list(items)
        V, F, I, U = [], [], [], []
        for k, mat in enumerate(names):
            s = self.tiles.get(mat, 1.0)
            for v, f, uv in items[mat]:
                o = len(V)
                V += v
                for i, q in enumerate(f):
                    F.append([o + j for j in q])
                    I.append(k)
                    if uv and uv[i]:
                        U += uv[i]
                    else:
                        n = Vector((0, 0, 0))
                        for j in range(1, len(q) - 1):
                            n += (v[q[j]] - v[q[0]]).cross(v[q[j + 1]] - v[q[0]])
                        a = max(range(3), key=lambda e: abs(n[e]) + (.001 if e == 1 else 0))
                        U += [((p.z if a == 0 else p.x) / s, (-p.z if a == 1 else p.y) / s) for p in (v[j] for j in q)]
        me = bpy.data.meshes.new(name or group)
        me.from_pydata([B(p) for p in V], [], F)
        for q in names:
            me.materials.append(mats[q])
        me.polygons.foreach_set('material_index', I)
        me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.asarray(U, 'f4').ravel())
        bad = me.validate(verbose=False)
        if bad:
            print('validate changed', group)
        o = bpy.data.objects.new(name or group, me)
        bpy.context.scene.collection.objects.link(o)
        if smooth:
            bm = bmesh.new()
            bm.from_mesh(me)
            lim = math.radians(smooth)
            for e in bm.edges:
                e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(9) < lim
            for f in bm.faces:
                f.smooth = True
            bm.to_mesh(me)
            bm.free()
            w = o.modifiers.new('wn', 'WEIGHTED_NORMAL')
            w.keep_sharp = True
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.modifier_apply(modifier='wn')
        return o


def tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)
