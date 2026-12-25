"""Mechanical parts. Every builder returns a Group in local space unless it takes
a Skeleton (then it is in rest space with bones already set).

Local convention: origin on the mounting surface, Z out of it (or along the axis
of round parts). Sizes in metres. Material keys are slots of materials.PALETTE.
Parts smaller than Q.small return an empty Group in game quality; they only
exist in the high-poly mesh and get baked.
"""
import math
import random
import numpy as np
from mathutils import Matrix, Vector
from .geo import (Geo, Group, Loft, M, look, lathe, rings, hexr, prism, sweep, curve, plate, rect, body,
                  sleeve, sec, box8, bracket, ngon, fillet)
from .quality import Q, segs
from .rig import swap, Flex

TAU = 2 * math.pi


def _tiny(size):
    return size < Q.small


def _g(*pairs):
    g = Group()
    for part, mat in pairs:
        g.add(part, mat)
    return g


def around(part, n, r, start=0.0, spin=True):
    """Copies of a Group on a circle in the XY plane."""
    g = Group()
    for i in range(n):
        a = start + 360 * i / n
        m = M(rot=(0, 0, a)) @ M((r, 0, 0))
        g.add(part, xf=m if spin else m @ M(rot=(0, 0, -a)))
    return g


# ---------------------------------------------------------------- fasteners
def bolt(d=.012, kind='socket', mat='bolt', washer=True, turn=17.0):
    """Machine screw. kind: socket, hex, button, rivet, flush. d: head diameter."""
    if _tiny(d):
        return Group()
    r, n = d / 2, 24
    g = Group()
    if kind == 'rivet':
        return g.add(lathe([(0, -r * .2), (r, -r * .2), (r, 0), (r * .92, r * .28, r * .3), (r * .5, r * .52, r * .5), (0, r * .58)], 18), mat)
    if washer and kind != 'flush':
        g.add(lathe([(0, -r * .1), (r * 1.32, -r * .1), (r * 1.32, r * .16, r * .05), (r * .7, r * .16)], n), mat)
    if kind == 'hex':
        a, h, b = r * .92, r * .82, r * .10
        rows = [(hexr(a), r * .1), (hexr(a), h - b), (hexr(a - b * .5), h - b * .3), (r * .84, h), (r * .5, h), (0, h - r * .04)]
        g.add(rings(rows, 24), mat, xf=M(rot=(0, 0, turn)))
        return g
    h = {'socket': r * .95, 'button': r * .55, 'flush': r * .04}[kind]
    b = {'socket': r * .14, 'button': r * .4, 'flush': r * .05}[kind]
    hx, dp = r * .48, min(r * .5, h + r * .3)
    rows = [(0, -r * .4), (r, -r * .4), (r, h - b), (r - b * .3, h - b * .3), (r - b, h), (r * .68, h),
            (hexr(hx * 1.08), h), (hexr(hx), h - r * .06), (hexr(hx), h - dp), (0, h - dp - r * .08)]
    return g.add(rings(rows, n), mat, xf=M(rot=(0, 0, turn)))


def bolts_on(S, uvs, d=.010, kind='socket', h=.012, mat='bolt'):
    """Bolts at (u, v) positions of a Loft; h is the height of the plate top."""
    rnd, g = random.Random(len(uvs) * 7 + int(d * 1e4)), Group()
    for u, v in uvs:
        g.add(bolt(d, kind, mat, turn=rnd.uniform(0, 60)), xf=S.frame(u, v, h))
    return g


def standoffs(S, uvs, depth=.02, d=.009, h=.0, mat='dark'):
    """Mounting posts from under a plate (height h above S) down into the frame.
    Every armour plate needs a visible way to be held."""
    g = Group()
    r = d / 2
    for u, v in uvs:
        g.add(lathe([(0, 0), (r * 1.5, 0), (r * 1.5, r * .8, r * .2), (r, r * .9), (r, depth), (0, depth)], 14), mat,
              xf=S.frame(u, v, h) @ M(rot=(180, 0, 0)))
    return g


# -------------------------------------------------------------- round parts
def bearing(r, w=None, bore=None, mat='steel'):
    """Shielded ball bearing seen from +Z, centred on Z=0."""
    w, bore = w or r * .42, bore or r * .45
    h, t = w / 2, (r - bore)
    p = [(bore, -h), (r, -h, r * .03), (r, h, r * .03), (r - t * .24, h, r * .02), (r - t * .26, h - w * .10, r * .01),
         (bore + t * .30, h - w * .10, r * .01), (bore + t * .28, h, r * .02), (bore, h, r * .03), (bore, -h)]
    g = _g((lathe(p), mat))
    if not _tiny(r * .3):
        g.add(lathe([(bore + t * .34, h - w * .1), (bore + t * .34, h - w * .02, r * .01), (r - t * .30, h - w * .02, r * .01), (r - t * .30, h - w * .1)]), 'rubber')
    return g


def hub(r, h=.02, bolts=6, mat='steel', cap='dark', light=None):
    """Axle end cap: stepped flange, bolt circle, retaining ring, centre screw."""
    g = _g((lathe([(0, -.004), (r, -.004), (r, h * .45, r * .06), (r * .93, h * .55, r * .05), (r * .62, h * .55, r * .03),
                   (r * .60, h * .30, r * .02), (r * .50, h * .30, r * .02), (r * .48, h * .8, r * .03), (0, h * .8)]), mat),
           (lathe([(0, h * .7), (r * .40, h * .7), (r * .40, h, r * .05), (r * .22, h, r * .03), (r * .2, h * .84, r * .02), (0, h * .84)]), cap))
    if bolts:
        g.add(around(bolt(r * .17, 'socket'), bolts, r * .775), xf=M((0, 0, h * .55)))
    if light:
        g.add(lathe([(r * .505, h * .2), (r * .505, h * .42, r * .02), (r * .595, h * .42, r * .02), (r * .595, h * .2)]), light)
    return g


