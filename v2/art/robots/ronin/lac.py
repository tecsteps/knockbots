"""RONIN's own form language: bent, laminated sheets with one ridge, a flared lower edge and a gold rim.

ring(), Form, line(), oval(), cut(), inner()   smooth bodies and outlines (from HALO)
lame()    lacquered plate; its gold rim is painted by the shader from the distance to the edge (kb_edge)
column()  Form plus the function z -> u, so that parts are addressed in metres
lacing()  braided cords that hold one lame to the next
urushi()  lacquer in layers: red over black over iron
steelblade() polished steel with a temper line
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



# ------------------------------------------------------------------- lames
RIM_ = .0062                                                               # width of the gold rim, metres
LAME = dict(thickness=.0056, lift=.003, bevel=.0022, groove=(RIM_, .0022, .0013), gap=.0008)


def lame(S, o, rim=True, **k):
    """Lacquered sheet. rim: engraved line that parts the gold rim from the lacquer."""
    q = {**LAME, **k}
    if not rim:
        q['groove'] = None
    if hasattr(S, 'pad'):
        a, b = S.pad
        o = [(a + (b - a) * p[0], *p[1:]) for p in o]
    with form(groove=False):
        return plate(S, o, **q)


def column(rows, frame=None, pad=0.0, **k):
    """rows: [(z, ring keywords)]. Returns (Form, uz) with uz(z) -> u. pad: metres added at both ends, for plates that
    run from u = 0 to 1 (normals at the very end of a loft are poor); lame() and lacing() then count u without the pad."""
    if pad:
        (a, p), (b, q) = rows[0], rows[1]
        (c, r), (d, w) = rows[-2], rows[-1]
        go = lambda p, q, t: {n: (p[n] + (p[n] - q[n]) * t if n not in ('nf', 'nb') else p[n]) for n in p}
        ta, tb = pad / abs(b - a), pad / abs(d - c)
        rows = [(a - (b - a) * ta, go(p, q, ta)), *rows, (d + (d - c) * tb, go(w, r, tb))]
    R = [ring(z, **q) for z, q in rows]
    f = Form(R, frame, **k)
    zs = [z for z, _ in rows]
    up = zs[-1] > zs[0]
    if pad:
        f.pad = (float(f.t[1]), float(f.t[-2]))
    return f, (lambda z: float(np.interp(z, zs if up else zs[::-1], f.t if up else f.t[::-1])))


def cords(S, u, q, L, w, h, drop, low, dome=.0027, cross=.0, k=0):
    """One braided cord over the joint: rises out of an eyelet, lies over the edge of the upper lame and goes down through
    an eyelet in the lower one. cross: metres it wanders sideways; k: 1 = the cord on top where two cross."""
    hi = Q.radial >= 1
    n, m = (40, 9) if hi else (6, 4)
    t = np.linspace(0, 1, n) if hi else np.array([0, .13, .40, .62, .87, 1.0])
    st = lambda x, a, b: (lambda y: y * y * (3 - 2 * y))(np.clip((x - a) / (b - a), 0, 1))
    U = u + S.du(u, q, 1.0) * (t - .5) * L * low
    V = q + S.dv(u, q, 1.0) * cross * (t - .5)
    H = h - drop * st(t, .46, .74) + k * dome * .62 * np.exp(-((t - .5) / .20) ** 2) - (.0046 * (1 - st(t, 0, .13) * st(1 - t, 0, .13)))
    P_, U_ = S.point(U, V, 0.0) + S.normal(U, V) * H[:, None], S.normal(U, V)
    T = np.gradient(P_, axis=0)
    T -= U_ * (T * U_).sum(1, keepdims=True)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    X = np.cross(T, U_)
    f = np.linspace(0, math.pi, m) if hi else np.array([0, .30, .70, 1.0]) * math.pi
    braid = 1 + (.10 * np.abs(np.sin(t * L / .0042 * math.pi))[:, None] - .05 if hi else 0 * t[:, None])
    G_ = P_[:, None] + X[:, None] * (np.cos(f)[None] * w / 2 * braid)[..., None] + U_[:, None] * ((np.sin(f)[None] ** .8 * dome - .0013) * braid)[..., None]
    F = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(n - 1) for j in range(m - 1)]
    g = Geo(G_.reshape(-1, 3), F)
    a = g.f[(m - 1) * (n // 2) + (m - 1) // 2]
    if np.cross(g.v[a[1]] - g.v[a[0]], g.v[a[2]] - g.v[a[1]]) @ U_[n // 2] < 0:
        g.f = [x[::-1] for x in g.f]
    ends = [(float(U[i]), float(V[i]), float(H[i]) + .0046) for i in ((3, -4) if hi else (1, -2))]
    return g, ends


def lacing(S, uvs, w=.0074, L=.030, h=.0088, mat='cord', pair_=.017, lo=True, low=1, drop=.0052):
    """Cross lacing over the joint between two lames: two domed cords, each through an eyelet at both ends.
    h: top of the upper lame, drop: how much deeper the lower one lies, low: +1 if u grows towards the lower lame."""
    g = Group()
    if hasattr(S, 'pad'):
        uvs = [(S.pad[0] + (S.pad[1] - S.pad[0]) * u, v) for u, v in uvs]
    L *= 1.22
    for u, v in uvs:
        for s in (-1, 1):
            c, ends = cords(S, u, v, L, w, h - .0005, drop, low, cross=s * pair_, k=s > 0)
            g.add(c, mat)
            if Q.radial >= 1:
                for a, b, z in ends:
                    f = S.frame(a, b, z - .0006)
                    g.add(lathe([(.0024, -.002), (.0047, -.002), (.0046, .0005, .0004), (.0035, .0010, .0004), (.0028, .0004), (.0024, -.002)], 24), 'gold', xf=f)
                    g.add(lathe([(0, .0002), (.0030, .0002), (.0030, -.001), (0, -.001)], 16), 'black', xf=f)
    return g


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


def gear(r, teeth, w=.0070, mat='wheel', spokes=5):
    """Clockwork wheel on the plane z = 0, axis +Z: teeth, raised rim, sunk web with holes, a steel shaft in the middle."""
    hi = Q.radial >= 1
    p = TAU / teeth
    ts = [(-.27, .84), (-.17, 1.0), (.17, 1.0), (.27, .84)]
    a = np.array([(i + t) * p for i in range(teeth) for t, _ in ts])
    k = np.array([q for _ in range(teeth) for _, q in ts])
    n = len(a)
    rows = [(k * r, 0.), (k * r, w)] if not hi else [(k * r, 0.), (k * r, w - .0008), (k * r - .0007, w)]
    rows += [(np.full(n, r * .70), w)] if hi else []
    V = np.concatenate([np.c_[q * np.cos(a), q * np.sin(a), np.full(n, z)] for q, z in rows])
    m = n * (len(rows) - 1)
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(rows) - 1) for j in range(n)] + ([] if hi else [tuple(range(m, m + n))])
    g = Group([(Geo(V, F), mat, None)])
    if hi:                                                                        # the sunk web apart, with fewer corners than the teeth
        g.add(lathe([(0, w + .0006), (r * .31, w + .0006), (r * .34, w - .0022), (r * .705, w - .0022), (r * .705, w)][::-1], 24), mat)
        for i in range(spokes):
            t = TAU * (i + .5) / spokes
            g.add(lathe([(0, .0002), (r * .125, .0002), (r * .135, -.001)], 12), 'black', xf=M((r * .505 * math.cos(t), r * .505 * math.sin(t), w - .0021)))
    s = max(.0045, r * .20)
    if hi:                                                                        # reaches the game as a normal
        g.add(lathe([(0, w - .001), (s, w - .001), (s, w + .0030, .0006), (0, w + .0030)], 14 if hi else 8), 'steel')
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


# -------------------------------------------------------------------- lacquer
def urushi(color, rough=.17, wear=.30, rim=1.0, grime=.4, dust=.35, cuts=(), mud=0.0, hits=.5, gold=(.62, .40, .155), breaks=(), rub=1.0, foil=0.0, worn=(), grease=()):
    """Lacquer in layers: colour coat, black coat, iron. rim: 1 = gold rim along every edge.
    cuts: clean sword cuts [(point, point, half width)], seen from the front (x > 0) or the back.
    breaks: [(point, radius)] corners that splinter down to the iron late in a fight. rub: how dull edges and sliding faces are.
    worn: [(point, radius, how much)] where something rubs or strikes again and again: there the coat is through to the black and the iron.
    grease: [(point, radius)] what the joint above throws out: dark, wet, running down.
    foil: the red is laid over metal foil, so that it throws red light back, not white: it stays red with a magenta sign behind it."""
    return dict(kind='ronin_lacquer', color=color, rough=rough, wear=wear, rim=rim, grime=grime, dust=dust, cuts=cuts, mud=mud, hits=hits, gold=gold, breaks=breaks, rub=rub, foil=foil, worn=worn, grease=grease)


def _urushi(n, s):
    pos, edge, cave, ao = n.surface()
    sep = n.node('SeparateXYZ')
    n.put(sep.inputs[0], pos)
    X, Y, Z = sep.outputs
    broad, mid, small = n.noise(pos, 3.6, 2.5), n.noise(pos, 44.0, 5, .62), n.noise(pos, 150.0, 3, .6)
    raw = n.attr('kb_edge', 'Fac')
    groove, lip = n.step(raw, -.72, -.90), n.step(raw, -.10, -.45)
    dist = n.mul(n.inv(n.sat(raw)), RIM)                                      # metres to the edge of the plate
    gold = n.mul(n.mul(n.step(dist, RIM_ + .0004, RIM_ - .0002), n.inv(lip)), s['rim'])
    jit = n.noise(pos, 70.0, 4, .6, color=True)
    warp = _vec(n, 'ADD', pos, _scale(n, _vec(n, 'SUBTRACT', jit, (.5, .5, .5)), .010))
    hit = n.step(n.noise(pos, 5.5, 2, .5), .50, .66)
    near = n.sat(n.math('MAXIMUM', n.math('POWER', n.sat(raw), 1.6), n.mul(edge, n.inv(lip))))
    order = n.add(n.mul(near, n.lerp(hit, .22, .86)), n.add(n.mul(n.math('SUBTRACT', mid, .5), .74), n.mul(n.math('SUBTRACT', small, .5), .30)))
    order = n.add(order, n.mul(_shards(n, warp, 70.0, n.mul(n.mul(hit, n.lerp(near, .15, 1.0)), .34 * s['hits'] * 2), 1, .14, .56), .52))
    def spot(p, rad, src):
        d = n.node('VectorMath', operation='DISTANCE'); n.put(d.inputs[0], src); n.put(d.inputs[1], p)
        return n.step(n.math('DIVIDE', d.outputs['Value'], rad), 1.0, .25)
    for p, rad, much in s['worn']:
        order = n.add(order, n.mul(n.mul(spot(p, rad, warp), n.lerp(near, .92, 1.8)), n.mul(much, n.add(.55, n.mul(mid, .8)))))      # from the rim inwards, hardly in the middle of a plate
    wear = n.sat(order)
    t = .90 - .50 * s['wear']
    chip = n.step(order, t, t + .012)                                         # down to the iron
    black = n.math('SUBTRACT', n.step(order, t - .150, t - .135), chip, clamp=True)            # the black undercoat shows first
    if s['cuts']:
        deep = _gashes(n, pos, X, s['cuts'])
        black = n.math('MAXIMUM', black, n.step(deep, .02, .25))
        chip = n.math('MAXIMUM', chip, n.step(deep, .40, .62))
        black = n.math('SUBTRACT', black, chip, clamp=True)
    whole = n.inv(n.math('MAXIMUM', chip, black))
    hair = n.mul(n.math('MAXIMUM', _strokes(n, pos, 11.0, .060, .00034, 7), _strokes(n, pos, 17.0, .040, .00030, 8)), whole)
    scr = n.mul(n.mul(_strokes(n, pos, 10.0, .055, .00060, 10, share=.35), hit), whole)
    occ = n.step(ao, .90, .22)
    cavity = n.sat(n.add(n.mul(occ, .85), n.mul(cave, .55)))
    dirt = n.sat(n.mul(n.mul(cavity, n.step(mid, .32, .64)), s['grime']))
    dirt = n.math('MAXIMUM', dirt, n.mul(groove, .95))
    col = s['color']
    c = n.mix(n.step(broad, .30, .72), tuple(x * .56 for x in col), col)       # coat pools: deeper and lighter fields, hand wide
    c = n.mix(n.mul(hair, .22), c, tuple(min(1, x * 1.5 + .03) for x in col))
    c = n.mix(n.mul(scr, .6), c, tuple(min(1, x * 1.3 + .05) for x in col))
    g = s['gold']
    gc = n.mix(n.step(mid, .36, .66), tuple(x * .62 for x in g), g)
    gc = n.mix(n.mul(n.step(n.add(small, n.mul(hit, .25)), .62, .78), .75), gc, (.045, .036, .028))        # rubbed gilding
    c = n.mix(gold, c, gc)
    c = n.mix(black, c, (.014, .012, .012))
    c = n.mix(chip, c, n.mix(n.step(small, .35, .7), (.20, .19, .18), (.40, .385, .36)))
    c = n.mix(n.mul(dirt, .88), c, (.018, .014, .012))
    oil = None
    for p, rad in s['grease']:
        q = n.mul(spot(p, rad, warp), n.step(n.add(n.noise(n.stretch(pos, (0, 0, 0), (95, 95, 13)), 1.0, 3, .6), n.mul(n.math('SUBTRACT', mid, .5), .25)), .44, .56))
        oil = q if oil is None else n.math('MAXIMUM', oil, q)
    if oil is not None:
        c = n.mix(n.mul(oil, .86), c, (.013, .0095, .007))
    level = n.add(Z, n.mul(n.math('SUBTRACT', broad, .5), .10))
    drops = n.step(_cells(n, pos, 120.0, 3)[2], .20, .13)                          # dried splashes of wet ground, dense at the foot, none above the knee
    du = n.math('MAXIMUM', n.mul(n.step(level, .20, .03), .45), n.mul(n.mul(drops, n.step(n.noise(pos, 60.0, 1), .50, .56)), n.step(level, .46, .10)))
    du = n.mul(du, s['dust'])
    c = n.mix(n.mul(du, .55), c, (.17, .14, .105))
    r = n.add(s['rough'] - .035, n.mul(n.step(n.noise(pos, 4.2, 3, .55), .30, .72), .10))
    r = n.lerp(n.mul(n.step(n.noise(pos, 12.0, 3), .60, .74), .20), r, .38)
    r = n.lerp(n.mul(hair, .6), r, .42)
    r = n.lerp(scr, r, .46)
    # gloss lives in the middle of a plate. Towards its edges, where hands, cords and the next lame touch it, it is rubbed dull;
    # up and down strokes show where one lame slides on the other
    rimz = n.mul(n.step(n.add(dist, n.mul(n.math('SUBTRACT', broad, .5), .018)), .030, .009), n.inv(gold))
    comb = n.step(n.noise(n.stretch(pos, (0, 0, 0), (420, 420, 14)), 1.0, 2, .6), .50, .70)
    slid = n.mul(n.mul(n.step(dist, .024, .010), comb), n.inv(gold))
    low = n.step(n.add(Z, n.mul(n.math('SUBTRACT', broad, .5), .12)), .34, .16)      # feet and lower shins: walked dull
    r = n.add(r, n.mul(n.mul(n.add(n.mul(rimz, .15), n.add(n.mul(slid, .10), n.mul(low, .16))), s['rub']), whole))
    c = n.mix(n.mul(n.mul(slid, whole), .10 * s['rub']), c, tuple(min(1, x * 1.35 + .012) for x in col))
    r = n.lerp(gold, r, n.add(.27, n.mul(small, .16)))
    r = n.lerp(black, r, .40)
    r = n.lerp(chip, r, n.add(.30, n.mul(small, .22)))
    if oil is not None:
        r = n.lerp(oil, r, .20)
    r = n.sat(n.lerp(n.math('MAXIMUM', dirt, n.mul(du, .45)), r, .70))
    m = n.math('MAXIMUM', n.mul(gold, n.mul(n.inv(black), .95)), chip)
    m = n.math('MAXIMUM', m, n.mul(n.mul(whole, n.inv(gold)), s['foil']))
    m = n.sat(n.mul(m, n.inv(n.math('MAXIMUM', dirt, du))))
    if oil is not None:
        m = n.mul(m, n.inv(n.mul(oil, .9)))
    h = n.add(n.mul(n.inv(chip), .15), n.mul(n.inv(n.math('MAXIMUM', chip, black)), .12))
    if s['cuts']:
        h = n.add(h, n.mul(n.inv(deep), .5))
    nrm = n.bump(h, .0013, 1.0)
    nrm = n.bump(n.noise(pos, 9.0, 1.5), .00030, .45, nrm)                     # brushed coats: long, faint waves
    # damage of the fight, in the order it comes: long cuts of blades, bites out of the rim, then the coat flakes off beside them
    zone = n.step(n.noise(pos, 4.4, 2, .5), .36, .66)
    slash = n.math('MAXIMUM', n.mul(_strokes(n, pos, 5.0, .170, .0019, 21, share=.55), n.lerp(zone, .40, .60)), n.mul(_strokes(n, pos, 9.0, .080, .0013, 22, share=.45), n.lerp(zone, .34, .56)))
    bite = n.mul(n.mul(n.step(dist, .0100, .0040), n.step(n.add(n.noise(pos, 52.0, 4, .6), n.mul(zone, .10)), .56, .60)), n.lerp(zone, .36, .60))
    flake = n.mul(n.step(n.add(n.noise(warp, 27.0, 3, .62), n.mul(n.math('SUBTRACT', zone, .5), .22)), .635, .665), n.lerp(n.noise(pos, 7.0, 1), .24, .62))
    wear = n.sat(n.mul(n.math('MAXIMUM', n.math('MAXIMUM', slash, bite), n.math('MAXIMUM', flake, n.mul(wear, .8))), n.inv(groove)))
    soot = n.math('MAXIMUM', cavity, n.mul(zone, .75))
    for p, rad in s['breaks']:                                                 # the corner is gone: nothing left of coat and gilding but iron and char
        d = n.node('VectorMath', operation='DISTANCE'); n.put(d.inputs[0], warp); n.put(d.inputs[1], p)
        q = n.math('DIVIDE', d.outputs['Value'], rad)
        jag = n.add(q, n.mul(n.math('SUBTRACT', n.noise(pos, 60.0, 4, .7), .5), .9))
        wear = n.math('MAXIMUM', wear, n.mul(n.step(jag, 1.02, .92), .80))
        soot = n.math('MAXIMUM', soot, n.mul(n.step(q, 2.1, .9), n.add(.35, n.mul(mid, .6))))
    n.finish(c, r, m, nrm, wear, soot, n.mul(n.inv(chip), n.inv(n.mul(gold, .2))))


def _blade(n, s):
    """Polished steel. kb_edge: 1 at the cutting edge, 0 at the back. The temper line runs in waves."""
    pos, edge, cave, ao = n.surface()
    e = n.attr('kb_edge', 'Fac')
    wob = n.add(n.mul(n.math('SUBTRACT', n.noise(pos, 26.0, 2, .5), .5), .34), n.mul(n.math('SUBTRACT', n.noise(pos, 90.0, 2), .5), .10))
    ha = n.step(n.add(e, wob), .60, .66)                                       # hardened edge: milky
    line_ = n.mul(n.step(n.add(e, wob), .56, .61), n.inv(n.step(n.add(e, wob), .63, .72)))
    grain = n.noise(n.stretch(pos, (.4, .2, .1), (30, 30, 260)), 1.0, 3, .6)
    c = n.mix(n.step(grain, .35, .65), (.40, .405, .42), (.50, .505, .52))
    c = n.mix(ha, c, (.72, .73, .74))
    c = n.mix(n.mul(line_, .7), c, (.90, .90, .90))
    cut = _strokes(n, pos, 26.0, .020, .00040, 24)
    r = n.lerp(ha, n.add(.10, n.mul(grain, .06)), .24)
    r = n.lerp(cut, r, .40)
    nick = n.mul(n.step(e, .93, .99), n.step(n.noise(pos, 130.0, 2), .60, .66))
    c = n.mix(nick, c, (.30, .29, .28))
    n.finish(c, r, 1.0, n.bump(n.inv(cut), .0002, .6), 0.0, 0.0, 0.0)


def _rope(n, s):
    """Twisted straw rope; the strands are geometry in the bake source, fibres come from here."""
    pos, edge, cave, ao = n.surface()
    f = n.noise(n.stretch(pos, (.5, .7, .2), (420, 420, 60)), 1.0, 3, .65)
    mid = n.noise(pos, 40.0, 4, .6)
    occ = n.sat(n.add(n.mul(n.step(ao, .92, .30), .8), n.mul(cave, .8)))
    col = s['color']
    c = n.mix(n.step(f, .32, .68), tuple(x * .50 for x in col), col)
    c = n.mix(n.mul(n.step(mid, .5, .72), .5), c, tuple(x * .55 for x in col))
    c = n.mix(n.mul(occ, .85), c, tuple(x * .10 for x in col))
    n.finish(c, .86, 0.0, n.bump(f, .0012, .9), n.sat(n.mul(edge, .4)), occ, 0.0)


def _singed(n, s):
    """The scarf's cloth, torn: kb_edge 0 = sound cloth, 1 = the burnt edge."""
    pos, edge, cave, ao = n.surface()
    e = n.add(n.attr('kb_edge', 'Fac'), n.mul(n.math('SUBTRACT', n.noise(pos, 48.0, 4, .65), .5), .55))
    f = n.noise(n.stretch(pos, (.2, .1, .4), (900, 900, 260)), 1.0, 2, .6)
    col = s['color']
    c = n.mix(n.step(f, .3, .7), tuple(x * .62 for x in col), col)
    c = n.mix(n.step(e, .30, .62), c, (.105, .062, .032))
    c = n.mix(n.step(e, .50, .80), c, (.012, .010, .010))
    n.finish(c, .90, 0.0, n.bump(f, .0008, .8), 0.0, n.step(e, .3, .8), 0.0)


