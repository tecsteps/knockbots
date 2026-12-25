"""Robot test bay: the engine's reference arena. Everything is built here.

    v2/tools/blender.sh v2/engine/scenes/testbay.py OUT_DIR [quick] [reference]
"""
import math
import os
import sys
import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../tools/bake'))
import tex                                              # noqa: E402
from arena import Arena, B                              # noqa: E402

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
OUT, FLAGS = argv[0], argv[1:]
QUICK = 'quick' in FLAGS
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.world = bpy.data.worlds.new('w')
bpy.context.scene.world.use_nodes = True
T = os.path.join(OUT, 'textures')


# ---------------------------------------------------------------- materials
def material(name, maps=None, color=(.8, .8, .8), rough=.5, metal=0.0, emit=None, power=1.0, **extras):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t, b = m.node_tree, m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value, b.inputs['Metallic'].default_value = rough, metal
    if maps:
        def im(k, srgb=False):
            n = t.nodes.new('ShaderNodeTexImage')
            n.image = bpy.data.images.load(maps[k])
            n.image.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'
            return n.outputs[0]
        t.links.new(im('bc', True), b.inputs['Base Color'])
        s = t.nodes.new('ShaderNodeSeparateColor')
        t.links.new(im('orm'), s.inputs[0])
        t.links.new(s.outputs[1], b.inputs['Roughness'])
        t.links.new(s.outputs[2], b.inputs['Metallic'])
        n = t.nodes.new('ShaderNodeNormalMap')
        t.links.new(im('nm'), n.inputs['Color'])
        t.links.new(n.outputs[0], b.inputs['Normal'])
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = power
    for k, v in extras.items():
        m['kb_' + k] = v
    m['size'] = 4.0
    return m


n = 1024 if QUICK else 2048
M = dict(
    floor=material('floor', tex.concrete(T, 'floor', n, 4, 11, (.215, .21, .20), 1.0, .55), planar=1, detail_layer=4, detail_scale=5.0, detail_strength=.16, wetness=.0),
    wall=material('wall', tex.concrete(T, 'wall', n, 4, 21, (.43, .415, .39), .1, .75), detail_layer=4, detail_scale=5.0, detail_strength=.4),
    beam=material('beam', tex.paint(T, 'beam', (.075, .092, .10), 1024, 2, 31, .42, .42), tex=1024),
    crane=material('crane', tex.paint(T, 'crane', (.62, .30, .020), 1024, 2, 41, .40, .40), tex=1024),
    gate=material('gate', tex.paint(T, 'gate', (.24, .27, .27), 1024, 2, 51, .46, .32, (.42, .41, .40)), tex=1024),
    steel=material('steel', tex.steel(T, 'steel', (.42, .41, .40), 1024, 2, 61), tex=1024),
    crate=material('crate', tex.paint(T, 'crate', (.055, .085, .070), 1024, 2, 71, .48, .5), tex=1024),
    dark=material('dark', color=(.022, .022, .024), rough=.55),
    rubber=material('rubber', color=(.018, .018, .019), rough=.75),
    red=material('red', tex.paint(T, 'red', (.36, .028, .016), 1024, 2, 81, .36, .34), tex=1024),
    glass=material('window', color=(.02, .02, .02), rough=.35, emit=(.66, .84, 1.0), power=5),
    tube=material('tube', color=(.1, .1, .1), rough=.4, emit=(1.0, .90, .74), power=6),
    warm=material('warm', color=(.1, .1, .1), rough=.4, emit=(1.0, .52, .20), power=22),
    soft=material('soft', color=(.1, .1, .1), rough=.4, emit=(.80, .90, 1.0), power=2.3),
    sign=material('sign', color=(.02, .02, .02), rough=.4, emit=(.08, 1.0, .35), power=2.2),
)
for k, s in dict(floor=4, wall=4, beam=2, crane=2, gate=2, steel=2, crate=2, red=2).items():
    M[k]['size'] = float(s)

# ----------------------------------------------------------------- geometry
GROUPS = {}


def mesh(group, V, F, mat):
    """V in engine coordinates. UVs: box projection in metres."""
    GROUPS.setdefault(group, []).append((V, F, mat))


