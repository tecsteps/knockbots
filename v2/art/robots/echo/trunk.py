"""ECHO's pelvis, waist, small chest, head and ears."""
from shape import *
from shape import _spline

VC, VR = Vector((.000, 0, .112)), .112                        # visor drum: centre from the head bone, radius; its axis is Y


# ------------------------------------------------------------------- pelvis, waist
def pelvis(r, S):
    b, z0 = 'hips', S.head('hips').z
    zs = [(z0 + .068, .052, .052, .060), (z0 + .030, .068, .068, .088), (z0 - .012, .073, .076, .092), (z0 - .055, .064, .074, .060), (z0 - .100, .046, .054, .037), (z0 - .130, .024, .030, .019)]
    p = Form([ring(z, f, k, w, nf=1.95, nb=2.2, k=18) for z, f, k, w in zs][::-1])
    uz = lambda z: float(np.interp(z0 + z, [q[0] for q in zs][::-1], p.t))
    U = lambda e: [(uz(z), v) for z, v in e]
    r.add(body(inner(p, .006), .0, 1, .008), 'core', b)
    side = [(.050, .225), (.018, .215), (-.018, .170), (-.055, .128), (-.095, .112), (-.121, .0)]
    front = line(U([(.050, -.225), (.040, -.10), (.034, 0), (.040, .10), (.050, .225)]), U(side), U([(z, -v) for z, v in side[::-1]]), r=.006)
    e = U([(.006, -.26), (-.010, -.12), (-.018, 0), (-.010, .12), (.006, .26)])
    lo, hi = cut(front, e, .0030 / .198)
    r.add(armour(p, hi, d=.0065), 'white', b)
    r.add(armour(p, lo), 'armor2', b)
    rear = [(.050, .275), (.018, .285), (-.02, .335), (-.060, .372), (-.095, .400), (-.119, .5)]
    r.add(armour(p, line(U([(.050, .725), (.042, .60), (.038, .5), (.042, .40), (.050, .275)]), U(rear), U([(z, 1 - v) for z, v in rear[::-1]]), r=.006)), 'armor2', b)
    r.add(pins(p, [(uz(.026), .10), (uz(.026), -.10), (uz(-.046), 0), (uz(-.076), 0)], d=.0070, h=.0106), None, b)
    r.add(hatch(p, line(U([(-.034, -.052), (-.038, 0), (-.034, .052)]), U([(-.034, .052), (-.058, .046), (-.082, .026)]), U([(-.082, .026), (-.086, 0), (-.082, -.026)]), U([(-.082, -.026), (-.058, -.046), (-.034, -.052)]), r=.004), .0106, 'guard'), None, b)
    hj = S.head('thigh_L')
    # pressure lines from the belt into the hip drives, and the cast ears that hold the drives
    r.add(P.cable([p.point(uz(.012), .165, .010), p.point(uz(.004), .165, .026), hj + Vector((.050, -.040, .034)), hj + Vector((.040, -.026, .016))], .0050, 'braided'), None, b)
    r.add(P.cable([p.point(uz(.012), .335, .010), p.point(uz(.000), .335, .030), hj + Vector((-.052, -.040, .026)), hj + Vector((-.040, -.026, .010))], .0050, 'rubber'), None, b)
    r.add(lathe([(.028, -.014), (.052, -.014, .002), (.055, .006, .003), (.046, .012, .002), (.028, .012)], 48), 'dark', b, xf=look(hj + Vector((0, -.032, .014)), (0, 1, -.45)))
    r.add(band(.056, .064, z0 + .060, z0 + .073, .012), 'steel', b)


