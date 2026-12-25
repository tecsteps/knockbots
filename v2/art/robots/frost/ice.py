"""FROST's ice: real masses, not single blades.

    mass(shards, roots, ...)   crystals of broken ice frozen together at the root: one closed skin

Every shard is a many-sided prism with uneven faces, a taper and a tip that snapped off in two to four planes. The shards and
the lumps they stand in are one distance field, melted into each other near the root; surface nets make the skin, Blender's
decimation makes the game mesh out of the same field. What paint.cc needs travels with it: `border` holds the crystal edges
(clear, bright), `src` the root and the direction of growth (milky there, clear at the tips)."""
import math
import numpy as np
from mathutils import Vector
from kit import *
from kit.quality import Q
from kit.geo import Geo

_CACHE = {}


def _unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def _wave(P, seed, f, n=7):
    r = np.random.default_rng(seed)
    s = 0
    for _ in range(n):
        d = _unit(r.normal(size=3))
        s = s + np.sin(P @ d * f * r.uniform(.6, 1.7) + r.uniform(0, 6.28))
    return s / (n * .485)


class Shard:
    """Convex crystal: foot, axis, length, half widths a (broad) and b (thin), a direction for the broad side."""

    def __init__(self, foot, axis, L, a, b, broad, seed, sides=6, snap=3, taper=.09):
        r = np.random.default_rng(seed)
        L, a, b = L * .86, a * 1.28, b * 1.34                                # broken lumps, not blades
        z = _unit(np.array(axis, float))
        x = np.array(broad, float)
        x = _unit(x - z * (x @ z))
        y = np.cross(z, x)
        o = np.array(foot, float)
        N, D = [], []
        t = np.sort((np.arange(sides) + r.uniform(.12, .88, sides)) * 2 * math.pi / sides)
        for q in t:
            c, s = math.cos(q), math.sin(q)
            rad = 1 / math.hypot(c / a, s / b) * r.uniform(.80, 1.12)
            n = _unit(x * c * b + y * s * a)                                 # faces of a flattened prism
            n = _unit(n + z * r.uniform(.3, 1.6) * taper * rad / L * 6)
            N.append(n), D.append(n @ (o + (x * c + y * s) * rad))
        tip = o + z * L
        q0 = r.uniform(0, 6.28)
        for i in range(snap):                                               # the break: one steep plane, the others flatter, never a point
            q = q0 + 2 * math.pi * i / snap + r.uniform(-.5, .5)
            k = r.uniform(.9, 1.9) if i == 0 else r.uniform(.25, .9)
            n = _unit(z + (x * math.cos(q) + y * math.sin(q)) * k)
            N.append(n), D.append(n @ (tip - z * L * r.uniform(.0, .10)))
        for _ in range(2):                                                  # bites out of the sides
            q = r.uniform(0, 6.28)
            n = _unit((x * math.cos(q) + y * math.sin(q)) + z * r.uniform(-.5, .7))
            rad = 1 / math.hypot(math.cos(q) / a, math.sin(q) / b)
            N.append(n), D.append(n @ (o + z * L * r.uniform(.35, .8) + (x * math.cos(q) + y * math.sin(q)) * rad * r.uniform(.55, .85)))
        N.append(-z), D.append(-z @ (o - z * .02))
        self.N, self.D, self.o, self.z, self.L = np.array(N), np.array(D), o, z, L

    def field(self, P):
        k = P @ self.N.T - self.D
        k = np.partition(k, -2, axis=1)
        return k[:, -1], k[:, -1] - k[:, -2]


class Lump:
    def __init__(self, c, r, seed=1):
        self.c, self.r, self.seed = np.array(c, float), np.array(r, float), seed

    def field(self, P):
        q = (P - self.c) / self.r
        l = np.linalg.norm(q, axis=1)
        return (l - 1 - .16 * _wave(P, self.seed, 95)) * self.r.min(), np.full(len(P), 9.)


