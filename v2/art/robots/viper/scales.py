"""VIPER's shape language: scales, blades, vertebrae, and the hood's fan geometry.

scale()     one free-standing armour scale, arched, keeled, pointed; laid over the next one
blade()     ground steel blade along a curve: fangs, claws, spines, spurs
vertebra()  link of the spine from skull to tail
Fan         surface of the open hood; web weights follow the angle between two ribs
"""
from forms import *
from kit.rig import Flex, swap


class Sheet(Loft):
    """Open patch; small tables, there are hundreds of them."""
    NU, NV = 49, 97


def smooth(pts, k=3):
    """Round a closed outline of (u, v) with a Catmull-Rom curve. A third value 1 keeps the point sharp."""
    n, out = len(pts), []
    P_ = [np.array(p[:2], float) for p in pts]
    hard = [len(p) > 2 and p[2] == 1 for p in pts]
    for i in range(n):
        b, c = P_[i], P_[(i + 1) % n]
        a = 2 * b - c if hard[i] else P_[i - 1]
        d = 2 * c - b if hard[(i + 1) % n] else P_[(i + 2) % n]
        for t in np.arange(k) / k:
            q = .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)
            out.append((*q, .0035 if t == 0 and hard[i] else .02))
    return out


HALF = {        # half outlines of scales: (u along, distance from the middle 0...5), root to tip
    'leaf': [(.0, .26), (.07, .40), (.34, .50), (.62, .47), (.84, .31), (.96, .12), (1.0, .0)],
    'throat': [(.0, .42), (.10, .49), (.52, .50), (.78, .40), (.92, .22), (1.0, .0, 1)],
    'shield': [(.0, .34), (.06, .46), (.40, .50), (.66, .44), (.87, .25), (1.0, .0, 1)],
    'long': [(.0, .22), (.05, .38), (.22, .50), (.50, .45), (.78, .25), (1.0, .0, 1)],
    'belly': [(.0, .40), (.10, .49), (.50, .50), (.80, .37), (.95, .18), (1.0, .0)],
    'round': [(.0, .30), (.06, .44), (.42, .50), (.75, .42), (.95, .20), (1.0, .0)],
}


def outline(shape, k=2):
    h = HALF[shape]
    a = [(u, .5 + d, *r) for u, d, *r in h]
    b = [(u, .5 - d, *r) for u, d, *r in h if d > 0]
    return smooth(a + b[::-1], k)


def scale(F, L, W, shape='leaf', t=.0060, arch=48, keel=.004, curl=0.0, mat='armor', groove=None, bevel=.0022, back='lip', sweep_=0.0, kw=.16, turn=33):
    """F: X root to tip, Y across, Z out. arch: half opening angle of the cross section in degrees,
    curl: how far the tip bends down (share of L), keel: height of the ridge."""
    a = math.radians(max(arch, 1))
    R0 = W / 2 / math.sin(min(a, math.pi / 2)) if arch < 90 else W / 2
    m = np.array(F)

    def fn(u, v):
        s = 2 * v - 1
        q = s * a
        x, y, z = u * L, R0 * np.sin(q), R0 * (np.cos(q) - 1)
        z = z + keel * np.clip(1 - np.abs(s) / kw, 0, 1) ** 1.2 * np.clip(1.25 - .55 * u, 0, 1)
        z = z - curl * L * u * u
        y = y + sweep_ * L * u * u
        return np.c_[x, y, z] @ m[:3, :3].T + m[:3, 3]
    S = Sheet.from_fn(fn, -1 if np.linalg.det(m[:3, :3]) > 0 else 1)
    big = min(L, W)
    if Q.radial < 1:
        return Group([(_chip(S, shape, t, L, W), mat, None)]), S
    if groove is None:
        groove = (.0072, .0026, .0014) if big > .075 else None
    with coarse(turn):
        g = Group([(plate(S, outline(shape, (3 if shape == 'belly' else 2) if turn == 33 or Q.radial >= 1 else 1), t, 0, bevel, groove=groove or None, back=back), mat, None)])
    return g, S


ROWS = {4: (0, .14, .52, .84, 1), 5: (0, .10, .36, .64, .86, 1), 7: (0, .06, .20, .40, .60, .78, .92, 1)}


