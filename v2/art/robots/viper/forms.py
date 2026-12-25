"""VIPER's own (from VOLT's toolbox) materials and small part builders on top of the kit.

paint()   industrial enamel with chips in runs, stains, dust from the floor up and
          an optional hazard stripe. Same tagged channels as the kit's paint, so the
          kit's bake code reads it unchanged.
stencil() lettering from an own stroke font (no font file, stencil bridges).
"""
import math
import random
from contextlib import contextmanager
import numpy as np
from mathutils import Matrix, Vector
from kit import *
from kit import geo
from kit import parts as P, materials as MT
from kit.quality import Q, segs
import glow

TAU = 2 * math.pi

# How plates are cut. corner: segments per outline corner in the game mesh; round: cut corners
# become arcs; crisp: scale of the loft's edge radii (pressed plate, not pillows); groove: border
# grooves are real geometry in the game mesh, so they stay sharp at any distance.
FORM = dict(corner=1, round=False, crisp=.55, groove=True, sag=1.0, cap=44)


@contextmanager
def form(**kw):
    old = dict(FORM)
    FORM.update(kw)
    try:
        yield
    finally:
        FORM.update(old)


def box8(z, d, w, ch=.3, r=.012, x=0, y=0, chb=None):
    from kit.geo import box8 as b8
    return b8(z, d, w, ch, max(.004, r * FORM['crisp']), x, y, chb)


_profile, _samples, _chamfers = geo.edge_profile, geo._sample, geo._chamfer


def edge_profile(thickness, bevel, groove=None, recess=None, lip=.008, rim=0.0, room=1.0):
    p = _profile(thickness, bevel, groove, recess, lip, min(rim, .013), room)
    if groove and not Q.grooves and FORM['groove']:
        g, w, d = groove
        p[-1:] = [(g, 0), (g + w / 2, -d * .95), (g + w, 0)]
    return p


geo.edge_profile = edge_profile
geo._sample = lambda S, c, en, fn: _samples(S, c, en, max(fn, FORM['corner']) if Q.radial < 1 else 7)
geo._chamfer = lambda S, o: [(u, v, max(r, c * 1.7)) for u, v, r, c in o] if FORM['round'] else _chamfers(S, o)


_plate0 = plate


def plate(S, outline, *a, **k):
    """The kit's plate. In the bake source the floor of an engraved line is marked in kb_edge
    with -1, so the paint shader can fill it evenly and keep chips off its lips."""
    if Q.radial < 1 or not k.get('groove'):
        return _plate0(S, outline, *a, **k)
    rim, geo.RIM = geo.RIM, .06
    try:
        g = _plate0(S, outline, *a, **k)
    finally:
        geo.RIM = rim
    d = (1 - g.edge) * .06
    e = np.where(g.edge > 0, np.clip(1 - d / rim, 0, 1), 0.0)
    q, w = k['groove'][:2]
    sel = (g.edge > 0) & (d > q - 5e-5) & (d < q + w + 5e-5)
    if len(np.unique(np.round(d[sel], 5))) >= 3:
        e[sel] = -1.0
    g.edge = e
    return g


J = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))      # limb frame: local Z outwards, Y down the limb
JM = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))     # the same, Z towards the body


# ------------------------------------------------- lighter game mesh for round parts
def _rdp(p, tol):
    if len(p) < 3:
        return p
    a, b = np.array(p[0][:2]), np.array(p[-1][:2])
    q = np.array([x[:2] for x in p[1:-1]])
    L = np.linalg.norm(b - a)
    d = np.linalg.norm(q - a, axis=1) if L < 1e-9 else np.abs((b - a)[0] * (q - a)[:, 1] - (b - a)[1] * (q - a)[:, 0]) / L
    i = int(np.argmax(d))
    if d[i] < tol:
        return [p[0], p[-1]]
    return _rdp(p[:i + 2], tol)[:-1] + _rdp(p[i + 1:], tol)


def round_n(r, sag=None):
    """Segments so that the outline of a round part leaves the true circle by at most `sag`."""
    sag = sag or .00042 * FORM['sag']
    return int(min(FORM['cap'], max(6, 2 * round(math.pi / math.acos(max(.5, 1 - sag / max(r, sag * 2))) / 2))))


def lathe(profile, seg=None, rounded=True, arc=1.0):
    """The kit's lathe; in game quality steps and fillets below about 1.5 mm go
    (they stay in the bake source and reach the game as normals)."""
    if Q.radial < 1:
        rm = max(q[0] for q in profile)
        tol = min(.0021, max(.0009, rm * .045)) * (1.5 if FORM['sag'] > 1 else 1)
        profile = _rdp([tuple(q[:2]) + ((q[2],) if len(q) > 2 and q[2] >= .0028 else ()) for q in profile], tol)
        seg = min(seg or 99, round_n(rm))
    return geo.lathe(profile, seg, rounded, arc)


@contextmanager
def coarse(turn=36.0, radial=1.0):
    """Inner and small parts: fewer triangles in the game mesh, the same high mesh."""
    if Q.radial >= 1:
        yield
    else:
        with quality(Q.name, turn=turn, span=.5, small=Q.small, radial=min(Q.radial, .46) * radial), form(corner=1, round=False, sag=2.2):
            yield


def rings(rows, seg=48):
    if Q.radial < 1:
        rm = max(float(np.max(r(np.linspace(0, 6.28, 90)))) if callable(r) else r for r, z in rows)
        if rm < .03:
            seg, z0, z1 = 12, min(z for _, z in rows), max(z for _, z in rows)
            big = max(rows, key=lambda q: float(np.max(q[0](np.linspace(0, 6.28, 90)))) if callable(q[0]) else q[0])
            rows = [(big[0], z0), (big[0], z1), (0, z1)]
    return geo.rings(rows, seg)


P.lathe, P.rings = lathe, rings
_lug = P.lug


def lug(p, towards, r=.014, w=.012, mat='frame', side=(0, 1, 0)):
    """Clevis; without its bore and bolts in the game mesh."""
    if Q.radial >= 1:
        return _lug(p, towards, r, w, mat, side)
    p, q = Vector(p), Vector(towards)
    L, s = (q - p).length, Vector(side)
    z = (q - p).normalized()
    y = (s - z * s.dot(z)).normalized()
    F = Matrix((y.cross(z), y, z)).transposed().to_4x4()
    F.translation = p
    t = w * .45
    ear = prism([(-r * 1.5, L), (-r, 0), (-r * .7, -r * .7), (0, -r), (r * .7, -r * .7), (r, 0), (r * 1.5, L)], t, t * .3)
    g = Group()
    for k in (1, -1):
        g.add(ear, mat, xf=F @ M((0, k * w * .95 - t / 2, 0)) @ Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1))))
        g.add(lathe([(0, 0), (r * .55, 0), (r * .55, w * .5), (0, w * .5)]), 'bolt', xf=F @ M((0, k * w * 1.18, 0), (-90 * k, 0, 0)))
    return g


P.lug = lug
_piston, _standoffs = P.piston, P.standoffs


def piston(a, b, r=.013, bones=(None, None), stroke=.45, front=(1, 0, 0), ports=True, body_mat='dark', rod='chrome', lugs=True):
    """The kit's cylinder; a quarter of the triangles in the game mesh."""
    if Q.radial >= 1:
        return _piston(a, b, r, bones, stroke, front, ports, body_mat, rod, lugs)
    a, b = Vector(a), Vector(b)
    L, z = (b - a).length, (b - a).normalized()
    e, lb = r * 1.05, L * (1 - stroke) - r * .5
    g = Group()
    for bone, xf, k in ((bones[0], look(a, z, front), 1.5), (bones[1], look(b, -z, front), 2.2)):
        g.add(geo.lathe([(0, -r * .55), (e, -r * .55), (e, r * .55), (0, r * .55)], 10, False), 'steel', bone, xf @ M(rot=(90, 0, 0)))
        g.add(geo.lathe([(0, -r * .9), (r * .32, -r * .9), (r * .32, r * .9), (0, r * .9)], 6, False), 'bolt', bone, xf @ M(rot=(90, 0, 0)))
        g.add(geo.lathe([(r * .66, e * .7), (r * .66, e * k), (0, e * k)], 8, False), 'steel', bone, xf)
    n = 12 if r > .012 else 10
    g.add(geo.lathe([(0, e * 1.35), (r * 1.06, e * 1.4), (r * 1.06, e * 2.3), (r, e * 2.36), (r, lb - r * 1.5), (r * 1.12, lb - r * 1.44), (r * 1.12, lb - r * .1), (r * .8, lb), (r * .5, lb)], n, False),
          body_mat, bones[0], look(a, z, front))
    g.add(geo.lathe([(0, e), (r * .52, e), (r * .52, L - e * 2.6), (0, L - e * 2.6)], 8, False), rod, bones[1], look(b, -z, front))
    return g


def standoffs(S, uvs, depth=.02, d=.009, h=.0, mat='dark'):
    """Mounting posts; five-sided stubs in the game mesh."""
    if Q.radial >= 1:
        return _standoffs(S, uvs, depth, d, h, mat)
    g = Group()
    for u, v in uvs:
        g.add(geo.lathe([(d * .56, 0), (d * .52, depth)], 5, False), mat, xf=S.frame(u, v, h) @ M(rot=(180, 0, 0)))
    return g


P.piston, P.standoffs = piston, standoffs


def port(p, d, r, mat='cast', w=1.0):
    """Bolted socket block with a union nut: the seat every hose end sits in."""
    F = look(p, d, (0, 0, 1))
    g = Group()
    g.add(prism([q[:2] for q in octa(r * 3.6, r * 3.6 * w, r * .8)], r * 1.5, r * .25), mat, xf=F @ M((0, 0, -r * 1.7)))
    g.add(lathe([(0, 0), (r * 1.45, 0), (r * 1.45, r * 1.1, r * .2), (r * 1.05, r * 1.2), (0, r * 1.2)], 12), 'steel', xf=F @ M((0, 0, -r * .25)))
    if Q.radial >= 1:
        for x in (1, -1):
            g.add(P.bolt(r * .8, 'socket', washer=False), None, xf=F @ M((x * r * 1.4, r * 1.4 * w * .9, -r * .2)))
    return g


def ram(S, name, r, barrel, rod):
    """The kit's actuator with real strokes: barrel and rod lengths from the pivots, so the
    pair stays engaged at the longest reach and never shoots through at the shortest."""
    a, b = (Vector(q) for q in S.acts[name])
    L, e = (b - a).length, r * 1.05
    g = P.actuator(S, name, r, 1 - (barrel + r * .5) / L)
    xf = look(b, (a - b).normalized(), (1, 0, 0))
    g.items[:] = [q for q in g.items if q[1] != 'chrome']
    g.add(lathe([(0, e), (r * .52, e), (r * .52, rod), (0, rod)], segs(r, 10)), 'chrome', f'act_{name}_L_b', xf)
    return g


def slab(points, h, bevel=.002, mat='rubber'):
    """Convex block; a plain prism in the game mesh."""
    if Q.radial >= 1:
        return bracket(points, h, bevel)
    return prism([p[:2] for p in points], h, min(bevel, h * .3)).xf(M((0, 0, -h / 2)))