from forms import _strokes, _shards, _vec, _scale, _gashes, _cells                       # noqa: E402
from kit.geo import RIM                                                           # noqa: E402

MT._BUILD.update(ronin_singed=_singed, ronin_lacquer=_urushi, ronin_blade=_blade, ronin_rope=_rope)

RED, INK, GOLD, BONE = (.235, .0085, .0085), (.020, .019, .021), (.66, .43, .17), (.50, .43, .325)
# old sword cuts, rest space: (point, point, half width); x > 0 = seen from the front
CUTS = [((1, .112, 1.548), (1, -.060, 1.318), .0017), ((1, .150, 1.500), (1, .020, 1.330), .0011), ((-1, -.13, 1.50), (-1, -.05, 1.36), .0013),
        ((1, .160, .470), (1, .085, .300), .0014), ((1, -.150, .395), (1, -.105, .250), .0011), ((1, -.090, .800), (1, .020, .930), .0012)]
BREAKS = [((.112, .238, .845), .050), ((-.098, .470, 1.385), .044), ((.155, -.064, .848), .036)]      # skirt left in front, last shoulder lame behind, front panel
# Wear with a cause, rest space of the left side (the right limbs carry the same picture)
WORN = [((.082, .108, .488), .058, .66), ((.090, .118, .440), .050, .60), ((.170, .130, .040), .080, .60),      # he kneels: caps, ridge of the greave, toes
        ((.045, .455, 1.245), .050, .52), ((.045, .565, 1.062), .042, .52),      # forearm: elbow edge, cuff at the pin of the blade, where he lays it on the knee
        ((.110, .125, 1.420), .055, .52), ((.110, -.125, 1.420), .055, .52), ((.120, .100, 1.300), .045, .45),    # chest: the arms swing past it
        ((.060, .215, .860), .055, .50), ((.140, .040, .890), .060, .45),                                            # skirt: the hand on the rail, the knees
        ((.210, -.130, 1.870), .080, .62), ((.030, .265, 1.870), .060, .50)]                                         # brim: where two fingers pull it down
