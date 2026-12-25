"""HALO's pelvis, waist, chest, ring and head (centre parts; side parts are mirrored)."""
from organic import *

RC, RT, RR = Vector((-.236, 0, 1.795)), math.radians(9), .262             # ring: centre, lean, radius
RP = Vector((-.165, 0, 1.560))
RF = Matrix.Translation(RC) @ Matrix.Rotation(-RT, 4, 'Y')                # ring frame: X front, Y left, Z up the ring


def ball(r, n=48):
    a = np.linspace(-math.pi / 2, math.pi / 2, 25 if Q.radial >= 1 else 9)
    return geo.lathe([(r * math.cos(t) if abs(t) < 1.57 else 0, r * math.sin(t)) for t in a], n if Q.radial >= 1 else 20, False)


def band(rx, ry, z0, z1, t, frame=None, x=0.0, k=56, f=.0012):
    """Thin elliptical metal ring from z0 to z1 with softened rims."""
    n = k if Q.radial >= 1 else 32
    h = z1 - z0
    prof = [(0, .0), (0, f)] if False else [(-t, z0), (0, z0, f), (0, z1, f), (-t, z1)]
    p = fillet(prof) if Q.radial >= 1 else np.array([q[:2] for q in prof])
    a = np.arange(n) * TAU / n
    V = np.concatenate([np.c_[(rx + d) * np.cos(a) + x, (ry + d) * np.sin(a), np.full(n, z)] for d, z in p])
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(p) - 1) for j in range(n)]
    g = Geo(V, F)
    return g if frame is None else g.xf(frame)


# ------------------------------------------------------------------- pelvis, waist
def pelvis(r, S):
    b = 'hips'
    zs = [(1.176, .064, .060, .074), (1.140, .078, .074, .104), (1.095, .083, .084, .116), (1.045, .074, .082, .092), (.995, .056, .066, .054), (.952, .034, .042, .027)]
    p = Form([ring(z, f, k, w, nf=1.68, nb=2.2, k=16) for z, f, k, w in zs][::-1])
    uz = lambda z: float(np.interp(z, [q[0] for q in zs][::-1], p.t))
    pi = inner(p, .007)
    r.add(body(pi, .0, 1, .008), 'lattice', b)
    r.add(lattice(pi, .06, .97, 0, 1), None, b)
    r.add(ribs(pi, uz(1.02), uz(1.13), .235, .295, 4, .5, .005), None, b, mirror=True)
    U = lambda e: [(uz(z), v) for z, v in e]
    # one front shell: high cut over the thighs, runs down to a single point
    hip = [(1.160, .205), (1.140, .222), (1.112, .200), (1.078, .150), (1.030, .128), (.985, .120), (.958, .0)]
    front = line(U([(1.160, -.205), (1.150, -.10), (1.144, 0), (1.150, .10), (1.160, .205)]), U(hip), U([(z, -v) for z, v in hip[::-1]]), r=.006)
    e = U([(1.112, -.26), (1.098, -.12), (1.090, 0), (1.098, .12), (1.112, .26)])
    for q in cut(front, e, .0030 / .224):
        r.add(shell(p, q), 'armor', b)
    r.add(seam(p, U([(1.1065, -.186), (1.098, -.12), (1.090, 0), (1.098, .12), (1.1065, .186)]), .0042, .0066), 'gold', b)
    r.add(pins(p, [(uz(1.142), .165), (uz(1.142), -.165)], h=.0092), None, b)
    rear = [(1.160, .305), (1.134, .290), (1.105, .312), (1.070, .368), (1.020, .392), (.980, .420), (.964, .5)]
    back = line(U([(1.160, .695), (1.148, .60), (1.144, .5), (1.148, .40), (1.160, .305)]), U(rear), U([(z, 1 - v) for z, v in rear[::-1]]), r=.006)
    r.add(shell(p, back), 'armor', b)
    r.add(shell(p, [(q[0], q[1]) for q in oval(uz(1.090), uz(1.128), .455, .545, 2.6, 28)], thickness=.0024, lift=.0092, gap=0, bevel=.0008), 'gold', b)
    # hip bearing: a titanium race the ball of the thigh turns in
    hj = S.head('thigh_L')
    r.add(lathe([(.030, -.012), (.050, -.012, .002), (.053, .006, .002), (.044, .010, .002), (.030, .010)], 48), 'gold', b, xf=look(hj + Vector((0, -.030, .016)), (0, 1, -.45)))
    # girdle ring where the waist turns
    r.add(band(.066, .086, 1.170, 1.181, .012), 'gold', b)