def waist(r, S):
    z0 = S.head('hips').z
    r.add(P.bellows((0, 0, z0 + .055), (0, 0, z0 + .268), ('hips', 'spine_03'), (.040, .046), 9, .13, (.044, .054)))
    # four cast vertebrae, pinned to each other in front and stacked on rubber discs
    for b, zs in (('spine_01', (.010, .045)), ('spine_02', (.010, .046))):
        for z, k in zip(zs, (1.0, .97) if b == 'spine_01' else (.99, 1.04)):
            z += S.head(b).z
            g = Form([ring(z + q, .055 * k * a, .050 * k * a, .058 * k * a, nf=1.9, nb=2.5, k=14) for q, a in ((0, .93), (.005, 1.0), (.017, 1.0), (.022, .93))])
            with coarse(24, 1.4):
                r.add(body(g, 0, 1, .0030), 'cast', b)
            r.add(slab([(-.011, -.012, .004), (.013, -.009, .004), (.013, .009, .004), (-.011, .012, .004)], .026, .0024), 'steel', b, xf=M((.055 * k, 0, z + .011)))
            r.add(lathe([(0, -.0165), (.0062, -.0165, .001), (.0062, .0165, .001), (0, .0165)], 24), 'dark', b, xf=M((.061 * k, 0, z + .011), (90, 0, 0)))
            r.add(bracket([(-.020, -.008, .003), (.018, -.008, .003), (.010, .010, .004), (-.012, .010, .004)], .012, .002), 'guard', b, xf=Matrix(((1, 0, 0, -.004), (0, 1, 0, .058 * k), (0, 0, 1, z + .011), (0, 0, 0, 1))))
            r.add(slab([(-.012, -.020, .004), (.010, -.020, .004), (.010, .020, .004), (-.012, .020, .004)], .024, .003), 'steel', b, xf=M((-.050 * k, 0, z + .011)))
    # two spring legs carry the trunk
    a, c = S.acts['waist']
    u = (c - a).normalized()
    r.add(P.actuator(S, 'waist', .0122, .50), None)
    r.add(P.lug(a, a + Vector((.006, -.030, -.040)), .0135, .024, 'guard'), None, 'hips')
    r.add(P.lug(c, c + Vector((.012, -.018, .045)), .0135, .024, 'guard'), None, 'spine_03')
    A_, B_ = 'act_waist_L_a', 'act_waist_L_b'
    L = (c - a).length
    for q, n, s in ((a + u * L * .17, A_, u), (a + u * L * .86, B_, -u)):
        r.add(lathe([(.006, -.012), (.0190, -.012, .002), (.0275, -.006, .002), (.0275, .0010, .0015), (.0232, .0016, .001), (.0225, .0050, .001), (.006, .0050)], 40), 'steel', n, xf=look(q, s))
    with coarse(50):
        r.add(spring(a + u * L * .17, a + u * L * .86, .0205, .0088, 6.5, (A_, B_)), module='core')


