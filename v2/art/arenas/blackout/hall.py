"""Geometry of Blackout: the drowned turbine hall. hall.build(m, FONT) fills a neon/mesh.py Mesh.
Engine axes: x right, y up, z to the camera, metres. Groups become modules; names that start with move_, eyes_ or lamp_
belong to a node or channel of the same name in life.py."""
import math
import numpy as np
from mathutils import Vector
W, H, FAR, NEAR = 16.5, 9.2, -66.0, 10.0                 # half width, height of the wall under the vault, ends of the hall
# The two machines next to the stage are where the lamps throw the shadow of the opponent: near, plain, turned to the camera.
GEN = [((7.3, -5.75), .945)] + [((8.1, -5.75 - 11.4 * k), 1.0) for k in range(1, 5)]
S = lambda q: 'LR'[q > 0]
ring = lambda r, y, n: [(r * math.cos(q), y, -r * math.sin(q)) for q in np.linspace(0, 2 * math.pi, n + 1)[:-1]]


def floor(m):
    q = 9.0
    m.quad('floor', 'deck', (-q, 0, q), (q, 0, q), (q, 0, -q), (-q, 0, -q), (0, 0, 1, 1))
    for x0, x1, z0, z1 in ((-W, -q, FAR, NEAR), (q, W, FAR, NEAR), (-q, q, FAR, -q), (-q, q, q, NEAR)):
        k = max(1, round((z1 - z0) / 12))
        for i in range(k):
            a, b = z1 + (z0 - z1) * i / k, z1 + (z0 - z1) * (i + 1) / k
            m.quad('flood', 'flood', (x0, 0, a), (x1, 0, a), (x1, 0, b), (x0, 0, b))


def vault(m):
    """Rock arch from wall head to wall head, uneven, with ribs of sprayed concrete."""
    seg, rise = 22, 6.4
    def p(i, z):
        a = math.pi * i / seg; j = .42 * (math.sin(i * 2.1 + z * .9) + math.sin(i * 1.3 - z * 1.7 + 2) * .7 + math.sin(z * .45 + i * .5)) * max(math.sin(a), 0) ** .5
        return (math.cos(a) * (W + .2 + j * .3), H + math.sin(a) * rise + j, z)
    zs = np.linspace(NEAR, FAR, 39)
    for k in range(len(zs) - 1):
        V, F, U, L = [p(i, z) for z in (zs[k], zs[k + 1]) for i in range(seg + 1)], [], [], 2.45 / 8
        for i in range(seg):
            F.append((i, i + 1, seg + 2 + i, seg + 1 + i)); U.append([(i * L, -zs[k] / 8), ((i + 1) * L, -zs[k] / 8), ((i + 1) * L, -zs[k + 1] / 8), (i * L, -zs[k + 1] / 8)])
        m.add(f'vault{k // 13}', 'rock', V, F, U)
    for z in np.arange(NEAR - 3.5, FAR, -11.0):
        prev = None
        for i in range(17):
            a = math.pi * i / 16; q = (math.cos(a) * (W - .25), H + math.sin(a) * (rise - .55), z)
            if prev: m.bar(f'vault{min(2, int((NEAR - z) / 25.4))}', 'concrete', prev, q, 1.0, .5, (math.cos(a), math.sin(a), 0))
            prev = q


