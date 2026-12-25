"""BRASS's pelvis, boiler, fire door, gauges, stacks, engine, neck and head."""
from forms import *
from forms import PITCH
import glow

B_ = 'spine_03'
#         z     half width, half depth, forward
SHELL = [(.888, .104, .104, .026), (.915, .186, .184, .030), (.955, .254, .248, .036), (1.025, .310, .302, .044), (1.11, .337, .328, .050), (1.195, .338, .328, .048), (1.285, .318, .306, .036),
         (1.375, .286, .272, .019), (1.45, .252, .240, .005), (1.52, .206, .200, -.004), (1.572, .154, .154, -.008), (1.592, .118, .120, -.008)]
Z0, Z1 = SHELL[0][0], SHELL[-1][0]
zu = lambda z: (z - Z0) / (Z1 - Z0)


def boiler_loft():
    return Loft([sec(z, d, w, 2.12, x) for z, w, d, x in SHELL], None, None)


def pelvis(r, S):
    b, hj = 'hips', S.head('thigh_L')
    # cast saddle: the boiler stands on it like on a locomotive frame
    core = Loft([sec(-.078, .050, .046, 3.4), sec(-.030, .080, .080, 3.2), sec(.018, .092, .108, 3.0), sec(.046, .098, .116, 2.6)], M((0, 0, hj.z)), .014)
    r.add(body(core, bevel=.008), 'cast', b)
    r.add(domes([core.frame(.80, v, .0) for v in np.arange(16) / 16 + 1 / 32], .014), None, b)
    # hip axle tube and drive drum
    r.add(lathe([(0, 0), (.060, 0), (.060, hj.y - .075, .004), (.074, hj.y - .070, .004), (.074, hj.y - .050, .004), (0, hj.y - .050)], 44), 'cast', b, xf=M((0, 0, hj.z), (-90, 0, 0)), mirror=True)
    r.add(domes(circle(M((0, hj.y - .0705, hj.z), (90, 0, 0)), .0670, 10), .0095, 'bolt', bake=True), None, b, mirror=True)
    with coarse(36, .9):
        r.add(lathe([(0, -.050), (.068, -.050), (.074, -.044, .004), (.074, .038, .004), (.066, .046, .004), (0, .046)], 40), 'frame', b, xf=M((0, hj.y, hj.z), (-90, 0, 0)))
    # saddle: one wide iron casting from hip to hip carries 700 kg of boiler. Gussets lead the load into the
    # frame, a leather boot closes the gap to the dished bottom
    z = hj.z
    sd = Loft([sec(z + .008, .128, .152, 2.6, .006), sec(z + .026, .176, .162, 2.4, .010), sec(z + .040, .198, .168, 2.3, .012), sec(z + .058, .200, .169, 2.3, .012)], None, .006)
    r.add(body(sd, bevel=.004), 'cast', b)
    rim = Loft([sec(z + .038, .203, .172, 2.3, .012), sec(z + .062, .205, .173, 2.3, .012)], None, None)
    r.add(sleeve(rim, 0, 1, .008, 0, .003), 'iron', b)
    r.add(domes(ringrow(rim, .5, .008, .052), .0180, 'bolt'), None, b)
    for a in (17, 50, 130, 163):                                          # gussets
        q = math.radians(a)
        o = Vector((math.cos(q), math.sin(q), 0))
        k = 1 / (abs(o.x / .198) ** 2.3 + abs(o.y / .168) ** 2.3) ** (1 / 2.3)
        G_ = Matrix((o, (0, 0, 1), o.cross(Vector((0, 0, 1))))).transposed().to_4x4()
        G_.translation = (.010, 0, z)
        r.add(bracket([(.095, -.070, .006), (.122, -.070, .008), (k - .014, .020, .012), (k - .010, .040, .004), (.095, .040, .004)], .018, .004), 'cast', b, xf=G_, mirror=True)
    r.add(P.bellows(Vector((.010, 0, z + .056)), Vector((.022, 0, .950)), ('hips', B_), (.128, .150), 4, .14, (.146, .176), mat='leather'))
    r.add(lathe([(.150, .905), (.176, .896, .003), (.196, .900, .005), (.206, .914, .005), (.206, .930, .004), (.186, .934)], 72), 'iron', B_, xf=M((.026, 0, 0)))            # foot ring of the boiler
    # belt: buckle plate, apron of three riveted leather straps with brass ends
    bt = Loft([sec(-.012, .124, .150, 2.6, .006), sec(.018, .128, .154, 2.6, .006), sec(.046, .124, .150, 2.6, .006)], M((0, 0, hj.z)), .006)
    r.add(sleeve(bt, .02, .98, .0075, .0, .0024), 'leather', b)
    r.add(domes(ringrow(bt, .5, .0075, .032, skip=((-.09, .09),)), .0115, 'brass'), None, b)
    q = bt.frame(.5, 0, .004)
    X = q @ M(rot=(0, 0, 90))
    r.add(bracket([(-.052, -.030, .010), (.052, -.030, .010), (.052, .030, .010), (-.052, .030, .010)], .016, .0034), 'brass', b, xf=X)
    r.add(plate(flat(.112, .068), rect(.10, .90, .12, .88, .006), .0030, .0066, .0012, groove=(.0036, .0014, .0010)), 'bronze', b, xf=X)
    r.decal(print3(X @ M(rot=(0, 0, -90)), '700 KG', .017, (0, 0), .0102, 'decal2'), b)
    apron = Loft([sec(-.190, .096, .060, 2.4, .030), sec(-.120, .108, .090, 2.4, .022), sec(-.050, .120, .128, 2.4, .010), sec(.004, .126, .150, 2.4, .006)], M((0, 0, hj.z)), .02)
    for s_ in (0,):
        r.add(plate(apron, sym([(.10, .075, .014), (.42, .086, .006), (.99, .078, .006)]), .0085, .004, .0028, groove=(.0085, .0024, .0016)), 'jacket', b)
        r.add(domes([apron.frame(u, v, .0125) for u, v in ((.90, .052), (.90, -.052), (.56, .060), (.56, -.060), (.26, .050), (.26, -.050))], .0135, 'brass'), None, b)
    tail = [(.12, .428, .010), (.12, .572, .010), (.99, .586, .008), (.99, .414, .008)]
    r.add(plate(apron, tail, .0085, .004, .0028, groove=(.0085, .0024, .0016)), 'jacket', b)
    r.add(domes([apron.frame(u, v, .0125) for u, v in ((.90, .44), (.90, .56), (.30, .46), (.30, .54))], .0135, 'brass'), None, b)
    # side bearers over the hips: a brass hood concentric with the hip axle
    y0, y1, R = hj.y - .046, hj.y + .072, .112
    A0, A1 = math.radians(-60), math.radians(26)

    def arcs(u, v):
        t = A0 + (A1 - A0) * v
        rr = R - .020 * np.clip((u - .62) / .38, 0, 1) ** 2
        return np.c_[rr * np.sin(t), y0 + (y1 - y0) * u, hj.z + rr * np.cos(t)]
    fd = Loft.from_fn(arcs, 1)
    if fd.normal(.5, .5)[2] < 0:
        fd = Loft.from_fn(arcs, -1)
    r.add(plate(fd, [(.02, .03, .008), (.02, .97, .008), (.985, .90, .022), (.985, .10, .022)], .0150, 0, .0045), 'iron', b, mirror=True)
    r.add(domes([fd.frame(.80, v, .0150) for v in np.linspace(.18, .82, 4)], .0175, 'bolt'), None, b, mirror=True)
    YZ = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    for x in (-.050, .030):
        r.add(bracket([(.080, .016, .006), (.080, .052, .008), (hj.y - .010, .100, .010), (y1 - .022, .094, .008), (y1 - .022, .078, .006), (hj.y - .020, .078, .012), (.112, .018, .008)], .024, .004), 'frame', b, xf=M((x, 0, hj.z)) @ YZ, mirror=True)


