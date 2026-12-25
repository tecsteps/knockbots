"""Geometry core: plain vertex/face data, no scene access.

Geo    one mesh with one material-agnostic surface
Group  list of (Geo, material, bone) produced by composite builders
Loft   smooth or faceted body defined by cross sections, addressed by (u, v)
plate  armour plate cut from a Loft: real thickness, rounded edges, grooves,
       recesses and holes
"""
import math
import numpy as np
from mathutils import Matrix, Vector, geometry
from .quality import Q, segs

LAT, MED, FRONT, BACK = 0.75, 0.25, 0.0, 0.5   # v on a LEFT-side limb loft


def M(loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0):
    """Transform from location (m), XYZ Euler rotation (degrees) and scale."""
    m = Matrix.Translation(loc)
    for a, ax in zip(rot, 'XYZ'):
        if a:
            m = m @ Matrix.Rotation(math.radians(a), 4, ax)
    return m @ Matrix.Scale(scale, 4) if scale != 1 else m


def look(origin, z, x=(1, 0, 0)):
    """Frame at origin with local Z along z and local X as close to x as possible."""
    z = Vector(z).normalized()
    x = Vector(x)
    if abs(x.normalized().dot(z)) > .98:
        x = Vector((0, 0, 1)) if abs(z.z) < .9 else Vector((0, 1, 0))
    y = z.cross(x).normalized()
    x = y.cross(z)
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = Vector(origin)
    return m


class Geo:
    def __init__(self, verts=(), faces=(), smooth=True):
        self.v = np.asarray(verts, float).reshape(-1, 3)
        self.f = list(faces)
        self.smooth = smooth
        self.edge = None        # optional 0..1 closeness to a plate edge, drives paint wear

    def copy(self):
        return self.xf(Matrix.Identity(4))

    def xf(self, m):
        a = np.array(m)
        g = Geo(self.v @ a[:3, :3].T + a[:3, 3], self.f, self.smooth)
        g.edge = self.edge
        if np.linalg.det(a[:3, :3]) < 0:
            g.f = [tuple(reversed(f)) for f in g.f]
        return g

    def __add__(self, o):
        n = len(self.v)
        g = Geo(np.vstack([self.v, o.v]), self.f + [tuple(i + n for i in f) for f in o.f], self.smooth)
        if self.edge is not None or o.edge is not None:
            g.edge = np.concatenate([np.zeros(len(q.v)) if q.edge is None else q.edge for q in (self, o)])
        return g

    @property
    def tris(self):
        return sum(len(f) - 2 for f in self.f)


class Group:
    """Composite part. Items carry a material key and an optional bone; bone
    None means "whatever bone the caller mounts the group on"."""

    def __init__(self, items=()):
        self.items = list(items)

    def add(self, part, mat=None, bone=None, xf=None):
        for g, m, b in (part.items if isinstance(part, Group) else [(part, None, None)]):
            if len(g.v):
                self.items.append((g.xf(xf) if xf is not None else g, m or mat, b or bone))
        return self

    def xf(self, m):
        return Group([(g.xf(m), a, b) for g, a, b in self.items])

    def remat(self, table):
        return Group([(g, table.get(m, m), b) for g, m, b in self.items])


# ---------------------------------------------------------------- 2D profiles
def fillet(points, closed=False, seg=None):
    """Round a 2D polyline. points: (x, y) or (x, y, radius)."""
    seg = seg or Q.bevel_seg
    n, out = len(points), []
    P = [np.array(p[:2], float) for p in points]
    for i, p in enumerate(points):
        r = p[2] if len(p) > 2 else 0
        if r <= 0 or (not closed and i in (0, n - 1)):
            out.append(P[i])
            continue
        a, b = P[i - 1] - P[i], P[(i + 1) % n] - P[i]
        la, lb = np.linalg.norm(a), np.linalg.norm(b)
        if la < 1e-9 or lb < 1e-9:
            out.append(P[i])
            continue
        a, b = a / la, b / lb
        ang = math.acos(max(-1, min(1, a @ b)))
        if ang > math.pi - .02 or ang < .02:
            out.append(P[i])
            continue
        t = min(r / math.tan(ang / 2), la * .49, lb * .49)
        rr = t * math.tan(ang / 2)
        c = P[i] + (a + b) / np.linalg.norm(a + b) * rr / math.sin(ang / 2)
        s, e = P[i] + a * t - c, P[i] + b * t - c
        a0 = math.atan2(s[1], s[0])
        d = (math.atan2(e[1], e[0]) - a0 + math.pi) % (2 * math.pi) - math.pi
        for k in range(seg + 1):
            q = a0 + d * k / seg
            out.append(c + rr * np.array([math.cos(q), math.sin(q)]))
    return np.array(out)


def _support(p, closed=False):
    """Add support points on long profile runs so bevel shading and the baked
    curvature attribute stay next to the edge instead of smearing over the run."""
    if Q.radial < 1:
        return p
    out, n = [p[0]], len(p)
    L = np.linalg.norm(np.diff(p, axis=0), axis=1)
    for i in range(n - 1):
        near = min([x for x in (L[i - 1] if i else 0, L[i + 1] if i + 2 < n else 0) if x > 0] or [L[i]])
        d = min(max(near * 1.5, .0008), L[i] * .3)
        if L[i] > .004 and d < L[i] * .3:
            u = (p[i + 1] - p[i]) / L[i]
            out += [p[i] + u * d, p[i + 1] - u * d]
        out.append(p[i + 1])
    return np.array(out)


