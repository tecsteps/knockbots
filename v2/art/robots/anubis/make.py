"""Export ANUBIS: game mesh, atlas, bakes, GLB, sidecar.

    v2/tools/blender.sh v2/art/robots/anubis/make.py [OUT] [size] [nobake]

Own bake pipeline on top of the kit, item by item instead of module by module:

1. every part of the game mesh keeps its number; triangles nobody can see go,
2. right limbs and the right half of trunk and head reuse the UVs of the left;
   chest armour, lettering and everything on the centre line is unique,
3. islands are squared up with the texel grid and packed by pack.cc (exact shapes),
4. exploded bake: each part and its high detail twin sit alone in space, so no
   plate receives the picture of its neighbour and no groove turns into a fringe,
5. contact shade and the dirt in it come from the assembled game mesh in four poses.
"""
import math
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build import *
from kit import bake, export, render, scene
from kit.rig import swap, swap_bone, Flex, MIRROR
import bpy
import charts
import glow
import pose as PO
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
SETS = {'a': ('core', 'core#', 'head', 'head#', 'wound_head', 'cap_head', 'wound_arm_L', 'wound_leg_L', 'decal'),
        'b': ('shin_L', 'arm_L', 'arm_R', 'leg_L', 'pauldron_L', 'cap_arm_L', 'cap_leg_L')}
DENSITY = dict(armor=1.0, armor2=.86, golden=1.0, warm=.72, lapis=.95, lapis2=.95, stone=.90, gold=.90, steel=.66, ball=.55, cast=.58, frame=.60, iron=.64, dark=.70, chrome=.55, copper=.9,
               rubber=.52, cable=.60, black=.35, bolt=.70, burnt=.45, torn=.70, decal=1.30, leather=.70)
MODULE = {'head': 1.22, 'head#': 1.22, 'wound_head': .75, 'cap_head': .75, 'wound_arm_L': .8, 'wound_leg_L': .75, 'cap_arm_L': .8, 'cap_leg_L': .75, 'arm_L': 1.04, 'arm_R': 1.0, 'shin_L': 1.0}
FINGER = dict(x=.74, thumb=1.40, index=1.20, middle=1.12)                        # fists fill the picture in close-ups
GAME = dict(turn=30, span=.22, small=.014, radial=.39)
LOOSE = {'light': 'glow', 'hot': 'glow', 'glass': 'glass'}
ARMOR = ('armor', 'armor2')
DETAIL = dict(kb_detail_layer=2, kb_detail_scale=24.0, kb_detail_strength=.06)        # bronze: far quieter than paint


class Tagged(Robot):
    """Robot that remembers for each item: centre, left or right, and its twin."""
    def __init__(self, *a):
        super().__init__(*a)
        self.side, self.twin = [], []

    def _tag(self, n0, pairs):
        for i in range(n0, len(self.items)):
            k = (i - n0) % 2
            self.side.append('LR'[k] if pairs else 'C')
            self.twin.append((i + 1 - 2 * k) if pairs else i)

    def _wrap(self, fn, n, *a, **k):
        n0 = len(self.items)
        fn(*a, **k)
        self._tag(n0, len(self.items) - n0 == 2 * n and n > 0)
        return self

    def add(self, part, mat=None, bone=None, module=None, mirror=None, xf=None):
        return self._wrap(super().add, len(Group().add(part, mat, bone, xf).items), part, mat, bone, module, mirror, xf)

    def wound(self, module, part, mirror=None):
        return self._wrap(super().wound, len(part.items), module, part, mirror)

    def cap(self, module, part, mirror=None):
        return self._wrap(super().cap, len(part.items), module, part, mirror)

    def decal(self, *a, **k):
        return self._wrap(super().decal, 0, *a, **k)


