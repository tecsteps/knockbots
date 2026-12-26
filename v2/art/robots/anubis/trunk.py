"""ANUBIS's pelvis, column-drum waist, chest, back, collar, loin panel and cape (centre parts; side parts are mirrored)."""
from temple import *
from kit.rig import Flex
import glow

NECK = .010                                                                # neck axis in front of the spine


# ------------------------------------------------------------------- pelvis
def pelvis(r, S):
    b, hj = 'hips', S.head('thigh_L')
    z = hj.z - 1.020                                                       # everything below was drawn for a hip joint at 1.020
    p, uz = column([(.940 + z, dict(front=.030, back=.040, left=.026, nf=1.9)), (.985 + z, dict(front=.054, back=.064, left=.050, nf=1.9)), (1.030 + z, dict(front=.074, back=.082, left=.080, nf=2.0)),
                    (1.075 + z, dict(front=.090, back=.094, left=.108, nf=2.1)), (1.112 + z, dict(front=.090, back=.092, left=.110, nf=2.1)), (1.130 + z, dict(front=.082, back=.084, left=.102, nf=2.1))])
    r.lofts['p'], r.lofts['pz'] = p, uz
    r.add(body(p, 0, 1, .006), 'frame', b)
    q = lambda v: v + z
    r.add(lame(p, line([(uz(q(1.066)), -.090), (uz(q(1.066)), .090)], [(uz(q(1.066)), .090), (uz(q(1.005)), .105), (uz(q(.956)), .05), (uz(q(.944)), 0)], [(uz(q(.944)), 0), (uz(q(.956)), -.05), (uz(q(1.005)), -.105), (uz(q(1.066)), -.090)], r=.004)), 'armor2', b)
    r.add(lame(p, line([(uz(q(1.070)), .385), (uz(q(1.070)), .615)], [(uz(q(1.070)), .615), (uz(q(1.005)), .610), (uz(q(.950)), .5)], [(uz(q(.950)), .5), (uz(q(1.005)), .390), (uz(q(1.070)), .385)], r=.004)), 'armor', b)
    # hip bearing: a turned seat for the thigh
    r.add(lathe([(.028, -.018), (.054, -.018, .003), (.060, .004, .003), (.050, .012, .002), (.028, .012)], 56), 'gold', b, xf=look(hj + Vector((0, -.032, .012)), (0, 1, -.30)))
    # belt: one wide gold band over the pelvis, a dark channel in its middle, a buckle with the pointer of a balance
    zb = 1.098 + z
    r.add(ovalband(.0935, .1140, [(-.012, zb - .030), (.0060, zb - .030, .002), (.0100, zb - .026, .002), (.0100, zb - .015, .002), (.0060, zb - .013, .001), (.0060, zb + .013, .001), (.0100, zb + .015, .002), (.0100, zb + .026, .002), (.0060, zb + .030, .002), (-.012, zb + .030)], nf=2.1), 'gold', b)
    hi = Q.radial >= 1
    n = 28
    f = ring(zb, .0935 + .0062, .0935 + .0062, .1140 + .0062, nf=2.1, nb=2.1)
    f = np.c_[Loft._even(f[None, :, :2])[0], f[:, 2]]
    for i in range(n if hi else 0):                                        # lapis bars in the channel: bake source only
        k = int((i + .5) / n * N) % N
        o, t = Vector(f[k]), Vector(f[(k + 4) % N] - f[k - 4]).normalized()
        x = t.cross(Vector((0, 0, 1)))
        m = Matrix((t, Vector((0, 0, 1)), x)).transposed().to_4x4()
        m.translation = o
        w = .0078
        r.add(prism([(-w, -.0100), (w, -.0100), (w, .0100), (-w, .0100)], .0022, .0006), 'lapis2', b, xf=m)
    B = look(Vector((.1035, 0, zb)), (1, 0, .04), (0, 0, 1))               # buckle: X up
    r.add(lathe([(0, -.012), (.0430, -.012), (.0430, .0060, .003), (.0370, .0080, .001), (.0350, .0050, .001), (0, .0050)], 64), 'gold', b, xf=B)
    r.add(lathe([(0, .0050), (.0345, .0050), (.0345, .0058), (0, .0064)], 48), 'lapis2', b, xf=B)
    r.add(bracket([(-.0035, -.0260, .001), (-.0035, .0260, .001), (.0030, .0285, .001), (.0055, .0040, .002), (.0290, 0, .001), (.0055, -.0040, .002), (.0030, -.0285, .001)], .0034, .0010), 'gold', b, xf=B @ M((-.002, 0, .0078)))
    for y in (1, -1):
        r.add(bracket([(-.0050, -.0065, .001), (.0002, -.0085, .001), (.0002, .0085, .001), (-.0050, .0065, .001)], .0030, .0008), 'gold', b, xf=B @ M((-.0145, .0232 * y, .0076)))
    r.add(lathe([(0, .0070), (.0065, .0070), (.0060, .0118, .002), (0, .0125)], 24), 'steel', b, xf=B)