def box(group, c, s, mat, bevel=.006, rot=0.0, faces=None):
    """Bevelled box. rot about the vertical axis, degrees."""
    h = [q / 2 for q in s]
    b = min(bevel, min(h) * .45)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=s, verts=bm.verts)
    if b > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=b, segments=1, affect='EDGES', clamp_overlap=True)
    R = Matrix.Rotation(math.radians(rot), 3, 'Y')
    V = [tuple(R @ v.co + Vector(c)) for v in bm.verts]
    bm.verts.index_update()
    F = [[v.index for v in f.verts] for f in bm.faces]
    bm.free()
    mesh(group, V, F, mat)


def tube(group, a, b, r, mat, seg=14, caps=True):
    a, b = Vector(a), Vector(b)
    z = (b - a).normalized()
    x = z.orthogonal().normalized()
    y = z.cross(x)
    V = [tuple(p + (x * math.cos(t) + y * math.sin(t)) * r) for p in (a, b) for t in [2 * math.pi * i / seg for i in range(seg)]]
    F = [[i, (i + 1) % seg, seg + (i + 1) % seg, seg + i] for i in range(seg)]
    if caps:
        F += [list(range(seg))[::-1], list(range(seg, 2 * seg))]
    mesh(group, V, F, mat)


def hbeam(group, a, b, w, d, mat, up=(0, 0, 1)):
    """H section between two points; up is the flange normal."""
    a, b, u = Vector(a), Vector(b), Vector(up)
    z = (b - a).normalized()
    s = u.cross(z).normalized()
    f, t = .022, .014
    P = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, -d / 2 + f), (t, -d / 2 + f), (t, d / 2 - f), (w / 2, d / 2 - f), (w / 2, d / 2), (-w / 2, d / 2), (-w / 2, d / 2 - f), (-t, d / 2 - f), (-t, -d / 2 + f), (-w / 2, -d / 2 + f)]
    k = len(P)
    V = [tuple(p + s * x + u * y) for p in (a, b) for x, y in P]
    F = [[i, (i + 1) % k, k + (i + 1) % k, k + i] for i in range(k)]
    F += [[0, 1, 2, 11][::-1], [11, 2, 3, 10][::-1], [10, 3, 4, 9][::-1], [9, 4, 5, 8][::-1], [8, 5, 6, 7][::-1]]
    F += [[k + i for i in q] for q in ([0, 1, 2, 11], [11, 2, 3, 10], [10, 3, 4, 9], [9, 4, 5, 8], [8, 5, 6, 7])]
    mesh(group, V, F, mat)


def bolts(group, pts, axis, mat='steel', r=.016):
    a = Vector(axis)
    for p in pts:
        tube(group, Vector(p), Vector(p) + a * .014, r, mat, 6)


# floor: slab, saw cuts, steel rail inserts, painted lines
box('floor', (0, -.15, .5), (24, .3, 19), 'floor', 0)
for x in range(-10, 11, 4):
    box('trim', (x, .0006, .5), (.007, .002, 19), 'dark', 0)
for z in (-6.4, -3.2, 3.2, 6.4):
    box('trim', (0, .0006, z), (24, .002, .007), 'dark', 0)
for z in (-2.35, 2.35):
    for x in range(-6, 6):
        box('trim', (x + .5, -.004, z), (.994, .012, .13), 'steel', .003)
    bolts('trim', [(x * .5 + .25, .002, z + s * .045) for x in range(-12, 12) for s in (-1, 1)], (0, 1, 0), 'dark', .009)
for i in range(-30, 30):                                   # hazard edge behind the rail
    x = i * .22
    mesh('trim', [(x, .0012, -2.62), (x + .11, .0012, -2.62), (x + .19, .0012, -2.74), (x + .08, .0012, -2.74)], [[0, 1, 2, 3]], 'crane')

