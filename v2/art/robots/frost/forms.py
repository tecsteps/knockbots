"""FROST: palette slots, folded sheet armour, quilted insulation, frost and ice.

His form language is a cold store's: flat enamelled doors in bare aluminium frames, laced white
insulation jackets, frosted pipe, and ice. The ice is made here too:
    floe()    a broken slab of ice, clear rim and white core, no two alike
    icicle()  grown downwards from a drip, with the ripples of slow freezing
    rime()    the lumpy white crust at the place where all of it starts

Every Geo can carry two more point sets that follow all transforms:
    border   outline of the plate it was cut as: enamel chips from there inwards
    src      cold spots (valves, plates, pipe ends): frost grows around them
make.py turns them into bake channels, paint.cc makes the surface from them.
"""
from base import *
import ice as ICE
from ice import Shard, Lump, mass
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


# ---------------------------------------------------------- folded armour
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

    def core(self, t, mat='dark', caps=(True, True)):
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


def slabof(w, h, t, r=.006, b=.0028, holes=()):
    """Plate w (X) by h (Y), t thick, centred, top at Z = t."""
    return bracket([(-w / 2, -h / 2, r), (w / 2, -h / 2, r), (w / 2, h / 2, r), (-w / 2, h / 2, r)], t, b, holes, r).xf(M((0, 0, t / 2)))


def tube(points, r, mat='pipe', sides=9, caps=True):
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

# -------------------------------------------------------------------- ice
def _clip(faces, n, d):
    """Convex polyhedron (list of vertex loops) cut by n.x <= d."""
    out, cap = [], []
    for f in faces:
        s = f @ n - d
        q = []
        for i in range(len(f)):
            j = (i + 1) % len(f)
            if s[i] <= 0:
                q.append(f[i])
            if (s[i] < 0) != (s[j] < 0) and s[i] != 0 and s[j] != 0:
                p = f[i] + (f[j] - f[i]) * (s[i] / (s[i] - s[j]))
                q.append(p), cap.append(p)
        if len(q) > 2:
            out.append(np.array(q))
    if len(cap) > 2:
        c = np.array(cap)
        m = c.mean(0)
        u = np.cross(n, [.31, .57, .76])
        u /= np.linalg.norm(u)
        v = np.cross(n, u)
        a = np.arctan2((c - m) @ v, (c - m) @ u)
        c = c[np.argsort(a)]
        keep = [i for i in range(len(c)) if np.linalg.norm(c[i] - c[i - 1]) > 1e-6]
        if len(keep) > 2:
            out.append(c[keep])
    return out


def _solid(N, D, box=1.0):
    b = box
    F = [np.array(q, float) * b for q in ([(1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1)], [(-1, 1, -1), (-1, -1, -1), (-1, -1, 1), (-1, 1, 1)], [(1, 1, -1), (-1, 1, -1), (-1, 1, 1), (1, 1, 1)],
                                          [(-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1)], [(-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)], [(-1, 1, -1), (1, 1, -1), (1, -1, -1), (-1, -1, -1)])]
    for n, d in zip(N, D):
        F = _clip(F, n, d)
    return F


