"""TITAN: palette slots, welded armour from flat thick plates, beads, chain and small helpers.

His form language is a tank's: flat rolled plate with visible cut edges, joined by hand-laid weld
beads, bolted to heavy castings. No pressed shells (VOLT), nothing turned and riveted (BRASS).

Every Geo can carry two more point sets that follow all transforms:
    border   outline of the plate it was cut as: paint fails from there inwards
    src      places where rust water starts to run (bolts, leaks)
make.py turns them into bake channels, paint.cc makes the rust from them.
"""
from base import *
from base import _tube                                                      # noqa: F401
from kit.rig import MIRROR, swap_bone, swap
import base

# ------------------------------------------------ point sets on geometry
_xf, _add = Geo.xf, Geo.__add__
KEEP = ('border', 'src')


def _with(g, pairs):
    for k in KEEP:
        a = [p for p in (f(getattr(q, k, None)) for q, f in pairs) if p is not None]
        if a:
            setattr(g, k, np.concatenate(a))
    return g


def _gxf(self, m):
    a = np.array(m)
    return _with(_xf(self, m), [(self, lambda p: None if p is None else p @ a[:3, :3].T + a[:3, 3])])


def _gadd(self, o):
    return _with(_add(self, o), [(self, lambda p: p), (o, lambda p: p)])


Geo.xf, Geo.__add__ = _gxf, _gadd
_plate1 = base.plate


def plate(S, outline, thickness=.014, lift=0.0, bevel=.003, gap=0.0, groove=None, recess=None, holes=(), back='lip'):
    g = _plate1(S, outline, thickness, lift, bevel, gap, groove, recess, holes, back)
    if Q.radial >= 1:
        P_ = []
        for k, o in enumerate([outline, *holes]):
            c = geo._chamfer(S, geo._norm(o))
            if gap and not k:
                c = geo._inset(S, c, gap)
            c = np.array([q[:2] for q in c])
            for a, b in zip(c, np.roll(c, -1, 0)):
                n = max(2, int(np.linalg.norm(S.point(*b) - S.point(*a)) / .006))
                t = np.arange(n)[:, None] / n
                q = a + (b - a) * t
                P_.append(S.point(q[:, 0], q[:, 1], lift + thickness))
        g.border = np.concatenate(P_)
    return g


geo.plate = plate                                                          # bracket() cuts with it too


def join(gs):
    """One Geo from many: rows of small parts stay one part."""
    V, F, n = [], [], 0
    for g in gs:
        V.append(g.v)
        F += [tuple(i + n for i in f) for f in g.f]
        n += len(g.v)
    o = Geo(np.concatenate(V), F, gs[0].smooth)
    if any(g.edge is not None for g in gs):
        o.edge = np.concatenate([np.zeros(len(g.v)) if g.edge is None else g.edge for g in gs])
    return _with(o, [(g, lambda p: p) for g in gs])


def bolt(d=.014, kind='hex', turn=17., leak=True):
    g = P.bolt(d, kind, turn=turn)
    if leak and g.items:
        g.items[0][0].src = np.zeros((1, 3))
    return g


def bolts(S, uvs, d=.014, h=.0, kind='hex', leak=True):
    rnd, g = random.Random(len(uvs) * 7 + int(d * 1e4)), Group()
    for u, v in uvs:
        g.add(bolt(d, kind, rnd.uniform(0, 60), leak), xf=S.frame(u, v, h))
    return g


def bead(a, b, r=.0055, seed=1, mat='weld'):
    r = r * .84
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = np.linalg.norm(b - a)
    if Q.radial < 1:
        g = sweep([a, b], geo.ngon(5, r), caps=False)
    else:
        rnd = np.random.default_rng(seed)
        n = max(8, int(L / .0011))
        t = np.linspace(0, 1, n)
        ph = (t * L / .0088 + .8 * np.sin(t * L * 47 + seed) + .5 * np.sin(t * L * 111 + 2 * seed)) % 1
        s = (.82 + .27 * np.sin(np.pi * ph) ** .7) * (1 + .16 * np.interp(t, np.linspace(0, 1, 9), rnd.uniform(-1, 1, 9)))
        w = np.cross(b - a, [.3, .5, .8])
        w /= np.linalg.norm(w)
        off = np.interp(t, np.linspace(0, 1, 14), rnd.uniform(-1, 1, 14)) * r * .25
        g = sweep(a + (b - a) * t[:, None] + w * off[:, None], geo.ngon(14, r), scale=s)
        m = max(2, int(L / .038))                                             # water stands on a seam and leaves it at many places
        g.src = a + (b - a) * ((np.arange(m) + rnd.uniform(.15, .85, m)) / m)[:, None]
    return Group([(g, mat, None)])