def waist(r, S):
    segs_ = (('spine_01', 1.180, 1.242, .058, .064), ('spine_02', 1.238, 1.306, .059, .064))
    r.add(P.bellows((0, 0, 1.165), (0, 0, 1.345), ('hips', 'spine_03'), (.044, .052), 9, .12, (.048, .058), mat='bellow'))
    for b, z0, z1, f, w in segs_:
        m, h = (z0 + z1) / 2, z1 - z0
        g = Form([*[ring(z, f * a, f * a * .94, w * c_, nf=1.7, k=16) for z, a, c_ in ((z0, .98, .985), (z0 + h * .3, 1.015, 1.0), (m + h * .25, 1.0, .97), (z1, .93, .92))]])
        r.add(sleeve(g, .02, .98, .006, -.007, .0025), 'dark', b)
        o = line([(.42, -.200), (.27, -.10), (.12, 0), (.27, .10), (.42, .200)], [(.42, .200), (.98, .165)], [(.98, .165), (.84, .08), (.68, 0), (.84, -.08), (.98, -.165)], [(.98, -.165), (.42, -.200)], r=.005)
        r.add(shell(g, o, lift=.0015), 'armor', b)
        # side rail: overlapping lames, the upper one always outside the lower
        for q_, (u0_, u1_) in enumerate(((-.02, .44), (.40, .90))):
            o = line([(u0_, .222), (u0_ - .05, .270), (u0_, .318)], [(u0_, .318), (u1_, .306)], [(u1_, .306), (u1_ + .04, .27), (u1_, .234)], [(u1_, .234), (u0_, .222)], r=.004)
            with coarse(34):
                r.add(plate(g, [(max(.03, min(.975, p_[0])), *p_[1:]) for p_ in o], .0034, .0040 + .0022 * q_, .0012, gap=.0004), 'armor2', b, mirror=True)
            r.add(pins(g, [((u0_ + u1_) / 2 + .10, .270)], h=.0078 + .0022 * q_), None, b, mirror=True)
        r.add(P.lathe([(0, 0), (.019, 0, .003), (.019, .020, .003), (0, .020)], 32), 'gold', b, xf=look((-f * .74, 0, m), (-1, 0, 0)))
    r.add(P.actuator(S, 'waist', .0085, .40), None)


