"""FROST's arm: a square cold box on the shoulder with a red handwheel and an ice ridge, an upper arm in
a laced jacket, a square forearm framed in aluminium with the frosted slate he writes on, a square fist."""
from forms import *

TILT = 16.0                                              # rest pose holds the arms 32 deg out; the box is square when they hang
WHEEL = Vector((.052, .164, .030))                       # middle of the shoulder wheel in the box frame


def box_frame(S):
    return M(S.head('upperarm_L'), (TILT, 0, 0))


def shoulder(r, S):
    b, m = 'pauldron_L', 'pauldron_L'
    F = box_frame(S)
    yc = .046
    B = Loft([box8(-.118, .262, .180, .17, .030, 0, yc), box8(-.096, .286, .200, .16, .034, 0, yc), box8(.092, .286, .200, .16, .034, 0, yc), box8(.122, .262, .176, .17, .030, 0, yc)], F, .012)
    r.lofts['B'] = B
    # in this loft v: 0 front, .25 outside, .5 back, .75 towards the neck
    def U(z):
        return ul(B, F, z)
    va, vb, vc_, vd = (vat(B, .5, v, d) for v, d in ((.125, -.024), (.125, .024), (.375, -.024), (.375, .024)))
    with form(corner=2):
        for a, c in ((va, vb), (vc_, vd)):
            put(r, plate(B, rect(U(-.108), U(.108), a, c, .005), .0145, .000, .0040), 'alu', b, m)
        put(r, plate(B, rect(U(-.108), U(.108), -.150, va, .006, .0), .0115, .000, .0030, .0020, groove=(.011, .0030, .0016)), 'enamel', b, m)
        put(r, plate(B, rect(U(-.108), U(.108), vb, vc_, .006), .0115, .000, .0030, .0020, groove=(.011, .0030, .0016)), 'enamel', b, m)
        put(r, plate(B, rect(U(-.108), U(.108), vd, .650, .006), .0115, .000, .0030, .0020, groove=(.011, .0030, .0016)), 'enamel', b, m)
        put(r, jacket(B, U(-.070), U(.100), .665, .835, 2, 2, .010, .0, .005), None, b, m)
        # rails round top and bottom
        put(r, sleeve(B, U(.100), U(.117), .0165, .0, .0040), 'alu', b, m)
        put(r, sleeve(B, U(-.117), U(-.099), .0165, .0, .0040), 'alu', b, m)
    put(r, bolts(B, [(U(-.080), .5 * (va + vb)), (U(.080), .5 * (va + vb)), (U(-.080), .5 * (vc_ + vd)), (U(.080), .5 * (vc_ + vd))], .013, .0145, leak=False), None, b, m)
    # roof: enamel lid, bolted, with the cold plate at its rear
    put(r, bracket([(x + 0, y + yc, q) for x, y, q in octa(.258, .172, .026, .014)], .014, .0044), 'enamel', b, m, xf=F @ M((0, 0, .121)))
    put(r, P.around(bolt(.012, leak=False), 1, 0), None, b, m, xf=F @ M((.104, yc + .058, .128)))
    put(r, P.around(bolt(.012, leak=False), 1, 0), None, b, m, xf=F @ M((.104, yc - .058, .128)))
    # closed from below: liner, bolted ring round the rubber boot of the arm
    ang = np.radians(np.linspace(222, -42, 9 if Q.radial < 1 else 40))
    arc = [(.098 * math.cos(a), .098 * math.sin(a), .001) for a in ang]
    yi, yo, xo = yc - .092, yc + .094, .134
    put(r, bracket([(-xo, yi, .003), *arc, (xo, yi, .003), (xo, yo, .003), (-xo, yo, .003)], .010, .002), 'navy', b, m, xf=F @ M((0, 0, -.064)))
    put(r, bracket([(.096 * math.cos(a), .096 * math.sin(a), .001) for a in ang] + [(.113 * math.cos(a), .113 * math.sin(a), .001) for a in ang[::-1]], .010, .0022), 'alu', b, m, xf=F @ M((0, 0, -.073)))
    W_ = Hull([(-.112, quad(-xo, xo, yi, yo)), (-.060, quad(-xo, xo, yi, yo))], F)
    g_ = W_.core(0, 'navy').items[0][0]
    put(r, Group([(Geo(g_.v, [f[::-1] for f in g_.f[:4]], smooth=False), 'navy', None)]), None, b, m)
    I = Hull([(-.060, quad(-xo, xo, yi, yo)), (.114, quad(-xo + .008, xo - .008, yi + .006, yo - .006))], F)
    put(r, I.core(0, 'black'), None, b, m)
    # expansion valve on the outside: cast body, red wheel, and the crust that comes with it
    w = F @ WHEEL
    X = look(w, F.to_3x3() @ Vector((0, 1, 0)), F.to_3x3() @ Vector((0, 0, 1)))
    f0 = F @ Vector((WHEEL.x, yc + .100, WHEEL.z))
    put(r, bracket(octa(.074, .074, .016, .005), .014, .0032), 'cast', b, m, xf=X @ M((0, 0, -.008)))
    put(r, lathe([(0, -.012), (.026, -.012, .003), (.026, .014, .004), (.0165, .020, .003), (.0165, .034, .002), (.021, .035, .001), (.021, .043, .001), (0, .043)], 28), 'cast', b, m, xf=X)
    for i in range(4):
        put(r, bolt(.0105, leak=False), None, b, m, xf=X @ M(rot=(0, 0, 45 + 90 * i)) @ M((.037, 0, -.001)))
    r.add(wheel(.050, .0105, 5), None, 'x_valve_L', m, xf=X @ M((0, 0, .058)))
    _ = f0
    # the cold line arrives from the manifold on the roof, feeds the cold plate, runs over the rear outer edge to the valve
    import trunk as T_
    o, d = T_.COLD_OUT
    ci, cd = F @ Vector((-.052, -.018, .150)), F.to_3x3() @ Vector((0, -.45, 1))
    put(r, union(.0125), None, b, m, xf=look(ci, cd))
    up = lambda p, v, k: Vector(p) + Vector(v).normalized() * k
    r.add(coldhose([o, up(o, d, .034), (up(o, d, .062) + up(ci, cd, .056)) / 2 + Vector((0, 0, .010)), up(ci, cd, .034), ci], .0125, ('spine_03', b)), module=m)
    S.hoses = [dict(name='cold_' + s, r=.0125, bones=('spine_03', 'pauldron_' + s), **{'from': (o.x, o.y * q, o.z), 'to': (ci.x, ci.y * q, ci.z)}) for s, q in (('L', 1), ('R', -1))]      # check.py
    q0 = F @ Vector((WHEEL.x - .026, .150, WHEEL.z))
    put(r, pipe([q0, F @ Vector((.000, .163, .034)), F @ Vector((-.040, .165, .042)), F @ Vector((-.064, .165, .066)), F @ Vector((-.066, .163, .100)), F @ Vector((-.066, .148, .134)), F @ Vector((-.066, .110, .148))], .0110, 'pipe', 16, clamps=(.42,)), None, b, m)
    # cold plate: finned block on the lid, everything grows out of it
    cp = F @ M((-.058, yc + .006, .134))
    put(r, cold(Group([(bracket(octa(.150, .122, .012, .004), .018, .0030), 'alu', None)]), [(x, y, .01) for x in (-.05, 0, .05) for y in (-.04, .04)]), None, b, m, xf=cp)
    ridge(r, S, F, yc)