def _weld(F, tol=2e-5):
    V = np.concatenate(F)
    k, first, inv = np.unique(np.round(V / tol).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    inv, out, i = inv.reshape(-1), [], 0
    for f in F:
        q = [int(x) for x in inv[i:i + len(f)]]
        i += len(f)
        q = [x for j, x in enumerate(q) if x != q[j - 1]]
        if len(set(q)) > 2:
            out.append(tuple(q))
    return V[first], out


def _smooth_noise(P, seed, f):
    """Cheap smooth field from a few plane waves, about -1..1."""
    r = np.random.default_rng(seed)
    s = 0
    for k in range(7):
        d = r.normal(size=3)
        d /= np.linalg.norm(d)
        s = s + np.sin(P @ d * f * r.uniform(.6, 1.7) + r.uniform(0, 6.28))
    return s / 3.4


def floe(h, w, t, seed=1, lean=0.0, chip=2, mat='ice', c=.0045):
    """Broken slab of ice: thickness t (X), width w (Y), growing h along +Z from its root at 0.
    A snapped top, one or two bites out of the sides, melted edges."""
    r = np.random.default_rng(seed)
    z = np.array([0, 0, 1.])
    N, D = [], []

    def cut(n, p):
        n = np.array(n, float)
        n /= np.linalg.norm(n)
        N.append(n), D.append(float(n @ np.array(p, float)))
    tp = r.uniform(.10, .20, 4)
    cut((1, 0, tp[0] * t / h * 2.2), (t / 2, 0, 0)), cut((-1, r.uniform(-.06, .06), tp[1] * t / h * 2.2), (-t / 2, 0, 0))
    cut((r.uniform(-.25, .25), 1, tp[2] * w / h * r.uniform(.6, 1.5)), (0, w / 2, 0)), cut((r.uniform(-.25, .25), -1, tp[3] * w / h * r.uniform(.6, 1.5)), (0, -w / 2, 0))
    a = r.uniform(.45, .95) * (1 if r.random() < .5 else -1)
    apex = np.array([0, r.uniform(-.18, .18) * w, h])
    cut((r.uniform(-.25, .25), a, 1), apex), cut((r.uniform(-.25, .25), -a * r.uniform(.5, 1.5), r.uniform(.5, 1.0)), apex)
    cut((1, r.uniform(-.3, .3), r.uniform(.35, .8)), apex + [t * .30, 0, -h * r.uniform(.02, .14)])
    cut((-1, r.uniform(-.3, .3), r.uniform(.35, .8)), apex + [-t * .30, 0, -h * r.uniform(.02, .14)])
    for _ in range(chip):                                                    # bites out of the long edges
        q, k = (1 if r.random() < .5 else -1), (1 if r.random() < .5 else -1)
        cut((q * r.uniform(.5, 1.1), k, r.uniform(-.15, .45)), (q * t / 2 * r.uniform(.45, .8), k * w / 2 * r.uniform(.62, .84), h * r.uniform(.35, .75)))
    cut((0, 0, -1), (0, 0, -.018))
    N0, D0 = np.array(N), np.array(D)
    b = max(h, w, t) * 1.5
    F = _solid(N0, D0, b)
    if Q.radial < 1:
        # one chamfer per sharp edge keeps the outline of the melted form
        V, f = _weld(F)
        nn = []
        for q in f:
            m = np.cross(V[q[1]] - V[q[0]], V[q[2]] - V[q[0]])
            nn.append(m / max(np.linalg.norm(m), 1e-12))
        ed = {}
        for i, q in enumerate(f):
            for x, y in zip(q, q[1:] + q[:1]):
                ed.setdefault((min(x, y), max(x, y)), []).append(i)
        for (x, y), e in ed.items():
            if len(e) == 2 and np.linalg.norm(V[x] - V[y]) > .022 and nn[e[0]] @ nn[e[1]] < .80 and V[x][2] + V[y][2] > -.02:
                m = nn[e[0]] + nn[e[1]]
                m /= np.linalg.norm(m)
                N.append(m), D.append(float(m @ V[x]) - c * (1.25 - (nn[e[0]] @ nn[e[1]] + 1) * .5))
        V, f = _weld(_solid(np.array(N), np.array(D), b), 4e-4)
        g = Geo(V, f, smooth=True)
        q = g.v[list(g.f[0])]
        if np.cross(q[1] - q[0], q[2] - q[0]) @ (q.mean(0) - g.v.mean(0)) < 0:
            g.f = [x[::-1] for x in g.f]
    else:
        n = 46
        ax = np.linspace(-1, 1, n)
        P_, F_ = [], []
        for k, s in ((0, 1), (0, -1), (1, 1), (1, -1), (2, 1), (2, -1)):
            u, v = np.meshgrid(ax, ax, indexing='ij')
            q = np.empty((n, n, 3))
            q[..., k], q[..., (k + 1) % 3], q[..., (k + 2) % 3] = s, u, v
            o = len(P_) * n * n
            I = np.arange(n * n).reshape(n, n) + o
            Z = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4)
            P_.append(q.reshape(-1, 3)), F_.append(Z if s > 0 else Z[:, ::-1])
        E = np.concatenate(P_)
        o = np.array([0, 0, h * .45])
        E = E * np.array([t, w, h]) * .5
        E /= np.linalg.norm(E, axis=1, keepdims=True)
        A, B = E @ N0.T, D0 - N0 @ o
        k = 1 / (c * .20)
        lo, hi = np.zeros(len(E)), np.full(len(E), b)
        for _ in range(34):
            m = (lo + hi) / 2
            x = (m[:, None] * A - B) * k
            top = x.max(1)
            s = top + np.log(np.exp(x - top[:, None]).sum(1))
            hi, lo = np.where(s > 0, m, hi), np.where(s > 0, lo, m)
        V = E * lo[:, None] + o
        y = _smooth_noise(V, seed, 150) * .00055 + _smooth_noise(V, seed + 9, 420) * .00022
        shell = np.sin(np.linalg.norm(V - apex - [t * .6, 0, .01], axis=1) * 900) * .00016 * np.clip(1 - (h - V[:, 2]) / (h * .4), 0, 1)     # conchoidal steps at the snapped end
        V = V + E * (y + shell)[:, None]
        _, first, inv = np.unique(np.round(V / 1e-6).astype(np.int64), axis=0, return_index=True, return_inverse=True)
        inv = inv.reshape(-1)
        g = Geo(V[first], [tuple(int(i) for i in q) for q in inv[np.concatenate(F_)]], smooth=True)
        g.f = [q for q in g.f if len(set(q)) == 4]
    if lean:
        g = g.xf(M(rot=(0, lean, 0)))
    g.edge = np.clip(g.v[:, 2] / h, 0, 1)                                       # 0 at the root, 1 at the tip
    g.src = np.array([[0, 0, 0.], [0, 0, h]])
    return Group([(g, mat, None)])