# --------------------------------------------------------------------- paint
def paint(color, rough=.31, wear=.5, grime=.5, primer=(.13, .115, .10), under=(.42, .405, .38), scratch=.6, dust=.5, stripe=None, stain=.5, bare=0.0, gash=(), mud=0.0, scrape=(), fade=.5, level=0.0):
    """bare: chipped fields in contact zones. gash: single deep scratches, [(point, point, half
    width)] in rest space. scrape: broad scuffs of one hit, [(axis, sign, (a, b), (a, b), half
    width)], seen along +-x (y, z) or +-y (x, z). mud: dried splash from the floor up.
    fade: sun bleach on faces that look up. level: the legs get darker towards the floor."""
    return dict(kind='viper_paint', color=color, rough=rough, wear=wear, grime=grime, primer=primer, under=under, scratch=scratch,
                dust=dust, stripe=stripe, stain=stain, bare=bare, gash=gash, mud=mud, scrape=scrape, fade=fade, level=level)


def _vec(n, op, a, b=None, out=0):
    q = n.node('VectorMath', operation=op)
    n.put(q.inputs[0], a)
    if b is not None:
        n.put(q.inputs[1], b)
    return q.outputs[out]


def _scale(n, v, k):
    q = n.node('VectorMath', operation='SCALE')
    n.put(q.inputs[0], v)
    n.put(q.inputs['Scale'], k)
    return q.outputs[0]


def _segment(n, pos, a, b):
    """Distance from a line segment and the position 0..1 along it."""
    a, d = Vector(a), Vector(b) - Vector(a)
    q = _vec(n, 'SUBTRACT', pos, tuple(a))
    t = n.math('MULTIPLY', _vec(n, 'DOT_PRODUCT', q, tuple(d), 1), 1 / d.length_squared, clamp=True)
    return _vec(n, 'LENGTH', _vec(n, 'SUBTRACT', q, _scale(n, tuple(d), t)), None, 1), t


def _cells(n, pos, scale, seed=0.0, feature='F1'):
    """Random cells: local position in metres, random colour, distance 0..0.8."""
    v = n.node('TexVoronoi', feature=feature)
    n.put(v.inputs['Vector'], _vec(n, 'ADD', pos, (seed * 7.13, seed * 3.71, seed * 5.37)) if seed else pos)
    n.put(v.inputs['Scale'], scale)
    p = _vec(n, 'SUBTRACT', _vec(n, 'ADD', pos, (seed * 7.13, seed * 3.71, seed * 5.37)) if seed else pos, v.outputs['Position'])
    return p, v.outputs['Color'], v.outputs['Distance']


def _strokes(n, pos, scale, length, width, seed=0.0, bias=None, share=1.0):
    """Straight scratches: one thin plane per cell, cut to a random length. Its section with the
    surface is a clean line; bias = (weights, offset) turns the planes to a common direction."""
    p, col, _ = _cells(n, pos, scale, seed)
    d = _vec(n, 'SUBTRACT', col, (.5, .5, .5))
    if bias:
        d = _vec(n, 'ADD', _vec(n, 'MULTIPLY', d, bias[0]), bias[1])
    d = _vec(n, 'NORMALIZE', d)
    s = n.node('SeparateColor')
    n.put(s.inputs[0], col)
    off = n.math('ABSOLUTE', _vec(n, 'DOT_PRODUCT', p, d, 1))
    w = n.mul(n.add(.35, n.mul(s.outputs[1], .9)), width)
    L = n.mul(n.add(.35, n.mul(s.outputs[2], .75)), length)
    r = _vec(n, 'LENGTH', p, None, 1)
    taper = n.step(r, L, n.mul(L, .35))
    k = n.mul(n.step(off, n.mul(n.mul(w, taper), 1.25), n.mul(n.mul(w, taper), .55)), n.math('GREATER_THAN', L, r))
    return n.mul(k, n.math('LESS_THAN', s.outputs[0], share)) if share < 1 else k


def _shards(n, warp, scale, share, seed=0.0, lo=.18, hi=.62):
    """Single chips with a sharp outline: some cells of a grid lose a piece of random size.
    share: part of the cells that are hit (number or socket)."""
    _, col, dist = _cells(n, warp, scale, seed)
    s = n.node('SeparateColor')
    n.put(s.inputs[0], col)
    R = n.add(lo, n.mul(n.math('POWER', s.outputs[1], 2.2), hi - lo))
    return n.mul(n.math('LESS_THAN', s.outputs[0], share), n.step(dist, R, n.math('SUBTRACT', R, .07)))


def _gashes(n, pos, X, rows):
    """Deep single scratches: open metal in the middle, torn paint along the sides.
    Drawn from the front (x > 0) or the back, so one stroke crosses plates and gaps."""
    jit = n.node('TexNoise')
    n.put(jit.inputs['Vector'], pos)
    n.put(jit.inputs['Scale'], 60.0)
    p, out = _vec(n, 'MULTIPLY', _vec(n, 'ADD', pos, _scale(n, _vec(n, 'SUBTRACT', jit.outputs['Color'], (.5, .5, .5)), .0022)), (0, 1, 1)), None
    for (x, *a), (_, *b), w in rows:
        d, t = _segment(n, p, (0, *a), (0, *b))
        fade = n.math('POWER', n.mul(n.mul(t, n.inv(t)), 4), .4)
        k = n.mul(n.step(d, n.mul(fade, w), n.mul(fade, w * .35)), n.math('GREATER_THAN', n.mul(X, math.copysign(1, x)), .05))
        out = k if out is None else n.math('MAXIMUM', out, k)
    return out


def _scrapes(n, pos, X, Y, Z, rows):
    """One broad scuff per row. Returns the rubbed field and the bundle of fine cuts inside it."""
    field = cuts = None
    for axis, sign, a, b, w in rows:
        a, b = np.array(a, float), np.array(b, float)
        L = np.linalg.norm(b - a)
        d = (b - a) / L
        P, D = (Y, X) if axis == 'x' else (X, Y)
        p, q = n.math('SUBTRACT', P, a[0]), n.math('SUBTRACT', Z, a[1])
        t = n.mul(n.add(n.mul(p, d[0]), n.mul(q, d[1])), 1 / L)
        c = n.add(n.mul(p, -d[1]), n.mul(q, d[0]))
        v = n.node('CombineXYZ')
        n.put(v.inputs[0], n.mul(c, 1.0))
        n.put(v.inputs[1], n.mul(t, L * .035))
        n.put(v.inputs[2], w * 37 + a[0])
        g = n.noise(v.outputs[0], 620.0, 2.5, .62)
        wob = n.mul(n.math('SUBTRACT', n.noise(v.outputs[0], 55.0, 2), .5), w * 1.1)
        k = n.mul(n.step(n.math('ABSOLUTE', n.add(c, wob)), w, w * .62), n.mul(n.step(t, 0.0, .10), n.step(t, 1.0, .62)))
        k = n.mul(k, n.math('GREATER_THAN', n.mul(D, sign), .035))
        u = n.mul(k, n.step(n.add(g, n.mul(k, .10)), .585, .625))
        field = k if field is None else n.math('MAXIMUM', field, k)
        cuts = u if cuts is None else n.math('MAXIMUM', cuts, u)
    return field, cuts


