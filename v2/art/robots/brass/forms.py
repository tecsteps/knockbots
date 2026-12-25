"""BRASS: palette, boiler-maker's metals and his own part builders.

Everything on him is rolled, cast or turned: round sections, hoops, dished ends, rivets in
rows with a constant pitch. No chamfered boxes, that is VOLT's language.

metal3()   copper, brass and iron that have been under steam: tarnish in broad islands, polish
           where he is touched, lime runs under seams, soot towards the stacks, oil at the
           joints, dust from the floor up. Same tagged channels as the kit's materials.
"""
from base import *
from base import _vec, _strokes, _shards, _scale, _tube, causes        # noqa: F401
from kit.rig import MIRROR, swap_bone, swap
import base

PITCH = .032                                       # rivet pitch, the same on the whole machine


# ------------------------------------------------------------------- metals
def metal3(color, rough=.32, tarnish=.6, oxide=(.070, .036, .020), polish=.6, soot=1.0, lime=.5, green=.0, cast=.0, oil=.4, dust=.3, bare=.0, brushed=0.0, grime=.8, var=.45, cloud=.28, scuff=None):
    """tarnish: share of dark oxide. polish: bright edges and rubbed fields. bare: extra polish of
    contact zones. green: verdigris in the corners. cloud: share of the soft oxide islands; the rest of the
    oxide sits in seams, round rivets and in hard-edged spots. scuff: direction of the scrapes (x, y, z)."""
    return dict(kind='brass_steam', color=color, rough=rough, tarnish=tarnish, oxide=oxide, polish=polish, soot=soot, lime=lime, green=green, cast=cast,
                oil=oil, dust=dust, bare=bare, brushed=brushed, grime=grime, var=var, cloud=cloud, scuff=scuff)


