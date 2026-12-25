"""ONYX's shoulders (one great, one stripped), arms and claws. Limb frames: Z down, X front, +Y medial on the left."""
from forge import *
from trunk import fire, ember
import glow


def drives(r, S):
    sj, c = S.head('upperarm_L'), 'clavicle_L'
    r.add(sweep(curve([(-.030, .120, sj.z + .034), (-.016, .180, sj.z + .016), (0, sj.y - .060, sj.z)], 8 if Q.radial >= 1 else 3), ngon(28 if Q.radial >= 1 else 12, .056), up=(0, 0, 1)), 'iron', c)
    with coarse(36, .8):
        r.add(P.drive(.078, .112, 7, 'cast', 'steel'), None, c, xf=M((0, sj.y - .056, sj.z), (-90, 0, 0)))
    r.add(P.actuator(S, 'shoulder', .0150, .42), None)
    a = S.acts['shoulder'][0]
    r.add(P.lug(a, a + Vector((.030, -.050, .010)), .018, .014), None, 'spine_03', mirror=True)


def great(r, S):
    """The right shoulder: a furnace lid the size of a shield. The eye in it looks for a limb."""
    F, pb, m = S.frame('upperarm_R'), 'pauldron_R', 'pauldron_R'
    # in the mirrored frame: v .75 is still the outside
    d, dz = column([(-.222, dict(front=.040, back=.044, left=.050, right=.020, nf=2.2)), (-.206, dict(front=.092, back=.096, left=.080, right=.066, nf=2.2)), (-.168, dict(front=.140, back=.146, left=.096, right=.116, nf=2.3)),
                    (-.110, dict(front=.170, back=.174, left=.104, right=.150, nf=2.4)), (-.040, dict(front=.182, back=.184, left=.108, right=.166, nf=2.5)), (.030, dict(front=.184, back=.186, left=.108, right=.170, nf=2.6))], F)
    r.lofts['d'], r.lofts['dz'] = d, dz
    D = lambda e: [(dz(z), v) for z, v in e]
    o = line(D([(-.196, .560), (-.206, .750), (-.196, .940)]), D([(-.196, .940), (-.120, 1.012), (-.030, 1.016), (.018, .985)]), D([(.018, .985), (.026, .75), (.018, .515)]), D([(.018, .515), (-.030, .484), (-.120, .488), (-.196, .560)]), r=.012)
    r.add(forged(d, o, .0135, .006, .0055), 'armor2', pb, m, mirror=False)
    r.add(plate(d, line(D([(-.186, .580), (-.194, .750), (-.186, .920)]), D([(-.186, .920), (-.110, .990), (.008, .975)]), D([(.008, .975), (.014, .75), (.008, .525)]), D([(.008, .525), (-.110, .510), (-.186, .580)]), r=.010), .006, -.002, .001), 'dark', pb, m, mirror=False)
    # crest: a second sheet over the top, bright edge, riveted
    o = line(D([(-.190, .600), (-.196, .720), (-.176, .860)]), D([(-.176, .860), (-.130, .850), (-.108, .800)]), D([(-.108, .800), (-.098, .700), (-.108, .600)]), D([(-.108, .600), (-.140, .560), (-.190, .600)]), r=.008)
    r.add(forged(d, o, .0100, .0195, .0046), 'armor', pb, m, mirror=False)
    r.add(P.bolts_on(d, D([(-.126, .625), (-.120, .720), (-.130, .805)]), .016, 'rivet', .0300), None, pb, m, mirror=False)
    # two spikes, one clearly the greater: ground blades in cast shoes that are welded round and held by four bolts each
    for z, v, l, w in ((-.170, .752, .235, .108), (-.146, .610, .105, .074)):
        X = d.frame(dz(z), v, .012)
        n, up = X.to_3x3().col[2], Vector((0, 0, 1))
        q = X.translation
        t = (n * .75 + up * .55).normalized()
        r.add(talon([q - n * .010, q + t * l * .5, q + t * l + up * l * .14 + Vector((-.10, 0, 0)) * l], [(0, w * 1.2), (.5, w * .74), (1, .004)], [(0, .036), (.6, .022), (1, .003)], (-1, 0, 0), n=5), 'blade', pb, m, mirror=False)
        shoe(r, d, dz(z), v, w, q, n, t, pb, m)
    stamp(r, d.frame(dz(-.070), .645, .0205), pb, m, (0, 1), mirror=False)
    eye(r, d, dz, pb, m, True)
    # three hanging lames
    for i, (z0, z1) in enumerate(((.012, .098), (.078, .166), (.146, .240))):
        bn = f'x_shoulder_{i + 1:02d}_R'
        k, out = .166 - .012 * i, .166 - .008 * i
        g, gz = column([(z0, dict(front=k, back=k, left=.05, right=out, nf=2.7)), (z0 + .030, dict(front=k + .002, back=k + .002, left=.05, right=out + .004, nf=2.7)), (z1, dict(front=k - .004, back=k - .004, left=.05, right=out + .010, nf=2.7))], F, pad=.006)
        c = .010 * i
        r.add(forged(g, line([(0, .560 + c), (0, .750), (0, .940 - c)], [(0, .940 - c), (.8, .930 - c)], [(.8, .930 - c), (1.0, .84), (.94, .75), (1.0, .66), (.80, .570 + c)], [(.80, .570 + c), (0, .560 + c)], r=.010), .0095, .000 - .004 * i, .0044), 'armor' if i != 1 else 'armor_soft', bn, m, mirror=False)
        r.add(P.bolts_on(g, [(.22, .62), (.22, .88)], .014, 'rivet', .0085 - .004 * i), None, bn, m, mirror=False)
        p = S.head(bn)
        r.add(lathe([(0, -.110 + .008 * i), (.0070, -.110 + .008 * i), (.0070, .110 - .008 * i), (0, .110 - .008 * i)], 14), 'steel', bn, m, mirror=False, xf=look(p, (1, 0, 0)))