def _paint(n, s):
    pos, edge, cave, ao = n.surface()
    sep = n.node('SeparateXYZ')
    n.put(sep.inputs[0], pos)
    X, Y, Z = sep.outputs
    nz = n.node('SeparateXYZ')
    n.put(nz.inputs[0], n.node('NewGeometry').outputs['Normal'])
    nz = nz.outputs[2]
    broad, mid = n.noise(pos, 4.2, 3), n.noise(pos, 44.0, 6, .66)
    small, fine = n.noise(pos, 130.0, 4, .6), n.noise(pos, 260.0, 2, .5)
    jit = n.noise(pos, 70.0, 4, .6, color=True)
    warp = _vec(n, 'ADD', pos, _scale(n, _vec(n, 'SUBTRACT', jit, (.5, .5, .5)), .011))
    raw = n.attr('kb_edge', 'Fac')
    groove = n.step(raw, -.72, -.90)                                 # floor of an engraved line, see plate()
    lip = n.step(raw, -.10, -.45)                                    # ... and its two lips: no wear there
    rim = n.math('POWER', n.sat(raw), 1.5)
    edge = n.mul(edge, n.inv(lip))
    hit = n.step(n.noise(pos, 6.0, 2, .5), .47, .64)                 # where the machine was struck; the rest stays whole
    # wear order, 0..1: 1 loses its paint first
    e = n.math('MAXIMUM', n.mul(edge, .62), n.mul(rim, .50))
    order = n.add(n.mul(e, n.lerp(hit, .20, 1.10)), n.add(n.mul(n.math('SUBTRACT', mid, .5), .80), n.mul(n.math('SUBTRACT', small, .5), .30)))
    near = n.lerp(n.math('MAXIMUM', rim, edge), .25, 1.0)
    s1 = _shards(n, warp, 60.0, n.mul(n.mul(n.lerp(hit, .02, .34), near), 1.0), 1)
    s2 = _shards(n, warp, 135.0, n.mul(n.lerp(hit, .02, .34), near), 2)
    order = n.add(order, n.mul(n.math('MAXIMUM', s1, s2), .52))
    if s['bare']:                                                     # fields where the body hits: many chips, close together
        zone = n.step(n.noise(pos, 8.5, 3, .55), .46, .66)
        b1, b2, b3 = _shards(n, warp, 34.0, n.mul(zone, .62), 3, .22, .74), _shards(n, warp, 78.0, n.mul(zone, .55), 4), _shards(n, warp, 170.0, n.mul(zone, .50), 5)
        order = n.add(order, n.mul(n.math('MAXIMUM', b1, n.math('MAXIMUM', b2, b3)), s['bare']))
    wear = n.sat(order)
    t = .84 - .52 * s['wear']
    chip = n.step(order, t, t + .012)
    nick = n.mul(_strokes(n, pos, 13.0, .040, .00095, 6, share=.45), hit)
    chip = n.math('MAXIMUM', chip, n.mul(nick, min(1, s['wear'] * 1.6)))
    prime = n.math('SUBTRACT', n.step(order, t - .100, t - .087), chip, clamp=True)
    edgeline = n.math('SUBTRACT', n.step(order, t - .140, t - .115), n.math('MAXIMUM', chip, prime), clamp=True)       # lifted border of the coat
    deep = field = None
    if s['gash']:
        deep = _gashes(n, pos, X, s['gash'])
        prime = n.math('MAXIMUM', prime, n.mul(n.step(deep, .02, .30), .9))
        chip = n.math('MAXIMUM', chip, n.step(deep, .35, .60))
        prime = n.math('SUBTRACT', prime, chip, clamp=True)
    if s['scrape']:
        field, cuts = _scrapes(n, pos, X, Y, Z, s['scrape'])
        chip = n.math('MAXIMUM', chip, n.mul(cuts, n.step(small, .40, .50)))
        prime = n.math('SUBTRACT', n.math('MAXIMUM', prime, cuts), chip, clamp=True)
    whole = n.inv(n.math('MAXIMUM', chip, prime))
    hair = n.math('MAXIMUM', _strokes(n, pos, 17.0, .050, .00042, 7), n.math('MAXIMUM', _strokes(n, pos, 21.0, .040, .00036, 8), _strokes(n, pos, 34.0, .024, .00034, 9)))
    scr = n.mul(n.mul(_strokes(n, pos, 11.0, .060, .00070, 10, share=.6), n.step(broad, .38, .60)), min(1, s['scratch']))
    if s['mud']:                                                      # shins and boots: scuffs run along the floor
        scr = n.math('MAXIMUM', scr, n.mul(_strokes(n, pos, 15.0, .060, .0011, 11, bias=((.5, .5, .9), (0, 0, .62))), n.step(Z, .50, .12)))
    hair, scr = n.mul(hair, whole), n.mul(scr, whole)
    occ = n.step(ao, .92, .25)
    cavity = n.sat(n.add(n.mul(occ, .85), n.mul(cave, .65)))
    dirt = n.sat(n.mul(n.mul(cavity, n.step(mid, .28, .60)), s['grime'] * 1.5))
    dirt = n.math('MAXIMUM', dirt, n.mul(groove, .90))
    # base colour: tone drift, bleached tops, darker undersides
    col = s['color']
    lum = sum(c * w for c, w in zip(col, (.21, .72, .07)))
    base = n.mix(n.step(broad, .30, .70), tuple(c * .80 for c in col), col)
    base = n.mix(n.mul(n.step(n.noise(pos, 13.0, 4), .46, .76), .20), base, tuple(c * .62 + lum * .34 for c in col))
    base = n.mix(n.mul(n.mul(n.step(n.add(nz, n.mul(n.math('SUBTRACT', broad, .5), .9)), .35, .95), .50), s['fade']), base, tuple(c * .84 + lum * .15 + .006 for c in col))
    base = n.mix(n.mul(n.step(nz, -.25, -.95), .40), base, tuple(c * .55 for c in col))
    if s['level']:
        low = n.step(n.add(Z, n.mul(n.math('SUBTRACT', broad, .5), .35)), .62, .10)
        base = n.mix(n.mul(low, s['level']), base, (col[0] * .46, col[1] * .43, col[2] * .5 + .006))
    if s['stripe']:
        (dx, dy, dz), period, dark = s['stripe']
        d = n.add(n.add(n.mul(X, dx), n.mul(n.math('ABSOLUTE', Y), dy)), n.mul(Z, dz))
        f = n.math('FRACT', n.mul(d, 1 / period))
        k = n.mul(n.step(f, .485, .495), n.inv(n.step(f, .99, 1.0)))
        base = n.mix(k, base, dark)
    # thin vertical runs of oil and rain dirt
    run = n.noise(n.stretch(pos, (0, 0, 0), (95, 95, 5.5)), 1.0, 2.5, .55)
    run = n.mul(n.mul(n.step(run, .60, .76), n.step(n.noise(pos, 6.5, 2), .48, .64)), s['stain'])
    under = n.mix(n.step(small, .35, .7), tuple(c * .55 for c in s['under']), s['under'])
    under = n.mix(n.mul(n.mul(n.step(mid, .50, .66), n.inv(hit)), .60), under, (.15, .075, .034))       # old chips have flash rust, fresh ones shine
    if deep is not None:
        under = n.mix(n.step(deep, .5, .8), under, (.60, .585, .56))
    pale = tuple(min(1, x * .66 + lum * .22 + .05) for x in col)
    c = n.mix(n.mul(hair, .16), base, pale)
    c = n.mix(n.mul(scr, .62), c, pale)
    c = n.mix(n.mul(edgeline, .45), c, tuple(min(1, x * 1.05 + .06) for x in col))
    if field is not None:
        c = n.mix(n.mul(field, .42), c, pale)
    c = n.mix(n.mul(run, .66), c, tuple(x * .24 for x in col))
    c = n.mix(prime, c, s['primer'])
    c = n.mix(chip, c, under)
    c = n.mix(n.mul(dirt, .92), c, (.020, .017, .014))
    # dust climbs from the floor and settles on the open faces
    level = n.add(Z, n.mul(n.math('SUBTRACT', broad, .5), .40))
    du = n.mul(n.mul(n.step(level, .66, .02), n.step(mid, .30, .70)), s['dust'])
    du = n.math('MAXIMUM', du, n.mul(n.mul(n.step(nz, .55, .98), n.step(small, .44, .66)), .15 * s['dust']))        # settled on tops
    c = n.mix(n.mul(du, .62), c, (.150, .122, .090))
    if s['mud']:
        sole = n.step(n.add(Z, n.mul(n.math('SUBTRACT', mid, .5), .11)), .105, .030)
        spl = n.math('MAXIMUM', n.mul(_shards(n, warp, 48.0, n.mul(n.step(level, .34, .03), .42), 12, .12, .50), n.step(small, .36, .46)), n.mul(sole, .92))
        spl = n.mul(spl, s['mud'])
        c = n.mix(n.mul(spl, .88), c, (.080, .062, .044))
        du = n.math('MAXIMUM', du, spl)
    # gloss: polished, greasy and dull patches over an orange peel; hairlines break the highlight
    r = n.add(s['rough'] - .13, n.mul(n.noise(pos, 7.5, 5, .70), .26))
    r = n.add(r, n.mul(n.math('SUBTRACT', fine, .5), .10))
    r = n.lerp(n.mul(n.step(n.noise(pos, 19.0, 3), .54, .70), .45), r, .54)
    r = n.lerp(hair, r, .50)
    r = n.lerp(scr, r, .56)
    r = n.lerp(run, r, .48)
    if field is not None:
        r = n.lerp(n.mul(field, .75), r, .58)
    r = n.lerp(prime, r, .72)
    r = n.lerp(chip, r, n.add(.26, n.mul(small, .26)))
    r = n.sat(n.lerp(n.math('MAXIMUM', dirt, n.mul(du, .9)), r, .84))
    m = n.sat(n.mul(chip, n.inv(n.math('MAXIMUM', n.math('MAXIMUM', dirt, du), n.mul(n.mul(n.step(mid, .50, .66), n.inv(hit)), .6)))))
    h = n.add(n.mul(n.inv(chip), .17), n.add(n.mul(n.inv(n.math('MAXIMUM', chip, prime)), .11), n.add(n.mul(n.inv(scr), .035), n.mul(n.inv(hair), .010))))
    if deep is not None:
        h = n.add(h, n.mul(n.inv(deep), .55))
    nrm = n.bump(h, .0014, 1.0)
    nrm = n.bump(n.noise(pos, 230.0, 1.5, .5), .00020, .55, nrm)     # orange peel, 4 mm wide
    nrm = n.bump(n.noise(pos, 16.0, 2), .00060, .5, nrm)             # hand-beaten plate, breaks up reflections
    n.finish(c, r, m, nrm, wear, cavity, n.inv(chip))


def _strike(n, s):
    """Forged steel that hits things: ground across the knuckles, clean straight cuts, shallow
    dents, dry streaks of other robots' paint."""
    pos, edge, cave, ao = n.surface()
    broad, mid, small = n.noise(pos, 9.0, 3), n.noise(pos, 55.0, 5, .62), n.noise(pos, 170.0, 3)
    grain = n.noise(n.stretch(pos, (0, 0, 0), (22, 640, 640)), 1.0, 2.5, .6)           # grinding marks run along x
    cast = n.noise(pos, 380.0, 3, .6)
    vor = n.node('TexVoronoi', feature='SMOOTH_F1')
    n.put(vor.inputs['Vector'], pos)
    n.put(vor.inputs['Scale'], 40.0)
    pick = n.step(n.noise(pos, 15.0, 2), .46, .58)
    dent = n.mul(n.step(vor.outputs['Distance'], .46, .05), pick)
    pits = n.mul(_shards(n, pos, 210.0, .16, 21, .10, .46), n.step(mid, .42, .56))
    hit = n.step(n.noise(pos, 11.0, 2), .40, .60)
    along = ((.3, 1, 1), (0, 0, 0))
    cut = n.math('MAXIMUM', n.mul(_strokes(n, pos, 20.0, .030, .00085, 22), hit), _strokes(n, pos, 14.0, .042, .00055, 23, bias=((.6, 1, 1), (0, 0, 0))))
    hair = n.math('MAXIMUM', _strokes(n, pos, 38.0, .022, .00036, 24, bias=along), _strokes(n, pos, 30.0, .026, .00036, 25))
    pol = n.sat(n.add(n.mul(n.step(n.add(edge, n.mul(n.math('SUBTRACT', mid, .5), .8)), .34, .85), .80), n.mul(n.step(broad, .5, .68), .30)))
    col = s['color']
    c = n.mix(n.step(broad, .32, .68), tuple(x * .66 for x in col), col)
    c = n.mix(n.mul(n.step(mid, .50, .72), .38), c, tuple(x * .48 for x in col))
    c = n.mix(n.mul(n.math('SUBTRACT', grain, .5), .55), c, tuple(min(.9, x * 1.6) for x in col))
    c = n.mix(pol, c, tuple(min(.9, x * 1.55 + .10) for x in col))
    c = n.mix(n.mul(hair, .30), c, (.60, .585, .56))
    c = n.mix(n.mul(cut, .85), c, (.74, .72, .69))
    c = n.mix(n.mul(pits, .8), c, tuple(x * .16 for x in col))
    # paint transfer: dry parallel streaks in the colours of the victims
    sm = n.mul(_strokes(n, pos, 16.0, .040, .0042, 26, bias=((.35, 1, 1), (0, 0, 0)), share=.30), n.step(n.noise(n.stretch(pos, (0, 0, 0), (40, 520, 520)), 1.0, 2), .50, .56))
    sm = n.mul(sm, n.step(small, .38, .50))
    tint = n.mix(n.step(n.noise(pos, 6.0, 1), .50, .54), (.26, .020, .016), (.36, .36, .35))
    c = n.mix(n.mul(sm, .85), c, tint)
    occ = n.step(ao, .88, .22)
    cavity = n.sat(n.add(n.mul(occ, .85), n.mul(cave, .7)))
    dirt = n.sat(n.mul(n.mul(cavity, n.step(mid, .26, .60)), 1.25))
    c = n.mix(n.mul(dirt, .88), c, (.020, .016, .013))
    r = n.add(s['rough'] - .05, n.mul(n.noise(pos, 17.0, 5, .65), .16))
    r = n.add(r, n.mul(n.math('SUBTRACT', grain, .5), .26))
    r = n.lerp(pol, r, s['rough'] * .62)
    r = n.lerp(n.mul(hair, .7), r, .42)
    r = n.lerp(cut, r, .20)
    r = n.lerp(n.math('MAXIMUM', sm, pits), r, .62)
    r = n.sat(n.lerp(dirt, r, .75))
    m = n.sat(n.mul(n.inv(n.mul(sm, .9)), n.inv(n.mul(dirt, .8))))
    h = n.add(n.mul(n.inv(dent), .62), n.add(n.mul(n.inv(cut), .16), n.mul(n.inv(pits), .16)))
    nrm = n.bump(h, .0020, 1.0)
    nrm = n.bump(n.add(n.mul(grain, .7), n.mul(cast, .5)), .00022, .8, nrm)
    n.finish(c, r, m, nrm, n.sat(n.mul(edge, .8)), cavity, 0.0)


