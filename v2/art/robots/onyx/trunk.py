"""ONYX's pelvis, waist, chest, hump, bellows lids, iron collar and the torn chain."""
from forge import *
import glow

Z3 = 1.250                                                                 # base of spine_03


def fire(S, e, w, h, seed=0, n=None, cool=.0, mat='light'):
    """Embers at the bottom of a gap: a strip along e = [(u, v), ...] on S, hot in the middle. w: width in metres or one per point."""
    E_ = np.array(e, float)
    t = np.linspace(0, 1, len(E_))
    m = n or (40 if Q.radial >= 1 else 12)
    k = np.linspace(0, 1, m)
    q = _spline_(t, E_, k)
    W = np.interp(k, t, np.broadcast_to(w, len(E_)))
    p0, U_ = S.point(q[:, 0], q[:, 1], h), S.normal(q[:, 0], q[:, 1])
    T = np.gradient(p0, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    X = np.cross(T, U_)
    a = (-1, -.45, 0, .45, 1)
    V = np.concatenate([p0 + X * (W * x / 2)[:, None] for x in a])
    F = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(4) for j in range(m - 1)]
    g = Geo(V, F)
    c = np.cross(V[F[m][1]] - V[F[m][0]], V[F[m][2]] - V[F[m][1]])
    if c @ U_[1] < 0:
        g.f = [f[::-1] for f in g.f]
    rnd = np.random.default_rng(seed)
    wob = np.interp(k, np.linspace(0, 1, 7), rnd.uniform(-.12, .16, 7)) + cool + .22 * (np.abs(k * 2 - 1)) ** 3
    s = np.concatenate([np.clip(abs(x) * .55 + .14 + wob, .02, .98) for x in a])
    return ember(g, s, seed)


def ember(g, t, seed=0.0):
    z = g.v @ np.array([1.7, 2.3, 4.1]) + seed * .37
    g.edge = glow.code(.505 + .49 * np.clip(t, 0, 1), .54 + .42 * np.abs((z % 2) - 1))
    return g


def _spline_(t, Y, q):
    from forge import _spline
    return _spline(t, Y, q)


# ------------------------------------------------------------------- pelvis
def pelvis(r, S):
    b, hj = 'hips', S.head('thigh_L')
    p, uz = column([(.885, dict(front=.040, back=.046, left=.036, nf=2.2)), (.930, dict(front=.066, back=.078, left=.064, nf=2.3)), (.980, dict(front=.090, back=.100, left=.096, nf=2.5)),
                    (1.030, dict(front=.104, back=.110, left=.128, nf=2.6)), (1.070, dict(front=.102, back=.106, left=.126, nf=2.6)), (1.095, dict(front=.090, back=.094, left=.112, nf=2.6))])
    r.lofts['p'] = p
    U = lambda e: [(uz(z), v) for z, v in e]
    r.add(body(p, 0, 1, .008), 'iron', b)
    # apron: one forged wedge in front, a second behind
    r.add(forged(p, line(U([(1.075, -.100), (1.080, 0), (1.075, .100)]), U([(1.075, .100), (1.010, .120), (.940, .070), (.892, 0)]), U([(.892, 0), (.940, -.070), (1.010, -.120), (1.075, -.100)]), r=.006), .011, .004), 'armor', b)
    r.add(forged(p, line(U([(1.080, .385), (1.080, .615)]), U([(1.080, .615), (1.000, .610), (.905, .500)]), U([(.905, .500), (1.000, .390), (1.080, .385)]), r=.006), .010, .004), 'armor', b)
    # hip bearings: thick cast rings, the axle through the pelvis
    r.add(lathe([(.034, -.030), (.066, -.030, .004), (.072, .004, .004), (.062, .014, .003), (.034, .014)], 48), 'cast', b, xf=look(hj + Vector((0, -.036, .012)), (0, 1, -.30)))
    # hip blades: a forged sheet over each hip, bolted to the belt beam
    g, gz = column([(1.100, dict(front=.108, back=.108, left=.150, nf=2.6, nb=2.6)), (1.060, dict(front=.116, back=.116, left=.172, nf=2.6, nb=2.6)), (.985, dict(front=.122, back=.122, left=.198, nf=2.6, nb=2.6)), (.925, dict(front=.120, back=.120, left=.214, nf=2.6, nb=2.6))])
    G = lambda e: [(gz(z), v) for z, v in e]
    r.add(forged(g, line(G([(1.092, .165), (1.096, .250), (1.092, .345)]), G([(1.092, .345), (1.020, .352), (.955, .300)]), G([(.955, .300), (.932, .245), (.965, .190)]), G([(.965, .190), (1.030, .150), (1.092, .165)]), r=.008), .010, .000), 'armor_soft', b, mirror=True)
    r.add(P.standoffs(g, [(gz(1.070), .215), (gz(1.070), .285)], .045, .018), None, b, mirror=True)
    r.add(P.bolts_on(g, [(gz(1.068), .215), (gz(1.068), .285)], .017, 'hex', .0100), None, b, mirror=True)
    r.add(band(.118, .140, 1.052, 1.092, .020, x=-.004), 'iron', b)         # belt beam