def drive(r, w, fins=7, mat='cast', cap='steel', light=None, bolts=8):
    """Rotary joint actuator, axis Z, centred: finned motor housing, seal, output
    flange on +Z, encoder cap on -Z."""
    h = w / 2
    n = max(3, fins)
    p = [(0, -h), (r * .80, -h), (r * .86, -h * .92, r * .03)]
    z0, z1 = -h * .72, h * .30
    p += [(r * .86, z0)]
    if Q.grooves:
        pitch = (z1 - z0) / n
        for i in range(n):
            z = z0 + i * pitch
            p += [(r, z + pitch * .12, pitch * .1), (r, z + pitch * .55, pitch * .1), (r * .88, z + pitch * .66), (r * .88, z + pitch * .98)]
    else:
        p += [(r, z0 + .001), (r, z1)]
    p += [(r * .90, z1 + h * .04), (r * .90, h * .50, r * .02), (r * .97, h * .54, r * .02), (r * .97, h * .82, r * .04), (r * .7, h * .84), (0, h * .84)]
    g = _g((lathe(p), mat))
    g.add(lathe([(r * .92, h * .40), (r * .945, h * .42, r * .01), (r * .945, h * .52, r * .01), (r * .92, h * .54)]), 'rubber')
    g.add(hub(r * .80, w * .16, bolts, cap, 'dark', light), xf=M((0, 0, h * .84)))
    g.add(lathe([(0, 0), (r * .58, 0), (r * .58, w * .06, r * .05), (r * .3, w * .1, r * .04), (0, w * .1)]), 'dark', xf=M((0, 0, -h), (180, 0, 0)))
    return g


def hinge(r, w, a, b, cheek=None, mat='frame', cap='steel', light=None, bolts=6):
    """Hinge joint about local Z, centred. Outer cheeks and caps ride on bone a,
    the driven rotor on bone b. w: total width over the cheeks."""
    c = cheek or w * .2
    m = w / 2 - c
    g = Group()
    g.add(lathe([(0, -m * .98), (r * .94, -m * .98, r * .05), (r * .94, -m * .55, r * .05), (r * .84, -m * .48, r * .04),
                 (r * .84, m * .48, r * .04), (r * .94, m * .55, r * .05), (r * .94, m * .98, r * .05), (0, m * .98)]), cap, b)
    g.add(lathe([(r * .80, -m * .4), (r * .88, -m * .36, r * .02), (r * .88, m * .36, r * .02), (r * .80, m * .4)]), 'rubber', b)
    for s in (1, -1):
        k = Group()
        k.add(lathe([(0, 0), (r, 0, r * .04), (r, c * .72, r * .10), (r * .9, c, r * .06), (r * .80, c, r * .02), (r * .78, c * .72, r * .02), (0, c * .72)]), mat)
        k.add(hub(r * .74, c * .62, bolts, cap, 'dark', light if s > 0 else None), xf=M((0, 0, c * .72)))
        g.add(k, bone=a, xf=M((0, 0, s * m), (0 if s > 0 else 180, 0, 0)))
    return g


def spring(r, h, turns=6, wire=.006, mat='steel'):
    n = int(turns * (22 if Q.radial >= 1 else 9))
    t = np.linspace(0, 1, n)
    squash = np.clip(np.minimum(t, 1 - t) * turns, 0, 1)
    z = np.cumsum(.15 + .85 * squash)
    z = (z - z[0]) / (z[-1] - z[0]) * (h - wire) + wire / 2
    P = np.c_[r * np.cos(t * turns * TAU), r * np.sin(t * turns * TAU), z]
    return _g((sweep(P, ngon(segs(wire, 6, 12), wire / 2)), mat))


# ----------------------------------------------------------------- pistons
def eye(r, w, hole=.5, neck=0.0, mat='steel'):
    """Rod-end eye: ring about local Y with a spherical bearing, neck along +Z."""
    g = _g((lathe([(r * hole, -w / 2), (r, -w / 2, w * .15), (r, w / 2, w * .15), (r * hole, w / 2), (r * hole, -w / 2)]), mat),
           (lathe([(r * hole * .5, -w * .55), (r * hole * .96, -w * .40, w * .05), (r * hole, 0, w * .3), (r * hole * .96, w * .40, w * .05), (r * hole * .5, w * .55), (r * hole * .5, -w * .55)]), 'chrome'),
           (lathe([(0, -w * .8), (r * hole * .55, -w * .8, w * .1), (r * hole * .55, w * .8, w * .1), (0, w * .8)]), 'bolt'))
    g = g.xf(M(rot=(90, 0, 0)))
    if neck:
        g.add(lathe([(0, r * .8), (r * .62, r * .8), (r * .62, neck, r * .1), (0, neck)]), mat)
    return g


def piston(a, b, r=.013, bones=(None, None), stroke=.45, front=(1, 0, 0), ports=True, body_mat='dark', rod='chrome', lugs=True):
    """Hydraulic cylinder between two rest-space points. The barrel hangs on bone
    a, the chrome rod on bone b; the pair stays aligned by the act_ constraints."""
    a, b = Vector(a), Vector(b)
    L = (b - a).length
    z = (b - a).normalized()
    F = look(a, z, front)
    B = look(b, -z, front)
    e = r * 1.05
    g0, g1 = Group(), Group()
    lb = L * (1 - stroke) - r * .5
    g0.add(eye(e, r * 1.1, .55, e * 1.5))
    g0.add(lathe([(0, e * 1.35), (r * .9, e * 1.35, r * .1), (r * 1.08, e * 1.55, r * .08), (r * 1.08, e * 2.3, r * .06), (r, e * 2.35, r * .05),
                  (r, lb - r * 1.5, r * .05), (r * 1.12, lb - r * 1.45, r * .06), (r * 1.12, lb - r * .15, r * .12), (r * .8, lb, r * .08), (r * .58, lb, r * .05), (r * .58, lb - r * .5)]), body_mat)
    g0.add(lathe([(r * .55, lb - r * .2), (r * .74, lb - r * .1), (r * .74, lb + r * .14, r * .06), (r * .57, lb + r * .2)]), 'rubber')
    if not _tiny(r * 1.2):
        for q, h in ((e * 2.0, 1), (lb - r * .8, 1)) if ports else ():
            g0.add(fitting(r * .42, r * 1.3), xf=M((0, 0, q)) @ M((-r * .95, 0, 0), (0, -90, 0)))
        g0.add(around(bolt(r * .30, 'socket', washer=False), 6, r * .92), xf=M((0, 0, lb - r * .1)))
    g1.add(eye(e, r * 1.1, .55, e * 1.6))
    g1.add(rings([(0, e * 1.5), (hexr(r * .75), e * 1.5), (hexr(r * .75), e * 2.1), (r * .6, e * 2.2), (0, e * 2.2)], 24), 'steel')
    g1.add(lathe([(0, e), (r * .52, e), (r * .52, L - e * 2.6), (0, L - e * 2.6)], segs(r, 10)), rod)
    g = Group()
    g.add(g0, bone=bones[0], xf=F)
    g.add(g1, bone=bones[1], xf=B)
    if lugs and not _tiny(r * 1.6):
        pass
    return g