def lathe(profile, seg=None, rounded=True, arc=1.0):
    """Revolve (radius, z[, fillet]) points about Z. Profile runs so that the
    outside is on the right-hand side when walking it (bottom centre, out, up,
    back to the axis). arc < 1 leaves an open turn."""
    p = _support(fillet(profile)) if rounded else np.array([q[:2] for q in profile], float)
    n = seg or segs(max(q[0] for q in profile), 10)
    full = arc >= 1
    cols = n if full else n + 1
    ang = np.arange(cols) * 2 * math.pi * arc / n
    verts, idx = [], []
    for r, z in p:
        if r < 1e-6:
            idx.append([len(verts)] * cols)
            verts.append((0, 0, z))
        else:
            idx.append(list(range(len(verts), len(verts) + cols)))
            verts += [(r * math.cos(a), r * math.sin(a), z) for a in ang]
    faces = []
    for a, b in zip(idx, idx[1:]):
        for k in range(n):
            k2 = (k + 1) % cols
            f = [a[k], a[k2], b[k2], b[k]]
            f = [x for i, x in enumerate(f) if x != f[i - 1]]
            if len(f) > 2:
                faces.append(tuple(f))
    return Geo(verts, faces)


def rings(rows, seg=48):
    """Stack of closed outlines about Z. Row: (radius, z) where radius is a number
    or a function of the angle array (radians). Radius 0 closes the surface.
    Same direction rule as lathe. Use it for hex heads, knurls, gears."""
    a = np.arange(seg) * 2 * math.pi / seg
    V, F, idx = [], [], []
    for r, z in rows:
        base = sum(map(len, V))
        if not callable(r) and r < 1e-7:
            V.append(np.array([[0, 0, z]]))
            idx.append([base] * seg)
        else:
            q = r(a) if callable(r) else np.full(seg, float(r))
            V.append(np.c_[q * np.cos(a), q * np.sin(a), np.full(seg, z)])
            idx.append(list(range(base, base + seg)))
    for p, q in zip(idx, idx[1:]):
        for k in range(seg):
            j = (k + 1) % seg
            f = [p[k], p[j], q[j], q[k]]
            f = [x for i, x in enumerate(f) if x != f[i - 1]]
            if len(f) > 2:
                F.append(tuple(f))
    return Geo(np.concatenate(V), F)


def hexr(apothem, sides=6):
    """Radius function of a regular polygon, for rings()."""
    s = 2 * math.pi / sides
    return lambda a: apothem / np.cos((a + s / 2) % s - s / 2)


def prism(points, h, bevel=0.001):
    """Extrude a convex 2D outline from z=0 to h with a rounded top edge."""
    P = np.array(points, float)
    c = P.mean(0)
    R = np.linalg.norm(P - c, axis=1).mean()
    rows = [(1, 0.)] + [(1 - bevel / R * (1 - math.cos(t)), h - bevel + bevel * math.sin(t))
                        for t in np.linspace(0, math.pi / 2, Q.bevel_seg + 1)]
    n = len(P)
    V = np.concatenate([np.c_[c + (P - c) * k, np.full(n, z)] for k, z in rows])
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j)
         for i in range(len(rows) - 1) for j in range(n)]
    m = n * (len(rows) - 1)
    return Geo(V, F + [tuple(range(m, m + n)), tuple(reversed(range(n)))])


def ngon(n, r, rot=0):
    return [(r * math.cos(2 * math.pi * (i + rot) / n), r * math.sin(2 * math.pi * (i + rot) / n)) for i in range(n)]


def sweep(points, section, closed=False, up=(0, 0, 1), scale=None, caps=True):
    """Sweep a closed 2D section (list of (x, y)) along 3D points with minimal
    twist. scale: optional per-point multiplier."""
    P = np.asarray(points, float)
    n = len(P)
    T = np.roll(P, -1, 0) - np.roll(P, 1, 0) if closed else np.gradient(P, axis=0)
    T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-12)
    ref = np.array(up, float)
    if abs(ref @ T[0]) > .95:
        ref = np.array([1., 0, 0]) if abs(T[0][0]) < .9 else np.array([0, 1., 0])
    x = np.cross(ref, T[0])
    x /= np.linalg.norm(x)
    S = np.asarray(section, float)
    k = len(S)
    verts = []
    for i in range(n):
        x = x - T[i] * (x @ T[i])
        x /= np.linalg.norm(x)
        y = np.cross(T[i], x)
        s = 1 if scale is None else scale[i]
        verts += [P[i] + s * (a * x + b * y) for a, b in S]
    faces = [(i * k + j, i * k + (j + 1) % k, ((i + 1) % n) * k + (j + 1) % k, ((i + 1) % n) * k + j)
             for i in range(n if closed else n - 1) for j in range(k)]
    if caps and not closed:
        faces += [tuple(reversed(range(k))), tuple(range((n - 1) * k, n * k))]
    return Geo(verts, faces)


