"""VIPER's pelvis, tail, waist, chest, neck, hood and head."""
from scales import *

HEAD = dict(turn=12, span=.060, small=.010, radial=1.0 - 1e-6)


def pelvis(r, S):
    b, hj = 'hips', S.head('thigh_L')
    F = M((0, 0, hj.z))
    core = Loft([box8(-.062, .074, .056, .5, .010, -.006), box8(-.020, .112, .100, .42, .012, -.006), box8(.034, .120, .136, .42, .012, -.008), box8(.074, .100, .132, .5, .012, -.008)], F, .012)
    r.add(body(core, bevel=.005), 'frame', b)
    r.add(lathe([(0, 0), (.038, 0, .003), (.038, hj.y - .040, .002), (.046, hj.y - .036, .002), (.046, hj.y - .026), (0, hj.y - .026)], 40), 'cast', b, xf=M((0, 0, hj.z), (-90, 0, 0)), mirror=True)
    with coarse(36, .85):
        r.add(P.drive(.047, .062, 5, 'cast', 'steel'), None, b, xf=M((hj.x, hj.y - .008, hj.z), (-90, 0, 0)))
    r.add(P.bellows(Vector((0, hj.y - .060, hj.z)), Vector((0, hj.y - .016, hj.z)), ('hips', 'thigh_L'), (.050, .050), 3, .12, (.060, .060)))
    # belly line runs out in a long keeled scute between the legs
    g, _ = scale(aimed((.066, 0, hj.z + .066), (-.16, 0, -1), (1, 0, 0)), .158, .108, 'leaf', .0065, 58, .008, .22, 'scute')
    r.add(g, None, b)
    for s in (1,):                                    # flank blades that hold it
        g, _ = scale(aimed((.050, .052, hj.z + .074), (-.10, .10, -1), (.80, .62, .1)), .122, .066, 'long', .0060, 34, .004, .16, 'armor2')
        r.add(g, None, b, mirror=True)
    # hip: a short scale above the drive; the round one over the joint belongs to the leg, so a torn hip lies open
    o = Vector((-.004, hj.y + .021, hj.z))
    g, q = scale(aimed(o + Vector((-.006, -.012, .112)), (-.02, .50, -1), (0, 1, .46)), .092, .146, 'round', .0070, 52, .006, .10)
    r.lofts['hip'] = q
    r.add(g, None, b, mirror=True)
    g, _ = scale(aimed(o + Vector((-.064, -.030, .080)), (-.42, .40, -1), (-.62, .78, .2)), .096, .092, 'leaf', .0060, 46, .005, .14, 'armor3')
    r.add(g, None, b, mirror=True)
    r.add(P.lug(S.acts['waist'][0], Vector((-.030, .056, hj.z + .050)), .009, .008), None, b, mirror=True)
    # sacrum: casting that turns the spine into the tail
    t0 = S.head('x_tail_01')
    r.add(body(Loft([sec(0, .042, .050), sec(.030, .048, .052), sec(.070, .036, .040)], aimed_z((-.040, 0, hj.z + .040), t0 - Vector((-.040, 0, hj.z + .040)))), bevel=.004), 'cast', b)
    g, _ = scale(aimed((-.050, 0, hj.z + .106), (-1, 0, -.66), (-.5, 0, 1)), .128, .108, 'leaf', .0065, 62, .008, .10)
    r.add(g, None, b)


def aimed_z(o, z, x=(0, 0, 1)):
    return look(Vector(o), Vector(z), x)


