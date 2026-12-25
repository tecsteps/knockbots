"""NEON HEIGHTS: rooftop helipad above a dense city, night after rain.

    v2/tools/blender.sh v2/art/arenas/neon/build.py TEX_DIR OUT_DIR [mode ...] [key=value ...]
        geo          build, print counts, export the GLB only
        look         quick path-traced views, no bake (view=fight,wide,left,right,ko)
        bake         lightmaps, key masks, probes, reflections, arena.json, GLB
        ref          path-traced reference pictures through the same cameras
    size=2048 spp=256 reflspp=128

Engine coordinates everywhere: x right, y up, z towards the camera. See README.md.
"""
import json
import math
import os
import sys
import bpy
import numpy as np
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '../../../engine/tools/bake')]
from mesh import Mesh, B, tris                              # noqa: E402
from maps import WET                                        # noqa: E402

argv = sys.argv[sys.argv.index('--') + 1:]
TEX, OUT = os.path.abspath(argv[0]), os.path.abspath(argv[1])
MODES = [a for a in argv[2:] if '=' not in a] or ['geo']
OPT = dict(a.split('=', 1) for a in argv[2:] if '=' in a)
NAME = 'neon_heights'
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
R = np.random.default_rng(77)
J = lambda n: json.load(open(f'{TEX}/{n}.json'))
SIGNS, KIT = J('signs'), J('kit')
SG = {k: v[:4] for k, v in SIGNS['cells'].items()}
ASPECT = {k: v[4] for k, v in SIGNS['cells'].items()}
KC = {k: v[:4] for k, v in KIT['cells'].items()}
FOG = dict(color=[.033, .040, .066], density=.0040, height=0.0, falloff=.010)
GRADE = dict(exposure=1.42, contrast=1.20, saturation=1.10, vignette=.26, bloom=.06, bloomRadius=.75, sharpen=.12)
TURN = Matrix.Identity(4)                                    # frame of the avenue, see avenue_frame()
STREET = -24.0                                               # the avenue: nine storeys down, in view beyond the curb
WAY = 17.0                                                   # half width between its house fronts
ROOF = -.32
SKY_R = 1100.0

# ------------------------------------------------------------------ materials
TILES = dict(roof=4.0, wall=4.0, galv=2.0, steel=2.0)
MATS = {}


