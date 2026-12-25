"""Blackout: the drowned turbine hall of a power station inside a mountain. No mains, no window.
Puts geometry (hall.py, living.py) and textures (maps.py) together, bakes probes and one reflection capture. Runs in Blender:

    v2/tools/blender.sh v2/art/arenas/blackout/build.py OUT_DIR [draft|nobake]     draft: half size textures, no bake; nobake: keeps the probes and the reflection of OUT_DIR

Then life.py tags what lives; make.sh does all of it. Engine axes: x right, y up, z to the camera, metres. See README.md.
"""
import json, os, sys
import bpy, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '../neon'), os.path.join(HERE, '../../../engine/tools/bake')]
import tex, maps, hall, living                          # noqa: E402
from hall import W, FAR, NEAR                           # noqa: E402
from arena import Arena, B                              # noqa: E402
from mesh import Mesh, tris                             # noqa: E402

argv = sys.argv[sys.argv.index('--') + 1:]
OUT, DRAFT, NOBAKE, NAME = argv[0], 'draft' in argv, 'nobake' in argv, 'blackout'
T = os.path.join(OUT, 'textures'); os.makedirs(T, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.world = bpy.data.worlds.new('w'); bpy.context.scene.world.use_nodes = True


def material(name, maps=None, color=(.8, .8, .8), rough=.5, metal=0.0, emit=None, power=1.0, double=False, **extras):
    m = bpy.data.materials.new(f'{NAME}_{name}'); m.use_nodes = True; m.use_backface_culling = not double; t, b = m.node_tree, m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value, b.inputs['Roughness'].default_value, b.inputs['Metallic'].default_value = (*color, 1), rough, metal
    if maps:
        def im(k, srgb=False):
            n = t.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(maps[k], check_existing=True); n.image.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'; return n.outputs[0]
        t.links.new(im('bc', True), b.inputs['Base Color']); s = t.nodes.new('ShaderNodeSeparateColor'); t.links.new(im('orm'), s.inputs[0]); t.links.new(s.outputs[1], b.inputs['Roughness']); t.links.new(s.outputs[2], b.inputs['Metallic'])
        n = t.nodes.new('ShaderNodeNormalMap'); t.links.new(im('nm'), n.inputs['Color']); t.links.new(n.outputs[0], b.inputs['Normal'])
        g = bpy.data.node_groups.get('glTF Material Output') or bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree')      # glTF occlusion = red of the same picture
        if not g.interface.items_tree: g.interface.new_socket('Occlusion', in_out='INPUT', socket_type='NodeSocketFloat')
        o = t.nodes.new('ShaderNodeGroup'); o.node_tree = g; t.links.new(s.outputs[0], o.inputs[0])
    if emit: b.inputs['Emission Color'].default_value, b.inputs['Emission Strength'].default_value = (*emit, 1), power
    for k, v in extras.items(): m['kb_' + k] = v
    return m


N, n1 = (1024, 512) if DRAFT else (2048, 1024)
conc = tex.concrete(T, 'concrete', n1, 4, 21, (.27, .265, .245), .0, 1.0)
M = dict(
    deck=material('deck', maps.deck(T, N), planar=1, wetness=1.0, detail_layer=4, detail_scale=11.0, detail_strength=.35, tex=N),
    flood=material('flood', maps.flooded(T, conc), planar=1, wetness=1.0, detail_layer=4, detail_scale=2.5, detail_strength=.3, tex=512),
    concrete=material('concrete', conc, detail_layer=4, detail_scale=5.0, detail_strength=.4, tex=1024),
    rock=material('rock', maps.rock(T, n1), detail_layer=4, detail_scale=7.0, detail_strength=.5, tex=1024),
    machine=material('machine', tex.paint(T, 'machine', (.110, .190, .165), n1, 2, 41, .40, .55), detail_layer=2, detail_scale=6.0, detail_strength=.25, tex=1024),
    yellow=material('yellow', tex.paint(T, 'yellow', (.50, .285, .028), n1, 2, 51, .44, .62), tex=512),
    steel=material('steel', tex.steel(T, 'steel', (.30, .29, .275), n1, 2, 61, .40, 1.0, 1.0), detail_layer=1, detail_scale=4.0, detail_strength=.3, tex=1024),
    bronze=material('bronze', tex.paint(T, 'bronze', (.40, .235, .105), n1, 2, 71, .34, .30, (.52, .33, .16), (.075, .16, .125)), tex=512),
    dark=material('dark', color=(.022, .022, .024), rough=.6),
    white=material('white', color=(.52, .50, .45), rough=.6),
    glass=material('glass', color=(.012, .015, .016), rough=.06),
    pale=material('pale', color=(.02, .02, .02), rough=.3, emit=(.50, 1.0, .62), power=5.0),
    amber=material('amber', color=(.02, .02, .02), rough=.3, emit=(1.0, .46, .08), power=2.6),
    alarm=material('alarm', color=(.02, .02, .02), rough=.3, emit=(1.0, .16, .05), power=26.0),
    ember=material('ember', color=(.02, .02, .02), rough=.3, emit=(1.0, .22, .07), power=.8), dials=material('dials', color=(.02, .02, .02), rough=.3, emit=(1.0, .62, .26), power=.30),
    moonair=material('moonair', color=(.022, .036, .050), shaft=1, double=True), emberair=material('emberair', color=(.050, .013, .006), shaft=1, double=True), dialair=material('dialair', color=(.026, .017, .008), shaft=1, double=True),
)
m = Mesh(dict(deck=18, flood=4, concrete=4, rock=8, machine=2, yellow=2, steel=2, bronze=2))
FONT = next(bpy.data.fonts.load(f) for f in ('/System/Library/Fonts/Supplemental/DIN Condensed Bold.ttf', '/System/Library/Fonts/Supplemental/Arial Narrow Bold.ttf', '/System/Library/Fonts/Helvetica.ttc') if os.path.exists(f))
hall.floor(m); hall.vault(m); hall.walls(m, FONT); hall.pelton(m); hall.far_lights(m); hall.crane(m, FONT); living.build(m)
for k in range(5):
    for s in (-1, 1): hall.generator(m, FONT, k, s)
objs = []
for g in list(m.groups):
    o = m.build(g, M, f'{NAME}_{g}', 60 if g.startswith('vault') else 38); o['kb_module'] = g; objs.append(o)
print('triangles', sum(tris(o) for o in objs), 'objects', len(objs))
json.dump({o['kb_module']: tris(o) for o in objs}, open(f'{OUT}/count.json', 'w'), indent=0)

# ------------------------------------------------------------------- light of the dead hall
A = Arena(OUT, NAME, 32 if DRAFT else 192)
A.key((0, 9, 5), (0, 0, 0), .5, .5, (.0001, .0001, .0001)); A.d['key']['color'] = [0, 0, 0]
A.rim((0, 7, -9), (0, 1.2, 0), 5, 1.2, (.5, 1.1, 1.8))                            # the last cold trace of light from the shaft: outlines, the same for both
RED, SHAFT = (1.0, .20, .06), (.38, .72, 1.0)


def lamp(name, pos, target, size, colour, watt):
    l = bpy.data.lights.new(name, 'AREA'); l.shape = 'SQUARE'; l.size, l.energy, l.color = size, watt, colour; o = bpy.data.objects.new(name, l); o.location = B(pos); o.rotation_euler = (B(target) - B(pos)).to_track_quat('-Z', 'Y').to_euler(); bpy.context.collection.objects.link(o); return o


def shaft_light(): return [lamp('shaft', (3.5, 14.0, -33), (3.5, 0, -33), 2.4, SHAFT, 60.0), lamp('fill', (0, 13, 4), (0, 0, -2), 9, SHAFT, 14.0)]


lo, hi, dim = (-15, .3, -62), (15, 10.8, 8), (9, 5, 21); sh = f'{OUT}/{NAME}_sh.bin'; glow = M['alarm'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
if NOBAKE: A.d.update({k: v for k, v in json.load(open(f'{OUT}/arena.json')).items() if k in ('probes', 'reflections')})
elif DRAFT:
    v = np.zeros((dim[0] * dim[1] * dim[2], 4, 3), '<f4'); v[:, 0] = (.0040, .0078, .0120); v[:, 2] = (.0012, .0026, .0042); v.tofile(sh); A.d['probes'] = dict(min=lo, max=hi, dim=dim, file=os.path.basename(sh))
else:
    # Probes twice: the constant trace of light, and what the emergency lamp adds. The second one follows its channel (life.py).
    glow.default_value = 0; ls = shaft_light(); A.probes(lo, hi, dim, 384); base = np.fromfile(sh, '<f4')
    for o in ls: bpy.data.objects.remove(o)
    red = lamp('red', (0, 7.3, FAR + .7), (0, 1.5, -20), .5, RED, 420.0); A.probes(lo, hi, dim, 512); add = np.fromfile(sh, '<f4'); bpy.data.objects.remove(red)
    np.save(f'{OUT}/probes_red.npy', add); (base + add).tofile(sh)      # full light; the engine takes the share away while the lamp is dark
    shaft_light()
    for x in (-5, 5): lamp('strip', (x, 12, -2), (0, 1, 0), 2.0, SHAFT, 4.0)
    A.reflection((0, 1.5, 1), (-W, 0, -40), (W, 13, NEAR), 2.0, 512, 256); glow.default_value = 26.0
A.finish(objs, fog=dict(color=[.0010, .0019, .0028], density=.010, height=2.0, falloff=.12), size=256, points=[dict(pos=[0, 7.0, FAR + 1.6], radius=26, color=[90, 17, 5])],
         grade=dict(exposure=1.0, contrast=1.22, saturation=1.05, vignette=.3, bloom=.06, bloomRadius=.75, sharpen=.2, robotLights=1))
