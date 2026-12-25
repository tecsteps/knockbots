"""Earthrise as geometry: the landing deck of a station on the rim of a crater, and what happens below it.   everything(m)
Engine axes, metres. The fight stands on the deck (y = 0); the ground lies HY below, the horizon lower than the eye, so there is black sky and Earth between the fighters.

Groups: floor, static, ground, and "node:NAME[:CHANNEL]" or "chan:CHANNEL" for all that lives. life.py reads those names and repeats the numbers in capitals."""
import math
import os, sys
import numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import figure as fig      # noqa: E402  the joints of everybody who works here

HY, EDGE = -7.7, -6.2
rnd = np.random.default_rng(5); U = rnd.uniform
CATCHER, YAW = Vector((-1.8, HY, -56.0)), 8.0                 # the old one who catches
HIP, ANKLE, BONE, WAIST, SHOULDER, UPPER, LOWER = 4.0, .35, 1.85, 4.5, (1.75, 7.35), 1.9, 2.0
BED = CATCHER + Vector((3.3, 1.75, 2.1))                         # where he sets it down: bed of the rover
POD0 = Vector((-1.8, 40, -54))                                # the falling parcel waits up here, out of everybody's light
EARTH, RE = Vector((9, -36, -600)), 74.0
PADX = Vector((-34, HY + 3.6, -96))                                 # the far landing pad
THROW = (Vector((-12.4, -1.9, -24)), Vector((-7.2, -1.9, -24)))      # two mechanics, one buggy, one wrench
DIG = Vector((-15.1, -1.9, -25.6))
WALK = ((36, -50.6, -16), (-22, -59.4, 37))                       # x0, z, x1: ways of the two who walk; build.py writes their heights to ways.json
WATCH = [Vector((5.7, -.75, -13.2)), Vector((7.0, -.35, -13.4)), Vector((8.3, -.75, -13.1))]


def card(m, g, mat, c, w, h, uv=(0, 0, 1, 1), ry=0.0):
    a = math.radians(ry); x = Vector((math.cos(a), 0, -math.sin(a))) * w / 2; y = Vector((0, h / 2, 0)); c = Vector(c); m.quad(g, mat, c - x - y, c + x - y, c + x + y, c - x + y, uv)


def ball(m, g, mat, c, r, seg=16, rings=9, y0=-1.0, y1=1.0, sy=1.0):
    a0, a1 = math.asin(y0), math.asin(y1)
    with m.at(c): m.lathe(g, mat, [(max(r * math.cos(a), 0) if abs(math.cos(a)) > 1e-4 else 0, r * sy * math.sin(a)) for a in np.linspace(a0, a1, rings)], seg)


def shell(m, g, mat, c, lv, n=2.8, seg=26):
    """Hard shell or stuffed cover: levels (y, half width, half depth, z), each a rounded rectangle, closed at both ends."""
    V, F = [], []
    for y, a, b, z in lv:
        for j in range(seg): t = 2 * math.pi * j / seg; ct, st = math.cos(t), math.sin(t); V.append((c[0] + a * math.copysign(abs(ct) ** (2 / n), ct), c[1] + y, c[2] + z - b * math.copysign(abs(st) ** (2 / n), st)))
    for i in range(len(lv) - 1): F += [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j) for j in range(seg)]
    F += [tuple(range(seg))[::-1], tuple(range((len(lv) - 1) * seg, len(lv) * seg))]; m.add(g, mat, V, F)


def bellows(m, g, a, b, r, k=5, mat='gear', seg=16):
    """Convolute joint of a space suit: rings of cloth over a bearing."""
    a, b = Vector(a), Vector(b); n = 4 * k + 1; m.tube(g, mat, [a.lerp(b, i / (n - 1)) for i in range(n)], [r * (.90 + .10 * abs(math.sin(math.pi * k * i / (n - 1)))) for i in range(n)], seg, True)


def lens(m, g, chan, c, r, tilt=0.0, deep=.5, hood=0.0):
    """Lamp: anodised housing, reflector and glass set back in it, facing +z."""
    with m.at(c, rx=tilt):
        k = 20; ring = lambda q, z: [(q * math.cos(2 * math.pi * i / k), q * math.sin(2 * math.pi * i / k), z) for i in range(k)]
        P = [(r * .98, -r * deep), (r * 1.16, -r * deep), (r * 1.22, 0), (r * 1.16, r * .10), (r * 1.02, r * .10), (r * .96, -r * .28)]; V = sum((ring(*p) for p in P), []); m.add(g, 'gear', V, [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(len(P) - 1) for j in range(k)]); m.add(g, 'gear', ring(r * 1.0, -r * deep), [tuple(range(k))[::-1]])
        m.add(chan, 'lens', ring(r * .97, -r * .26), [tuple(range(k))], [[(.5 + .49 * math.cos(2 * math.pi * i / k), .5 + .49 * math.sin(2 * math.pi * i / k)) for i in range(k)]])
        if hood: n = 12; A = np.linspace(math.radians(18), math.radians(162), n); V = [(r * 1.22 * math.cos(a), r * 1.22 * math.sin(a), 0) for a in A] + [(r * 1.28 * math.cos(a), r * 1.28 * math.sin(a), r * hood * math.sin(a) ** .6) for a in A]; F = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]; m.add(g, 'gear', V, F); m.add(g, 'gear', [(x * .95, y * .95, z) for x, y, z in V], [f[::-1] for f in F])


def cone(m, g, mat, c, r0, r1, l, seg=12):
    """Exhaust below a nozzle: v = 1 at the nozzle."""
    V = [(c[0] + r * math.cos(2 * math.pi * j / seg), y, c[2] - r * math.sin(2 * math.pi * j / seg)) for y, r in ((c[1] - l, r1), (c[1], r0)) for j in range(seg + 1)]; m.add(g, mat, V, [(j, j + 1, seg + 2 + j, seg + 1 + j) for j in range(seg)], [[(j / seg, 0), ((j + 1) / seg, 0), ((j + 1) / seg, 1), (j / seg, 1)] for j in range(seg)])


def grains(m, g, c, n, spread, speed, life, up=1.0, out=1.0, dirs=None, size=.1):
    """Dust that flies in clean arcs (sway 10): the normal is the way it goes. The numbers travel in the group's name."""
    g = f'{g}|{speed}|{life}'
    for i in range(n):
        a = U(0, 2 * math.pi) if dirs is None else math.radians(dirs + U(-28, 28)); r = spread * math.sqrt(U(0, 1)); d = Vector((math.cos(a) * out, up, math.sin(a) * out)).normalized(); x = d.orthogonal().normalized(); y = d.cross(x); p = Vector(c) + Vector((math.cos(a) * r, 0, math.sin(a) * r)); s = size / 2
        m.quad(g, 'grain', p - x * s - y * s, p + x * s - y * s, p + x * s + y * s, p - x * s + y * s, (0, 0, 1, 1))


# ------------------------------------------------------------------ the ground
def field(seed, n=512, beta=2.1, lo=2, hi=200):
    r = np.random.default_rng(seed); fy, fx = np.fft.fftfreq(n) * n, np.fft.rfftfreq(n) * n; f = np.hypot(fx[None], fy[:, None]); f[0, 0] = 1; a = np.fft.irfft2(np.fft.rfft2(r.standard_normal((n, n))) * f ** -beta * (f >= lo) * (f <= hi), s=(n, n)); return (a - a.mean()) / a.std()


ROLL, CRAG = field(1, beta=2.2, lo=2, hi=40), field(2, beta=1.7, lo=5, hi=250)
def sample(a, x, z, M=300.0):
    n = len(a); u, v = np.mod(x / M * n, n), np.mod(z / M * n, n); i, j = np.floor(u).astype(int) % n, np.floor(v).astype(int) % n; p, q = u - np.floor(u), v - np.floor(v); return (a[j, i] * (1 - p) + a[j, (i + 1) % n] * p) * (1 - q) + (a[(j + 1) % n, i] * (1 - p) + a[(j + 1) % n, (i + 1) % n] * p) * q


_c = np.random.default_rng(23)      # craters: (x, z, radius), as many small ones as the Moon has
CR = [(9, -88, 11), (-17, -78, 8.5), (24, -66, 9), (-7, -101, 6), (31, -92, 10), (-42, -88, 8), (2, -72, 3.6), (13, -56, 3.2), (-12, -62, 3.0), (44, 20, 14), (-40, 32, 11), (60, -40, 12)] + [(_c.uniform(-75, 75), -_c.uniform(44, 135), .55 * (1 - _c.random()) ** -.62) for _ in range(330)]
CR = [(x, z, min(q, 9)) if k >= 12 else (x, z, q) for k, (x, z, q) in enumerate(CR)]
CALM = [(-1.8, -55, 7), (BED.x + 8, BED.z, 5), (BED.x + 18, BED.z, 5), (BED.x + 28, BED.z, 6), (PADX.x, PADX.z, 8), (44, -80, 9), (36, -88, 5), (55, -70, 9), (18, -80, 6), (11, -67, 6.5)]


# (x0, z0, x1, z1, half width, height): walls of pushed up regolith round the houses
BERM = [(38.0, -82.2, 50.0, -77.8, 2.3, 1.9), (48.7, -72.8, 61.3, -67.2, 2.6, 2.1), (34.6, -91.0, 37.4, -85.0, 1.8, 1.5), (20.6, -86.0, 17.6, -86.6, 2.1, 1.5), (11, -67, 11, -67.01, 5.5, .75)]
def shelf(x, z):
    """The rim right behind the deck: two shelves of broken ground, left for the workshop, right for the stack of parcels. Between them the view goes down into the crater."""
    x, z = np.asarray(x, float), np.asarray(z, float); st = lambda p, q, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - p) / (q - p), 0, 1)); big, crag, fine = sample(ROLL, x * 4 + 30, z * 4), sample(CRAG, x * 2.2 + 11, z * 2.2), sample(CRAG, x * 7, z * 7 + 50)
    calm = np.ones_like(x + z)
    for cx, cz, cr in ((THROW[0].x, -24, 1.0), (THROW[1].x, -24, 1.1), (-9.8, -24.2, 2.3), (DIG.x, DIG.z, 1.1), (7, -13.2, 3.4)): calm = calm * st(.8, 1.6, np.hypot(x - cx, z - cz) / cr)
    left = np.minimum(-5.0 + .9 * big + .5 * crag - x, z + 31.5 + 1.0 * big); right = np.minimum(x - 4.2 + .7 * big + .5 * crag, z + 22.8 + .8 * big)
    top = np.where(x < 0, -1.9 + 1.05 * st(-26.2, -31.5, z) + .9 * st(-15, -22, x) * st(-20, -29, z), -2.0 + .75 * st(9, 17, x)) + (.10 * big + .075 * crag + .03 * fine) * (.25 + .75 * calm); e = np.where(x < 0, left, right); wall = st(-4.6, .5, e + .55 * crag * st(1.2, -.6, e))
    for cx, cz, cr in ((-14.2, -20.2, .9), (-6.0, -21.4, .7), (-10.6, -21.2, .5), (-17.6, -23.6, 1.3), (-8.4, -28.2, 1.0), (9.8, -18.8, 1.1), (13.4, -19.6, .8), (6.6, -19.2, .55), (12.2, -16.4, .7)): q = np.hypot(x - cx, z - cz) / cr; top = top + cr * np.where(q < 1, -.30 * (1 - q ** 2.2) + .08, .08 * np.exp(-((q - 1) / .32) ** 2)) * (q < 2.4)
    return HY - 1.2 + (top - HY + 1.2) * wall