def _field(P, shards, lumps, cut, soft):
    """Distance, and how far the nearest crystal edge is (in face difference)."""
    F, E = zip(*[s.field(P) for s in (*shards, *lumps)])
    F, E = np.stack(F), np.stack(E)
    i = F.argmin(0)
    d0 = np.take_along_axis(F, i[None], 0)[0]
    e = np.take_along_axis(E, i[None], 0)[0]
    # frozen together: a smooth union, wide where the lumps are, tight between the free tips
    near = np.min([np.linalg.norm((P - l.c) / l.r, axis=1) for l in lumps], 0) if lumps else np.full(len(P), 9.)
    k = np.maximum(soft * np.clip(2.3 - near, .16, 1.0), 1e-4)
    w = np.exp(-np.minimum((F - d0) / k, 40))
    d = d0 - k * np.log(w.sum(0)) + 0 * d0
    for n, h in cut:
        d = np.maximum(d, P @ np.array(n, float) - h)
    return d, e, i


def _nets(d, lo, h):
    """Surface nets: one vertex per cell that the surface crosses, one quad per crossed grid edge."""
    s = d < 0
    nx, ny, nz = d.shape
    c = np.zeros((nx - 1, ny - 1, nz - 1), int)
    for i in (0, 1):
        for j in (0, 1):
            for k in (0, 1):
                c += s[i:nx - 1 + i, j:ny - 1 + j, k:nz - 1 + k]
    I = np.argwhere((c > 0) & (c < 8))
    num = -np.ones(c.shape, int)
    num[tuple(I.T)] = np.arange(len(I))
    acc, cnt = np.zeros((len(I), 3)), np.zeros(len(I))
    q = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    for a in q:
        for ax in range(3):
            if a[ax]:
                continue
            b = list(a)
            b[ax] = 1
            u, v = d[tuple((I + a).T)], d[tuple((I + b).T)]
            m = (u < 0) != (v < 0)
            t = np.where(m, u / np.where(m, u - v, 1), 0)
            p = np.array(a, float) + 0 * I
            p[:, ax] = t
            acc += p * m[:, None]
            cnt += m
    V = lo + (I + acc / cnt[:, None]) * h
    F = []
    for ax in range(3):
        b, e = (ax + 1) % 3, (ax + 2) % 3
        sl = [slice(None)] * 3
        sl2 = [slice(None)] * 3
        sl[ax], sl2[ax] = slice(0, -1), slice(1, None)
        A, B = s[tuple(sl)], s[tuple(sl2)]
        J = np.argwhere(A != B)
        J = J[(J[:, b] > 0) & (J[:, e] > 0) & (J[:, b] < d.shape[b] - 1) & (J[:, e] < d.shape[e] - 1)]
        inside = A[tuple(J.T)]
        o = np.eye(3, dtype=int)
        f = np.stack([num[tuple((J - o[b] - o[e]).T)], num[tuple((J - o[e]).T)], num[tuple(J.T)], num[tuple((J - o[b]).T)]], 1)
        f[~inside] = f[~inside][:, ::-1]
        F.append(f[(f >= 0).all(1)])
    return V, np.concatenate(F)