def walls(m, FONT):
    for s in (-1, 1):
        for k, z in enumerate(np.arange(NEAR, FAR, -5.5)):
            g = f'side{min(3, int((NEAR - z) / 19))}{S(s)}'
            m.box(g, 'concrete', (s * (W - .55), H / 2, z - .1), (1.1, H, 1.3), .05)                                              # pilaster
            m.box(g, 'concrete', (s * (W - .75), H - .9, z - .1), (1.5, .5, 1.5), .05)
            m.box(g, 'concrete', (s * (W + .05), H / 2, z - 2.85), (.3, H, 4.3), .0)                                             # panel
            if k % 2 == 0:                                                                                                      # grille
                m.box(g, 'dark', (s * (W - .12), 2.3, z - 2.85), (.10, 2.5, 2.4))
                for d in np.linspace(-1.1, 1.1, 9): m.box(g, 'steel', (s * (W - .19), 2.3, z - 2.85 + d), (.05, 2.5, .05))
            else:                                                                                                               # dead switch cabinets
                m.box(g, 'machine', (s * (W - .42), 1.25, z - 2.85), (.66, 2.3, 2.5), .02)
                for d in (-.75, 0, .75): m.box(g, 'dark', (s * (W - .76), 1.75, z - 2.85 + d), (.02, .55, .55), .008); m.tube(g, 'steel', [(s * (W - .77), .9, z - 2.85 + d), (s * (W - .77), 1.2, z - 2.85 + d)], .018, 4)
        L = NEAR - FAR
        for k in range(8):
            z0, z1 = NEAR - L * k / 8, NEAR - L * (k + 1) / 8; g = f'side{k // 2}{S(s)}'
            m.box(g, 'concrete', (s * (W - 1.1), 4.55, (z0 + z1) / 2), (2.2, .28, z0 - z1))                                       # gallery
            m.bar(g, 'steel', (s * (W - .8), H - .45, z0), (s * (W - .8), H - .45, z1), .5, .8); m.bar(g, 'steel', (s * (W - .8), H + .02, z0), (s * (W - .8), H + .02, z1), .12, .14)      # crane beam and rail
            for y in (5.15, 5.62): m.tube(g, 'yellow', [(s * (W - 2.12), y, z0), (s * (W - 2.12), y, z1)], .024, 6)
            for z in np.linspace(z0, z1, 6)[:-1]: m.tube(g, 'yellow', [(s * (W - 2.12), 4.69, z), (s * (W - 2.12), 5.62, z)], .024, 6)
            for y, r, mat in ((3.95, .16, 'steel'), (3.55, .09, 'machine'), (3.34, .07, 'dark')): m.tube(g, mat, [(s * (W - .62 - r), y, z0), (s * (W - .62 - r), y, z1)], r, 12)
    # far end: closed gate of the access tunnel, control room with blind windows
    m.box('end', 'concrete', (0, 8, FAR - .2), (2 * W + 2, 17, .4)); m.box('end', 'steel', (0, 3.4, FAR + .15), (8.4, 6.8, .3), .03)
    for i in range(7): m.box('end', 'steel', (-3.6 + 1.2 * i, 3.4, FAR + .36), (.16, 6.6, .16), .02)
    m.box('end', 'concrete', (-9.2, 6.2, FAR + 1.6), (9, 3.2, 3.2), .05); m.box('end', 'glass', (-9.2, 6.5, FAR + 3.23), (8, 1.5, .06))
    for i in range(8): m.box('end', 'steel', (-13.2 + 1.14 * i, 6.5, FAR + 3.27), (.07, 1.6, .09))
    m.box('near', 'concrete', (0, 8, NEAR + .2), (2 * W + 2, 17, .4))
    with m.at((0, 10.7, FAR + .06)): m.text('end', 'white', 'CAVERN 4', FONT, 2.0, .0)
    m.box('end', 'dark', (0, 7.35, FAR + .22), (.5, .34, .2), .03)                                                               # housing of the emergency lamp


def glow(m, name, mat, c, rx, ry, tilt=0.0, shear=0.0, lying=False, rings=5, seg=11):
    """Lit air: an ellipse whose strength runs from 1 in the middle to 0 at the edge. u carries that strength; life.py turns it into normals,
    because a shaft card fades with its normal. So no picture is needed."""
    V, S, a = [Vector(c)], [1.0], math.radians(tilt)
    for i in range(1, rings + 1):
        q = i / rings
        for j in range(seg): w = 2 * math.pi * (j + .5 * (i % 2)) / seg; x, y = rx * q * math.cos(w), ry * q * math.sin(w); x += shear * y; x, y = x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a); V.append(Vector(c) + (Vector((x, 0, -y)) if lying else Vector((x, y, 0)))); S.append((1 - q * q) ** 1.5)
    ix = lambda i, j: 1 + (i - 1) * seg + j % seg; F = [(0, ix(1, j), ix(1, j + 1)) for j in range(seg)]
    for i in range(1, rings):
        for j in range(seg): k = j + (i % 2); F += [(ix(i, j), ix(i + 1, k), ix(i, j + 1)), (ix(i, j + 1), ix(i + 1, k), ix(i + 1, k + 1))]
    m.add(name, mat, V, F, [[(S[k], 0) for k in f] for f in F])