def actuator(S, name, r=.013, stroke=.45, **kw):
    """The shared actuator pair `name` (shoulder, elbow, waist, knee, ankle) of a
    Skeleton, left side, with clevis lugs on both parent bones."""
    a, b = S.acts[name]
    g = piston(a, b, r, (f'act_{name}_L_a', f'act_{name}_L_b'), stroke, **kw)
    return g


def lug(p, towards, r=.014, w=.012, mat='frame', side=(0, 1, 0)):
    """Clevis: two ears around point p growing out of point `towards`."""
    p, q = Vector(p), Vector(towards)
    L = (q - p).length
    s = Vector(side)
    z = (q - p).normalized()
    y = (s - z * s.dot(z)).normalized()
    F = Matrix((y.cross(z), y, z)).transposed().to_4x4()
    F.translation = p
    g = Group()
    ear = bracket([(-r, -r, r * .95), (r, -r, r * .95), (r * 1.5, L, .002), (-r * 1.5, L, .002)], w * .45, .0012, [(0, 0, r * .42)])
    for k in (1, -1):
        g.add(ear, mat, xf=F @ M((0, k * w * .95, 0)) @ Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1))))
        g.add(bolt(r * .95, 'hex'), xf=F @ M((0, k * w * 1.18, 0), (-90 * k, 0, 0)))
    return g


# ------------------------------------------------------------------- cables
def fitting(r=.006, h=.018, mat='steel'):
    """Hydraulic hose end: hex nut, ferrule. Hose leaves along +Z."""
    if _tiny(r * 2):
        return Group()
    return _g((rings([(0, 0), (hexr(r * 1.25), 0), (hexr(r * 1.25), h * .38), (r * 1.1, h * .44), (0, h * .44)], 24), mat),
              (lathe([(0, h * .4), (r * 1.02, h * .4, r * .1), (r * 1.02, h * .62), (r * 1.12, h * .66, r * .1), (r * 1.12, h * .9, r * .2), (r * .8, h, r * .1), (0, h)]), 'dark'))


def cable(points, r=.006, kind='rubber', ends=True, mat=None, clamps=0, bone=None):
    """Hose along a smooth curve. kind: rubber, corrugated, braided, spiral."""
    if _tiny(r * 2.4):
        return Group()
    P = curve(points, step=max(.006, r * .8))
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    n = segs(r, 8, 16)
    g = Group()
    if kind == 'corrugated' and Q.grooves:
        pitch = r * .95
        t = np.linspace(0, d[-1], int(d[-1] / pitch * 6))
        P = np.c_[[np.interp(t, d, P[:, i]) for i in range(3)]].T
        g.add(sweep(P, ngon(n, r), scale=1 + .14 * np.sign(np.sin(t / pitch * TAU)) * np.abs(np.sin(t / pitch * TAU)) ** .5), mat or 'rubber')
    elif kind == 'spiral' and Q.grooves:
        g.add(sweep(P, ngon(n, r * .82)), mat or 'rubber')
        t = np.linspace(0, d[-1], int(d[-1] / (r * 2.2) * 14))
        C = np.c_[[np.interp(t, d, P[:, i]) for i in range(3)]].T
        T = np.gradient(C, axis=0)
        T /= np.linalg.norm(T, axis=1, keepdims=True)
        x = np.cross(T, [.3, .5, .81])
        x /= np.linalg.norm(x, axis=1, keepdims=True)
        y = np.cross(T, x)
        q = (t / (r * 2.2) * TAU)[:, None]
        g.add(sweep(C + (x * np.cos(q) + y * np.sin(q)) * r * .86, ngon(6, r * .2)), 'steel')
    else:
        g.add(sweep(P, ngon(n, r)), mat or ('cable' if kind == 'braided' else 'rubber'))
    if ends:
        for p, q in ((P[0], P[2]), (P[-1], P[-3])):
            g.add(fitting(r, r * 3.4), xf=look(Vector(p) - (Vector(q) - Vector(p)).normalized() * r * .6, Vector(q) - Vector(p)))
    for i in range(clamps):
        k = int(len(P) * (i + 1) / (clamps + 1))
        g.add(lathe([(r * .9, -r * .55), (r * 1.22, -r * .55, r * .1), (r * 1.22, r * .55, r * .1), (r * .9, r * .55)], n * 2), 'steel',
              xf=look(P[k], Vector(P[min(k + 1, len(P) - 1)]) - Vector(P[k - 1])))
    return Group([(a, m, bone or b) for a, m, b in g.items])