def shoe(r, d, u, v, w, q, n, t, pb, m):
    """Foot of a spike: a bent plate that lies on the sheet, four bolts, a tapered collar and the weld bead between them."""
    a, b = d.du(u, v, w * .43), d.dv(u, v, w * .52)
    r.add(plate(d, line([(u - a, v - b * .8), (u - a, v + b * .8)], [(u - a, v + b * .8), (u, v + b), (u + a, v + b * .8)], [(u + a, v + b * .8), (u + a, v - b * .8)], [(u + a, v - b * .8), (u, v - b), (u - a, v - b * .8)], r=.006), .0090, .0130, .0026), 'cast', pb, m, mirror=False)
    r.add(P.bolts_on(d, [(u + i * a * .74, v + j * b * .62) for i in (-1, 1) for j in (-1, 1)], .0135, 'hex', .0220), None, pb, m, mirror=False)
    X = look(q + n * .012, n * .6 + t * .4, (1, 0, 0))
    r.add(lathe([(.010, 0), (w * .46, 0), (w * .44, .012, .003), (w * .39, .032, .004), (w * .31, .036, .003), (.010, .034)], 40), 'iron', pb, m, mirror=False, xf=X)
    a = np.arange(72 if Q.radial >= 1 else 14) * TAU / (72 if Q.radial >= 1 else 14)
    k = w * .47 * (1 + .03 * np.sin(a * 9) + .02 * np.sin(a * 23))
    r.add(sweep(np.c_[k * np.cos(a), k * np.sin(a), .004 + 0 * a], ngon(8 if Q.radial >= 1 else 4, .0048), closed=True, up=(0, 0, 1)), 'bead', pb, m, mirror=False, xf=X)


