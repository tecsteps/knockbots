"""Geometry of Sunset Shrine. Engine axes: x right, y up, z to the camera, metres.

The terrace of a shrine above a lake. Machines come here when they have done their last shift: their pilot light goes into a
lantern boat and out on the water, under the great gate, which is an old harbour crane painted red. The largest walk into the
lake themselves and stay. Module names tell life.py what a piece does (see there).
"""
import math
import numpy as np
from mathutils import Vector
WY = -6.0                                       # the lake
EDGE = -7.0                                     # end of the terrace
SUN = Vector((-.850, .262, -.455)).normalized()  # towards the sun: low, behind left
GIANTS = ((-39, -138, 20, .98), (57, -172, 158, 1.10), (-122, -290, 60, 1.15))      # x, z, heading, size
CALF = .40
CELL = lambda x, y, w=1, h=1: (x / 4 + .003, y / 4 + .003, (x + w) / 4 - .003, (y + h) / 4 - .003)
BANNER, BIB, SHIDE, TABLET, PAPER, BOATLAMP, STRAW, GREY = (CELL(0, 1, 1, 3), CELL(1, 1, 1, 3)), CELL(0, 0), CELL(1, 0), CELL(2, 2, 2, 2), CELL(2, 1), CELL(3, 1), CELL(2, 0), CELL(3, 0)
rnd = np.random.default_rng(7)
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import figure as fig      # noqa: E402  the joints of everybody who walks here
U = lambda a, b: float(rnd.uniform(a, b))
P2 = lambda r, a: (r * math.cos(a), r * math.sin(a))