def ridge(r, S, F, yc):
    """Shoulder ice: one frozen mass on the cold plate. It leans away from the neck and to the rear, no joint is touched."""
    b = m = 'pauldron_L'
    f = lambda x, y, z: (x, yc + y, z)
    L_ = [Lump(f(-.010, .012, .140), (.040, .050, .022), 41), Lump(f(-.058, .006, .143), (.052, .056, .034), 42), Lump(f(-.106, .010, .138), (.036, .048, .026), 43)]
    rows = [((-.002, .020, .135), (-.10, .10, 1), .070, .034, .020), ((-.020, -.018, .135), (-.42, -.16, 1), .096, .038, .022), ((-.044, .034, .135), (-.62, .26, 1), .142, .046, .026), ((-.052, -.002, .135), (-.85, -.05, 1), .128, .040, .028),
            ((-.078, -.026, .135), (-1.25, -.24, 1), .120, .040, .022), ((-.086, .030, .132), (-1.6, .30, 1), .134, .040, .024), ((-.104, .004, .128), (-2.4, .02, 1), .094, .036, .022), ((-.070, .050, .130), (-.9, .85, 1), .078, .030, .018)]
    sh = [Shard(f(*o), a, L, w, t, (.2, 1, .1) if i % 3 else (1, .3, .2), 510 + i, 5 + i % 3, 2 + i % 3) for i, (o, a, L, w, t) in enumerate(rows)]
    put(r, mass(sh, L_, (f(-.055, .006, .128), f(-.150, .012, .235)), 1050, cut=[((0, 0, -1), -.126)], seed=51), None, b, m, xf=F)
    # melt water runs over the rear edge and freezes again below the rail
    for i, (y, L) in enumerate(((yc + .056, .030), (yc + .041, .058), (yc + .026, .024), (yc + .006, .076), (yc - .014, .038), (yc - .030, .052))):
        put(r, icicle(L, .0050 + L * .045, 300 + i), None, b, m, xf=F @ M((-.1545, y, .101)))