def stamp(r, X, b, m, strokes, k=1.0, **kw):
    """Casting number of the pair: two strokes. 1 = struck out."""
    bar = lambda w, h, x, a=0, z=0.: prism([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], .0024, .0006).xf(M((x * k, 0, z), (0, 0, a)))
    for i, s in enumerate(strokes):
        x = (i - .5) * .026
        r.add(bar(.0070 * k, .036 * k, x), 'bead', b, m, xf=X, **kw)
        if s:
            r.add(bar(.0050 * k, .040 * k, x, 50, .0014), 'bolt', b, m, xf=X, **kw)
            r.add(bar(.0050 * k, .040 * k, x, -50, .0014), 'bolt', b, m, xf=X, **kw)


def eye(r, d, dz, pb, m, lit):
    """Furnace door: cast ring with eight bolts, a slatted iron gate, the fire behind it. On the left only the torn seat is left."""
    X = d.frame(dz(-.055), .885, .012) if lit else d.frame(dz(-.020), .870, .004)
    k = 1.0 if lit else .80
    R_ = .070 * k
    with form(sag=.55):
        r.add(lathe([(R_ * .84, -.006), (R_ * 1.26, -.006), (R_ * 1.26, .012, .004), (R_ * 1.10, .020, .004), (R_ * 1.06, .040 * k, .005), (R_ * .90, .040 * k, .004), (R_ * .84, .034 * k, .002), (R_ * .84, -.004)], 64), 'cast' if lit else 'scored', pb, m, mirror=False, xf=X)
    with coarse(36, .8):
        if lit:
            r.add(P.around(P.bolt(.015 * k, 'hex'), 8, R_ * 1.175, 11), None, pb, m, mirror=False, xf=X @ M((0, 0, .0125)))
        else:                                                              # the seat was emptied with a bar: three bolts left, two sheared, one hole
            for i, kind in ((0, 1), (1, 1), (3, 0), (4, 1), (6, 0)):
                Y = X @ M(rot=(0, 0, 11 + 45 * i)) @ M((R_ * 1.175, 0, .0125))
                r.add(P.bolt(.015 * k, 'hex'), None, pb, m, mirror=False, xf=Y) if kind else r.add(lathe([(0, 0), (.0040, 0), (.0040, .0040), (.0020, .0062), (0, .0050)], 14), 'torn', pb, m, mirror=False, xf=Y @ M(rot=(9, 6, 0)))
    if not lit:
        r.add(lathe([(0, .002), (R_ * .86, .002), (R_ * .86, .004), (0, .004)], 32), 'burnt', pb, m, mirror=False, xf=X)
        return X
    fire_at(X.translation, .175)
    g = lathe([(0, .0100), (R_ * .30, .0100), (R_ * .60, .0100), (R_ * .85, .0100), (R_ * .85, .0112), (0, .0112)], 48, False)
    r.add(glow.optic(g, R_ * .86), 'light', pb, m, mirror=False, xf=X)
    for i, y in enumerate((-.66, -.22, .22, .66)):                          # four slats, slightly bent, one missing its end
        w = math.sqrt(max(0, .86 ** 2 - y * y)) * R_
        a, b = -w, w * (.30 if i == 2 else 1)
        r.add(sweep(curve([(a, y * R_, .024), ((a + b) / 2, y * R_ + .003 * (-1) ** i, .031), (b, y * R_ + (.004 if i == 2 else 0), .024 + (.012 if i == 2 else 0))], 5 if Q.radial >= 1 else 2), fillet([(-.0085, -.0035, .0015), (.0085, -.0035, .0015), (.0085, .0035, .0015), (-.0085, .0035, .0015)], True), up=(0, 0, 1)), 'iron', pb, m, mirror=False, xf=X @ M(rot=(0, 0, 90)))
    return X


def bead(p, r=.0042):
    """Weld bead along points: scales of a slow hand."""
    hi = Q.radial >= 1
    c = np.asarray(curve([Vector(q) for q in p], 40 if hi else 2))
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
    return sweep(c, ngon(10 if hi else 4, r), scale=1 - .28 * ((d / .0052) % 1) ** 1.5 if hi else None)