def curve(points, n=None, step=0.012):
    """Smooth centripetal-ish Catmull-Rom curve through 3D points."""
    P = np.asarray(points, float)
    if len(P) == 2:
        P = np.array([P[0], P[0] * .67 + P[1] * .33, P[0] * .33 + P[1] * .67, P[1]])
    E = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    step = step * (1 if Q.radial >= 1 else 3)
    for i in range(1, len(E) - 2):
        a, b, c, d = E[i - 1:i + 3]
        m = n or max(2, int(np.linalg.norm(c - b) / step))
        for t in np.linspace(0, 1, m, endpoint=False):
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    out.append(P[-1])
    return np.array(out)


# --------------------------------------------------------------------- lofts
def sec(z, rx, ry, n=2.6, x=0, y=0):
    """Superellipse section. n=2 ellipse, 4+ rounded box. Half sizes in m."""
    a = np.arange(1024) * 2 * math.pi / 1024
    c, s = np.cos(a), np.sin(a)
    r = (np.abs(c) ** n + np.abs(s) ** n) ** (-1 / n)
    return z, np.c_[x + rx * r * c, y + ry * r * s]


def poly(z, corners, r=0.012, x=0, y=0):
    """Rounded polygon section. Corners run counter-clockwise seen from +Z,
    starting with the +Y end of the front (+X) edge, so v=0 is the middle of the
    front edge. Corner: (x, y[, radius]). Loft spreads v evenly by length."""
    k = len(corners)
    P = np.array([c[:2] for c in corners], float) + (x, y)
    out = np.zeros((1024, 2))
    v = np.arange(1024) / 1024 * k - .5
    L = [np.linalg.norm(P[(i + 1) % k] - P[i]) for i in range(k)]
    arc = .3
    pts = []
    for i in range(k):
        a, b = P[i - 1] - P[i], P[(i + 1) % k] - P[i]
        a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
        ang = math.acos(max(-1, min(1, a @ b)))
        rad = max(.0015, corners[i][2] if len(corners[i]) > 2 else r)
        t = min(rad / max(math.tan(ang / 2), .05), .46 * L[i - 1], .46 * L[i])
        pts.append((P[i] + a * t, P[i], P[i] + b * t))
    for j, q in enumerate(v):
        i = int(math.floor(q + .5)) % k
        f = q - math.floor(q + .5)          # -.5 .. .5 around corner i
        s, c, e = pts[i]
        if abs(f) <= arc:
            w = (f + arc) / (2 * arc)
            out[j] = (1 - w) ** 2 * s + 2 * w * (1 - w) * c + w * w * e
        elif f > 0:
            w = (f - arc) / (1 - 2 * arc)
            out[j] = e * (1 - w) + pts[(i + 1) % k][0] * w
        else:
            w = (-f - arc) / (1 - 2 * arc)
            out[j] = s * (1 - w) + pts[i - 1][2] * w
    return z, out


def box8(z, d, w, ch=0.3, r=0.012, x=0, y=0, chb=None):
    """Chamfered-box section: depth d (x), width w (y), chamfer as a fraction of
    the half size. chb: separate rear chamfer. v: front 0, left .25, back .5,
    right .75 are the middles of the four sides."""
    a, b, c = d / 2, w / 2, min(d, w) / 2
    f, g = c * ch, c * (ch if chb is None else chb)
    return poly(z, [(a, b - f), (a - f, b), (-a + g, b), (-a, b - g), (-a, -b + g), (-a + g, -b), (a - f, -b), (a, -b + f)], r, x, y)


