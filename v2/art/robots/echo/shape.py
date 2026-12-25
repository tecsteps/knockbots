"""ECHO's form language: taut closed bodies with continuous curvature, like a ski boot or a
motorcycle fairing, cut by long slanting lines.

ring()   one cross section with different depths to the front, back and both sides
Form     a kit Loft whose sections are joined by a C2 spline
oval(), line()   plate outlines without corners / from smooth edges
shell()  armour shell; cut(), seam()  split a shell along a curve and fill the joint
coil()   spring wire that is skinned between two bones and really compresses
satin()  sport paint: calm, even, wear only where she kicks and lands
"""
from forms import *
from kit.rig import Flex, MIRROR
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
    """Thread that fills the joint between two shells along e = [(u, v), ...]; w: width in m."""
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
    """Flush fasteners. Only in the bake source: 5 mm."""
    g = Group()
    if Q.radial >= 1:
        for u, v in uvs:
            g.add(lathe([(0, -.001), (d * .72, -.001), (d * .72, .0001, .0001), (d * .62, -.0004), (d * .56, -.0004), (d * .54, .0004, .0002), (d * .20, .0004), (d * .16, -.0006), (0, -.0006)], 28), 'bolt', xf=S.frame(u, v, h))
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


@contextmanager
def few(points=1.6, turn=34.0):
    """Small plates in the game mesh: fewer points along the outline; the bake keeps the curve."""
    if Q.radial >= 1:
        yield
        return
    old, LN[0] = LN[0], points
    with coarse(turn):
        yield
    LN[0] = old


SKIN = dict(thickness=.0066, lift=.004, bevel=.0030, gap=.0012)          # moulded shell


def shell(S, o, **k):
    return plate(S, o, **{**SKIN, **k})


def _dense(S, o, step=.0016):
    """Outline as closely spaced surface parameters; corners keep their radius."""
    P_ = np.array([q[:2] for q in o], float)
    out = []
    for a, b in zip(P_, np.roll(P_, -1, 0)):
        L = np.linalg.norm(S.point(*b) - S.point(*a))
        m = max(1, int(L / step))
        out += [a + (b - a) * i / m for i in range(m)]
    return np.array(out)


def inside(S, o, d, n=None, soft=5):
    """The outline moved d metres inwards, measured on the surface; points that would cross are dropped."""
    q = _dense(S, o)
    P3, N3 = S.point(q[:, 0], q[:, 1]), S.normal(q[:, 0], q[:, 1])
    T = np.roll(P3, -2, 0) - np.roll(P3, 2, 0)
    X = np.cross(N3, T)
    X /= np.maximum(np.linalg.norm(X, axis=1, keepdims=True), 1e-9)
    X *= np.sign(((P3.mean(0) - P3) * X).sum())
    U, V = S.jac(q[:, 0], q[:, 1])
    a, b, c = (U * U).sum(1), (U * V).sum(1), (V * V).sum(1)
    x, y = (X * U).sum(1), (X * V).sum(1)
    D = a * c - b * b
    w = q + np.c_[(c * x - b * y) / D, (a * y - b * x) / D] * d
    W = S.point(w[:, 0], w[:, 1])
    near = np.array([np.linalg.norm(P3 - p, axis=1).min() for p in W])
    w = w[near > d * .965]
    if len(w) < 12:
        return None
    W = S.point(w[:, 0], w[:, 1])
    L = np.r_[0, np.cumsum(np.linalg.norm(np.roll(W, -1, 0) - W, axis=1))]
    w = np.r_[w, w[:1]]
    m = n or max(24, int(L[-1] / .0016))
    s = np.linspace(0, L[-1], m, endpoint=False)
    w = np.c_[np.interp(s, L, w[:, 0]), np.interp(s, L, w[:, 1])]
    if soft and m > 40:
        k = np.exp(-np.linspace(-1.6, 1.6, 2 * soft + 1) ** 2)
        k /= k.sum()
        E = np.r_[w[-soft:], w, w[:soft]]
        w = np.c_[np.convolve(E[:, 0], k, 'valid'), np.convolve(E[:, 1], k, 'valid')]
    return w