# back wall: cast panels with shadow gaps and tie holes, gate opening right, windows left
Z = -8.6
GX0, GX1, GY = 3.9, 8.5, 4.3
for i in range(8):
    x0 = -12 + i * 3
    for j in range(3):
        y0, x1, y1 = j * 2.55, x0 + 3, (j + 1) * 2.55
        if j == 2 and x1 <= 0:
            continue                                        # window band
        if j < 2 and x1 > GX0 and x0 < GX1 + .4:
            continue                                        # gate
        box('shell', ((x0 + x1) / 2, (y0 + y1) / 2, Z - .15), (2.982, 2.532, .3), 'wall', .012)
        for u in (.55, 2.45):
            for v in (.55, 2.0):
                tube('props', (x0 + u, y0 + v, Z - .02), (x0 + u, y0 + v, Z + .002), .028, 'dark', 12)
for a, b in ((3.0, GX0), (GX1, 9.0)):
    box('shell', ((a + b) / 2, 2.55, Z - .15), (b - a - .01, 5.08, .3), 'wall', .012)
box('shell', ((GX0 + GX1) / 2, (GY + 5.09) / 2, Z - .15), (GX1 - GX0, 5.09 - GY, .3), 'wall', .012)
# corridor behind the gate, warm
box('shell', (6.2, -.02, -11.2), (6, .04, 5), 'wall', 0)
box('shell', (6.2, 2.4, -13.6), (6, 5, .2), 'wall', 0)
box('shell', (3.3, 2.4, -11.2), (.2, 5, 5), 'wall', 0)
box('shell', (9.1, 2.4, -11.2), (.2, 5, 5), 'wall', 0)
box('shell', (6.2, 4.9, -11.2), (6, .2, 5), 'wall', 0)
box('glow', (6.2, 4.6, -10.6), (2.6, .07, .22), 'warm', 0)
box('glow', (6.2, 4.6, -12.4), (2.6, .07, .22), 'warm', 0)
# gate: rolled up half way, slats, guides
for k in range(9):
    box('props', (6.2, 4.36 - k * .165, Z - .10), (4.62, .150, .05), 'gate', .012)
box('props', (6.2, 2.86, Z - .10), (4.62, .07, .09), 'crane', .008)
for x in (GX0 - .05, GX1 + .05):
    box('props', (x, 2.2, Z + .03), (.20, 4.4, .10), 'beam', .008)
    for k in range(10):
        bolts('props', [(x, .3 + k * .44, Z + .08)], (0, 0, 1))
box('props', (6.2, 4.62, Z + .16), (5.0, .52, .36), 'beam', .02)
# window band: steel frame and frosted glass
box('glow', (-6, 6.36, Z - .22), (11.9, 2.4, .02), 'glass', 0)
for i in range(13):
    box('props', (-11.95 + i * .992, 6.36, Z - .10), (.075 if i % 3 else .15, 2.5, .16), 'beam', .006)
for y in (5.14, 5.96, 6.78, 7.58):
    box('props', (-6, y, Z - .10), (12, .08, .14), 'beam', .006)
box('shell', (0, 7.72, Z - .15), (24, .16, .3), 'wall', .01)

box('shell', (-4.05, 2.55, Z - .36), (15.9, 5.1, .1), 'dark', 0)          # closes the shadow gaps
box('shell', (10.3, 2.55, Z - .36), (3.5, 5.1, .1), 'dark', 0)

for x in (-12.1, 12.1):                                     # corner columns close the wall joints
    for z in (Z - .1, 9.75):
        box('shell', (x, 3.85, z), (.7, 7.7, .7), 'wall', .02)

# side and camera-side walls, roof
for s in (-1, 1):
    box('shell', (s * 12.36, 3.95, .5), (.1, 7.9, 19), 'dark', 0)
    box('props', (s * 11.96, .06, .5), (.10, .12, 18.6), 'beam', .01)
    box('props', (s * 11.96, 7.74, .5), (.12, .30, 18.6), 'beam', .01)
    for i in range(6):
        for j in range(3):
            box('shell', (s * 12.15, j * 2.55 + 1.27, -7.1 + i * 3), (.3, 2.532, 2.982), 'wall', .012)
for i in range(8):
    box('shell', (-10.5 + i * 3, 3.85, 9.7), (2.982, 7.7, .3), 'wall', .012)
box('shell', (0, 7.95, .5), (24.6, .12, 19), 'gate', 0)
box('shell', (0, 3.85, 9.92), (24, 7.7, .1), 'dark', 0)
for i in range(3):                                          # soft windows behind the camera: long shapes for the metal
    box('glow', (-7.2 + i * 7.2, 5.0, 9.50), (4.6, 2.3, .03), 'soft', 0)