# ---------------------------------------------------------------------- waist
def waist(r, S):
    """Three column drums of black granite turn and tilt on races of bronze balls; a rubber sleeve closes them inside."""
    zh = S.head('spine_01').z
    z1, z2, z3 = S.head('spine_01').z, S.head('spine_02').z, S.head('spine_03').z
    r.add(P.bellows((0, 0, z1 - .040), (0, 0, z3 + .050), ('hips', 'spine_03'), (.060, .074), 9, .10, (.062, .076)))
    D = (('hips', z1 - .034, z1 - .009, .0830, .1010, .002), ('spine_01', z1 + .009, z2 - .009, .0850, .1035, .0042), ('spine_02', z2 + .009, z3 - .009, .0870, .1070, .0042), ('spine_03', z3 + .009, z3 + .040, .0900, .1120, .002))
    with fine(12, .05):
        for b, a, c, x, y, k in D:
            r.add(drum(x, y, a, c, (-.004, 0), k, min(.010, (c - a) * .3)), 'stone', b)
        for b, a, c, x, y, k in D[1:3]:                                    # gold wire let into the belly of the free drums
            m = (a + c) / 2
            r.add(ovalband(x + k - .0024, y + k - .0024, [(0, m - .0060), (.0034, m - .0052, .0010), (.0034, m + .0052, .0010), (0, m + .0060)], x=-.004), 'gold', b)
    for b, z, x, y in (('hips', z1, .0750, .0925), ('spine_01', z2, .0770, .0950), ('spine_02', z3, .0790, .0985)):       # ball races
        r.add(ovalband(x - .006, y - .006, [(-.02, z - .010), (0, z - .010, .001), (0, z + .010, .001), (-.02, z + .010)], x=-.004), 'dark', b)
        n = 30
        a = (np.arange(n) + .5) * TAU / n
        for i in range(n):
            q = Vector((x * math.cos(a[i]) - .004, y * math.sin(a[i]), z))
            r.add(ball(.0082) if Q.radial >= 1 else geo.lathe([(0, -.0082), (.0082, 0), (0, .0082)], 6, False), 'ball', b, xf=M(q), mirror=False)
    r.add(P.actuator(S, 'waist', .0105, .42), None)
    a_ = S.acts['waist'][0]
    r.add(P.lug(a_, a_ + Vector((.010, -.030, -.030)), .013, .011), None, 'hips', mirror=True)