def trace(S, w, h, width=.0026, closed=True, mat='line'):
    """An engraved line along surface parameters w at the top height h. Bake source only."""
    g = Group()
    if Q.radial < 1 or w is None:
        return g
    P_, N_ = S.point(w[:, 0], w[:, 1]), S.normal(w[:, 0], w[:, 1])
    T = (np.roll(P_, -1, 0) - np.roll(P_, 1, 0)) if closed else np.gradient(P_, axis=0)
    X = np.cross(T, N_)
    X /= np.maximum(np.linalg.norm(X, axis=1, keepdims=True), 1e-9)
    m, k = len(P_), width / 2
    V = np.concatenate([P_ + X * a + N_ * (h + b) for a, b in ((-k - .0003, -.0008), (-k, .0006), (-k * .45, .0002), (k * .45, .0002), (k, .0006), (k + .0003, -.0008))])
    F = [(a * m + j, a * m + (j + 1) % m, (a + 1) * m + (j + 1) % m, (a + 1) * m + j) for a in range(5) for j in range(m if closed else m - 1)]
    f = F[2 * (m if closed else m - 1) + 3]
    if np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[1]]) @ N_[3] < 0:
        F = [q[::-1] for q in F]
    g.add(Geo(V, F), mat)
    return g


def border(S, o, h, d=.0085, width=.0021):
    return trace(S, inside(S, o, d), h, width) if Q.radial >= 1 else Group()


def armour(S, o, d=.0085, width=.0021, **k):
    """A shell with an engraved line that follows its rim (bake source only)."""
    q = {**SKIN, **k}
    return Group([(shell(S, o, **k), None, None)]).add(border(S, o, q['lift'] + q['thickness'], d, width))


def hatch(S, o, top, mat='armor2', screws=(), raised=.0012):
    """Bolted service panel let into a shell: dark joint all round, screws in the corners. Bake source only."""
    g = Group()
    if Q.radial < 1:
        return g
    g.add(trace(S, inside(S, o, -.0002, soft=2) if False else _dense(S, o), top, .0040))
    w = inside(S, o, .0016)
    g.add(plate(S, [(float(a), float(b), .001) for a, b in w[::3]], raised + .002, top - .002, .0009, back=None), mat)
    g.add(pins(S, screws, d=.0064, h=top + raised), None)
    return g


def ruler(S, a, b, h, n=6, w=.0022, l=.012, mat='decal2'):
    """Row of short painted ticks from a to b. Bake source only."""
    g = Group()
    if Q.radial >= 1:
        for t in np.linspace(0, 1, n):
            u, v = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            g.add(plate(S, patch(S, u, v, w, l, .0003, 0), .0004, h, .0001, back=None), mat)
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
    g.add(geo.lathe([(0, -r * 1.35), *dome(r * 1.35), (0, r * 1.35)], s(40), False), 'bolt', bones[0], A)
    g.add(geo.lathe([(0, r), (r * .95, r * 1.2), (r, L * split - r), (r * 1.12, L * split - r * .9), (r * 1.12, L * split), (r * .55, L * split), (0, L * split - .001)], s(40), False), 'dark', bones[0], A)
    g.add(geo.lathe([(0, -r * 1.15), *dome(r * 1.15), (0, r * 1.15)], s(40), False), 'bolt', bones[1], B)
    g.add(geo.lathe([(0, r * .5), (r * .52, r * .5), (r * .52, L * .74), (0, L * .74)], s(28), False), 'chrome', bones[1], B)
    return g


def ball(r, n=48):
    a = np.linspace(-math.pi / 2, math.pi / 2, 25 if Q.radial >= 1 else 9)
    return geo.lathe([(r * math.cos(t) if abs(t) < 1.57 else 0, r * math.sin(t)) for t in a], n if Q.radial >= 1 else 20, False)


def band(rx, ry, z0, z1, t, frame=None, x=0.0, k=56, f=.0012):
    """Thin elliptical metal ring from z0 to z1 with softened rims."""
    n = k if Q.radial >= 1 else 32
    h = z1 - z0
    prof = [(0, .0), (0, f)] if False else [(-t, z0), (0, z0, f), (0, z1, f), (-t, z1)]
    p = fillet(prof) if Q.radial >= 1 else np.array([q[:2] for q in prof])
    a = np.arange(n) * TAU / n
    V = np.concatenate([np.c_[(rx + d) * np.cos(a) + x, (ry + d) * np.sin(a), np.full(n, z)] for d, z in p])
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(p) - 1) for j in range(n)]
    g = Geo(V, F)
    return g if frame is None else g.xf(frame)