def _torn(n, s):
    """Ripped plate. kb_edge runs from 0 (sound metal) to 1 (tear): soot, temper
    colours, then bright fractured steel at the very edge."""
    pos, edge, cave, ao = n.surface()
    e = n.add(n.attr('kb_edge', 'Fac'), n.mul(n.math('SUBTRACT', n.noise(pos, 60.0, 4, .6), .5), .26))
    mid = n.noise(pos, 90.0, 5, .62)
    ramp = n.node('ValToRGB')
    el = ramp.color_ramp.elements
    el[0].position, el[0].color = .0, (*s['color'], 1)
    el[1].position, el[1].color = 1.0, (.60, .58, .55, 1)
    for p, q in ((.22, tuple(x * .60 for x in s['color'])), (.44, (.034, .031, .030)), (.62, (.040, .042, .066)), (.71, (.105, .058, .085)), (.79, (.250, .160, .085)), (.86, (.36, .32, .27)), (.93, (.50, .48, .45))):
        k = el.new(p)
        k.color = (*q, 1)
    n.put(ramp.inputs[0], e)
    c = ramp.outputs[0]
    pull = n.mul(_strokes(n, pos, 60.0, .014, .00050, 31), n.step(e, .45, .75))                    # stretch marks where the sheet gave way
    c = n.mix(n.mul(pull, .7), c, (.62, .60, .57))
    soot = n.mul(n.step(n.noise(pos, 24.0, 4), .42, .60), n.step(e, .88, .45))
    c = n.mix(n.mul(soot, .80), c, (.014, .012, .011))
    occ = n.step(ao, .90, .25)
    cavity = n.sat(n.add(n.mul(occ, .85), n.mul(cave, .6)))
    c = n.mix(n.mul(cavity, .55), c, (.014, .012, .011))
    r = n.add(.27, n.mul(mid, .24))
    r = n.sat(n.lerp(n.math('MAXIMUM', soot, cavity), r, .82))
    m = n.sat(n.inv(n.mul(n.math('MAXIMUM', soot, cavity), .70)))
    nrm = n.bump(n.add(n.mul(mid, .55), n.add(n.mul(n.noise(pos, 24.0, 2), 1.0), n.mul(n.inv(pull), .25))), .0015, .85)
    n.finish(c, r, m, nrm, n.sat(e), cavity, 0.0)


def _metal2(n, s):
    """The kit's metal with crisper cuts and grease, for the frame and the machined parts."""
    pos, edge, cave, ao = n.surface()
    broad, mid = n.noise(pos, 7.0, 3), n.noise(pos, 60.0, 5, .62)
    raw = n.attr('kb_edge', 'Fac')
    occ = n.step(ao, .88, .22)
    cavity = n.sat(n.add(n.mul(occ, .85), n.mul(cave, .7)))
    dirt = n.sat(n.mul(n.mul(cavity, n.step(mid, .28, .62)), s['grime'] * 1.6))
    hit = n.step(n.noise(pos, 8.0, 2), .44, .62)
    pol = n.mul(n.mul(n.step(n.add(edge, n.mul(n.math('SUBTRACT', mid, .5), .6)), .30, .70), s['edge']), n.lerp(hit, .35, 1.1))
    v = s['var']
    col = s['color']
    c = n.mix(n.step(broad, .3, .7), tuple(x * (1 - .28 * v) for x in col), col)
    c = n.mix(n.mul(n.step(mid, .5, .75), .20 * v), c, tuple(x * .55 for x in col))
    c = n.mix(pol, c, tuple(min(.92, x * 1.5 + .10) for x in col))
    hair = _strokes(n, pos, 26.0, .030, .00040, 41)
    cut = n.mul(_strokes(n, pos, 15.0, .040, .00075, 42, share=.5), hit)
    c = n.mix(n.mul(n.math('MAXIMUM', n.mul(hair, .35), cut), .6), c, tuple(min(.85, x * 1.7 + .14) for x in col))
    c = n.mix(n.mul(dirt, .85), c, (.020, .017, .014))
    r = n.add(s['rough'] - .08 * v, n.mul(n.noise(pos, 14.0, 5, .65), .20 * v))
    nrm = None
    if s['brushed']:
        st = n.noise(n.stretch(pos, (.2, .1, .3), (14, 14, 900)), 1.0, 2.0)
        r = n.add(r, n.mul(n.math('SUBTRACT', st, .5), .26 * s['brushed']))
    if s['cast']:
        nrm = n.bump(n.noise(pos, 330.0, 3, .6), .00040 * s['cast'], .8)
    r = n.lerp(hair, r, .50)
    r = n.lerp(n.math('MAXIMUM', pol, cut), r, max(.14, s['rough'] * .60))
    r = n.sat(n.lerp(dirt, r, .72))
    m = n.sat(n.inv(n.mul(dirt, .8)))
    n.finish(c, r, m, n.bump(n.inv(cut), .0002, .8, nrm), n.sat(n.mul(edge, .8)), cavity, 0.0)


def metal2(*a, **k):
    return {**MT.metal(*a, **k), 'kind': 'viper_metal'}


MT._BUILD.update(viper_paint=_paint, viper_strike=_strike, viper_torn=_torn, viper_metal=_metal2)



def anod(color, teal, rough=.33, wear=.4, grime=.6, skin=.35, dust=.5, mud=0.0, edge=.7, shift=.55, cells=105.0, lead=.46):
    """Anodised aluminium: dyed oxide on bright metal. No primer, no flakes: it wears thin on
    edges and shows bright lines where it is cut. teal: the second dye, near borders and on
    faces that look up. skin: laser-etched scale cells."""
    return dict(kind='viper_anod', color=color, teal=teal, rough=rough, wear=wear, grime=grime, skin=skin, dust=dust, mud=mud, edge=edge, shift=shift, cells=cells, lead=lead)


def _anod(n, s):
    pos, edge, cave, ao = n.surface()
    sep = n.node('SeparateXYZ')
    n.put(sep.inputs[0], pos)
    X, Y, Z = sep.outputs
    nz = n.node('SeparateXYZ')
    n.put(nz.inputs[0], n.node('NewGeometry').outputs['Normal'])
    nz = nz.outputs[2]
    broad, mid, small = n.noise(pos, 5.0, 3), n.noise(pos, 48.0, 6, .64), n.noise(pos, 150.0, 4, .6)
    raw = n.attr('kb_edge', 'Fac')
    groove = n.step(raw, -.72, -.90)
    lip = n.step(raw, -.10, -.45)
    rim = n.sat(raw)
    edge = n.mul(edge, n.inv(lip))
    hit = n.step(n.noise(pos, 7.0, 2, .5), .46, .64)
    # etched cells, 9 mm, longer than wide, only visible as a change of gloss and a shallow line
    v = n.node('TexVoronoi', feature='DISTANCE_TO_EDGE')
    n.put(v.inputs['Vector'], n.stretch(pos, (0, 0, 0), (1.25, 1.25, .75)))
    n.put(v.inputs['Scale'], s['cells'])
    n.put(v.inputs['Randomness'], .62)                                           # rows of scales, not cracked glaze
    coarse_ = s['cells'] < 80                                                     # large plates: 18 mm cells cut deep enough to be seen across the stage
    line = n.mul(n.step(v.outputs['Distance'], .075, .030), n.mul(n.inv(n.step(rim, .02, .35)), s['skin']))
    e = n.math('MAXIMUM', n.mul(edge, .70), n.mul(n.math('POWER', rim, 1.7), s['lead']))
    order = n.add(n.mul(e, n.lerp(hit, .25, 1.10)), n.add(n.mul(n.math('SUBTRACT', mid, .5), .72), n.mul(n.math('SUBTRACT', small, .5), .30)))
    # what goes next when she is hit: borders and ridges first, so bare metal shows from half damage on
    wear = n.sat(n.math('MAXIMUM', order, n.mul(n.math('MAXIMUM', n.mul(edge, .62), n.mul(n.math('POWER', rim, 1.3), .60)), n.lerp(hit, .72, 1.05))))
    t = .86 - .50 * s['wear']
    thin = n.step(order, t - .16, t + .02)                                     # the dye gets pale before it is gone
    bare = n.step(order, t, t + .05)
    hair = n.math('MAXIMUM', _strokes(n, pos, 17.0, .050, .00038, 7), _strokes(n, pos, 30.0, .026, .00034, 8))
    cut = n.math('MAXIMUM', n.mul(_strokes(n, pos, 11.0, .060, .00062, 10, share=.5), n.step(broad, .42, .60)), n.mul(_strokes(n, pos, 14.0, .034, .00090, 6, share=.45), hit))
    if s['mud']:
        cut = n.math('MAXIMUM', cut, n.mul(_strokes(n, pos, 15.0, .060, .0010, 11, bias=((.5, .5, .9), (0, 0, .62))), n.step(Z, .50, .12)))
    occ = n.step(ao, .92, .25)
    cavity = n.sat(n.add(n.mul(occ, .85), n.mul(cave, .65)))
    dirt = n.math('MAXIMUM', n.sat(n.mul(n.mul(cavity, n.step(mid, .28, .60)), s['grime'] * 1.5)), n.mul(groove, .92))
    col, teal = s['color'], s['teal']
    base = n.mix(n.step(broad, .30, .70), tuple(c * .72 for c in col), col)
    sh = n.sat(n.add(n.mul(n.step(rim, .0, .9), .75), n.mul(n.step(n.add(nz, n.mul(n.math('SUBTRACT', broad, .5), .8)), .20, .95), .65)))
    base = n.mix(n.mul(sh, s['shift']), base, teal)
    base = n.mix(n.mul(n.step(nz, -.2, -.95), .45), base, tuple(c * .5 for c in col))
    base = n.mix(n.mul(line, .85 if coarse_ else .55), base, tuple(c * (.16 if coarse_ else .30) for c in col))
    alu = (.60, .62, .59)
    pale = tuple(c * .55 + a * .30 for c, a in zip(teal, alu))
    c = n.mix(n.mul(thin, .60), base, pale)
    c = n.mix(n.mul(hair, .22), c, pale)
    c = n.mix(n.mul(cut, .80), c, alu)
    c = n.mix(bare, c, alu)
    c = n.mix(n.mul(dirt, .92), c, (.016, .018, .014))
    level = n.add(Z, n.mul(n.math('SUBTRACT', broad, .5), .40))
    du = n.mul(n.mul(n.step(level, .60, .02), n.step(mid, .32, .70)), s['dust'])
    du = n.math('MAXIMUM', du, n.mul(n.mul(n.step(nz, .55, .98), n.step(small, .46, .68)), .10 * s['dust']))
    if s['mud']:
        jit = n.noise(pos, 70.0, 4, .6, color=True)
        warp = _vec(n, 'ADD', pos, _scale(n, _vec(n, 'SUBTRACT', jit, (.5, .5, .5)), .011))
        sole = n.step(n.add(Z, n.mul(n.math('SUBTRACT', mid, .5), .10)), .085, .025)
        spl = n.math('MAXIMUM', n.mul(_shards(n, warp, 48.0, n.mul(n.step(level, .30, .03), .36), 12, .12, .50), n.step(small, .36, .46)), n.mul(sole, .85))
        du = n.math('MAXIMUM', du, n.mul(spl, s['mud']))
    c = n.mix(n.mul(du, .66), c, (.120, .105, .080))
    r = n.add(s['rough'] - .10, n.mul(n.noise(pos, 8.5, 5, .68), .20))
    st = n.noise(n.stretch(pos, (.2, .1, .3), (16, 16, 760)), 1.0, 2.0)
    r = n.add(r, n.mul(n.math('SUBTRACT', st, .5), .10))
    r = n.lerp(line, r, .60)
    r = n.lerp(hair, r, .46)
    r = n.lerp(cut, r, .26)
    r = n.lerp(bare, r, n.add(.36, n.mul(small, .14)))                           # worn borders are brushed and dull, not chrome
    r = n.sat(n.lerp(n.math('MAXIMUM', dirt, n.mul(du, .9)), r, .82))
    m = n.sat(n.mul(n.inv(n.mul(dirt, .85)), n.inv(n.mul(du, .8))))
    h = n.add(n.mul(n.inv(line), .42 if coarse_ else .16), n.add(n.mul(n.inv(cut), .10), n.mul(n.inv(bare), .05)))
    nrm = n.bump(h, .0012, 1.0)
    nrm = n.bump(n.noise(pos, 14.0, 2), .00050, .45, nrm)
    n.finish(c, r, m, nrm, wear, cavity, n.inv(bare))