def upperarm(r, S):
    b, F, L = 'upperarm_L', S.frame('upperarm_L'), S.length('upperarm_L')
    r.add(lathe([(0, -.056), (.072, -.056, .004), (.078, -.038, .006), (.078, .038, .006), (.066, .052, .006), (0, .052)], 36), 'cast', b, xf=F @ J)
    pl = [(0, -.048), (.072, -.048), (.088, -.026, .010), (.092, -.004, .008), (.084, .010, .004), (.0905, .022, .006), (.080, .034, .004), (.0855, .045, .006), (.074, .056, .004), (.078, .064, .005), (.066, .074, .003), (0, .074)]
    r.add(lathe(pl, 30), 'rubber', b, xf=F)
    r.add(lathe([(.068, .062), (.082, .062, .002), (.082, .078, .002), (.068, .078)], 30), 'alu', b, xf=F)
    A = Loft([box8(L * .22, .104, .104, .30, .020), box8(L * .34, .128, .122, .28, .024, .004), box8(L * .60, .132, .124, .28, .024, .004), box8(L * .76, .108, .108, .30, .020)], F, .02)
    r.add(body(A, bevel=.004), 'cast', b)
    U = lambda d: ul(A, F, d)
    # laced jacket, open towards the ram behind it
    r.add(jacket(A, U(L * .245), U(L * .745), .60, 1.40, 3, 5, .013, .001, .0085), None, b)
    for d, v in ((L * .285, .76), (L * .70, .76)):
        r.add(band(A, U(d), .020, .0036, .0185, .59, 1.41, buckle=v), None, b)
    # the beam shows between the jacket's edges: cast ribs behind
    for d in (.34, .48, .62):
        r.add(slab([(-.004, -.030), (.004, -.030), (.004, .030), (-.004, .030)], .010, .0014), 'cast', b, xf=A.frame(U(L * d), .5, .003))
    r.add(ram(S, 'shoulder', .0190))
    r.add(P.lug(S.acts['shoulder'][1], F @ Vector((-.034, .004, L * .52)), .016, .013), None, b)
    # the cold line of the forearm comes out of the shoulder boot, clamped to the beam, and ends in the swivel on the elbow axle
    P_ = lambda x, y, d: F @ Vector((x, y, d))
    r.add(union(.0110), None, b, xf=look(P_(-.020, -.080, .088), F.to_3x3() @ Vector((0, 0, 1))))
    r.add(pipe([P_(-.020, -.080, .088), P_(-.020, -.082, L * .42), P_(-.020, -.084, L * .62), P_(-.013, -.092, L * .80), P_(-.004, -.097, L - .030)], .0105, 'pipe', 16, clamps=(.30, .66)), None, b)
    # elbow fork: this is what carries the forearm
    for q in (1, -1):
        r.add(bracket([(-.044, L * .70, .010), (.044, L * .70, .010), (.056, L * .92, .018), (.046, L + .038, .030), (0, L + .056, .030), (-.046, L + .038, .030), (-.056, L * .92, .018)], .018, .0038, [(0, L * .82, .011)]).xf(XZ), 'cast', b, xf=F @ M((0, q * .066, 0)))
        r.add(lathe([(0, 0), (.036, 0, .003), (.036, .010, .003), (.024, .014, .003), (.022, .011, .001), (0, .011)], 28), 'strike', b, xf=F @ M((0, q * .074, L)) @ M(rot=(-90 * q, 0, 0)))
        if q > 0:
            r.add(P.around(bolt(.0095, leak=False), 6, .0295), None, b, xf=F @ M((0, q * .084, L)) @ M(rot=(-90 * q, 0, 0)))
    # rotary union, coaxial with the elbow: the housing stays on the upper arm, its cap turns with the forearm
    r.add(cold(Group([(lathe([(0, .006), (.030, .006, .003), (.030, .024, .003), (0, .024)], 26), 'cast', None)]), [(0, 0, .02), (.02, 0, .02), (-.02, 0, .02)]), None, b, xf=F @ M((0, -.080, L)) @ M(rot=(90, 0, 0)))


