"""ONYX's form language: hand-forged plates. Hammered faces, one ridge, a wide ground edge that stays bright.

ring(), Form, line(), oval(), cut(), inner()   smooth bodies and outlines (from HALO)
column()   Form plus the function z -> u, so that parts are addressed in metres
forged()   a plate of his: thick, with a broad bevel; the shader grinds its border bright (kb_edge)
talon()    ground blade with a thick back and a sharp inner side: claws, spikes
twistbar() square bar, twisted hot and drawn out to a point: the horns
chain()    welded links
steel recipes: forge() plates, blade() ground edges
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


KEEL = ((1, 0), (.46, .86), (-.28, 1.0), (-.86, .62), (-1, 0))              # hewn sections: corners in half sizes, front to back
SLAB = ((1, .58), (.50, 1.0), (-.45, 1.0), (-1, .60))


def _hewn(shape, front, back, left, right, k):
    """Section with flat faces and softly broken corners."""
    P_ = [(p * (front if p > 0 else back), q * left) for p, q in shape]
    P_ += [(p * (front if p > 0 else back), -q * right) for p, q in shape[::-1] if q > 0]
    P_ = np.array(P_)
    a = np.unwrap(np.arctan2(P_[:, 1], P_[:, 0]))
    out = np.zeros((N, 2))
    A, B = P_, np.roll(P_, -1, 0)
    d = np.c_[np.cos(_A), np.sin(_A)]
    best = np.full(N, np.inf)
    for p, q in zip(A, B):
        e = q - p
        den = d[:, 0] * e[1] - d[:, 1] * e[0]
        with np.errstate(divide='ignore', invalid='ignore'):
            t = (p[0] * e[1] - p[1] * e[0]) / den
            s = (p[0] * d[:, 1] - p[1] * d[:, 0]) / den
        ok = (t > 0) & (s >= -1e-9) & (s <= 1 + 1e-9)
        best = np.where(ok & (t < best), t, best)
    return _round(d * best[:, None], k)


def ring(z, front, back, left, right=None, nf=2.2, nb=2.3, x=0.0, y=0.0, k=34, hew=None):
    """Section at height z. front/back along +-x, left/right along +-y (left = medial on limbs).
    nf, nb: exponents of the front and rear half; under 2 makes a keel, above 2.6 a box."""
    right = left if right is None else right
    if hew:
        P = _hewn(hew, front, back, left, right, min(k, 13))
        return np.c_[P[:, 0] + x, P[:, 1] + y, np.full(N, float(z))]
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



# ------------------------------------------------------------------- lames
GROUND = .0078                                                             # width of the ground border of a plate, metres


def forged(S, o, thickness=.0090, lift=.003, bevel=.0040, groove=None, gap=.0008, **k):
    """Forged plate. o counts u without the pad of column(). bevel: the ground edge."""
    if hasattr(S, 'pad'):
        a, b = S.pad
        o = [(a + (b - a) * p[0], *p[1:]) for p in o]
    with form(groove=False):
        return plate(S, o, thickness, lift, bevel, gap, groove, **k)


def column(rows, frame=None, pad=0.0, **k):
    """rows: [(z, ring keywords)]. Returns (Form, uz) with uz(z) -> u. pad: metres added at both ends, for plates that
    run from u = 0 to 1 (normals at the very end of a loft are poor); lame() and lacing() then count u without the pad."""
    if pad:
        (a, p), (b, q) = rows[0], rows[1]
        (c, r), (d, w) = rows[-2], rows[-1]
        go = lambda p, q, t: {n: (p[n] + (p[n] - q[n]) * t if n not in ('nf', 'nb', 'hew', 'k') else p[n]) for n in p}
        ta, tb = pad / abs(b - a), pad / abs(d - c)
        rows = [(a - (b - a) * ta, go(p, q, ta)), *rows, (d + (d - c) * tb, go(w, r, tb))]
    R = [ring(z, **q) for z, q in rows]
    f = Form(R, frame, **k)
    zs = [z for z, _ in rows]
    up = zs[-1] > zs[0]
    if pad:
        f.pad = (float(f.t[1]), float(f.t[-2]))
    return f, (lambda z: float(np.interp(z, zs if up else zs[::-1], f.t if up else f.t[::-1])))


def pivot(r, w, a, b, bolts=6):
    """Hinge of a limb about local Z: as the kit's, but the outer rings keep 40 corners in the game mesh. Cheeks ride on a, the rotor on b."""
    if Q.radial >= 1:
        return P.hinge(r, w, a, b, light=None, bolts=bolts)
    c = w * .2
    m = w / 2 - c
    g = Group()
    with coarse(34, .85):
        g.add(geo.lathe([(0, -m * .98), (r * .94, -m * .98), (r * .94, m * .98), (0, m * .98)], 24, False), 'steel', b)
    f = r * .74
    for s in (1, -1):
        k = Group()
        k.add(geo.lathe([(r * .92, 0), (r, r * .04), (r, c * .84), (r * .90, c), (r * .79, c), (r * .77, c * .72), (f, c * .72)], 40, False), 'frame')
        z, h = c * .72, c * .62
        k.add(geo.lathe([(f, z), (f, z + h * .45), (f * .93, z + h * .55), (f * .61, z + h * .55), (f * .58, z + h * .30), (f * .49, z + h * .30), (f * .46, z + h * .8), (f * .38, z + h * .98), (0, z + h * .90)], 40, False), 'steel')
        with coarse(34, .85):
            k.add(P.around(P.bolt(f * .17, 'socket'), bolts, f * .775), xf=M((0, 0, z + h * .55)))
        g.add(k, bone=a, xf=M((0, 0, s * m), (0 if s > 0 else 180, 0, 0)))
    return g