def _web(n, s):
    """Hood membrane: stretched skin. Veins leave the hinge, fan out and fork towards the border; the
    sheet is thin and pale between the ribs, thick and dark along them, and turns into fine scales
    at the hem. make.py takes the light that comes through from this colour."""
    import scales
    F, fz = scales.Fan, s['z']
    pos, edge, cave, ao = n.surface()
    t = n.sat(n.attr('kb_edge', 'Fac'))                                         # 0 at the hub, 1 at the outer border
    sep = n.node('SeparateXYZ')
    n.put(sep.inputs[0], pos)
    y = n.math('SUBTRACT', n.math('ABSOLUTE', sep.outputs[1]), F.AY)
    z = n.math('SUBTRACT', sep.outputs[2], fz)
    a = n.math('ARCTAN2', z, n.math('MAXIMUM', n.add(y, .02), .004))
    rho = n.math('SQRT', n.add(n.mul(y, y), n.mul(z, z)))
    comb = lambda A, B, C: (lambda q: (n.put(q.inputs[0], A), n.put(q.inputs[1], B), n.put(q.inputs[2], C), q.outputs[0])[-1])(n.node('CombineXYZ'))
    broad, mid = n.noise(pos, 9.0, 3), n.noise(pos, 80.0, 5, .62)
    bent = n.add(a, n.mul(n.math('SUBTRACT', n.noise(pos, 11.0, 2), .5), .11))

    def veins(k, along, w0, w1, seed):
        """Valley lines of a noise that is much longer along the ribs than across: threads that fork and join."""
        q = n.noise(comb(n.mul(bent, k), n.mul(rho, along), seed), 1.0, 1.5, .5)
        return n.step(n.math('ABSOLUTE', n.math('SUBTRACT', q, .5)), w1, w0)
    v1 = veins(6.0, 2.2, .004, .034, 1.7)
    v2 = n.mul(veins(15.0, 5.0, .006, .038, 5.1), n.step(t, .22, .50))
    v3 = n.mul(veins(34.0, 11.0, .006, .040, 9.3), n.step(t, .48, .78))
    vein = n.math('MAXIMUM', n.math('MAXIMUM', v1, n.mul(v2, .72)), n.mul(v3, .34))
    # distance from the ribs
    near = None
    for ph in F.RIB:
        g = scales.Fan(fz)
        P0, P1 = g.point(ph, .03)[0], g.point(ph, float(g.radius(ph)) * .55)[0]
        P2 = g.point(ph, float(g.radius(ph)))[0]
        for A_, B_ in ((P0, P1), (P1, P2)):
            d, _ = _segment(n, comb(sep.outputs[0], n.math('ABSOLUTE', sep.outputs[1]), sep.outputs[2]), A_, B_)
            near = d if near is None else n.math('MINIMUM', near, d)
    thick = n.step(near, .052, .010)
    thin = n.mul(n.mul(n.inv(thick), n.step(t, .10, .42)), n.lerp(broad, .55, 1.15))
    c = n.mix(n.sat(thin), s['color'], s['bright'])
    c = n.mix(n.mul(n.step(n.noise(pos, 26.0, 4, .6), .50, .74), .30), c, tuple(x * .55 for x in s['bright']))
    c = n.mix(n.mul(vein, .86), c, (.012, .058, .020))
    # hem: skin becomes scale
    hem = n.step(n.add(t, n.mul(n.math('SUBTRACT', broad, .5), .10)), .80, .95)
    fine = n.node('TexVoronoi', feature='DISTANCE_TO_EDGE')
    n.put(fine.inputs['Vector'], pos)
    n.put(fine.inputs['Scale'], 85.0)
    grain = n.step(fine.outputs['Distance'], .10, .02)
    c = n.mix(n.mul(hem, .92), c, n.mix(grain, (.014, .115, .070), (.006, .020, .015)))
    occ = n.step(ao, .85, .20)
    c = n.mix(n.mul(occ, .22), c, (.010, .024, .008))
    r = n.add(n.lerp(vein, s['rough'], .50), n.mul(n.math('SUBTRACT', mid, .5), .18))
    h = n.add(n.mul(vein, .8), n.add(n.mul(n.mul(hem, n.inv(grain)), .7), n.mul(mid, .10)))
    n.finish(c, r, 0.0, n.bump(h, .0020, .9), n.sat(n.mul(edge, .4)), occ, 0.0)


MT._BUILD.update(viper_anod=_anod, viper_web=_web)

GREEN, TEAL = (.018, .270, .135), (.020, .340, .330)
DEEP, DEEP2 = (.012, .062, .056), (.018, .110, .125)
SMALL = (.030, .150, .070)
BONE = (.560, .520, .400)
PALETTE = dict(
    # three finishes: polished large plates, satin dark ones, dull small scales
    armor=anod(GREEN, TEAL, .27, wear=.62, skin=.80, cells=54.0, lead=.92),
    armor_leg=anod(tuple(x * .92 for x in GREEN), TEAL, .34, wear=.76, skin=.75, mud=.75, dust=.8, grime=.8, cells=54.0, lead=1.05),
    armor2=anod(DEEP, DEEP2, .42, wear=.56, skin=.25, shift=.5, lead=.80),
    armor3=anod(SMALL, DEEP2, .60, wear=.52, skin=.30, shift=.35, edge=.5, cells=95.0, lead=.88),
    scute=paint(BONE, .42, wear=.42, grime=.85, primer=(.17, .16, .13), under=(.46, .45, .41), scratch=.8, dust=.3, stain=.6, fade=.2),
    fang=metal2((.66, .64, .58), .17, brushed=.4, edge=.25, grime=.45, var=.5),
    web=dict(kind='viper_web', color=(.060, .260, .035), bright=(.460, .800, .085), rough=.40, z=1.700),
    knuckle=dict(kind='viper_strike', color=(.330, .324, .315), rough=.31),
    torn=dict(kind='viper_torn', color=(.205, .225, .215)),
    frame=metal2((.150, .156, .160), .36, edge=.80, grime=.6, cast=.4, var=.9),
    cast=metal2((.30, .31, .31), .48, cast=1.0, edge=.55, grime=.75, var=.8),
    dark=metal2((.085, .090, .094), .30, edge=.80, grime=.5, var=.8),
    steel=metal2((.56, .55, .52), .25, brushed=.5, edge=.4, grime=.65, var=.8),
    bolt=metal2((.36, .35, .34), .34, edge=.6, grime=.7),
    decal=MT.solid((.62, .66, .52), .5, grime=.4, edge=0),
    polymer=MT.solid((.030, .036, .035), .38, grain=.6, edge=.5, grime=.6),
    rubber=MT.solid((.015, .016, .015), .74, grain=.8, edge=.35, grime=.8),
    cable=MT.solid((.055, .060, .057), .60, grain=.4, weave=1.0, edge=.3, grime=.7),
    light=MT.glow((.16, 1.0, .02), 1.6, .02),
    hot=MT.glow((1.0, .16, .02), 2.5),
)


# ----------------------------------------------------------------- lettering
_L = [(.36, 0), (.22, 0), (0, .18), (0, .82), (.22, 1), (.36, 1)]
_R = [(1 - x, y) for x, y in _L]
GLYPH = {
    '0': [_L, _R], 'O': [_L, _R],
    '1': [[(.12, .80), (.50, 1), (.50, .56)], [(.50, .44), (.50, 0)]],
    'M': [[(0, 0), (0, 1)], [(1, 0), (1, 1)], [(.14, .92), (.50, .45), (.86, .92)]],
    '2': [[(0, .80), (.22, 1), (.78, 1), (1, .82), (1, .62), (.62, .40)], [(.44, .30), (0, .04), (0, 0), (1, 0)]],
    '4': [[(.70, 1), (0, .30), (1, .30)], [(.74, .60), (.74, .40)], [(.74, .20), (.74, 0)]],
    'V': [[(0, 1), (.24, 0)], [(1, 1), (.76, 0)]],
    'I': [[(.5, 0), (.5, 1)]], 'D': [[(0, 0), (0, 1), (.36, 1)], [(.36, 0), (.78, 0), (1, .18), (1, .82), (.78, 1), (.52, 1)]],
    'C': [[(.36, 1), (.22, 1), (0, .82), (0, .18), (.22, 0), (.36, 0)], [(.52, 0), (.80, 0), (1, .18)], [(.52, 1), (.80, 1), (1, .84)]],
    'U': [[(0, 1), (0, .18), (.22, 0), (.42, 0)], [(.58, 0), (.78, 0), (1, .18), (1, 1)]], 'P': [[(0, 0), (0, 1), (.36, 1)], [(.50, 1), (.80, 1), (1, .84), (1, .60), (.80, .44), (.2, .44)]],
    'L': [[(0, 1), (0, 0), (.30, 0)], [(.44, 0), (1, 0)]],
    'T': [[(0, 1), (.40, 1)], [(.60, 1), (1, 1)], [(.50, .84), (.50, 0)]],
    'K': [[(0, 1), (0, 0)], [(.95, 1), (.20, .52)], [(.32, .46), (1, 0)]],
    'G': [[(.36, 1), (.22, 1), (0, .82), (0, .18), (.22, 0), (.36, 0)], [(.52, 0), (.78, 0), (1, .18), (1, .46), (.60, .46)], [(.52, 1), (.80, 1), (1, .84)]],
    'H': [[(0, 1), (0, 0)], [(1, 1), (1, 0)], [(.18, .5), (.82, .5)]],
    'A': [[(0, 0), (.44, 1)], [(1, 0), (.56, 1)], [(.32, .28), (.68, .28)]],
    'E': [[(.36, 1), (0, 1), (0, 0), (.36, 0)], [(.5, 1), (1, 1)], [(.5, 0), (1, 0)], [(.18, .5), (.85, .5)]],
    'R': [[(0, 0), (0, 1), (.36, 1)], [(.50, 1), (.80, 1), (1, .84), (1, .62), (.80, .46), (.2, .46)], [(.60, .32), (1, 0)]],
    'S': [[(1, .84), (.8, 1), (.22, 1), (0, .84), (0, .64), (.2, .52), (.42, .52)], [(.58, .48), (.8, .48), (1, .36), (1, .16), (.8, 0), (.2, 0), (0, .16)]],
    'N': [[(0, 0), (0, 1)], [(.16, .86), (.84, .14)], [(1, 0), (1, 1)]],
    '-': [[(.12, .5), (.88, .5)]], ' ': [],
}


