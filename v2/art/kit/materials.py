"""PBR node materials from the art bible's library.

Slots ('armor', 'steel', ...) are looked up in PALETTE, which a robot overrides:

    materials.palette(armor=paint((.80,.33,.012)), armor2=paint(...), light=glow(...))

Every material keeps its channels in named reroutes (KB_color, KB_rough, KB_metal,
KB_wear, KB_cavity, KB_paint, KB_emit), which bake.py reads. The nodes use mesh
attributes kb_curv (edge curvature), kb_edge (plate borders) and kb_pos (rest position), so wear is stable
under animation and identical in renders and bakes.

Colours are linear Rec.709; hexc() converts sRGB hex.
"""
import bpy


def hexc(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)


# ------------------------------------------------------------------ recipes
def paint(color, rough=.34, wear=.5, grime=.5, primer=(.20, .19, .17), under=(.55, .53, .50), scratch=.5, coat=0.0, metallic=0.0, flake=0.0):
    """Painted metal: steel below, primer rim, colour coat, scratches, grime."""
    return dict(kind='paint', color=color, rough=rough, wear=wear, grime=grime, primer=primer, under=under, scratch=scratch, coat=coat, metallic=metallic, flake=flake)


def metal(color, rough=.32, grime=.5, edge=.35, brushed=.0, cast=.0, heat=.0, oxide=None, var=.5):
    """Bare or anodised metal. edge: polish on edges, cast: grain bump,
    brushed: streaks, heat: temper colours, oxide: colour in the cavities."""
    return dict(kind='metal', color=color, rough=rough, grime=grime, edge=edge, brushed=brushed, cast=cast, heat=heat, oxide=oxide, var=var)


def solid(color, rough=.6, grime=.4, grain=0.0, weave=0.0, edge=.3, sheen=0.0):
    """Dielectrics: rubber, polymer, ceramic, cloth."""
    return dict(kind='solid', color=color, rough=rough, grime=grime, grain=grain, weave=weave, edge=edge, sheen=sheen)


def glow(color, strength=2.4, core=.06):
    """Emitter with a paler core, as seen through a camera."""
    return dict(kind='glow', color=color, strength=strength, core=core)


def glass(color=(.9, .95, 1), rough=.03, ior=1.5):
    return dict(kind='glass', color=color, rough=rough, ior=ior)


# The bible's library, usable by name in palette(slot='gunmetal').
LIB = {
    'machined_steel': metal((.60, .585, .56), .27, brushed=.5),
    'gunmetal': metal((.235, .235, .245), .38, edge=.6),
    'cast_iron': metal((.17, .165, .16), .52, cast=1.0, edge=.5),
    'cast_aluminium': metal((.60, .60, .60), .46, cast=.6, edge=.35),
    'hard_chrome': metal((.72, .72, .73), .09, grime=.25, edge=.0, var=.25),
    'black_oxide': metal((.070, .070, .075), .42, edge=.75),
    'titanium': metal((.42, .385, .345), .33, heat=.5, edge=.2),
    'brass': metal((.78, .50, .17), .30, oxide=(.10, .075, .035), edge=.5),
    'copper': metal((.86, .42, .27), .28, oxide=(.08, .13, .10), edge=.4),
    'gold': metal((.95, .62, .22), .22, grime=.4, edge=.2),
    'bronze': metal((.52, .31, .13), .36, oxide=(.06, .05, .03), edge=.6),
    'rubber': solid((.020, .020, .022), .68, grain=.5),
    'polymer': solid((.045, .047, .052), .46, grain=.25),
    'braid': solid((.055, .055, .060), .48, weave=1.0),
    'ceramic': solid((.78, .79, .80), .16, grime=.25, edge=.0),
    'cloth': solid((.30, .02, .025), .85, weave=.5, sheen=.5),
    'soot': solid((.010, .009, .009), .92),
    'glass': glass(),
}