# ---------------------------------------------------------- welded armour
class Hull:
    """Polyhedron from stacked rings of n corners, counter-clockwise seen from +Z of the frame.
    face(i, j) is the sheet between ring i and i + 1 and corner j and j + 1: u runs from ring i to
    i + 1, v from corner j to j + 1. plate() cuts thick armour out of it, top face flush."""

    def __init__(self, rows, F=None):
        P_ = np.array([[(x, y, z) for x, y in c] for z, c in rows], float)
        if F is not None:
            a = np.array(F)
            P_ = P_ @ a[:3, :3].T + a[:3, 3]
        self.P, self.n = P_, P_.shape[1]
        self.F = {}

    def face(self, i, j):
        k = (i, j % self.n)
        if k not in self.F:
            a, b, c, d = self.P[i, j % self.n], self.P[i, (j + 1) % self.n], self.P[i + 1, (j + 1) % self.n], self.P[i + 1, j % self.n]
            f = lambda u, v: ((1 - v)[:, None] * a + v[:, None] * b) * (1 - u)[:, None] + ((1 - v)[:, None] * d + v[:, None] * c) * u[:, None]
            q = Sheet.from_fn(f, -1)
            if q.normal(.5, .5) @ (q.point(.5, .5) - self.P[i:i + 2].mean((0, 1))) < 0:
                q = Sheet.from_fn(f, 1)
            self.F[k] = q
        return self.F[k]

    def plate(self, i, j, t=.014, gap=.003, r=.007, cut=0.0, out=0.0, bevel=.0032, o=None, corners=(1, 1, 1, 1), **kw):
        S = self.face(i, j)
        return plate(S, o or rect(0, 1, 0, 1, r, cut, corners), t, out - t, bevel, gap, **kw)

    def edge(self, i, j, up=True, inset=.010, pull=.0035, r=.0055, seed=0):
        """Weld along the corner line j (up) or the ring line i of face j."""
        a, b = (self.P[i, j % self.n], self.P[i + 1, j % self.n]) if up else (self.P[i, j % self.n], self.P[i, (j + 1) % self.n])
        c = self.P[min(i, len(self.P) - 2):min(i, len(self.P) - 2) + 2].mean((0, 1))
        d = (b - a) / np.linalg.norm(b - a)
        m = c - (a + b) / 2
        m -= d * (m @ d)
        m /= np.linalg.norm(m)
        return bead(a + d * inset + m * pull, b - d * inset + m * pull, r, seed + 13 * i + j)

    def core(self, t, mat='scale', caps=(True, True)):
        """Closed inner body t behind the faces: no gap shows daylight."""
        V = []
        for k, R in enumerate(self.P):
            c = R.mean(0)
            d = R - c
            V.append(c + d * (1 - t / np.linalg.norm(d, axis=1, keepdims=True) * 1.25))
        ax = (self.P[-1].mean(0) - self.P[0].mean(0))
        ax /= np.linalg.norm(ax)
        V[0], V[-1] = V[0] + ax * t * caps[0], V[-1] - ax * t * caps[1]
        n = self.n
        F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(V) - 1) for j in range(n)]
        F += [tuple(reversed(range(n))), tuple(range((len(V) - 1) * n, len(V) * n))]
        g = Geo(np.concatenate(V), F, smooth=False)
        q = g.v[list(F[0])]
        if np.cross(q[1] - q[0], q[2] - q[0]) @ (q.mean(0) - g.v.mean(0)) < 0:
            g.f = [f[::-1] for f in g.f]
        return Group([(g, mat, None)])

    def cap(self, i, t=.014, r=.008, gap=.003, out=0.0, holes=(), bevel=.0032, up=None):
        """Flat plate over ring i, pointing away from the rest."""
        R = self.P[i]
        c = R.mean(0)
        z = np.cross(R[1] - R[0], R[2] - R[1])
        z /= np.linalg.norm(z)
        o = self.P[1 if i in (0,) else -2].mean(0) if up is None else None
        if (up is None and z @ (c - o) < 0) or (up is not None and z @ np.array(up) < 0):
            z = -z
        F = look(c + z * (out - t / 2), z, (1, 0, 0))
        q = [F.inverted() @ Vector(p + z * (out - t / 2) * 0) for p in R]
        if sum(a.x * b.y - a.y * b.x for a, b in zip(q, q[1:] + q[:1])) < 0:
            q = q[::-1]
        m = np.array([(p.x, p.y) for p in q])
        k = m.mean(0)
        m = k + (m - k) * (1 - gap / np.linalg.norm(m - k, axis=1, keepdims=True))
        return bracket([(x, y, r) for x, y in m], t, bevel, holes, r).xf(F), F