class Part:
    """One item as triangles with everything a mesh needs."""
    __slots__ = ('v', 't', 'cn', 'curv', 'edge', 'mat', 'bone', 'mod', 'side', 'twin', 'key', 'uv', 'open', 'off', 'src')

    def __init__(self, g, m, b, mod, side, twin, tri=True):
        T = scene.triangulate(g.v, g.f) if tri else g.f
        idx, n = scene._flat(T)
        self.v = g.v
        fold = 88.0 if m in ('cloth', 'singed', 'cord') else 40.0                    # cloth bends, it has no edges
        self.cn = scene.corner_normals(g.v, idx, n, fold if g.smooth else .5)
        if tri and g.smooth:                                 # points closer than half a millimetre share one normal: a sliver between them must not crease a gloss plate
            _, first, inv = np.unique(np.round(g.v * 2000).astype(int), axis=0, return_index=True, return_inverse=True)
            c = scene.corner_normals(g.v, first[inv.ravel()][idx], n, fold)
            good = (np.abs(np.linalg.norm(c, axis=1) - 1) < 1e-3) & ((c * self.cn).sum(1) > .75)
            self.cn = np.where(good[:, None], c, self.cn)
        self.curv = np.clip(scene.curvature(g.v, idx, n) / 300, -1, 1)
        self.edge = np.zeros(len(g.v)) if g.edge is None else np.asarray(g.edge, float)
        self.t = idx.reshape(-1, 3) if tri else (idx, n)
        self.mat, self.bone, self.mod, self.side, self.twin = m, b, mod, side, twin
        self.uv = self.open = None
        self.off = np.zeros(3)
        shared = side == 'L' and mod in ('core', 'head') and not (mod == 'core' and m in ARMOR and b == 'spine_03')
        self.key = 'decal' if mod.startswith('decal') else mod + '#' if shared else mod
        self.src = None

    @property
    def owns(self):
        """True for parts with a UV area of their own."""
        return self.mat not in LOOSE and (self.side != 'R' or self.mod.startswith('decal') or (self.mod == 'core' and self.mat in ARMOR and self.bone == 'spine_03'))

    def keep(self, sel):
        t = self.t[sel]
        used, inv = np.unique(t, return_inverse=True)
        self.v, self.curv, self.edge = self.v[used], self.curv[used], self.edge[used]
        self.t, self.cn = inv.reshape(-1, 3), self.cn.reshape(-1, 3, 3)[sel].reshape(-1, 3)
        self.open = self.open[sel]

    def mirrored(self):
        q = Part.__new__(Part)
        o = np.arange(len(self.cn)).reshape(-1, 3)[:, [0, 2, 1]].ravel()
        q.v, q.t, q.cn, q.curv, q.edge = self.v * (1, -1, 1), self.t[:, [0, 2, 1]], (self.cn * (1, -1, 1))[o], self.curv, self.edge
        q.uv = None if self.uv is None else self.uv[o]
        q.mat, q.bone, q.mod, q.side, q.twin, q.key, q.open, q.off, q.src = self.mat, swap_bone(self.bone), swap(self.mod), 'R', None, self.key, self.open, np.zeros(3), None
        return q


def parts(r, tri=True):
    out = [Part(g, m, b, mod, s, t, tri) if g.f else None for (g, m, b, mod), s, t in zip(r.items, r.side, r.twin)]
    out = [p for p in out if p is not None]
    sew([p for p in out if p.mat in ('cloth', 'cloth2') and 'x_scarf' in str(p.bone)])
    return out


def sew(P):
    """One normal across the joints of the scarf's tail: it is built link by link, but it is one piece of cloth."""
    if not P:
        return
    pos = np.concatenate([p.v[p.t.ravel() if isinstance(p.t, np.ndarray) else p.t[0]] for p in P])
    N = np.concatenate([p.cn for p in P])
    from collections import defaultdict
    at = defaultdict(list)
    for i, q in enumerate(np.round(pos * 1e4).astype(int)):
        at[tuple(q)].append(i)
    out = N.copy()
    for g in at.values():
        for i in g:
            m = N[[k for k in g if N[k] @ N[i] > .3]].sum(0)
            out[i] = m / np.linalg.norm(m)
    k = 0
    for p in P:
        p.cn = out[k:k + len(p.cn)]
        k += len(p.cn)


def assemble(name, P, arm=None, mats=None, collection=None):
    """Blender object from parts, in order. Skinned if arm is given."""
    base, Vs, Is, Ns, MI, table = 0, [], [], [], [], []
    for p in P:
        idx, n = (p.t.ravel(), np.full(len(p.t), 3)) if isinstance(p.t, np.ndarray) else p.t
        Vs.append(p.v + p.off), Is.append(idx + base), Ns.append(n)
        if p.mat not in table:
            table.append(p.mat)
        MI.append(np.full(len(n), table.index(p.mat)))
        base += len(p.v)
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
    for k, a, dim in (('kb_curv', [p.curv for p in P], 0), ('kb_edge', [p.edge for p in P], 0), ('kb_pos', [p.v for p in P], 1)):
        me.attributes.new(k, 'FLOAT_VECTOR' if dim else 'FLOAT', 'POINT').data.foreach_set('vector' if dim else 'value', np.concatenate(a).astype('f').ravel())
    if P[0].uv is not None:
        me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.concatenate([p.uv for p in P]).astype('f').ravel())
    me.normals_split_custom_set(np.concatenate([p.cn for p in P]).tolist())
    for m in table:
        me.materials.append((mats or {}).get(m) or MT.get(m))
    ob = bpy.data.objects.new(name, me)
    (collection or bpy.context.scene.collection).objects.link(ob)
    if arm:
        ids, first = {}, 0
        group = lambda b: ob.vertex_groups.get(b) or ob.vertex_groups.new(name=b)
        for p in P:
            if isinstance(p.bone, Flex):
                a, c = group(p.bone[0]), group(p.bone[1])
                for i, w in enumerate(np.round(p.bone.weights(p.v) * 32) / 32):
                    if w < 1:
                        a.add([first + i], 1 - w, 'REPLACE')
                    if w > 0:
                        c.add([first + i], w, 'REPLACE')
            else:
                ids.setdefault(p.bone, []).extend(range(first, first + len(p.v)))
            first += len(p.v)
        for b, v in ids.items():
            group(b).add(v, 1.0, 'REPLACE')
        ob.parent = arm
        ob.modifiers.new('skin', 'ARMATURE').object = arm
    return ob