DEFAULT = dict(
    armor=paint((.55, .56, .55), .36), armor2=paint((.055, .060, .070), .42), accent=paint((.75, .12, .015), .34),
    frame='gunmetal', cast='cast_aluminium', steel='machined_steel', dark='black_oxide', bolt=metal((.36, .355, .35), .34, edge=.5),
    chrome='hard_chrome', brass='brass', copper='copper', gold='gold', titanium='titanium',
    rubber='rubber', polymer='polymer', cable='braid', black='soot', burnt='soot', cloth='cloth', ceramic='ceramic',
    glass='glass', visor=solid((.008, .008, .010), .07, grime=.1, edge=0), light=glow((.12, .60, 1.0)), light2=glow((1.0, .30, .04)), hot=glow((1.0, .16, .02), 2.5),
    decal2=solid((.62, .61, .57), .5, grime=.25, edge=0),
    decal=dict(kind='solid', color=(.75, .74, .70), rough=.55, grime=.3, grain=0, weave=0, edge=0, sheen=0),
)
PALETTE = dict(DEFAULT)
_PREFIX = 'kb'


def palette(prefix='kb', **slots):
    """Set the active slots; materials get the name <prefix>_<slot>."""
    global _PREFIX
    _PREFIX = prefix
    PALETTE.clear()
    PALETTE.update({**DEFAULT, **slots})


def get(slot):
    name = f'{_PREFIX}_{slot}'
    m = bpy.data.materials.get(name)
    if m:
        return m
    spec = PALETTE.get(slot) or LIB.get(slot)
    if spec is None:
        raise KeyError(f'material slot {slot}')
    if isinstance(spec, str):
        spec = LIB[spec]
    m = bpy.data.materials.new(name)
    m['kb_kind'] = spec['kind']
    if m.node_tree is None:
        m.use_nodes = True
    _BUILD[spec['kind']](_Net(m), spec)
    return m


def flatten(m):
    """Replace a slot material's nodes by plain constants. glTF cannot store node
    maths: without this, glow, glass and decals export white. Call before export."""
    slot = m.name.split('.')[0].removeprefix(_PREFIX + '_')
    spec = PALETTE.get(slot) or LIB.get(slot)
    spec = LIB[spec] if isinstance(spec, str) else spec
    if spec is None:                                # a baked atlas material
        return m
    t = m.node_tree
    t.nodes.clear()
    p, o = t.nodes.new('ShaderNodeBsdfPrincipled'), t.nodes.new('ShaderNodeOutputMaterial')
    t.links.new(p.outputs[0], o.inputs[0])
    c = (*spec.get('color', (.5, .5, .5))[:3], 1)
    kind = spec['kind']
    p.inputs['Base Color'].default_value = (0, 0, 0, 1) if kind == 'glow' else c
    p.inputs['Roughness'].default_value = spec.get('rough', .3)
    p.inputs['Metallic'].default_value = 1.0 if kind == 'metal' else 0.0
    if kind == 'glow':
        p.inputs['Emission Color'].default_value = c
        p.inputs['Emission Strength'].default_value = spec['strength']
    if kind == 'glass':
        p.inputs['Alpha'].default_value = .12
        m.surface_render_method = 'BLENDED'
    return m