class Loft:
    """Body through cross sections stacked along local Z.

    sections  list from sec()/poly()/box8()
    frame     placement; limb frames come from rig.frame(bone)
    soft      metres over which section-to-section creases are rounded;
              None fits a smooth curve through the sections
    """
    NU, NV = 257, 1024

    def __init__(self, sections, frame=None, soft=0.012, bend=None):
        z = np.array([s[0] for s in sections], float)
        S = self._even(np.stack([s[1] for s in sections]))
        self.sign = 1 if z[-1] > z[0] else -1
        zz = np.linspace(z[0], z[-1], self.NU)
        if soft is None:
            T = self._pchip(z, S, zz)
        else:
            order = np.argsort(z)
            zo, So = z[order], S[order]
            idx = np.clip(np.searchsorted(zo, zz, side='right') - 1, 0, len(zo) - 2)
            w = ((zz - zo[idx]) / np.maximum(zo[idx + 1] - zo[idx], 1e-9))[:, None, None]
            T = So[idx] * (1 - w) + So[idx + 1] * w
            k = int(round(soft / max(abs(z[-1] - z[0]), 1e-6) * self.NU / 2))
            for _ in range(2 if k else 0):
                E = np.concatenate([2 * T[:1] - T[k:0:-1], T, 2 * T[-1:] - T[-2:-k - 2:-1]])
                C = np.cumsum(np.concatenate([np.zeros((1, *E.shape[1:])), E]), 0)
                T = (C[2 * k + 1:] - C[:-2 * k - 1]) / (2 * k + 1)
        P = np.concatenate([T, np.broadcast_to(zz[:, None, None], (*T.shape[:2], 1))], 2)
        if bend is not None:
            P = bend(P.reshape(-1, 3)).reshape(P.shape)
        if frame is not None:
            a = np.array(frame)
            P = P @ a[:3, :3].T + a[:3, 3]
            if np.linalg.det(a[:3, :3]) < 0:
                self.sign *= -1
        self._table(P)

    @classmethod
    def from_fn(cls, fn, sign=1):
        """Open sheet from fn(u, v) -> (N, 3), vectorised, v in 0..1 not wrapped.
        The normal is dv x du; sign=-1 turns it round."""
        self = cls.__new__(cls)
        u, v = np.meshgrid(np.linspace(0, 1, cls.NU), np.arange(cls.NV) / (cls.NV - 1), indexing='ij')
        self.sign, self.open = sign, True
        self._table(fn(u.ravel(), v.ravel()).reshape(cls.NU, cls.NV, 3))
        return self

    open = False

    def _table(self, P):
        self.P = P
        du = np.gradient(P, axis=0) * (self.NU - 1)
        if self.open:
            dv = np.gradient(P, axis=1) * (self.NV - 1)
        else:
            dv = (np.roll(P, -1, 1) - np.roll(P, 1, 1)) * self.NV / 2
        n = np.cross(dv, du) * self.sign
        n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-12)
        self.U, self.V, self.N = du, dv, n

    @staticmethod
    def _even(S):
        """Spread v evenly over the metres of each quarter (0, .25, .5, .75 stay).
        One mapping for all sections, so box corners stay aligned along u."""
        n = S.shape[1]
        d = np.linalg.norm(np.roll(S, -1, 1) - S, axis=2)
        d = (d / d.sum(1, keepdims=True)).mean(0) + 1e-9
        g = np.zeros(n + 1)
        for q in range(4):
            a, b = q * n // 4, (q + 1) * n // 4
            g[a:b + 1] = q / 4 + np.r_[0, np.cumsum(d[a:b])] / d[a:b].sum() / 4
        old = np.interp(np.arange(n) / n, g, np.arange(n + 1))
        i = old.astype(int) % n
        w = (old - np.floor(old))[None, :, None]
        return S[:, i] * (1 - w) + S[:, (i + 1) % n] * w

    @staticmethod
    def _pchip(z, S, zz):
        if z[-1] < z[0]:
            return Loft._pchip(z[::-1], S[::-1], zz[::-1])[::-1]
        h = np.diff(z)
        d = np.diff(S, axis=0) / h[:, None, None]
        m = np.zeros_like(S)
        m[0], m[-1] = d[0], d[-1]
        for i in range(1, len(z) - 1):
            a, b = d[i - 1], d[i]
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            with np.errstate(divide='ignore', invalid='ignore'):
                q = (w1 + w2) / (w1 / a + w2 / b)
            m[i] = np.where(a * b > 0, np.nan_to_num(q), 0)
        i = np.clip(np.searchsorted(z, zz, side='right') - 1, 0, len(z) - 2)
        t = ((zz - z[i]) / h[i])[:, None, None]
        H = h[i][:, None, None]
        return ((1 + 2 * t) * (1 - t) ** 2 * S[i] + t * (1 - t) ** 2 * H * m[i]
                + t * t * (3 - 2 * t) * S[i + 1] + t * t * (t - 1) * H * m[i + 1])

    def _at(self, T, u, v):
        u = np.clip(np.asarray(u, float), 0, 1) * (self.NU - 1)
        v = np.asarray(v, float)
        i = np.minimum(u.astype(int), self.NU - 2)
        a = (u - i)[..., None]
        if self.open:
            v = np.clip(v, 0, 1) * (self.NV - 1)
            j = np.minimum(v.astype(int), self.NV - 2)
            j2 = j + 1
        else:
            v = (v % 1) * self.NV
            j = v.astype(int) % self.NV
            j2 = (j + 1) % self.NV
        b = (v - np.floor(v) if not self.open else v - j)[..., None]
        return (T[i, j] * (1 - a) + T[i + 1, j] * a) * (1 - b) + (T[i, j2] * (1 - a) + T[i + 1, j2] * a) * b

    def point(self, u, v, h=0.0):
        """Surface position, h metres above the surface."""
        p = self._at(self.P, u, v)
        h = np.asarray(h, float)
        return p + self.normal(u, v) * (h[..., None] if h.ndim else h)

    def normal(self, u, v):
        n = self._at(self.N, u, v)
        return n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12)

    def frame(self, u, v, h=0.0):
        """Mount frame on the surface: Z out, X along increasing u."""
        return look(self.point(u, v, h), self.normal(u, v), self._at(self.U, u, v))

    def jac(self, u, v):
        return self._at(self.U, u, v), self._at(self.V, u, v)

    def du(self, u, v, metres):
        return metres / np.linalg.norm(self.jac(u, v)[0])

    def dv(self, u, v, metres):
        return metres / np.linalg.norm(self.jac(u, v)[1])

    def _breaks(self, axis, lo, hi, other):
        """Adaptive parameter breakpoints along one axis over a window."""
        n = 400
        t = np.linspace(lo, hi, n)
        turn, run = np.zeros(n), np.zeros(n)
        for o in np.linspace(*other, 7):
            uv = (t, np.full(n, o)) if axis == 'u' else (np.full(n, o), t)
            N, P = self.normal(*uv), self.point(*uv)
            turn[1:] = np.maximum(turn[1:], np.degrees(np.arccos(np.clip((N[1:] * N[:-1]).sum(1), -1, 1))))
            run[1:] = np.maximum(run[1:], np.linalg.norm(P[1:] - P[:-1], axis=1))
        cost = np.cumsum(turn / Q.turn + run / Q.span)
        k = max(1, int(math.ceil(cost[-1])))
        b = np.interp(np.linspace(0, cost[-1], k + 1), cost, t)
        b[0], b[-1] = lo, hi
        return np.unique(b)


