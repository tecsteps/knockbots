"""Ironworks in Blender: geometry (mill.py), materials (maps.py made the pictures), bake, export.

    v2/tools/blender.sh v2/art/arenas/ironworks/build.py WORK_DIR [draft|nobake]

Expects WORK_DIR/textures from maps.py. Afterwards life.py gives every piece its movement. See README.md.
"""
import json, math, os, sys
import bpy, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '../neon'), os.path.join(HERE, '../../../engine/tools/bake')]
import mill                                           # noqa: E402
from arena import Arena, B                            # noqa: E402
from mesh import Mesh, tris                           # noqa: E402
argv = sys.argv[sys.argv.index('--') + 1:]; OUT, DRAFT, NOBAKE, NAME = argv[0], 'draft' in argv, 'nobake' in argv, 'ironworks'; T = os.path.join(OUT, 'textures')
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


AIR = dict(alpha='blend', double=True, unlit=1, no_mirror=1); CARD = dict(shaft=1, double=True, alpha='blend')
M = dict(
    floor=material('floor', 'floor', planar=1, tex=2048), hallfloor=material('hallfloor', 'floor', tex=2048), disc=material('disc', 'disc', planar=1, tex=1024), steel=material('steel', 'steel', tex=1024, detail_layer=2, detail_scale=6.0, detail_strength=.25), cream=material('cream', 'cream', tex=512, detail_layer=2, detail_scale=6.0, detail_strength=.25), worn=material('worn', 'worn', tex=256), scorch=material('scorch', 'scorch', tex=512), iron=material('iron', 'iron', tex=1024), brick=material('brick', 'brick', tex=512), concrete=material('concrete', 'concrete', tex=512), roof=material('roof', 'roof', tex=512, double=True), hazard=material('hazard', 'hazard', tex=512),
    dark=material('dark', color=(.018, .018, .020), rough=.6), rubber=material('rubber', color=(.022, .021, .021), rough=.7),
    window=material('window', 'window', glow=1.0, double=True, unlit=1, no_shadow=1, tex=512), outside=material('outside', 'outside', glow=1.35, double=True, unlit=1, sky=1, tex=1024), heaven=material('heaven', 'heaven', glow=1.7, double=True, unlit=1, sky=1, tex=512),
    stream=material('stream', 'molten', glow=16, no_shadow=1, tex=512), streamrim=material('streamrim', 'molten', glow=5, no_shadow=1, tex=512), drop=material('drop', color=(.02, .02, .02), emit=(1.0, .43, .10), power=6.0, no_shadow=1), cooling=material('cooling', 'slab', glow=.9, no_shadow=1, tex=512), melt=material('melt', 'molten', glow=6, no_shadow=1, tex=512), runner=material('runner', 'molten', glow=2.4, no_shadow=1, tex=512), fire=material('fire', 'slab', glow=6, no_shadow=1, tex=512), slab=material('slab', 'slab', glow=4.4, no_shadow=1, tex=512),
    eye=material('eye', color=(.02, .02, .02), rough=.25, emit=(1.0, .50, .16), power=6.0, no_shadow=1), bulb=material('bulb', color=(.2, .2, .2), emit=(.80, .92, 1.0), power=7.0, no_shadow=1), dial=material('dial', 'dial', glow=.75, no_shadow=1, tex=512), warm=material('warm', color=(.2, .15, .1), emit=(1.0, .62, .26), power=5.0, no_shadow=1), ember=material('ember', color=(.03, .025, .025), emit=(1.0, .36, .07), power=3.2, no_shadow=1), signal=material('signal', color=(.1, .05, .02), emit=(1.0, .46, .08), power=2.6, no_shadow=1),
    halo=material('halo', 'halo', tex=256, **CARD), glare=material('glare', 'glare', tex=256, **CARD), shaft=material('shaft', 'shaft', tex=256, **CARD), dust=material('dust', 'dust', tex=256, **CARD), spark=material('spark', 'spark', tex=64, no_mirror=1, **CARD), mist=material('mist', 'mist', tex=256, **AIR))
GLOW = {'streamrim', 'drop', 'cooling', 'window', 'heaven', 'outside', 'stream', 'melt', 'runner', 'fire', 'slab', 'eye', 'bulb', 'dial', 'warm', 'ember', 'signal', 'halo', 'glare', 'shaft', 'dust', 'spark', 'mist'}
m = Mesh(dict(floor=12, disc=6, steel=4, cream=4, scorch=4, worn=1, iron=2, brick=2.4, concrete=6, roof=3, hazard=1.2, stream=1.6, fire=2, slab=2, melt=2, runner=2, **{k: 1 for k in ('dark', 'rubber', 'window', 'heaven', 'outside', 'eye', 'bulb', 'dial', 'warm', 'ember', 'signal', 'halo', 'glare', 'shaft', 'dust', 'spark', 'mist')})); mill.everything(m)
for g in list(m.groups):      # what glows leaves the lit body it sits on: it has no lightmap
    if g.startswith('live@'): continue
    lit = {k: v for k, v in m.groups[g].items() if k not in GLOW}; glow = {k: v for k, v in m.groups[g].items() if k in GLOW}
    if lit and glow: m.groups[g] = lit; m.groups[g + '#glow'] = glow