def _steam(n, s):
    pos, edge, cave, ao = n.surface()
    sep = n.node('SeparateXYZ')
    n.put(sep.inputs[0], pos)
    X, Y, Z = sep.outputs
    nz = n.node('SeparateXYZ')
    n.put(nz.inputs[0], n.node('NewGeometry').outputs['Normal'])
    nz = nz.outputs[2]
    broad, mid = n.noise(pos, 3.6, 4, .55), n.noise(pos, 26.0, 6, .62)
    small, fine = n.noise(pos, 95.0, 5, .62), n.noise(pos, 240.0, 2, .5)
    raw = n.sat(n.attr('kb_edge', 'Fac'))
    groove = n.step(n.attr('kb_edge', 'Fac'), -.72, -.90)
    occ = n.step(ao, .92, .22)
    cavity = n.sat(n.add(n.mul(occ, .85), n.mul(cave, .7)))
    hit = n.step(n.noise(pos, 7.0, 2), .44, .62)
    col = s['color']
    v = s['var']
    # broad islands of oxide: brown on copper and brass, with a purple temper rim where it was hot
    isl = n.add(n.mul(broad, .62), n.add(n.mul(mid, .34), n.mul(small, .10)))
    t = .66 - .28 * s['tarnish']
    ox = n.mul(n.step(isl, t, t + .16), s['cloud'])
    rimm = n.mul(n.math('SUBTRACT', n.step(isl, t - .05, t + .02), n.step(isl, t, t + .16), clamp=True), s['cloud'])
    seam = n.step(n.add(cavity, n.mul(n.math('SUBTRACT', mid, .5), .55)), .16, .58)                   # oxide creeps out of seams and from under rivets
    jit = n.noise(pos, 70.0, 4, .6, color=True)
    warp = _vec(n, 'ADD', pos, _scale(n, _vec(n, 'SUBTRACT', jit, (.5, .5, .5)), .011))
    spot = n.math('MAXIMUM', _shards(n, warp, 52.0, n.mul(n.lerp(hit, .03, .22), s['tarnish']), 61, .10, .52), _shards(n, warp, 120.0, n.mul(n.lerp(hit, .04, .26), s['tarnish']), 62))
    ox = n.math('MAXIMUM', ox, n.math('MAXIMUM', n.mul(seam, .92), n.mul(spot, .80)))
    clean = n.mix(n.step(mid, .32, .70), tuple(c * .78 for c in col), col)
    clean = n.mix(n.mul(n.step(small, .48, .70), .30 * v), clean, tuple(c * .55 for c in col))
    warm = tuple(c * .42 + o * .58 for c, o in zip(col, s['oxide']))
    c = n.mix(n.mul(ox, .86), clean, n.mix(n.step(small, .35, .65), s['oxide'], warm))
    c = n.mix(n.mul(rimm, .30 * v), c, (col[0] * .62, col[1] * .34, col[2] * .62 + .03))
    # rubbed bright: edges, rivet heads, fields that hit or get handled
    rub = n.mul(n.step(n.add(n.math('MAXIMUM', edge, n.mul(n.math('POWER', raw, 1.6), .55)), n.mul(n.math('SUBTRACT', mid, .5), .9)), .30, .74), s['polish'])
    rub = n.mul(rub, n.lerp(hit, .45, 1.15))
    if s['bare']:
        zone = n.mul(n.step(n.noise(pos, 9.0, 3, .55), .44, .60), n.step(n.add(small, n.mul(mid, .6)), .62, .80))
        rub = n.math('MAXIMUM', rub, n.mul(zone, s['bare']))
    rub = n.sat(rub)
    bright = tuple(min(.92, x * 1.28 + .07) for x in col)
    c = n.mix(rub, c, bright)
    hair = n.math('MAXIMUM', _strokes(n, pos, 24.0, .034, .00040, 51), _strokes(n, pos, 17.0, .050, .00038, 52))
    cut = n.mul(_strokes(n, pos, 13.0, .046, .0010, 53, share=.55), hit)
    c = n.mix(n.mul(n.math('MAXIMUM', n.mul(hair, .30), cut), .75), c, bright)
    if s['scuff']:                                                    # broad scrapes in the direction the part moves
        sv = Vector(s['scuff']).normalized()
        q = _vec(n, 'ADD', pos, _scale(n, tuple(sv), n.mul(_vec(n, 'DOT_PRODUCT', pos, tuple(sv), 1), -.955)))
        st = n.noise(q, 420.0, 2.5, .62)
        sc = n.mul(n.step(st, .56, .62), n.mul(n.step(n.noise(q, 46.0, 2), .50, .60), n.step(n.noise(pos, 10.0, 2), .40, .58)))
        c = n.mix(n.mul(sc, .85), c, bright)
        cut = n.math('MAXIMUM', cut, n.mul(sc, .8))
    dents = n.node('TexVoronoi', feature='SMOOTH_F1')
    n.put(dents.inputs['Vector'], pos)
    n.put(dents.inputs['Scale'], 19.0)
    dent = n.mul(n.step(dents.outputs['Distance'], .50, .04), n.step(n.noise(pos, 5.0, 2), .50, .64))
    # lime and rust runs, straight down
    run = n.noise(n.stretch(pos, (0, 0, 0), (75, 75, 3.6)), 1.0, 3.0, .58)
    run = n.mul(n.mul(n.step(run, .56, .72), n.step(n.noise(pos, 5.0, 2), .44, .64)), s['lime'])
    c = n.mix(n.mul(run, .34), c, (.300, .262, .205))
    dark = n.noise(n.stretch(pos, (0, 0, 0), (52, 52, 2.6)), 1.0, 3.0, .60)
    dark = n.mul(n.mul(n.step(dark, .56, .70), n.step(n.noise(_vec(n, 'ADD', pos, (3.1, 1.7, .4)), 4.5, 2), .46, .62)), s['oil'])
    c = n.mix(n.mul(dark, .72), c, (.022, .015, .010))
    if s['green']:
        g = n.mul(n.mul(n.step(n.add(cavity, n.mul(n.math('SUBTRACT', mid, .5), .9)), .34, .72), n.step(small, .40, .58)), s['green'])
        c = n.mix(n.mul(g, .75), c, (.085, .205, .150))
    else:
        g = 0.0
    dirt = n.sat(n.mul(n.mul(cavity, n.step(mid, .26, .60)), s['grime'] * 1.5))
    dirt = n.math('MAXIMUM', dirt, n.mul(groove, .9))
    c = n.mix(n.mul(dirt, .90), c, (.016, .012, .009))
    # soot: from the stacks down the back and shoulders; the front stays clean
    so = n.add(n.mul(n.step(Z, 1.26, 1.78), .75), n.mul(n.step(X, .06, -.24), .55))
    so = n.mul(n.step(n.add(so, n.mul(n.math('SUBTRACT', isl, .5), 1.5)), .72, 1.35), n.step(Z, .92, 1.28))
    so = n.mul(n.mul(so, s['soot']), n.lerp(rub, 1.0, .35))
    c = n.mix(n.mul(so, .84), c, (.011, .010, .010))
    lev = n.add(Z, n.mul(n.math('SUBTRACT', broad, .5), .40))
    du = n.mul(n.mul(n.step(lev, .50, .02), n.step(mid, .30, .70)), s['dust'])
    du = n.math('MAXIMUM', du, n.mul(n.mul(n.step(nz, .6, .98), n.step(small, .46, .68)), .16 * s['dust']))
    c = n.mix(n.mul(du, .55), c, (.135, .108, .080))
    r = n.add(s['rough'] - .06, n.mul(n.noise(pos, 11.0, 5, .66), .18 * v))
    r = n.add(r, n.mul(n.math('SUBTRACT', fine, .5), .08))
    r = n.lerp(ox, r, n.add(s['rough'] + .10, n.mul(small, .22)))
    if s['brushed']:
        st = n.noise(n.stretch(pos, (.2, .1, .3), (14, 14, 900)), 1.0, 2.0)
        r = n.add(r, n.mul(n.math('SUBTRACT', st, .5), .24 * s['brushed']))
    r = n.lerp(rub, r, max(.15, s['rough'] * .62))
    r = n.lerp(n.math('MAXIMUM', cut, n.mul(hair, .5)), r, .24)
    r = n.lerp(run, r, .62)
    r = n.lerp(dark, r, .20)                                           # oil is wet
    r = n.sat(n.lerp(n.math('MAXIMUM', n.math('MAXIMUM', dirt, so), n.mul(du, .9)), r, .80))
    m = n.sat(n.mul(n.inv(n.mul(n.math('MAXIMUM', dirt, so), .92)), n.inv(n.math('MAXIMUM', n.mul(du, .8), n.mul(run, .35)))))
    if s['green']:
        m, r = n.mul(m, n.inv(n.mul(g, .8))), n.lerp(g, r, .78)
    h = n.add(n.mul(n.inv(dent), .55), n.add(n.mul(n.inv(cut), .10), n.mul(n.inv(ox), .025)))
    nrm = n.bump(h, .0022, 1.0)
    nrm = n.bump(n.noise(pos, 13.0, 2), .0008, .55, nrm)               # hand-beaten sheet
    if s['cast']:
        nrm = n.bump(n.noise(pos, 300.0, 3, .62), .00050 * s['cast'], .9, nrm)
    c, r, m = causes(n, pos, c, r, m)
    # Battle wear: the engine bares metal where the third channel is set. On brass and copper only scrapes and rims open,
    # on the soft sheet of the boiler hard spots as well; the second channel darkens, that is the soot of a long fight.
    order = n.sat(n.add(n.mul(edge, .55), n.add(n.mul(spot, .42), n.mul(cut, .50))))
    sooty = n.math('MAXIMUM', cavity, n.step(n.add(n.mul(broad, .6), n.mul(mid, .5)), .50, .66))
    n.finish(c, r, m, nrm, order, sooty, s['cloud'])