def tail(r, S):
    R = [.045, .042, .038, .034, .030, .026, .022, .017]
    for i, q in enumerate(R):
        b, F, L = f'x_tail_{i + 1:02d}', S.frame(f'x_tail_{i + 1:02d}'), S.length(f'x_tail_{i + 1:02d}')        # X up, Z along the tail
        prev = 'hips' if i == 0 else f'x_tail_{i:02d}'
        last = i == len(R) - 1
        up = F @ Matrix(((0, 0, 1, 0), (0, 1, 0, 0), (-1, 0, 0, 0), (0, 0, 0, 1)))
        # joint: boot between two flanges, then the link itself
        p0, p1 = F @ Vector((0, 0, -.020)), F @ Vector((0, 0, .022))
        r.add(P.bellows(p0, p1, (prev, b), (q * .74, q * .74), 3, .16, front=(0, 0, 1)))
        with coarse(34, .9):
            r.add(lathe([(0, .012), (q * .86, .012, .002), (q * .92, .020, .002), (q * .92, .030, .002), (q * .60, .042, .004), (q * .52, L * .62, .004), (q * .78, L - .036, .003), (q * .82, L - .026, .002), (q * .82, L - .014, .002), (0, L - .014)], 30), 'dark' if i % 2 else 'frame', b, xf=F)
        if last:
            break
        # back scale lies over the next link, belly scute below, a lit gap between them
        W = q * 2 * 1.22
        g, _ = scale(F @ Matrix(((0, 0, 1, q * .98), (0, -1, 0, 0), (1, 0, 0, .004), (0, 0, 0, 1))), L * 1.24, W * 1.02, 'leaf', .0055, 78, .0050 + q * .10, .10 - .10 * q / .045, 'armor', kw=.20)
        r.add(g, None, b)
        g, _ = scale(F @ Matrix(((0, 0, -1, -q * .92), (0, 1, 0, 0), (1, 0, 0, .008), (0, 0, 0, 1))), L * .98, W * .84, 'belly', .0050, 66, 0, .05, 'scute')
        r.add(g, None, b)
        for s in (1, -1):
            r.add(slab([(-L * .24, -.0030), (L * .24, -.0030), (L * .24, .0030), (-L * .24, .0030)], q * .40, .001), 'light' if i in (0, 1, 2, 3, 4) else 'dark', b,
                  xf=F @ M((-q * .10, s * q * .66, L * .42)) @ Matrix(((0, 1, 0, 0), (0, 0, 1, 0), (1, 0, 0, 0), (0, 0, 0, 1))))
        if i < 5:
            h = .036 - .005 * i
            p = [F @ Vector((q * 1.00, 0, L * .30)), F @ Vector((q * 1.05 + h * .75, 0, L * .52)), F @ Vector((q * 1.05 + h, 0, L * .82))]
            r.add(blade(p, [L * .34, L * .20, L * .02], [.0090, .0070, .0020], F.to_3x3() @ Vector((0, 1, 0)), 'dark'), None, b)
    # sting: injector with a lit vial between two rails
    b, F, L = 'x_tail_08', S.frame('x_tail_08'), S.length('x_tail_08')
    r.add(lathe([(0, L * .24), (.0090, L * .24, .001), (.0090, L * .62, .001), (0, L * .62)], 18), 'light', b, xf=F)
    for s in (1, -1):
        r.add(blade([F @ Vector((s * .013, 0, L * .12)), F @ Vector((s * .023, 0, L * .42)), F @ Vector((s * .012, 0, L * .76))], [.012, .013, .010], [.017, .020, .012], F.to_3x3() @ Vector((0, 1, 0)), 'armor2'), None, b)
    r.add(blade([F @ Vector((0, 0, L * .62)), F @ Vector((-.004, 0, L * .98)), F @ Vector((.010, 0, L * 1.34)), F @ Vector((.040, 0, L * 1.68))], [.034, .036, .020, .002], [.020, .016, .009, .002], F.to_3x3() @ Vector((0, 1, 0)), 'fang'), None, b)


def waist(r, S):
    h, s1, s2, s3 = (S.head(b) for b in ('hips', 'spine_01', 'spine_02', 'spine_03'))
    B = ('hips', 'spine_01', 'spine_02', 'spine_03')
    for a, b, p, q, w0, w1 in (('hips', 'spine_01', h + Vector((-.006, 0, .014)), s1 + Vector((-.006, 0, .026)), .050, .047), ('spine_01', 'spine_02', s1 + Vector((-.006, 0, .026)), s2 + Vector((-.006, 0, .030)), .047, .050),
                               ('spine_02', 'spine_03', s2 + Vector((-.006, 0, .030)), s3 + Vector((-.006, 0, .018)), .050, .060)):
        r.add(P.bellows(p, q, (a, b), (w0 * .86, w0), 4, .11, (w1 * .86, w1)))
    # vertebrae on the back
    zs = [(h.z + .030, 'hips', .030), (s1.z - .012, 'spine_01', .029), (s1.z + .044, 'spine_01', .029), (s2.z + .008, 'spine_02', .030), (s2.z + .064, 'spine_02', .032)]
    for i, (z, b, q) in enumerate(zs):
        with coarse(34, .9):
            r.add(vertebra(q * 1.10, .046, .054 + .003 * i, .40, proc=.030 + .003 * i), None, b, xf=M((-.056, 0, z), (0, 4, 0)))
    # belly: scutes like a snake's, each one over the next lower one
    top, low, n = s3.z + .034, s1.z - .006, 9
    for i in range(n):
        z = top + (low - top) * i / (n - 1)
        b = 'spine_03' if z > s3.z - .004 else 'spine_02' if z > s2.z - .004 else 'spine_01'
        w = .112 - .012 * i / (n - 1)
        x = .0665 - .003 * i / (n - 1)
        g, _ = scale(aimed((x, 0, z + .016), (.17, 0, -1), (1, 0, 0)), .053, w, 'belly', .0062, 50, .0045, .02, 'scute', groove=False, kw=.10, turn=52)
        r.add(g, None, b)
        # dark side scales tuck under the belly row and close the flank
        g, _ = scale(aimed((x - .0295, .0535, z + .010), (.10, .22, -1), (.62, 1, .1)), .058, .046, 'leaf', .0050, 38, .004, .04, 'armor2', kw=.16, turn=52)
        r.add(g, None, b, mirror=True)
        if i % 2 == 0:
            r.add(slab([(-.010, -.010), (.010, -.010), (.014, .010), (-.014, .010)], .034, .002), 'dark', b, xf=M((x - .022, 0, z - .008), (90, 0, 90)))
    # what bends the spine: a slim cylinder and a pulled cable on each side of the vertebrae
    r.add(P.piston(h + Vector((-.082, .040, .020)), s3 + Vector((-.094, .056, .050)), .0085, ('hips', 'spine_03'), .42), mirror=True, module='core')
    p = [h + Vector((-.070, .068, .024)), s1 + Vector((-.076, .066, .020)), s2 + Vector((-.080, .072, .020)), s3 + Vector((-.084, .082, .050))]
    r.add(hose(p, .0050, ('hips', 'spine_03'), 'braided'), mirror=True)
    # flank hoses and the tilt cylinders
    r.add(ram(S, 'waist', .0085, .128, .130))
    r.add(P.lug(S.acts['waist'][1], S.head('spine_03') + Vector((-.040, .070, .045)), .009, .008), None, 'spine_03', mirror=True)
    for y, x, k, m in ((.050, .020, .0085, 'corrugated'), (.056, -.004, .0070, 'braided')):
        p = [h + Vector((x, y, .010)), s1 + Vector((x * .8, y + .004, .010)), s2 + Vector((x * .8, y + .006, .020)), s3 + Vector((x, y + .012, .030))]
        r.add(hose(p, k, ('hips', 'spine_03'), m), mirror=True)


