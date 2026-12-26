"""ANUBIS's own form language: long tapering plates with a flared cornice, a warm rubbed rim and one inlaid gold wire.

ring(), Form, spine(), line(), oval(), inner(), column()   smooth bodies and outlines (from HALO and RONIN)
lame()     plate; the shader paints rim and wire from the distance to the edge (kb_edge)
cornice()  the flared collar that ends every limb plate, as on a papyrus column
drum()     polished column drum of the waist
bronze(), enamel(), stone()   black bronze, lapis enamel, granite
"""
from forms import *
from kit.geo import Loft
from contextlib import contextmanager

N = 1024
LN = [3.4]                                               # points per key segment of an outline in the game mesh
_A = np.arange(N) * TAU / N


def _round(P, k):
    """Circular smoothing of a closed outline, k samples wide: no curvature jump at the axes."""
    k = int(round(k))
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


FINE = 1.6                                                                       # one knob for the triangle budget: larger is coarser


@contextmanager
def fine(turn, span, simple=False, points=3.4):
    """Game mesh: closer to the curve than the rest of the robot. simple: single chamfer rims."""
    turn, span = turn * FINE, span * FINE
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
RIM_ = .0058                                                               # width of the rim outside the inlaid wire, metres
LAME = dict(thickness=.0062, lift=.003, bevel=.0024, groove=(RIM_, .0026, .0010), gap=.0008)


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
        k.add(geo.lathe([(r * .92, 0), (r, r * .04), (r, c * .84), (r * .90, c), (r * .78, c), (f, c * .72)], 40, False), 'frame')
        z, h = c * .72, c * .62
        k.add(geo.lathe([(f, z), (f * .95, z + h * .55), (f * .60, z + h * .55), (f * .49, z + h * .30), (f * .42, z + h * .95), (0, z + h * .90)], 32, False), 'steel')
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


def hatch(S, o, h, mat='armor', screws=True, inset=.010):
    """Service lid let into a finished plate whose top lies h above S: a sheet that stands half a millimetre proud, with
    four fasteners. Bake source only; o runs u0, u1, v0, v1 as in rect()."""
    g = Group()
    if Q.radial >= 1:
        u0, u1, v0, v1 = o
        g.add(lame(S, rect(u0, u1, v0, v1, .010), lift=h - .0046, thickness=.0052, bevel=.0008, groove=(.0034, .0016, .0008), rim=True, back=None), mat)
        if screws:
            du, dv = abs(S.du((u0 + u1) / 2, (v0 + v1) / 2, inset)), abs(S.dv((u0 + u1) / 2, (v0 + v1) / 2, inset))
            g.add(pins(S, [(a, b) for a in (u0 + du, u1 - du) for b in (v0 + dv, v1 - dv)], h=h + .0006))
    return g