def boiler(r, S):
    b = B_
    B = r.lofts['B'] = boiler_loft()
    # the pressure vessel: dished bottom in raw iron, two jacket courses, copper dome
    with coarse(24):
        r.add(body(B, bevel=.004), 'iron', b)
    kw = dict(bevel=.0030)
    r.add(sleeve(B, zu(1.010), zu(1.288), .0075, .001, **kw), 'jacket', b)
    r.add(sleeve(B, zu(1.318), zu(1.462), .0075, .001, **kw), 'copper', b)
    r.add(sleeve(B, zu(1.488), zu(1.584), .0070, .001, **kw), 'bronze', b)
    for z, w, t in ((1.003, .036, .0115), (1.303, .038, .0125), (1.475, .034, .0120)):          # hoops over the seams
        r.add(hoop(B, zu(z - w / 2), zu(z + w / 2), t, .001), None, b)
        c = B.frame(zu(z), .262, .010) @ M(rot=(0, 0, 90))                                       # clamp with its bolt
        for s in (1, -1):
            r.add(bracket([(-.016, -w * .46, .003), (.016, -w * .46, .003), (.016, w * .46, .003), (-.016, w * .46, .003)], .008, .0016), 'brass', b, xf=c @ M((s * .013, 0, .012), (0, 90, 0)), mirror=True)
        r.add(P.bolt(.016, 'hex'), None, b, xf=c @ M((.018, 0, .014), (0, 90, 0)), mirror=True)
    fd = (.0, .098)
    for z, sk in ((1.045, ((-.100, .100),)), (1.262, ((-.052, .052),)), (1.338, ((-.062, .062),)), (1.438, ((-.052, .052),)), (1.503, ()), (.972, ())):
        r.add(domes(ringrow(B, zu(z), .0085 if z > 1 else .0, PITCH * 1.28, skip=sk), .0155), None, b)
    # butt straps down the flanks
    for v in (.205, .795, .5):
        for a, c in ((1.024, 1.284), (1.322, 1.456)):
            w = B.dv(zu(1.2), v, .024)
            r.add(plate(B, rect(zu(a), zu(c), v - w, v + w, .004), .0050, .0085, .0020), 'bronze', b)
            if v != .5:
                for s in (1, -1):
                    r.add(domes(linerow(B, (zu(a + .018), v + s * w * .56), (zu(c - .018), v + s * w * .56), .0135), .0120), None, b)
    # coach lining: a thin gold line with cut corners on the big course
    if Q.grooves:
        for s in (1, -1):
            for (v0, v1), (z0, z1) in ((((.105, .188) if s > 0 else (-.188, -.105)), (1.062, 1.246)), (((.232, .452) if s > 0 else (-.452, -.232)), (1.062, 1.246)), (((.232, .452) if s > 0 else (-.452, -.232)), (1.356, 1.422)), (((.085, .186) if s > 0 else (-.186, -.085)), (1.356, 1.422))):
                o = rect(zu(z0), zu(z1), v0, v1, .014)
                du, dv = B.du(zu(1.15), v0, .0021), B.dv(zu(1.15), v0, .0021)
                i = rect(zu(z0) + du, zu(z1) - du, v0 + dv, v1 - dv, .011)
                r.add(plate(B, o, .0011, .0078, .0002, holes=[i], back=None), 'decal', b)