# ------------------------------------------------------------------------- chest
def chest(r, S):
    b = 'spine_03'
    zs = [(1.316, .060, .060, .062), (1.355, .081, .072, .080), (1.410, .107, .088, .112), (1.470, .126, .100, .142), (1.530, .130, .106, .157), (1.585, .121, .106, .153), (1.630, .098, .098, .124), (1.665, .072, .082, .086), (1.690, .056, .066, .062)]
    c = Form([ring(z, f, k, w, nf=1.56, nb=2.30, k=13) for z, f, k, w in zs])
    r.lofts['c'] = c
    zt = [q[0] for q in zs]
    uz = lambda z: float(np.interp(z, zt, c.t))
    U = lambda e: [(uz(z), v) for z, v in e]
    ci = inner(c, .009)
    r.add(body(ci, 0, 1, .008), 'lattice', b)
    r.add(lattice(ci, .03, .96, 0, 1), None, b)
    # rib cage: seen at the flanks, under the arms and at the throat
    for z0, z1, v0, v1, n in ((1.345, 1.392, .10, .335, 3), (1.505, 1.600, .222, .335, 4)):
        r.add(ribs(ci, uz(z0), uz(z1), v0, v1, n, .52, .0065), None, b, mirror=True)
    # the cuirass: one piece, from the throat to a point over the waist
    arm_ = [(1.462, .196), (1.505, .176), (1.550, .158), (1.592, .142), (1.622, .130), (1.644, .118)]
    front = line(U([(1.462, -.196), (1.412, -.140), (1.368, -.070), (1.344, 0), (1.368, .070), (1.412, .140), (1.462, .196)]), U(arm_),
                 U([(1.644, .118), (1.622, .055), (1.606, 0), (1.622, -.055), (1.644, -.118)]), U([(z, -v) for z, v in arm_[::-1]]), r=.007)
    e = U([(1.520, -.26), (1.470, -.15), (1.432, -.06), (1.421, 0), (1.432, .06), (1.470, .15), (1.520, .26)])
    lo, up = cut(front, e, .0030 / .375)
    r.add(shell(c, lo, thickness=.0064), 'armor', b)
    # the breast is two mirrored wings that meet in the keel; the keel line is gold down to the heart
    half = line(U([(1.4255, .006), (1.442, .075), (1.474, .150), (1.496, .181)]), U([(1.496, .181), (1.550, .158), (1.592, .142), (1.622, .130), (1.644, .118)]), U([(1.644, .118), (1.622, .055), (1.607, .006)]), U([(1.607, .006), (1.4255, .006)]), r=.005)
    r.add(shell(c, half, thickness=.0070), 'armor', b, mirror=True)
    r.add(seam(c, [(uz(z), 0.0) for z in (1.516, 1.545, 1.575, 1.6055)], .0046, .0076), 'gold', b)
    # outer lame under the arm, with a deep intake between it and the breast
    o = line(U([(1.510, .206), (1.550, .186), (1.592, .168), (1.632, .150)]), U([(1.632, .150), (1.618, .190), (1.590, .216)]), U([(1.590, .216), (1.550, .234), (1.512, .236)]), U([(1.512, .236), (1.510, .206)]), r=.004)
    r.add(shell(c, o, thickness=.0056), 'armor2', b, mirror=True)
    r.add(ribs(ci, uz(1.500), uz(1.620), .150, .212, 9, .42, .0060, mat='gold'), None, b, mirror=True)
    r.add(seam(c, [(u, v * .78) for u, v in e] if False else _clip(c, uz), .0042, .0078), 'gold', b)
    # heart: a narrow black lens in the sternum keel, gold rim, one thread of light like the visor
    hz, hh = 1.4745, .0365
    r.add(plate(c, oval(uz(hz - hh), uz(hz + hh), -.030, .030, 1.75, 40), .0034, .0092, .0010, gap=0), 'gold', b)
    r.add(plate(c, oval(uz(hz - hh + .0055), uz(hz + hh - .0055), -.0225, .0225, 1.75, 34), .0014, .0122, .0008, gap=0), 'visor', b)
    P3 = np.array([c.point(uz(z), 0.0, .0140) for z in np.linspace(hz - .020, hz + .020, 13 if Q.radial >= 1 else 7)])
    r.add(sweep(P3, [(-.0009, -.0020), (.0009, -.0020), (.0009, .0020), (-.0009, .0020)], up=(1, 0, 0), scale=np.interp(np.linspace(0, 1, len(P3)), [0, .5, 1], [.3, 1, .3])), 'light', b)
    # yoke: a matt plate from the collar to the shoulder
    o = line(U([(1.606, .222), (1.640, .182), (1.668, .160)]), U([(1.668, .160), (1.676, .23), (1.672, .315)]), U([(1.672, .315), (1.645, .325), (1.622, .320)]), U([(1.622, .320), (1.604, .270), (1.606, .222)]), r=.005)
    r.add(shell(c, o), 'armor2', b, mirror=True)
    # flanks: matt shells with the turbine intake
    for s in (1,):
        o = line(U([(1.400, .222), (1.440, .236), (1.480, .247)]), U([(1.480, .247), (1.500, .30), (1.500, .355)]), U([(1.500, .355), (1.440, .350), (1.385, .340)]), U([(1.385, .340), (1.375, .28), (1.400, .222)]), r=.007)
        r.add(shell(c, o), 'armor2', b, mirror=True)
    # back: two shoulder-blade shells leave a channel for the ring housing
    o = line(U([(1.372, .358), (1.430, .372), (1.500, .372), (1.560, .352), (1.612, .336), (1.646, .346)]), U([(1.646, .346), (1.642, .39), (1.636, .425)]), U([(1.636, .425), (1.540, .420), (1.440, .430), (1.350, .447)]), U([(1.350, .447), (1.352, .40), (1.372, .358)]), r=.007)
    r.add(shell(c, o), 'armor', b, mirror=True)
    # collar: ceramic gorget, gold seat of the neck
    r.add(band(.060, .064, 1.676, 1.694, .016, x=-.004), 'gold', b)
    r.add(P.bellows((0, 0, 1.682), (.010, 0, 1.775), (b, 'head'), (.038, .038), 8, .12, (.034, .034), mat='bellow'))
    for z, w, m in ((1.706, .0455, 'steel'), (1.729, .0425, 'dark'), (1.751, .0405, 'steel')):
        r.add(lathe([(.03, -.0062), (w - .002, -.0062, .001), (w, -.004, .001), (w, .004, .001), (w - .002, .0062, .001), (.03, .0062)], 56), m, 'neck' if z > 1.71 else b, xf=M((.002 + (z - 1.70) * .12, 0, z)))
    # one ram a side holds the skull: ball in the yoke, ball under the jaw, one axis in every pose
    a_, b_ = S.acts['neck']
    r.add(strut(a_, b_, .0062, ('act_neck_L_a', 'act_neck_L_b')), mirror=True)
    r.add(lathe([(0, -.016), (.0115, -.016), (.0115, -.004, .001), (.0100, -.002), (0, -.004)], 40), 'steel', b, mirror=True, xf=look(a_, (b_ - a_)))
    r.add(lathe([(0, -.016), (.0105, -.016), (.0105, -.004, .001), (.0090, -.002), (0, -.004)], 40), 'steel', 'head', mirror=True, xf=look(b_, (a_ - b_)))
    # supply lines beside the spine, chest to pelvis
    for x, y, k in ((-.030, .066, .0058), (.014, .073, .0046)):
        r.add(hose([Vector((x, y * 1.12, 1.350)), Vector((x * 1.1, y * 1.16, 1.300)), Vector((x, y * 1.10, 1.235)), Vector((x, y * 1.20, 1.160))], k, (b, 'hips'), 'braided'), mirror=True)
    r.add(pins(c, [(uz(1.612), .108), (uz(1.612), -.108), (uz(1.495), .150), (uz(1.495), -.150), (uz(1.375), 0)], h=.0104), None, b)
    r.add(slits(c, uz(1.452), .295, 4, .010, l=.040, h=.0092), None, b, mirror=True)
    for v in (.385, .400):
        r.add(pins(c, [(uz(1.625), v)], h=.0092), None, b, mirror=True)
    # turbines under the shoulder blades
    t0 = Vector((-.128, .070, 1.452))
    d = Vector((-.30, .10, -1)).normalized()
    T = look(t0, d, (1, 0, 0))
    r.add(lathe([(.020, -.040), (.031, -.034, .006), (.038, -.004, .010), (.0362, .055, .010), (.0338, .0780, .0006), (.0290, .0780), (.0270, .070), (0, .070)], 56), 'armor', b, mirror=True, xf=T)
    r.add(lathe([(.0385, .010), (.0395, .010, .0006), (.0395, .020, .0006), (.0385, .020)], 56), 'gold', b, mirror=True, xf=T)
    r.add(lathe([(.0290, .0786), (.0345, .0786, .0008), (.0332, .104, .0012), (.0302, .104, .0008), (.0280, .080)], 48), 'gold', b, mirror=True, xf=T)
    r.add(lathe([(0, .092), (.006, .086, .002), (.010, .074), (.010, .070), (0, .070)], 24), 'steel', b, mirror=True, xf=T)
    fan = Group()
    for i in range(11 if Q.radial >= 1 else 9):
        fan.add(bracket([(.008, -.0035), (.0275, -.0060), (.0275, .0060), (.008, .0035)], .0010, .0003), 'steel', xf=M((0, 0, .077), (0, 0, 360 * i / (11 if Q.radial >= 1 else 9))) @ M(rot=(34, 0, 0)))
    r.add(fan, None, b, mirror=True, xf=T)