# -------------------------------------------------------------------- plates
def rect(u0, u1, v0, v1, r=0.006, cut=0.0, corners=(1, 1, 1, 1)):
    """Outline in (u, v). r fillets corners, cut chamfers them (metres).
    corners switches the chamfer per corner: (u0v0, u0v1, u1v1, u1v0)."""
    pts = [(u0, v0), (u0, v1), (u1, v1), (u1, v0)]
    return [(*p, r, cut if c else 0) for p, c in zip(pts, corners)]


def _norm(outline):
    o = [(p[0], p[1], p[2] if len(p) > 2 else .006, p[3] if len(p) > 3 else 0) for p in outline]
    area = sum(a[1] * b[0] - b[1] * a[0] for a, b in zip(o, o[1:] + o[:1]))
    return o if area > 0 else o[::-1]        # counter-clockwise in (v, u)


def _along(S, p, q, dist):
    """(fraction of p->q that lies dist metres from p, length of p->q in metres).
    Measured on the surface: metres per v differ a lot between the flats and the
    corners of box sections, so a linear estimate from the end point is wrong."""
    w = np.linspace(0, 1, 25)
    P = S.point(p[0] + (q[0] - p[0]) * w, p[1] + (q[1] - p[1]) * w)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    return float(np.interp(dist, L, w)), float(L[-1])


def _chamfer(S, o):
    """Expand per-corner chamfers into extra corners."""
    out, n = [], len(o)
    for i, (u, v, r, c) in enumerate(o):
        if c <= 0:
            out.append((u, v, r))
            continue
        for q in (o[i - 1], o[(i + 1) % n]):
            d = np.array([q[0] - u, q[1] - v])
            t = min(_along(S, (u, v), q, c)[0], .48)
            out.append((u + d[0] * t, v + d[1] * t, min(r, c * .4)))
    return out


def _inset(S, c, d, step=.001):
    """Offset polygon corners inward by d metres (negative grows it), in steps
    that follow the surface metric."""
    k = max(1, math.ceil(abs(d) / step))
    q = c
    for _ in range(k):
        q = _inset_step(S, q, d / k)
    full = _inset_step(S, c, d)                     # corner radii depend on the whole offset
    return [(u, v, f[2]) for (u, v, _), f in zip(q, full)]


def _inset_step(S, c, d):
    n, out = len(c), []
    for i, (u, v, r) in enumerate(c):
        U, V = S.jac(u, v)
        # local orthonormal chart (x ~ v direction, y ~ u direction)
        ex = V / np.linalg.norm(V)
        ey = U - ex * (U @ ex)
        ey /= np.linalg.norm(ey)
        J = np.array([[V @ ex, U @ ex], [V @ ey, U @ ey]])
        a = J @ np.array([v - c[i - 1][1], u - c[i - 1][0]])
        b = J @ np.array([c[(i + 1) % n][1] - v, c[(i + 1) % n][0] - u])
        a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
        na, nb = np.array([-a[1], a[0]]), np.array([-b[1], b[0]])
        k = max(1 + na @ nb, .22)
        q = np.linalg.solve(J, (na + nb) * d / k)
        convex = a[0] * b[1] - a[1] * b[0] > 0
        out.append((u + q[1], v + q[0], max(r - d, min(r, .0012)) if convex else max(r + d, .0008)))
    return out


def _sample(S, c, edge_n, fil_n):
    """Loop of (u, v) with a fixed sample count per edge and per corner."""
    n, out = len(c), []
    P = [np.array(p[:2]) for p in c]
    tan = []
    for i in range(n):
        U, V = S.jac(*P[i])
        r, res = c[i][2], []
        a, b = P[i - 1] - P[i], P[(i + 1) % n] - P[i]
        la, lb = (max(np.linalg.norm(U * q[0] + V * q[1]), 1e-12) for q in (a, b))
        cosang = ((U * a[0] + V * a[1]) @ (U * b[0] + V * b[1])) / max(la * lb, 1e-12)
        ang = math.acos(max(-1, min(1, cosang)))
        t = r / max(math.tan(ang / 2), .02)
        tan.append(tuple(P[i] + e * min(_along(S, P[i], P[i] + e, t)[0], .46) for e in (a, b)))
    for i in range(n):
        s, e = tan[i]
        for w in np.linspace(0, 1, fil_n + 1):
            out.append((1 - w) ** 2 * s + 2 * w * (1 - w) * P[i] + w * w * e)
        nxt = tan[(i + 1) % n][0]
        for w in np.linspace(0, 1, edge_n[i] + 1)[1:-1]:
            out.append(e * (1 - w) + nxt * w)
    return np.array(out)


