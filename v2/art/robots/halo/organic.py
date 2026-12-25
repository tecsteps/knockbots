"""HALO's own form language: closed bodies with continuous curvature.

ring()   one cross section with different depths to the front, back and both sides
Form     a kit Loft whose sections are joined by a C2 spline, so highlights run
         through without a kink; sections may be tilted, shifted, or closed to a pole
oval()   plate outline without corners (a superellipse in u, v)
line()   outline from two smooth edges
glaze()  porcelain shader with the tagged channels the bake reads
"""
from forms import *
from kit.geo import Loft
from contextlib import contextmanager

N = 1024
LN = [3.4]                                               # points per key segment of an outline in the game mesh
_A = np.arange(N) * TAU / N


def _round(P, k):
    """Circular smoothing of a closed outline, k samples wide: no curvature jump at the axes."""
    if k < 1:
        return P
    w = np.exp(-np.linspace(-2, 2, 2 * k + 1) ** 2)
    w /= w.sum()
    E = np.concatenate([P[-k:], P, P[:k]])
    return np.stack([np.convolve(E[:, i], w, 'valid') for i in range(P.shape[1])], 1)


def ring(z, front, back, left, right=None, nf=2.2, nb=2.3, x=0.0, y=0.0, k=34):
    """Section at height z. front/back along +-x, left/right along +-y (left = medial on limbs).
    nf, nb: exponents of the front and rear half; under 2 makes a keel, above 2.6 a box."""
    right = left if right is None else right
    c, s = np.cos(_A), np.sin(_A)
    n = nb + (nf - nb) * (.5 + .5 * c)
    a, b = np.where(c >= 0, front, back), np.where(s >= 0, left, right)
    r = (np.abs(c / a) ** n + np.abs(s / b) ** n) ** (-1 / n)
    P = _round(np.c_[r * c, r * s], k)
    return np.c_[P[:, 0] + x, P[:, 1] + y, np.full(N, float(z))]


def lens(lead, trail, thick, y=0.0):
    """Section of a blade: chord along x, thickness along y, sharp but not zero edges."""
    c, s = np.cos(_A), np.sin(_A)
    x = np.where(c >= 0, lead, trail) * np.sign(c) * np.abs(c) ** .92
    return np.c_[_round(np.c_[x, thick * s * np.abs(s) ** .12], 6) + (0, y), np.zeros(N)]


def _spline(t, Y, q):
    """Natural cubic spline through Y(t), evaluated at q; numpy only."""
    n = len(t)
    if n == 2:
        w = ((q - t[0]) / (t[1] - t[0])).reshape(-1, *[1] * (Y.ndim - 1))
        return Y[0] * (1 - w) + Y[1] * w
    h = np.diff(t)
    A = np.zeros((n, n))
    R = np.zeros((n, *Y.shape[1:]))
    A[0, 0] = A[-1, -1] = 1
    for i in range(1, n - 1):
        A[i, i - 1:i + 2] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]
        R[i] = 6 * ((Y[i + 1] - Y[i]) / h[i] - (Y[i] - Y[i - 1]) / h[i - 1])
    m = np.linalg.solve(A, R.reshape(n, -1)).reshape(R.shape)
    i = np.clip(np.searchsorted(t, q, side='right') - 1, 0, n - 2)
    sh = lambda v: v.reshape(-1, *[1] * (Y.ndim - 1))
    a, b, H = sh(t[i + 1] - q), sh(q - t[i]), sh(h[i])
    return (m[i] * a ** 3 + m[i + 1] * b ** 3) / (6 * H) + (Y[i] / H - m[i] * H / 6) * a + (Y[i + 1] / H - m[i + 1] * H / 6) * b