# ---------------------------------------------------------------------- chest
def chest(r, S):
    b, z = 'spine_03', S.head('spine_03').z - 1.304
    rows = [(1.336, .094, .090, .118), (1.372, .108, .098, .140), (1.430, .130, .109, .168), (1.490, .145, .118, .188), (1.550, .147, .122, .197), (1.600, .130, .118, .190), (1.640, .104, .106, .150), (1.668, .080, .092, .100)]
    c, uz0 = column([(q + z, dict(front=f, back=k, left=w, nf=1.85, nb=2.4)) for q, f, k, w in rows])
    uz = lambda q: uz0(q + z)
    r.lofts['c'], r.lofts['uz'] = c, uz
    U = lambda e: [(uz(q), v) for q, v in e]
    ci = inner(c, .012)
    r.add(body(ci, 0, 1, .008), 'frame', b)
    for i in range(4):                                                     # open flank: ribs under the arm
        q = 1.392 + .042 * i
        r.add(plate(ci, rect(uz(q), uz(q + .024), .190, .335, .004), .007, 0, .002), 'cast', b, mirror=True)
    # one calm shield on each side of the sternum channel; below them the arch of the last ribs
    pec = line(U([(1.432, .016), (1.440, .080), (1.462, .150), (1.486, .190)]), U([(1.486, .190), (1.540, .182), (1.590, .165)]), U([(1.590, .165), (1.606, .090), (1.612, .016)]), U([(1.612, .016), (1.520, .016), (1.432, .016)]), r=.009)
    r.add(lame(c, pec, lift=.005, thickness=.0074), 'armor', b, mirror=True)
    arch = line(U([(1.352, .012), (1.362, .080), (1.385, .150), (1.410, .186)]), U([(1.410, .186), (1.440, .188), (1.470, .186)]), U([(1.470, .186), (1.448, .148), (1.428, .080), (1.420, .012)]), U([(1.420, .012), (1.385, .012), (1.352, .012)]), r=.008)
    r.add(lame(c, arch, lift=.003, thickness=.0066), 'armor2', b, mirror=True)
    r.add(P.standoffs(c, U([(1.50, .06), (1.57, .06), (1.50, .15)]), .018, .010), None, b, mirror=True)
    r.add(pins(c, U([(1.452, .030), (1.488, .160), (1.470, .096)]), d=.0068, h=.0126), None, b, mirror=True)
    r.add(pins(c, U([(1.372, .026), (1.398, .130), (1.436, .172)]), d=.0068, h=.0098), None, b, mirror=True)
    r.add(slits(c, uz(1.402), .092, 4, pitch=.0078, w=.0034, l=.046, h=.0098), None, b, mirror=True)      # breath of the gravity engine, below the shield
    # sternum: bronze guide with the column of the balance
    r.add(plate(c, [(uz(1.352), -.012, .004), (uz(1.352), .012, .004), (uz(1.612), .012, .004), (uz(1.612), -.012, .004)], .0085, -.002, .0025), 'warm', b)
    r.add(plate(c, [(uz(1.470), -.0055, .003), (uz(1.470), .0055, .003), (uz(1.606), .0055, .003), (uz(1.606), -.0055, .003)], .0040, .0060, .0015), 'gold', b)
    # shoulder yoke: closes the chest above the shoulder drive
    y, yz = column([(.0, dict(front=.058, back=.058, left=.050, nf=2.5, nb=2.5)), (.050, dict(front=.066, back=.064, left=.054, nf=2.5, nb=2.5)), (.105, dict(front=.066, back=.064, left=.054, nf=2.5, nb=2.5))], look((-.004, .100, 1.572 + z), (0, 1, .02), (1, 0, 0)))
    r.add(lame(y, line([(.05, .54), (.0, .75), (.05, .96)], [(.05, .96), (.97, .97)], [(.97, .97), (1, .75), (.97, .53)], [(.97, .53), (.05, .54)], r=.008), lift=.004), 'armor2', b, mirror=True)
    # neck: a short column of stone rings between bronze races, sleeve inside
    nz = S.head('neck').z
    r.add(P.bellows((NECK * .4, 0, nz - .030), (S.head('head').x - .004, 0, S.head('head').z + .012), (b, 'head'), (.044, .046), 8, .12, (.042, .044)))


def neck(r, S):
    b, n, h = 'neck', S.head('neck'), S.head('head')
    X = look(n + Vector((.002, 0, 0)), h - n, (1, 0, 0))
    L = (h - n).length
    for i, (a, c, q) in enumerate(((.012, .040, .0600), (.046, .074, .0570))):
        r.add(drum(q, q * 1.04, a, c, (0, 0), .002, .007), 'stone' if i else 'armor2', b, xf=X)
    for a in (.007, .043, .077):                                          # the uppermost ring tears off with the head
        r.add(ovalband(.0535, .0560, [(-.02, a - .0045), (.0020, a - .0045, .002), (.0020, a + .0045, .002), (-.02, a + .0045)]), 'gold', b, xf=X, module='head' if a > .07 else None)