def bellows(a, b, bones, r=(.06, .08), n=9, depth=.10, r1=None, front=(1, 0, 0), mat='rubber'):
    """Flexible rubber boot between two rest-space points, skinned from bones[0]
    to bones[1]. r: half sizes along front and across, r1 the same at the far end."""
    a, b = Vector(a), Vector(b)
    r1 = r1 or r
    F, L = look(a, b - a, front), (b - a).length
    k = n * (6 if Q.grooves else 2) + 1
    S = Loft([sec(L * i / (k - 1), *((r[j] + (r1[j] - r[j]) * i / (k - 1)) * (1 - depth * (.5 + .5 * math.cos(TAU * n * i / (k - 1)))) for j in (0, 1)), 2.4) for i in range(k)], F, 0)
    nv = segs(max(r), 24, 64)
    v, U = np.arange(nv) / nv, np.linspace(0, 1, k)
    V = np.concatenate([S.point(np.full(nv, u), v) for u in U])
    f = [(i * nv + j, i * nv + (j + 1) % nv, (i + 1) * nv + (j + 1) % nv, (i + 1) * nv + j) for i in range(k - 1) for j in range(nv)]
    return Group([(Geo(V, f), mat, Flex(bones[0], bones[1], a, b))])


def flex(part, a, b, p0, p1):
    """Skin a Group as a two-bone blend from bone a (at p0) to bone b (at p1)."""
    return Group([(g, m, Flex(a, b, p0, p1)) for g, m, _ in part.items])


def loom(points, r=.004, n=5, spread=None, mats=('rubber', 'cable', 'rubber', 'copper', 'cable'), ties=3, bone=None, seed=1):
    """Bundle of loose cables with ties."""
    rnd = random.Random(seed)
    P = curve(points, 7)
    s = spread or r * 1.9
    g = Group()
    for i in range(n):
        a = TAU * i / max(n - 1, 1)
        o = np.zeros(3) if i == 0 else np.array([math.cos(a), math.sin(a), 0]) * s
        T = P[-1] - P[0]
        T /= np.linalg.norm(T)
        x = np.cross(T, [.31, .52, .79])
        x /= np.linalg.norm(x)
        y = np.cross(T, x)
        W = [p + x * (o[0] + rnd.uniform(-.25, .25) * s) + y * (o[1] + rnd.uniform(-.25, .25) * s) for p in P[::3]] + [P[-1] + x * o[0] + y * o[1]]
        g.add(cable(W, r * rnd.uniform(.8, 1.1), 'rubber', False, mats[i % len(mats)]))
    for i in range(ties):
        k = int(len(P) * (i + .7) / (ties + .4))
        R = s + r * 1.35
        g.add(lathe([(R * .9, -r * .5), (R, -r * .5, r * .1), (R, r * .5, r * .1), (R * .9, r * .5)], 20), 'dark', xf=look(P[k], P[min(k + 1, len(P) - 1)] - P[k - 1]))
    return Group([(a, m, bone or b) for a, m, b in g.items])


# ---------------------------------------------------------- surface details
def vent(w=.08, h=.05, n=5, depth=.014, mat='dark', slat='steel', angle=38):
    """Louvred vent. w along local X, h along local Y; slats run along X."""
    g = Group()
    o, i = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], .006
    hole = [(-w / 2 + i, -h / 2 + i, .003), (w / 2 - i, -h / 2 + i, .003), (w / 2 - i, h / 2 - i, .003), (-w / 2 + i, h / 2 - i, .003)]
    g.add(bracket([(*p, .006) for p in o], .007, .0014, [hole]), mat, xf=M((0, 0, .001)))
    if Q.grooves:
        g.add(prism([(-w / 2 + .003, -h / 2 + .003), (w / 2 - .003, -h / 2 + .003), (w / 2 - .003, h / 2 - .003), (-w / 2 + .003, h / 2 - .003)], .002, .0002), 'black', xf=M((0, 0, -depth)))
        ph = (h - 2 * i) / n
        t = ph * .22
        s = bracket([(-w / 2 + i * .7, -ph * .62, t * .4), (w / 2 - i * .7, -ph * .62, t * .4), (w / 2 - i * .7, ph * .62, t * .4), (-w / 2 + i * .7, ph * .62, t * .4)], t, t * .3)
        for k in range(n):
            g.add(s, slat, xf=M((0, -h / 2 + i + ph * (k + .5), -depth * .35), (angle, 0, 0)))
    else:
        g.add(prism([(-w / 2 + i, -h / 2 + i), (w / 2 - i, -h / 2 + i), (w / 2 - i, h / 2 - i), (-w / 2 + i, h / 2 - i)], .001, .0002), 'black', xf=M((0, 0, -.002)))
    return g


def grille(w=.06, h=.04, pitch=.008, mat='dark'):
    """Perforated guard plate."""
    holes = []
    if Q.grooves:
        nx, ny = int((w - .008) / pitch), int((h - .008) / (pitch * .87))
        for j in range(ny):
            for i in range(nx - (j % 2)):
                x = (i - (nx - 1 - (j % 2)) / 2) * pitch
                holes.append((x, (j - (ny - 1) / 2) * pitch * .87, pitch * .34))
    g = _g((bracket([(-w / 2, -h / 2, .004), (w / 2, -h / 2, .004), (w / 2, h / 2, .004), (-w / 2, h / 2, .004)], .003, .0008, holes), mat))
    return g