class Form(Loft):
    """Loft through 3D rings. u = chord length along the ring centres (or t)."""
    def __init__(self, rows, frame=None, t=None, bend=None, sign=None):
        S = np.stack(rows)
        S = np.concatenate([self._even(S[..., :2]) if np.ptp(S[..., 2], axis=1).max() < 1e-9 else S[..., :2], S[..., 2:]], 2)
        c = S.mean(1)
        if t is None:
            d = np.linalg.norm(np.diff(c, axis=0), axis=1)
            t = np.r_[0, np.cumsum(d)]
        t = np.asarray(t, float)
        t = (t - t[0]) / (t[-1] - t[0])
        self.t = t
        P = _spline(t, S, np.linspace(0, 1, self.NU))
        self.sign = sign or (1 if c[-1, 2] >= c[0, 2] else -1)
        if bend is not None:
            P = bend(P.reshape(-1, 3)).reshape(P.shape)
        if frame is not None:
            a = np.array(frame)
            P = P @ a[:3, :3].T + a[:3, 3]
            if np.linalg.det(a[:3, :3]) < 0:
                self.sign *= -1
        self._table(P)


def spine(pts, rows, up=(1, 0, 0)):
    """Rings carried along a curve: rows = [(t 0..1, ring at z=0)], local x follows `up`."""
    P = np.asarray(curve(pts, 24), float)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    L /= L[-1]
    T = np.gradient(P, axis=0)
    out, x = [], np.array(up, float)
    for t, R in rows:
        R = np.c_[Loft._even(R[None, :, :2])[0], R[:, 2]]
        o = np.array([np.interp(t, L, P[:, i]) for i in range(3)])
        d = np.array([np.interp(t, L, T[:, i]) for i in range(3)])
        d /= np.linalg.norm(d)
        x = x - d * (x @ d)
        x /= np.linalg.norm(x)
        out.append(o + R[:, :1] * x + R[:, 1:2] * np.cross(d, x) + R[:, 2:] * d)
    return Form(out, t=[r[0] for r in rows], sign=1)


def oval(u0, u1, v0, v1, n=2.6, k=40, skew=0.0, pin=0.0, tip=0.0):
    """Outline without corners. pin > 0 narrows the u1 end, < 0 the u0 end; skew shears v along u;
    tip pulls the middle of the u1 end further out."""
    k = k if Q.radial >= 1 else max(16, int(k * .62))
    a = np.arange(k) * TAU / k
    c, s = np.cos(a), np.sin(a)
    x, y = np.sign(c) * np.abs(c) ** (2 / n), np.sign(s) * np.abs(s) ** (2 / n)
    v = (v0 + v1) / 2 + (v1 - v0) / 2 * y * (1 - pin * (x * .5 + .5) if pin >= 0 else 1 + pin * (.5 - x * .5)) + skew * x
    u = (u0 + u1) / 2 + (u1 - u0) / 2 * (x + tip * np.maximum(x, 0) ** 2 * (1 - np.abs(y)) ** 1.5)
    return [(float(p), float(q), .002) for p, q in zip(u, v)]


def line(*edges, n=None, r=.004):
    """Closed outline from open edges, each a list of (u, v) that is splined smooth; corners between edges."""
    out = []
    for e in edges:
        P = np.array(e, float)
        if len(P) == 2:
            Y = P
        else:
            d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P * (1, 1.2), axis=0), axis=1))]
            m = n or max(3, int((len(P) - 1) * (7 if Q.radial >= 1 else LN[0])))
            Y = _spline(d, P, np.linspace(0, d[-1], m + 1))
        for i, p in enumerate(Y):
            if out and np.linalg.norm(np.array(out[-1][:2]) - p) < 1e-6:
                out[-1] = (*out[-1][:2], r)
                continue
            out.append((float(p[0]), float(p[1]), r if i in (0, len(Y) - 1) else .002))
    if np.linalg.norm(np.array(out[0][:2]) - out[-1][:2]) < 1e-6:
        out.pop()
    return out


def inner(S, d):
    """The same body, d metres smaller: what is left when the shell is off."""
    import copy
    q = copy.copy(S)
    q._table(S.P - S.N * d)
    return q


