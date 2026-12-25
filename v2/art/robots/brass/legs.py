"""BRASS's leg (left side): short, bowed, round; stove-pipe greaves on heavy cast boots."""
from forms import *
from arms import drum


def thigh(r, S):
    b, F, L = 'thigh_L', S.frame('thigh_L'), S.length('thigh_L')
    C = F @ J
    r.add(lathe([(.0745, -.044), (.0850, -.044, .004), (.0900, -.034, .004), (.0900, .026, .004), (.0820, .040, .006), (.0745, .040), (.0745, -.044)], 48), 'iron', b, xf=C)
    r.add(lathe([(.0890, -.022), (.0940, -.020, .002), (.0940, .000, .002), (.0890, .002)], 48), 'brass', b, xf=C)
    r.add(lathe([(0, .034), (.066, .034), (.0860, .038, .003), (.0860, .0455, .003), (.0700, .0560, .008), (.0420, .0640, .006), (.0360, .0720, .004), (0, .0740)], 48), 'brass_hit', b, xf=C)
    r.add(domes(circle(C @ M((0, 0, .0470)), .0765, 10), .0110, 'bolt'), None, b)
    hb = Loft([sec(.050, .080, .040, 3, 0, .006), sec(.092, .070, .048, 3, 0, .003), sec(.140, .058, .054, 3), sec(.215, .052, .054, 3)], F, .016)
    r.add(body(hb, bevel=.005), 'cast', b)
    with coarse():
        r.add(P.strut(S, b, .092, .100, (.16, .90), .86, mat='cast'))
    D, u = drum(r, S, b, [(.26, .088, .080, .000, .004), (.38, .108, .099, .004, .000), (.54, .114, .105, .006, -.008), (.68, .103, .098, .006, -.013), (.765, .088, .086, .007, -.013)], 'jacket_leg', [(.293, .024), (.728, .026)], [], hoopmat='iron')
    r.lofts['t'] = D
    r.add(plate(D, rect(.20, .80, .20, .30, .004), .0050, .0085, .0018), 'iron', b)                    # butt strap inside
    for v in (.222, .278):
        r.add(domes(linerow(D, (.27, v), (.73, v), .0135), .0110), None, b)
    r.decal(stencil(D, u(.52), -.115, '09', .062, .0088, rot=180), b, both=True)
    # hand hole with a bridge clamp on the outside, as on every boiler
    X = D.frame(u(.55), .76, .0085)
    r.add(bracket([(.044 * math.cos(a), .031 * math.sin(a), 0) for a in np.arange(28 if Q.radial > .9 else 14) * TAU / (28 if Q.radial > .9 else 14)], .014, .003), 'iron', b, xf=X)
    r.add(bracket([(-.012, -.040, .005), (.012, -.040, .005), (.012, .040, .005), (-.012, .040, .005)], .012, .003), 'brass', b, xf=X @ M((0, 0, .010)))
    r.add(P.bolt(.019, 'hex'), None, b, xf=X @ M((0, 0, .016)))
    r.add(pipe([F @ Vector((.092, .030, L * .30)), F @ Vector((.122, .036, L * .40)), F @ Vector((.126, .038, L * .58)), F @ Vector((.106, .030, L * .725))], .0085, (True, True), (.5,)), None, b)