def height(x, z):
    x, z = np.asarray(x, float), np.asarray(z, float); r = np.hypot(x, z); a = np.degrees(np.arctan2(x, -z)); st = lambda p, q, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - p) / (q - p), 0, 1)); calm = np.ones_like(r)
    for cx, cz, cr in CALM: calm = calm * st(.8, 1.7, np.hypot(x - cx, z - cz) / cr)
    big, crag = sample(ROLL, x, z), sample(CRAG, x + 40, z); h = (.62 * big + .26 * crag) * st(16, 34, r) * calm
    # the rim: walls left and right that rise in steps, with spurs, and a gap where Earth stands
    left, right = st(-10, -23, a), st(13, 27, a); side = np.maximum(left, right); wall = side * st(92, 158, r); steps = wall + .055 * np.sin(wall * 17 + big * .8); spur = np.abs(sample(ROLL, x * 1.25 + 70, z * 1.25)); h = h + steps * np.where(a < 0, 19, 17) * (1.12 - .36 * np.clip(spur, 0, 1.6) + .035 * crag) * (1 + .15 * np.sin(np.radians(a * 5) + 1.0))
    rib = np.abs(np.mod(a / 5.2 + .22 * big + .05 * crag, 1) - .5) * 2; h = h + right * st(96, 118, r) * (4.0 - 3.0 * st(26, 36, a)) * (rib ** 1.6 - .4)      # ribs down the right wall: between them the sun does not reach
    # a shoulder of the rim on the left: it keeps the sun from the plain behind it
    q = np.exp(-(((x + 47) / 10.5) ** 2 + (np.maximum(np.abs(z + 47) - 24, 0) / 11) ** 2)); h = h + q * (16.5 + 2.2 * big + 1.0 * crag)
    for hx, hz, hr, hh in ((-17, -84, 5.5, 5.5), (-9.5, -76, 3.2, 4.2), (24, -60, 5.0, 4.2), (3.5, -94, 4.5, 3.4), (33, -68, 6, 1.8)): q = np.hypot((x - hx) * .85, z - hz) / hr * (1 + .16 * crag); h = h + hh * np.exp(-q ** 2.4) * (1 + .10 * big)      # blocks thrown out of the crater: their shadows are the dark of the plain
    low = r - 112; h = h - np.where(low > 0, low * .20 + low ** 2 * .002, 0) * (1 - side) - (1 - side) * .00035 * np.minimum(r, 140) * np.abs(a) ** 1.7 * st(70, 112, r) - np.where(r > 178, (r - 178) * .5, 0)
    for ax, az, bx, bz, w, hh in BERM:
        dx, dz = bx - ax, bz - az; t = np.clip(((x - ax) * dx + (z - az) * dz) / max(dx * dx + dz * dz, 1e-6), 0, 1); q = np.hypot(x - ax - t * dx, z - az - t * dz) - w; h = h + hh * (1 + .16 * crag + .10 * big) * st(-2.6, 0, -np.maximum(q, 0)) * st(-1.2, .1, q)
    for cx, cz, cr in CR:
        q = np.hypot(x - cx, z - cz) / cr; k = (np.hypot(cx, cz) > 40) * cr; b = 0
        near = q < 2.2
        if near.any(): soft = 1 + .10 * crag; b = np.where(q < 1, -.52 * (1 - np.minimum(q * soft, 1) ** 2.4) + .10, .10 * np.exp(-((q - 1) / .34) ** 2)) * near; h = h + b * k * (.35 + .65 * calm)
    return HY + h


FAR = -150.0      # the other side of the crater, never in the picture: only its shadow is, across the plain behind the Catcher and up the right hills
def rim_top(z):
    """Height of that rim at x = FAR. The sun leaves it with .5 m less height for every metre to the right."""
    z = np.asarray(z, float); st = lambda p, q: (lambda t: t * t * (3 - 2 * t))(np.clip((z - p) / (q - p), 0, 1)); w = 1.6 * np.sin(z * .9) + 1.1 * np.sin(z * 2.3 + 1) + .5 * np.sin(z * 5.9)
    return HY - 40 + (40 + 98 + 2.2 * w + 5 * np.sin(z * .21)) * st(-17.5, -21.5) * st(-66, -58)


FENCE = [(34, -99), (46, -95), (57, -88), (66, -77), (72, -63), (76, -44)]      # and a nearer ridge, also only a shadow: it leaves the houses in the sun and blackens the wall behind them
def fence(step=.4):
    P = np.array(FENCE, float); d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; t = np.arange(0, d[-1], step); x, z = np.interp(t, d, P[:, 0]), np.interp(t, d, P[:, 1])
    return x, z, HY + 21 + 1.7 * np.sin(t * .37) + 1.0 * np.sin(t * .93 + 1) + .5 * np.sin(t * 2.7) - 14 * np.clip(1 - t / 9, 0, 1) ** 2


def ground(m):
    def sheet(g, az, rr): az = np.radians(az); X, Z = np.outer(rr, np.sin(az)), -np.outer(rr, np.cos(az)); Y = height(X, Z); n = len(az); V = np.stack([X, Y, Z], -1).reshape(-1, 3); m.add(g, 'regolith', [tuple(v) for v in V], [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(len(rr) - 1) for j in range(n - 1)])
    far = np.concatenate([np.geomspace(44, 122, 100), np.geomspace(124, 250, 20)]); sheet('ground', np.concatenate([np.arange(-30, -10, .42), np.arange(-9.9, 30.2, .30)]), far); sheet('ground2', np.array([-30, 30.]), np.array([6.0, 14, 24, 34, 44]))
    for s in (-1, 1): sheet('ground2', np.sort(s * np.concatenate([np.arange(30.1 if s > 0 else 30, 60, .9), np.arange(60, 180.1, 5.0)])), np.concatenate([[6.0, 14, 24, 34], np.geomspace(44, 122, 34), np.geomspace(126, 250, 12)]))
    k = 0; b = np.random.default_rng(31)
    while k < 620:      # stones: a few houses, some cars, many buckets; they gather at rims and at the feet of the walls
        a, r = math.radians(b.uniform(-31, 31)), 46 + 72 * b.random() ** .8; s = min(.11 * (1 - b.random()) ** -.62, 2.1); x, z = r * math.sin(a), -r * math.cos(a); k += 1
        if any(math.hypot(x - p, z - q) < w * 1.05 + s for p, q, w in CALM): continue
        if s < .16 and r > 85: s *= 1.8
        rock(m, 'ground', (x, float(height(x, z)) + s * .22, z), s)
    # wheel tracks and foot tracks: they lead the eye out to the horizon
    def trail(pts, w, mat):
        P = [Vector((x, 0, z)) for x, z in pts]; Q = []
        for i in range(len(P) - 1):
            p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]; n = max(2, int((p2 - p1).length / .9))
            for j in range(n): t = j / n; Q.append(.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
        l = 0; L, V, U_ = [], [], []
        for i, p in enumerate(Q): d = (Q[min(i + 1, len(Q) - 1)] - Q[max(i - 1, 0)]).normalized(); s = Vector((-d.z, 0, d.x)) * w / 2; l += (p - Q[i - 1]).length if i else 0; [V.append((c.x, float(height(c.x, c.z)) + .05, c.z)) for c in (p - s, p + s)]; L.append(l / (w * 2))
        m.add('ground', mat, V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(Q) - 1)], [[(0, L[i]), (1, L[i]), (1, L[i + 1]), (0, L[i + 1])] for i in range(len(Q) - 1)])
    trail([(BED.x + 32, BED.z), (BED.x + 20, BED.z + .2), (BED.x + 8, BED.z - .1), (BED.x - .6, BED.z)], 2.7, 'track'); trail([(BED.x + 6, BED.z - .4), (7.5, -62), (5.2, -72), (4.5, -84), (1.5, -97), (-1, -114)], 2.7, 'track'); trail([(-5, -62), (-10, -72), (-17, -90), (-28, -95)], 2.7, 'track')
    trail([(17.8, -79.5), (15, -74), (11.5, -72.6)], .9, 'soles'); trail([(-2.6, -53), (-7, -58), (-9, -68), (-4, -80), (0, -92)], .9, 'soles'); trail([(2.6, -51.5), (6, -50.5), (10, -56), (11, -61)], .9, 'soles')


def boulder(m, g, c, s, seed, flat=.75, seg=20, rings=11):
    """A stone near enough to be looked at: broken faces, a flat side in the powder."""
    r = np.random.default_rng(seed); W, O = r.normal(size=(7, 3)) * np.array([2.2, 2.6, 3.2, 4.0, 4.6, 5.4, 6.0])[:, None], r.uniform(0, 6.3, 7); N = r.normal(size=(9, 3)); N /= np.linalg.norm(N, axis=1)[:, None]; D = r.uniform(.62, 1.0, 9); V, F = [], []
    for j in range(rings + 1):
        e = -.55 + (math.pi / 2 + .55) * j / rings
        for i in range(seg):      # what is under the ground is as wide as the foot of the stone: no lid that hovers over its own shade
            a = 2 * math.pi * i / seg; u = max(e, .06); d = np.array([math.cos(a) * math.cos(u), math.sin(u), math.sin(a) * math.cos(u)]); q = min(1.0, float(np.min(np.where(N @ d > .05, D / np.maximum(N @ d, .05), 9)))) * (1 + (.022 * float(np.sin(W @ d + O).sum()) if e > 0 else .06)); V.append((c[0] + s * d[0] * q * 1.15, c[1] + s * (d[1] * q if e > 0 else math.sin(e)) * flat, c[2] + s * d[2] * q))
    for j in range(rings): F += [(j * seg + (i + 1) % seg, j * seg + i, (j + 1) * seg + i, (j + 1) * seg + (i + 1) % seg) for i in range(seg)]
    m.add(g, 'regolith', V, F)