def _edge_counts(S, c, ub, vb):
    k = []
    for a, b in zip(c, c[1:] + c[:1]):
        iu = abs(np.interp(b[0], ub, range(len(ub))) - np.interp(a[0], ub, range(len(ub))))
        iv = abs(np.interp(b[1], vb, range(len(vb))) - np.interp(a[1], vb, range(len(vb))))
        k.append(max(1, int(math.ceil(max(iu, iv) - 1e-6))))
    return k


def _fill(S, loops, ub, vb, step=1):
    """Constrained Delaunay fill between an outer loop and hole loops. Works in
    breakpoint index space so triangles follow the surface curvature."""
    def ix(p):
        return np.c_[np.interp(p[:, 1], vb, range(len(vb))), np.interp(p[:, 0], ub, range(len(ub)))]
    I = [ix(L) for L in loops]
    pts, uv, faces, edges = [], [], [], []
    for L, J in zip(loops, I):
        base = len(pts)
        pts += list(J)
        uv += list(L)
        m = len(L)
        faces.append(list(range(base, base + m)))
        edges += [(base + i, base + (i + 1) % m) for i in range(m)]
    seg_a, seg_b = np.concatenate(I), np.concatenate([np.roll(J, -1, 0) for J in I])
    for iu in range(1, len(ub) - 1, step):
        for iv in range(1, len(vb) - 1, step):
            q = np.array([iv, iu], float)
            if not _inside(q, I[0]) or any(_inside(q, J) for J in I[1:]):
                continue
            ab = seg_b - seg_a
            t = np.clip(((q - seg_a) * ab).sum(1) / np.maximum((ab ** 2).sum(1), 1e-12), 0, 1)
            if np.min(np.linalg.norm(seg_a + ab * t[:, None] - q, axis=1)) < .38:
                continue
            pts.append(q)
            uv.append(np.array([ub[iu], vb[iv]]))
    rv, _, rf, ov, _, _ = geometry.delaunay_2d_cdt([Vector(p) for p in pts], edges, [faces[0]], 1, 1e-6)
    out_uv = []
    for p, o in zip(rv, ov):
        out_uv.append(uv[o[0]] if o else np.array([np.interp(p[1], range(len(ub)), ub), np.interp(p[0], range(len(vb)), vb)]))
    keep = []
    for f in rf:
        c = sum((np.array(rv[i]) for i in f), np.zeros(2)) / len(f)
        if not any(_inside(c, J) for J in I[1:]):
            keep.append(tuple(f))
    loop_ids = {}
    for k, o in enumerate(ov):
        for q in o:
            loop_ids[q] = k
    return np.array(out_uv), keep, loop_ids


def _inside(p, poly):
    a, b = poly, np.roll(poly, -1, 0)
    c = (a[:, 1] > p[1]) != (b[:, 1] > p[1])
    with np.errstate(divide='ignore', invalid='ignore'):
        x = a[:, 0] + (p[1] - a[:, 1]) * (b[:, 0] - a[:, 0]) / (b[:, 1] - a[:, 1])
    return bool(np.count_nonzero(c & (p[0] < x)) % 2)


RIM = .013        # width of the wear-prone border of a plate, m


def _compact(S, c):
    """2 * area / perimeter of an outline in metres: a width scale."""
    P = np.array([S.point(q[0], q[1]) for q in c])
    d = np.roll(P, -1, 0) - P
    a = np.linalg.norm(np.cross(P - P.mean(0), d).sum(0)) / 2
    return 2 * a / np.linalg.norm(d, axis=1).sum()


def _max_inset(S, c):
    """Largest inset in metres before a side of the outline collapses."""
    P = np.array([S.point(q[0], q[1]) for q in c])
    n = len(P)
    turn = []
    for i in range(n):
        a, b = P[i] - P[i - 1], P[(i + 1) % n] - P[i]
        N = S.normal(c[i][0], c[i][1]) * S.sign
        a, b = a - N * (a @ N), b - N * (b @ N)
        turn.append(math.tan(math.atan2(np.cross(a, b) @ N, a @ b) / 2))
    best = 1.0
    for i in range(n):
        j = (i + 1) % n
        k = turn[i] + turn[j]
        if k > .02:
            best = min(best, np.linalg.norm(P[j] - P[i]) / k)
    return best * .92


def edge_profile(thickness, bevel, groove=None, recess=None, lip=0.008, rim=0.0, room=1.0):
    """(inset, height) polyline of a plate edge, outside in. Heights are relative
    to the top face (0)."""
    p = []
    if lip:
        p.append((lip, -thickness))
    p += [(0, -thickness, bevel * .4), (0, 0, bevel)]
    if groove and Q.grooves:
        g, w, d = groove
        p += [(g, 0, d * .5), (g + d * .35, -d, d * .3), (g + w - d * .35, -d, d * .3), (g + w, 0, d * .5)]
    if recess and (Q.grooves or abs(recess[1]) > .004):
        s, d = recess
        e = abs(d) * .8
        p += [(s, 0, abs(d) * .45), (s + e, -d, abs(d) * .45), (max(s + e + abs(d) * .5, min(s + e + .003 + abs(d), room)), -d)]
    elif not (groove and Q.grooves):
        p.append((bevel * 1.6 + .001, 0))
    else:
        p.append((groove[0] + groove[1] + .003, 0))
    if rim > p[-1][0] + .001:
        p.append((rim, p[-1][1]))
    return p