def forearm(r, S):
    b, t, G, L = 'forearm_L', 'upperarm_L', S.frame('forearm_L'), S.length('forearm_L')
    F, LU = S.frame('upperarm_L'), S.length('upperarm_L')
    r.add(lathe([(0, -.055), (.054, -.055, .003), (.054, .055, .003), (0, .055)], 34), 'steel', b, xf=G @ J)
    r.add(ram(S, 'elbow', .0190))
    r.add(P.lug(S.acts['elbow'][0], F @ Vector((-.046, 0, LU * .34)), .018, .015), None, t)
    r.add(P.lug(S.acts['elbow'][1], G @ Vector((-.040, 0, L * .28)), .018, .015), None, b)
    # neck of the forearm, then the square block
    r.add(P.strut(S, b, .082, .092, (.08, .50), .88, 'cast'), None, b)
    B = Loft([box8(L * .20, .146, .150, .20, .022, .002), box8(L * .29, .186, .190, .15, .026, .004), box8(L * .84, .206, .208, .15, .026, .004), box8(L * .925, .172, .176, .20, .022, .003)], G, .012)
    r.lofts['F'] = B
    r.add(body(B, bevel=.005), 'dark', b)
    U = lambda d: ul(B, G, d)
    u0, u1 = U(L * .262), U(L * .885)
    g, e = boxed(B, u0, u1, {0: 'enamel', 1: None, 2: 'enamel', 3: None}, .0175, .0105, .001)
    r.add(g, None, b)
    # lateral side: the slate. A cold plate in a frame, always white with frost; he writes on it
    a, c = e[2][1], e[3][0]
    r.add(plate(B, rect(u0, u1, a, c, .004), .0125, .001, .0030, .0018, holes=[rect(U(L * .335), U(L * .815), vat(B, .5, a, .0135), vat(B, .5, c, -.0135), .005)]), 'enamel', b)
    sl = plate(B, rect(U(L * .325), U(L * .825), vat(B, .5, a, .0115), vat(B, .5, c, -.0115), .003), .0065, .001, .0010)
    q0, q1, nn = Vector(B.point(U(L * .42), .75, .0075)), Vector(B.point(U(L * .74), .75, .0075)), Vector(B.normal(U(L * .58), .75))
    S.slate = [list((q0 + q1) / 2), list((q1 - q0).normalized()), list(nn)]                      # centre, direction towards the hand, outwards: own.py writes on it
    n_ = 'index_03_L'
    S.fingertip = list(S.frame(n_) @ Vector((0, .010, S.length(n_) * .96)))
    pts = [B.point(U(L * q), .75 + v, .008) for q in (.36, .46, .57, .68, .79) for v in (-.045, 0, .045)]
    r.add(cold(Group([(sl, 'slate', None)]), pts), None, b)
    r.add(bolts(B, [(U(L * .298), .715), (U(L * .298), .785), (U(L * .852), .715), (U(L * .852), .785)], .0105, .0135, leak=False), None, b)
    # inside: white insulation, one strap
    a, c = e[0][1], e[1][0]
    r.add(jacket(B, u0, u1, a + .003, c - .003, 3, 2, .010, .0, .0065), None, b)
    # rails that close the block at both ends
    with form(corner=2):
        r.add(sleeve(B, U(L * .235), U(L * .272), .0125, .0, .0034), 'navy', b)
        r.add(sleeve(B, U(L * .872), U(L * .910), .0150, .0, .0040), 'alu', b)
    r.add(bolts(B, [(U(L * .891), v) for v in (.0, .25, .5, .75)], .0100, .0150, leak=False), None, b)
    # evaporator rail on the rear outer edge: feeds the slate, grows the ice
    F1 = lambda d, h, v=.625: Vector(B.point(U(d), v, h))
    p0, p1 = F1(L * .36, .012), F1(L * .86, .012)
    z = (p1 - p0).normalized()
    n = Vector(B.normal(U(L * .6), .625))
    X = look(p0, z, n)
    Lr = (p1 - p0).length
    r.add(bracket([(-.012, -.020, .004), (.012, -.017, .004), (.012, .017, .004), (-.012, .020, .004)], Lr, .0026), 'alu', b, xf=X @ M((.004, 0, Lr / 2)))
    r.add(cold(Group([(lathe([(0, -.012), (.0105, -.012, .001), (.0105, Lr + .012, .001), (0, Lr + .012)], 16), 'pipe', None)]), [(0, 0, Lr * q) for q in (.05, .25, .5, .75, .95)]), None, b, xf=X @ M((.019, 0, 0)))
    # swivel cap on the elbow axle and the last piece of the cold line: off the axle, round the corner, into the block
    a0 = G @ Vector((0, -.106, 0))
    out = G.to_3x3() @ Vector((0, -1, 0))
    r.add(cold(Group([(lathe([(0, 0), (.027, 0, .002), (.027, .011, .003), (.017, .015, .002), (.017, .018), (0, .018)], 24), 'steel', None)]), [(0, 0, .01), (.02, 0, 0), (-.02, 0, 0)]), None, b, xf=look(a0, out))
    e0, e1 = G @ Vector((-.052, -.094, L * .262)), G.to_3x3() @ Vector((-.15, -.30, -1))
    r.add(union(.0105), None, b, xf=look(e0, e1))
    r.add(pipe([a0 + out * .008 + G.to_3x3() @ Vector((-.006, 0, .018)), G @ Vector((-.016, -.115, .034)), G @ Vector((-.040, -.112, .052)), e0], .0105, 'pipe', 16), None, b)
    # the ice: shards laid back along the arm, one mass on the rail; it stops a hand's width before the elbow
    f = lambda x, y, q: (x, y, Lr * q)
    L_ = [Lump(f(.020, 0, .16), (.020, .026, .030), 71), Lump(f(.022, .002, .46), (.026, .030, .042), 72), Lump(f(.021, -.002, .78), (.023, .028, .036), 73)]
    rows = [((.012, .004, .20), (1, .10, -1.5), .072, .028, .016), ((.012, -.012, .34), (1, -.32, -1.2), .088, .030, .017), ((.012, .012, .46), (1, .30, -1.1), .118, .036, .020), ((.012, -.004, .62), (1, -.06, -1.0), .128, .036, .022),
            ((.012, .014, .74), (1, .42, -.7), .092, .030, .017), ((.012, -.014, .80), (1, -.40, -.75), .080, .028, .016), ((.012, .000, .93), (1, .05, -.35), .066, .028, .016)]
    sh = [Shard(f(*o), a, l, w, t, (0, 1, .2) if i % 2 else (.3, .4, 1), 610 + i, 5 + i % 3, 2 + i % 3) for i, (o, a, l, w, t) in enumerate(rows)]
    r.add(mass(sh, L_, (f(.010, 0, .55), f(.085, 0, .05)), 900, cut=[((-1, 0, 0), -.008)], seed=61), None, b, xf=X)
    # wrist: bare turntable and the rubber cuff
    r.add(lathe([(0, L * .90), (.074, L * .90, .003), (.074, L * .955, .003), (.066, L * .970), (.066, L + .008, .003), (0, L + .008)], 40), 'strike', b, xf=G)