def _clip(c, uz):
    v = np.linspace(-.2095, .2095, 9)
    z = np.interp(np.abs(v), [0, .06, .15, .2095], [1.421, 1.432, 1.470, 1.4965])
    return [(uz(a), b) for a, b in zip(z, v)]


# -------------------------------------------------------------------------- ring
def arc_band(r0, r1, d, a0, a1, bev=.0014, n=None):
    """Ring segment in the ring plane (Y, Z), rectangular section r0..r1 by +-d/2 with soft edges."""
    n = n or max(3, int(abs(a1 - a0) / TAU * (180 if Q.radial >= 1 else 96)))
    a = np.linspace(a0, a1, n + 1)
    m = (r0 + r1) / 2
    path = np.c_[0 * a, m * np.sin(a), m * np.cos(a)]
    h, k = (r1 - r0) / 2, d / 2
    sq = [(-k, -h, bev), (k, -h, bev), (k, h, bev), (-k, h, bev)]
    s = fillet(sq, True) if Q.radial >= 1 else fillet(sq, True, 1)
    # sweep() keeps local x along cross(up, tangent)
    out = []
    for q, t in zip(path, a):
        rad = np.array([0, math.sin(t), math.cos(t)])
        out.append(q + np.outer(s[:, 0], [1, 0, 0]) + np.outer(s[:, 1], rad))
    V, c = np.concatenate(out), len(s)
    F = [(i * c + j, (i + 1) * c + j, (i + 1) * c + (j + 1) % c, i * c + (j + 1) % c) for i in range(n) for j in range(c)]
    F += [tuple(range(c)), tuple(reversed(range(n * c, n * c + c)))]
    g = Geo(V, F)
    q = g.f[1]
    nrm = np.cross(g.v[q[1]] - g.v[q[0]], g.v[q[2]] - g.v[q[1]])
    if nrm @ (g.v[list(q)].mean(0) - path[:2].mean(0)) < 0:
        g.f = [f[::-1] for f in g.f]
    return g