objs = {}
for g in list(m.groups):
    if not m.groups[g]: continue
    o = m.build(g, M, f'{NAME}_{len(objs)}', 0 if 'spark' in g or g == 'drift' or g.startswith('chan:day') else 40); o['kb_module'] = g; objs[g] = o
glowing = [g for g in objs if set(m.groups[g]) <= GLOW]; PEOPLE = tuple('node:' + n for n in ('smith', 'stoker', 'grinder', 'gal', 'hall', 'tongs', 'rake', 'grindtool')); lit = [g for g in objs if g not in glowing and g != 'floor' and not g.startswith(('live@',) + PEOPLE)]      # people turn: lit live, no lightmap
print('triangles', sum(tris(o) for o in objs.values())); json.dump({g: tris(o) for g, o in objs.items()}, open(f'{OUT}/count.json', 'w'), indent=0)


class Mill(Arena):
    tint = np.array((1.0, 1.0, 1.0), 'f4')

    def _unwrap(self, obs, margin, weight): super()._unwrap(obs, margin * (1 if obs[0] is objs['floor'] else .45), weight)

    def _denoise(self, a): a = super()._denoise(a); n = a.shape[0] // 2; return a.reshape(n, 2, n, 2, 3).mean((1, 3))

    def soften(self, k, o, name, metres):
        """The sun comes through trusses and gaps in the roof thirty metres above that floor. Seen this flat, its sharp patches were nothing but streaks: the key mask there gets the wide soft edge of a real one."""
        import tex
        me = o.data; q = [i for i, x in enumerate(me.materials) if x.name.endswith(name)][0]; P = [p for p in me.polygons if p.material_index == q]; uv = me.uv_layers['lm'].data; U = np.array([uv[l].uv[:] for p in P for l in p.loop_indices]); X = np.array([me.vertices[me.loops[l].vertex_index].co[:2] for p in P for l in p.loop_indices])
        f = f'{self.out}/{self.name}_key{k}.png'; im = bpy.data.images.load(f, check_existing=False); im.colorspace_settings.name = 'Non-Color'; n = im.size[0]; a = np.empty(n * n * 4, 'f4'); im.pixels.foreach_get(a); a = a.reshape(n, n, 4)[..., 0].copy(); bpy.data.images.remove(im); a = np.clip((a - .13) / .74, 0, 1)      # the noise near black and white is most of the size of this picture
        x0, y0 = np.floor(U.min(0) * n).astype(int); x1, y1 = np.ceil(U.max(0) * n).astype(int); px = n * np.linalg.norm(U.max(0) - U.min(0)) / np.linalg.norm(X.max(0) - X.min(0)); sg = metres * px; w = int(3 * sg) + 1; G = np.exp(-.5 * (np.arange(-w, w + 1) / sg) ** 2); G /= G.sum(); blur = lambda c: np.stack([np.convolve(np.pad(r, w, mode='edge'), G, 'valid') for r in c]); b = blur(blur(a[y0:y1, x0:x1]).T).T; e = 4; at = lambda lo, hi: slice(max(0, lo - e), min(n, hi + e)); fit = lambda lo, hi: slice(max(0, e - lo), hi - lo + 2 * e - max(0, hi + e - n)); a[at(y0, y1), at(x0, x1)] = np.pad(b, e, mode='edge')[fit(y0, y1), fit(x0, x1)]
        tex.image(f, np.repeat(a[..., None], 3, -1)); self.log('softened', name, (x0, y0, x1, y1), round(px, 1), 'texels a metre')

    def lamp(self, name, c, pos, watt, r=.3):
        l = bpy.data.lights.new(name, 'POINT'); l.color, l.energy, l.shadow_soft_size = c, watt, r; o = bpy.data.objects.new(name, l); o.location = B(pos); bpy.context.collection.objects.link(o); o.visible_camera = o.visible_glossy = False; return o

    def shares(self, size, spp, lo, hi, dim, pspp):
        """What pour, press and furnace add, one colour channel each: life.py packs it."""
        self._others(False); self.keylight.hide_render = True; keep = [(o, tuple(o.data.color)) for q in FIRES.values() for o in q[1]]
        for i, (c, ls) in enumerate(FIRES.values()):
            for o in ls: o.hide_render = False; o.data.color = [float(i == k) for k in range(3)]
        for k, obs in enumerate(self.layers):
            for o in obs: o.data.uv_layers['lm'].active = True
            a = Arena._bake(self, obs, size, spp, {'DIRECT', 'INDIRECT'}, 12); np.save(f'{OUT}/share{k}.npy', Arena._denoise(self, a).astype('f4')); self.log('share', k, a.mean((0, 1)))
            for o in obs: o.data.uv_layers[0].active = True
        others, self._others = self._others, lambda on: None; light, self._light = self._light, lambda obs, s_, n, margin=0: Arena._bake(self, obs, s_, n, {'DIRECT', 'INDIRECT'}, margin); keepp = self.d['probes']; os.rename(f'{OUT}/{NAME}_sh.bin', f'{OUT}/base_sh.bin')
        self.probes(lo, hi, dim, pspp); os.replace(f'{OUT}/{NAME}_sh.bin', f'{OUT}/share_sh.bin'); os.rename(f'{OUT}/base_sh.bin', f'{OUT}/{NAME}_sh.bin'); self.d['probes'] = keepp; self._others, self._light = others, light
        for o, c in keep: o.data.color = c
        self.keylight.hide_render = False; self._others(True)


