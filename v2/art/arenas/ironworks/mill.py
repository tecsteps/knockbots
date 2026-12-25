"""Ironworks as geometry: the casting hall of a mill where robots pour the bodies of new robots.   everything(m)
Engine axes, metres. The fight stands on the charging floor (y = 0); the hall lies eight metres lower (HY), so the camera looks over
the edge into it: whatever is 10 m tall down there is seen whole between the two fighters.

Groups: floor, static, air (sky, smoke, light), and "node:NAME[:CHANNEL]" or "chan:CHANNEL" for all that lives. life.py reads those names."""
import math, os, sys
import numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import figure as fig      # noqa: E402  the joints of everybody who works here

HY, EDGE = -8.0, -6.2
rnd = np.random.default_rng(12); U = rnd.uniform
FOUNDER, YAW = Vector((-3.1, HY + .3, -41.0)), 16.0          # the old one who pours
SHOULDER, UPPER, LOWER = (2.45, 8.35), 2.75, 2.95         # local, metres
LADLE = Vector((1.75, .95, -39.4)); TIP = 62.0; LIP = LADLE + Vector((2.14, -.74, 0)); BASIN = -5.2      # he lifts the near side, the lip is away from him
PRESS, FURNACE = Vector((-10.4, 1.5, -25.0)), Vector((11.6, 1.7, -27.0))
ROLL_Z, ROLL_Y = -8.5, -.26
MASTER = 40.0                                             # seconds of one shift: ladle, founder, slab and press share it
LAMPS = [(s * 8.3, 2.6, z) for z in (-30, -44, -58, -74) for s in (-1, 1)]


def world(p):
    a = math.radians(YAW); return FOUNDER + Vector((p[0] * math.cos(a) + p[2] * math.sin(a), p[1], -p[0] * math.sin(a) + p[2] * math.cos(a)))


def card(m, g, mat, c, w, h, uv=(0, 0, 1, 1), ry=0.0):
    a = math.radians(ry); x = Vector((math.cos(a), 0, -math.sin(a))) * w / 2; y = Vector((0, h / 2, 0)); c = Vector(c); m.quad(g, mat, c - x - y, c + x - y, c + x + y, c - x + y, uv)


class Edges:
    """Chamfers of painted boxes become bare worn steel. Wraps a Mesh: with Edges(m): ..."""
    def __init__(self, m): self.m = m
    def __enter__(self):
        m = self.m; self.box = m.box
        def box(g, mat, c, s, bevel=0.0, ry=0.0, **k):
            if mat not in ('steel', 'cream', 'hazard') or bevel < .02: return self.box(g, mat, c, s, bevel, ry, **k)
            old = m.add
            def add(g_, mat_, V, F, uv=None): old(g_, mat_, V, F[:6], uv[:6] if uv else None); old(g_, 'worn', V, F[6:], uv[6:] if uv else None)
            m.add = add
            try: self.box(g, mat, c, s, min(bevel, .07), ry, **k)
            finally: del m.add
        m.box = box
    def __exit__(self, *e): del self.m.box


def plate(m, g, c, w, h, ry=0.0, mat='steel', t=.05, n=5):
    """Cover plate with a row of rivets above and below, faces +z of the current frame."""
    m.box(g, mat, c, (w, h, t), .022); rivets(m, g, (c[0] - w / 2 + .08, c[1] + h / 2 - .09, c[2] + t / 2), (c[0] + w / 2 - .08, c[1] + h / 2 - .09, c[2] + t / 2), n, .032); rivets(m, g, (c[0] - w / 2 + .08, c[1] - h / 2 + .09, c[2] + t / 2), (c[0] + w / 2 - .08, c[1] - h / 2 + .09, c[2] + t / 2), n, .032)


def flange(m, g, p, r, axis=(0, 1, 0), mat='iron'): a = Vector(axis).normalized() * .07; p = Vector(p); m.tube(g, mat, [p - a, p + a], r * 1.32, 14, True)


def rivets(m, g, a, b, n, r=.045, out=(0, 0, 1)):
    a, b, o = Vector(a), Vector(b), Vector(out)
    for i in range(n):
        p = a.lerp(b, (i + .5) / n); x = o.orthogonal().normalized(); y = o.cross(x); V = [p + (x * math.cos(q) + y * math.sin(q)) * r for q in [k * math.pi / 3 for k in range(6)]] + [p + o * r * .6]; m.add(g, 'iron', V, [(k, (k + 1) % 6, 6) for k in range(6)], [[(0, 0), (.02, 0), (.01, .02)]] * 6)


def bolts(m, g, c, r, n, s=.05, axis='z'):
    for k in range(n): a = 2 * math.pi * k / n; m.box(g, 'iron', (c[0] + r * math.cos(a), c[1] + r * math.sin(a), c[2]), (s, s, s), .0)


def lattice(m, g, x, z, y0, y1, w=1.1, d=.7, step=1.5):
    """Riveted column: four angles and laced bars."""
    for sx in (-1, 1):
        for sz in (-1, 1): m.box(g, 'steel', (x + sx * w / 2, (y0 + y1) / 2, z + sz * d / 2), (.20, y1 - y0, .20))
    y, k = y0, 0
    while y < y1 - .1:
        s = 1 if k % 2 else -1; t = min(step, y1 - y)
        for sz in (-1, 1): m.bar(g, 'steel', (x - s * w / 2, y, z + sz * d / 2), (x + s * w / 2, y + t, z + sz * d / 2), .10, .03, (0, 0, 1))
        for sx in (-1, 1): m.bar(g, 'steel', (x + sx * w / 2, y, z - s * d / 2), (x + sx * w / 2, y + t, z + s * d / 2), .10, .03, (1, 0, 0))
        y += t; k += 1
    m.box(g, 'iron', (x, y0 + .15, z), (w + .7, .3, d + .7), .04)