def gyro(r, S):
    """The ring is a gyro rotor: it keeps the machine upright in the air. Three rollers in the back
    housing carry and drive it; it needs neither the head nor anything that floats."""
    b, x = 'spine_03', 'x_ring'
    D = math.radians
    r.add(arc_band(RR - .0085, RR + .0035, .0150, 0, TAU, .0022, 168 if Q.radial >= 1 else 96), 'gold', x, xf=RF)
    n = 72 if Q.radial >= 1 else 36
    for i in range(n):                                        # toothed rail the drive roller runs on
        t = TAU * (i + .5) / n
        rad = Vector((0, math.sin(t), math.cos(t)))
        X = Matrix((Vector((1, 0, 0)), rad.cross(Vector((1, 0, 0))), rad)).transposed().to_4x4()
        X.translation = rad * (RR - .0115)
        w = TAU * RR / n * .27
        r.add(prism([(-.0042, -w), (.0042, -w), (.0042, w), (-.0042, w)], .0045, .0008), 'dark', x, xf=RF @ X)
    for i in range(3):
        a0, a1 = D(120 * i + 28), D(120 * i + 132)
        r.add(arc_band(RR + .0045, RR + .0165, .0210, a0, a1, .0048), 'armor', x, xf=RF)
        r.add(arc_band(RR + .0150, RR + .0175, .0050, a0 + .05, a1 - .05, .0006), 'light', x, xf=RF)
        r.add(arc_band(RR - .0020, RR + .0185, .0230, a1 + D(2), a1 + D(14), .0026), 'gold', x, xf=RF)
        r.add(arc_band(RR - .0010, RR + .0110, .0140, a1 - .01, a1 + D(16) + .01, .001), 'dark', x, xf=RF)
    # housing: a slim keel down the back, split around the ring
    zs = [(1.372, .020, .020, .018), (1.410, .036, .034, .030), (1.470, .050, .046, .040), (1.530, .052, .056, .045), (1.580, .044, .054, .042), (1.622, .030, .040, .032), (1.652, .012, .020, .016)]
    xs = [-.105, -.118, -.134, -.146, -.150, -.148, -.140]
    h = Form([ring(z, f, k * 1.35, w, nf=2.6, nb=1.95, x=x_) for (z, f, k, w), x_ in zip(zs, xs)])
    r.lofts['pod'] = h
    r.add(body(h, 0, 1, .006), 'dark', b)
    for s in (1,):
        o = line([(.05, .30), (.30, .285), (.60, .285), (.93, .31)], [(.93, .31), (.965, .39), (.93, .468)], [(.93, .468), (.60, .474), (.30, .478), (.05, .470)], [(.05, .470), (.03, .39), (.05, .30)], r=.004)
        r.add(shell(h, o, thickness=.0044), 'armor', b, mirror=True)
    h_ = 'x_brace_ring'                                      # the arms fold: the ring swings forward around the head when she lies on it
    r.add(P.cyl_between(RP + Vector((0, -.056, 0)), RP + Vector((0, .056, 0)), .0085, .0012) if hasattr(P, 'cyl_between') else lathe([(0, -.056), (.0085, -.056, .0012), (.0085, .056, .0012), (0, .056)], 24), 'steel', b, xf=None if hasattr(P, 'cyl_between') else look(RP, (0, 1, 0)))
    # three rollers: one drives below, two guide on arms
    for a in (180, 180 - 37, 180 + 37):
        t = D(a)
        rad = Vector((0, math.sin(t), math.cos(t)))
        for k in (1, -1):
            o = RF @ (rad * (RR + k * .0225))
            r.add(lathe([(0, -.013), (.0100, -.013, .001), (.0100, -.0095), (.0082, -.0075), (.0082, .0075), (.0100, .0095), (.0100, .013, .001), (0, .013)], 28), 'gold', h_, xf=look(o, RF.to_3x3() @ Vector((1, 0, 0))))
        if a != 180:
            o0, o1 = RF @ (rad * (RR - .030)), RF @ (rad * (RR + .034))
            for q in (1, -1):
                F_ = Matrix((RF.to_3x3() @ rad, RF.to_3x3() @ Vector((0, rad.z, -rad.y)), RF.to_3x3() @ Vector((1, 0, 0)))).transposed().to_4x4()
                F_.translation = RF @ (rad * RR) + RF.to_3x3() @ Vector((q * .0165, 0, 0))
                r.add(bracket([(-.034, -.009, .008), (.036, -.013, .008), (.036, .013, .008), (-.034, .009, .008)], .0050, .0014), 'steel', h_, xf=F_)
            foot = Vector((-.165, math.copysign(.046, o1.y), 1.560))
            top = RF @ (rad * (RR + .024))
            r.add(sweep(curve([foot, foot.lerp(top, .5) + Vector((-.004, 0, -.006)), top], 10), [(-.010, -.0055), (.010, -.0055), (.010, .0055), (-.010, .0055)], up=(1, 0, 0)), 'steel', h_)