def cut(o, e, gap=0.0):
    """Split an outline along a smooth line e = [(u, v), ...] that runs right across it, from one side to
    the other. Returns the part with the smaller u and the rest; gap in u."""
    E_ = np.array(e, float)
    E_ = E_[np.argsort(E_[:, 1])]
    v = np.linspace(E_[0, 1], E_[-1, 1], 13 if Q.radial >= 1 else 8)
    u = _spline(E_[:, 1], E_[:, 0], v)
    f = lambda q: float(np.interp(q[1], v, u))
    out = []
    for side in (-1, 1):
        k = lambda q: (q[0] - f(q)) * side - gap / 2
        P_, new = [], []
        for a, b in zip(o, o[1:] + o[:1]):
            if k(a) >= 0:
                P_.append(tuple(a))
            if k(a) * k(b) < 0:
                w = k(a) / (k(a) - k(b))
                x = tuple(a[i] + (b[i] - a[i]) * w for i in (0, 1))
                P_.append((*x, .004))
                new.append(len(P_) - 1)
        i, j = new                                      # the closing side runs along the line
        run = lambda p, q: [(float(np.interp(w, v, u)) + side * gap / 2, float(w), .002) for w in np.linspace(p[1], q[1], len(v) + 1)[1:-1]]
        if j == i + 1:
            P_ = P_[:j] + run(P_[i], P_[j]) + P_[j:]
        else:
            P_ = P_ + run(P_[-1], P_[0])
        d = np.array([p[:2] for p in P_])
        near = np.linalg.norm((d - np.roll(d, 1, 0)) * (1, 1.2), axis=1) > .004
        out.append([p for p, ok in zip(P_, near) if ok])
    return out