def quad(x0, x1, y0, y1):
    """Four corners, front-left first. Sides: 0 +y, 1 back, 2 -y, 3 front."""
    return [(x1, y1), (x0, y1), (x0, y0), (x1, y0)]


def octo(a, b, c, x=0., y=0., cb=None):
    """Eight corners of a chamfered box, half sizes a (x) and b (y), chamfer c, rear chamfer cb.
    Sides: 0 +y front chamfer, 1 +y, 2 +y rear chamfer, 3 back, 4, 5 -y, 6, 7 front."""
    d = c if cb is None else cb
    return [(x + a, y + b - c), (x + a - c, y + b), (x - a + d, y + b), (x - a, y + b - d), (x - a, y - b + d), (x - a + d, y - b), (x + a - c, y - b), (x + a, y - b + c)]


def ragged(u, v, du, dv, n=11, seed=1, lo=.45):
    """Outline of a hole that rust ate, in (u, v)."""
    rnd = random.Random(seed)
    a = [(i + rnd.uniform(-.30, .30)) * TAU / n for i in range(n)]
    k = [rnd.uniform(lo, 1.) for _ in range(n)]
    return [(u + du * q * math.sin(x), v + dv * q * math.cos(x), .0022) for x, q in zip(a, k)]


def slabof(w, h, t, r=.006, b=.0028, holes=()):
    """Plate w (X) by h (Y), t thick, centred, top at Z = t."""
    return bracket([(-w / 2, -h / 2, r), (w / 2, -h / 2, r), (w / 2, h / 2, r), (-w / 2, h / 2, r)], t, b, holes, r).xf(M((0, 0, t / 2)))


def eye(r=.024, t=.013, mat='steelw'):
    """Lifting eye cut from plate, standing on its foot. Z up, plate in the XZ plane."""
    p = [(-r * 1.55, 0, .002), (r * 1.55, 0, .002), (r * 1.02, r * 1.15, r * .9), (r * .62, r * 2.05, r * .8), (-r * .62, r * 2.05, r * .8), (-r * 1.02, r * 1.15, r * .9)]
    g = Group([(bracket(p, t, .0026, [(0, r * 1.12, r * .52)]).xf(M(rot=(90, 0, 0))), mat, None)])
    for s in (1, -1):
        g.add(bead((-r * 1.4, s * t * .62, .002), (r * 1.4, s * t * .62, .002), .0045, 3))
    return g


def shackle(r=.026, w=.0095, mat='steelw'):
    """Bow shackle hanging from its pin: pin along Y at the origin, bow down -Z."""
    a = np.linspace(-.35, math.pi + .35, 8 if Q.radial < 1 else 40)
    p = [(0, r * .86 * math.cos(x), -r * 1.55 - r * math.sin(x)) for x in a]
    p = [(0, r * .62, 0), (0, r * .72, -r * .7), *p, (0, -r * .72, -r * .7), (0, -r * .62, 0)]
    g = Group([(sweep(p, geo.ngon(7 if Q.radial < 1 else 24, w * .62), caps=True), mat, None)])
    for s in (1, -1):
        g.add(lathe([(0, -w * .8), (w * 1.15, -w * .8, .001), (w * 1.15, w * .8, .001), (0, w * .8)], 18), mat, xf=M((0, s * r * .62, 0), (90, 0, 0)))
    g.add(lathe([(0, -r * 1.05), (w * .55, -r * 1.05), (w * .55, r * .95), (0, r * .95)], 14), 'bolt', xf=M(rot=(90, 0, 0)))
    g.add(P.bolt(.017, 'hex', washer=False), None, xf=M((0, r * .95, 0), (-90, 0, 0)))
    return g