def icicle(L, r=.008, seed=1, mat='ice', bend=.06, sides=6):
    """Hangs along -Z from the origin: root flare, ripples about a centimetre apart, a drop at the tip."""
    rn = np.random.default_rng(seed)
    hi = Q.radial >= 1
    n = max(30, int(L / .0012)) if hi else max(4, int(L / .028) + 2)
    t = np.linspace(0, 1, n)
    R = r * ((1 - t) ** .72 * .90 + .10) + r * .9 * np.exp(-t * L / (r * .9))
    if hi:
        R = R * (1 + .075 * np.sin(t * L / .0088 * TAU + rn.uniform(0, 6)) * np.clip(t * 6, 0, 1) + .06 * np.sin(t * L * 190 + rn.uniform(0, 6)))
    a, b = rn.uniform(-1, 1, 2) * bend * L
    P_ = np.c_[a * t ** 2, b * t ** 2, .006 - t * (L + .006)]
    m = 28 if hi else sides
    g = sweep(P_, geo.ngon(m, 1.0), scale=R, up=(1, 0, 0))
    g.edge = np.clip(-g.v[:, 2] / L, 0, 1)
    g.src = np.array([[0, 0, 0.], [0, 0, -L]])
    return Group([(g, mat, None)])


def rime(rx, ry, rz, seed=1, mat='rime', cap=-.25, n=None):
    """Lumpy crust: an ellipsoid that swells unevenly, flat towards -Z. Cold spot in its middle."""
    hi = Q.radial >= 1
    m = n or (72 if hi else 9)
    k = m // 2
    th, ph = np.linspace(0, math.pi, k + 1), np.arange(m) * TAU / m
    E = np.array([(0, 0, 1.)] + [(math.sin(a) * math.cos(b), math.sin(a) * math.sin(b), math.cos(a)) for a in th[1:-1] for b in ph] + [(0, 0, -1.)])
    S_ = E * [rx, ry, rz]
    q = 1 + .15 * _smooth_noise(E, seed, 3.1) + .09 * _smooth_noise(E, seed + 3, 6.5)
    if hi:
        q = q + .045 * _smooth_noise(E, seed + 5, 15) + .022 * np.random.default_rng(seed).uniform(-1, 1, len(E))
    V = S_ * q[:, None]
    V[:, 2] = np.maximum(V[:, 2], cap * rz)
    f = [(0, 1 + j, 1 + (j + 1) % m) for j in range(m)]
    for i in range(k - 2):
        a, b = 1 + i * m, 1 + (i + 1) * m
        f += [(a + j, b + j, b + (j + 1) % m, a + (j + 1) % m) for j in range(m)]
    a, e = 1 + (k - 2) * m, len(E) - 1
    f += [(a + j, e, a + (j + 1) % m) for j in range(m)]
    g = Geo(V, f, smooth=True)
    g.src = np.array([[0, 0, 0.], [rx * .5, 0, 0], [-rx * .5, 0, 0], [0, ry * .5, 0], [0, -ry * .5, 0]])
    return Group([(g, mat, None)])


def fringe(pts, lens, r=.007, seed=1, sides=5):
    """Icicles in a row under an edge, from a to b; lens: their lengths."""
    rn, g = random.Random(seed), Group()
    a, b = Vector(pts[0]), Vector(pts[-1])
    n = len(lens)
    for i, L in enumerate(lens):
        p = a.lerp(b, (i + .5 + rn.uniform(-.22, .22)) / n)
        g.add(icicle(L, r * (.75 + .5 * L / max(lens)), seed * 31 + i, sides=sides), xf=M(p))
    return g