def bare(r, S):
    """The left shoulder: what is left of the twin. A bitten sheet, the empty seat of the second furnace, one straight blade."""
    F, pb, m = S.frame('upperarm_L'), 'pauldron_L', 'pauldron_L'
    d, dz = column([(-.146, dict(front=.034, back=.036, left=.040, right=.014, nf=2.2)), (-.132, dict(front=.074, back=.076, left=.060, right=.056, nf=2.2)), (-.090, dict(front=.108, back=.110, left=.072, right=.094, nf=2.3)),
                    (-.030, dict(front=.122, back=.124, left=.080, right=.112, nf=2.4)), (.050, dict(front=.126, back=.126, left=.082, right=.118, nf=2.5))], F)
    r.lofts['e'], r.lofts['ez'] = d, dz
    D = lambda e: [(dz(z), v) for z, v in e]
    o = line(D([(-.126, .560), (-.134, .750), (-.126, .930)]), D([(-.126, .930), (-.060, 1.000), (.030, .985)]), D([(.030, .985), (.014, .930)]), D([(.014, .930), (.040, .880)]), D([(.040, .880), (.008, .820)]), D([(.008, .820), (.026, .740)]), D([(.026, .740), (-.010, .660)]), D([(-.010, .660), (.020, .560)]), D([(.020, .560), (-.050, .520), (-.126, .560)]), r=.005)
    r.add(forged(d, o, .0115, .004, .0046), 'armor', pb, m, mirror=False)
    r.add(plate(d, line(D([(-.118, .590), (-.124, .750), (-.118, .900)]), D([(-.118, .900), (-.050, .970), (.004, .950)]), D([(.004, .950), (-.004, .75), (-.020, .570)]), D([(-.020, .570), (-.050, .545), (-.118, .590)]), r=.008), .006, -.004, .001), 'dark', pb, m, mirror=False)
    eye(r, d, dz, pb, m, False)
    weld_ = lambda *e: r.add(bead([d.point(dz(z), v, .0158) for z, v in e]), 'bead', pb, m, mirror=False)      # never ground flat: a patch over the bite, laid by hand
    r.add(plate(d, line(D([(-.092, .560), (-.098, .690)]), D([(-.098, .690), (-.030, .676)]), D([(-.030, .676), (-.036, .572)]), D([(-.036, .572), (-.092, .560)]), r=.006), .0060, .0140, .0016), 'scale', pb, m, mirror=False)
    weld_((-.092, .556), (-.099, .625), (-.099, .694), (-.062, .688), (-.029, .679))
    stamp(r, d.frame(dz(-.066), .628, .0200), pb, m, (1, 0), .85, mirror=False)
    X = d.frame(dz(-.116), .700, .008)
    n, up, q = X.to_3x3().col[2], Vector((0, 0, 1)), X.translation
    t = (n * .55 + up * .8).normalized()
    r.add(talon([q - n * .010, q + t * .080, q + t * .165 + Vector((-.03, 0, .0))], [(0, .078), (.5, .052), (1, .004)], [(0, .034), (.6, .020), (1, .003)], (-1, 0, 0), n=5), 'blade', pb, m, mirror=False)