def _strip(pts, t, w, h):
    """Mitred stroke of width t through glyph points; box w x h."""
    p = np.array([(t / 2 + x * (w - t), t / 2 + y * (h - t)) for x, y in pts])
    q = [p[0]]
    for a, b in zip(p, p[1:]):                       # subdivide so that it follows curved plates
        m = max(1, int(np.linalg.norm(b - a) / .16))
        q += [a + (b - a) * k / m for k in range(1, m + 1)]
    p = np.array(q)
    d = np.diff(p, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    p[0] -= d[0] * t / 2 * (pts[0][1] in (0, 1) and abs(d[0][1]) > .9)
    p[-1] += d[-1] * t / 2 * (pts[-1][1] in (0, 1) and abs(d[-1][1]) > .9)
    nn = np.c_[-d[:, 1], d[:, 0]]
    V = []
    for i in range(len(p)):
        a, b = nn[max(i - 1, 0)], nn[min(i, len(nn) - 1)]
        m = (a + b) / max(1 + a @ b, .5)
        V += [p[i] + m * t / 2, p[i] - m * t / 2]
    return V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(p) - 1)]


def on_surface(S, u, v, pts, faces, h, rot=0.0, mat='decal'):
    """Lay 2D geometry (metres, x right, y up) on a loft plate whose top is h."""
    n, (U, V) = S.normal(u, v), S.jac(u, v)
    right = V / np.linalg.norm(V)
    up = np.cross(n, right)
    a = math.radians(rot)
    x = right * math.cos(a) + up * math.sin(a)
    y = np.cross(n, x)
    K = np.linalg.lstsq(np.c_[U, V], np.c_[x, y], rcond=None)[0]
    p2, faces = [np.asarray(q, float) for q in pts], [tuple(f) for f in faces]
    for _ in range(3):                                # split long triangles so the patch follows bends
        tri, out = [t for f in faces for t in ([f] if len(f) == 3 else [(f[0], f[1], f[2]), (f[0], f[2], f[3])])], []
        if len(p2) > 700 or max(np.linalg.norm(p2[a] - p2[b]) for t in tri for a, b in zip(t, t[1:] + t[:1])) < .013:
            break
        mid = {}
        def half(a, b):
            k = (min(a, b), max(a, b))
            if k not in mid:
                mid[k] = len(p2)
                p2.append((p2[a] + p2[b]) / 2)
            return mid[k]
        for a, b, c in tri:
            d, e, f_ = half(a, b), half(b, c), half(c, a)
            out += [(a, d, f_), (d, b, e), (f_, e, c), (d, e, f_)]
        faces = out
    uv = np.array(p2) @ K.T + (u, v)
    g = Geo(S.point(uv[:, 0], uv[:, 1], h + .00035), list(faces))
    f = g.f[0]
    if np.cross(g.v[f[1]] - g.v[f[0]], g.v[f[2]] - g.v[f[0]]) @ n < 0:
        g.f = [q[::-1] for q in g.f]
    return Group([(g, mat, None)])


def stencil(S, u, v, string, size=.03, h=.01, rot=0.0, mat='decal', aspect=.62, weight=.20, space=.17):
    pts, faces, x = [], [], 0.0
    for ch in string:
        for st in GLYPH[ch]:
            V, F = _strip(st, weight, aspect, 1.0)
            b = len(pts)
            pts += [(p[0] + x, p[1]) for p in V]
            faces += [tuple(i + b for i in f) for f in F]
        x += aspect + space
    p = np.array(pts) - ((x - space) / 2, .5)
    return on_surface(S, u, v, p * size, faces, h, rot, mat)


BOLT = [(.36, 1), (.84, 1), (.56, .60), (.90, .60), (.14, -.02), (.40, .43), (.06, .43)]      # VOLT's mark


def emblem(S, u, v, size=.05, h=.01, rot=0.0, mat='decal', ring=False):
    p = [((x - .48) * size, (y - .49) * size) for x, y in BOLT]
    f = [(0, 6, 5, 2), (0, 2, 1), (2, 5, 4, 3)]
    if ring:
        n, b = 28, len(p)
        for q in (.82, .92):
            p += [(q * size * math.cos(TAU * k / n), q * size * math.sin(TAU * k / n)) for k in range(n)]
        f += [(b + n + k, b + n + (k + 1) % n, b + (k + 1) % n, b + k) for k in range(n) if k % 14 not in (0, 13)]
    return on_surface(S, u, v, p, f, h, rot, mat)


# --------------------------------------------------------------------- parts
def coil(r, h, turns=6, wire=.007, mat='copper', core='dark'):
    """Induction winding about Z from 0 to h on an iron core with end collars."""
    g = Group()
    g.add(lathe([(0, -.004), (r * 1.10, -.004, .001), (r * 1.10, .003, .001), (r * .80, .003), (r * .80, h - .003), (r * 1.10, h - .003, .001), (r * 1.10, h + .004, .001), (0, h + .004)]), core)
    pitch = (h - .008) / turns
    if Q.grooves:
        for i in range(turns):
            z = .004 + pitch * (i + .5)
            g.add(lathe([(r * .80, z - pitch * .46), (r * .96, z - pitch * .44, pitch * .2), (r, z, pitch * .34), (r * .96, z + pitch * .44, pitch * .2), (r * .80, z + pitch * .46)], seg=None), mat)
    else:
        g.add(lathe([(r * .82, .003), (r * .97, .004), (r * .97, h - .004), (r * .82, h - .003)]), mat)
    return g


def fins(w, d, h, n, t=.0028, mat='cast', base=.006):
    """Heat sink: n blades across w (local X), depth d (Y), height h (Z)."""
    g = Group()
    g.add(prism([(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)], base, .001), mat)
    n = n if Q.radial >= 1 else max(4, n)
    for i in range(n):
        x = -w / 2 + w * (i + .5) / n
        b = bracket([(-d / 2, 0, .001), (d / 2, 0, .001), (d / 2 * .92, h, .004), (-d / 2 * .92, h, .004)], t, t * .3)
        g.add(b, mat, xf=M((x, 0, 0)) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))))
    return g


def octa(w, h, c, r=.004):
    """Chamfered rectangle outline for bracket()."""
    a, b = w / 2, h / 2
    return [(-a + c, -b, r), (a - c, -b, r), (a, -b + c, r), (a, b - c, r), (a - c, b, r), (-a + c, b, r), (-a, b - c, r), (-a, -b + c, r)]


def bonded(g, bone):
    return Group([(a, m, b or bone) for a, m, b in g.items])


def pair(o):
    return [(u, -v, *k) for u, v, *k in o]


def sym(half):
    """Close a half outline (v >= 0 side, listed upwards) over v = 0."""
    return half + [(u, -v, *k) for u, v, *k in half[::-1]]


def hose(points, r, bones, kind='rubber', **kw):
    """Hose skinned between two bones, from the first to the last point."""
    p, q = Vector(points[0]), Vector(points[-1])
    with coarse(30.0):
        return P.flex(P.cable(points, r, kind, **kw), bones[0], bones[1], p, q)


def cut(S, u, v, w, h, r=.005, c=.004):
    """Rectangular hole outline of w metres along u and h metres along v."""
    a, b = S.du(u, v, w / 2), S.dv(u, v, h / 2)
    return rect(u - a, u + a, v - b, v + b, r, c)


def patch(S, u, v, w, h, r=.004, c=.006, corners=(1, 1, 1, 1)):
    a, b = S.du(u, v, w / 2), S.dv(u, v, h / 2)
    return rect(u - a, u + a, v - b, v + b, r, c, corners)


def inlay(S, outline, top, mat='armor', raised=.0014, line=True):
    """Access panel or stiffening pad, 1 to 2 mm proud with a scored border. Only in
    the bake source: it lives in the normal map."""
    if not Q.grooves:
        return Group()
    return Group([(plate(S, outline, raised + .003, top - .003, min(.0012, raised * .8), groove=(.0036, .0013, .0011) if line else None, back=None), mat, None)])


def slot(S, u, v, w, h, top, mat='black'):
    """Dark slotted recess, bake source only."""
    if not Q.grooves:
        return Group()
    o = patch(S, u, v, w, h, h * .3, 0)
    ring = patch(S, u, v, w + .005, h + .005, h * .4, 0)
    return Group([(plate(S, ring, .0035, top - .0026, .0009, back=None), 'steel', None), (plate(S, o, .0010, top + .0002, .0003, back=None), mat, None)])


def bars(S, u, v, n, pitch, w, h, top, mat='decal'):
    """Row of painted tick marks along v; symmetric, so it may be baked."""
    g = Group()
    if Q.grooves:
        for i in range(n):
            q = v + S.dv(u, v, (i - (n - 1) / 2) * pitch)
            g.add(plate(S, patch(S, u, q, w, h, .0004, 0), .00035, top, .0001, back=None), mat)
    return g


def chevrons(S, u, v, n, pitch, size, top, mat='decal', rot=0.0):
    g = Group()
    if Q.grooves:
        for i in range(n):
            x = (i - (n - 1) / 2) * pitch
            t = size * .30
            p = [(x - size * .5, -size * .5), (x - size * .5 + t, -size * .5), (x + size * .1 + t, 0), (x + size * .1, 0), (x - size * .5 + t, size * .5), (x - size * .5, size * .5)]
            g.add(on_surface(S, u, v, p, [(0, 1, 2, 3), (3, 2, 4, 5)], top, rot, mat))
    return g


def carrier(S, uvs, depth, w=.028, t=.011, lift=0.0, mat='frame'):
    """Forged arm from the beam to the underside of a plate: a foot under the shell and a tapered
    web that stands on the frame. This is what carries the armour; it is seen from behind."""
    g = Group()
    for q in uvs:
        u, v = q[:2]
        dp = q[2] if len(q) > 2 else depth
        o, nn = Vector(S.point(u, v, lift)), Vector(S.normal(u, v))
        a = Vector(S.point(u + .02, v) - S.point(u - .02, v))
        a = (a - nn * a.dot(nn)).normalized()
        F = Matrix((a, -nn, a.cross(-nn))).transposed().to_4x4()
        F.translation = o
        k = w / 2
        p = [(-k * 1.5, -.002), (k * 1.5, -.002), (k * 1.4, .006), (k * .72, .016), (k * .80, dp), (-k * .80, dp), (-k * .72, .016), (-k * 1.4, .006)]
        if Q.radial < 1:
            g.add(prism([(-k * 1.45, 0), (k * 1.45, 0), (k * .76, .014), (k * .80, dp), (-k * .80, dp), (-k * .76, .014)], t, .0012).xf(M((0, 0, -t / 2))), mat, xf=F)
        else:
            g.add(bracket([(x, y, .003) for x, y in p], t, .0016), mat, xf=F)
            g.add(bracket([(-k * 1.4, -t * 1.0, .004), (k * 1.4, -t * 1.0, .004), (k * 1.4, t * 1.0, .004), (-k * 1.4, t * 1.0, .004)], .005, .0012), mat, xf=F @ M((0, .002, 0), (90, 0, 0)))
    return g


def knuckle_hinge(S, u, v, h, L=.044, r=.0068, mat='steel'):
    """Piano hinge laid into the seam between two plates: barrel, pin heads, five knuckles."""
    p, a = Vector(S.point(u, v, h)), Vector(S.point(u + .02, v) - S.point(u - .02, v)).normalized()
    if Q.radial < 1:
        return Group([(lathe([(0, 0), (r, 0), (r, L), (0, L)], 8), mat, None)]).xf(look(p - a * L / 2, a))
    q = [(0, -.0016), (r * .55, -.0016, .0005), (r * .55, 0)]
    for i in range(5):
        z0, z1 = L * i / 5, L * (i + 1) / 5
        q += [(r * .82, z0), (r, z0 + .0008), (r, z1 - .0008), (r * .82, z1)]
    q += [(r * .55, L), (r * .55, L + .0016, .0005), (0, L + .0016)]
    return Group([(lathe(q), mat, None)]).xf(look(p - a * L / 2, a))