def cold(g, pts):
    """Marks cold spots on the first item of a Group."""
    a = np.asarray(pts, float).reshape(-1, 3)
    q = g.items[0][0]
    q.src = a if getattr(q, 'src', None) is None else np.concatenate([q.src, a])
    return g


def pipe(points, r=.011, mat='pipe', sides=12, frost=True, clamps=()):
    """Frosted line: bare steel tube whose length is a row of cold spots."""
    g = tube(points, r, mat, max(sides, 12) if frost else sides)
    if frost:
        c = curve(points, step=.03)
        cold(g, c)
    for t in clamps:
        c = curve(points, step=.004)
        i = int(t * (len(c) - 2))
        g.add(lathe([(r * .9, -.007), (r * 1.45, -.007, .001), (r * 1.45, .007, .001), (r * .9, .007)], 14), 'alu', xf=look(c[i], c[i + 1] - c[i]))
    return g


# ------------------------------------------------------------- insulation
def jacket(S, u0, u1, v0, v1, nu, nv, t=.012, lift=.0, puff=.0065, mat='quilt', r=.012, gap=.0):
    """Quilted insulation blanket: a grid of soft pockets between stitched seams, thin hem all round."""
    hi = Q.radial >= 1
    nu, nv, puff = round(nu * 1.0), round(nv * 1.0), puff * .42                 # a technical blanket: flat fields between stitched seams
    ku, kv = (14, 14) if hi else (1, 1)                                         # the game mesh is one calm cushion, the pockets sit in its normal map
    NU, NV = nu * ku, nv * kv
    U, W = np.linspace(0, 1, NU + 1), np.linspace(0, 1, NV + 1)
    g, w = np.meshgrid(U, W, indexing='ij')
    a, b = (g * nu) % 1, (w * nv) % 1
    a[-1], b[:, -1] = 0, 0
    pk = lambda x: (4 * x * (1 - x)) ** .50
    P_ = pk(a) * pk(b) if hi else np.full(g.shape, .60)
    span = np.array([np.linalg.norm(S.jac(.5 * (u0 + u1), .5 * (v0 + v1))[0]) * (u1 - u0), np.linalg.norm(S.jac(.5 * (u0 + u1), .5 * (v0 + v1))[1]) * (v1 - v0)])
    rimd = np.minimum(np.minimum(g, 1 - g) * span[0], np.minimum(w, 1 - w) * span[1])            # metres to the border
    e = rimd / .0045
    hem = np.clip(e, 0, 1) ** .5 if hi else np.ones(g.shape)                    # the coarse mesh stands at full height up to its rim, otherwise the backing shows through
    bind = np.exp(-((rimd - .0065) / .0040) ** 2) if hi else 0 * g                                    # sewn edge binding: a flat tape, thicker than the blanket
    h = lift + t * .80 * hem + puff * P_ * 1.4 * hem + (.0022 * bind if hi else 0)
    if hi:
        x = np.stack([g * nu, w * nv, 0 * g], -1).reshape(-1, 3)
        h = h + (_smooth_noise(x, nu * 7 + nv, 5.0).reshape(g.shape) * .0013 + _smooth_noise(x, nu + 3, 13.0).reshape(g.shape) * .0005) * P_ * hem
        st_ = np.minimum(np.minimum(a, 1 - a) * (u1 - u0), 9) * 0
        h = h - .0008 * ((a < .05) | (a > .95) | (b < .05) | (b > .95)) * hem + st_
    uu, vv = u0 + (u1 - u0) * g, v0 + (v1 - v0) * w
    if r:                                                                    # round the corners of the blanket a little
        k_ = .06
        du = np.clip(1 - np.minimum(w, 1 - w) / k_, 0, 1) ** 2 * .05 * (u1 - u0)
        uu = uu + np.where(g < .5, du, -du) * np.abs(g - .5) * 2
    V = S.point(uu.ravel(), vv.ravel(), h.ravel())
    I = np.arange((NU + 1) * (NV + 1)).reshape(NU + 1, NV + 1)
    F = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4)
    q = V[F].transpose(1, 0, 2)                                              # all faces vote: a single one at the hem may stand steep
    c = S.normal(.5 * (u0 + u1), .5 * (v0 + v1))
    if np.cross(q[2] - q[0], q[3] - q[1]).sum(0) @ np.asarray(c) < 0:
        F = F[:, ::-1]
    F = [tuple(int(x) for x in f) for f in F]
    # skirt: the edge turns down to the body
    rim = np.concatenate([I[0, :], I[1:, -1], I[-1, -2::-1], I[-2:0:-1, 0]])
    n0 = len(V)
    V2 = S.point(uu.ravel()[rim], vv.ravel()[rim], np.full(len(rim), lift - t * .7))
    m = len(rim)
    inn = {frozenset((f[i], f[(i + 1) % 4])): (f[i], f[(i + 1) % 4]) for f in F for i in range(4)}
    for i in range(m):
        j = (i + 1) % m
        x, y = inn.get(frozenset((int(rim[i]), int(rim[j]))), (int(rim[i]), int(rim[j])))
        ix, iy = (i, j) if x == int(rim[i]) else (j, i)
        F.append((y, x, n0 + ix, n0 + iy))
    o = Geo(np.concatenate([V, V2]), F, smooth=True)
    if hi:
        o.edge = np.concatenate([np.clip(1 - P_.ravel() * 2.2, 0, 1), np.ones(m)])
        # stitches: one point every 6 mm along each seam and along the binding, paint.cc draws a thread at each
        Q_ = []
        for ax, n_, L in ((0, nu, span[1]), (1, nv, span[0])):
            k = np.linspace(.02, .98, max(3, int(L / .0062)))
            for i in range(n_ + 1):
                c_ = np.clip(i / n_, .0115 / span[ax], 1 - .0115 / span[ax])
                Q_.append(np.c_[np.full(len(k), c_), k] if ax == 0 else np.c_[k, np.full(len(k), c_)])
        Q_ = np.concatenate(Q_)
        gu, gv = Q_[:, 0], Q_[:, 1]
        uq = u0 + (u1 - u0) * gu
        if r:
            du = np.clip(1 - np.minimum(gv, 1 - gv) / k_, 0, 1) ** 2 * .05 * (u1 - u0)
            uq = uq + np.where(gu < .5, du, -du) * np.abs(gu - .5) * 2
        o.border = S.point(uq, v0 + (v1 - v0) * gv, np.full(len(uq), lift + t * .8))
    return Group([(o, mat, None)])