def upperarm(r, S):
    b, F, L, sj = 'upperarm_L', S.frame('upperarm_L'), S.length('upperarm_L'), S.head('upperarm_L')
    r.add(ball(.062), 'iron', b, xf=M(sj))
    a, az = column([(L * t, dict(front=f, back=k, left=m, right=l, nf=2.7, nb=2.7)) for t, f, k, m, l in ((.06, .054, .054, .048, .050), (.20, .066, .062, .054, .058), (.45, .064, .058, .052, .056), (.70, .054, .048, .046, .048), (.92, .044, .040, .040, .041))], F)
    A = lambda e: [(az(L * z), v) for z, v in e]
    r.add(body(a, 0, 1, .006), 'iron', b)
    r.add(forged(a, line(A([(.24, .555), (.20, .75), (.24, .945)]), A([(.24, .945), (.60, .935), (.80, .900)]), A([(.80, .900), (.86, .75), (.80, .600)]), A([(.80, .600), (.60, .565), (.24, .555)]), r=.008), .0110, .005, .0044), 'armor', b)
    r.add(plate(a, rect(az(L * .24), az(L * .80), .02, .14, .008, .008), .009, .000, .003, recess=(.012, .003)), 'cast', b)
    r.add(plate(a, rect(az(L * .24), az(L * .74), .30, .44, .008, .008), .008, .000, .003), 'cast', b)
    r.add(P.actuator(S, 'elbow', .0165, .42), None)
    r.add(P.lug(S.acts['elbow'][0], F @ Vector((-.034, 0, L * .30)), .019, .016), None, b)
    G, e = S.frame('forearm_L'), 'forearm_L'
    r.add(pivot(.054, .122, b, e), xf=G @ J)
    for q in (J, JM):
        r.add(bracket([(-.026, -.120, .010), (.026, -.120, .010), (.038, -.012, .014), (.026, .026, .014), (-.026, .026, .014), (-.038, -.012, .014)], .011, .003), 'iron', b, xf=G @ q @ M((0, 0, .052)))
    r.add(P.lug(S.acts['elbow'][1], G @ Vector((-.030, 0, S.length('forearm_L') * .24)), .019, .016), None, e)
    r.add(hose([F @ Vector((.044, .036, L * .55)), F @ Vector((.070, .044, L * .82)), G @ Vector((.076, .044, .030)), G @ Vector((.052, .038, .095))], .0090, (b, e), 'braided'))


def forearm(r, S):
    b, F, L = 'forearm_L', S.frame('forearm_L'), S.length('forearm_L')
    f, fz = column([(L * t, dict(front=a, back=k, left=m, right=l, nf=2.4, nb=2.4)) for t, a, k, m, l in ((.09, .044, .044, .040, .042), (.24, .058, .056, .050, .052), (.45, .056, .053, .048, .050), (.75, .046, .044, .042, .043), (.96, .042, .040, .040, .040))], F)
    r.add(body(f, 0, 1, .005), 'iron', b)
    # gauntlet: a heavy wedge, wide at the elbow, two sheets that overlap along a hard ridge
    g, gz = column([(L * t, dict(front=a, back=k, left=m, right=l, hew=KEEL)) for t, a, k, m, l in ((-.06, .070, .092, .058, .092), (.08, .080, .094, .062, .092), (.28, .088, .088, .064, .086), (.55, .078, .074, .058, .072), (.80, .062, .058, .050, .058), (.99, .058, .052, .048, .054))], F)
    r.lofts['g'], r.lofts['gz'] = g, gz
    U = lambda e: [(gz(L * z), v) for z, v in e]
    r.add(forged(g, line(U([(.105, .985), (.020, .860), (-.040, .740), (.060, .600)]), U([(.060, .600), (.30, .560), (.62, .560), (.90, .590)]), U([(.90, .590), (.965, .750), (.93, .900)]), U([(.93, .900), (.60, .985), (.30, 1.010), (.105, .985)]), r=.008), .0125, .004, .0050), 'armor', b)
    r.add(forged(g, line(U([(.180, 1.000), (.125, 1.060), (.170, 1.150)]), U([(.170, 1.150), (.55, 1.140), (.92, 1.110)]), U([(.92, 1.110), (.94, 1.02), (.915, .930)]), U([(.915, .930), (.60, .965), (.30, .985), (.180, 1.000)]), r=.007), .0105, -.004, .0044), 'armor2', b)
    r.add(plate(f, rect(fz(L * .26), fz(L * .86), .18, .33, .008, .008), .009, .000, .003, recess=(.012, .003)), 'cast', b)
    r.add(P.standoffs(g, U([(.25, .72), (.25, .90), (.78, .72), (.78, .90)]), .030, .016), None, b)
    r.add(P.bolts_on(g, U([(.24, .66), (.24, .84), (.82, .66)]), .016, 'rivet', .0165), None, b)
    for i in range(3):                                                       # slots over the rams of the fingers
        r.add(plate(g, rect(gz(L * (.400 + .085 * i)), gz(L * (.436 + .085 * i)), .675 + .006 * i, .845 - .006 * i, .003, .003), .0030, .0160, .0012), 'dark', b)
    # elbow blade: grows out of the ridge behind the elbow
    A = lambda x, y, z: F @ Vector((x, y, L * z))
    r.add(talon([A(-.066, -.040, .34), A(-.098, -.052, .10), A(-.132, -.062, -.16), A(-.176, -.066, -.42)], [(0, .040), (.25, .070), (.6, .050), (1, .004)], [(0, .020), (.4, .020), (1, .003)], F.to_3x3() @ Vector((-1, 0, .15)), n=6), 'blade', b)
    r.add(plate(g, oval(gz(L * .10), gz(L * .40), .530, .620, 3, 20), .012, .002, .004), 'iron', b)
    # the blade is held by two clamps with a bolt right through
    D_ = F.to_3x3()
    for p, h in (((-.078, -.0445, .255), .060), ((-.099, -.0525, .080), .066)):
        X = look(A(*p), D_ @ Vector((0, -1, 0)), D_ @ Vector((-.22, 0, -1)))
        r.add(bracket([(-.0125, -h / 2, .004), (.0125, -h / 2, .004), (.0125, h / 2, .004), (-.0125, h / 2, .004)], .034, .0030), 'cast', b, xf=X)
        for s in (1, -1):
            r.add(P.bolt(.0165, 'hex'), None, b, xf=X @ M((0, .012, .017 * s), (0 if s > 0 else 180, 0, 0)))
    # shackle at the wrist: the other end of the old chain
    r.add(band(.062, .058, L * .905, L * .990, .016, F), 'scale', b)
    r.add(lathe([(0, -.012), (.013, -.012, .002), (.013, .014, .003), (0, .014)], 24), 'steel', b, xf=F @ look(Vector((.012, -.060, L * .948)), (0, -1, 0)))
    t = 'forearm_twist_L'
    r.add(lathe([(0, L * .94), (.036, L * .94), (.036, L * 1.0, .003), (0, L * 1.0)], 40), 'steel', t, xf=F)
    r.add(P.bellows(F @ Vector((0, 0, L * .985)), F @ Vector((0, 0, L + .022)), (t, 'hand_L'), (.035, .036), 3, .14, (.032, .035)), module='arm_L')


