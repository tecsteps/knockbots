"""Build, preview and export the practice robot.

    v2/tools/blender.sh v2/art/robots/sparring/make.py preview OUT [shots] [size] [samples] [lost=a,b] [face=name] [pose=name]
    v2/tools/blender.sh v2/art/robots/sparring/make.py export [size] [nobake]      then: node pack.mjs

Export works like VOLT's (../volt/make.py), in short form: limbs on the right use
the texture of the left; every part and its high detail twin sit alone in space
during the bake; contact shade comes from the assembled robot, with the plates off
for the inside, so that it is not black when it opens."""
import math
import os
import struct
import subprocess
import sys
import tempfile
import time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from build import *
from kit import bake, export, render as R, scene
import bpy
import faces
from mathutils.bvhtree import BVHTree
sys.path.append(os.path.join(HERE, '../volt'))
import charts                                 # UV charts for plates and tubes, shared with VOLT

GAME = dict(turn=22.0, span=.075, small=.0135, radial=.43)
LOOSE = ('hot', 'light', 'eye_L', 'eye_R', 'face')
DENSITY = dict(blue=1.0, old=1.0, red=.86, leather=1.0, strap=.95, pad=.9, sole=.72, rubber=.55, steel=.62, cast=.72, frame=.45, dark=.72, brass=.62, copper=.62,
               cable=.40, wire_r=.40, wire_y=.40, black=.3, burnt=.4, torn=.72, bolt=.85, chrome=.55)
MODULE = dict(head=1.18, chest_plate=1.18, back_plate=1.0)
MODULE.update({'wound_' + k: .62 for k in ('head', 'antenna', 'arm_L', 'leg_L', 'chest_plate', 'back_plate')})


class Part:
    """One item as triangles with everything a mesh needs."""
    def __init__(self, it, tri=True):
        g, self.mat, self.bone, self.mod, self.side, self.twin = it
        T = scene.triangulate(g.v, g.f) if tri else g.f
        idx, n = scene._flat(T)
        self.v, self.cn = g.v, scene.corner_normals(g.v, idx, n, 40.0 if g.smooth else .5)
        self.curv = np.clip(scene.curvature(g.v, idx, n) / 300, -1, 1)
        self.edge = np.zeros(len(g.v)) if g.edge is None else np.asarray(g.edge, float)
        self.idx, self.n = idx, n
        self.uv = g.uv[idx] if getattr(g, 'uv', None) is not None else None
        self.off, self.src = np.zeros(3), None

    @property
    def t(self):
        return self.idx.reshape(-1, 3)

    def mirrored(self, twin):
        """Right copy with the same triangles and texture; bone and part name come from the twin item."""
        q = Part.__new__(Part)
        o = np.arange(len(self.idx)).reshape(-1, 3)[:, [0, 2, 1]].ravel()
        q.v, q.cn, q.idx, q.n, q.curv, q.edge = self.v * (1, -1, 1), (self.cn * (1, -1, 1))[o], self.idx[o], self.n, self.curv, self.edge
        q.uv = None if self.uv is None else self.uv[o]
        q.mat, q.bone, q.mod, q.side, q.twin, q.off, q.src = self.mat, twin.bone, twin.mod, 'R', None, np.zeros(3), None
        return q


def armature():
    """All bones point up; see build.py."""
    arm = bpy.data.objects.new('spar_rig', bpy.data.armatures.new('spar_rig'))
    bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode='EDIT')
    for n, p, h in BONES:
        b = arm.data.edit_bones.new(n)
        b.head, b.tail = h, Vector(h) + Vector((0, 0, .06))
        b.align_roll(Vector((0, -1, 0)))
        if p:
            b.parent = arm.data.edit_bones[p]
    bpy.ops.object.mode_set(mode='OBJECT')
    for pb in arm.pose.bones:
        pb.rotation_mode = 'QUATERNION'
    return arm