def band(S, u, w=.022, t=.0035, lift=.016, v0=0., v1=1., mat='alu', buckle=None):
    """Clamp band round a jacket, w wide along the limb; buckle: v of its over-centre latch."""
    L = np.linalg.norm(S.jac(u, .5 * (v0 + v1))[0])
    d = w / 2 / L
    g = Group()
    g.add(sleeve(S, u - d, u + d, t, lift, .0012) if v1 - v0 >= 1 else plate(S, rect(u - d, u + d, v0, v1, .003), t, lift, .0012), mat)
    if buckle is not None:
        g.add(latch(S, u, buckle, lift + t, 90, .042, .020))
    return g


def put(r, part, mat, b, mod, xf=None):
    r.add(part, mat, b, mod, xf=xf)


def union(r, mat='cast', nut='steel'):
    """Pipe union seen along +Z: block, hexagon nut, collar. The pipe of radius r leaves at Z = 0 upwards."""
    g = Group()
    g.add(lathe([(0, -r * 1.9), (r * 2.1, -r * 1.9, r * .2), (r * 2.1, -r * .9, r * .3), (r * 1.5, -r * .7), (0, -r * .7)], 18), mat)
    g.add(prism(geo.ngon(6, r * 1.85), r * 1.1, r * .16), nut, xf=M((0, 0, -r * .75)))
    g.add(lathe([(0, r * .3), (r * 1.35, r * .3, r * .1), (r * 1.35, r * .9, r * .15), (r * .9, r * 1.0), (0, r * 1.0)], 16), nut)
    return g


def cutnumber(text, size):
    """Two stamped digits, centred, as flat strokes."""
    V, F, x = [], [], 0.0
    for ch in text:
        for st in base.GLYPH[ch]:
            p, f = base._strip(st, .16, .62, 1.0)
            n = len(V)
            V += [((a + x - .70) * size, (b_ - .5) * size, 0) for a, b_ in p]
            F += [tuple(i + n for i in q) for q in f]
        x += .80
    return Geo(V, F, smooth=False)


def lacing(S, u0, u1, va, vb, n, h=.010, mat='strap'):
    """Hooks along both edges of a jacket's opening and the cord between them, drawn tight."""
    g, p = Group(), []
    for i, u in enumerate(np.linspace(u0, u1, n)):
        for v, s in ((va, 1), (vb, -1)):
            F = S.frame(u, v, h)
            g.add(slab([(-.0050, -.0040), (.0050, -.0040), (.0050, .0040), (-.0050, .0040)], .0030, .0008), 'steel', xf=F)
            g.add(lathe([(0, 0), (.0030, 0), (.0030, .0045, .0005), (.0046, .0060, .0006), (0, .0066)], 8), 'steel', xf=F)
        a, b = Vector(S.point(u, va, h + .0045)), Vector(S.point(u, vb, h + .0045))
        p.append((a, b) if i % 2 else (b, a))
    for i in range(n - 1):
        for a, b in ((p[i][1], p[i + 1][0] if False else p[i + 1][1]), (p[i][0], p[i + 1][0])):
            g.add(sweep([a, b], geo.ngon(4 if Q.radial < 1 else 10, .0021)), mat)
    return g