box('glow', (11.96, 4.4, 1.5), (.03, 1.1, 6.5), 'soft', 0)

# structure
for x in (-10.6, -5.3, 0.0, 3.1, 9.6):
    hbeam('props', (x, 0, Z + .32), (x, 7.6, Z + .32), .30, .34, 'beam')
    box('props', (x, .012, Z + .32), (.52, .024, .56), 'beam', .004)
    bolts('props', [(x + a * .2, .024, Z + .32 + b * .22) for a in (-1, 1) for b in (-1, 1)], (0, 1, 0), 'steel', .02)
for z in (-6.2, -1.2, 3.8):
    hbeam('props', (-12, 7.55, z), (12, 7.55, z), .26, .40, 'beam', (0, 1, 0))
hbeam('props', (-12, 6.35, -5.2), (12, 6.35, -5.2), .34, .62, 'crane', (0, 1, 0))
box('props', (3.9, 5.92, -5.2), (.95, .34, .62), 'crane', .02)
box('props', (3.9, 5.70, -5.2), (.55, .16, .44), 'dark', .02)
for d in (-.06, .06):
    tube('props', (3.9 + d, 5.7, -5.2), (3.9 + d, 4.75, -5.2), .007, 'steel', 6)
box('props', (3.9, 4.62, -5.2), (.24, .30, .13), 'crane', .03)
for i in range(12):                                         # hook
    a, b = math.pi * (1.5 - i / 8.2), math.pi * (1.5 - (i + 1) / 8.2)
    tube('props', (3.9 + .09 * math.cos(a), 4.33 + .09 * math.sin(a), -5.2), (3.9 + .09 * math.cos(b), 4.33 + .09 * math.sin(b), -5.2), .024, 'steel', 10)

# lamps
for x in (-7, 0, 7):
    for z in (-3.7, 1.3):
        box('props', (x, 7.12, z), (2.5, .09, .30), 'gate', .01)
        box('glow', (x, 7.065, z), (2.36, .02, .07), 'tube', 0)

# catwalk, left
box('props', (-8.6, 3.02, -7.35), (6.6, .05, 1.5), 'steel', .004)
hbeam('props', (-11.9, 2.86, -6.65), (-5.3, 2.86, -6.65), .12, .24, 'beam', (0, 1, 0))
for i in range(6):
    x = -11.6 + i * 1.25
    tube('props', (x, 3.04, -6.64), (x, 4.12, -6.64), .021, 'crane')
for y in (3.55, 4.12):
    tube('props', (-11.9, y, -6.64), (-5.3, y, -6.64), .021, 'crane')
box('props', (-8.6, 3.11, -6.64), (6.6, .13, .008), 'crane', 0)
hbeam('props', (-5.42, 0, -6.65), (-5.42, 3.0, -6.65), .16, .16, 'beam')

# pipes and duct on the back wall
for k, y in enumerate((2.72, 2.90, 3.12)):
    tube('props', (-5.0, y, Z + .13), (3.0, y, Z + .13), (.035, .055, .075)[k], ('red', 'steel', 'gate')[k], 18)
    for x in (-3.9, -1.5, 1.3):
        box('props', (x, y, Z + .08), (.05, .20, .16), 'dark', .004)
for i in range(10):
    tube('props', (-12 + i * 2.4, 6.75, -7.2), (-12 + i * 2.4 + 2.36, 6.75, -7.2), .30, 'gate', 28)
    tube('props', (-12 + i * 2.4 + 2.34, 6.75, -7.2), (-12 + i * 2.4 + 2.41, 6.75, -7.2), .325, 'steel', 28)

# electrical cabinets, crates, drums, barriers
for i, x in enumerate((-2.9, -2.05, -1.2)):
    box('props', (x, 1.02, Z + .28), (.82, 1.96, .50), 'gate', .012)
    box('props', (x, 1.10, Z + .535), (.70, 1.62, .02), 'gate', .006)
    box('props', (x + .27, 1.1, Z + .56), (.03, .16, .03), 'dark', .006)
    box('props', (x - .1, 1.62, Z + .55), (.26, .15, .015), 'dark', .004)
    box('glow', (x - .17, 1.62, Z + .561), (.05, .05, .006), 'sign', 0)