def fire_door(r, S):
    b, B = B_, r.lofts['B']
    z = 1.140
    p = Vector(B.point(zu(z), 0, 0))
    D = r.lofts['D'] = look(p + Vector((.016, 0, 0)), (1, 0, -.03), (0, 0, 1))                      # X up, Y the robot's left is -Y or +Y by sign, Z out
    ys = 1 if D.col[1].y > 0 else -1
    # ring casting, seated on the shell all round
    r.add(lathe([(.118, -.090), (.158, -.090), (.158, -.004, .004), (.150, .012, .006), (.128, .018, .003), (.124, .014, .002), (.118, .014)], 80), 'iron', b, xf=D)
    r.add(domes([f for i, f in enumerate(circle(D @ M((0, 0, .0135)), .1405, 16, 11.25))], .0165, 'bolt'), None, b)
    # firebox: glowing bed, arch above it
    n = 20 if Q.radial < 1 else 90
    bed = geo.lathe([(.118, .008), (.112, .001), (.060, -.002), (0, -.003)], n, False)
    r.add(glow.fire(bed, .118), 'light2', b, xf=D)
    # door: dished iron disc with a ring of draught holes, a turning damper in front of them
    XY = D @ Matrix(((0, 1, 0, 0), (ys, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))        # x across (robot's left), y up
    if XY.to_3x3().determinant() < 0:
        XY = XY @ Matrix.Diagonal((-1, 1, 1, 1))
    N = 32 if Q.radial < 1 else 96
    ring = lambda r_, h=0: [(r_ * math.cos(a), r_ * math.sin(a), h) for a in np.arange(N) * TAU / N]
    holes, m, ra, rb = [], 8, .046, .083
    for i in range(m):
        c = TAU * (i + .5) / m
        wa, wb = .27, .30
        k = 2 if Q.radial < 1 else 6
        o = [(rb * math.cos(c + t), rb * math.sin(c + t), .004 if abs(t) == wb else .0) for t in np.linspace(-wb, wb, k + 1)]
        o += [(ra * math.cos(c + t), ra * math.sin(c + t), .004) for t in (wa, -wa)]
        holes.append(o)
    r.add(bracket(ring(.1165), .012, .0030, [[(x, y, max(q, .001)) for x, y, q in o] for o in holes]), 'iron', b, xf=XY @ M((0, 0, .026)))
    r.add(lathe([(.0875, .0), (.0965, .0, .002), (.0965, .0075, .003), (.0875, .0075, .003), (.0875, .0)], 72), 'brass', b, xf=XY @ M((0, 0, .0315)))
    r.add(lathe([(0, -.004), (.040, -.004), (.040, .006, .003), (.030, .010, .003), (.020, .012, .003), (.017, .022, .004), (0, .024)], 40), 'brass', b, xf=XY @ M((0, 0, .0315)))
    # strap hinges from a post on the robot's left, dart handle on the right
    for y in (.060, -.060):
        r.add(bracket([(.050, y * .55 - .007, .004), (.050, y * .55 + .007, .004), (.124, y + .0115, .003), (.124, y - .0115, .003)][::1], .0075, .0022), 'bronze', b, xf=XY @ M((0, 0, .0420)))
        r.add(domes([XY @ M((.062, y * .64, .0455)), XY @ M((.103, y * .87, .0455))], .0125), None, b)
    post = XY @ M((.132, 0, .026))
    r.add(lathe([(0, .004), (.0110, .004, .002), (.0110, .150, .002), (.0060, .153), (.0060, .160, .002), (0, .162)], 24), 'steel', b, xf=post @ M((0, -.077, .012), (-90, 0, 0)))
    r.add(bracket([(-.018, -.076, .006), (.020, -.076, .006), (.020, .076, .006), (-.018, .076, .006)], .022, .004), 'iron', b, xf=XY @ M((.139, 0, .012)))
    # latch wheel
    lx = XY @ M((-.1240, .030, .030))
    r.add(lathe([(0, -.02), (.018, -.02), (.018, .008, .003), (.008, .010, .002), (.008, .030), (0, .030)], 28), 'brass', b, xf=lx)
    r.add(wheel(.026, .0042, 4, 'brass', 'steel'), None, 'x_valve_01', 'core', mirror=False, xf=lx @ M((0, 0, .034)))


def gauge_housing(r, S, G, R, bone, needle, sweep_, big):
    """Bourdon gauge on frame G (X up, Z out): bezel, dial, real needle, glass."""
    b = B_
    with form(sag=.34, cap=52):
        r.add(lathe([(0, -.055), (R * .86, -.055), (R * .86, -.012, .003), (R * 1.16, -.008, .004), (R * 1.20, .004, .004), (R * 1.20, .016, .005), (R * 1.10, .024, .005), (R * 1.01, .0215, .002), (R * .99, .014, .001), (R * .985, .003), (0, .003)], 84 if big else 46), 'brass', b, xf=G)
    r.add(domes(circle(G @ M((0, 0, .0205)), R * 1.105, 8 if big else 6, 22.5), .0085, 'bolt', bake=not big), None, b)
    n = 32 if Q.radial < 1 else 120
    n = 44 if Q.radial < 1 and big else n
    r.add(glow.dial(geo.lathe([(R * .985, .0045), (0, .0045)], n, False), R), 'light2', b, xf=G)             # enamelled glass, warm lamp behind it
    a0, a1, red = sweep_
    # needle on its own bone: blade, counterweight, brass cap
    rest = G @ M(rot=(0, 0, a0 + (a1 - a0) * .42))
    g = Group()
    g.add(prism([(-R * .30, -R * .045), (R * .10, -R * .050), (R * .86, -R * .008), (R * .86, R * .008), (R * .10, R * .050), (-R * .30, R * .045)], .0024, .0005), 'needle')
    g.add(lathe([(0, 0), (R * .105, 0), (R * .105, .0040, .001), (0, .0050)], 16), 'brass')
    r.add(g, None, bone, 'core', mirror=False, xf=rest @ M((0, 0, .0080)))
    r.add(geo.lathe([(R * 1.0, .016), (R * .85, .0205), (R * .5, .0240), (0, .0255)], n, False), 'glass', b, xf=G)


GAUGE = dict(L=(R_ := .078, (132, -132, .74)), R=(.042, (132, -132, .74)))


def gauge_frames(S):
    B = boiler_loft()
    p = Vector(B.point(zu(1.405), .012, 0))
    a = look(p + Vector((.044, 0, .002)), (1, .0, .16), (0, 0, 1))
    q, nn = Vector(B.point(zu(1.395), .895, 0)), Vector(B.normal(zu(1.395), .895))
    c = look(q + nn * .034, nn * .8 + Vector((.35, 0, .02)), (0, 0, 1))
    return a, c


def gauges(r, S):
    a, c = gauge_frames(S)
    gauge_housing(r, S, a, GAUGE['L'][0], 'x_gauge_L', 'needle', GAUGE['L'][1], True)
    gauge_housing(r, S, c, GAUGE['R'][0], 'x_gauge_R', 'needle', GAUGE['R'][1], False)
    B, b = r.lofts['B'], B_
    # siphon loop between boiler and gauge, as every real pressure gauge has it
    o = a @ Vector((-.080, 0, -.016))
    c0 = Vector(B.point(zu(1.292), .055, .012))
    r.add(pipe([o, o + Vector((.004, .004, -.018)), o + Vector((.012, .032, -.026)), c0 + Vector((.026, .004, .018)), c0 + Vector((.022, 0, 0)), c0], .0065, (True, True)), None, b)
    # brackets
    for y in (.036, -.036):
        q = a @ Vector((-.030, y, -.050))
        r.add(lathe([(0, 0), (.009, 0), (.009, .050), (0, .050)], 14), 'iron', b, xf=look(q, a.to_3x3().col[2]))


def fittings(r, S):
    b, B = B_, r.lofts['B']
    # water glass on the right front: green column between two cocks
    v = .838
    top, bot = Vector(B.point(zu(1.246), v, .040)), Vector(B.point(zu(1.070), v, .040))
    d = top - bot
    F = look(bot, d)
    r.add(lathe([(0, .012), (.0072, .012), (.0072, d.length - .012), (0, d.length - .012)], 14), 'light', b, 'core', mirror=False, xf=F)
    r.add(geo.lathe([(.0112, .008), (.0112, d.length - .008)], 12 if Q.radial < 1 else 48, False), 'glass', b, xf=F)
    for q, s in ((bot, 1), (top, -1)):
        r.add(lathe([(0, -.014), (.0170, -.014, .003), (.0170, .012, .003), (.0140, .015, .001), (0, .015)], 24), 'brass', b, xf=look(q, d * s))
        n = Vector(B.normal(zu(q.z), v))
        r.add(lathe([(0, 0), (.0190, 0), (.0190, .010, .002), (.0100, .013, .002), (.0100, .042), (0, .042)], 24), 'brass', b, xf=look(q - n * .040, n))
        k = look(q, n)
        r.add(lathe([(0, .008), (.0070, .008), (.0070, .028, .001), (0, .028)], 16), 'steel', b, xf=k)
        r.add(slab([(-.006, -.005), (.034, -.004), (.034, .004), (-.006, .005)], .005, .0014), 'brass', b, xf=k @ M((0, 0, .026), (0, 0, 180 if s > 0 else 0)))
    for a in (0, 180):                                                       # guard rods
        r.add(lathe([(0, 0), (.0030, 0), (.0030, d.length), (0, d.length)], 8), 'steel', b, xf=F @ M(rot=(0, 0, a)) @ M((0, .0170, 0)))
    # blow-down valve on the left front with hand wheel
    v = .160
    p, n = Vector(B.point(zu(1.150), v, .008)), Vector(B.normal(zu(1.150), v))
    r.add(flange(.034, .010, 6, .0125), None, b, xf=look(p, n))
    r.add(lathe([(0, 0), (.017, 0), (.017, .040, .003), (.0245, .046, .004), (.0245, .072, .004), (.015, .078, .003), (.009, .080), (.009, .100), (0, .100)], 32), 'brass', b, xf=look(p, n))
    r.add(wheel(.040, .0058, 5, 'red'), None, 'x_valve_02', 'core', mirror=False, xf=look(p + n * .104, n))
    q = p + n * .058
    r.add(pipe([q, q + Vector((0, .002, -.040)), Vector(B.point(zu(1.040), v + .004, .050)), Vector(B.point(zu(.975), v + .02, .036)), Vector(B.point(zu(.938), v + .05, .004))], .0115, (True, True)), None, b)
    # steam mains: from the dome over the shoulders down to the arms' cylinders
    for k, (dz, rr) in enumerate(((0, .0165),)):
        p0, n0 = Vector(B.point(zu(1.535), .150, .006)), Vector(B.normal(zu(1.535), .150))
        r.add(flange(.036, .009, 6, .0125), None, b, xf=look(p0, n0), mirror=True)
        p1 = Vector((.066, .262, 1.462))
        r.add(pipe([p0, p0 + n0 * .034, Vector((.108, .218, 1.548)), Vector((.088, .254, 1.510)), p1], rr, (True, True), (.52,)), None, b, mirror=True)
    # feed pipe along the flank to the engine behind
    a = [Vector(B.point(zu(z), v, h)) for z, v, h in ((1.10, .300, .012), (1.10, .306, .034), (1.18, .312, .036), (1.36, .322, .036), (1.41, .340, .036), (1.415, .360, .010))]
    r.add(pipe(a, .0125, (True, True), (.35, .72)), None, b, mirror=True)
    # manhole collar for the neck
    c = M((-.008, 0, 1.578))
    r.add(lathe([(.086, 0), (.142, 0), (.142, .014, .003), (.128, .020, .003), (.118, .021, .002), (.108, .034, .004), (.092, .034, .003), (.086, .028)], 72), 'brass', b, xf=c)
    r.add(domes(circle(c @ M((0, 0, .0155)), .1300, 14), .0140, 'bolt'), None, b)


# side, length, sideways offset, sideways lean: the short one leans well clear of the head
STACKS = ((-1, .640, .122, .125), (1, .545, .150, .235))


def stack_axis(s):
    _, _, y, k = next(q for q in STACKS if q[0] == s)
    return Vector((-.196, y * s, 1.392)), Vector((-.10, k * s, 1.0)).normalized()


def stacks(r, S):
    """Two chimneys at the back, unequal like organ pipes: the right one is taller."""
    b, B = B_, r.lofts['B']
    for s, L, *_ in STACKS:
        p, axis = stack_axis(s)
        F = look(p, axis)
        g, t = Group(), 'x_stack_L' if s > 0 else 'x_stack_R'
        u = Group()
        # elbow out of the boiler, saddle flange
        q, n = Vector(B.point(zu(1.350), .5 - .075 * s, -.01)), Vector(B.normal(zu(1.350), .5 - .075 * s))
        c = [q, q + n * .045 + Vector((0, 0, .004)), p + Vector((0, 0, -.02)), p + axis * .045]
        g.add(pipe(c, .050, (False, False), mat='stack'), None)
        g.add(flange(.084, .013, 8, .0165, 'iron'), None, xf=look(q + n * .012, n))
        prof = [(.056, 0), (.066, .004, .003), (.066, .026, .004), (.0535, .036), (.0520, L * .30), (.0510, L * .70), (.0535, L - .072), (.0600, L - .062, .004), (.0700, L - .026, .008), (.0720, L - .008, .004), (.0690, L, .003), (.0610, L, .003), (.0560, L - .030, .004), (.0450, L - .070), (.0440, L * .45), (0, L * .45)]
        with form(sag=.48, cap=36):
            u.add(lathe(prof, 48), 'stack', xf=F @ M((0, 0, .030)))
        for z, w in ((L * .235, .030), (L * .60, .024)):
            u.add(lathe([(.048, z), (.0570, z, .002), (.0590, z + .004, .002), (.0590, z + w - .004, .002), (.0570, z + w, .002), (.048, z + w)], 48), 'brass', xf=F @ M((0, 0, .030)))
        with form(sag=.32, cap=48):
            u.add(lathe([(.0690, L - .034), (.0745, L - .030, .002), (.0765, L - .008, .003), (.0735, L + .004, .002), (.0660, L + .004, .002), (.0660, L - .010)], 56), 'brass', xf=F @ M((0, 0, .030)))
        u.add(domes(circle(F @ M((0, 0, .030 + .015)) , .0650, 10), .0110, bake=True), None)
        u.add(domes([F @ M((0, 0, .030 + L * .235 + .015)) @ M(rot=(0, 0, a)) @ M((.0590, 0, 0), (0, 90, 0)) for a in range(0, 360, 45)], .0120), None)
        SM = F @ M((0, 0, .030)) @ M(rot=(0, 0, 90 * s))                       # lap seam with its rivets
        u.add(bracket([(L * .30, -.013, .002), (L * .60, -.013, .002), (L * .60, .013, .002), (L * .30, .013, .002)], .0035, .0012), 'stack', xf=SM @ M((.0525, 0, 0)) @ Matrix(((0, 0, 1, 0), (0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 0, 1))))
        u.add(domes([SM @ M((.0540, 0, L * .30 + .018 + i * .0315), (0, 90, 0)) for i in range(int(L * .30 / .0315))], .0115, 'iron'), None)
        r.add(g, None, b, mirror=False)
        r.add(u, None, t, mirror=False)
    # tie bar and whistle pipe between them
    f = lambda s, z: stack_axis(s)[0] + stack_axis(s)[1] * z
    a, c = f(1, .20), f(-1, .20)
    r.add(bracket([(-(a - c).length / 2, -.012, .003), ((a - c).length / 2, -.012, .003), ((a - c).length / 2, .012, .003), (-(a - c).length / 2, .012, .003)], .008, .002), 'iron', b, xf=M((a + c) / 2) @ M(rot=(math.degrees(math.atan2((a - c).z, (a - c).y)), 0, 0)) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))))
    # twin safety valve in front of the tie bar
    o = Vector((-.150, 0, 1.560))
    r.add(flange(.038, .010, 6, .0120), None, b, xf=M(o))
    for y in (.017, -.017):
        r.add(lathe([(0, 0), (.0150, 0), (.0150, .050, .003), (.0190, .056, .003), (.0190, .068, .003), (.0120, .074), (.0060, .076), (.0060, .092, .002), (0, .094)], 24), 'brass', b, xf=M(o + Vector((0, y, .010))))