# ------------------------------------------------------------------ light
A = Mill(OUT, NAME, 24 if DRAFT else 256); SUN = np.array((-.42, .80, .43)); SUN = SUN / np.linalg.norm(SUN); D, W = 900.0, 22.0
A.key(SUN * D, (0, 0, 0), W, W, np.array((.86, .95, 1.06)) * 5.8 * math.pi / (W / D) ** 2); A.rim((4.4, 3.4, -5.6), (0, 1.15, 0), 5.0, 3.0, (46, 20, 6.0))
L = mill.LIP; HOT = (1.0, .30, .055)
FIRES = dict(pour=(HOT, [A.lamp('pour0', HOT, (L.x + .3, L.y - 1.6, L.z + .9), 11500), A.lamp('pour1', HOT, (L.x + .4, mill.BASIN + .7, L.z + .4), 26000, .6)]),
             strike=(HOT, [A.lamp('strike', HOT, (-9.4, -.55, -22.6), 11000, .4)]), mouth1=(HOT, [A.lamp('mouth', HOT, (11.1, -1.0, -24.4), 3600, .8)]))
A.lamp('chest', HOT, (-2.3, -.4, -38.2), 420, .4); A.lamp('billet', HOT, (-9.6, -.7, -22.8), 420, .4); A.lamp('melt', HOT, (1.75, 3.3, -39.3), 500, .8)
for x, y, z in mill.LAMPS: A.lamp('l', (.80, .92, 1.0), (x, y - .3, z), 260, .25)
w = bpy.data.worlds.new('sky'); bpy.context.scene.world = w; w.use_nodes = True; n = w.node_tree.nodes['Background']; n.inputs[0].default_value, n.inputs[1].default_value = (.55, .78, 1.0, 1), .21
flat = [objs[g] for g in objs if g.startswith(('live@',) + PEOPLE) or (g in glowing and not g.startswith('chan:runner'))]
for o in flat: o.hide_render = True
if not NOBAKE:
    A.calibrate(); size = 1024 if DRAFT else 2048; A.lightmaps([[objs['floor']], [objs[g] for g in lit]], size=size, weight={objs[g].name: 1.7 for g in lit if g.startswith('node:') and 'crane' not in g}); A.soften(1, objs['static'], 'hallfloor', 2.2)
    P = ((-15, .1, -5.8), (15, 5.4, 8.4), (11, 4, 8) if DRAFT else (17, 5, 12)); A.probes(*P, 32 if DRAFT else 384); A.shares(size, 16 if DRAFT else 128, *P, 32 if DRAFT else 256)
    for g in objs:
        if g in ('air',) or '#glow' in g or g.startswith(('static#', 'node:slab')): objs[g].hide_render = False
    A.reflection((0, 1.5, 0), (-15.5, -8, -48), (15.5, 14, 13), 2.0, 512 if DRAFT else 1024, 48 if DRAFT else 256)
for o in objs.values(): o.hide_render = False
A.finish(list(objs.values()), fog=dict(color=[.042, .056, .068], density=.0105, height=-2.0, falloff=.05), size=256,
         points=[dict(pos=[0, .3, -8.5], radius=13, color=[46, 17, 3.6]), dict(pos=[L.x - 1, 1.6, -15.0], radius=30, color=[330, 135, 30]), dict(pos=[-9.4, 0.2, -22.4], radius=16, color=[90, 37, 9]), dict(pos=[0, .3, -8.5], radius=13, color=[40, 14.5, 3.0]), dict(pos=[11.1, -1.0, -23.6], radius=12, color=[34, 14, 3.4])],
         grade=dict(exposure=1.0, contrast=1.12, saturation=1.06, vignette=.26, bloom=.07, bloomRadius=.8, sharpen=.22))