def bank(m):
    """The two shelves with stones, tracks of boots and of the buggy."""
    H = lambda x, z: float(shelf(x, z)); up = lambda a, b, s: np.arange(a, b + s / 2, s)
    for X, Z in ((np.concatenate([up(-38, -20, 1.5), up(-19.6, -.4, .42)]), np.concatenate([up(-36.5, -33, .9), up(-32.4, -17.4, .46), [-15.6, -13, -10, -7.4]])), (np.concatenate([up(.4, 15.4, .46), up(16.5, 36, 1.5)]), np.concatenate([up(-28, -24.8, .9), up(-24.2, -14.8, .46), [-13, -10.4, -7.4]]))):
        n = len(X); Y = shelf(*np.meshgrid(X, Z)); m.add('bank', 'regolith', [(x, float(Y[j, i]), z) for j, z in enumerate(Z) for i, x in enumerate(X)], [(j * n + i, (j + 1) * n + i, (j + 1) * n + i + 1, j * n + i + 1) for j in range(len(Z) - 1) for i in range(n - 1)], [[(X[i + a] / 4.6, -Z[j + b] / 4.6) for a, b in ((0, 0), (0, 1), (1, 1), (1, 0))] for j in range(len(Z) - 1) for i in range(n - 1)])
    b = np.random.default_rng(77); keep = [(THROW[0].x, -24, 1.4), (THROW[1].x, -24, 1.4), (-9.8, -24.2, 2.6), (DIG.x + .6, DIG.z, 1.7), (7.2, -13.2, 3.6)]
    for k, (x, z, s) in enumerate(((-5.5, -27.4, .85), (-4.7, -25.0, .45), (-6.6, -29.6, 1.2), (-13.0, -29.8, 1.0), (-19.0, -27.5, 1.35), (-21.6, -23.5, .9), (-16.9, -21.4, .5), (5.4, -21.6, .8), (6.9, -22.2, .45), (10.9, -21.0, .75), (13.8, -21.6, 1.3), (16.6, -18.0, .8), (-3.7, -22.6, .55))): boulder(m, 'bank', (x, H(x, z) + s * .02, z), s, 100 + k)
    n = 0
    while n < 210:
        l = b.random() < .62; x = b.uniform(-22, -3.4) if l else b.uniform(4, 18); z = b.uniform(-31, -18) if l else b.uniform(-23, -16); s = min(.045 * (1 - b.random()) ** -.72, .34); n += 1
        if any(math.hypot(x - p, z - q) < w and s > .07 for p, q, w in keep) or H(x, z) < -4.6: continue
        (rock if s < .16 else lambda m, g, c, s: boulder(m, g, c, s, 300 + n, .7, 10, 5))(m, 'bank', (x, H(x, z) + s * .2, z), s)
    def strip(pts, w, mat, long):
        P = np.array(pts, float); d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; t = np.linspace(0, d[-1], max(3, int(d[-1] / .5))); X, Z = np.interp(t, d, P[:, 0]), np.interp(t, d, P[:, 1]); dx, dz = np.gradient(X), np.gradient(Z); l = np.hypot(dx, dz); V = []
        for i in range(len(t)): [V.append((X[i] + q * -dz[i] / l[i] * w / 2, H(X[i] + q * -dz[i] / l[i] * w / 2, Z[i] + q * dx[i] / l[i] * w / 2) + .025, Z[i] + q * dx[i] / l[i] * w / 2)) for q in (-1, 1)]
        m.add('bank', mat, V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(t) - 1)], [[(0, t[i] / long), (1, t[i] / long), (1, t[i + 1] / long), (0, t[i + 1] / long)] for i in range(len(t) - 1)])
    strip([(-13.2, -23.2), (-12.6, -22.6), (-9.8, -22.5), (-7.2, -22.8), (-6.4, -23.8)], .9, 'soles', 1.8); strip([(-15.6, -24.6), (-14.2, -23.6), (-12.8, -23.8)], .9, 'soles', 1.8); strip([(-6.3, -24.6), (-7.4, -26.2), (-11.0, -26.8), (-14.0, -26.0)], .9, 'soles', 1.8); strip([(5.8, -20.6), (9.5, -20.2), (14.5, -20.4), (19, -19)], .9, 'soles', 1.8); strip([(7.5, -17.6), (8.6, -19.6), (10.5, -21.0)], .9, 'soles', 1.8)
    strip([(-24, -26.4), (-19, -23.8), (-14, -22.2), (-10.8, -23.0)], 2.2, 'track', 4.4); strip([(17, -20.8), (12, -18.6), (7.6, -18.0)], 2.2, 'track', 4.4)


def rock(m, g, c, s):
    V = []; k = 7
    for j, (y, r) in enumerate(((-.5, .8), (.05, 1.0), (.5, .62))): V += [(c[0] + s * r * U(.75, 1.2) * math.cos(2 * math.pi * i / k + j * .4), c[1] + s * (y + U(-.12, .12)), c[2] + s * r * U(.75, 1.2) * math.sin(2 * math.pi * i / k + j * .4)) for i in range(k)]
    V.append((c[0], c[1] + s * .72, c[2])); F = [(j * k + (i + 1) % k, j * k + i, (j + 1) * k + i, (j + 1) * k + (i + 1) % k) for j in range(2) for i in range(k)] + [(2 * k + (i + 1) % k, 2 * k + i, 3 * k) for i in range(k)]; m.add(g, 'regolith', V, F)


# -------------------------------------------------------------------- the deck
def deck(m):
    T = 12.0; g = 'static'
    for x0, x1, z0, z1, mat in ((-15, -6, 10, 2, 'apron'), (-15, -6, 2, EDGE, 'apron'), (-6, 0, 6, EDGE, 'floor'), (0, 6, 6, EDGE, 'floor'), (6, 15, 10, 2, 'apron'), (6, 15, 2, EDGE, 'apron'), (-6, 6, 10, 6, 'apron')):
        m.quad('floor', mat, (x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1), (x0 / T + .5, .5 - z0 / T, x1 / T + .5, .5 - z1 / T))
    m.box(g, 'gear', (0, .05, EDGE - .12), (30, .10, .24), .012); m.box(g, 'hull', (0, -.40, EDGE - .30), (30, .66, .22), .04); m.box(g, 'gear', (0, -.82, EDGE - .36), (30, .16, .5))
    for k in range(13): x = -12 + 2 * k; m.box(g, 'gear', (x, .115, EDGE - .12), (.34, .05, .16), .012); m.box(f'chan:edge{k % 3}', 'amber', (x, .145, EDGE - .10), (.22, .035, .09), .01)      # lamps of the edge
    for k in range(6): x = -12.5 + 5 * k; m.bar(g, 'gear', (x, -.9, EDGE - .5), (x, HY, EDGE - 3), .22, .22, (0, 0, 1)); m.box(g, 'hazard', (x, -.40, EDGE - .42), (1.1, .34, .02), .01)
    # low rail left and right, the middle is open
    for s in (-1, 1):
        for k in range(7): x = s * (6.2 + 1.45 * k); m.tube(g, 'hull', [(x, .02, EDGE - .12), (x, .92, EDGE - .12)], .032, 8)
        m.tube(g, 'hull', [(s * 6.2, .92, EDGE - .12), (s * 14.9, .92, EDGE - .12)], .032, 8); m.tube(g, 'gear', [(s * 6.2, .5, EDGE - .12), (s * 14.9, .5, EDGE - .12)], .016, 6)
        mast(m, s * 12.6, EDGE - 1.4, s)
        # wings of the station beside the deck: only seen when the camera turns
        with m.at((s * 19.5, -1.2, 1.5)): m.tube(g, 'hull', [(0, 0, 9), (0, 0, -5.5)], 2.6, 20, True); [m.tube(g, 'gear', [(0, 0, z - .1), (0, 0, z + .1)], 2.68, 20, True) for z in (-4, 0, 4)]; [m.box(f'chan:room{(k + (s > 0)) % 3}', 'cosy', (-s * 2.52, .7, -2.2 + 2.1 * k), (.10, .5, .8), .02) for k in range(5)]
        m.box(g, 'gear', (s * 15.4, -.6, 1.9), (.8, 1.4, 16.2), .05)
    # behind the camera: the hangar they came from, its light is what the armour mirrors
    m.box(g, 'hull', (0, 4.2, 13.4), (31, 8.4, 1.0)); m.box(g, 'gear', (0, 2.6, 12.85), (12, 5.2, .2), .05); m.quad('floor', 'gear', (-16, -.02, 13.4), (16, -.02, 13.4), (16, -.02, 9.9), (-16, -.02, 9.9)); m.box(g, 'hazard', (0, 5.4, 12.8), (12.6, .4, .3), .02)
    for k in range(-3, 4): m.box('chan:hall', 'bulb', (k * 4.1, 6.9, 12.8), (2.6, .34, .12), .02)
    # the box of the deck hand, left: tools, a lamp, a plant under glass
    with m.at((-7.6, 0, -5.3), ry=16):
        m.box(g, 'hull', (0, .42, 0), (1.5, .74, .7), .05); m.box(g, 'gear', (0, .04, 0), (1.56, .08, .76), .02); m.box(g, 'hazard', (0, .42, .352), (.9, .16, .008)); [m.box(g, 'gear', (x, .80, .1), (.05, .03, .46), .01) for x in (-.55, .55)]
        with m.at((.35, .79, -.05)): m.lathe(g, 'gear', [(0, 0), (.17, 0), (.19, .10), (.15, .12)], 16); m.lathe(g, 'regolith', [(.15, .10), (0, .13)], 12); plant(m, 'node:sprout', (0, .115, 0), .30, .30, 1, 2, .4)
        m.box('chan:desk0', 'screen', (-.32, .97, -.06), (.46, .30, .03), .01); m.box(g, 'gear', (-.32, .97, -.085), (.52, .36, .03), .01)
    with m.at((8.4, 0, -5.4), ry=-14): crate(m, g, (0, .42, 0), (.95, .80, .75), 1); crate(m, g, (1.15, .30, .06), (.80, .56, .66), 2, 9); crate(m, g, (.12, 1.06, 0), (.70, .46, .56), 3, -7)


def mast(m, x, z, s):
    g = 'static'
    for q in (-1, 1): m.tube(g, 'hull', [(x + q * .35, HY, z), (x + q * .35, 9.6, z)], .07, 8); m.tube(g, 'hull', [(x + q * .35, HY, z - .6), (x, 9.6, z - .3)], .05, 7)
    for k in range(13): y = -4 + 1.05 * k; q = 1 if k % 2 else -1; m.tube(g, 'gear', [(x - q * .35, y, z), (x + q * .35, y + 1.05, z)], .028, 6)
    m.box(g, 'gear', (x, 9.7, z), (1.5, .22, .5), .04)
    for q in (-1, 1): m.box(g, 'gear', (x + q * .5, 9.35, z + .12), (.62, .42, .32), .05); m.box(f'chan:flood{0 if s < 0 else 1}', 'bulb', (x + q * .5, 9.35, z + .285), (.5, .3, .02), .01)
    card(m, f'chan:flood{0 if s < 0 else 1}', 'halo', (x, 9.35, z + .5), 3.0, 3.0)