MT._BUILD.update(brass_steam=_steam)

COPPER, BRASS, DARK = (.560, .205, .095), (.560, .345, .105), (.300, .185, .062)
ORANGE = (.150, .0335, .0085)                                            # burnt orange coach enamel, bible 4, a tone darker under soot
UNDER = (.105, .040, .022)
PALETTE = dict(
    jacket=paint(ORANGE, .37, primer=UNDER, under=(.32, .135, .066), wear=.72, grime=1.25, stain=1.0, scratch=1.0, dust=.22, bare=.42, fade=.08, level=.3, soot=1.35),            # boiler jacket: enamel over copper
    jacket_leg=paint(tuple(c * .80 for c in ORANGE), .38, primer=UNDER, under=(.30, .125, .060), wear=.74, grime=1.1, stain=1.0, scratch=1.0, dust=.22, bare=.52, mud=.42, fade=.05, level=.35),
    copper=metal3((.320, .118, .055), .35, tarnish=.86, oxide=(.085, .032, .020), polish=.8, green=.55, lime=.7),
    pipe=metal3((.600, .235, .115), .24, tarnish=.55, oxide=(.120, .042, .026), polish=.9, green=.35, lime=.4),
    brass=metal3(tuple(c * .58 for c in BRASS), .34, tarnish=.62, oxide=(.070, .038, .015), polish=1.0, green=.30, lime=.4, soot=.55),
    brass_hit=metal3(tuple(c * .62 for c in BRASS), .34, tarnish=.55, oxide=(.060, .033, .014), polish=1.0, bare=.0, lime=.1, soot=.4, cloud=.16, scuff=(1, .12, .1)),       # fists, toe caps, shoulder tops
    bronze=metal3(DARK, .33, tarnish=.70, oxide=(.060, .036, .018), polish=.85, green=.35, cast=.4),
    stack=metal3((.052, .047, .044), .50, tarnish=.85, oxide=(.060, .026, .013), polish=.45, cast=1.0, lime=.55, oil=.4, soot=1.5, cloud=.5),            # chimney iron: soot, rust, runs
    iron=metal3((.105, .098, .092), .40, tarnish=.62, oxide=(.052, .032, .023), polish=.85, cast=1.0, lime=.45, oil=.7, soot=.45),
    iron_hit=metal3((.190, .182, .172), .37, tarnish=.55, oxide=(.052, .036, .028), polish=1.0, cast=.8, bare=.8, lime=.1),
    rivet=metal3((.230, .130, .062), .36, tarnish=.75, oxide=(.050, .028, .016), polish=.75, lime=.5),
    frame=metal3((.088, .083, .080), .46, tarnish=.55, oxide=(.040, .030, .025), polish=.65, cast=.9, oil=.7, lime=.2),
    dark=metal3((.060, .057, .055), .40, tarnish=.40, oxide=(.030, .025, .022), polish=.8, oil=.7, lime=.2),
    cast=metal3((.150, .142, .134), .50, tarnish=.6, oxide=(.055, .038, .030), polish=.6, cast=1.2, oil=.6, lime=.3),
    steel=metal3((.52, .505, .48), .24, tarnish=.30, oxide=(.120, .080, .055), polish=.7, brushed=.6, oil=.7, lime=.1, soot=.5),
    bolt=metal3((.260, .240, .215), .34, tarnish=.5, polish=.9, oil=.5),
    dial=MT.solid((.66, .60, .46), .42, edge=.0, grime=.10),
    toe=metal3(tuple(c * .56 for c in BRASS), .36, tarnish=.55, oxide=(.055, .030, .013), polish=1.0, lime=.0, soot=.0, dust=.7, cloud=.12, scuff=(1, .10, .25)),            # toe and heel caps
    needle=MT.solid((.018, .015, .013), .38, edge=.1, grime=.2),
    red=MT.solid((.42, .020, .012), .45, edge=.0, grime=.5),
    torn=dict(kind='brass_torn', color=(.235, .215, .195)),
    decal=paint((.46, .27, .075), .36, primer=UNDER, under=(.62, .30, .17), wear=.52, grime=.6, scratch=.8, stain=.3, dust=.3),              # gold leaf on the enamel
    decal2=MT.solid((.020, .017, .015), .5, grime=.3, edge=.0),
    leather=MT.solid((.052, .026, .013), .58, grain=1.0, edge=.7, grime=.8),
    rubber=MT.solid((.020, .017, .015), .78, grain=.9, edge=.35, grime=.9),
    cable=MT.solid((.090, .060, .036), .66, grain=.4, weave=1.0, edge=.3, grime=.8),
    light=MT.glow((.10, 1.0, .22), 1.15, .02),
    light2=MT.glow((1.0, .30, .04), 2.0),
    hot=MT.glow((1.0, .16, .02), 2.5),
)