# ------------------------------------------------------------------------- chest
def chest(r, S):
    b, z0 = 'spine_03', S.head('spine_03').z
    zs = [(.024, .054, .054, .060), (.060, .074, .068, .084), (.105, .096, .082, .110), (.155, .108, .090, .130), (.205, .106, .092, .136), (.245, .088, .084, .114), (.275, .064, .070, .076), (.296, .050, .058, .056)]
    c = Form([ring(z0 + z, f, k, w, nf=1.95, nb=2.35, k=18) for z, f, k, w in zs])
    r.lofts['c'] = c
    uz = lambda z: float(np.interp(z, [q[0] for q in zs], c.t))
    U = lambda e: [(uz(z), v) for z, v in e]
    ci = inner(c, .009)
    r.add(body(ci, 0, 1, .008), 'core', b)
    r.add(ribs(ci, uz(.045), uz(.100), .10, .36, 4, .52, .0060, mat='frame'), None, b, mirror=True)
    # cropped jacket: two magenta fronts, open over a white bib with her number
    arm_ = [(.108, .205), (.150, .190), (.200, .172), (.240, .150), (.262, .134)]
    o = line(U([(.092, .066), (.094, .14), (.108, .205)]), U(arm_), U([(.262, .134), (.268, .098), (.262, .070)]), U([(.262, .070), (.215, .084), (.165, .088), (.120, .078), (.092, .066)]), r=.007)
    r.add(armour(c, o, thickness=.0084, bevel=.0036), 'armor', b, mirror=True)
    o = line(U([(.078, 0), (.080, -.035), (.092, -.054)]), U([(.092, -.054), (.120, -.066), (.165, -.075), (.215, -.071), (.256, -.057)]), U([(.256, -.057), (.250, 0), (.256, .057)]), U([(.256, .057), (.215, .071), (.165, .075), (.120, .066), (.092, .054)]), U([(.092, .054), (.080, .035), (.078, 0)]), r=.005)
    r.add(armour(c, o, d=.0065, thickness=.0064), 'white', b)
    zl = .118
    r.add(plate(c, oval(uz(zl - .0075), uz(zl + .0075), -.036, .036, 4, 30), .0030, .0092, .0010, gap=0), 'dark', b)
    # flank under the arm, yoke, back
    o = line(U([(.112, .222), (.150, .210), (.190, .204)]), U([(.190, .204), (.196, .26), (.190, .325)]), U([(.190, .325), (.140, .330), (.098, .322)]), U([(.098, .322), (.090, .27), (.112, .222)]), r=.007)
    r.add(armour(c, o), 'armor2', b, mirror=True)
    r.add(slits(c, uz(.142), .268, 4, .011, l=.040, h=.0106), None, b, mirror=True)
    o = line(U([(.214, .196), (.250, .162), (.274, .150)]), U([(.274, .150), (.282, .23), (.276, .32)]), U([(.276, .32), (.250, .335), (.214, .330)]), U([(.214, .330), (.206, .26), (.214, .196)]), r=.006)
    r.add(armour(c, o, d=.0065), 'white', b, mirror=True)
    o = line(U([(.076, .352), (.140, .350), (.200, .346), (.262, .345)]), U([(.262, .345), (.262, .40), (.256, .448)]), U([(.256, .448), (.160, .440), (.066, .440)]), U([(.066, .440), (.062, .40), (.076, .352)]), r=.007)
    r.add(armour(c, o, thickness=.0078), 'armor', b, mirror=True)
    r.add(pins(c, [(uz(.236), .118), (uz(.112), .175)], d=.0070, h=.0124), None, b, mirror=True)
    # pressure bottles between the shoulder blades: they load the springs
    r.add(bracket([(-.052, -.085, .010), (.052, -.085, .010), (.044, .078, .014), (-.044, .078, .014)], .030, .004), 'frame', b, xf=Matrix(((0, 0, 1, -.094), (1, 0, 0, 0), (0, 1, 0, z0 + .160), (0, 0, 0, 1))))
    B = look((-.126, .034, z0 + .080), (0, 0, 1), (1, 0, 0))
    r.add(lathe([(0, .0), (.012, .0, .002), (.026, .010, .010), (.0300, .026, .006), (.0300, .128, .006), (.026, .144, .010), (.012, .154, .003), (.012, .166, .002), (0, .166)], 56), 'white', b, mirror=True, xf=B)
    for z in (.040, .112):
        r.add(lathe([(.0295, z - .006), (.0325, z - .006, .001), (.0325, z + .006, .001), (.0295, z + .006)], 48), 'dark', b, mirror=True, xf=B)
    r.add(P.cable([(-.126, .034, z0 + .245), (-.112, .052, z0 + .262), (-.088, .074, z0 + .246), (-.072, .088, z0 + .215)], .0052, 'braided'), None, b, mirror=True)
    r.add(P.cable([(-.126, .034, z0 + .080), (-.116, .052, z0 + .052), (-.094, .066, z0 + .050), (-.068, .078, z0 + .072)], .0046, 'braided'), None, b, mirror=True)
    # collar and neck: a short sprung column
    h = S.head('head')
    r.add(band(.052, .056, z0 + .284, z0 + .302, .014, x=-.004), 'steel', b)
    r.add(P.bellows((-.002, 0, z0 + .288), (h.x - .004, 0, h.z + .006), (b, 'head'), (.036, .036), 5, .13, (.034, .034)))
    r.add(spring(Vector((-.002, 0, z0 + .296)), Vector((h.x - .004, 0, h.z - .008)), .0435, .0082, 2.6, (b, 'head')), module='core')


# -------------------------------------------------------------------------- head
def vis(o, d=0.0, w=.118):
    """Sheet of the visor drum, d metres above it: u = angle -100..100 degrees (up), v across."""
    def f(u, v):
        q, y = np.radians(-100 + 200 * u), -.092 + .184 * v
        R = (VR + d) * np.maximum(1e-3, 1 - np.abs(y / w) ** 2.3) ** .5
        return np.c_[o.x + VC.x + R * np.cos(q), o.y + y, o.z + VC.z + R * np.sin(q)]
    return Loft.from_fn(f, 1)


