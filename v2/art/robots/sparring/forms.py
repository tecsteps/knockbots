"""Soft shapes the kit does not have: closed shells with poles, stuffed pads, rings
and patches laid on curved metal, stitches, tape and coils that can stretch."""
import math
import os
import sys
import numpy as np
from mathutils import Matrix, Vector
from kit import *
from kit import parts as P
from kit.geo import fillet, _inset
from kit.quality import segs
from kit.rig import Flex

TAU = 2 * math.pi


class Shell(Loft):
    """Closed body from rows (rx, ry, z[, x]) bottom to top, spread by arc length.
    u runs bottom to top, v = 0 front, .25 robot's left, .5 back, .75 right."""

    def __init__(self, rows, n=2.15, frame=None):
        R = np.array([(*r, 0)[:4] if len(r) == 3 else r for r in rows], float)
        E = np.vstack([2 * R[0] - R[1], R, 2 * R[-1] - R[-2]])
        C = []
        for i in range(1, len(E) - 2):
            a, b, c, d = E[i - 1:i + 3]
            t = np.linspace(0, 1, 40, endpoint=False)[:, None]
            C.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
        C = np.vstack([*C, R[-1:]])
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C[:, [1, 2]], axis=0), axis=1))]
        q = np.linspace(0, s[-1], self.NU)
        C = np.c_[[np.interp(q, s, C[:, k]) for k in range(4)]].T
        a = np.arange(self.NV) * TAU / self.NV
        c, sn = np.cos(a), np.sin(a)
        r = (np.abs(c) ** n + np.abs(sn) ** n) ** (-1 / n)
        T = np.stack([C[:, 3:4] + C[:, 0:1] * r * c, C[:, 1:2] * r * sn], 2)
        T = self._even(T)
        T = np.concatenate([T, np.broadcast_to(C[:, 2:3, None], (*T.shape[:2], 1))], 2)
        self.sign = 1
        if frame is not None:
            m = np.array(frame)
            T = T @ m[:3, :3].T + m[:3, 3]
        self._table(T)

    def u_at(self, z, v=0.0):
        """u of a height (rest space) on the line v."""
        h = self.P[:, int(v % 1 * self.NV), 2]
        return float(np.interp(z, h, np.linspace(0, 1, self.NU)))

    def find(self, p):
        """(u, v) of the surface point nearest to p."""
        d = np.linalg.norm(self.P - np.asarray(p, float), axis=2)
        i, j = np.unravel_index(d.argmin(), d.shape)
        return i / (self.NU - 1), j / self.NV


def egg(rx, ry, hz, zc, p=2.4, belly=0.0, a0=-89, a1=89, m=22, x=0.0):
    """Rows of a superellipsoid. belly > 0 moves the widest part down."""
    out = []
    for a in np.radians(np.linspace(a0, a1, m)):
        z, r = math.copysign(abs(math.sin(a)) ** (2 / p), a), abs(math.cos(a)) ** (2 / p)
        r *= 1 - belly * z * (1 - .25 * abs(z))
        out.append((max(rx * r, .003), max(ry * r, .003), zc + hz * z, x))
    return out


def lay(S, u, v, xy, roll=0.0):
    """(u, v) of points given in metres in the tangent plane at (u, v): x to the
    robot's left as seen from outside right-to-left, y up the shell."""
    n, (U, V) = S.normal(u, v), S.jac(u, v)
    ex = V / np.linalg.norm(V)
    ey = np.cross(n, ex)
    c, s = math.cos(math.radians(roll)), math.sin(math.radians(roll))
    xy = np.asarray(xy, float).reshape(-1, 2) @ np.array([[c, s], [-s, c]])
    o = S.point(u, v)
    uv = np.tile([u, v], (len(xy), 1)).astype(float)
    for k in range(14):
        p = S.point(uv[:, 0], uv[:, 1]) - o
        e = xy - np.c_[p @ ex, p @ ey]
        U, V = S.jac(uv[:, 0], uv[:, 1])
        a, b, c_, d = U @ ex, V @ ex, U @ ey, V @ ey
        D = a * d - b * c_
        D = np.where(np.abs(D) < 1e-9, 1e-9, D)
        uv += np.c_[(d * e[:, 0] - b * e[:, 1]) / D, (-c_ * e[:, 0] + a * e[:, 1]) / D] * .8
        uv[:, 0] = np.clip(uv[:, 0], .001, .999)
    return uv


