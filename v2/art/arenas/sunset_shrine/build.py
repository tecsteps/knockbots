"""Sunset Shrine in Blender: geometry (site_.py), materials (maps.py made the pictures), bake, export.

    v2/tools/blender.sh v2/art/arenas/sunset_shrine/build.py WORK_DIR [draft|nobake]

Expects WORK_DIR/textures from maps.py. Afterwards life.py gives every piece its movement. See README.md.
"""
import json, math, os, sys
import bpy, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '../neon'), os.path.join(HERE, '../../../engine/tools/bake')]
import site_ as site, skylight                       # noqa: E402
from arena import Arena, B, save_exr                  # noqa: E402
from mesh import Mesh, tris                           # noqa: E402
argv = sys.argv[sys.argv.index('--') + 1:]; OUT, DRAFT, NOBAKE, NAME = argv[0], 'draft' in argv, 'nobake' in argv, 'sunset_shrine'; T = os.path.join(OUT, 'textures')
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
    if emit: b.inputs['Emission Color'].default_value, b.inputs['Emission Strength'].default_value = (*emit, 1), power
    m.use_backface_culling = not double
    for k, v in extras.items(): m['kb_' + k] = v
    return m


AIR = dict(alpha='blend', double=True, unlit=1, no_mirror=1); FLAT = dict(alpha='mask', double=True, leaf=1, no_shadow=1)
M = dict(
    hull=material('hull', 'iron', tex=512),    paving=material('paving', 'paving', planar=1, detail_layer=4, detail_scale=11.0, detail_strength=.18, tex=2048), crag=material('crag', 'cliff', detail_layer=4, detail_scale=13.0, detail_strength=.5, no_mirror=1, tex=512), rock=material('rock', 'rock', detail_layer=4, detail_scale=6.0, detail_strength=.5, tex=1024),
    vermil=material('vermil', 'vermil', detail_layer=2, detail_scale=5.0, detail_strength=.2, tex=1024), iron=material('iron', 'iron', detail_layer=0, detail_scale=5.0, detail_strength=.3, tex=512), timber=material('timber', 'timber', tex=1024), bark=material('bark', 'bark', tex=512),
    ground=material('ground', 'ground', tex=512), roof=material('roof', 'roof', tex=512), dark=material('dark', color=(.030, .026, .028), rough=.55), straw=material('straw', color=(.42, .30, .15), rough=.85),
    cloth=material('cloth', 'cloth', rough=.85, **{**FLAT, 'leaf': .45}, tex=1024), paper=material('paper', 'cloth', rough=.8, glow=2.2, alpha='mask', double=True, no_shadow=1, tex=512), boatlamp=material('boatlamp', color=(.3, .2, .1), emit=(1.0, .36, .07), power=3.4, no_shadow=1),
    leaves=material('leaves', 'leaves', rough=.55, **{**FLAT, 'leaf': 1.0}, tex=1024), conifer=material('conifer', 'conifer', rough=.8, **{**FLAT, 'leaf': .6}, no_mirror=1, tex=1024), canopy=material('canopy', 'canopy', rough=.95, no_mirror=1, tex=512),
    lamp=material('lamp', color=(.3, .2, .1), emit=(1.0, .52, .17), power=9.0, no_shadow=1), eye=material('eye', color=(.02, .02, .02), rough=.25, emit=(1.0, .60, .24), power=5.0, no_shadow=1),
    sky=material('sky', 'sky', glow=skylight.PEAK, double=True, unlit=1, sky=1, tex=512), clouds=material('clouds', 'clouds', glow=.75, drift=1, sky=1, **AIR, tex=2048), mist=material('mist', 'mist', color=(1, 1, 1), **AIR, tex=256), shaft=material('shaft', 'shaft', shaft=1, double=True, alpha='blend', tex=256),
    halo=material('halo', 'mist', shaft=1, double=True, alpha='blend', tex=256), lake=material('lake', color=(.016, .030, .036), rough=.10, lake=1, no_mirror=1, no_shadow=1, alpha=None))