# ---------------------------------------------------------------------- springs
def spring(a, b, r, wire, turns, bones, front=(1, 0, 0), mat='spring', flat=.9, taper=1.0):
    """Coil from a to b with closed ends. bones: a pair = every turn is carried by both, so it compresses."""
    a, b = Vector(a), Vector(b)
    L, hi = (b - a).length, Q.radial >= 1
    n = int(turns * (40 if hi else (14 if r > .03 else 10))) + 1
    t = np.linspace(0, 1, n)
    k = np.clip(np.minimum(t, 1 - t) * turns / flat, 0, 1)
    z = np.cumsum(.10 + .90 * k)
    z = (z - z[0]) / (z[-1] - z[0]) * (L - wire) + wire / 2
    R = r * (1 + (taper - 1) * t)
    q = t * turns * TAU
    P_ = np.c_[R * np.cos(q), R * np.sin(q), z]
    m = 14 if hi else (6 if r > .03 else 5)
    f = Flex(bones[0], bones[1], a, b) if isinstance(bones, tuple) else bones
    cuts = np.linspace(0, n - 1, max(1, math.ceil(turns * TAU * r / .32)) + 1).round().astype(int)             # one long ribbon would not fit into the atlas
    out = []
    for i, j in zip(cuts, cuts[1:]):
        g = sweep(P_[i:j + 1], ngon(m, wire / 2 * (1 if hi else 1.06)), up=(0, 0, 1), caps=False)
        out.append((g.xf(look(a, b - a, front)), mat, f))
    return Group(out)


# ----------------------------------------------------------------------- paint
from forms import _strokes, _shards, _scrapes, _vec, _scale                       # noqa: E402


def satin(color, rough=.34, wear=.30, kick=0.0, low=(.30, .0), dust=.35, body=(.60, .60, .62), primer=(.085, .078, .074), grime=.4, flake=0.0, scrape=(), peel=1.0):
    """Even sport paint over a white primer over polymer or metal. kick: scuffs where she hits and lands,
    from the floor up to low[0]; body: what shows in a chip. flake: fine metal in the coat."""
    return dict(kind='echo_satin', color=color, rough=rough, wear=wear, kick=kick, low=low, dust=dust, body=body, primer=primer, grime=grime, flake=flake, scrape=scrape, peel=peel)