def ring(S, u, v, r0, r1, h=.0006, rows=None, seg=None, edge=.0):
    """Painted ring or disc (r0 = 0) that hugs the shell."""
    n = seg or (24 if Q.radial < .5 else 96)
    k = rows or max(1, int(math.ceil((r1 - r0) / (.05 if Q.radial < .5 else .006))))
    a = np.arange(n) * TAU / n
    rr = np.linspace(max(r0, 1e-4), r1, k + 1)
    uv = np.concatenate([lay(S, u, v, np.c_[r * np.cos(a), r * np.sin(a)]) for r in rr])
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j)[::-1] for i in range(k) for j in range(n)]
    V_ = S.point(uv[:, 0], uv[:, 1], h)
    g = Geo(V_, F)
    f = g.f[0]
    if np.cross(g.v[f[1]] - g.v[f[0]], g.v[f[2]] - g.v[f[0]]) @ S.normal(u, v) < 0:
        g.f = [q[::-1] for q in g.f]
    return g


def outline(S, u, v, xy, roll=0.0, r=.006):
    """Plate outline from metres around (u, v); xy: (x, y[, corner radius])."""
    uv = lay(S, u, v, [q[:2] for q in xy], roll)
    return [(a, b, q[2] if len(q) > 2 else r) for (a, b), q in zip(uv, xy)]


def disc(S, u, v, r, n=20):
    return outline(S, u, v, [(r * math.cos(TAU * i / n), r * math.sin(TAU * i / n), r * .1) for i in range(n)])


def pad(S, o, t=.026, lift=.0, round_=.8, gap=.0015, back='lip', holes=()):
    """Stuffed leather cushion: the edge is a big radius."""
    old = Q.bevel_seg
    Q.bevel_seg = 2 if Q.radial < .5 else 7
    back = None if Q.radial < .5 else back
    try:
        return plate(S, o, t, lift, t * round_, gap, back=back, holes=holes)
    finally:
        Q.bevel_seg = old


def on(S, uv, h):
    uv = np.asarray(uv, float)
    return S.point(uv[:, 0], uv[:, 1], h)


def dense(uv, closed=True, step=.01):
    q = [np.array(p[:2]) for p in uv]
    out = []
    for a, b in zip(q, q[1:] + (q[:1] if closed else [])):
        m = max(2, int(np.linalg.norm(b - a) / step))
        out += [a + (b - a) * i / m for i in range(m)]
    return np.array(out if closed else out + [q[-1]])


def piping(S, o, r=.004, h=.0, inset=0.0, closed=True, n=None):
    """Welt that runs along an outline on the shell."""
    if P._tiny(r * 2.2):
        return Geo()
    c = _inset(S, [(*p[:2], .001) for p in o], inset) if inset else o
    q = on(S, fillet([(p[0], p[1], 0) for p in c], closed) if False else dense(c, closed), h)
    return sweep(q, ngon(n or segs(r, 6, 10), r), closed=closed)


def stitches(S, o, inset=.008, h=.0, pitch=.012, r=.0011, closed=True):
    """Row of thread stitches, only in the high mesh."""
    if P._tiny(.012):
        return Geo()
    c = _inset(S, [(*p[:2], .001) for p in o], inset) if inset else o
    q = on(S, dense(c, closed), h)
    if closed:
        q = np.vstack([q, q[:1]])
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    g = Geo()
    m = max(2, int(d[-1] / pitch))
    for i in range(m):
        t = np.linspace(i + .14, i + .80, 5) * d[-1] / m
        w = np.c_[[np.interp(t, d, q[:, k]) for k in range(3)]].T
        g = g + sweep(w, ngon(6, r), scale=[.45, 1, 1.1, 1, .45])
    return g


