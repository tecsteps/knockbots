"""Render detailed geometry straight from the front into tile or atlas maps.

    v2/tools/blender.sh ortho.py OUT facade_a facade_b facade_c facade_d kit [size=2048] [spp=256]

Facade tiles are 36 x 36 m of building with real rooms behind the glass: furniture,
curtains, ceiling lights. Cycles lights the rooms; that picture is the emission map.
Base colour, normal and roughness come from the same geometry, so all maps agree.
Written: <name>_bc/_nm/_orm/_e.png and <name>.json (emission peak, atlas cells).
"""
import json
import math
import os
import sys
import bpy
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from mesh import Mesh, V3                                  # noqa: E402

argv = sys.argv[sys.argv.index('--') + 1:]
OUT, NAMES = argv[0], [a for a in argv[1:] if '=' not in a]
OPT = dict(a.split('=') for a in argv[1:] if '=' in a)
SIZE, SPP = int(OPT.get('size', 2048)), int(OPT.get('spp', 256))
R = np.random.default_rng(3)
GLASS_TAG = .02                                            # marks panes in the metalness channel
RECIPE = {}                                                # material -> (colour, rough, metal, emission)


def mat(name, c, r=.6, m=0., e=None):
    RECIPE[name] = (c, r, m, e)
    return name


def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    p = bpy.context.preferences.addons['cycles'].preferences
    p.compute_device_type = 'METAL'
    p.get_devices()
    for d in p.devices:
        d.use = d.type == 'METAL'
    s.cycles.device = 'GPU'
    s.cycles.max_bounces, s.cycles.diffuse_bounces = 6, 4
    s.cycles.sample_clamp_indirect = 8
    s.view_settings.view_transform = 'Raw'
    s.world = bpy.data.worlds.new('w')
    s.world.use_nodes = True
    s.world.node_tree.nodes['Background'].inputs[1].default_value = 0
    s.render.image_settings.file_format, s.render.image_settings.color_mode, s.render.image_settings.color_depth = 'OPEN_EXR', 'RGB', '32'
    return s


def materials():
    M = {}
    for n, (c, r, m, e) in RECIPE.items():
        q = bpy.data.materials.new(n)
        q.use_nodes = True
        t = q.node_tree
        b, o = t.nodes['Principled BSDF'], t.nodes['Material Output']
        b.inputs['Base Color'].default_value, b.inputs['Roughness'].default_value, b.inputs['Metallic'].default_value = (*c, 1), max(r, .25), m
        if e:
            b.inputs['Emission Color'].default_value, b.inputs['Emission Strength'].default_value = (*e, 1), 1
        em = t.nodes.new('ShaderNodeEmission')
        em.name = 'flat'
        g = t.nodes.new('ShaderNodeNewGeometry')
        a = t.nodes.new('ShaderNodeAmbientOcclusion')
        a.name, a.inputs['Distance'].default_value, a.samples = 'ao', .6, 8
        M[n] = q
    return M


def flat(M, kind, glass=None):
    """Show one surface property as light."""
    for n, q in M.items():
        c, r, m, e = RECIPE[n]
        t = q.node_tree
        b, o, em, g, a = t.nodes['Principled BSDF'], t.nodes['Material Output'], t.nodes['flat'], next(x for x in t.nodes if x.type == 'NEW_GEOMETRY'), t.nodes['ao']
        for l in list(em.inputs[0].links):
            t.links.remove(l)
        if kind == 'light':
            t.links.new(b.outputs[0], o.inputs[0])
            continue
        if kind == 'bc':
            em.inputs[0].default_value = (*c, 1)
        elif kind == 'rm':
            em.inputs[0].default_value = (0, r, m, 1)
        elif kind == 'ao':
            t.links.new(a.outputs[1], em.inputs[0])
        elif kind == 'nm':
            vm = t.nodes.get('vm') or t.nodes.new('ShaderNodeVectorMath')
            vm.name, vm.operation = 'vm', 'MULTIPLY_ADD'
            vm.inputs[1].default_value, vm.inputs[2].default_value = (.5, .5, .5), (.5, .5, .5)
            t.links.new(g.outputs['Normal'], vm.inputs[0])
            t.links.new(vm.outputs[0], em.inputs[0])
        t.links.new(em.outputs[0], o.inputs[0])