m = Mesh(dict(paving=9, rock=3, vermil=3, iron=2, timber=2, bark=1.2, ground=3, roof=2, cloth=1, straw=1, dark=1, canopy=60, hull=7)); site.everything(m)

# ---- the picture in the lake is real geometry under it: everything far away once more, upside down
def mirrored(group, into):      # nothing of the real one reaches below the water, nothing of the other above it
    still = not group.startswith('move')
    if still:
        for items in m.groups[group].values():
            for k, (V, F, uv) in enumerate(items): keep = [q for q, f in enumerate(F) if max(V[c][1] for c in f) > site.WY]; items[k] = ([type(v)((v[0], max(v[1], site.WY - .03), v[2])) for v in V], [F[q] for q in keep], [uv[q] for q in keep] if uv else None)
    for mat, items in m.groups[group].items():
        for V, F, uv in list(items): m.groups.setdefault(into, {}).setdefault(mat, []).append(([type(v)((v[0], 2 * site.WY - v[1] - (.06 if still else 0), v[2])) for v in V], [tuple(f[::-1]) for f in F], [q[::-1] if q else None for q in uv] if uv else None))
for g in ('land', 'wood', 'giants', 'pier', 'gate', 'under'): mirrored(g, 'far')
m.groups.pop('under')
for g in [g for g in list(m.groups) if g.startswith(('move_walk',))]: mirrored(g, 'down_' + g[5:])
def join(into, names):
    for n in names:
        for mat, items in m.groups.pop(n, {}).items(): m.groups.setdefault(into, {}).setdefault(mat, []).extend(items)
join('far', ['land', 'hill', 'wood', 'wood2', 'giants', 'pier']); join('static', ['near', 'gate', 'tree0', 'tree1', 'tree2']); join('air', ['sky', 'below'])
objs = {}
for g in list(m.groups):
    o = m.build(g, M, f'{NAME}_{g}', 0 if g in ('air', 'mist', 'lake', 'lamp_shaft') or g.startswith(('leaf', 'cloth')) else 42); o['kb_module'] = g; objs[g] = o
print('triangles', sum(tris(o) for o in objs.values())); json.dump({g: tris(o) for g, o in objs.items()}, open(f'{OUT}/count.json', 'w'), indent=0)

# ------------------------------------------------------------------ light
FX0, FX1, FZ0, FZ1 = -14.2, 15.5, site.EDGE + .5, 10.0      # the floor lies in its map as it lies in the world, so the engine can look up any place


class Shrine(Arena):
    def _unwrap(self, obs, margin, weight):
        if obs[0] is not objs['floor']: return super()._unwrap(obs, margin, weight)
        me = obs[0].data; co = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); li = np.empty(len(me.loops), 'i4'); me.loops.foreach_get('vertex_index', li)
        me.uv_layers['lm'].data.foreach_set('uv', np.stack([(co[li, 0] - FX0) / (FX1 - FX0), 1 - (-co[li, 1] - FZ0) / (FZ1 - FZ0)], -1).astype('f4').ravel())      # Blender: y = -z

    def _denoise(self, a):      # bounced light is soft: half the size is enough, the sharp part is in the key masks
        a = super()._denoise(a); n = a.shape[0] // 2; return a.reshape(n, 2, n, 2, 3).mean((1, 3)) * np.array((1.34, 1.24, 1.14), 'f4')      # and a little more of it than the sky alone gives: shade must not swallow a robot

    def _bake(self, obs, size, spp, passes, margin=0):      # shade of the leaves on the floor is kept apart: it moves
        off = [objs[g] for g in objs if g.startswith('leaf')] if passes == {'DIRECT'} and obs[0] is objs['floor'] or passes == {'INDIRECT'} else []      # and no coloured blotches from leaves in the bounced light
        for o in off: o.hide_render = True
        a = super()._bake(obs, size, spp, passes, margin)
        for o in off: o.hide_render = False
        return a

    def leaves(self, size, spp):
        hide = [o for g, o in objs.items() if not g.startswith('leaf') and g != 'floor' and not o.hide_render]; self._others(False); objs['floor'].data.uv_layers['lm'].active = True
        for o in hide: o.hide_render = True
        lit = Arena._bake(self, [objs['floor']], size, spp, {'DIRECT'}, 0).mean(-1); self.keylight.data.use_shadow = False; free = Arena._bake(self, [objs['floor']], size, 16, {'DIRECT'}, 0).mean(-1); self.keylight.data.use_shadow = True; self._others(True)
        for o in hide: o.hide_render = False
        objs['floor'].data.uv_layers[0].active = True; v = np.where(free > 1e-5, np.clip(lit / np.maximum(free, 1e-5), 0, 1), 1); import tex; f = f'{self.name}_key2.png'; tex.image(os.path.join(self.out, f), np.repeat(v[..., None], 3, -1)); self.d['keymasks'].append(f); self.log('leaf shade, mean', v.mean())


