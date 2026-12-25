"""Lost Circuit in Blender: geometry (jungle.py, sleeper.py), materials (maps.py made the pictures), bake, export.

    v2/tools/blender.sh v2/art/arenas/lost_circuit/build.py WORK_DIR [draft|nobake]

Expects WORK_DIR/textures from maps.py. Afterwards life.py gives every piece its movement. See README.md.
"""
import json, math, os, sys
import bpy, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '../neon'), os.path.join(HERE, '../../../engine/tools/bake')]
import jungle, skylight, sleeper                                           # noqa: E402
from arena import Arena, B, save_exr                            # noqa: E402
from mesh import Mesh, tris                           # noqa: E402
argv = sys.argv[sys.argv.index('--') + 1:]; OUT, DRAFT, NOBAKE, NAME = argv[0], 'draft' in argv, 'nobake' in argv, 'lost_circuit'; T = os.path.join(OUT, 'textures')
bpy.ops.wm.read_factory_settings(use_empty=True)


def material(name, pic=None, color=(.8, .8, .8), rough=.7, metal=0.0, emit=None, power=0.0, alpha=None, double=False, glow=0.0, **extras):
    m = bpy.data.materials.new(f'{NAME}_{name}'); m.use_nodes = True; t, b = m.node_tree, m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value, b.inputs['Roughness'].default_value, b.inputs['Metallic'].default_value = (*color, 1), rough, metal
    def im(k, srgb=False):
        n = t.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(f'{T}/{pic}_{k}.png', check_existing=True); n.image.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'; return n
    if pic:
        c = im('bc', True)
        if not (glow and not alpha): t.links.new(c.outputs[0], b.inputs['Base Color'])
        else: b.inputs['Base Color'].default_value = (0, 0, 0, 1)
        if glow: t.links.new(c.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = glow
        if alpha == 'mask': q = t.nodes.new('ShaderNodeMath'); q.operation, q.inputs[1].default_value = 'GREATER_THAN', .42; t.links.new(c.outputs[1], q.inputs[0]); t.links.new(q.outputs[0], b.inputs['Alpha'])
        elif alpha: t.links.new(c.outputs[1], b.inputs['Alpha']); m.surface_render_method = 'BLENDED'
        if os.path.exists(f'{T}/{pic}_orm.png'):
            s = t.nodes.new('ShaderNodeSeparateColor'); t.links.new(im('orm').outputs[0], s.inputs[0]); t.links.new(s.outputs[1], b.inputs['Roughness']); t.links.new(s.outputs[2], b.inputs['Metallic']); n = t.nodes.new('ShaderNodeNormalMap'); t.links.new(im('nm').outputs[0], n.inputs['Color']); t.links.new(n.outputs[0], b.inputs['Normal'])
            g = bpy.data.node_groups.get('glTF Material Output') or bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree')
            if not g.interface.items_tree: g.interface.new_socket('Occlusion', in_out='INPUT', socket_type='NodeSocketFloat')
            o = t.nodes.new('ShaderNodeGroup'); o.node_tree = g; t.links.new(s.outputs[0], o.inputs[0])
    if alpha == 'const': b.inputs['Alpha'].default_value = .10; m.surface_render_method = 'BLENDED'
    if emit: b.inputs['Emission Color'].default_value, b.inputs['Emission Strength'].default_value = (*emit, 1), power
    m.use_backface_culling = not double
    for k, v in extras.items(): m['kb_' + k] = v
    return m


AIR = dict(alpha='blend', double=True, unlit=1, no_mirror=1, no_shadow=1); FLAT = dict(alpha='mask', double=True, no_shadow=1)
M = dict(
    slabs=material('slabs', 'slabs', planar=1, tex=2048), stone=material('stone', 'stone', tex=1024), bronze=material('bronze', 'bronze', tex=512), bark=material('bark', 'bark', tex=1024), cliff=material('cliff', 'cliff', tex=1024), paint=material('paint', 'paint', rough=.55, tex=512), grove=material('grove', 'grove', rough=.9, leaf=1.0, no_mirror=1, tex=2048, **FLAT),
    air=material('air', 'air', tex=512, glow=1.3, **AIR), shaft=material('shaft', 'shaft', rough=1, tex=256, shaft=1, double=True, alpha='blend', no_mirror=1, no_shadow=1),
    leaves=material('leaves', 'leaves', rough=.78, leaf=1.0, tex=1024, **FLAT), canopy=material('canopy', 'canopy', rough=.95, no_mirror=1, tex=1024), eye=material('eye', 'eye', glow=1.0, no_shadow=1, tex=256),
    sky=material('sky', 'sky', glow=skylight.PEAK, double=True, unlit=1, sky=1, tex=1024), lake=material('lake', color=(.020, .045, .034), rough=.10, lake=1, no_mirror=1, no_shadow=1))
class Tiles(dict): __missing__ = lambda s, k: 1
m = Mesh(Tiles(slabs=9.6, stone=8, bronze=3, bark=2.4, cliff=9)); Z_ = np.load(f'{OUT}/sleeper.npz'); tops = []
for part, nd in (('torso', 'still'), ('limbs', 'still'), ('hips', 'still'), ('head', 'head')):      # where rain and seeds stay lying
    V, F = Z_[part + '|V'], Z_[part + '|F']; N = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]]); C = V[F].mean(1); ny = N[:, 1] / (np.linalg.norm(N, axis=1) + 1e-9); k = np.nonzero(ny > (.86 if nd == 'still' else .93))[0]; k = np.random.default_rng(1).permutation(k)[:900 if nd == 'still' else 120]; tops += [(*map(float, C[i]), nd) for i in k]