def pipe(pts, r, mat='steel', n=14, k=None):
    c = curve(pts, n if Q.radial >= 1 else max(3, n // 3))
    return Group([(sweep(c, ngon((k or 24) if Q.radial >= 1 else 8, r)), mat, None)])


def rod(a, b, r, mat, k=1.0, n=None):
    """Straight round bar between two points, both ends closed."""
    a, b = Vector(a), Vector(b)
    L = (b - a).length
    return Group([(geo.lathe([(0, 0), (r, 0), (r * k, L), (0, L)], n or (28 if Q.radial >= 1 else 8), False), mat, None)]).xf(look(a, b - a, (0, 1, 0)))


def flatbar(a, b, w, t, face, mat):
    """Strut: a flat bar from a to b, width w, thickness t, its broad side towards `face`."""
    a, b, f = Vector(a), Vector(b), Vector(face)
    L = (b - a).length
    X = look(a, b - a, f)                                                    # X: out of the broad side
    e = .0009 if Q.radial >= 1 else 0
    g = Geo([], [])
    s = [(-t / 2, -w / 2 + e), (-t / 2 + e, -w / 2), (t / 2 - e, -w / 2), (t / 2, -w / 2 + e), (t / 2, w / 2 - e), (t / 2 - e, w / 2), (-t / 2 + e, w / 2), (-t / 2, w / 2 - e)] if e else [(-t / 2, -w / 2), (t / 2, -w / 2), (t / 2, w / 2), (-t / 2, w / 2)]
    k = len(s)
    V = np.array([(x, y, z) for z in (0, L) for x, y in s])
    F = [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)] + [tuple(range(k - 1, -1, -1)), tuple(range(k, 2 * k))]
    return Group([(Geo(V, F).xf(X), mat, None)])


def slotram(S, u0, u1, v, r, h, dv, face):
    """What the load runs through, seen in the slot of a limb: a short ram with a bright rod, and a flat strut beside it.
    u0, u1: ends on the inner body S; v: angle; h: height of the ram over it; dv: how far beside it the strut lies, metres."""
    g = Group()
    P_ = lambda u, d=0.0, k=0.0: Vector(S.point(np.array(u), np.array(v + (S.dv(u, v, d) if d else 0)), np.array(h + k)))
    a, b = P_(u0, -dv), P_(u1, -dv)
    m = a.lerp(b, .60)
    g.add(rod(a, m, r, 'dark')), g.add(rod(m, m + (b - a).normalized() * r * 1.1, r * 1.22, 'gold')), g.add(rod(m, b, r * .52, 'chrome'))
    for q in (a, b):
        g.add(rod(q - (b - a).normalized() * r * .9, q + (b - a).normalized() * r * .9, r * 1.25, 'steel'))
    g.add(flatbar(P_(u0, dv), P_(u1, dv), r * 1.7, .0042, face, 'warm'))
    if Q.radial >= 1:
        for t in (.06, .94):
            c = P_(u0, dv).lerp(P_(u1, dv), t)
            g.add(lathe([(0, 0), (.0034, 0), (.0032, .0026, .0008), (0, .0028)], 20), 'gold', xf=look(c, face))
    return g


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




def cornice(F, z0, z1, f, k, m, l, out=.012, t=.0045, nf=2.2, nb=2.2, n=None):
    """Flared collar of a limb: torus, hollow, lip (cavetto). z0 is the lip, z1 the root; f, k, m, l: front, back, medial, lateral radius at the root."""
    hi = Q.radial >= 1
    q = np.linspace(0, 1, 13) if hi else np.array([0, .16, .5, 1.0])
    r = out * (1 - q) ** 2.4
    prof = [(z0 + (z1 - z0) * a, b) for a, b in zip(q, r)]
    prof = [(z0 + (z1 - z0) * .10, out - t - .002)] + [(z0, out - t * .6)] + prof + [(z1 + (z1 - z0) * .10, .0022), (z1 + (z1 - z0) * .22, .0030), (z1 + (z1 - z0) * .34, .0022), (z1 + (z1 - z0) * .40, -.003)]
    n = n or (112 if hi else 30)
    a = np.arange(n) * TAU / n
    V = []
    for z, d in prof:
        c, s = np.cos(a), np.sin(a)
        e = nb + (nf - nb) * (.5 + .5 * c)
        A, B = np.where(c >= 0, f, k) + d, np.where(s >= 0, m, l) + d
        rr = (np.abs(c / A) ** e + np.abs(s / B) ** e) ** (-1 / e)
        V.append(np.c_[rr * c, rr * s, np.full(n, z)])
    V = np.concatenate(V)
    F_ = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(prof) - 1) for j in range(n)]
    return oriented(Geo(V, F_), (0, 0, (z0 + z1) / 2)).xf(F)


def oriented(g, c):
    """Turn the faces outwards as seen from the axis point c (sum over all faces)."""
    a = sum(float(np.cross(g.v[f[1]] - g.v[f[0]], g.v[f[2]] - g.v[f[0]]) @ ((g.v[list(f)].mean(0) - np.array(c)) * (1, 1, 0))) for f in g.f)
    if a < 0:
        g.f = [q[::-1] for q in g.f]
    return g


def ovalband(rx, ry, prof, frame=None, x=0.0, y=0.0, n=None, nf=2.0):
    """Turned part with an oval plan: prof = [(d outwards from rx/ry, z[, fillet])]."""
    hi = Q.radial >= 1
    p = fillet(prof) if hi else np.array([q[:2] for q in prof])
    n = n or (128 if hi else 34)
    a = np.arange(n) * TAU / n
    V = np.concatenate([np.c_[(rx + d) * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** (2 / nf) + x, (ry + d) * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** (2 / nf) + y, np.full(n, z)] for d, z in p])
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(p) - 1) for j in range(n)]
    g = oriented(Geo(V, F), (x, y, 0))
    return g if frame is None else g.xf(frame)