def crate(x, y, z, w, h, d, rot, mat='crate'):
    R = Matrix.Rotation(math.radians(rot), 3, 'Y')
    at = lambda a, b, c: tuple(R @ Vector((a, b, c)) + Vector((x, y, z)))
    box('props', at(0, h / 2, 0), (w, h, d), mat, .012, rot)
    for a in (-1, 1):
        for q in (.18, .82):
            box('props', at(a * w * .36, h * q, d / 2 + .012), (.07, .12, .03), 'steel', .004, rot)
        box('props', at(a * (w / 2 - .03), h / 2, 0), (.07, h + .012, d + .024), mat, .008, rot)
    box('props', at(0, h * .72, 0), (w + .02, .035, d + .02), mat, .006, rot)


crate(1.35, 0, -7.35, 1.25, .78, .85, 6)
crate(1.50, .78, -7.40, .85, .52, .62, -9)
crate(-4.2, 0, -7.45, 1.0, .62, .8, -14)
crate(9.9, 0, -5.4, 1.4, .95, 1.1, 82, 'red')
crate(9.8, .95, -5.5, 1.1, .6, .8, 98)
crate(-10.3, 0, -4.4, 1.5, .95, 1.1, -78)
for x, z, mat in ((2.62, -7.6, 'red'), (-7.0, -7.7, 'crane'), (-7.65, -7.55, 'crate'), (10.7, -3.7, 'crane')):
    tube('props', (x, 0, z), (x, .87, z), .285, mat, 32)
    for y in (.02, .30, .58, .85):
        tube('props', (x, y, z), (x, y + .018, z), .297, mat, 32)
for x in (-9.2, 8.1):
    for q in (-.85, .85):
        tube('props', (x + q, 0, -3.95), (x + q, .98, -3.95), .024, 'crane')
        box('props', (x + q, .012, -3.95), (.30, .024, .46), 'dark', .006)
    for y in (.52, .96):
        tube('props', (x - .85, y, -3.95), (x + .85, y, -3.95), .024, 'crane')
box('props', (3.55, 2.1, Z + .05), (.34, .24, .03), 'dark', .004)
box('glow', (3.55, 2.1, Z + .068), (.30, .20, .004), 'sign', 0)
# tyres stack
for k in range(3):
    tube('props', (-6.05, .02 + k * .23, -7.7), (-6.05, .23 + k * .23, -7.7), .36, 'rubber', 36)
    tube('props', (-6.05, .23 + k * .23, -7.7), (-6.05, .235 + k * .23, -7.7), .20, 'dark', 24)


def build():
    out = {}
    for g, items in GROUPS.items():
        V, F, I, mats = [], [], [], []
        for v, f, m in items:
            if m not in mats:
                mats.append(m)
            o = len(V)
            V += [B(p) for p in v]
            F += [[o + i for i in q] for q in f]
            I += [mats.index(m)] * len(f)
        me = bpy.data.meshes.new(g)
        me.from_pydata(V, [], F)
        for m in mats:
            me.materials.append(M[m])
        me.polygons.foreach_set('material_index', I)
        me.validate()
        uv = me.uv_layers.new(name='UVMap')
        for p in me.polygons:
            s = M[mats[p.material_index]]['size']
            nrm = p.normal
            k = max(range(3), key=lambda a: abs(nrm[a]))
            for li in p.loop_indices:
                c = me.vertices[me.loops[li].vertex_index].co
                uv.data[li].uv = ((c.x if k else c.y) / s, (c.y if k == 2 else c.z) / s)
        o = bpy.data.objects.new(g, me)
        bpy.context.collection.objects.link(o)
        import bmesh as bmm
        bm = bmm.new()
        bm.from_mesh(me)
        for e in bm.edges:
            e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(9) < math.radians(46)
        for f in bm.faces:
            f.smooth = True
        bm.to_mesh(me)
        bm.free()
        # big flat faces keep their normal next to small bevels
        mod = o.modifiers.new('wn', 'WEIGHTED_NORMAL')
        mod.keep_sharp = True
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.modifier_apply(modifier='wn')
        out[g] = o
    return out