def plate(S, outline, thickness=0.008, lift=0.004, bevel=0.0022, gap=0.0, groove=None,
          recess=None, holes=(), back='lip'):
    """Armour plate cut from Loft S.

    outline    [(u, v[, corner_radius[, chamfer]])] - see rect()
    thickness  plate thickness, m; lift: clearance between S and its underside
    bevel      edge radius, m
    gap        inset from the outline on all sides (half the panel gap), m
    groove     (inset, width, depth) engraved line that follows the edge
    recess     (inset, depth) sunken centre field; negative depth raises it
    holes      outlines cut through the plate
    back       'lip' folded edge, 'full' closed underside, None open
    """
    c = _chamfer(S, _norm(outline))
    if gap:
        c = _inset(S, c, gap)
    room = _max_inset(S, c)
    bevel = min(bevel, .6 * room)
    if groove and groove[0] + groove[1] + .0005 > room:      # too small for an engraved border
        groove = None
    if recess and recess[0] + 2 * abs(recess[1]) > room:
        recess = None
    rim = min(RIM, .33 * _compact(S, c), room) if Q.radial >= 1 else 0
    prof = fillet(edge_profile(thickness, bevel, groove, recess, 0 if back != 'lip' else min(.008, room), rim, room))
    u0, u1 = min(p[0] for p in c), max(p[0] for p in c)
    v0, v1 = min(p[1] for p in c), max(p[1] for p in c)
    ub, vb = S._breaks('u', u0, u1, (v0, v1)), S._breaks('v', v0, v1, (u0, u1))
    top = lift + thickness
    fn = max(1, Q.bevel_seg)
    verts, faces, inner, near = [], [], [], []

    def ring(corners, sign, prof):
        en = _edge_counts(S, corners, ub, vb)
        ids, L = [], None
        for d, h in prof:
            cc = _inset(S, corners, sign * d) if abs(d) > 1e-9 else corners
            L = _sample(S, cc, en, fn)
            base = sum(map(len, verts))
            verts.append(S.point(L[:, 0], L[:, 1], top + h))
            near.append(np.full(len(L), max(0., 1 - d / RIM)))
            ids.append(range(base, base + len(L)))
        for a, b in zip(ids, ids[1:]):
            m = len(a)
            for i in range(m):
                j = (i + 1) % m
                faces.append((a[i], a[j], b[j], b[i]) if sign > 0 else (a[j], a[i], b[i], b[j]))
        inner.append((L, ids[-1], prof[-1][1], ids[0]))

    ring(c, 1, prof)
    for h in holes:
        hc = _chamfer(S, _norm(h))
        ring(hc, -1, fillet(edge_profile(thickness, bevel * .7, None, None, 0)))
    level = inner[0][2]
    for k in range(1, len(inner)):          # drop hole tops to the recess level
        b = sum(map(len, verts))
        if abs(level - inner[k][2]) > 1e-6:
            L, ids, _, lo = inner[k]
            verts.append(S.point(L[:, 0], L[:, 1], top + level))
            near.append(np.full(len(L), .8))
            nid = range(b, b + len(L))
            for i in range(len(L)):
                j = (i + 1) % len(L)
                faces.append((ids[j], ids[i], nid[i], nid[j]))
            inner[k] = (L, nid, level, lo)

    def cap(which, h, flip):
        loops = [np.asarray(q[0]) for q in inner]
        ids = [q[which] for q in inner]
        uv, tri, _ = _fill(S, loops, ub, vb)
        known, off = {}, 0
        flat = np.concatenate(loops)
        fid = [i for g in ids for i in g]
        for k, p in enumerate(flat):
            known[(round(p[0], 9), round(p[1], 9))] = fid[k]
        base, extra, remap = sum(map(len, verts)), [], []
        for p in uv:
            key = (round(p[0], 9), round(p[1], 9))
            if key in known:
                remap.append(known[key])
            else:
                remap.append(base + len(extra))
                extra.append(p)
        if extra:
            e = np.array(extra)
            verts.append(S.point(e[:, 0], e[:, 1], top + h))
            near.append(np.zeros(len(e)))
        for f in tri:
            f = tuple(remap[i] for i in f)
            if len(set(f)) == len(f):
                faces.append(tuple(reversed(f)) if flip else f)

    cap(1, level, False)
    g = Geo(np.concatenate(verts), faces)
    g.edge = np.concatenate(near)
    if back != 'full' and S.sign < 0:
        g.f = [tuple(reversed(f)) for f in g.f]
    if back == 'full':
        # Close the underside on the outer bottom loop.
        n0 = len(inner[0][3])
        loop = np.asarray(_sample(S, c, _edge_counts(S, c, ub, vb), fn))
        uv, tri, _ = _fill(S, [loop], ub, vb, 2)
        gb = Geo(S.point(uv[:, 0], uv[:, 1], lift), [tuple(reversed(f)) for f in tri])
        g = g + gb
        if S.sign < 0:
            g.f = [tuple(reversed(f)) for f in g.f]
    return g