def drum(rx, ry, z0, z1, c, bulge=.004, r=.010):
    """Column drum between z0 and z1 about the point c = (x, y): polished stone with rounded rims, closed above and below."""
    h = z1 - z0
    p = [(-rx * .55, z0), (-.012, z0), (-r * .3, z0 + r * .28), (0, z0 + r), (bulge, z0 + h / 2), (0, z1 - r), (-r * .3, z1 - r * .28), (-.012, z1), (-rx * .55, z1)]
    return ovalband(rx, ry, p, x=c[0], y=c[1])


# ------------------------------------------------------------------ materials
def bronze(color=(.150, .108, .076), rough=.34, wear=.35, rim=1.0, wire=1.0, sand=.5, dust=.35, cuts=(), warm=(.58, .355, .155), gold=(.80, .52, .20), metal=.82, hits=.5, cloud=1.0, brush=0.0, green=0.0):
    """Black bronze: a dark patina over warm metal. rim: 1 = the edge is rubbed down to the metal; wire: 1 = the engraved
    line is inlaid with gold; sand: how much of it sits in the recesses; cloud: depth of the patina; brush: 1 = drawn along the limb, no patina."""
    return dict(kind='anubis_bronze', color=color, rough=rough, wear=wear, rim=rim, wire=wire, sand=sand, dust=dust, cuts=cuts, warm=warm, gold=gold, metal=metal, hits=hits, cloud=cloud, brush=brush, green=green)


def enamel(color=(.020, .070, .300), rough=.17, rim=1.0, gold=(.80, .52, .20), sand=.4, dust=.3, wear=.3, flecks=1.0):
    """Lapis enamel in a gold cell: rim: 1 = gold border along every edge."""
    return dict(kind='anubis_enamel', color=color, rough=rough, rim=rim, gold=gold, sand=sand, dust=dust, wear=wear, flecks=flecks)


def stone(color=(.062, .058, .058), rough=.22):
    return dict(kind='anubis_stone', color=color, rough=rough)


SAND = (.40, .295, .175)


def _sand(n, pos, cavity, mid, Z, s):
    """Dry sand: lies in the recesses, and as dust from the feet up. Returns (mask, dust)."""
    grain = n.noise(pos, 900.0, 2, .7)
    low = n.step(Z, .75, .10)
    lie = n.mul(n.step(cavity, .52, .86), n.step(n.add(mid, n.mul(low, .10)), .44, .60))
    lie = n.sat(n.mul(lie, n.mul(s['sand'], n.lerp(low, .75, 1.5))))
    level = n.add(Z, n.mul(n.math('SUBTRACT', mid, .5), .030))                # walked up from the floor: a clear edge above the sole, no clouds on the shin
    du = n.mul(n.mul(n.step(level, .085, .012), n.step(mid, .20, .60)), s['dust'])
    return lie, du, grain


def _damage(n, pos, dist, groove, hits=.5):
    """Order in which the surface breaks in a fight. Solid metal does not peel: long cuts, bites out of the rim, then round dents and short nicks where blows land."""
    zone = n.step(n.noise(pos, 4.4, 2, .5), .36, .66)
    jit = n.noise(pos, 70.0, 4, .6, color=True)
    warp = _vec(n, 'ADD', pos, _scale(n, _vec(n, 'SUBTRACT', jit, (.5, .5, .5)), .010))
    slash = n.math('MAXIMUM', n.mul(_strokes(n, pos, 5.0, .170, .0019, 21, share=.55), n.lerp(zone, .40, .60)), n.mul(_strokes(n, pos, 9.0, .080, .0013, 22, share=.45), n.lerp(zone, .34, .56)))
    bite = n.mul(n.mul(n.step(dist, .0100, .0040), n.step(n.add(n.noise(pos, 52.0, 4, .6), n.mul(zone, .10)), .56, .60)), n.lerp(zone, .36, .60))
    d1, d2 = n.step(_cells(n, warp, 21.0, 9)[2], .150, .095), n.step(_cells(n, pos, 48.0, 4)[2], .17, .11)
    pick = n.step(n.noise(pos, 15.0, 1), .50, .56)
    flake = n.math('MAXIMUM', n.mul(n.mul(d1, pick), n.lerp(zone, .36, .74)), n.mul(n.mul(d2, n.step(n.noise(pos, 31.0, 1), .55, .61)), n.lerp(zone, .34, .70)))
    flake = n.math('MAXIMUM', flake, n.mul(_strokes(n, pos, 22.0, .030, .0011, 23, share=.35), n.lerp(zone, .30, .60)))
    return n.sat(n.mul(n.math('MAXIMUM', n.math('MAXIMUM', slash, bite), flake), n.inv(groove))), zone