vq = lambda deg: (deg + 100) / 200
vy = lambda y: (y + .092) / .184


def eye(S_, y):
    """Lit patch with the eye's picture; local coordinates go into the UV code."""
    n = 40 if Q.radial >= 1 else 20
    a = np.arange(n) * TAU / n
    e = 2 / 2.7
    x, z = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** e, np.sign(np.sin(a)) * np.abs(np.sin(a)) ** e
    P_ = [(0, 0)] + [(p * k, q * k) for k in (.5, 1) for p, q in zip(x, z)]
    P_ = np.array(P_)
    v = S_.point(vq(1.5 + P_[:, 1] * 13.6), vy(y + P_[:, 0] * .0205), .0006)
    F = [(0, 1 + j, 1 + (j + 1) % n) for j in range(n)] + [(1 + j, 1 + n + j, 1 + n + (j + 1) % n, 1 + (j + 1) % n) for j in range(n)]
    if np.cross(v[1] - v[0], v[2] - v[0])[0] < 0:
        F = [f[::-1] for f in F]
    g = Geo(v, F)
    g.edge = glow.code(.25 + P_[:, 0] * .245 * .72, .5 + P_[:, 1] * .49)
    return g


def head(r, S):
    b, o = 'head', S.head('head')
    F = Matrix.Translation(o)
    q = [(-.050, .056, -.034, .040), (-.026, .074, -.066, .061), (.022, .096, -.098, .0795), (.075, .1120, -.119, .0880), (.122, .1180, -.128, .0895), (.166, .1110, -.124, .0830), (.202, .0890, -.106, .0675), (.227, .0540, -.076, .0450), (.240, .0140, -.040, .0200)]
    rows = []
    for z, f, k, w in q:
        c = k + (f - k) * .54
        rows.append(ring(z, f - c, c - k, w, nf=2.15, nb=2.1, x=c, k=24))
    h = Form(rows, F, t=[p[0] for p in q])
    uz = lambda z: float(np.interp(z, [p[0] for p in q], h.t))
    U = lambda e: [(uz(z), v) for z, v in e]
    r.lofts['h'] = h
    with coarse(26):
        r.add(body(inner(h, .015), 0, 1, .004), 'core', b)
    # goggle: a dark drum around the axis of the temples, two eyes behind it
    V = vis(o)
    g = line([(vq(-31), vy(-.058)), (vq(-27), vy(-.020)), (vq(-25), vy(0)), (vq(-27), vy(.020)), (vq(-31), vy(.058))], [(vq(-31), vy(.058)), (vq(-22), vy(.081)), (vq(2), vy(.0865)), (vq(24), vy(.082))], [(vq(24), vy(.082)), (vq(30), vy(.04)), (vq(31), vy(0)), (vq(30), vy(-.04)), (vq(24), vy(-.082))], [(vq(24), vy(-.082)), (vq(2), vy(-.0865)), (vq(-22), vy(-.081)), (vq(-31), vy(-.058))], r=.006)
    with coarse(14):
        r.add(plate(V, g, .0060, -.0060, .0016, back=None), 'visor', b)
    for y in (.0365, -.0365):
        r.add(eye(V, y), 'light', b)
    # lids: two shutters on the same axis, parked under the brow
    for s in (1,):
        g = line([(vq(30), vy(s * .0035)), (vq(30), vy(s * .036)), (vq(29), vy(s * .0660))], [(vq(29), vy(s * .0660)), (vq(39), vy(s * .0620)), (vq(48), vy(s * .0500))], [(vq(48), vy(s * .0500)), (vq(52), vy(s * .030)), (vq(52), vy(s * .0035))], [(vq(52), vy(s * .0035)), (vq(30), vy(s * .0035))], r=.003)
        r.add(plate(V, g, .0036, .0012, .0012), 'armor', 'x_shutter_L')
    # crown: two shells and a white crest between them
    brow = [(.150, .040), (.1525, .10), (.1555, .170), (.1555, .230)]
    back = [(.1555, .230), (.146, .290), (.108, .350), (.070, .410), (.056, .472)]
    crest = [(.056, .472), (.110, .470), (.165, .462), (.205, .445), (.228, .400)]
    top_ = [(.228, .400), (.2335, .250), (.228, .110)]
    front = [(.228, .110), (.212, .072), (.185, .052), (.150, .040)]
    with fine(12, .10, points=5.6):
        r.add(armour(h, line(U(brow), U(back), U(crest), U(top_), U(front), r=.004), thickness=.0092, lift=.0010, bevel=.0036), 'armor', b, mirror=True)
    # crest: a tapered blade in the groove between the shells, sunk at both ends
    hp = np.array([h.point(k, 0.0, 0.0) for k in np.linspace(uz(.160), uz(.226), 30)] + [h.point(k, .5, 0.0) for k in np.linspace(uz(.226), uz(.062), 60)])
    d_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(hp, axis=0), axis=1))]
    k_ = np.r_[0, .10, .26, .42, .58, .74, .88, 1] * d_[-1]                                   # few knots: the pole of the loft leaves no kink
    kn = np.c_[[np.interp(k_, d_, hp[:, i]) for i in range(3)]].T
    s_ = np.linspace(0, 1, 60 if Q.radial >= 1 else 26)
    ln = _spline(k_, kn, s_ * d_[-1])
    T_ = np.gradient(ln, axis=0)
    T_ /= np.linalg.norm(T_, axis=1, keepdims=True)
    up_ = np.cross((0, 1, 0), T_) * -1
    up_ *= np.sign((up_ * (ln - np.array(o + VC))).sum(1))[:, None]
    wd = np.interp(s_, [0, .06, .25, .55, .85, 1], [.0050, .0095, .0150, .0165, .0130, .0070])
    rise = np.interp(s_, [0, .05, .16, .9, 1], [-.0030, .0040, .0092, .0085, .0010])
    sec_ = [(-1, -.020), (-1, -.0030), (-.80, 0), (-.28, .0012), (.28, .0012), (.80, 0), (1, -.0030), (1, -.020)]
    V_ = np.concatenate([p_ + np.outer([q_[0] * w_ for q_ in sec_], (0, 1, 0)) + np.outer([z_ + q_[1] for q_ in sec_], n_) for p_, w_, z_, n_ in zip(ln, wd, rise, up_)])
    m_, c_ = len(sec_), len(ln)
    F_ = [(i * m_ + j, i * m_ + j + 1, (i + 1) * m_ + j + 1, (i + 1) * m_ + j) for i in range(c_ - 1) for j in range(m_ - 1)] + [tuple(range(m_))[::-1], tuple(range((c_ - 1) * m_, c_ * m_))]
    f_ = F_[(c_ // 2) * (m_ - 1) + 3]
    if np.cross(V_[f_[1]] - V_[f_[0]], V_[f_[2]] - V_[f_[1]]) @ up_[c_ // 2] < 0:
        F_ = [q_[::-1] for q_ in F_]
    r.add(Geo(V_, F_), 'white', b)
    r.add(pins(h, [(uz(.150), .5), (uz(.095), .5)], d=.0060, h=.0098), None, b)
    # temple: a bolted cheek plate with louvres behind the visor, the jaw hinge and a signal cable under the ear hub
    o_ = line(U([(.070, .222), (.086, .262), (.082, .300)]), U([(.082, .300), (.040, .300), (.006, .285)]), U([(.006, .285), (-.004, .255), (.004, .228)]), U([(.004, .228), (.040, .232), (.070, .222)]), r=.004)
    with few():
        r.add(armour(h, o_, d=.0050, width=.0020, thickness=.0056, lift=-.0085), 'cast', b, mirror=True)
    r.add(slits(h, uz(.030), .262, 4, .0090, l=.020, h=-.0026), None, b, mirror=True)
    r.add(P.cable([h.point(uz(.092), .325, -.010), h.point(uz(.066), .322, .001), h.point(uz(.030), .318, .001), h.point(uz(-.006), .300, -.012)], .0046, 'braided'), None, b, mirror=True)
    # muzzle: a white chin guard on the jaw, two long slots like front teeth
    j = 'jaw'
    hj = inner(h, -.0010)
    top = [(.078, -.212), (.062, -.150), (.050, -.075), (.060, -.022), (.062, 0), (.060, .022), (.050, .075), (.062, .150), (.078, .212)]
    chin = [(.078, .212), (.040, .222), (.000, .205), (-.026, .160), (-.040, .080), (-.042, 0)]
    with fine(10, .08, points=7):
        r.add(armour(hj, line(U(top), U(chin), U([(z, -v) for z, v in chin[::-1]]), r=.005), d=.0070, thickness=.0085, bevel=.0036), 'white', j)
    zt = lambda a, c, y0, y1: U([(a, y0), (a, y1), (c, y1), (c, y0)])
    for s in (1, -1):
        r.add(plate(hj, [(*p, .003) for p in zt(-.022, .030, s * .0045, s * .0300)][::s], .0032, .0118, .0014, gap=0), 'dark', j)
        if Q.radial >= 1:
            for k in range(3):
                z = -.013 + k * .017
                r.add(plate(hj, [(*p, .001) for p in zt(z, z + .0065, s * .0085, s * .0265)][::s], .0010, .0146, .0003, gap=0, back=None), 'black', j)
    r.add(slits(hj, uz(.020), .135, 3, .0105, l=.024, h=.0125), None, j, mirror=True)
    # temples: hub of visor, lids and jaw
    e = Vector((VC.x, .0800, VC.z)) + o
    H_ = look(e, (0, 1, 0), (1, 0, 0))
    with form(sag=.22):
        r.add(lathe([(0, -.012), (.0335, -.012), (.0335, .0085, .003), (.029, .0135, .002), (.0275, .0100, .001), (.0170, .0100, .001), (.0155, .0150, .002), (0, .0150)], 64), 'white', b, mirror=True, xf=H_)
    r.add(lathe([(.0172, .0102), (.0172, .0112, .0004), (.0268, .0112, .0004), (.0268, .0102)], 56), 'dark', b, mirror=True, xf=H_)
    J_ = look(o + Vector((VC.x, .0745, VC.z)), (0, 1, 0), (1, 0, 0))                           # local x forwards, y down
    r.add(bracket([(-.012, -.012, .010), (.012, -.012, .010), (.022, .030, .006), (.040, .058, .006), (.030, .076, .006), (.012, .070, .008), (-.006, .030, .008)], .0085, .0018), 'steel', 'jaw', mirror=True, xf=J_)
    # rear shell under the crown
    o_ = line(U([(.094, .292), (.070, .350), (.050, .420), (.045, .5), (.050, .580), (.070, .650), (.094, .708)]), U([(.094, .708), (.040, .735), (.000, .725)]), U([(.000, .725), (-.020, .62), (-.024, .5), (-.020, .38), (.000, .275)]), U([(.000, .275), (.040, .265), (.094, .292)]), r=.006)
    r.add(armour(h, o_, thickness=.0060), 'armor2', b)
    r.add(slits(h, uz(.020), .5, 4, .012, l=.050, h=.0100), None, b)
    r.add(lathe([(0, -.046), (.030, -.046, .004), (.036, -.028, .006), (.036, .004), (0, .004)], 48), 'steel', b, xf=F @ M((-.006, 0, -.004)))


# -------------------------------------------------------------------------- ears
def ear_line(S):
    """Root, direction and face normal of the left ear."""
    d = Vector((-.20, .23, 1)).normalized()
    n = Vector((.62, .78, 0))
    return S.head('x_ear_01_L'), d, (n - d * n.dot(d)).normalized()


def ears(r, S):
    a0, d, n = ear_line(S)
    y = d.cross(n)
    e1, e2, e3 = ('x_ear_%02d_L' % i for i in (1, 2, 3))
    h2, h3 = S.head(e2), S.head(e3)
    L2, L3 = (h3 - h2).length, S.length(e3)
    # base: turntable on the crown and a fork
    r.add(lathe([(0, -.030), (.0285, -.030), (.0285, .002, .002), (.0230, .0065, .002), (0, .0065)], 48), 'dark', 'head', mirror=True, xf=look(a0, d, n))
    X = Matrix((n, y, d)).transposed().to_4x4()
    X.translation = a0
    r.add(lathe([(0, .0065), (.0205, .0065), (.0205, .016, .002), (.0130, .021, .003), (.0130, .032), (0, .032)], 40), 'steel', e1, mirror=True, xf=X)
    for q in (1, -1):
        r.add(bracket([(-.011, .012, .003), (.011, .012, .003), (.0115, .050, .010), (0, .062, .010), (-.0115, .050, .010)], .0060, .0014), 'steel', e1, mirror=True, xf=X @ M((0, q * .0165, 0)) @ Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1))))
    H2 = X.copy()
    H2.translation = h2
    barrel = lambda w, k: lathe([(0, -w), (k, -w, .0012), (k, w, .0012), (0, w)], 28).xf(M(rot=(90, 0, 0)))
    r.add(barrel(.0245, .0085), 'dark', e1, mirror=True, xf=H2)
    # blades: white dish, magenta back, dark grid in the hollow; the grid is the antenna
    lean = lambda t, k: n * (-k * t * t)
    for bone, h0, L, ws in ((e2, h2, L2, ((.010, .019), (.06, .0270), (.30, .0390), (.62, .0500), (.955, .0560))), (e3, h3, L3, ((.040, .0565), (.24, .0565), (.48, .0500), (.72, .0360), (.90, .0200), (.985, .0070)))):
        up_ = bone == e3
        pts = [h0 + d * L * t + lean(t, .012 if up_ else .004) for t in np.linspace(ws[0][0], ws[-1][0], 7)]
        t0, t1 = ws[0][0], ws[-1][0]
        th = lambda w: .0055 + .16 * w
        f = spine(pts, [((t - t0) / (t1 - t0), np.c_[ring(0, .0022, 2.0 * th(w), w, w, nf=3.2, nb=1.9, k=10)]) for t, w in ws], up=tuple(n))
        r.lofts['e3' if up_ else 'e2'] = f
        r.add(body(f, 0, 1, .0016), 'white', bone, mirror=True)
        u1 = .955 if up_ else .97
        o = line([(.05, .305), (.03, .5), (.05, .695)], [(.05, .695), (.5, .700), (u1, .660 if up_ else .695)], [(u1, .660 if up_ else .695), (u1 + .02, .5), (u1, .340 if up_ else .305)], [(u1, .340 if up_ else .305), (.5, .300), (.05, .305)], r=.004)
        r.add(plate(f, o, .0046, .0004, .0018), 'armor', bone, mirror=True)
        g0, g1 = (.06, .90) if up_ else (.10, .93)
        with few(2):
            o = line([(g0, -.135), (g0 - .015, 0), (g0, .135)], [(g0, .135), (.5, .150), (g1, .120)], [(g1, .120), (g1 + .025, 0), (g1, -.120)], [(g1, -.120), (.5, -.150), (g0, -.135)], r=.004)
            r.add(plate(f, o, .0016, .0004, .0006, recess=(.0024, .0012) if Q.radial >= 1 else None), 'polymer', bone, mirror=True)
        if Q.radial >= 1:
            m = 11 if up_ else 10
            for i in range(m):
                u = g0 + .05 + (g1 - g0 - .10) * i / (m - 1)
                k = .115 * (1 if not up_ else min(1, 1.5 * (1 - u) + .35))
                r.add(plate(f, [(u - .010, -k, .001), (u - .010, k, .001), (u + .012, k, .001), (u + .012, -k, .001)], .0022, .0008, .0007, back=None), 'steel', bone, mirror=True)
    H3 = X.copy()
    H3.translation = h3
    r.add(barrel(.0500, .0076), 'dark', e2, mirror=True, xf=H3 @ M((-.0050, 0, 0)))
    for q in (.0340, 0, -.0340):
        r.add(barrel(.0070, .0086), 'steel', e3, mirror=True, xf=H3 @ M((-.0050, q, 0)))
    # ear mark: riveted through the right ear only
    f = r.lofts['e3']
    k = f.frame(.36, .215, .0010)
    mk = Group()
    mk.add(slab([(-.024, -.015, .004), (.020, -.015, .004), (.026, 0, .004), (.020, .015, .004), (-.024, .015, .004)], .0040, .0012), 'tag')
    mk.add(lathe([(0, 0), (.0052, 0), (.0052, .0046, .001), (0, .0046)], 18), 'steel', xf=M((.013, 0, 0)))
    r.add(mk, None, 'x_ear_03_R', mirror=False, xf=MIRROR @ k)


def trunk(r, S):
    pelvis(r, S), waist(r, S), chest(r, S)
    with fine(16, .12, points=3.8):
        head(r, S)
    ears(r, S)