# -------------------------------------------------------------------------- head
def head(r, S):
    b, o = 'head', S.head('head')
    F = Matrix.Translation(o)
    #      z     front  back   half width (all from the head bone)
    q = [(-.056, .092, -.020, .022), (-.038, .102, -.050, .039), (-.004, .110, -.082, .057), (.038, .1150, -.110, .0695), (.080, .1160, -.134, .0760), (.118, .1075, -.156, .0775),
         (.152, .0890, -.174, .0730), (.182, .0600, -.186, .0635), (.206, .0230, -.189, .0490), (.222, -.0200, -.183, .0320), (.231, -.0700, -.168, .0150)]
    rows = []
    for z, f, k, w in q:
        c = k + (f - k) * .56
        rows.append(ring(z, f - c, c - k, w, nf=2.0 - .20 * max(0, 1 - max(0, z) / .10), nb=1.86, x=c))
    h = Form(rows, F, t=[p[0] for p in q])
    zt = [p[0] for p in q]
    uz = lambda z: float(np.interp(z, zt, h.t))
    U = lambda e: [(uz(z), v) for z, v in e]
    r.lofts['h'] = h
    with coarse(26):
        r.add(body(inner(h, .0030 if Q.radial < 1 else .0015), 0, 1, .004), 'core', b)
    # mask: from the chin to the visor, one surface
    top = [(.096, -.205), (.090, -.150), (.078, -.075), (.066, 0), (.078, .075), (.090, .150), (.096, .205)]
    chin = [(-.044, 0), (-.040, .10), (-.020, .180), (.022, .225), (.062, .222), (.096, .205)]
    mask = line(U(top), U(chin[::-1]), U([(z, -v) for z, v in chin]), r=.0035)
    r.add(shell(h, mask, thickness=.0048), 'armor', b)
    if Q.radial >= 1:                                      # one line from the corner of the eye to the chin: cheek shadow, nothing else on the face
        for s_ in (1, -1):
            r.add(seam(h, [(uz(z), v * s_) for z, v in ((.066, .150), (.040, .140), (.012, .112), (-.014, .070), (-.034, .030))], .0013, .0090), 'black', b)
    # cranium: brow to the swept rear, split by a gold crest
    brow = [(.108, .012), (.112, .075), (.1145, .150), (.112, .215)]
    side = [(.112, .215), (.108, .270), (.090, .330), (.070, .390), (.060, .440), (.058, .488)]
    crest = [(.058, .488), (.110, .488), (.155, .484), (.200, .470), (.226, .440)]
    top_ = [(.226, .440), (.2300, .250), (.226, .062)]
    front = [(.226, .062), (.208, .030), (.182, .018), (.150, .013), (.108, .012)]
    r.add(shell(h, line(U(brow), U(side), U(crest), U(top_), U(front), r=.003), thickness=.0070), 'armor', b, mirror=True)
    u = np.linspace(uz(.104), 1, 40 if Q.radial >= 1 else 26)
    ln = [h.point(k, 0.0, .0082) for k in u] + [h.point(k, .5, .0082) for k in np.linspace(1, uz(.058), 40 if Q.radial >= 1 else 26)[1:]]
    r.add(sweep(curve(ln, 1 if Q.radial < 1 else 2), [(-.0030, -.0050), (.0030, -.0050), (.0030, .0012), (.0012, .0026), (-.0012, .0026), (-.0030, .0012)], up=(0, 1, 0)), 'gold', b)
    # visor: black glass band in the gap, the look is a thin line of light behind it
    vis = line(U([(.120, -.225), (.121, -.12), (.115, 0), (.121, .12), (.120, .225)]), U([(.120, .225), (.092, .232)]), U([(.092, .232), (.084, .15), (.072, .075), (.060, 0), (.072, -.075), (.084, -.15), (.092, -.232)]), U([(.092, -.232), (.120, -.225)]), r=.002)
    r.add(plate(h, vis, .0022, .0012, .0006), 'visor', b)
    e = [(.0880, .030), (.0935, .070), (.0985, .115), (.1015, .160)]
    P3 = np.array([h.point(uz(z), v, .0036) for z, v in _dense(e, 13 if Q.radial >= 1 else 11)])
    w = np.interp(np.linspace(0, 1, len(P3)), [0, .22, .7, 1], [.42, 1, .70, .10])
    r.add(sweep(P3, [(-.0010, -.0038), (.0010, -.0038), (.0010, .0038), (-.0010, .0038)], up=(0, 0, 1), scale=w), 'light', b, mirror=True)
    # temple: the gold bearing the mask swings on, and an air slit
    ear = h.frame(uz(.078), .262, .0)
    r.add(lathe([(0, 0), (.0215, 0), (.0215, .0065, .0015), (.0175, .0085, .001), (.0165, .0070, .0006), (.0100, .0070, .0006), (.0090, .0085, .0008), (0, .0085)], 56), 'gold', b, mirror=True, xf=ear)
    # rear jaw shells
    o_ = line(U([(.090, .305), (.066, .385), (.058, .470)]), U([(.058, .470), (.010, .462), (-.020, .440)]), U([(-.020, .440), (-.014, .36), (.004, .282)]), U([(.004, .282), (.045, .290), (.090, .305)]), r=.004)
    r.add(shell(h, o_, thickness=.0044), 'armor2', b, mirror=True)
    # neck pivot below the skull
    r.add(lathe([(0, -.050), (.030, -.050, .004), (.036, -.030, .006), (.036, .004), (0, .004)], 48), 'steel', b, xf=F @ M((-.008, 0, -.004)))


def _dense(e, n):
    P_ = np.array(e, float)
    t = np.linspace(0, 1, len(P_))
    return _spl(t, P_, np.linspace(0, 1, n))


from organic import _spline as _spl          # noqa: E402


def trunk(r, S):
    pelvis(r, S), waist(r, S), chest(r, S), gyro(r, S)
    with fine(11, .075, points=4.6):                                    # seen closest of all
        head(r, S)