def back(r, S):
    b, c, uz = 'spine_03', r.lofts['c'], r.lofts['uz']
    dz = S.head('spine_03').z - 1.304
    U = lambda e: [(uz(z), v) for z, v in e]
    o = line(U([(1.400, .345), (1.392, .440)]), U([(1.392, .440), (1.62, .440)]), U([(1.62, .440), (1.600, .335)]), U([(1.600, .335), (1.500, .322), (1.400, .345)]), r=.009)
    r.add(lame(c, o, lift=.004, thickness=.0070), 'armor', b, mirror=True)
    sp, sz = column([(1.330 + dz, dict(front=.03, back=.026, left=.028, nf=3, nb=3, x=-.090)), (1.40 + dz, dict(front=.03, back=.036, left=.032, nf=3, nb=3, x=-.098)), (1.52 + dz, dict(front=.03, back=.040, left=.034, nf=3, nb=3, x=-.108)),
                     (1.62 + dz, dict(front=.03, back=.034, left=.032, nf=3, nb=3, x=-.098)), (1.660 + dz, dict(front=.03, back=.020, left=.026, nf=3, nb=3, x=-.084))])
    r.add(body(sp, 0, 1, .005), 'frame', b)
    for i in range(6):
        z = 1.340 + dz + .050 * i
        r.add(plate(sp, rect(sz(z), sz(z + .040), .350, .650, .006, .006), .009, .0, .0030, recess=(.008, .0018)), 'warm', b)
    # cape bar: a bronze rail across the shoulder blades, the first slat of each half hangs on it
    z = 1.612 + dz
    q = curve([(-.128, -.215, z - .040), (-.146, -.150, z - .008), (-.158, -.060, z), (-.158, .060, z), (-.146, .150, z - .008), (-.128, .215, z - .040)], 8 if Q.radial >= 1 else 3)
    r.add(sweep(q, ngon(20 if Q.radial >= 1 else 8, .0105)), 'gold', b)
    for s in (1,):
        for y in (.050, .165):
            r.add(P.lug(Vector((-.156 if y < .1 else -.144, y, z - (0 if y < .1 else .012))), Vector((-.100, y * .92, z - .015)), .017, .016), None, b, mirror=True)
    for y, k, m in ((.058, .0070, 'rubber'), (.076, .0056, 'braided')):      # lines beside the spine to the pelvis
        r.add(hose([Vector((-.092, y, 1.385 + dz)), Vector((-.118, y * 1.05, 1.310 + dz)), Vector((-.112, y * 1.05, 1.225 + dz)), Vector((-.082, y, 1.150 + dz))], k, (b, 'hips'), m), mirror=True)


# --------------------------------------------------------------------- collar
LEAVES = 6                                                                 # hinges per side, two leaves on each


def collar_frame(S, a):
    """Hinge of the collar at angle a (0 = front, + = left): X outwards along the leaf, Y along the hinge, Z out of its face."""
    z = S.head('neck').z
    c, s = math.cos(a), math.sin(a)
    rx, ry = (.118, .104)[c < 0], .132
    o = Vector((-.002 + rx * c, ry * s, z + .012 - .026 * abs(c) ** 1.5 + .004 * s * s))
    out = Vector((c / rx, s / ry, 0)).normalized()
    drop = math.radians(3 + 8 * s ** 4 + (54 * c ** 1.35 if c > 0 else 21 * -c))              # behind, the leaves lie over the bar of the cape
    d = (out * math.cos(drop) + Vector((0, 0, -math.sin(drop)))).normalized()
    t = Vector((0, 0, 1)).cross(out).normalized()
    m = Matrix((d, t, d.cross(t))).transposed().to_4x4()
    m.translation = o
    return m


def leaf_length(a):
    return .172 + .016 * abs(math.sin(a)) + .018 * max(0, math.cos(a)) ** 2 - .030 * max(0, -math.cos(a))