def segment(L, r0, r1, bone, kind, w):
    """One square finger link: steel drum, dark core, aluminium block on the back with a clean edge."""
    g = Group()
    X = M(rot=(0, 90, 0))
    g.add(lathe([(0, -w * .47), (r0 * .92, -w * .47, .0015), (r0 * .98, -w * .40, .001), (r0 * .98, w * .40, .001), (r0 * .92, w * .47, .0015), (0, w * .47)], 18), 'steel', xf=X)
    tip = kind == 'tip'
    end = L if tip else L - r1 * .62
    a = w * .455
    bk0, bk1 = -r0 * 1.42, -r1 * (1.40 if not tip else 1.18)
    pl0, pl1 = r0 * .78, r1 * (.82 if not tip else .62)
    core = Hull([(r0 * .20, [(a * .84, pl0), (-a * .84, pl0), (-a * .84, bk0 * .8), (a * .84, bk0 * .8)]), (end, [(a * .84, pl1), (-a * .84, pl1), (-a * .84, bk1 * .8), (a * .84, bk1 * .8)])])
    g.add(core.core(0, 'dark'))
    # block on the back: chamfered bar
    zz = (r0 * .62, L - r1 * (.80 if not tip else -.06))
    Bk = Loft([box8(zz[0], abs(bk0) * 1.02, w * .93, .22, .0040, -bk0 * -.52, 0), box8((zz[0] + zz[1]) / 2, (abs(bk0) + abs(bk1)) * .54, w * .95, .20, .0044, (bk0 + bk1) * .26, 0), box8(zz[1], abs(bk1) * (1.0 if not tip else .86), w * (.93 if not tip else .84), .24 if not tip else .34, .0040, bk1 * .52, 0)],
              Matrix(((0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))) @ M(rot=(0, 0, 0)), .003)
    q = body(Bk, bevel=.0028)
    g.add(q, 'navy' if kind == 'mid' else 'strike')
    if Q.grooves:
        g.add(prism([(-a * .62, -.0016), (a * .62, -.0016), (a * .62, .0016), (-a * .62, .0016)], .0012, .0004), 'black', xf=M((0, (bk0 + bk1) * .52 - .0005, zz[0] + (zz[1] - zz[0]) * .16), (90, 0, 0)))
        if kind != 'tip':
            g.add(P.bolt(.0072, 'socket', washer=False), None, xf=M((0, (bk0 + bk1) * .52 - .0006, zz[0] + (zz[1] - zz[0]) * .58), (90, 0, 0)))
        for i in range(3):
            g.add(prism([(-a * .70, -.0022), (a * .70, -.0022), (a * .70, .0022), (-a * .70, .0022)], .0018, .0008), 'rubber', xf=M((0, (pl0 + pl1) * .5 + .0, zz[0] + (zz[1] - zz[0]) * (.28 + .24 * i)), (-90, 0, 0)))
    return Group([(a_, m, bone) for a_, m, _ in g.items])


