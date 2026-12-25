"""Earthrise in Blender: geometry (moon.py), materials (maps.py made the pictures), bake, export.

    v2/tools/blender.sh v2/art/arenas/earthrise/build.py WORK_DIR [draft|nobake]

Expects WORK_DIR/textures from maps.py. Afterwards life.py gives every piece its movement. See README.md.
"""
import json, math, os, sys
import bpy, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '../neon'), os.path.join(HERE, '../../../engine/tools/bake')]
import moon                                           # noqa: E402
from arena import Arena, B, AREA_POWER                            # noqa: E402
from mesh import Mesh, tris                           # noqa: E402
argv = sys.argv[sys.argv.index('--') + 1:]; OUT, DRAFT, NOBAKE, NAME = argv[0], 'draft' in argv, 'nobake' in argv, 'earthrise'; T = os.path.join(OUT, 'textures')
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


CARD = dict(shaft=1, double=True, alpha='blend'); OVER = dict(alpha='blend', double=True, unlit=1, sky=1, no_mirror=1, no_shadow=1); G = dict(no_shadow=1)
M = dict(
    floor=material('floor', 'floor', planar=1, tex=2048), apron=material('apron', 'apron', planar=1, tex=512), regolith=material('regolith', 'regolith', tex=1024), track=material('track', 'track', no_mirror=1, alpha='mask', tex=512), soles=material('soles', 'soles', no_mirror=1, alpha='mask', tex=512), mli=material('mli', 'mli', tex=512), dusty=material('dusty', 'dusty', tex=512), cuff=material('cuff', 'cuff', no_mirror=1, tex=256), strap=material('strap', 'strap', no_mirror=1, tex=256), hull=material('hull', 'hull', tex=512, detail_layer=2, detail_scale=6.0, detail_strength=.15), foil=material('foil', 'foil', tex=512), gear=material('gear', 'gear', tex=512), pad=material('pad', 'pad', tex=512), hazard=material('hazard', 'hazard', tex=512), label=material('label', 'label', tex=512), mark=material('mark', 'mark', no_mirror=1, tex=512), solar=material('solar', 'solar', tex=512),
    glass=material('glass', color=(.006, .007, .010), rough=.10), visor=material('visor', color=(.80, .46, .13), rough=.09, metal=1.0), steel=material('steel', color=(.52, .52, .53), rough=.30, metal=1.0), cable=material('cable', no_mirror=1, color=(.030, .031, .034), rough=.55), red_a=material('red_a', no_mirror=1, color=(.45, .03, .02), rough=.32, metal=.8), blue_a=material('blue_a', no_mirror=1, color=(.03, .10, .42), rough=.32, metal=.8), leaf=material('leaf', 'leaf', no_mirror=1, alpha='mask', tex=512, double=True),
    earth=material('earth', 'earth', glow=1.05, unlit=1, sky=1, tex=2048, **G), cloud=material('cloud', 'cloud', tex=2048, **OVER), cshade=material('cshade', 'cshade', tex=512, **OVER), dusk=material('dusk', 'dusk', tex=1024, **OVER), pane=material('pane', color=(.10, .14, .18), alpha='const', **{k: v for k, v in OVER.items() if k not in ('alpha', 'sky')}), city=material('city', 'city', tex=2048, no_mirror=1, **CARD), star=material('star', color=(0, 0, 0), emit=(.80, .90, 1.0), power=.9, unlit=1, sky=1, double=True, **G), shade=material('shade', 'shade', tex=64, **{**OVER, 'sky': 0}),
    amber=material('amber', color=(.12, .06, .01), emit=(1.0, .46, .07), power=3.4, **G), bulb=material('bulb', color=(.2, .2, .2), emit=(.92, .97, 1.0), power=6.0, **G), cosy=material('cosy', color=(.2, .15, .1), emit=(1.0, .66, .32), power=2.2, **G), lens=material('lens', 'lens', glow=5.0, tex=256, **G), grow=material('grow', color=(.2, .2, .2), emit=(1.0, .80, .86), power=3.0, **G), red=material('red', color=(.1, .01, .01), emit=(1.0, .06, .03), power=4.0, **G), screen=material('screen', 'screen', glow=1.2, tex=256, **G),
    halo=material('halo', 'halo', tex=256, **CARD), grain=material('grain', 'grain', tex=64, no_mirror=1, **CARD), jet=material('jet', 'jet', tex=256, no_mirror=1, **CARD))