def link(w, l, h=.030, mat='track'):
    """One cast track shoe: w across (Y), l along (X), walking face at -Z = -h. Two horns of pins on each edge."""
    g = Group()
    g.add(bracket([(-l * .46, -w / 2, .008), (l * .46, -w / 2, .008), (l * .46, w / 2, .008), (-l * .46, w / 2, .008)], h * .42, .0032).xf(M((0, 0, -h * .30))), mat)
    k = l * .13
    for s in (1, -1):                                                        # chevron bar, the part that bites
        o = [(-l * .30, s * .006), (l * .02, s * .006), (l * .36, s * w * .47), (l * .04, s * w * .47)]
        o = o if s > 0 else o[::-1]
        g.add(bracket([(a, b, .004) for a, b in o], h * .55, .0034).xf(M((-l * .03, 0, -h * .74))), mat)
    for x in (-l * .47, l * .47):
        n = 5
        for i in range(n):
            if (i % 2 == 0) == (x < 0):
                y0, y1 = -w / 2 + w * i / n + .0015, -w / 2 + w * (i + 1) / n - .0015
                g.add(lathe([(0, y0), (h * .33, y0, .002), (h * .33, y1, .002), (0, y1)], 12), mat, xf=M((x, 0, -h * .30), (-90, 0, 0)))
    return g


def tube(points, r, mat='pipew', sides=9, caps=True):
    c = curve(points, step=.010)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
    a = np.diff(c, axis=0)
    a /= np.linalg.norm(a, axis=1, keepdims=True)
    turn = np.r_[0, np.cumsum(np.degrees(np.arccos(np.clip((a[:-1] * a[1:]).sum(1), -1, 1)))), 0]
    turn[-1] = turn[-2]
    k = max(2, int(d[-1] / .22 + turn[-1] / (22 if Q.radial < 1 else 4)) + (1 if Q.radial < 1 else 14))
    cost = d / d[-1] * .5 + turn / max(turn[-1], 1e-6) * .5
    t = np.interp(np.linspace(0, cost[-1], k), cost, d)
    c = np.c_[[np.interp(t, d, c[:, i]) for i in range(3)]].T
    return Group([(sweep(c, geo.ngon(sides if Q.radial < 1 else 30, r), caps=caps), mat, None)])


def right(r, part, mat=None, bone=None, module=None, xf=None):
    """Built in the left limb's space, but only the robot's right gets it."""
    for g, m, b in Group().add(part, mat, bone, xf).items:
        r.add(g.xf(MIRROR), m, swap_bone(b), swap(module) if module else None, mirror=False)


def left(r, part, mat=None, bone=None, module=None, xf=None):
    r.add(part, mat, bone, module, mirror=False, xf=xf)


# ---------------------------------------------------------------- palette
# Flat values for quick previews. The order of KINDS is the material number paint.cc knows.
SPEC = dict(
    olive=((.115, .125, .060), .62, 0), teal=((.270, .390, .355), .55, 0), redox=((.250, .070, .040), .65, 0), tread=((.150, .080, .050), .60, 0),
    cast=((.085, .046, .029), .74, 0), scale=((.050, .028, .019), .82, 0), steelw=((.170, .135, .110), .42, 1), chrome=((.62, .60, .57), .20, 1),
    weld=((.110, .062, .040), .60, 0), bolt=((.120, .066, .042), .58, 0), rubber=((.030, .027, .024), .80, 0), canvas=((.230, .170, .095), .92, 0),
    rope=((.120, .075, .050), .55, 0), track=((.120, .078, .055), .60, 0), pipew=((.115, .055, .032), .78, 0), soil=((.030, .020, .013), .95, 0),
    moss=((.060, .095, .020), .95, 0), leaf=((.075, .170, .030), .55, 0), petal=((.720, .690, .560), .60, 0), amber=((.560, .160, .012), .22, 0),
    black=((.010, .009, .008), .90, 0), torn=((.235, .215, .195), .45, 1), cable=((.060, .035, .024), .70, 0), copper=((.480, .200, .110), .40, 1),
    frame=((.060, .042, .033), .66, 0), steel=((.400, .370, .330), .34, 1), dark=((.050, .038, .031), .62, 0), zinc=((.420, .440, .440), .40, 1),
    hand=((.120, .085, .066), .48, 1), decal=((.480, .460, .340), .70, 0), strap=((.420, .150, .035), .85, 0))
KINDS = list(SPEC)
PAINTED = ('olive', 'teal', 'redox')
IRON = ('cast', 'scale', 'weld', 'bolt', 'track', 'pipew', 'tread', 'rope', 'steelw', 'hand', 'frame', 'dark', 'steel')
base.GLYPH.update({'3': [[(0, 1), (.8, 1), (1, .84), (1, .66), (.8, .52), (.3, .52)], [(.86, .44), (1, .32), (1, .16), (.8, 0), (0, 0)]]})