# --------------------------------------------------------------------- waist
def waist(r, S):
    """The furnace's bellows: thick leather folds, a spine of four cast vertebrae behind, two rams, three hammered straps
    of different length that were added later."""
    r.add(P.bellows((.006, 0, 1.080), (.004, 0, 1.285), ('hips', 'spine_03'), (.078, .096), 6, .19, (.084, .108), mat='leather'))
    for i, (b, z, x) in enumerate((('hips', 1.098, -.100), ('spine_01', 1.148, -.106), ('spine_02', 1.200, -.108), ('spine_03', 1.252, -.106))):
        q, qz = column([(z - .024, dict(front=.030, back=.040, left=.042, nf=3, nb=2.4, x=x)), (z, dict(front=.034, back=.050, left=.052, nf=3, nb=2.4, x=x)), (z + .024, dict(front=.030, back=.040, left=.042, nf=3, nb=2.4, x=x))])
        r.add(body(q, 0, 1, .008), 'cast', b)
        r.add(talon([(x - .040, 0, z + .002), (x - .066, 0, z - .002), (x - .088, 0, z - .018)], [(0, .040), (.5, .032), (1, .004)], [(0, .018), (1, .003)], (0, 0, -1), n=3), 'blade', b)
        if i < 3:
            r.add(lathe([(0, -.030), (.022, -.030), (.022, .030), (0, .030)], 24), 'steel', b, xf=M((x, 0, z + .026)))
    r.add(P.actuator(S, 'waist', .0200, .42), None)                          # two load struts beside the front of the bellows
    a_, b_ = S.acts['waist']
    r.add(P.lug(a_, a_ + Vector((-.020, -.018, -.040)), .022, .018), None, 'hips', mirror=True)
    r.add(P.lug(b_, b_ + Vector((-.012, -.010, .045)), .022, .018), None, 'spine_03', mirror=True)
    r.add(hose([Vector((-.010, .118, 1.330)), Vector((.000, .136, 1.240)), Vector((-.002, .134, 1.150)), Vector((-.010, .108, 1.074))], .0095, ('spine_03', 'hips'), 'braided'), mirror=True)


# --------------------------------------------------------------------- chest
ROWS = [(1.232, .086, .088, .108, .000), (1.290, .118, .108, .150, .000), (1.360, .150, .130, .188, .002), (1.440, .160, .166, .208, .000), (1.520, .156, .200, .212, -.004), (1.590, .136, .222, .204, -.014),
        (1.660, .112, .222, .186, -.036), (1.730, .092, .196, .156, -.068), (1.790, .072, .148, .112, -.098), (1.828, .038, .080, .060, -.118)]