def collar(r, S):
    b = 'spine_03'
    z = S.head('neck').z
    hi = Q.radial >= 1
    # fixed ring: gold torus, lapis band, gold root ring that carries the hinges. It follows the saddle of the shoulders
    n = 168 if hi else 48
    a = np.arange(n) * TAU / n
    F = [collar_frame(S, float(q)) for q in a]
    prof = [(-.052, -.030), (-.050, .006), (-.044, .0125), (-.036, .0135), (-.030, .0085), (-.012, .0070), (-.008, .0120), (.002, .0120), (.007, .0060), (.004, -.010)]
    band_ = {'gold': [], 'lapis2': []}
    V = np.concatenate([[tuple(f @ Vector((x, 0, y))) for f in F] for x, y in prof])
    for i in range(len(prof) - 1):
        m = 'lapis2' if i == 4 else 'gold'
        band_[m] += [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for j in range(n)]
    for m, f in band_.items():
        used = sorted({k for q in f for k in q})
        ix = {k: i for i, k in enumerate(used)}
        g = Geo(V[used], [tuple(ix[k] for k in q) for q in f])
        up = sum(np.cross(g.v[q[1]] - g.v[q[0]], g.v[q[2]] - g.v[q[0]])[2] for q in g.f)
        if up < 0:
            g.f = [q[::-1] for q in g.f]
        r.add(g, m, b)
    # collar seat: closes the ring against the chest
    r.add(rings_seat(S, n), 'dark', b)
    # leaves
    k = LEAVES * 2
    for i in range(LEAVES):
        bone = f'x_collar_{i + 1:02d}_L'
        for j in (0, 1):
            q = math.pi * (2 * i + j + .5) / k
            G = collar_frame(S, q)
            with coarse(24, .9):
                lf = bowed(leaf(S, q, i * 2 + j), leaf_length(q), .046 * math.sin(q) ** 4 + .012 * max(0, -math.cos(q)))
            r.add(lf, None, bone, xf=G @ M((0, 0, -.0036 * j)))      # every second leaf lies under its neighbours
        h = collar_frame(S, math.pi * (i + .5) / LEAVES)
        w = .5 * math.pi / LEAVES * .120
        r.add(lathe([(0, -w * .86), (.0066, -w * .86, .001), (.0066, w * .86, .001), (0, w * .86)], 20), 'steel', b, mirror=True, xf=h @ M((.008, 0, -.001), (90, 0, 0)))


def bowed(g, L, k):
    """A leaf bends down over the shoulder: at the side the fight camera sees its face and not its edge."""
    out = []
    for a, m, b in g.items:
        v = np.array(a.v, float)
        x = np.clip(v[:, 0] / L, 0, 1.1)
        v[:, 2] -= k * x ** 1.7
        q = Geo(v, a.f, a.smooth)
        q.edge = a.edge
        out.append((q, m, b))
    return Group(out)


def rings_seat(S, n):
    F = [collar_frame(S, float(q)) for q in np.arange(n) * TAU / n]
    z = S.head('neck').z
    rows = [[tuple(f @ Vector((-.004, 0, -.008))) for f in F], [tuple(f @ Vector((-.020, 0, -.034))) for f in F], [tuple((f @ Vector((-.050, 0, -.034))) * .9 + Vector((0, 0, z * .1 - .006))) for f in F]]
    V = np.concatenate([np.array(q) for q in rows])
    Fc = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(2) for j in range(n)]
    g = Geo(V, Fc)
    dn = sum(np.cross(g.v[q[1]] - g.v[q[0]], g.v[q[2]] - g.v[q[0]])[2] for q in g.f)
    if dn > 0:
        g.f = [q[::-1] for q in g.f]
    return g


def leaf(S, a, k):
    """One leaf of the collar, frame of collar_frame: a tapering sheet with a slight keel, closed on both sides, alternately lapis and gold."""
    L = leaf_length(a)
    w0, w1 = .0172 + .0022 * abs(math.sin(a)), .0400 + .0095 * abs(math.sin(a))
    g = Group()
    mat = 'lapis' if k % 2 else 'golden'
    R = lambda x, w, t, b_: (x, dict(front=t, back=b_, left=w, nf=1.55, nb=2.4, k=20))
    q = np.linspace(0, 1, 6)
    f, uz = column([(x, dict(front=.0085, back=.0040, left=w0 + (w1 - w0) * ((x - .006) / (L - .006)) ** .85, nf=1.5, nb=2.6, k=16)) for x in (.006 + (L - .006) * q)], Matrix(((0, 0, 1, 0), (0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 0, 1))) @ Matrix.Diagonal((1, 1, 1, 1)), pad=.004)
    tip = .030
    hv = .205
    u = lambda x: (x - .006) / (L - .006)
    o = line([(u(.012), -hv * .92), (u(.012), hv * .92)], [(u(.012), hv * .92), (u(L * .55), hv), (u(L - tip), hv * 1.0)], [(u(L - tip), hv), (u(L - .010), hv * .62), (u(L), 0), (u(L - .010), -hv * .62), (u(L - tip), -hv)], [(u(L - tip), -hv), (u(L * .55), -hv), (u(.012), -hv * .92)], r=.003)
    g.add(lame(f, o, lift=-.0010, thickness=.0052, back='full', groove=(.0046, .0022, .0009)), mat)
    g.add(bracket([(.010, -.0050, .002), (L * .62, -.0030, .002), (L * .62, .0030, .002), (.010, .0050, .002)], .0055, .0012), 'warm', xf=M((0, 0, -.0045)))      # stiffening rib on the underside
    g.add(prism([(-.004, -w0 * .80), (.018, -w0 * .80), (.018, w0 * .80), (-.004, w0 * .80)], .0052, .0012), 'warm', xf=M((0, 0, .0010)))      # hinge shoe
    if Q.radial >= 1:
        for y in (-.0062, .0062):
            g.add(lathe([(0, 0), (.0034, 0), (.0032, .0016, .0008), (0, .0022)], 20), 'gold', xf=M((.0105, y, .0060)))
    return g