def chest(r, S):
    b, s3, sj = 'spine_03', S.head('spine_03'), S.head('upperarm_L')
    F = M((0, 0, s3.z))
    core = Loft([box8(.004, .104, .112, .5, .012, -.004), box8(.056, .146, .158, .55, .014, -.002, 0, .42), box8(.130, .172, .200, .62, .016, -.004, 0, .42), box8(.205, .164, .196, .60, .016, -.012, 0, .42),
                 box8(.262, .120, .150, .55, .014, -.022, 0, .45), box8(.292, .088, .104, .5, .012, -.026)], F, .02)
    r.add(body(core, bevel=.006), 'frame', b)
    # breast: a ship's bow. Two swept plates per side meet a keel of scutes; nothing round
    c = Loft([box8(.010, .134, .140, .66, .016, .002, 0, .42), box8(.060, .182, .196, .74, .018, .004, 0, .42), box8(.128, .216, .248, .80, .020, .004, 0, .42), box8(.196, .206, .256, .78, .020, -.006, 0, .42),
              box8(.250, .160, .212, .72, .018, -.018, 0, .42), box8(.300, .104, .140, .6, .014, -.030, 0, .45)], F, .022)
    r.lofts['c'] = c
    main = smooth([(.985, .070, 1), (.80, .055), (.60, .060), (.455, .072, 1), (.470, .170), (.520, .262), (.600, .330, 1), (.700, .315), (.86, .235), (.97, .150)], 2)
    with form(corner=1):
        r.add(plate(c, main, .0085, .007, .0032, groove=(.0085, .0030, .0017)), 'armor', b, mirror=True)
    r.add(P.bolts_on(c, [(.86, .105), (.60, .115), (.62, .270)], .0100, h=.0155), None, b, mirror=True)
    h_ = [(.700, .215), (.700, .285), (.800, .268), (.830, .215)]
    r.add(plate(c, [(u, v, .004) for u, v in h_], .0026, .0150, .0010), 'armor2', b, mirror=True)
    r.add(P.bolts_on(c, [(.715, .228), (.715, .272), (.812, .222)], .0070, h=.0180), None, b, mirror=True)
    r.add(slot(c, .73, .150, .050, .0060, .0157), None, b, mirror=True)
    # ribs: three blades per side, swept down to the keel, light behind the gaps
    for i, (u, w) in enumerate(((.375, .100), (.250, .092), (.130, .080))):
        o = smooth([(u - .060, .078, 1), (u + .020, .092), (u + .075, .190), (u + .110, .330), (u + .085, .400, 1), (u + .020, .330), (u - .035, .200)], 2)
        r.add(plate(c, o, .0070, .0055 - .0012 * i, .0026, groove=(.0060, .0022, .0012)), 'armor2' if i % 2 else 'armor', b, mirror=True)
        q = [(u + .050, .115), (u + .108, .215), (u + .140, .330)]
        r.add(ribbon(c, q, .0052, .0020), 'light', b, mirror=True)
    # keel scutes go on up to the throat
    for i, (z, w, L) in enumerate(((.062, .126, .086), (.118, .108, .088), (.176, .092, .088), (.232, .078, .084))):
        x = float(c.point(np.interp(z, [.010, .300], [0, 1]), 0.0, .010)[0])
        dx = float(c.point(np.interp(z + .03, [.010, .300], [0, 1]), 0.0)[0] - c.point(np.interp(z - .03, [.010, .300], [0, 1]), 0.0)[0]) / .06
        g, _ = scale(aimed((x + .004, 0, s3.z + z + .026), (-dx + .10, 0, -1), (1, 0, 0)), L, w, 'shield', .0065, 52, .007, 0, 'scute', groove=(.0065, .0024, .0013), kw=.13)
        r.add(g, None, b)
    # back: shoulder blades, spine row, venom tanks
    for i, (y, z, L, w, m, o) in enumerate(((.034, .286, .196, .118, 'armor', .012), (.066, .205, .176, .104, 'armor2', .002), (.050, .120, .140, .086, 'armor', -.006))):
        x = float(c.point(np.interp(z - .05, [.010, .300], [0, 1]), .5)[0])
        g, _ = scale(aimed((x - .004 - o, y, s3.z + z), (-.08 if i else -.24, .50, -1), (-1, .50, .1)), L, w, 'leaf', .0065, 36, .006, .16, m)
        r.add(g, None, b, mirror=True)
    for i, z in enumerate((.026, .078, .130, .182, .234)):
        x = float(c.point(np.interp(z, [.010, .300], [0, 1]), .5)[0])
        with coarse(34, .9):
            r.add(vertebra(.027, .044, .060 + .006 * math.sin(i * .8), .42 - .10 * i, wings=False), None, b, xf=M((x - .004, 0, s3.z + z), (0, -3 * i, 0)))
    # venom tanks under the shoulder blades, one line each to the arm
    for z0, z1 in ((.050, .205),):
        p, q = Vector((-.118, .034, s3.z + z0)), Vector((-.128, .060, s3.z + z1))
        X = look(p, q - p)
        L = (q - p).length
        r.add(lathe([(0, -.006), (.0140, -.006, .002), (.0150, .010, .002), (.0125, .014), (.0125, L - .014), (.0150, L - .010, .002), (.0140, L + .006, .002), (0, L + .006)], 24), 'steel', b, xf=X, mirror=True)
        r.add(lathe([(.0110, .016), (.0132, .016), (.0132, L - .016), (.0110, L - .016)], 20), 'light', b, xf=X, mirror=True)
        a = q + Vector((-.002, .004, .010))
        e = Vector((-.046, sj.y - .082, sj.z + .016))
        r.add(P.cable([a, a + Vector((-.012, .012, .030)), e + Vector((-.030, -.024, .022)), e], .0068, 'braided'), None, b, mirror=True)