GREASE = [((.055, .165, .470), .070), ((.045, .435, 1.255), .055), ((.030, .300, 1.400), .070)]                    # under knee, elbow and shoulder
PALETTE.clear()
PALETTE.update(
    armor=urushi(RED, .19, foil=.60, wear=.68, hits=.9, cuts=CUTS, worn=WORN, grease=GREASE),
    armor_leg=urushi(RED, .22, foil=.75, wear=.70, hits=.95, dust=.8, grime=.5, cuts=CUTS, worn=WORN, grease=GREASE),
    armor_out=urushi(RED, .42, foil=.75, wear=.68, hits=.9, dust=.6, grime=.45, cuts=CUTS, worn=WORN, breaks=BREAKS, rub=.8),      # outer faces that lie flat in the light from behind: hat, skirt, foot straps, shoulder lames
    armor2=urushi(INK, .22, wear=.68, hits=.9, cuts=CUTS, worn=WORN),
    menpo=urushi(RED, .24, foil=.70, wear=.68, hits=.9, grime=.5),
    ink=urushi((.030, .028, .031), .26, wear=.34, rim=0.0),
    mask=metal2((.265, .250, .235), .40, edge=.6, grime=.5, cast=.35, var=.7),
    gold=metal2(GOLD, .24, edge=.2, grime=.45, var=.4),
    brass=metal2((.56, .37, .145), .33, edge=.55, grime=.75, var=.8),
    wheel=metal2((.250, .165, .075), .40, edge=.50, grime=1.0, var=.9),      # old brass in oil: it belongs under the strips, not on show
    frame=metal2((.215, .213, .218), .36, edge=.55, grime=.45, cast=.4, var=.7),
    iron=metal2((.115, .112, .115), .38, edge=.70, grime=.4, cast=.5, var=.8),
    cast=metal2((.34, .33, .32), .44, cast=.8, edge=.40, grime=.6, var=.7),
    dark=metal2((.075, .074, .079), .42, edge=.5, grime=.5, var=.8),
    steel=metal2((.46, .45, .435), .28, brushed=.4, edge=.35, grime=.55, var=.6),
    bolt=metal2((.40, .37, .32), .32, edge=.4, grime=.5),
    chrome='hard_chrome',
    copper=metal2((.86, .42, .27), .30, grime=.4),
    blade=dict(kind='ronin_blade', color=(.6, .6, .62), rough=.12),
    visor=MT.solid((.006, .006, .007), .10, grime=.1, edge=0),
    black=MT.solid((.012, .012, .013), .6, grime=.0, edge=0.0),
    burnt=MT.solid((.012, .010, .010), .85, grime=.0, edge=0.0),
    rubber=MT.solid((.022, .022, .023), .66, grain=.7, edge=.3, grime=.6),
    cable=MT.solid((.080, .070, .058), .55, weave=1.0, edge=.3, grime=.5),
    cord=MT.solid(BONE, .74, weave=1.0, edge=.2, grime=.7),
    cloth=MT.solid((.52, .455, .35), .86, weave=1.0, edge=.15, grime=.5, sheen=.3),
    singed=dict(kind='ronin_singed', color=(.52, .455, .35), rough=.9),
    cloth2=MT.solid((.22, .012, .012), .84, weave=1.0, edge=.15, grime=.5, sheen=.3),
    rope=dict(kind='ronin_rope', color=(.52, .37, .185), rough=.86),
    leather=MT.solid((.055, .026, .014), .50, grain=1.0, edge=.7, grime=.5),
    decal=MT.solid((.62, .53, .36), .45, grime=.3, edge=0),
    torn=dict(kind='ronin_torn', color=(.24, .235, .23)),
    light=MT.glow((1.0, .56, .13), 2.4, .1),
    hot=MT.glow((1.0, .16, .02), 2.5),
)