def grid(m, g, mat, f, nu, nv, tile=1.0, flip=False, uv=None):
    """Surface f(u, v) -> point for u, v in 0..1, UV in metres / tile unless uv(u, v) is given."""
    V = [f(i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)]; F, Q = [], []
    for j in range(nv):
        for i in range(nu):
            q = [j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i]
            if flip: q = q[::-1]
            F.append(tuple(q)); Q.append([uv(k % (nu + 1) / nu, k // (nu + 1) / nv) for k in q] if uv else [(V[k][0] / tile, -V[k][2] / tile) for k in q])
    m.add(g, mat, V, F, Q)


FILL = .30


def noise(x, z, s=0):
    return math.sin(x * .9 + s) * .5 + math.sin(z * 1.3 + x * .37 + s * 2.1) * .35 + math.sin(x * 2.3 - z * 1.9 + s) * .15


# -------------------------------------------------------------------- terrace
def terrace(m):
    T = 9.0
    for x0, x1 in ((-14.2, -6), (-6, 6), (6, 15.5)):                    # v = .5 of the picture is the fight lane
        for z0, z1 in ((10.0, 6.0), (6.0, EDGE + .5)): m.quad('floor', 'paving', (x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1), (x0 / T, (T / 2 - z0) / T, x1 / T, (T / 2 - z1) / T))
    # a turbine ring let into the stone: the middle of the court
    for r, w in ((2.62, .075), (2.36, .028)):
        n = 72; V = [(q * math.cos(2 * math.pi * i / n), .003, -q * math.sin(2 * math.pi * i / n)) for q in (r - w / 2, r + w / 2) for i in range(n)]
        m.add('floor', 'iron', V, [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)], [[(V[k][0] / 2, V[k][2] / 2) for k in (i, n + i, n + (i + 1) % n, (i + 1) % n)] for i in range(n)])
    for i in range(24):
        a = 2 * math.pi * i / 24; c, s = math.cos(a), math.sin(a); V = [(c * p - s * q, .003, -(s * p + c * q)) for p, q in ((2.40, -.05), (2.57, -.10), (2.57, .015), (2.40, .05))]; m.add('floor', 'iron', V, [(0, 1, 2, 3)], [[(v[0] / 2, v[2] / 2) for v in V]])
    # coping stones along the edge, a wide opening to the stairs in the middle
    for a, b in ((-14.2, -2.9), (2.9, 15.5)):
        x = a
        while x < b - .1: w = min(U(1.2, 2.0), b - x); w = b - x if b - x - w < .6 else w; m.box('near', 'rock', (x + w / 2, .02 + U(-.01, .012), EDGE + .12), (w - .012, .34, .80), .035); x += w
    for k in range(3): m.box('near', 'rock', (0, -.10 - .2 * k, EDGE + .30 - .38 * k), (5.8, .22, .5), .02)
    m.quad('near', 'rock', (-60, -9, EDGE - .22), (60, -9, EDGE - .22), (60, .1, EDGE - .22), (-60, .1, EDGE - .22))
    # low posts with a ship's chain
    for s, xs in ((-1, (2.95, 5.35, 7.75, 10.15, 12.55)), (1, (2.95, 5.35, 7.75, 10.15, 12.55, 14.9))):
        for i, x in enumerate(xs):
            with m.at((s * x, .18, EDGE + .16)): m.box('near', 'rock', (0, .30, 0), (.26, .64, .26), .03); m.box('near', 'rock', (0, .65, 0), (.32, .09, .32), .03); m.lathe('near', 'iron', [(.0, .92), (.06, .88), (.085, .80), (.05, .72), (.07, .69)][::-1], 10)
            if i + 1 < len(xs): chain(m, 'near', (s * x, .66, EDGE + .16), (s * xs[i + 1], .66, EDGE + .16), .17)


def chain(m, g, a, b, sag, link=.15, r=.014):
    a, b = Vector(a), Vector(b); n = int((b - a).length * 1.03 / (link * .72)); P = [a.lerp(b, i / n) - Vector((0, sag * 4 * (i / n) * (1 - i / n), 0)) for i in range(n + 1)]
    for i in range(n):
        c, t = (P[i] + P[i + 1]) / 2, (P[i + 1] - P[i]).normalized(); y = Vector((0, 1, 0)); s = t.cross(y).normalized(); w = (s if i % 2 else s.cross(t)) ; pts = [c + t * math.cos(q) * link * .5 + w * math.sin(q) * link * .30 for q in [2 * math.pi * k / 8 for k in range(8)]]; m.tube(g, 'iron', pts, r, 5, closed=True)


def stone_lantern(m, i, p, ry=0, s=1.0):
    """Toro. The lamp house holds the optics of an old machine instead of a flame."""
    with m.at(p, ry=ry, s=s):
        g = 'near'; hexa = lambda prof: m.lathe(g, 'rock', prof, 6)
        hexa([(.0, .0), (.52, .0), (.52, .16), (.44, .20), (.36, .30), (.24, .34)]); m.lathe(g, 'rock', [(.185, .34), (.160, .40), (.155, .78), (.185, .80), (.185, .88), (.155, .90), (.155, 1.26), (.18, 1.34)], 18); hexa([(.18, 1.32), (.40, 1.48), (.42, 1.58), (.0, 1.58)])
        for k in range(6): a = math.pi / 3 * k; m.box(g, 'rock', (.255 * math.cos(a), 1.75, .255 * math.sin(a)), (.085, .36, .085), .012, ry=-math.degrees(a))
        hexa([(.0, 1.92), (.62, 1.90), (.66, 1.98), (.40, 2.12), (.18, 2.26), (.14, 2.30), (.0, 2.30)]); m.lathe(g, 'rock', [(.07, 2.28), (.12, 2.36), (.10, 2.46), (.0, 2.56)], 10)
        m.lathe(f'lamp_toro{i}', 'lamp', [(.0, 1.60), (.13, 1.61), (.165, 1.70), (.165, 1.80), (.12, 1.89), (.0, 1.90)], 12)
        for k in range(3): a = math.pi / 3 * (k + .5) * 2; m.tube(g, 'iron', [(.17 * math.cos(q + a), 1.75 + .13 * math.sin(q * 1.0), .17 * math.sin(q + a)) for q in np.linspace(-.6, .6, 6)], .008, 4)


# ------------------------------------------------- those who are remembered here
def memorial(m, k, p, ry, s=1.0):
    """The head of a retired machine on a stone, with a red bib. Six kinds of head. Some still have a little charge left."""
    kind = k % 6; g = 'near'
    with m.at(p, ry=ry, s=s):
        m.box(g, 'rock', (0, .10, 0), (.46, .20, .40), .03); m.lathe(g, 'rock', [(.20, .18), (.165, .26), (.175, .46), (.12, .55), (.0, .56)], 12)
        y = .74
        if kind == 0: m.lathe(g, 'iron', [(.10, .54), (.17, .60), (.185, .74), (.15, .87), (.06, .93), (.0, .935)], 16); m.lathe(g, 'iron', [(.19, .70), (.205, .70), (.205, .74), (.19, .74)], 16)
        elif kind == 1: m.box(g, 'iron', (0, y, 0), (.34, .30, .28), .05); m.tube(g, 'iron', [(.12, .88, 0), (.15, 1.10, -.03)], .008, 5)
        elif kind == 2: m.lathe(g, 'iron', [(.11, .54), (.14, .58), (.14, .84), (.17, .86), (.17, .90), (.0, .97)], 14); [m.tube(g, 'iron', [(s2 * .14, .72, 0), (s2 * .20, .72, 0)], .05, 10, True) for s2 in (-1, 1)]
        elif kind == 3: m.box(g, 'iron', (0, .70, 0), (.40, .22, .26), .06); m.box(g, 'iron', (0, .84, -.02), (.26, .10, .20), .03)
        elif kind == 4: m.lathe(g, 'iron', [(.09, .54), (.19, .66), (.19, .72), (.10, .90), (.0, .92)], 8); m.lathe(g, 'iron', [(.24, .70), (.25, .72), (.24, .74)], 20)
        else: m.box(g, 'iron', (0, .72, 0), (.30, .26, .30), .11); [m.tube(g, 'iron', [(s2 * .12, .84, 0), (s2 * .19, .98, -.02)], [.02, .012], 6, True) for s2 in (-1, 1)]
        ez = {0: .180, 1: .142, 2: .140, 3: .132, 4: .165, 5: .152}[kind]; ey = {0: .75, 1: .77, 2: .74, 3: .72, 4: .73, 5: .75}[kind]
        for s2 in ((0,) if kind in (0, 2, 4) else (-1, 1)):
            r, c = (.050, Vector((0, ey, ez))) if not s2 else (.030, Vector((s2 * .075, ey, ez)))
            with m.at(c, rx=90): m.lathe(g, 'iron', [(r * 1.0, -.01), (r * 1.5, -.01), (r * 1.4, .018), (r, .022)], 12); m.lathe(f'eye_{k % 7}', 'eye', [(r, .008), (r * .6, .017), (.0, .020)], 10)
        # bib: a half round of red cloth, stirred by the wind
        n = 8; V, F, Q = [], [], []
        for j in range(4):
            for i in range(n + 1): a = math.pi * (-.12 + 1.24 * i / n); rr = .15 + .11 * j / 3; V.append((rr * math.cos(a) * 1.0, .60 - .055 * j - .012 * math.sin(3 * a), max(.06, .17 * math.sin(a) + .035 * j)))
        for j in range(3):
            for i in range(n): q = (j * (n + 1) + i, (j + 1) * (n + 1) + i, (j + 1) * (n + 1) + i + 1, j * (n + 1) + i + 1); F.append(q[::-1]); Q.append([(BIB[0] + (BIB[2] - BIB[0]) * (e % (n + 1)) / n, BIB[3] - (BIB[3] - BIB[1]) * (e // (n + 1)) / 3) for e in q[::-1]])
        m.add('cloth_bib', 'cloth', V, F, Q)


def court(m):
    stone_lantern(m, 0, (-4.25, 0, -5.75), 8); stone_lantern(m, 1, (4.55, 0, -5.85), -6)
    for k, (x, z, s) in enumerate(((-5.45, -6.05, .92), (-6.05, -5.70, 1.0), (-6.75, -6.05, .86), (-7.35, -5.55, 1.05), (5.75, -6.10, 1.0), (6.35, -5.75, .9), (6.95, -6.10, 1.04), (7.60, -5.80, .88), (8.2, -6.1, .96), (-9.4, -5.9, .95), (-10.1, -5.6, 1.05), (-10.8, -6.0, .9), (9.6, -6.0, .9), (10.4, -5.8, 1.0))): memorial(m, k, (x, .0 if z > EDGE + .55 else .18, z), U(-14, 14), s)
    # incense bowl: smoke rises from it (a vent in life.json)
    with m.at((-2.05, 0, -6.05)): m.lathe('near', 'iron', [(.0, .12), (.20, .12), (.30, .22), (.34, .38), (.31, .47), (.36, .50), (.36, .54), (.28, .54), (.26, .44), (.0, .42)], 20); [m.tube('near', 'iron', [(.22 * math.cos(a), .20, .22 * math.sin(a)), (.27 * math.cos(a), .0, .27 * math.sin(a))], [.05, .03], 7, True) for a in (.5, 2.6, 4.7)]
    # banners on bamboo poles, right and far left
    for i, (x, z, k) in enumerate(((6.55, -6.75, 1), (9.05, -6.75, 0), (11.55, -6.75, 1), (-8.9, -6.75, 0), (-11.6, -6.75, 1))): banner(m, i, (x, .1, z), BANNER[k])


def banner(m, i, p, cell, H=4.7, w=.78):
    x, y, z = p; m.tube('near', 'timber', [(x, y, z), (x, y + H, z)], [.035, .022], 7); m.tube('near', 'timber', [(x - .05, y + H - .12, z), (x + w + .06, y + H - .12, z)], .013, 5); nx, ny = 4, 16; h = w * 4.1
    grid(m, f'cloth_banner{i}', 'cloth', lambda u, v: (x + .04 + w * u, y + H - .14 - h * (1 - v), z + .03 * math.sin(5 * v + 2 * u)), nx, ny, uv=lambda u, v: (cell[0] + (cell[2] - cell[0]) * u, cell[1] + (cell[3] - cell[1]) * v))


# ------------------------------------------------------------------ bell house
def pavilion(m):
    """Right of the court: a bell made from the end of a boiler, hung in a cedar frame under a copper roof."""
    with m.at((11.6, 0, -2.4), ry=-24):
        g = 'near'; m.box(g, 'rock', (0, .22, 0), (4.8, .44, 4.4), .05); m.box(g, 'rock', (0, .09, 2.45), (2.4, .20, .5), .03)
        for x in (-1.75, 1.75):
            for z in (-1.55, 1.55): m.tube(g, 'timber', [(x * 1.05, .44, z * 1.05), (x, 3.75, z)], [.17, .15], 12); m.box(g, 'rock', (x * 1.05, .50, z * 1.05), (.5, .14, .5), .03)
        for z in (-1.55, 1.55): m.box(g, 'timber', (0, 3.35, z), (4.5, .24, .16), .02); m.box(g, 'timber', (0, 2.75, z), (4.2, .16, .12), .02)
        for x in (-1.75, 1.75): m.box(g, 'timber', (x, 3.52, 0), (.16, .24, 4.1), .02)
        m.box(g, 'timber', (0, 3.62, 0), (4.4, .30, .28), .03); roof(m, g, 3.75, 3.3, 3.0, 1.55)
        with m.at((0, 0, 0)):
            b = 'move_bell'; m.lathe(b, 'iron', [(.0, 2.92), (.30, 2.92), (.47, 2.80), (.55, 2.55), (.58, 1.75), (.66, 1.55), (.66, 1.47), (.56, 1.47), (.50, 1.8), (.46, 2.6), (.0, 2.78)], 28)
            for yy in (2.62, 2.30, 1.86): m.lathe(b, 'iron', [(.565, yy - .02), (.60, yy), (.565, yy + .02)], 28)
            m.tube(b, 'iron', [(-.12, 2.90, 0), (-.12, 3.12, 0), (0, 3.22, 0), (.12, 3.12, 0), (.12, 2.90, 0)], .035, 8)
            m.tube(b, 'iron', [(0, 3.18, 0), (0, 3.5, 0)], .03, 6)
            m.tube('move_beam', 'timber', [(-2.6, 1.95, 0), (-.74, 1.95, 0)], .11, 12, True); [m.tube('move_beam', 'straw', [(x, 1.95, 0), (x, 3.5, 0)], .014, 5) for x in (-2.2, -1.2)]
        paper_lantern(m, 0, (-2.05, 2.55, 1.85)); paper_lantern(m, 1, (2.05, 2.55, 1.85)); paper_lantern(m, 2, (-2.05, 2.55, -1.75))
        for i, x in enumerate((-1.0, .1, 1.1)): chime(m, i, (x, 2.66, 1.60))


def roof(m, g, y, hx, hz, h, mat='roof'):
    """Hipped and swept roof with ribs; eaves turn up at the corners."""
    n, k = 10, 8
    def side(ax):
        def f(u, v):
            t = 2 * u - 1; w = 1 - v; e = .36 * abs(t) ** 3 * w ** 2; q = (hx if ax % 2 == 0 else hz) * (w * .96 + .04), (hz if ax % 2 == 0 else hx) * (w * .92 + .08 if ax % 2 == 0 else w * .96 + .04); yy = y + h * (v ** 1.35) + e
            X, Z = q[0] * t * (1 if ax % 2 == 0 else 1), q[1]; a = ax * math.pi / 2; p = (X * math.cos(a) + Z * math.sin(a), yy, Z * math.cos(a) - X * math.sin(a)); return p
        return f
    for ax in range(4):
        grid(m, g, mat, side(ax), n, k, uv=lambda u, v, W=(hx if ax % 2 == 0 else hz): ((2 * u - 1) * W * (1 - v * .5) / 2.0, v * 1.6)); f = side(ax); grid(m, g, 'timber', lambda u, v: tuple(Vector(f(u, v * .55)) - Vector((0, .09, 0))), n, 3, flip=True, uv=lambda u, v: (u * 3, v))
        m.tube(g, mat, [Vector(f(1, i / 6)) + Vector((0, .05, 0)) for i in range(7)], .085, 7); m.tube(g, mat, [Vector(f(i / 10, 0)) for i in range(11)], .06, 6)
    m.lathe(g, 'iron', [(.24, y + h - .05), (.20, y + h + .22), (.10, y + h + .30), (.14, y + h + .46), (.0, y + h + .62)], 10)


def paper_lantern(m, i, p, s=1.0, g='move_lantern'):
    with m.at(p, s=s):
        c = PAPER; prof = [(.0, -.36), (.13, -.36), (.19, -.28), (.235, -.12), (.24, .05), (.21, .20), (.13, .30)]; n = 12; V, F, Q = [], [], []
        for r, y in prof[1:]: V += [(r * math.cos(2 * math.pi * k / n), y, -r * math.sin(2 * math.pi * k / n)) for k in range(n)]
        for j in range(len(prof) - 2):
            for k in range(n): q = (j * n + k, j * n + (k + 1) % n, (j + 1) * n + (k + 1) % n, (j + 1) * n + k); u0, u1 = (k % 6) / 6, (k % 6 + 1) / 6; v0, v1 = j / 5, (j + 1) / 5; L = lambda u, v: (c[0] + (c[2] - c[0]) * u, c[1] + (c[3] - c[1]) * v); F.append(q); Q.append([L(u0, v0), L(u1, v0), L(u1, v1), L(u0, v1)])
        m.add(f'{g}{i}', 'paper', V, F, Q); m.lathe(f'{g}{i}', 'iron', [(.0, -.39), (.14, -.39), (.14, -.35), (.0, -.35)], 10); m.lathe(f'{g}{i}', 'iron', [(.14, .29), (.14, .34), (.0, .34)], 10); m.tube(f'{g}{i}', 'iron', [(0, .34, 0), (0, .62, 0)], .008, 4)


def chime(m, i, p):
    """Wind bell: a hex nut, a bolt, and a strip of paper."""
    g = f'move_chime{i}'
    with m.at(p): m.tube(g, 'iron', [(0, .0, 0), (0, -.18, 0)], .004, 4); m.lathe(g, 'iron', [(.03, -.18), (.075, -.20), (.085, -.30), (.07, -.30), (.05, -.22)], 6); m.tube(g, 'iron', [(0, -.22, 0), (0, -.44, 0)], .006, 4); m.quad(g, 'cloth', (-.035, -.74, 0), (.035, -.74, 0), (.035, -.44, 0), (-.035, -.44, 0), PAPER)


# ------------------------------------------------------------------------ gate
def torii(m, g='gate', y0=0.0, flip=False):
    """An old harbour crane: riveted box legs, painted red every tenth year. Stands in the lake."""
    s = 1.0
    with m.at((2.6, WY, -52), ry=9):
        H = 11.6
        for sx in (-1, 1):
            a, b = Vector((sx * 6.0, -1.0, 0)), Vector((sx * 5.45, H, 0)); d = (b - a); n = 16
            m.tube(g, 'vermil', [a + d * i / n for i in range(n + 1)], [.92 - .16 * i / n for i in range(n + 1)], 16)
            for i in range(1, 12): c = a + d * (i / 12 + .02); m.tube(g, 'vermil', [c - d * .006, c + d * .006], .97 - .15 * i / 12, 16, True)      # flange rings
            m.tube(g, 'rock', [a, a + d * .115], [1.35, 1.12], 16, True); m.tube(g, 'dark', [a + d * .115, a + d * .20], [1.0, .98], 16, True)
            for sz in (-1, 1): m.tube(g, 'vermil', [(sx * 6.0, -1, sz * 3.0), (sx * 5.75, 5.2, sz * 2.7)], [.52, .46], 12); m.tube(g, 'rock', [(sx * 6.0, -1, sz * 3.0), (sx * 5.96, .5, sz * 2.98)], [.85, .72], 12, True); m.tube(g, 'dark', [(sx * 5.74, 5.2, sz * 2.7), (sx * 5.72, 5.6, sz * 2.68)], [.60, .56], 12, True)
            for yy in (1.9, 4.3): m.box(g, 'vermil', (sx * 5.88, yy, 0), (.34, .5, 6.6), .04)
        m.box(g, 'vermil', (0, 9.25, 0), (14.6, 1.0, .72), .05); [m.box(g, 'vermil', (x, 9.25, 0), (.12, 1.12, .86), .02) for x in np.linspace(-6.9, 6.9, 13)]
        # top beams, rising to the ends
        def top(y, h, dz, L, mat):
            n = 18; bend = lambda t: 1.05 * abs(t) ** 2.4
            for i in range(n): t0, t1 = -1 + 2 * i / n, -1 + 2 * (i + 1) / n; V = []; [V.extend([(L * t * (1 + (.03 if o > 0 else 0)), y + bend(t) + o * h / 2, zz * dz / 2) for o, zz in ((-1, 1), (1, 1), (1, -1), (-1, -1))]) for t in (t0, t1)]; F = [(0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)] + ([(0, 1, 2, 3)] if i == 0 else []) + ([(7, 6, 5, 4)] if i == n - 1 else []); m.add(g, mat, V, F)
        top(H + .30, .95, 1.0, 9.3, 'vermil'); top(H + 1.02, .55, 1.5, 9.9, 'dark')
        m.box(g, 'vermil', (0, 10.45, 0), (.7, 1.5, .6), .04)
        with m.at((0, 10.45, .42), rx=-8): m.box(g, 'dark', (0, 0, 0), (1.75, 1.9, .10), .03); m.quad(g, 'cloth', (-.78, -.86, .06), (.78, -.86, .06), (.78, .86, .06), (-.78, .86, .06), TABLET)
        # what it was: ladder, patches of other paint, number plate, hook, insulators, power lines
        for sz in (-.22, .22): m.tube(g, 'iron', [(-6.75, .6, sz), (-6.15, 11.4, sz)], .05, 5)
        for i in range(26): t = i / 25; m.tube(g, 'iron', [(-6.72 + .56 * t, 1.0 + 10.2 * t, -.22), (-6.72 + .56 * t, 1.0 + 10.2 * t, .22)], .035, 4)
        for sx, y, w, h, mt in ((-1, 6.4, 1.0, 1.5, 'roof'), (1, 3.2, 1.1, 1.2, 'iron'), (1, 7.6, .9, 1.1, 'roof'), (-1, 3.0, .9, .9, 'iron')): x = sx * (6.0 - .55 * (y + 1) / 12.6); m.box(g, mt, (x, y, .80), (w, h, .22), .03); [m.box(g, 'dark', (x + a * w * .4, y + b * h * .4, .93), (.09, .09, .05)) for a in (-1, 1) for b in (-1, 1)]
        for x, w, mt in ((-3.6, 1.5, 'iron'), (3.9, 1.9, 'roof')): m.box(g, mt, (x, 9.25, .40), (w, .74, .14), .02)
        m.tube(g, 'dark', [(4.4, 8.8, 0), (4.4, 6.3, 0)], .045, 5); m.box(g, 'iron', (4.4, 6.1, 0), (.5, .6, .3), .06); m.tube(g, 'iron', [(4.4, 5.8, 0), (4.4, 5.45, 0), (4.62, 5.2, 0), (4.4, 4.95, 0), (4.14, 5.15, 0)], .085, 7)
        for sx in (-1, 1):
            for k in range(3): x = sx * (8.9 - 1.0 * k); y = H + 1.75 + .5 * (1 - k * .4); m.tube(g, 'iron', [(x, y - .5, 0), (x, y + .5, 0)], .07, 6); [m.tube(g, 'roof', [(x, y + .1 + .17 * j, 0), (x, y + .15 + .17 * j, 0), (x, y + .2 + .17 * j, 0)], [.08, .20, .08], 9) for j in range(3)]; m.cable(g, 'dark', (x, y + .6, 0), ((-46, 17.5, -78 - 3 * k) if sx < 0 else (52 + 2 * k, 17.0, -30 - 3 * k)), 3.0 + .5 * k, r=.055, n=18, seg=4)
        rope(m, g if flip else 'move_rope', (-5.3, 8.55, .75), (5.3, 8.55, .75), 1.35, .34)


def rope(m, g, a, b, sag, r):
    """Sacred rope: three strands of crane cable, thick in the middle, with paper streamers and tassels."""
    a, b = Vector(a), Vector(b); n = 40; mid = [a.lerp(b, i / n) - Vector((0, sag * 4 * (i / n) * (1 - i / n), 0)) for i in range(n + 1)]
    for k in range(3): m.tube(g, 'straw', [mid[i] + Vector((0, math.cos(i * .62 + k * 2.094), math.sin(i * .62 + k * 2.094))) * r * .46 * (.35 + .65 * math.sin(math.pi * i / n) ** .7) for i in range(n + 1)], [r * .55 * (.35 + .65 * math.sin(math.pi * i / n) ** .7) for i in range(n + 1)], 7)
    cl = 'cloth_shide' if g == 'move_rope' else g
    for f in (.14, .32, .5, .68, .86): c = mid[int(f * n)]; m.quad(cl, 'cloth', c + Vector((-.55, -2.1, .1)), c + Vector((.55, -2.1, .1)), c + Vector((.55, -.2, .1)), c + Vector((-.55, -.2, .1)), SHIDE)
    for f in (.23, .41, .59, .77): c = mid[int(f * n)]; m.tube(g, 'straw', [c - Vector((0, .15, 0)), c - Vector((0, .6, 0)), c - Vector((0, 1.5, 0))], [.10, .20, .30], 9, True)


# ------------------------------------------------------------------- the giants
def giant(m, g, s=1.0, moss=True, leg=None):
    """A wading crane-walker, 26 m tall at s = 1, facing +x. leg(i, part) names the module of a moving leg."""
    with m.at(s=s):
        b = g; m.box(b, 'hull', (0, 20.5, 0), (13.5, 4.6, 7.2), .9); m.box(b, 'hull', (-2.2, 23.6, 0), (7.4, 2.4, 5.4), .6); m.box(b, 'iron', (6.9, 20.2, 0), (1.2, 2.6, 4.6), .3)
        m.tube(b, 'iron', [(5.5, 22.2, 0), (9.5, 25.2, 0), (12.6, 25.0, 0)], [1.15, .85, .75], 10, True); m.box(b, 'hull', (13.6, 24.7, 0), (3.4, 1.9, 2.2), .4); m.tube(b, 'iron', [(-5.4, 23, 1.5), (-5.9, 27.5, 1.6)], [.5, .4], 9, True); m.tube(b, 'iron', [(-4.2, 23, -1.4), (-4.4, 26.2, -1.5)], [.45, .4], 9, True)
        for z in (-1, 1): [m.box(b, 'iron', (x, 20.4, z * 3.75), (1.5, 3.2, .4), .1) for x in (-4.6, -1.6, 1.6, 4.6)]
        for z in (-1, 1):
            m.box(b, 'dark', (0, 18.75, z * 3.62), (12.4, .22, .16)); m.box(b, 'dark', (0, 22.25, z * 3.62), (12.0, .18, .14)); m.tube(b, 'iron', [(-6.2, 19.4, z * 3.8), (6.2, 19.4, z * 3.8)], .16, 6); m.box(b, 'roof', (-3.1, 20.6, z * 3.98), (1.3, 1.9, .06)); m.box(b, 'dark', (3.1, 21.0, z * 3.98), (1.0, 1.0, .08))
            for x in (-5.8, -2.9, .2, 3.2, 6.0): m.box(b, 'dark', (x, 20.5, z * 3.61), (.10, 4.2, .12))
            for k, (x, l) in enumerate(((-5.6, 4.6), (-3.0, 2.2), (-1.2, 6.2), (1.0, 3.0), (3.3, 5.2), (5.9, 2.6))): m.tube(b, 'dark' if k % 2 else 'ground', [(x, 18.6, z * 3.3), (x + .15, 18.6 - l * .6, z * 3.36), (x + .05, 18.6 - l, z * 3.3)], [.10, .08, .04] if k % 2 else [.28, .20, .05], 5)      # cables and creepers
        m.cable(b, 'dark', (12.2, 24.2, .8), (5.6, 18.6, 2.6), 1.6, r=.09, n=8, seg=4); m.box(b, 'dark', (15.2, 24.7, 0), (.3, 1.2, 1.7), .1); m.tube(b, 'iron', [(-1, 24.6, -2), (-1, 28.4, -2)], .07, 5)
        for i, (x, z) in enumerate(((-4.6, -3.2), (4.6, -3.2), (-4.6, 3.2), (4.6, 3.2))):
            up, lo = (leg(i, 0), leg(i, 1)) if leg else (g, g); kx = x - .8 if x > 0 else x - 1.0
            m.tube(up, 'iron', [(x, 19.4, z * .92), (x, 19.4, z * 1.22)], 1.25, 14, True); m.tube(up, 'dark', [(x, 19.4, z * 1.12), (kx, 11.2, z * 1.16)], [.85, .62], 10, True); m.box(up, 'hull', ((x + kx) / 2 - .2, 15.6, z * 1.14 + (.62 if z > 0 else -.62)), (1.5, 5.2, .4), .12); m.tube(up, 'iron', [(x + .8, 17.6, z * 1.12), (kx + .75, 12.2, z * 1.16)], .22, 7)
            m.tube(lo, 'iron', [(kx, 11.2, z * .98), (kx, 11.2, z * 1.32)], .95, 12, True); m.tube(lo, 'dark', [(kx, 11.2, z * 1.16), (x + .4, 0, z * 1.18)], [.62, .50], 10, True); m.box(lo, 'hull', ((x + kx) / 2, 6.6, z * 1.17 + (.55 if z > 0 else -.55)), (1.2, 5.0, .34), .1); m.tube(lo, 'iron', [(kx - .6, 10.0, z * 1.16), (x - .2, 4.0, z * 1.18)], .18, 6)
        if moss:
            for (x, y, z, r) in ((-3, 25.1, 0, 2.6), (0, 24.9, 1.2, 1.9), (3.2, 23.1, -.8, 2.1), (-5.2, 23.0, -1.0, 1.7)): m.lathe(b, 'ground', [(q[0] * 1.0, q[1]) for q in ((r * 1.25, y - .8), (r * 1.0, y + .25), (r * .5, y + .6), (.0, y + .7))], 9) if 0 else blob(m, b, (x, y, z), (r * 1.3, r * .42, r))


def blob(m, g, c, r, mat='ground', n=9, k=5):
    grid(m, g, mat, lambda u, v: (c[0] + r[0] * math.cos(-2 * math.pi * u) * math.cos(v * math.pi / 2), c[1] + r[1] * math.sin(v * math.pi / 2), c[2] + r[2] * math.sin(-2 * math.pi * u) * math.cos(v * math.pi / 2)), n, k, tile=3.0, flip=False)


def giants(m):
    for x, z, ry, s in GIANTS:
        with m.at((x, WY - 1.5, z), ry=ry): giant(m, 'giants', s); cards(m, 'giants', [(q, 25.0 * s, w, h) for q, w, h in ((-3.0, 3.4, 6.5), (.6, 2.6, 4.6), (3.2, 2.3, 4.0))])
    with m.at((0, WY - .2, 0)): giant(m, 'move_walker', 1.12, False, lambda i, k: f'move_walk{i}{"ab"[k]}')
    # its calf: short in the leg, so that all of it fits under the rope of the gate
    with m.at((0, WY - .1, 0)): giant(m, 'move_walkc', CALF, True, lambda i, k: f'move_walkc{i}{"ab"[k]}'); m.box('move_walkc', 'lamp', (15.4 * CALF, 24.7 * CALF, 0), (.25 * CALF, 1.0 * CALF, 1.5 * CALF))
    low = lambda y: WY - .1 + CALF * (lambda v: v - 14.0 if v > 17 else v * 3.0 / 17)((y - WY + .1) / CALF)
    for g in [g for g in m.groups if g.startswith('move_walkc')]:
        for items in m.groups[g].values(): items[:] = [([type(v)((v[0], low(v[1]), v[2])) for v in V], F, uv) for V, F, uv in items]


# ------------------------------------------------------------------ trees, land
def cards(m, g, items, z=0.0, cross=True):
    """Trees from the atlas of conifer.png: (x, foot, width, height)."""
    for x, y, w, h in items: tree(m, g, (x, y, z), h, w, cross)


def tree(m, g, p, h, w=None, cross=True, kind=None, tilt=0):
    k = int(rnd.choice(8, p=(.16, .16, .13, .15, .13, .03, .12, .12))) if kind is None else kind; w = w or h * .5; u0, u1 = k / 8 + .004, (k + 1) / 8 - .004; a = U(-.5, .5)
    for q in ((a, a + math.pi / 2) if cross else (0,)):
        c, s = math.cos(q) * w / 2, math.sin(q) * w / 2; o = Vector(p); V = [o + Vector((-c, -.2, s)), o + Vector((c, -.2, -s)), o + Vector((c, h, -s)), o + Vector((-c, h, s))]; m.add('wood2' if cross and q != a and g == 'wood' else g, 'conifer', V, [(0, 1, 2, 3)], [[(u0, 0), (u1, 0), (u1, 1), (u0, 1)]])


def ridge(x, z):
    """Height of the land over the lake, 0 = water. An open bay towards the sun, arms of land left and right."""
    a = math.atan2(x, -z); d = math.hypot(x, z); h = -4.0
    right = 26 * np.clip((x - 26 - .10 * -z + 5 * noise(z * .05, 1)) / 42, 0, 1.25) ** .8 * np.clip((150 + z) / 40, 0, 1) * (1 + .24 * noise(x * .11, z * .13, 3) + .13 * noise(x * .33, z * .29, 6)) if x > 0 else 0
    left = 8 * np.clip((-x - 60 - .34 * -z + 7 * noise(z * .04, 3)) / 60, 0, 1.2) if x < 0 else 0
    far = 0
    if d > 300: far = np.clip((d - 330 - 26 * noise(a * 5, 2)) / 230, 0, 1) ** 1.0 * (14 + 26 * (.5 + .5 * math.sin(a * 2.1 + .2)) + 16 * noise(a * 9, 4) + 9 * noise(a * 23, 7))
    if right > 0 and d < 170: right = crag(x, z, right)
    return float(max(h, h + min(5.0, right * 2.5) + right, h + min(5.0, left * 2.5) + left, h + min(5.0, far * 1.5) + far))


def crag(x, z, h):
    """The near hill is rock: ledges two to three metres high that lean and break off, gullies down to the water."""
    step = 2.7 + .5 * math.sin(x * .07 + z * .05); t = (h + 1.0 * noise(x * .19, z * .23, 11) + .5 * noise(x * .9, z * .8, 7)) / step; f = t - math.floor(t); f = np.clip((f - .50) / .38, 0, 1); ledge = step * (math.floor(t) + f * f * (3 - 2 * f))
    gully = max(0, noise(x * .31 + z * .12, z * .05, 9)) ** 2; k = min(1, h / 1.2)
    return max(.0, h + k * (1.0 * (ledge - h) - 3.4 * gully + .5 * noise(x * 2.3, z * 2.1, 5)))


def hill(m):
    """That hill close up: bare rock where it is steep, forest floor on the ledges, boulders and bushes where it meets the lake."""
    a0, a1, r0, r1, nu, nv = .30, 1.02, 34.0, 132.0, 98, 58
    P = [[(lambda a, r: Vector((r * math.sin(a), WY + ridge(r * math.sin(a), -r * math.cos(a)), -r * math.cos(a))))(a0 + (a1 - a0) * i / nu, r0 * (r1 / r0) ** (j / nv)) for i in range(nu + 1)] for j in range(nv + 1)]; part = {}
    for j in range(nv):
        for i in range(nu):
            q = [P[j][i], P[j][i + 1], P[j + 1][i + 1], P[j + 1][i]]
            if max(v.y for v in q) <= WY - .6: continue
            n = (q[2] - q[0]).cross(q[3] - q[1]).normalized(); c = sum(q, Vector()) / 4; n = n if n.y > 0 else -n; kind = ('ground', 0) if abs(n.y) > .80 + .10 * noise(c.x * .7, c.z * .6, 2) and c.y > WY + 1.2 else ('crag', (0, 1 if n.x < 0 else 2, 3 if n.z > 0 else 4)[int(np.argmax((abs(n.y) * .9, abs(n.x), abs(n.z))))]); part.setdefault(kind[0], []).append((((j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)), kind[1]))
    for mat, G in part.items():      # each face takes its picture from the side it looks to, so nothing is stretched
        F = [f for f, _ in G]
        ix = {}; [ix.setdefault(k, len(ix)) for f in F for k in f]; V = [P[j][i] for j, i in ix]; q = 4.2 if mat == 'ground' else 9.0; uv = (lambda v: (v.x / q, -v.z / q), lambda v: (v.z / q, v.y / q), lambda v: (-v.z / q, v.y / q), lambda v: (v.x / q, v.y / q), lambda v: (-v.x / q, v.y / q)); m.add('hill', mat, V, [tuple(ix[k] for k in f) for f in F], [[uv[side](P[j][i]) for j, i in f] for f, side in G])
    # its picture in the water, broken by the waves anyway: a quarter of the detail (group 'under', build.py turns it over)
    grid(m, 'under', 'crag', lambda u, v: (lambda a, r: (r * math.sin(a), WY + ridge(r * math.sin(a), -r * math.cos(a)), -r * math.cos(a)))(a0 + (a1 - a0) * u, r0 * (r1 / r0) ** v), 44, 24, uv=lambda u, v: (u * 5, v * 6))
    r = np.random.default_rng(31); n = 0
    for a in np.arange(a0 + .01, a1 - .02, .0085):
        w = next((q for q in np.arange(r0, r1, .5) if ridge(q * math.sin(a), -q * math.cos(a)) > .15), None)
        if w is None: continue
        nest = noise(a * 41, 3, 1)      # they lie in heaps, with bare rock between
        for _ in range(int(np.clip(r.normal(1.1 + 2.4 * nest, .7), 0, 4))):
            q = w + r.normal(-.5, 1.1); s = min(2.6, .30 * math.exp(r.exponential(.72))); c = Vector((q * math.sin(a) + r.uniform(-.4, .4), WY - .25 * s, -q * math.cos(a))); k = r.uniform(0, 6)
            grid(m, 'land', 'crag', lambda u, v: (lambda b, e: (c.x + s * math.cos(b) * math.cos(e) * (1.25 + .24 * math.sin(3 * b + k) + .10 * math.sin(7 * b + 5 * e)), c.y + s * (.70 + .16 * math.sin(k * 5)) * math.sin(e) * (1 + .22 * math.sin(2 * b + k) + .13 * math.sin(5 * b + 3 * e - k)), c.z + s * math.sin(b) * math.cos(e) * (1.05 + .25 * math.sin(2 * b - k))))(-2 * math.pi * u, v * .5 * math.pi), 10, 4, uv=lambda u, v: (u * s * .7 + k, v * s * .22 + k)); n += 1
        if r.random() < .50: q = w + r.uniform(1.0, 3.8); H = r.uniform(2.4, 4.6); x, z = q * math.sin(a), -q * math.cos(a); tree(m, 'wood', (x, WY + ridge(x, z) - .25, z), H, H * r.uniform(.50, .62), kind=int(r.choice((2, 6, 4, 7))))
    print('rocks', n, {k: len(v) for k, v in part.items()})


def land(m):
    # near arms and the far shore; the slope carries a picture of the wood, real cards stand on its outline
    def sheet(g, a0, a1, r0, r1, nu, nv, k=1.0): grid(m, g, 'canopy', lambda u, v: (lambda a, r: (r * math.sin(a), WY + ridge(r * math.sin(a), -r * math.cos(a)), -r * math.cos(a)))(a0 + (a1 - a0) * u, r0 * (r1 / r0) ** v), nu, nv, uv=lambda u, v: ((a0 + (a1 - a0) * u) * 9 * k, v * math.log(r1 / r0) * 5.5 * k))
    sheet('land', -1.75, 1.75, 330, 900, 120, 14); hill(m); sheet('land', .30, 1.02, 132, 200, 30, 6, .5); sheet('land', 1.02, 1.7, 24, 200, 24, 24, .5); sheet('land', .22, .30, 90, 200, 5, 10, .5); sheet('land', -1.7, -.35, 60, 240, 34, 18, .4)
    n = 0
    for _ in range(9000):
        a, r = U(-1.7, 1.7), math.exp(U(math.log(26), math.log(560))); x, z = r * math.sin(a), -r * math.cos(a); h = ridge(x, z)
        if h < .6 or n > 970 or (-1.42 < a < -.80 and r < 300) or (r > 300 and rnd.random() < .5): continue
        steep = 1.0 if r > 120 else .8; H = U(7, 13) * (.72 if r > 300 else 1) * steep; tree(m, 'wood', (x, WY + h - .4, z), H, H * U(.42, .56), cross=r < 160); n += 1
    for _ in range(42000):      # woods of the far shore: along the water and on the crests, in nests
        a, r = U(-1.2, 1.2), U(332, 520); x, z = r * math.sin(a), -r * math.cos(a); h = ridge(x, z); nest = noise(a * 34, r * .05, 2) + .6 * noise(a * 90, r * .1, 5)
        if h < 1.6 or n > 4300 or nest < (-.12 if h < 12 else -.02) + .35 * (rnd.random() - .4): continue
        H = 4.5 + 9 * rnd.random() ** 1.6; red = noise(a * 21, r * .03, 9) > .45; k = int(rnd.choice((2, 6, 7, 1), p=(.25, .30, .25, .20)) if red else rnd.choice((0, 1, 3, 4, 7), p=(.30, .32, .29, .01, .08))); tree(m, 'wood' if h < 5 or n * 7 % 20 < 6 else 'wood2', (x, WY + h - .6, z), H * (.8 if k in (2, 6, 7, 4) else 1), H * U(.42, .60), cross=False, kind=k); n += 1
    k = 0
    for _ in range(9000):      # the near hill wears a real wood: young trees and red ones in between, nothing of the bare slope in one piece
        a, r = U(.22, 1.35), math.exp(U(math.log(38), math.log(190))); x, z = r * math.sin(a), -r * math.cos(a); h = ridge(x, z)
        if h < 1.4 or k > 490 or noise(x * .21, z * .23, 4) < -.45: continue
        H = 3.0 + 5.5 * rnd.random() ** 1.3; tree(m, 'wood', (x, WY + h - .3, z), H, H * U(.46, .62), kind=int(rnd.choice(8, p=(.14, .14, .16, .12, .12, .06, .15, .11)))); k += 1
    print('trees', n, k)
    # a higher range far behind, almost gone in the haze
    grid(m, 'land', 'canopy', lambda u, v: (lambda a: (1150 * math.sin(a), WY + v * (44 + 34 * math.sin(a * 2.7 - .9) + 12 * noise(a * 11, 5) + 9 * noise(a * 31, 8)), -1150 * math.cos(a)))(-1.5 + 3.0 * u), 110, 3, uv=lambda u, v: (u * 30, v * 1.5))
    # hill behind the camera: only the light and the reflections see it
    grid(m, 'behind', 'canopy', lambda u, v: (lambda a, r: (r * math.sin(a), 2 + 17 * v ** .8, r * math.cos(a) * 1.0))(-1.55 + 3.1 * u, 15 + 30 * v), 14, 3, flip=True, uv=lambda u, v: (u * 4, v * 2))


def maple_tree(m, i, p, H, spread, seed, lean=(0, 0), cards_n=230):
    """Branches grown by rule, sprays of leaves at their ends. life.py lets the outer parts swing further."""
    r = np.random.default_rng(seed); g = f'tree{i}'; tips = []; o = Vector(p)
    def grow(a, d, L, rad, depth):
        pts, rs = [a], [rad]; n = 6 if depth < 2 else 4; q, v = a.copy(), d.copy()
        for k in range(n):
            v = (v + Vector((r.uniform(-.24, .24), r.uniform(-.10, .13) + (.03 if depth else .0) - .05 * depth, r.uniform(-.24, .24)))).normalized(); q = q + v * L / n; pts.append(q.copy()); rs.append(rad * (1 - .5 * (k + 1) / n))
            if depth >= 2: tips.append((q.copy(), v.copy()))
        m.tube(g, 'bark', pts, rs, 9 if depth == 0 else 6 if depth == 1 else 4)
        if depth < 3:
            for c in range((4, 4, 3)[depth]):
                k = int(r.integers(max(2, n - 3), n + 1)); az = 2 * math.pi * (c + r.uniform(-.25, .25)) / (4, 4, 3)[depth]; out = Vector((math.cos(az), 0, math.sin(az))); w = (v * .55 + out * (1.0 if depth else .95) + Vector((0, (.30, .12, -.02)[depth], 0))).normalized(); grow(pts[k], w, L * (.80, .66, .55)[depth] * r.uniform(.8, 1.15) * (spread if depth == 0 else 1), rs[k] * .66, depth + 1)
    grow(o, Vector((lean[0], 1, lean[1])).normalized(), H * .42, H * .036, 0); r.shuffle(tips); lo = min(t[0].y for t in tips)
    for q, v in (tips * 3)[:cards_n]:
        s = r.uniform(.85, 1.45) * H / 6.5; a = r.random() * math.pi; c = int(r.integers(4)); u0, v0 = (c % 2) / 2, (c // 2) / 2; x = Vector((math.cos(a), r.uniform(-.12, .12), math.sin(a))) * s / 2; dn = Vector((r.uniform(-.35, .35), -1, r.uniform(-.35, .35))).normalized() * s; q = q + Vector((r.uniform(-.2, .2), .10, r.uniform(-.2, .2)))
        V = [q + dn - x, q + dn + x, q + x, q - x]; m.add(f'leaf{i}', 'leaves', V, [(0, 1, 2, 3)], [[(u0 + .003, v0 + .003), (u0 + .497, v0 + .003), (u0 + .497, v0 + .497), (u0 + .003, v0 + .497)]])
    return len(tips)


def cedar(m, p, H, r=.42):
    x, y, z = p; m.tube('near', 'bark', [(x, y - .5, z), (x, y + .3, z), (x + .1, y + H * .5, z), (x, y + H, z)], [r * 1.5, r, r * .7, r * .2], 11)
    for k in range(9): f = .34 + .62 * k / 9; a = k * 2.4; L = H * .24 * (1.1 - f); c = Vector((x, y + H * f, z)); tree(m, 'wood', (x + math.cos(a) * L * .5, y + H * f - L * .9, z + math.sin(a) * L * .5), L * 2.2, L * 1.7, True, int(rnd.choice((0, 1, 3, 7))))


def sides(m):
    """Left and right of the court, seen in the intro and from the corners."""
    f = lambda s: (lambda u, v: (s * (14.2 if s < 0 else 15.5) + s * 26 * u, -.05 + (5.5 if s > 0 else -2.0) * u ** 1.4 + .5 * noise(u * 9, v * 14, s) * min(1, u * 6), 11 - 19 * v))
    grid(m, 'near', 'ground', f(-1), 14, 10, tile=3.0, flip=True); grid(m, 'near', 'ground', f(1), 14, 10, tile=3.0)
    for x, z, H in ((17.5, -5.2, 17), (20.5, -1.0, 20), (18.4, 3.6, 18), (24, -4.6, 21), (-19.0, 2.5, 19), (-23, -1.5, 18), (-17.8, 7.0, 20)): cedar(m, (x, .2 if x < 0 else .9, z), H, U(.36, .5))
    # stone fence with names of factories, right side
    for i in range(9): m.box('near', 'rock', (15.3 + .03 * math.sin(i * 7), .62, 6.4 - 1.02 * i), (.24, 1.24 + .06 * math.sin(i * 3), .30), .03)
    m.box('near', 'rock', (15.3, .74, 2.3), (.12, .12, 9), .02)
    for i in range(3): m.box('near', 'rock', (-14.4, .55, 6.2 - 1.05 * i), (.24, 1.1, .30), .03)


# ---------------------------------------------------------------- pier and boats
def pier(m, g='pier', y=.75):
    a, b = Vector((44, WY + y, -66)), Vector((11.5, WY + y, -57)); d = (b - a); L = d.length; t = d / L; s = Vector((-t.z, 0, t.x)); m.bar(g, 'timber', a, b, 2.2, .16)
    for i in range(12):
        q = a + t * L * i / 11
        for k in (-1, 1): m.tube(g, 'timber', [q + s * k * 1.0 - Vector((0, 1.8, 0)), q + s * k * 1.0 + Vector((0, 1.05, 0))], .11, 6)
    for k in (-1, 1): m.bar(g, 'timber', a + s * k + Vector((0, 1.0, 0)), b + s * k + Vector((0, 1.0, 0)), .10, .10)
    m.box(g, 'timber', (11.0, WY + .30, -56.8), (4.5, .16, 5.0), .02, ry=-16)


def boat(m, y=0.0):
    """One pilot light goes out on the water. Origin on the water line, travels along +z."""
    g = 'live@boat'; m.box(g, 'timber', (0, .06, 0), (.62, .14, .62), .03); m.box(g, 'boatlamp', (0, .50, 0), (.44, .66, .44), .0, cell=BOATLAMP); m.box(g, 'timber', (0, .86, 0), (.50, .05, .50), .01)
    m.box(g, 'boatlamp', (0, -.52, 0), (.46, .80, .46), .0, cell=BOATLAMP)      # its light on the water, stretched
    m.quad(g, 'halo', (-1.6, -1.1, 0), (1.6, -1.1, 0), (1.6, 2.1, 0), (-1.6, 2.1, 0), (0, 0, 1, 1))


PIER = (Vector((43, WY + .83, -65.7)), Vector((11.6, WY + .83, -57.05)))


def pilgrims(m):
    """Two small machines on their way over the pier: one with a lantern on a stick, one with a load on its back. In the rest pose of figure.py; life.py makes them walk."""
    for k in (0, 1):
        n = f'move_pil{k}_'; s = 1.12 - .08 * k; o = PIER[0]; h = math.atan2((PIER[1] - o).x, (PIER[1] - o).z)
        with m.at((o.x, o.y, o.z), ry=math.degrees(h), s=s):
            m.box(n + 'hip', 'iron', (0, .84, 0), (.30, .14, .20), .03); m.lathe(n + 'bend', 'dark', [(.20, .88), (.24, 1.0), (.26, 1.22), (.17, 1.34), (.07, 1.38)], 12); m.lathe(n + 'hip', 'dark', [(.29, .52), (.24, .72), (.20, .92)], 12)      # coat and its skirt
            m.lathe(n + 'nod', 'iron', [(.09, 1.42), (.13, 1.47), (.13, 1.60), (.08, 1.68), (0, 1.70)], 12); m.lathe(n + 'nod', 'straw', [(.40, 1.60), (.40, 1.615), (.0, 1.86)], 14); m.box(n + 'nod', 'eye', (0, 1.54, .125), (.13, .03, .02), .0)
            if k: m.box(n + 'twist', 'timber', (0, 1.16, -.30), (.42, .56, .28), .02); m.tube(n + 'twist', 'straw', [(-.22, 1.50, -.30), (.22, 1.50, -.30)], .10, 8, True)
            for i, q in enumerate((-1, 1)):
                m.tube(n + f'up{i}', 'dark', [(q * fig.SX, fig.SY + .03, 0), (q * fig.SX, fig.SY - fig.UPPER, 0)], [.095, .075], 8); m.tube(n + f'fo{i}', 'iron', [(q * fig.SX, fig.SY - fig.UPPER, 0), (q * fig.SX, fig.SY - fig.UPPER - fig.FORE, 0)], [.05, .042], 8)
                y = (fig.HIP, fig.HIP - fig.THIGH, fig.SOLE); m.tube(n + f'th{i}', 'iron', [(q * fig.HX, y[0], 0), (q * fig.HX, y[1], 0)], [.075, .06], 8); m.tube(n + f'sh{i}', 'iron', [(q * fig.HX, y[1], 0), (q * fig.HX, y[2], 0)], [.055, .045], 8); m.box(n + f'ft{i}', 'dark', (q * fig.HX, .05, .05), (.12, .10, .27), .02)
            hand = (fig.SX, fig.SY - fig.UPPER - fig.FORE, 0)      # the forearm hangs in the rest pose: forward for the hand is down here
            if not k: m.tube(n + 'fo1', 'timber', [(hand[0], hand[1] + .30, 0), (hand[0], hand[1] - .62, 0)], .016, 5); m.box(n + 'fo1', 'boatlamp', (hand[0], hand[1] - .56, -.24), (.20, .20, .32), .0, cell=BOATLAMP)
            else: m.tube(n + 'fo1', 'timber', [(hand[0], hand[1], -.95), (hand[0], hand[1], .55)], .018, 5)


def sweeper(m):
    """Keeper of the court. He sweeps; the wind brings the leaves back. Stands at the origin, faces +x; life.py moves him."""
    b, h, a = 'move_monk', 'move_monkhead', 'move_monkarm'
    fold = lambda u, v: (lambda a, r: (r * math.cos(a), .15 + .72 * v, -r * math.sin(a)))(2 * math.pi * u, (.30 - .19 * v ** 1.3) * (1 + .055 * (1 - v) * math.sin(2 * math.pi * u * 11) + .02 * (1 - v) * math.sin(2 * math.pi * u * 5 + 1)))
    grid(m, b, 'cloth', fold, 66, 7, uv=lambda u, v: (GREY[0] + (GREY[2] - GREY[0]) * (abs(4 * u % 2 - 1)), GREY[1] + (GREY[3] - GREY[1]) * v))
    m.lathe(b, 'straw', [(.225, .50), (.236, .53), (.236, .57), (.215, .60)], 20); m.tube(b, 'straw', [(.225, .55, .05), (.25, .44, .06), (.255, .30, .055)], [.02, .022, .03], 6, True)      # rope belt
    m.box(b, 'iron', (-.21, .72, 0), (.16, .30, .26), .04); m.tube(b, 'iron', [(-.24, .86, .07), (-.25, 1.02, .07)], .018, 7); m.box(b, 'roof', (-.295, .73, 0), (.012, .10, .16), .0); m.tube(b, 'dark', [(-.17, .84, -.09), (-.10, .92, -.10), (-.03, .90, -.07)], .016, 6)      # battery on his back
    m.lathe(b, 'iron', [(.115, .84), (.13, .87), (.10, .90)], 16); m.box(b, 'iron', (0, .10, 0), (.40, .14, .34), .05); [m.tube(b, 'iron', [(x, .07, -.19), (x, .07, .19)], .07, 14, True) for x in (-.12, .12)]
    m.lathe(h, 'iron', [(.10, .88), (.15, .905), (.158, .925), (.150, .93), (.165, .99), (.150, 1.05), (.11, 1.09), (.0, 1.12)], 20); m.lathe(h, 'straw', [(.37, 1.035), (.375, 1.045), (.20, 1.15), (.05, 1.25), (.0, 1.26)], 24); m.lathe(h, 'timber', [(.35, 1.03), (.20, 1.12), (.0, 1.2)][::-1], 16); [m.tube(h, 'iron', [(0, .98, z * .155), (0, .98, z * .185)], .045, 12, True) for z in (-1, 1)]
    m.tube(a, 'iron', [(.02, .74, .22), (.24, .60, .20), (.40, .66, .06)], .035, 7); m.tube(a, 'iron', [(.02, .74, -.22), (.22, .52, -.16), (.40, .50, .03)], .035, 7); m.tube(a, 'timber', [(.34, 1.16, .10), (.52, .22, -.02)], .016, 6)
    m.tube(a, 'straw', [(.51, .30, -.01), (.55, .14, -.02), (.60, .02, -.04)], [.03, .08, .13], 8, True)


def birds(m):
    """Nine birds of tin that rest on the gate and in the trees; they leave when something falls hard."""
    for i in range(9):
        with m.at((0, 0, 0)):
            m.tube(f'move_bird{i}', 'dark', [(-.42, .02, 0), (-.20, .02, 0), (.10, .04, 0), (.30, .07, 0), (.48, .05, 0)], [.03, .06, .085, .05, .01], 6, True)
            for s, w in ((-1, 'a'), (1, 'b')): V = [(.14, .05, s * .05), (-.14, .05, s * .05), (-.24, .06, s * .48), (-.06, .06, s * .86), (.08, .06, s * .46)]; m.add(f'move_bird{i}{w}', 'dark', V + V, [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5)])


# ------------------------------------------------------------------ air and water
def sky(m):
    R = 1500.0
    def dome(u, v, r=R): a = -math.pi + 2 * math.pi * u; e = -math.pi / 2 + math.pi * v; return (r * math.sin(a) * math.cos(e), WY + r * math.sin(e), -r * math.cos(a) * math.cos(e))
    grid(m, 'sky', 'sky', dome, 48, 24, flip=True, uv=lambda u, v: (u, min(.998, max(.004, abs(2 * v - 1) ** .5))))
    for s in (1, -1):      # clouds, and the same clouds in the water
        def shell(u, v, s=s): a = -1.95 + 3.9 * u; e = math.radians(.6 + 33 * v ** 1.25); r = R * .96; return (r * math.sin(a) * math.cos(e), WY + s * r * math.sin(e), -r * math.cos(a) * math.cos(e))
        grid(m, 'sky' if s > 0 else 'below', 'clouds', shell, 36, 10, flip=s > 0, uv=lambda u, v: (u * 3.0, v))


def lake(m):
    def f(u, v): a, r = -1.95 + 3.9 * u, 16 * (1400 / 16) ** v; return (r * math.sin(a), WY, -r * math.cos(a))
    grid(m, 'lake', 'lake', f, 48, 40, tile=10.0)


def air(m):
    # the water is stirred where something stands in it
    feet = [((x0 + (px * math.cos(math.radians(ry)) + pz * math.sin(math.radians(ry))) * s, z0 + (pz * math.cos(math.radians(ry)) - px * math.sin(math.radians(ry))) * s), 3.4) for x0, z0, ry, s in GIANTS for px in (-4.4, 4.8) for pz in (-3.8, 3.8)] + [((2.6 + sx * 6.0 * .988 + sz * 3 * .156, -52 - sx * 6 * .156 + sz * 3 * .988), 2.3) for sx in (-1, 1) for sz in (-1, 0, 1)]
    for (x, z), r in feet: m.quad('mist', 'mist', (x - r, WY + .06, z + r * 1.6), (x + r, WY + .06, z + r * 1.6), (x + r, WY + .06, z - r * 1.6), (x - r, WY + .06, z - r * 1.6), (.02, .02, .98, .98))
    r = np.random.default_rng(17)
    for k, (z, y, w, h, n) in enumerate(((-95, WY + 1.2, 60, 3.4, 4), (-190, WY + 2.6, 120, 7, 5), (-325, WY + 6, 240, 17, 6))):
        for i in range(n): x = (i - (n - 1) / 2) * w * .62 + r.uniform(-.2, .2) * w; m.quad('mist', 'mist', (x - w / 2, y - h / 2, z - i), (x + w / 2, y - h / 2, z - i), (x + w / 2, y + h / 2, z - i), (x - w / 2, y + h / 2, z - i), (0, 0, 1, 1))
    # shafts of the low sun through the maple on the left, along its rays
    d = -SUN
    for (x, y, z, L, w) in ((-9.6, 3.6, -8.2, 9, 1.7), (-8.4, 4.4, -9.4, 11, 1.3), (-10.4, 4.2, -7.6, 9, 2.0), (-7.0, 4.9, -10.5, 13, 1.5), (-11.4, 3.3, -9.6, 12, 1.6)):
        a = Vector((x, y, z)); b = a + d * L; s = d.cross(Vector((.35, .2, 1))).normalized() * w / 2; m.add('lamp_shaft', 'shaft', [a - s, a + s, b + s * 1.25, b - s * 1.25], [(0, 1, 2, 3)], [[(0, 1), (1, 1), (1, 0), (0, 0)]])


def fill(sh):
    """Soft fill for the fighters: light that comes back from the pavilion and the path behind the camera. Adds to the probes (constant, y, z, x), the scenery keeps its light maps."""
    a = np.array(sh, '<f4').reshape(-1, 4, 3); mean = a[:, 0].mean(0) @ (.2126, .7152, .0722); c = np.array((1.10, .98, .86)) * mean * FILL; d = np.array((-.30, .28, .91)); d /= np.linalg.norm(d); a[:, 0] += c * .5; a[:, 1:] += (d[[1, 2, 0]][:, None] * c)[None]; return a


def everything(m):
    terrace(m); court(m); pavilion(m); torii(m); giants(m); land(m); sides(m); pier(m); boat(m); pilgrims(m); sweeper(m); birds(m); sky(m); lake(m); air(m)
    maple_tree(m, 0, (-9.0, -1.6, -8.3), 8.2, 1.15, 3, (.20, .06), 330); maple_tree(m, 1, (7.5, 0, -5.9), 6.8, 1.15, 9, (-.22, .04), 330); maple_tree(m, 2, (-14.6, -.4, 4.2), 7.6, .9, 14, (-.05, 0), 200)