FLY = Vector((-.335, .052, 1.150))


def engine(r, S):
    """Donkey engine on the back: it feeds his own fire. Flywheel on its own bone."""
    b, B = B_, r.lofts['B']
    XZ = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    # bed plate riveted to the boiler
    for y in (.018, .088):
        r.add(bracket([(-.190, -.105, .010), (-.255, -.075, .012), (-.360, -.026, .014), (-.362, .026, .014), (-.255, .085, .012), (-.190, .115, .010)], .013, .003, [(-.345 + .010, 0, .011)]), 'iron', b, xf=M((0, y, FLY.z)) @ XZ)
    w = 'x_flywheel'
    F = look(FLY, (0, 1, 0), (1, 0, 0))
    R = .112
    n = 28 if Q.radial < 1 else 110
    g = Group()
    g.add(lathe([(R - .024, -.015), (R - .004, -.015, .003), (R, -.011, .003), (R, .011, .003), (R - .004, .015, .003), (R - .024, .015, .003), (R - .024, -.015)], n), 'iron')
    g.add(lathe([(R - .001, -.0085), (R + .0022, -.0085, .001), (R + .0022, .0085, .001), (R - .001, .0085)], n), 'brass')
    for i in range(6):
        g.add(sweep([Vector((.016, 0, 0)), Vector((R * .5, .010, 0)), Vector((R - .020, 0, 0))], geo.ngon(6 if Q.radial < 1 else 16, .0068), caps=False), 'iron', xf=M(rot=(0, 0, 60 * i)))
    g.add(lathe([(0, -.062), (.0100, -.062), (.0100, -.022), (.024, -.022, .003), (.024, .022, .003), (.0100, .024), (.0100, .044), (0, .044)], 28), 'steel')
    r.add(g, None, w, 'core', mirror=False, xf=F)
    # cylinder beside the wheel: upright, connecting rod to the crank
    y = -.052
    c = Vector((-.312, y, 1.262))
    r.add(lathe([(0, 0), (.046, 0, .003), (.046, .014, .003), (.038, .017, .002), (.038, .098, .002), (.046, .101, .003), (.046, .116, .003), (.018, .120, .003), (.018, .134, .003), (0, .134)], 44), 'copper', b, xf=M(c))
    for z in (.014, .102):
        r.add(domes(circle(M(c + Vector((0, 0, z))), .0420, 8), .0085, 'bolt', bake=True), None, b)
    for z in (.034, .078):
        r.add(lathe([(.036, z - .007), (.0405, z - .007, .001), (.0405, z + .007, .001), (.036, z + .007)], 44), 'brass', b, xf=M(c))
    r.add(bracket([(-.052, -.034, .006), (.052, -.034, .006), (.052, .034, .006), (-.052, .034, .006)], .040, .004), 'iron', b, xf=M(c + Vector((.052, 0, .058)), (90, 0, 90)))
    k = FLY + Vector((0, -.104, .034))
    r.add(lathe([(0, 0), (.0085, 0), (.0085, (c - k).length + .01), (0, (c - k).length + .01)], 14), 'steel', b, xf=look(k, c - k))
    r.add(lathe([(0, -.009), (.020, -.009, .002), (.020, .009, .002), (0, .009)], 24), 'brass', b, xf=look(k, (0, 1, 0)))
    r.add(lathe([(0, -.008), (.046, -.008, .003), (.046, .006, .003), (0, .006)], 36), 'iron', b, xf=look(FLY + Vector((0, -.088, 0)), (0, 1, 0)))
    r.add(oilcup(.036, .011), None, b, xf=M(c + Vector((0, 0, .132))))
    r.add(pipe([c + Vector((.012, -.040, .058)), c + Vector((.006, -.072, .056)), c + Vector((.034, -.100, .100)), Vector(B.point(zu(1.400), .580, .024)), Vector(B.point(zu(1.425), .572, .002))], .0100), None, b)
    # tool roll strapped under the engine
    o = Vector((-.246, -.092, 1.022))
    r.add(lathe([(0, 0), (.034, 0, .008), (.034, .184, .008), (0, .184)], 28), 'leather', b, xf=look(o, (0, 1, 0)))
    for y in (.040, .140):
        r.add(lathe([(.030, y - .009), (.0368, y - .009, .002), (.0368, y + .009, .002), (.030, y + .009)], 28), 'brass', b, xf=look(o, (0, 1, 0)))