def shin(r, S):
    t, F, L = 'thigh_L', S.frame('thigh_L'), S.length('thigh_L')
    s, G, LS, k = 'shin_L', S.frame('shin_L'), S.length('shin_L'), 'shin_L'
    with coarse(36, .8):
        r.add(P.hinge(.064, .176, t, s, mat='iron', cap='brass', bolts=8), xf=G @ J)
    r.add(ram(S, 'knee', .0210, .135, .135))
    r.add(P.lug(S.acts['knee'][0], F @ Vector((-.060, 0, L * .40)), .020, .017), None, t)
    r.add(P.lug(S.acts['knee'][1], G @ Vector((-.040, 0, LS * .22)), .020, .017), None, s)
    # knee cap: a small boiler end with a brass boss
    N = G @ look(Vector((.030, 0, -.004)), (1, 0, -.10), (0, 0, 1)) @ Matrix.Diagonal((1.08, 1, 1, 1))
    r.add(lathe([(0, .008), (.070, .008), (.074, .012, .003), (.072, .030, .010), (.052, .050, .012), (.030, .058, .006), (.026, .066, .004), (0, .068)], 52), 'brass_hit', 'kneecap_L', xf=N)
    r.add(lathe([(.060, .002), (.080, .002, .003), (.080, .016, .003), (.070, .018, .002), (.060, .016)], 52), 'iron', 'kneecap_L', xf=N)
    r.add(domes(circle(N @ M((0, 0, .046)), .0545, 8) if False else [N @ M(rot=(0, 0, a)) @ M((.0630, 0, .0405), (0, 44, 0)) for a in range(0, 360, 45)], .0115), None, 'kneecap_L')
    for q in (1, -1):
        r.add(bracket([(-.020, -.016, .008), (.058, -.022, .006), (.058, .022, .006), (-.020, .016, .008)], .010, .002), 'frame', 'kneecap_L', xf=G @ M((.014, q * .058, 0), (90, 0, 0)))
    r.add(hose([F @ Vector((-.040, -.050, L * .74)), F @ Vector((-.072, -.062, L * .90)), G @ Vector((-.074, -.062, LS * .10)), G @ Vector((-.040, -.050, LS * .30))], .0105, (t, s), 'braided'))
    with coarse():
        r.add(P.strut(S, s, .088, .096, (.14, .92), .84, mat='cast'))
        r.add(P.cable([G @ Vector((.040, .044, LS * .20)), G @ Vector((.056, .050, LS * .42)), G @ Vector((.052, .048, LS * .68)), G @ Vector((.038, .042, LS * .86))], .0085, 'braided', clamps=2), None, s)
        r.add(P.cable([G @ Vector((.040, -.044, LS * .20)), G @ Vector((.056, -.050, LS * .42)), G @ Vector((.052, -.048, LS * .68)), G @ Vector((.038, -.042, LS * .86))], .0070, 'braided', clamps=1), None, s)
    # ankle guard on the strut stays when the greave is gone
    ag = Loft([sec(LS * .52, .058, .060, 2.4, .004), sec(LS * .80, .064, .066, 2.4, .006)], G, .02)
    r.add(sleeve(ag, .05, .95, .008, .0, .003), 'bronze', s)
    r.add(domes(ringrow(ag, .5, .0085, .040), .0110, bake=True), None, s)
    # greave: rolled stove pipe with a flare over the boot; open at the back for the ankle ram
    g = Loft([sec(LS * .150, .098, .096, 2.2, .006, -.012), sec(LS * .26, .114, .112, 2.2, .005, -.016), sec(LS * .46, .121, .120, 2.2, .004, -.018), sec(LS * .68, .116, .115, 2.2, .005, -.010), sec(LS * .84, .122, .121, 2.2, .008, -.002), sec(LS * .945, .137, .134, 2.2, .010, .002)], G, None)
    r.lofts['c'] = g
    top = [(.03, -.185, .030), (.03, .185, .030), (.115, .275, .030), (.300, .405, .030), (.985, .405, .010), (.985, .290, .020), (.80, .140, .030), (.77, .090, .020), (.77, -.090, .020), (.80, -.140, .030), (.985, -.290, .020), (.985, -.405, .010), (.300, -.405, .030), (.115, -.275, .030)]
    r.add(plate(g, top[::-1] if False else top, .0090, .004, .0032), 'jacket_leg', s, k)
    r.add(plate(g, [(.022, -.190, .012), (.022, .190, .012), (.115, .205, .010), (.115, -.205, .010)], .0070, .0125, .0026), 'iron', s, k)
    for q in (1, -1):                                                         # flared hem
        o = [(.845, .195, .010), (.845, .410, .008), (.985, .410, .008), (.985, .300, .012)]
        o = [(a, q * v, m) for a, v, m in o]
        r.add(plate(g, o[::q], .0070, .0125, .0028), 'iron_hit', s, k)
        r.add(domes([g.frame(.905, q * v, .0195) for v in np.linspace(.275, .375, 3)], .0125, 'bolt'), None, s, k)
        r.add(domes(linerow(g, (.40, q * .388), (.78, q * .388), .0135, .042), .0125), None, s, k)
    r.add(domes([g.frame(.070, v, .0195) for v in np.linspace(-.165, .165, 6)], .0150, 'bolt'), None, s, k)
    # strike rib down the front
    r.add(plate(g, sym([(.150, .040, .004), (.745, .040, .010)]), .0085, .0125, .0034), 'iron_hit', s, k)
    r.add(domes([g.frame(u_, 0, .0205) for u_ in (.20, .44, .68)], .0150, 'bolt'), None, s, k)
    # lubricator on the outside
    r.add(oilcup(.044, .0135), None, s, k, xf=M(Vector(g.point(.52, .75, .030)) + Vector((.02, 0, -.018))))
    r.add(lathe([(0, 0), (.0085, 0), (.0085, .030), (0, .030)], 14), 'brass', s, k, xf=look(g.point(.53, .75, .008) + np.array([.02, 0, -.016]), g.normal(.53, .75)))
    r.add(carrier(g, [(.16, .10, .040), (.16, -.10, .040), (.60, .12, .056), (.60, -.12, .056), (.42, .30, .056), (.42, -.30, .056), (.70, .34, .050), (.70, -.34, .050)], .050, .030, .013), None, s, k)