def posed(arm, p):
    X = {b: np.array(arm.pose.bones[b].matrix @ arm.pose.bones[b].bone.matrix_local.inverted()) for b in (p.bone[:2] if isinstance(p.bone, Flex) else [p.bone])}
    f = lambda m: p.v @ m[:3, :3].T + m[:3, 3]
    if not isinstance(p.bone, Flex):
        return f(X[p.bone])
    w = p.bone.weights(p.v)[:, None]
    return f(X[p.bone[0]]) * (1 - w) + f(X[p.bone[1]]) * w


def exposure(arm, P):
    """Openness of every triangle, 0 = never seen. Only the own module covers, so
    nothing is missing when an arm, a leg or the head comes off."""
    ga = np.arange(48) + .5
    ph, th = np.arccos(1 - ga / 48), np.pi * (1 + 5 ** .5) * ga
    D = np.c_[np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)]
    by = {}
    for i, p in enumerate(P):
        p.open = np.zeros(len(p.t), 'f')
        if p.mat != 'glass' and not p.mod.startswith('decal') and not p.mod.endswith('_R'):
            by.setdefault(p.mod, []).append(p)
    for pose in ('rest', 'guard', 'kick', 'crouch'):
        PO.POSES[pose](arm)
        for mod, Q_ in by.items():
            V = [posed(arm, p) for p in Q_]
            n = np.cumsum([0] + [len(v) for v in V])
            tree = BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate([p.t + k for p, k in zip(Q_, n)]).tolist(), all_triangles=True)
            for p, v in zip(Q_, V):
                P3 = v[p.t]
                N = np.cross(P3[:, 1] - P3[:, 0], P3[:, 2] - P3[:, 0])
                N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
                c = P3.mean(1)
                for i in np.nonzero(p.open < .30)[0]:
                    nn = Vector(N[i])
                    q = nn.to_track_quat('Z', 'Y')
                    free = 0
                    for t in range(4):
                        o = Vector(c[i] if t == 0 else c[i] * .18 + P3[i, t - 1] * .82) + nn * .0004
                        for d in D[t::4]:
                            free += tree.ray_cast(o, q @ Vector(d), 6.0)[0] is None
                    p.open[i] = max(p.open[i], free / 48)
    PO.clear(arm)


def twins(P):
    """Left and right copies share one mesh: seen on one side means kept on both."""
    pos = {p.src: p for p in P}
    for p in P:
        if p.side == 'L' and p.mod in ('core', 'head'):
            q = pos.get(p.twin)
            if q is not None and len(q.open) == len(p.open):
                p.open = np.maximum(p.open, q.open)
                q.open = p.open.copy()


# ---------------------------------------------------------------------- UVs
def islands(ob, P):
    """Unwrap one object made of all parts of a set. Returns uv (tris, 3, 2) in
    metres and the island number of each triangle."""
    charts.unwrap([ob])
    me = ob.data
    nt = len(me.polygons)
    uv = np.empty(nt * 6, 'f')
    me.uv_layers.active.data.foreach_get('uv', uv)
    uv = uv.reshape(-1, 3, 2).astype(float)
    isl = charts.islands(ob)
    # islands() joins over shared corners; parts never share vertices, so an island lies in one part
    _, isl = np.unique(isl, return_inverse=True)
    n = isl.max() + 1
    p3 = np.concatenate([(p.v + p.off)[p.t] for p in P])
    A3 = np.linalg.norm(np.cross(p3[:, 1] - p3[:, 0], p3[:, 2] - p3[:, 0]), axis=1) / 2
    a, b = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
    A2 = np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]) / 2
    k = np.sqrt(np.bincount(isl, A3, n) / np.maximum(np.bincount(isl, A2, n), 1e-16))
    # slivers have no area to scale by: no island may grow longer than its triangles are in space
    e3, e2 = (np.linalg.norm(q[:, [1, 2, 0]] - q, axis=2).max(1) for q in (p3, uv))
    m3, m2 = np.zeros(n), np.zeros(n)
    np.maximum.at(m3, isl, e3), np.maximum.at(m2, isl, e2)
    k = np.minimum(k, 1.25 * m3 / np.maximum(m2, 1e-9))
    f = np.concatenate([np.full(len(p.t), DENSITY.get(p.mat, .7) * MODULE.get(p.key, 1.0) * FINGER.get(str(p.bone).split('_')[0], 1.0)) for p in P])
    op = np.concatenate([p.open for p in P])
    o = np.bincount(isl, op * A3, n) / np.maximum(np.bincount(isl, A3, n), 1e-16)
    k *= np.bincount(isl, f, n) / np.bincount(isl, minlength=n) * (.56 + .44 * np.minimum(1, o / .30))
    uv *= k[isl][:, None, None]
    # square up: the dominant direction of the island's border becomes horizontal
    vi = np.concatenate([p.t + s for p, s in zip(P, np.cumsum([0] + [len(p.v) for p in P]))])
    e = np.concatenate([np.stack([vi[:, i], vi[:, (i + 1) % 3]], 1) for i in range(3)])
    d = np.concatenate([uv[:, (i + 1) % 3] - uv[:, i] for i in range(3)])
    ii = np.tile(isl, 3)
    key = np.sort(e, 1)
    key = (ii.astype(np.int64) * (vi.max() + 1) + key[:, 0]) * (vi.max() + 1) + key[:, 1]
    _, inv, cnt = np.unique(key, return_inverse=True, return_counts=True)
    rim = cnt[inv] == 1
    L, phi = np.linalg.norm(d, axis=1), np.arctan2(d[:, 1], d[:, 0])
    s, c = np.bincount(ii[rim], (L * np.sin(4 * phi))[rim], n), np.bincount(ii[rim], (L * np.cos(4 * phi))[rim], n)
    r = -np.arctan2(s, c)[isl] / 4
    c, s = np.cos(r)[:, None], np.sin(r)[:, None]
    uv = np.stack([uv[..., 0] * c - uv[..., 1] * s, uv[..., 0] * s + uv[..., 1] * c], -1)
    return uv, isl