def studs(S, uvs, d=.0085, h=.0088, mat='gold'):
    """Domed gilt rivets. Bake source only."""
    g = Group()
    if Q.radial >= 1:
        for u, v in uvs:
            g.add(lathe([(0, -.001), (d * .62, -.001), (d * .62, .0006, .0004), (d * .50, .0010), (d * .46, .0022, .0012), (d * .2, .0034, .002), (0, .0037)], 28), mat, xf=S.frame(u, v, h))
    return g


def pipe(pts, r, mat='steel', n=14, k=None):
    c = curve(pts, n if Q.radial >= 1 else max(3, n // 3))
    return Group([(sweep(c, ngon((k or 24) if Q.radial >= 1 else 8, r)), mat, None)])


def ball(r, n=48):
    a = np.linspace(-math.pi / 2, math.pi / 2, 25 if Q.radial >= 1 else 9)
    return geo.lathe([(r * math.cos(t) if abs(t) < 1.57 else 0, r * math.sin(t)) for t in a], n if Q.radial >= 1 else 20, False)


def band(rx, ry, z0, z1, t, frame=None, x=0.0, k=56, f=.0012):
    """Thin elliptical metal ring from z0 to z1 with softened rims."""
    n = k if Q.radial >= 1 else 28
    prof = [(-t, z0), (0, z0, f), (0, z1, f), (-t, z1)]
    p = fillet(prof) if Q.radial >= 1 else np.array([q[:2] for q in prof])
    a = np.arange(n) * TAU / n
    V = np.concatenate([np.c_[(rx + d) * np.cos(a) + x, (ry + d) * np.sin(a), np.full(n, z)] for d, z in p])
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(p) - 1) for j in range(n)]
    g = Geo(V, F)
    return g if frame is None else g.xf(frame)