base.GLYPH.update({
    '8': [[(.42, .52), (.2, .52), (0, .66), (0, .84), (.2, 1), (.42, 1)], [(.58, 1), (.8, 1), (1, .84), (1, .66), (.8, .52), (.58, .52)], [(.42, .44), (.2, .44), (0, .32), (0, .16), (.2, 0), (.42, 0)], [(.58, 0), (.8, 0), (1, .16), (1, .32), (.8, .44), (.58, .44)]],
    '9': [[(.42, .42), (.2, .42), (0, .56), (0, .84), (.2, 1), (.42, 1)], [(.58, 1), (.8, 1), (1, .84), (1, .16), (.8, 0), (.1, 0)]],
    '5': [[(1, 1), (0, 1), (0, .58), (.42, .58)], [(.58, .58), (.8, .58), (1, .44), (1, .16), (.8, 0), (.1, 0)]],
    'B': [[(0, 0), (0, 1), (.38, 1)], [(.52, 1), (.8, 1), (1, .86), (1, .66), (.8, .52), (.2, .52)], [(.86, .44), (1, .32), (1, .14), (.8, 0), (.52, 0)], [(.38, 0), (.2, 0)]],
    'W': [[(0, 1), (.22, 0), (.46, .6)], [(.54, .6), (.78, 0), (1, 1)]],
    '6': [[(.95, 1), (.2, 1), (0, .84), (0, .16), (.2, 0), (.42, 0)], [(.58, 0), (.8, 0), (1, .16), (1, .44), (.8, .58), (.2, .58)]],
    '7': [[(0, 1), (1, 1), (.34, 0)]],
    '.': [[(.40, .02), (.60, .02)]], '3': [[(0, 1), (.8, 1), (1, .84), (1, .66), (.8, .52), (.3, .52)], [(.86, .44), (1, .32), (1, .16), (.8, 0), (0, 0)]],
})