# ------------------------------------------------------ slats: loin panel, cape
def link(F, w0, w1, h0, h1, bow=.0, lift=0.0, rim=True, point=0.0, t=.0050):
    """One slat of a curtain. F: frame of its bone (Z down the chain, X out of the face, Y along the width); from z = h0 to
    h1, half width w0 to w1; bow: how far the middle stands out in front of the edges; point: tip of the last slat."""
    A = np.array(F)

    def sheet(uu, v):
        z = h0 + (h1 - h0) * uu
        w = w0 + (w1 - w0) * uu
        y = (v * 2 - 1) * w * 1.02
        return np.c_[lift - bow * (y / max(w0, w1)) ** 2, y, z] @ A[:3, :3].T + A[:3, 3]
    f2 = Loft.from_fn(sheet, 1)
    e = .010
    if point:
        k = 1 - point / (h1 - h0)
        o = [(0, e, .004), (0, 1 - e, .004), (k, 1 - e, .006), (1, .5, .006), (k, e, .006)]
    else:
        o = [(0, e, .004), (0, 1 - e, .004), (1, 1 - e, .005), (1, e, .005)]
    return lame(f2, o, rim=rim, lift=0, thickness=t, back='full')


def loin(r, S):
    """Long front panel: five broad slats on a chain, gold frame, lapis field; the first one carries the mark of the balance."""
    for i in range(5):
        b = f'x_loin_{i + 1:02d}'
        F = S.frame(b)
        L = S.length(b)
        w0, w1 = .060 + .0065 * i, .060 + .0065 * (i + 1)
        last = i == 4
        r.add(link(F, w0, w1, -.012, L + (.004 if not last else .030), bow=.010, lift=.0090 - .0008 * i, point=.050 if last else 0), 'golden', b)
        r.add(link(F, w0 - .017, w1 - .017, -.004 if i else .010, L - .006 if not last else L - .004, bow=.0070, lift=.0142 - .0008 * i, point=.036 if last else 0, t=.0040), 'lapis', b)
        r.add(lathe([(0, -w0 * .92), (.0058, -w0 * .92, .001), (.0058, w0 * .92, .001), (0, w0 * .92)], 18), 'steel', b if i else 'hips', xf=look(F @ Vector((.002, 0, 0)), F.to_3x3().col[1]))
    r.add(prism([(-.030, -.058), (.012, -.066), (.012, .066), (-.030, .058)], .012, .003), 'warm', 'hips', xf=look(S.head('x_loin_01') + Vector((-.006, 0, .006)), (1, 0, .1), (0, 0, -1)))


ROWS = (('armor', 3), ('armor', 4), ('golden', 3), ('lapis', 4), ('lapis', 3), ('lapis', 4), ('golden', 3), ('armor', 4), ('armor', 3))      # material, feathers across