def sleeve(S, u0, u1, thickness=0.006, lift=0.0, bevel=0.002, groove=None, back='lip'):
    """Closed plate that wraps the full circumference of S between u0 and u1."""
    prof = fillet(edge_profile(thickness, bevel, groove, None, .008 if back == 'lip' else 0))
    vb = S._breaks('v', 0, 1, (u0, u1))[:-1]
    um = S._breaks('u', u0, u1, (0, 1))
    top, rows = lift + thickness, []
    L = np.linalg.norm(S.point(u1, 0.) - S.point(u0, 0.)) / max(abs(u1 - u0), 1e-9)
    for d, h in prof:
        rows.append((u0 + d / L, h))
    m0, m1 = rows[-1][0], u1 - (rows[-1][0] - u0)
    rows += [(u, 0) for u in um if m0 + .2 * (um[1] - um[0]) < u < m1 - .2 * (um[1] - um[0])]
    rows += [(u1 - d / L, h) for d, h in prof[::-1]]
    n = len(vb)
    V = np.concatenate([S.point(np.full(n, u), vb, top + h) for u, h in rows])
    F = []
    for i in range(len(rows) - 1):
        for j in range(n):
            k = (j + 1) % n
            f = (i * n + j, i * n + k, (i + 1) * n + k, (i + 1) * n + j)
            F.append(f if S.sign > 0 else f[::-1])
    return Geo(V, F)


def body(S, u0=0.0, u1=1.0, bevel=0.006):
    """Solid of a Loft: side wall, rounded rims and flat end caps."""
    def rim(u, s):
        L = np.linalg.norm(S.jac(u, 0.)[0])
        return [(u + s * bevel * (1 - math.sin(a)) / L, bevel * (1 - math.cos(a)))
                for a in np.linspace(0, math.pi / 2, Q.bevel_seg + 1)[::-1]]
    vb = S._breaks('v', 0, 1, (u0, u1))[:-1]
    n = len(vb)
    um = [u for u in S._breaks('u', u0, u1, (0, 1))][1:-1]
    a, b = rim(u0, 1), rim(u1, -1)[::-1]
    lo, hi = a[-1][0], b[0][0]
    rows = a + [(u, 0) for u in um if lo + 1e-3 < u < hi - 1e-3] + b
    V = [S.point(np.full(n, u), vb, -d) for u, d in rows]
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j)
         for i in range(len(rows) - 1) for j in range(n)]
    k = n * len(rows)
    V += [V[0].mean(0)[None], V[-1].mean(0)[None]]
    F += [((j + 1) % n, j, k) for j in range(n)] + [(k - n + j, k - n + (j + 1) % n, k + 1) for j in range(n)]
    F = F if S.sign > 0 else [f[::-1] for f in F]
    return Geo(np.concatenate(V), F)


def flat(w, h):
    """Flat sheet w (local X, u) by h (local Y, v), centred, normal +Z. Use it with
    plate() to cut brackets: u=0..1 spans X, v=0..1 spans Y."""
    s = Loft.from_fn(lambda u, v: np.c_[(u - .5) * w, (v - .5) * h, 0 * u], -1)
    s.size = (w, h)
    return s


def bracket(points, depth, bevel=0.002, holes=(), r=0.004):
    """Extruded part from a 2D outline [(x, y[, radius])] in metres, centred on
    Z=0 with thickness depth. holes: outlines, or (x, y, radius) circles."""
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    x0, y0, w, h = min(xs) - .01, min(ys) - .01, max(xs) - min(xs) + .02, max(ys) - min(ys) + .02
    S = Loft.from_fn(lambda u, v: np.c_[x0 + u * w, y0 + v * h, 0 * u], -1)
    uv = lambda q: ((q[0] - x0) / w, (q[1] - y0) / h, q[2] if len(q) > 2 else r)
    H = []
    for q in holes:
        if isinstance(q[0], (int, float)):
            n = max(6, segs(q[2]) // 2)
            q = [(q[0] + q[2] * math.cos(a), q[1] + q[2] * math.sin(a), q[2] * .5) for a in np.arange(n) * 2 * math.pi / n]
        H.append([uv(p) for p in q])
    half = plate(S, [uv(p) for p in points], depth / 2, 0, bevel, holes=H, back=None)
    other = half.xf(Matrix.Scale(-1, 4, (0, 0, 1)))
    return half + other


def panels(S, u_cuts, v_cuts, gap=0.0016, **kw):
    """Grid of plates between cut lines; returns a list of Geo row by row."""
    kw.setdefault('r', .005)
    r, cut = kw.pop('r'), kw.pop('cut', 0)
    return [plate(S, rect(a, b, c, d, r, cut), gap=gap, **kw)
            for a, b in zip(u_cuts, u_cuts[1:]) for c, d in zip(v_cuts, v_cuts[1:])]


def split(outline, a, b):
    """Cut an outline by the infinite line through (u, v) points a and b.
    Returns (left part, right part); give both plates a gap."""
    o, n = _norm(outline), len(outline)
    side = lambda p: (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
    L, R = [], []
    for p, q in zip(o, o[1:] + o[:1]):
        s, t = side(p), side(q)
        (L if s >= 0 else R).append(p)
        if s * t < 0:
            w = s / (s - t)
            x = (p[0] + (q[0] - p[0]) * w, p[1] + (q[1] - p[1]) * w, .004, 0)
            L.append(x)
            R.append(x)
    return L, R