def _bronze(n, s):
    pos, edge, cave, ao = n.surface()
    sep = n.node('SeparateXYZ')
    n.put(sep.inputs[0], pos)
    X, Y, Z = sep.outputs
    broad, mid, small = n.noise(pos, 3.2, 2.5), n.noise(pos, 40.0, 5, .62), n.noise(pos, 150.0, 3, .6)
    raw = n.attr('kb_edge', 'Fac')
    groove, lip = n.step(raw, -.72, -.90), n.step(raw, -.10, -.45)
    dist = n.mul(n.inv(n.sat(raw)), RIM)
    whole_edge = n.step(raw, .02, .05)                                        # 0 on parts without kb_edge
    col, warm = s['color'], s['warm']
    # patina: a little darker and bluer where it is never touched; drawn metal shows the strokes of the brush instead
    q = s['cloud']
    c = n.mix(n.step(broad, .32, .68), tuple(a * (1 - q * (1 - b)) for a, b in zip(col, (.78, .84, .94))), col)
    grain_ = n.noise(n.stretch(pos, (0, 0, 0), (300, 300, 5)), 1.0, 3, .65)
    fine_ = n.noise(n.stretch(pos, (0, 0, 0), (900, 900, 12)), 1.0, 2, .6)
    if s['brush']:
        c = n.mix(n.mul(n.step(grain_, .34, .70), .22 * s['brush']), c, tuple(a * .62 for a in col))
    # rubbed to the metal: at the rim, on convex edges, where a neighbour slides
    comb = n.step(n.noise(n.stretch(pos, (0, 0, 0), (420, 420, 16)), 1.0, 2, .6), .46, .72)
    hit = n.step(n.noise(pos, 5.5, 2, .5), .46, .64)
    near = n.mul(n.mul(n.step(n.add(dist, n.mul(n.math('SUBTRACT', mid, .5), .006)), .0062, .0022), whole_edge), n.inv(lip))
    conv = n.mul(n.step(n.add(edge, n.mul(n.math('SUBTRACT', mid, .5), .5)), .26, .66), n.inv(lip))
    slid = n.mul(n.mul(n.mul(n.step(dist, .030, .010), whole_edge), comb), .30)
    rub = n.sat(n.mul(n.math('MAXIMUM', n.math('MAXIMUM', near, conv), n.mul(slid, n.inv(lip))), s['rim']))
    hair = n.math('MAXIMUM', _strokes(n, pos, 12.0, .060, .00036, 7), _strokes(n, pos, 19.0, .040, .00032, 8))
    scr = n.mul(n.mul(_strokes(n, pos, 8.0, .070, .00080, 10, share=.4), hit), min(1, s['wear'] * 2))
    dent = n.mul(n.step(_cells(n, pos, 26.0, 5)[2], .24, .12), n.mul(n.step(n.noise(pos, 9.0, 1), .60, .68), min(1, s['wear'] * 1.6)))
    if s['cuts']:
        deep = _gashes(n, pos, X, s['cuts'])
    else:
        deep = 0.0
    bare = n.math('MAXIMUM', rub, n.math('MAXIMUM', n.mul(scr, .9), n.step(deep, .25, .6)))
    wc = n.mix(n.step(mid, .34, .68), tuple(x * .70 for x in warm), warm)
    c = n.mix(n.mul(hair, .22), c, tuple(x * .6 for x in warm))
    c = n.mix(n.mul(dent, .35), c, tuple(x * .55 for x in warm))
    c = n.mix(n.mul(bare, .92), c, wc)
    wire = n.mul(groove, s['wire'])
    c = n.mix(groove, c, (.012, .010, .008))
    c = n.mix(wire, c, s['gold'])
    occ = n.step(ao, .90, .24)
    cavity = n.sat(n.mul(n.add(n.mul(occ, .85), n.mul(cave, .55)), n.inv(wire)))
    c = n.mix(n.mul(cavity, .60), c, (.016, .012, .009))
    if s.get('green'):                                                        # verdigris: water stood in the joints and ran down from them; dry, blue green, dead matt
        run = n.noise(n.stretch(pos, (0, 0, 0), (75, 75, 5)), 1.0, 3, .6)
        ver = n.mul(n.step(n.add(n.mul(cavity, .62), n.mul(n.step(run, .50, .74), .34)), .44, .80), n.step(n.add(mid, n.mul(n.noise(pos, 6.0, 2), .45)), .56, .78))
        ver = n.sat(n.mul(n.mul(ver, n.inv(n.math('MAXIMUM', bare, groove))), s['green']))
        c = n.mix(n.mul(ver, .80), c, n.mix(n.step(small, .3, .7), (.040, .120, .098), (.105, .255, .205)))
    else:
        ver = 0.0
    lie, du, grain = _sand(n, pos, cavity, mid, Z, s)
    sc = n.mix(n.step(grain, .3, .7), tuple(x * .62 for x in SAND), SAND)
    c = n.mix(n.mul(lie, .85), c, sc)
    c = n.mix(n.mul(du, .42), c, tuple(x * .7 for x in SAND))
    r = n.add(s['rough'] - .03 * q, n.mul(n.step(n.noise(pos, 5.0, 2, .5), .28, .74), .07 * q))
    if s['brush']:                                                            # strokes along the limb, polished where he strikes: toes, knee, ridge of the shin
        r = n.add(r, n.mul(n.math('SUBTRACT', n.add(n.mul(grain_, .6), n.mul(fine_, .4)), .5), .42 * s['brush']))
        r = n.math('MAXIMUM', r, .27)
    r = n.lerp(n.mul(hair, .6), r, .46)
    r = n.lerp(bare, r, n.add(.25, n.mul(small, .14)))
    r = n.lerp(wire, r, .30)
    r = n.sat(n.lerp(n.math('MAXIMUM', lie, n.mul(du, .6)), r, .86))
    m = n.lerp(n.math('MAXIMUM', bare, wire), s['metal'], 1.0)
    if s.get('green'):
        r, m = n.lerp(ver, r, .84), n.mul(m, n.inv(ver))
    m = n.sat(n.mul(m, n.inv(n.math('MAXIMUM', lie, n.mul(du, .7)))))
    h = n.add(n.mul(n.inv(n.math('MAXIMUM', scr, n.mul(hair, .15))), .10), n.mul(n.inv(dent), .55))
    if s['cuts']:
        h = n.add(h, n.mul(n.inv(deep), .5))
    nrm = n.bump(h, .0014, 1.0)
    if q >= .5 and not s['brush']:                                            # planished: every blow of the hammer left a shallow facet
        nrm = n.bump(n.step(_cells(n, pos, 62.0, 12)[2], .05, .62), .00042 * q, .55, nrm)
    nrm = n.bump(n.noise(pos, 13.0, 2), .00045 * max(.15, q), .5, nrm)                       # cast and scraped by hand: long soft waves
    nrm = n.bump(n.noise(pos, 420.0, 2, .6), .00012, .5, nrm)
    wear, zone = _damage(n, pos, dist, groove)
    n.finish(c, r, m, nrm, n.math('MAXIMUM', wear, n.mul(rub, .3)), n.math('MAXIMUM', cavity, n.mul(zone, .6)), n.inv(n.mul(wire, .8)))