def ribbon(S, uv, w, h, t=.0016):
    """Thin raised strip along (u, v) points of a loft: light guides."""
    U = curve([(a, b, 0) for a, b in uv], 6 if Q.radial < 1 else 24)[:, :2]
    P0 = np.array(S.point(U[:, 0], U[:, 1], h))
    N_ = np.array(S.normal(U[:, 0], U[:, 1]))
    T = np.gradient(P0, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    B = np.cross(N_, T)
    k = np.sin(np.linspace(.12, math.pi - .12, len(U)))[:, None] ** .6 * w / 2
    V = np.stack([P0 - B * k, P0 - B * k * .7 + N_ * t, P0 + B * k * .7 + N_ * t, P0 + B * k], 1).reshape(-1, 3)
    n = len(U)
    g = Geo(V, [(i * 4 + j, i * 4 + j + 1, i * 4 + j + 5, i * 4 + j + 4) for i in range(n - 1) for j in range(3)])
    f = g.f[1]
    if np.dot(np.cross(V[f[1]] - V[f[0]], V[f[3]] - V[f[0]]), N_[0]) < 0:
        g.f = [q[::-1] for q in g.f]
    return g


def neck(r, S):
    """A snake has no neck: the body runs on into the head. Thick boot, broad throat scutes."""
    n, h, s3 = S.head('neck'), S.head('head'), S.head('spine_03')
    a, m = Vector((-.030, 0, s3.z + .272)), Vector((-.020, 0, n.z + .038))
    e = h + Vector((-.024, 0, .006))
    r.add(P.bellows(a, m, ('spine_03', 'neck'), (.050, .054), 3, .12, (.048, .052)))
    r.add(P.bellows(m, e, ('neck', 'head'), (.048, .052), 4, .12, (.050, .056)), module='core')
    r.add(P.bellows(e + Vector((-.001, 0, -.006)), h + Vector((-.016, 0, .080)), ('head', 'head'), (.047, .053), 4, .10, (.048, .058)), module='head')
    with coarse(34, .9):
        r.add(lathe([(.034, -.008), (.056, -.008, .002), (.058, 0, .002), (.056, .008, .002), (.034, .008)], 36), 'steel', 'neck', xf=aimed_z(m, e - m, (1, 0, 0)))
    # throat: ten narrow scutes, pointed at the lower edge, each over the next one; they narrow towards the chin
    zt, cx = h.z - .010, -.018
    for i in range(10):
        k = i / 9
        z = zt - .0195 * i
        g, _ = scale(aimed((cx + .061 + .005 * k * k, 0, z + .020), (.17, 0, -1), (1, 0, 0)), .046, .070 + .054 * k ** .8, 'throat', .0055, 52, .0050, .02, 'scute', groove=False, kw=.14, turn=52)
        r.add(g, None, 'neck' if z > n.z - .004 else 'spine_03')
    # scales around the sides of the neck, back to the hinges of the hood
    for row in range(8):
        z = zt + .004 - .0255 * row
        for c, (a, w) in enumerate(((52, .040), (88, .046), (124, .044))):
            zz, q = z - .0125 * (c % 2), math.radians(a)
            if c == 2 and row < 1:
                continue
            R_ = .0615 + .008 * row / 7
            d = Vector((math.cos(q), math.sin(q), 0))
            g, _ = scale(aimed(Vector((cx, 0, zz + .020)) + d * R_, d * .16 - Vector((0, 0, 1)), d), .047, w * (1 + .16 * row / 7), 'leaf', .0045, 36, .003, .04, 'armor2' if (row + c) % 3 else 'armor3', kw=.18, turn=52)
            r.add(g, None, 'neck' if zz > n.z - .004 else 'spine_03', mirror=True)
    # collar: thick elastomer lip that closes the chest around the neck
    with coarse(34, 1.1):
        r.add(lathe([(.050, -.030), (.074, -.030, .003), (.085, -.012, .006), (.083, .004, .006), (.072, .012, .004), (.056, .010)], 40), 'rubber', 'spine_03', xf=aimed_z((-.014, 0, s3.z + .276), (.10, 0, 1), (1, 0, 0)))
    p, q = Vector((-.020, .080, s3.z + .272)), h + Vector((-.010, .070, .030))
    r.add(P.piston(p, q, .0070, ('spine_03', 'head'), .5), mirror=True, module='core')


def hood(r, S):
    f = Fan(S.head('neck').z + .112)
    n = 'neck'
    lo = Q.radial < 1
    # hinge column behind the neck: knuckles on one pin, carried by three arms
    top = Vector((Fan.AX, 0, f.z))
    for z, x in ((-.092, .056), (-.022, .058), (.046, .072)):
        r.add(bracket([(0, -.036, .006), (x, -.030, .010), (x + .012, 0, .012), (x, .030, .010), (0, .036, .006), (-.012, .024, .006), (-.012, -.024, .006)], .012, .002), 'frame', n, xf=M(top + Vector((0, 0, z))))
    r.add(lathe([(0, -.112), (.0085, -.112, .001), (.0085, .066, .001), (0, .066)], 16), 'steel', n, xf=M(top + Vector((0, Fan.AY, 0))), mirror=True)
    with coarse(34, .9):
        for z in (-.104, -.056, -.006):
            r.add(vertebra(.025, .042, .046, .20, wings=False), None, n, xf=M((-.122, 0, f.z + z), (0, -12, 0)))
    # crest: the keel over the crown where both halves meet, plate outside, dark rail inside
    m = lambda rho, h: Vector(f.point(90, rho, h)[0])
    rt = float(f.radius(90))
    r.add(blade([m(-.075, -.020), m(.0, -.026), m(rt * .5, -.020), m(rt * .86, -.012), m(rt + .016, .000)], [.030, .050, .060, .044, .004], [.012, .012, .010, .008, .002], (1, 0, 0), 'armor', edge=(.7, .7), flat=.16, n=8 if lo else None), None, n)
    r.add(blade([m(-.02, .010), m(rt * .5, .010), m(rt * .9, .008), m(rt + .004, .004)], [.018, .016, .012, .004], [.014, .012, .010, .004], (1, 0, 0), 'dark', edge=(.4, .4), n=5 if lo else None), None, n)
    B = ['x_hood_01_L', 'x_hood_02_L', 'x_hood_03_L']
    spans = [(n, B[0], 90.0, Fan.RIB[0]), (B[0], B[1], Fan.RIB[0], Fan.RIB[1]), (B[1], B[2], Fan.RIB[1], Fan.RIB[2]), (B[2], None, Fan.RIB[2], Fan.LOW)]       # the last strip hangs on the lowest rib alone, so the closed fan is narrow
    dip = lambda q: 1 - .022 * q                                                   # hardly a scallop: the outline is one smooth line
    for a, b, p0, p1 in spans:                                                     # membrane: a thin closed sheet with a hem, blown forward like a sail
        np_, nr = (5, 7) if lo else (34, 60)
        P1, R1 = np.linspace(p0, p1, np_), np.linspace(.08, 1, nr)
        s = np.linspace(0, 1, np_)
        rows = []
        for face in (1, -1):
            for i, ph in enumerate(P1):
                sag = math.sin(math.pi * s[i])
                rmax = f.radius(ph) * dip(sag)
                h = .007 * sag * R1 * (1.3 if b else .5) + face * (.0016 + .0014 * (R1 > .96))
                rows.append(f.point(np.full(nr, ph), R1 * rmax, h))
        V = np.concatenate(rows)
        id_ = lambda s_, i, j: (0 if s_ > 0 else np_ * nr) + i * nr + j
        F_ = [(id_(1, i, j), id_(1, i, j + 1), id_(1, i + 1, j + 1), id_(1, i + 1, j)) for i in range(np_ - 1) for j in range(nr - 1)]
        F_ += [(id_(-1, i, j), id_(-1, i + 1, j), id_(-1, i + 1, j + 1), id_(-1, i, j + 1)) for i in range(np_ - 1) for j in range(nr - 1)]
        F_ += [(id_(1, i, nr - 1), id_(-1, i, nr - 1), id_(-1, i + 1, nr - 1), id_(1, i + 1, nr - 1)) for i in range(np_ - 1)]
        g = Geo(V, F_)
        g.edge = np.tile(R1, np_ * 2)
        q = F_[0]
        if np.cross(V[q[1]] - V[q[0]], V[q[2]] - V[q[0]])[0] < 0:
            g.f = [x[::-1] for x in g.f]
        r.add(g, 'web', (Web(a, b, f, p0, p1) if b else a), module='core')
        # hem: a cord in the border keeps the sheet tight
        t_ = np.linspace(0, 1, 5 if lo else 40)
        ph = p0 + (p1 - p0) * t_
        c_ = f.point(ph, f.radius(ph) * dip(np.sin(np.pi * t_)), 0)
        r.add(sweep(c_, ngon(5 if lo else 16, .0046), caps=False), 'dark', (Web(a, b, f, p0, p1) if b else a), module='core')
    # skin between the neck and the root of the hood: no gap when the neck bends or the hood shuts
    nz, nc = (5, 4) if lo else (24, 16)
    Zs, t = np.linspace(.022, -.128, nz), np.linspace(0, 1, nc)
    A_ = lambda z: np.array([-.050, .046 + .010 * (z < -.06), f.z + z])
    rows = []
    for z in Zs:
        ph = float(np.interp(z, Fan.ZH[1], Fan.ZH[0]))
        e = f.point(ph, .078, .006)[0]
        a_ = A_(z)
        rows.append(a_ + (e - a_) * t[:, None] + np.array([-.004, -.010, 0]) * np.sin(np.pi * t)[:, None] + np.array([.0022, .0012, 0]) * (np.cos(t * 6 * np.pi) * .5)[:, None] * (0 if lo else 1))
    V = np.concatenate(rows)
    F_ = [(i * nc + j, i * nc + j + 1, (i + 1) * nc + j + 1, (i + 1) * nc + j) for i in range(nz - 1) for j in range(nc - 1)]
    if np.cross(V[F_[0][1]] - V[F_[0][0]], V[F_[0][2]] - V[F_[0][0]])[0] < 0:
        F_ = [q[::-1] for q in F_]
    r.add(Geo(V, F_), 'rubber', Flex(n, B[1], (-.050, .050, f.z), (-.085, .102, f.z)), module='core', mirror=True)
    for i, (bone, ph) in enumerate(zip(B, Fan.RIB)):
        rm = float(f.radius(ph))
        X = lambda rho, h=0.0, d=0.0: Vector(f.point(ph + d, rho, h)[0])
        side = (X(.2, 0, 1) - X(.2, 0, -1)).normalized()
        # rib: forged beam on the front with a light guide; its end grips the hem
        k = [.024, .10, .19, rm * .92, rm + .009]
        r.add(blade([X(k[0], .012), X(k[1], .016), X(k[2], .014), X(k[3], .010), X(k[4], .001)], [.024, .021, .017, .015, .008], [.026, .018, .014, .012, .009], side, 'armor2', edge=(.2, .2), flat=.5, n=7 if lo else None), None, bone)
        c = [X(q, .0270 - .0095 * (q / rm) ** 1.3) for q in np.linspace(.075, rm * .86, 5)]
        r.add(strip(c, .0066, side, .0040), 'light', bone)
        r.add(lathe([(0, -.014), (.0165, -.014, .002), (.0165, .014, .002), (0, .014)], 24), 'steel', bone, xf=M(f.point(ph, 0)[0]))
        # back: four rows of round scales on every rib, each over the next one outwards, on a hinge pin at the root
        for j, (r0, L, w) in enumerate(((.030, .34, .078), (.24, .34, .104), (.46, .32, .112), (.68, .29, .096))):
            o, e = X(rm * r0 + .010 * (j == 0), -.0165 + .0010 * j), X(rm * (r0 + L), -.0265)
            N_ = (e - o).cross(side)
            N_ = N_ if N_.x < 0 else -N_
            with coarse(42):
                g, _ = scale(aimed(o, e - o, N_), (e - o).length, w * (1.0, 1.0, .86)[i], 'round', .0055, 30, .003, -.02, ('armor', 'armor2', 'armor3')[(i + j) % 3], kw=.24, turn=52)
            r.add(g, None, bone)
            pin = o - (e - o).normalized() * .002 + N_.normalized() * .002
            r.add(lathe([(0, -.017), (.0042, -.017, .0008), (.0042, .017, .0008), (0, .017)], 8), 'steel', bone, xf=aimed_z(pin, side, N_))


def strip(pts, w, side, t):
    C = curve(pts, 5 if Q.radial < 1 else 16)
    s = np.array(side)
    T = np.gradient(C, axis=0)
    N_ = np.cross(T, s)
    N_ /= np.linalg.norm(N_, axis=1, keepdims=True)
    if N_[0][0] < 0:
        N_ = -N_
    k = np.clip(np.sin(np.linspace(.1, math.pi - .1, len(C))), 0, 1)[:, None] ** .4 * w / 2
    V = np.stack([C - s * k - N_ * t, C - s * k * .8 + N_ * t * .5, C + s * k * .8 + N_ * t * .5, C + s * k - N_ * t], 1).reshape(-1, 3)
    n = len(C)
    g = Geo(V, [(i * 4 + j, i * 4 + j + 1, i * 4 + j + 5, i * 4 + j + 4) for i in range(n - 1) for j in range(3)])
    f = g.f[1]
    if np.dot(np.cross(V[f[1]] - V[f[0]], V[f[3]] - V[f[0]]), N_[0]) < 0:
        g.f = [q[::-1] for q in g.f]
    return g


def head(r, S):
    with quality(Q.name, **HEAD) if Q.radial < 1 else quality(Q.name):
        _head(r, S)


def _head(r, S):
    b, o = 'head', S.head('head')
    H = Matrix(((0, 0, 1, o.x), (0, -1, 0, 0), (1, 0, 0, o.z), (0, 0, 0, 1)))                   # X up, Y right, Z forward
    # inner skull: a flat arrowhead, widest at the jaw muscles, blunt nose
    Z0, Z1 = -.070, .240
    sk = Loft([box8(Z0, .058, .104, .5, .010, .122), box8(-.034, .090, .164, .50, .016, .118), box8(.026, .106, .190, .50, .018, .115), box8(.092, .098, .160, .52, .016, .110), box8(.158, .078, .118, .52, .014, .102),
               box8(.212, .056, .086, .5, .012, .094), box8(Z1 - .008, .042, .070, .5, .012, .091), box8(Z1, .022, .044, .5, .009, .089)], H, .016)
    r.lofts['sk'] = sk
    r.add(body(sk, bevel=.005), 'polymer', b)
    at = lambda z: (z - Z0) / (Z1 - Z0)
    # head shields as on a cobra: nose cap, crown, a pair behind it
    half = [(at(.158), .072), (at(.118), .082), (at(.070), .112), (at(.020), .150), (at(-.010), .118)]
    crown = smooth([(at(.196), .0, 1)] + half + [(at(-.036), .0, 1)] + [(u, -v) for u, v in half[::-1]], 3)
    r.add(plate(sk, crown, .0085, .0050, .0032, groove=(.0080, .0028, .0016)), 'armor', b)
    inner = [(at(.130), .026), (at(.080), .040), (at(.030), .054)]
    r.add(plate(sk, smooth([(at(.170), .0, 1)] + inner + [(at(.004), .0, 1)] + [(u, -v) for u, v in inner[::-1]], 3), .0052, .0130, .0024), 'armor2', b)
    nose = [(at(.176), .060), (at(.190), .120), (at(.200), .205, 1), (at(.226), .215, 1), (at(.236), .120)]
    r.add(plate(sk, smooth([(at(.206), .0)] + nose + [(at(.238), .0)] + [(u, -v, *k) for u, v, *k in nose[::-1]], 2), .0070, .0045, .0028, groove=(.0052, .0020, .0012)), 'armor', b)
    par = smooth([(at(-.044), .012, 1), (at(-.018), .118), (at(.014), .165, 1), (at(-.010), .205), (at(-.050), .190), (at(-.066), .085)], 3)
    r.add(plate(sk, pair(par), .0075, .0035, .0028, groove=(.0066, .0024, .0014)), 'armor2', b, mirror=True)
    # brow: one long blade from the temple to the nose, it cuts the eye off at the top
    brow = smooth([(at(.018), -.172, 1), (at(.066), -.128), (at(.118), -.100), (at(.172), -.090), (at(.206), -.142, 1), (at(.166), -.170), (at(.118), -.189), (at(.062), -.212)], 3)
    r.add(plate(sk, brow, .0125, .0072, .0042), 'armor', b, mirror=True)
    # cheek flares over the jaw hinge
    cheek = smooth([(at(-.058), -.215, 1), (at(-.010), -.215), (at(.040), -.225), (at(.072), -.262, 1), (at(.050), -.325), (at(.006), -.350), (at(-.044), -.320)], 3)
    r.add(plate(sk, cheek, .0085, .0060, .0032, groove=(.0072, .0026, .0015)), 'armor', b, mirror=True)
    r.add(P.bolts_on(sk, [(at(-.024), -.262), (at(.034), -.284)], .0080, h=.0150), None, b, mirror=True)
    # lip: a straight lower edge makes the long mouth
    lip = smooth([(at(.074), -.290, 1), (at(.112), -.268), (at(.160), -.240), (at(.194), -.235, 1), (at(.206), -.330, 1), (at(.150), -.352), (at(.084), -.358, 1)], 3)
    r.add(plate(sk, lip, .0070, .0040, .0026, groove=(.0055, .0020, .0012)), 'armor2', b, mirror=True)
    # loreal: closes the flank of the snout between brow and lip
    lore = smooth([(at(.146), -.214, 1), (at(.176), -.192), (at(.214), -.166, 1), (at(.232), -.190), (at(.228), -.232, 1), (at(.190), -.226), (at(.150), -.252, 1)], 3)
    r.add(plate(sk, lore, .0065, .0030, .0026, groove=(.0052, .0020, .0012)), 'armor', b, mirror=True)
    # lower lid
    lid = smooth([(at(.074), -.236, 1), (at(.112), -.259), (at(.148), -.241, 1), (at(.144), -.266), (at(.108), -.279), (at(.074), -.267)], 3)
    r.add(plate(sk, lid, .0090, .0060, .0030), 'armor2', b, mirror=True)
    # eye: lens in a slanted socket, turned out and forward
    e = Vector(sk.point(at(.116), -.208, -.002))
    d = Vector((.62, .77, .10)).normalized()
    E = look(e, d, (.42, .0, 1))
    R0 = .0215
    r.add(lathe([(0, -.020), (R0 * 1.30, -.020), (R0 * 1.30, .001, .001), (R0 * 1.18, .0055, .001), (R0 * 1.05, .0055, .001), (R0 * .98, -.0010), (0, -.0015)], 40), 'dark', b, xf=E, mirror=True)
    ball = geo.lathe([(R0 * .99 * math.cos(q), -.0010 + .0070 * math.sin(q)) for q in np.linspace(0, math.pi / 2, 5 if Q.radial < 1 else 12)], 28, False)
    r.add(glow.optic(ball, R0), 'light', b, xf=E, mirror=True)
    r.add(lathe([(R0 * 1.02, .0045), (R0 * .75, .0100, .004), (R0 * .4, .0120, .004), (0, .0127)], 28), 'glass', b, xf=E, mirror=True)
    # heat pit in the lip
    r.add(lathe([(.0080, .0), (.0080, .0020, .0006), (.0056, .0024, .0006), (.0050, -.004), (0, -.0045)], 24), 'steel', b, xf=sk.frame(at(.176), -.286, .0098), mirror=True)
    # rostral shield: closes the muzzle, a seam down the middle, a heat pit slit on each side
    ro = Loft([box8(.186, .060, .092, .5, .010, .0955), box8(.214, .055, .087, .5, .012, .0930), box8(.238, .044, .070, .5, .013, .0905), box8(.253, .026, .044, .5, .010, .0885)], H, .012)
    r.add(body(ro, bevel=.005), 'armor', b)
    for v0, v1 in ((-.115, -.250),):
        A_, B_, C_ = (Vector(ro.point(u, v, -.0012)) for u, v in ((.55, v0 - .01), (.74, (v0 + v1) / 2), (.66, v1)))
        r.add(blade([A_, B_, C_], [.0055, .0085, .0020], [.0050, .0060, .0020], Vector(ro.normal(.7, (v0 + v1) / 2)), 'black', edge=(.4, .4), n=4 if Q.radial < 1 else None), None, b, mirror=True)
    r.add(blade([Vector(ro.point(.10, .0, .0006)), Vector(ro.point(.60, .0, .0010)), Vector(ro.point(.97, .0, .0004))], [.010, .012, .004], [.006, .007, .004], (0, 0, 1), 'armor2', edge=(.3, .3), n=4 if Q.radial < 1 else None), None, b)
    # jaw hinge
    r.add(P.hub(.021, .012, 6, 'steel', 'dark'), None, b, xf=M(H @ Vector((.060, -.086, .000)), (-90, 0, 0)), mirror=True)
    # upper fangs outside the lower jaw
    q = [H @ Vector((.078, -.036, .194)), H @ Vector((.056, -.040, .203)), H @ Vector((.028, -.040, .199)), H @ Vector((.000, -.036, .182))]
    r.add(blade(q, [.018, .015, .0105, .0015], [.0125, .0100, .0068, .0015], (0, 1, 0), 'fang', edge=(.5, .5), n=7 if Q.radial < 1 else None), None, b, mirror=True)
    r.add(sleeve(sk, .015, .13, .006, .001, .002), 'dark', b)
    # ------------------------------------------------- lower jaw: two rails and a chin
    j = 'jaw'
    J0, J1 = -.004, .226
    jw = Loft([box8(J0, .034, .126, .5, .009, .036), box8(.070, .030, .118, .5, .009, .037), box8(.140, .022, .084, .5, .008, .042), box8(.196, .016, .056, .5, .006, .046), box8(J1, .010, .034, .5, .004, .048)], H, .012)
    r.add(body(jw, bevel=.004), 'black', j)
    at2 = lambda z: (z - J0) / (J1 - J0)
    # one tapered plate per side; its upper edge runs under the lip, both meet at the chin
    side = smooth([(at2(.002), -.150, 1), (at2(.090), -.160), (at2(.170), -.150), (at2(.224), -.110, 1), (at2(.224), -.385, 1), (at2(.170), -.375), (at2(.100), -.365), (at2(.022), -.345)], 3)
    r.add(plate(jw, side, .0060, .0016, .0024, groove=(.0052, .0020, .0012)), 'armor', j, mirror=True)
    chin = Loft([box8(.204, .020, .060, .5, .006, .0445), box8(.226, .017, .050, .5, .007, .0460), box8(.240, .008, .026, .5, .004, .0480)], H, .012)
    r.add(body(chin, bevel=.003), 'armor2', j)
    for z, y, l in ((.214, .014, .016), (.196, .024, .024), (.172, .031, .015), (.148, .037, .013)):              # lower teeth in the dark
        r.add(blade([H @ Vector((.050, -y, z)), H @ Vector((.056 + l * .5, -y * 1.02, z + .002)), H @ Vector((.056 + l, -y, z - .002))], [.0085, .0062, .0010], [.0070, .0050, .0010], (0, 1, 0), 'fang', edge=(.5, .5), n=3 if Q.radial < 1 else None), None, j, mirror=True)
    for z, w, L in ((.212, .046, .066), (.160, .066, .072), (.104, .086, .078)):
        x = float(jw.point(at2(z), .5, .006)[2])
        g, _ = scale(aimed((o.x + z + .010, 0, x - .001), (-1, 0, -.10), (0, 0, -1)), L, w, 'throat', .0050, 40, .004, 0, 'scute', groove=False, kw=.14)
        r.add(g, None, j)


def trunk(r, S):
    pelvis(r, S), tail(r, S), waist(r, S), chest(r, S), neck(r, S), hood(r, S), head(r, S)