jungle.everything(m, tops)


# ---- the picture in the lake is real geometry under it: what is far away once more, upside down
def mirrored(group, into):
    for mat, items in m.groups[group].items():
        for V, F, uv in list(items):
            keep = [q for q, f in enumerate(F) if max(V[c][1] for c in f) > jungle.WY and min(V[c][1] for c in f) < jungle.WY + 55 and max(V[c][2] for c in f) > -250]; m.groups.setdefault(into, {}).setdefault(mat, []).append(([type(v)((v[0], 2 * jungle.WY - max(v[1], jungle.WY - .03) - .06, v[2])) for v in V], [tuple(F[q][::-1]) for q in keep], [uv[q][::-1] for q in keep]))
for g in ('land', 'grove'): mirrored(g, 'below')
objs = {}
for g in list(m.groups):
    o = m.build(g, M, f'{NAME}_{g}', 0 if g in ('sky', 'lake', 'grove', 'spray', 'mist', 'wet', 'shaft', 'gobo') or g.startswith(('leaf', 'fall')) else 50); o['kb_module'] = g; objs[g] = o


def solid(name, V, F, mat, ratio, module):
    """A sculpted piece: fewer triangles where it is flat, box projection with v upwards."""
    me = bpy.data.meshes.new(name); me.from_pydata([B(p) for p in V.tolist()], [], F.tolist()); o = bpy.data.objects.new(f'{NAME}_{name}', me); bpy.context.collection.objects.link(o); bpy.context.view_layer.objects.active = o
    if ratio < 1: d = o.modifiers.new('d', 'DECIMATE'); d.ratio = ratio; d.use_collapse_triangulate = True; bpy.ops.object.modifier_apply(modifier='d')
    me = o.data; me.materials.append(M[mat]); n = len(me.vertices); co = np.empty(n * 3, 'f4'); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); fn = np.empty(len(me.polygons) * 3, 'f4'); me.polygons.foreach_get('normal', fn); fn = np.abs(fn.reshape(-1, 3)); li = np.empty(len(me.loops), 'i4'); me.loops.foreach_get('vertex_index', li); ct = np.empty(len(me.polygons), 'i4'); me.polygons.foreach_get('loop_total', ct)
    ax = fn.argmax(1).repeat(ct); p = co[li]; s = m.tiles[mat]; me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.stack([np.where(ax == 0, p[:, 1], p[:, 0]), np.where(ax == 2, p[:, 1], p[:, 2])], 1).astype('f4').ravel() / s); me.shade_smooth(); o['kb_module'] = module; objs[module] = o; return o


NODE = {'head': 'head', 'b_head': 'head', 'b_lid0': 'lid0', 'b_lid1': 'lid1', 'arm1': 'arm1', 'b_arm1': 'arm1', 'arm2': 'arm2', 'b_arm2': 'arm2', 'palm': 'palm', **{f'fing{i}': f'f{i}' for i in range(4)}, **{f'b_fing{i}': f'f{i}' for i in range(4)}}
KEEP = dict(head=.32, torso=.25, limbs=.20, hand0=.24, bed=.08, hips=.21, b_body=.22, b_head=.32, b_lid0=.15, b_lid1=.15)
for k in sorted({q.split('|')[0] for q in Z_.files}): V, F = Z_[k + '|V'], Z_[k + '|F']; o = solid('sleeper_' + k, V, F, 'bronze' if k.startswith('b_') else 'stone', KEEP.get(k, .24), f'node:{NODE[k]}|{k}' if k in NODE else f'still|{k}')
for i, (c, r, u, f) in enumerate(sleeper.eyes()):      # the glass, a flat disc: its depth is painted by light, see maps.eye
    a = np.linspace(0, 2 * math.pi, 25)[:-1]; e = sleeper.ER * 1.12; me = bpy.data.meshes.new('eye'); me.from_pydata([B(c + e * (math.cos(q) * r + math.sin(q) * u)) for q in a], [], [tuple(range(24))]); me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.stack([.5 + .5 * np.cos(a), .5 + .5 * np.sin(a)], 1).astype('f4').ravel()); me.materials.append(M['eye']); o = bpy.data.objects.new(f'{NAME}_eye{i}', me); bpy.context.collection.objects.link(o); o['kb_module'] = f'node:head|eye{i}'; objs[f'node:head|eye{i}'] = o