def assemble(name, Q_, arm=None, mats=None):
    base, first, V, I, N, MI, table = 0, 0, [], [], [], [], []
    for p in Q_:
        V.append(p.v + p.off), I.append(p.idx + base), N.append(p.n)
        if p.mat not in table:
            table.append(p.mat)
        MI.append(np.full(len(p.n), table.index(p.mat)))
        base += len(p.v)
    V, I, N = np.concatenate(V), np.concatenate(I), np.concatenate(N)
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
    for k, a, dim in (('kb_curv', [p.curv for p in Q_], 0), ('kb_edge', [p.edge for p in Q_], 0), ('kb_pos', [p.v for p in Q_], 1)):
        me.attributes.new(k, 'FLOAT_VECTOR' if dim else 'FLOAT', 'POINT').data.foreach_set('vector' if dim else 'value', np.concatenate(a).astype('f').ravel())
    if any(p.uv is not None for p in Q_):
        me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.concatenate([np.zeros((len(p.idx), 2)) if p.uv is None else p.uv for p in Q_]).astype('f').ravel())
    me.normals_split_custom_set(np.concatenate([p.cn for p in Q_]).tolist())
    for m in table:
        me.materials.append((mats or {}).get(m) or MT.get(m))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if arm:
        grp = lambda b: ob.vertex_groups.get(b) or ob.vertex_groups.new(name=b)
        ids = {}
        for p in Q_:
            if isinstance(p.bone, Soft):
                bs, W = p.bone.weights(p.v)
                for j, b in enumerate(bs):
                    for w in np.unique(W[:, j]):
                        if w > 0:                    # ADD: a bone may appear twice in a stop list
                            grp(b).add((first + np.nonzero(W[:, j] == w)[0]).tolist(), float(w), 'ADD')
            else:
                ids.setdefault(p.bone, []).extend(range(first, first + len(p.v)))
            first += len(p.v)
        for b, v in ids.items():
            grp(b).add(v, 1.0, 'REPLACE')
        ob.parent = arm
        ob.modifiers.new('skin', 'ARMATURE').object = arm
    return ob