def material(name, bc=None, nm=None, orm=None, e=None, strength=1.0, color=(.8, .8, .8), rough=.5, **kb):
    m = bpy.data.materials.new(f'{NAME}_{name}')
    m.use_nodes = True
    t, b = m.node_tree, m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value, b.inputs['Roughness'].default_value = (*color, 1), rough

    def im(f, srgb=False):
        n = t.nodes.new('ShaderNodeTexImage')
        n.image = bpy.data.images.load(f'{TEX}/{f}.png', check_existing=True)
        n.image.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'
        return n.outputs[0]
    if bc:
        t.links.new(im(bc, True), b.inputs['Base Color'])
    if orm:
        s = t.nodes.new('ShaderNodeSeparateColor')
        t.links.new(im(orm), s.inputs[0])
        t.links.new(s.outputs[1], b.inputs['Roughness'])
        t.links.new(s.outputs[2], b.inputs['Metallic'])
        g = bpy.data.node_groups.get('glTF Material Output') or bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree')
        if not g.interface.items_tree:
            g.interface.new_socket('Occlusion', in_out='INPUT', socket_type='NodeSocketFloat')
        n = t.nodes.new('ShaderNodeGroup')
        n.node_tree = g
        t.links.new(s.outputs[0], n.inputs[0])
    if nm:
        n = t.nodes.new('ShaderNodeNormalMap')
        t.links.new(im(nm), n.inputs['Color'])
        t.links.new(n.outputs[0], b.inputs['Normal'])
    if e:
        t.links.new(im(e, True), b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = strength
    for k, v in kb.items():
        m['kb_' + k] = v
    MATS[name] = m
    return m


for h in 'ab':                                              # orm.r is the water map of the engine's wet film, not occlusion (see finish)
    material(f'floor_{h}', f'floor_{h}_bc', f'floor_{h}_nm', f'floor_{h}_orm', planar=1, wetness=WET, detail_layer=4, detail_scale=12.0, detail_strength=.16)
material('roof', 'roof_bc', 'roof_nm', 'roof_orm', tex=1024, detail_layer=5, detail_scale=5.0, detail_strength=.05)
material('wall', 'wall_bc', 'wall_nm', 'wall_orm', tex=1024, detail_layer=4, detail_scale=6.0, detail_strength=.40)
material('galv', 'galv_bc', 'galv_nm', 'galv_orm', tex=1024, detail_layer=2, detail_scale=4.0, detail_strength=.25)
material('steel', 'steel_bc', 'steel_nm', 'steel_orm', tex=1024, detail_layer=2, detail_scale=4.0, detail_strength=.30)
material('kit', 'kit_bc', 'kit_nm', 'kit_orm', 'kit_e', KIT['peak'] * .5, detail_layer=2, detail_scale=13.0, detail_strength=.22)
FACE = dict(a=1.15, b=2.0, c=2.0, d=1.7)
for k, g in FACE.items():
    material(f'fac_{k}', f'fac_{k}_bc', f'fac_{k}_nm', f'fac_{k}_orm', f'fac_{k}_e', J(f'fac_{k}')['peak'] * g)
material('signs', 'signs_bc', e='signs_e', strength=SIGNS['strength'], rough=.28)

M = Mesh(TILES)
box, quad, tube, bar = M.box, M.quad, M.tube, M.bar
KIT_ = lambda c: dict(cell=KC[c])
SW = lambda c: dict(cell=SG['sw_' + c])
LAMPS = []                                                  # static Blender lights, bake only
FX, DYN = [], []                                            # markers for the runtime


def lamp(kind, pos, target, w, h, color, radiance, spread=180):
    LAMPS.append((kind, TURN @ Vector(pos), TURN @ Vector(target), w, h, color, radiance, spread))


class avenue_frame:
    """The street leaves the stage at an angle, so its vanishing point is not in the middle of the picture.
    Everything inside is built in street axes and turned about the near end of the street."""
    ANGLE, PIVOT = -6.0, Vector((0, 0, -50))

    def __enter__(self):
        global TURN
        M.at(self.PIVOT, self.ANGLE)
        M.at(-self.PIVOT)
        TURN = M.stack[-1].copy()

    def __exit__(self, *e):
        global TURN
        M.stack.pop()
        M.stack.pop()
        TURN = Matrix.Identity(4)


def hbolts(g, pts, r=.014, h=.012):
    for p in pts:
        M.at(p)
        M.lathe(g, 'kit', [(r, 0), (r, h), (0, h)], 6, cell=KC['c_bolt'])
        M.stack.pop()


# ------------------------------------------------------------------ the stage
def stage():
    # pad: octagon, two maps, one cut along x = 0 (a slab joint)
    cx, cz, ex, ez = 5.75, 2.6, 8.0, 4.8
    uv = lambda x, z, o: ((x - o) / 8, (4.8 - z) / 9.6)
    for name, o, pts in (('floor_a', -8, [(-ex, cz), (-cx, ez), (0, ez), (0, -ez), (-cx, -ez), (-ex, -cz)]), ('floor_b', 0, [(0, ez), (cx, ez), (ex, cz), (ex, -cz), (cx, -ez), (0, -ez)])):
        M.add('floor', name, [(x, 0, z) for x, z in pts], [tuple(range(6))], [[uv(x, z, o) for x, z in pts]])
    ring = [(-ex, cz), (-cx, ez), (cx, ez), (ex, cz), (ex, -cz), (cx, -ez), (-cx, -ez), (-ex, -cz)]
    for i, a in enumerate(ring):
        b = ring[(i + 1) % 8]
        L = math.dist(a, b)
        d = Vector((b[0] - a[0], 0, b[1] - a[1])).normalized()
        out = Vector((-d.z, 0, d.x))
        A, C = Vector((a[0], 0, a[1])), Vector((b[0], 0, b[1]))
        # steel angle on the edge, fascia, gutter with grating
        bar('thin', 'galv', A + out * .035 + Vector((0, -.012, 0)), C + out * .035 + Vector((0, -.012, 0)), .09, .03)
        bar('deck', 'steel', A + out * .02 + Vector((0, -.17, 0)), C + out * .02 + Vector((0, -.17, 0)), .04, .30)
        n = max(1, round(L / 2))
        for k in range(n):
            p, q = A.lerp(C, k / n), A.lerp(C, (k + 1) / n)
            y = Vector((0, ROOF + .012, 0))
            quad('deck', 'kit', q + out * .50 + y, q + out * .08 + y, p + out * .08 + y, p + out * .50 + y, None)
            M.groups['deck']['kit'][-1] = (M.groups['deck']['kit'][-1][0], [(0, 1, 2, 3)], [[(KC['grate'][0], KC['grate'][1]), (KC['grate'][0], KC['grate'][3]), (KC['grate'][2], KC['grate'][3]), (KC['grate'][2], KC['grate'][1])]])
            # perimeter light: cast base, green lens
            if k % 2 or n == 2 and i % 4 == 1:
                continue
            e = p.lerp(q, .5) + out * .035
            with M.at(e):
                M.lathe('thin', 'kit', [(.062, .002), (.058, .020), (.036, .030)], 14, cell=KC['c_gun'])
                M.lathe('thin', 'signs', [(.036, .030), (.034, .052), (.020, .062), (0, .064)], 12, **SW('green'))
        bar('thin', 'galv', A + out * .52 + Vector((0, ROOF + .012, 0)), C + out * .52 + Vector((0, ROOF + .012, 0)), .04, .05)
    for a in (28, 50, 90, 130, 152, 208, 232, 270, 308, 332):    # inset lights along the landing circle, flush with the slab
        x, z = 4.12 * math.cos(math.radians(a)), 4.12 * math.sin(math.radians(a))
        with M.at((x, 0, z)):
            M.lathe('thin', 'kit', [(.082, .0004), (.078, .006), (.052, .007), (.050, .003)], 24, cell=KC['c_gun'])
            M.lathe('thin', 'signs', [(.050, .003), (.030, .0055), (0, .006)], 16, **SW('dimwarm'))
            for q in range(3):
                M.at((.066 * math.cos(q * 2.094), .0065, .066 * math.sin(q * 2.094)))
                M.lathe('thin', 'kit', [(.005, 0), (.004, .002), (0, .002)], 6, cell=KC['c_bolt'])
                M.stack.pop()
        lamp('POINT', (x, .16, z), (x, 0, z), .05, .05, (1, .62, .30), 1.6)
    # steps, left back corner
    for k in range(2):
        box('deck', 'kit', (-6.95 - .24 - k * .28, ROOF / 3 * (k + 1) - .02, -3.85 - .24 - k * .28), (1.5, .04, .34), .006, 42.3, cell=KC['grate'])
    # roof sheet around it
    x1, z0, z1 = 17.0, -7.6, 11.6
    for a, b, c, d in ((-x1, z0, x1, -ez), (-x1, ez, x1, z1), (-x1, -ez, -ex, ez), (ex, -ez, x1, ez)):
        quad('deck', 'roof', (a, ROOF, d), (c, ROOF, d), (c, ROOF, b), (a, ROOF, b))
    for sx in (-1, 1):
        for sz in (-1, 1):
            p = [(sx * cx, ROOF, sz * ez), (sx * ex, ROOF, sz * ez), (sx * ex, ROOF, sz * cz)]
            M.add('deck', 'roof', p if sx * sz > 0 else p[::-1], [(0, 1, 2)])
    # curb with metal flashing
    def curb(a, b, n):
        a, b, n = Vector(a), Vector(b), Vector(n)
        y = Vector((0, (ROOF + .04) / 2, 0))
        bar('deck', 'wall', a + n * .17 + y, b + n * .17 + y, .34, .04 - ROOF)
        bar('deck', 'galv', a + n * .16 + Vector((0, .055, 0)), b + n * .16 + Vector((0, .055, 0)), .42, .03, bevel=.006)
        L = (b - a).length
        k = round(L / 1.9)
        t = (b - a) / L
        for i in range(k + 1):                              # posts
            p = a + (b - a) * i / k + n * .16
            q = Vector((0, .07, 0))
            box('thin', 'steel', tuple(p + Vector((0, .078, 0))), (.16, .016, .16), .003)
            bar('thin', 'steel', p + q, p + Vector((0, 1.17, 0)), .052, .018, n)
            hbolts('thin', [tuple(p + Vector((u * .055, .086, v * .055))) for u in (-1, 1) for v in (-1, 1)], .010, .010)
        tube('thin', 'steel', [a + n * .16 + Vector((0, 1.185, 0)), b + n * .16 + Vector((0, 1.185, 0))], .026, 10)
        for j in range(4):                                 # dark ropes: heads and fists stand in front of them
            y = Vector((0, .26 + j * .21, 0))
            tube('thin', 'kit', [a + n * .16 + y, b + n * .16 + y], .005, 5, **KIT_('c_black'))
    curb((-x1, 0, z0), (x1, 0, z0), (0, 0, -1))
    curb((-x1, 0, z1), (-x1, 0, z0), (-1, 0, 0))
    curb((x1, 0, z0), (x1, 0, z1), (1, 0, 0))
    # cyan light strip below the rail, far left only
    for a, b in (((-16.9, 1.135, -7.76), (-13.4, 1.135, -7.76)), ((-17.14, 1.135, -7.4), (-17.14, 1.135, 4.0))):
        bar('thin', 'signs', a, b, .020, .020, **SW('cyan'))
    # back strip: drains, pipes on blocks, tray, vents; all below knee height
    for z, r, y, m, c in ((-6.95, .085, .02, 'kit', 'c_gun'), (-6.72, .045, -.02, 'kit', 'c_dark'), (-6.58, .032, -.05, 'kit', 'c_gun')):
        tube('props', m, [(-7.2, y, z), (6.2, y, z)], r, 12, cell=c and KC[c])
        for x in np.arange(-6.3, 6.3, 2.4):
            tube('props', 'galv', [(x, y, z), (x + .05, y, z)], r * 1.18, 12)
    for x in np.arange(-6.6, 6.4, 1.6):
        box('props', 'wall', (x, ROOF + .09, -6.78), (.16, .18, .62), .012)
        box('props', 'galv', (x, ROOF + .20, -6.78), (.05, .03, .60), .004)
    for x, h, r in ((-3.4, .62, .17), (.9, .42, .13), (2.1, .50, .15)):
        with M.at((x, ROOF, -6.05)):
            # spun cowl: rolled lip, domed cap; round enough to stand behind a fighter in close view
            dome = [(r * 1.72 * math.cos(q), h - .075 + .105 * math.sin(q)) for q in np.linspace(0, math.pi / 2, 8)]
            M.lathe('props', 'galv', [(r * 1.5, 0), (r * 1.5, .03), (r * 1.08, .042), (r, .07), (r, h - .15)], 48)
            M.lathe('props', 'galv', [(r * .98, h - .13), (r * 1.66, h - .125), (r * 1.76, h - .115), (r * 1.79, h - .10), (r * 1.76, h - .084)] + dome[:-1] + [(0, h + .03)], 48)
            for q in range(4):
                a = q * math.pi / 2 + .4
                box('props', 'steel', (r * .99 * math.cos(a), h - .14, r * .99 * math.sin(a)), (.022, .05, .022), 0)
    for x in (-5.0, 5.2):
        with M.at((x, ROOF + .008, -5.75)):
            quad('deck', 'kit', (-.5, 0, .5), (.5, 0, .5), (.5, 0, -.5), (-.5, 0, -.5), KC['hatch'])
    # two small outdoor units on rubber feet
    for x in (5.72, 6.80):
        unit('props', (x, ROOF + .08, -6.10), 0, .92, .74, .36)
    drains()
    # loose life: coiled hose, two crates with bottles left of the vents
    with M.at((-1.35, ROOF, -6.1)):
        for k in range(4):
            tube('props', 'kit', [(.27 * math.cos(q) * (1 - .06 * k), .025 + .036 * k, .27 * math.sin(q) * (1 - .06 * k)) for q in np.linspace(0, 2 * math.pi, 22)[:-1]], .020, 7, closed=True, **KIT_('c_rubber'))


def drains():
    """Cast roof drains flush with the slab: frame ring, slotted grate over a dark pit."""
    for dx, dz in ((-2.0, 2.4), (2.0, 2.4), (-6.0, -2.4), (6.0, -2.4)):
        with M.at((dx, 0, dz)):
            M.lathe('thin', 'kit', [(.150, .0005), (.150, .006), (.126, .006), (.124, -.012)], 40, cell=KC['c_gun'])
            for i in range(-5, 6):
                x = i * .0215
                h = math.sqrt(max(.120 ** 2 - x * x, 0))
                box('thin', 'kit', (x, .001, 0), (.0105, .009, 2 * h), .002, cell=KC['c_gun'])
            for z in (-.055, .055):
                box('thin', 'kit', (0, -.001, z), (2 * math.sqrt(.12 ** 2 - z * z), .008, .012), 0, cell=KC['c_gun'])
            for q in range(3):
                a = q * 2.094 + .5
                M.at((.138 * math.cos(a), .006, .138 * math.sin(a)))
                M.lathe('thin', 'kit', [(.007, 0), (.006, .003), (0, .003)], 6, cell=KC['c_bolt'])
                M.stack.pop()


def bend(pts, r, n=5):
    """Pipe run with swept elbows of radius r."""
    P = [Vector(p) for p in pts]
    out = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        u, v = (a - b).normalized(), (c - b).normalized()
        p, q = b + u * r, b + v * r
        out += [p * (1 - t) ** 2 + b * (2 * t * (1 - t)) + q * t * t for t in (i / n for i in range(n + 1))]
    return out + [P[-1]]


def flange(g, mat, p, d, r, bolts=8, cell=None):
    """Bolted pipe joint at p, axis d."""
    p, d = Vector(p), Vector(d).normalized()
    tube(g, mat, [p - d * .022, p + d * .022], r * 1.65, 18, caps=True, cell=cell)
    x = d.orthogonal().normalized()
    y = d.cross(x)
    for i in range(bolts):
        a = i / bolts * 2 * math.pi
        q = p + (x * math.cos(a) + y * math.sin(a)) * r * 1.36
        tube(g, 'kit', [q - d * .034, q + d * .034], .009, 6, caps=True, cell=KC['c_bolt'])


def wheel(g, p, d, r, c='c_red'):
    """Hand wheel of a valve."""
    p, d = Vector(p), Vector(d).normalized()
    x = d.orthogonal().normalized()
    y = d.cross(x)
    tube(g, 'kit', [p + (x * math.cos(a) + y * math.sin(a)) * r for a in np.linspace(0, 2 * math.pi, 19)[:-1]], .011, 6, closed=True, cell=KC[c])
    for i in range(4):
        a = i * math.pi / 2 + .4
        tube(g, 'kit', [p, p + (x * math.cos(a) + y * math.sin(a)) * r], .007, 5, cell=KC[c])
    tube(g, 'kit', [p - d * .16, p + d * .02], .014, 8, caps=True, cell=KC['c_gun'])


def unit(g, pos, ry, w, h, d):
    """Split outdoor unit: grille front, panels, feet."""
    with M.at(pos, ry):
        c = KC['panel']
        box(g, 'kit', (0, h / 2, 0), (w, h, d), .012, cells={'Z': KC['fan'] if w < h * 1.2 else c, 'z': c, 'x': c, 'X': c, 'Y': KC['c_off'], 'y': KC['c_off']})
        s = h * .86
        quad(g, 'kit', (-w / 2 + .04, (h - s) / 2, d / 2 + .012), (-w / 2 + .04 + s, (h - s) / 2, d / 2 + .012), (-w / 2 + .04 + s, (h + s) / 2, d / 2 + .012), (-w / 2 + .04, (h + s) / 2, d / 2 + .012), KC['fan'])
        for x in (-w * .36, w * .36):
            box(g, 'kit', (x, -.03, 0), (.07, .08, d * 1.1), .008, **KIT_('c_rubber'))
        tube(g, 'kit', [(w / 2 - .06, .12, -d / 2), (w / 2 - .06, .12, -d / 2 - .12), (w / 2 - .06, -.05, -d / 2 - .20)], .018, 7, **KIT_('c_rubber'))


def headhouse():
    x0, x1, z0, z1, y0, y1 = -13.4, -7.5, -7.55, -3.3, ROOF, 3.15
    c = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    t = .22
    wy0, wy1, W = .93, 2.14, ((-12.85, -10.95), (-10.05, -8.15))              # window openings in the front wall
    bw = lambda a, b, e, f, g, h: box('house', 'wall', ((a + b) / 2, (e + f) / 2, (g + h) / 2), (b - a, f - e, h - g), 0)
    bw(x0, x1, y0, wy0, z1 - t, z1)
    bw(x0, x1, wy1, y1, z1 - t, z1)
    for a, b in ((x0, W[0][0]), (W[0][1], W[1][0]), (W[1][1], x1)):
        bw(a, b, wy0, wy1, z1 - t, z1)
    bw(x1 - t, x1, y0, y1, z0, z1 - t)
    bw(x0, x0 + t, y0, y1, z0, z1 - t)
    bw(x0 + t, x1 - t, y0, y1, z0, z0 + t)
    bw(x0 + t, x1 - t, y0, y0 + .10, z0 + t, z1 - t)
    bw(x0 + t, x1 - t, 2.86, y1, z0 + t, z1 - t)
    box('house', 'wall', (c[0], y0 + .12, c[2]), (x1 - x0 + .08, .24, z1 - z0 + .08), .02)
    box('house', 'wall', (c[0], y1 + .09, c[2]), (x1 - x0 + .5, .20, z1 - z0 + .5), .02)
    for a, b in (((x0 - .22, z1 + .22), (x1 + .22, z1 + .22)), ((x1 + .22, z1 + .22), (x1 + .22, z0 - .22)), ((x0 - .22, z0 - .22), (x0 - .22, z1 + .22))):      # upstand and drip edge
        bar('house', 'wall', (a[0], y1 + .28, a[1]), (b[0], y1 + .28, b[1]), .14, .20)
        bar('house', 'steel', (a[0], y1 + .39, a[1]), (b[0], y1 + .39, b[1]), .20, .022)
    control_room(x0 + t, x1 - t, z0 + t, z1 - t, y0 + .10, 2.86)
    # windows: steel frames set back in the reveal, one blind half down, sills with drip marks
    for k, (a, b) in enumerate(W):
        z = z1 - .13
        for x in (a + .025, b - .025, (a + b) / 2 + (.32 if k else -.32)):
            box('house', 'steel', (x, (wy0 + wy1) / 2, z), (.05, wy1 - wy0, .07), 0)
        for y in (wy0 + .025, wy1 - .025, wy1 - .36):
            box('house', 'steel', ((a + b) / 2, y, z), (b - a, .05, .07), 0)
        box('house', 'galv', ((a + b) / 2, wy0 - .015, z1 + .05), (b - a + .16, .035, .24), .006)
        box('house', 'wall', ((a + b) / 2, wy1 + .10, z1 + .05), (b - a + .30, .10, .14), .01)
    for i in range(9):                                       # louvre blind in the left window
        box('house', 'kit', (-11.9, 2.10 - i * .052, z1 - .20), (1.80, .040, .012), 0, cell=KC['c_frp'])
    # side towards the pad
    with M.at((x1, y0, -5.35), 90):
        w, h = 1.1, 2.2
        box('house', 'kit', (0, .06, .30), (1.7, .12, .70), .01, cell=KC['c_conc'])
        box('house', 'kit', (0, .125, .30), (1.3, .012, .5), 0, cell=KC['grate'])
        quad('house', 'kit', (-w / 2, .12, .035), (w / 2, .12, .035), (w / 2, .12 + h, .035), (-w / 2, .12 + h, .035), KC['door'])
        for s in (-1, 1):
            box('house', 'steel', (s * (w / 2 + .045), .12 + h / 2, .03), (.09, h + .09, .10), .008)
        box('house', 'steel', (0, .12 + h + .045, .03), (w + .18, .09, .10), .008)
        for a, b in ((-.80, .80),):                         # canopy: folded sheet on two brackets, gutter in front
            box('house', 'steel', (0, 2.68, .44), (b - a + .1, .030, .90), .004)
            box('house', 'steel', (0, 2.65, .89), (b - a + .1, .10, .025), .004)
        for s in (-1, 1):
            M.angle('house', 'steel', (s * .75, 2.64, .82), (s * .75, 2.28, .04), .035, .006)
            box('house', 'steel', (s * .75, 2.30, .02), (.09, .16, .03), .004)
        box('house', 'kit', (0, 2.60, .30), (.5, .07, .14), .01, cell=KC['c_gun'])
        box('house', 'signs', (0, 2.56, .30), (.42, .03, .10), 0, **SW('sodium'))
        lamp('AREA', (x1 + .30, y0 + 2.50, -5.35), (x1 + 1.3, y0, -5.35), .5, .25, (1, .55, .20), 46, 150)
        a = ASPECT['exit'] * .24
        box('house', 'kit', (1.25, 2.15, .05), (a + .04, .28, .08), .008, cell=KC['c_gun'])
        quad('house', 'signs', (1.25 - a / 2, 2.03, .092), (1.25 + a / 2, 2.03, .092), (1.25 + a / 2, 2.27, .092), (1.25 - a / 2, 2.27, .092), SG['exit'])
        with M.at((-1.35, 1.25, 0)):
            box('house', 'kit', (0, .1, .12), (.72, 1.12, .24), .012, cells={'Z': KC['cabinet']}, cell=KC['c_off2'])
            box('house', 'steel', (0, .68, .15), (.82, .02, .34), .004)
            for i in range(3):
                tube('house', 'steel', [(-.2 + i * .2, .66, .10), (-.2 + i * .2, 1.75 + .06 * i, .10)], .022, 8)
                box('house', 'steel', (-.2 + i * .2, 1.3, .055), (.075, .03, .10))
        for i in range(6):                                   # hose reel box and stencilled hazard strip
            pass
        box('house', 'kit', (1.32, 1.10, .10), (.60, .70, .20), .012, cells={'Z': KC['hosebox']}, cell=KC['c_red'])
        tube('house', 'kit', bend([(1.32, .75, .08), (1.32, .45, .08), (1.90, .45, .08), (1.90, .1, .08)], .08), .016, 7, cell=KC['c_rubber'])
    # conduits below the eaves: real pipes on clamps, one drops to a switch box
    for i, (r, m, q) in enumerate(((.034, 'galv', None), (.024, 'kit', 'c_off2'), (.024, 'kit', 'c_black'), (.040, 'steel', None))):
        y = 2.50 + i * .085
        end = -10.75 + i * .16 if i in (1, 2) else x0 + .1
        run = [(x1 - .10, y, z1 + .06), (end, y, z1 + .06)] + ([(end, 1.72, z1 + .06)] if i in (1, 2) else [])
        tube('house', m, bend(run, .07) if len(run) > 2 else run, r, 9, cell=q and KC[q])
    for x in np.arange(x0 + .5, x1, 1.18):
        box('house', 'galv', (x, 2.63, z1 + .015), (.045, .36, .03), .004)
        for i in range(4):
            box('house', 'galv', (x, 2.50 + i * .085, z1 + .07), (.040, .07, .10), 0)
    box('house', 'kit', (-10.51, 1.56, z1 + .07), (.44, .40, .14), .01, cells={'Z': KC['jbox']}, cell=KC['c_off2'])
    tube('house', 'kit', bend([(-10.51, 1.36, z1 + .06), (-10.51, .62, z1 + .06), (-8.6, .62, z1 + .06), (-8.6, .40, z1 + .06)], .06), .014, 7, cell=KC['c_black'])
    # downpipe with hopper head and shoe
    tube('house', 'galv', bend([(x1 - .16, y1, z1 + .22), (x1 - .16, 2.86, z1 + .09), (x1 - .16, .04, z1 + .09), (x1 - .16, -.18, z1 + .30)], .10), .045, 12)
    box('house', 'galv', (x1 - .16, y1 - .02, z1 + .20), (.22, .20, .16), .02)
    for y in (.5, 1.5, 2.4):
        box('house', 'steel', (x1 - .16, y, z1 + .05), (.13, .035, .12), .004)
    # condensers on wall brackets with their pipes
    for x, w in ((-8.55, .80), (-11.85, .95)):
        unit('house', (x, .20, z1 + .30), 0, w, .66, .32)
        for s in (-1, 1):
            M.angle('house', 'steel', (x + s * w * .36, .15, z1 + .01), (x + s * w * .36, .15, z1 + .48), .04, .006)
            bar('house', 'steel', (x + s * w * .36, .14, z1 + .44), (x + s * w * .36, -.16, z1 + .02), .03, .012)
        tube('house', 'kit', bend([(x + w / 2 + .02, .32, z1 + .22), (x + w / 2 + .12, .32, z1 + .22), (x + w / 2 + .12, .32, z1 + .05), (x + w / 2 + .12, .86, z1 + .05)], .05), .020, 7, cell=KC['c_rubber'])
    # chilled water mains: flange on the cooling tower, sweep, valve, flange on the wall
    for i, (y, q, z) in enumerate(((.62, 'c_blue', -2.35), (.98, 'c_off', -2.05))):
        xw = -12.98 + i * .34
        tube('house', 'kit', bend([(-13.56, y, z), (xw, y, z), (xw, y, z1 - .02)], .20, 7), .085, 16, cell=KC[q])
        flange('house', 'steel', (-13.53, y, z), (1, 0, 0), .085)
        flange('house', 'steel', (xw, y, z1 + .03), (0, 0, 1), .085)
        flange('house', 'steel', (xw, y, z - .42), (0, 0, 1), .085)
        tube('house', 'steel', [(xw, y, z - .48), (xw, y, z - .72)], .115, 14, caps=True)
        wheel('house', (xw, y + .30, z - .60), (0, 1, 0), .11)
        box('house', 'steel', (xw, (y + y0) / 2 - .05, z - .25), (.05, y - y0 - .08, .05))
        box('house', 'steel', (xw, y0 + .01, z - .25), (.20, .02, .20))
    # ladder between the windows, hoops over the edge
    for s in (-.21, .21):
        tube('house', 'steel', bend([(-10.5 + s, -.18, z1 + .30), (-10.5 + s, 3.72, z1 + .30), (-10.5 + s, 3.72, z1 - .55), (-10.5 + s, 3.4, z1 - .55)], .18), .020, 8)
        for y in (.2, 2.45):
            box('house', 'steel', (-10.5 + s, y, z1 + .15), (.03, .05, .30))
    for i in range(12):
        tube('house', 'steel', [(-10.71, .10 + i * .30, z1 + .30), (-10.29, .10 + i * .30, z1 + .30)], .012, 6)
    water_tank(-11.95, y1 + .20, -5.95)
    roof_sign(y1 + .20, z1 - .42)
    # mast with dishes and a red lamp
    mx, mz, my = -8.1, -6.9, y1 + .2
    tube('thin', 'galv', [(mx, my, mz), (mx, my + 4.2, mz)], .038, 10)
    for q in (30, 150, 270):
        M.cable('thin', 'kit', (mx, my + 3.2, mz), (mx + 1.0 * math.cos(math.radians(q)), my + .02, mz + .75 * math.sin(math.radians(q))), .02, .006, 4, 4, **KIT_('c_black'))
    for y, ry in ((1.5, 25), (2.3, -30)):
        with M.at((mx, my + y, mz), ry, -15):
            M.at((0, 0, .15), 0, 90)
            M.lathe('house', 'kit', [(0, -.015), (.16, .005), (.30, .06), (.365, .12), (.36, .12), (.30, .075), (.16, .02), (0, 0)], 24, cell=KC['c_off2'])
            M.stack.pop()
            tube('thin', 'kit', [(0, -.25, .20), (0, 0, .52)], .010, 6, **KIT_('c_gun'))
            box('thin', 'kit', (0, 0, .54), (.05, .05, .09), .01, **KIT_('c_off2'))
    for k in range(7):
        tube('thin', 'kit', [(mx - .5 + .05 * k, my + 3.0 + k * .13, mz), (mx + .5 - .05 * k, my + 3.0 + k * .13, mz)], .006, 5, **KIT_('c_zinc'))
    with M.at((mx, my + 4.2, mz)):
        M.lathe('thin', 'signs', [(.05, 0), (.055, .10), (.03, .15), (0, .16)], 12, **SW('red'))


def control_room(x0, x1, z0, z1, y0, y1):
    """Pad control behind the windows: racks, lockers, desk with live monitors, tubes on the ceiling."""
    r = np.random.default_rng(12)
    k = lambda c, p, s, b=0.0, **a: box('house', 'kit', p, s, b, cell=KC[c], **a)
    zb = z0 + .26
    for cx in (x0 + .75, x1 - .85):                          # shelves full of parts
        for sx in (-.55, .55):
            for sz in (-.2, .2):
                box('house', 'steel', (cx + sx, y0 + 1.0, zb + sz), (.04, 2.0, .04))
        for i in range(5):
            y = y0 + .08 + i * .47
            box('house', 'steel', (cx, y, zb), (1.14, .025, .46))
            x = cx - .5
            if i == 2:                                       # one board is full of files
                box('house', 'kit', (cx, y + .20, zb + .02), (1.04, .36, .26), 0, cells={'Z': KC['binders']}, cell=KC['c_off2'])
                continue
            while x < cx + .40 and i < 4:
                n = ('carton', 'carton2', 'crate', 'crate2', 'toolbox', 'carton')[int(r.integers(6))]
                w = r.uniform(.24, .40)
                h = min(w * KIT['cells'][n][5] / KIT['cells'][n][4], .40)
                if x + w > cx + .54:
                    break
                box('house', 'kit', (x + w / 2, y + .013 + h / 2, zb + r.uniform(-.02, .06)), (w, h, .32), 0, ry=r.uniform(-5, 5), cells={'Z': KC[n], 'x': KC[n], 'X': KC[n]}, cell=KC['c_dark' if n[1] == 'r' else 'c_frp'])
                x += w + r.uniform(.02, .08)
    for i in range(3):                                       # lockers
        x = x0 + 1.75 + i * .42
        box('house', 'kit', (x, y0 + .95, zb), (.40, 1.9, .46), .008, cells={'Z': KC['locker']}, cell=KC['c_green'])
    # desk with three screens under a planning board
    dx = x1 - 2.55
    k('c_frp', (dx, y0 + .74, zb + .22), (1.75, .04, .72), .006)
    box('house', 'kit', (dx, y0 + .37, zb + .30), (1.66, .70, .54), .008, cells={'Z': KC['counter']}, cell=KC['c_off2'])
    for i, n in enumerate(('mon1', 'mon2', 'mon3')):
        with M.at((dx - .56 + i * .56, y0 + 1.02, zb + .10), -14 * (i - 1) * -1):
            k('c_black', (0, 0, 0), (.52, .33, .03), .006)
            quad('house', 'signs', (-.245, -.150, .017), (.245, -.150, .017), (.245, .150, .017), (-.245, .150, .017), SG[n])
            k('c_black', (0, -.21, -.02), (.06, .12, .04))
    k('c_dark', (dx - .1, y0 + .77, zb + .42), (.44, .02, .15))
    k('c_orange', (dx + .62, y0 + .81, zb + .40), (.08, .10, .08))
    box('house', 'kit', (dx, y0 + 1.72, z0 + .02), (1.6, .72, .03), 0, cells={'Z': KC['board']}, cell=KC['c_zinc'])
    with M.at((dx - .15, y0, zb + 1.05), 200):               # chair
        k('c_black', (0, .46, 0), (.46, .07, .46), .03)
        k('c_black', (0, .82, -.22), (.42, .50, .06), .02)
        tube('house', 'kit', [(0, .10, 0), (0, .44, 0)], .028, 8, cell=KC['c_gun'])
        for q in range(5):
            a = q * 1.2566
            bar('house', 'kit', (0, .10, 0), (.28 * math.cos(a), .05, .28 * math.sin(a)), .04, .03, cell=KC['c_gun'])
    # window side: work bench with things on it, a hanging lamp, cable tray
    k('c_conc', (x0 + 1.55, y0 + .92, z1 - .34), (2.0, .05, .52))
    for x, n, w, a in ((.62, 'toolbox', .46, 8), (1.16, 'carton', .34, -12), (1.62, 'crate', .36, 4), (2.12, 'toolbox', .34, -20)):
        h = w * KIT['cells'][n][5] / KIT['cells'][n][4]
        box('house', 'kit', (x0 + x, y0 + .945 + h / 2, z1 - .32), (w, h, .24), .006, ry=a, cells={q: KC[n] for q in 'xXzZ'}, cell=KC['c_dark'])
    for x in (x0 + 1.5, x1 - 1.6):
        k('c_white', (x, y1 - .06, (z0 + z1) / 2), (.16, .06, 1.5))
        box('house', 'signs', (x, y1 - .105, (z0 + z1) / 2), (.07, .035, 1.42), 0, **SW('tubew'))
    box('house', 'steel', ((x0 + x1) / 2, y1 - .22, z1 - .55), (x1 - x0 - .1, .05, .26))
    lamp('AREA', ((x0 + x1) / 2, y1 - .16, (z0 + z1) / 2), ((x0 + x1) / 2, y0, (z0 + z1) / 2 - .2), 3.6, .8, (1, .72, .42), 8.5, 170)
    lamp('AREA', (dx, y0 + 1.05, zb + .16), (dx, y0 + 1.0, z1), 1.5, .3, (.35, .75, 1), 3.0, 170)


def water_tank(x, y, z):
    """Riveted steel tank on a frame: hoops, seams, conical lid, ladder, riser with valve."""
    R0, a, b = 1.12, .78, 2.95
    with M.at((x, y, z)):
        for sx in (-.78, .78):
            for sz in (-.78, .78):
                M.ibeam('house', 'steel', (sx, 0, sz), (sx, a - .16, sz), .12, .12, (0, 0, 1), .014)
                box('house', 'steel', (sx, .012, sz), (.28, .024, .28))
            M.ibeam('house', 'steel', (sx, a - .09, -1.05), (sx, a - .09, 1.05), .10, .15)
        for sz in (-.78, .78):
            M.angle('house', 'steel', (-.78, .05, sz), (.78, a - .2, sz), .05, .007)
            M.angle('house', 'steel', (.78, .05, sz), (-.78, a - .2, sz), .05, .007)
        M.lathe('house', 'galv', [(R0 * .98, a), (R0, a + .02), (R0, b), (R0 + .07, b), (R0 + .07, b + .035), (R0 * .62, b + .30), (.27, b + .44)], 40)
        M.lathe('house', 'kit', [(R0 + .004, a + .92), (R0 + .004, a + 1.20)], 40, cell=KC['c_blue'])
        M.lathe('house', 'kit', [(.27, b + .42), (.27, b + .50), (.30, b + .50), (.30, b + .54), (0, b + .57)], 20, cell=KC['c_gun'])
        for k, h in enumerate((a + .05, a + .56, a + 1.07, a + 1.58, b - .04)):
            M.lathe('house', 'steel', [(R0, h - .028), (R0 + .030, h - .024), (R0 + .030, h + .024), (R0, h + .028)], 40)
            for i in range(20):
                q = (i + .5 * (k % 2)) / 20 * 2 * math.pi
                if math.sin(q) > -.35:                       # camera side only
                    p = Vector(((R0 + .030) * math.cos(q), h, (R0 + .030) * math.sin(q)))
                    tube('house', 'kit', [p, p + Vector((math.cos(q), 0, math.sin(q))) * .014], .013, 6, caps=True, cell=KC['c_bolt'])
        for q in (35, 125, 80, 340):                         # weld seams
            c, s = math.cos(math.radians(q)), math.sin(math.radians(q))
            box('house', 'steel', (R0 * c, (a + b) / 2, R0 * s), (.02, b - a, .045), 0, ry=-q)
        for s in (-.17, .17):                                # ladder
            tube('house', 'steel', bend([(R0 + .16, .0, s + .2), (R0 + .16, b + .45, s + .2), (R0 - .35, b + .45, s + .2)], .16), .016, 7)
        for i in range(11):
            tube('house', 'steel', [(R0 + .16, .12 + i * .29, .03), (R0 + .16, .12 + i * .29, .37)], .010, 5)
        tube('house', 'galv', bend([(-.35, 0, 1.0), (-.35, a + .25, 1.42), (-.35, b - .2, 1.24), (-.35, b - .2, .8)], .16), .040, 12)      # riser
        tube('house', 'galv', bend([(.32, a + .02, .4), (.32, .35, .4), (.32, .35, 1.35), (1.55, .35, 1.35), (1.55, 0, 1.35)], .14), .052, 12)      # outlet
        for p, d in (((.32, .35, .85), (0, 0, 1)), ((1.12, .35, 1.35), (1, 0, 0))):
            flange('house', 'steel', p, d, .052, 6)
        wheel('house', (.72, .60, 1.35), (0, 1, 0), .10)
        tube('house', 'steel', [(.62, .35, 1.35), (.82, .35, 1.35)], .085, 12, caps=True)
        box('house', 'kit', (.42, (a + b) / 2, R0 - .02), (.05, 1.7, .06), 0, cell=KC['c_white'])
        box('house', 'kit', (.42, a + 1.32, R0 + .015), (.09, .035, .03), 0, cell=KC['c_red'])


def roof_sign(y, z):
    """The pad's own number in cyan tube on a steel frame: the visible source of the cold light on the left."""
    f = bpy.data.fonts.load('/System/Library/Fonts/Avenir Next.ttc')
    with M.at((-10.25, y, z), 14):
        for x in (-2.0, -.7, .7, 2.0):
            box('sign', 'steel', (x, .80, -.05), (.06, 1.75, .06))
            bar('sign', 'steel', (x, 1.45, -.06), (x, .02, -.85), .05, .05)
            box('sign', 'steel', (x, .01, -.05), (.18, .02, .18))
        for h in (.34, 1.60):
            box('sign', 'steel', (0, h, 0), (4.35, .06, .05))
        with M.at((0, .97, .06)):
            M.text('sign', 'steel', 'NH-07', f, 1.42, .09)
            M.at((0, 0, .085))
            M.text('neon', 'signs', 'NH-07', f, 1.42, tube=.020, res=2, **SW('cyan'))
            M.stack.pop()
        box('sign', 'kit', (1.75, .16, .05), (.42, .22, .14), .01, cell=KC['c_gun'])


def flood(p, t, c, L, reach, spread=70):
    """Working light: yoke, housing, bright lens, the light itself and its beam in the mist."""
    p, t = Vector(p), Vector(t)
    d = (t - p).normalized()
    ry = math.degrees(math.atan2(d.x, d.z))
    rx = math.degrees(math.asin(-d.y))
    with M.at(p, ry):
        for s in (-1, 1):
            bar('thin', 'galv', (s * .20, -.22, 0), (s * .20, .03, 0), .03, .012)
        bar('thin', 'galv', (-.21, -.22, 0), (.21, -.22, 0), .03, .012)
        bar('thin', 'galv', (0, -.55, 0), (0, -.22, 0), .05, .05)
    with M.at(p, ry, rx):
        box('sign', 'kit', (0, 0, -.01), (.36, .26, .14), .02, **KIT_('c_gun'))
        quad('neon', 'signs', (-.155, -.105, .062), (.155, -.105, .062), (.155, .105, .062), (-.155, .105, .062), SG['sw_flood'])
        for i in range(5):
            box('sign', 'kit', (-.14 + i * .07, 0, -.10), (.012, .22, .06), 0, **KIT_('c_gun'))
    lamp('AREA', p + d * .10, t, .32, .22, c, L, spread)
    BEAMS.append((p + d * .06, p + d * reach, .15, reach * .26))


def practicals():
    flood((-7.30, 4.15, -6.75), (-2.0, 0, -1.0), (.80, .90, 1), 60, 4.2, 48)
    flood((7.6, 5.75, -5.75), (2.4, 0, -1.2), (1, .80, .56), 65, 4.6, 44)
    for x in (-12.95, -9.1):                                 # sodium wall packs on the machine room
        box('house', 'kit', (x, 2.36, -3.20), (.26, .13, .17), .015, **KIT_('c_gun'))
        quad('neon', 'signs', (x - .11, 2.292, -3.27), (x + .11, 2.292, -3.27), (x + .11, 2.292, -3.13), (x - .11, 2.292, -3.13), SG['sw_sodium'])
        lamp('AREA', (x, 2.27, -3.08), (x, 0, -2.75), .22, .12, (1, .50, .16), 85, 150)
        halo('sodium', x, 1.95, -2.95, 1.7, 1.7)
    # the neon close to the pad, as broad soft light on slab and steel
    lamp('AREA', (-10.25, 4.32, -3.45), (-2.6, 0, 0), 4.2, .9, (.04, .62, 1), 52)
    lamp('AREA', (-10.25, 5.0, -3.2), (-1.7, 0, .4), 3.4, .9, (.04, .55, 1), 5.0, 40)      # its far reach, up to the middle of the pad
    lamp('AREA', (-10.25, 4.5, -1.9), (-10.25, 1.4, -3.3), 4.2, .5, (.04, .62, 1), 60)      # its own wall, all of it baked
    lamp('AREA', (-9.4, 4.5, -4.6), (-11.9, 5.0, -5.9), 1.6, .8, (.05, .66, 1), 6.0, 140)


def scaffold():
    """Lattice frame with the building's own neon, right behind the pad."""
    X, z0, z1 = (7.6, 10.0, 12.4, 14.8), -7.25, -5.95
    top = 8.1
    for x in X:
        for z in (z0, z1):
            M.ibeam('sign', 'steel', (x, ROOF, z), (x, top, z), .13, .13, (0, 0, 1), .012)
            box('sign', 'galv', (x, ROOF + .02, z), (.36, .04, .36), .004)
            hbolts('thin', [(x + a * .13, ROOF + .04, z + b * .13) for a in (-1, 1) for b in (-1, 1)], .016, .022)
        for y in (2.35, 5.2, top - .08):
            M.angle('sign', 'steel', (x, y, z0), (x, y, z1), .07, .010)
        M.angle('sign', 'steel', (x, .1, z0), (x, 2.3, z1), .055, .008)
        M.angle('sign', 'steel', (x, 2.4, z1), (x, 5.1, z0), .055, .008)
        M.angle('sign', 'steel', (x, 5.2, z0), (x, 7.95, z1), .055, .008)
    for z in (z0, z1):
        for y in (2.35, 5.2, top - .08):
            M.ibeam('sign', 'steel', (X[0] - .1, y, z), (X[-1] + .1, y, z), .09, .13)
    for i in range(3):
        a, b = X[i], X[i + 1]
        for (p, q) in (((a, .05, z0), (b, 2.3, z0)), ((b, .05, z0), (a, 2.3, z0)), ((a, 2.4, z0), (b, 5.15, z0)), ((b, 5.25, z0), (a, 8.0, z0))):
            M.angle('sign', 'steel', p, q, .055, .008)
        # catwalk
        box('sign', 'kit', ((a + b) / 2, 2.44, (z0 + z1) / 2), (b - a, .04, 1.05), 0, cells={'Y': KC['mesh'], 'y': KC['mesh']}, cell=KC['c_zinc'])
    for y in (2.98, 3.44):
        tube('thin', 'galv', [(X[0], y, z1 + .02), (X[-1], y, z1 + .02)], .020, 8)
    # lettering: dark channel letters, tube in front
    f1 = bpy.data.fonts.load('/System/Library/Fonts/ヒラギノ角ゴシック W7.ttc')
    f2 = bpy.data.fonts.load('/System/Library/Fonts/Avenir Next.ttc')
    zf = z1 + .13
    for i, ch in enumerate('高嶺'):
        with M.at((9.55 + i * 3.15, 6.35, zf)):
            M.text('sign', 'steel', ch, f1, 2.9, .10)
            M.at((0, 0, .11))
            M.text('neon', 'signs', ch, f1, 2.9, tube=.019, res=2, **SW('magenta'))
            M.stack.pop()
        for y in (5.3, 7.5):
            box('sign', 'steel', (9.55 + i * 3.15, y, zf - .09), (2.5, .05, .05))
    with M.at((11.15, 4.15, zf)):
        M.text('sign', 'steel', 'TAKANE TOWER', f2, .82, .07)
        M.at((0, 0, .085))
        M.text('neon', 'signs', 'TAKANE TOWER', f2, .82, tube=.012, res=2, **SW('tubew'))
        M.stack.pop()
    for y in (3.92, 4.40):
        box('sign', 'steel', (11.15, y, zf - .07), (6.9, .04, .04))
    # transformers and feed cables
    for x in (8.4, 11.6, 13.6):
        box('sign', 'kit', (x, 2.72, z0 + .35), (.44, .50, .26), .012, cells={'Z': KC['jbox']}, cell=KC['c_off2'])
        M.cable('thin', 'kit', (x, 2.95, z0 + .35), (x + .7, 5.2, z1), -.25, .012, 8, 5, **KIT_('c_rubber'))
    for y, r, q in ((7.9, .010, .35), (7.72, .007, .50)):    # feed from the mast, above every sign in the fight view
        M.cable('thin', 'kit', (7.6, y, z0), (-8.1, y - 1.05, -6.9), q, r, 24, 5, **KIT_('c_rubber'))
    lamp('AREA', (11.1, 6.3, z1 + .45), (2.8, 0, .2), 5.6, 1.4, (1, .05, .40), 48)
    lamp('AREA', (10.9, 6.6, z1 + .5), (2.0, 0, .4), 3.4, .9, (1, .06, .45), 5.0, 40)
    lamp('AREA', (11.1, 4.2, z1 + .40), (9.5, -1, 1.5), 6.0, .5, (1, .84, .62), .8)
    # base: distribution boards behind the frame legs
    for i, x in enumerate((8.35, 9.35, 11.0)):
        box('sign', 'kit', (x, ROOF + .80, z0 + .42), (.9, 1.4, .42), .012, cells={'Z': KC['cabinet']}, cell=KC['c_off2'])
        box('sign', 'wall', (x, ROOF + .05, z0 + .42), (1.0, .10, .5), .01)
    tube('thin', 'galv', [(8.35, ROOF + 1.5, z0 + .42), (8.35, 2.45, z0 + .42)], .03, 8)
    tube('thin', 'galv', [(9.35, ROOF + 1.5, z0 + .42), (9.35, 2.45, z0 + .42)], .03, 8)


def plant():
    """Chillers and duct on the right, cooling tower and stores on the left."""
    for z in (-3.0, .4):
        with M.at((14.5, ROOF, z), -90):
            box('plant', 'wall', (0, .08, 0), (3.1, .16, 2.3), .02)
            c = KC['louvre']
            box('plant', 'kit', (0, 1.16, 0), (2.9, 1.9, 2.0), .0, skip='yY')
            M.groups['plant']['kit'].pop()
            for r, w, d in ((0, 2.9, 2.0), (180, 2.9, 2.0), (90, 2.0, 2.9), (-90, 2.0, 2.9)):
                with M.at((0, 0, 0), r):
                    n = 2 if w > 2.5 else 1
                    for i in range(n):
                        a, b = -w / 2 + w / n * i, -w / 2 + w / n * (i + 1)
                        quad('plant', 'kit', (a, .22, d / 2), (b, .22, d / 2), (b, 1.42, d / 2), (a, 1.42, d / 2), c if r % 180 == 0 else KC['panel'])
                        quad('plant', 'kit', (a, 1.42, d / 2), (b, 1.42, d / 2), (b, 2.10, d / 2), (a, 2.10, d / 2), (KC['panel'][0], KC['panel'][1], KC['panel'][2], KC['panel'][1] + (KC['panel'][3] - KC['panel'][1]) * .5))
                    for s in (-1, 1):
                        box('plant', 'galv', (s * w / 2, 1.16, d / 2), (.07, 1.96, .07), .008)
                    box('plant', 'galv', (0, 2.12, d / 2), (w + .06, .07, .07), .008)
                    box('plant', 'galv', (0, .20, d / 2), (w + .06, .07, .07), .008)
            quad('plant', 'kit', (-1.45, 2.12, 1.0), (1.45, 2.12, 1.0), (1.45, 2.12, -1.0), (-1.45, 2.12, -1.0), KC['c_off2'])
            for i in range(2):
                with M.at((-.72 + i * 1.44, 2.12, 0)):
                    M.lathe('plant', 'galv', [(.62, 0), (.60, .22), (.63, .26), (.57, .26), (.57, .10)], 32)
                    quad('plant', 'kit', (-.57, .20, .57), (.57, .20, .57), (.57, .20, -.57), (-.57, .20, -.57), KC['fan'])
    # rectangular duct with flanges, elbow down
    for a, b in (((14.6, 1.0, 2.2), (14.6, 1.0, 7.6)), ((14.6, 1.0, 8.05), (16.2, 1.0, 8.05))):
        bar('plant', 'galv', a, b, .85, .65, bevel=.012)
        A, C = Vector(a), Vector(b)
        n = int((C - A).length / 1.2)
        for i in range(n + 1):
            p = A.lerp(C, i / n)
            d = (C - A).normalized() * .022
            bar('plant', 'steel', p - d, p + d, .95, .75)
    box('plant', 'galv', (14.6, 1.0, 7.95), (.95, .72, .85), .02)
    for z in (3.0, 5.0, 7.0):
        for s in (-.36, .36):
            box('plant', 'steel', (14.6 + s, .17, z), (.05, 1.0, .05))
        box('plant', 'steel', (14.6, .64, z), (.9, .05, .05))
    # cooling tower
    with M.at((-15.0, ROOF, -1.6)):
        box('plant', 'wall', (0, .12, 0), (3.2, .24, 3.2), .02)
        for r in range(4):
            with M.at((0, 0, 0), 90 * r):
                quad('plant', 'kit', (-1.4, .55, 1.12), (1.4, .55, 1.12), (1.4, 2.1, 1.12), (-1.4, 2.1, 1.12), KC['c_black'])
                for i in range(14):                           # fill louvres, tilted outwards, each one a sheet with a folded lip
                    y = .62 + i * .108
                    quad('plant', 'steel', (-1.36, y - .055, 1.40), (1.36, y - .055, 1.40), (1.36, y + .055, 1.25), (-1.36, y + .055, 1.25))
                    quad('plant', 'galv', (-1.36, y - .070, 1.402), (1.36, y - .070, 1.402), (1.36, y - .055, 1.402), (-1.36, y - .055, 1.402))
                for x in (-.70, 0, .70):
                    box('plant', 'galv', (x, 1.33, 1.40), (.05, 1.56, .05), 0)
                quad('plant', 'kit', (-1.4, .24, 1.41), (1.4, .24, 1.41), (1.4, .55, 1.41), (-1.4, .55, 1.41), KC['skirt'])
                quad('plant', 'kit', (-1.4, 2.1, 1.41), (1.4, 2.1, 1.41), (1.4, 2.75, 1.41), (-1.4, 2.75, 1.41), (KC['corr'][0], KC['corr'][1], KC['corr'][2], KC['corr'][1] + (KC['corr'][3] - KC['corr'][1]) * .3))
                box('plant', 'galv', (1.4, 1.5, 1.4), (.09, 2.55, .09), .01)
        quad('plant', 'kit', (-1.4, 2.75, 1.4), (1.4, 2.75, 1.4), (1.4, 2.75, -1.4), (-1.4, 2.75, -1.4), KC['c_off2'])
        with M.at((0, 2.75, 0)):
            M.lathe('plant', 'galv', [(1.12, 0), (1.02, .30), (1.08, .62), (1.02, .62), (.97, .30)], 40)
            quad('plant', 'kit', (-1.0, .5, 1.0), (1.0, .5, 1.0), (1.0, .5, -1.0), (-1.0, .5, -1.0), KC['fan'])
    # stores: gas bottles in a cage, pallet with covered goods
    with M.at((-15.4, ROOF, 2.4), 78):
        box('plant', 'kit', (0, .55, 0), (1.9, 1.10, 1.2), .03, cell=KC['corr'])
        box('plant', 'kit', (0, 1.13, 0), (2.0, .06, 1.3), .01, cell=KC['c_blue'])
        box('plant', 'kit', (0, .04, 0), (2.0, .08, 1.3), .01, cell=KC['c_dark'])
    for i in range(4):
        with M.at((-16.2 + i * .30, ROOF, 4.6)):
            M.lathe('plant', 'kit', [(.115, 0), (.115, 1.15), (.09, 1.27), (.04, 1.34), (.035, 1.44), (0, 1.45)], 16, cell=KC[('c_green', 'c_off2', 'c_off2', 'c_orange')[i]])
    # flood mast that carries the key light, behind the camera
    tube('plant', 'galv', [(-10.6, ROOF, 9.6), (-10.6, 8.2, 9.6)], .11, 14)
    M.ibeam('plant', 'steel', (-10.6, 7.6, 9.6), (-6.4, 7.6, 7.9), .14, .20)
    with M.at((-6.4, 7.0, 7.7), -38, -38):
        box('plant', 'kit', (0, 0, 0), (1.9, 1.3, .16), .02, cell=KC['c_gun'])
        quad('plant', 'kit', (-.9, -.6, .085), (.9, -.6, .085), (.9, .6, .085), (-.9, .6, .085), KC['c_white'])


def host():
    """The tower's own upper block behind the camera: soft window light, long reflections."""
    z = 11.6
    n = 9
    for i in range(n):
        x0, x1 = -17.4 + i * 34.8 / n, -17.4 + (i + 1) * 34.8 / n
        box('host', 'wall', ((x0 + x1) / 2, 4.6, z + .3), (x1 - x0 - .03, 10, .6), .02)
        cell = ('wincool', 'winwarm', 'wincool', 'wincool', 'windark', 'wincool', 'winwarm', 'wincool', 'windark')[i]
        for y in (.9, 4.4):
            if y < 2 and i in (1, 6):
                continue
            quad('host', 'kit', (x1 - .45, y, z - .03), (x0 + .45, y, z - .03), (x0 + .45, y + 2.0, z - .03), (x1 - .45, y + 2.0, z - .03), KC[cell if y > 2 else 'windark'])
            box('host', 'galv', ((x0 + x1) / 2, y - .05, z - .08), (x1 - x0 - .7, .07, .22), .01)
    box('host', 'wall', (0, 9.75, z + .1), (35.2, .3, 1.4), .02)
    for x in (-11.6, 0.0, 11.6):                             # sheltered light bands under the cornice
        box('host', 'galv', (x, 8.35, z - .20), (8.2, .28, .34), .02)
        quad('host', 'signs', (x + 4, 8.18, z - .38), (x - 4, 8.18, z - .38), (x - 4, 8.18, z - .04), (x + 4, 8.18, z - .04), SG['sw_cool'])
        lamp('AREA', (x, 7.9, z - .42), (x * .4, .8, 0), 8, 1.0, (.80, .90, 1), .75)
    for s in (-1, 1):                                        # wing walls close the corners
        box('host', 'wall', (s * 17.25, 2.0, z - 1.4), (.6, 4.6, 3.0), .02)


# ------------------------------------------------------------------- the city
EYES = [Vector(p) for p in ((0, 0, 7), (-12, 0, 5), (12, 0, 5))]


def facade(g, kind, a, b, y0, y1, ou, ov):
    """One wall from a to b (x, z), counter-clockwise seen from above; skipped when no camera can see it."""
    ax, az, bx, bz = *a, *b
    n = Vector((-(bz - az), 0, bx - ax))
    T = TURN.inverted()
    if all((T @ e - Vector((ax, 0, az))).dot(n) < 0 for e in EYES):
        return False
    L = math.dist(a, b)
    k = max(1, round(L / 3)) / 12
    quad(g, f'fac_{kind}', (ax, y0, az), (bx, y0, bz), (bx, y1, bz), (ax, y1, az), (ou, ov + y0 / 36, ou + k, ov + y1 / 36))
    return True


WALLS = []                                                  # facades with depth: their picture pieces share one lightmap chart


def deep_facade(g, kind, a, b, y0, y1, seed):
    """The same picture tiles, cut up and set at their true depth: balconies are rooms behind a parapet, windows sit in
    reveals with sills, fins stand proud. Every bay takes a random cell of the tile, so no pattern repeats."""
    A = Vector((a[0], 0, a[1]))
    e = Vector((b[0] - a[0], 0, b[1] - a[1]))
    L = e.length
    e /= L
    n = Vector((-e.z, 0, e.x))
    T = TURN.inverted()
    if all((T @ q - A).dot(n) < 0 for q in EYES):
        return False
    r = np.random.default_rng(seed)
    m, f = 'fac_' + kind, dict(a=3.6, b=3.0, c=3.0, d=4.0)[kind]
    p = lambda u, y, d=0.0: tuple(A + e * u + n * d + Vector((0, y, 0)))
    R3 = TURN.to_3x3()
    WALLS.append((TURN @ A, R3 @ e, R3 @ n, L, y0 - 1, y1 + 1))
    rows = max(1, round((y1 - y0) / f))

    def pic(i, j, bay, wide, u, y, x0, x1, h0, h1, d=0.0):   # part x0..x1, h0..h1 of the tile cell (i, j), metres of the tile
        k = wide / bay
        quad(g, m, p(u + x0 * k, y + h0, d), p(u + x1 * k, y + h0, d), p(u + x1 * k, y + h1, d), p(u + x0 * k, y + h1, d), ((i * bay + x0) / 36, (j * f + h0) / 36, (i * bay + x1) / 36, (j * f + h1) / 36))
    if kind == 'b':
        nb = max(1, round(L / 6))
        w, D = L / nb, -1.25
        for k in range(nb):
            col = 2 if nb > 2 and k % 5 == 2 else (0, 1, 5, 3, 4, 3)[int(r.integers(6))]
            for q in range(rows):
                y, u, j = y0 + q * f, k * w, int(r.integers(12))
                if col == 2:
                    pic(2, j, 6, w, u, y, 0, 6, -.15, 2.85)
                    continue
                c = col if r.random() < .5 else {0: 1, 1: 5, 5: 0, 3: 4, 4: 3}[col]
                pic(c, j, 6, w, u, y, 0, 6, -.15, 1.15)
                pic(c, j, 6, w, u, y, .12, 5.88, 1.15, 2.85, D)
                s0, s1 = .12 * w / 6, 5.88 * w / 6
                pic(c, j, 6, w, u, y, 0, .12, 1.15, 2.85)
                pic(c, j, 6, w, u, y, 5.88, 6, 1.15, 2.85)
                quad(g, 'wall', p(u + s0, y + 1.15), p(u + s0, y + 1.15, D), p(u + s0, y + 2.85, D), p(u + s0, y + 2.85))
                quad(g, 'wall', p(u + s1, y + 1.15, D), p(u + s1, y + 1.15), p(u + s1, y + 2.85), p(u + s1, y + 2.85, D))
                if y + 2.85 > .5:
                    quad(g, 'wall', p(u + s0, y + 2.85, D), p(u + s1, y + 2.85, D), p(u + s1, y + 2.85), p(u + s0, y + 2.85))
                if y + 1.15 < 4.5:                            # looking down: top of the parapet, floor and wall behind it
                    quad(g, 'steel', p(u, y + 1.15, .02), p(u + w, y + 1.15, .02), p(u + w, y + 1.15, -.10), p(u, y + 1.15, -.10))
                    quad(g, 'wall', p(u + s0, y + .15), p(u + s1, y + .15), p(u + s1, y + .15, D), p(u + s0, y + .15, D))
                    quad(g, 'wall', p(u + s0, y + .15, D), p(u + s1, y + .15, D), p(u + s1, y + 1.15, D), p(u + s0, y + 1.15, D))
        return True
    if kind == 'c':
        nb = max(1, round(L / 3))
        w, D = L / nb, -.32
        for k in range(nb):
            for q in range(rows):
                y, u = y0 + q * f, k * w
                j, i = int(r.integers(4)) * 3 + (rows - q) % 3, int(r.integers(6)) * 2 + k % 2
                ww, h, h0 = (1.75, 1.35, .95) if (i + j // 4) % 3 else (.9, 1.1, 1.15)
                x0, x1, h1 = (3 - ww) / 2, (3 + ww) / 2, h0 + h
                for v in ((0, x0, 0, 3), (x1, 3, 0, 3), (x0, x1, 0, h0), (x0, x1, h1, 3)):
                    pic(i, j, 3, w, u, y, *v)
                pic(i, j, 3, w, u, y, x0, x1, h0, h1, D)
                t0, t1 = u + x0 * w / 3, u + x1 * w / 3
                quad(g, 'wall', p(t0, y + h0), p(t0, y + h0, D), p(t0, y + h1, D), p(t0, y + h1))
                quad(g, 'wall', p(t1, y + h0, D), p(t1, y + h0), p(t1, y + h1), p(t1, y + h1, D))
                if y + h1 > .5:
                    quad(g, 'wall', p(t0, y + h1, D), p(t1, y + h1, D), p(t1, y + h1), p(t0, y + h1))
                if y + h0 < 4.5:
                    quad(g, 'wall', p(t0, y + h0), p(t1, y + h0), p(t1, y + h0, D), p(t0, y + h0, D))
                v = r.random()
                if v < .5:                                    # sill
                    quad(g, 'galv', p(t0 - .1, y + h0 - .10, .16), p(t1 + .1, y + h0 - .10, .16), p(t1 + .1, y + h0, .16), p(t0 - .1, y + h0, .16))
                    quad(g, 'galv', p(t0 - .1, y + h0, .16), p(t1 + .1, y + h0, .16), p(t1 + .1, y + h0), p(t0 - .1, y + h0))
                if v > .70:                                   # condenser on brackets
                    o = (t0 + t1) / 2 + r.uniform(-.2, .2)
                    with M.at(p(o, y + h0 - .52, .30), math.degrees(math.atan2(n.x, n.z))):
                        box(g, 'kit', (0, 0, 0), (.84, .60, .34), 0, cells={'Z': KC['panel'], 'x': KC['panel'], 'X': KC['panel'], 'Y': KC['c_off'], 'y': KC['c_dark']}, skip='z')
                        quad(g, 'kit', (-.38, -.26, .176), (.14, -.26, .176), (.14, .26, .176), (-.38, .26, .176), KC['fan'])
        for q in range(rows + 1):                             # string courses every third floor, downpipes
            if (rows - q) % 3 == 0:
                bar(g, 'wall', p(-.1, y0 + q * f, .10), p(L + .1, y0 + q * f, .10), .30, .34)
        for k in range(0, nb + 1, 4):
            bar(g, 'steel', p(min(max(k * w, .3), L - .3), y0, .12), p(min(max(k * w, .3), L - .3), y1, .12), .14, .14)
        return True
    nb = max(1, round(L / 3))                                 # office and tower: picture in panels of 12 m by 3 floors, fins and ledges stand off
    w = L / nb
    cols = 4
    for k in range(0, nb, cols):
        for q in range(0, rows, 3):
            i, j = int(r.integers(3)) * 4, int(r.integers(int(36 / f) - 2))
            c, t = min(cols, nb - k), min(3, rows - q)
            quad(g, m, p(k * w, y0 + q * f), p((k + c) * w, y0 + q * f), p((k + c) * w, y0 + (q + t) * f), p(k * w, y0 + (q + t) * f), (i / 12, j * f / 36, (i + c) / 12, (j + t) * f / 36))
    for k in range(nb + 1):
        if kind == 'a' and k % 2 == 0 or kind == 'd' and k % 4 in (1, 3):
            d = .30 if kind == 'a' else .75
            bar(g, 'steel', p(k * w, y0, d / 2), p(k * w, y1, d / 2), .16 if abs(n.x) > .5 else d, d if abs(n.x) > .5 else .16)
    if kind == 'a':
        for q in range(rows + 1):
            bar(g, 'steel', p(0, y0 + q * f, .12), p(L, y0 + q * f, .12), .24, .20)
    return True


def block(g, x, z, w, d, top, kind, ry=0, y0=None, clutter=1, crown=None, relief=False, seed=0):
    r = np.random.default_rng(int(abs(x * 13 + z * 7 + top)) + seed)
    D = max(12, math.hypot(x, z - 7) - max(w, d) * .7)
    y0 = max(STREET, min(top - 12, 2 - .19 * D - 14)) if y0 is None else y0
    c, s = math.cos(math.radians(ry)), math.sin(math.radians(ry))
    P = [(x + c * u + s * v, z - s * u + c * v) for u, v in ((-w / 2, d / 2), (w / 2, d / 2), (w / 2, -d / 2), (-w / 2, -d / 2))]
    ou, ov = r.integers(12) / 12, r.integers(12) / 12
    fl = dict(a=3.6, b=3.0, c=3.0, d=4.0)[kind]
    top = y0 + round((top - y0) / fl) * fl
    ov = round(ov * 36 / fl) * fl / 36 - (y0 / 36) % 1
    seen = [deep_facade(g, kind, P[i], P[(i + 1) % 4], y0, top, int(r.integers(1 << 30))) if relief else facade(g, kind, P[i], P[(i + 1) % 4], y0, top, ou + i * .25, ov) for i in range(4)]
    with M.at((x, top, z), ry):
        rm = 'roof'
        quad(g, rm, (-w / 2, 0, d / 2), (w / 2, 0, d / 2), (w / 2, 0, -d / 2), (-w / 2, 0, -d / 2))
        if D < 300 and top < 60:                             # parapet
            for a, b in (((-w / 2, 0, d / 2), (w / 2, 0, d / 2)), ((w / 2, 0, d / 2), (w / 2, 0, -d / 2)), ((-w / 2, 0, -d / 2), (w / 2, 0, -d / 2)), ((-w / 2, 0, -d / 2), (-w / 2, 0, d / 2))):
                bar(g, 'wall', Vector(a) + Vector((0, .45, 0)), Vector(b) + Vector((0, .45, 0)), .5, 1.1)
        if clutter and D < 300:
            n = int(clutter * (4 if D > 160 else 9))
            hx = r.uniform(.22, .34) * w
            sx, sz = r.uniform(-.25, .25) * w, r.uniform(-.25, .05) * d
            hh = r.uniform(3, 5.5)
            box(g, 'wall', (sx, hh / 2, sz), (hx, hh, d * .3), 0, skip='y')
            if top < 14:                                     # lamp by the roof door
                quad(g, 'signs', (sx - .5, hh - 1.0, sz + d * .15 + .06), (sx + .5, hh - 1.0, sz + d * .15 + .06), (sx + .5, hh - .75, sz + d * .15 + .06), (sx - .5, hh - .75, sz + d * .15 + .06), SG['sw_sodium'])
            for _ in range(n):
                a, b, q = r.uniform(-.42, .42) * w, r.uniform(-.42, .42) * d, r.random()
                if abs(a - sx) < hx / 2 + 1.2 and abs(b - sz) < d * .15 + 1.2:
                    continue
                if q < .5:
                    ww, hh2 = r.uniform(1.4, 3.4), r.uniform(1.0, 2.2)
                    box(g, 'kit', (a, hh2 / 2, b), (ww, hh2, 1.5), 0, skip='y', cells={'Y': KC['fan'], 'Z': KC['louvre'], 'x': KC['panel'], 'X': KC['panel']}, cell=KC['panel'])
                elif q < .72:
                    with M.at((a, 0, b)):
                        for u in (-1, 1):
                            for v in (-1, 1):
                                box(g, 'steel', (u * .9, .8, v * .7), (.12, 1.6, .12), 0, skip='yY')
                        box(g, 'kit', (0, 2.6, 0), (2.6, 2.0, 2.0), 0, cell=KC['frp'])
                else:
                    box(g, 'galv', (a, .5, b), (r.uniform(3, 9), .7, .8), 0, skip='y')
        if crown == 'spire':
            h = r.uniform(12, 30)
            tube(g, 'steel', [(0, 0, 0), (0, h * .5, 0), (0, h, 0)], [.7, .45, .16], 6)
            box(g, 'signs', (0, h + .4, 0), (.9, .9, .9), 0, **SW('red'))
        elif crown == 'line':
            for a, b in (((-w / 2, 0, d / 2), (w / 2, 0, d / 2)), ((w / 2, 0, d / 2), (w / 2, 0, -d / 2)), ((-w / 2, 0, -d / 2), (-w / 2, 0, d / 2))):
                bar(g, 'signs', Vector(a) + Vector((0, 1.3, 0)), Vector(b) + Vector((0, 1.3, 0)), .7, .35, **SW(('dimcool', 'dimwarm')[int(r.integers(2))]))
        elif crown == 'tier':
            hh = r.uniform(8, 22)
            hh = max(1, round(hh / fl)) * fl
            for i in range(4):
                Q = [(-w * .34, d * .34), (w * .34, d * .34), (w * .34, -d * .34), (-w * .34, -d * .34)]
                a, b = Q[i], Q[(i + 1) % 4]
                quad(g, f'fac_{kind}', (a[0], 0, a[1]), (b[0], 0, b[1]), (b[0], hh, b[1]), (a[0], hh, a[1]), (ou, ov + top / 36, ou + round(w * .68 / 3) / 12, ov + (top + hh) / 36))
            quad(g, rm, (-w * .34, hh, d * .34), (w * .34, hh, d * .34), (w * .34, hh, -d * .34), (-w * .34, hh, -d * .34))
            tube(g, 'steel', [(0, hh, 0), (0, hh + 14, 0)], .22, 5)
            box(g, 'signs', (0, hh + 14.2, 0), (.6, .6, .6), 0, **SW('red'))
    return P, top


def disc(name, x, y, z, h, ry=0, g='mid', depth=.35):
    """Round sign: drum with a rolled rim."""
    c, k = SG[name], 26
    with M.at((x, y, z), ry):
        for s in (1, -1):
            with M.at((0, 0, 0), 0 if s > 0 else 180):
                P = [(h / 2 * math.cos(q), h / 2 * math.sin(q), depth / 2) for q in (2 * math.pi * i / k for i in range(k))]
                M.add(g, 'signs', P, [tuple(range(k))], [[(c[0] + (c[2] - c[0]) * (.5 + a / h), c[1] + (c[3] - c[1]) * (.5 + b / h)) for a, b, _ in P]])
        with M.at((0, 0, 0), 0, 90):
            M.lathe(g, 'steel', [(h / 2, -depth / 2), (h / 2 + .10, -depth / 2 - .06), (h / 2 + .10, depth / 2 + .06), (h / 2, depth / 2)], k)
    return h


ROUND = ('tsuki',)


def sign(name, x, y, z, h, ry=0, g='mid', depth=.35, both=False, posts=None, dx=0):
    """Sign box centred at (x, y, z), h high, facing ry (0 = camera). Near ones get a raised frame."""
    if name in ROUND:
        return disc(name, x, y, z, h, ry, g, depth)
    w = h * ASPECT[name]
    with M.at((x, y, z), ry):
        box(g, 'steel', (0, 0, 0), (w + .18, h + .18, depth), 0)
        for r in ((0, 180) if both else (0,)):
            with M.at((0, 0, 0), r):
                q = depth / 2 + .02
                quad(g, 'signs', (-w / 2, -h / 2, q), (w / 2, -h / 2, q), (w / 2, h / 2, q), (-w / 2, h / 2, q), SG[name])
                if g == 'mid' and z > -120:
                    for s in (-1, 1):
                        box(g, 'steel', (s * (w / 2 + .05), 0, q + .05), (.12, h + .22, .16), 0)
                        box(g, 'steel', (0, s * (h / 2 + .05), q + .05), (w, .12, .16), 0)
        if posts:                                            # stands on a roof: legs and braces
            for i in range(max(2, int(w / 3.2) + 1)):
                u = -w / 2 + .3 + (w - .6) * i / max(1, int(w / 3.2) if w > 3.2 else 1)
                box(g, 'steel', (u, -h / 2 - posts / 2, -.1), (.18, posts, .18), 0)
                bar(g, 'steel', (u, -h / 2 + h * .6, -.3), (u, -h / 2 - posts, -h * .5 - .6), .12, .12)
            bar(g, 'steel', (-w / 2, -h / 2 - .35, .1), (w / 2, -h / 2 - .35, .1), .10, .10)
    return w


def halo(kind, x, y, z, w, h, ry=0):
    HALO.append((kind, *(TURN @ Vector((x, y, z))), w, h, ry))


HALO, BEAMS = [], []


def blade(name, side, y, z, h, wall, both=True, depth=.45):
    """Sign on a wall of the avenue, held out over the pavement on arms. side -1 left, 1 right; wall: x of the house front."""
    w = h * ASPECT[name]
    x = wall - side * (.5 + w / 2)
    sign(name, x, y, z, h, 0, both=both, depth=depth)
    for q in np.linspace(-.40, .40, max(2, round(h / 3))):
        bar('mid', 'steel', (wall + side * .1, y + q * h, z - .05), (x + side * w * .45, y + q * h, z - .05), .13, .13)
    return x, w


# name: glow colour, light it throws on the wall beside it (0 = dead sign)
GLOW = dict(kazemi=('cyan', (.05, .72, 1)), aoi=('cyan', (.05, .60, 1)), hotel=('red', (1, .35, .22)), noktura=('magenta', (1, .06, .42)), yakou=('magenta', (1, .06, .42)), karaoke=('warm', (1, .74, .44)),
            men=('warm', (1, .42, .06)), izumi=('warm', (1, .78, .48)), denki=('warm', (1, .60, .08)), sora=('blue', (.12, .45, 1)), kusuri=('white', (.25, 1, .5)), yu=('blue', (.2, .4, 1)), tsuki=('magenta', (1, .25, .45)),
            sakana=('cyan', (.08, .8, .9)), neko=('warm', (1, .66, .22)), jan=('red', (1, .10, .06)), vesper=('magenta', (1, .08, .45)), kaikan=('warm', (1, .42, .06)), cross=('white', (.10, 1, .35)), kissa=('warm', (1, .55, .25)),
            sushi=('white', (1, .95, .85)), flora=('magenta', (1, .42, .5)), capsule=('blue', (.25, .6, 1)), rotorix=('white', (.7, .85, 1)), zeiri=('white', (.8, .85, .8)), gym=('warm', (1, .30, .05)), atm=('cyan', (.1, .9, 1)),
            ginga=('warm', (1, .55, .30)), ticker=('warm', (1, .30, .03)), bar=('red', (1, .06, .04)), nimotsu=('warm', (1, .45, .08)), yunohana=('cyan', (.10, 1, .62)), manga=('warm', (1, .80, .2)), yakitori=('red', (1, .14, .08)), hoshi=('magenta', (.42, .12, 1)), bowl=('cyan', (.05, .72, 1)), coffee=('warm', (1, .52, .20)), jizake=('white', (1, .95, .85)),
            tama=('white', (.10, 1, .35)), curry=('warm', (1, .66, .06)), arc=('white', (.85, .9, 1)), sauna=('blue', (.10, .75, .95)), hoshi2=('warm', (1, .66, .22)), moto=('cyan', (.08, 1, .7)), umi=('cyan', (.10, .8, 1)), dance=('magenta', (1, .15, .6)),
            ryokan=('warm', (1, .72, .4)), oden=('warm', (1, .38, .08)), koi=('red', (1, .12, .09)), pier=('blue', (.55, .82, 1)), oro=('warm', (1, .6, .15)), tetsu=('red', (1, .12, .08)), velquin=('white', (1, .92, .8)), halcyra=('white', (.55, .82, 1)))


def spill(name, x, y, z, w, h, k=1.0):
    """What a sign does to the air and the walls round it: a glow card and a lamp for the bake."""
    if name not in GLOW:
        return
    c, col = GLOW[name]
    halo(c, x, y, z + .9, w * 2.2 + h * .7, h * 1.75)
    lamp('POINT', (x, y, z + .7), (x, y, z), .1, .1, col, 170 * k * w * h)


def heroes():
    g = 'mid'
    # left frame: apartment slab, dark and high, one tall theatre sign at its corner, one above it for the puddles
    block(g, -30, -47, 30, 22, 49, 'b', clutter=1, crown='spire', relief=True)
    x, w = blade('kazemi', -1, 1.5, -35.6, 9.6, -15, both=False, depth=.6)
    lamp('AREA', (x, 1.5, -34.9), (-14.5, -3, -28), 2.4, 9.2, (.05, .72, 1), 2.4)
    halo('cyan', x, 1.5, -34.6, 11, 16)
    x, w = blade('aoi', -1, 14.6, -35.6, 12.5, -15, both=False, depth=.6)
    lamp('AREA', (x, 14.6, -34.9), (-10, 0, -20), 2.6, 12, (.05, .60, 1), 2.4)
    halo('cyan', x, 14.6, -34.4, 13, 22)
    sign('hotel', -22.6, 11.6, -35.5, 9.5, 0)
    lamp('AREA', (-22.6, 11.6, -35.0), (-22, 2, -28), 2.2, 9, (1, .35, .22), 1.3)
    sign('neko', -24.4, 1.4, -35.6, 2.6, 0, depth=.2)
    spill('neko', -24.4, 1.4, -35.5, 2.6, 2.6)
    sign('dojo', -34.5, 5.2, -35.6, 5.4, 0)
    # right frame: low old block, a moon over its corner, the blade below it, a painted board that is dark
    block(g, 32, -43, 34, 24, 12.5, 'c', clutter=2.2, relief=True)
    escape(g, 29.0, -30.6, 12.5, 6)
    x, w = blade('noktura', 1, -.9, -30.4, 6.2, 15, depth=.6)
    lamp('AREA', (x, -.9, -29.7), (13, -4, -22), 1.5, 6.0, (1, .06, .42), 2.6)
    halo('magenta', x, -.9, -29.4, 9, 12)
    disc('tsuki', 13.0, 4.05, -30.5, 3.2, 0, depth=.5)
    for q in (3.3, 4.8):
        bar(g, 'steel', (15.1, q, -30.55), (14.4, q, -30.55), .13, .13)
    lamp('AREA', (13.2, 4.45, -30.0), (14.5, 0, -24), 3.0, 3.0, (1, .22, .42), 2.0)
    halo('magenta', 13.0, 4.45, -29.6, 7, 7)
    sign('yakou', 17.6, 18.4, -31.6, 9.6, 0, posts=1.0)
    lamp('AREA', (17.6, 18.4, -31.0), (12, 0, -10), 3.0, 9, (1, .06, .42), 2.6)
    halo('magenta', 17.6, 18.4, -30.6, 13, 19)
    sign('karaoke', 22.6, 6.6, -30.7, 8.4, 0)
    lamp('AREA', (22.6, 6.6, -30.2), (21, -2, -24), 2.0, 8, (1, .72, .42), 1.4)
    sign('men', 19.2, -1.4, -30.7, 4.2, 0)
    lamp('AREA', (19.2, -1.4, -30.2), (17, -4, -22), 1.4, 4.0, (1, .42, .06), 3.0)
    halo('warm', 19.2, -1.4, -29.9, 7, 8)
    sign('izumi', 26.4, 2.0, -30.7, 4.6, 0)
    spill('izumi', 26.4, 2.0, -30.5, 1.3, 4.6)
    sign('rent', 34.6, 8.6, -30.8, 2.6, 0, depth=.15)
    sign('soba', 38.4, 3.0, -30.7, 4.6, 0)
    # sides, seen in the intro and after a KO
    block(g, -56, -16, 30, 24, 11, 'c', 0, clutter=2.2, relief=True)
    sign('bar', -40.6, 3.2, -8.0, 3.4, 90)
    spill('bar', -40.0, 3.2, -8.9, 3, 3)
    sign('flora', -40.4, 4.5, -20.5, 6.0, 90)
    spill('flora', -39.8, 4.5, -21.4, 2, 5)
    block(g, -48, 20, 24, 30, 58, 'd', 0, crown='line')
    block(g, 66, -8, 30, 24, 46, 'b', 0, relief=True, crown='spire')
    sign('kissa', 50.4, 8.5, 1.5, 10, -90)
    sign('yu', 50.4, 2.5, -14.0, 5.5, -90)
    block(g, 50, 22, 28, 30, 21, 'c', 0, clutter=2)
    block(g, -84, -60, 30, 28, -3.0, 'c', 4, clutter=2)
    sign('park', -73, 1.5, -48, 4, 45, posts=1.4)
    block(g, 84, -52, 32, 28, -1.0, 'a', -6, clutter=2)
    block(g, 66, -98, 30, 28, 66, 'a', crown='line')
    sign('halcyra', 62, 22.0, -83.6, 5.2, 0)
    block(g, -66, -98, 26, 28, 92, 'd', crown='spire')


# street axes: near end, far end, roof height, kind, crown. Low on the left, so that the broadcast tower stands free; high on the right.
LOTS = {-1: ((-62, -88, -8.0, 'c', 0), (-90, -116, 9, 'd', 0), (-118, -140, 2, 'b', 0), (-142, -172, 14, 'a', 0), (-174, -200, 6, 'c', 0), (-202, -236, 18, 'b', 'line')),
        1: ((-58, -84, -4.5, 'a', 0), (-86, -108, 23, 'd', 0), (-110, -142, 41, 'a', 'line'), (-144, -168, 13, 'c', 0), (-170, -200, 54, 'd', 'tier'), (-202, -234, 27, 'b', 'spire'))}
# signs over the pavement, from the stage outwards: (name, z, height, position between lowest and highest place). No name twice.
BLADES = {-1: (('sushi', -61.2, 5.0, .0), ('vesper', -67.5, 2.1, .2), ('jan', -73.5, 4.4, .1), ('zeiri', -79, 3.6, .0), ('kusuri', -91, 6.6, .55), ('capsule', -97.5, 1.7, .05), ('ticker', -103, 7.0, .8), ('kaikan', -109.5, 6.4, .0), ('tatami', -115, 4.6, .8),
               ('sora', -121, 6.4, .2), ('cross', -128, 2.4, .9), ('shogi', -135, 5.2, .3), ('yu', -144, 5.6, .9), ('gym', -152, 2.2, .1), ('denki', -160, 6.6, .5), ('dance', -170, 6.0, .1), ('atm', -181, 2.6, .3), ('ryokan', -192, 7.4, .7), ('koi', -205, 3.4, .1), ('oden', -216, 5.6, .6), ('flora', -228, 5.4, .2)),
          1: (('ginga', -60.5, 6.6, .25), ('nimotsu', -66, 1.7, .0), ('kissa', -71, 5.2, .05), ('rent', -76.5, 2.2, .3), ('sakana', -87.5, 2.6, .0), ('yunohana', -93, 5.4, .5), ('manga', -99, 4.2, .9), ('yakitori', -104.5, 5.6, .1), ('hoshi', -112, 7.4, .75), ('bowl', -119, 2.3, .0), ('coffee', -126, 5.8, .35),
              ('rotorix', -134, 1.5, .8), ('jizake', -145, 5.0, .1), ('tama', -153, 4.8, .8), ('curry', -162, 5.6, .3), ('arc', -172, 2.6, .8), ('sauna', -183, 7.0, .2), ('hoshi2', -194, 3.2, .7), ('moto', -206, 2.4, .2), ('umi', -218, 5.8, .8))}
CARS = dict(                                                # rear to front: station, belt line, roof line, half width at the roof
    sedan=(.90, ((-2.30, .62, .64, .70), (-2.22, .90, .93, .76), (-1.45, .95, .99, .76), (-.80, .96, 1.40, .60), (.30, .94, 1.43, .60), (1.12, .90, .97, .74), (2.02, .74, .79, .72), (2.28, .50, .53, .68))),
    suv=(.94, ((-2.30, .66, .68, .74), (-2.26, 1.02, 1.10, .78), (-1.95, 1.05, 1.66, .68), (.35, 1.03, 1.72, .68), (1.10, 1.02, 1.12, .80), (2.05, .92, .98, .78), (2.30, .58, .62, .74))),
    kei=(.74, ((-1.70, .60, .62, .64), (-1.68, .95, 1.10, .68), (-1.52, .98, 1.72, .60), (.72, .96, 1.76, .60), (1.28, .94, 1.06, .66), (1.68, .72, .76, .64), (1.74, .48, .50, .62))),
    van=(.93, ((-2.40, .60, .62, .82), (-2.38, 1.05, 1.20, .84), (-2.30, 1.08, 2.02, .76), (1.15, 1.06, 2.06, .76), (1.95, 1.02, 1.12, .82), (2.36, .72, .78, .78), (2.42, .48, .50, .76))))


def car(g, kind, x, z, d, paint, near):
    """Lofted body with glass house, wheels and lamps. d = 1 drives towards the stage, -1 away from it."""
    if kind in ('truck', 'bus'):
        L, w, h = (6.4, 1.05, 2.9) if kind == 'truck' else (10.4, 1.22, 3.1)
        with M.at((x, STREET, z), 0 if d > 0 else 180):
            if kind == 'truck':
                box(g, 'kit', (0, 1.85, -1.0), (2.2, 2.3, 4.4), .05, cells={q: KC['corr'] for q in 'xX'}, cell=KC['c_off'])
                box(g, 'kit', (0, 1.35, 2.25), (2.0, 1.75, 1.6), .16, cell=KC[paint])
                box(g, 'kit', (0, 1.75, 2.62), (1.78, .66, .95), .10, cell=KC['c_black'])
            else:
                box(g, 'kit', (0, 1.70, 0), (2.44, 2.7, L), .14, cell=KC[paint])
                c = SG['train']
                for s in (-1, 1):
                    q = [(s * 1.23, 1.45, s * L * .47), (s * 1.23, 1.45, -s * L * .47), (s * 1.23, 2.45, -s * L * .47), (s * 1.23, 2.45, s * L * .47)]
                    quad(g, 'signs', *q, (c[0], c[1] + (c[3] - c[1]) * .42, c[0] + (c[2] - c[0]) * .3, c[3] - (c[3] - c[1]) * .2))
                box(g, 'kit', (0, 1.95, L / 2), (2.2, 1.15, .06), 0, cell=KC['c_black'])
                box(g, 'signs', (0, 2.78, L / 2 + .02), (1.5, .24, .05), 0, **SW('amber'))
                quad(g, 'signs', (1.0, 1.75, -L / 2 - .02), (-1.0, 1.75, -L / 2 - .02), (-1.0, 2.5, -L / 2 - .02), (1.0, 2.5, -L / 2 - .02), SG['sw_dimwarm'])
            for s in (-1, 1):
                for q in (-L * .32, L * .30):
                    with M.at((s * (w - .10), .46, q), 0, 0, -90 * s):
                        M.lathe(g, 'kit', [(.46, -.1), (.46, .12), (.30, .14), (0, .12)], 10, cell=KC['c_rubber'])
                quad(g, 'signs', (s * .82 + .17, .95, L / 2 + .02 if kind == 'bus' else 3.08), (s * .82 + .17, 1.17, L / 2 + .02 if kind == 'bus' else 3.08), (s * .82 - .17, 1.17, L / 2 + .02 if kind == 'bus' else 3.08), (s * .82 - .17, .95, L / 2 + .02 if kind == 'bus' else 3.08), SG['sw_carw'])
                M.groups[g]['signs'][-1] = (M.groups[g]['signs'][-1][0], [(3, 2, 1, 0)] if False else [(1, 2, 3, 0)], M.groups[g]['signs'][-1][2])
                quad(g, 'signs', (s * .88 + .16, .80, -L / 2 - .07 if kind == 'bus' else -3.26), (s * .88 - .16, .80, -L / 2 - .07 if kind == 'bus' else -3.26), (s * .88 - .16, 1.06, -L / 2 - .07 if kind == 'bus' else -3.26), (s * .88 + .16, 1.06, -L / 2 - .07 if kind == 'bus' else -3.26), SG['sw_carr'])
        return L
    w, st = CARS[kind]
    if not near:
        st = st[:1] + st[2:-1] if kind == 'sedan' else st[:1] + st[2:]
    L = st[-1][0] - st[0][0]
    with M.at((x, STREET, z), 0 if d > 0 else 180):
        V, P, D, k = [], [], [], 7
        for s, b, t, wr in st:
            f = .90 if s in (st[0][0], st[-1][0]) else 1.0
            V += [(-w * .93 * f, .24, s), (-w * f, .44, s), (-w * .97 * f, b, s), (-wr, t, s), (wr, t, s), (w * .97 * f, b, s), (w * f, .44, s), (w * .93 * f, .24, s)]
        for i in range(len(st) - 1):
            _, b0, t0, _ = st[i]
            _, b1, t1, _ = st[i + 1]
            for j in range(k):
                a = i * 8 + j
                f = (a, a + 1, a + 9, a + 8)
                glass = j in (2, 4) and (t0 - b0 + t1 - b1) / 2 > .15 or j == 3 and abs(t0 - t1) > .28
                (D if glass else P).append(f)
        n = len(V) - 8
        P += [(0, 7, 6, 1), (1, 6, 5, 2), (2, 5, 4, 3), (n, n + 1, n + 6, n + 7), (n + 1, n + 2, n + 5, n + 6), (n + 2, n + 3, n + 4, n + 5)]
        mid = lambda c: ((c[0] + c[2]) / 2, (c[1] + c[3]) / 2)
        for F, c in ((P, KC[paint]), (D, KC['c_glass'])):
            M.add(g, 'kit', V, F, [[mid(c)] * len(f) for f in F])
        r, f = st[0][0] - .012, st[-1][0] + .012
        for s in (-1, 1):
            a = s * w * .66
            quad(g, 'signs', (a + .20, .62, r), (a - .20, .62, r), (a - .20, .80, r), (a + .20, .80, r), SG['sw_carr'])
            quad(g, 'signs', (a - .19, .52, f), (a + .19, .52, f), (a + .19, .68, f), (a - .19, .68, f), SG['sw_carw'])
            if near:
                for q in (st[0][0] + .85, st[-1][0] - .82):
                    with M.at((s * (w - .17), .33, q), 0, 0, -90 * s):
                        M.lathe(g, 'kit', [(.33, 0), (.33, .19), (.22, .20), (0, .17)], 10, cell=KC['c_rubber'])
                        M.lathe(g, 'kit', [(.20, .205), (0, .19)], 8, cell=KC['c_zinc'])
        if near:
            box(g, 'kit', (0, .40, r + .04), (w * 1.5, .16, .10), 0, cell=KC['c_dark'])
            box(g, 'kit', (0, .36, f - .04), (w * 1.4, .16, .10), 0, cell=KC['c_dark'])
        if paint == 'c_yellow' or paint == 'c_green':        # cab
            box(g, 'signs', (0, 1.53, -.2), (.42, .17, .16), 0, **SW('amber' if paint == 'c_yellow' else 'white'))
    return L


def person(g, x, z, r, near):
    """A figure in the rain, with or without umbrella."""
    s = r.uniform(.92, 1.06)
    k = KC[('c_dark', 'c_black', 'c_gun', 'c_blue', 'c_off2', 'c_frp', 'c_gun')[int(r.integers(7))]]
    with M.at((x, STREET + .02, z), r.uniform(0, 360), 0, 0, s):
        if near:
            for q in (-.09, .09):
                bar(g, 'kit', (q, 0, .10 if q > 0 else -.10), (q * .8, .82, 0), .13, .13, cell=KC['c_dark'])
            M.lathe(g, 'kit', [(.16, .78), (.21, 1.05), (.23, 1.36), (.09, 1.50), (.07, 1.54)], 7, cell=k)
            M.lathe(g, 'kit', [(.07, 1.52), (.115, 1.62), (.10, 1.74), (0, 1.79)], 7, cell=KC['c_copper' if r.random() < .5 else 'c_dark'])
        else:
            M.lathe(g, 'kit', [(.12, 0), (.22, 1.3), (.10, 1.55), (0, 1.76)], 5, cell=k)
        if r.random() < .72:
            c = KC[('c_white', 'c_off', 'c_white', 'c_black', 'c_dark', 'c_blue', 'c_yellow', 'c_off2', 'c_dark')[int(r.integers(9))]]
            M.lathe(g, 'kit', [(.56, 1.86), (.50, 1.95), (.28, 2.09), (0, 2.16)], 9 if near else 6, cell=c)


def pavement(side, z0, z1, g, r):
    """Shop fronts with single awnings, fascia lamps, machines and people in front."""
    x = side * (WAY - .3)
    c = SG['shops']
    s0 = r.uniform(0, 1 - (z0 - z1) / 60)
    u = lambda q: c[0] + (c[2] - c[0]) * (s0 + (z0 - q) / 60)
    lo, hi = STREET + .2, STREET + 5.2
    P = [(x, lo, z0), (x, lo, z1), (x, hi, z1), (x, hi, z0)] if side < 0 else [(x, lo, z1), (x, lo, z0), (x, hi, z0), (x, hi, z1)]
    quad(g, 'signs', *P, (u(z0 if side < 0 else z1), c[1], u(z1 if side < 0 else z0), c[3]))
    box(g, 'wall', (x + side * .2, hi + .3, (z0 + z1) / 2), (1.0, .6, z0 - z1), 0)
    z = z0 - r.uniform(.5, 2)
    while z > z1 + 4:
        L = r.uniform(3.2, 6.8)
        if r.random() < .72 and z - L > z1:                  # awning: slope, valance, two cheeks
            a, k = KC[f'awn{int(r.integers(4))}'], int(max(1, round(L / 2.6)))
            y, d = STREET + r.uniform(3.2, 3.7), r.uniform(1.3, 1.9)
            xi, xo = x - side * .02, x - side * d
            for q in range(k):
                b0, b1 = z - L * q / k, z - L * (q + 1) / k
                v = a[1] + (a[3] - a[1]) * .16
                S1 = [(xo, y - .75, b0), (xo, y - .75, b1), (xi, y, b1), (xi, y, b0)]
                S2 = [(xo, y - 1.0, b0), (xo, y - 1.0, b1), (xo, y - .75, b1), (xo, y - .75, b0)]
                for S_, uv in ((S1, (a[0], v, a[2], a[3])), (S2, (a[0], a[1], a[2], v))):
                    if side > 0:
                        S_ = [S_[1], S_[0], S_[3], S_[2]]
                    quad(g, 'kit', *S_, uv)
            for b in (z, z - L):
                M.add(g, 'kit', [(xo, y - .75, b), (xi, y - .75, b), (xi, y, b)], [(0, 1, 2), (2, 1, 0)], [[((a[0] + a[2]) / 2, (a[1] + a[3]) / 2)] * 3] * 2)
        elif r.random() < .5:                                # small light box flat on the front
            n = ('atm', 'izumi', 'flora', 'men', 'sushi')[int(r.integers(5))]
            h = 1.2 if n == 'atm' else 2.6
            sign(n, x - side * .25, STREET + 4.4, z - L / 2, h, -90 * side, g, .2)
        if r.random() < .55:                                 # vending machines
            for q in range(int(r.integers(1, 4))):
                vx, vz = x - side * .55, z - .6 - q * 1.05
                box(g, 'kit', (vx, STREET + 1.1, vz), (.75, 1.85, 1.0), 0, cell=KC[('c_white', 'c_red', 'c_blue')[int(r.integers(3))]])
                f = vx - side * .39
                P = [(f, STREET + 1.05, vz + .42), (f, STREET + 1.05, vz - .42), (f, STREET + 1.85, vz - .42), (f, STREET + 1.85, vz + .42)]
                quad(g, 'signs', *(P if side < 0 else [P[1], P[0], P[3], P[2]]), SG['sw_cool' if r.random() < .6 else 'sw_white'])
        z -= L + r.uniform(.3, 2.2)


def avenue():
    """The street: two rows of houses, shops, signs, wet road, a jam of cars, people, a railway across its end."""
    r = np.random.default_rng(41)
    for side, lots in LOTS.items():
        for i, (z0, z1, top, kind, crown) in enumerate(lots):
            g = 'mid' if z0 > -145 else 'far'
            block(g, side * (WAY + 13), (z0 + z1) / 2, 26, z0 - z1, top, kind, y0=STREET, clutter=2.4 if top < 0 else 1.0, crown=crown or None, seed=side + 3, relief=i < 4)
            pavement(side, z0, z1, g, r)
        for n, z, h, q in BLADES[side]:
            top = next((t for a, b, t, *_ in lots if a >= z >= b), 6)
            g = 'mid' if z > -145 else 'far'
            hi = min(top - 1.0, 8.5) - h / 2
            lo = max(STREET + 7.0, 2.28 - .079 * (7 - z)) + h / 2         # never at head height in the fight view
            y = lo + max(hi - lo, 0) * q
            if y + h / 2 > top + 1.5:                         # low roof: the sign stands lower, over the shops
                y = top - h / 2 - .4
            x, w = blade(n, side, y, z, h, side * WAY)
            spill(n, x, y, z, w, h, 1.0 if z > -145 else 2.0)
    # the second house on the left carries the screen of this very fight
    sign('live', -20.6, 3.9, -89.4, 8.4, 0, depth=.6)
    lamp('AREA', (-20.6, 3.9, -88.6), (-20, -8, -76), 5.4, 8.2, (.85, .25, .55), 1.3)
    halo('magenta', -20.6, 3.9, -88.2, 15, 16)
    sign('calm', 26, 31, -109.2, 14, 0)
    lamp('AREA', (26, 31, -108.4), (20, 0, -90), 9, 13, (.30, .42, .62), .3)
    for x, y, z, c, L in ((-20.5, -5.0, -64.5, (1, .50, .16), 26), (24.0, -1.6, -61, (1, .55, .22), 22)):       # roof lamps, dim
        lamp('AREA', (x, y, z), (x + 1, y - 4, z - 1), .8, .8, c, L)
        box('mid', 'steel', (x, y - 1.4, z - .3), (.10, 3.0, .10), 0)
        quad('mid', 'signs', (x - .22, y - .05, z - .1), (x + .22, y - .05, z - .1), (x + .22, y + .10, z - .1), (x - .22, y + .10, z - .1), SG['sw_sodium'])
        halo('sodium', x, y, z + 1, 6, 5)
    # road and pavements: one strip, rows spaced in log z like its picture
    c, (z0, z1) = SG['road'], SIGNS['road_z']
    n = 40
    for i in range(n):
        a, b = z0 * (z1 / z0) ** (i / n), z0 * (z1 / z0) ** ((i + 1) / n)
        quad('road', 'signs', (-WAY, STREET, -a), (WAY, STREET, -a), (WAY, STREET, -b), (-WAY, STREET, -b), (c[0], c[1] + (c[3] - c[1]) * i / n, c[2], c[1] + (c[3] - c[1]) * (i + 1) / n))
    quad('far', 'roof', (-140, STREET - .02, -4), (140, STREET - .02, -4), (140, STREET - .02, -56), (-140, STREET - .02, -56))
    quad('far', 'roof', (-190, STREET - .02, -236), (190, STREET - .02, -236), (190, STREET - .02, -620), (-190, STREET - .02, -620))
    for i, z in enumerate(range(-64, -262, -22)):            # street lamps: post, two arms, flat heads
        for s in (-1, 1):
            q, g = z - 11 * (s > 0), 'mid' if z > -145 else 'far'
            LAMPS.append(('POINT', TURN @ Vector((s * 11.2, STREET + 7.4, q)), Vector((0, 0, 0)), 1, 1, (1, .56, .24), 5000, 180))
            tube(g, 'galv', [(s * 12.5, STREET, q), (s * 12.5, STREET + 6.6, q), (s * 12.3, STREET + 7.8, q), (s * 11.5, STREET + 8.1, q)], .085, 5)
            box(g, 'steel', (s * 11.1, STREET + 8.10, q), (1.0, .12, .34), 0)
            quad(g, 'signs', (s * 11.1 - .42, STREET + 8.03, q - .13), (s * 11.1 + .42, STREET + 8.03, q - .13), (s * 11.1 + .42, STREET + 8.03, q + .13), (s * 11.1 - .42, STREET + 8.03, q + .13), SG['sw_white'])
            quad(g, 'signs', (s * 11.1 - .42, STREET + 8.02, q + .175), (s * 11.1 + .42, STREET + 8.02, q + .175), (s * 11.1 + .42, STREET + 8.12, q + .175), (s * 11.1 - .42, STREET + 8.12, q + .175), SG['sw_sodium'])
            halo('sodium', s * 11.1, STREET + 7.8, q + .6, 5.5, 5.0)
    # evening jam, on the left as in Japan. The cars stand, so their mirror images on the road can be baked
    kinds = ('sedan', 'sedan', 'suv', 'kei', 'kei', 'van', 'sedan', 'suv')
    paints = ('c_white', 'c_off', 'c_gun', 'c_white', 'c_off', 'c_off2', 'c_blue', 'c_white', 'c_gun', 'c_red', 'c_black')
    for x in (-8.25, -4.95, -1.75, 1.75, 4.95, 8.25):
        z, d = -58.0 - r.uniform(0, 6), -1 if x < 0 else 1
        while z > -255:
            k = 'truck' if r.random() < .07 else 'bus' if r.random() < .05 and abs(x) > 8 else kinds[int(r.integers(len(kinds)))]
            if min(abs(z + 74), abs(z + 186)) < 6.5:         # the crossings stay clear
                z -= 3
                continue
            near = z > -135
            g = 'mid' if near else 'far'
            p = 'c_yellow' if r.random() < .10 else 'c_green' if r.random() < .06 else paints[int(r.integers(len(paints)))]
            L = car(g, k, x + r.uniform(-.2, .2), z, d, 'c_white' if k == 'truck' else 'c_green' if k == 'bus' else p, near)
            if near:                                         # pools of light on the road, front and back
                f, b = z + d * (L / 2 + .15), z - d * (L / 2 + .15)
                lamp('AREA', (x, STREET + .62, f), (x, STREET - .3, f + d * 7), 1.3, .14, (1, .90, .72), 260, 110)
                lamp('AREA', (x, STREET + .72, b), (x, STREET, b - d * 3), 1.3, .14, (1, .05, .03), 60, 150)
            i = 6 if d < 0 else 4                             # glow round the lamps, upright and additive like all mist
            c = ((i % 4) / 4 + .002, 1 - (i // 4) / 2 - .498, (i % 4) / 4 + .248, 1 - (i // 4) / 2 - .002)
            q = z + L / 2 + .7
            quad('haze', 'haze', (x - 1.9, STREET - .6, q), (x + 1.9, STREET - .6, q), (x + 1.9, STREET + 1.9, q), (x - 1.9, STREET + 1.9, q), c)
            z -= L + (r.gamma(1.6, 2.6) + 1.6 if d < 0 else r.gamma(1.6, 6.5) + 2.5)      # jam into town, thin traffic out of it: the wet road shows
    for _ in range(150):                                     # people: both pavements, and a crowd on the first crossing
        z = -56 - 175 * r.random() ** 1.5
        person('mid' if z > -120 else 'far', (1 if r.random() < .5 else -1) * r.uniform(12.6, 15.6), z, r, z > -105)
    for _ in range(26):
        person('mid', r.uniform(-11, 11), -74 + r.uniform(-2.0, 2.0), r, True)
    # elevated line across the end of the houses
    y, z = -7.5, -249
    box('far', 'wall', (0, y - .9, z), (330, 1.8, 9.5), 0)
    for q in (-4.6, 4.6):
        box('far', 'wall', (0, y + .45, z + q), (330, 1.0, .25), 0)
    for x in (-104, -62, -21, 21, 62, 104):
        box('far', 'wall', (x, (y + STREET) / 2, z), (2.6, y - STREET, 4.2), 0, skip='yY')
        box('far', 'wall', (x, y - 2.2, z), (4.2, 1.2, 8), 0)
    for x in range(-120, 121, 24):
        box('far', 'steel', (x, y + 3.4, z - 4.4), (.18, 6.6, .18), 0, skip='yY')
        box('far', 'steel', (x, y + 6.4, z - 2.4), (.12, .12, 4.4), 0)
        box('far', 'signs', (x, y - 1.95, z + 2.5), (3.0, .16, .5), 0, **SW('sodium'))
    c = SG['train']
    for i in range(5):
        x = -72 + i * 21.0
        box('train', 'steel', (x, y + 2.3, z + 1.8), (20.4, 3.3, 2.8), 0)
        quad('train', 'signs', (x - 10.1, y + .7, z + 3.24), (x + 10.1, y + .7, z + 3.24), (x + 10.1, y + 3.8, z + 3.24), (x - 10.1, y + 3.8, z + 3.24), (c[0], c[1], c[0] + (c[2] - c[0]) * .5, c[3]))
    # mist that hangs in the street, warm below, cold above
    for z, w, h, y in ((-70, 36, 18, -17), (-96, 40, 24, -14), (-128, 44, 28, -12), (-165, 54, 34, -10), (-210, 66, 40, -8), (-245, 90, 44, -4)):
        halo('sodium', 0, y, z, w, h)
        halo('warm', 0, STREET + 3.5, z - 9, w * 1.1, 12)
        halo('blue', 0, y + 14, z - 4, w * 1.5, h * 1.3)

    waterfront()


def waterfront():
    """What the street runs into, seen under the railway: a cross road in lamp light, and the glass hall of the ferry pier."""
    g, z = 'far', -292.0
    for x0, x1, h, k in ((-74, -27, 8.4, 0), (-25, 25, 8.0, 1), (27, 74, 7.6, 2)):
        w, c = x1 - x0, SG['shops']
        n = max(1, round(w / 24))
        for i in range(n):                                   # glazed ground floor
            a, b = x0 + w * i / n, x0 + w * (i + 1) / n
            s = ((k * .31 + i * .23) % .6)
            quad(g, 'signs', (a + .3, STREET + .3, z + .05), (b - .3, STREET + .3, z + .05), (b - .3, STREET + 4.9, z + .05), (a + .3, STREET + 4.9, z + .05), (c[0] + (c[2] - c[0]) * s, c[1], c[0] + (c[2] - c[0]) * (s + .4), c[3]))
        box(g, 'wall', ((x0 + x1) / 2, STREET + h / 2, z - 9), (w, h, 18), 0, skip='y')
        box(g, 'steel', ((x0 + x1) / 2, STREET + 5.25, z + 1.6), (w, .35, 3.4), 0)          # canopy with a line of light
        box(g, 'signs', ((x0 + x1) / 2, STREET + 5.05, z + 3.32), (w - 1, .16, .06), 0, **SW('white' if k == 1 else 'sodium'))
        box(g, 'signs', ((x0 + x1) / 2, STREET + h + .1, z + .1), (w, .22, .2), 0, **SW('cyan' if k == 1 else 'dimwarm'))
        for i in range(n):                                   # upper floor: dim offices
            a, b = x0 + w * (i + .1) / n, x0 + w * (i + .9) / n
            box(g, 'signs', ((a + b) / 2, STREET + 6.9, z + .04), (b - a, .9, .06), 0, **SW('dimwarm' if (i + k) % 3 else 'dimcool'))
        lamp('AREA', ((x0 + x1) / 2, STREET + 4.6, z + 3.2), ((x0 + x1) / 2, STREET, z + 12), w * .8, 1.2, (1, .74, .46), 16)
    sign('pier', 0, STREET + 9.9, z + .8, 2.6, 0, g, .3, posts=.6)
    lamp('AREA', (0, STREET + 12, z + 3), (0, STREET, z + 18), 14, 3, (.55, .82, 1), 5)
    for x in range(-70, 71, 14):                             # lamps along the cross road, trees in planters between them
        q = -281.5
        LAMPS.append(('POINT', TURN @ Vector((x, STREET + 7.0, q + .8)), Vector((0, 0, 0)), 1, 1, (1, .62, .30), 5200, 180))
        tube(g, 'galv', [(x, STREET, q), (x, STREET + 7.4, q), (x, STREET + 7.7, q + 1.2)], .10, 5)
        box(g, 'signs', (x, STREET + 7.55, q + 1.3), (.5, .16, .9), 0, **SW('sodium'))
        halo('sodium', x, STREET + 7.2, q + 1.8, 7.5, 7.0)
    halo('warm', 0, STREET + 4, z + 5, 110, 15)
    halo('blue', 0, STREET + 13, z + 3, 40, 16)
    # the cross road itself, wet, and the kerb the street ends at
    quad(g, 'roof', (-120, STREET + .01, -262), (120, STREET + .01, -262), (120, STREET + .01, -290), (-120, STREET + .01, -290))
    for x in np.arange(-117, 118, 6.0):
        quad(g, 'kit', (x, STREET + .04, -272.7), (x + 3, STREET + .04, -272.7), (x + 3, STREET + .04, -272.95), (x, STREET + .04, -272.95), KC['c_white'])


WHEEL = (3.0, 8.5, -352.0)                                  # street axes


def wheel_landmark():
    """Bay Wheel: 60 m of lit spokes on the waterfront, where the street ends. Its hub is the origin of the moving part."""
    X, Y, Z = WHEEL
    r, n = 24.5, 32
    p = lambda a, q, z: (X + q * math.cos(a), Y + q * math.sin(a), Z + z)
    A = [2 * math.pi * i / n for i in range(n)]
    for i, a in enumerate(A):
        b = A[(i + 1) % n]
        for z in (-1.5, 1.5):
            bar('wheel', 'steel', p(a, r, z), p(b, r, z), .55, .55)
            bar('wheel', 'signs', p(a, r - .9, z + .1), p(b, r - .9, z + .1), .42, .42, cell=SG['sw_magenta'])
            bar('wheel', 'signs', p(a, r * .62, z), p(b, r * .62, z), .26, .26, cell=SG['sw_violet'])
        bar('wheel', 'steel', p(a, r, -1.5), p(a, r, 1.5), .35, .35)
        z = 1.5 if i % 2 else -1.5
        bar('wheel', 'signs', p(a, 2.6, z), p(a, r * .62, z), .24, .24, cell=SG['sw_violet'])
        bar('wheel', 'signs', p(a, r * .62, z), p(a, r - 1.2, z), .30, .30, cell=SG['sw_cyan'])
        if i % 2 == 0:                                       # cabins hang outside the rim
            q = p(a, r + 1.0, 0)
            box('wheel', 'kit', q, (1.9, 2.1, 2.3), .3, cell=KC['c_off2'])
            box('wheel', 'signs', (q[0], q[1] + .2, q[2] + .1), (1.5, .7, 2.3), 0, **SW('dimwarm'))
    with M.at((X, Y, Z), 0, 90):
        M.lathe('wheel', 'signs', [(2.7, 2.2), (2.2, 2.6), (0, 2.6)], 20, **SW('white'))
        M.lathe('wheel', 'steel', [(2.7, -2.6), (2.7, 2.4)], 20)
    for z in (-4.5, 4.5):                                    # legs, lit from below
        for s in (-1, 1):
            bar('far', 'kit', (X + s * 17, STREET, Z + z * 1.6), (X, Y, Z + z * .7), 1.3, 1.3, cell=KC['c_white'])
        lamp('POINT', (X, STREET + 4, Z + z * 2.4), (0, 0, 0), 1, 1, (.4, .6, 1), 60000)
    box('far', 'wall', (X, STREET + 3, Z + 3), (46, 6, 16), 0)
    box('far', 'signs', (X - 8, STREET + 4.4, Z + 11.1), (12, .4, .2), 0, **SW('dimwarm'))
    halo('magenta', X, Y, Z + 6, 84, 84)
    halo('blue', X, Y - 8, Z + 8, 150, 90)


def escape(g, x, z, top, floors, w=4.2):
    """Steel fire escape on a facade: landings, crossing flights, rails."""
    for k in range(floors):
        y = top - .4 - 3.0 * k
        box(g, 'steel', (x, y, z + .75), (w, .07, 1.5), 0)
        for h in (.5, 1.0):
            bar(g, 'steel', (x - w / 2, y + h, z + 1.48), (x + w / 2, y + h, z + 1.48), .045, .045)
        for u in np.linspace(-w / 2, w / 2, 5):
            bar(g, 'steel', (x + u, y, z + 1.48), (x + u, y + 1.02, z + 1.48), .045, .045)
        for u in (-w / 2, w / 2):
            bar(g, 'steel', (x + u, y + 1.0, z), (x + u, y + 1.0, z + 1.48), .045, .045)
            bar(g, 'steel', (x + u, y, z + 1.4), (x + u, y - 1.2, z), .06, .06)
        s = 1 if k % 2 else -1
        for q in (.55, 1.15):
            bar(g, 'steel', (x - s * w * .36, y, z + q), (x + s * w * .36, y - 3.0, z + q), .05, .20)
        bar(g, 'steel', (x - s * w * .36, y + .95, z + 1.2), (x + s * w * .36, y - 2.05, z + 1.2), .04, .04)
        for i in range(1, 11):
            box(g, 'steel', (x - s * w * .36 + s * w * .72 * i / 11, y - 3.0 * i / 11, z + .85), (.26, .035, .6), 0)
    for u in (-w / 2, w / 2):
        bar(g, 'steel', (x + u, top - 3 * floors, z + 1.45), (x + u, top + .8, z + 1.45), .08, .08)


def landmark():
    """Broadcast tower left of the street: tapering lattice, two decks."""
    X, Z, k = -92.0, -420.0, .60
    H = [(-24, 17), (4, 12.5), (34, 9.0), (66, 6.4), (104, 4.2), (146, 2.4), (190, 1.3)]
    H = [(-24 + (y + 24) * k, r * k) for y, r in H]
    ang = [45, 135, 225, 315]
    P = lambda y, r, a: (X + r * math.cos(math.radians(a)), y, Z + r * math.sin(math.radians(a)))
    lv = []
    for (y0, r0), (y1, r1) in zip(H, H[1:]):
        n = max(2, int((y1 - y0) / (1.5 * r0)))
        for i in range(n):
            t = i / n
            lv.append((y0 + (y1 - y0) * t, r0 + (r1 - r0) * t))
    lv.append(H[-1])
    for (y0, r0), (y1, r1) in zip(lv, lv[1:]):
        w = max(.30, r0 * .10)
        for i in range(4):
            a, b = ang[i], ang[(i + 1) % 4]
            c = KC['c_white'] if int((y0 + 90) / 20) % 2 else KC['c_orange']
            bar('far', 'kit', P(y0, r0, a), P(y1, r1, a), w * 1.7, w * 1.7, cell=c)
            for p, q in ((P(y0, r0, a), P(y1, r1, b)), (P(y0, r0, b), P(y1, r1, a)), (P(y1, r1, a), P(y1, r1, b))):
                bar('far', 'kit', p, q, w * .8, w * .8, cell=c)
    for y, p in ((0, 42000), (16, 36000), (30, 30000), (58, 24000), (78, 17000), (100, 12000), (126, 9000), (150, 6500), (176, 5000)):
        LAMPS.append(('POINT', TURN @ Vector((X, -24 + (y + 24) * k, Z)), Vector((0, 0, 0)), 1, 1, (1, .60, .30), p * k * k * 1.6, 180))
    for y, r, h in ((-24 + 68 * k, 12.5 * k, 8.4 * k), (-24 + 136 * k, 7.2 * k, 5.0 * k)):
        with M.at((X, y, Z)):
            M.lathe('far', 'galv', [(r * .55, -h * .55), (r, 0), (r * 1.04, .5)], 24)
            for q in range(2):
                a, b2 = .5 + q * h * .34, .5 + q * h * .34 + h * .20
                M.lathe('far', 'signs', [(r * .97, a), (r * .97, b2)], 24, **SW('dimwarm'))
                M.lathe('far', 'galv', [(r * .97, b2), (r * 1.05, b2), (r * 1.05, b2 + h * .10), (r * .97, b2 + h * .14)], 24)
            M.lathe('far', 'galv', [(r * .97, .5 + h * .68), (r * .55, h * .9), (r * .4, h * .95)], 24)
    t = H[-1][0]
    tube('far', 'steel', [(X, t, Z), (X, t + 22, Z)], .4, 6)
    for y in (t * .75, t, t + 22.5):
        box('far', 'signs', (X, y, Z), (1.5, 1.0, 1.5), 0, **SW('red'))


def crowd():
    """The rest of the city: blocks on a loose street grid; the skyline rises away from the street and leaves the wheel and the tower free."""
    used = [(-30, -47, 30), (32, -43, 34), (66, -98, 30), (-66, -98, 28), (-56, -18, 30), (-48, 20, 30), (66, -8, 30), (50, 22, 30), (-84, -60, 32), (84, -52, 32)]
    with avenue_frame():
        T = TURN.inverted()
        tw = TURN @ Vector((-92, 0, -420))
        ew = TURN @ Vector((WHEEL[0], 0, WHEEL[2]))
    ta, wa = math.atan2(tw.x, -tw.z), math.atan2(ew.x, -ew.z)
    n = 0
    used_names, ROOFTOPS = set(), ['oro', 'tetsu', 'velquin', 'moto', 'bowl', 'arc', 'dance', 'sauna', 'yunohana', 'coffee', 'hoshi', 'curry', 'jizake', 'umi', 'ryokan', 'yakitori', 'manga', 'oden', 'koi', 'tama', 'halcyra', 'kusuri', 'denki', 'izumi', 'capsule']
    for iz in range(-19, 6):
        for ix in range(-19, 20):
            x, z = ix * 40 + R.uniform(-7, 7), iz * 40 + R.uniform(-7, 7)
            D = math.hypot(x, z)
            if D < 62 or D > 760 or z > 170:
                continue
            w, d = 3 * R.integers(6, 11), 3 * R.integers(6, 11)
            if any(math.hypot(x - a, z - b) < (r + max(w, d)) * .60 for a, b, r in used):
                continue
            q = T @ Vector((x, 0, z))
            ax, sz = abs(q.x), q.z                           # the street, its houses, the railway, the waterfront
            if ax < 45 + w / 2 and -252 < sz < -40 or abs(sz + 249) < 8 + d / 2 and ax < 165 or ax < 78 + w / 2 and -430 < sz < -240 or math.hypot(q.x + 92, sz + 420) < 34:
                continue
            side = min(1, max(0, (ax - 30) / 130))
            far = min(1, D / 560)
            t = R.random()
            top = -14 + 26 * t + 62 * side * R.random() + 46 * far * R.random() ** 2
            tall = R.random() < .10 + .10 * far
            if tall:
                top += R.uniform(35, 120)
            if D < 130:
                top = min(top, 26)
            if z > 30:
                top = min(top, 30)
            az = math.atan2(x, -z)
            if abs(az - ta) < .045 + 20 / D and D < 440:
                top, tall = min(top, .02 * D), False
            if abs(az - wa) < .10 + 14 / D:                  # low skyline behind the wheel
                top, tall = min(top, -4 + .055 * D * R.uniform(.3, 1)), False
            kind = 'abcd'[int(R.choice(4, p=(.28, .26, .30, .16) if not tall else (.45, .05, 0, .5)))]
            crown = 'spire' if tall and R.random() < .6 else 'tier' if top > 30 and R.random() < .5 else 'line' if top > 10 and R.random() < .4 else None
            block('far', x, z, w, d, top, kind, R.choice((0, 0, 4, -5, 9)), clutter=1.0, crown=crown)
            n += 1
            q2 = np.random.default_rng(1000 + n)             # own dice: the city stays the same city
            if D < 520 and z < 60:                           # light in the side streets climbs the walls: near rows stand out from the ones behind
                u = q2.random()
                if u < .55:
                    c = ((1, .56, .24), (1, .70, .42), (1, .22, .40), (.20, .62, 1), (.55, .25, 1))[int(q2.choice(5, p=(.42, .26, .12, .12, .08)))]
                    LAMPS.append(('POINT', Vector((x + q2.uniform(-.4, .4) * w, STREET + q2.uniform(6, 12), z + d / 2 + q2.uniform(6, 11))), Vector((0, 0, 0)), 1, 1, c, 9000 + 34 * D, 180))
                    if D > 110 and u < .30:
                        halo('sodium' if c[1] > .5 else 'magenta' if c[0] == 1 else 'blue', x, STREET + 10, z + d / 2 + 6, w * 1.7, 30)
            if D > 120 and top > 18 and q2.random() < .40:   # lines of light up an edge or round the roof
                c, o = ('cyan', 'magenta', 'white', 'violet', 'sodium')[int(q2.integers(5))], q2.integers(2) * 2 - 1
                L = q2.uniform(.25, .8) * (top - STREET)
                box('far', 'signs', (x + o * (w / 2 + .05), top - L / 2, z + d / 2 + .1), (.32 + D * .0012, L, .3), 0, **SW(c))
            if D < 330 and R.random() < .42 and z < 10:
                nm = ('hotel', 'karaoke', 'kusuri', 'yu', 'men', 'kissa', 'velquin', 'oro', 'tetsu', 'bar', 'park', 'gym', 'capsule', 'kaikan', 'ginga', 'flora', 'rotorix', 'sushi')[R.integers(18)]
                nm = next((q for q in [nm] + ROOFTOPS if q not in used_names), nm)
                used_names.add(nm)
                hs = R.uniform(4, 9) * (1 if ASPECT[nm] < 1 else .55)
                sign(nm, x + R.uniform(-.3, .3) * w, top + hs / 2 + 1.8 if ASPECT[nm] > 1 else top - hs * R.uniform(.4, .9), z + d / 2 + (.6 if ASPECT[nm] < 1 else -1), hs, 0, 'far', posts=1.6 if ASPECT[nm] > 1 else None)
    # the last ring: silhouettes in the haze
    for i in range(120):
        a = math.radians(R.uniform(-105, 105))
        D = R.uniform(760, 900)
        x, z = D * math.sin(a), -D * math.cos(a)
        w = 3 * R.integers(10, 20)
        h = R.uniform(0, 45) + 95 * R.random() ** 3 + 60 * math.exp(-((a - .5) / .25) ** 2) * R.random()
        block('far', x, z, w, 24, min(h, R.uniform(8, 46)) if abs(a - wa) < .16 else h, 'abcd'[R.integers(4)], -math.degrees(a), y0=STREET, clutter=0)
    print('crowd', n)


# ---------------------------------------------------------------- sky, haze
def fog_t(dist, dy, eye=1.3):
    k = FOG['falloff']
    dy = np.where(np.abs(dy) < 1e-3, 1e-3, dy)
    h = np.exp(-k * (eye - FOG['height'])) * (1 - np.exp(-k * dy)) / (k * dy)
    return np.exp(-FOG['density'] * dist * np.minimum(h, 40))


def sky():
    """World light for Cycles (sky seen through the haze) and the dome for the runtime."""
    c = np.load(f'{TEX}/sky.npy').astype('f4')
    H, W = c.shape[:2]
    lat = (.5 - (np.arange(H) + .5) / H) * np.pi
    t = fog_t(SKY_R, np.sin(lat) * SKY_R)[:, None, None].astype('f4')
    c = c * t + np.array(FOG['color'], 'f4') * (1 - t)
    c = c[::-1].reshape(H // 4, 4, W // 4, 4, 3).mean((1, 3))
    im = bpy.data.images.new('world', W // 4, H // 4, float_buffer=True)
    im.colorspace_settings.name = 'Non-Color'
    px = np.ones((H // 4, W // 4, 4), 'f4')
    px[..., :3] = c
    im.pixels.foreach_set(px.ravel())
    im.pack()
    w = bpy.data.worlds.new('w')
    bpy.context.scene.world = w
    w.use_nodes = True
    t = w.node_tree
    e, m = t.nodes.new('ShaderNodeTexEnvironment'), t.nodes.new('ShaderNodeMapping')
    e.image = im
    co = t.nodes.new('ShaderNodeTexCoord')
    m.inputs['Rotation'].default_value = (0, 0, -math.pi / 2)   # u .5 looks along Blender +Y
    t.links.new(co.outputs['Generated'], m.inputs[0])
    t.links.new(m.outputs[0], e.inputs[0])
    t.links.new(e.outputs[0], t.nodes['Background'].inputs[0])
    # dome
    pk = J('sky')['peak']
    mt = material('sky', e='sky_e', strength=pk, color=(0, 0, 0), rough=1, unlit=1, no_shadow=1)
    V, F, U = [], [], []
    nu, lats = 48, [-14, -4, 0, 4, 8, 14, 22, 32, 44, 58, 74, 89.5]
    for a in lats:
        for i in range(nu + 1):
            q = (i / nu - .5) * 2 * math.pi
            V.append((SKY_R * math.sin(q) * math.cos(math.radians(a)), SKY_R * math.sin(math.radians(a)), -SKY_R * math.cos(q) * math.cos(math.radians(a))))
    for j in range(len(lats) - 1):
        for i in range(nu):
            o = j * (nu + 1) + i
            F.append((o + 1, o, o + nu + 1, o + nu + 2))
            U.append([((i + 1) / nu, lats[j] / 180 + .5), (i / nu, lats[j] / 180 + .5), (i / nu, lats[j + 1] / 180 + .5), ((i + 1) / nu, lats[j + 1] / 180 + .5)])
    M.add('sky', 'sky', V, F, U)
    del mt


def haze():
    """Additive cards: glow in the mist round the strongest signs, beams of the flood lamps."""
    m = bpy.data.materials.new(f'{NAME}_haze')
    m.use_nodes = True
    t, b = m.node_tree, m.node_tree.nodes['Principled BSDF']
    i = t.nodes.new('ShaderNodeTexImage')
    i.image = bpy.data.images.load(f'{TEX}/shaft_bc.png', check_existing=True)
    k = t.nodes.new('ShaderNodeMix')
    k.data_type, k.blend_type = 'RGBA', 'MULTIPLY'
    k.inputs[0].default_value = 1
    t.links.new(i.outputs[0], k.inputs[6])
    k.inputs[7].default_value = (.30, .30, .30, 1)
    t.links.new(k.outputs[2], b.inputs['Base Color'])
    t.links.new(i.outputs[1], b.inputs['Alpha'])
    m.surface_render_method = 'BLENDED'
    m['kb_shaft'] = 1
    MATS['haze'] = m
    cells = ('beam', 'magenta', 'cyan', 'warm', 'white', 'blue', 'red', 'sodium')

    def uv(k):
        q = cells.index(k)
        u, v = (q % 4) / 4, 1 - (q // 4) / 2
        return u + .002, v - .498, u + .248, v - .002
    for k, x, y, z, w, h, ry in HALO:
        with M.at((x, y, z), ry):
            quad('haze', 'haze', (-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0), uv(k))
    u0, v0, u1, v1 = uv('beam')
    for p, q, r0, r1 in BEAMS:                               # tapered card facing the stage, lamp end at v1
        p, q = Vector(p), Vector(q)
        s = (q - p).cross(Vector((0, .25, 1))).normalized()
        n = 8
        for i in range(n):
            f0, f1 = i / n, (i + 1) / n
            a, c = p.lerp(q, f0), p.lerp(q, f1)
            ra, rc = r0 + (r1 - r0) * f0, r0 + (r1 - r0) * f1
            va, vc = v1 + (v0 - v1) * f0, v1 + (v0 - v1) * f1
            M.add('haze', 'haze', [a - s * ra, c - s * rc, c + s * rc, a + s * ra], [(0, 1, 2, 3)], [[(u0, va), (u0, vc), (u1, vc), (u1, va)]])


stage(); headhouse(); scaffold(); plant(); host()
heroes()
with avenue_frame():
    avenue()
    wheel_landmark()
    landmark()
crowd()
halo('magenta', 11.1, 6.1, -5.2, 12, 8)
halo('cyan', -10.25, 4.3, -3.35, 7, 4.2, 14)
halo('warm', -7.0, 1.9, -5.35, 3.2, 3.2, 45)
halo('white', 62, 22, -82, 30, 16)
# air between the layers of the city; the low band behind the rail keeps heads and fists clear of the street
halo('blue', 14, 6, -78, 90, 40)
halo('blue', -14, 2, -104, 110, 46)
halo('blue', 60, 0, -190, 150, 90, -20)
halo('blue', -60, 0, -190, 150, 90, 20)
halo('blue', -110, 2, -60, 220, 90, 60)
halo('blue', 120, 2, -60, 220, 90, -60)
halo('sodium', -48, -14, -34, 40, 30, 35)
halo('sodium', 52, -14, -30, 40, 30, -35)
practicals()
sky(); haze()

LAYERS = [['floor', 'deck', 'props', 'house', 'sign', 'plant', 'host'], ['mid', 'far', 'road']]
KIND = dict(floor='floor', deck='near_deck', props='near_props', house='near_house', sign='near_sign', plant='near_plant', host='near_host', thin='near_thin', neon='near_neon', mid='mid_city', far='far_city', road='mid_road', wheel='anim_wheel', train='anim_train', sky='sky', haze='fx_haze')
O = {}
for g in M.groups:
    O[g] = M.build(g, MATS, f'{NAME}_{KIND[g]}', smooth=0 if g in ('sky', 'haze', 'far', 'road', 'wheel', 'train') else 40)
    O[g]['kb_module'] = {'wheel': 'anim_wheel', 'train': 'anim_train', 'neon': 'anim_neon', 'haze': 'fx_haze'}.get(g, 'static')
O['haze'].hide_render = O['sky'].hide_render = True
O['sky'].visible_shadow = False
print('TRIANGLES', {g: tris(o) for g, o in O.items()}, 'total', sum(tris(o) for o in O.values()), flush=True)

# ------------------------------------------------------------------- lights
S = bpy.context.scene
for i, (kind, p, t, w, h, c, L, sp) in enumerate(LAMPS):
    l = bpy.data.lights.new(f'lamp{i}', kind)
    if kind == 'POINT':
        l.color, l.energy, l.shadow_soft_size = c, L, 1.0
    else:
        l.shape, l.size, l.size_y = 'RECTANGLE', w, h
        l.color, l.energy, l.spread = c, L * w * h * math.pi, math.radians(sp)
    o = bpy.data.objects.new(f'lamp{i}', l)
    o.location = B(p)
    o.rotation_euler = (Vector(B(t)) - Vector(B(p))).to_track_quat('-Z', 'Y').to_euler()
    o.visible_camera = o.visible_glossy = False
    S.collection.objects.link(o)
# street glow from below, warm; the city's bounce. Bake only.
me = bpy.data.meshes.new('street')
me.from_pydata([B(p) for p in ((-900, STREET - 2, 300), (900, STREET - 2, 300), (900, STREET - 2, -900), (-900, STREET - 2, -900))], [], [(0, 1, 2, 3)])
sm = bpy.data.materials.new('street')
sm.use_nodes = True
b = sm.node_tree.nodes['Principled BSDF']
b.inputs['Emission Color'].default_value, b.inputs['Emission Strength'].default_value = (1, .58, .32, 1), .22
me.materials.append(sm)
street = bpy.data.objects.new('street', me)
S.collection.objects.link(street)
street.visible_camera = street.visible_glossy = False
for k in range(26):                                          # coloured light in the canyons
    a, D = R.uniform(-1.4, 1.4), R.uniform(60, 330)
    c = ((1, .10, .45), (.10, .65, 1), (1, .45, .12), (1, .7, .4), (.3, .9, .7))[int(R.integers(5))]
    l = bpy.data.lights.new('canyon', 'POINT')
    l.color, l.energy, l.shadow_soft_size = c, R.uniform(9000, 38000), 4
    o = bpy.data.objects.new('canyon', l)
    y = R.uniform(-20, -4) if D < 130 else R.uniform(-20, 8)       # deep in the street, so near roofs get no hard shadow shapes
    o.location = B((D * math.sin(a), y, -D * math.cos(a)))
    o.visible_glossy = o.visible_camera = False
    S.collection.objects.link(o)

KEY = dict(pos=(-5.0, 8.4, 5.6), target=(.1, .4, -.1), w=.95, h=.75, radiance=(690, 598, 476))      # a small, hard work light: crisp contact shadows
RIM = dict(pos=(.2, 4.3, -6.6), target=(0, 1.2, 0), w=13.0, h=4.2, radiance=(36, 45, 62))      # the lit sky over the street: a broad soft edge, never a hard white line
# Coloured light of the two sides, live, on fighters and slab. Both stand behind the wall or frame that carries the sign, so they
# cannot light a wall whose lightmap says otherwise.
POINTS = [dict(pos=[-9.6, 5.4, 1.2], radius=17.0, color=[2.8, 54., 90.]), dict(pos=[7.8, 6.6, -.8], radius=16.0, color=[44., 8.0, 27.])]
CAMS = dict(fight=((0, 2.28, 7), (0, 1.23, 0), 28.6), wide=((0, 2.28, 7), (0, 1.23, 0), 49.4), left=((1.5 + 7 * math.sin(.99), .52, 7 * math.cos(.99)), (1.5, 1.36, 0), 22), right=((-1.5 + 7 * math.sin(-.85), .52, 7 * math.cos(.85)), (-1.5, 1.36, 0), 22),
            ko=((3.0 + 7 * math.sin(.62), .42, 7 * math.cos(.62)), (3.0, 1.26, 0), 30), floor=((-3.2, .34, 3.4), (.6, .05, -1.2), 34), city=((0, 2.2, 0), (-.6, 1.6, -10), 24))


def fogged(on):
    """Runtime fog as a surface term for camera and mirror rays, so probes and references match."""
    for m in bpy.data.materials:
        if not m.node_tree or m.name in ('street', 'probe', 'KEY'):
            continue
        t = m.node_tree
        o = next((n for n in t.nodes if n.type == 'OUTPUT_MATERIAL'), None)
        if not o:
            continue
        if not on:
            for n in [n for n in t.nodes if n.name.startswith('fog_')]:
                t.nodes.remove(n)
            b = t.nodes.get('Principled BSDF')
            t.links.new(b.outputs[0], o.inputs[0])
            continue
        add = lambda k, nm, **a: _node(t, k, 'fog_' + nm, **a)
        lp, geo = add('LightPath', 'lp'), add('NewGeometry', 'geo')
        sp, inc = add('SeparateXYZ', 'sp'), add('SeparateXYZ', 'inc')
        t.links.new(geo.outputs['Position'], sp.inputs[0])
        t.links.new(geo.outputs['Incoming'], inc.inputs[0])

        def ma(op, a, b2=0.0):
            n = add('Math', op, operation=op)
            for i, v in enumerate((a, b2)):
                if hasattr(v, 'links'):
                    t.links.new(v, n.inputs[i])
                else:
                    n.inputs[i].default_value = v
            return n.outputs[0]
        L = lp.outputs['Ray Length']
        k = FOG['falloff']
        dy = ma('MULTIPLY', ma('MULTIPLY', inc.outputs[2], L), -1.0)          # rise along the ray
        eye = ma('SUBTRACT', sp.outputs[2], dy)
        dys = ma('ADD', dy, 1.3e-3)
        q = ma('DIVIDE', ma('SUBTRACT', 1.0, ma('EXPONENT', ma('MULTIPLY', dys, -k))), ma('MULTIPLY', dys, k))
        h = ma('MULTIPLY', ma('EXPONENT', ma('MULTIPLY', ma('SUBTRACT', eye, FOG['height']), -k)), q)
        tr = ma('EXPONENT', ma('MULTIPLY', ma('MULTIPLY', L, h), -FOG['density']))
        see = ma('MAXIMUM', lp.outputs['Is Camera Ray'], lp.outputs['Is Glossy Ray'])
        f = ma('MULTIPLY', ma('SUBTRACT', 1.0, tr), see)
        e, x = add('Emission', 'e'), add('MixShader', 'x')
        e.inputs[0].default_value = (*FOG['color'], 1)
        t.links.new(f, x.inputs[0])
        t.links.new(t.nodes['Principled BSDF'].outputs[0], x.inputs[1])
        t.links.new(e.outputs[0], x.inputs[2])
        t.links.new(x.outputs[0], o.inputs[0])


def _node(t, k, name, **a):
    n = t.nodes.new('ShaderNode' + k)
    n.name = name
    for q, v in a.items():
        setattr(n, q, v)
    return n


import arena as _arena                                       # noqa: E402


def blur(c, ax, r=3):
    if c.shape[ax] < 4:
        return np.broadcast_to(c.mean(ax, keepdims=True), c.shape)
    p = np.pad(c, [(r, r) if i == ax else (0, 0) for i in range(3)], mode='edge')
    n = c.shape[ax]
    g = np.exp(-.5 * (np.arange(-r, r + 1) / 1.5) ** 2)
    return sum(q * np.take(p, range(i, i + n), ax) for i, q in enumerate(g / g.sum()))


def grow(a, cover, n):
    a, c = a * cover[..., None], cover.astype('f4')
    for _ in range(n):
        s, w = np.zeros_like(a), np.zeros_like(c)
        for ax, d in ((0, 1), (0, -1), (1, 1), (1, -1)):
            s += np.roll(a, d, ax)
            w += np.roll(c, d, ax)
        new = (c == 0) & (w > 0)
        a[new] = s[new] / w[new][:, None]
        c[new] = 1
    return a


def within(a, cover, r=3, sigma=1.3):
    """Gaussian that only mixes covered texels; charts are at least 6 texels apart."""
    a, w = a * cover[..., None], cover.astype('f4')
    for ax in (0, 1):
        s, t = np.zeros_like(a), np.zeros_like(w)
        for i in range(-r, r + 1):
            g = math.exp(-.5 * (i / sigma) ** 2)
            s += np.roll(a, i, ax) * g
            t += np.roll(w, i, ax) * g
        a, w = s, t
    return np.where(cover[..., None], a / np.maximum(w, 1e-6)[..., None], 0)


def pushpull(a, cover):
    """Fills the empty texels with a smooth surface, so the denoiser sees no edges there."""
    w = cover.astype('f4')
    L = [(a * w[..., None], w)]
    while L[-1][1].shape[0] > 1:
        p, q = L[-1]
        n = q.shape[0] // 2
        p, q = p.reshape(n, 2, n, 2, 3).sum((1, 3)), q.reshape(n, 2, n, 2).sum((1, 3))
        k = np.maximum(q, 1)
        L.append((p / k[..., None], np.minimum(q, 1)))
    f = L[-1][0] / np.maximum(L[-1][1], 1e-6)[..., None]
    for p, q in L[-2::-1]:
        f = p + f.repeat(2, 0).repeat(2, 1) * (1 - q)[..., None]
    return f.astype('f4')


def survey(o):
    """Per polygon in engine axes: centre, normal, and whether any camera or mirror can be on its front side."""
    me = o.data
    c, n = np.zeros(len(me.polygons) * 3, 'f4'), np.zeros(len(me.polygons) * 3, 'f4')
    me.polygons.foreach_get('center', c)
    me.polygons.foreach_get('normal', n)
    c, n = (a.reshape(-1, 3)[:, (0, 2, 1)] * np.array([1, 1, -1], 'f4') for a in (c, n))
    seen = np.zeros(len(c), bool)
    for x in (-13, 0, 13):                                   # corners of the space the cameras can use
        for y in (.05, 4.6):
            for z in (-2.5, 8.5):
                seen |= ((np.array([x, y, z], 'f4') - c) * n).sum(-1) > 0
    return c, n, seen


def prune(o):
    """Removes the backs of the city. They are needed while the light is baked, never on screen."""
    import bmesh
    seen = survey(o)[2]
    b = bmesh.new()
    b.from_mesh(o.data)
    b.faces.ensure_lookup_table()
    bmesh.ops.delete(b, geom=[b.faces[i] for i in np.nonzero(~seen)[0]], context='FACES')
    b.to_mesh(o.data)
    b.free()
    return int((~seen).sum())


def _box(a, w, ax):
    """Running mean, about w texels wide."""
    r = max(0, int(w // 2))
    p = np.pad(a, [(r, r) if i == ax else (0, 0) for i in range(3)], mode='edge')
    return sum(np.take(p, range(i, i + a.shape[ax]), ax) for i in range(2 * r + 1)) / (2 * r + 1)


def wet_road(size=1536, spp=256):
    """Mirror images on the wet street, path traced from the fight camera and stored in the road's own picture.
    The camera moves a few metres, the street starts 50 m away: the error stays below a car's width."""
    o, m = O['road'], bpy.data.materials.new('wetroad')
    m.use_nodes = True
    t, b = m.node_tree, m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value, b.inputs['IOR'].default_value = (0, 0, 0, 1), 1.40
    co = t.nodes.new('ShaderNodeNewGeometry')

    def noise(sc, det, lo, hi, a, c):
        mp, n, r_ = t.nodes.new('ShaderNodeMapping'), t.nodes.new('ShaderNodeTexNoise'), t.nodes.new('ShaderNodeMapRange')
        mp.inputs['Scale'].default_value = sc
        n.inputs['Scale'].default_value, n.inputs['Detail'].default_value = 1, det
        for q, v in zip(('From Min', 'From Max', 'To Min', 'To Max'), (lo, hi, a, c)):
            r_.inputs[q].default_value = v
        t.links.new(co.outputs['Position'], mp.inputs[0])
        t.links.new(mp.outputs[0], n.inputs[0])
        t.links.new(n.outputs[0], r_.inputs[0])
        return r_.outputs[0]
    t.links.new(noise((.35, .12, .2), 4, .40, .62, .075, .30), b.inputs['Roughness'])      # puddles in the wheel tracks, rough crown
    bu = t.nodes.new('ShaderNodeBump')
    bu.inputs['Strength'].default_value, bu.inputs['Distance'].default_value = .35, .02
    t.links.new(noise((.9, .5, 1), 3, .3, .7, 0, 1), bu.inputs['Height'])
    t.links.new(bu.outputs[0], b.inputs['Normal'])
    im = bpy.data.images.new('roadmirror', size, size, float_buffer=True, alpha=False)
    im.colorspace_settings.name = 'Non-Color'
    n = t.nodes.new('ShaderNodeTexImage')
    n.image = im
    t.nodes.active = n
    old = o.data.materials[0]
    o.data.materials[0] = m
    c = SG['road']
    uv = o.data.uv_layers.new(name='road')                   # the road cell alone fills the bake
    src = np.zeros(len(o.data.loops) * 2, 'f4')
    o.data.uv_layers[0].data.foreach_get('uv', src)
    src = src.reshape(-1, 2)
    uv.data.foreach_set('uv', ((src - np.array(c[:2])) / np.array([c[2] - c[0], c[3] - c[1]])).astype('f4').ravel())
    o.data.uv_layers.active = uv
    cam = bpy.data.objects.new('roadcam', bpy.data.cameras.new('roadcam'))
    S.collection.objects.link(cam)
    cam.location = B((0, 2.28, 6.4))
    cam.rotation_euler = (Vector(B((0, -8, -60))) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    S.camera = cam
    keep = S.cycles.samples, S.cycles.max_bounces
    S.cycles.samples, S.cycles.max_bounces = spp, 2
    S.render.bake.view_from = 'ACTIVE_CAMERA'
    _arena.select([o])
    bpy.ops.object.bake(type='GLOSSY', pass_filter={'DIRECT', 'INDIRECT', 'COLOR'}, margin=4, use_clear=True)
    S.render.bake.view_from = 'ABOVE_SURFACE'
    S.cycles.samples, S.cycles.max_bounces = keep
    a = np.zeros(size * size * 4, 'f4')
    im.pixels.foreach_get(a)
    a = _arena.Arena._denoise(A, a.reshape(size, size, 4)[..., :3])[..., :3]
    o.data.materials[0] = old
    o.data.uv_layers.remove(o.data.uv_layers['road'])
    o.data.uv_layers.active = o.data.uv_layers[0]
    # into the road cell of the emission map (all materials share the image)
    e = next(i for i in bpy.data.images if os.path.basename(i.filepath) == 'signs_e.png')
    N = e.size[0]
    p = np.zeros(N * N * 4, 'f4')
    e.pixels.foreach_get(p)
    p = p.reshape(N, N, 4)
    x0, x1, y0, y1 = (round(v * N) for v in (c[0], c[2], c[1], c[3]))
    lin = lambda v, n, ax: np.apply_along_axis(lambda z: np.interp((np.arange(n) + .5) / n * size - .5, np.arange(size), z), ax, v)
    q = lin(lin(_box(a, size / (x1 - x0), 1), x1 - x0, 1), y1 - y0, 0)
    k = np.clip(q / SIGNS['strength'], 0, 1)
    p[y0:y1, x0:x1, :3] = np.where(k <= .0031308, k * 12.92, 1.055 * np.maximum(k, 1e-9) ** (1 / 2.4) - .055)
    e.pixels.foreach_set(p.ravel())
    e.update()
    e.save()
    A.log('wet road mean', float(q.mean()), 'max', float(q.max()))


class Arena(_arena.Arena):
    """engine/tools/bake/arena.py with two fixes. The city has tens of thousands of small
    faces, which Blender's packer cannot fit. Every face becomes its own rectangle, sized by
    how large it can appear on screen."""
    city, rects, layer = False, (), 0

    def _bake(self, obs, size, spp, passes, margin=0):
        # Blender writes its margin per object, straight over the charts of other objects in the
        # same atlas. So: bake without margin, then grow the charts into the empty gutters only.
        a = super()._bake(obs, size, spp, passes, 0)
        if passes == {'DIRECT', 'INDIRECT'}:
            self.cover = a.sum(-1) > 0
        if margin:
            a = grow(a, self.cover, margin)
        if passes == {'DIRECT'} and self.keylight.data.use_shadow:      # the key alone, shadowed: for baked-only viewers
            _arena.save_exr(os.path.join(self.out, f'{self.name}_lmkey{self.layer}.exr'), a)
            self.layer += 1
        return a

    def finish(self, objs, **kw):
        """Adds the marker empties of the arena contract (emitters and dynamic lights)."""
        marks, plain = [], _arena.select
        spec = json.load(open(os.path.join(HERE, 'runtime.json')))
        for kind, rows in (('fx', spec['fx']), ('light', spec['lights'])):
            for r in rows:
                o = bpy.data.objects.new(f"{self.name}_{kind}_{r['name']}", None)
                o.location = B(r['pos'])
                o['kb_' + kind] = json.dumps({k: v for k, v in r.items() if k not in ('name', 'pos', 'why')})
                bpy.context.scene.collection.objects.link(o)
                marks.append(o)
        _arena.select = lambda obs: plain(list(obs) + marks)
        try:
            super().finish(objs, **kw)
        finally:
            _arena.select = plain

    def _unwrap(self, obs, margin, weight):
        self.city = any(o.name == O['far'].name for o in obs)
        if self.city:
            self._pack(obs, round(6 / margin))
        else:
            super()._unwrap(obs, margin, weight)

    def _pack(self, obs, size):
        """Charts for the city. ch: width, height (scaled metres), [(object, polygon, points in the chart)], w, h.
        The picture pieces of a facade with depth share one chart, so light runs over the wall unbroken."""
        ch, lost, few = [], [], 0
        walls = [[[], []] for _ in WALLS]
        for k, o in enumerate(obs):
            C, N, seen = survey(o)
            home = np.full(len(C), -1)
            for i, (A_, e, n, L, y0, y1) in enumerate(WALLS):
                d = (C - np.array(A_)) @ np.array(n)
                u = (C - np.array(A_)) @ np.array(e)
                on = (np.minimum(np.minimum(abs(d), abs(d + 1.25)), abs(d + .32)) < .012) & (N @ np.array(n) > .98) & (u > 0) & (u < L) & (C[:, 1] > y0) & (C[:, 1] < y1)
                home[on & seen] = i
            me = o.data
            for p in me.polygons:
                if not seen[p.index]:                        # faces away from every camera and mirror: all share one spot, removed after the bake
                    lost.append((k, p.index))
                    continue
                v = [me.vertices[i].co for i in p.vertices]
                if home[p.index] >= 0:
                    A_, e = WALLS[home[p.index]][:2]
                    walls[home[p.index]][0].append((k, p.index, np.array([((q.x - A_.x) * e.x + (-q.y - A_.z) * e.z, q.z) for q in v])))
                    walls[home[p.index]][1].append(p.center)
                    continue
                n = p.normal if p.normal.length > .5 else Vector((0, 0, 1))
                e = max((v[(i + 1) % len(v)] - v[i] for i in range(len(v))), key=lambda q: q.length).normalized()
                f = n.cross(e)
                a = np.array([(q.dot(e), q.dot(f)) for q in v])
                a -= a.min(0)
                D = math.hypot(p.center.x, p.center.y + 7) + 6             # Blender axes, camera at y = -7
                s = 1 / max(D, 34)
                w, h = a.max(0)
                if w < h:
                    a, w, h = a[:, ::-1].copy(), h, w
                ch.append((w * s, h * s, [(k, p.index, a)], w, h))
                few += 1
        for m, c in walls:
            if not m:
                continue
            D = np.mean([math.hypot(q.x, q.y + 7) for q in c]) + 6
            lo, hi = np.min([a.min(0) for *_, a in m], 0), np.max([a.max(0) for *_, a in m], 0)
            (w, h), s = hi - lo, .8 / max(D, 34)
            m = [(k, i, a - lo) for k, i, a in m]
            if w < h:
                m, w, h = [(k, i, a[:, ::-1].copy()) for k, i, a in m], h, w
            ch.append((w * s, h * s, m, w, h))
        ch.sort(key=lambda q: -q[1])
        W = np.array([(q[0], q[1]) for q in ch])
        PAD = 3

        def fit(d):
            x = y = row = 0
            at = []
            px = np.maximum(np.ceil(W * d), 2).astype(int) + PAD
            for w, h in px:
                if w > size:
                    return None
                if x + w > size:
                    x, y, row = 0, y + row, 0
                if y + h > size:
                    return None
                at.append((x, y, w - PAD, h - PAD))
                x, row = x + w, max(row, h)
            return at
        lo, hi = 1.0, 1e6
        for _ in range(26):
            mid = math.sqrt(lo * hi)
            lo, hi = (mid, hi) if fit(mid) else (lo, mid)
        at = fit(lo)
        self.log('city charts', len(ch), 'single', few, 'unseen', len(lost), 'texels per metre at 40 m', round(lo / 40, 2))
        uv = [np.zeros((len(o.data.loops), 2), 'f4') for o in obs]
        for (sw, sh, m, w, h), (x, y, pw, ph) in zip(ch, at):
            for k, i, a in m:
                q = np.stack([(x + .5 + a[:, 0] / max(w, 1e-6) * pw + .5), (y + .5 + a[:, 1] / max(h, 1e-6) * ph + .5)], -1)
                uv[k][list(obs[k].data.polygons[i].loop_indices)] = q / size
        for k, i in lost:                                    # the last texels of the sheet
            uv[k][list(obs[k].data.polygons[i].loop_indices)] = (size - .5) / size
        self.rects = [(x + 1, y + 1, w, h) for x, y, w, h in at]
        for o, u in zip(obs, uv):
            o.data.uv_layers['lm'].data.foreach_set('uv', u.ravel())

    def _denoise(self, a):
        if not self.city:
            c = self.cover
            if min(a.shape[:2]):                             # small charts with normal maps alias: smooth inside the chart first
                a = within(a[..., :3], c)
            return grow(super()._denoise(pushpull(a[..., :3], c)), c, 12)
        d = super()._denoise(a)
        out = np.zeros_like(d)                               # filter inside each chart, never across two
        cover = np.zeros(d.shape[:2], 'f4')
        for x, y, w, h in self.rects:
            c = a[y:y + h, x:x + w, :3]
            if max(w, h) <= 6:
                c = np.broadcast_to(c.mean((0, 1)), c.shape)
            else:
                c = blur(blur(c, 0), 1)
                if min(w, h) > 14:
                    e = np.minimum(np.minimum(np.arange(w)[None], np.arange(w)[::-1][None]), np.minimum(np.arange(h)[:, None], np.arange(h)[::-1][:, None]))
                    k = np.clip((e - 2) / 4, 0, 1)[..., None]
                    c = d[y:y + h, x:x + w] * k + c * (1 - k)
            out[y:y + h, x:x + w] = c
            cover[y:y + h, x:x + w] = 1
        return grow(out, cover > 0, 4)


def merge():
    """One object per lightmap layer and material set: fewer draws, same picture."""
    left = dict(O)
    for name, gs in (('near', ('house', 'deck', 'props', 'sign', 'plant', 'host')), ('mid_city', ('mid', 'far', 'road'))):
        obs = [left.pop(g) for g in gs if g in left]
        _arena.select(obs)
        for o in obs:
            o.data.uv_layers.active = o.data.uv_layers[0]
        bpy.ops.object.join()
        o = bpy.context.view_layer.objects.active
        o.name = o.data.name = f'{NAME}_{name}'
        left[name] = o
    return list(left.values())


def patch_glb(f):
    """Floor: orm.r drives the water film, so it must not darken as occlusion (strength 0)."""
    import struct
    d = open(f, 'rb').read()
    n = struct.unpack('<I', d[12:16])[0]
    j = json.loads(d[20:20 + n])
    for m in j['materials']:
        if '_floor_' in m['name']:
            m['occlusionTexture']['strength'] = 0
    t = json.dumps(j, separators=(',', ':')).encode()
    t += b' ' * (-len(t) % 4)
    rest = d[20 + n:]
    open(f, 'wb').write(struct.pack('<4sII', b'glTF', 2, 20 + len(t) + len(rest)) + struct.pack('<I4s', len(t), b'JSON') + t + rest)


DOORS = []
SPP, SIZE = int(OPT.get('spp', 256)), int(OPT.get('size', 2048))
A = Arena(OUT, NAME, SPP)
A.key(KEY['pos'], KEY['target'], KEY['w'], KEY['h'], KEY['radiance'], 1.0)
A.rim(RIM['pos'], RIM['target'], RIM['w'], RIM['h'], RIM['radiance'], 1.0)
S.cycles.use_light_tree = True


def views(tag, names, size=(1280, 720), spp=48):
    fogged(True)
    for n in names:
        A.reference(*CAMS[n], size, spp, f'{tag}_{n}')
    fogged(False)


if 'look' in MODES:
    S.cycles.max_bounces, S.cycles.diffuse_bounces = 5, 3
    views('look', OPT.get('view', 'fight,wide').split(','), (960, 540), SPP)
if 'bake' in MODES:
    A.calibrate()
    # barn doors: the floor falls off around the fight. Fighters keep the full key at runtime.
    k = A.keylight.matrix_world
    bm = bpy.data.materials.new('street_door')
    for x, y, w, h in ((-1.58, 0, 1.6, 4.6), (1.58, 0, 1.6, 4.6), (0, 1.32, 1.64, 1.6), (0, -1.32, 1.64, 1.6)):
        me = bpy.data.meshes.new('door')
        me.from_pydata([k @ Vector((x + a * w / 2, y + b2 * h / 2, -2.0)) for a, b2 in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [], [(0, 1, 2, 3)])
        me.materials.append(bm)
        o = bpy.data.objects.new('door', me)
        S.collection.objects.link(o)
        o.visible_camera = o.visible_glossy = o.visible_diffuse = False
        DOORS.append(o)
    bpy.context.view_layer.update()
    S.world.node_tree.nodes['Background'].inputs[1].default_value = .75       # city glow on the clouds, lifts the shadows
    wet_road(spp=max(64, SPP // 2))
    relief = []                                              # flat normals for the bake: the runtime adds relief from the probes, and OIDN gets clean input
    for m in MATS.values():
        i = m.node_tree.nodes['Principled BSDF'].inputs['Normal']
        for q in list(i.links):
            relief.append((m.node_tree, q.from_socket, i))
            m.node_tree.links.remove(q)
    A.lightmaps([[O[g] for g in layer if g in O] for layer in LAYERS], SIZE, weight={O['floor'].name: 2.1, O['deck'].name: .50, O['host'].name: .35, O['plant'].name: .7, O['far'].name: .30})
    for t, a, b in relief:
        t.links.new(a, b)
    # the flood lamp is aimed at the pad; its spill on roofs 60 m away only draws odd shadow shapes
    p = os.path.join(OUT, f'{NAME}_key1.png')
    q = bpy.data.images.load(p)
    q.pixels.foreach_set(np.tile(np.array([0, 0, 0, 1], 'f4'), q.size[0] * q.size[1]))
    q.filepath_raw, q.file_format = p, 'PNG'
    q.save()
    A.probes((-15, .1, -7.2), (15, 6.1, 7.8), (21, 7, 11), int(OPT.get('probespp', SPP * 2)))
    S.world.node_tree.nodes['Background'].inputs[1].default_value = 1.0
    S.world['_e'] = 1.0
    fogged(True)
    for x in (-3.4, 3.4):
        A.reflection((x, 1.3, 0.2), (-700, -120, -700), (700, 700, 700), 2.0, 1024, int(OPT.get('reflspp', SPP)))
    fogged(False)
if 'ref' in MODES:
    views('ref', OPT.get('view', 'fight,wide,left,right,ko,floor').split(','), (1920, 1080), SPP)
if 'geo' in MODES or 'bake' in MODES:
    if 'geo' in MODES and 'bake' not in MODES:
        old = f'{OUT}/arena.json'
        if os.path.exists(old):                               # keep the baked light, refresh geometry and numbers
            q = json.load(open(old))
            A.d.update({k: q[k] for k in ('reflections', 'lightmaps', 'keymasks', 'probes') if k in q})
    print('backs of the city removed', {g: prune(O[g]) for g in ('mid', 'far', 'wheel', 'train') if g in O}, flush=True)
    order = merge()
    print('TRIANGLES shipped', {o.name: tris(o) for o in order}, 'total', sum(tris(o) for o in order), flush=True)
    A.finish(order, fog=FOG, grade=GRADE, points=POINTS)
    patch_glb(f'{OUT}/{NAME}.glb')