def far_lights(m):
    """Three weak lights far back, so that the machines stand out as outlines: the ember of the emergency lamp, dials in the control room, moon through a slit in the vault."""
    glow(m, 'glow_moon', 'moonair', (2.9, 5.0, -35), 1.15, 9.5, -7); glow(m, 'glow_moon', 'moonair', (5.2, 3.6, -47), 10, 8.0); glow(m, 'glow_moon', 'moonair', (3.6, .14, -35), 3.4, 5.0, lying=True)
    glow(m, 'glow_ember', 'emberair', (0, 7.2, FAR + 2.0), 6.2, 4.6); m.box('glow_ember', 'ember', (0, 7.33, FAR + .335), (.34, .18, .05), .02)
    for i, x in enumerate((-9.15, -8.75, -8.3, -7.5, -7.1, -6.3, -5.85)): r = (.13, .10, .16, .10, .12, .15, .09)[i]; y = 7.02 + .05 * (i % 2); m.add('glow_dials', 'dials', [(x + r * math.cos(w), y + r * math.sin(w), FAR + 3.265) for w in [2 * math.pi * j / 8 for j in range(8)]], [tuple(range(8))], [[(1, 0)] * 8])
    glow(m, 'glow_dials', 'dialair', (-8.2, 6.9, FAR + 3.6), 5.2, 2.1)
    # Near the stage, for the moment when only one lamp is left: cold air behind the two machines, so that both halves of the picture keep an outline; their own dials, still under battery; wet concrete at their feet.
    for s_ in (-1, 1):
        glow(m, 'glow_near', 'moonair', (s_ * 10.6, 4.3, -13.5), 7.4, 5.6, s_ * 8); glow(m, 'glow_near', 'moonair', (s_ * 9.6, 3.4, -14.5), 9.5, 6.4, s_ * 4, rings=4); glow(m, 'glow_near', 'moonair', (s_ * 13.6, 2.6, -9.6), 3.2, 4.4, s_ * -5); glow(m, 'glow_near', 'moonair', (s_ * 5.2, .05, -7.6), 2.6, 3.4, lying=True)
        (x, z), k = GEN[0]; a0 = math.radians(-90) - s_ * .16; c = (s_ * x + 3.50 * k * math.cos(a0), 2.62 * k, z - 3.50 * k * math.sin(a0))
        with m.at(c, ry=math.degrees(a0) + 90):
            m.box('glow_near', 'dark', (0, 0, .06), (1.16, .40, .12), .015)
            for i, r in enumerate((.115, .085, .115)): m.add('glow_near', 'dials', [((i - 1) * .36 + r * math.cos(w), r * math.sin(w), .125) for w in [2 * math.pi * j / 20 for j in range(20)]], [tuple(range(20))], [[(1, 0)] * 20])
            for i, (r, t) in enumerate(((.115, 35), (.085, 118), (.115, 62))):
                with m.at(((i - 1) * .36, 0, .13), rz=t): m.box('glow_near', 'dark', (r * .42, 0, 0), (r * .84, .014, .006))      # needles
        glow(m, 'glow_near', 'dialair', (c[0], c[1] - .25, c[2] + .30), 1.7, 1.25, rings=4, seg=9)
        m.box('glow_near', 'ember', (s_ * 12.3, 4.86, -12.9), (.16, .10, .06), .015); glow(m, 'glow_near', 'emberair', (s_ * 12.3, 4.8, -12.8), 1.5, 1.2, rings=3, seg=8)