def _satin(n, s):
    pos, edge, cave, ao = n.surface()
    sep = n.node('SeparateXYZ')
    n.put(sep.inputs[0], pos)
    Z = sep.outputs[2]
    broad, mid, small = n.noise(pos, 2.4, 2), n.noise(pos, 44.0, 5, .62), n.noise(pos, 140.0, 3, .6)
    raw = n.attr('kb_edge', 'Fac')
    groove, lip = n.step(raw, -.72, -.90), n.step(raw, -.10, -.45)
    rim = n.math('POWER', n.sat(raw), 2.2)
    edge = n.mul(edge, n.inv(lip))
    warp = _vec(n, 'ADD', pos, _scale(n, _vec(n, 'SUBTRACT', n.noise(pos, 70.0, 4, .6, color=True), (.5, .5, .5)), .010))
    foot = n.step(n.add(Z, n.mul(n.math('SUBTRACT', mid, .5), .10)), s['low'][0], s['low'][1])             # 1 near the floor
    hit = n.math('MAXIMUM', n.step(n.noise(pos, 5.2, 2, .5), .52, .66), n.mul(foot, s['kick']))
    near = n.math('MAXIMUM', rim, edge)
    # order of loss: rims in the fields that are hit, then single chips
    order = n.add(n.mul(near, n.lerp(hit, .40, .96)), n.add(n.mul(n.math('SUBTRACT', mid, .5), .55), n.mul(n.math('SUBTRACT', small, .5), .24)))
    s1 = _shards(n, warp, 70.0, n.mul(n.mul(n.lerp(hit, .0, .30), n.lerp(near, .16, 1.0)), 1.0), 1, .14, .55)
    s2 = _shards(n, warp, 150.0, n.mul(n.lerp(hit, .0, .30), n.lerp(near, .16, 1.0)), 2, .14, .55)
    order = n.add(order, n.mul(n.math('MAXIMUM', s1, s2), .55))
    # what a fight opens next: torn fields that start at the rims and at the places she hits with
    tear = n.mul(n.step(n.add(n.noise(warp, 9.5, 3, .5), n.mul(near, .14)), .465, .68), n.lerp(n.step(small, .30, .62), .72, 1.0))
    late = n.math('MINIMUM', n.add(.16, n.mul(tear, .44)), .565)
    wear = n.math('MAXIMUM', n.sat(order), late)
    t = .92 - .46 * s['wear']
    chip = n.step(order, t, t + .012)
    prime = n.math('SUBTRACT', n.step(order, t - .085, t - .070), chip, clamp=True)
    rub = None
    if s['scrape']:                                                                       # one broad scuff per blow, straight and in the direction of the kick
        rub, cuts = _scrapes(n, pos, sep.outputs[0], sep.outputs[1], Z, s['scrape'])
        prime = n.math('MAXIMUM', prime, n.mul(cuts, .75))
        chip = n.math('MAXIMUM', chip, n.mul(cuts, n.step(small, .47, .55)))
    # scuffs of the boots: dry rubber streaks along the floor and up the shin
    if s['kick']:
        scuff = n.mul(n.math('MAXIMUM', _strokes(n, pos, 14.0, .050, .0015, 11, bias=((.5, .5, 1.0), (0, 0, .7)), share=.45), _strokes(n, pos, 22.0, .034, .0010, 13, bias=((.6, .6, 1.0), (0, 0, .5)), share=.5)), n.mul(foot, s['kick']))
    hair = n.math('MAXIMUM', _strokes(n, pos, 12.0, .060, .00040, 7, share=.7), _strokes(n, pos, 20.0, .040, .00034, 8, share=.7))
    whole = n.inv(n.math('MAXIMUM', chip, prime))
    hair = n.mul(hair, whole)
    occ = n.step(ao, .90, .22)
    cavity = n.sat(n.add(n.mul(occ, .85), n.mul(cave, .5)))
    dirt = n.sat(n.mul(n.mul(cavity, n.step(mid, .34, .66)), s['grime']))
    dirt = n.math('MAXIMUM', dirt, n.mul(groove, .86))
    col = s['color']
    lum = sum(c * w for c, w in zip(col, (.21, .72, .07)))
    c = n.mix(n.step(broad, .30, .72), tuple(x * .93 for x in col), col)
    pale = tuple(min(1, x * .70 + lum * .24 + .07) for x in col)
    c = n.mix(n.mul(rim, .16), c, pale)                                                                      # thin coat at the rim
    c = n.mix(n.mul(hair, .20), c, pale)
    if s['kick']:
        c = n.mix(n.mul(n.mul(scuff, whole), .55), c, (.030, .029, .030) if lum > .1 else (.24, .20, .21))
    if rub is not None:
        c = n.mix(n.mul(rub, .40), c, pale)
    c = n.mix(prime, c, s['primer'])
    c = n.mix(chip, c, n.mix(n.step(small, .35, .7), tuple(x * .55 for x in s['body']), s['body']))
    c = n.mix(n.mul(dirt, .84), c, (.032, .028, .028))
    level = n.add(Z, n.mul(n.math('SUBTRACT', n.noise(pos, 4.0, 2), .5), .22))
    du = n.mul(n.mul(n.step(level, .34, .0), n.step(mid, .34, .70)), s['dust'])
    c = n.mix(n.mul(du, .55), c, (.20, .175, .15))
    r = n.add(s['rough'] - .035, n.mul(n.step(n.noise(pos, 3.2, 3, .55), .30, .70), .07))                   # broad and quiet
    r = n.lerp(n.mul(n.step(n.noise(pos, 12.0, 3), .62, .74), .20), r, s['rough'] + .14)                      # handling
    r = n.lerp(n.mul(hair, .8), r, .50)
    if s['kick']:
        r = n.lerp(n.mul(scuff, .8), r, .62)
    if rub is not None:
        r = n.lerp(n.mul(rub, .85), r, .60)
    r = n.lerp(prime, r, .62)
    r = n.lerp(chip, r, .40)
    r = n.sat(n.lerp(n.math('MAXIMUM', dirt, du), r, .78))
    met = 1.0 if min(s['body']) < .5 else 0.0
    m = n.mul(n.mul(chip, met), n.inv(n.math('MAXIMUM', dirt, du)))
    h = n.add(n.mul(whole, .20), n.mul(n.inv(chip), .16))
    nrm = n.bump(n.add(h, n.mul(n.inv(hair), .012)), .0011, .9)
    nrm = n.bump(n.noise(pos, 210.0, 1.5, .5), .00010 * s['peel'], .45, nrm)                                   # orange peel
    n.finish(c, r, m, nrm, n.sat(wear), cavity, n.inv(chip))