# ----------------------------------------------------------------------- head
HEAD = dict(turn=15, span=.080, small=.012, radial=.80)
EYE, EYE_D = Vector((.1050, .0590, .134)), Vector((1, .17, -.03)).normalized()


def head(r, S):
    with quality(Q.name, **(HEAD if Q.radial < 1 else {})), form(sag=.80, cap=44):
        _head(r, S)


def _head(r, S):
    n, h = S.head('neck'), S.head('head')
    b, F = 'head', M(h)
    # copper bellows between manhole and helmet
    with coarse(30, .8):
        r.add(P.bellows(n + Vector((-.004, 0, -.030)), h + Vector((-.012, 0, .024)), (B_, 'head'), (.080, .086), 5, .15, (.078, .084), mat='bronze'))
    k = Loft([sec(.004, .104, .100, 2.2, -.004), sec(.034, .122, .118, 2.2, .000), sec(.090, .129, .124, 2.15, .002), sec(.150, .127, .122, 2.1, .000), sec(.200, .108, .104, 2.05, -.004), sec(.236, .074, .072, 2.0, -.008), sec(.256, .034, .034, 2.0, -.010)], F, None)
    r.lofts['k'] = k
    ku = lambda z: (z - .004) / .252
    port = lambda q: look(h + Vector((EYE.x, EYE.y * q, EYE.z)), (EYE_D.x, EYE_D.y * q, EYE_D.z), (0, 1, 0))
    r.add(bore(body(k, bevel=.004), [(port(q), .0370 * 1.30, -.036, .09) for q in (1, -1)]), 'copper', b)      # real holes: the lamps sit deep in the skull
    # collar with studs, belt under the eyes, crest strap
    r.add(sleeve(k, ku(.006), ku(.040), .0120, .000, .0036), 'brass', b)
    r.add(domes(ringrow(k, ku(.024), .0120, .036, phase=.5), .0145, 'bolt'), None, b)
    r.add(plate(k, rect(ku(.050), ku(.198), .335, .665, .010), .0065, .002, .0026), 'jacket', b)      # back plate
    r.add(domes([k.frame(ku(z), v, .0085) for z in (.066, .124, .182) for v in (.355, .5, .645)], .0120), None, b)
    crest = [(ku(.176), -.036, .004), (ku(.176), .036, .004), (.985, .060, .002), (.985, -.060, .002)]
    r.add(plate(k, crest, .0070, .001, .0024), 'brass', b)
    r.add(plate(k, [(ku(.150), .464, .004), (ku(.150), .536, .004), (.985, .56, .002), (.985, .44, .002)], .0070, .001, .0024), 'brass', b)
    for z in (.190, .215):
        r.add(domes([k.frame(ku(z), v, .0080) for v in (-.016, .016)], .0100), None, b)
    # side straps over the ears
    for v0 in (.25,):
        r.add(plate(k, [(ku(.040), v0 - .034, .004), (ku(.040), v0 + .034, .004), (ku(.226), v0 + .050, .004), (ku(.226), v0 - .050, .004)], .0060, .001, .0022), 'bronze', b, mirror=True)
        r.add(domes([k.frame(ku(z), v0, .0070) for z in (.056, .186, .210)], .0120), None, b, mirror=True)
    # whistle on the crown
    W = F @ M((-.012, 0, .250))
    r.add(lathe([(0, -.004), (.040, -.004), (.040, .006, .003), (.020, .012, .004), (.012, .020, .002), (.012, .030), (.021, .033, .002), (.021, .038, .001), (.0165, .040), (0, .040)], 32), 'brass', b, xf=W)
    r.add(lathe([(.0165, .047), (.0205, .046), (.0205, .086, .003), (.0150, .094, .003), (.0060, .096, .001), (.0060, .104, .002), (0, .106)], 32), 'brass', b, xf=W)
    r.add(lathe([(0, .030), (.0045, .030), (.0045, .060), (0, .060)], 10), 'steel', b, xf=W)
    # eyes: two bottle-green ports in deep bezels with hinged hoods
    for s in (1,):
        e = h + EYE
        d = EYE_D
        E = look(e, d, (0, 1, 0))
        R = .0370
        with form(sag=.45, cap=42):
            r.add(lathe([(R * 1.36, -.036), (R * 1.40, .004, .003), (R * 1.56, .006, .003), (R * 1.56, .014, .003), (R * 1.30, .018, .003), (R * 1.28, .027, .003), (R * 1.18, .031, .003), (R * 1.04, .031, .002), (R * 1.0, .024, .002), (R * .98, -.012)], 64), 'brass', b, xf=E, mirror=True)
        r.add(domes(circle(E @ M((0, 0, .0135)), R * 1.44, 6, 0), .0100, 'bolt'), None, b, mirror=True)
        m = 24 if Q.radial < 1 else 90
        # a lamp at the end of a blackened tube: stepped baffles, a polished reflector ring, one hot filament, thick glass
        r.add(geo.lathe([(R * .995, .018), (R * .86, .016), (R * .84, .006), (R * .72, .004), (R * .70, -.008), (R * .60, -.010), (R * .58, -.030)], m, False), 'dark', b, xf=E, mirror=True)
        r.add(geo.lathe([(R * .845, .0075), (R * .800, .0085), (R * .770, .0050)], m, False), 'steel', b, xf=E, mirror=True)
        r.add(glow.optic(geo.lathe([(R * .60, -.014), (R * .44, -.023), (R * .20, -.027), (0, -.028)], m, False), R * .60), 'light', b, xf=E, mirror=True)
        r.add(geo.lathe([(R * 1.0, .021), (R * .82, .0300), (R * .5, .0365), (0, .0395)], m, False), 'glass', b, xf=E, mirror=True)
    # hoods: heavy riveted lids that turn about the middle of the port. They hang over the top third of the glass, the
    # one on his good side lower: he has made up his mind already
    n_, k_ = (15, 6) if Q.radial < 1 else (56, 30)
    Rs, th = R * 1.52, .0048

    def lid(lip, roll):
        A, B = np.radians(np.linspace(-84, 84, n_)), np.radians(np.linspace(lip, 112, k_))
        def shell(rr):
            return np.array([[rr * math.sin(a), rr * math.cos(a) * math.sin(q), rr * math.cos(a) * math.cos(q)] for q in B for a in A])
        o, i = shell(Rs), shell(Rs - th)
        o[:n_] += (0, -.0010, .0052)                                       # the lip stands proud like a cap's peak
        V = np.concatenate([o, i])
        N, f = n_ * k_, []
        for q in range(k_ - 1):
            for a in range(n_ - 1):
                c0, c1, c2, c3 = q * n_ + a, q * n_ + a + 1, (q + 1) * n_ + a + 1, (q + 1) * n_ + a
                f += [(c0, c1, c2, c3), (N + c3, N + c2, N + c1, N + c0)]
        loop = [a for a in range(n_)] + [q * n_ + n_ - 1 for q in range(1, k_)] + [(k_ - 1) * n_ + a for a in range(n_ - 2, -1, -1)] + [q * n_ for q in range(k_ - 2, 0, -1)]
        f += [(loop[(j + 1) % len(loop)], loop[j], N + loop[j], N + loop[(j + 1) % len(loop)]) for j in range(len(loop))]
        g = Group()
        g.add(Geo(V, f), 'jacket')
        g.add(sweep([(Rs + .0008) * np.array([math.sin(a), math.cos(a) * math.sin(math.radians(lip + 3.5)), math.cos(a) * math.cos(math.radians(lip + 3.5))]) + (0, -.001, .0045) for a in np.radians(np.linspace(-80, 80, n_))], geo.ngon(5 if Q.radial < 1 else 16, .0031), caps=False), 'iron')
        g.add(domes([look(Rs * Vector((math.sin(a), math.cos(a) * math.sin(q), math.cos(a) * math.cos(q))), (math.sin(a), math.cos(a) * math.sin(q), math.cos(a) * math.cos(q))) for a, q in ((-.62, 1.0), (.62, 1.0), (0, 1.0))], .0095), None)
        for x in (1, -1):
            g.add(lathe([(0, -.006), (.0125, -.006), (.0125, .004, .002), (.006, .006), (0, .007)], 24), 'steel', xf=M((x * R * 1.54, 0, 0), (0, 90 * x, 0)))
        return g.xf(M((0, 0, .004)) @ M(rot=(0, 0, roll)))
    E = look(h + EYE, EYE_D, (0, 1, 0))
    U = Matrix((Vector((0, 1, 0)) - EYE_D * EYE_D.y, EYE_D.cross((0, 1, 0)), EYE_D))                       # X outwards, Y up, Z out of the eye
    U = Matrix([v.normalized() for v in U]).transposed().to_4x4()
    if U.col[1].z < 0:
        U.col[1] = -U.col[1]
    if U.to_3x3().determinant() < 0:
        U.col[0] = -U.col[0]
    U.translation = h + EYE
    sx = 1 if U.col[0].y > 0 else -1
    left(r, lid(11, -7 * sx), None, 'x_lid_L', 'head', xf=U)
    right(r, lid(21, -9 * sx), None, 'x_lid_L', 'head', xf=U)
    # nose: riveted bridge between the ports
    r.add(plate(k, sym([(ku(.074), .026, .004), (ku(.176), .034, .004)]), .0080, .001, .0026), 'brass', b)
    r.add(domes([k.frame(ku(z), 0, .0090) for z in (.092, .128, .164)], .0105), None, b)
    # ear trumpet on the right, the only gadget he bought himself; a blind cover on the left
    ear = Vector((h.x - .004, h.y + .118, h.z + .128))
    left(r, flange(.036, .010, 6, .0110), None, b, xf=look(ear, (0, 1, .02)))
    right(r, flange(.034, .010, 6, .0110), None, b, xf=look(ear, (0, 1, .02)))
    T = [ear + Vector((0, .004, 0)), ear + Vector((-.004, .030, .000)), ear + Vector((-.012, .054, .014)), ear + Vector((-.006, .072, .042)), ear + Vector((.018, .084, .074))]
    c = curve(T, 4 if Q.radial < 1 else 16)
    t = np.linspace(0, 1, len(c))
    rr = .0115 + .012 * t ** 2 + .030 * np.clip((t - .55) / .45, 0, 1) ** 2.2
    m = 34 if Q.radial < 1 else 80
    right(r, sweep(c, geo.ngon(m, 1.0), scale=rr, caps=False), 'brass', b)
    i_ = len(c) // 3                                                       # nobody sees further into the bell
    right(r, sweep(c[i_:], geo.ngon(m, 1.0)[::-1], scale=rr[i_:] - .0028, caps=False), 'bronze', b)
    F2 = look(c[-1], Vector(c[-1]) - Vector(c[-2]))
    right(r, sweep([(rr[-1] * math.cos(a), rr[-1] * math.sin(a), 0) for a in np.arange(m) * TAU / m], geo.ngon(5 if Q.radial < 1 else 16, .0036), closed=True), 'brass', b, xf=F2)
    # jaw: the grate of a furnace, hinged at the ears. Deep dark box, three cast slats, a heavy frame
    j = Loft([sec(-.036, .100, .100, 2.6, .010), sec(-.010, .122, .113, 2.6, .009), sec(.030, .133, .122, 2.5, .007), sec(.072, .137, .126, 2.4, .005)], F, None)
    ju = lambda z: (z + .036) / .108
    fr = [(ju(-.030), -.180, .010), (ju(-.030), .180, .010), (ju(.056), .180, .006), (ju(.056), -.180, .006)]
    ho = [(ju(-.012), -.138, .006), (ju(-.012), .138, .006), (ju(.046), .138, .004), (ju(.046), -.138, .004)]
    r.add(plate(j, fr, .0120, .001, .0034, holes=[ho]), 'iron_hit', 'jaw', 'head')
    r.add(plate(j, [(ju(-.020), -.150, .003), (ju(-.020), .150, .003), (ju(.052), .150, .003), (ju(.052), -.150, .003)], .0030, -.022, .001), 'dark', 'jaw', 'head')
    with form(corner=1):
        for z in (.002, .018, .034):
            r.add(sweep([j.point(ju(z), v, -.004) for v in np.linspace(-.142, .142, 9 if Q.radial < 1 else 33)], [(-.0090, -.0028), (.0070, -.0050), (.0090, .0024), (-.0070, .0046)], up=(0, 0, 1), caps=False), 'iron', 'jaw', 'head')
    for v in (-.070, .070):                                              # stay bars
        r.add(bracket([(-.036, -.0065, .002), (.036, -.0065, .002), (.036, .0065, .002), (-.036, .0065, .002)], .007, .0018), 'iron_hit', 'jaw', 'head', xf=j.frame(ju(.016), v, .0085))
    r.add(domes([j.frame(ju(-.021), v, .0130) for v in (-.155, -.070, 0, .070, .155)], .0135, 'bolt'), None, 'jaw', 'head')
    r.add(lathe([(0, -.010), (.017, -.010), (.017, .010, .003), (.008, .013, .002), (0, .014)], 28), 'steel', 'jaw', 'head', xf=look(j.point(ju(.030), .205, .006), j.normal(ju(.030), .205)), mirror=True)
    # moustache: two blow-off pipes as thick as a thumb, hanging straight down at the corners, open at the ends
    mo = [j.point(ju(.071), .004, .013), j.point(ju(.068), .045, .017), j.point(ju(.060), .095, .018), j.point(ju(.044), .140, .018), j.point(ju(.020), .172, .018), j.point(ju(-.002), .188, .017)]
    c = curve(mo, 5 if Q.radial < 1 else 14)
    t = np.linspace(0, 1, len(c))
    rr = .0135 + .0065 * np.sin(np.clip(t * 1.15 + .10, 0, 1) * math.pi) ** .8 - .0025 * t
    r.add(sweep(c, geo.ngon(12 if Q.radial < 1 else 40, 1.0), scale=rr), 'brass', b, mirror=True)
    q = look(c[-1], Vector(c[-1]) - Vector(c[-2]))
    r.add(lathe([(.0060, .0045), (.0085, .0060), (.0135, .0060, .002), (.0140, -.010, .002), (.0110, -.012)], 28), 'bronze', b, xf=q, mirror=True)
    r.add(geo.lathe([(.0085, .0050), (0, .0040)], 10 if Q.radial < 1 else 28, False), 'dark', b, xf=q, mirror=True)
    r.add(lathe([(0, -.012), (.0230, -.012, .002), (.0230, .012, .004), (.0120, .018, .003), (0, .020)], 32), 'brass', b, xf=look(j.point(ju(.071), 0, .013), (1, 0, 0)))