# ------------------------------------------------------------------- rivets
def _dome(d, big=False):
    r = d / 2
    if Q.radial < 1:
        return geo.lathe([(r, -r * .1), (r * .72, r * .46), (0, r * .62)], 8 if d > .0135 else 7, False)
    return lathe([(0, -r * .3), (r * 1.16, -r * .3), (r * 1.16, r * .02, r * .04), (r, r * .05), (r * .95, r * .30, r * .28), (r * .58, r * .60, r * .5), (0, r * .70)], 20)


def join(gs):
    """One Geo from many: rows of rivets stay one part."""
    V, F, n = [], [], 0
    for g in gs:
        V.append(g.v)
        F += [tuple(i + n for i in f) for f in g.f]
        n += len(g.v)
    return Geo(np.concatenate(V), F)


def domes(frames, d=.0135, mat='rivet', bake=False):
    """Rivets on a list of frames as one part. bake: only in the bake source."""
    if not frames or (bake and Q.radial < 1):
        return Group()
    q = _dome(d)
    return Group([(join([q.xf(f) for f in frames]), mat, None)])


def ringrow(S, u, h, pitch=PITCH, skip=(), phase=0.0):
    """Frames of a closed row round a loft; skip = [(v0, v1)] stays free."""
    v = np.linspace(0, 1, 721)
    P_ = S.point(np.full(721, u), v)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P_, axis=0), axis=1))]
    n = max(4, int(round(L[-1] / pitch)))
    q = np.interp((np.arange(n) + phase) / n * L[-1], L, v)
    return [S.frame(u, x, h) for x in q if not any(a <= x <= b or a <= x - 1 <= b for a, b in skip)]