def _lens(n, s):
    """Clean dark cover: no scratches, no dust."""
    n.surface()
    n.finish(s['color'], s['rough'], 0.0, None, 0.0, 0.0, 0.0)


MT._BUILD.update(echo_satin=_satin, echo_lens=_lens)

MAGENTA, WHITE = (.34, .012, .100), (.475, .48, .49)
WPRIM = (.16, .155, .15)
STEEL = (.40, .39, .38)
PALETTE.clear()
PALETTE.update(
    armor=satin(MAGENTA, .33, wear=.88, body=STEEL, scrape=[('y', 1, (.085, .985), (-.030, .885), .013), ('y', 1, (.045, .995), (-.055, .915), .008)]),
    armor_leg=satin(MAGENTA, .34, wear=.95, kick=.9, low=(.52, .02), body=STEEL, scrape=[('x', 1, (.075, .500), (.158, .425), .011), ('x', 1, (.165, .545), (.105, .455), .008)]),
    white=satin(WHITE, .54, wear=.72, body=(.21, .21, .22), primer=WPRIM, peel=2.6),
    white_leg=satin(WHITE, .54, wear=.76, kick=1.0, low=(.46, .0), body=(.17, .17, .18), primer=WPRIM, dust=.6, peel=2.6, scrape=[('x', 1, (.085, .372), (.150, .330), .009)]),
    guard=dict(kind='echo_strike', color=(.30, .298, .295), rough=.36),
    line=MT.solid((.022, .020, .019), .62, grime=.0, edge=0.0),
    armor2=satin((.040, .041, .047), .46, wear=.78, body=STEEL, primer=(.10, .10, .11), grime=.6),
    spring=satin((.74, .745, .75), .26, wear=.30, body=(.34, .33, .32), primer=(.28, .28, .29), grime=.6, dust=.2),
    frame=metal2((.095, .097, .105), .36, edge=.55, grime=.4, cast=.3, var=.6),
    cast=metal2((.28, .278, .28), .42, cast=.7, edge=.40, grime=.6, var=.6),
    dark=metal2((.050, .051, .056), .40, edge=.45, grime=.5, var=.7),
    steel=metal2((.52, .51, .50), .27, brushed=.35, edge=.3, grime=.5, var=.6),
    knuckle=metal2((.50, .49, .48), .30, edge=.5, grime=.5, var=.7),
    bolt=metal2((.46, .45, .44), .30, edge=.4, grime=.5),
    chrome='hard_chrome',
    visor=dict(kind='echo_lens', color=(.010, .011, .015), rough=.06),
    tag=satin((.78, .36, .012), .40, wear=.30, body=(.10, .10, .10), primer=(.5, .5, .5)),
    black=MT.solid((.012, .012, .013), .6, grime=.0, edge=0.0),
    core=MT.solid((.022, .0225, .026), .55, grain=.8, edge=.3, grime=.4),
    polymer=MT.solid((.032, .033, .038), .44, grain=.4, edge=.4, grime=.5),
    rubber=MT.solid((.021, .021, .023), .66, grain=.7, edge=.3, grime=.6),
    tread=MT.solid((.026, .026, .027), .74, grain=.9, edge=.8, grime=.3),
    cable=MT.solid((.055, .055, .060), .52, weave=1.0, edge=.3, grime=.5),
    copper=metal2((.62, .30, .18), .32, edge=.3, grime=.5),
    decal=satin((.020, .021, .025), .40, wear=.26, body=WHITE, primer=WHITE, dust=.2),
    decal2=satin((.62, .625, .635), .40, wear=.26, body=MAGENTA, primer=MAGENTA, dust=.2),
    torn=dict(kind='echo_torn', color=(.30, .30, .31)),
    light=MT.glow((.45, .80, 1.0), 2.0, .1),
    hot=MT.glow((1.0, .16, .02), 2.5),
)