def lens(r=.03, depth=.022, light='light', ring='steel', blades=7, glass=True):
    """Optic: bolted bezel, knurled focus ring, iris, emitter, domed glass."""
    g = _g((lathe([(0, -depth * .5), (r * 1.34, -depth * .5), (r * 1.34, 0, r * .05), (r * 1.26, r * .10, r * .05), (r * 1.10, r * .10, r * .02),
                   (r * 1.08, r * .02, r * .02), (r * 1.05, r * .02), (r * 1.05, r * .34, r * .06), (r * .92, r * .34, r * .04), (r * .88, r * .12, r * .03), (r * .84, -depth * .4), (0, -depth * .4)]), 'dark'))
    if not _tiny(r * .6):
        n = max(24, int(r * 1500))
        kn = lambda q: (lambda a: q * (1 + .018 * np.sign(np.sin(a * n))))
        g.add(rings([(r * 1.02, r * .08), (kn(r * 1.13), r * .10), (kn(r * 1.13), r * .24), (r * 1.03, r * .27)], n * 6 if Q.grooves else 32), ring)
        g.add(around(bolt(r * .16, 'socket', washer=False), 6, r * 1.21, 30), xf=M((0, 0, r * .09)))
    if Q.grooves:
        for k in range(3):
            g.add(lathe([(r * (.78 - k * .14), -depth * .36 - k * .001), (r * (.84 - k * .14), -depth * (.05 + k * .10), r * .01), (r * (.80 - k * .14), -depth * (.05 + k * .10), r * .01), (r * (.76 - k * .14), -depth * .37)]), 'steel' if k == 1 else 'black')
        for k in range(blades):
            a = TAU * k / blades
            p = [(r * .82 * math.cos(a + q), r * .82 * math.sin(a + q)) for q in (0, .35, .7, 1.0)] + [(r * .30 * math.cos(a + 1.9), r * .30 * math.sin(a + 1.9))]
            g.add(prism(p, .0006, .0002), 'dark', xf=M((0, 0, -depth * .36 + k * .0002)))
    g.add(lathe([(0, -depth * .34), (r * .36, -depth * .34), (r * .34, -depth * .20, r * .05), (0, -depth * .12)]), light)
    g.add(lathe([(r * .50, -depth * .30), (r * .55, -depth * .16, r * .015), (r * .62, -depth * .16, r * .015), (r * .64, -depth * .30)]), light)
    if glass:
        g.add(lathe([(r * .90, r * .10), (r * .90, r * .16), (r * .72, r * .27, r * .3), (r * .4, r * .36, r * .4), (0, r * .39)]), 'glass')
    return g


def light_bar(w=.05, h=.010, n=4, light='light'):
    """Slim emitter strip under a bezel; w along X."""
    f = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    c = lambda k, r: [(x * (1 + 2 * k / w), y * (1 + 2 * k / h), r) for x, y in f]
    g = _g((bracket(c(.004, .003), .006, .001, [c(0, .002)]), 'dark'))
    q = w / n
    for i in range(n if Q.grooves else 1):
        u, z = (q * .84, -w / 2 + q * (i + .5)) if Q.grooves else (w, 0)
        g.add(prism([(-u / 2, -h * .42), (u / 2, -h * .42), (u / 2, h * .42), (-u / 2, h * .42)], .003, .0006), light, xf=M((z, 0, -.002)))
    return g


def connector(r=.012, mat='steel'):
    """Bayonet power connector."""
    return _g((lathe([(0, 0), (r * 1.35, 0, r * .1), (r * 1.35, r * .3, r * .08), (r, r * .3), (r, r * .9), (r * 1.12, r * .95, r * .05), (r * 1.12, r * 1.5, r * .1), (r * .8, r * 1.6, r * .1), (r * .8, r * 1.2), (0, r * 1.2)]), mat),
              (around(bolt(r * .28, 'socket', washer=False), 4, r * 1.16, 45), None))


def handle(w=.06, h=.022, r=.0045, mat='dark'):
    P = fillet([(-w / 2, 0), (-w / 2, h, h * .6), (w / 2, h, h * .6), (w / 2, 0)], seg=6)
    g = _g((sweep(np.c_[P[:, 0], np.zeros(len(P)), P[:, 1]], ngon(segs(r, 8, 12), r), up=(0, 1, 0)), mat))
    for s in (1, -1):
        g.add(lathe([(0, 0), (r * 2, 0), (r * 2, r * .8, r * .2), (0, r * .8)]), mat, xf=M((s * w / 2, 0, 0)))
    return g


def text(S, u, v, string, size=.03, h=.0003, rot=0.0, mat='decal', font=None):
    """Stencil lettering as thin geometry on a Loft plate. (u, v) is the centre,
    h the height of the plate top. rot 0 reads along +v seen from outside.
    Returns a Group; add it with module='decal' handling (Robot.decal)."""
    import bpy
    cu = bpy.data.curves.new('t', 'FONT')
    cu.body, cu.size, cu.align_x, cu.align_y = string, size, 'CENTER', 'CENTER'
    if font:
        cu.font = bpy.data.fonts.load(font, check_existing=True)
    ob = bpy.data.objects.new('t', cu)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    P = np.array([q.co[:] for q in me.vertices]).reshape(-1, 3)
    F = [tuple(p.vertices) for p in me.polygons]
    bpy.data.objects.remove(ob)
    bpy.data.curves.remove(cu)
    n, (U, V) = S.normal(u, v), S.jac(u, v)
    right = V / np.linalg.norm(V)
    c = S.frame(u, v)
    up = np.cross(n, right)
    a = math.radians(rot)
    x = right * math.cos(a) + up * math.sin(a)
    y = np.cross(n, x)
    J = np.linalg.lstsq(np.c_[U, V], np.c_[x, y], rcond=None)[0]       # metres to (u, v)
    uv = P[:, :2] @ J.T + (u, v)
    g = Geo(S.point(uv[:, 0], uv[:, 1], h + .0003), F, smooth=False)
    if len(F):
        nn = np.mean([np.cross(g.v[f[1]] - g.v[f[0]], g.v[f[2]] - g.v[f[0]]) for f in F], 0)
        if nn @ n < 0:
            g.f = [f[::-1] for f in g.f]
    return Group([(g, mat, None)])