GLOW = {'earth', 'cloud', 'cshade', 'pane', 'dusk', 'city', 'star', 'shade', 'amber', 'bulb', 'cosy', 'lens', 'grow', 'red', 'screen', 'halo', 'grain', 'jet'}
class Tiles(dict): __missing__ = lambda s, k: 1
m = Mesh(Tiles(floor=12, apron=12, regolith=11, hull=4, foil=1.5, gear=2, pad=1.2, mli=1.2, dusty=1.2, cuff=1, strap=.25, leaf=.3, hazard=1.2)); moon.everything(m)
for g in list(m.groups):      # what glows leaves the lit body it sits on: it has no lightmap
    if g.startswith('live@'): continue
    lit = {k: v for k, v in m.groups[g].items() if k not in GLOW}; glow = {k: v for k, v in m.groups[g].items() if k in GLOW}
    if lit and glow: m.groups[g] = lit; m.groups[g + '#glow'] = glow
objs = {}
for g in list(m.groups):
    if not m.groups[g]: continue
    o = m.build(g, M, f'{NAME}_{len(objs)}', 0 if m.groups[g].keys() <= {'grain', 'star', 'earth', 'cloud', 'cshade', 'city', 'dusk', 'shade'} else 40); o['kb_module'] = g; objs[g] = o
PEOPLE = tuple('node:' + n for n in ('thrower', 'digger', 'judge', 'legs', 'mark', 'walk', 'spade', 'wrench'))      # they turn towards and away from the sun: lit live, no lightmap
glowing = [g for g in objs if set(m.groups[g]) <= GLOW]; lit = [g for g in objs if g not in glowing and g not in ('floor', 'ground', 'ground2', 'bank') and not g.startswith(PEOPLE)]
print('triangles', sum(tris(o) for o in objs.values())); json.dump([[[round(float(x), 2), round(float(moon.height(x, z)), 3), z] for x in np.linspace(x0, x1, 27)] for x0, z, x1 in moon.WALK], open(f'{OUT}/ways.json', 'w')); json.dump({g: tris(o) for g, o in objs.items()}, open(f'{OUT}/count.json', 'w'), indent=0)


class Moon(Arena):
    tint = np.array((1.0, 1.0, 1.0), 'f4')

    def _unwrap(self, obs, margin, weight): super()._unwrap(obs, margin * (1 if obs[0] is objs['floor'] else .45), weight)

    def _bake(self, obs, size, spp, passes, margin=0):
        a = super()._bake(obs, size, spp, passes, margin)      # the free light of a face that looks away from the sun is 0: such faces count as dark, or bumps on them would catch the sun through the hill
        return np.where(a > 1e-4, a, 1e3) if not self.keylight.data.use_shadow else a

    def _denoise(self, a): a = super()._denoise(a); n = a.shape[0] // 2; return a.reshape(n, 2, n, 2, 3).mean((1, 3))

    def lamp(self, name, c, pos, watt, r=.3):
        l = bpy.data.lights.new(name, 'POINT'); l.color, l.energy, l.shadow_soft_size = c, watt, r; o = bpy.data.objects.new(name, l); o.location = B(pos); bpy.context.collection.objects.link(o); o.visible_camera = o.visible_glossy = False; return o

    def shares(self, size, spp, lo, hi, dim, pspp):
        """What the two colours of the Earth and the airlock add, one colour channel each: life.py packs it."""
        self._others(False); self.keylight.hide_render = True; keep = [(o, tuple(o.data.color)) for q in FIRES.values() for o in q[1]]
        for i, (c, ls) in enumerate(FIRES.values()):
            for o in ls: o.hide_render = False; o.data.color = [float(i == k) for k in range(3)]
        for k, obs in enumerate(self.layers[:2]):
            for o in obs: o.data.uv_layers['lm'].active = True
            a = Arena._bake(self, obs, size, spp, {'DIRECT', 'INDIRECT'}, 12); np.save(f'{OUT}/share{k}.npy', Arena._denoise(self, a).astype('f4')); self.log('share', k, a.mean((0, 1)))
            for o in obs: o.data.uv_layers[0].active = True
        others, self._others = self._others, lambda on: None; light, self._light = self._light, lambda obs, s_, n, margin=0: Arena._bake(self, obs, s_, n, {'DIRECT', 'INDIRECT'}, margin); keepp = self.d['probes']; os.rename(f'{OUT}/{NAME}_sh.bin', f'{OUT}/base_sh.bin')
        self.probes(lo, hi, dim, pspp); os.replace(f'{OUT}/{NAME}_sh.bin', f'{OUT}/share_sh.bin'); os.rename(f'{OUT}/base_sh.bin', f'{OUT}/{NAME}_sh.bin'); self.d['probes'] = keepp; self._others, self._light = others, light
        for o, c in keep: o.data.color = c
        self.keylight.hide_render = False; self._others(True)


# ------------------------------------------------------------------ light
# One hard sun from the left, half a degree wide; the Earth as the great soft light from behind, in two colours that take turns; nothing else.
A = Moon(OUT, NAME, 24 if DRAFT else 256); SUN = np.array((-.86, .43, .26)); SUN = SUN / np.linalg.norm(SUN); D, W = 900.0, 8.0
A.key(SUN * D, (0, 0, 0), W, W, np.array((1.05, .985, .90)) * 5.6 * math.pi / (W / D) ** 2); A.rim((.8, 3.3, -5.8), (0, 1.15, 0), 5.0, 3.0, (9, 23, 48))
DEEP, PALE, WARM = (.13, .36, 1.0), (.42, .80, 1.0), (1.0, .60, .26)