def causes():
    """Where his dirt comes from, in rest space."""
    B = boiler_loft()
    at = lambda z, v, h=.008: (Vector(B.point(zu(z), v, h)), Vector(B.normal(zu(z), v)))
    out = []
    p, n = at(1.128, .160)
    out.append(('lime', 'run', p, n, .175, .016, False))                                  # blow-down valve weeps
    p, n = at(1.060, .838)
    out.append(('lime', 'run', p, n, .115, .013, False))                                  # lower cock of the water glass
    p, n = at(1.505, .150)
    out.append(('green', 'run', p, n, .060, .024, True))
    out.append(('lime', 'run', p, n, .150, .020, True))                                   # flanges of the steam mains
    p, n = at(1.140, 0)
    out.append(('soot', 'cloud', p + Vector((-.02, 0, .035)), (.13, .225, .235), False))    # the fire door puffs
    p, n = at(1.330, .5 - .075)
    out.append(('soot', 'run', p, n, .330, .070, True))                                   # chimney elbows
    out.append(('soot', 'cloud', p + Vector((0, 0, .03)), (.13, .13, .13), True))
    p, n = at(1.12, .5 - .02)
    out.append(('oil', 'run', p, n, .190, .030, False))                                   # flywheel bearing
    p, n = at(1.09, .300)
    out.append(('oil', 'run', p, n, .120, .014, True))                                    # feed pipe union
    sj = (0, .335, 1.440)
    out.append(('soot', 'cloud', (-.105, .285, 1.560), (.125, .150, .085), True))          # soot falls on the back of the shoulders
    return out


def trunk(r, S):
    r.lofts = {}
    pelvis(r, S), boiler(r, S), fire_door(r, S), gauges(r, S)
    with coarse(34, .85):
        fittings(r, S), engine(r, S)
    with coarse(30, .9), form(sag=1.4):
        stacks(r, S)
    head(r, S)