def _enamel(n, s):
    pos, edge, cave, ao = n.surface()
    sep = n.node('SeparateXYZ')
    n.put(sep.inputs[0], pos)
    X, Y, Z = sep.outputs
    broad, mid, small = n.noise(pos, 6.0, 3), n.noise(pos, 40.0, 5, .62), n.noise(pos, 160.0, 3, .6)
    raw = n.attr('kb_edge', 'Fac')
    groove, lip = n.step(raw, -.72, -.90), n.step(raw, -.10, -.45)
    dist = n.mul(n.inv(n.sat(raw)), RIM)
    gold = n.mul(n.mul(n.step(dist, RIM_ + .0010, RIM_ + .0002), n.inv(lip)), s['rim'])
    col = s['color']
    c = n.mix(n.step(broad, .30, .70), tuple(x * .55 for x in col), col)
    c = n.mix(n.mul(n.step(n.noise(pos, 26.0, 4, .7), .54, .72), .45), c, (col[0] * 2.2 + .02, col[1] * 1.9 + .02, col[2] * 1.35 + .02))        # veins of lighter lapis
    fl = n.mul(n.mul(n.step(_cells(n, pos, 190.0, 3)[2], .20, .13), n.step(n.noise(pos, 24.0, 2), .54, .62)), s['flecks'])
    c = n.mix(n.mul(fl, .9), c, s['gold'])
    hit = n.step(n.noise(pos, 5.5, 2, .5), .50, .66)
    wear, zone = _damage(n, pos, dist, groove)
    away = n.step(dist, RIM_ + .0050, RIM_ + .0065) if s['rim'] else 1.0       # the border of the cell stays a clean line
    chip = n.mul(n.mul(n.mul(n.step(_cells(n, pos, 34.0, 6)[2], .13, .10), n.step(n.noise(pos, 9.0, 1), .66, .69)), min(1, s['wear'] * 2)), away)
    c = n.mix(chip, c, (.34, .20, .095))
    g = s['gold']
    gc = n.mix(n.step(mid, .34, .66), tuple(x * .66 for x in g), g)
    c = n.mix(gold, c, gc)
    c = n.mix(n.mul(groove, .9), c, (.012, .010, .008))
    hair = n.math('MAXIMUM', _strokes(n, pos, 13.0, .050, .00034, 7), _strokes(n, pos, 19.0, .040, .00030, 8))
    c = n.mix(n.mul(hair, .15), c, (.20, .26, .42))
    occ = n.step(ao, .90, .24)
    cavity = n.sat(n.add(n.mul(occ, .85), n.mul(cave, .55)))
    c = n.mix(n.mul(cavity, .55), c, (.012, .012, .014))
    lie, du, grain = _sand(n, pos, cavity, mid, Z, s)
    c = n.mix(n.mul(lie, .85), c, SAND)
    c = n.mix(n.mul(du, .40), c, tuple(x * .7 for x in SAND))
    r = n.add(s['rough'] - .02, n.mul(n.step(n.noise(pos, 6.0, 3), .3, .7), .10))
    r = n.lerp(hair, r, .40)
    r = n.lerp(gold, r, n.add(.25, n.mul(small, .14)))
    r = n.lerp(chip, r, .42)
    r = n.sat(n.lerp(n.math('MAXIMUM', lie, n.mul(du, .6)), r, .86))
    m = n.sat(n.mul(n.math('MAXIMUM', gold, n.math('MAXIMUM', chip, fl)), n.inv(n.math('MAXIMUM', lie, du))))
    nrm = n.bump(n.add(n.mul(n.inv(chip), .14), n.mul(n.noise(pos, 22.0, 2), .10)), .0012, .9)
    n.finish(c, r, m, nrm, n.mul(wear, away), n.math('MAXIMUM', cavity, n.mul(zone, .6)), n.mul(n.inv(chip), n.inv(n.mul(gold, .4))))