def finger(L, r0, r1, bone, kind, reach=1.0):
    """Forged phalanx along +Z, back towards -Y; the last one is a ground claw."""
    g = Group()
    X = M(rot=(0, 90, 0))
    n = 40 if Q.radial >= 1 else 12
    g.add(geo.lathe([(0, -r0 * .92), (r0 * .86, -r0 * .92), (r0 * .98, -r0 * .76), (r0 * .98, r0 * .76), (r0 * .86, r0 * .92), (0, r0 * .92)] if Q.radial >= 1 else [(0, -r0 * .92), (r0 * .98, -r0 * .92), (r0 * .98, r0 * .92), (0, r0 * .92)], n, False), 'iron', xf=X)
    if Q.radial >= 1:
        for s in (1, -1):
            g.add(geo.lathe([(0, 0), (r0 * .36, 0), (r0 * .42, r0 * .10), (0, r0 * .16)], 24, False), 'steel', xf=X @ M((0, 0, r0 * .91 * s), (0 if s > 0 else 180, 0, 0)))
    if kind == 'tip':
        l = L * reach
        # socket, then the claw: thick back, sharp inside, curved to the palm (+Y)
        c = Form([ring(r0 * .25, r0 * .74, r0 * .74, r0 * .70, nf=3, nb=3), ring(L * .46, r0 * .86, r0 * .86, r0 * .84, nf=3, nb=3), ring(L * .66, r0 * .72, r0 * .72, r0 * .74, nf=2.6, nb=2.6)])
        g.add(body(c, 0, 1, r1 * .14), 'iron')
        g.add(talon([(0, -r0 * .10, L * .30), (0, -r0 * .30, l * .42), (0, -r0 * .02, l * .74), (0, r0 * .90, l * 1.02)], [(0, r0 * 1.62), (.35, r0 * 1.50), (.70, r0 * .92), (1, .0026)], [(0, r0 * 1.28), (.4, r0 * 1.10), (.75, r0 * .62), (1, .0022)], (0, 1, 0), n=6), 'blade')
    else:
        end = L - r1 * .20
        c = Form([ring(r0 * .30, r0 * .74, r0 * .74, r0 * .64, nf=3.2, nb=3.2), ring(end * .40, r0 * .80, r0 * .80, r0 * .74, nf=3.4, nb=3.4), ring(end * .80, r1 * .80, r1 * .80, r1 * .72, nf=3, nb=3), ring(end, r1 * .60, r1 * .60, r1 * .56, nf=2.6, nb=2.6)])
        g.add(body(c, 0, 1, r1 * .12), 'dark')
        o = [(.20, .585, r0 * .2, r0 * .2), (.20, .915, r0 * .2, r0 * .2), (.88, .895, r0 * .2, r0 * .3), (.97, .75, r0 * .2, 0), (.88, .605, r0 * .2, r0 * .3)]
        g.add(plate(c, o, r0 * .36, r0 * .04, r0 * .15), 'armor_hard')
    return Group([(a, m, bone) for a, m, _ in g.items])