# ------------------------------------------------------------ limb structure
def strut(S, bone, w=.045, d=.050, u=(.14, .86), waist=.72, mat='frame', pockets=True):
    """Load-bearing limb core: waisted cast beam with machined pockets and a
    ribbed web. Lies on the bone axis in rest space."""
    L = S.length(bone)
    F = S.frame(bone)
    z0, z1 = L * u[0], L * u[1]
    zm = (z0 + z1) / 2
    B = Loft([box8(z0, d * 1.02, w * 1.02, .35, .004), box8(z0 + (z1 - z0) * .18, d * .95, w * .95, .35, .004), box8(zm, d * waist, w * waist, .35, .004),
              box8(z1 - (z1 - z0) * .18, d * .9, w * .9, .35, .004), box8(z1, d, w, .35, .004)], F, .02)
    g = _g((body(B, bevel=.003), mat))
    if pockets:
        for v in (.75, .25):
            g.add(plate(B, rect(.12, .47, v - .085, v + .085, .006), .0035, -.0015, .0012, recess=(.005, .0028)), 'steel')
            g.add(plate(B, rect(.53, .88, v - .085, v + .085, .006), .0035, -.0015, .0012, recess=(.005, .0028)), 'steel')
            g.add(bolts_on(B, [(.5, v - .05), (.5, v + .05)], .007, h=.0002))
    return Group([(a, m, bone) for a, m, _ in g.items])


# ---------------------------------------------------------------- hands, feet
def _phalanx(L, r0, r1, back, bone, tip=False, shell='armor', core='frame', claw=0.0, plated=True):
    """One finger segment along +Z, knuckle barrel about local X at the origin.
    back: v of the back-of-finger side."""
    g = Group()
    ax = M(rot=(0, 90, 0)) if back != .5 else M(rot=(90, 0, 0))
    bw = r0 * 1.02
    g.add(lathe([(0, -bw), (r0 * .92, -bw, r0 * .12), (r0 * .92, bw, r0 * .12), (0, bw)]), 'steel', xf=ax)
    if not _tiny(r0 * 1.1):
        for s in (0, 180):
            g.add(bolt(r0 * .95, 'socket', washer=False), xf=ax @ M(rot=(s, 0, 0)) @ M((0, 0, bw)))
    k = .97 if tip else 1.0
    secs = [sec(r0 * .55, r0 * .72, r0 * .72, 3), sec(L * .30, r0 * .80, r0 * .78, 3), sec(L * .72, r1 * .82, r1 * .80, 3), sec(L * k - r1 * .75, r1 * .80, r1 * .74, 3)]
    if tip:
        secs = secs[:3] + [sec(L * .86, r1 * .72, r1 * .66, 2.6), sec(L * 1.02, r1 * .42, r1 * .36, 2.2)]
    B = Loft(secs, None, None)
    g.add(body(B, bevel=r1 * .18), core)
    if plated:
        g.add(plate(B, rect(.02, .93 if not tip else .90, back - .22, back + .22, r0 * .35, r0 * .35), r0 * .24, r0 * .05, r0 * .10,
                    groove=(r0 * .20, r0 * .10, r0 * .07)), shell)
    g.add(plate(B, rect(.16, .86, back + .5 - .13, back + .5 + .13, r0 * .4), r0 * .16, 0, r0 * .1), 'rubber')
    if tip and claw:
        d = {.75: (0, -1), .5: (-1, 0)}.get(back, (0, -1))
        P = [(d[0] * r1 * .35, d[1] * r1 * .35, L * .55), (d[0] * r1 * .7, d[1] * r1 * .7, L * .95), (d[0] * r1 * .3, d[1] * r1 * .3, L + claw * .55), (-d[0] * r1 * .5, -d[1] * r1 * .5, L + claw)]
        C = curve(P, 5)
        t = np.linspace(0, 1, len(C))
        g.add(sweep(C, [(r1 * .55 * a, r1 * .62 * b) for a, b in ngon(12, 1)], scale=np.maximum(.02, (1 - t ** 1.6))), 'chrome')
    return Group([(a, m, bone) for a, m, _ in g.items])


def hand(S, style='human', shell='armor', core='frame', knuckle='armor2', claw=0.0, scale=None):
    """Five-finger mechanical hand for the left side, skinned to hand_L and the 15
    finger bones. Finger thickness follows S.p['finger_spread'], so a boxer or
    titan hand comes from proportions, not scaling. style: human, heavy."""
    p = S.p
    heavy = style == 'heavy'
    r = p['finger_spread'] * (.47 if heavy else .435)
    W, L = p['finger_spread'] * 2.05, p['palm']
    F = S.frame('hand_L')
    g = Group()
    T = r * (1.5 if heavy else 1.25)
    B = Loft([sec(-L * .02, W * .62, T * 1.05, 3.2), sec(L * .22, W * .86, T * 1.18, 3.4), sec(L * .62, W * 1.0, T * 1.10, 3.8), sec(L * .90, W * 1.0, T * .86, 4)], F, .02)
    g.add(body(B, bevel=.004), core)
    # back of hand: layered guard with a raised knuckle bridge
    g.add(plate(B, rect(.10, .66, .56, .94, .006, .012), .0055, .0025, .0018, groove=(.0055, .0016, .0011)), shell)
    g.add(plate(B, rect(.70, .985, .545, .955, .004, .006), .0085 if heavy else .0070, .0025, .0022), knuckle)
    g.add(plate(B, rect(.18, .52, .67, .83, .004, .005), .0035, .0085, .0012), 'dark')
    g.add(bolts_on(B, [(.17, .615), (.17, .885), (.58, .60), (.58, .90)], .0075, h=.0085))
    # palm pads
    for a, b, c, d in ((.12, .50, .08, .22), (.12, .50, .245, .42), (.56, .90, .06, .44)):
        g.add(plate(B, rect(a, b, c, d, .006), .0045, 0, .0018, groove=(.004, .0014, .0010)), 'rubber')
    # wrist: universal joint, seal boot, cuff
    g.add(lathe([(0, -L * .20), (W * .52, -L * .20), (W * .60, -L * .13, .002), (W * .60, -L * .05, .002), (W * .50, 0), (0, 0)]), 'steel', xf=F)
    g = Group([(a, m, b or 'hand_L') for a, m, b in g.items])
    for i, f in enumerate(('index', 'middle', 'ring', 'pinky')):
        rr = r * (1, 1.03, 1, .9)[i]
        for k in (1, 2, 3):
            b = f'{f}_{k:02d}_L'
            q = 1 - .09 * (k - 1)
            g.add(_phalanx(S.length(b), rr * q, rr * q * .92, .75, b, k == 3, shell if k < 3 else 'dark', core, claw), xf=S.frame(b))
        if Q.grooves:         # tendon housings over the back of the hand
            o = S.frame(f'{f}_01_L') @ Vector((0, -rr * .95, -.002))
            q = F @ Vector(((1.5 - i) * W * .22, -T * 1.35, L * .60))
            g.add(cable([q, (q + o) / 2 + F.to_3x3() @ Vector((0, -.0035, 0)), o], rr * .17, 'rubber', False, 'cable', bone='hand_L'))
    for k in (1, 2, 3):
        b = f'thumb_{k:02d}_L'
        q = 1.16 - .09 * (k - 1)
        g.add(_phalanx(S.length(b), r * q, r * q * .92, .5, b, k == 3, shell if k < 3 else 'dark', core, claw), xf=S.frame(b))
    o = S.head('thumb_01_L')
    g.add(lathe([(0, -r * 1.2), (r * 1.25, -r * 1.2, r * .2), (r * 1.25, r * 1.0, r * .2), (0, r * 1.0)]), 'steel', 'hand_L', look(o, S.F['thumb_01_L']))
    return g