def boot(r, S):
    s, G, LS = 'shin_L', S.frame('shin_L'), S.length('shin_L')
    A, f, t = S.head('foot_L'), 'foot_L', 'toe_L'
    y, bx, tl = A.y, S.p['toe_x'], S.p['toe_len']
    with coarse(36, .8):
        r.add(P.hinge(.044, .124, f, s, mat='iron', cap='brass', bolts=6), xf=M(A) @ M(rot=(90, 0, 0)))
    r.add(ram(S, 'ankle', .0165, .125, .135))
    r.add(P.lug(S.acts['ankle'][0], G @ Vector((-.030, 0, LS * .47)), .017, .014), None, s)
    r.add(P.lug(S.acts['ankle'][1], A + Vector((-.062, 0, -.040)), .017, .014), None, f)
    for a in (1, -1):
        r.add(bracket([(-.042, -.060, .006), (.052, -.060, .006), (.036, .016, .024), (-.028, .016, .024)], .014, .003), 'cast', f, xf=M(A + Vector((0, a * .054, 0)), (90, 0, 0)))
    w, he, so = .232, .156, .030
    F = Matrix(((0, 0, 1, 0), (0, -1, 0, y + .004), (1, 0, 0, 0), (0, 0, 0, 1)))       # X up, Y towards the body, Z forward
    sc = lambda z, h, ww, n=2.8, z0=so: sec(z, h / 2, ww / 2, n, z0 + h / 2)
    B = Loft([sc(-he, .066, w * .66), sc(-he * .70, .100, w * .92), sc(-.010, .112, w * 1.0), sc(bx * .46, .106, w * 1.02), sc(bx - .012, .094, w * 1.04)], F, .03)
    r.add(body(B, bevel=.007), 'iron', f)
    # vamp: two lapped sheets with brass welts
    r.add(plate(B, rect(.715, .985, -.225, .225, .010), .0090, .003, .0034), 'jacket_leg', f)
    r.add(plate(B, sym([(.945, .235, .006), (.990, .235, .006)]), .0060, .0115, .0020), 'brass', f)
    r.add(domes([B.frame(.755, v, .0120) for v in np.linspace(-.17, .17, 6)], .0120), None, f)
    for a in (1, -1):                                                         # side cheeks, bolted
        o = [(.13, a * .180, .012), (.13, a * .335, .012), (.94, a * .335, .010), (.94, a * .245, .010), (.68, a * .235, .010), (.56, a * .165, .016)]
        r.add(plate(B, o[::a], .0090, .003, .0034), 'bronze', f)
        r.add(domes([B.frame(u, a * .285, .0120) for u in (.22, .38, .54, .70, .86)], .0130), None, f)
    H = Loft([sc(-he - .026, .060, w * .52, 2.6, so + .002), sc(-he + .004, .086, w * .82, 2.6, so + .002), sc(-he + .044, .094, w * .97, 2.6, so + .002)], F, .02)
    r.add(body(H, bevel=.010), 'toe', f)
    r.add(domes([H.frame(.86, v, .0) for v in np.linspace(-.24, .24, 7)], .0120, 'bolt'), None, f)

    def tread(x0, x1, bone, taper=1.0, n=None):
        """Welt and cleated sole; it follows the round of the boot."""
        k = 3 if Q.radial < 1 else 9
        half = lambda x: w * .5 * (1.03 if taper == 1 else 1.03 - .40 * max(0, (x - x0) / (x1 - x0) - .35) ** 1.6 * 1.6) * (1 if x > -he * .5 else 1 - .32 * ((-he * .5 - x) / (he * .56)) ** 2)
        xs = np.linspace(x0, x1, k * 2 + 1)
        o = [(x, half(x), .004) for x in xs] + [(x, -half(x), .004) for x in xs[::-1]]
        r.add(bracket(o[::-1], .016, .005), 'iron', bone, xf=M((0, y + .004, .0290)))
        n = n or max(2, int((x1 - x0) / .050))
        for i in range(n):
            a, b = x0 + (x1 - x0) * (i + .12) / n, x0 + (x1 - x0) * (i + .88) / n
            ea, eb = half(a) * .95, half(b) * .95
            r.add(slab([(a, -ea, .006), (b, -eb, .006), (b, eb, .006), (a, ea, .006)], .023, .004).xf(M((0, y + .004, .0115))), 'rubber', bone)
    tread(-he * 1.06, bx - .008, f)
    r.add(lathe([(0, -w * .49), (.019, -w * .49, .003), (.019, w * .49, .003), (0, w * .49)]), 'steel', f, xf=M((bx, y + .004, .046), (90, 0, 0)))
    rows = [(bx + .010, .096, w * 1.04), (bx + tl * .42, .102, w * 1.04), (bx + tl * .80, .088, w * .94), (bx + tl * 1.02, .060, w * .74), (bx + tl * 1.10, .034, w * .52)]
    T = Loft([sc(z, h, x) for z, h, x in rows[:4]], F, .03)
    r.add(body(T, 0, .70, bevel=.006), 'iron', t)
    # toe cap: a pressed brass dome, closed to the welt, the brightest thing near the floor
    C = Loft([sc(bx + tl * .40, .112, w * 1.10, 2.7), sc(bx + tl * .62, .110, w * 1.07, 2.6), sc(bx + tl * .84, .096, w * .96, 2.5), sc(bx + tl * 1.02, .072, w * .76, 2.4), sc(bx + tl * 1.11, .040, w * .48, 2.3)], F, None)
    r.add(body(C, bevel=.013), 'toe', t)
    r.add(plate(C, rect(.02, .11, -.30, .30, .003), .0045, .0005, .0018), 'bronze', t)
    # bumper: a flat steel bar bent round the toe, three bolts, bruised. He finds walls with it
    ys, xs = np.array([.560, .552, .505, .405, .245, 0]) * w, bx + tl * np.array([.36, .62, .86, 1.045, 1.135, 1.160])
    bp = [(x_, y + .004 + y_, .0585) for y_, x_ in zip(-ys, xs)] + [(x_, y + .004 + y_, .0585) for y_, x_ in list(zip(ys, xs))[:-1][::-1]]
    bc = curve(bp, 2 if Q.radial < 1 else 10)
    if Q.radial >= 1:                                                      # knocks
        for x_, d_ in ((.30, .0030), (.46, .0050), (.57, .0025), (.72, .0040)):
            i_ = np.arange(len(bc)) / (len(bc) - 1)
            bc = bc - np.c_[np.exp(-((i_ - x_) / .022) ** 2) * d_, np.zeros(len(bc)), np.exp(-((i_ - x_) / .016) ** 2) * d_ * .25]
    sq = [(-.0050, -.0135), (.0065, -.0135), (.0065, .0135), (-.0050, .0135)]
    r.add(sweep(bc, sq if Q.radial < 1 else fillet([(*q_, .003) for q_ in sq], True), up=(0, 0, 1)), 'iron_hit', t)
    m_ = len(bc) // 2
    for i_ in (m_, int(m_ * .42), 2 * m_ - int(m_ * .42)):
        d_ = Vector(bc[min(len(bc) - 1, i_ + 1)]) - Vector(bc[i_ - 1])
        nn = Vector((d_.y, -d_.x, 0)).normalized()
        nn = nn if nn.x > 0 or abs(nn.x) < .1 and nn.y * (bc[i_][1] - y) > 0 else -nn
        r.add(P.bolt(.0190, 'hex'), None, t, xf=look(Vector(bc[i_]) + nn * .0060, nn))
    r.add(domes([C.frame(.065, v, .0050) for v in np.linspace(-.25, .25, 6)], .0135), None, t)
    r.add(plate(T, sym([(.03, .235, .008), (.34, .235, .008)]), .0085, .0015, .0032), 'jacket_leg', t)
    tread(bx + .010, bx + tl * 1.06, t, .74, 3)


def causes(S):
    k, a = S.head('shin_L'), S.head('foot_L')
    return [('oil', 'run', k + Vector((.006, .085, -.045)), (0, 1, 0), .200, .024, True), ('oil', 'run', k + Vector((.012, -.085, -.045)), (0, -1, 0), .150, .020, True),        # knee pin
            ('oil', 'cloud', k + Vector((0, .09, 0)), (.055, .040, .055), True), ('oil', 'cloud', a + Vector((0, .075, -.010)), (.060, .040, .045), True)]


def legs(r, S):
    thigh(r, S), shin(r, S), boot(r, S)