def _chip(S, shape, t, L, W):
    """Game mesh of a scale: a grid cut to the outline and a folded rim. The bevel, the engraved
    border and the ridge's fine edge come from the bake. Large scales keep a real bevel."""
    o = [(u, v - .5) for u, v, *_ in outline(shape, 4) if v >= .5]
    o.sort()
    ou, od = np.array(o).T
    big = min(L, W) > .085
    us = np.array(ROWS[4 if L < .062 else 5 if L < .125 else 7], float)
    n = 2 if W < .042 else 4 if W < .125 else 6
    c = np.linspace(-1, 1, n + 1)

    def grid(b, h):
        u = np.clip(us, b / L, 1 - b / L)
        d = np.maximum(np.interp(us, ou, od) - b / W, .0)
        P_ = [S.point(np.full(n + 1, x), .5 + c * y, h) for x, y in zip(u, d)]
        P_[-1] = P_[-1][n // 2:n // 2 + 1]
        return P_
    b = .0030 if big else .0
    V, F, k = np.concatenate(grid(b, t)), [], n + 1
    r = len(us)
    for i in range(r - 2):
        F += [(i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j) for j in range(n)]
    tip = (r - 1) * k
    F += [((r - 2) * k + j, (r - 2) * k + j + 1, tip) for j in range(n)]
    loop = list(range(k)) + [i * k + n for i in range(1, r - 1)] + [tip] + [i * k for i in range(r - 2, 0, -1)]
    m, prev = len(loop), loop
    for bb, h in ([(.0, t - .0022)] if big else []) + [(.0, -.0008)]:
        G = np.concatenate(grid(bb, h))[loop]
        q = list(range(len(V), len(V) + m))
        V = np.concatenate([V, G])
        F += [(prev[(i + 1) % m], prev[i], q[i], q[(i + 1) % m]) for i in range(m)]
        prev = q
    f = F[n]
    if np.dot(np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]), S.normal(.3, .5)) < 0:
        F = [q[::-1] for q in F]
    return Geo(V, F)


def on(S, u, v, h=0.0, rot=0.0, pitch=0.0):
    """Mount frame on a loft: X along u, turned by rot in the surface, tip lifted by pitch degrees."""
    return S.frame(u, v, h) @ M(rot=(0, 0, rot)) @ M(rot=(0, -pitch, 0))


def aimed(o, x, z):
    """Frame at o with X along x and Z as close to z as possible."""
    x, z = Vector(x).normalized(), Vector(z)
    z = (z - x * z.dot(x)).normalized()
    m = Matrix((x, z.cross(x), z)).transposed().to_4x4()
    m.translation = Vector(o)
    return m