def latch(S, u, v, h, rot=0.0, L=.036, w=.017):
    """Over-centre clasp that locks two plates: base, lever, hook."""
    F = S.frame(u, v, h) @ M(rot=(0, 0, rot))
    g = Group()
    g.add(slab([(-L / 2, -w / 2), (L / 2, -w / 2), (L / 2, w / 2), (-L / 2, w / 2)], .005, .0014), 'dark', xf=F @ M((0, 0, .0022)))
    g.add(slab([(-L * .34, -w * .30), (L * .46, -w * .36), (L * .46, w * .36), (-L * .34, w * .30)], .005, .0016), 'steel', xf=F @ M((0, 0, .0062)))
    if Q.radial >= 1:
        g.add(lathe([(0, -w * .52), (.0030, -w * .52, .0006), (.0030, w * .52, .0006), (0, w * .52)]), 'bolt', xf=F @ M((-L * .30, 0, .0060), (90, 0, 0)))
    return g


def weld(S, uvs, h, r=.0036, mat='armor'):
    """Hand-laid bead along a line on a plate, bake source only."""
    if not Q.grooves:
        return Group()
    p = np.concatenate([np.array([S.point(u0 + (u1 - u0) * t, v0 + (v1 - v0) * t, h) for t in np.linspace(0, 1, 60, endpoint=False)]) for (u0, v0), (u1, v1) in zip(uvs, uvs[1:])])
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    t = np.linspace(0, d[-1], int(d[-1] / .0007))
    c = np.c_[[np.interp(t, d, p[:, i]) for i in range(3)]].T
    k = 1 - .30 * ((t / .0042) % 1) ** 1.6
    return Group([(sweep(c, ngon(12, r), scale=k), mat, None)])


def idplate(S, u, v, w, h, top):
    """Riveted aluminium rating plate with etched rows, bake source only."""
    if not Q.grooves:
        return Group()
    g = Group([(plate(S, patch(S, u, v, w, h, .003, .001), .0022, top - .0010, .0005, back=None), 'steel', None)])
    for i, (a, b) in enumerate(((.62, .30), (.80, .06), (.74, -.12), (.46, -.30))):
        g.add(plate(S, patch(S, u + S.du(u, v, w * b), v - S.dv(u, v, h * (.86 - a) * .5), w * .085, h * a, .0004, 0), .0006, top + .0010, .0002, back=None), 'black')
    for a in (1, -1):
        for b in (1, -1):
            g.add(P.bolts_on(S, [(u + S.du(u, v, a * (w / 2 - .0036)), v + S.dv(u, v, b * (h / 2 - .0036)))], .0040, 'rivet', h=top + .0012))
    return g


def louvre(S, u, v, w, h, n, top, depth=.012, turn=90):
    """Kit vent seated in a plate hole: w across (v), h along u. Cut the plate with
    cut(S, u, v, h - .004, w - .004)."""
    return P.vent(w, h, n, depth).xf(S.frame(u, v, top + .001) @ M(rot=(0, 0, turn)))


def _tube(P3, w, n, k, mat, taper=None):
    """Smooth hose or wire through a few points: n rings of k sides in the game mesh."""
    lo = Q.radial < 1
    c = curve(P3, 12)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
    m = n if lo else max(40, n * 5)
    c = np.c_[[np.interp(np.linspace(0, d[-1], m), d, c[:, i]) for i in range(3)]].T
    return c, sweep(c, geo.ngon(k if lo else 18, w * (1.03 if lo else 1)), caps=False)