def pack(uv, isl, size, margin=2):
    """Final UVs and the scale (texels per weighted metre) from pack.cc."""
    d = tempfile.mkdtemp(prefix='anubis_pack_', dir=os.environ.get('TMPDIR'))
    exe, a, b = (os.path.join(d, x) for x in ('pack', 'in', 'out'))
    subprocess.run(['clang++', '-O3', '-std=c++20', '-march=native', '-w', os.path.join(HERE, 'pack.cc'), '-o', exe], check=True)
    n = isl.max() + 1
    o = np.argsort(isl, kind='stable')
    st = np.r_[0, np.cumsum(np.bincount(isl, minlength=n))]
    with open(a, 'wb') as f:
        f.write(struct.pack('<i', n))
        for i in range(n):
            t = uv[o[st[i]:st[i + 1]]].astype('<f4')
            f.write(struct.pack('<i', len(t)) + t.tobytes())
    if os.environ.get('KB_KEEP'):
        shutil.copy(a, os.environ['KB_KEEP'])
    print(subprocess.run([exe, a, b, str(size), str(margin)], check=True, capture_output=True, text=True).stdout.strip(), flush=True)
    raw = open(b, 'rb').read()
    s = struct.unpack('<f', raw[:4])[0]
    R = np.frombuffer(raw[4:], '<i4').reshape(n, 3)
    q = uv * s
    for k in (1, 2, 3):
        m = (R[:, 0] >= k)[isl]
        q[m] = np.stack([-q[m][..., 1], q[m][..., 0]], -1)
    lo = np.full((n, 2), 1e9)
    np.minimum.at(lo, isl, q.min(1))
    return (q - lo[isl][:, None] + R[isl][:, None, 1:]) / size, s


# --------------------------------------------------------------------- bake
def match(lo, hi):
    """Give each high part to the game part it lies on; both move together. Small parts
    (bolts) that sit on unique armour become unique as well: left and right are baked."""
    by, box, tree = {}, {}, {}
    for p in lo:
        by.setdefault(p.key, []).append(p)
    for k, L in by.items():
        box[k] = np.array([[p.v.min(0) - .012, p.v.max(0) + .012] for p in L])
        tree[k] = [None] * len(L)

    def nearest(h, key):
        L, B = by[key], box[key]
        c = h.v[np.linspace(0, len(h.v) - 1, min(40, len(h.v))).astype(int)]
        inside = ((c[None] >= B[:, None, 0]) & (c[None] <= B[:, None, 1])).all(2).mean(1)
        best = (1e9, None)
        for i in np.argsort(-inside)[:14]:
            if inside[i] <= 0 and best[1] is not None:
                break
            if tree[key][i] is None:
                tree[key][i] = BVHTree.FromPolygons(L[i].v.tolist(), L[i].t.tolist(), all_triangles=True)
            d = np.mean([min(.05, tree[key][i].find_nearest(Vector(q))[3]) for q in c]) + (.0012 if L[i].mat != h.mat else 0)
            if d < best[0]:
                best = (d, L[i])
        return best
    out, moved, far = [], set(), []
    tail = lambda P: [p for p in P if p.mat in ('cloth', 'cloth2') and 'x_scarf' in str(p.bone)]
    links = {id(h): p for h, p in zip(tail(hi), tail(lo))} if len(tail(hi)) == len(tail(lo)) else {}     # two sheets 3 mm apart: by order, not by distance
    print('SCARF', len(tail(hi)), len(tail(lo)), flush=True)
    for h in hi:
        if h.side == 'R' and not h.owns:
            continue
        d, p = nearest(h, h.key)
        if id(h) in links:
            if p is not links[id(h)]:
                print('SCARF relinked', h.bone[:2] if not isinstance(h.bone, str) else h.bone, '<-', p.mat, p.bone if isinstance(p.bone, str) else p.bone[:2], flush=True)
            d, p = 0, links[id(h)]
        if h.key == 'core#' and d > .004:
            d2, p2 = nearest(h, 'core')
            if d2 < d - .002:
                d, p, h.key = d2, p2, 'core'
                moved.add(h.twin)
        h.src = p
        out.append(h)
        if d > .02:
            far.append((h.key, h.mat, h.bone if isinstance(h.bone, str) else h.bone[0], [round(float(x), 2) for x in h.v.mean(0)]))
    for h in hi:
        if h.src in moved if isinstance(h.src, int) else False:
            h.key = 'core'
            h.src = nearest(h, 'core')[1]
            out.append(h)
    return out, far