def coil(a, b, r, turns, wire, bones, front=(1, 0, 0), r1=None, closed=True):
    """Compression spring between two rest points. bones: list of (bone, t) along
    the axis; every vertex is skinned to the two bones around it, so the coil
    stretches and bends when the head bobs."""
    a, b = Vector(a), Vector(b)
    F, L = look(a, b - a, front), (b - a).length
    n = int(turns * (26 if Q.radial >= 1 else 9)) + 1
    t = np.linspace(0, 1, n)
    sq = np.clip(np.minimum(t, 1 - t) * turns, 0, 1) if closed else np.ones(n)
    z = np.cumsum(.18 + .82 * sq)
    z = (z - z[0]) / (z[-1] - z[0]) * (L - wire) + wire / 2
    R = r + ((r1 or r) - r) * t
    g = sweep(np.c_[R * np.cos(t * turns * TAU), R * np.sin(t * turns * TAU), z], ngon(12 if Q.radial >= 1 else 5 if wire > .008 else 4, wire / 2)).xf(F)
    return Group([(g, 'steel', Flex(bones[0], bones[1], a, b))])


def torus(r, w, h=None, seg=None, k=None):
    """Rubber ring around Z: radius r, section half sizes w (radial) and h (axial)."""
    h = h or w
    k = k or (18 if Q.radial >= 1 else 9)
    return lathe([(r + w * math.cos(a), h * math.sin(a)) for a in np.linspace(-math.pi, math.pi, k + 1)], seg, rounded=False)


def hoop(S, u, w, h, lift=0.0, k=None, sq=2.6, r=.25):
    """Bumper that runs once round a shell at height u: superellipse section, w
    along the shell, h out of it."""
    k = k or (20 if Q.radial >= 1 else 6)
    n = segs(r, 20, 96)
    v = np.arange(n) / n
    rows = []
    for a in np.linspace(0, math.pi, k + 1):
        c, s = math.cos(a), math.sin(a)
        rr = (abs(c) ** sq + abs(s) ** sq) ** (-1 / sq)
        rows.append((-c * rr * w, s * rr * h))
    L = np.linalg.norm(S.jac(u, 0.)[0])
    V_ = np.concatenate([S.point(np.full(n, u + q / L), v, lift + z) for q, z in rows])
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(k) for j in range(n)]
    return Geo(V_, F)


def cap_of(S, u0, u1, h=0.0, v0=0.0, v1=1.0):
    """Smooth part of a shell between two heights as an open sheet, optionally
    only a sector; h is the offset."""
    ub = S._breaks('u', u0, u1, (v0, v1 if v1 < 1 else .99))
    full = v1 - v0 >= .999
    vb = S._breaks('v', v0, v1, (u0, u1))
    if full:
        vb = vb[:-1]
    n = len(vb)
    V_ = np.concatenate([S.point(np.full(n, u), vb, h) for u in ub])
    F = []
    for i in range(len(ub) - 1):
        for j in range(n if full else n - 1):
            k = (j + 1) % n
            F.append((i * n + j, i * n + k, (i + 1) * n + k, (i + 1) * n + j))
    return Geo(V_, F)


def tape(S, u, v, w, l, roll=0.0, h=.0008, t=.0009, seed=1):
    """Strip of athletic tape with a torn, slightly crooked end."""
    rnd = np.random.default_rng(seed)
    k = 5
    jag = lambda s: [(s * (l / 2 + rnd.uniform(-.004, .003)), s * w * (q - .5), .0008) for q in np.linspace(0, 1, k)]
    g = plate(S, outline(S, u, v, jag(1) + jag(-1), roll), t, h, .0004, back=None)
    g.edge = None
    return g


def thin(S, o, h, t=.0004):
    """Painted shape: a plate without wear-prone border."""
    g = plate(S, o, t, h, t * .5, back=None)
    g.edge = None
    return g