print('triangles', sum(tris(o) for o in objs.values())); json.dump({g: tris(o) for g, o in objs.items()}, open(f'{OUT}/count.json', 'w'), indent=0)
FX0, FX1, FZ0, FZ1 = -14.0, 14.0, jungle.EDGE, 10.0


class Forest(Arena):
    def _unwrap(self, obs, margin, weight):
        if obs[0] is not objs['floor']: return super()._unwrap(obs, margin * .5, weight)
        me = obs[0].data; co = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); li = np.empty(len(me.loops), 'i4'); me.loops.foreach_get('vertex_index', li)
        me.uv_layers['lm'].data.foreach_set('uv', np.stack([(co[li, 0] - FX0) / (FX1 - FX0), 1 - (-co[li, 1] - FZ0) / (FZ1 - FZ0)], -1).astype('f4').ravel())

    def leaves(self, size):      # the shade of the crowns on the road is painted (shade.py) and kept apart: it moves with the wind
        import tex, shade; f = f'{self.name}_key3.png'; v = shade.floor(size, FX0, FX1, FZ0, FZ1)[::-1]; tex.image(os.path.join(self.out, f), np.repeat(v[..., None], 3, -1)); self.d['keymasks'].append(f); self.log('leaf shade, mean', v.mean())

    def _denoise(self, a): a = super()._denoise(a); n = a.shape[0] // 2; return a.reshape(n, 2, n, 2, 3).mean((1, 3))

    def _bake(self, obs, size, spp, passes, margin=0):
        off = [objs[g] for g in objs if g.startswith('leaf')] if passes == {'INDIRECT'} else []
        for o in off: o.hide_render = True
        a = super()._bake(obs, size, spp, passes, margin)
        for o in off: o.hide_render = False
        return np.where(a > 1e-4, a, 1e3) if not self.keylight.data.use_shadow else a


A = Forest(OUT, NAME, 24 if DRAFT else 256); D, W = 1200.0, 14.0; SUNLIGHT = np.array((1.0, .80, .50)) * 7.4
A.key(skylight.SUN * D, (0, 0, 0), W, W, SUNLIGHT * math.pi / (W / D) ** 2); A.rim((3.6, 3.4, -5.6), (0, 1.15, 0), 6.0, 3.4, (16, 26, 24))
w = bpy.data.worlds.new('sky'); bpy.context.scene.world = w; w.use_nodes = True; f = f'{OUT}/world.exr'; save_exr(f, skylight.equirect()); n = w.node_tree.nodes; e = n.new('ShaderNodeTexEnvironment'); e.image = bpy.data.images.load(f); e.image.colorspace_settings.name = 'Non-Color'
c = n.new('ShaderNodeTexCoord'); r = n.new('ShaderNodeMapping'); w.node_tree.links.new(c.outputs['Generated'], r.inputs[0]); w.node_tree.links.new(r.outputs[0], e.inputs[0]); r.inputs['Rotation'].default_value = (0, 0, -math.pi / 2); w.node_tree.links.new(e.outputs[0], n['Background'].inputs[0])
for g in objs:
    if g in ('sky', 'lake', 'below', 'shadeleaf', 'spray', 'mist', 'wet', 'shaft', 'grove') or g.startswith('fall'): objs[g].hide_render = True
if not NOBAKE:
    free = [objs[g] for g in objs if g.startswith('node:') and not g.startswith('node:head')]; body = [objs[g] for g in objs if g.startswith(('node:', 'still')) and '|eye' not in g and objs[g] not in free]
    for o in free: o.hide_render = True      # arm and lids are lit live: what a bake knows of them is wrong as soon as they move
    A.calibrate(); size = 1024 if DRAFT else 2048
    A.lightmaps([[objs['floor']], [objs['near'], objs['walk']], body], size=size, weight={objs['near'].name: 2.0, **{o.name: 3.0 for g, o in objs.items() if '|head' in g or '|b_head' in g}})
    objs['gobo'].hide_render = True; A.leaves(size)
    A.probes((-14, .1, -5.8), (14, 5.4, 8.4), (11, 4, 8) if DRAFT else (19, 5, 13), 32 if DRAFT else 384); objs['lake'].hide_render = objs['grove'].hide_render = False
    A.reflection((0, 1.5, 0), (-60, -7, -60), (60, 60, 30), 2.0, 512 if DRAFT else 1024, 48 if DRAFT else 256)
bpy.data.objects.remove(objs.pop('shadeleaf')); bpy.data.objects.remove(objs.pop('gobo'))
for o in objs.values(): o.hide_render = False
A.finish(list(objs.values()), fog=dict(color=[.125, .205, .285], density=.0027, height=-4.0, falloff=.016), size=256, grade=dict(exposure=1.0, contrast=1.24, saturation=1.10, vignette=.32, bloom=.045, bloomRadius=.7, sharpen=.22))