def linerow(S, a, b, h, pitch=PITCH):
    """Frames along a line (u, v) to (u, v), ends included."""
    a, b = np.array(a, float), np.array(b, float)
    t = np.linspace(0, 1, 60)
    P_ = np.array([S.point(*(a + (b - a) * x), h) for x in t])
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P_, axis=0), axis=1))]
    n = max(1, int(round(L[-1] / pitch)))
    return [S.frame(*(a + (b - a) * np.interp(k / n * L[-1], L, t)), h) for k in range(n + 1)]


def circle(xf, r, n, start=0.0, arc=360.0):
    m = n if arc >= 360 else n - 1
    return [xf @ M(rot=(0, 0, start + arc * i / m)) @ M((r, 0, 0)) for i in range(n)]


# -------------------------------------------------------------------- parts
def hoop(S, z0, z1, t=.0075, lift=.0, mat='brass', bevel=.0026):
    return Group([(sleeve(S, z0, z1, t, lift, bevel), mat, None)])


def flange(r, h, n=8, bolt=.014, mat='brass', bore=0.0, kind='hex', step=.62):
    """Turned pipe flange, Z up, with studs and nuts."""
    g = Group()
    g.add(lathe([(bore, 0), (r, 0), (r, h, h * .25), (r * step, h * 1.05, h * .2), (r * step * .96, h * 1.7, h * .25), (bore, h * 1.7)] if bore else [(0, 0), (r, 0), (r, h, h * .25), (r * step, h * 1.05, h * .2), (r * step * .96, h * 1.7, h * .25), (0, h * 1.7)]), mat)
    for f in circle(M((0, 0, h)), r * (1 + step) / 2 * 1.0, n):
        g.add(P.bolt(bolt, kind), None, xf=f)
    return g


def union(p, d, r, mat='brass'):
    """Pipe union: hexagon nut between two collars. Every copper pipe ends in one."""
    g = Group()
    if Q.radial < 1:
        g.add(geo.lathe([(0, -r * .8), (r * 1.75, -r * .8), (r * 1.75, r * .7), (r * 1.25, r * 1.0), (r * 1.25, r * 1.7), (0, r * 1.7)], 8, False), mat)
    else:
        g.add(rings([(0, -r * .8), (hexr(r * 1.52), -r * .8), (hexr(r * 1.60), -r * .65), (hexr(r * 1.60), r * .50), (hexr(r * 1.48), r * .66), (r * 1.2, r * .70), (r * 1.2, r * .74)], 48), mat)
        g.add(lathe([(0, r * .6), (r * 1.34, r * .6), (r * 1.34, r * 1.6, r * .15), (r * 1.04, r * 1.8, r * .1), (0, r * 1.8)]), mat)
    return g.xf(look(p, d))