# --------------------------------------------------------------- live materials
def picture(name, path, cell=(0, 0), strength=.42):
    """Eye or mouth: atlas picture, one cell chosen by a texture transform."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    b = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED')
    uv, mp, im = t.nodes.new('ShaderNodeUVMap'), t.nodes.new('ShaderNodeMapping'), t.nodes.new('ShaderNodeTexImage')
    mp.name = 'cell'
    im.image = bpy.data.images.load(path, check_existing=True)
    t.links.new(uv.outputs[0], mp.inputs[0])
    t.links.new(mp.outputs[0], im.inputs[0])
    t.links.new(im.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = .10
    b.inputs['Metallic'].default_value = 0
    t.links.new(im.outputs[0], b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = strength
    set_face(m, cell)
    return m


def set_face(m, cell):
    nx, ny = faces.DATA['grid']
    c = m.node_tree.nodes['cell']
    c.inputs['Scale'].default_value = (1 / nx, 1 / ny, 1)
    c.inputs['Location'].default_value = (cell[0] / nx, 1 - (cell[1] + 1) / ny, 0)


def live(tex):
    faces.atlas(tex)
    e, m = (os.path.join(tex, f'spar_{k}.png') for k in ('eyes', 'mouth'))
    return dict(eye_L=picture('spar_eye_L', e), eye_R=picture('spar_eye_R', e), face=picture('spar_face', m))


def expression(mats, name):
    o, g = faces.DATA['order'], faces.DATA['grid'][0]
    c = lambda n: (o.index(n) % g, o.index(n) // g)
    for k in ('eye_L', 'face'):
        set_face(mats[k], c(name))
    set_face(mats['eye_R'], c('delighted' if name == 'wink' else name))


def show(objs, lost=()):
    """Damage state: lost parts vanish, their wounds appear."""
    for n, o in objs.items():
        p = n.removesuffix('_live')
        if p.startswith('wound_'):
            h = p[6:] not in lost or (p == 'wound_antenna' and 'head' in lost)
        else:
            h = p in lost or ('head' in lost and p in ('eye_L', 'eye_R', 'face', 'antenna')) or (p == 'bolt' and 'chest_plate' in lost)
        o.hide_render = h


# ---------------------------------------------------------------- review rig
def turn(arm, b, ax, deg):
    pb = arm.pose.bones[b]
    pb.rotation_quaternion = (Quaternion(ax, math.radians(deg)) @ pb.rotation_quaternion)


from mathutils import Quaternion  # noqa: E402
X, Y, Z = (1, 0, 0), (0, 0, -1), (0, 1, 0)    # world axes in bone space: +X leans to its right, +Y nods forward, +Z turns left


def pose(arm, name='rest'):
    for pb in arm.pose.bones:
        pb.matrix_basis.identity()
    T = lambda b, ax, d: turn(arm, b, ax, d)
    if name == 'ready':                       # mitts up, chin out, on its toes: come on then
        for s, k in (('L', 1), ('R', -1)):
            T('arm_' + s, X, 58 * k); T('arm_' + s, Y, -52)
            T('fore_' + s, X, 26 * k); T('fore_' + s, Y, -24)
            T('hand_' + s, Y, 34); T('hand_' + s, X, -18 * k)
        T('head', Y, -7); T('head', Z, -4); T('chest', Y, 3)
    if name == 'hello':
        T('arm_R', X, -118); T('fore_R', X, -42); T('hand_R', X, 10)
        T('arm_L', X, 14); T('head', X, 9); T('neck', X, 4); T('chest', X, -3); T('antenna', X, -12)
    if name == 'hit':                         # head back on the spring, belly in, arms fly
        T('neck', Y, -22); T('head', Y, -24); T('head', X, 8); T('chest', Y, -9); T('spine', Y, -5); T('antenna', Y, 40)
        arm.pose.bones['head'].location = (0, .045, 0)
        for s, k in (('L', 1), ('R', -1)):
            T('arm_' + s, X, 62 * k); T('arm_' + s, Y, -34); T('fore_' + s, X, 30 * k)
    if name == 'slump':
        T('head', Y, 16); T('head', X, -11); T('neck', X, -6); T('chest', Y, 6); T('antenna', X, -34)
        T('arm_L', X, -14); T('arm_R', X, 10)
    bpy.context.view_layer.update()


def stage(light=1.0):
    s = R.studio(1.45, light, backdrop=False)
    s.world.node_tree.nodes['Background'].inputs[1].default_value = 1.3
    me = bpy.data.meshes.new('ground')
    me.from_pydata([(-9, -9, 0), (9, -9, 0), (9, 9, 0), (-9, 9, 0)], [], [(0, 1, 2, 3)])
    g = bpy.data.objects.new('ground', me)
    s.collection.objects.link(g)
    g.is_shadow_catcher = True
    return s


def comp(p, bg='#ffbb0e'):
    subprocess.run(['magick', p, '-background', bg, '-flatten', '-quality', '92', p[:-4] + '.jpg'], check=True)
    os.remove(p)


VIEW = {   # azimuth, height filled, look at z, elevation, aspect
    'front': (0, 1.50, .70, 5, .8), 'side': (-90, 1.50, .70, 5, .8), 'back': (180, 1.50, .70, 5, .8), 'q': (-32, 1.50, .70, 7, .8), 'qback': (-145, 1.50, .70, 9, .8), 'ql': (35, 1.50, .70, 7, .8),
    'face': (-14, .56, 1.07, 3, 1.1), 'facefront': (0, .50, 1.07, 0, 1.1), 'headside': (-80, .56, 1.07, 6, 1.1), 'headback': (-165, .56, 1.07, 8, 1.1), 'belly': (-16, .58, .61, 6, 1.1), 'backclose': (168, .58, .61, 6, 1.1), 'boot': (-38, .42, .16, 14, 1.3),
    'mitt': (-20, .34, .42, 4, 1.2, .43), 'waist': (-70, .40, .48, 6, 1.2), 'side34': (-62, .56, .66, 8, 1.1)}


def shoot(path, v, size=900, samples=40):
    az, h, z, el, asp = VIEW[v][:5]
    s = R.cycles(samples, (int(size * asp), size))
    s.render.film_transparent = True
    R.orbit(az, h, 6.0, el, fill=1.0, target_z=z)
    if len(VIEW[v]) > 5:
        a = math.radians(az)
        c = bpy.context.scene.camera
        c.location += Vector((-math.sin(a), math.cos(a), 0)) * -VIEW[v][5]
    R.shot(path)
    comp(path)


def objects(P_, arm, mats):
    by, objs = {}, {}
    for p in P_:
        by.setdefault(p.mod, []).append(p)
    for mod, Q_ in by.items():
        objs[mod] = assemble('spar_' + mod, Q_, arm, mats)
        objs[mod]['kb_part'] = mod
    return objs


def preview(a):
    out, shots = a[0], (a[1] if len(a) > 1 else 'q').split(',')
    kw = dict(x.split('=') for x in a[2:] if '=' in x)
    nums = [int(x) for x in a[2:] if x.isdigit()] + [900, 40]
    reset()
    MT.palette('spar', **PALETTE)
    t = time.time()
    with quality(kw.get('q', 'draft'), **(GAME if kw.get('q') == 'game' else {})):
        r = build()
    P_ = [Part(i) for i in r.items if i[0].f]
    n = {}
    for p in P_:
        n[p.mod] = n.get(p.mod, 0) + len(p.t)
    print('TRIS', kw.get('q', 'draft'), sum(n.values()), n, flush=True)
    arm = armature()
    mats = live(out + '/tex')
    objs = objects(P_, arm, mats)
    print(f'BUILT {time.time() - t:.1f}s', flush=True)
    show(objs, kw.get('lost', '').split(',') if kw.get('lost') else ())
    expression(mats, kw.get('face', 'hopeful'))
    pose(arm, kw.get('pose', 'rest'))
    stage()
    for v in shots:
        shoot(f"{out}/{kw.get('name', 'p')}_{v}.png", v, *nums[:2])


# ---------------------------------------------------------------------- UVs
def explode(Q_, gap=.75):
    k = math.ceil(len(Q_) ** (1 / 3))
    for i, p in enumerate(Q_):
        p.off = np.array([i % k, i // k % k, i // k // k]) * gap - (p.v.min(0) + p.v.max(0)) / 2


def unwrap(Q_, size, margin=2):
    """One atlas: charts, texel density per material, exact packing (../volt/pack.cc)."""
    explode(Q_)
    for p in Q_:
        p.uv = None
    ob = assemble('uv', Q_)
    charts.unwrap([ob])
    uv = np.empty(len(ob.data.loops) * 2, 'f')
    ob.data.uv_layers.active.data.foreach_get('uv', uv)
    uv = uv.reshape(-1, 3, 2).astype(float)
    isl = charts.islands(ob)
    _, isl = np.unique(isl, return_inverse=True)
    n = isl.max() + 1
    p3 = np.concatenate([p.v[p.t] for p in Q_])
    A3 = np.linalg.norm(np.cross(p3[:, 1] - p3[:, 0], p3[:, 2] - p3[:, 0]), axis=1) / 2
    a, b = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
    A2 = np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]) / 2
    k = np.sqrt(np.bincount(isl, A3, n) / np.maximum(np.bincount(isl, A2, n), 1e-16))
    f = np.concatenate([np.full(len(p.t), DENSITY.get(p.mat, .7) * MODULE.get(p.mod, 1.0)) for p in Q_])
    k *= np.bincount(isl, f, n) / np.bincount(isl, minlength=n)
    # charts that look into the shell (plate backs) need less
    g = np.concatenate([p.cn.reshape(-1, 3, 3).mean(1) for p in Q_])
    c = p3.mean(1)
    inward = np.concatenate([np.full(len(p.t), p.mod in ('chest_plate', 'back_plate', 'head') and p.mat in ('blue', 'leather', 'strap', 'frame')) for p in Q_])
    axis = np.where(c[:, 2:] > .87, [[0, 0, 1.068]], [[0, 0, .60]])
    face = ((c - axis) * g).sum(1) / np.linalg.norm(c - axis, axis=1)
    m = np.bincount(isl, face * A3, n) / np.maximum(np.bincount(isl, A3, n), 1e-16)
    k *= np.where((np.bincount(isl, inward, n) > 0) & (m < -.5), .42, 1)
    uv *= k[isl][:, None, None]
    bpy.data.objects.remove(ob)
    d = tempfile.mkdtemp(prefix='spar_pack_')
    exe, fa, fb = (os.path.join(d, x) for x in ('pack', 'in', 'out'))
    subprocess.run(['clang++', '-O3', '-std=c++20', '-w', os.path.join(HERE, '../volt/pack.cc'), '-o', exe], check=True)
    o = np.argsort(isl, kind='stable')
    st = np.r_[0, np.cumsum(np.bincount(isl, minlength=n))]
    with open(fa, 'wb') as fh:
        fh.write(struct.pack('<i', n))
        for i in range(n):
            t = uv[o[st[i]:st[i + 1]]].astype('<f4')
            fh.write(struct.pack('<i', len(t)) + t.tobytes())
    print(subprocess.run([exe, fa, fb, str(size), str(margin)], check=True, capture_output=True, text=True).stdout.strip(), flush=True)
    raw = open(fb, 'rb').read()
    s = struct.unpack('<f', raw[:4])[0]
    Rr = np.frombuffer(raw[4:], '<i4').reshape(n, 3)
    q = uv * s
    for k in (1, 2, 3):
        m = (Rr[:, 0] >= k)[isl]
        q[m] = np.stack([-q[m][..., 1], q[m][..., 0]], -1)
    lo = np.full((n, 2), 1e9)
    np.minimum.at(lo, isl, q.min(1))
    q = (q - lo[isl][:, None] + Rr[isl][:, None, 1:]) / size
    i = 0
    for p in Q_:
        p.uv = q[i:i + len(p.t)].reshape(-1, 2)
        i += len(p.t)
        p.off = np.zeros(3)
    a, b = q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]
    print(f'ATLAS {n} charts, use {np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]).sum() / 2:.3f}, full density {s:.0f} texels per metre', flush=True)


# --------------------------------------------------------------------- bake
def match(lo, H):
    """Each high part rides with the game part it lies on."""
    by = {}
    for p in lo:
        by.setdefault(p.mod, []).append(p)
    for L in by.values():
        for p in L:
            p.tree = BVHTree.FromPolygons(p.v.tolist(), p.t.tolist(), all_triangles=True)
    for h in H:
        c = h.v[np.linspace(0, len(h.v) - 1, 30).astype(int)]
        best = (1e9, None)
        for p in by[h.mod]:
            if (h.v.min(0) > p.v.max(0) + .03).any() or (h.v.max(0) < p.v.min(0) - .03).any():
                continue
            d = np.mean([min(.05, p.tree.find_nearest(Vector(q))[3]) for q in c]) + (.0012 if p.mat != h.mat else 0)
            if d < best[0]:
                best = (d, p)
        h.src = best[1]
        if best[0] > .01:
            print('FAR', h.mod, h.mat, h.v.mean(0).round(2), round(best[0], 3))
    return [h for h in H if h.src is not None]


def bake_maps(Q_, H, size, samples, log):
    explode(Q_)
    for h in H:
        h.off = h.src.off
    lo, hi_ = assemble('lo', Q_), assemble('hi', H)
    log(f'bake {len(lo.data.polygons)} against {len(hi_.data.polygons)} polygons')
    for m in hi_.data.materials:              # rays beside an edge may hit a back: keep the front's colour
        for n in [n for n in m.node_tree.nodes if n.type == 'NEW_GEOMETRY']:
            for l in list(n.outputs['Backfacing'].links):
                q = l.to_socket
                m.node_tree.links.remove(l)
                q.default_value = 0.0
    for o in bpy.context.scene.objects:
        o.hide_render = o not in (lo, hi_)
    bake.bake_set('spar', 'a', {'x': lo}, {'x': hi_}, size * 2, samples, extrusion=.0065, reach=.017)
    out = {}
    for name, _ in bake.CHANNELS:
        img = bpy.data.images[f'spar_a_{name}']
        px = np.empty((2 * size) ** 2 * 4, 'f')
        img.pixels.foreach_get(px)
        bpy.data.images.remove(img)
        px = px.reshape(2 * size, 2 * size, 4)
        ok, rgb = px[..., 3] > .5, px[..., :3]
        if name == 'nm':
            ok = ok & (rgb[..., 2] > .52)
            rgb = rgb * 2 - 1
        w = ok.reshape(size, 2, size, 2).sum((1, 3))
        out[name] = ((rgb * ok[..., None]).reshape(size, 2, size, 2, 3).sum((1, 3)) / np.maximum(w, 1)[..., None], w > 0)
        log('baked', name)
    for o in (lo, hi_):
        bpy.data.objects.remove(o)
    for p in Q_:
        p.off = np.zeros(3)
    return out


def contact(objs, size, log):
    """Ambient shade of the assembled robot: R wide, G tight, B noise for the dirt edge."""
    m = bpy.data.materials.new('contact')
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    def N(k, **kw):
        q = t.nodes.new('ShaderNode' + k)
        for a, b in kw.items():
            setattr(q, a, b)
        return q
    wide, near, pos, no, cc, em, ou, tex = N('AmbientOcclusion', samples=12), N('AmbientOcclusion', samples=12), N('Attribute', attribute_name='kb_pos'), N('TexNoise'), N('CombineColor'), N('Emission'), N('OutputMaterial'), N('TexImage')
    wide.inputs['Distance'].default_value, near.inputs['Distance'].default_value = .20, .026
    no.inputs['Scale'].default_value, no.inputs['Detail'].default_value, no.inputs['Roughness'].default_value = 38.0, 6.0, .66
    for a, b in ((wide.outputs['AO'], cc.inputs[0]), (near.outputs['AO'], cc.inputs[1]), (pos.outputs['Vector'], no.inputs['Vector']), (no.outputs[0], cc.inputs[2]), (cc.outputs[0], em.inputs[0]), (em.outputs[0], ou.inputs[0])):
        t.links.new(a, b)
    t.nodes.active = tex
    old = {o: list(o.data.materials) for o in objs.values()}
    for o in objs.values():
        for i in range(len(o.data.materials)):
            o.data.materials[i] = m
    s = bpy.context.scene
    s.cycles.samples, s.cycles.use_denoising = 10, False
    b = s.render.bake
    b.use_selected_to_active, b.margin, b.use_clear = False, 0, False
    img = bpy.data.images.new('contact', size, size, alpha=True, float_buffer=True)
    img.colorspace_settings.name = 'Non-Color'
    img.pixels.foreach_set(np.zeros(size * size * 4, 'f'))
    tex.image = img
    skip = lambda k: k.endswith('_R') or k in ('eye_L', 'eye_R', 'face')
    whole = [k for k in objs if not k.startswith('wound_') and k not in ('eye_L', 'eye_R', 'face')]
    plates_ = ('chest_plate', 'back_plate')
    for sel, occ in (([k for k in objs if k == 'body'], [k for k in whole if k not in plates_]), ([k for k in whole if k != 'body' and not skip(k)], whole),
                     ([k for k in objs if k.startswith('wound_') and not skip(k)], ['body'])):
        for k, o in objs.items():
            o.hide_render = k not in sel and k not in occ
        for k in sel:                                     # one by one: a wound must not shade its neighbour's pixels twice
            for q in sel:
                if q.startswith('wound_'):
                    objs[q].hide_render = q != k
            bake._select([objs[k]], objs[k])
            bpy.ops.object.bake(type='EMIT')
    px = np.empty(size * size * 4, 'f')
    img.pixels.foreach_get(px)
    for o, ms in old.items():
        for i, q in enumerate(ms):
            o.data.materials[i] = q
    log('contact shade')
    return px.reshape(size, size, 4)


def compose(maps, C, folder):
    st = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
    ok = C[..., 3] > .5
    w = ok.astype('f')
    x, k = C[..., :3] * w[..., None], w.copy()
    for ax in (0, 1):
        x = sum(np.roll(x, s, ax) * (2 - abs(s)) for s in (-1, 0, 1))
        k = sum(np.roll(k, s, ax) * (2 - abs(s)) for s in (-1, 0, 1))
    c = bake.pushpull(x / np.maximum(k, 1e-6)[..., None], ok)
    c = np.repeat(np.repeat(c, 2, 0), 2, 1)
    c = (c + np.roll(c, 1, 0) + np.roll(c, 1, 1) + np.roll(c, (1, 1), (0, 1))) / 4
    good = maps['bc'][1]
    wide, near, noise = (np.where(good, c[..., i], 1) for i in range(3))
    dirt = st(near + (noise - .5) * .5, .62, .16) * .62
    bc, orm, nm = (maps[k][0].astype(float) for k in ('bc', 'orm', 'nm'))
    d = dirt[..., None]
    bc = bc * (1 - d) + np.array([.020, .016, .012]) * d
    orm[..., 0] = np.clip(orm[..., 0], 0, 1) * np.clip(wide, 0, 1) ** .75
    orm[..., 1] = orm[..., 1] * (1 - dirt * .7) + .82 * dirt * .7
    orm[..., 2] *= 1 - dirt * .75
    nm = nm / np.maximum(np.linalg.norm(nm, axis=2, keepdims=True), 1e-6) * .5 + .5
    out = {}
    for k, a in (('bc', bc), ('orm', orm), ('nm', nm)):
        out[k] = os.path.join(folder, f'spar_{k}.png')
        bake.save_png(out[k], bake.pushpull(a, maps[k][1]), k == 'bc')
    return out


# Dents: a smooth field in rest space (glTF axes), evaluated by pack.mjs on every
# vertex of the named meshes. c centre, r radius, push direction and depth, crease count.
DENTS = dict(
    dent_head=dict(c=(.150, 1.200, .100), r=.108, push=(-.62, -.58, -.38), depth=.050, creases=5, meshes=('head',)),
    dent_chest=dict(c=(.215, .690, .055), r=.125, push=(-1, -.10, -.12), depth=.058, creases=6, meshes=('chest_plate', 'bolt', 'body', 'wound_chest_plate')),
    dent_belly=dict(c=(.250, .545, -.020), r=.122, push=(-1, .06, .08), depth=.064, creases=5, meshes=('chest_plate', 'body', 'wound_chest_plate')))


def sidecar(path, objs, P_):
    import json
    C = lambda v: [round(float(v[0]), 4), round(float(v[2]), 4), round(-float(v[1]), 4)]
    parts_ = {}
    for n, o in objs.items():
        if n.startswith('wound_') or n in ('eye_L', 'eye_R', 'face', 'body'):
            continue
        v = np.concatenate([p.v for p in P_ if p.mod == n])
        lo, hi_ = v.min(0), v.max(0)
        g = {'arm': ['arm', 'fore', 'hand'], 'leg': ['thigh', 'shin', 'foot']}.get(n[:3])
        parts_[n] = dict(mesh='spar_' + n, bones=[f'{b}_{n[-1]}' for b in g] if g else {'antenna': ['antenna'], 'head': ['head', 'antenna']}.get(n, ['chest']),
                         with_=dict(head=['spar_eye_L', 'spar_eye_R', 'spar_face', 'spar_antenna']).get(n, []), wound=f'spar_wound_{n}' if 'wound_' + n in objs else None,
                         centre=C((lo + hi_) / 2), half=[round(float(q), 4) for q in ((hi_ - lo) / 2)[[0, 2, 1]]])
    d = dict(version=1, name='spar', height=round(float(max(p.v[:, 2].max() for p in P_ if p.mod == 'head')), 3), height_with_antenna=round(float(max(p.v[:, 2].max() for p in P_)), 3),
             axes='glTF: +X front, +Y up, -Z its left. Every joint rests with identity rotation.', bones=[dict(name=n, parent=p, head=C(h)) for n, p, h in BONES],
             parts=parts_, dents=DENTS, triangles={n: sum(len(p.t) for p in P_ if p.mod == n) for n in objs})
    d['total_triangles'] = sum(d['triangles'].values())
    s = json.dumps(d, indent=1).replace('"with_"', '"with"')
    open(path, 'w').write(s)
    print('SIDECAR', d['total_triangles'], 'triangles', d['triangles'], flush=True)


def main(size=2048, high=True, samples=3):
    t = time.time()
    log = lambda *a: print(f'[{time.time() - t:6.1f}s]', *a, flush=True)
    out = os.path.join(HERE, 'export')
    tex = os.path.join(out, 'textures')
    os.makedirs(tex, exist_ok=True)
    reset()
    R.cycles(samples)
    MT.palette('spar', **PALETTE)
    arm = armature()
    with quality('game', **GAME):
        r = build()
    P_ = [Part(i) if i[0].f else None for i in r.items]
    base = [p for p in P_ if p and p.side != 'R']
    own = [p for p in base if p.mat not in LOOSE]
    log('built', sum(len(p.t) for p in P_ if p), 'triangles in', len(own), 'parts of their own')
    unwrap(own, size)
    P_ = [P_[p.twin].mirrored(p) if p and p.side == 'R' else p for p in P_]
    log('unwrapped')
    maps = None
    if high:
        with quality('high'):
            rh = build()
        H = [Part(i, False) for i in rh.items if i[0].f and i[4] != 'R' and i[1] not in LOOSE]
        log('high', sum(len(h.n) for h in H), 'polygons')
        H = match(own, H)
        maps = bake_maps(own, H, size, samples, log)
    mats = live(tex)
    for k in ('hot', 'light'):
        mats[k] = MT.get(k)
    objs = objects([p for p in P_ if p], arm, mats)
    if high:
        a = bake.textured('spar', 'a', compose(maps, contact(objs, size // 2, log), tex))
    else:
        a = bpy.data.materials.new('spar_a')
    for o in objs.values():
        me = o.data
        old = [m.name for m in me.materials]
        keep = [m for m in me.materials if m.name.removeprefix('spar_') in LOOSE]
        mi = np.empty(len(me.polygons), 'i')
        me.polygons.foreach_get('material_index', mi)
        new = ([a] if len(keep) < len(old) else []) + keep
        mp = np.array([new.index(m) if m in keep else 0 for m in me.materials])
        me.materials.clear()
        for m in new:
            me.materials.append(m)
        me.polygons.foreach_set('material_index', mp[mi].astype('i'))
        me.update()
        o.hide_render = False
    for k in ('hot', 'light'):
        MT.flatten(mats[k])
        mats[k].name = 'spar_' + k
    expression(mats, 'hopeful')
    export.robot(os.path.join(out, 'raw.glb'), arm, list(objs.values()))
    sidecar(os.path.join(out, 'sparring.json'), objs, [p for p in P_ if p])
    log('exported')


if __name__ == '__main__':
    a = args()
    if a[0] == 'preview':
        preview(a[1:])
    elif a[0] == 'count':                       # triangles per item of the game mesh, biggest first
        with quality('game', **GAME):
            L = [(i[0].tris, i[3], i[1], [round(float(x), 2) for x in (i[0].v.min(0) + i[0].v.max(0)) / 2]) for i in build().items if i[4] != 'R']
        print(sum(q[0] for q in L), *sorted(L, key=lambda q: -q[0])[:70], sep='\n')
    else:
        main(int(a[1]) if len(a) > 1 and a[1].isdigit() else 2048, 'nobake' not in a)