A = Shrine(OUT, NAME, 24 if DRAFT else 256); D, W = 1200.0, 26.0; SUNLIGHT = np.array((1.0, .55, .245)) * 6.6
A.key(site.SUN * D, (0, 0, 0), W, W, SUNLIGHT * math.pi / (W / D) ** 2); A.rim((-7.2, 4.4, 2.4), (0, 1.3, 0), 7.0, 3.6, (78, 67, 53))      # from the side and high: it models a robot in the shade instead of washing it flat
w = bpy.data.worlds.new('sky'); bpy.context.scene.world = w; w.use_nodes = True; f = f'{OUT}/world.exr'; save_exr(f, skylight.equirect()); n = w.node_tree.nodes; e = n.new('ShaderNodeTexEnvironment'); e.image = bpy.data.images.load(f); e.image.colorspace_settings.name = 'Non-Color'
c = n.new('ShaderNodeTexCoord'); r = n.new('ShaderNodeMapping'); w.node_tree.links.new(c.outputs['Generated'], r.inputs[0]); w.node_tree.links.new(r.outputs[0], e.inputs[0]); r.inputs['Rotation'].default_value = (0, 0, -math.pi / 2); w.node_tree.links.new(e.outputs[0], n['Background'].inputs[0])
flat = [objs[g] for g in objs if g in ('air', 'mist', 'lake', 'lamp_shaft') or g.startswith(('live', 'move', 'down', 'eye', 'lamp'))]      # what moves or only glows takes no part in the bake
for o in flat: o.hide_render = True
for mt in ('paper', 'lamp', 'eye', 'boatlamp'): pass
if not NOBAKE:
    A.calibrate(); size = 1024 if DRAFT else 2048; A.lightmaps([[objs['floor']], [objs['static']]], size=size, weight={}); A.leaves(size, 32 if DRAFT else 256)
    lo, hi, dim = (-16, .2, -9), (17, 6.2, 11), (12, 4, 9) if DRAFT else (23, 5, 14); A.probes(lo, hi, dim, 32 if DRAFT else 384); f = f'{OUT}/{NAME}_sh.bin'; site.fill(np.fromfile(f, '<f4')).tofile(f)
for g in ('air', 'lake'): objs[g].hide_render = False
if not NOBAKE:      # the dome is seen in the reflections, the sun is not: it is the key light
    for k, x in enumerate((0,) if DRAFT else (0,)): A.reflection((x, 1.4, 0), (-700, -300, -700), (700, 400, 700), 2.0, 512 if DRAFT else 1024, 48 if DRAFT else 256)
for o in objs.values(): o.hide_render = False
A.finish(list(objs.values()), fog=dict(color=[.17, .135, .215], density=.0021, height=-4.0, falloff=.018), size=256, points=[dict(pos=[-4.25, 1.75, -5.45], radius=5.5, color=[2.6, 1.25, .38]), dict(pos=[4.55, 1.75, -5.55], radius=5.5, color=[2.6, 1.25, .38])] + [dict(pos=[x, 3.9, -5.4], radius=10, color=[9.5, 5.7, 2.4]) for x in (-5.2, 5.2)],
         grade=dict(exposure=1.0, contrast=1.14, saturation=1.10, vignette=.24, bloom=.055, bloomRadius=.8, sharpen=.22))