def coldhose(points, r, bones):
    """Vacuum hose between two bones: corrugated steel under hoarfrost, sleeved ends, both ends seated in a union()."""
    p, q = Vector(points[0]), Vector(points[-1])
    c = curve(points, step=.004)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
    hi = Q.radial >= 1
    n = int(d[-1] / .0011) if hi else max(9, int(d[-1] / .020))
    c = np.c_[[np.interp(np.linspace(0, d[-1], n), d, c[:, i]) for i in range(3)]].T
    s = 1 + (.09 * np.sin(np.linspace(0, d[-1], n) / .0068 * TAU) if hi else 0 * np.arange(n))
    g = Group([(sweep(c, geo.ngon(30 if hi else 14, r), scale=s), 'pipe', None)])
    cold(g, curve(points, step=.03))
    for k, v in ((0, 1), (-1, -1)):
        t = Vector(c[v * 2 if v > 0 else -3]) - Vector(c[0 if v > 0 else -1])
        g.add(lathe([(r * .9, 0), (r * 1.28, 0, .001), (r * 1.28, r * 2.0, .001), (r * 1.05, r * 2.3), (r * .9, r * 2.3)], 14), 'steel', xf=look(Vector(c[k]), t))
    return P.flex(g, bones[0], bones[1], p, q)


def wheel(R=.045, w=.010, spokes=5, mat='red'):
    """Cast handwheel, axis Z, centred on its rim, stem towards -Z."""
    n = 20 if Q.radial < 1 else 72
    a = np.arange(n) * TAU / n
    k = 1 + .025 * np.cos(a * 10) if Q.radial >= 1 else np.ones(n)
    P_ = np.c_[np.cos(a) * R * k, np.sin(a) * R * k, 0 * a]
    g = Group([(sweep(P_, geo.ngon(7 if Q.radial < 1 else 20, w * .62), closed=True, caps=False), mat, None)])
    for i in range(spokes):
        x = i * TAU / spokes
        c, s = math.cos(x), math.sin(x)
        g.add(sweep([(c * R * .18, s * R * .18, -w * .35), (c * R * .60, s * R * .60, -w * .55), (c * R * .97, s * R * .97, 0)], [(-w * .28, -w * .42), (w * .28, -w * .42), (w * .28, w * .42), (-w * .28, w * .42)], scale=[1.25, 1.0, .9]), mat)
    g.add(lathe([(0, -w * 1.1), (R * .27, -w * 1.1, .002), (R * .27, w * .35, .002), (R * .16, w * .35), (R * .16, w * .9, .001), (0, w * .9)], 18), mat)
    g.add(P.bolt(R * .28, 'hex'), None, xf=M((0, 0, w * .85)))
    g.add(lathe([(0, -.050), (R * .13, -.050), (R * .13, 0), (0, 0)], 10), 'chrome')
    return g


def frame_strip(a, b, n, w=.016, t=.010, mat='alu'):
    """Extruded aluminium corner profile from a to b; n points out of the edge."""
    a, b, n = Vector(a), Vector(b), Vector(n).normalized()
    z = b - a
    x = (n - z.normalized() * n.dot(z.normalized())).normalized()
    p = [(-t, -w / 2, .002), (-t * .1, -w / 2, .003), (0, -w * .2, .003), (0, w * .2, .003), (-t * .1, w / 2, .003), (-t, w / 2, .002)]
    c = fillet([(q[0], q[1], q[2]) for q in p], closed=True) if Q.radial >= 1 else [q[:2] for q in p]
    F = look(a, z, x)
    L = z.length
    g = sweep([(0, 0, 0), (0, 0, .0015), (0, 0, L - .0015), (0, 0, L)], [(q[0], q[1]) for q in c], up=(1, 0, 0))
    # sweep's own section axes differ: build it directly
    V, m = [], len(c)
    for zz, k in ((0, .93), (.0018, 1), (L - .0018, 1), (L, .93)):
        V += [(-t / 2 + (q[0] + t / 2) * k, q[1] * k, zz) for q in c]
    f = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(3) for j in range(m)] + [tuple(range(m))[::-1], tuple(range(3 * m, 4 * m))]
    g = Geo(V, f, smooth=False)
    q = g.v[list(f[1])]
    if np.cross(q[1] - q[0], q[2] - q[0]) @ (q.mean(0) - g.v.mean(0)) < 0:
        g.f = [x_[::-1] for x_ in g.f]
    g.smooth = True
    if Q.radial >= 1:
        lng = np.linspace(0, 1, 2)
        g.border = np.concatenate([np.linspace(V[i], V[i + 3 * m], max(2, int(L / .008))) for i in range(m)])
        _ = lng
    return Group([(g.xf(F), mat, None)])