def crate(m, g, c, s, k, ry=0.0):
    m.box(g, 'hull', c, s, .045, ry=ry)
    with m.at(c, ry=ry):
        u, v = .5 * (k % 2), .5 * (k // 2 % 2); w = min(s[0], s[1]) * .62; card(m, g, 'label', (0, 0, s[2] / 2 + .004), w, w * .62, (u + .01, v + .01, u + .49, v + .49))
        for q in (-1, 1): m.box(g, 'gear', (q * s[0] * .40, 0, 0), (.055, s[1] + .02, s[2] + .02), .008)


# ------------------------------------------------------------------ the catcher
def catcher(m):
    """Ten metres of old space hardware: hard shells under quilted covers, bellows at the joints, looms of cable, two lamps to see with. Grey dust up to the knees."""
    H, TK, SH, FT, T = 'node:hips', 'node:thigh', 'node:shin', 'static', 'node:torso'
    with m.at(CATCHER, ry=YAW):
        for i, q in enumerate((-1, 1)):
            x = q * .95
            shell(m, FT, 'dusty', (x, 0, .28), [(.02, .58, .98, 0), (.16, .62, 1.02, 0), (.20, .56, .96, 0), (.42, .52, .82, -.05), (.62, .42, .52, -.22), (.80, .36, .40, -.26)], 3.0); [m.box(FT, 'gear', (x, .08, z), (1.30, .13, .10), .02) for z in np.linspace(-.55, 1.1, 8)]; m.tube(FT, 'gear', [(x - .44, ANKLE + .1, 0), (x + .44, ANKLE + .1, 0)], .20, 16, True); m.tube(FT, 'strap', [(x - .55, .40, .62), (x, .66, .50), (x + .55, .40, .62)], .05, 6)
            g = f'{SH}{i}'; bellows(m, g, (x, ANKLE + .22, 0), (x, ANKLE + .72, 0), .40, 4, 'cuff'); shell(m, g, 'dusty', (x, 1.02, .02), [(0, .42, .42, 0), (.06, .47, .48, 0), (.45, .52, .56, .02), (.80, .46, .50, .02), (.86, .40, .42, 0)], 2.4); m.tube(g, 'gear', [(x, ANKLE, 0), (x, ANKLE + BONE, 0)], .24, 12); shell(m, g, 'hull', (x, 1.10, .50), [(0, .26, .08, 0), (.04, .29, .11, 0), (.62, .33, .12, .02), (.68, .29, .08, .02)], 4); [m.tube(g, 'strap', [(x + .53 * math.cos(a), y, .03 + .58 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 19)], .035, 5) for y in (1.22, 1.68)]
            m.tube(g, 'cable', [(x - q * .10, .8, -.46), (x - q * .16, 1.4, -.62), (x - q * .10, 2.05, -.45)], .045, 6)
            g = f'{TK}{i}'; bellows(m, g, (x, ANKLE + BONE - .28, 0), (x, ANKLE + BONE + .42, 0), .43, 5, 'cuff'); m.tube(g, 'gear', [(x - .52, ANKLE + BONE, 0), (x + .52, ANKLE + BONE, 0)], .24, 18, True); [m.tube(g, 'steel', [(x + s * .52, ANKLE + BONE, 0), (x + s * .56, ANKLE + BONE, 0)], .15, 12, True) for s in (-1, 1)]; shell(m, g, 'pad', (x, ANKLE + BONE - .20, .36), [(0, .20, .08, 0), (.05, .28, .14, 0), (.34, .30, .17, .02), (.42, .22, .08, 0)], 3)
            shell(m, g, 'foil' if q > 0 else 'mli', (x, ANKLE + BONE + .36, 0), [(0, .43, .44, 0), (.07, .50, .52, 0), (.55, .58, .62, .02), (1.10, .60, .64, 0), (1.34, .50, .54, 0), (1.42, .30, .34, 0)], 2.4); m.tube(g, 'strap', [(x + .61 * math.cos(a), 3.05, .02 + .66 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 21)], .04, 5); shell(m, g, 'hull', (x + q * .60, 2.95, .05), [(0, .10, .26, 0), (.05, .15, .30, 0), (.62, .15, .30, 0), (.68, .08, .24, 0)], 4)
        shell(m, H, 'gear', (0, 3.72, 0), [(0, .55, .50, 0), (.08, 1.05, .62, 0), (.42, 1.22, .70, 0), (.62, 1.10, .62, 0), (.70, .70, .5, 0)], 3); [m.tube(H, 'steel', [(q * 1.18, 4.0, 0), (q * 1.54, 4.0, 0)], .30, 18, True) for q in (-1, 1)]; shell(m, H, 'mli', (0, 3.70, .30), [(0, .30, .28, 0), (.10, .46, .44, 0), (.60, .50, .46, 0), (.74, .40, .32, 0)], 3); bellows(m, H, (0, 4.34, 0), (0, 4.80, 0), .74, 3, 'cuff', 22)
        # chest: a hard shell, a quilted cover with straps, instruments in front, life support behind
        shell(m, T, 'foil', (0, 4.62, 0), [(0, .78, .60, 0), (.08, .92, .70, 0), (.55, 1.06, .78, 0), (.80, 1.10, .80, 0)], 2.6); m.tube(T, 'steel', [(1.13 * math.cos(a), 5.44, .83 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 33)], .06, 7)
        shell(m, T, 'mli', (0, 5.42, 0), [(0, 1.06, .78, 0), (.10, 1.20, .88, 0), (.75, 1.38, 1.00, .02), (1.50, 1.48, 1.02, .02), (2.05, 1.36, .92, 0), (2.38, 1.00, .74, 0), (2.50, .66, .60, 0)], 3.0, 32)
        for q in (-1, 1): m.tube(T, 'strap', [(q * .62, 7.90, -.50), (q * .74, 7.95, .20), (q * .80, 7.45, .92), (q * .82, 6.6, 1.05), (q * .72, 5.6, .92)], .065, 6)
        shell(m, T, 'hull', (0, 5.86, 1.06), [(0, .62, .10, 0), (.05, .70, .20, 0), (.80, .74, .22, 0), (.88, .66, .10, 0)], 5); m.box('node:torso:desk0', 'screen', (-.34, 6.36, 1.285), (.48, .34, .015)); m.box(T, 'gear', (-.34, 6.36, 1.272), (.56, .42, .02), .008); card(m, T, 'label', (.34, 6.38, 1.29), .52, .34, (.51, .51, .99, .99)); [m.tube(T, 'steel', [(-.48 + .19 * k, 6.02, 1.26), (-.48 + .19 * k, 6.02, 1.33)], .055, 10, True) for k in range(6)]; [m.tube(f'node:torso:desk{k % 3}', 'amber', [(-.48 + .38 * k, 6.02, 1.33), (-.48 + .38 * k, 6.02, 1.34)], .035, 8, True) for k in range(3)]
        for k, (x, c) in enumerate(((-.50, 'red_a'), (.50, 'blue_a'), (.98, 'steel'))): m.tube(T, c, [(x, 7.02, .98), (x, 7.02, 1.14)], .13, 14, True); m.tube(T, 'cable', [(x, 7.02, 1.12), (x + (.16 if x > 0 else -.16), 6.75, 1.44), (x * 1.25, 6.2, 1.42), (x * 1.5 + (.2 if x > 0 else -.2), 5.75, 1.0), ((1.25 if x > 0 else -1.25), 5.65, .2), ((1.10 if x > 0 else -1.10), 5.9, -.9)], .075, 8)
        shell(m, T, 'mli', (0, 5.55, -1.45), [(0, .92, .38, 0), (.08, 1.05, .50, 0), (1.2, 1.10, .54, 0), (2.25, 1.02, .50, 0), (2.42, .78, .34, 0)], 4, 28); shell(m, T, 'foil', (0, 5.85, -1.98), [(0, .60, .06, 0), (.05, .70, .12, 0), (1.2, .70, .12, 0), (1.28, .60, .06, 0)], 5); [m.tube(T, 'steel', [(q * .86, 5.5, -1.95), (q * .86, 5.5, -1.95 + .001), (q * .86, 7.3, -1.95)], .20, 14, True) for q in (-1, 1)]; [m.box(T, 'gear', (0, 7.55, -1.98 + .02 * k), (1.3, .05, .02)) for k in range(3)]; [m.tube(T, 'steel', [(q * .5, 7.9, -1.5), (q * .5, 8.12, -1.5), (-q * .5, 8.12, -1.5)], .04, 7) for q in (1,)]
        m.lathe_at(T, 'steel', (0, 7.86, 0), [(.60, 0), (.80, .02), (.80, .12), (.70, .16), (.56, .16)], 30); bellows(m, T, (0, 7.9, 0), (0, 8.2, 0), .56, 2, 'cuff', 22)
        for q in (-1, 1): m.tube(T, 'steel', [(q * 1.34, 7.35, 0), (q * 1.50, 7.35, 0)], .56, 24, True); bellows(m, T, (q * 1.46, 7.35, 0), (q * 1.80, 7.35, 0), .50, 2, 'cuff')
        m.tube(T, 'steel', [(-.92, 7.9, -1.5), (-.98, 9.7, -1.6)], .028, 6); ball(m, 'node:torso:beacon', 'red', (-.98, 9.74, -1.6), .07, 8, 6)
        # head: a camera housing under a white cover with a sun hood; he looks with two lamps
        N = 'node:nod'; shell(m, N, 'mli', (0, 8.12, -.10), [(0, .52, .50, 0), (.10, .74, .70, 0), (.55, .92, .86, 0), (1.05, .90, .84, 0), (1.42, .70, .66, -.02), (1.58, .40, .40, -.04), (1.62, .15, .15, -.04)], 2.6, 30); shell(m, N, 'gear', (0, 8.34, .62), [(0, .70, .20, 0), (.06, .80, .30, 0), (.74, .82, .30, 0), (.80, .70, .18, 0)], 4.5); shell(m, N, 'visor', (0, 8.41, .86), [(0, .66, .06, 0), (.04, .72, .10, 0), (.60, .73, .10, 0), (.64, .66, .05, 0)], 5)
        V = [(x, 9.22 - .10 * (x / .95) ** 2 - (.05 if z > 1 else 0), z) for z in (.40, 1.34) for x in np.linspace(-.95, .95, 9)]; m.add(N, 'foil', V, [(k, k + 1, k + 10, k + 9) for k in range(8)]); m.add(N, 'gear', [(x, y - .035, z) for x, y, z in V], [(k, k + 9, k + 10, k + 1) for k in range(8)]); m.tube(N, 'steel', [V[9 + k] for k in range(9)], .03, 6)
        for q in (-1, 1): lens(m, N, f'{N}:eye', (q * .36, 8.74, 1.08), .245, 0, .9, .55); m.tube(N, 'steel', [(q * .86, 8.74, .0), (q * 1.02, 8.74, .0)], .34, 20, True); m.tube(N, 'pad', [(q * 1.0, 8.74, 0), (q * 1.10, 8.74, 0)], .26, 18, True); m.tube(N, 'cable', [(q * .98, 8.5, -.1), (q * 1.0, 8.2, -.45), (q * .7, 7.95, -.75)], .05, 7)
        lens(m, N, f'{N}:brow', (0, 9.46, .60), .13, 0, 1.6); m.tube(N, 'steel', [(1.02, 8.9, -.1), (1.08, 10.0, -.2)], .024, 6); ball(m, f'{N}:beacon', 'amber', (1.08, 10.03, -.2), .06, 8, 6); lens(m, N, f'{N}:desk1', (.0, 8.50, 1.0), .07, 0, .9)
        for i, q in enumerate((-1, 1)):
            x, y = q * SHOULDER[0], SHOULDER[1]; x += q * .28; A, F = f'node:arm{i}', f'node:fore{i}'
            shell(m, A, 'hull', (x, y - .42, 0), [(0, .36, .38, 0), (.08, .46, .50, 0), (.45, .52, .56, 0), (.80, .42, .46, 0), (.94, .20, .22, 0)], 2.3); shell(m, A, 'mli' if q < 0 else 'foil', (x, y - 1.36, 0), [(0, .33, .34, 0), (.07, .39, .41, 0), (.55, .43, .45, 0), (.98, .38, .40, 0)], 2.3); m.tube(A, 'strap', [(x + .44 * math.cos(a), y - .82, .46 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 17)], .035, 5); bellows(m, A, (x, y - UPPER - .30, 0), (x, y - UPPER + .56, 0), .35, 5, 'cuff'); m.tube(A, 'gear', [(x - .42, y - UPPER, 0), (x + .42, y - UPPER, 0)], .19, 16, True); m.tube(A, 'cable', [(x + q * .1, y - .5, -.50), (x + q * .16, y - 1.2, -.56), (x + q * .08, y - 1.9, -.42)], .05, 6)
            m.tube(F, 'gear', [(x, y - UPPER, 0), (x, y - UPPER - LOWER + .3, 0)], .17, 10); shell(m, F, 'mli', (x, y - UPPER - 1.42, 0), [(0, .34, .36, 0), (.06, .39, .41, 0), (.60, .38, .41, 0), (1.10, .31, .33, 0)], 2.4); m.tube(F, 'steel', [(x, y - UPPER - 1.50, 0), (x, y - UPPER - 1.38, 0)], .42, 24, True); shell(m, F, 'hull', (x, y - UPPER - 1.15, .38), [(0, .18, .05, 0), (.04, .22, .09, 0), (.55, .20, .09, -.03), (.60, .16, .05, -.03)], 4); mitt(m, F, Vector((x, y - UPPER - LOWER, 0)), q)


def mitt(m, g, c, q):
    """A catcher's mitt: thick stitched fingers over an anodised hand, worn grey at the tips."""
    with m.at(c, ry=-q * 55):
        shell(m, g, 'pad', (0, -.42, .04), [(0, .40, .16, .06), (.10, .54, .25, .04), (.45, .56, .30, 0), (.72, .44, .30, 0), (.84, .34, .28, 0)], 3)
        for k in range(4):
            x = -.42 + .28 * k; P = [(x * 1.0, -.30, .05), (x * 1.10, -.62, .13), (x * 1.16, -.90, .32), (x * 1.14, -1.06, .58), (x * 1.08, -1.08, .84)]; m.tube(g, 'pad', P, [.155, .165, .160, .150, .115], 12, True); m.tube(g, 'cuff', [Vector(P[1]).lerp(Vector(P[2]), t) for t in (.35, .65)], .178, 12); m.tube(g, 'cuff', [Vector(P[2]).lerp(Vector(P[3]), t) for t in (.40, .62)], .168, 12)
        m.tube(g, 'pad', [(q * -.40, .0, .1), (q * -.70, -.20, .28), (q * -.80, -.46, .52), (q * -.76, -.62, .74)], [.17, .18, .16, .12], 12, True); m.tube(g, 'strap', [(-.58, -.02, .04), (-.3, -.02, .33), (.3, -.02, .33), (.58, -.02, .04)], .045, 6)


def pod(m, g, chan, k=0, c=(0, 0, 0)):
    """One parcel from Earth, 1.9 m: round, foil skirt, straps, a label, four small jets."""
    with m.at(c):
        m.lathe(g, 'hull', [(0, -.72), (.55, -.66), (.86, -.30), (.95, .10), (.80, .52), (.45, .82), (.22, .90)], 24); m.lathe(g, 'gear', [(.22, .88), (.24, 1.02), (0, 1.02)], 14); m.lathe(g, 'foil', [(.885, -.34), (.97, -.10), (.975, .06), (.93, .12)], 24)
        for a in range(4):
            with m.at(ry=45 + 90 * a): m.box(g, 'gear', (0, .30, .86), (.09, .66, .10), .02); m.tube(g, 'gear', [(0, -.62, .62), (0, -.92, .70)], [.07, .13], 10); m.box(g, 'hazard', (0, -.40, .82), (.20, .20, .08), .02)
        u, v = .5 * (k % 2), .5 * (k // 2 % 2); card(m, g, 'label', (0, .26, .945), .82, .50, (u + .01, v + .01, u + .49, v + .49)); card(m, g, 'label', (0, .26, -.945), .82, .50, (u + .01, v + .01, u + .49, v + .49), 180)
        if chan: ball(m, f'{g}:beacon', 'amber', (0, 1.08, 0), .09, 8, 6)


def parcels(m):
    pod(m, 'node:pod', 1, 0, POD0); pod(m, 'node:cargo', 0, 0, POD0 + Vector((0, 12, 0)))
    for a in range(4):      # jets: thin blue cones, only while it brakes
        with m.at(POD0, ry=45 + 90 * a): cone(m, 'node:pod:puff', 'jet', (0, -.92, .70), .10, .26, 1.9)
    card(m, 'node:pod:puff', 'halo', POD0 + Vector((0, -1.2, .9)), 2.6, 2.0); shade(m, 'node:podshade', (POD0.x, HY + .10, POD0.z), 1.1)
    # the stack on the near ledge: today's catch, and three who give marks for it
    for i, (x, y, z) in enumerate(((5.7, -3.75, -13.2), (7.0, -3.35, -13.4), (8.3, -3.75, -13.1), (9.9, -3.75, -13.6), (5.1, -5.6, -13.4), (6.7, -5.6, -13.5), (8.4, -5.6, -13.4), (10.2, -5.6, -13.5))):
        if i > 3: continue
        crate(m, 'static', (x, y + 2.45, z), (1.28, .95, 1.3), i, U(-5, 5)); y0 = float(shelf(x, z)); m.box('static', 'gear', (x, (y + 1.98 + y0) / 2 - .2, z), (1.36, y + 1.98 - y0 + .4, 1.36), .03)
    for i, p in enumerate(WATCH): judge(m, i, p)


def suit(m, N, y, paint):
    """Body of a deck robot from the hip (height y) up: quilted cover, chest unit, pack, helmet with a gold visor and a lamp on each side. N: groups of hip, chest and helmet."""
    h_, b, n_ = N; shell(m, h_, 'gear', (0, y - .06, 0), [(0, .15, .11, 0), (.03, .20, .15, 0), (.14, .20, .15, 0), (.17, .15, .11, 0)], 3, 12); bellows(m, h_, (0, y + .06, 0), (0, y + .20, 0), .168, 2, 'gear', 10)
    shell(m, b, paint, (0, y + .15, 0), [(0, .19, .14, 0), (.03, .235, .175, 0), (.24, .275, .19, 0), (.38, .235, .165, 0), (.45, .13, .12, 0)], 2.8, 16); shell(m, b, 'mli', (0, y + .24, .195), [(0, .12, .02, 0), (.01, .14, .045, 0), (.17, .14, .045, 0), (.18, .12, .02, 0)], 5, 10); [m.tube(b, c, [(x, y + .30, .235), (x, y + .30, .255)], .018, 8, True) for x, c in ((-.07, 'pad'), (0, 'steel'), (.07, 'gear'))]; m.tube(b, 'strap', [(.262 * math.cos(a), y + .205, .188 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 17)], .022, 5)
    shell(m, b, 'mli', (0, y + .16, -.28), [(0, .18, .08, 0), (.03, .21, .11, 0), (.44, .21, .11, 0), (.48, .16, .07, 0)], 4, 12); m.box(b, 'gear', (0, y + .30, -.395), (.26, .10, .02), .006); m.tube(b, 'steel', [(.15, y + .60, -.30), (.16, y + 1.02, -.33)], .008, 4); [m.tube(b, 'gear', [(q * .15, y + .55, -.22), (q * .26, y + .50, .02), (q * .20, y + .36, .20), (q * .12, y + .33, .22)], .018, 5) for q in (-1, 1)]
    h = y + .60; m.tube(b, 'steel', [(0, h, 0), (0, h + .03, 0)], .165, 14, True); shell(m, n_, 'mli', (0, h + .02, -.02), [(0, .15, .15, 0), (.04, .175, .175, 0), (.14, .19, .19, 0), (.24, .165, .165, 0), (.31, .09, .09, 0), (.325, .03, .03, 0)], 2.2, 16); shell(m, n_, 'visor', (0, h + .06, .055), [(0, .09, .09, 0), (.03, .135, .125, 0), (.11, .150, .135, 0), (.18, .125, .115, 0), (.21, .08, .08, 0)], 2.3, 14)
    m.tube(n_, 'gear', [(.176 * math.cos(a), h + .245 - .03 * abs(math.cos(a)), .055 + .150 * math.sin(a)) for a in np.linspace(0, math.pi, 9)], .012, 5)      # rim of the sun shade
    for q in (-1, 1): lens(m, n_, f'{n_}:eye', (q * .195, h + .17, .10), .042, 0, 1.6)


def limb(m, g, pts, r, mat, joint=True):
    """Sleeve or trouser with a bellows in the joint."""
    P = [Vector(p) for p in pts]; m.tube(g, mat, [P[0], P[0].lerp(P[1], .5), P[1].lerp(P[0], .12)], [r * 1.05, r * 1.12, r * .92], 9, True); m.tube(g, mat, [P[1].lerp(P[2], .12), P[1].lerp(P[2], .5), P[2]], [r * .92, r * 1.05, r * .88], 9, True); d = (P[2] - P[0]).normalized() * r * .9; m.tube(g, 'gear' if g.startswith('live') else 'gear', [P[1] - d, P[1] - d * .4, P[1], P[1] + d * .4, P[1] + d], [r * .92, r * 1.04, r * .95, r * 1.04, r * .92], 9, True)


def person(m, n, paint, sit=False, band=None):
    """A deck robot in the rest pose of figure.py: every part hangs on its own joint. sit: thighs go forward and stay so, the lower legs swing on the group `node:legsN`."""
    g = lambda k: f'node:{n}_{k}'; suit(m, (g('hip'), g('twist'), g('nod')), fig.HIP, paint)
    def tubes(b, mat, p0, p1, r0, r1, k=9): p0, p1 = Vector(p0), Vector(p1); m.tube(b, mat, [p0, p0.lerp(p1, .18), p0.lerp(p1, .55), p1], [r0 * .92, r0 * 1.08, (r0 + r1) * .52, r1 * .94], k, True)
    for i, q in enumerate((-1, 1)):
        x = q * fig.SX; u, f = g(f'up{i}'), g(f'fo{i}'); ball(m, u, paint, (x, fig.SY, 0), .092, 12, 7); tubes(u, paint, (x, fig.SY, 0), (x, fig.SY - fig.UPPER + .04, 0), .076, .066); bellows(m, u, (x, fig.SY - fig.UPPER + .07, 0), (x, fig.SY - fig.UPPER - .06, 0), .068, 2, 'gear', 9)
        tubes(f, paint, (x, fig.SY - fig.UPPER - .03, 0), (x, fig.SY - fig.UPPER - fig.FORE + .09, 0), .064, .056); m.tube(f, 'steel', [(x, fig.SY - fig.UPPER - fig.FORE + .095, 0), (x, fig.SY - fig.UPPER - fig.FORE + .07, 0)], .062, 9, True); shell(m, f, 'gear', (x, fig.SY - fig.UPPER - fig.FORE - .055, .008), [(0, .030, .036, .012), (.03, .042, .050, .010), (.09, .045, .046, 0), (.13, .038, .038, 0)], 2.6, 10); m.tube(f, 'gear', [(x - q * .035, fig.SY - fig.UPPER - fig.FORE + .02, .03), (x - q * .062, fig.SY - fig.UPPER - fig.FORE - .03, .052)], [.020, .015], 6, True)      # glove and thumb
        if band: m.tube(u, band, [(x, fig.SY - .13, 0), (x, fig.SY - .17, 0)], .083, 9, True)
        if sit: limb(m, g('hip'), [(q * .12, fig.HIP + .01, .02), (q * .13, fig.HIP + .03, .25), (q * .13, fig.HIP + .01, .46)], .085, paint); continue
        x = q * fig.HX; t, s, o = g(f'th{i}'), g(f'sh{i}'), g(f'ft{i}'); tubes(t, paint, (x, fig.HIP, 0), (x, fig.HIP - fig.THIGH + .05, 0), .108, .088); bellows(m, t, (x, fig.HIP - fig.THIGH + .08, 0), (x, fig.HIP - fig.THIGH - .07, 0), .090, 2, 'gear', 9); m.box(t, 'dusty', (x + q * .095, fig.HIP - .20, .0), (.035, .13, .11), .012)
        tubes(s, 'dusty', (x, fig.HIP - fig.THIGH - .03, 0), (x, fig.HIP - fig.THIGH - fig.SHIN + .04, 0), .086, .074); shell(m, s, 'gear', (x, fig.HIP - fig.THIGH - .10, .062), [(0, .035, .015, 0), (.02, .055, .03, 0), (.10, .055, .03, 0), (.12, .035, .015, 0)], 3, 10)
        shell(m, o, 'dusty', (x, 0, .05), [(.0, .085, .165, 0), (.03, .092, .175, 0), (.10, .082, .125, -.03), (.165, .068, .085, -.052)], 3, 10); m.box(o, 'gear', (x, .012, .05), (.17, .024, .33), .008)
def judge(m, i, p):
    b, s = f'node:judge{i}', (1.0, 1.12, .92)[i]; paint = ('pad', 'mli', 'foil')[i]
    with m.at(p + Vector((0, (.13 - fig.HIP) * s, 0)), ry=(-14, -20, -27)[i], s=s):
        person(m, f'judge{i}', paint, True, (None, 'pad', None)[i]); y = fig.HIP - .12
        for k in (-1, 1): g = f'node:legs{i}'; limb(m, g, [(k * .13, y + .10, .50), (k * .135, y - .12, .52), (k * .135, y - .32, .53)], .08, 'dusty'); shell(m, g, 'dusty', (k * .135, y - .44, .60), [(0, .075, .16, 0), (.03, .08, .165, 0), (.09, .07, .12, -.03), (.14, .055, .07, -.06)], 3, 14)
        a, y = f'node:mark{i}', fig.HIP + .30; m.tube(a, 'steel', [(0, y - .08, .42), (0, y + .44, .42)], .018, 8, True); m.box(a, 'gear', (0, y + .54, .42), (.60, .52, .02), .006); [m.tube(a, 'steel', [(x, y + q, .43), (x, y + q, .44)], .012, 6, True) for x in (-.27, .27) for q in (.31, .77)]; u = (0, 1 / 3, 2 / 3)[i]; card(m, a, 'mark', (0, y + .54, .4315), .56, .48, (u + .01, .02, u + .323, .98))


def cast(m, g, foot, shapes, H, lift=.03):
    """The shadow of somebody who works on the spot, laid over the ground: shapes are (x along the light, half width, height from, to) of a standing body."""
    a = Vector((.86, 0, -.26)).normalized(); w = Vector((-a.z, 0, a.x)); k = math.hypot(.86, .26) / .43; V, F = [], []
    for half, y0, y1, off in shapes:
        n = max(2, int((y1 - y0) / .22) + 1); o = len(V)
        for j in range(n + 1):
            t = j / n; r = half * (1 if 0 < j < n else .72); c = foot + a * (y0 + (y1 - y0) * t) * k + w * off
            for q in (-1, 1): p = c + w * r * q; V.append((p.x, H(p.x, p.z) + lift, p.z))
        F += [(o + 2 * j, o + 2 * j + 1, o + 2 * j + 3, o + 2 * j + 2) for j in range(n)]
    m.add(g, 'shade', V, [f[::-1] for f in F], [[(.5, .5)] * 4 for _ in F])


def shade(m, g, c, r, w=1.0):
    """Shadow of a thing that moves: the bake cannot know it. Lies flat, stretched away from the sun."""
    a = math.atan2(-.26, .86); u, v = Vector((math.cos(a), 0, math.sin(a))) * r * 1.9, Vector((-math.sin(a), 0, math.cos(a))) * r * w; c = Vector(c); n = 20; m.add(g, 'shade', [c + u * math.cos(q) + v * math.sin(q) for q in np.linspace(0, -2 * math.pi, n, endpoint=False)], [tuple(range(n))], [[(.5, .5)] * n])


def rover(m):
    g = 'node:rover'; c = Vector((BED.x, HY, BED.z))
    with m.at(c):
        m.box(g, 'gear', (1.35, 1.05, 0), (5.0, .22, 1.6), .05); m.box(g, 'gear', (0, 1.55, 0), (2.3, .16, 2.0), .03); m.lathe_at(g, 'pad', (0, 1.60, 0), [(.95, 0), (1.05, .12), (.92, .16)], 20); m.box(g, 'hazard', (0, 1.32, .92), (2.3, .22, .05), .01)
        m.box(g, 'hull', (3.05, 1.75, 0), (1.4, 1.2, 1.7), .18); m.box(g, 'glass', (3.40, 2.15, 0), (.80, .66, 1.5), .15); m.box(g, 'foil', (1.75, 1.45, 0), (.9, .66, 1.5), .08); m.tube(g, 'gear', [(2.5, 2.2, -.6), (2.45, 4.0, -.6)], .035, 6); m.box('node:rover:beacon', 'amber', (2.45, 4.05, -.6), (.16, .16, .16), .04); m.box(g, 'label', (3.05, 1.72, .86), (.62, .40, .02))
        for q in (-1, 1): m.box('node:rover:lamp', 'bulb', (3.78, 1.45, q * .5), (.06, .2, .26), .02)
        for i, x in enumerate((-.65, 1.35, 3.30)):
            for z in (-1.05, 1.05): w = f'node:wheel{i}'; m.tube(w, 'gear', [(x, .62, z - .24), (x, .62, z + .24)], .62, 18, True); m.tube(w, 'hull', [(x, .62, z - .26), (x, .62, z + .26)], .24, 10, True); [m.box(w, 'foil', (x + .42 * math.cos(a), .62 + .42 * math.sin(a), z), (.12, .12, .53), .02) for a in np.linspace(0, 2 * math.pi, 6, endpoint=False)]
        grains(m, 'node:rover:wheels', (-.8, .1, 1.1), 90, .5, 4.2, 2.6, 1.0, 1.0, 180); grains(m, 'node:rover:wheels2', (3.4, .1, 1.1), 90, .5, 4.2, 2.6, 1.0, 1.0, 0)
        shade(m, 'node:rovershade', (2.3, .10, -.9), 2.4, .5)
    # its garage, right
    with m.at((33, HY, BED.z)): m.box('static', 'hull', (0, 2.6, -3.0), (9, 5.2, .6), .1); m.box('static', 'hull', (0, 2.2, 2.2), (9, 4.4, .5), .1); m.box('static', 'hull', (0, 5.2, -.4), (9.4, .5, 6.2), .1); m.box('static', 'gear', (4.3, 2.6, -.4), (.4, 5.2, 5.4)); m.box('static', 'hazard', (-4.72, 5.2, -.4), (.06, .5, 6.2)); m.box('chan:room1', 'cosy', (0, 4.85, -.4), (5, .1, .5))
    grains(m, 'chan:thud', CATCHER + Vector((0, .15, .5)), 130, 1.6, 2.6, 2.6, .9, 1.0)


# ---------------------------------------------------------------- far work, station
def buggy(m, g, c, ry):
    """The old buggy, up on a jack with one wheel turning free: tube frame, wire wheels, webbing seats, a mast, an umbrella dish."""
    with m.at(c, ry=ry, s=1.2):
        for z in (-.62, .62): m.tube(g, 'steel', [(-1.35, .55, z * .55), (-1.0, .50, z), (1.0, .50, z), (1.35, .55, z * .55)], .035, 7)
        for x in (-1.0, -.35, .35, 1.0): m.tube(g, 'steel', [(x, .50, -.62), (x, .50, .62)], .03, 6)
        m.box(g, 'gear', (.05, .54, 0), (1.5, .03, 1.16), .008); m.box(g, 'foil', (-1.12, .72, 0), (.62, .34, .92), .05); m.box(g, 'hull', (-1.36, .80, 0), (.26, .24, .52), .04); m.box(g, 'gear', (-.72, .98, 0), (.10, .26, .70), .03, 0); m.box('chan:desk2', 'amber', (-.77, 1.04, .22), (.02, .04, .08)); m.tube(g, 'steel', [(-.52, .56, 0), (-.50, .96, 0)], .022, 6); m.tube(g, 'steel', [(-.50, .96, -.11), (-.50, .96, .11)], .024, 6, True)
        for z in (-.34, .34):      # seats
            m.box(g, 'strap', (-.02, .80, z), (.44, .035, .46), .01); m.box(g, 'strap', (.24, 1.06, z), (.035, .50, .46), .01); [m.tube(g, 'steel', [(-.24, .56, z + q), (-.24, .81, z + q), (.22, .81, z + q), (.27, 1.34, z + q)], .016, 5) for q in (-.24, .24)]
        m.box(g, 'mli', (.92, .84, .1), (.50, .56, .80), .04); m.box(g, 'label', (.92, .86, .505), (.40, .26, .01)); m.box(g, 'gear', (.92, 1.15, .1), (.54, .04, .84), .01); [m.tube(g, 'steel', [(.74 + .12 * k, 1.16, -.18), (.74 + .12 * k, 1.44 + .06 * (k % 2), -.18)], .014, 5) for k in range(4)]
        m.tube(g, 'steel', [(-1.30, .92, -.36), (-1.30, 1.95, -.36)], .020, 6); V = []; n = 14
        with m.at((-1.30, 1.98, -.36), rz=28, rx=-24): m.lathe(g, 'foil', [(0, 0), (.22, .05), (.42, .17), (.43, .175), (.22, .062), (0, .012)], n); m.tube(g, 'steel', [(0, 0, 0), (0, .34, 0)], .012, 5)
        m.box(g, 'hull', (-1.42, 1.06, .34), (.20, .16, .16), .02); m.tube(g, 'steel', [(-1.36, .90, .34), (-1.40, 1.0, .34)], .016, 5); m.tube(g, 'cable', [(-1.42, .98, .34), (-1.30, .80, .50), (-.9, .60, .60), (.7, .56, .66)], .014, 5)
        for x in (-1.08, 1.08):
            for z in (-.86, .86):
                w = 'node:wheelb' if x < 0 and z > 0 else g; o = 1 if z > 0 else -1; Z = lambda d: z + o * d      # o: the side that looks away from the buggy
                m.tube(w, 'gear', [(x, .41, z - .11), (x, .41, z - .05), (x, .41, z + .05), (x, .41, z + .11)], [.375, .41, .41, .375], 18); m.tube(w, 'steel', [(x, .41, Z(-.06)), (x, .41, Z(-.10))], .16, 14, True); m.tube(w, 'hull', [(x, .41, Z(.05)), (x, .41, Z(.08)), (x, .41, Z(.11)), (x, .41, Z(.135))], [.15, .15, .10, .08], 14, True); m.tube(w, 'gear', [(x, .41, Z(.12)), (x, .41, Z(.17))], .04, 8, True)
                [m.bar(w, 'steel', (x + .12 * math.cos(a), .41 + .12 * math.sin(a), Z(.08)), (x + .38 * math.cos(a), .41 + .38 * math.sin(a), Z(.09)), .035, .02, (0, 0, 1)) for a in np.linspace(0, 2 * math.pi, 13)[:-1]]
                P = [(x + .47 * math.cos(a), .41 + .47 * math.sin(a), z) for a in np.linspace(.15, math.pi - .15, 8)]; m.add(g, 'pad', [Vector(p) + Vector((0, 0, q)) for p in P for q in (.16, -.16)], [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(7)] + [(2 * k + 2, 2 * k + 3, 2 * k + 1, 2 * k) for k in range(7)])      # fender
        m.box(g, 'hazard', (-.78, .22, .50), (.34, .10, .26), .02); m.tube(g, 'steel', [(-.78, .26, .50), (-.78, .50, .50)], .04, 8)      # the jack


def crew(m):
    H = lambda x, z: float(shelf(x, z)); body = lambda s: [(.13 * s, 0, .82 * s, .12 * s), (.13 * s, 0, .82 * s, -.12 * s), (.30 * s, .78 * s, 1.38 * s, 0), (.19 * s, 1.34 * s, 1.74 * s, 0)]
    for i, p in enumerate(THROW):
        with m.at(p, ry=90 if i == 0 else -90, s=1.2): person(m, f'thrower{i}', ('pad', 'mli')[i], band=(None, 'pad')[i])
        cast(m, f'node:shadow{i}', p, body(1.2), H)
    buggy(m, 'static', (-9.75, -1.92, -24.35), 180); cast(m, 'chan:steady', Vector((-9.75, 0, -24.35)), [(.9, .1, 1.1, 0), (.5, 1.0, 1.7, .1)], H, .02)
    with m.at(DIG, ry=62, s=1.2): person(m, 'digger', 'pad', band='strap')
    cast(m, 'node:shadow2', DIG, body(1.2), H)
    with m.at(DIG, ry=62, s=1.2):      # spade in the hands: shaft along y, blade below the origin
        w = 'node:spade'; m.tube(w, 'steel', [(0, 0, 0), (0, 1.02, 0)], .016, 7); m.tube(w, 'pad', [(-.07, 1.03, 0), (.07, 1.03, 0)], .018, 7, True); V = [(x, y, .030 * abs(x) / .11 + .01) for y in (.04, -.12, -.25) for x in (-.11, 0, .11)]; V[6:] = [(-.07, -.24, .02), (0, -.29, .0), (.07, -.24, .02)]; F = [(3 * j + i, 3 * j + i + 1, 3 * j + i + 4, 3 * j + i + 3) for j in range(2) for i in range(2)]; m.add(w, 'steel', V, F); m.add(w, 'steel', V, [f[::-1] for f in F])
    q = DIG + Vector((math.sin(math.radians(62)), 0, math.cos(math.radians(62)))) * 2.35      # the heap, and what flies on it
    for k in range(9): a = k * 2.4; r = .16 * k ** .7; x, z = q.x + r * math.cos(a), q.z + r * math.sin(a); boulder(m, 'bank', (x, H(x, z) - .12, z), .62 - .045 * k, 600 + k, .55, 12, 6)
    p = DIG + Vector((math.sin(math.radians(62)), 0, math.cos(math.radians(62)))) * 1.05; grains(m, 'node:clod:spade', p + Vector((0, .75, 0)), 60, .10, 1.9, 1.5, 1.25, 1.0, math.degrees(math.atan2(math.cos(math.radians(62)), math.sin(math.radians(62)))), .07)
    with m.at(THROW[0] + Vector((.60, 1.28, 0))):
        w = 'node:wrench'; m.box(w, 'steel', (0, 0, 0), (.74, .09, .045), .015); [m.box(w, 'steel', (q * .43 + q * .06, s_ * .085, 0), (.17, .06, .07), .015) for q in (-1, 1) for s_ in (-1, 1)]; [m.box(w, 'steel', (q * .39, 0, 0), (.08, .22, .07), .015) for q in (-1, 1)]; m.tube(w, 'pad', [(-.18, 0, 0), (.18, 0, 0)], .058, 10, True)
    # their things: a case, a reel of cable, a lamp on a tripod, a cable that runs to the deck
    for x, z, a, k in ((-13.9, -23.1, 20, 2), (-5.9, -25.2, -35, 0)): crate(m, 'static', (x, H(x, z) + .22, z), (.95, .46, .55), k, a)
    with m.at((-11.2, H(-11.2, -26.3), -26.3)): [m.tube('static', 'steel', [(0, 1.75, 0), (.62 * math.cos(a), 0, .62 * math.sin(a))], .022, 5) for a in (.4, 2.5, 4.6)]; m.tube('static', 'steel', [(0, 1.7, 0), (0, 2.5, 0)], .025, 6); lens(m, 'static', 'chan:lamp', (-.16, 2.55, .10), .13, 16, .9, .5); lens(m, 'static', 'chan:lamp', (.16, 2.55, .10), .13, 16, .9, .5)
    with m.at((-13.0, H(-13.0, -26.9) + .34, -26.9), ry=35, rx=90): m.lathe('static', 'gear', [(0, -.22), (.34, -.22), (.34, -.18), (.16, -.18), (.16, .18), (.34, .18), (.34, .22), (0, .22)], 16); m.lathe('static', 'cable', [(.27, -.17), (.27, .17)], 16)
    c = [(-11.3, -26.2), (-10.8, -25.6), (-8.4, -26.5), (-6.4, -22.4), (-7.4, -18.4), (-8.2, -14), (-8.0, -8)]; m.tube('static', 'cable', [(x, H(x, z) + .03, z) for (x0, z0), (x1, z1) in zip(c, c[1:]) for t in np.linspace(0, 1, 5)[:-1] for x, z in [(x0 + (x1 - x0) * t, z0 + (z1 - z0) * t)]], .035, 5)
    for i, (x0, z, x1) in enumerate(WALK):      # two on their way over the plain
        with m.at((0, HY, z), ry=-90 if x1 < x0 else 90, s=1.15):
            person(m, f'walk{i}', ('mli', 'pad')[i], band=('pad', None)[i])
            if i: b = 'node:walk1_twist'; m.box(b, 'mli', (0, 1.04, .46), (.50, .34, .34), .03); [m.box(b, 'gear', (q * .16, 1.04, .46), (.03, .36, .36), .006) for q in (-1, 1)]
        shade(m, f'node:walkshade{i}', (.75, HY + .06, z - .25), .9, .32)
    # far pad with a ferry that comes and goes
    with m.at(PADX):
        m.tube('static', 'gear', [(0, -.4, 0), (0, .22, 0)], 6.2, 28, True); [m.bar('static', 'gear', (5.2 * math.cos(a), -.3, 5.2 * math.sin(a)), (5.9 * math.cos(a), -4.4, 5.9 * math.sin(a)), .34, .34, (0, 0, 1)) for a in np.linspace(.3, 6.58, 8, endpoint=False)]; [m.box(f'chan:pad{k % 3}', 'amber', (5.9 * math.cos(a), .32, 5.9 * math.sin(a)), (.5, .2, .5), .05) for k, a in enumerate(np.linspace(0, 2 * math.pi, 12, endpoint=False))]
        f = 'node:ferry'; m.lathe_at(f, 'foil', (0, 1.6, 0), [(0, 0), (2.0, 0), (2.4, .5), (2.4, 1.9), (1.9, 2.3), (0, 2.3)], 8); m.lathe_at(f, 'hull', (0, 3.9, 0), [(0, 0), (1.7, 0), (1.95, .8), (1.75, 2.0), (1.0, 2.9), (0, 3.1)], 18); m.box(f, 'glass', (0, 5.5, 1.5), (1.5, .7, .6), .15); m.lathe_at(f, 'gear', (0, .8, 0), [(.95, 0), (.5, .85)], 16)
        for a in range(4):
            with m.at(ry=45 + 90 * a): m.tube(f, 'gear', [(0, 3.2, 2.1), (0, .35, 3.6)], .13, 7); m.tube(f, 'gear', [(0, 1.8, 2.1), (0, .5, 3.5)], .08, 6); m.box(f, 'hull', (0, .28, 3.65), (.9, .12, .9), .03)
        cone(m, 'node:ferry:flame', 'jet', (0, .85, 0), .8, 1.5, 7.0, 16); card(m, 'node:ferry:flame', 'halo', (0, .2, 1.0), 9, 7); m.box('node:ferry:beacon', 'red', (0, 7.1, 0), (.3, .3, .3), .05)
        shade(m, 'node:ferryshade', (0, .30, 0), 3.4); grains(m, 'chan:blast', (0, .3, 0), 420, 5, 8.0, 3.4, .22, 1.0, size=.1)


def plant(m, g, c, w, h, kind, n=2, turn=0.0):
    """Leaves from the picture of the garden (maps.leaf): two cards that both show their face to the deck (a crossed one would stand edge on), kind 0 lettuce, 1 seedling, 2 tomato on a string, 3 maize."""
    c = Vector(c)
    for k in range(n): a = turn + (k - (n - 1) / 2) * 1.0; d = Vector((math.cos(a), 0, math.sin(a))) * w / 2; m.quad(g, 'leaf', c - d, c + d, c + d + Vector((0, h, 0)), c - d + Vector((0, h, 0)), (kind / 4 + .004, .01, kind / 4 + .246, .99))


def bags(m, g, P, r=.30, l=.78, mat='dusty', seed=1):
    """Sacks of regolith along a line of points (x, y, z, heading)."""
    b = np.random.default_rng(seed)
    for x, y, z, a in P:
        with m.at((x, y, z), ry=a + b.uniform(-7, 7), rz=b.uniform(-4, 4)): k = r * b.uniform(.9, 1.08); m.tube(g, mat, [(-l / 2, 0, 0), (-l * .36, 0, 0), (0, -.02, 0), (l * .36, 0, 0), (l / 2, 0, 0)], [k * .35, k * .88, k, k * .88, k * .35], 8, True)


def station(m):
    g = 'static'
    def tube(c, l, r, ry, rooms=4, phase=0):
        with m.at(c, ry=ry):
            m.tube(g, 'hull', [(-l / 2, 0, 0), (l / 2, 0, 0)], r, 22, True); [m.tube(g, 'gear', [(x - .12, 0, 0), (x + .12, 0, 0)], r * 1.03, 22, True) for x in np.linspace(-l / 2 + .4, l / 2 - .4, 4)]
            for k in range(rooms): x = -l / 2 + l * (k + .5) / rooms; a = .35; m.box(f'chan:room{(k + phase) % 3}', 'cosy', (x, r * math.sin(a), r * math.cos(a) + .01), (l / rooms * .42, .75, .10), .03)
            for x in np.linspace(-l * .38, l * .38, 5): m.tube(g, 'hull', [(x - .05, 0, 0), (x + .05, 0, 0)], r * 1.025, 22, True)
            m.tube(g, 'mli', [(-l * .16, 0, 0), (l * .10, 0, 0)], r * 1.018, 22, True); [m.tube(g, 'gear', [(-l * .46, r * math.sin(a), r * math.cos(a) + .06), (l * .46, r * math.sin(a), r * math.cos(a) + .06)], .06, 5) for a in (.80, .92)]; m.box(g, 'gear', (l * .26, r + .15, 0), (1.5, .5, 1.1), .06); m.box(g, 'foil', (-l * .24, r + .22, 0), (1.1, .6, .9), .08); m.tube(g, 'steel', [(l * .4, r, 0), (l * .4, r + 2.4, 0)], .05, 5)
    y = HY + 3.4; tube((44.0, y, -80), 13, 2.5, -20, 6); tube((55, y + .3, -70), 14, 2.8, 24, 5, 1); tube((36.0, y - .3, -88), 7, 2.0, 62, 2, 2)
    with m.at((43.6, HY + 6.4, -81)): m.lathe(g, 'gear', [(.5, -.8), (.3, .5), (0, .5)], 12); m.lathe_at('node:dish', 'hull', (0, .7, 0), [(0, .0), (.9, .22), (1.7, .8), (1.75, .82), (.9, .30)], 26); [m.tube('node:dish', 'steel', [(1.2 * math.cos(a), 1.1, 1.2 * math.sin(a)), (0, 2.3, 0)], .03, 5) for a in (0, 2.1, 4.2)]
    # airlock towards us: the door rises, warm light falls out
    with m.at((19.0, HY, -83.5), ry=-14):
        shell(m, g, 'hull', (0, 0, -1.4), [(0, 2.0, 1.5, 0), (3.4, 2.0, 1.5, 0), (4.1, 1.5, 1.1, 0), (4.3, .8, .6, 0)], 5); m.box(g, 'hazard', (0, 3.45, .22), (2.6, .24, .06), .02); m.box('chan:lock', 'cosy', (0, 1.6, .155), (2.0, 2.9, .03)); [m.box(g, 'gear', (q * 1.15, 1.6, .22), (.22, 3.3, .24), .03) for q in (-1, 1)]
        for y_, w_ in ((.55, 2.06), (1.75, 2.06), (2.95, 2.06)): shell(m, g, 'gear', (0, y_, -1.4), [(0, w_, 1.56, 0), (.12, w_, 1.56, 0)], 5)
        for q in (-1, 1): m.tube(g, 'steel', [(q * 1.62, .7, .16), (q * 1.70, .75, .30), (q * 1.70, 2.6, .30), (q * 1.62, 2.65, .16)], .045, 6); m.tube(g, 'foil' if q < 0 else 'hull', [(q * 2.55, .35, -.9), (q * 2.55, .5, -.9), (q * 2.55, 2.3, -.9), (q * 2.55, 2.45, -.9)], [.25, .46, .46, .25], 14, True); m.tube(g, 'gear', [(q * 2.55, 2.4, -.9), (q * 2.5, 2.9, -.9), (q * 1.9, 3.1, -.9)], .06, 6); m.tube(g, 'gear', [(q * 2.1, 1.2, -.9), (q * 3.0, 1.2, -.9)], .05, 5)
        m.box(g, 'gear', (.7, 4.45, -1.5), (1.1, .45, .9), .06); m.tube(g, 'steel', [(-.9, 4.0, -1.4), (-.9, 6.4, -1.5)], .05, 5); [m.box(g, 'gear', (0, .10 - .02 * k, .75 + .55 * k), (2.0 + .3 * k, .16, .5), .02) for k in range(2)]; bags(m, g, [(q * (1.75 + .75 * k), .26 + .42 * j, .35 - .28 * k, q * -20) for q in (-1, 1) for j in range(2) for k in range(3 - j)], .27, .74, seed=5)
        m.box('node:door', 'gear', (0, 1.6, .22), (2.1, 3.0, .10), .04); m.box('chan:locklamp', 'amber', (0, 3.85, .25), (.5, .2, .1), .03); card(m, 'chan:lock', 'halo', (0, 1.4, .9), 5.0, 4.6)
    # greenhouse: the only green up here. Beds in rows under a glass dome, grow lamps above them
    with m.at((11.0, HY, -67)):
        m.lathe(g, 'hull', [(5.3, 0), (5.3, .7), (5.05, .9), (4.8, .9)], 36); rib = lambda a, b: (5.0 * math.cos(b) * math.cos(a), .85 + 4.4 * math.sin(b), 5.0 * math.cos(b) * math.sin(a)); [m.tube(g, 'steel', [rib(a, b) for b in np.linspace(0, math.pi / 2, 9)], .045, 5) for a in np.linspace(0, 2 * math.pi, 16, endpoint=False)]; [m.tube(g, 'steel', [rib(a, b) for a in np.linspace(0, 2 * math.pi, 33)], .035, 5) for b in (.42, .82, 1.2)]
        m.lathe('chan:dusk', 'pane', [(5.02 * math.cos(b), .85 + 4.42 * math.sin(b)) for b in np.linspace(0, math.pi / 2 - .05, 8)], 32)
        for k, z in enumerate((-3.0, -1.5, 0, 1.5, 3.0)):
            w = math.sqrt(4.5 ** 2 - z * z); m.box(g, 'gear', (0, 1.05, z), (2 * w, .30, .8), .03); m.box(g, 'regolith', (0, 1.19, z), (2 * w - .1, .06, .7)); m.box('chan:green', 'grow', (0, 3.15 - .12 * abs(z), z), (2 * w * .62, .05, .12))
            for q in np.arange(-w + .25, w - .15, (.62, .66, .74, .80, .56)[k]):
                j = (3, 3, 2, 2, 0)[k]; h = U(.85, 1.15) * (.52, 0, 1.45, 1.70)[j]; plant(m, g, (q + U(-.05, .05), 1.18, z + U(-.10, .10)), h * (1.35, 0, .74, .86)[j], h, j, 2, U(-.35, .35)) if U(0, 1) > .06 else None
            if k in (2, 3): m.tube(g, 'steel', [(-w + .2, 2.62, z), (w - .2, 2.62, z)], .02, 4)      # strings for the tomatoes
        bags(m, g, [(5.75 * math.cos(a), .22 + .38 * j, 5.75 * math.sin(a), 90 - math.degrees(a)) for j in range(2) for a in np.linspace(.25 + .07 * j, math.pi - .25 - .07 * j, 17 - 2 * j)], .27, 1.0, seed=8)
        for a in np.linspace(0, 2 * math.pi, 16, endpoint=False): m.bar(g, 'gear', (5.30 * math.cos(a), 0, 5.30 * math.sin(a)), (5.32 * math.cos(a), .80, 5.32 * math.sin(a)), .16, .12, (math.cos(a), 0, math.sin(a)))
        m.tube(g, 'mli', [(3.6, .55, -3.2), (4.4, .6, -5.6), (5.6, .6, -8.5), (7.2, .6, -13.5)], 1.05, 14); [m.tube(g, 'gear', [Vector((4.4 + 2.8 * t, .6, -5.6 - 7.9 * t)) + Vector((.03, 0, -.07)) * q for q in (-1, 1)], 1.11, 14, True) for t in (0, .33, .66)]
        card(m, 'chan:green', 'halo', (0, 2.4, 3.6), 11, 8)
    # sun catchers, left, turn after the sun
    for i, (x, z) in enumerate(((-15.5, -47), (-20.5, -50), (-25.8, -53))):
        y = float(height(x, z)); m.tube(g, 'gear', [(x, y, z), (x, y + 3.2, z)], .14, 8)
        with m.at((x, y + 3.4, z), ry=-48, rx=-36): m.box(g, 'gear', (0, 0, -.05), (6.2, 3.0, .08), .02); m.quad(g, 'solar', (-3, -1.4, 0), (3, -1.4, 0), (3, 1.4, 0), (-3, 1.4, 0), (0, 0, 3, 1.4))
    # small lights on the way to the horizon: how far it is
    for i in range(11): z = -64 - 4.6 * i; x = 4.6 + 2.6 * math.sin(i * .5); y = float(height(x, z)); m.tube(g, 'gear', [(x, y, z), (x, y + .9, z)], .05, 5); m.box(f'chan:way{i % 4}', 'amber', (x, y + 1.0, z), (.26, .2, .26), .03)


def sky(m):
    c, g = EARTH, 'node:earth'; n, k = 64, 32
    def globe(g, mat, r, off=0.0):
        V, F, UV = [], [], []
        for i in range(k + 1): b = math.pi * (i / k - .5); V += [(c.x + r * math.cos(b) * math.sin(2 * math.pi * j / n), c.y + r * math.sin(b), c.z + off + r * math.cos(b) * math.cos(2 * math.pi * j / n)) for j in range(n + 1)]
        for i in range(k):
            for j in range(n): q = i * (n + 1) + j; F.append((q, q + 1, q + n + 2, q + n + 1)); UV.append([(j / n, i / k), ((j + 1) / n, i / k), ((j + 1) / n, (i + 1) / k), (j / n, (i + 1) / k)])
        m.add(g, mat, V, F, UV)
    globe(g, 'earth', RE); globe('node:cshade', 'cshade', RE * 1.003, -.5); globe('node:clouds', 'cloud', RE * 1.008, .5); globe('node:earth:city', 'city', RE * 1.004); m.quad('node:earth:city', 'city', (0, HY - 3, -40), (.01, HY - 3, -40), (.01, HY - 2.99, -40), (0, HY - 2.99, -40), (0, 0, .001, .001))
    e = Vector((0, 2.3, 7)); d = (c - e).normalized(); x = d.cross(Vector((0, 1, 0))).normalized(); y = x.cross(d); p = c - d * (RE + 3); s = RE * 1.28 * (c - e - d * (RE + 3)).length / math.sqrt((c - e).length ** 2 - RE ** 2); m.quad('chan:dusk', 'dusk', p - x * s - y * s, p + x * s - y * s, p + x * s + y * s, p - x * s + y * s, (0, 0, 1, 1))
    for i in range(420):
        a, b = U(0, 2 * math.pi), math.asin(U(-.12, 1)); d = Vector((math.cos(b) * math.sin(a), math.sin(b), -math.cos(b) * math.cos(a))); x = d.cross(Vector((0, 1, .01))).normalized(); y = x.cross(d); s = 900 * .00048 * U(.7, 1) / U(.35, 1) ** .6; p = d * 900; m.quad(f'chan:star{i % 3}', 'star', p - x * s, p - y * s, p + x * s, p + y * s, (0, 0, 1, 1))
    q = np.random.default_rng(77)      # and many weak ones, thicker along the band of the galaxy that rises on the left behind the Earth
    for i in range(620):
        if i % 3: t, w = q.uniform(-1.3, 1.5), q.normal(0, .11); a, b = -.55 + .75 * t - .5 * w, .34 + .52 * t + .8 * w
        else: a, b = q.uniform(-1.3, 1.3), math.asin(q.uniform(-.02, .95))
        d = Vector((math.cos(b) * math.sin(a), math.sin(b), -math.cos(b) * math.cos(a))); x = d.cross(Vector((0, 1, .01))).normalized(); y = x.cross(d); s = 900 * .00026 * q.uniform(.7, 1.15); p = d * 899; m.quad(f'chan:star{i % 3}', 'star', p - x * s, p - y * s, p + x * s, p + y * s, (0, 0, 1, 1)) if b > -.02 else None


def everything(m):
    def lathe_at(g, mat, c, prof, seg=24, cell=None):
        with m.at(c): m.lathe(g, mat, prof, seg, cell)
    m.lathe_at = lathe_at; deck(m); catcher(m); parcels(m); rover(m); crew(m); station(m); ground(m); bank(m); sky(m)