def torn(r, h, seed, kind='arm', cap=False):
    """Ripped joint, local Z out of the body. Every joint breaks in its own way:
    arm    the shoulder drive: casing peeled open, bearing race with loose balls, a snapped
           solid shaft, two burst pressure hoses, loose wires
    leg    the hip: cast housing cracked in lumps, a hollow splined axle sheared off, two bent
           steel pipes, one hose
    head   the neck: thin collar, a broken vertebra on its column, a fan of signal wires
    cap: the same break seen on the part that flew off, with fewer triangles."""
    lo, rnd, g = Q.radial < 1, random.Random(seed), Group()
    # --- casing: a jagged rim between random tips and notches; lips bend outwards, a few inwards
    nt = {'arm': 9, 'leg': 7, 'head': 8}[kind]
    tip = {'arm': .50, 'leg': .30, 'head': .56}[kind] * h
    wall = {'arm': .0058, 'leg': .0120, 'head': .0062}[kind]
    ang = np.sort((np.arange(nt) + [rnd.uniform(.08, .92) for _ in range(nt)]) * TAU / nt)
    keys = []
    for i, a0 in enumerate(ang):
        a1 = ang[(i + 1) % nt] + (TAU if i == nt - 1 else 0)
        big = i % 4 == 1
        keys.append((a0, tip * (rnd.uniform(1.05, 1.35) if big else rnd.uniform(.35, .85)), r * (rnd.uniform(.34, .50) if big else rnd.choice((-.16, .06, .14, .22)))))
        keys.append((a0 + (a1 - a0) * rnd.uniform(.16, .40), tip * rnd.uniform(.30, .60), r * rnd.uniform(.02, .12)))           # broken shoulder of the tongue
        keys.append((a0 + (a1 - a0) * rnd.uniform(.52, .80), tip * rnd.uniform(-.06, .16), 0.0))                                # notch
    keys.sort()
    ka = np.array([q[0] for q in keys])
    if lo:
        n0 = {'arm': 26, 'leg': 24, 'head': 18}[kind] - (3 if cap else 0)
        a = np.sort(ka % TAU)
        while len(a) < n0:                                            # fill the widest gaps
            d = np.diff(np.r_[a, a[0] + TAU])
            i = int(np.argmax(d))
            a = np.sort(np.r_[a, (a[i] + d[i] / 2) % TAU])
    else:
        a = np.arange(288) * TAU / 288
    n = len(a)
    per = lambda y: np.interp(a, np.r_[ka - TAU, ka, ka + TAU], np.r_[y, y, y])
    H, B = per(np.array([q[1] for q in keys])), per(np.array([q[2] for q in keys]))
    if not lo:
        saw = lambda k, f: np.abs(((a * k / TAU + f) % 1) * 2 - 1)
        H = H + h * (.050 * saw(31, .2) * saw(13, .6) + .030 * saw(67, .4) - .022)
        ker = np.array([.25, .5, .25])
        B = np.convolve(np.r_[B[-4:], B, B[:4]], np.ones(9) / 9, 'same')[4:-4]
    H = np.maximum(H, -h * .10)
    base = -h * .16
    bend = lambda t: (B * t ** 2.0, base + (H - base) * t - np.abs(B) * .50 * t ** 2.6)
    ts = ((.0, 1.0) if cap else (.0, .62, 1.0)) if lo else np.linspace(0, 1, 15)
    rows, near = [(np.full(n, r), np.full(n, -h * .5))], [0]
    for t in ts:
        dr, z = bend(t)
        rows.append((r + dr, z)), near.append(t)
    for t in ((1.0, .0) if lo else ts[::-1]):
        dr, z = bend(t)
        w = wall * (1 - .30 * t)
        k = np.clip(B / (.4 * r), -1, 1) * t                         # the inner face follows the turn of the lip
        rows.append((r + dr - w * (1 - .5 * np.abs(k)), z + w * .8 * k)), near.append(t)
    rows.append((np.full(n, r - wall), np.full(n, -h * .40))), near.append(0)
    V = np.concatenate([np.c_[q * np.cos(a), q * np.sin(a), z] for q, z in rows])
    k = len(rows)
    f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(k - 1) for j in range(n)]
    q = Geo(V, f + [tuple(reversed([(k - 1) * n + j for j in range(n)]))[::-1]])
    q.edge = np.repeat(near, n).astype(float)
    g.add(q, 'torn')
    seg = (12 if cap else 14 if kind != 'head' else 10) if lo else 96
    if kind != 'head':
        g.add(geo.lathe([(r * 1.12, -h * .5), (r * 1.10, -h * .20), (r * .98, -h * .19)] if lo else [(r * 1.12, -h * .5), (r * 1.12, -h * .24), (r * 1.08, -h * .19), (r * .98, -h * .19)], seg, not lo), 'frame')     # flange the casing was bolted to
        if not lo:
            g.add(P.around(P.bolt(r * .15, 'hex', washer=False), 10, r * 1.05), None, xf=M((0, 0, -h * .19)))
    m = (10 if cap else 12 if kind != 'head' else 10) if lo else 88
    b = np.arange(m) * TAU / m
    tilt = lambda x, y: .40 * x - .20 * y
    ring = lambda rr, z, j: np.c_[rr * np.cos(b), rr * np.sin(b), z + tilt(rr * np.cos(b), rr * np.sin(b)) + j]
    jag = lambda amp, s: amp * (np.sin(b * 3 + s) * .5 + np.sin(b * 7 + 2 * s) * .35 + np.sin(b * 11 + 5 * s) * .25)
    strips = lambda c, m_: [(i * m_ + j, i * m_ + (j + 1) % m_, (i + 1) * m_ + (j + 1) % m_, (i + 1) * m_ + j) for i in range(c) for j in range(m_)]

    def glowing(rings, top, close=True):
        """Fracture face from rings [(radius, height, jag, heat)] outside in."""
        P_ = [ring(x, top + z, jag(am, seed + i * 1.7)) for i, (x, z, am, _) in enumerate(rings)]
        F, heat = strips(len(rings) - 1, m), np.repeat([x[3] for x in rings], m)
        if close:
            c = (len(rings) - 1) * m
            P_.append(np.array([[0, 0, top + rings[-1][1]]]))
            F += [(c + j, c + (j + 1) % m, c + m) for j in range(m)]
            heat = np.r_[heat, 0.0]
        q = Geo(np.concatenate(P_), F)
        glow.heat(q, heat, seed)
        g.add(q, 'hot')

    def throat(r0, r1, z0, z1, t0=.52):
        """Sooty funnel around the break; it carries the red light of the core outwards."""
        q = geo.lathe([(r1, z1), (r1 * .55 + r0 * .45, (z0 + z1) * .5), (r0, z0)], seg, False)
        rad = np.hypot(q.v[:, 0], q.v[:, 1])
        glow.heat(q, t0 + (.985 - t0) * np.clip((rad - r0) / (r1 - r0), 0, 1) ** .7, seed)
        g.add(q, 'hot')

    def race(r1, r0, z, w, xf):
        g.add(geo.lathe([(r1, z - w), (r1, z), (r1 * .55 + r0 * .45, z), (r0, z - w * .55)], seg, False) if lo else
              geo.lathe([(r1, z - w), (r1, z, .0012), (r1 * .55 + r0 * .45, z, .0010), (r0, z - w * .5), (r1 * .55 + r0 * .45, z - w)], seg), 'steel', xf=xf)

    def ball(rr, t, z, s):
        q = geo.lathe([(s, -s * .1), (s * .72, s * .70), (0, s)], 6, False) if lo else geo.lathe([(0, -s)] + [(s * math.cos(w), s * math.sin(w)) for w in np.linspace(-1.4, 1.4, 16)] + [(0, s)], 28, False)
        g.add(q, 'chrome', xf=M((rr * math.cos(t), rr * math.sin(t), z)))

    def path(t, o, l, lean, side, sag=.30):
        e = Vector((math.cos(t), math.sin(t), 0))
        s = Vector((-e.y, e.x, 0)) * side
        up = Vector((0, 0, 1))
        return [e * o - up * h * .36, e * o * 1.03 + up * l * .20, e * (o + lean * .30) + s * .22 + up * l * .56, e * (o + lean * .68) + s * .62 + up * l * .82, e * (o + lean) + s + up * (l * .92 - r * sag)]

    def burst_hose(t, w, l, lean, side, wet=False):
        c, q = _tube(path(t, r * .60, l, lean, side), w, 6, 6, 'rubber')
        g.add(q, 'rubber')
        d = (Vector(c[-1]) - Vector(c[-2])).normalized()
        o = look(Vector(c[-1]) - d * w * .4, d)
        # shredded end: the wall opens like a collar, bright braid inside
        g.add(geo.lathe([(w, 0), (w * 1.55, w * 1.5), (w * .72, w * .4)] if lo else [(w, 0), (w * 1.22, w * .5), (w * 1.55, w * 1.5), (w * 1.15, w * 1.2), (w * .72, w * .3), (0, w * .1)], 6 if lo else 36, False), 'rubber', xf=o)
        g.add(geo.lathe([(w * 1.36, -w * 1.9), (w * 1.36, -w * .4), (w * .9, -w * .2)] if lo else [(w * 1.0, -w * 1.95), (w * 1.36, -w * 1.9, .0008), (w * 1.36, -w * .4, .0008), (w * 1.0, -w * .3)], 6 if lo else 36, not lo), 'steel', xf=o)
        if wet:                                                       # coolant still runs out of it: a lit thread and two drops
            e = Vector(c[-1]) + d * w * .8
            g.add(sweep([e - d * w * .6, e + d * w * .7 - Vector((0, 0, w * .5)), e + d * w * 1.1 - Vector((0, 0, w * 2.4)), e + d * w * 1.1 - Vector((0, 0, w * 4.6))], geo.ngon(4 if lo else 12, w * .42), scale=[1.3, 1.0, .55, .16]), 'light')

    def wire(t, w, l, lean, side, mat, o=.60):
        c, q = _tube(path(t, r * o, l, lean, side, .5), w, 5, 4, mat)
        g.add(q, mat)
        d = (Vector(c[-1]) - Vector(c[-2])).normalized()
        for _ in range(1 if lo else 9):                              # frayed copper
            u = d * w * 5.0 + Vector([rnd.uniform(-1, 1) for _ in range(3)]) * w * 2.4
            g.add(sweep([Vector(c[-1]) - d * w * .6, Vector(c[-1]) + u * .45, Vector(c[-1]) + u], geo.ngon(3 if lo else 6, w * (.36 if lo else .20)), caps=not lo), 'copper')
        rnd.seed(int(seed * 100 + t * 50))

    if kind == 'arm':
        rs, top = r * .43, h * .30
        race(r * .90, r * .66, -h * .06, h * .22, M(rot=(6, -5, 0)))
        for t in ((.3, 1.25, 3.4) if not cap else (.5, 2.4)):
            ball(r * .69, t + seed, -h * .10, r * .105)
        throat(rs * 1.02, r * .66, -h * .22, -h * .10)
        side = Geo(np.concatenate([np.c_[rs * np.cos(b), rs * np.sin(b), np.full(m, -h * .34)], ring(rs, top - h * .18, 0), ring(rs * 1.02, top, jag(h * .055, seed))]), strips(2, m))
        side.edge = np.repeat([.10, .55, .97], m).astype(float)
        g.add(side, 'torn')
        glowing([(rs * 1.02, 0, h * .055, .93), (rs * .86, h * .07, h * .045, .60), (rs * .60, h * .13, h * .028, .28), (rs * .28, h * .10, h * .014, .08)], top)
        burst_hose(.9 + seed, r * .125, h * 1.15, r * .55, r * .30)
        burst_hose(3.6 + seed, r * .105, h * .95, r * .40, -r * .45)
        for i, (t, l) in enumerate(((2.2, 1.9), (4.6, 1.45), (5.5, 2.2)) if not cap else ((2.2, 1.6),)):
            wire(t + seed, r * .052, h * l, r * rnd.uniform(.35, .85), r * rnd.uniform(-.6, .6), ('cable', 'rubber', 'cable')[i])
    elif kind == 'leg':
        r1, r0, top = r * .60, r * .33, h * .34                        # hollow axle: wall r0..r1
        teeth = 11 if lo else 12
        nn = teeth * (2 if lo else 10)
        aa = np.arange(nn) * TAU / nn
        rr = r1 * (1.0 + .085 * (np.sign(np.sin(aa * teeth + .4)) if not lo else np.where(np.arange(nn) % 2, 1, -1)))
        g.add(Geo(np.concatenate([np.c_[rr * np.cos(aa), rr * np.sin(aa), np.full(nn, z)] for z in (-h * .34, top * .12)] + [np.c_[r1 * .9 * np.cos(aa), r1 * .9 * np.sin(aa), np.full(nn, top * .16)]]), strips(2, nn)), 'steel')      # spline
        side = Geo(np.concatenate([ring(r1 * .93, -h * .10, 0), ring(r1 * .93, top - h * .20, 0), ring(r1 * .95, top, jag(h * .075, seed))]), strips(2, m))
        side.edge = np.repeat([.10, .55, .97], m).astype(float)
        g.add(side, 'torn')
        glowing([(r1 * .95, 0, h * .075, .93), (r1 * .84, h * .05, h * .050, .30), (r1 * .68, h * .04, h * .050, .22), (r0, -h * .02, h * .060, .72), (r0 * .94, -h * .30, 0, .80)], top, close=False)
        q = geo.lathe([(r0 * .95, -h * .30), (0, -h * .32)], m, False)      # dark bore, still warm at its wall
        glow.heat(q, np.clip(.84 + .13 * (1 - np.hypot(q.v[:, 0], q.v[:, 1]) / r0), 0, 1), seed)
        g.add(q, 'hot')
        throat(r1 * .98, r * .93, -h * .16, -h * .06, .62)
        for t, l, w in (((.7, .95, .085), (2.0, .70, .070)) if not cap else ((.7, .7, .085),)):       # steel pipes, bent and pinched
            e = Vector((math.cos(t + seed), math.sin(t + seed), 0)) * r * .78
            up = Vector((0, 0, 1))
            c, q = _tube([e - up * h * .3, e * 1.02 + up * h * l * .35, e * 1.10 + up * h * l * .70, e * 1.42 + up * h * l], r * w, 6, 7, 'cast')
            g.add(q, 'cast')
            d = (Vector(c[-1]) - Vector(c[-2])).normalized()
            g.add(geo.lathe([(r * w, 0), (r * w * 1.18, r * w * .35), (r * w * .80, r * w * .30), (r * w * .72, -r * w * .9), (0, -r * w)], 5 if lo else 32, False), 'steel', xf=look(c[-1], d))
        burst_hose(3.9 + seed, r * .115, h * .95, r * .50, r * .35)
        for i, (t, l) in enumerate(((5.0, 1.5), (3.0, 1.2)) if not cap else ()):
            wire(t + seed, r * .050, h * l, r * rnd.uniform(.4, .8), r * rnd.uniform(-.5, .5), ('cable', 'rubber')[i], .78)
    else:
        bz = lambda z, k, q: box8(z, r * .86 * k, r * 1.06 * k, .42, r * .10, -r * .10)
        v = Loft([bz(-h * .36, .92, 0), bz(-h * .02, 1.0, 0), bz(h * .16, .96, 0)], None, .004)              # vertebra: a machined block ...
        g.add(body(v, bevel=.0036), 'steel')
        g.add(geo.lathe([(r * .60, h * .16), (r * .56, h * .22), (r * .40, h * .22)], 9 if lo else 60, not lo), 'rubber', xf=M((-r * .10, 0, 0)))
        rs, top = r * .40, h * .52                                       # ... and its column, broken at an angle
        col = Geo(np.concatenate([np.c_[rs * 1.12 * np.cos(b), rs * 1.12 * np.sin(b), np.full(m, h * .14)], ring(rs, top - h * .16, 0), ring(rs * 1.02, top, jag(h * .070, seed))]) + (-r * .10, 0, 0), strips(2, m))
        col.edge = np.repeat([.10, .55, .97], m).astype(float)
        g.add(col, 'torn')
        k0 = len(g.items)
        glowing([(rs * 1.02, 0, h * .070, .80), (rs * .80, h * .06, h * .050, .36), (rs * .45, h * .09, h * .030, .06)], top)
        g.items[k0:] = [(x.xf(M((-r * .10, 0, 0))), a_, b_) for x, a_, b_ in g.items[k0:]]
        throat(r * .42, r * .92, -h * .24, -h * .10, .34)
        for y in ((.62, -.62) if not cap else (.62,)):                    # tilt cylinders: rods snapped off
            l = h * (.62 if y > 0 else .40)
            g.add(geo.lathe([(r * .15, -h * .36), (r * .15, h * .05), (r * .085, h * .06), (r * .080, l), (0, l + r * .05)] if lo else [(r * .15, -h * .36), (r * .15, h * .05, .001), (r * .085, h * .06), (r * .082, l), (r * .05, l + r * .03), (0, l + r * .06)], 6 if lo else 40, not lo), 'chrome', xf=M((r * .34, y * r, 0), (rnd.uniform(-7, 7), rnd.uniform(-5, 9), 0)))
        burst_hose(2.75, r * .150, h * 1.30, r * .46, r * .35, True)
        if not cap:
            burst_hose(5.35, r * .135, h * 1.05, r * .62, -r * .25, True)
        N = (3 if lo else 5) if not cap else 3                                            # signal loom: a fan of thin wires out of one collar
        o = Vector((-r * .30, -r * .60, 0))
        g.add(geo.lathe([(r * .20, -h * .36), (r * .20, h * .10), (r * .13, h * .12)], 6 if lo else 40, False), 'dark', xf=M(o))
        for i in range(N):
            t = TAU * i / N + .3
            e = Vector((math.cos(t), math.sin(t), 0))
            l = h * rnd.uniform(1.0, 1.9)
            lean = Vector((rnd.uniform(-.2, .35), rnd.uniform(-.55, .25), 0)) * r + e * r * .22
            w = r * .038
            c, q = _tube([o + e * r * .09 + Vector((0, 0, h * .05)), o + e * r * .11 + Vector((0, 0, l * .40)), o + e * r * .16 + lean * .45 + Vector((0, 0, l * .78)), o + e * r * .2 + lean + Vector((0, 0, l * rnd.uniform(.80, 1.0)))], w, 6, 4, 'cable')
            g.add(q, ('rubber', 'cable', 'copper')[i % 3])
            d = (Vector(c[-1]) - Vector(c[-2])).normalized()
            for _ in range(1 if lo else 6):
                u = d * w * 6 + Vector([rnd.uniform(-1, 1) for _ in range(3)]) * w * 1.6
                g.add(sweep([Vector(c[-1]) - d * w * .5, Vector(c[-1]) + u], geo.ngon(3 if lo else 6, w * (.55 if lo else .25)), caps=not lo), 'copper')
            rnd.seed(seed * 100 + i)
    return g