def blade(points, width, thick, side, mat='fang', n=None, edge=(1, 1), flat=.34):
    """Ground blade: points along its middle, width in the plane of the curve, thickness along
    `side`. width and thick are lists over the length; edge: how sharp the two sides are."""
    lo = Q.radial < 1
    C = curve(points, 12)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]
    n = n or max(5, int(d[-1] / (.022 if lo else .004)))
    t = np.linspace(0, 1, n)
    C = np.c_[[np.interp(t * d[-1], d, C[:, i]) for i in range(3)]].T
    T = np.gradient(C, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    s = np.array(Vector(side).normalized())
    B = np.cross(T, s)
    B /= np.linalg.norm(B, axis=1, keepdims=True)
    N = np.cross(B, T)
    prof = lambda q: _pch(np.linspace(0, 1, len(q)), np.array(q, float), t)
    w, h = prof(width) / 2, prof(thick) / 2
    e0, e1 = .05 + .55 * (1 - edge[0]), .05 + .55 * (1 - edge[1])
    sec_ = [(-1, e0), (-flat, 1), (flat, 1), (1, e1), (1, -e1), (flat, -1), (-flat, -1), (-1, -e0)]
    k = len(sec_)
    V = np.concatenate([C + B * (a * w)[:, None] + N * (b * h)[:, None] for a, b in sec_]).reshape(k, n, 3).transpose(1, 0, 2).reshape(-1, 3)
    F = [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(n - 1) for j in range(k)]
    F += [tuple(reversed(range(k))), tuple(range((n - 1) * k, n * k))]
    g = Geo(V, F)
    c = V.mean(0)
    vol = sum(np.dot(V[f[0]] - c, np.cross(V[f[1]] - c, V[f[2]] - c)) for f in F[:-2])
    if vol < 0:
        g.f = [tuple(reversed(f)) for f in g.f]
    return Group([(g, mat, None)])


def _pch(x, y, t):
    i = np.clip(np.searchsorted(x, t, side='right') - 1, 0, len(x) - 2)
    m = np.gradient(y, x)
    h = x[i + 1] - x[i]
    s = (t - x[i]) / h
    v = (1 + 2 * s) * (1 - s) ** 2 * y[i] + s * (1 - s) ** 2 * h * m[i] + s * s * (3 - 2 * s) * y[i + 1] + s * s * (s - 1) * h * m[i + 1]
    return np.clip(v, np.minimum(y[i], y[i + 1]), np.maximum(y[i], y[i + 1]))


def vertebra(r, h, spine=.05, rake=.45, wings=True, mat='steel', fin='dark', proc=0.0):
    """Spine link about Z, its spine towards -X. Drum with two flanges, a blade that rakes down,
    a pair of side lugs with ball studs. proc: length of two transverse processes, broad arms
    that carry the tilt cylinders."""
    g = Group()
    g.add(lathe([(0, -h / 2), (r * .92, -h / 2, r * .10), (r, -h * .36, r * .06), (r * .74, -h * .20, r * .10), (r * .74, h * .20, r * .10), (r, h * .36, r * .06), (r * .92, h / 2, r * .10), (0, h / 2)]), mat)
    if spine:
        p = [(-r * .55, 0, h * .18), (-r - spine * .45, 0, h * .10 - spine * rake * .35), (-r - spine, 0, h * .05 - spine * rake)]
        g.add(blade(p, [h * .95, h * .72, h * .10], [r * .62, r * .40, r * .08], (0, 1, 0), fin, edge=(.6, 1)))
    if proc:
        for s in (1, -1):
            g.add(blade([(-r * .1, s * r * .55, 0), (-r * .35, s * (r + proc * .5), h * .02), (-r * .75, s * (r + proc), -h * .16)], [h * .74, h * .52, h * .42], [r * .62, r * .46, r * .34], (1, 0, 0), 'cast', edge=(.6, .8), n=4 if Q.radial < 1 else None))
            g.add(lathe([(0, -r * .22), (r * .24, -r * .22, .001), (r * .24, r * .22, .001), (0, r * .22)], 12), 'steel', xf=M((-r * .75, s * (r + proc * .93), -h * .14), (0, 90, 0)))
    elif wings:
        for s in (1, -1):
            g.add(slab([(-h * .30, 0), (h * .30, 0), (h * .20, r * .75), (-h * .20, r * .75)], r * .42, .0016), fin,
                  xf=M((-r * .25, s * r * .72, 0)) @ Matrix(((0, 0, 1, 0), (0, s, 0, 0), (1, 0, 0, 0), (0, 0, 0, 1))))
            if Q.radial >= 1:
                g.add(P.bolt(r * .34, 'button', washer=False), None, xf=M((-r * .25, s * r * 1.46, 0), (-90 * s, 0, 0)))
    return g


# --------------------------------------------------------------------- hood
class Fan:
    """The open hood in rest space, left half: a cobra's spoon. It starts over the crown, is widest at
    the jaw and runs down the neck to the shoulders. phi: 0 to the side, 90 up; rho: metres from the
    hinge line. The ribs bow forward, so the hood is a shield around the head and shows from the side."""
    AX, AY = -.108, .024
    RIB = (50.0, 11.0, -20.0)
    LOW = -72.0
    PHI = np.array([-72, -54, -36, -20, -5, 11, 30, 50, 70, 90.])
    RAD = np.array([.100, .138, .194, .254, .294, .300, .250, .194, .164, .160])
    ZH = np.array([-72, -36, -20, 11, 50, 90.]), np.array([-.166, -.118, -.086, -.014, .050, .072])      # hinges one above the other, like a snake's neck ribs
    BOW = np.array([-72, -36, -20, 11, 50, 90.]), np.array([.10, .06, .12, .33, .36, .30])
    ARCH = np.array([-72, -20, 11, 50, 90.]), np.array([6, 20, 26, 20, 0.])                                # ribs leave the spine steeper and arch over

    def __init__(self, z):
        self.z = z

    def radius(self, phi):
        return _pch(self.PHI, self.RAD, np.asarray(phi, float))

    def mid(self, phi):
        return self.AY * np.clip((90.0 - np.asarray(phi, float)) / 30, 0, 1)            # both halves meet over the crown

    def point(self, phi, rho, h=0.0):
        phi, rho = np.broadcast_arrays(np.asarray(phi, float), np.asarray(rho, float))
        q = np.radians(phi + np.interp(phi, *self.ARCH) * (1 - rho / .25))
        x = self.AX + np.interp(phi, *self.BOW) * np.clip(rho - .02, 0, 1) + .55 * np.clip(rho - .05, 0, 1) ** 2 + h
        return np.c_[x.ravel(), (self.mid(phi) + rho * np.cos(q)).ravel(), (self.z + np.interp(phi, *self.ZH) + rho * np.sin(q)).ravel()]

    def angle(self, V):
        """phi of rest-space points (left side)."""
        y, z = V[:, 1], V[:, 2] - self.z
        phi = np.degrees(np.arctan2(z, y - self.AY))
        for _ in range(16):
            a, b = z - np.interp(phi, *self.ZH), np.maximum(y - self.mid(phi), 1e-5)
            q = np.degrees(np.arctan2(a, b)) - np.interp(phi, *self.ARCH) * (1 - np.hypot(a, b) / .25)
            phi = .5 * phi + .5 * np.clip(q, -80, 90)
        return phi


class Web(Flex):
    """Two-bone blend by angle between two ribs."""
    def __new__(cls, a, b, fan, p0, p1, flip=False):
        q = tuple.__new__(cls, (a, b, (p0, 0, 0), (p1, 0, 0)))
        q.fan, q.flip = fan, flip
        return q

    def mirrored(self):
        from kit.rig import swap
        return Web(swap(self[0]), swap(self[1]), self.fan, self[2][0], self[3][0], not self.flip)

    def weights(self, V):
        V = np.asarray(V, float) * ((1, -1, 1) if self.flip else (1, 1, 1))
        t = (self.fan.angle(V) - self[2][0]) / (self[3][0] - self[2][0])
        return np.clip(t, 0, 1)