def _rust(n, s):
    """Preview only: a node sketch of what paint.cc does properly."""
    pos, edge, cave, ao = n.surface()
    b, m, f = n.noise(pos, 6.0, 4, .6), n.noise(pos, 38.0, 6, .66), n.noise(pos, 170.0, 4, .6)
    run = n.noise(n.stretch(pos, (0, 0, 0), (60, 60, 3.0)), 1.0, 4, .6)
    rim = n.sat(n.attr('kb_edge', 'Fac'))
    scale = n.mix(n.step(m, .35, .65), (.020, .011, .008), (.062, .029, .017))
    bloom = n.mix(n.step(f, .3, .7), (.130, .046, .015), (.235, .095, .030))
    rust = n.mix(n.step(n.add(n.mul(b, .5), n.mul(m, .5)), .46, .58), scale, bloom)
    rough, met = n.lerp(m, .62, .92), 0.0
    c = rust
    k = n.math('MAXIMUM', edge, rim)
    if s['coat']:
        lose = n.add(n.add(n.mul(rim, .20), n.mul(edge, .20)), n.add(n.mul(b, .52), n.add(n.mul(m, .34), n.mul(run, .30))))
        t = s['keep']
        pr = n.step(lose, t + .035, t + .025)
        co = n.step(lose, t, t - .012)
        col = s['color']
        chalk = tuple(x * .72 + .055 for x in col)
        base_ = n.mix(n.step(n.add(n.mul(b, .5), n.mul(run, .5)), .38, .62), col, chalk)
        base_ = n.mix(n.mul(n.step(run, .52, .66), .75), base_, (.15, .060, .022))
        c = n.mix(pr, c, (.17, .038, .020))
        c = n.mix(co, c, base_)
        rough = n.lerp(co, rough, .58)
    elif s['metal']:
        pol = n.step(n.add(n.mul(k, .5), n.mul(m, .7)), .52, .72)
        c = n.mix(n.mul(pol, .85), n.mix(.55, s['color'], rust), (.30, .26, .225))
        met = n.mul(pol, .85)
        rough = n.lerp(pol, rough, .36)
    c = n.mix(n.step(ao, .70, .15), c, (.018, .010, .007))
    h = n.add(n.mul(m, .6), n.mul(f, .4))
    nrm = n.bump(h, .0016, .8)
    n.finish(c, rough, met, nrm, 0.0, 0.0, 0.0)


MT._BUILD['titan_rust'] = _rust
PALETTE = {k: (dict(kind='titan_rust', color=c, coat=k in PAINTED, metal=m, keep={'olive': .72, 'teal': .74, 'redox': .76}.get(k, 0)) if k in PAINTED + IRON else MT.metal(c, r, grime=.3, edge=.1) if m else MT.solid(c, r, grime=.3, edge=.1)) for k, (c, r, m) in SPEC.items()}
PALETTE.update(light=MT.glow((1.0, .42, .05), 3.0), light2=MT.glow((1.0, .36, .04), .7), hot=MT.glow((1.0, .16, .02), 2.5), glass=MT.glass())


# --------------------------------------------------------- cheap flat sheets
class Sheet(Loft):
    """Loft for flat or nearly flat faces: a small table, everything else unchanged."""
    NU, NV = 9, 17


def bracket(points, depth, bevel=0.002, holes=(), r=0.004):
    """kit.geo.bracket on a small table (hundreds of parts are cut this way)."""
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    x0, y0, w, h = min(xs) - .01, min(ys) - .01, max(xs) - min(xs) + .02, max(ys) - min(ys) + .02
    S = Sheet.from_fn(lambda u, v: np.c_[x0 + u * w, y0 + v * h, 0 * u], -1)
    uv = lambda q: ((q[0] - x0) / w, (q[1] - y0) / h, q[2] if len(q) > 2 else r)
    H = []
    for q in holes:
        if isinstance(q[0], (int, float)):
            n = max(6, segs(q[2]) // 2)
            q = [(q[0] + q[2] * math.cos(a), q[1] + q[2] * math.sin(a), q[2] * .5) for a in np.arange(n) * TAU / n]
        H.append([uv(p) for p in q])
    half = plate(S, [uv(p) for p in points], depth / 2, 0, bevel, holes=H, back=None)
    return half + half.xf(Matrix.Scale(-1, 4, (0, 0, 1)))


geo.bracket = base.bracket = P.bracket = bracket
XZ = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))       # outline (x, z) standing in the XZ plane, thickness along Y
YZ = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))        # outline (y, z), thickness along X