def hand(r, S):
    b, F, p = 'hand_L', S.frame('hand_L'), S.p
    A, sp = p['palm'], p['finger_spread']
    rr = sp * .40
    c = -.012
    B = Loft([box8(-.006, .110, .078, .30, .012, 0, c), box8(A * .24, sp * 3.75, .078, .24, .014, .002, c), box8(A * .76, sp * 3.95, .074, .22, .014, .002, c), box8(A * .95, sp * 3.7, .050, .26, .012, .002, c)], F, .010)
    r.lofts['P'] = B
    r.add(body(B, bevel=.004), 'cast', b)
    U = lambda d: ul(B, F, d)
    # back of the hand (lateral, v .75): enamel plate in one piece, bolted, stamp field of bare metal at the knuckles
    with form(corner=2):
        r.add(plate(B, [(U(A * .06), .665, .006, .008), (U(A * .06), .835, .006, .008), (U(A * .20), .862, .008), (U(A * .74), .862, .006), (U(A * .74), .638, .006), (U(A * .20), .638, .008)], .012, .001, .0036, groove=(.009, .0028, .0015)), 'enamel', b)
    r.add(bolts(B, [(U(A * .14), .700), (U(A * .14), .800), (U(A * .66), .665), (U(A * .66), .835)], .0105, .013, leak=False), None, b)
    r.add(plate(B, rect(U(A * .10), U(A * .84), .150, .350, .006, .006), .006, -.001, .002, groove=(.007, .0026, .0014)), 'rubber', b)
    # knuckles: four square dies on a forged bar
    X0 = sp * 1.5
    r.add(bracket([(-.026, -sp * 2.0, .008), (.020, -sp * 2.0, .008), (.020, sp * 2.0, .008), (-.026, sp * 2.0, .008)], .030, .004), 'cast', b, xf=F @ M((.002, c - .028, A * .86)) @ Matrix(((0, 1, 0, 0), (0, 0, -1, 0), (1, 0, 0, 0), (0, 0, 0, 1))))
    for i in range(4):
        x = X0 - sp * i + .002
        k = (1, 1.03, .98, .90)[i]
        with form(crisp=1.0):
            r.add(bracket(octa(sp * .88 * k, .052 * k, .0085, .003), .030 * k, .0046), 'strike', b, xf=F @ M((x, c - .046, A * .885), (0, 0, 0)) @ Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1))) @ M((0, 0, .015 * k)))
    # inspection number stamped on the first die, on his right hand only: that is the one he shows. A decal of its own, because both hands share one texture
    Y = F @ M((X0 + .002, c - .046 - .0304, A * .885)) @ Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    r.decal(Group([(r._remirror(cutnumber('06', .014).xf(Y)), 'decalb', None)]), 'hand_R', module='arm_R', both=False)
    for i, f in enumerate(('index', 'middle', 'ring', 'pinky')):
        k = (1.0, 1.03, .98, .90)[i]
        w = sp * .92 * (.7 + .3 * k)
        for j in (1, 2, 3):
            n = f'{f}_{j:02d}_L'
            q = k * (1 - .05 * (j - 1))
            r.add(segment(S.length(n), rr * q, rr * q * .95, n, ('near', 'mid', 'tip')[j - 1], w * (1 - .025 * (j - 1))), xf=S.frame(n))
    o = S.head('thumb_01_L')
    r.add(lathe([(0, -.030), (.030, -.030, .003), (.030, -.004, .003), (.024, .004, .003), (0, .004)], 24), 'cast', b, xf=look(o, S.F['thumb_01_L']))
    for j in (1, 2, 3):
        n = f'thumb_{j:02d}_L'
        q = 1.14 - .06 * (j - 1)
        r.add(segment(S.length(n) * (1, 1, 1.20)[j - 1], rr * q, rr * q * .95, n, ('near', 'mid', 'tip')[j - 1], sp * (1.04, 1.02, .98)[j - 1]), xf=S.frame(n) @ M(rot=(0, 0, -90)))