def foot(S, style='boot', w=.105, shell='armor', shell2='armor2', sole='rubber', toes=3, heel=.085, h=.082):
    """Left foot on foot_L and toe_L. style: boot (split toe cap), claw (separate
    talons). w: width, heel: how far it reaches behind the ankle, h: instep height."""
    p = S.p
    y = S.head('foot_L').y
    F = Matrix(((0, 0, 1, 0), (0, -1, 0, y + .006), (1, 0, 0, 0), (0, 0, 0, 1)))       # X up, Y outwards->-Y, Z forward
    bx = p['toe_x']
    tx = bx + p['toe_len']
    g = Group()
    s = .016
    A = Loft([box8(-heel, h * .52, w * .66, .5, .010, s + h * .26), box8(-heel * .72, h * .74, w * .82, .45, .012, s + h * .37), box8(-heel * .1, h * .92, w * .84, .42, .012, s + h * .46),
              box8(bx * .55, h * .74, w * .95, .42, .012, s + h * .37), box8(bx - .012, h * .50, w * 1.0, .42, .010, s + h * .25)], F, .02)
    g.add(body(A, bevel=.004), 'frame', 'foot_L')
    # instep armour: overlapping plates that shingle towards the toe
    g.add(plate(A, rect(.70, .985, -.20, .20, .006, .008), .0055, .003, .002, groove=(.006, .0016, .0011)), shell, 'foot_L')
    g.add(plate(A, rect(.50, .76, -.17, .17, .006, .010), .0055, .0085, .002, groove=(.006, .0016, .0011)), shell, 'foot_L')
    for a in (1, -1):                           # flank plates
        o = [(.05, .20, .006, .010), (.05, .335, .006), (.66, .335, .006, .012), (.90, .235, .006)]
        g.add(plate(A, [(u, a * v, *k) for u, v, *k in o], .005, .0025, .0018, recess=(.007, .0016)), shell2, 'foot_L')
        g.add(bolts_on(A, [(.10, a * .30), (.60, a * .305)], .008, h=.0062), None, 'foot_L')
    g.add(plate(A, rect(-.0, .10, -.18, .18, .005), .007, .001, .0025), 'dark', 'foot_L')
    heelc = Loft([box8(-heel - .012, h * .40, w * .50, .5, .008, s + h * .24), box8(-heel + .010, h * .56, w * .72, .5, .008, s + h * .29)], F, .004)
    g.add(body(heelc, bevel=.004), shell2, 'foot_L')
    # sole: plate plus tread lugs
    def tread(x0, x1, bone, taper=1.0):
        ww = w * 1.02
        o = [(x0, -ww * .46), (x1, -ww * .5 * taper), (x1, ww * .5 * taper), (x0, ww * .46)]
        m = M((0, y + .006, 0))
        g.add(bracket([(a, b, .010) for a, b in o], .010, .002), 'dark', bone, m @ M((0, 0, .015)))
        n = max(2, int((x1 - x0) / .026))
        for i in range(n):
            a, b = x0 + (x1 - x0) * (i + .1) / n, x0 + (x1 - x0) * (i + .9) / n
            for q in (1, -1):
                g.add(bracket([(a, q * ww * .06, .002), (b, q * ww * .06, .002), (b + .003, q * ww * .47, .003), (a + .003, q * ww * .47, .003)][::q], .011, .0016), sole, bone, m @ M((0, 0, .0055)))
    tread(-heel * .98, bx - .006, 'foot_L')
    g.add(lathe([(0, -w * .47), (.013, -w * .47, .002), (.013, w * .47, .002), (0, w * .47)]), 'steel', 'foot_L', M((bx, y + .006, .032), (90, 0, 0)))
    if style == 'claw':
        for i in range(toes):
            q = (i - (toes - 1) / 2)
            yy = y + .006 + q * w / toes * 1.02
            G = Matrix(((0, 0, 1, bx), (0, -1, 0, yy), (1, 0, 0, 0), (0, 0, 0, 1))) @ M(rot=(-q * 7, 0, 0))
            l, ww = p['toe_len'], w / toes * .88
            T = Loft([box8(-.004, .040, ww, .4, .005, .026), box8(l * .45, .046, ww * .96, .45, .005, .027), box8(l * .8, .032, ww * .8, .5, .005, .022)], G, .01)
            g.add(body(T, bevel=.003), 'frame', 'toe_L')
            g.add(plate(T, rect(.04, .78, -.17, .17, .004, .006), .005, .002, .0016, groove=(.005, .0014, .001)), shell, 'toe_L')
            C = curve([(.024, 0, l * .62), (.034, 0, l * 1.02), (.022, 0, l * 1.38), (.004, 0, l * 1.62)], 6)
            t = np.linspace(0, 1, len(C))
            g.add(sweep(C, [(a * .013, b * ww * .30) for a, b in ngon(14, 1)], scale=np.maximum(.02, 1 - t ** 1.8)), 'chrome', 'toe_L', G)
            g.add(bracket([(0, -ww * .4, .003), (l * .8, -ww * .32, .004), (l * .8, ww * .32, .004), (0, ww * .4, .003)], .016, .002), sole, 'toe_L', M((bx, yy, .008), (0, 0, -q * 7 * -1)))
    else:
        T = Loft([box8(bx + .006, h * .50, w * 1.0, .42, .010, s + h * .25), box8(bx + (tx - bx) * .55, h * .46, w * .96, .5, .012, s + h * .23), box8(tx, h * .26, w * .72, .6, .010, s + h * .13)], F, .02)
        g.add(body(T, bevel=.005), 'frame', 'toe_L')
        g.add(plate(T, rect(.03, .955, .035, .235, .008, .010), .006, .0025, .0022, groove=(.0065, .0016, .0011)), shell, 'toe_L')
        g.add(plate(T, rect(.03, .955, -.235, -.035, .008, .010), .006, .0025, .0022, groove=(.0065, .0016, .0011)), shell, 'toe_L')
        g.add(plate(T, rect(.02, .985, -.045, .045, .005, .004), .004, .001, .0018), shell2, 'toe_L')
        g.add(bolts_on(T, [(.16, .19), (.16, -.19)], .008, h=.0075), None, 'toe_L')
        tread(bx + .008, tx, 'toe_L', .82)
    return g