def render(tag, w, h, spp, denoise=False):
    s = bpy.context.scene
    s.render.resolution_x, s.render.resolution_y = w, h
    s.cycles.samples, s.cycles.use_denoising, s.cycles.use_adaptive_sampling = spp, denoise, False
    f = os.path.join(OUT, f'_{tag}.exr')
    s.render.filepath = f
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(f)
    im.colorspace_settings.name = 'Non-Color'
    a = np.empty(w * h * 4, 'f4')
    im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    os.remove(f)
    return a.reshape(h, w, 4)[..., :3]


def srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)


def png(name, a, dither=.8):
    h, w = a.shape[:2]
    im = bpy.data.images.new(name, w, h, alpha=False)
    im.colorspace_settings.name = 'Non-Color'
    px = np.ones((h, w, 4), 'f4')
    px[..., :3] = np.clip(a + (R.random((h, w, 1)) - .5) * dither / 255, 0, 1)
    im.pixels.foreach_set(px.ravel())
    im.filepath_raw, im.file_format = os.path.join(OUT, name), 'PNG'
    im.save()
    bpy.data.images.remove(im)


def camera(cx, cy, w, h):
    c = bpy.data.cameras.new('o')
    c.type, c.ortho_scale, c.clip_end = 'ORTHO', max(w, h), 60
    c.sensor_fit = 'HORIZONTAL' if w >= h else 'VERTICAL'
    o = bpy.data.objects.new('o', c)
    bpy.context.scene.collection.objects.link(o)
    o.location, o.rotation_euler = (cx, -25, cy), (math.pi / 2, 0, 0)
    bpy.context.scene.camera = o
    return o


def fbm(n, seed, beta, lo, hi, stretch=(1, 1)):
    r = np.random.default_rng(seed)
    fy, fx = np.fft.fftfreq(n) * n, np.fft.rfftfreq(n) * n
    f = np.hypot(fx[None] * stretch[0], fy[:, None] * stretch[1])
    f[0, 0] = 1e9
    a = np.fft.irfft2(np.fft.rfft2(r.standard_normal((n, n))) * f ** (-beta) * (f >= lo) * (f <= hi), s=(n, n))
    return (a / a.std())[..., None]


def weather(out, k, scale, pane=0):
    """City grime: rain runs, soot in the corners, uneven gloss. scale: metres per map."""
    n = out['bc'].shape[0]
    st = lambda a, b, x: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1))
    run = st(.2, 2.0, fbm(n, 1, 1.1, scale / 6, scale * 30, (1, 14)))
    cloud, fine = fbm(n, 2, 1.7, scale / 8, scale * 3), fbm(n, 3, .8, scale * 4, scale * 60)
    ao = out['ao'][..., :1]
    paint = np.where(pane > .5, .25, 1.) if np.ndim(pane) else 1.            # glass stays cleaner
    d = np.clip(.55 * run + .75 * (1 - ao) ** 1.5, 0, 1) * k * paint
    out['bc'] = out['bc'] * (1 + (.07 * cloud + .05 * fine) * k * paint) * (1 - d * np.array([.50, .55, .62]))
    out['bc'] = out['bc'] * np.where(pane > .5, 1, .42 + .58 * ao)                                 # cavity: city grime settles in every corner
    rm = out['rm'].copy()
    rm[..., 1:2] = np.clip(rm[..., 1:2] + paint * k * (.05 * cloud + .04 * fine + .10 * run), .05, 1)
    rm[..., 2:3] *= 1 - .7 * d
    out['rm'] = rm