class Ink:
    """Handwriting scraped into hoarfrost with a steel fingertip: strokes of uneven direction and pressure. Metres, x right, y up."""

    def __init__(self, seed):
        self.r, self.V, self.F = random.Random(seed), [], []

    def line(self, pts, w=.0021):
        p = [Vector((x, y, 0)) for x, y in pts]
        n = len(self.V)
        for i, q in enumerate(p):
            d = (p[min(i + 1, len(p) - 1)] - p[max(i - 1, 0)]).normalized()
            k = w * .5 * (self.r.uniform(.75, 1.2) if 0 < i < len(p) - 1 else (1.15 if i == 0 else .55))
            self.V += [(q.x - d.y * k, q.y + d.x * k), (q.x + d.y * k, q.y - d.x * k)]
        self.F += [(n + 2 * i, n + 2 * i + 1, n + 2 * i + 3, n + 2 * i + 2) for i in range(len(p) - 1)]

    def text(self, s, x, y, size, w=.0022, slant=.10):
        """x, y: lower left corner."""
        for ch in s:
            jy, js, k = self.r.uniform(-.05, .05) * size, self.r.uniform(.93, 1.08), slant + self.r.uniform(-.06, .06)
            for st in HAND.get(ch, ()):
                self.line([(x + (a * .60 + b * k) * size * js, y + jy + b * size * js) for a, b in st], w)
            x += size * (.34 if ch in ':. 1I' else .80) * self.r.uniform(.95, 1.05)
        return x

    def box(self, x, y, s, mark=None):
        self.line([(x, y), (x + s, y + .0004), (x + s * .98, y + s), (x, y + s * 1.02), (x, y)], .0014)
        if mark == 'tick':
            self.line([(x + s * .12, y + s * .55), (x + s * .42, y + s * .10), (x + s * 1.25, y + s * 1.35)], .0027)
        if mark == 'cross':
            self.line([(x - s * .10, y - s * .06), (x + s * 1.12, y + s * 1.10)], .0027), self.line([(x - s * .06, y + s * 1.12), (x + s * 1.10, y - s * .10)], .0027)

    def tally(self, x, y, n, h, w=.0024):
        for i in range(n):
            if i % 5 == 4:
                self.line([(x - h * .92, y + h * .12), (x - h * .02, y + h * .88)], w)
                x += h * .22
            else:
                self.line([(x + self.r.uniform(-.02, .02) * h, y), (x + self.r.uniform(-.02, .05) * h, y + h * self.r.uniform(.92, 1.06))], w)
                x += h * .24

    def word(self, x, y, L, h):
        """A name written fast: a wave with one tall letter."""
        n = max(5, int(L / (h * .42)))
        self.line([(x + L * i / n, y + (h * self.r.uniform(.55, .85) if i % 2 else h * self.r.uniform(0, .12)) + (h * .55 if i in (1, n // 2 | 1) else 0)) for i in range(n + 1)], .0017)

    def put(self, B, u, v, h, rot, mat='decalb'):
        return on_surface(B, u, v, self.V, self.F, h, rot, mat, split=0)


HAND = {'0': [[(.5, 1), (.08, .72), (.10, .25), (.5, 0), (.92, .28), (.90, .76), (.5, 1)]], '1': [[(.1, .72), (.45, 1), (.40, 0)]], '2': [[(.05, .78), (.45, 1), (.88, .74), (.05, 0), (.95, .04)]], '3': [[(.08, .92), (.80, .95), (.38, .56), (.88, .34), (.55, 0), (.05, .10)]],
        '4': [[(.60, 1), (.05, .36), (.95, .38)], [(.72, .66), (.64, 0)]], '6': [[(.80, .98), (.20, .55), (.14, .16), (.52, 0), (.88, .24), (.58, .50), (.16, .30)]], '7': [[(.05, .96), (.92, 1), (.38, 0)], [(.25, .50), (.80, .54)]], ':': [[(.25, .68), (.30, .56)], [(.22, .26), (.27, .13)]],
        'A': [[(0, 0), (.48, 1), (.96, 0)], [(.2, .36), (.80, .38)]], 'B': [[(.05, 0), (.05, 1), (.75, .82), (.10, .53), (.88, .26), (.05, 0)]], 'D': [[(.05, 0), (.05, 1), (.80, .72), (.82, .26), (.05, 0)]], 'E': [[(.9, .98), (.06, 1), (.05, 0), (.92, .04)], [(.08, .52), (.70, .54)]],
        'F': [[(.92, .98), (.06, 1), (.05, 0)], [(.08, .52), (.72, .55)]], 'G': [[(.90, .84), (.45, 1), (.05, .5), (.45, 0), (.90, .20), (.90, .46), (.55, .46)]], 'H': [[(.05, 1), (.05, 0)], [(.90, 1), (.90, 0)], [(.05, .5), (.90, .54)]], 'I': [[(.3, 1), (.26, 0)]],
        'L': [[(.08, 1), (.05, 0), (.85, .04)]], 'M': [[(0, 0), (.10, 1), (.48, .36), (.86, 1), (1, 0)]], 'N': [[(.05, 0), (.05, 1), (.88, .02), (.90, 1)]], 'O': [[(.5, 1), (.05, .62), (.18, .08), (.68, .02), (.95, .52), (.5, 1)]], 'R': [[(.05, 0), (.05, 1), (.82, .76), (.08, .46), (.90, 0)]],
        'S': [[(.88, .88), (.40, 1), (.10, .74), (.84, .32), (.52, 0), (.05, .12)]], 'T': [[(0, .98), (.98, 1)], [(.50, 1), (.46, 0)]], 'U': [[(.05, 1), (.10, .18), (.5, 0), (.86, .20), (.90, 1)]]}


def form_left():
    """His own page, written along the forearm towards the hand: the fighters he has seen tonight, and what he makes of them."""
    k = Ink(4)
    for y in (.0215, .0045, -.0125, -.0295):                                 # ruled by hand
        k.line([(-.066, y), (-.01, y + .0004), (.064, y - .0003)], .0009)
    k.text('23:47', -.064, .0265, .0155, .0025)
    k.text('N06', .018, .0265, .0135, .0022)
    for i, (y, m, L) in enumerate(((.0075, 'cross', .044), (-.0095, 'cross', .052), (-.0265, 'tick', .036), (-.0435, None, .024))):
        k.box(-.063, y - .0005, .0092, m)
        k.word(-.045, y, L, .0085)
        if m:
            k.tally(.024 if i != 1 else .028, y, (7, 4, 2)[i], .0100, .0019)
    return k


def form_right():
    """The page the other one is meant to read: upright when the arm hangs. Verdict stamped across it."""
    k = Ink(9)
    for y in (.0330, .0100, -.0130, -.0360):
        k.line([(-.050, y), (.0, y + .0004), (.050, y - .0002)], .0009)
    k.text('LATE', -.049, .0385, .0165, .0026)
    k.text('HANDS', -.049, .0148, .0125, .0021), k.box(.034, .0148, .0115, 'cross')
    k.text('FEET', -.049, -.0082, .0125, .0021), k.box(.034, -.0082, .0115, 'cross')
    k.text('HEAD', -.049, -.0312, .0125, .0021), k.box(.034, -.0312, .0115, None)
    k.tally(-.047, -.0575, 9, .0150, .0022)
    q = Ink(5)
    n = 18
    for R, w in ((.0265, .0030), (.0215, .0012)):
        q.line([(.022 + R * math.cos(TAU * i / n + .4), -.046 + R * .80 * math.sin(TAU * i / n + .4)) for i in range(n + 1)], w)
    q.text('NO', .0065, -.0535, .0170, .0040, .0)
    return k, q


def slate_marks(r, S):
    B, G, L = r.lofts['F'], S.frame('forearm_L'), S.length('forearm_L')
    h, u = .0077, ul(B, G, L * .575)
    r.decal(form_left().put(B, u, .75, h, SLATE_ROT[0]), 'forearm_L', module='arm_L', both=False)
    k, q = form_right()
    for g in (k.put(B, u, .75, h, SLATE_ROT[1]), q.put(B, u, .75, h + .0003, SLATE_ROT[1] + 11, 'red')):
        g = Group([(r._remirror(a), m, None) for a, m, _ in g.items])
        r.decal(g, 'forearm_R', module='arm_R', both=False)


SLATE_ROT = (90, 180)


def marks(r, S):
    slate_marks(r, S)
    B = r.lofts['B']
    F = box_frame(S)
    r.decal(stencil(B, ul(B, F, -.055), .255, '-196', .034, .0121), 'pauldron_L', both=True)


def arms(r, S):
    shoulder(r, S), upperarm(r, S), forearm(r, S), hand(r, S), marks(r, S)