def _stone(n, s):
    """Polished granite: feldspar, black mica, a few pale crystals; ground bright rings where the bearing runs."""
    pos, edge, cave, ao = n.surface()
    warp = _vec(n, 'ADD', pos, _scale(n, _vec(n, 'SUBTRACT', n.noise(pos, 120.0, 3, .6, color=True), (.5, .5, .5)), .006))
    col = s['color']
    k1, k2 = n.noise(warp, 105.0, 1), n.noise(warp, 230.0, 1)
    c = n.mix(n.step(k1, .40, .60), tuple(x * .55 for x in col), col)
    c = n.mix(n.step(k2, .60, .64), c, tuple(min(1, x * q) for x, q in zip(col, (1.9, 1.7, 1.55))))
    c = n.mix(n.step(k2, .40, .36), c, (.022, .021, .022))
    c = n.mix(n.mul(n.step(n.noise(warp, 60.0, 2), .60, .66), .35), c, (.13, .095, .075))
    occ = n.sat(n.add(n.mul(n.step(ao, .90, .24), .85), n.mul(cave, .5)))
    c = n.mix(n.mul(occ, .6), c, (.02, .017, .014))
    c = n.mix(n.mul(edge, .30), c, (.40, .37, .34))
    chip = n.mul(n.step(edge, .30, .60), n.step(n.noise(pos, 60.0, 4, .7), .60, .64))
    r = n.add(s['rough'] - .06, n.mul(n.step(k2, .36, .64), .16))
    r = n.lerp(n.math('MAXIMUM', chip, occ), r, .75)
    wear = n.sat(n.mul(n.noise(pos, 30.0, 4, .7), n.step(n.noise(pos, 6.0, 2), .4, .6)))
    n.finish(c, r, 0.0, n.bump(n.inv(chip), .0016, .9), n.mul(wear, .4), occ, 0.0)