# --------------------------------------------------------------- node helper
class _Net:
    def __init__(self, m):
        self.m, self.t = m, m.node_tree
        self.t.nodes.clear()
        self.n = 0

    def node(self, kind, **kw):
        n = self.t.nodes.new('ShaderNode' + kind)
        n.location = (self.n * 40, -self.n * 12)
        self.n += 1
        for k, v in kw.items():
            setattr(n, k, v)
        return n

    def put(self, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.t.links.new(v, sock)
        elif v is not None:
            if hasattr(sock.default_value, '__len__') and not hasattr(v, '__len__'):
                v = (v,) * len(sock.default_value)
            if hasattr(v, '__len__') and len(sock.default_value) == 4 and len(v) == 3:
                v = (*v, 1)
            sock.default_value = v

    def math(self, op, a, b=0.0, c=None, clamp=False):
        n = self.node('Math', operation=op, use_clamp=clamp)
        self.put(n.inputs[0], a)
        self.put(n.inputs[1], b)
        if c is not None:
            self.put(n.inputs[2], c)
        return n.outputs[0]

    def add(self, a, b): return self.math('ADD', a, b)
    def mul(self, a, b): return self.math('MULTIPLY', a, b)
    def sat(self, a): return self.math('ADD', a, 0, clamp=True)
    def inv(self, a): return self.math('SUBTRACT', 1, a)

    def step(self, x, a, b, lo=0.0, hi=1.0):
        n = self.node('MapRange', interpolation_type='SMOOTHSTEP')
        for i, v in enumerate((x, a, b, lo, hi)):
            self.put(n.inputs[i], v)
        return n.outputs[0]

    def mix(self, f, a, b, mode='MIX'):
        n = self.node('Mix', data_type='RGBA', blend_type=mode)
        s = [i for i in n.inputs if i.enabled]
        self.put(s[0], f)
        self.put(s[1], a)
        self.put(s[2], b)
        return [o for o in n.outputs if o.enabled][0]

    def lerp(self, f, a, b):
        n = self.node('Mix', data_type='FLOAT')
        s = [i for i in n.inputs if i.enabled]
        self.put(s[0], f)
        self.put(s[1], a)
        self.put(s[2], b)
        return [o for o in n.outputs if o.enabled][0]

    def noise(self, vec, scale, detail=3.0, rough=.55, distort=0.0, color=False):
        n = self.node('TexNoise')
        self.put(n.inputs['Vector'], vec)
        self.put(n.inputs['Scale'], scale)
        self.put(n.inputs['Detail'], detail)
        self.put(n.inputs['Roughness'], rough)
        self.put(n.inputs['Distortion'], distort)
        return n.outputs['Color' if color else 0]

    def attr(self, name, out):
        n = self.node('Attribute', attribute_type='GEOMETRY', attribute_name=name)
        return n.outputs[out]

    def stretch(self, vec, rot, scale):
        n = self.node('Mapping')
        self.put(n.inputs['Vector'], vec)
        self.put(n.inputs['Rotation'], rot)
        self.put(n.inputs['Scale'], scale)
        return n.outputs[0]

    def ao(self, dist=.05):
        n = self.node('AmbientOcclusion', samples=8)
        self.put(n.inputs['Distance'], dist)
        return n.outputs['AO']

    def tag(self, name, v):
        """Named reroute that bake.py finds again."""
        n = self.t.nodes.new('NodeReroute')
        n.name = n.label = 'KB_' + name
        n.socket_idname = 'NodeSocketColor' if name in ('color', 'emit') else 'NodeSocketFloat'
        if not isinstance(v, bpy.types.NodeSocket):
            if hasattr(v, '__len__'):
                c = self.node('RGB')
                c.outputs[0].default_value = (*v[:3], 1)
            else:
                c = self.node('Value')
                c.outputs[0].default_value = v
            v = c.outputs[0]
        self.t.links.new(v, n.inputs[0])
        return n.outputs[0]

    def finish(self, color, rough, metal, normal=None, wear=0.0, cavity=0.0, paint=0.0, emit=(0, 0, 0), **extra):
        b = self.node('BsdfPrincipled')
        # open plate backs show dull primer, not paint; the runtime does the same
        back = self.node('NewGeometry').outputs['Backfacing']
        if paint:
            color = self.mix(back, color, (.045, .043, .040))
            rough, metal = self.lerp(back, rough, .75), self.lerp(back, metal, 0.0)
        self.put(b.inputs['Base Color'], self.tag('color', color))
        self.put(b.inputs['Roughness'], self.tag('rough', rough))
        self.put(b.inputs['Metallic'], self.tag('metal', metal))
        for k, v in (('wear', wear), ('cavity', cavity), ('paint', paint), ('emit', emit)):
            self.tag(k, v)
        if normal is not None:
            self.put(b.inputs['Normal'], normal)
        for k, v in extra.items():
            self.put(b.inputs[k.replace('_', ' ')], v)
        o = self.node('OutputMaterial')
        self.t.links.new(b.outputs[0], o.inputs[0])
        return b

    def bump(self, height, dist, strength=1.0, normal=None):
        n = self.node('Bump')
        self.put(n.inputs['Height'], height)
        self.put(n.inputs['Distance'], dist)
        self.put(n.inputs['Strength'], strength)
        if normal is not None:
            self.put(n.inputs['Normal'], normal)
        return n.outputs[0]

    def surface(self):
        """Shared masks: position, convex edge, cavity, broad and fine noise."""
        pos = self.attr('kb_pos', 'Vector')
        curv = self.attr('kb_curv', 'Fac')
        edge = self.sat(curv)
        cave = self.sat(self.mul(curv, -1))
        ao = self.ao()
        return pos, edge, cave, ao

    def scratches(self, pos, amount):
        """Sparse fine scratches in three directions, clustered."""
        out = None
        for i, (r, s) in enumerate((((.3, .5, .2), (520, 9, 40)), ((1.1, .2, .9), (30, 470, 7)), ((.4, 1.3, 1.9), (8, 36, 560)))):
            n = self.noise(self.stretch(pos, r, s), 1.0, 1.0, .4)
            k = self.step(n, .70, .74)
            c = self.step(self.noise(pos, 11.0 + 3 * i, 2), .56, .68)
            k = self.mul(k, c)
            out = k if out is None else self.math('MAXIMUM', out, k)
        return self.mul(out, amount)


# -------------------------------------------------------------- the materials
def _paint(n, s):
    pos, edge, cave, ao = n.surface()
    broad, mid = n.noise(pos, 5.0, 3), n.noise(pos, 48.0, 5, .62)
    fine = n.noise(pos, 210.0, 3, .6)
    rim = n.math('POWER', n.attr('kb_edge', 'Fac'), 1.6)
    # wear order: 0 keeps paint longest, 1 loses it first
    order = n.add(n.math('MAXIMUM', n.mul(edge, .66), n.mul(rim, .50)), n.add(n.mul(n.math('SUBTRACT', mid, .5), 1.15), n.mul(n.math('SUBTRACT', broad, .5), .75)))
    order = n.add(order, n.mul(n.step(mid, .66, .72), n.mul(n.step(broad, .52, .66), .42)))
    wear = n.sat(order)
    t = .78 - .52 * s['wear']
    chip = n.step(order, t, t + .035)
    prime = n.math('SUBTRACT', n.step(order, t - .065, t - .035), chip, clamp=True)
    scr = n.mul(n.scratches(pos, s['scratch']), n.inv(chip))
    occ = n.step(ao, .90, .25)
    cavity = n.sat(n.add(n.mul(occ, .85), n.mul(cave, .65)))
    dirt = n.mul(cavity, n.step(mid, .30, .62))
    dirt = n.sat(n.mul(dirt, s['grime'] * 1.7))
    # paint colour: slight fading and tone drift, no flat plastic look
    base = n.mix(n.step(broad, .3, .7), tuple(c * .80 for c in s['color']), s['color'])
    lum = sum(c * w for c, w in zip(s['color'], (.21, .72, .07)))
    base = n.mix(n.mul(n.step(n.noise(pos, 15.0, 4), .5, .75), .16), base, tuple(c * .7 + lum * .42 for c in s['color']))
    under = n.mix(n.step(mid, .35, .7), tuple(c * .55 for c in s['under']), s['under'])
    c = n.mix(n.mul(scr, .55), base, tuple(min(1, x * .7 + .16) for x in s['color']))
    c = n.mix(prime, c, s['primer'])
    c = n.mix(chip, c, under)
    c = n.mix(n.mul(dirt, .88), c, (.026, .021, .016))
    r = n.add(s['rough'] - .07, n.mul(n.noise(pos, 13.0, 5, .65, .8), .16))
    r = n.add(r, n.mul(n.step(fine, .55, .75), .05))
    r = n.lerp(scr, r, .5)
    r = n.lerp(prime, r, .7)
    r = n.lerp(chip, r, n.add(.27, n.mul(mid, .22)))
    r = n.sat(n.lerp(dirt, r, .80))
    m = n.sat(n.mul(n.add(chip, n.mul(n.inv(chip), s['metallic'])), n.inv(dirt)))
    h = n.add(n.mul(n.inv(chip), .16), n.mul(n.inv(scr), .035))
    nrm = n.bump(h, .0012, 1.0)
    nrm = n.bump(n.noise(pos, 420.0, 1), .00006, .5, nrm)
    ex = dict(Coat_Weight=s['coat'], Coat_Roughness=.08) if s['coat'] else {}
    n.finish(c, r, m, nrm, wear, cavity, n.inv(chip), **ex)


def _metal(n, s):
    pos, edge, cave, ao = n.surface()
    broad, mid = n.noise(pos, 7.0, 3), n.noise(pos, 60.0, 5, .62)
    occ = n.step(ao, .88, .22)
    cavity = n.sat(n.add(n.mul(occ, .85), n.mul(cave, .7)))
    dirt = n.sat(n.mul(n.mul(cavity, n.step(mid, .28, .62)), s['grime'] * 1.7))
    pol = n.mul(n.step(n.add(edge, n.mul(n.math('SUBTRACT', mid, .5), .6)), .30, .75), s['edge'])
    v = s['var']
    c = n.mix(n.step(broad, .3, .7), tuple(x * (1 - .28 * v) for x in s['color']), s['color'])
    c = n.mix(n.mul(n.step(mid, .5, .75), .22 * v), c, tuple(x * .55 for x in s['color']))
    if s['heat']:
        ramp = n.node('ValToRGB')
        e = ramp.color_ramp.elements
        e[0].position, e[0].color = .32, (*s['color'], 1)
        e[1].position, e[1].color = .72, (.13, .16, .34, 1)
        for p, q in ((.48, (.50, .33, .13)), (.60, (.33, .13, .22))):
            k = e.new(p)
            k.color = (*q, 1)
        n.put(ramp.inputs[0], n.noise(pos, 6.0, 2, .5, .4))
        c = n.mix(s['heat'] * .6, c, ramp.outputs[0])
    hi = tuple(min(.92, x * 1.35 + .10) for x in s['color'])
    c = n.mix(pol, c, hi)
    c = n.mix(n.mul(dirt, .85), c, s['oxide'] or (.020, .017, .014))
    r = n.add(s['rough'] - .08 * v, n.mul(n.noise(pos, 17.0, 5, .65, .8), .17 * v))
    hgt, nrm = None, None
    if s['brushed']:
        st = n.noise(n.stretch(pos, (.2, .1, .3), (14, 14, 900)), 1.0, 2.0)
        r = n.add(r, n.mul(n.math('SUBTRACT', st, .5), .22 * s['brushed']))
    if s['cast']:
        nrm = n.bump(n.noise(pos, 330.0, 3, .6), .00035 * s['cast'], .8)
    scr = n.scratches(pos, .5)
    r = n.lerp(scr, r, .55)
    r = n.lerp(pol, r, max(.12, s['rough'] * .62))
    r = n.sat(n.lerp(dirt, r, .72))
    m = n.sat(n.inv(n.mul(dirt, .8)))
    n.finish(c, r, m, nrm, n.sat(n.mul(edge, .8)), cavity, 0.0)


def _solid(n, s):
    pos, edge, cave, ao = n.surface()
    broad, mid = n.noise(pos, 8.0, 3), n.noise(pos, 70.0, 5, .62)
    occ = n.step(ao, .88, .25)
    cavity = n.sat(n.add(n.mul(occ, .8), n.mul(cave, .6)))
    dirt = n.sat(n.mul(n.mul(cavity, n.step(mid, .3, .62)), s['grime'] * 1.4))
    lum = sum(s['color']) / 3
    scuff = n.mul(n.step(n.add(edge, n.mul(n.math('SUBTRACT', mid, .5), .9)), .40, .9), s['edge'])
    c = n.mix(n.step(broad, .3, .7), tuple(x * .78 for x in s['color']), s['color'])
    c = n.mix(scuff, c, tuple(x * .6 + lum * .9 + .05 for x in s['color']))
    c = n.mix(n.mul(dirt, .8), c, (.040, .032, .024))
    r = n.add(s['rough'] - .07, n.mul(n.noise(pos, 20.0, 4), .14))
    r = n.sat(n.lerp(dirt, r, .85))
    nrm = None
    if s['grain']:
        nrm = n.bump(n.noise(pos, 480.0, 2), .0002 * s['grain'], .8)
    if s['weave']:
        w = None
        for rot in ((0, 0, .78), (.0, .78, 0), (.78, 0, 0)):
            q = n.node('TexWave', wave_type='BANDS', bands_direction='X')
            n.put(q.inputs['Vector'], n.stretch(pos, rot, (1, 1, 1)))
            n.put(q.inputs['Scale'], 130.0)
            w = q.outputs['Fac'] if w is None else n.math('MAXIMUM', w, q.outputs['Fac'])
        nrm = n.bump(w, .0004 * s['weave'], .8, nrm)
        c = n.mix(n.mul(n.inv(w), .45), c, tuple(x * .3 for x in s['color']))
    ex = dict(Sheen_Weight=s['sheen'], Sheen_Roughness=.5) if s['sheen'] else {}
    n.finish(c, r, 0.0, nrm, n.sat(n.mul(edge, .6)), cavity, 0.0, **ex)


def _glow(n, s):
    lw = n.node('LayerWeight')
    n.put(lw.inputs['Blend'], .35)
    f = n.math('POWER', n.inv(lw.outputs['Facing']), 2.0)
    pale = tuple(x * (1 - s['core']) + s['core'] for x in s['color'])
    c = n.mix(f, s['color'], pale)
    b = n.finish(tuple(x * .2 for x in s['color']), .3, 0.0, emit=c)
    n.put(b.inputs['Emission Color'], c)
    n.put(b.inputs['Emission Strength'], s['strength'])


def _glass(n, s):
    """Thin cover glass. Transparent plus a clear reflection: no refraction, which
    is what the runtime can afford."""
    t, g, mx, fr = n.node('BsdfTransparent'), n.node('BsdfGlossy'), n.node('MixShader'), n.node('Fresnel')
    n.put(t.inputs[0], s['color'])
    n.put(g.inputs['Roughness'], s['rough'])
    n.put(fr.inputs['IOR'], s['ior'])
    n.put(mx.inputs[0], fr.outputs[0])
    n.t.links.new(t.outputs[0], mx.inputs[1])
    n.t.links.new(g.outputs[0], mx.inputs[2])
    o = n.node('OutputMaterial')
    n.t.links.new(mx.outputs[0], o.inputs[0])
    for k, v in (('color', s['color']), ('rough', s['rough']), ('metal', 0.0), ('wear', 0.0), ('cavity', 0.0), ('paint', 0.0), ('emit', (0, 0, 0))):
        n.tag(k, v)


_BUILD = dict(paint=_paint, metal=_metal, solid=_solid, glow=_glow, glass=_glass)