# ---------------------------------------------------------------- palette
# Flat values for quick previews. The order of KINDS is the material number paint.cc knows.
SPEC = dict(
    enamel=((.052, .170, .360), .34, 0), navy=((.012, .030, .066), .44, 0), quilt=((.470, .478, .465), .88, 0), alu=((.560, .580, .600), .44, 1),
    strike=((.500, .510, .520), .30, 1), steel=((.500, .500, .500), .28, 1), chrome=((.700, .710, .720), .10, 1), cast=((.200, .215, .235), .52, 1),
    frame=((.036, .042, .052), .50, 0), dark=((.020, .023, .028), .46, 0), rubber=((.016, .017, .019), .74, 0), pipe=((.520, .560, .600), .55, 1),
    ice=((.420, .620, .740), .09, 0), rime=((.700, .760, .800), .92, 0), slate=((.480, .560, .620), .70, 0), red=((.420, .030, .022), .36, 0),
    tag=((.620, .520, .200), .62, 0), black=((.008, .009, .011), .85, 0), torn=((.400, .400, .400), .42, 1), cable=((.030, .034, .042), .60, 0),
    copper=((.560, .270, .160), .34, 1), decal=((.700, .720, .720), .50, 0), bolt=((.360, .370, .390), .36, 1), strap=((.180, .190, .200), .85, 0),
    glassy=((.006, .008, .010), .07, 0), decalb=((.020, .045, .090), .55, 0))
KINDS = list(SPEC)
PAINTED = ('enamel', 'navy', 'red')
base.GLYPH.update({
    '3': [[(0, .84), (.2, 1), (.78, 1), (1, .84), (1, .64), (.80, .52), (.40, .52)], [(.80, .46), (1, .34), (1, .16), (.78, 0), (.2, 0), (0, .16)]],
    '8': [[(.40, 1), (.2, 1), (0, .84), (0, .64), (.2, .52), (.8, .52), (1, .64), (1, .84), (.8, 1), (.58, 1)], [(.2, .48), (0, .36), (0, .16), (.2, 0), (.8, 0), (1, .16), (1, .36), (.8, .48)]],
    '6': [[(1, .84), (.8, 1), (.2, 1), (0, .84), (0, .16), (.2, 0), (.40, 0)], [(.56, 0), (.8, 0), (1, .16), (1, .40), (.8, .54), (.2, .54)]],
    '9': [[(0, .16), (.2, 0), (.8, 0), (1, .16), (1, .84), (.8, 1), (.60, 1)], [(.44, 1), (.2, 1), (0, .84), (0, .60), (.2, .46), (.8, .46)]],
    'F': [[(.36, 1), (0, 1), (0, 0)], [(.5, 1), (1, 1)], [(.18, .5), (.85, .5)]]})