from forms import _strokes, _shards, _vec, _scale, _gashes, _cells                       # noqa: E402
from kit.geo import RIM                                                           # noqa: E402

MT._BUILD.update(anubis_bronze=_bronze, anubis_enamel=_enamel, anubis_stone=_stone)

BLACK, WARM, GOLD, LAPIS = (.050, .046, .045), (.215, .130, .062), (.640, .388, .130), (.017, .058, .265)
CUTS = [((1, .100, 1.500), (1, .010, 1.370), .0014), ((1, .165, .470), (1, .100, .320), .0013), ((1, -.150, .800), (1, -.095, .660), .0012), ((-1, -.13, 1.50), (-1, -.05, 1.38), .0013)]
PALETTE.clear()
PALETTE.update(
    armor=bronze(BLACK, .37, cuts=CUTS, metal=.84, green=.9, wear=.45, sand=.7),                                     # black bronze: trunk, thigh, upper arm
    armor2=bronze(tuple(x * .66 for x in BLACK), .56, wire=.0, cuts=CUTS, metal=.70, green=1.0),   # the darker plate below another one
    warm=bronze(WARM, .42, wire=0.0, rim=.8, metal=.95, cloud=.5, green=.9),                      # aged bronze: middle value between black and gold
    golden=bronze(GOLD, .41, wear=.45, rim=.55, warm=(.95, .70, .34), wire=0.0, metal=1.0, sand=.8, cloud=.0, brush=1.0, dust=.25),   # wide gold plates
    lapis=enamel(LAPIS, .15),
    lapis2=enamel(tuple(x * .8 for x in LAPIS), .24, rim=0.0),               # field without a rim
    stone=stone(),
    gold=metal2(GOLD, .31, edge=.25, grime=.55, var=.45),
    frame=metal2((.110, .104, .098), .40, edge=.55, grime=.45, cast=.4, var=.7),
    iron=metal2((.090, .080, .072), .42, edge=.70, grime=.4, cast=.5, var=.8),
    cast=metal2((.215, .175, .135), .46, cast=.8, edge=.40, grime=.6, var=.7),
    dark=metal2((.062, .056, .052), .44, edge=.5, grime=.5, var=.8),
    steel=metal2((.44, .41, .375), .28, brushed=.4, edge=.35, grime=.55, var=.6),
    ball=metal2((.66, .43, .19), .17, edge=0, grime=.35, var=.3),
    bolt=metal2((.50, .34, .17), .32, edge=.4, grime=.5),
    chrome='hard_chrome',
    copper=metal2((.86, .42, .27), .30, grime=.4),
    black=MT.solid((.012, .012, .013), .6, grime=.0, edge=0.0),
    burnt=MT.solid((.012, .010, .010), .85, grime=.0, edge=0.0),
    rubber=MT.solid((.022, .022, .023), .66, grain=.7, edge=.3, grime=.6),
    cable=MT.solid((.080, .060, .040), .55, weave=1.0, edge=.3, grime=.5),
    leather=MT.solid((.050, .030, .018), .55, grain=1.0, edge=.6, grime=.5),
    decal=MT.solid((.74, .52, .24), .40, grime=.3, edge=0),
    torn=dict(kind='anubis_torn', color=(.26, .21, .16)),
    light=MT.glow((.12, .95, .80), 2.4, .1),
    hot=MT.glow((1.0, .16, .02), 2.5),
)