def pipe(points, r, ends=(True, True), clips=(), mat='pipe', bone=None):
    """Bent copper tube with unions; clips: positions 0..1 of brass saddle clips."""
    c = curve(points, step=.010)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
    turn = np.r_[0, np.cumsum(np.degrees(np.arccos(np.clip([(a @ b) / np.linalg.norm(a) / np.linalg.norm(b) for a, b in zip(np.diff(c, axis=0)[:-1], np.diff(c, axis=0)[1:])], -1, 1)))), 0]
    turn[-1] = turn[-2] if len(turn) > 1 else 0
    k = max(3, int(d[-1] / .10 + turn[-1] / (20 if Q.radial < 1 else 5)) + (0 if Q.radial < 1 else 10))
    cost = d / max(d[-1], 1e-6) * .5 + turn / max(turn[-1], 1e-6) * .5
    t = np.interp(np.linspace(0, cost[-1], k), cost, d)
    c2 = np.c_[[np.interp(t, d, c[:, i]) for i in range(3)]].T
    g = Group()
    g.add(sweep(c2, geo.ngon(9 if Q.radial < 1 else 28, r), caps=False), mat)
    a = [Vector(x) for x in c]
    if ends[0]:
        g.add(union(a[0], a[1] - a[0], r))
    if ends[1]:
        g.add(union(a[-1], a[-2] - a[-1], r))
    for q in clips:
        i = min(len(a) - 2, max(1, int(np.searchsorted(d, q * d[-1]))))
        g.add(lathe([(r * .9, -r * .7), (r * 1.30, -r * .7, r * .1), (r * 1.30, r * .7, r * .1), (r * .9, r * .7)], 10 if Q.radial < 1 else 40), 'brass', xf=look(a[i], a[i + 1] - a[i - 1]))
    return Group([(x, m, bone or b) for x, m, b in g.items])


def wheel(r, t=.007, spokes=5, mat='iron', hub='brass'):
    """Hand wheel about Z: round rim, dished spokes, hub nut."""
    g = Group()
    n, k = (16, 6) if Q.radial < 1 else (72, 16)
    g.add(sweep([(r * math.cos(a), r * math.sin(a), 0) for a in np.arange(n) * TAU / n], geo.ngon(k, t), closed=True), mat)
    for i in range(spokes):
        a = TAU * i / spokes
        e = Vector((math.cos(a), math.sin(a), 0))
        g.add(sweep([e * r * .18 + Vector((0, 0, -t * .9)), e * r * .6 + Vector((0, 0, -t * .7)), e * r], geo.ngon(5 if Q.radial < 1 else 12, t * .62), caps=False), mat)
    g.add(lathe([(0, -t * 1.7), (r * .24, -t * 1.7), (r * .24, t * .6, t * .2), (r * .15, t * .8), (r * .15, t * 1.7, t * .2), (0, t * 1.8)]), hub)
    return g


def oilcup(h=.034, r=.011):
    """Drip-feed lubricator: brass cup with a lid knob."""
    return Group([(lathe([(0, -.004), (r * .5, -.004), (r * .5, h * .25), (r * .9, h * .32, .002), (r, h * .70, .003), (r * 1.12, h * .72, .001), (r * 1.12, h * .84, .002), (r * .4, h * .92, .002), (r * .4, h * 1.05, .002), (0, h * 1.1)], 24), 'brass', None)])


def right(r, part, mat=None, bone=None, module=None, xf=None):
    """Part built in the left limb's space, but only the robot's right gets it."""
    for g, m, b in Group().add(part, mat, bone, xf).items:
        r.add(g.xf(MIRROR), m, swap_bone(b), swap(module) if module else None, mirror=False)


def print3(G, string, size, at, h=.0002, mat='needle', aspect=.60, weight=.17, space=.20):
    """Flat print on the plane of frame G (X up, Z out): centre at = (up, viewer's right)."""
    V, F, x = [], [], 0.0
    for ch in string:
        for st in base.GLYPH[ch]:
            p, f = base._strip(st, weight, aspect, 1.0)
            b = len(V)
            V += [(q[0] + x, q[1]) for q in p]
            F += [tuple(i + b for i in q) for q in f]
        x += aspect + space
    p = (np.array(V) - ((x - space) / 2, .5)) * size
    g = Geo(np.c_[p[:, 1] + at[0], -p[:, 0] - at[1], np.full(len(p), h)], F)
    a, b, c = (g.v[i] for i in g.f[0][:3])
    if np.cross(b - a, c - a)[2] < 0:
        g.f = [q[::-1] for q in g.f]
    return Group([(g.xf(G), mat, None)])


def left(r, part, mat=None, bone=None, module=None, xf=None):
    r.add(part, mat, bone, module, mirror=False, xf=xf)