INNER = {-1: [(1.350, -.185), (1.398, -.202), (1.440, -.176), (1.490, -.206), (1.545, -.172), (1.612, -.186)],
         1: [(1.372, -.188), (1.398, -.176), (1.440, -.202), (1.490, -.170), (1.545, -.204), (1.602, -.186)]}


def lip(g, gz, e, sd, top, seed):
    """Torn edge of a slab: a 5 mm thick ribbon of the same steel, pulled to the middle and rolled outwards, longer and
    shorter like a real tear. kb_edge runs to 1 at the tear."""
    hi = Q.radial >= 1
    rnd, z, v = np.random.default_rng(seed), [p[0] for p in e], [p[1] for p in e]
    n = 121 if hi else 17
    Z = np.linspace(z[0] + .004, z[-1] - .004, n)
    B = np.array([g.point(gz(q), (np.interp(q, z, v) + .012) * sd, 0) for q in Z])
    N = np.array([g.normal(gz(q), (np.interp(q, z, v) + .012) * sd) for q in Z]).reshape(-1, 3)
    k = np.linspace(0, 1, 12)
    kn = rnd.uniform(.25, 1.0, 12)
    kn[::3] *= .45
    W = np.interp(np.linspace(0, 1, n), k, kn) * np.minimum(1, np.minimum(np.arange(n), np.arange(n)[::-1]) / (n * .06) + .15)
    if hi:
        W = W * (1 + .10 * np.sin(np.arange(n) * 1.9) * np.sin(np.arange(n) * .73))
    T = np.gradient(B, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    I = np.cross(T, N)
    I *= np.sign((I * np.array([0, -sd, 0])).sum(1))[:, None]
    # section: (towards the tear, outwards) for the outer face, then back along the inner one
    s = np.array([(-.010, .0), (.006, .001), (.016, .006), (.022, .015)])
    out = [B + N * (top - .0010 + h) + I * d * W[:, None] if d > 0 else B + N * (top - .0010) + I * d for d, h0 in s for h in (h0 * W[:, None],)]
    inn = [B + N * (top - .0075 + h) + I * (d * W[:, None] if d > 0 else d) - 0 * N for d, h0 in s[::-1] for h in (h0 * W[:, None],)]
    R_ = np.stack(out + inn, 1)
    m = R_.shape[1]
    q = skinned(R_.reshape(-1, 3), m, n)
    q.edge = np.tile(np.array([.30, .55, .85, 1.0, 1.0, .80, .5, .3]), n)
    return q


def chest(r, S):
    b = 'spine_03'
    c, uz = column([(z, dict(front=f, back=k, left=w, nf=1.86, nb=2.3, x=x)) for z, f, k, w, x in ROWS])
    r.lofts['c'], r.lofts['uz'] = c, uz
    U = lambda e: [(uz(z), v) for z, v in e]
    ci = inner(c, .020)
    r.lofts['ci'] = ci
    r.add(body(ci, 0, 1, .010), 'burnt', b)
    # two breast blocks that do not meet: they were cut for another body. Each is a slab turned outwards, so the front is a
    # valley and not a barrel; behind the tear lies the fire
    tear = [(1.352, .026), (1.395, .034), (1.440, .010), (1.490, .032), (1.540, .004), (1.608, .020)]
    for sd, yaw, m, l in ((-1, -25, 'armor', .000), (1, 27, 'armor', .006)):
        X = Matrix.Translation((.040, .098 * sd, 0)) @ Matrix.Rotation(math.radians(yaw), 4, 'Z')
        k = 1.0 if sd < 0 else .95
        w = lambda a, b: dict(left=a, right=b) if sd > 0 else dict(left=b, right=a)
        g, gz = column([(1.335, dict(front=.082, back=.06, hew=SLAB, x=.000, **w(.100, .078))), (1.385, dict(front=.108, back=.06, hew=SLAB, x=.004, **w(.124, .096))), (1.462, dict(front=.132 * k, back=.06, hew=SLAB, x=.004, **w(.142, .104))),
                        (1.500, dict(front=.133 * k, back=.06, hew=SLAB, x=-.002, **w(.138, .102))), (1.590, dict(front=.092, back=.06, hew=SLAB, x=-.010, **w(.120, .092))), (1.640, dict(front=.062, back=.06, hew=SLAB, x=-.024, **w(.098, .080)))], X)
        r.lofts['q%d' % sd] = (g, gz)
        V = lambda e: [(gz(z), v * sd) for z, v in e]
        # v runs outwards: the inner edge follows the tear, the outer one goes round the ribs
        inn = INNER[sd]
        lo = [inn[0], (1.352 if sd < 0 else 1.372, -.02), (1.366 if sd < 0 else 1.392, .150), (1.398, .245)]
        up = [(1.560, .265), (1.606, .130), (1.622, -.02), inn[-1]]
        o = line(V(lo), V([lo[-1], (1.480, .285), up[0]]), V(up), *[V([p, q]) for p, q in zip(inn[::-1], inn[::-1][1:])], r=.007)
        r.add(forged(g, o, .0135, .004 + l, .0056), m, b)
    for sd, l in ((-1, .0175), (1, .0235)):                                   # rivets where the slabs hang on the frame, one is missing
        g, gz = r.lofts['q%d' % sd]
        r.add(P.bolts_on(g, [(gz(z), v * sd) for z, v in ((1.420, .222), (1.500, .246), (1.598, .070), (1.604, -.070))[:4 if sd < 0 else 3]], .017, 'rivet', l), None, b)
    # a second sheet over each slab: matt on the right and high up, glossy and low on the left; each ends in a hard lower edge
    g, gz = r.lofts['q-1']
    V = lambda e: [(gz(z), -v) for z, v in e]
    r.add(forged(g, line(V([(1.505, -.095), (1.488, .060), (1.512, .272)]), V([(1.512, .272), (1.572, .262)]), V([(1.572, .262), (1.598, .130), (1.612, -.020)]), V([(1.612, -.020), (1.606, -.120), (1.505, -.095)]), r=.006), .0105, .0180, .0048), 'armor_matt', b)
    r.add(P.bolts_on(g, V([(1.545, .205), (1.585, .040), (1.535, -.060)]), .0165, 'rivet', .0295), None, b)
    # ash door in the lower half: two knuckles, a latch
    r.add(plate(g, line(V([(1.392, -.020), (1.392, .125)]), V([(1.392, .125), (1.468, .135)]), V([(1.468, .135), (1.468, -.030)]), V([(1.468, -.030), (1.392, -.020)]), r=.004), .0060, .0180, .0016, recess=(.012, .0026)), 'scale', b)
    for z in (1.408, 1.452):
        r.add(lathe([(0, -.009), (.0062, -.009, .001), (.0062, .009, .001), (0, .009)], 18), 'steel', b, xf=look(Vector(g.point(gz(z), -.142, .0205)), (0, 0, 1)))
    r.add(P.bolts_on(g, V([(1.430, -.002)]), .0150, 'socket', .0245), None, b)
    g, gz = r.lofts['q1']
    V = lambda e: [(gz(z), v) for z, v in e]
    r.add(forged(g, line(V([(1.398, -.120), (1.402, .060), (1.424, .246)]), V([(1.424, .246), (1.470, .270)]), V([(1.470, .270), (1.478, .080), (1.466, -.110)]), V([(1.466, -.110), (1.398, -.120)]), r=.006), .0105, .0235, .0048), 'armor', b)
    r.add(P.bolts_on(g, V([(1.436, -.070), (1.440, .070), (1.448, .200)]), .0165, 'rivet', .0350), None, b)
    # forge tag on the left breast: a pair of strokes, and one of the two is struck out
    g, gz = r.lofts['q1']
    X = g.frame(gz(1.535), -.050, .0222)
    bar = lambda w, h, x, y, a=0, z=.0038: prism([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], .0022, .0005).xf(M((x, y, z), (0, 0, a)))
    r.add(prism([(-.044, -.026), (.044, -.026), (.044, .026), (-.044, .026)], .0040, .0012), 'scale', b, xf=X)
    for q in (bar(.0070, .034, -.024, 0), bar(.0070, .034, .012, 0), bar(.0050, .034, .012, 0, 48, .0058), bar(.0050, .034, .012, 0, -48, .0058)):
        r.add(q, 'bolt', b, xf=X)
    # the fire lies on the lining, 35 to 40 mm behind the lips, with an iron grate before it
    r.add(fire(ci, U([(z, v + .001) for z, v in tear]), [.050, .060, .056, .062, .056, .042], .0025, 3), 'light', b)
    r.add(plate(ci, line(U([(1.350, -.055), (1.350, .085)]), U([(1.350, .085), (1.48, .100), (1.612, .080)]), U([(1.612, .080), (1.612, -.050)]), U([(1.612, -.050), (1.48, -.070), (1.350, -.055)]), r=.004), .0016, 0, .0006), 'burnt', b)
    for i, z in enumerate((1.378, 1.414, 1.452, 1.490, 1.528, 1.566)):
        p = [Vector(c.point(uz(z + k * q), v, -.004 if q else .001)) for q, v in ((-1, -.075), (0, .010), (1, .098)) for k in ((.004, -.003, .005)[i % 3],)]
        r.add(sweep(curve(p, 6 if Q.radial >= 1 else 2), fillet([(-.0050, -.0050, .0012), (.0050, -.0050, .0012), (.0050, .0050, .0012), (-.0050, .0050, .0012)], True), up=(0, 0, 1)), 'burnt', b)
    for sd, l in ((-1, .000), (1, .006)):                                     # torn lips of the two slabs, bent out
        r.add(lip(*r.lofts['q%d' % sd], INNER[sd], sd, .0175 + l, 5 + sd), 'torn', b)
    # three staples hold the tear: bent square iron, hammered in from the front
    for z, d in ((1.420, .010), (1.566, -.010)):
        (ga, za), (gb, zb) = r.lofts['q-1'], r.lofts['q1']
        A, B = Vector(ga.point(za(z + d), .125, .018)), Vector(gb.point(zb(z - d), -.115, .024))
        n = Vector((1, 0, 0))
        r.add(sweep(curve([A - n * .020, A + n * .006, (A + B) / 2 + n * .004, B + n * .004, B - n * .022], 5 if Q.radial >= 1 else 2), fillet([(-.0085, -.0085, .002), (.0085, -.0085, .002), (.0085, .0085, .002), (-.0085, .0085, .002)], True), up=(0, 0, 1)), 'steel', b)
        for s_, z_, h_ in ((-1, za(z + d), .0172), (1, zb(z - d), .0232)):    # each end sits in a riveted shoe
            L_ = ga if s_ < 0 else gb
            v_ = (.125 if s_ < 0 else -.115)
            o_ = s_ * .052 * (1 if s_ > 0 else 1)
            X = L_.frame(z_, v_ + (.030 if s_ < 0 else .030) * (1 if s_ > 0 else -1) * 0, h_)
            out = X.to_3x3().inverted() @ Vector((0, s_, 0))
            a_ = math.degrees(math.atan2(out.y, out.x))
            Y = X @ M(rot=(0, 0, a_))
            r.add(prism([(-.014, -.0160), (.030, -.0125), (.036, 0), (.030, .0125), (-.014, .0160)], .0062, .0016), 'cast', b, xf=Y)
            r.add(P.bolt(.0150, 'rivet'), None, b, xf=Y @ M((.0225, 0, .0066)))
    # two forged ribs under the breast, embers between them
    for i, (z, w0, w1) in enumerate(((1.330, .198, .034), (1.281, .186, .030))):
        g, gz = column([(z - .026, dict(front=.098 + .026 * (1 - i), back=.100, left=.130 + .026 * (1 - i), nf=1.9)), (z + .026, dict(front=.116 + .026 * (1 - i), back=.110, left=.150 + .024 * (1 - i), nf=1.9))], pad=.006)
        for s in (1, -1):
            e = .020 * s
            o = [(.10, e, .006), (.02, w0 * s, .006), (.90, w0 * s, .006), (.98, e, .006)]
            r.add(forged(g, o, .0110, .006, .0042), 'armor', b)
    r.add(fire(ci, U([(1.306, -.105), (1.300, 0), (1.306, .105)]), [.012, .022, .012], .0060, 5, cool=.08), 'light', b)
    r.add(fire(ci, U([(1.352, -.085), (1.344, 0), (1.356, .085)]), [.010, .018, .010], .0060, 6, cool=.10), 'light', b)
    # flank under the arm: frame ribs
    for i in range(5):
        z = 1.300 + .048 * i
        r.add(plate(ci, rect(uz(z), uz(z + .030), .185, .345, .005), .010, 0, .003), 'cast', b, mirror=True)
    # shoulder beams: one thick forging from the spine to each shoulder drive
    for s in (1, -1):
        r.add(sweep(curve([(-.070, .060 * s, 1.640), (-.046, .130 * s, 1.612), (-.012, .205 * s, 1.570)], 8 if Q.radial >= 1 else 3), fillet([(-.040, -.034, .012), (.040, -.034, .012), (.040, .034, .012), (-.040, .034, .012)], True), up=(1, 0, 0)), 'iron', b)
    # neck
    n, h = S.head('neck'), S.head('head')
    r.add(P.bellows((.030, 0, 1.560), (h.x - .010, 0, h.z + .006), (b, 'head'), (.056, .060), 5, .15, (.050, .056), mat='leather'))


def back(r, S):
    b, c, ci, uz = 'spine_03', r.lofts['c'], r.lofts['ci'], r.lofts['uz']
    U = lambda e: [(uz(z), v) for z, v in e]
    # hump: two sheets that meet over the spine, the right one stands higher
    r.add(forged(c, line(U([(1.640, .165), (1.720, .120), (1.800, .130)]), U([(1.800, .130), (1.815, .300), (1.808, .462)]), U([(1.808, .462), (1.700, .456), (1.640, .456)]), U([(1.640, .456), (1.636, .330), (1.640, .175)]), r=.008), .0115, .006, .0046), 'armor_soft', b)
    r.add(forged(c, line(U([(1.625, -.165), (1.720, -.115), (1.804, -.120)]), U([(1.804, -.120), (1.819, -.300), (1.812, -.462)]), U([(1.812, -.462), (1.700, -.456), (1.625, -.456)]), U([(1.625, -.456), (1.620, -.330), (1.625, -.175)]), r=.008), .0125, .012, .0046), 'armor2_soft', b)
    for sd, h in ((1, .0175), (-1, .0245)):
        r.add(P.bolts_on(c, U([(1.655, sd * .215), (1.655, sd * .330), (1.655, sd * .425), (1.785, sd * .300)]), .016, 'rivet', h), None, b)
    r.add(plate(c, rect(uz(1.692), uz(1.752), .205, .345, .004, .004), .0052, .0165, .0018, recess=(.011, .0028)), 'scale', b)      # filler lid on the steel half
    r.add(P.bolts_on(c, U([(1.700, .220), (1.744, .220), (1.700, .330), (1.744, .330)]), .011, 'socket', .0215), None, b)
    # nape: three lames under the sheets, open when it raises the head
    for i in range(3):
        z = 1.704 + .045 * i
        r.add(forged(c, line(U([(z, -.135), (z - .006, 0), (z, .135)]), U([(z, .135), (min(z + .056, 1.822), .140)]), U([(min(z + .056, 1.822), .140), (min(z + .056, 1.822), 0), (min(z + .056, 1.822), -.140)]), U([(min(z + .056, 1.822), -.140), (z, -.135)]), r=.006), .0085, .0080 * (2 - i) - .004, .0036), 'armor_soft', b)
        r.add(P.bolts_on(c, U([(z + .014, -.108), (z + .014, .108)]), .013, 'rivet', .0080 * (2 - i) + .0050), None, b)
    # crown of the hump: a dished lid riveted over the end of the spine, so no bare dome looks out between the sheets
    X = Matrix.Translation((-.098, 0, 1.800)) @ Matrix.Rotation(math.radians(16), 4, 'Y') @ Matrix.Diagonal((1.0, .92, 1, 1))
    r.add(lathe([(0, -.010), (.092, -.010, .002), (.092, -.002, .003), (.070, .012, .010), (.036, .020, .010), (0, .022)], 40), 'armor_soft', b, xf=X)
    r.add(P.around(P.bolt(.0125, 'rivet'), 7, .079, 12), None, b, xf=X @ M((0, 0, .0075)))
    # bellows lids on the shoulder blades: hinged at the top, they lift with every breath
    for i in range(4):
        z = 1.400 + .052 * i
        r.add(plate(ci, rect(uz(z), uz(z + .022), .345, .452, .003), .016, 0, .002), 'cast', b, mirror=True)
        r.add(fire(ci, U([(z + .036, .352), (z + .037, .400), (z + .036, .446)]), .022, .0040, 10 + i, n=None if Q.radial >= 1 else 5, cool=.20), 'light', b, mirror=True)
    r.add(forged(c, line(U([(1.352, .372), (1.345, .420), (1.350, .456)]), U([(1.350, .456), (1.480, .458), (1.612, .458)]), U([(1.612, .458), (1.614, .390), (1.608, .322)]), U([(1.608, .322), (1.500, .318), (1.410, .326), (1.352, .372)]), r=.008), .0105, .008, .0044), 'armor', 'x_vent_L', module='core')
    p = S.head('x_vent_L')
    a = Vector(c.point(uz(1.616), .330, .016)), Vector(c.point(uz(1.616), .452, .016))
    r.add(pipe([a[0], (a[0] + a[1]) / 2, a[1]], .0085, 'steel', 6, 16), None, 'x_vent_L', module='core')
    # spine with the row of ground blades
    sp, sz = column([(1.240, dict(front=.03, back=.036, left=.040, nf=3, nb=2.6, x=-.095)), (1.36, dict(front=.03, back=.042, left=.044, nf=3, nb=2.6, x=-.134)), (1.52, dict(front=.03, back=.046, left=.046, nf=3, nb=2.6, x=-.205)),
                     (1.64, dict(front=.03, back=.044, left=.044, nf=3, nb=2.6, x=-.252)), (1.75, dict(front=.04, back=.040, left=.038, nf=3, nb=2.6, x=-.242)), (1.812, dict(front=.030, back=.030, left=.030, nf=3, nb=2.6, x=-.212))])
    r.add(body(sp, 0, 1, .008), 'cast', b)
    for z, l, w, up in ((1.420, .085, .050, .30), (1.525, .115, .074, .42), (1.640, .160, .086, .62), (1.755, .200, .092, .95)):
        q = Vector(sp.point(sz(z), .5, -.010))
        d = Vector((-1, 0, up)).normalized()
        k = Vector((0, 0, 1))
        r.add(talon([q, q + d * l * .5 + k * l * .02, q + d * l + k * l * .16], [(0, w * 1.15), (.5, w * .72), (1, .004)], [(0, .024), (.6, .013), (1, .003)], (0, 0, 1), n=5), 'blade', b)
        r.add(plate(sp, oval(sz(z - .034), sz(z + .034), .385, .615, 3, 20), .010, .0, .003), 'iron', b)
    # exhaust stubs beside the hump: none; hoses go down to the pelvis pump
    for y, k in ((.078, .0100), (.102, .0075)):
        r.add(hose([Vector((-.118, y, 1.330)), Vector((-.136, y * 1.10, 1.250)), Vector((-.130, y * 1.10, 1.160)), Vector((-.092, y, 1.092))], k, (b, 'hips'), 'rubber'), mirror=True)


# --------------------------------------------------------- collar and chain
STAPLE = Vector((-.250, -.112, 1.712))


def collar(r, S):
    """The iron ring it was kept on: two halves with a hinge and a hasp, never opened. The chain runs over the hump to a staple; the rest hangs torn."""
    b, hi = 'spine_03', Q.radial >= 1
    C = look((.036, 0, 1.655), (.40, 0, .92), (1, 0, 0))
    n = 96 if hi else 28
    a = np.arange(n) * TAU / n
    ra, rb = .142, .134
    ring_ = np.c_[ra * np.cos(a), rb * np.sin(a), 0 * a]
    sec_ = fillet([(-.0105, -.025, .004), (.0105, -.025, .004), (.0105, .025, .004), (-.0105, .025, .004)], True)
    g = sweep(ring_, sec_, closed=True, up=(0, 0, 1))
    r.add(g, 'scale', b, xf=C)
    for t in (math.radians(-62), math.radians(118)):                        # hasp with its pin
        q = Vector((ra * 1.04 * math.cos(t), rb * 1.04 * math.sin(t), 0))
        X = look(q, (math.cos(t), math.sin(t), 0), (0, 0, 1))
        r.add(prism([(-.030, -.024), (.030, -.024), (.030, .024), (-.030, .024)], .018, .004), 'iron', b, xf=C @ X @ M((0, 0, -.004)))
        r.add(lathe([(0, 0), (.0110, 0), (.0110, .007, .002), (0, .010)], 20), 'bolt', b, xf=C @ X @ M((0, 0, .013)))
    # chain over the shoulder to the staple
    st = STAPLE
    A = C @ Vector((-ra * .92, -.050, .010))
    pts = curve([A, (A + st) / 2 + Vector((-.006, 0, .060)), st + Vector((-.004, 0, .014))], 12)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    L, m = .050, max(2, int(d[-1] / .037))
    for i in range(m):
        s = (i + .5) * d[-1] / m
        p = Vector([np.interp(s, d, pts[:, k]) for k in range(3)])
        q = Vector([np.interp(min(d[-1], s + .01), d, pts[:, k]) for k in range(3)])
        r.add(link(L, .031, .0052), 'steel', b, xf=look(p, q - p if (q - p).length > 1e-5 else (0, 0, 1), (0, 1, 0) if i % 2 else (0, 0, 1)))
    r.add(sweep(curve([st + Vector((.026, .000, .024)), st + Vector((-.012, 0, .022)), st + Vector((-.022, 0, 0)), st + Vector((-.010, 0, -.022)), st + Vector((.026, 0, -.024))], 5 if hi else 2), ngon(16 if hi else 6, .0085), up=(0, 1, 0)), 'steel', b)
    # hanging end: two or three links on each bone, the last one is torn open
    k = 0
    for i in range(4):
        n_ = f'x_mane_{i + 1:02d}'
        p, q = S.head(n_), S.tail(n_)
        for j in range(3):
            c = p + (q - p) * ((j + .5) / 3)
            last = i == 3 and j == 2
            r.add(link(.052, .034, .0060, .75 if last else 0), 'steel', n_, module='core', xf=look(c, (0, 0, -1) if last else (0, 0, 1), (1, 0, 0) if k % 2 else (0, 1, 0)))
            k += 1


def trunk(r, S):
    pelvis(r, S), waist(r, S), chest(r, S), back(r, S), collar(r, S)