# ------------------------------------------------------------------- damage
def stump(r=.05, h=.05, seed=3, cables=6, hot='hot', mat='frame'):
    """Torn joint, local Z out of the body: ragged sleeve, broken core, exposed
    cable ends. Closed underneath, so it caps the opening it sits in."""
    rnd = random.Random(seed)
    n = segs(r, 20, 48)
    a = np.arange(n) * TAU / n
    ph = [(k, rnd.uniform(0, TAU), rnd.uniform(.4, 1)) for k in (2, 3, 5, 8, 13)]
    tear = sum(w * np.sin(k * a + q) / (k ** .55) for k, q, w in ph)
    tear = (tear - tear.min()) / np.ptp(tear)
    rows = [(r * 1.0, -h * .55), (r * 1.0, 0.0), (r * 1.03, h * .15), (r * (1.02 + .10 * tear), h * (.3 + .5 * tear)), (r * (.97 + .10 * tear), h * (.3 + .5 * tear)),
            (r * .92, h * .08), (r * .90, -h * .3), (0, -h * .32)]
    V, F, ids = [], [], []
    for rr, z in rows:
        b = sum(map(len, V))
        if np.isscalar(rr) and rr == 0:
            V.append(np.array([[0, 0, z]]))
            ids.append([b] * n)
        else:
            V.append(np.c_[rr * np.cos(a), rr * np.sin(a), np.broadcast_to(z, n)])
            ids.append(list(range(b, b + n)))
    for p, q in zip(ids, ids[1:]):
        for k in range(n):
            j = (k + 1) % n
            f = [p[k], p[j], q[j], q[k]]
            f = [x for i, x in enumerate(f) if x != f[i - 1]]
            if len(f) > 2:
                F.append(tuple(f))
    g = _g((Geo(np.concatenate(V), F), mat))
    g.add(lathe([(0, -h * .3), (r * .86, -h * .3), (r * .84, -h * .18, r * .03), (r * .55, -h * .16, r * .03), (0, -h * .16)]), 'burnt')
    # broken drive shaft: hot fractured face
    m = max(10, n // 3)
    q = np.arange(m) * TAU / m
    jag = np.array([rnd.uniform(.35, 1) for _ in range(m)])
    core = [(r * .34, -h * .2), (r * .34, h * .10), (r * .31, h * .22 * jag + h * .1), (r * .16, h * .20 * np.roll(jag, 3) + h * .05), (0, h * .08)]
    V, F, ids = [], [], []
    for rr, z in core:
        b = sum(map(len, V))
        V.append(np.c_[np.broadcast_to(rr, m) * np.cos(q), np.broadcast_to(rr, m) * np.sin(q), np.broadcast_to(z, m)])
        ids.append(range(b, b + m))
    side = [tuple((p[k], p[(k + 1) % m], w[(k + 1) % m], w[k])) for p, w in zip(ids[:2], ids[1:3]) for k in range(m)]
    top = [tuple((p[k], p[(k + 1) % m], w[(k + 1) % m], w[k])) for p, w in zip(ids[2:-1], ids[3:]) for k in range(m)]
    V = np.concatenate(V)
    g.add(Geo(V, side), 'steel')
    g.add(Geo(V, top, smooth=False), hot)
    for i in range(cables):
        t = TAU * i / cables + rnd.uniform(-.3, .3)
        c, s = math.cos(t), math.sin(t)
        o = rnd.uniform(.5, .74) * r
        l = h * rnd.uniform(.7, 1.6)
        w = r * rnd.uniform(.05, .085)
        P = [(o * c, o * s, -h * .2), (o * c * 1.05, o * s * 1.05, l * .35), (o * c * rnd.uniform(1.0, 1.5), o * s * rnd.uniform(1.0, 1.5), l * .75), (o * c * rnd.uniform(.8, 1.9), o * s * rnd.uniform(.8, 1.9), l * rnd.uniform(.8, 1.1))]
        # kept in the game mesh although thin: the wires make the wound's outline
        g.add(sweep(curve(P, 2), ngon(5, w)), 'rubber') if _tiny(w * 2.4) else g.add(cable(P, w, 'rubber', False))
        e = curve(P, 6)
        d = Vector(e[-1]) - Vector(e[-3])
        for k in range(4 if not _tiny(w * 2) else 1):
            u = d.normalized() * w * 2.6 + Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * w * .9
            g.add(sweep([e[-2], e[-1], Vector(e[-1]) + u * .5, Vector(e[-1]) + u], ngon(5, w * .24)), 'copper')
    return g