def generator(m, FONT, k, s):
    """One vertical machine: stator barrel with ribs and coolers, deck with railing, upper bracket, exciter dome."""
    (x, z), scale = GEN[k]; no, g, near = 2 * k + (1 if s < 0 else 2), f'gen{k}{S(s)}' if k < 2 else 'gen_far', k < 2; seg = 64 if near else 32; foot = 3.66 if k == 0 else 4.35
    polar = lambda r, a, y: (r * math.cos(a), y, -r * math.sin(a))
    with m.at((s * x, 0, z), s=scale):
        m.lathe(g, 'concrete', [(foot, -.05), (foot, .42), (foot - .07, .5), (3.35, .5)], seg)
        m.lathe(g, 'machine', [(3.60, .5), (3.60, .70), (3.40, .76), (3.40, 2.86), (3.60, 2.92), (3.60, 3.12), (3.5, 3.16), (3.0, 3.16)], seg)
        m.lathe(g, 'steel', [(3.0, 3.16), (2.96, 3.17), (1.9, 3.18)], seg)
        m.lathe(g, 'machine', [(1.9, 3.16), (1.9, 3.95), (1.78, 4.05), (1.5, 4.08), (1.5, 4.9), (1.42, 5.02), (1.2, 5.05), (1.2, 5.55), (1.05, 5.86), (.7, 6.05), (.0, 6.10)], 40 if near else 24)
        n = 28 if near else 18
        for j in range(n):
            a = 2 * math.pi * (j + .5) / n; m.box(g, 'machine', polar(3.46, a, 1.80), (.16, 2.1, .09), .012 if near else 0, ry=math.degrees(a))
            if j % 4 == 1:                                                                                                     # cooler: louvres in a frame
                b = a + math.pi / n; m.box(g, 'steel', polar(3.44, b, 1.80), (.14, 1.75, .52), .01, ry=math.degrees(b))
                if near:
                    for q in range(11): m.box(g, 'dark', polar(3.52, b, 1.10 + .14 * q), (.03, .06, .42), 0, ry=math.degrees(b))
        for j in range(8 if near else 6): a = 2 * math.pi * j / (8 if near else 6) + .2; m.ibeam(g, 'machine', polar(1.7, a, 3.42), polar(3.35, a, 3.42), .26, .46)      # upper bracket
        if near:
            for j in range(36):      # bolts, only where somebody can see them: the camera never goes behind the machine
                if math.sin(2 * math.pi * j / 36) > .35: continue
                a = 2 * math.pi * j / 36; m.tube(g, 'steel', [polar(3.53, a, 3.15), polar(3.53, a, 3.20)], .032, 6, True)
            for j in range(16): a = 2 * math.pi * j / 16; m.tube(g, 'steel', [polar(1.36, a, 5.0), polar(1.36, a, 5.09)], .035, 6, True)
        for y in (3.62, 4.08): m.tube(g, 'yellow', ring(3.5, y, 40), .022, 6, closed=True)
        for j in range(16): a = 2 * math.pi * j / 16; m.tube(g, 'yellow', [polar(3.5, a, 3.14), polar(3.5, a, 4.08)], .022, 6)
        # ladder and oil pipes on the far side of the aisle face, so the shadow side stays plain
        a0 = math.radians(180 if s > 0 else 0) + s * -.62; t = Vector((-math.sin(a0), 0, -math.cos(a0))); o = Vector(polar(3.78, a0, 0)); up = lambda y: Vector((0, y, 0))
        for d in (-.24, .24): m.tube(g, 'yellow', [o + t * d + up(.1), o + t * d + up(4.1)], .022, 6)
        for q in range(13): m.tube(g, 'yellow', [o + t * -.24 + up(.44 + .28 * q), o + t * .24 + up(.44 + .28 * q)], .014, 5)
        for d, r in ((-.75, .08), (-1.0, .055)):
            q = a0 + s * d / 3.7; m.tube(g, 'steel' if d > -.9 else 'bronze', [polar(4.5, q, 0), polar(4.5, q, .75), polar(3.75, q, .95), polar(3.75, q, 3.4), polar(2.0, q, 3.62)], r, 10)
        q = math.radians(-90) - s * .30                                                                                       # number plate towards the stage
        with m.at(polar(3.62, q, 1.95), ry=math.degrees(q) + 90):
            m.box(g, 'dark', (0, 0, -.05), (.9, 1.15, .1), .01)
            with m.at((0, 0, .012)): m.text(g, 'white', str(no), FONT, 1.1, .012)