def seam(S, e, w, h=.0052, n=None):
    """Gold thread that fills the joint between two shells along e = [(u, v), ...]; w: width in m."""
    E_ = np.array(e, float)
    t = np.linspace(0, 1, len(E_))
    q = _spline(t, E_, np.linspace(0, 1, n or (34 if Q.radial >= 1 else 13)))
    P_, U_ = S.point(q[:, 0], q[:, 1], h), S.normal(q[:, 0], q[:, 1])
    T = np.gradient(P_, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    X = np.cross(T, U_)
    V = np.concatenate([P_ - X * w / 2 - U_ * .003, P_ - X * w / 2, P_ + X * w / 2, P_ + X * w / 2 - U_ * .003])
    m = len(P_)
    F = [(a * m + j, b * m + j, b * m + j + 1, a * m + j + 1) for a, b in ((0, 1), (1, 2), (2, 3)) for j in range(m - 1)]
    g = Geo(V, F)
    c = np.cross(V[F[m][1]] - V[F[m][0]], V[F[m][2]] - V[F[m][1]])
    if c @ U_[0] < 0:
        g.f = [a[::-1] for a in g.f]
    return g


def ribs(S, u0, u1, v0, v1, n, k=.42, h=.0045, lift=0.0, mat='steel', along='u'):
    """Frame of slim ribs on an inner body; n ribs with gaps, lying across (along='u': stacked in u)."""
    g = Group()
    for i in range(n):
        if along == 'u':
            c, w = u0 + (u1 - u0) * (i + .5) / n, (u1 - u0) / n * k / 2
            o = rect(c - w, c + w, v0, v1, .0025)
        else:
            c, w = v0 + (v1 - v0) * (i + .5) / n, (v1 - v0) / n * k / 2
            o = rect(u0, u1, c - w, c + w, .0025)
        g.add(plate(S, o, h, lift, .0012, back=None), mat)
    return g


def pins(S, uvs, d=.0056, h=.0100):
    """Flush gold fasteners. Only in the bake source: 5 mm."""
    g = Group()
    if Q.radial >= 1:
        for u, v in uvs:
            g.add(lathe([(0, -.001), (d * .72, -.001), (d * .72, .0001, .0001), (d * .62, -.0004), (d * .56, -.0004), (d * .54, .0004, .0002), (d * .20, .0004), (d * .16, -.0006), (0, -.0006)], 28), 'gold', xf=S.frame(u, v, h))
    return g


def slits(S, u, v, n=3, pitch=.011, w=.0030, l=.034, h=.0100, slope=0.0):
    """n fine air slits, long along v."""
    g = Group()
    if Q.radial >= 1:
        for i in range(n):
            q = u + S.du(u, v, pitch) * (i - (n - 1) / 2)
            a, b = S.du(q, v, w / 2), S.dv(q, v, l / 2) * (1 - .12 * i)
            g.add(plate(S, oval(q - a, q + a, v - b, v + b, 3.2, 22, skew=0), .0004, h - .0002, .0002, back=None), 'black')
    return g


@contextmanager
def fine(turn, span, simple=False, points=3.4):
    """Game mesh: closer to the curve than the rest of the robot. simple: single chamfer rims."""
    if Q.radial >= 1:
        yield
    elif simple:
        with quality(Q.name, turn=turn, span=span, small=Q.small, radial=Q.radial), form(corner=1, round=False, sag=.8):
            yield
    else:
        old, LN[0] = LN[0], points
        with quality(Q.name, turn=turn, span=span, small=Q.small, radial=Q.radial):
            yield
        LN[0] = old


SKIN = dict(thickness=.0052, lift=.004, bevel=.0026, gap=.0010)          # glazed shell: 5 mm, hairline joints


def shell(S, o, **k):
    return plate(S, o, **{**SKIN, **k})


def vane(pts, rows, up, gap=.030, u0=.05, u1=.955, core='gold', skin='armor', t=.0024):
    """A blade in the family of the wing: gold rim and spine, a porcelain face on each side.
    rows = [(t, lead, trail, half thickness)]."""
    f = spine(pts, [(q, lens(a, b, h)) for q, a, b, h in rows], up=up)
    g = Group()
    g.add(body(f, 0, 1, .0006), core)
    for v0, v1 in ((gap, .5 - gap * 1.4), (.5 + gap * 1.4, 1 - gap)):
        o = line([(u0, v0 + .10), (u0 + .04, v0 + .02), (.30, v0), (.60, v0), (u1 - .01, v0 + .10)], [(u1 - .01, v0 + .10), (u1, (v0 + v1) / 2), (u1 - .01, v1 - .10)], [(u1 - .01, v1 - .10), (.60, v1), (.30, v1), (u0 + .04, v1 - .02), (u0, v1 - .10)], [(u0, v1 - .10), (u0 - .007, (v0 + v1) / 2), (u0, v0 + .10)], r=.003)
        with fine(26, .16, True):                           # follows the crowned blade, or the core shows through
            g.add(plate(f, o, t, .0002 if Q.radial >= 1 else .0010, .0009, gap=.0006), skin)
    return g


def _weave(x, y, w=.27):
    """Height 0..1 of a diagonal wire weave, x and y in pitches: strands pass over and under each other."""
    p, q = (x + y), (x - y)
    def strand(a, b):
        i = np.floor(a)
        d = (a - i - .5) / w
        return np.sqrt(np.clip(1 - d * d, 0, 1)) * (.68 + .32 * np.cos(np.pi * (b + i)))
    return np.maximum(strand(p, q), strand(q, p))


def lattice(S, u0, u1, v0, v1, pitch=.0125, h=.0022):
    """Titanium lattice over an inner body. Bake source only: the game mesh keeps the smooth body."""
    g = Group()
    if Q.radial < 1:
        return g
    a, b = S.point(np.linspace(u0, u1, 60), np.full(60, (v0 + v1) / 2)), S.point(np.full(90, (u0 + u1) / 2), np.linspace(v0, v1, 90))
    lu, lv = (np.linalg.norm(np.diff(q, axis=0), axis=1).sum() for q in (a, b))
    k = max(2, 2 * round(lv / pitch / 2))                                         # closes when it runs all the way round
    nu, nv = int(lu / .0013) + 2, int(lv / .0013) + 2
    U, V = np.meshgrid(np.linspace(u0, u1, nu), np.linspace(v0, v1, nv), indexing='ij')
    H = _weave((U - u0) / (u1 - u0) * lu / pitch, (V - v0) / (v1 - v0) * k)
    q = Geo(S.point(U.ravel(), V.ravel(), (H * h + .0002).ravel()), [(i * nv + j, i * nv + j + 1, i * nv + nv + j + 1, i * nv + nv + j) for i in range(nu - 1) for j in range(nv - 1)])
    f = q.f[len(q.f) // 2]
    if np.cross(q.v[f[1]] - q.v[f[0]], q.v[f[2]] - q.v[f[1]]) @ S.normal(np.array([.5 * (u0 + u1)]), np.array([.5 * (v0 + v1)]))[0] < 0:
        q.f = [t[::-1] for t in q.f]
    q.edge = np.clip(H, 0, 1).ravel()
    g.add(q, 'lattice')
    return g


def petal(S, o, t, lift, n=22, rim=.0010):
    """Long shell with a smooth outline for the game mesh: rows across, no triangulated outline."""
    P_ = np.array([p[:2] for p in o])
    e = P_, np.roll(P_, -1, 0)
    ends = P_[:, 0].min(), P_[:, 0].max()
    x = .5 - .5 * np.cos(np.linspace(0, np.pi, n) * .94 + .03 * np.pi)
    us = ends[0] + (ends[1] - ends[0]) * x
    V = []
    for i, u in enumerate(us):
        hit = [a[1] + (b[1] - a[1]) * (u - a[0]) / (b[0] - a[0]) for a, b in zip(*e) if (a[0] - u) * (b[0] - u) < 0]
        lo, hi = min(hit), max(hit)
        d = min(S.dv(u, (lo + hi) / 2, rim), (hi - lo) * .3)
        for v, z in ((lo, -.0004), (lo + d, t), ((lo + hi) / 2, t), (hi - d, t), (hi, -.0004)):
            V.append(S.point(np.array([u]), np.array([v]), lift + (z if 0 < i < n - 1 else -.0004))[0])
    F = [(i * 5 + j, i * 5 + j + 1, i * 5 + j + 6, i * 5 + j + 5) for i in range(n - 1) for j in range(4)]
    V = np.array(V)
    f = F[(n // 2) * 4 + 1]
    if np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[1]]) @ S.normal(np.array([us[n // 2]]), np.array([P_[:, 1].mean()]))[0] < 0:
        F = [q[::-1] for q in F]
    return Geo(V, F)


def strut(a, b, r, bones, front=(1, 0, 0), split=.56):
    """Slim ram between two ball joints. Barrel and rod share one axis; both turn about the centre of their ball."""
    a, b = Vector(a), Vector(b)
    L, z = (b - a).length, (b - a).normalized()
    A, B = look(a, z, front), look(b, -z, front)
    g, s = Group(), (lambda n: n if Q.radial >= 1 else 12)
    dome = lambda R: [(R * math.cos(t), R * math.sin(t)) for t in np.linspace(-1.5, 1.5, 15 if Q.radial >= 1 else 6)]
    g.add(geo.lathe([(0, -r * 1.35), *dome(r * 1.35), (0, r * 1.35)], s(40), False), 'gold', bones[0], A)
    g.add(geo.lathe([(0, r), (r * .95, r * 1.2), (r, L * split - r), (r * 1.12, L * split - r * .9), (r * 1.12, L * split), (r * .55, L * split), (0, L * split - .001)], s(40), False), 'dark', bones[0], A)
    g.add(geo.lathe([(0, -r * 1.15), *dome(r * 1.15), (0, r * 1.15)], s(40), False), 'gold', bones[1], B)
    g.add(geo.lathe([(0, r * .5), (r * .52, r * .5), (r * .52, L * .74), (0, L * .74)], s(28), False), 'chrome', bones[1], B)
    return g


# ------------------------------------------------------------------- porcelain
def glaze(color, rough=.13, wear=.12, satin=0.0, body=(.36, .335, .30), grime=.35, dust=.25, coat=0.0):
    """Glazed ceramic: glass-smooth, thickness of the glaze varies a little, a few fine cracks and
    pinhead chips at the rims that show the matt body below. satin: 1 = unglazed biscuit."""
    return dict(kind='halo_glaze', color=color, rough=rough, wear=wear, satin=satin, body=body, grime=grime, dust=dust, coat=coat)


def _edges(n, pos, scale, seed):
    """Distance in metres to the next border of a random cell."""
    v = n.node('TexVoronoi', feature='DISTANCE_TO_EDGE')
    n.put(v.inputs['Vector'], _vec(n, 'ADD', pos, (seed * 7.13, seed * 3.71, seed * 5.37)))
    n.put(v.inputs['Scale'], scale)
    return n.mul(v.outputs['Distance'], 1 / scale)


def _craze(n, pos):
    """Crazing of the glaze: a closed net of hairlines in zones, seen from two or three metres."""
    j = _vec(n, 'ADD', pos, _scale(n, _vec(n, 'SUBTRACT', n.noise(pos, 60.0, 3, .6, color=True), (.5, .5, .5)), .010))
    d = _edges(n, j, 46.0, 21)
    f = n.step(n.noise(pos, 5.0, 2, .5), .50, .62)
    return n.mul(n.step(d, .00055, .00015), f), f


def _broken(n, pos):
    """How the porcelain breaks, as the order the engine reveals it in (wear, .62 = first, .28 = last) and as soot
    (cavity, counts with the damage only). Cracks run from impact zones, then whole shells between them fall out."""
    j = _vec(n, 'ADD', pos, _scale(n, _vec(n, 'SUBTRACT', n.noise(pos, 16.0, 4, .55, color=True), (.5, .5, .5)), .018))
    j = _vec(n, 'ADD', j, _scale(n, _vec(n, 'SUBTRACT', n.noise(pos, 90.0, 2, .5, color=True), (.5, .5, .5)), .0035))
    zone = n.step(n.noise(pos, 3.4, 2, .5), .36, .66)                               # 0 untouched, 1 centre of an impact
    big, small = _edges(n, j, 13.0, 3), _edges(n, j, 31.0, 4)
    wob = n.noise(pos, 26.0, 3)
    c1 = n.step(big, n.lerp(wob, .0018, .0042), n.lerp(wob, .0008, .0024))
    c2 = n.mul(n.step(small, n.lerp(wob, .0007, .0021), n.lerp(wob, .0002, .0009)), n.step(zone, .42, .60))
    sep = n.node('SeparateColor')
    n.put(sep.inputs[0], _cells(n, j, 13.0, 3)[1])
    fine_ = n.node('SeparateColor')
    n.put(fine_.inputs[0], _cells(n, j, 31.0, 4)[1])
    # a shell falls out where its cell drew a low number; the closer to the impact, the earlier
    s1 = n.mul(n.math('LESS_THAN', sep.outputs[0], n.lerp(zone, .05, .40)), n.lerp(zone, .30, .50))
    s2 = n.mul(n.mul(n.math('LESS_THAN', fine_.outputs[0], .42), n.step(zone, .30, .52)), n.lerp(zone, .40, .58))
    crack = n.math('MAXIMUM', n.mul(c1, n.lerp(zone, .36, .60)), n.mul(c2, n.lerp(zone, .34, .56)))
    shells = n.math('MAXIMUM', s1, s2)
    lost = n.math('GREATER_THAN', shells, .1)
    order = n.math('MAXIMUM', crack, shells)
    halo = n.mul(n.step(big, .016, .0), n.lerp(zone, .25, .95))                      # soot creeps out of the cracks
    soot = n.math('MAXIMUM', n.math('MAXIMUM', n.mul(lost, .95), c1), n.math('MAXIMUM', halo, n.mul(n.step(zone, .55, 1.0), .55)))
    return order, n.sat(soot)


def _lens(n, s):
    """Clean black glass: no scratches, no dust."""
    n.surface()
    n.finish(s['color'], s['rough'], 0.0, None, 0.0, 0.0, 0.0)


def _glaze(n, s):
    pos, edge, cave, ao = n.surface()
    sep = n.node('SeparateXYZ')
    n.put(sep.inputs[0], pos)
    Z = sep.outputs[2]
    broad, mid, small = n.noise(pos, 3.1, 2.5), n.noise(pos, 40.0, 5, .62), n.noise(pos, 150.0, 3, .6)
    raw = n.attr('kb_edge', 'Fac')
    damage, soot = _broken(n, pos)
    groove, lip = n.step(raw, -.72, -.90), n.step(raw, -.10, -.45)
    rim = n.math('POWER', n.sat(raw), 3.0)
    edge = n.mul(edge, n.inv(lip))
    jit = n.noise(pos, 80.0, 4, .6, color=True)
    warp = _vec(n, 'ADD', pos, _scale(n, _vec(n, 'SUBTRACT', jit, (.5, .5, .5)), .008))
    hit = n.step(n.noise(pos, 4.5, 2, .5), .54, .68)
    near = n.math('MAXIMUM', rim, edge)
    order = n.add(n.mul(near, n.lerp(hit, .30, .72)), n.add(n.mul(n.math('SUBTRACT', mid, .5), .62), n.mul(n.math('SUBTRACT', small, .5), .30)))
    order = n.add(order, n.mul(_shards(n, warp, 85.0, n.mul(n.mul(hit, near), .28), 1, .14, .50), .55))
    wear = n.sat(order)
    t = .98 - .40 * s['wear']
    chip = n.step(order, t, t + .012)
    ring_ = n.math('SUBTRACT', n.step(order, t - .06, t - .03), chip, clamp=True)                 # shell-shaped fracture around a chip
    hair = n.math('MAXIMUM', _strokes(n, pos, 9.0, .055, .00034, 7), _strokes(n, pos, 15.0, .035, .00030, 8))
    occ = n.step(ao, .90, .22)
    cavity = n.sat(n.add(n.mul(occ, .85), n.mul(cave, .5)))
    dirt = n.sat(n.mul(n.mul(cavity, n.step(mid, .35, .66)), s['grime']))
    dirt = n.math('MAXIMUM', dirt, n.mul(groove, .72))
    col = s['color']
    c = n.mix(n.step(broad, .30, .72), tuple(a * b for a, b in zip(col, (.94, .955, .975))), col)               # the glaze pools: slightly cooler and deeper
    craze, field = _craze(n, pos)
    c = n.mix(n.mul(n.step(n.noise(pos, 1.9, 2), .38, .66), .5), c, tuple(a * b for a, b in zip(col, (1.0, .972, .925))))         # warm and cool firing zones
    c = n.mix(n.mul(craze, .20), c, tuple(x * .34 for x in col))
    c = n.mix(n.mul(rim, .22), c, tuple(a * b for a, b in zip(col, (.93, .86, .76))))                           # thin at the rim, the clay shines through
    c = n.mix(n.mul(ring_, .5), c, tuple(x * .72 for x in col))
    c = n.mix(chip, c, s['body'])
    c = n.mix(n.mul(dirt, .80), c, (.055, .050, .046))
    du = n.mul(n.mul(n.step(n.add(Z, n.mul(n.math('SUBTRACT', broad, .5), .3)), .42, .0), n.step(mid, .34, .72)), s['dust'])
    c = n.mix(n.mul(du, .5), c, (.26, .235, .20))
    base = s['rough'] + (.46 - s['rough']) * s['satin']
    r = n.add(base - .045, n.mul(n.step(n.noise(pos, 3.6, 3, .55), .30, .70), .13 + .05 * s['satin']))                 # .10 to .24 in broad pools
    r = n.lerp(n.mul(n.step(n.noise(pos, 12.0, 3), .60, .74), .22), r, .34)                                     # breath and handling
    r = n.lerp(n.mul(hair, .7), r, .40)
    r = n.lerp(n.math('MAXIMUM', chip, n.mul(ring_, .5)), r, .74)
    r = n.sat(n.lerp(n.math('MAXIMUM', dirt, du), r, .72))
    nrm = n.bump(n.mul(n.inv(chip), 1), .0009, .9)
    nrm = n.bump(n.noise(pos, 11.0, 1.5), .00022, .45, nrm)                                                     # fired surface: long, faint waves
    if s['satin']:
        nrm = n.bump(n.noise(pos, 520.0, 2), .00007, .5, nrm)
    n.finish(c, r, 0.0, nrm, n.math('MAXIMUM', n.math('MINIMUM', wear, .42), damage), n.math('MAXIMUM', cavity, soot), n.inv(chip))


MT._BUILD.update(halo_glaze=_glaze, halo_lens=_lens)
from forms import _strokes, _shards, _vec, _scale, _cells                       # noqa: E402

WHITE, IVORY, GOLD = (.625, .632, .634), (.560, .550, .525), (.930, .620, .270)
PALETTE.clear()
PALETTE.update(
    armor=glaze(WHITE, .115),
    armor_leg=glaze(WHITE, .125, wear=.22, dust=.55, grime=.5),
    armor2=glaze((.40, .392, .375), .36, satin=.75, wear=.14, grime=.5),
    gold=dict(metal2(GOLD, .155, edge=.12, grime=.12, var=.10), metal=.78),            # gilt on porcelain: keeps its colour where there is nothing to reflect
    frame=metal2((.115, .118, .126), .34, edge=.50, grime=.4, cast=.3, var=.7),
    cast=metal2((.30, .295, .29), .42, cast=.7, edge=.40, grime=.6, var=.7),
    dark=metal2((.052, .053, .057), .40, edge=.45, grime=.5, var=.8),
    steel=metal2((.50, .47, .43), .27, brushed=.35, edge=.3, grime=.5, var=.6),
    bolt=metal2((.62, .50, .34), .28, edge=.4, grime=.5),
    chrome='hard_chrome',
    visor=dict(kind='halo_lens', color=(.009, .010, .013), rough=.05),
    lattice=dict(metal2((.46, .44, .41), .30, edge=.2, grime=.3, var=.3), weave=1),
    bellow=metal2((.30, .29, .275), .34, edge=.4, grime=.5, var=.4),
    biscuit=glaze((.52, .47, .40), .55, satin=1.0, wear=.1, dust=.0, grime=.6),
    black=MT.solid((.012, .012, .013), .6, grime=.0, edge=0.0),
    core=MT.solid((.020, .0205, .023), .55, grain=.8, edge=.3, grime=.4),
    polymer=MT.solid((.030, .031, .035), .42, grain=.4, edge=.4, grime=.5),
    rubber=MT.solid((.020, .020, .021), .66, grain=.7, edge=.3, grime=.6),
    cable=MT.solid((.065, .062, .058), .55, weave=1.0, edge=.3, grime=.5),
    decal=glaze((.014, .024, .062), .22, wear=.10, body=WHITE, dust=.1),
    torn=dict(kind='halo_torn', color=(.42, .385, .345)),
    light=MT.glow((.50, .85, 1.0), 2.0, .1),
    hot=MT.glow((1.0, .16, .02), 2.5),
)