def shine(name, c, pos, target, size, e):
    """Area light that gives irradiance e at the target."""
    p, t = B(pos), B(target); d = math.dist(p, t); l = bpy.data.lights.new(name, 'AREA'); l.shape, l.size, l.color, l.energy = 'DISK', size, c, e / (math.pi * (size / 2) ** 2 / d ** 2) * size ** 2 * math.pi / 4 * AREA_POWER
    o = bpy.data.objects.new(name, l); o.location = p; from mathutils import Vector; o.rotation_euler = (Vector(p) - Vector(t)).to_track_quat('Z', 'Y').to_euler(); bpy.context.collection.objects.link(o); o.visible_camera = o.visible_glossy = False; return o


FIRES = dict(tide0=(DEEP, [shine('deep', DEEP, (-30, 48, -230), (0, 0, -20), 70, 1.25)]), tide1=(PALE, [shine('pale', PALE, (45, 60, -220), (0, 0, -20), 70, .85)]), lock=(WARM, [A.lamp('lock', WARM, (18.6, moon.HY + 1.8, -81.6), 700, .7)]))
A.lamp('hall0', (1.0, .95, .88), (-5, 6.5, 11.5), 150, .8); A.lamp('hall1', (1.0, .95, .88), (5, 6.5, 11.5), 150, .8); A.lamp('dome', (1.0, .82, .88), (11.0, moon.HY + 3.0, -67), 420, .8)
w = bpy.data.worlds.new('sky'); bpy.context.scene.world = w; w.use_nodes = True; n = w.node_tree.nodes['Background']; n.inputs[0].default_value, n.inputs[1].default_value = (.40, .62, 1.0, 1), .012
flat = [objs[g] for g in objs if g.startswith(PEOPLE) or g in glowing]
for o in flat: o.hide_render = True
MOVE = ('node:rover', 'node:wheel', 'node:pod', 'node:cargo', 'node:ferry', 'node:fore')      # their shadows do not stay behind when they go
for g in objs:
    if g.startswith(MOVE): objs[g].visible_shadow = objs[g].visible_diffuse = False
def shadow_only(name, X, Z, top, foot):
    k = len(X); q = bpy.data.meshes.new(name); q.from_pydata([B((x, foot, z)) for x, z in zip(X, Z)] + [B((x, float(y), z)) for x, y, z in zip(X, top, Z)], [], [(i, i + 1, k + i + 1, k + i) for i in range(k - 1)])
    o = bpy.data.objects.new(name, q); bpy.context.collection.objects.link(o); o.visible_camera = o.visible_diffuse = o.visible_glossy = False


zs = np.arange(-70, -12, .25); shadow_only('far_rim', np.full(len(zs), moon.FAR), zs, moon.rim_top(zs), -60); X, Z, Y = moon.fence(); shadow_only('fence', X, Z, Y, moon.HY - 2)
if not NOBAKE:
    A.calibrate(); size = 1024 if DRAFT else 2048; A.lightmaps([[objs['floor']], [objs[g] for g in lit], [objs['ground'], objs['ground2'], objs['bank']]], size=size, weight={**{objs[g].name: 1.7 for g in lit if g.startswith('node:') and 'ferry' not in g}, objs['ground'].name: 2.2, objs['ground2'].name: .5, objs['bank'].name: 3.4})
    P = ((-15, .1, -5.8), (15, 5.4, 8.4), (11, 4, 8) if DRAFT else (17, 5, 12)); A.probes(*P, 32 if DRAFT else 384); A.shares(size, 16 if DRAFT else 128, *P, 32 if DRAFT else 256)
    for g in objs:
        if g in glowing and not any(q in g for q in ('puff', 'flame', 'wheels', 'thud', 'blast', 'shade', 'city', 'dusk#')): objs[g].hide_render = False
    A.reflection((0, 1.5, 0), (-17, -6.5, -48), (17, 24, 12.8), 2.0, 512 if DRAFT else 1024, 48 if DRAFT else 256)
for o in objs.values(): o.hide_render = False
A.finish(list(objs.values()), size=256,
         points=[dict(pos=[-3.5, 3.4, -9.0], radius=16, color=[4, 11, 30]), dict(pos=[4.5, 3.6, -9.0], radius=16, color=[9, 17, 21]), dict(pos=[-1.8, 4, -53], radius=9, color=[10, 22, 40])],
         grade=dict(exposure=1.0, contrast=1.10, saturation=1.05, vignette=.22, bloom=.05, bloomRadius=.7, sharpen=.24))