def explode(P):
    k = math.ceil(len(P) ** (1 / 3))
    for i, p in enumerate(P):
        p.off = np.array([i % k, i // k % k, i // k // k]) * .8 - (p.v.min(0) + p.v.max(0)) / 2


def half(a):
    """Half size with a 1 3 3 1 filter: a plain 2 x 2 mean turns thin diagonal scratches into twisted rope."""
    for ax in (0, 1):
        a = np.moveaxis(a, ax, 0)
        a = (np.roll(a, 1, 0)[::2] + 3 * a[::2] + 3 * a[1::2] + np.roll(a, -1, 0)[1::2]) / 8
        a = np.moveaxis(a, 0, ax)
    return a


def bake_maps(tag, P, H, size, samples, log):
    """Exploded bake of one set; returns {channel: (size, size, 3) array, mask}."""
    explode(P)
    for h in H:
        h.off = h.src.off
    lo = assemble(f'lo_{tag}', P)
    hi = assemble(f'hi_{tag}', H)
    log(f'set {tag}: {len(lo.data.polygons)} against {len(hi.data.polygons)} polygons')
    for m in hi.data.materials:                              # rays beside a plate's edge hit its back: keep the front's colour
        for n in [n for n in m.node_tree.nodes if n.type == 'NEW_GEOMETRY']:
            for l in list(n.outputs['Backfacing'].links):
                q = l.to_socket
                m.node_tree.links.remove(l)
                q.default_value = 0.0
    for o in bpy.context.scene.objects:
        o.hide_render = o not in (lo, hi)
    bake.bake_set('anubis', tag, {'x': lo}, {'x': hi}, size * 2, samples, extrusion=.006, reach=.016)
    out = {}
    for name, _ in bake.CHANNELS:
        img = bpy.data.images[f'anubis_{tag}_{name}']
        px = np.empty((2 * size) ** 2 * 4, 'f')
        img.pixels.foreach_get(px)
        bpy.data.images.remove(img)
        px = px.reshape(2 * size, 2 * size, 4)
        ok, rgb = px[..., 3] > .5, px[..., :3]
        if name == 'nm':
            ok = ok & (rgb[..., 2] > .52)
            rgb = rgb * 2 - 1
        c, w = half(rgb * ok[..., None]), half(ok.astype('f')[..., None])
        out[name] = (c / np.maximum(w, 1e-6), ok.reshape(size, 2, size, 2).any((1, 3)))
    lost = {}                                                # triangles whose rays hit nothing would show their neighbour's colour
    for p in P:
        if p.uv is None or not isinstance(p.t, np.ndarray):
            continue
        q = np.clip((p.uv.reshape(-1, 3, 2).mean(1) * size).astype(int), 0, size - 1)
        a = np.linalg.norm(np.cross(p.v[p.t[:, 1]] - p.v[p.t[:, 0]], p.v[p.t[:, 2]] - p.v[p.t[:, 0]]), axis=1) * 5000
        k = (~out['bc'][1][q[:, 1], q[:, 0]]) & (a > .2)
        if k.any():
            b = (p.mod, p.mat, str(p.bone)[:28])
            lost[b] = lost.get(b, 0) + float(a[k].sum())
    log(f'set {tag}: no hit, cm2: ' + ', '.join(f'{b} {v:.1f}' for b, v in sorted(lost.items(), key=lambda x: -x[1])[:20]))
    for o in (lo, hi):
        me = o.data
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(me)
    return out


def contact(arm, objs, size, log):
    """Ambient shade of the assembled robot, mean of four poses: R wide, G tight, B noise for the dirt edge."""
    m = bpy.data.materials.new('contact')
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    N = lambda k, **kw: [q := t.nodes.new('ShaderNode' + k), [setattr(q, a, b) for a, b in kw.items()]][0]
    wide, near, pos, no, cc, em, ou = N('AmbientOcclusion', samples=12), N('AmbientOcclusion', samples=12), N('Attribute', attribute_name='kb_pos'), N('TexNoise'), N('CombineColor'), N('Emission'), N('OutputMaterial')
    wide.inputs['Distance'].default_value, near.inputs['Distance'].default_value = .26, .032
    no.inputs['Scale'].default_value, no.inputs['Detail'].default_value, no.inputs['Roughness'].default_value = 34.0, 6.0, .66
    for a, b in ((wide.outputs['AO'], cc.inputs[0]), (near.outputs['AO'], cc.inputs[1]), (pos.outputs['Vector'], no.inputs['Vector']), (no.outputs[0], cc.inputs[2]), (cc.outputs[0], em.inputs[0]), (em.outputs[0], ou.inputs[0])):
        t.links.new(a, b)
    tex = N('TexImage')
    t.nodes.active = tex
    old = {o: list(o.data.materials) for o in objs}
    for o in objs:
        for i in range(len(o.data.materials)):
            o.data.materials[i] = m
    s = bpy.context.scene
    s.cycles.samples, s.cycles.use_denoising = 10, False
    b = s.render.bake
    b.use_selected_to_active, b.margin, b.use_clear = False, 0, False
    kind = lambda o: 'flip' if o['kb_module'].startswith('decal_flip') else 'decal' if o['kb_module'].startswith('decal') else 'wound' if o['kb_module'].startswith('wound') else 'cap' if o['kb_module'].startswith('cap') else 'body'
    out = {}
    for tag in SETS:
        acc = np.zeros((size, size, 4))
        for pose, w in (('open', .4), ('guard', .2), ('crouch', .2), ('kick', .2)):
            PO.POSES[pose](arm)
            img = bpy.data.images.new('contact', size, size, alpha=True, float_buffer=True)
            img.colorspace_settings.name = 'Non-Color'
            img.pixels.foreach_set(np.zeros(size * size * 4, 'f'))
            tex.image = img
            for k in ('body', 'decal', 'flip', 'wound', 'cap'):
                sel = [o for o in objs if o.get('kb_set') == tag and kind(o) == k and not o.get('kb_copy')]
                if not sel:
                    continue
                for o in objs:
                    lim = o['kb_module'].split('@')[-1] not in ('core',)
                    o.hide_render = o not in sel and (kind(o) != 'body' or (k == 'wound' and lim) or (k == 'cap' and not lim))      # lettering never shades the plate under it
                bake._select(sel, sel[0])
                bpy.ops.object.bake(type='EMIT')
            px = np.empty(size * size * 4, 'f')
            img.pixels.foreach_get(px)
            bpy.data.images.remove(img)
            acc += px.reshape(size, size, 4) * w
        out[tag] = acc
        log(f'contact shade {tag}')
    PO.clear(arm)
    for o, ms in old.items():
        for i, q in enumerate(ms):
            o.data.materials[i] = q
        o.hide_render = False
    return out


def blur(a, ok, r=1):
    """Small tent filter over valid texels: removes sampling noise."""
    w = ok.astype('f')
    x, k = a * w[..., None], w.copy()
    for ax in (0, 1):
        x = sum(np.roll(x, s, ax) * (1 + r - abs(s)) for s in range(-r, r + 1))
        k = sum(np.roll(k, s, ax) * (1 + r - abs(s)) for s in range(-r, r + 1))
    return x / np.maximum(k, 1e-6)[..., None]


def compose(tag, maps, C, folder):
    """Join own detail and contact shade, write the PNGs."""
    st = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
    ok = C[..., 3] > .5
    c = bake.pushpull(blur(C[..., :3], ok, 1), ok)             # half size: shade is soft, fill borders, then double
    c = np.repeat(np.repeat(c, 2, 0), 2, 1)
    c = (c + np.roll(c, 1, 0) + np.roll(c, 1, 1) + np.roll(c, (1, 1), (0, 1))) / 4
    ok2 = ok = maps['bc'][1]
    wide, near, noise = c[..., 0], c[..., 1], c[..., 2]
    wide, near = np.where(ok & ok2, wide, 1), np.where(ok & ok2, near, 1)
    dirt = st(near + (noise - .5) * .55, .72, .22) * .85
    bc, orm, wm, nm = (maps[k][0].astype(float) for k in ('bc', 'orm', 'wm', 'nm'))
    d = dirt[..., None]
    bc = bc * (1 - d * .86) + np.array([.020, .016, .012]) * d * .86
    orm[..., 0] = np.clip(orm[..., 0], 0, 1) * np.clip(wide, 0, 1) ** .75
    orm[..., 1] = orm[..., 1] * (1 - dirt * .7) + .82 * dirt * .7
    orm[..., 2] = orm[..., 2] * (1 - dirt * .75)
    wm[..., 1] = np.maximum(wm[..., 1], dirt)
    wm[..., 0] = np.where(wm[..., 2] > .5, np.minimum(wm[..., 0], .60), wm[..., 0])
    nm = nm / np.maximum(np.linalg.norm(nm, axis=2, keepdims=True), 1e-6) * .5 + .5
    os.makedirs(folder, exist_ok=True)
    out = {}
    for k, a in (('bc', bc), ('orm', orm), ('wm', wm), ('nm', nm)):
        out[k] = os.path.join(folder, f'anubis_{tag}_{k}.png')
        bake.save_png(out[k], bake.pushpull(a, maps[k][1]), k == 'bc')
    print(f'MAPS {tag} coverage {ok2.mean():.3f} contact mean {wide[ok & ok2].mean():.2f} dirt {dirt[ok & ok2].mean():.2f}', flush=True)
    return out


LOOKS = dict(paint='#1C1712', second='#E4DFD2', spark=[1.0, .95, .80], light=[.25, .95, .85], note='kLooks: srgb(0x1C1712), {.25,.95,.85}, {1,.95,.8}, Sand; second is what the engine makes of the lapis in a mirror match (key + the mirror line of robotlights.txt): ivory enamel',
             finish=dict(own=[1, .15, 1.25, .30], key=[.017, .058, .265, 1], tone=[1.10, 1.05, 1.0], eyes=1.5, stump=.10))      # engine_patch.py writes this line into engine/src/app/own.h


CONTROLS = dict(
    ears=dict(bones=['x_ear_L', 'x_ear_R'], axis='local Y', sense='turns the cup about the long axis of the ear; keyed in his own clips, always a few frames before the head'),
    collar=dict(bones=[f'x_collar_{i + 1:02d}_{s}' for s in 'LR' for i in range(LEAVES)], axis='local X', sense='spreads the leaves; rest 0; keyed in his own clips'),
    palm=dict(material='anubis_light', factor='emissive strength', idle=1.0, full=2.4, low=.35),
    clips='ears and collar are keyed and soft; the loin panel and the cape are heavy bronze plates on hinges: soft too, their keys lead and the engine adds a small lag')
SOUND_MARKS = dict(voice='voice', stone='stone_slide', bearing='bronze_tick', collar='collar_open', ring='low_ring', steps='step')


def emitters(S):
    """Where sparks, light and oil leave him: rest space of the file (metres, Y up), bound to a bone. module: only once that part is torn off."""
    g = lambda v: [round(float(q), 4) for q in (v[0], v[2], -v[1])]
    o = []
    put = lambda name, kind, bone, p, d, **k: o.append(dict(name=name, kind=kind, bone=bone, point=g(p), direction=g(Vector(d).normalized()), **k))
    F, L = S.frame('forearm_R'), S.length('forearm_R')
    import arms as A
    X = A.palm_frame(S)
    put('palm_well', 'gravity', 'hand_R', X @ Vector((0, 0, .010)), X.to_3x3().col[2], radius=.027, event='sig')
    put('palm_dust', 'orbit', 'hand_R', X @ Vector((0, 0, .090)), X.to_3x3().col[2], radius=.070, event='sig')
    put('palm_sand', 'sand', 'hand_R', X @ Vector((0, 0, .010)), X.to_3x3().col[2], radius=.048, event='pour')      # runs over the lower rim of the palm while it is tipped above the other hand
    for s in 'LR':
        E = S.frame('x_ear_' + s)
        put('ear_sand_' + s, 'sand', 'x_ear_' + s, E @ Vector((.012, 0, .030)), (.4, 0, -1), radius=.012, event='sand')
        put('eye_' + s, 'light', 'head', S.head('head') + Vector((.074, .058 * (1 if s == 'L' else -1), .118)), (.80, .6 * (1 if s == 'L' else -1), 0), radius=.03)
    n, sj, hj = S.head('neck'), S.head('upperarm_L'), S.head('thigh_L')
    put('neck_main', 'oil', 'spine_03', n + Vector((0, 0, .050)), (0, 0, 1), radius=.030, module='head', hot=True)
    for q in (1, -1):
        s = 'LR'[q < 0]; f = lambda v: Vector((v[0], v[1] * q, v[2]))
        put('shoulder_main_' + s, 'sparks', 'clavicle_' + s, f(sj + Vector((0, .040, 0))), f((0, 1, .2)), radius=.018, module='arm_' + s, hot=True)
        put('hip_drain_' + s, 'oil', 'hips', f(hj + Vector((0, .040, -.040))), f((0, .5, -1)), radius=.014, module='leg_' + s)
    return o


def eyes(S):
    """Centre of each lit slot, for the lamps: rest space of the file, bone head."""
    o = S.head('head')
    return [dict(bone='head', point=[round(o.x + .078, 4), round(o.z + .118, 4), round(-s * .062, 4)], direction=[.86, -.06, round(-s * .50, 3)], color=[.10, 1.0, .82]) for s in (1, -1)]


def main(out, size=2048, high=True, samples=4):
    t = time.time()
    log = lambda *a: print(f'[{time.time() - t:6.1f}s]', *a, flush=True)
    reset()
    render.cycles(samples)                                # Metal device for the bake
    MT.palette('anubis', **PALETTE)
    S = skeleton()
    arm = S.armature('anubis_rig')
    with quality('game', **GAME):
        r = build(S, Tagged)
    P = [Part(*it, s, w) if it[0].f else None for it, s, w in zip(r.items, r.side, r.twin)]
    for i, p in enumerate(P):
        if p is not None:
            p.src = i
    P = [p for p in P if p is not None]
    count = lambda P: sum(len(p.t) for p in P if not p.mod.startswith(('wound', 'cap', 'decal_flip')))
    log('built', count(P), 'triangles in', len(P), 'parts')
    full = [p for p in P if p.owns]
    H = []
    if high:                                                  # match before hidden faces go
        with quality('high', turn=4.5):
            rh = build(S, Tagged)
        H = []
        for i, (it, s, w) in enumerate(zip(rh.items, rh.side, rh.twin)):
            if it[0].f and it[1] not in LOOSE and (s != 'R' or it[3] in ('core', 'head')):
                H.append(Part(*it, s, w, tri=False))
                H[-1].src = i
        H, far = match(full, H)
        log('high', sum(len(h.t[1]) for h in H), 'polygons in', len(H), 'parts; far from any game part:', far)
    exposure(arm, P)
    for p in P:                                               # what the brow hides now comes down with the next blink
        if not isinstance(p.bone, Flex) and p.bone.startswith(('x_shutter', 'x_eye')):
            p.open = np.maximum(p.open, .35)
    twins(P)
    for p in P:
        if p.mat == 'glass' or p.mod.startswith('decal') or p.mod.endswith('_R'):
            p.open[:] = 1
    for p in P:
        if (p.open == 0).any():
            p.keep(p.open > 0)
    P = [p for p in P if len(p.t)]
    alive = {id(p) for p in P}
    base = [p for p in P if p.side != 'R' or p.owns]          # right copies are rebuilt from the left below
    log('seen', count(P))
    for tag, keys in SETS.items():
        Q_ = [p for p in base if p.owns and p.key in keys]
        explode(Q_)
        for p in Q_:
            p.uv = None
        ob = assemble(f'uv_{tag}', Q_)
        uv, isl = islands(ob, Q_)
        bpy.data.objects.remove(ob)
        uv, s = pack(uv, isl, size)
        i = 0
        for p in Q_:
            p.uv = uv[i:i + len(p.t)].reshape(-1, 2)
            i += len(p.t)
        w = {}
        for p in Q_:
            q, x = p.uv.reshape(-1, 3, 2), p.v[p.t]
            d1, d2 = q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]
            a = w.setdefault(p.key, [0, 0])
            a[0] += np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]).sum() / 2
            a[1] += np.linalg.norm(np.cross(x[:, 1] - x[:, 0], x[:, 2] - x[:, 0]), axis=1).sum() / 2
        log(f'set {tag}: {isl.max() + 1} islands, atlas use {sum(a[0] for a in w.values()):.3f}, texels per metre: full density {s:.0f}, mean', {k: round(size * math.sqrt(a[0] / a[1])) for k, a in w.items()},
            'share', {k: round(a[0], 3) for k, a in w.items()})
        for p in Q_:
            p.off = np.zeros(3)
    for p in base:                                            # glow and glass
        if p.mat in LOOSE:
            u, v = glow.decode(p.edge)
            p.uv = np.c_[u, v][p.t.ravel()]
    maps = {}
    if high:
        for tag, keys in SETS.items():
            Q_ = [p for p in base if p.owns and p.key in keys]
            maps[tag] = bake_maps(tag, Q_, [h for h in H if h.key in keys and id(h.src) in alive], size, samples, log)
            log('baked', tag)
        for p in base:
            p.off = np.zeros(3)
    H = None
    final = base + [p.mirrored() for p in base if p.side == 'L' and p.key != 'core']
    tex = os.path.join(out, 'textures')
    os.makedirs(tex, exist_ok=True)
    em = os.path.join(tex, 'anubis_em.png')
    bake.save_png(em, glow.picture(), True)
    mats = {k: glow.material(f'anubis_{k}', em, glow.STRENGTH[k]) for k in ('light', 'hot')}
    objs, by = [], {}
    for p in final:
        by.setdefault((p.mod, LOOSE.get(p.mat, '')), []).append(p)
    for (mod, kind), Q_ in by.items():
        o = assemble('anubis_' + mod.replace('@', '_') + (f'_{kind}' if kind else ''), Q_, arm, mats)
        o['kb_module'] = mod
        if not kind:
            o['kb_set'] = next(k for k, v in SETS.items() if Q_[0].key in v)
            if swap(mod) != mod and mod.endswith('_R') and mod != 'arm_R' and not mod.startswith('decal'):
                o['kb_copy'] = 1
        objs.append(o)
    log('objects', len(objs))
    if high:
        C = contact(arm, objs, size // 2, log)
        for tag in SETS:
            m = bake.textured('anubis', tag, compose(tag, maps[tag], C[tag], tex))
            for k, v in DETAIL.items():
                m[k] = v
            bake.assign([o for o in objs if o.get('kb_set') == tag], m)
    for o in objs:
        for k in ('kb_set', 'kb_copy'):
            if k in o:
                del o[k]
        o.hide_render = o['kb_module'].startswith(('wound_', 'cap_', 'decal_flip'))
    for m in {m for o in objs for m in o.data.materials}:
        if 'light' not in m.name and 'hot' not in m.name:
            MT.flatten(m)
    export.robot(os.path.join(out, 'anubis.glb'), arm, objs)
    KIND = dict(ear='soft', collar='soft', cape='soft', loin='soft', eye='keyed', shutter='keyed')                      # the clips lead all of them; free cloth flew level behind him in the walk
    kinds = {n: KIND[n.split('_')[1]] for n, _ in S.secondary}
    atlas = {k: sorted({p.mod for p in final if p.mat not in LOOSE and p.key in s}) for k, s in SETS.items()}
    d = export.sidecar(os.path.join(out, 'anubis.json'), 'anubis', S, objs, dict(atlas=atlas, secondary=kinds, mirrored_uv=['arm_R except the coil in the palm', 'leg_R', 'shin_R', 'pauldron_R', 'wound_arm_R', 'wound_leg_R', 'right half of core and head except the shields of chest and back'],
                       controls=CONTROLS, emitters=emitters(S), looks=LOOKS, eyes=eyes(S), sounds=SOUND_MARKS,
                       pauldron_follow=[[f'pauldron_{s}', f'upperarm_{s}', PO.FOLLOW] for s in 'LR']))
    log('exported', d['triangles'], 'visible triangles,', len(d['bones']), 'bones,', len([m for m in d['meshes'] if not m['module'].startswith(('wound_', 'cap_', 'decal_flip'))]), 'visible meshes')


if __name__ == '__main__':
    a = args()
    main(a[0] if a else os.path.join(HERE, 'export'), int(a[1]) if len(a) > 1 else 2048, 'nobake' not in a)