def hand(r, S):
    b, F, p = 'hand_L', S.frame('hand_L'), S.p
    A, sp = p['palm'], p['finger_spread']
    W = sp * 1.98
    B = Form([ring(.004, W * .54, W * .54, .021, .023, 2.8, 2.8), ring(A * .30, W * .78, W * .74, .024, .026, 3.2, 3.2), ring(A * .66, W * .96, W * .94, .022, .025, 3.4, 3.4), ring(A * .94, W * .99, W * .98, .017, .019, 3.6, 3.6)], F)
    r.add(body(B, 0, 1, .005), 'dark', b)
    # back of the hand: one hammered sheet that stands over the knuckles
    r.add(forged(B, line([(.06, .600), (.01, .75), (.06, .900)], [(.06, .900), (.45, .970), (.80, .975)], [(.80, .975), (.90, .75), (.80, .525)], [(.80, .525), (.45, .530), (.06, .600)], r=.006), .0095, .004, .0040), 'armor_hard', b)
    r.add(P.bolts_on(B, [(.30, .66), (.30, .84)], .012, 'rivet', .0130), None, b)
    r.add(plate(B, oval(.14, .86, .08, .42, 3.2, 28), .0034, -.0003, .0012), 'leather', b)
    r.add(lathe([(0, -.018), (.0310, -.018, .003), (.0340, 0, .004), (.0300, .016, .003), (0, .016)], 40), 'steel', b, xf=F @ Matrix.Diagonal((1, .86, 1, 1)))
    for i, f in enumerate(('index', 'middle', 'ring', 'pinky')):
        rf = sp * .475 * (1.0, 1.04, .98, .88)[i]
        for j in (1, 2, 3):
            n = f'{f}_{j:02d}_L'
            q = 1 - .06 * (j - 1)
            r.add(finger(S.length(n), rf * q, rf * q * .95, n, ('near', 'mid', 'tip')[j - 1], CLAW), xf=S.frame(n))
    for j in (1, 2, 3):
        n = f'thumb_{j:02d}_L'
        q = 1.16 - .07 * (j - 1)
        r.add(finger(S.length(n), sp * .475 * q, sp * .475 * q * .95, n, ('near', 'mid', 'tip')[j - 1], CLAW * .92), xf=S.frame(n) @ M(rot=(0, 0, -90)))


CLAW = 2.15                                                                # length of the last claw in bone lengths


def arms(r, S):
    drives(r, S), great(r, S), bare(r, S), upperarm(r, S), forearm(r, S), hand(r, S)
