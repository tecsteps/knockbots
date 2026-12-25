"""From Groups to Blender objects: mirroring, modules, skinning, weighted normals
and the attributes the materials read (kb_curv, kb_pos)."""
import math
import bpy
import numpy as np
from mathutils import Matrix, Vector
from .geo import Geo, Group
from .rig import module_of, swap, swap_bone, Flex, MIRROR, MODULES
from .quality import Q, quality


def reset():
    """Empty file, metric units."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.unit_settings.system = 'METRIC'
    s.render.fps = 60
    return s


# ------------------------------------------------------------- mesh analysis
def _flat(faces):
    n = np.fromiter((len(f) for f in faces), int, len(faces))
    return np.fromiter((i for f in faces for i in f), int, n.sum()), n


def _face_normals(V, idx, n):
    """Newell normals (length = 2 * area) and centres."""
    st = np.r_[0, np.cumsum(n)[:-1]]
    fid = np.repeat(np.arange(len(n)), n)
    nxt = np.arange(len(idx)) + 1
    nxt[st + n - 1] = st
    c = np.add.reduceat(V[idx], st) / n[:, None]
    a, b = V[idx] - c[fid], V[idx[nxt]] - c[fid]
    return np.add.reduceat(np.cross(a, b), st), c, fid, nxt


def curvature(V, idx, n):
    """Signed mean curvature per vertex in 1/m: convex positive."""
    N, C, fid, nxt = _face_normals(V, idx, n)
    A = np.linalg.norm(N, axis=1)
    U = N / np.maximum(A, 1e-20)[:, None]
    a, b = idx, idx[nxt]
    lo, hi = np.minimum(a, b), np.maximum(a, b)
    key = lo.astype(np.int64) * len(V) + hi
    o = np.argsort(key, kind='stable')
    same = np.r_[key[o][1:] == key[o][:-1], False]
    i, j = o[np.where(same)[0]], o[np.where(same)[0] + 1]
    f, g = fid[i], fid[j]
    e = V[hi[i]] - V[lo[i]]
    ang = np.arccos(np.clip((U[f] * U[g]).sum(1), -1, 1))
    ang = np.where(((C[g] - C[f]) * U[f]).sum(1) < 0, ang, -ang)
    w = ang * np.linalg.norm(e, axis=1)
    H = np.bincount(lo[i], w, len(V)) + np.bincount(hi[i], w, len(V))
    area = np.bincount(idx, (A * .5 / n)[fid], len(V))
    return H / np.maximum(4 * area, 1e-10)


def corner_normals(V, idx, n, angle=40.0):
    """Area-weighted corner normals, split where faces meet above `angle`."""
    N, C, fid, nxt = _face_normals(V, idx, n)
    U = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-20)
    o = np.argsort(idx, kind='stable')
    cnt = np.bincount(idx, minlength=len(V))
    st = np.r_[0, np.cumsum(cnt)[:-1]]
    k = cnt[idx]
    rep = np.repeat(np.arange(len(idx)), k)
    off = np.arange(k.sum()) - np.repeat(np.r_[0, np.cumsum(k)[:-1]], k)
    oth = o[st[idx[rep]] + off]
    fa, fb = fid[rep], fid[oth]
    ok = (U[fa] * U[fb]).sum(1) > math.cos(math.radians(angle))
    out = np.zeros((len(idx), 3))
    for c in range(3):
        out[:, c] = np.bincount(rep[ok], N[fb[ok], c], len(idx))
    ln = np.linalg.norm(out, axis=1, keepdims=True)
    return np.where(ln > 1e-20, out / np.maximum(ln, 1e-20), U[fid])


def triangulate(V, faces):
    """Quads on the shorter diagonal, larger polygons by tessellation. Zero-area
    triangles are dropped."""
    from mathutils.geometry import tessellate_polygon
    out = []
    for f in faces:
        if len(f) == 3:
            out.append(f)
        elif len(f) == 4:
            a, b, c, d = f
            if np.linalg.norm(V[a] - V[c]) <= np.linalg.norm(V[b] - V[d]):
                out += [(a, b, c), (a, c, d)]
            else:
                out += [(a, b, d), (b, c, d)]
        else:
            P = [Vector(V[i]) for i in f]
            n = np.sum([np.cross(V[a] - V[f[0]], V[b] - V[f[0]]) for a, b in zip(f[1:], f[2:])], 0)
            for t in tessellate_polygon([P]):
                a, b, c = (f[i] for i in t)
                out.append((a, b, c) if np.cross(V[b] - V[a], V[c] - V[a]) @ n >= 0 else (a, c, b))
    T = np.array(out)
    A = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1)
    return [tuple(int(i) for i in t) for t in T[A > 1e-10]]


def mesh(name, items, angle=40.0, tri=False):
    """One mesh from [(Geo, material, bone)]. Returns (mesh, spans) where a
    span is (bone or Flex, first vertex, count, positions)."""
    Vs, Is, Ns, CN, CV, B, MI, ED = [], [], [], [], [], [], [], []
    mats, base = [], 0
    for g, m, b in items:
        if not g.f:
            continue
        i, n = _flat(triangulate(g.v, g.f) if tri else g.f)
        if m not in mats:
            mats.append(m)
        Vs.append(g.v)
        Is.append(i + base)
        Ns.append(n)
        CN.append(corner_normals(g.v, i, n, angle if g.smooth else .5))
        CV.append(curvature(g.v, i, n))
        B.append((b, base, len(g.v), g.v))
        ED.append(np.zeros(len(g.v)) if g.edge is None else g.edge)
        MI.append(np.full(len(n), mats.index(m)))
        base += len(g.v)
    V, I, N = np.concatenate(Vs), np.concatenate(Is), np.concatenate(Ns)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V))
    me.vertices.foreach_set('co', V.astype('f').ravel())
    me.loops.add(len(I))
    me.loops.foreach_set('vertex_index', I.astype('i'))
    me.polygons.add(len(N))
    me.polygons.foreach_set('loop_start', np.r_[0, np.cumsum(N)[:-1]].astype('i'))
    me.polygons.foreach_set('material_index', np.concatenate(MI).astype('i'))
    me.polygons.foreach_set('use_smooth', np.ones(len(N), bool))
    me.update(calc_edges=True)
    me.attributes.new('kb_curv', 'FLOAT', 'POINT').data.foreach_set('value', np.clip(np.concatenate(CV) / 300, -1, 1).astype('f'))
    me.attributes.new('kb_edge', 'FLOAT', 'POINT').data.foreach_set('value', np.concatenate(ED).astype('f'))
    me.attributes.new('kb_pos', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', V.astype('f').ravel())
    me.normals_split_custom_set(np.concatenate(CN).tolist())
    from . import materials
    for m in mats:
        me.materials.append(materials.get(m))
    return me, B


def obj(part, name='part', mat='steel', angle=40.0):
    """Static object from a Geo or Group (props, tests, arenas)."""
    items = part.items if isinstance(part, Group) else [(part, mat, None)]
    items = [(g, m or mat, b) for g, m, b in items]
    me, _ = mesh(name, items, angle)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


# ------------------------------------------------------------------ assembly
class Robot:
    """Collects parts in rest space and turns them into skinned module objects.

        r = Robot('volt', Skeleton(...))
        r.add(part, 'armor', 'forearm_L')        left limb parts are mirrored to R
        r.add(part, 'armor', 'spine_03', mirror=True)      explicit mirror
        r.add(part, 'armor', 'shin_L', module='shin_L')    removable shin armour
        r.wound('arm_L', stump_group)            shown when the module is gone
        r.decal(text(...), 'spine_03')
        arm, objs = r.build()
    """

    def __init__(self, name, S):
        self.name, self.S = name, S
        self.items = []          # (Geo, mat, bone, module)

    def add(self, part, mat=None, bone=None, module=None, mirror=None, xf=None):
        for g, m, b in Group().add(part, mat, bone, xf).items:
            if m is None or b is None:
                raise ValueError(f'{self.name}: part without material or bone ({m}, {b})')
            mod = module or module_of(b[1] if isinstance(b, Flex) else b)
            self.items.append((g, m, b, mod))
            if mirror if mirror is not None else swap_bone(b) != b:
                self.items.append((g.xf(MIRROR), m, swap_bone(b), swap(mod)))
        return self

    def wound(self, module, part, mirror=None):
        """part: rest-space Group. Two copies exist in the file: wound_<module> on
        the body and cap_<module> on the detached part."""
        stem = 'wound_' + module
        for g, m, b in part.items:
            self.items.append((g, m, b, stem))
            if mirror if mirror is not None else swap(module) != module:
                self.items.append((g.xf(MIRROR), m, swap(b), swap(stem)))
        return self

    def cap(self, module, part, mirror=None):
        for g, m, b in part.items:
            self.items.append((g, m, b, 'cap_' + module))
            if mirror if mirror is not None else swap(module) != module:
                self.items.append((g.xf(MIRROR), m, swap(b), swap('cap_' + module)))
        return self

    def decal(self, part, bone, module=None, both=False):
        """Lettering. A mirrored copy goes into decal_flip: the runtime shows it
        instead of decal when it draws the fighter mirrored, so text stays readable.
        both: also repeat on the opposite side of the body."""
        m0 = module or module_of(bone)
        for g, m, _ in part.items:
            sides = [(g, bone, m0)] + ([(self._remirror(g), swap(bone), swap(m0))] if both else [])
            for q, b, mod in sides:
                self.items.append((q, m, b, 'decal@' + mod))
                self.items.append((self._flip(q), m, b, 'decal_flip@' + mod))
        return self

    @staticmethod
    def _axis(g):
        """In-plane frame of a lettering patch: centre, reading axis."""
        c = (g.v.min(0) + g.v.max(0)) / 2
        n = np.sum([np.cross(g.v[f[1]] - g.v[f[0]], g.v[f[2]] - g.v[f[0]]) for f in g.f], 0)
        n /= np.linalg.norm(n)
        r = np.cross([0, 0, 1], n)
        r = r / np.linalg.norm(r) if np.linalg.norm(r) > .2 else np.array([0., 1, 0])
        return c, r

    @classmethod
    def _flip(cls, g):
        """Mirror the glyphs inside their own patch."""
        c, r = cls._axis(g)
        return Geo(g.v - 2 * np.outer((g.v - c) @ r, r), [tuple(reversed(f)) for f in g.f], g.smooth)

    @classmethod
    def _remirror(cls, g):
        return cls._flip(g.xf(MIRROR))

    def stats(self):
        t = {}
        for g, m, b, mod in self.items:
            t[mod] = t.get(mod, 0) + g.tris
        return t

    def build(self, armature=None, wounds=False, suffix='', collection=None, tri=False):
        """Create objects <name>_<module>. tri: triangles only (game mesh). wounds=False hides wound_/cap_/flip
        objects from render."""
        arm = armature or self.S.armature(self.name + '_rig')
        known = {b.name for b in arm.data.bones}
        by = {}
        for g, m, b, mod in self.items:
            if not set(b[:2] if isinstance(b, Flex) else [b]) <= known:
                raise KeyError(f'{self.name}: unknown bone {b}')
            by.setdefault(mod, []).append((g, m, b))
        objs = {}
        for mod, items in by.items():
            nm = f"{self.name}_{mod.replace('@', '_')}{suffix}"
            me, spans = mesh(nm, items, tri=tri)
            ob = bpy.data.objects.new(nm, me)
            (collection or bpy.context.scene.collection).objects.link(ob)
            ids = {}
            group = lambda b: ob.vertex_groups.get(b) or ob.vertex_groups.new(name=b)
            for b, first, count, V in spans:
                if isinstance(b, Flex):
                    a, c = group(b[0]), group(b[1])
                    for i, w in enumerate(np.round(b.weights(V) * 32) / 32):
                        if w < 1:
                            a.add([first + i], 1 - w, 'REPLACE')
                        if w > 0:
                            c.add([first + i], w, 'REPLACE')
                else:
                    ids.setdefault(b, []).extend(range(first, first + count))
            for b, v in ids.items():
                group(b).add(v, 1.0, 'REPLACE')
            ob.parent = arm
            ob.modifiers.new('skin', 'ARMATURE').object = arm
            ob['kb_module'] = mod
            hide = mod.startswith(('wound_', 'cap_', 'decal_flip')) and not wounds
            ob.hide_render = ob.hide_viewport = hide
            objs[mod] = ob
        return arm, objs


def show_loss(objs, *lost):
    """Preview the damage state: modules in `lost` vanish, their wounds appear."""
    for mod, ob in objs.items():
        base = mod.split('@')[-1]
        k = any(base == m or (m.startswith('arm_') and base == 'pauldron_' + m[-1]) or (m.startswith('leg_') and base == 'shin_' + m[-1]) for m in lost)
        if mod.startswith('wound_'):
            ob.hide_render = mod[6:] not in lost
        elif mod.startswith('cap_') or mod.startswith('decal_flip'):
            ob.hide_render = True
        else:
            ob.hide_render = k
        ob.hide_viewport = ob.hide_render