def mass(shards, lumps, grow, tris=700, soft=.010, cut=(), seed=1, h=None, mat='ice', rough=1.0):
    """One closed skin around shards and lumps. grow: (root point, tip point) of the whole mass; tris: size of the game mesh."""
    hi = Q.radial >= 1
    key = (hi, seed, tris, repr(grow), len(shards), repr([(s.o.round(5).tolist(), s.L) for s in shards]), repr([l.c.round(5).tolist() + l.r.round(5).tolist() for l in lumps]), repr(cut))
    if key in _CACHE:
        return Group([(_CACHE[key].copy_all(), mat, None)])
    step = h or (.0030 if hi else .0044)
    pts = np.concatenate([np.array([s.o - s.z * .02, s.o + s.z * s.L]) for s in shards] + [np.array([l.c - l.r * 1.25, l.c + l.r * 1.25]) for l in lumps])
    lo, up = pts.min(0) - .045, pts.max(0) + .045
    n = np.ceil((up - lo) / step).astype(int) + 1
    g = np.stack(np.meshgrid(*[lo[i] + np.arange(n[i]) * step for i in range(3)], indexing='ij'), -1).reshape(-1, 3)
    f = lambda P: _field(P, shards, lumps, cut, soft)
    d = np.concatenate([f(g[i:i + 200000])[0] for i in range(0, len(g), 200000)]).reshape(*n)
    V, F = _nets(d, lo, step)
    del d, g

    def grad(P, e=4e-4):
        return _unit(np.stack([f(P + np.eye(3)[i] * e)[0] - f(P - np.eye(3)[i] * e)[0] for i in range(3)], 1))
    for _ in range(3):
        V = V - grad(V) * np.clip(f(V)[0], -step, step)[:, None] * .9
    N = grad(V)
    _, e, who = f(V)
    if hi:
        free = np.clip(e / .004, 0, 1)
        melt = _wave(V, seed, 130) * .00060 + _wave(V, seed + 9, 380) * .00026                      # slow melt, fine pits
        ring = np.zeros(len(V))
        for i, s in enumerate(shards):                                                              # conchoidal steps where a tip broke off
            t = (V - s.o) @ s.z / s.L
            ring += (who == i) * np.clip((t - .72) / .2, 0, 1) * np.sin(np.linalg.norm(V - s.o - s.z * s.L * 1.05, axis=1) * 720 + s.L * 900) * .00030
        V = V + N * ((melt + ring * free) * rough)[:, None]
        o = Geo(V, [tuple(int(x) for x in q) for q in F], smooth=True)
        edge = (e < .0016) & (who < len(shards))
        fa = np.asarray(F)                                                                          # a line, not a row of dots: points along every mesh edge that lies on a crease
        pq = np.concatenate([fa[:, [i, (i + 1) % 4]] for i in range(4)] + [fa[:, [0, 2]], fa[:, [1, 3]]])
        pq = np.unique(np.sort(pq[edge[pq].all(1)], 1), axis=0)
        b = np.concatenate([V[edge]] + [V[pq[:, 0]] * (1 - t) + V[pq[:, 1]] * t for t in (.33, .67)])
        if len(b) > 100:
            b = b[np.unique(np.round(b / .0010).astype(np.int64), axis=0, return_index=True)[1]]
        o.border = b if len(b) else V[:1]
    else:
        V, F = _decimate(V, F, tris)
        o = Geo(V, F, smooth=True)
    o.src = np.array([grow[0], grow[1]], float)
    o.edge = np.zeros(len(o.v))
    _CACHE[key] = o
    return Group([(o.copy_all(), mat, None)])


def _copy_all(self):
    q = Geo(self.v.copy(), list(self.f), self.smooth)
    q.edge = None if self.edge is None else self.edge.copy()
    for k in ('border', 'src'):
        if getattr(self, k, None) is not None:
            setattr(q, k, getattr(self, k).copy())
    return q


Geo.copy_all = _copy_all


def _decimate(V, F, tris):
    import bpy
    me = bpy.data.meshes.new('ice')
    me.from_pydata([tuple(v) for v in V], [], [tuple(int(x) for x in q) for q in F])
    me.update()
    ob = bpy.data.objects.new('ice', me)
    bpy.context.scene.collection.objects.link(ob)
    m = ob.modifiers.new('d', 'DECIMATE')
    m.ratio, m.use_collapse_triangulate = min(1, tris / (2 * len(F))), True
    bpy.context.view_layer.update()
    q = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    v, f = np.array([tuple(x.co) for x in q.vertices]), [tuple(p.vertices) for p in q.polygons]
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    used = np.unique([i for t in f for i in t])
    to = np.zeros(len(v), int)
    to[used] = np.arange(len(used))
    return v[used], [tuple(int(to[i]) for i in t) for t in f]