def _sketch(n, s):
    """Preview only: a node sketch of what paint.cc does properly."""
    pos, edge, cave, ao = n.surface()
    k = s['k']
    b, m, f = n.noise(pos, 5.0, 4, .6), n.noise(pos, 38.0, 6, .66), n.noise(pos, 210.0, 4, .6)
    rim = n.sat(n.attr('kb_edge', 'Fac'))
    c, ro, me = s['color'], s['rough'], float(s['metal'])
    h, hs = n.mul(m, .2), .0004
    nz = n.node('SeparateXYZ')
    n.put(nz.inputs[0], n.node('NewGeometry').outputs['Normal'])
    up = nz.outputs[2]
    if k in PAINTED:
        chip = n.step(n.add(n.add(n.mul(rim, .22), n.mul(edge, .20)), n.add(n.mul(b, .32), n.mul(m, .38))), .585, .60)
        c = n.mix(n.step(b, .35, .65), tuple(x * .90 for x in c), tuple(x * 1.08 for x in c))
        c = n.mix(chip, c, (.040, .046, .055))
        ro = n.lerp(m, s['rough'] - .03, s['rough'] + .10)
        ro = n.lerp(chip, ro, .5)
    elif k in ('alu', 'pipe', 'slate', 'cast'):
        fr = n.step(n.add(n.add(n.mul(b, .55), n.mul(f, .30)), n.mul(up, .10)), dict(alu=.52, pipe=.36, slate=.28, cast=.62)[k], dict(alu=.68, pipe=.50, slate=.42, cast=.74)[k])
        c = n.mix(fr, c, (.66, .73, .78))
        ro = n.lerp(fr, n.lerp(m, s['rough'] - .08, s['rough'] + .08), .92)
        me = n.mul(n.inv(fr), me)
        h, hs = n.add(n.mul(f, .6), n.mul(m, .4)), .0008
    elif k == 'quilt':
        c = n.mix(n.mul(n.step(ao, .75, .2), .7), c, (.22, .24, .26))
        c = n.mix(n.mul(rim, .35), c, (.30, .32, .33))
        h, hs = f, .0006
    elif k == 'ice':
        t = rim                                                              # 0 root, 1 tip
        crack = n.step(n.noise(pos, 26.0, 2, .5), .56, .60)
        snow = n.step(n.add(n.mul(n.inv(t), .75), n.mul(m, .5)), .62, .86)
        deep = n.mix(t, (.050, .190, .300), (.170, .420, .540))
        c = n.mix(n.mul(crack, .30), deep, (.50, .68, .78))
        c = n.mix(n.mul(edge, .55), c, (.55, .76, .85))
        c = n.mix(snow, c, (.62, .70, .75))
        ro = n.lerp(snow, .07, .62)
        h, hs = m, .0010
    elif k == 'rime':
        h, hs = n.add(n.mul(f, .7), n.mul(m, .3)), .0020
    if k not in ('ice', 'rime', 'quilt'):
        c = n.mix(n.mul(n.step(ao, .55, .1), .7), c, (.010, .012, .015))
    n.finish(c, ro, me, n.bump(h, hs, .9), 0.0, 0.0, 0.0)


MT._BUILD['frost_sketch'] = _sketch
PALETTE = {k: dict(kind='frost_sketch', k=k, color=c, rough=r, metal=m) for k, (c, r, m) in SPEC.items()}
PALETTE.update(light=MT.glow((.72, .90, 1.0), 3.0), light2=MT.glow((.55, .85, 1.0), .7), hot=MT.glow((1.0, .16, .02), 2.5), glass=MT.glass())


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


# ------------------------------------------------------------- placing on a loft
def uz(S, z, v=0.0, axis=2):
    """u at which the loft surface has rest height z (world lofts) - or any other axis."""
    u = np.linspace(0, 1, 401)
    p = S.point(u, np.full(401, v % 1.0))[:, axis]
    o = np.argsort(p)
    return float(np.interp(z, p[o], u[o]))


def ul(S, F, d, v=0.0):
    """u at the distance d down the limb with frame F."""
    f = np.array(F.inverted())
    u = np.linspace(0, 1, 401)
    p = S.point(u, np.full(401, v % 1.0))
    q = p @ f[2, :3] + f[2, 3]
    return float(np.interp(d, q, u))


def vat(S, u, v0, d):
    """v that lies d metres along the surface from v0 (towards larger v if d > 0)."""
    v = v0 + np.linspace(0, .5 if d > 0 else -.5, 600)
    p = S.point(np.full(600, u), v % 1.0)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    return float(np.interp(abs(d), s, v))


XZ = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))       # outline (x, z) standing in the XZ plane, thickness along Y
YZ = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))        # outline (y, z), thickness along X


def boxed(S, u0, u1, faces, corner=.020, t=.010, lift=.002, frame_mat='alu', skip=(), over=.0035):
    """The form he is made of: aluminium corner profiles standing slightly proud and an infill panel
    on each of the four sides. faces: {side 0..3: material or None}. Returns Group and the v borders."""
    g, um = Group(), (u0 + u1) / 2
    vc = [.125 + .25 * i for i in range(4)]
    e = []
    for i, v in enumerate(vc):
        a, b = vat(S, um, v, -corner), vat(S, um, v, corner)
        e.append((a, b))
        if i not in skip:
            with form(corner=2):
                g.add(plate(S, rect(u0, u1, a, b, .004), t + over, lift, .0030), frame_mat)
    for k in range(4):
        m = faces.get(k)
        if m:
            a, b = e[k - 1][1] - (1 if k == 0 else 0), e[k][0]
            g.add(plate(S, rect(u0, u1, a, b, .004), t, lift, .0022, .0022, groove=(.0085, .0022, .0012) if m in PAINTED else None), m)
    return g, e