def cape(r, S):
    """Split cape: each half is a falcon's wing of nine rows of bronze and enamel feathers on one chain of five bones. Every feather lies over the
    root of the next row and is carried by the two links beside it, so the wing bends in a curve and rattles, where slats stood like boards."""
    bones = [f'x_cape_{i + 1:02d}_L' for i in range(5)]
    F, Ls = [S.frame(b) for b in bones], [S.length(b) for b in bones]
    at = np.r_[0, np.cumsum(Ls)]
    total, n = float(at[-1]), len(ROWS)
    mid = [f @ Vector((0, 0, l / 2)) for f, l in zip(F, Ls)]
    half = lambda s: .094 + .078 * max(s / total, 0) ** .85                      # half width of the whole wing
    for q, (mat, k) in enumerate(ROWS):
        s0 = -.012 + (total - .075) * q / n
        last = q == n - 1
        for j in range(k):
            c = (2 * j + 1) / k - 1                                        # -1 .. 1 across; rows of three and four stand in the gaps of each other
            end = 1 - .20 * c * c                                          # the row hangs lower in the middle
            L = (.178 if not last else .200) * (.90 + .10 * end)
            w = half(s0 + .09) / k * 1.16
            i = int(np.clip(np.searchsorted(at, s0 + .02) - 1, 0, 4))
            y = c * half(s0) * .93
            T = F[i] @ M((-.012 * c * c - .0016 * (j % 2) - .0010, y, s0 - at[i])) @ M(rot=(-math.degrees(math.atan2(c * (half(s0 + L) - half(s0)) * .9, L)), 0, 0)) @ M(rot=(0, 2.9, 0)) @ M(rot=(0, 0, -c * 15))
            with coarse(42, 1.5):
                g = feather(T, w * .80, w, L, .046 if not last else .062)
            m_ = np.array(g.v).mean(0)
            z = float((Vector(m_) - F[i].translation).dot(F[i].to_3x3().col[2])) + at[i]
            a = int(np.clip(np.searchsorted([(at[e] + at[e + 1]) / 2 for e in range(5)], z) - 1, 0, 3))
            r.add(g, mat, Flex(bones[a], bones[a + 1], mid[a], mid[a + 1]))
            if (last or mat == 'lapis') and Q.radial >= 1:                                     # shaft of the feather: a gold wire down the middle
                r.add(sweep([T @ Vector((.0046 - .010 * (t - .5) ** 2, 0, .066 + t * (L - .066 - .030))) for t in np.linspace(0, 1, 10)], ngon(10, .0017)), 'gold', Flex(bones[a], bones[a + 1], mid[a], mid[a + 1]))
    for i, b in enumerate(bones):                                          # the rods the feathers hang on
        W0 = half(at[i])
        r.add(lathe([(0, -W0 * .66), (.0046, -W0 * .66, .001), (.0046, W0 * .66, .001), (0, W0 * .66)], 10), 'warm', b if i else 'spine_03', mirror=True, xf=look(F[i] @ Vector((-.010, 0, -.002)), F[i].to_3x3().col[1]))


def feather(F, w0, w1, L, tip):
    """One plate of the wing: narrow root, round belly, blunt point. Bowed across, so it catches the light like a blade."""
    A = np.array(F)

    def sheet(uu, v):
        z, w = L * uu, w0 + (w1 - w0) * np.minimum(uu * 1.9, 1)
        y = (v * 2 - 1) * w * 1.02
        return np.c_[-.0065 * (y / w1) ** 2 + .004 * uu ** 2, y, z] @ A[:3, :3].T + A[:3, 3]
    f = Loft.from_fn(sheet, 1)
    k = 1 - tip / L
    e = .012
    if Q.radial < 1:                                                        # the game mesh keeps the outline and lets the bake round it
        return plate(f, [(0, .06), (0, .94), (k, 1 - e), (1 - tip / L * .30, .80), (1, .5), (1 - tip / L * .30, .20), (k, e)], .0042, .0, .0014, back='full')
    o = [(0, .06, .006), (0, .94, .006), (k, 1 - e, .018), (1 - tip / L * .30, .80, .012), (1, .5, .008), (1 - tip / L * .30, .20, .012), (k, e, .018)]
    return lame(f, o, lift=0, thickness=.0042, back='full', bevel=.0016, groove=(.0040, .0018, .0008))


def trunk(r, S):
    pelvis(r, S), waist(r, S), chest(r, S), neck(r, S), back(r, S), collar(r, S), loin(r, S), cape(r, S)