# -------------------------------------------------------------------- his own parts
def frames_along(c, up):
    """Tangent, X (closest to `up`, carried along) and Y at every point of a curve."""
    T = np.gradient(c, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    x, X = np.array(up, float), []
    for t in T:
        x = x - t * (x @ t)
        x /= np.linalg.norm(x)
        X.append(x)
    X = np.array(X)
    return T, X, np.cross(T, X)


def skinned(V, m, k, closed_ends=True):
    """Faces of k rings of m points each, turned outwards."""
    F = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(k - 1) for j in range(m)]
    if closed_ends:
        F += [tuple(reversed(range(m))), tuple(range((k - 1) * m, k * m))]
    g = Geo(V, F)
    P_ = g.v[: m]
    f = F[m * (k // 3)]
    i = k // 3
    c = g.v[i * m:(i + 2) * m].mean(0)
    s = 0
    for q in F[m * i:m * (i + 1)]:
        a = g.v[list(q)]
        s += np.cross(a[2] - a[0], a[3] - a[1]) @ (a.mean(0) - c)
    if s < 0:
        g.f = [q[::-1] for q in g.f]
    return g


def talon(pts, w, t, up, edge=1.0, n=None, back=.5, tip=.0011):
    """Ground blade along a curve. w, t: [(place 0..1, width or thickness)]; up: side of the sharp edge.
    The back (up to .35 of the chord) keeps its black scale, the edge is ground: kb_edge runs from 0 to 1 across the chord."""
    hi = Q.radial >= 1
    c = np.asarray(curve(pts, 22 if hi else (n or 4)))
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
    s = d / d[-1]
    T, X, Y = frames_along(c, up)
    W = np.interp(s, *zip(*w))
    H = np.interp(s, *zip(*t))
    if hi:                                                                 # no corners in the taper
        k = np.ones(5) / 5
        W[2:-2], H[2:-2] = np.convolve(W, k, 'valid'), np.convolve(H, k, 'valid')
    W[-1], H[-1] = tip * 2, tip
    half = [(-1, .0), (-.90, .62), (-.55, .96), (-.15, 1.0), (.30, .60), (1.0, .02)] if hi else [(-1, .0), (-.80, .84), (-.10, 1.0), (1.0, .02)]
    pr = half + [(x, -y) for x, y in half[1:-1][::-1]]
    if hi:
        pr = [tuple(q) for q in fillet([(x, y, 0 if abs(x) == 1 else .10) for x, y in pr], True, 3)]
    V, E_ = [], []
    for i in range(len(c)):
        x = np.array([p[0] for p in pr])
        y = np.array([p[1] for p in pr])
        V.append(c[i] + np.outer(x * W[i] / 2, X[i]) + np.outer(y * H[i] / 2, Y[i]))
        e = np.clip((x + 1) / 2, 0, 1)
        E_.append(np.clip(np.maximum(e, 1.0 * (s[i] - .72) / .28) * edge, 0, 1))
    g = skinned(np.concatenate(V), len(pr), len(c))
    g.edge = np.concatenate(E_)
    return g


def twistbar(pts, w, turns, up=(0, 0, 1), start=0.0, stop=1.0, broken=None, n=9):
    """Square bar, twisted while hot, drawn out round to a ground point. w: [(place, width)].
    broken: seed; the bar ends at `stop` in a torn face. Returns (bar, face or None)."""
    hi = Q.radial >= 1
    c = np.asarray(curve(pts, 40 if hi else n))
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
    s = d / d[-1]
    q = np.linspace(0, stop, max(4, int(len(c) * stop) + 1))
    c = np.c_[[np.interp(q, s, c[:, i]) for i in range(3)]].T
    s = q
    T, X, Y = frames_along(c, up)
    W = np.interp(s, *zip(*w))
    m = 64 if hi else 8
    a = np.arange(m) * TAU / m
    V, E_ = [], []
    for i in range(len(c)):
        b = float(np.clip((s[i] - .55) / .40, 0, 1))                       # square below, round at the point
        ph = start + turns * TAU * min(s[i], .86) ** 1.05
        ex = 5.0 * (1 - b) + 2.0 * b
        r = (np.abs(np.cos(a)) ** ex + np.abs(np.sin(a)) ** ex) ** (-1 / ex)
        r = r / (1 + .10 * (1 - b)) * W[i] / 2
        V.append(c[i] + np.outer(r * np.cos(a + ph), X[i]) + np.outer(r * np.sin(a + ph), Y[i]))
        E_.append(np.clip((np.abs(np.cos(a) * np.sin(a)) * 2) ** 5 * .72 * (1 - b) + 1.0 * np.clip((s[i] - .80) / .16, 0, 1), 0, 1))
    V, E_ = np.array(V), np.array(E_)
    face = None
    if broken is not None:
        rnd = np.random.default_rng(broken)
        z = np.interp(a, np.linspace(0, TAU, 9), np.r_[rnd.uniform(-.5, .5, 8), 0][[0, 1, 2, 3, 4, 5, 6, 7, 0]]) * W[-1] * .62
        V[-1] = V[-1] + z[:, None] * T[-1]
        E_[-1] = 1
        cc = V[-1].mean(0) - T[-1] * W[-1] * .10
        mid = cc + (V[-1] - cc) * .5 + T[-1] * (rnd.uniform(-.10, .10, m) * W[-1])[:, None]
        g = Geo(np.concatenate([V[-1], mid, [cc]]), [(j, (j + 1) % m, m + (j + 1) % m, m + j) for j in range(m)] + [(m + j, m + (j + 1) % m, 2 * m) for j in range(m)])
        f = g.f[0]
        if sum(np.cross(g.v[f[2]] - g.v[f[0]], g.v[f[3]] - g.v[f[1]]) @ T[-1] for f in g.f[:m]) < 0:
            g.f = [x[::-1] for x in g.f]
        g.edge = np.r_[np.full(m, .95), np.full(m, .9), .85]
        face = g
    k = len(c)
    F_ = skinned(V.reshape(-1, 3), m, k, broken is None)
    F_.edge = E_.reshape(-1)
    return F_, face


def link(L, w, r, gap=0.0):
    """One chain link, long along Z. gap: radians left open at the lower end (torn)."""
    hi = Q.radial >= 1
    k = 48 if hi else 14
    a = np.linspace(-math.pi / 2 + gap, TAU - math.pi / 2 - gap * .2, k + 1)[: k + (1 if gap else 0)]
    x, z = np.cos(a) * w / 2, np.sin(a) * w / 2
    z = z + np.where(np.sin(a) >= 0, 1, -1) * (L - w) / 2 * np.clip(np.abs(np.sin(a)) * 6, 0, 1)
    if gap:
        q = np.clip(1 - (np.arange(len(a)) / 6), 0, 1)
        x = x + q * w * .30
        z = z - q * w * .22
    return sweep(np.c_[x, 0 * x, z], ngon(16 if hi else 6, r), closed=not gap, up=(0, 1, 0))


# -------------------------------------------------------------------- steel
def forge(color, rough=.40, enamel=False, wear=.45, hammer=1.0, ground=1.0, temper=.6, grime=.5, dust=.4, cuts=(), breaks=(), low=0.0, patch=0.0):
    """Hand-forged plate. color: the black scale or the enamel on it. hammer: depth of the hammer marks. ground: width of the
    bright border, temper: strength of the heat colours beside it. low: how much duller the plate gets towards the floor."""
    return dict(kind='onyx_forge', color=color, rough=rough, enamel=enamel, wear=wear, hammer=hammer, ground=ground, temper=temper, grime=grime, dust=dust, cuts=cuts, breaks=breaks, low=low, patch=patch)


def _temper(n, x, base, amount):
    """Heat colours over a distance x: 0 = ground steel, 1 = black: straw, bronze, violet, blue."""
    ramp = n.node('ValToRGB')
    el = ramp.color_ramp.elements
    el[0].position, el[0].color = 0.0, (.40, .30, .165, 1)
    el[1].position, el[1].color = 1.0, (*base, 1)
    for p, q in ((.25, (.30, .165, .075)), (.48, (.150, .062, .070)), (.68, (.058, .056, .105)), (.86, tuple(b * 1.1 for b in base))):
        k = el.new(p)
        k.color = (*q, 1)
    n.put(ramp.inputs[0], x)
    return ramp.outputs[0]


def _forge(n, s):
    pos, edge, cave, ao = n.surface()
    sep = n.node('SeparateXYZ')
    n.put(sep.inputs[0], pos)
    X, Y, Z = sep.outputs
    broad, mid, small = n.noise(pos, 3.4, 2.0), n.noise(pos, 46.0, 5, .62), n.noise(pos, 160.0, 3, .6)
    raw = n.attr('kb_edge', 'Fac')
    groove, lip = n.step(raw, -.72, -.90), n.step(raw, -.10, -.45)
    dist = n.mul(n.inv(n.sat(raw)), RIM)
    hit = n.step(n.noise(pos, 5.2, 2, .5), .48, .64)
    jit = n.noise(pos, 70.0, 4, .6, color=True)
    warp = _vec(n, 'ADD', pos, _scale(n, _vec(n, 'SUBTRACT', jit, (.5, .5, .5)), .010))
    # hammer marks: flat, overlapping dishes, 32 mm wide; each took the heat a little differently
    vor = n.node('TexVoronoi', feature='SMOOTH_F1')
    n.put(vor.inputs['Vector'], _vec(n, 'ADD', pos, _scale(n, _vec(n, 'SUBTRACT', n.noise(pos, 11.0, 1, .5, color=True), (.5, .5, .5)), .020)))
    n.put(vor.inputs['Scale'], 33.0)
    n.put(vor.inputs['Smoothness'], .22)
    dish = n.math('POWER', vor.outputs['Distance'], 1.7)
    one = n.node('SeparateColor')
    n.put(one.inputs[0], vor.outputs['Color'])
    tone = one.outputs[0]
    # ground border: follows the edge by hand, so its width swims a little
    touch = n.step(n.add(n.noise(pos, 5.5, 3, .55), .10 * (s['ground'] - 1)), .40, .60)                  # only where something rubs: long stretches keep their scale
    wide = n.mul(n.mul(GROUND * s['ground'], n.add(.62, n.mul(n.noise(pos, 14.0, 2), .76))), n.lerp(touch, .16, 1.0))
    bright = n.mul(n.step(dist, n.mul(wide, 1.10), n.mul(wide, .92)), n.inv(lip))
    heat = n.mul(n.sat(n.math('MAXIMUM', n.math('DIVIDE', n.math('SUBTRACT', dist, wide), n.mul(wide, .62)), n.step(dist, RIM * .70, RIM * .92))), 1.0)
    # wear order: 1 loses the scale first
    near = n.sat(n.math('MAXIMUM', n.math('POWER', n.sat(raw), 1.4), n.mul(edge, n.inv(lip))))
    order = n.add(n.mul(near, n.lerp(hit, .20, .84)), n.add(n.mul(n.math('SUBTRACT', mid, .5), .66), n.mul(n.math('SUBTRACT', small, .5), .28)))
    order = n.add(order, n.mul(_shards(n, warp, 64.0, n.mul(n.mul(hit, n.lerp(near, .12, 1.0)), .30), 1, .14, .54), .50))
    wear = n.sat(order)
    t = .92 - .50 * s['wear']
    chip = n.step(order, t, t + .014)
    halo_ = n.math('SUBTRACT', n.step(order, t - .13, t - .115), chip, clamp=True)
    if s['cuts']:
        deep = _gashes(n, pos, X, s['cuts'])
        chip = n.math('MAXIMUM', chip, n.step(deep, .30, .55))
    whole = n.inv(chip)
    hair = n.mul(n.math('MAXIMUM', _strokes(n, pos, 11.0, .070, .00038, 7), _strokes(n, pos, 17.0, .040, .00032, 8)), whole)
    scr = n.mul(n.mul(_strokes(n, pos, 9.0, .070, .00080, 10, share=.45), hit), whole)
    occ = n.step(ao, .90, .22)
    cavity = n.sat(n.add(n.mul(occ, .85), n.mul(cave, .55)))
    dirt = n.sat(n.mul(n.mul(cavity, n.step(mid, .32, .64)), s['grime']))
    dirt = n.math('MAXIMUM', dirt, n.mul(groove, .95))
    col = s['color']
    lift = (1.06, 1.05, 1.04)
    flow = n.step(n.noise(pos, 6.0, 3, .55), .30, .72)                       # cloud of the forge fire: broad, slow, not a mark per blow
    c = n.mix(n.add(n.mul(flow, .75), n.mul(tone, .25)), tuple(x * .95 for x in col), tuple(min(.8, x * k) for x, k in zip(col, lift)))
    c = n.mix(n.mul(hair, .28), c, tuple(min(1, x * 1.7 + .05) for x in col))
    c = n.mix(n.mul(scr, .7), c, (.30, .29, .28))
    if s['enamel']:
        c = n.mix(halo_, c, (.118, .046, .028))                               # red lead primer under the enamel
    steel = n.mix(n.step(n.noise(n.stretch(pos, (.4, .2, .1), (60, 60, 420)), 1.0, 2, .6), .3, .7), (.36, .355, .35), (.52, .51, .50))
    if s['temper'] and not s['enamel']:
        c = n.mix(n.mul(n.step(heat, 1.0, .82), s['temper']), c, _temper(n, heat, col, 1))
    c = n.mix(chip, c, n.mix(n.step(small, .35, .7), (.24, .235, .23), (.44, .43, .42)))
    c = n.mix(n.mul(bright, n.inv(n.mul(dirt, .6))), c, steel)
    c = n.mix(n.mul(dirt, .88), c, (.016, .013, .012))
    # every opening to the fire has burnt what is around it: soot next to it, then straw and blue heat colours
    smoke = 0.0
    for p, rad in FIRES:
        d = n.node('VectorMath', operation='DISTANCE'); n.put(d.inputs[0], warp); n.put(d.inputs[1], p)
        smoke = n.math('MAXIMUM', smoke, n.step(n.add(n.math('DIVIDE', d.outputs['Value'], rad), n.mul(n.math('SUBTRACT', n.noise(pos, 30.0, 3, .55), .5), .42)), 1.0, .22))
    tint = n.mul(n.mul(n.step(smoke, .02, .16), n.step(smoke, .52, .30)), .30 if s['enamel'] else .50)      # steel turns straw and blue, enamel only browns and blisters
    c = n.mix(tint, c, (.030, .012, .008) if s['enamel'] else n.mix(n.step(smoke, .14, .30), (.040, .040, .066), (.110, .062, .030)))
    c = n.mix(n.mul(n.step(smoke, .38, .80), .90), c, (.0105, .0090, .0085))
    level = n.add(Z, n.mul(n.math('SUBTRACT', broad, .5), .10))
    drops = n.step(_cells(n, pos, 120.0, 3)[2], .20, .13)
    du = n.math('MAXIMUM', n.mul(n.step(level, .16, .02), .45), n.mul(n.mul(drops, n.step(n.noise(pos, 60.0, 1), .50, .56)), n.step(level, .40, .08)))
    du = n.mul(du, s['dust'])
    c = n.mix(n.mul(du, .50), c, (.15, .13, .11))
    # gloss: each hammer mark its own, rubbed bright on the crests, dull towards the border
    r = n.add(s['rough'] - .05, n.add(n.mul(tone, .025), n.mul(flow, .02)))
    r = n.add(r, n.mul(n.step(dish, .03, .22), .02))
    if s['patch']:                                                          # forge scale that still sticks: matt islands with a clear border
        isle = n.step(n.add(n.noise(warp, 9.0, 4, .60), n.mul(n.noise(pos, 38.0, 2), .10)), .545, .580)
        r = n.lerp(n.mul(isle, s['patch']), r, .65)
        c = n.mix(n.mul(n.mul(isle, s['patch']), n.mul(whole, .55)), c, tuple(x * .55 for x in col))
    r = n.lerp(n.mul(hair, .6), r, .46)
    r = n.lerp(scr, r, .34)
    if s['low']:
        r = n.add(r, n.mul(n.step(level, .42, .12), s['low']))
    r = n.lerp(chip, r, n.add(.28, n.mul(small, .20)))
    r = n.lerp(bright, r, n.add(.20, n.mul(small, .14)))
    r = n.lerp(n.step(smoke, .30, .75), r, .80)
    r = n.sat(n.lerp(n.math('MAXIMUM', dirt, n.mul(du, .45)), r, .72))
    m = n.math('MAXIMUM', n.math('MAXIMUM', chip, bright), scr) if s['enamel'] else 1.0
    m = n.sat(n.mul(m, n.inv(n.mul(n.math('MAXIMUM', dirt, du), .9))))
    h = n.mul(n.inv(chip), .10)
    if s['cuts']:
        h = n.add(h, n.mul(n.inv(deep), .5))
    nrm = n.bump(h, .0013, 1.0)
    nrm = n.bump(dish, .0032 * s['hammer'], n.lerp(bright, .85, .15), nrm)
    # damage of the fight: dents with a bright rim first, long gouges, then the scale bursts off in plates
    zone = n.step(n.noise(pos, 4.4, 2, .5), .36, .66)
    slash = n.math('MAXIMUM', n.mul(_strokes(n, pos, 5.0, .170, .0022, 21, share=.55), n.lerp(zone, .40, .62)), n.mul(_strokes(n, pos, 9.0, .080, .0014, 22, share=.45), n.lerp(zone, .34, .56)))
    bite = n.mul(n.mul(n.step(dist, .0125, .0050), n.step(n.add(n.noise(pos, 52.0, 4, .6), n.mul(zone, .10)), .56, .60)), n.lerp(zone, .36, .60))
    flake = n.mul(n.step(n.add(n.noise(warp, 25.0, 3, .62), n.mul(n.math('SUBTRACT', zone, .5), .22)), .630, .660), n.lerp(n.noise(pos, 7.0, 1), .24, .62))
    wear = n.sat(n.mul(n.math('MAXIMUM', n.math('MAXIMUM', slash, bite), n.math('MAXIMUM', flake, n.mul(wear, .8))), n.inv(groove)))
    soot = n.math('MAXIMUM', cavity, n.mul(zone, .55))
    for p, rad in s['breaks']:
        d = n.node('VectorMath', operation='DISTANCE'); n.put(d.inputs[0], warp); n.put(d.inputs[1], p)
        q = n.math('DIVIDE', d.outputs['Value'], rad)
        wear = n.math('MAXIMUM', wear, n.mul(n.step(n.add(q, n.mul(n.math('SUBTRACT', n.noise(pos, 60.0, 4, .7), .5), .9)), 1.02, .92), .80))
        soot = n.math('MAXIMUM', soot, n.mul(n.step(q, 2.1, .9), n.add(.35, n.mul(mid, .6))))
    n.finish(c, r, m, nrm, wear, soot, n.mul(n.inv(chip), n.inv(bright)))


def _blade(n, s):
    """Ground blade. kb_edge: 0 = the back with its scale, 1 = the edge. Heat colours between the two."""
    pos, edge, cave, ao = n.surface()
    e = n.attr('kb_edge', 'Fac')
    wob = n.add(n.mul(n.math('SUBTRACT', n.noise(pos, 24.0, 2, .5), .5), .16), n.mul(n.math('SUBTRACT', n.noise(pos, 90.0, 2), .5), .07))
    x = n.add(e, wob)
    g = n.step(x, .50, .56)
    grain = n.noise(n.stretch(pos, (.4, .2, .1), (40, 40, 300)), 1.0, 3, .6)
    dark = s['color']
    c = n.mix(n.step(n.noise(pos, 18.0, 3), .35, .65), tuple(v * .8 for v in dark), tuple(v * 1.25 for v in dark))
    c = n.mix(n.step(x, .22, .30), c, _temper(n, n.sat(n.math('DIVIDE', n.math('SUBTRACT', .54, x), .28)), dark, 1))
    c = n.mix(g, c, n.mix(n.step(grain, .35, .65), (.44, .435, .43), (.60, .595, .585)))
    c = n.mix(n.mul(n.step(e, .92, .98), .8), c, (.78, .77, .76))
    cut = _strokes(n, pos, 24.0, .022, .00050, 24)
    occ = n.sat(n.add(n.mul(n.step(ao, .90, .25), .85), n.mul(cave, .5)))
    c = n.mix(n.mul(n.mul(occ, n.inv(g)), .8), c, (.014, .012, .011))
    r = n.lerp(g, n.add(.36, n.mul(n.noise(pos, 30.0, 3), .14)), n.add(.17, n.mul(grain, .12)))
    r = n.lerp(cut, r, .42)
    nick = n.mul(n.step(e, .90, .99), n.step(n.noise(pos, 110.0, 2), .60, .66))
    c = n.mix(nick, c, (.20, .19, .185))
    n.finish(c, r, 1.0, n.bump(n.inv(cut), .0002, .6), n.sat(n.mul(e, .7)), occ, 0.0)


from forms import _strokes, _shards, _vec, _scale, _gashes, _cells                       # noqa: E402
from kit.geo import RIM                                                           # noqa: E402

MT._BUILD.update(onyx_forge=_forge, onyx_blade=_blade)

STEEL, BLOOD, SCALE = (.036, .035, .038), (.062, .0042, .0056), (.030, .029, .031)
FIRES = [((.150, 0, 1.36), .060), ((.150, 0, 1.44), .062), ((.150, 0, 1.52), .062), ((.140, 0, 1.60), .055)]           # filled up in build(): grate and mouth
def fire_at(p, rad):
    """Every opening to the fire tells the shader where it is."""
    if not any((Vector(p) - Vector(q)).length < .004 for q, _ in FIRES):
        FIRES.append((tuple(p), rad))


CUTS = [((1, .150, 1.52), (1, -.02, 1.36), .0019), ((1, .175, 1.47), (1, .06, 1.33), .0013), ((-1, -.13, 1.62), (-1, -.02, 1.40), .0016), ((1, .160, .46), (1, .085, .30), .0016), ((1, -.090, .80), (1, .02, .93), .0014)]
PALETTE.clear()
PALETTE.update(
    armor=forge(STEEL, .42, cuts=CUTS, patch=.38),
    armor_hard=forge(STEEL, .38, wear=.58, ground=1.45, hammer=.7, cuts=CUTS, patch=.25),                    # knuckles, knees: they hit things
    armor_soft=forge(STEEL, .44, wear=.40, ground=.40, cuts=CUTS, patch=.42),                                 # nobody ever touches these
    armor_matt=forge((.030, .029, .031), .62, wear=.46, ground=1.0, temper=.3, hammer=1.1, cuts=CUTS),
    armor2=forge(BLOOD, .28, enamel=True, wear=.58, ground=.85, hammer=.75, cuts=CUTS),
    armor2_soft=forge(BLOOD, .28, enamel=True, wear=.52, ground=.45, hammer=.75, cuts=CUTS),
    armor_leg=forge((.038, .037, .041), .45, wear=.54, ground=.70, dust=.8, low=.16, cuts=CUTS, patch=.38),
    scale=forge(SCALE, .60, enamel=True, wear=.30, ground=.35, temper=0, hammer=.8),
    mask=forge((.050, .049, .053), .34, wear=.40, ground=.55, hammer=.45),
    frame=metal2((.150, .148, .152), .44, edge=.55, grime=.45, cast=.7, var=.7),
    iron=metal2((.062, .060, .062), .74, edge=.70, grime=.4, cast=.8, var=.8),
    cast=metal2((.215, .208, .200), .50, cast=1.0, edge=.45, grime=.6, var=.7),
    dark=metal2((.045, .044, .048), .50, edge=.5, grime=.5, var=.8),
    steel=metal2((.46, .45, .435), .28, brushed=.4, edge=.35, grime=.55, var=.6),
    bolt=metal2((.30, .29, .28), .36, edge=.5, grime=.5),
    chrome='hard_chrome',
    copper=metal2((.60, .30, .17), .36, grime=.6),
    blade=dict(kind='onyx_blade', color=(.070, .068, .072), rough=.2),
    visor=MT.solid((.005, .005, .006), .16, grime=.1, edge=0),
    black=MT.solid((.008, .008, .008), .8, grime=.0, edge=0.0),
    burnt=MT.solid((.012, .010, .010), .85, grime=.0, edge=0.0),
    rubber=MT.solid((.022, .022, .023), .66, grain=.7, edge=.3, grime=.6),
    cable=MT.solid((.050, .044, .040), .55, weave=1.0, edge=.3, grime=.5),
    leather=MT.solid((.050, .024, .016), .52, grain=1.0, edge=.7, grime=.5),
    decal=MT.solid((.35, .33, .31), .5, grime=.3, edge=0),
    bead=metal2((.20, .19, .185), .52, edge=.9, grime=.9, cast=.6),
    scored=metal2((.17, .163, .157), .46, brushed=1.0, edge=.7, grime=.8, cast=.5, var=1.0),
    torn=dict(kind='onyx_torn', color=(.20, .195, .19)),
    light=MT.glow((1.0, .50, .16), 2.4, .1),
    hot=MT.glow((1.0, .20, .03), 2.5),
)