def bake(name, g, w, h, size, peak=None, glass=None, ambient=0.0, extra=None, dirt=.8, shoulder=0):
    """All maps of the region 0..w, 0..h (x right, y up), geometry in group g."""
    s = bpy.context.scene
    M = materials()
    o = g.build('g', M, smooth=30)
    camera(w / 2, h / 2, w, h)
    W, H = size if isinstance(size, tuple) else (size, size)
    hide = [k for k, m in enumerate(o.data.materials) if m.name == 'glass']
    light = np.zeros((H, W, 3), 'f4')
    flat(M, 'light')
    s.world.node_tree.nodes['Background'].inputs[1].default_value = ambient
    gl = bpy.data.materials.get('glass')
    if gl:                                                   # rooms shine through: glass does not exist for the light
        t = gl.node_tree
        tr = t.nodes.new('ShaderNodeBsdfTransparent')
        t.links.new(tr.outputs[0], t.nodes['Material Output'].inputs[0])
    light = render('l', W, H, SPP, True)
    if shoulder:                                             # keep lamps from eating the 8 bits
        light = shoulder * (1 - np.exp(-light / shoulder))
    out = {}
    if gl:                                                   # unlit rooms: curtains and furniture, seen by the glow of the sky
        for n, q in M.items():
            q.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 0
        s.world.node_tree.nodes['Background'].inputs[1].default_value = 1
        behind = render('b', W, H, SPP // 2, True)
        s.world.node_tree.nodes['Background'].inputs[1].default_value = ambient
        for n, q in M.items():
            q.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 1
    for k in ('bc', 'nm', 'rm', 'ao'):
        flat(M, k)
        out[k] = render(k, W, H, 24)
    if gl:
        pane = np.clip(out['rm'][..., 2:3] / GLASS_TAG, 0, 1) * (out['rm'][..., 1:2] < .3)
        out['bc'] = out['bc'] * (1 - pane) + pane * np.clip(.010 + .42 * behind, 0, .5)
        yy = np.linspace(0, 1, H)[:, None, None]
        rnd = np.random.default_rng(5).random((H // 48 + 1, W // 32 + 1)).repeat(48, 0).repeat(32, 1)[:H, :W, None]
        out['ao'] = out['ao'] * (1 - pane) + pane * (.16 + .16 * rnd)      # occlusion on glass tames the mirror image of one near sign
        out['rm'] = out['rm'] * (1 - pane) + pane * np.concatenate([0 * rnd, .26 + .22 * rnd, 0 * rnd], -1)
        del yy
    else:
        pane = 0
    weather(out, dirt, w, pane)
    n = out['nm'] * 2 - 1                                     # Blender world: x right, -y to the viewer, z up
    n = np.stack([n[..., 0], n[..., 2], -n[..., 1]], -1)
    n[..., 2] = np.maximum(n[..., 2], .08)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    peak = peak or float(np.percentile(light, 99.7))
    png(f'{name}_e.png', srgb(light / peak))
    png(f'{name}_bc.png', srgb(out['bc']))
    png(f'{name}_nm.png', n * .5 + .5, 0)
    png(f'{name}_orm.png', np.stack([out['ao'][..., 0], out['rm'][..., 1], out['rm'][..., 2]], -1))
    json.dump(dict(peak=peak, mean=[float(q) for q in light.mean((0, 1))], **(extra or {})), open(os.path.join(OUT, f'{name}.json'), 'w'), indent=1)
    print(name, 'peak', round(peak, 3), 'mean', light.mean((0, 1)).round(4), flush=True)


# --------------------------------------------------------------- facade tiles
S36 = 36.0
KELVIN = {'2700': (1, .48, .17), '3200': (1, .58, .26), '4000': (1, .74, .47), '5000': (1, .90, .78), '6500': (.74, .88, 1)}


def room_kit():
    for i, c in enumerate(((.55, .50, .43), (.60, .58, .55), (.38, .42, .44), (.52, .40, .30), (.30, .34, .40), (.62, .60, .52))):
        mat(f'room{i}', c, .9)
    mat('floor', (.18, .13, .09), .6)
    mat('ceil', (.70, .70, .68), .9)
    mat('wood', (.20, .11, .06), .5)
    mat('darkf', (.03, .03, .035), .5)
    mat('white', (.72, .72, .70), .5)
    mat('plant', (.05, .12, .04), .7)
    for i, c in enumerate(((.62, .56, .45), (.50, .53, .56), (.42, .20, .14), (.20, .27, .34), (.66, .64, .60), (.40, .36, .22))):
        mat(f'curtain{i}', c, .95)
    for k, c in KELVIN.items():
        for j, p in enumerate((1.6, 3.4, 6.0)):
            mat(f'lamp{k}_{j}', (.8, .8, .8), .5, 0, tuple(q * p * 3 for q in c))
    mat('tv', (.02, .02, .02), .3, 0, (.5, .9, 1.9))
    mat('screen', (.02, .02, .02), .3, 0, (1.1, 1.5, 2.1))
    mat('glass', (.018, .021, .025), .20, GLASS_TAG)
    mat('sil', (.02, .02, .022), .8)


def shear(k):
    """Rooms lean so that a straight view shows ceilings, as from the street below."""
    return lambda p: (p[0], p[1] + k * p[2], p[2]) if p[2] < 0 else p


def room(m, x0, y0, w, h, d, kind, lit, tone):
    """Interior box behind the plane z = 0 (viewer at +z)."""
    k = .16
    q = lambda x, y, z: (x0 + x, y0 + y + k * z, z)
    wall = f'room{R.integers(6)}'
    m.quad('g', wall, q(0, 0, -d), q(w, 0, -d), q(w, h, -d), q(0, h, -d))
    m.quad('g', wall, q(0, 0, 0), q(0, 0, -d), q(0, h, -d), q(0, h, 0))
    m.quad('g', wall, q(w, 0, -d), q(w, 0, 0), q(w, h, 0), q(w, h, -d))
    m.quad('g', 'floor', q(0, 0, 0), q(w, 0, 0), q(w, 0, -d), q(0, 0, -d))
    m.quad('g', 'ceil', q(0, h, -d), q(w, h, -d), q(w, h, 0), q(0, h, 0))

    def bx(mt, x, y, z, a, b, c):
        m.box('g', mt, (x0 + x, y0 + y + k * z, z), (a, b, c))
    if not lit:
        if kind == 'home' and R.random() < .25:
            bx('tv', w * R.uniform(.3, .7), .8, -d + .1, 1.0, .6, .05)
        return
    p = R.integers(3)
    if kind == 'office':
        for z in np.arange(-1.0, -d, -2.2):
            for x in np.arange(.75, w, 1.5):
                if R.random() < .93:
                    bx(f'lamp{tone}_{p}', x, h - .03, z, 1.15, .03, .16)
        for _ in range(int(w * .8)):
            x, z = R.uniform(.35, max(.36, w - .4)), R.uniform(-d + .6, -.7)
            bx('white' if R.random() < .5 else 'wood', x, .72, z, 1.4, .05, .7)
            bx('darkf', x, .36, z, .9, .7, .4)
            if R.random() < .7:
                bx('screen' if R.random() < .5 else 'darkf', x, 1.02, z - .1, .55, .34, .04)
            if R.random() < .16:
                bx('sil', x + .3, .75, z + .3, .42, 1.45, .3)
        if R.random() < .5:
            bx('white', R.uniform(.8, max(.81, w - 1)), 1.0, -d + .3, 1.8, 2.0, .4)
    else:
        bx(f'lamp{tone}_{p}', w * R.uniform(.35, .65), h - .12, -d * R.uniform(.35, .6), .55, .10, .55)
        for _ in range(3):
            bx(('wood', 'white', 'darkf')[R.integers(3)], R.uniform(.35, max(.36, w - .4)), .5, R.uniform(-d + .4, -.8), R.uniform(.5, 1.5), R.uniform(.6, 1.9), .5)
        if R.random() < .3:
            bx('tv', R.uniform(.45, max(.46, w - .6)), 1.1, -d + .1, 1.1, .65, .05)
        if R.random() < .2:
            bx('sil', R.uniform(.4, max(.41, w - .5)), .8, -.8, .45, 1.6, .3)
        if R.random() < .3:
            bx('plant', R.uniform(.35, max(.36, w - .4)), .8, -.6, .5, 1.1, .4)


def curtain(m, x0, y0, w, h, z, how, col):
    if how == 'full' or how == 'sheer':
        spans = ((0, w),)
    elif how == 'half':
        spans = ((0, w * R.uniform(.25, .5)), (w * R.uniform(.68, .85), w))
    elif how == 'blind':
        d = h * R.uniform(.25, .95)
        n = max(2, int(d / .09))
        for i in range(n):
            m.box('g', 'curtain4', (x0 + w / 2, y0 + h - (i + .5) * d / n, z), (w * .98, d / n * .86, .01))
        return
    else:
        return
    for a, b in spans:
        n = max(2, int((b - a) / .11))
        for i in range(n):                                       # folds
            xa, xb = x0 + a + (b - a) * i / n, x0 + a + (b - a) * (i + 1) / n
            za, zb = z + .05 * (i % 2), z + .05 * ((i + 1) % 2)
            m.quad('g', col, (xa, y0, za), (xb, y0, zb), (xb, y0 + h, zb), (xa, y0 + h, za))


def facade_a():
    """Curtain-wall office: floors 3.6 m, mullions 1.5 m, lit by whole floors."""
    room_kit()
    mat('spandrel', (.050, .058, .066), .28, .0)
    mat('mull', (.20, .21, .215), .35, .9)
    mat('dark', (.02, .02, .02), .6)
    m = Mesh({})
    fl, bay = 3.6, 1.5
    for j in range(10):
        y, whole = j * fl, R.random()
        tone = ('4000', '5000', '3200', '6500', '3200')[R.integers(5)]
        x = 0
        while x < 24:
            n = min(24 - x, int(R.integers(2, 7)))
            lit = R.random() < (.90 if whole < .36 else .36 if whole < .72 else .08)
            room(m, x * bay, y + .75, n * bay, 2.70, 6.5, 'office', lit, tone)
            if R.random() < .5:
                for i in range(n):
                    if R.random() < .6:
                        curtain(m, (x + i) * bay + .04, y + .78, bay - .08, 2.6, -.12, 'blind', None)
            x += n
        m.box('g', 'spandrel', (18, y + .36, -.02), (36, .74, .06))
        m.box('g', 'mull', (18, y + .74, .05), (36, .06, .16))
        m.box('g', 'mull', (18, y + 3.47, .04), (36, .05, .12))
        m.box('g', 'mull', (18, y + 1.75, .02), (36, .035, .06))
        m.quad('g', 'glass', (0, y + .75, -.02), (36, y + .75, -.02), (36, y + 3.5, -.02), (0, y + 3.5, -.02))
    for i in range(25):
        m.box('g', 'mull', (i * bay, 18, .07), (.075 if i % 4 else .16, 36, .20 if i % 4 else .42))
    bake('fac_a', m, S36, S36, SIZE, shoulder=1.6)


def facade_b():
    """Apartment slab, lived in for forty years: open balconies, glazed-in ones, awnings, laundry, plants,
    a stairwell strip with its own light, and panels in the colours of three repair campaigns."""
    room_kit()
    mat('conc', (.27, .262, .25), .75)
    mat('patch', (.34, .33, .31), .8)
    mat('tile', (.165, .155, .15), .55)
    mat('tile2', (.105, .115, .12), .55)
    mat('rail', (.24, .24, .235), .45, .8)
    mat('alu', (.36, .37, .38), .35, .7)
    for i, c in enumerate(((.30, .31, .31), (.135, .19, .185), (.27, .235, .17), (.20, .135, .105))):
        mat(f'panel{i}', c, .55)
    mat('unit', (.44, .44, .42), .5)
    mat('grille', (.03, .03, .03), .6)
    mat('duct', (.34, .33, .31), .6)
    mat('frame', (.10, .10, .105), .4, .8)
    mat('screen2', (.40, .41, .36), .7)
    mat('tarp', (.045, .12, .20), .7)
    for i, e in enumerate(((3.0, 3.5, 3.1), (3.0, 1.75, .70), (.55, .72, .62), (1.2, .62, .22))):
        mat(f'stair{i}', (.8, .8, .8), .5, 0, e)
    stairs = np.random.default_rng(77)                       # half of the landings are dark, the rest differ in tube, age and place
    mat('stairW', (.36, .37, .34), .9)
    mat('dishw', (.42, .42, .40), .5)
    for i, c in enumerate(((.24, .055, .04), (.05, .16, .13), (.30, .22, .11), (.32, .31, .28))):
        mat(f'awn{i}', c, .85)
    m = Mesh({})
    fl = 3.0
    bx = lambda mt, x, y, z, a, b, c: m.box('g', mt, (x, y, z), (a, b, c))
    for j in range(12):
        y = j * fl
        for i in range(6):
            x = i * 6.0
            if i == 2:                                        # stairwell: concrete screen, landings, tube light every floor
                k = .16
                m.quad('g', 'stairW', (x + 1.2, y, -2.6 + 0), (x + 4.8, y, -2.6), (x + 4.8, y + 3, -2.6), (x + 1.2, y + 3, -2.6))
                q = int(stairs.choice(7, p=(.13, .13, .13, .13, .16, .16, .16)))
                bx(f'stair{q}' if q < 4 else 'grille', x + (3, 2.1, 3.9)[int(stairs.integers(3))], y + 2.5, -2.4, 1.0 if q != 1 else .35, .10, .10)
                if stairs.random() < .35:                     # things people leave on a landing
                    bx(('patch', 'dishw', 'tarp')[int(stairs.integers(3))], x + stairs.uniform(1.6, 4.4), y + .75, -.5, stairs.uniform(.4, 1.0), 1.0, .3)
                bx('conc', x + 3, y + .1, -1.3, 3.6, .22, 2.6)
                for q in range(9):                            # a flight across
                    bx('conc', x + 1.5 + q * .34, y + .2 + q * .15, -1.6, .34, .16, 1.1)
                bx('conc', x + .6, y + 1.5, -.35, 1.2, 3.0, .9)
                bx('conc', x + 5.4, y + 1.5, -.35, 1.2, 3.0, .9)
                for q in range(6):
                    bx('conc', x + 1.45 + q * .62, y + 1.5, -.05, .16, 3.0, .20)
                bx('patch', x + 3, y + .55, -.05, 3.6, .20, .24)
                bx('patch', x + 3, y + 1.6, -.05, 3.6, .20, .24)
                continue
            lit = R.random() < .70
            tone = ('2700', '3200', '3200', '4000', '5000', '6500')[R.integers(6)]
            z = -1.45
            tl = 'tile' if i in (0, 1, 5) else 'tile2'
            ops = ((.45, 2.45, .05, 2.2), (3.35, 5.45, .05 if R.random() < .6 else .9, 2.2))
            for a, w in ((.225, .45), (2.9, .90), (5.72, .55)):
                bx(tl, x + a, y + 1.35, z - .08, w, 2.7, .16)
            bx(tl, x + 3, y + 2.45, z - .08, 6, .5, .16)
            m.at((0, 0, z))
            for a, (x0, x1, y0, y1) in enumerate(ops):
                on = lit and (a == 0 or R.random() < .6)
                room(m, x + x0, y + y0, x1 - x0, y1 - y0, 3.6, 'home', on, tone)
                bx('frame', x + (x0 + x1) / 2, y + (y0 + y1) / 2, .02, .06, y1 - y0, .06)
                for e in (y0, y1):
                    bx('frame', x + (x0 + x1) / 2, y + e, .02, x1 - x0, .07, .08)
                for e in (x0, x1):
                    bx('frame', x + e, y + (y0 + y1) / 2, .02, .07, y1 - y0, .08)
                m.quad('g', 'glass', (x + x0, y + y0, 0), (x + x1, y + y0, 0), (x + x1, y + y1, 0), (x + x0, y + y1, 0))
                curtain(m, x + x0, y + y0, x1 - x0, y1 - y0, -.16, ('none', 'half', 'half', 'none', 'full', 'blind')[R.integers(6)], f'curtain{R.integers(6)}')
                if y0 > .5:
                    bx(tl, x + (x0 + x1) / 2, y + .45, -.08, x1 - x0, .9, .16)
            m.stack.pop()
            if R.random() < .26:
                bx(f'lamp{tone}_1', x + 2.9, y + 2.55, -1.2, .18, .06, .18)
            pn = f'panel{(0, 0, 0, 1, 1, 2, 3)[(i * 5 + j // 2 * 3) % 7]}'
            kind = R.random()
            if kind < .26:                                    # balcony turned into a room: sliding windows above the panel
                bx(pn, x + 3, y + .55, -.05, 5.6, 1.0, .06)
                n = 4
                back = R.random()
                m.quad('g', 'screen2' if back < .12 else f'curtain{R.integers(6)}', (x + .2, y + 1.1, -.35), (x + (5.8 if back < .3 else 2.2), y + 1.1, -.35), (x + (5.8 if back < .3 else 2.2), y + 2.6, -.35), (x + .2, y + 2.6, -.35))
                m.quad('g', 'glass', (x + .2, y + 1.08, -.06), (x + 5.8, y + 1.08, -.06), (x + 5.8, y + 2.62, -.06), (x + .2, y + 2.62, -.06))
                for q in range(n + 1):
                    bx('alu', x + .2 + 5.6 * q / n, y + 1.85, -.03, .07, 1.55, .08)
                for q in (1.07, 2.63):
                    bx('alu', x + 3, y + q, -.03, 5.6, .08, .10)
            else:
                ux = x + (5.1 if R.random() < .7 else .7)
                bx('unit', ux, y + .42, -1.05, .82, .62, .30)
                bx('grille', ux - .12, y + .42, -.89, .48, .48, .02)
                if R.random() < .46:                          # laundry on a pole
                    for q in range(int(R.integers(3, 9))):
                        bx(f'curtain{R.integers(6)}', x + .8 + q * R.uniform(.38, .46), y + 1.72 - R.uniform(0, .2), -.45 + R.uniform(-.05, .05), R.uniform(.26, .40), R.uniform(.5, .95), .02)
                    bx('rail', x + 2.2, y + 2.14, -.45, 3.8, .03, .03)
                if R.random() < .20:                          # awning
                    c = f'awn{R.integers(4)}'
                    m.quad('g', c, (x + .3, y + 2.0, .55), (x + 3.3, y + 2.0, .55), (x + 3.3, y + 2.62, -.2), (x + .3, y + 2.62, -.2))
                    m.quad('g', c, (x + .3, y + 1.84, .55), (x + 3.3, y + 1.84, .55), (x + 3.3, y + 2.0, .55), (x + .3, y + 2.0, .55))
                if R.random() < .16:
                    bx('tarp', x + 4.4, y + 1.35, -.10, 2.0, 1.9, .03)
                if R.random() < .3:
                    for q in range(int(R.integers(2, 5))):
                        bx('plant', x + R.uniform(.5, 5.4), y + 1.25, -.2, R.uniform(.25, .5), R.uniform(.25, .6), .3)
                if R.random() < .22:
                    m.tube('g', 'dishw', [(x + 5.3, y + 1.45, .20), (x + 5.3, y + 1.45, .24)], .27, 18, caps=True)
                if R.random() < .60:
                    bx(pn, x + 3, y + .62, -.06, 5.5, .86, .05)
                else:
                    for q in range(34):
                        bx('rail', x + .3 + q * .165, y + .62, -.06, .025, .92, .025)
                bx('rail', x + 3, y + 1.10, -.05, 5.7, .05, .07)
            bx('conc', x, y + 1.5, -.65, .18, 3.0, 1.6)
        bx('conc', 18, y - .02, -.65, 36, .26, 1.66)
        bx('duct', 18, y + .13, .16, 36, .04, .05)
        for q in range(4):                                     # repaired slab edges
            bx('patch', R.uniform(0, 36), y - .02, .19, R.uniform(.5, 2.4), .24, .02)
    bx('conc', 18, 36, -.65, 36, .26, 1.66)
    for i in (0, 1, 3, 4, 5, 6):
        m.tube('g', 'duct', [(i * 6 + .22, -1, -.02), (i * 6 + .22, 37, -.02)], .055, 10)
    bake('fac_b', m, S36, S36, SIZE, shoulder=1.6)


def facade_c():
    """Old mixed-use block: tiled wall, punched windows, split units, pipes, small signs."""
    room_kit()
    mat('wallt', (.215, .208, .200), .5)
    mat('wallg', (.118, .124, .132), .6)
    mat('band', (.33, .315, .29), .7)
    mat('frame', (.23, .23, .22), .4, .6)
    mat('unit', (.55, .55, .52), .5)
    mat('grille', (.03, .03, .03), .6)
    mat('pipe', (.34, .33, .30), .5)
    mat('rust', (.17, .08, .045), .7)
    mat('cloth', (.12, .16, .15), .9)
    m = Mesh({})
    fl = 3.0
    for j in range(12):
        y = j * fl
        for i in range(12):
            x = i * 3.0
            w, h, y0 = (1.75, 1.35, .95) if (i + j // 4) % 3 else (.9, 1.1, 1.15)
            x0 = x + (3 - w) / 2
            lit = R.random() < .84
            tone = ('2700', '3200', '4000', '5000', '6500')[R.integers(5)]
            room(m, x0, y + y0, w, h, 3.2, 'home' if R.random() < .7 else 'office', lit, tone)
            for (a, b, c, d) in ((x, x0, y, y + 3), (x0 + w, x + 3, y, y + 3), (x0, x0 + w, y, y + y0), (x0, x0 + w, y + y0 + h, y + 3)):
                m.box('g', 'wallt' if (i // 3 + j // 6) % 2 else 'wallg', ((a + b) / 2, (c + d) / 2, .05), (b - a, d - c, .22))
            m.at((0, 0, -.02))
            for e in (y0, y0 + h):
                m.box('g', 'frame', (x0 + w / 2, y + e, .06), (w, .06, .08))
            for e in (0, .5, 1):
                m.box('g', 'frame', (x0 + w * e, y + y0 + h / 2, .06), (.055, h, .07))
            m.quad('g', 'glass', (x0, y + y0, .03), (x0 + w, y + y0, .03), (x0 + w, y + y0 + h, .03), (x0, y + y0 + h, .03))
            curtain(m, x0, y + y0, w, h, -.12, ('full', 'half', 'half', 'blind', 'none')[R.integers(5)], f'curtain{R.integers(6)}')
            m.stack.pop()
            m.box('g', 'band', (x0 + w / 2, y + y0 - .05, .22), (w + .2, .07, .20))
            if R.random() < .5:
                ux = x0 + w / 2 + R.uniform(-.3, .3)
                m.box('g', 'unit', (ux, y + y0 - .42, .34), (.80, .56, .32))
                m.box('g', 'grille', (ux - .12, y + y0 - .42, .505), (.46, .46, .02))
                m.box('g', 'rust', (ux, y + y0 - .74, .32), (.86, .05, .36))
                m.tube('g', 'pipe', [(ux + .42, y + y0 - .3, .25), (ux + .55, y + y0 + .1, .20), (ux + .55, y + y0 + h + .4, .20)], .03, 8)
            if R.random() < .10:
                m.box('g', 'cloth', (x0 + w / 2, y + y0 + h + .12, .5), (w + .3, .06, .8))
        if j % 3 == 0:
            m.box('g', 'band', (18, y + .02, .20), (36, .24, .22))
    for i in range(12):
        if i % 2 == 0:
            m.tube('g', 'pipe', [(i * 3 + .12, -1, .24), (i * 3 + .12, 37, .24)], .06, 10)
        if i % 4 == 1:
            m.tube('g', 'pipe', [(i * 3 + .30, -1, .22), (i * 3 + .30, 37, .22)], .035, 10)
    bake('fac_c', m, S36, S36, SIZE, shoulder=1.6)


def facade_d():
    """New tower: dark metal panels, deep vertical fins, slim light lines, few rooms."""
    room_kit()
    for i, c in enumerate(((.060, .066, .075), (.048, .053, .062), (.080, .085, .092))):
        mat(f'pan{i}', c, .32, .35)
    mat('fin', (.13, .14, .15), .30, .85)
    mat('gap', (.012, .012, .013), .7)
    mat('lineC', (.1, .1, .1), .4, 0, (.55, 1.55, 1.9))
    mat('lineW', (.1, .1, .1), .4, 0, (2.2, 1.9, 1.5))
    m = Mesh({})
    fl = 4.0
    m.box('g', 'gap', (18, 18, -5.6), (36, 36, .02))
    for j in range(9):
        y = j * fl
        for i in range(12):
            x = i * 3.0
            win = (i % 4) in (1, 2)
            if win:
                lit = R.random() < .42
                room(m, x + .1, y + .8, 2.8, 2.9, 5, 'office' if R.random() < .6 else 'home', lit, ('4000', '3200', '5000')[R.integers(3)])
                m.quad('g', 'glass', (x, y + .8, -.02), (x + 3, y + .8, -.02), (x + 3, y + 3.7, -.02), (x, y + 3.7, -.02))
                if R.random() < .5:
                    curtain(m, x + .1, y + .85, 2.8, 2.8, -.15, 'blind', None)
                m.box('g', 'pan0', (x + 1.5, y + .25, .02), (2.97, 1.07, .10), .01)
                m.box('g', 'fin', (x + 1.5, y + 2.25, .02), (.05, 2.9, .08))
            else:
                for q in range(2):
                    m.box('g', f'pan{R.integers(3)}', (x + 1.5, y + 1 + q * 2, .02), (2.97, 1.97, .10), .012)
    for i in range(13):
        if i % 4 in (1, 3):
            m.box('g', 'fin', (i * 3, 18, .32), (.14, 36, .74))
    m.box('g', 'lineC', (0.0, 18, .10), (.10, 36, .05))
    m.box('g', 'lineC', (36.0, 18, .10), (.10, 36, .05))
    m.box('g', 'lineW', (18, 11.98, .10), (36, .07, .05))
    bake('fac_d', m, S36, S36, SIZE, shoulder=1.6)


for n in NAMES:
    if n.startswith('facade'):
        scene()
        RECIPE.clear()
        R = np.random.default_rng(dict(facade_a=3, facade_b=14, facade_c=25, facade_d=36)[n])
        globals()[n]()
    elif n == 'kit':
        import kitatlas
        scene()
        RECIPE.clear()
        kitatlas.build(globals())