# ------------------------------------------------------------- charging floor
def deck(m):
    T = 12.0
    for x0, x1 in ((-15, -5), (-5, 5), (5, 15)):
        for z0, z1 in ((10, 4), (4, EDGE)): m.quad('floor', 'floor', (x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1), (x0 / T, .5 - z0 / T, x1 / T, .5 - z1 / T))
    # turntable of the ladle car: one smooth disc in the tread plates, its rim marked in degrees. The calm place where they fight.
    n, RD = 96, 2.85; V = [(RD * math.cos(2 * math.pi * i / n), .003, RD * math.sin(2 * math.pi * i / n)) for i in range(n)][::-1]; m.add('floor', 'disc', V, [tuple(range(n))], [[(.5 + p[0] / 6, .5 - p[2] / 6) for p in V]])
    g = 'static'; m.box(g, 'iron', (0, .055, EDGE - .10), (30, .11, .20), .012); [m.box(g, 'hazard', (s * 4.4, .058, EDGE - .10), (1.3, .115, .206), .012) for s in (-1, 1)]; m.box(g, 'steel', (0, -.45, EDGE - .22), (30, .8, .18)); m.box(g, 'iron', (0, -.88, EDGE - .30), (30, .10, .40)); m.quad(g, 'concrete', (-30, HY, EDGE - .5), (30, HY, EDGE - .5), (30, -.9, EDGE - .5), (-30, -.9, EDGE - .5))
    # railing left and right; the middle is open, where the ladle is brought in
    for s in (-1, 1):
        for k in range(8):
            x = s * (5.0 + 1.35 * k); m.box(g, 'hazard', (x, .52, EDGE - .10), (.07, 1.0, .07), .01); m.box(g, 'iron', (x, .02, EDGE - .10), (.2, .05, .2))
        for y in (.50, .98): m.tube(g, 'hazard' if y > .9 else 'iron', [(s * 5.0, y, EDGE - .10), (s * 14.6, y, EDGE - .10)], .028, 7)
    # posts of the hall that stand on the charging floor, behind the lane
    for s in (-1, 1): lattice(m, g, s * 11.4, EDGE - 1.2, HY, 13); lattice(m, g, s * 15.6, 2.2, 0, 13)
    # the desk of the crane driver, left: stands close to the camera
    with m.at((-6.6, 0, -5.35), ry=14):
        m.box(g, 'iron', (0, .05, 0), (1.72, .10, .74), .02); [m.box(g, 'worn', (x, .11, .33), (.09, .03, .05), .01) for x in (-.75, .75)]
        for x in (-.565, 0, .565): m.box(g, 'steel', (x, .47, .02), (.545, .74, .60), .022); m.box(g, 'dark', (x, .47, .322), (.50, .69, .004)); m.box(g, 'steel', (x, .47, .327), (.485, .67, .022), .02); m.box(g, 'worn', (x + .19, .52, .35), (.022, .13, .025), .008); rivets(m, g, (x - .22, .775, .338), (x + .22, .775, .338), 4, .010)
        for k in range(6): m.box(g, 'dark', (.565, .30 + .035 * k, .339), (.30, .014, .006))      # louvres
        m.box(g, 'hazard', (0, .47, .3395), (.30, .20, .004)); m.box(g, 'dark', (0, .47, .342), (.25, .15, .004))
        T_ = [(-.86, .84, .42), (.86, .84, .42), (.86, 1.02, -.18), (-.86, 1.02, -.18)]; m.quad(g, 'cream', *T_); m.quad(g, 'iron', (-.86, .80, .42), (.86, .80, .42), T_[1], T_[0]); [m.add(g, 'steel', [(q * .86, .80, .42), (q * .86, .84, .42), (q * .86, 1.02, -.18), (q * .86, .80, -.18)], [(0, 1, 2, 3) if q < 0 else (3, 2, 1, 0)]) for q in (-1, 1)]; m.tube(g, 'worn', [(-.88, .84, .43), (.88, .84, .43)], .022, 8, True)
        at = lambda x, t: (x, .84 + .18 * t, .42 - .60 * t)      # on the sloping top
        for i in range(6):
            x = -.70 + .19 * i; a, b = at(x, .18), at(x, .62); m.bar(g, 'dark', (a[0], a[1] + .004, a[2]), (b[0], b[1] + .004, b[2]), .032, .008, (0, 1, .3)); t = (.30, .52, .40, .24, .56, .36)[i]; p = Vector(at(x, t)); q = p + Vector((0, .21, .10 - .22 * t)); m.tube(g, 'worn', [p, q], .010, 7); m.tube(g, 'hazard' if i in (1, 4) else 'rubber', [q - (q - p).normalized() * .02, q + (q - p).normalized() * .065], .026, 9, True); m.box(g, 'worn', at(x, .80), (.10, .012, .05), .004)
        for i in range(8): p = Vector(at(.50 + .085 * (i % 4), .30 + .22 * (i // 4))); m.tube(g, 'worn', [p, p + Vector((0, .014, .004))], .030, 10, True); m.tube(f'chan:desk{i % 3}' if i % 3 != 1 else g, 'signal' if i % 3 != 1 else 'rubber', [p + Vector((0, .012, .003)), p + Vector((0, .034, .009))], .021, 10, True)
        m.box(g, 'steel', (0, 1.36, -.30), (1.72, .70, .22), .035); m.box(g, 'worn', (0, 1.735, -.28), (1.80, .035, .34), .012); m.box(g, 'cream', (0, 1.365, -.185), (1.60, .56, .02), .01); rivets(m, g, (-.77, 1.62, -.174), (.77, 1.62, -.174), 11, .010); rivets(m, g, (-.77, 1.11, -.174), (.77, 1.11, -.174), 11, .010)
        for i in range(4):
            x, y = -.585 + .39 * i, 1.385
            with m.at((x, y, -.175), rx=90): m.lathe(g, 'worn', [(.145, 0), (.158, .018), (.158, .040), (.140, .050), (.136, .030), (.136, .012)], 22)
            u, v = .5 * (i % 2), .5 * (i // 2); m.add(f'chan:gauge{i % 2}', 'dial', [(x + .137 * math.cos(a), y + .137 * math.sin(a), -.160) for a in np.linspace(0, 2 * math.pi, 20, endpoint=False)], [tuple(range(20))], [[(u + .25 + .235 * math.cos(a), v + .25 + .235 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 20, endpoint=False)]])
            n = f'node:needle{i}'; m.box(n, 'rubber', (x, y + .035, -.150), (.012, .125, .004)); m.tube(n, 'worn', [(x, y, -.158), (x, y, -.142)], .018, 10, True)
        for i in range(3): m.box(f'chan:desk{i}', 'signal', (-.35 + .35 * i, 1.165, -.170), (.11, .045, .02), .006)
        m.tube(g, 'rubber', [(-.78, 1.1, -.36), (-.95, .9, -.42), (-1.0, .3, -.40), (-1.25, .03, -.46), (-2.2, .03, -.60)], .035, 8); m.tube(g, 'rubber', [(-.70, 1.1, -.36), (-.90, .8, -.46), (-.93, .25, -.44), (-1.2, .03, -.54), (-2.2, .03, -.70)], .026, 8)
        # what he left there: a cup and an oil can
        with m.at((.66, 1.755, -.24)): m.lathe(g, 'cream', [(.0, .0), (.036, .0), (.040, .09), (.034, .09), (.030, .02)], 14)
        with m.at((-.66, 1.755, -.24)): m.lathe(g, 'hazard', [(.0, 0), (.055, 0), (.055, .08), (.02, .13), (.012, .14)], 14); m.tube(g, 'worn', [(0, .13, 0), (.06, .24, .02)], .007, 6)
    # new heads on a rack, right: today's casting, still without eyes
    with m.at((7.1, 0, -5.45), ry=-12):
        for y in (.12, .74, 1.36): m.box(g, 'iron', (0, y, 0), (2.0, .05, .55), .01)
        for x in (-.97, .97): m.box(g, 'steel', (x, .75, -.2), (.06, 1.5, .06)); m.box(g, 'steel', (x, .75, .2), (.06, 1.5, .06))
        for j, y in enumerate((.145, .765, 1.385)):
            for i in range(4): head(m, g, (-.70 + .47 * i, y, .02 * (i % 2)), (i * 3 + j) % 4, U(-14, 14), 'iron')
    for i, (x, y, r) in enumerate(((9.6, .13, 3), (9.6, .39, -2), (9.65, .65, 6), (10.9, .13, -4), (10.85, .39, 2))): m.box(g, 'iron', (x, y, -5.4), (1.15, .24, .5), .035, ry=r)      # ingots
    # chain hoists over the back edge
    for i, (x, l) in enumerate(((-4.3, 2.35), (5.35, 2.05), (9.9, 2.6))):
        n = f'node:hoist{i}'; m.tube(n, 'iron', [(x, 9, EDGE - .7), (x, 9 - (9 - l) + .55, EDGE - .7)], .022, 5); m.box(n, 'hazard', (x, l + .42, EDGE - .7), (.16, .26, .12), .03); m.tube(n, 'iron', [(x + .10 * math.sin(a) * (1 if a < 4.5 else .8), l + .13 + .11 * math.cos(a), EDGE - .7) for a in np.linspace(0, 4.6, 10)], .022, 6, True)
    # behind and beside the camera: only light, reflections and the introduction see it
    m.quad('static', 'steel', (15.9, 0, 14), (-15.9, 0, 14), (-15.9, 13, 14), (15.9, 13, 14)); m.quad('floor', 'concrete', (-30, -.02, 14), (30, -.02, 14), (30, -.02, 9.9), (-30, -.02, 9.9))
    for s in (-1, 1): q = [(s * 15.9, 0, EDGE - 1), (s * 15.9, 0, 14), (s * 15.9, 3.4, 14), (s * 15.9, 3.4, EDGE - 1)]; m.quad(g, 'brick', *(q if s < 0 else q[::-1])); [m.box(g, 'steel', (s * 15.7, 3.5, z), (.5, .3, 4.8)) for z in (-4, 1, 6)]


def head(m, g, p, kind, ry, mat):
    """Raw casting of a robot's head, about 30 cm."""
    with m.at(p, ry=ry):
        if kind == 0: m.lathe(g, mat, [(.09, 0), (.13, .06), (.145, .20), (.11, .30), (.0, .33)], 12); m.box(g, 'dark', (0, .19, .12), (.19, .045, .06), .01)
        elif kind == 1: m.box(g, mat, (0, .16, 0), (.27, .27, .25), .05); [m.box(g, 'dark', (s * .065, .19, .115), (.06, .045, .04), .008) for s in (-1, 1)]
        elif kind == 2: m.lathe(g, mat, [(.10, 0), (.11, .16), (.15, .18), (.15, .22), (.0, .31)], 10); m.box(g, 'dark', (0, .12, .10), (.13, .05, .05), .01)
        else: m.box(g, mat, (0, .13, 0), (.24, .22, .27), .06); m.box(g, mat, (0, .27, -.02), (.08, .10, .22), .02); m.box(g, 'dark', (0, .15, .13), (.17, .04, .04), .008)


# --------------------------------------------------------------------- the hall
def hall(m):
    g = 'static'
    # the floor down there: the same iron plates, half as large again and laid along the hall, their yellow lines left and right of the way
    T, zs = 18.0, (EDGE - .5, -26, -45, -62, -80, -100, -122); L = lambda x, z: (-z / T, .5 + x / T)
    P = [(x, z) for z in zs for x in (-30, -15, 0, 15, 30)]; F = [(j * 5 + i, j * 5 + i + 1, j * 5 + i + 6, j * 5 + i + 5) for j in range(len(zs) - 1) for i in range(4)]; m.add(g, 'hallfloor', [(x, HY, z) for x, z in P], F, [[L(*P[q]) for q in f] for f in F])      # one piece: build.py softens its key mask
    hallway(m)
    for z in range(-20, -121, -14):
        for s in (-1, 1): lattice(m, g, s * 15.5, z, HY, 9, 1.3, .9, 2.1)
        # roof truss: two chords, webs
        A, Bm, C = Vector((-29, 12.5, z)), Vector((0, 19, z)), Vector((29, 12.5, z))
        for a, b in ((A, Bm), (Bm, C), (A, C)): m.bar(g, 'steel', a, b, .32, .32)
        ridge = lambda x: 19 - abs(x) * 6.5 / 29; N = 14; X = [-29 + 58 * k / N for k in range(N + 1)]
        for k in range(1, N): m.bar(g, 'steel', (X[k], 12.5, z), (X[k], ridge(X[k]) - .1, z), .14, .14)
        for k in range(N): a, b = (X[k], X[k + 1]) if X[k] < -.1 else (X[k + 1], X[k]); m.bar(g, 'steel', (a, ridge(a) - .1, z), (b, 12.5, z), .12, .10)
        for k in range(0, N + 1, 2): m.box(g, 'iron', (X[k], 12.5, z), (.7, .5, .12), .02)
    for s in (-1, 1):
        m.bar(g, 'steel', (s * 15.5, 9.5, -8), (s * 15.5, 9.5, -122), .5, 1.1); m.bar(g, 'iron', (s * 15.5, 10.15, -8), (s * 15.5, 10.15, -122), .12, .16)
        x = s * 29; q = lambda y0, y1, z0, z1: ((x, y0, z0), (x, y0, z1), (x, y1, z1), (x, y1, z0)) if s < 0 else ((x, y0, z1), (x, y0, z0), (x, y1, z0), (x, y1, z1))
        m.quad(g, 'brick', *q(HY, -1, -6, -122)); m.quad(g, 'roof', *q(-1, 4, -6, -122)); m.quad(g, 'roof', *q(9, 12.6, -6, -122)); m.add(g, 'window', [Vector(p) for p in q(4, 9, -6, -122)], [(0, 1, 2, 3)], [[(p[2] / 4, p[1] / 4) for p in q(4, 9, -6, -122)]])
        for z in range(-10, -122, -4): m.box(g, 'iron', (x - s * .1, 6.5, z), (.12, 5.0, .12))
        for y in (4.0, 5.7, 7.3, 9.0): m.box(g, 'iron', (x - s * .1, y, -64), (.12, .10, 116))
        # roof: purlins, then sheets with a glass strip; some panes and sheets are gone, their neighbours hang bent into the hall
        for t in (.02, .17, .34, .46, .58, .72, .86, .98): p = Vector((x, 12.72, 0)).lerp(Vector((0, 19.22, 0)), t); m.bar(g, 'iron', (p.x, p.y - .02, -3), (p.x, p.y - .02, -121), .12, .22)
        for i, z in enumerate(range(-3, -121, -7)):
            a, b = Vector((x, 12.95, 0)), Vector((0, 19.45, 0))
            for j, (u, v, mat) in enumerate(((0, .34, 'roof'), (.34, .58, 'window'), (.58, 1, 'roof'))):
                gone = (i * 5 + j * 3 + (s > 0) * 4) % 11 == 0 or (s < 0 and i == 4 and j)
                for q in range(4):      # four sheets side by side
                    if gone and (q + i) % 4 != 0: continue
                    z0, z1 = z - 1.75 * q, z - 1.75 * (q + 1); sag = Vector((0, -U(.7, 1.6), 0)) if gone and mat == 'roof' else Vector((0, 0, 0)); p, r_ = a.lerp(b, u), a.lerp(b, v); V = [(p.x, p.y + sag.y, z0), (p.x, p.y + sag.y * .7, z1), (r_.x, r_.y, z1), (r_.x, r_.y, z0)]; uv = [(z0 / 4, 0), (z1 / 4, 0), (z1 / 4, (r_ - p).length / 4), (z0 / 4, (r_ - p).length / 4)]; m.quad(g, mat, *(V if s < 0 else V[::-1])) if mat == 'roof' else m.add(g, mat, V, [(0, 1, 2, 3)], [uv])
    # open end: the morning outside
    m.box(g, 'steel', (-24, 2, -121), (12, 22, .8)); m.box(g, 'steel', (24, 2, -121), (12, 22, .8)); m.box(g, 'steel', (0, 14.6, -121), (38, 5, .8)); m.quad('air', 'outside', (-52, HY - 4, -170), (52, HY - 4, -170), (52, 40, -170), (-52, 40, -170), (0, 0, 1, 1)); m.quad('air', 'heaven', (-110, 52, -190), (110, 52, -190), (110, 52, 40), (-110, 52, 40), (0, 0, 1, 1))
    for x, h, r in ((-9.5, 24, 1.5), (12, 18, 1.2), (4, 13, .9)): chimney(m, x, h, r)
    # runners: two channels of iron run down the hall towards the light
    for s in (-1, 1):
        x = s * 6.4; m.box(g, 'concrete', (x - .75, HY + .22, -80), (.5, .44, 64), .05); m.box(g, 'concrete', (x + .75, HY + .22, -80), (.5, .44, 64), .05); strip(m, f'chan:runner{(s + 1) // 2}', x, -48, -112, .95, HY + .24)
        for z in range(-54, -112, -9): m.box(g, 'iron', (x, HY + .55, z), (2.2, .16, .5), .02)
    # gallery across, with those who go to their shift
    m.box(g, 'steel', (0, -3.12, -62), (31, .22, 1.8)); [m.tube(g, 'iron', [(-15, y, -61.1), (15, y, -61.1)], .05, 5) for y in (-2.4, -1.9)]; [m.box(g, 'iron', (x, -2.45, -61.1), (.08, 1.15, .08)) for x in np.arange(-15, 15.1, 2.5)]; [m.bar(g, 'steel', (x, HY, -62), (x, -3.2, -62), .4, .4) for x in (-10, 10)]
    for k, (x, y, z) in enumerate(LAMPS):
        n = f'chan:lamp{k}'; m.tube(g, 'iron', [(x, 9.6 if abs(x) > 12 else 12.5, z), (x, y + .75, z)], .03, 5)
        with m.at((x, y, z)): m.lathe(g, 'steel', [(.75, .0), (.70, .10), (.30, .48), (.16, .60), (.16, .80), (.0, .82)], 14); m.lathe(g, 'iron', [(.16, .5), (.28, .44), (.68, .06), (.73, .0)], 14); m.lathe(n, 'bulb', [(.0, -.06), (.22, .02), (.28, .16), (.20, .32), (.0, .34)], 10)
        card(m, n, 'glare', (x, y, z + .8), 2.7, 2.7)
    for k, ((x, y, z), (x2, y2, z2), w) in enumerate((((-15, 15, -34), (-3.5, HY, -47), 4.6), ((-3, 17, -58), (7, HY, -70), 6), ((12, 14, -48), (21, HY, -58), 5), ((-19, 14, -76), (-9, HY, -88), 6), ((7, 17, -88), (15, HY, -100), 7), ((-24, 13, -20), (-13, HY, -31), 4))): shaft(m, (x, y, z), (x2, y2, z2), w * (1.5, 1.0, 1.25, .8, 1.5, 1.2)[k], ('day1', 'day', 'day1', 'day', 'day2', 'day2')[k])
    yard(m)
    # smoke hangs in layers
    for x, y, z, w, h in ((-9, 5.6, -52, 24, 4), (10, 6.6, -60, 26, 5), (0, -5.6, -84, 40, 4), (8, -6.2, -58, 26, 3)): card(m, 'drift', 'mist', (x, y, z), w, h)


def hallway(m):
    """What stands on that floor: the track of the slag cars, two rows of ingot moulds that cool down, plates on trestles."""
    g = 'static'
    for x in (-1.15, 1.15): m.box(g, 'worn', (x + .6, HY + .09, -83), (.13, .16, 76))
    for z in range(-48, -120, -5): m.box(g, 'iron', (.6, HY + .02, z), (3.2, .08, .34))
    for s in (-1, 1):
        for i in range(8):
            x, z = .6 + s * 3.35, -50.0 - 5.6 * i + (1.1 if s > 0 else 0); m.box(g, 'iron', (x, HY + .52, z), (1.25, 1.04, 1.9), .07); [m.box(g, 'iron', (x + q * .70, HY + .72, z), (.16, .22, .5)) for q in (-1, 1)]
            if (i * 3 + (s > 0)) % 4 != 3: m.quad(f'chan:runner{i % 2}', 'cooling', (x - .46, HY + 1.05, z + .78), (x + .46, HY + 1.05, z + .78), (x + .46, HY + 1.05, z - .78), (x - .46, HY + 1.05, z - .78), (.1 * i, .13 * i, .1 * i + .22, .13 * i + .4))
    for x, z in ((-8.6, -50), (9.0, -57), (-8.8, -72)): [m.box(g, ('steel', 'iron', 'steel', 'scorch')[k], (x + .08 * (-1) ** k, HY + .42 + .19 * k, z + .1 * k), (2.6, .13, 4.2), .02) for k in range(4)]; [m.box(g, 'iron', (x, HY + .17, z + q), (2.8, .34, .3)) for q in (-1.4, 1.4)]


def strand(m, g, mat, P, R, T, seg=10, u0=.17, u1=.27, push=0.0):
    """Falling metal: rings of half width R = (x, z) along P. u from u0 to u1 and back round it (the part of the picture without crust: long streaks, no blotches), v follows the seconds of the fall, so the picture runs as fast as the metal. push: towards the camera."""
    n = len(P); V, F, U = [], [], []
    for i in range(n):
        t = (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized(); x = t.cross(Vector((0, 0, 1))).normalized(); x = -x if x.x < 0 else x
        V += [P[i] + x * R[i][0] * math.cos(a) + Vector((0, 0, R[i][1] * math.sin(a) + push)) for a in [2 * math.pi * j / seg for j in range(seg)]]
    for i in range(n - 1):
        for j in range(seg): k = (j + 1) % seg; F.append((i * seg + j, (i + 1) * seg + j, (i + 1) * seg + k, i * seg + k)); a, b = (u0 + (u1 - u0) * (.5 - .5 * math.cos(2 * math.pi * q / seg)) for q in (j, j + 1)); U.append([(a, T[i]), (a, T[i + 1]), (b, T[i + 1]), (b, T[i])])
    F += [tuple(range(seg)), tuple(range((n - 1) * seg, n * seg))[::-1]]; U += [[(.5, T[0])] * seg, [(.5, T[-1])] * seg]; m.add(g, mat, V, F, U)


def fall(L, h, v0=(.50, -1.9), n=14):
    """Way of the metal from the lip down: places and seconds, close together where it leaves the lip."""
    end = (v0[1] + math.sqrt(v0[1] ** 2 + 2 * 9.81 * h)) / 9.81; T = [end * (i / (n - 1)) ** 1.25 for i in range(n)]; return [Vector((L.x + v0[0] * t, L.y + v0[1] * t - 4.905 * t * t, L.z)) for t in T], T


def pour(m, name, chan, L, h, k=1.0, inside=()):
    """A pour: a sheet over the lip that draws together into a round rope, white-hot in the middle, and falls into lumps further down."""
    P, T = fall(L, h); V = [t * .28 for t in T]; r = np.random.default_rng(5); S = lambda t: float(np.interp(t / T[-1], (0, .10, .30, .62, .85, 1), (.27, .225, .185, .150, .115, .080))) * k; wob = [1 + .10 * math.sin(9 * i) * min(1, i / 5) for i in range(len(P))]
    A = [L + Vector(p) for p, _ in inside]; TA = [-.028 * (len(A) - i) for i in range(len(A))]
    z = lambda t: float(np.interp(t / T[-1], (0, .16, .4), (1.45, 1.12, 1.0)))
    strand(m, name, 'streamrim', A + P, [(q, q * 1.5) for _, q in inside] + [(S(t) * w, S(t) * w * z(t)) for t, w in zip(T, wob)], TA + V)
    strand(m, name, 'stream', A + P, [(q * .7, q * 1.2) for _, q in inside] + [(S(t) * .62 * (2 - w), S(t) * z(t) * .85) for t, w in zip(T, wob)], TA + V, 8, .19, .235, .055 * k)
    return P, T


def lumps(m, g, L, y0, y1, step, size, side, seed, n=6):
    """Drops one below the other, `step` metres apart: their node falls by one step and starts again, so the rope seems to fall apart."""
    r = np.random.default_rng(seed); one = [(r.uniform(-side, side), r.uniform(-side, side) * .6, r.uniform(0, step), r.uniform(.6, 1.1) * size, r.uniform(1.5, 2.9)) for _ in range(n)]
    for c in range(int((y0 - y1) / step)):
        for x, z, dy, q, long in one:
            p = Vector((L.x + x * (.6 + .4 * c), y0 - c * step - dy, L.z + z + .1)); V = [p + Vector((0, -q * long * .8, 0))] + [p + Vector((q * k * a, q * long * y, q * k * b)) for y, k in ((-.42, .82), (.32, .80)) for a, b in ((1, 0), (0, 1), (-1, 0), (0, -1))] + [p + Vector((0, q * long * 1.2, 0))]      # a few pixels: four sides are enough
            F = [f for i in range(4) for a, b in [(1 + i, 1 + (i + 1) % 4)] for f in ((0, a, b), (b, a, a + 4, b + 4), (9, b + 4, a + 4))]; m.add(g, 'drop', V, F, [[(.5, .5)] * len(f) for f in F])


def chimney(m, x, h, r): 
    with m.at((x, 0, -140)): m.lathe('static', 'brick', [(r * 1.15, HY - 3), (r * .7, h), (r * .82, h + .2), (r * .82, h + 1), (r * .5, h + 1)], 14)


def yard(m):
    """Outside the open end, in the morning haze: hot-blast stoves with domes, the blast furnace, the inclined bridge that feeds it, pipes, lamps."""
    g = 'static'
    for x, z, h, r in ((-13.5, -134, 11, 2.3), (-8.2, -137, 11.6, 2.3), (-2.9, -140, 11.2, 2.3)):
        with m.at((x, 0, z)): m.lathe(g, 'scorch', [(r, HY - 2), (r, h - r), (r * .92, h - r * .55), (r * .6, h - r * .15), (.0, h)], 18); [m.lathe(g, 'iron', [(r + .02, y), (r + .22, y), (r + .22, y + .25), (r + .02, y + .25)], 18) for y in (-3.5, 1, 5.5)]; m.tube(g, 'iron', [(0, h - .2, 0), (0, h + 2, 0), (5.2, h + 2, -3)], .45, 9)
    with m.at((8.5, 0, -138)): m.lathe(g, 'scorch', [(4.2, HY - 2), (4.0, -2), (3.1, 6), (2.0, 11), (2.0, 14), (1.2, 15.5), (0, 15.6)], 20); [m.lathe(g, 'iron', [(q, y), (q + .8, y), (q + .8, y + .2), (q, y + .2)], 20) for q, y in ((3.9, -1), (3.2, 5), (2.0, 11.4))]; [m.box('chan:row1', 'warm', (math.sin(a) * (q + .85), y + .9, math.cos(a) * (q + .85)), (.22, .22, .1)) for q, y in ((3.9, -1), (3.2, 5), (2.0, 11.4)) for a in (-1.0, -.35, .35, 1.0)]
    m.bar(g, 'steel', (22, -6, -128), (10, 14.5, -137), 1.7, 1.5)
    for t in (.15, .4, .65, .9): p = Vector((22, -6, -128)).lerp(Vector((10, 14.5, -137)), t); m.bar(g, 'iron', p, (p.x + .5, HY - 2, p.z), .35, .35); m.box('chan:row2', 'warm', (p.x, p.y + .3, p.z + 1.0), (.5, .25, .1))
    for x, y, z, w, h in ((-7, -3.5, -128, 34, 9), (9, -4.5, -126, 30, 8), (0, 3, -150, 60, 12)): card(m, 'drift', 'mist', (x, y, z), w, h)


def strip(m, g, x, z0, z1, w, y, n=10):
    for i in range(n): a, b = z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n; m.quad(g, 'runner', (x - w / 2, y, a), (x + w / 2, y, a), (x + w / 2, y, b), (x - w / 2, y, b), (0, -a / 3, w / 3, -b / 3))


def shaft(m, a, b, w, c):
    a, b = Vector(a), Vector(b); d = (b - a).normalized()
    for q in range(3): x = d.cross(Vector(((0, 0, 1), (.8, 0, .6), (-.7, 0, .7))[q])).normalized() * w * (.62, .5, .42)[q]; m.quad(f'chan:{c}', 'shaft', b - x, b + x, a + x * .7, a - x * .7, (0, 0, 1, 1))


# --------------------------------------------------- the founder and his ladle
def founder(m):
    """Eleven metres, older than the hall. A furnace burns in his chest. Arms hang straight down here; life.py moves them."""
    b, h = 'node:founder', 'node:fhead'
    with m.at(FOUNDER, ry=YAW):
        for s in (-1, 1): m.box(b, 'iron', (s * 1.0, 2.3, 0), (1.15, 4.6, 1.3), .15); m.box(b, 'steel', (s * 1.0, 3.4, .62), (1.25, 2.0, .28), .1)
        m.box(b, 'iron', (0, 4.95, 0), (3.0, .95, 1.7), .2); m.lathe(b, 'iron', [(1.05, 5.2), (1.05, 5.75)], 18)
        # heat apron: three heavy plates
        for i in (-1, 0, 1): m.box(b, 'steel', (i * .92, 4.55 - .12 * abs(i), 1.02), (.86, 1.9, .14), .05); rivets(m, b, (i * .92 - .32, 5.32 - .12 * abs(i), 1.10), (i * .92 + .32, 5.32 - .12 * abs(i), 1.10), 4, .05)
        # chest: a boiler lying under plates
        m.lathe(b, 'steel', [(1.25, 5.65), (1.62, 5.9), (1.86, 6.5), (1.92, 7.4), (1.78, 8.3), (1.35, 8.95), (.75, 9.2), (.0, 9.25)], 26)
        for y, r in ((6.02, 1.72), (8.32, 1.82)): m.lathe(b, 'iron', [(r + .0, y - .12), (r + .09, y - .10), (r + .09, y + .10), (r, y + .12)], 26); [rivets(m, b, (math.sin(a) * (r + .09), y, math.cos(a) * (r + .09)), (math.sin(a) * (r + .09), y, math.cos(a) * (r + .09)), 1, .055, (math.sin(a), 0, math.cos(a))) for a in np.linspace(-1.45, 1.45, 15)]
        # fire door with grate
        with m.at((0, 7.2, 1.80)): m.box(b, 'iron', (0, 0, .06), (1.62, 1.22, .22), .08); m.box(b, 'dark', (0, 0, .14), (1.30, .90, .10)); m.quad(b + ':fire', 'fire', (-.62, -.42, .20), (.62, -.42, .20), (.62, .42, .20), (-.62, .42, .20), (0, 0, .5, .35)); [m.box(b, 'iron', (-.54 + .18 * i, 0, .25), (.07, .94, .07), .01) for i in range(7)]; m.box(b, 'iron', (-.88, 0, .12), (.14, .7, .2), .03)
        card(m, b + ':fire', 'halo', (0, 7.2, 2.6), 4.2, 3.6)
        for s in (-1, 1):
            m.tube(b, 'iron', [(s * 1.35, 8.55, 0), (s * 2.0, 8.40, 0)], .62, 14, True)
            m.tube(b, 'iron', [(s * 1.05, 8.6, -.95), (s * 1.25, 10.1, -1.25), (s * 1.25, 11.5, -1.3)], [.26, .26, .30], 12); m.tube(b, 'iron', [(s * .9, 6.2, 1.45), (s * 1.75, 6.9, 1.05), (s * 1.8, 7.9, .8), (s * 1.6, 8.5, .5)], .09, 7)
        m.box(b, 'steel', (0, 7.4, -1.7), (2.4, 2.6, .9), .2)
        # number of the house on his chest plate
        m.box(b, 'hazard', (0, 8.52, 1.50), (1.5, .16, .10), .02)
        # head: a founder's mask, one slit
        m.lathe(h, 'iron', [(.55, 9.15), (.55, 9.45)], 14)
        with m.at((0, 9.98, .15)):
            m.box(h, 'steel', (0, 0, 0), (1.25, 1.18, 1.25), .26); m.box(h, 'iron', (0, -.02, .60), (1.06, .98, .20), .09); m.box(h, 'dark', (0, .14, .70), (.84, .22, .06), .02); m.box(h + ':eye', 'eye', (0, .14, .725), (.70, .095, .03), .01); card(m, h + ':eye', 'halo', (0, .14, 1.0), 1.6, .9)
            for i in range(4): m.box(h, 'dark', (-.24 + .16 * i, -.30, .705), (.06, .26, .03))
            m.box(h, 'iron', (0, .60, .30), (1.42, .12, 1.3), .05); [m.tube(h, 'iron', [(s * .62, 0, 0), (s * .80, 0, 0)], .26, 12, True) for s in (-1, 1)]; m.box(h, 'steel', (0, .72, -.1), (.22, .34, 1.0), .06)
        for s, n in ((1, 'R'), (-1, 'L')):
            skin = 'scorch' if n == 'R' else 'steel'; up, lo = f'node:arm{n}', f'node:fore{n}'; x, y = s * SHOULDER[0], SHOULDER[1]; z = .25
            m.tube(up, 'iron', [(x - .55, y, z), (x + .55, y, z)], .60, 16, True)
            m.box(up, skin, (x + s * .12, y + .22, z), (1.45, 1.05, 1.6), .28); m.box(up, 'hazard', (x + s * .16, y - .26, z + .02), (1.5, .16, 1.64), .03); rivets(m, up, (x - .5, y + .45, z + .82), (x + .6, y + .45, z + .82), 5, .06)
            m.tube(up, 'iron', [(x, y - .3, z), (x, y - UPPER, z)], [.40, .34], 14); m.box(up, skin, (x, y - 1.45, z + .06), (.86, 1.35, .84), .14); m.tube(up, 'iron', [(x - .30, y - .7, z + .46), (x - .26, y - 2.5, z + .44)], .10, 8); m.tube(up, 'rubber', [(x + .25, y - .5, z - .45), (x + .42, y - 1.6, z - .5), (x + .25, y - 2.7, z - .42)], .10, 7)
            e = y - UPPER; m.tube(lo, 'iron', [(x, e, z - .52), (x, e, z + .52)], .47, 16, True); m.tube(lo, 'iron', [(x, e, z + .52), (x, e, z + .60)], .26, 8, True)
            m.tube(lo, skin, [(x, e - .35, z), (x, e - .8, z), (x, e - 2.05, z), (x, e - 2.25, z)], [.36, .60, .50, .34], 14, True); m.box(lo, 'iron', (x, e - 1.4, z + .50), (.62, 1.3, .20), .07); [m.lathe(lo, 'iron', [(.62, 0), (.66, .04), (.66, .12), (.62, .16)], 14) if 0 else m.tube(lo, 'iron', [(x, e - 1.0 - .7 * i, z), (x, e - 1.12 - .7 * i, z)], .64 - .04 * i, 16, True) for i in range(2)]
            m.box(lo, 'iron', (x, e - 2.5, z), (.82, .52, .64), .12)
            for k in range(3): m.tube(lo, 'iron', [(x - .28 + .28 * k, e - 2.65, z + .12), (x - .30 + .30 * k, e - 2.98, z + .34), (x - .24 + .24 * k, e - 3.22, z + .16)], [.13, .12, .08], 7, True)
            m.tube(lo, 'iron', [(x, e - 2.6, z - .25), (x, e - 2.95, z - .42), (x, e - 3.18, z - .14)], [.14, .13, .09], 7, True)
        x, y = SHOULDER[0], SHOULDER[1] - UPPER; z = .25      # what the pour leaves in the plates of that arm
        for k in range(3): m.tube('node:foreR:ember', 'ember', [(x, y - .86 - .42 * k, z), (x, y - .93 - .42 * k, z)], .615 - .035 * k, 14)
        m.box('node:foreR:ember', 'ember', (x, y - 2.22, z), (.70, .07, .56)); m.box('node:armR:ember', 'ember', (x, y + .62, z + .06), (.80, .06, .80)); card(m, 'node:foreR:ember', 'halo', (x, y - 2.0, z + .9), 2.6, 2.6)
        # the rabble: a long iron with a plate, in his left hand
        x, e = -SHOULDER[0], SHOULDER[1] - UPPER - LOWER; m.tube('node:rabble', 'iron', [(x, e - 3.4, .25), (x, e + 5.4, .25)], .10, 8, True); m.box('node:rabble', 'iron', (x, e + 5.3, .25), (1.0, .5, .14), .04)


def ladle(m):
    n = 'node:ladle'; p = LADLE
    with m.at(p):
        m.lathe(n, 'steel', [(.0, -2.0), (1.06, -2.0), (1.14, -1.86), (1.42, 1.38), (1.50, 1.40), (1.50, 1.56), (1.24, 1.56)], 30); m.lathe(n, 'brick', [(1.24, 1.56), (1.16, 1.0), (1.10, .7)], 30)
        for y, r in ((-1.2, 1.24), (.0, 1.33), (.9, 1.41)): m.lathe(n, 'iron', [(r - .03, y - .12), (r + .09, y - .10), (r + .09, y + .10), (r - .03, y + .12)], 30)
        for a in np.arange(0, 360, 30): q = math.radians(a); m.box(n, 'iron', (1.36 * math.cos(q), -.6, 1.36 * math.sin(q)), (.10, 1.1, .10), .02, ry=-a)
        m.lathe(n + ':melt', 'melt', [(1.20, 1.22), (.0, 1.22)], 24); m.box(n, 'iron', (1.52, 1.44, 0), (.42, .16, .62), .05)      # surface; lip
        for s in (-1, 1): m.tube(n, 'iron', [(0, 0, s * 1.3), (0, 0, s * 1.78)], .24, 14, True)
        m.box(n, 'iron', (-1.62, .25, 0), (.30, .22, 1.1), .05); m.tube(n, 'iron', [(-1.86, .25, -.55), (-1.86, .25, .55)], .10, 8, True); [m.box(n, 'iron', (-1.70, .25, s * .5), (.36, .14, .12), .02) for s in (-1, 1)]
        card(m, n + ':melt', 'halo', (0, 1.9, .4), 6.0, 3.4)
        # yoke and ropes: hang straight while the ladle tips
        y = 'node:yoke'
        for s in (-1, 1): m.box(y, 'hazard', (0, 1.35, s * 1.70), (.34, 3.3, .14), .04)
        m.box(y, 'steel', (0, 3.05, 0), (.6, .55, 3.9), .08); m.box(y, 'iron', (0, 3.75, 0), (.55, .95, .9), .12); [m.tube(y, 'iron', [(sx * .18, 4.1, sz * .3), (sx * .18, 9.6, sz * .3)], .035, 5) for sx in (-1, 1) for sz in (-1, 1)]; m.box(y, 'steel', (0, 9.9, 0), (2.6, .9, 2.4), .1); m.box(y, 'steel', (0, 9.9 + .0, -1.6), (1.2, .5, .8), .06)
    m.bar('static', 'steel', (-15.5, 10.7, -40.7), (15.5, 10.7, -40.7), .5, 1.2); m.bar('static', 'steel', (-15.5, 10.7, -38.1), (15.5, 10.7, -38.1), .5, 1.2)
    # the pour: a thin rope of iron, wider where it falls apart, and what it lights up
    # life.py moves it with the lip while the ladle tips, so it reaches deeper than the basin (.75 m).
    L = LIP; h = L.y - BASIN; pts, _ = pour(m, 'node:stream', 'stream', L, h + .75, 1.0, (((-.17, .27, 0), .12), ((-.07, .10, 0), .20)))
    foot = min(pts, key=lambda p: abs(p.y - BASIN)); foot = Vector((foot.x, BASIN, foot.z)); lumps(m, 'node:beads:stream', foot, BASIN + 2.5, BASIN - .7, .8, .062, .115, 3, 8); lumps(m, 'node:drips:stream', foot, BASIN + 3.4, BASIN - .6, 1.0, .032, .32, 11, 6)
    card(m, 'chan:pour', 'halo', (foot.x, BASIN + .8, L.z + 1.2), 8.5, 6.0); card(m, 'chan:pour', 'halo', (foot.x, BASIN + .45, L.z + 1.3), 3.2, 2.4); card(m, 'chan:haze', 'halo', (foot.x - 1.5, -.5, L.z + 1.6), 30, 17); card(m, 'chan:pour', 'halo', (L.x + .1, L.y - 1.4, L.z + .8), 2.4, 6.5)
    b = 'static'; m.box(b, 'concrete', (foot.x, BASIN - .55, L.z), (5.6, 1.1, 2.6), .1); m.box(b, 'iron', (foot.x, BASIN + .02, L.z + 1.2), (5.7, .28, .3), .05); m.box(b, 'iron', (foot.x, BASIN + .02, L.z - 1.2), (5.7, .28, .3), .05); m.quad('chan:basin', 'runner', (foot.x - 2.6, BASIN + .05, L.z + 1.1), (foot.x + 2.6, BASIN + .05, L.z + 1.1), (foot.x + 2.6, BASIN + .05, L.z - 1.1), (foot.x - 2.6, BASIN + .05, L.z - 1.1), (0, 0, 1.6, .7))
    m.box(b, 'concrete', (foot.x, (BASIN - 1.1 + HY) / 2, L.z), (4.6, BASIN - 1.1 - HY, 2.0)); sparks(m, 'chan:pour', foot + Vector((0, .15, .2)), 150, .8, 8.5, 1.4); sparks(m, 'chan:pour', foot + Vector((0, .3, .4)), 90, .45, 12.5, 1.7); sparks(m, 'chan:pour', L + Vector((.1, -.1, .2)), 30, .5, 3.5, 1.1)


def sparks(m, g, p, n, spread, speed, life, up=1.0):
    """n cards; normal = way they fly, second UV = speed and life (life.py fills it from the picture coordinates of the group name)."""
    p = Vector(p)
    for i in range(n):
        a = U(0, 2 * math.pi); d = Vector((math.cos(a) * spread, up * U(.35, 1.1), math.sin(a) * spread * .8)).normalized(); x = d.orthogonal().normalized() * .012; y = d.cross(x).normalized() * .012; q = p + Vector((U(-.12, .12), 0, U(-.12, .12))); m.add(f'{g}|spark|{speed}|{life}', 'spark', [q - x - y, q + x - y, q + x + y, q - x + y], [(0, 1, 2, 3)], [[(0, 0), (1, 0), (1, 1), (0, 1)]])


# ------------------------------------------------------------- press and furnace
def press(m):
    p = PRESS; g = 'static'
    with m.at(p, ry=10):
        for x in (-2.0, 2.0):
            for z in (-1.0, 1.0): m.tube(g, 'iron', [(x, HY + .2, z), (x, 4.4, z)], .30, 14)
        m.box(g, 'concrete', (0, -8.6, 0), (7.0, 2.4, 4.6), .1); m.box(g, 'steel', (0, -5.6, 0), (6.0, 4.4, 3.6), .2); m.box(g, 'iron', (0, -3.25, 0), (3.0, .5, 2.4), .08); m.box(g, 'steel', (0, 4.7, 0), (5.8, 1.7, 3.6), .25); m.lathe(g, 'steel', [(1.15, 5.5), (1.15, 7.6), (.9, 7.9), (.0, 8.0)], 20); m.box(g, 'hazard', (0, 3.95, 1.82), (5.6, .3, .06)); rivets(m, g, (-2.7, 5.2, 1.82), (2.7, 5.2, 1.82), 12, .07)
        [plate(m, g, (x, 4.72, 1.84), 1.7, 1.3, n=8) for x in (-1.9, 0, 1.9)]; [m.tube(g, 'iron', [(x, 5.55, z), (x, 5.95, z)], .46, 6, True) for x in (-2.0, 2.0) for z in (-1.0, 1.0)]; [flange(m, g, (x, y, z), .30) for x in (-2.0, 2.0) for z in (-1.0, 1.0) for y in (-2.9, 3.75)]
        for q in (-1, 1): m.tube(g, 'rubber', [(q * .8, 6.6, 1.0), (q * 1.7, 6.7, 1.5), (q * 2.65, 5.9, 1.75), (q * 2.72, 3.2, 1.7), (q * 2.75, -3.0, 1.75)], .085, 8); m.tube(g, 'worn', [(q * 2.5, 5.6, 1.86), (q * 2.5, 2.6, 1.86), (q * 2.5, -3.2, 1.86)], .045, 7); [m.box(g, 'iron', (q * 2.6, y, 1.80), (.42, .10, .16), .02) for y in (3.2, 1.0, -1.2)]
        for y in (-4.4, -6.0): [plate(m, g, (x, y, 1.84), 1.7, 1.3, n=8) for x in (-1.9, 0, 1.9)]
        [m.box('node:ram', 'steel', (x, .85, 1.50), (.14, 1.42, .20), .03) for x in (-1.45, -.5, .5, 1.45)]; rivets(m, 'node:ram', (-2.3, 1.42, 1.46), (2.3, 1.42, 1.46), 14, .045)
        n = 'node:ram'; m.box(n, 'steel', (0, .85, 0), (5.0, 1.5, 2.9), .18); m.box(n, 'iron', (0, -.25, 0), (2.5, .8, 1.9), .10); m.tube(n, 'iron', [(0, 1.5, 0), (0, 6.4, 0)], .55, 18); m.box(n, 'hazard', (0, .26, 1.47), (4.9, .22, .05)); [m.tube(n, 'iron', [(x, .1, z), (x, 1.6, z)], .42, 14, True) for x in (-2.0, 2.0) for z in (-1.0, 1.0)]
        m.box('node:billet:billet', 'slab', (.1, -2.62, .1), (1.9, .74, 1.0), .10); card(m, 'node:billet:billet', 'halo', (.1, -2.5, 1.3), 5.2, 3.6)
        sparks(m, 'chan:strike', (.1, -2.3, .7), 90, 1.3, 9.0, .8, .35)
        with m.at((3.9, -3.35, 1.9), ry=-70): man(m, 'smith', 'steel', 1.25); tongs(m, 'node:tongs', 1.25)
        m.box(g, 'steel', (4.4, -6.5, 1.9), (2.2, 6.3, 2.2), .06)
    for i, (x, z, w) in enumerate(((-10.0, -21.5, 6.0), (-5.6, -20.0, 3.4), (-13.8, -21, 3.6))): card(m, f'node:dust{i}:dust{i}', 'dust', (x, 6.0, z), w, 3.6)


def furnace(m):
    p = FURNACE; g = 'static'
    with m.at(p, ry=-9):
        m.box(g, 'brick', (0, -4.45, -1.5), (9.0, 10.5, 4.0), .1); m.box(g, 'steel', (0, .98, .56), (9.3, .55, .35), .05); m.box(g, 'steel', (0, -4.5, .6), (9.3, .4, .5), .05); m.box(g, 'steel', (0, 1.9, -1.5), (7.4, 1.3, 3.2), .3); [m.box(g, 'steel', (x, -1.8, .58), (.42, 5.6, .32), .04) for x in (-4.4, -1.5, 1.5, 4.4)]; [m.tube(g, 'iron', [(x, 2.8, -1.8), (x, 5.2, -1.8), (x + 1.2, 6.4, -2.2), (x + 1.2, 13, -2.6)], .55, 12) for x in (-2.6, 1.6)]
        [m.box(g, 'steel', (-3.3 + 1.1 * i, 1.9, .16), (.16, 1.26, .16), .03) for i in range(7)]; rivets(m, g, (-4.4, 1.08, .745), (4.4, 1.08, .745), 26, .05); [flange(m, g, (x, y, -1.8), .55) for x in (-2.6, 1.6) for y in (3.1, 4.7)]; [m.tube(g, 'iron', [(x, 1.4, .66), (x, -5.0, .66)], .05, 7) for x in (-4.72, 4.72)]
        for x in (-4.4, -1.5, 1.5, 4.4): rivets(m, g, (x - .13, .6, .745), (x - .13, -4.4, .745), 14, .035); rivets(m, g, (x + .13, .6, .745), (x + .13, -4.4, .745), 14, .035)
        for x in (-2.95, 0, 2.95): m.box(g, 'iron', (x, -1.62, .66), (2.55, .22, .24), .04); m.tube(g, 'worn', [(x - .95, 1.28, .82), (x + .95, 1.28, .82)], .05, 8, True); [m.tube(g, 'iron', [(x + d - .05, 1.24, .82), (x + d + .05, 1.24, .82)], .13, 12, True) for d in (-.8, .8)]
        with m.at((-5.0, -2.6, .9)): m.box(g, 'cream', (0, 0, 0), (.8, 1.3, .4), .04); [m.box(f'chan:desk{i}', 'signal', (-.2 + .2 * i, .42, .21), (.09, .07, .02)) for i in range(3)]
        for i, x in enumerate((-2.95, 0, 2.95)):
            m.box(g, 'dark', (x, -2.7, .42), (2.1, 1.9, .3)); m.quad(f'chan:mouth{i}', 'fire', (x - 1.0, -3.6, .59), (x + 1.0, -3.6, .59), (x + 1.0, -1.8, .59), (x - 1.0, -1.8, .59), (.1, .1, .7, .6)); n = f'node:door{i}'; m.box(n, 'iron', (x, -2.68, .80), (2.3, 2.0, .16), .05); [m.box(n, 'iron', (x, -2.68 + dy, .90), (2.3, .16, .10), .02) for dy in (-.6, 0, .6)]; [m.tube(n, 'iron', [(x + dx, -1.7, .82), (x + dx, 1.2, .82)], .03, 5) for dx in (-.8, .8)]
            card(m, f'chan:mouth{i}', 'halo', (x, -2.7, 1.7), 5.0, 3.8)
        m.box(g, 'steel', (0, -5.0, 2.6), (9.4, .3, 3.6), .04)
        with m.at((-1.3, -4.84, 2.5), ry=172): man(m, 'stoker', 'cream', 1.2); rake(m, 'node:rake', 1.2)


def rollers(m):
    g, y, z = 'static', ROLL_Y, ROLL_Z
    for s in (-1, 1): m.box(g, 'steel', (0, y - .16, z + s * .72), (31, .34, .12), .02); m.box(g, 'iron', (0, y + .02, z + s * .72), (31, .04, .20))
    for x in np.arange(-15, 15.1, .75): m.tube(g, 'iron', [(x, y - .07, z - .66), (x, y - .07, z + .66)], .105, 9, True)
    for x in np.arange(-14, 14.1, 3.5): m.box(g, 'steel', (x, (y - .3 + HY) / 2, z), (.35, y - .3 - HY, 1.0)); m.box(g, 'iron', (x, y - .12, z + .86), (.34, .30, .22), .04)
    for x in np.arange(-14.25, 14.3, 1.5): m.box(g, 'worn', (x, y + .045, z + .72), (.12, .03, .14), .008); m.box(g, 'iron', (x, y - .16, z + .80), (.20, .22, .06), .02)
    for n in ('node:slabA:slab', 'node:slabB:slabB'): m.box(n, 'slab', (0, y + .165, z), (3.3, .24, .98), .05), card(m, n, 'halo', (0, y + .30, z + .75), 6.4, 1.9)


def crane(m):
    """Far bridge crane; it carries what is left of old machines to the fire."""
    n, z = 'node:crane', -72; m.box(n, 'hazard', (0, 10.6, z), (2.6, .9, 2.4), .1); m.bar('static', 'steel', (-15.5, 11.3, z + 1.3), (15.5, 11.3, z + 1.3), .5, 1.3); m.bar('static', 'steel', (-15.5, 11.3, z - 1.3), (15.5, 11.3, z - 1.3), .5, 1.3); [m.tube(n, 'iron', [(s * .4, 10.2, z), (s * .4, 3.2, z)], .05, 5) for s in (-1, 1)]
    with m.at((0, 2.0, z)):
        m.lathe(n, 'hazard', [(.0, 0), (1.5, 0), (1.5, .45), (.5, .75), (.4, 1.3), (.0, 1.3)], 18)
        for i in range(26): a = U(0, 6.28); r = U(0, 1.25); q = (r * math.cos(a), -U(.15, 1.35) * (1.15 - r * .5), r * math.sin(a)); (m.box(n, ('iron', 'steel')[i % 2], q, (U(.3, 1.0), U(.2, .5), U(.3, .8)), .06, ry=U(0, 180)) if i % 3 else m.tube(n, 'iron', [q, (q[0] + U(-.4, .4), q[1] - U(.5, 1.1), q[2] + U(-.3, .3))], U(.10, .2), 7, True))


# ------------------------------------------------------------------- the shift
SMITH, STOKER, GRINDER = ((3.9, -3.35, 1.9), -70, 1.25), ((-1.3, -4.84, 2.5), 172, 1.2), ((4.75, -1.15, -11.55), -70, 1.3)      # the first two in the frame of press and furnace
WALKERS = (('gal0', (-14.2, -3.0, -61.7), 90, 1.15), ('gal1', (14.2, -3.0, -62.3), -90, 1.2), ('hall0', (9.5, HY, -34), math.degrees(math.atan2(-6.5, -66)), 1.2))


def man(m, name, paint, s=1.0, far=False):
    """Worker of 1.75 m, a machine in work clothes: round limbs, jacket of plates, apron, hard hat, bottle on the back. Rest pose of figure.py, facing +z; one group a joint."""
    n = f'node:{name}_'; k = 8 if far else 14; j = 6 if far else 10; X, Y = fig.SX, fig.SY
    with m.at(s=s):
        m.lathe(n + 'hip', 'iron', [(.0, .70), (.12, .71), (.17, .76), (.175, .84), (.13, .91)], k); m.lathe(n + 'hip', 'rubber', [(.180, .845), (.186, .86), (.186, .89), (.180, .905)], k)
        m.lathe(n + 'bend', 'rubber', [(.125, .86), (.14, .92), (.125, .98)], k)
        m.lathe(n + 'twist', paint, [(.13, .95), (.185, .99), (.225, 1.10), (.235, 1.22), (.205, 1.32), (.12, 1.385), (.0, 1.39)], k)
        m.tube(n + 'twist', 'iron', [(-X + .02, Y, 0), (X - .02, Y, 0)], .085, j, True); m.lathe(n + 'head', 'rubber', [(.065, 1.37), (.065, 1.47)], j)
        m.lathe(n + 'nod', paint if not far else 'iron', [(.05, 1.44), (.105, 1.46), (.125, 1.52), (.125, 1.62), (.10, 1.68)], k); m.box(n + 'nod', 'dark', (0, 1.565, .115), (.19, .085, .05), .02); m.box(n + 'nod', 'eye', (0, 1.565, .142), (.13, .028, .012))
        m.lathe(n + 'nod', 'hazard', [(.175, 1.635), (.172, 1.65), (.135, 1.655), (.128, 1.70), (.09, 1.75), (.0, 1.765)], k)      # hard hat
        if not far:
            m.box(n + 'twist', 'iron', (0, 1.16, .212), (.20, .17, .05), .022); m.lathe(n + 'twist', 'worn', [(.236, 1.075), (.243, 1.085), (.243, 1.10), (.237, 1.11)], k); [m.box(n + 'hip', 'dark', (q * .085, .70, .165 - .02 * abs(q)), (.165, .32, .03), .012, q * 16) for q in (-1, 1)]; m.tube(n + 'twist', 'steel', [(.0, .98, -.27), (.0, 1.30, -.27)], .075, 10, True); m.tube(n + 'twist', 'rubber', [(.0, 1.31, -.27), (.10, 1.40, -.20), (.12, 1.36, -.06)], .018, 6); [m.box(n + 'twist', 'worn', (0, y, -.27), (.17, .025, .17), .006) for y in (1.04, 1.24)]
            [m.box(n + 'nod', 'rubber', (q * .128, 1.565, 0), (.03, .10, .10), .012) for q in (-1, 1)]
        for i, q in enumerate((-1, 1)):
            U_, F_ = Y - fig.UPPER, Y - fig.UPPER - fig.FORE
            with m.at((q * X, Y, 0)): m.lathe(n + f'up{i}', paint, [(.0, -.115), (.075, -.10), (.105, -.04), (.108, .03), (.075, .09), (.0, .105)], j)
            m.tube(n + f'up{i}', 'iron', [(q * X, Y - .06, 0), (q * X, U_, 0)], [.062, .052], j); m.tube(n + f'fo{i}', 'worn', [(q * X - .058, U_, 0), (q * X + .058, U_, 0)], .058, j, True)
            m.tube(n + f'fo{i}', paint, [(q * X, U_ - .03, 0), (q * X, U_ - .10, 0), (q * X, F_ + .06, 0)], [.05, .066, .048], j, True); m.box(n + f'fo{i}', 'rubber', (q * X, F_ - .005, .012), (.085, .13, .10), .03); m.box(n + f'fo{i}', 'rubber', (q * (X - .045), F_ + .01, .055), (.035, .075, .04), .012)
            H, K, A = fig.HIP, fig.HIP - fig.THIGH, fig.SOLE; x = q * fig.HX
            m.tube(n + f'th{i}', 'iron', [(x, H, 0), (x, H - .12, 0), (x, K + .04, 0)], [.088, .094, .066], j, True); m.tube(n + f'sh{i}', 'worn', [(x - .062, K, 0), (x + .062, K, 0)], .066, j, True); m.box(n + f'sh{i}', paint, (x, K - .02, .058), (.11, .15, .05), .02); m.tube(n + f'sh{i}', 'iron', [(x, K - .02, 0), (x, K - .14, -.01), (x, A, 0)], [.058, .074, .05], j)
            m.box(n + f'ft{i}', 'rubber', (x, .055, .05), (.125, .11, .29), .035)


def tongs(m, g, s):
    """Held at (0, 1, .4). Two arms that cross; the jaws lie on the glowing block."""
    with m.at(s=s): [m.tube(g, 'worn', [(q * .10, 1.0, .20), (q * .07, 1.0, .75), (q * .03, .98, 1.15), (-q * .11, .95, 1.75), (-q * .10, .94, 2.12), (-q * .03, .94, 2.18)], [.024, .024, .03, .024, .026, .03], 7, True) for q in (-1, 1)]; m.tube(g, 'iron', [(0, .94, 1.20), (0, 1.03, 1.20)], .04, 8, True)


def rake(m, g, s):
    with m.at(s=s): m.tube(g, 'worn', [(0, 1.05, -.45), (0, .98, 2.6)], .022, 7, True); m.box(g, 'iron', (0, .97, 2.62), (.36, .16, .04), .012)


def shift(m):
    for name, p, h, s in WALKERS:
        with m.at(p, ry=h): man(m, name, 'hazard' if name == 'gal1' else 'steel', s, True); m.box(f'node:{name}_fo1', 'cream', (fig.SX, fig.SY - .72, 0), (.10, .24, .34), .02) if name == 'gal0' else m.tube(f'node:{name}_twist', 'iron', [(-.62, 1.46, .02), (.62, 1.43, .02)], .05, 7, True) if name == 'hall0' else None
    # one grinds a casting on the near bench below the edge, sparks fly up over the kerb
    c, h, s = GRINDER
    with m.at(c, ry=h):
        man(m, 'grinder', 'steel', s)
        with m.at(s=s): g = 'node:grindtool'; m.tube(g, 'hazard', [(0, .92, .30), (0, .88, .60)], [.045, .055], 10, True); m.tube(g, 'rubber', [(0, .92, .32), (.05, .80, .10), (.2, .30, .0)], .014, 5); m.tube(g, 'iron', [(-.15, .90, .54), (0, .89, .54)], .018, 6, True); m.tube(g, 'worn', [(0, .79, .60), (0, .81, .60)], .10, 16, True); m.tube(g, 'iron', [(0, .80, .60), (0, .90, .60)], .03, 8)
    m.box('static', 'steel', (4.4, -2.6, -11.4), (5, 2.9, 2.4), .05); m.box('static', 'iron', (3.6, -.62, -11.2), (.9, .9, .6), .12); sparks(m, 'chan:grind', (3.75, -.1, -11.1), 60, .35, 5.5, .9, 1.0)


def far(m):
    """How big the hall is: small lit things all the way down. A second founder at a second ladle, rows of lamps, a cabin, a welder, men with work."""
    g = 'static'
    for s in (-1, 1):
        for i, z in enumerate(range(-24, -118, -7)): m.box(g, 'iron', (s * 14.9, 8.7, z), (.24, .30, .24)); m.tube(f'chan:row{i % 3}', 'warm', [(s * 14.9, 8.55, z), (s * 14.9, 8.30, z)], .17, 8, True); card(m, f'chan:row{i % 3}', 'halo', (s * 14.9, 8.4, z + .5), 1.5, 1.5)
        for z in (-52, -66, -80, -94, -108):      # offices and doors along the walls
            for k in range(3): m.box(f'chan:row{(k + z) % 3}', 'warm', (s * 20.5, -4.6 + 2.2 * (k % 2), z - 1.9 * k), (.1, 1.1, 1.3)); m.box(g, 'iron', (s * 20.7, -4.6 + 2.2 * (k % 2), z - 1.9 * k), (.2, 1.5, 1.7))
    # cabin of the far crane, lit
    m.box('node:crane', 'cream', (2.2, 9.3, -70.6), (2.0, 1.9, 2.0), .1); m.box('node:crane:row1', 'warm', (2.2, 9.35, -69.57), (1.6, .9, .04)); card(m, 'node:crane:row1', 'halo', (2.2, 9.3, -69.2), 4.0, 2.6)
    # the other founder, 55 m further: a shape against the light, his ladle, his fire
    c = Vector((12.6, HY, -97))
    with m.at(c, ry=-24):
        for q in (-1, 1): m.box(g, 'iron', (q * 1.1, 2.4, 0), (1.3, 4.8, 1.4), .1); m.box(g, 'iron', (q * 2.6, 8.3, 0), (1.5, 1.1, 1.6), .1); m.tube(g, 'iron', [(q * 1.2, 8.8, -1), (q * 1.4, 11.8, -1.3)], .3, 8)
        m.lathe(g, 'iron', [(1.3, 4.6), (1.9, 6.4), (1.95, 7.6), (1.2, 9.0), (0, 9.2)], 14); m.box(g, 'iron', (0, 9.95, .1), (1.3, 1.2, 1.3), .1); m.box('chan:eye', 'eye', (0, 10.1, .78), (.9, .2, .04)); m.quad('chan:fire', 'fire', (-.7, 6.6, 1.95), (.7, 6.6, 1.95), (.7, 7.6, 1.95), (-.7, 7.6, 1.95), (0, 0, .5, .35)); m.tube(g, 'iron', [(2.6, 8.0, 0), (3.0, 5.4, .4), (2.4, 3.0, 1.2)], .42, 8); m.tube(g, 'iron', [(-2.6, 8.0, 0), (-4.0, 6.6, 1.0), (-5.2, 8.6, 1.8)], .42, 8)
    with m.at(c + Vector((-7.6, 7.4, 0)), rz=48): m.lathe(g, 'iron', [(0, -2.0), (1.15, -2.0), (1.5, 1.5), (1.2, 1.5)], 16)
    p = c + Vector((-9.6, 6.7, 0)); pour(m, 'chan:pour2', 'pour2', p + Vector((-.1, 0, 0)), 5.9, 1.25); card(m, 'chan:pour2', 'halo', p + Vector((-.5, -5.0, 1.5)), 13, 9); card(m, 'chan:pour2', 'halo', p + Vector((-.3, -2.5, 1.2)), 4, 9); m.box(g, 'iron', p + Vector((-.5, -6.4, 0)), (5, 1.0, 2.6), .1)
    # a welder on the gallery
    q = Vector((8.6, -2.55, -60.9)); card(m, 'chan:weld', 'glare', q, 2.6, 2.6); sparks(m, 'chan:weld', q, 40, .8, 4.5, .9, .3)


def everything(m):
    with Edges(m): parts(m)
def parts(m): deck(m); hall(m); far(m); founder(m); ladle(m); press(m); furnace(m); rollers(m); crane(m); shift(m)