def pelton(m):
    """A spare turbine wheel on its stand in the aisle, 3.6 m, twenty double buckets."""
    g, n = 'wheel', 20
    with m.at((-1.2, 2.06, -13.4), ry=24):
        with m.at(rx=90): m.lathe(g, 'steel', [(.0, -.36), (.30, -.36), (.34, -.30), (.34, -.16), (.62, -.12), (1.18, -.10), (1.30, -.17), (1.42, -.17), (1.42, .17), (1.30, .17), (1.18, .10), (.62, .12), (.34, .16), (.34, .30), (.30, .36), (.0, .36)], 48)
        for j in range(n):
            with m.at(rz=360 * j / n):
                with m.at((1.72, 0, 0), rz=-14):
                    for s in (-1, 1): bucket(m, g, s)
                m.box(g, 'bronze', (1.45, -.03, 0), (.22, .16, .20), .02)
                for z in (-.18, .18): m.tube(g, 'steel', [(1.36, 0, z), (1.36, 0, z * 1.16)], .035, 6, True)
        m.tube(g, 'steel', [(0, 0, -.95), (0, 0, .95)], .17, 20, True)
        for z in (-.78, .78):
            for x in (-1, 1): m.bar(g, 'yellow', (x * 1.0, -2.06, z), (x * .12, -.05, z), .16, .2)
            m.bar(g, 'yellow', (-1.25, -1.98, z), (1.25, -1.98, z), .22, .16); m.box(g, 'steel', (0, 0, z), (.56, .5, .2), .04)


def bucket(m, g, s):
    """Half a double bucket: a bowl of cells with an inner and an outer side."""
    A, C, V, F = 7, 6, [], []; ix = lambda side, i, k: side * A * C + i * C + k
    for side in (0, 1):
        for i in range(A):
            for k in range(C): u, v = i / (A - 1) * 2 - 1, k / (C - 1); deep = .17 * max(math.sin(math.pi * v), 0) ** .7 * (1 - u * u * .55); V.append((u * .29, -deep - side * .028 * (1.2 - v * .4), s * (.012 + v * .27)))
    for i in range(A - 1):
        for k in range(C - 1): F += [[ix(0, i, k), ix(0, i, k + 1), ix(0, i + 1, k + 1), ix(0, i + 1, k)][::s], [ix(1, i, k), ix(1, i + 1, k), ix(1, i + 1, k + 1), ix(1, i, k + 1)][::s]]
    rim = [(i, 0) for i in range(A)] + [(A - 1, k) for k in range(1, C)] + [(i, C - 1) for i in range(A - 2, -1, -1)] + [(0, k) for k in range(C - 2, 0, -1)]
    for (i, k), (i2, k2) in zip(rim, rim[1:] + rim[:1]): F.append([ix(0, i, k), ix(0, i2, k2), ix(1, i2, k2), ix(1, i, k)][::s])
    m.add(g, 'bronze', V, F)


def crane(m, FONT):
    """Travelling crane, stopped over the aisle; the hook hangs from it and swings."""
    g = 'crane'
    for z in (-15.0, -18.2):
        m.box(g, 'yellow', (0, 10.05, z), (2 * W - 2.0, 1.15, .55), .03); m.box(g, 'yellow', (0, 10.66, z), (2 * W - 2.0, .06, .8)); m.box(g, 'yellow', (0, 9.45, z), (2 * W - 2.0, .06, .8))
        for x in np.linspace(-13.5, 13.5, 13): m.box(g, 'yellow', (x, 10.05, z), (.05, 1.1, .74))
        for s in (-1, 1): m.box(g, 'steel', (s * (W - .85), 9.55, z), (.5, .62, 1.0), .05)
    for s in (-1, 1): m.box(g, 'yellow', (s * (W - .85), 10.0, -16.6), (.5, .8, 4.6), .03)
    m.box(g, 'machine', (2.6, 11.05, -16.6), (2.3, .9, 2.9), .05)
    with m.at((2.6, 11.55, -16.6), rz=90): m.lathe(g, 'steel', [(.0, -.95), (.55, -.95), (.55, -.85), (.42, -.83), (.42, .83), (.55, .85), (.55, .95), (.0, .95)], 28)
    with m.at((0, 10.07, -14.71)): m.text(g, 'dark', '80 t', FONT, .8, .0)
    h = 'move_hook'
    for d in (-.22, -.07, .07, .22): m.tube(h, 'steel', [(2.6 + d, 10.6, -16.6), (2.6 + d * .8, 5.9, -16.6)], .016, 5)
    m.box(h, 'yellow', (2.6, 5.6, -16.6), (.8, .75, .36), .06); m.tube(h, 'steel', [(2.6, 5.25, -16.6), (2.6, 4.95, -16.6)], .09, 10)
    m.tube(h, 'steel', [(2.6 + .27 * math.cos(q), 4.66 + .29 * math.sin(q), -16.6) for q in np.linspace(math.radians(95), math.radians(-215), 15)], [.075 + .035 * math.sin(math.pi * i / 14) for i in range(15)], 10, True)