def shaft_material():
    """Additive light shaft: alpha falls off along the beam (v) and to its sides (u)."""
    v, u = np.mgrid[0:256, 0:256].astype('f4') / 255
    streak = .75 + .25 * np.clip(tex.fbm(256, 5, 1.2, 2, 24, (1, .01)) * .5, -1, 1)
    a = np.sin(np.pi * u) ** 1.5 * v ** 1.6 * tex.step(1, .9, v) * streak
    f = tex.image(os.path.join(T, 'shaft_bc.png'), np.ones((256, 256, 3), 'f4'), a)
    m = bpy.data.materials.new('shaft')
    m.use_nodes = True
    t, b = m.node_tree, m.node_tree.nodes['Principled BSDF']
    i = t.nodes.new('ShaderNodeTexImage')
    i.image = bpy.data.images.load(f)
    k = t.nodes.new('ShaderNodeMix')                     # tint: exported as baseColorFactor
    k.data_type, k.blend_type = 'RGBA', 'MULTIPLY'
    k.inputs[0].default_value = 1
    t.links.new(i.outputs[0], k.inputs[6])
    k.inputs[7].default_value = (.16, .22, .29, 1)
    t.links.new(k.outputs[2], b.inputs['Base Color'])
    t.links.new(i.outputs[1], b.inputs['Alpha'])
    m.surface_render_method = 'BLENDED'
    m['kb_shaft'] = 1
    return m


def shafts():
    V, F, U = [], [], []
    for k, x in enumerate((-10.6, -8.6, -6.7, -4.6, -2.6, -.9)):
        o = len(V)
        w, L = (1.5, 1.9, 1.3, 1.8, 1.4, 1.7)[k], 6.2
        d = Vector((.42, -.80, .62)).normalized() * L       # down into the hall
        a = Vector((x, 6.9, -8.4 + .11 * k))
        V += [B(a - Vector((w / 2, 0, 0))), B(a + Vector((w / 2, 0, 0))), B(a + d + Vector((w * .8, 0, 0))), B(a + d - Vector((w * .8, 0, 0)))]
        F.append((o, o + 1, o + 2, o + 3))
        U += [(0, 1), (1, 1), (1, 0), (0, 0)]
    me = bpy.data.meshes.new('shafts')
    me.from_pydata(V, [], F)
    me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.array(U, 'f4').ravel())
    me.materials.append(shaft_material())
    o = bpy.data.objects.new('shafts', me)
    bpy.context.collection.objects.link(o)
    o.hide_render = True                                    # runtime only: never part of the bake
    return o


O = build()
print({k: len(o.data.polygons) for k, o in O.items()}, flush=True)
for k in ('glow',):
    O[k]['kb_module'] = 'static'
# faint cold sky through gaps only
bpy.context.scene.world.node_tree.nodes['Background'].inputs[0].default_value = (.4, .55, .8, 1)
bpy.context.scene.world.node_tree.nodes['Background'].inputs[1].default_value = .02

A = Arena(OUT, 'testbay', 48 if QUICK else 256)
A.key((-4.6, 5.3, 4.2), (0, .9, 0), 2.4, 1.6, (62, 56, 47))
A.rim((3.4, 4.3, -4.4), (0, 1.1, 0), 1.0, 2.2, (62, 84, 108))
A.calibrate()
if 'reference' in FLAGS:
    A.reference((0, 2.28, 7), (0, 1.23, 0), 28.6, (1280, 720), 96)
objs = list(O.values())
size = 1024 if QUICK else 2048
A.lightmaps([[O['floor'], O['trim']], [O['shell']], [O['props']]], size, weight={'trim': .35})
A.probes((-7, .12, -3.6), (7, 4.4, 4.0), (15, 6, 8))
A.reflection((0, 1.5, .8), (-12, 0, -8.6), (12, 7.8, 9.5))
A.finish([*objs, shafts()], fog=dict(color=[.055, .062, .070], density=.012, height=2.0, falloff=.25),
         grade=dict(exposure=1.1, contrast=1.1, saturation=1.02, vignette=.22, bloom=.035, sharpen=.25))
