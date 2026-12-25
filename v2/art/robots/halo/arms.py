"""HALO's shoulder, arm and hand (left side; the kit mirrors)."""
from organic import *
from trunk import ball, band


def shoulder(r, S):
    sj, c, pb = S.head('upperarm_L'), 'clavicle_L', 'pauldron_L'
    # clavicle: a slim titanium beam into a round drive
    r.add(sweep(curve([(-.010, .062, sj.z - .004), (-.006, .120, sj.z), (0, sj.y - .030, sj.z)], 8), ngon(20 if Q.radial >= 1 else 10, .026), up=(0, 0, 1)), 'frame', c)
    r.add(lathe([(0, -.030), (.036, -.030, .004), (.041, -.018, .003), (.041, .004, .003), (.034, .010, .002), (0, .010)], 56), 'steel', c, xf=M((0, sj.y - .036, sj.z), (-90, 0, 0)))
    r.add(lathe([(.0405, -.010), (.0425, -.010, .0006), (.0425, -.002, .0006), (.0405, -.002)], 56), 'gold', c, xf=M((0, sj.y - .036, sj.z), (-90, 0, 0)))
    r.add(P.actuator(S, 'shoulder', .0080, .42), None)
    # pauldron: a drop of porcelain over the joint, its tail runs down the arm
    q = math.radians(32)
    e1, e2 = Vector((0, -math.sin(q), math.cos(q))), Vector((0, math.cos(q), math.sin(q)))
    G = Matrix((e2, e1, Vector((1, 0, 0)))).transposed().to_4x4()
    G.translation = sj + e1 * .016                       # room for the arm: the shell follows it by 70 % only
    rows = []
    for a in np.linspace(-1.36, 1.36, 11):
        k, z = math.cos(a), .088 * math.sin(a)
        rows.append(ring(z, .078 * k ** .80, .050 * k, .074 * k ** .85, .180 * k ** 1.2, nf=1.80, nb=2.2, k=24))
    p = Form(rows, G)
    r.lofts['p'] = p
    o = _drop(p)
    # the shell is one piece with a gold joint where the tail may break away
    e = [(.02, .30), (.02, .30)]
    sm = [(-.10, -.100), (.22, -.084), (.5, -.050), (.78, -.084), (1.10, -.100)]
    sm_ = np.array(sm)
    split = lambda s_: _halve(o, lambda u: float(np.interp(u, sm_[:, 0], sm_[:, 1])), s_, .0030 / .5)
    for s_ in (1, -1):
        r.add(shell(p, split(s_), thickness=.0064, lift=.002), 'armor', pb)
    r.add(seam(p, [(.115, -.093), (.22, -.084), (.5, -.050), (.78, -.084), (.885, -.093)], .0044, .0062), 'gold', pb)
    r.add(plate(p, [(u * .80 + .10, v * .80 + .004, .002) for u, v in [q_[:2] for q_ in o]], .0016, .0074, .0006, back=None), 'armor', pb) if False else None
    r.add(shell(p, [(u * .90 + .05, v * .93 - .005) for u, v in [q[:2] for q in o]], thickness=.004, lift=-.0035, bevel=.001, gap=0), 'dark', pb)
    # inner lame: closes the space between shell and joint
    k = inner(p, .012)
    r.add(plate(k, [(.5 + (u - .5) * 1.0, v * (.42 if v < 0 else .98) + (.02 if v < 0 else .045 * v / .3), .002) for u, v in [q_[:2] for q_ in o]], .0045, .001, .0018), 'armor2', pb)
    r.add(pins(p, [(.24, .10), (.76, .10)], h=.0084), None, pb)
    r.add(lathe([(0, 0), (.0150, 0), (.0150, .0022, .0007), (.0125, .0032, .0006), (.0115, .0022), (.0060, .0022), (0, .0030)], 40), 'gold', pb, xf=p.frame(.5, .075, .0082))
    r.add(sweep(curve([sj + Vector((0, .0, 0)), sj + e2 * .045 + e1 * .004], 4), ngon(10, .011), up=(1, 0, 0)), 'steel', pb)


def _halve(o, f, side, gap):
    """Part of an outline on one side of the curve v = f(u); side 1 = above."""
    k = lambda q: (q[1] - f(q[0])) * side - gap / 2
    P_, new = [], []
    for a, b in zip(o, o[1:] + o[:1]):
        if k(a) >= 0:
            P_.append(tuple(a))
        if k(a) * k(b) < 0:
            w = k(a) / (k(a) - k(b))
            P_.append((a[0] + (b[0] - a[0]) * w, a[1] + (b[1] - a[1]) * w, .004))
            new.append(len(P_) - 1)
    i, j = new
    run = lambda p, q: [(float(u), f(u) + side * gap / 2, .002) for u in np.linspace(p[0], q[0], 12 if Q.radial >= 1 else 7)[1:-1]]
    return P_[:j] + run(P_[i], P_[j]) + P_[j:] if j == i + 1 else P_ + run(P_[-1], P_[0])


def _drop(p):
    k = 44 if Q.radial >= 1 else 26
    a = np.arange(k) * TAU / k
    out = []
    for t in a:
        c, s = math.cos(t), math.sin(t)
        x, y = math.copysign(abs(c) ** .86, c), math.copysign(abs(s) ** .86, s)
        # y > 0: over the top towards the neck, y < 0: tail
        w = 1 - .62 * max(0, -y) ** 1.7
        out.append((.5 + .482 * x * w, .010 + (.300 * y if y > 0 else .212 * y), .002))
    return out


def upperarm(r, S):
    b, F, L, sj = 'upperarm_L', S.frame('upperarm_L'), S.length('upperarm_L'), S.head('upperarm_L')
    r.add(ball(.034), 'steel', b, xf=M(sj))
    a = Form([ring(L * t, f, k, m, l) for t, f, k, m, l in ((.06, .034, .034, .031, .034), (.20, .041, .041, .038, .037), (.40, .0465, .0455, .0410, .0405), (.62, .0440, .0420, .0390, .0405), (.80, .0375, .0355, .0350, .0365), (.93, .0325, .0310, .0320, .0325))], F)
    ai = inner(a, .006)
    r.add(body(ai, 0, 1, .004), 'lattice', b)
    r.add(lattice(ai, .04, .96, 0, 1, .0105), None, b)
    r.add(ribs(ai, .26, .84, .385, .565, 7, .45, .004), None, b)
    # one closed tube with a single seam on the inside, cut away at the back over the triceps cylinder
    o = line([(.49, -.42), (.478, -.25), (.468, 0), (.468, .20), (.475, .33)], [(.475, .33), (.60, .345), (.84, .33)], [(.84, .33), (.845, .15), (.835, 0), (.845, -.20), (.84, -.42)], [(.84, -.42), (.60, -.435), (.49, -.42)], r=.006)
    r.add(shell(a, o), 'armor', b)
    r.add(pins(a, [(.79, -.24), (.79, .10)], h=.0092), None, b)
    r.add(inlay(a, patch(a, .62, -.12, .060, .046, .012, .001), .0092), None, b)
    r.add(band(.0375, .0365, L * .875, L * .895, .008, F), 'gold', b)
    r.add(P.actuator(S, 'elbow', .0085, .42), None)
    # elbow: ball in a fork, gold caps
    G, e = S.frame('forearm_L'), 'forearm_L'
    r.add(lathe([(0, -.030), (.026, -.030, .003), (.031, -.020, .006), (.031, .020, .006), (.026, .030, .003), (0, .030)], 56), 'frame', e, xf=G @ J)
    for q in (J, JM):
        r.add(bracket([(-.013, -.074, .006), (.013, -.074, .006), (.0225, -.004, .012), (.016, .016, .012), (-.016, .016, .012), (-.0225, -.004, .012)], .0065, .0018), 'steel', b, xf=G @ q @ M((0, 0, .0355)))
        r.add(lathe([(0, 0), (.0170, 0, .0008), (.0170, .0040, .0012), (.0135, .0050, .0008), (.0125, .0040), (.0050, .0040), (0, .0046)], 40), 'gold', b, xf=G @ q @ M((0, 0, .0385)))


def forearm(r, S):
    b, F, L = 'forearm_L', S.frame('forearm_L'), S.length('forearm_L')
    f = Form([ring(L * t, a, k, m, l, nf=1.8, nb=1.8, k=16) for t, a, k, m, l in ((.09, .034, .036, .033, .035), (.20, .045, .050, .0425, .0465), (.36, .0490, .0545, .0455, .0500), (.56, .0450, .0480, .0420, .0455), (.78, .0360, .0360, .0345, .0360), (.96, .0275, .0265, .0275, .0280))], F)
    r.lofts['f'] = f
    fi = inner(f, .006)
    r.add(body(fi, 0, 1, .004), 'lattice', b)
    r.add(lattice(fi, .04, .96, 0, 1, .0105), None, b)
    r.add(ribs(fi, .14, .92, .150, .210, 9, .5, .0035), None, b)
    # vambrace: open only along the inner arm; the rear edge runs out into the elbow blade
    o = line([(.15, -.40), (.14, -.25), (.17, -.08), (.20, .06), (.23, .15)], [(.23, .15), (.55, .165), (.935, .15)], [(.935, .15), (.95, 0), (.95, -.25), (.935, -.45)], [(.935, -.45), (.55, -.455), (.15, -.40)], r=.006)
    e = [(.66, -.50), (.60, -.30), (.50, -.10), (.46, .20)]
    for q in cut(o, e, .0030 / L):
        r.add(shell(f, q), 'armor', b)
    r.add(pins(f, [(.20, -.16), (.88, -.02), (.88, -.33)], h=.0092), None, b)
    r.add(slits(f, .30, -.235, 3, .010, l=.026, h=.0092), None, b)
    r.add(seam(f, [(.645, -.44), (.60, -.30), (.50, -.10), (.462, .155)], .0042, .0066), 'gold', b)
    o = line([(.24, .205), (.20, .28), (.17, .36), (.145, .455)], [(.145, .455), (.17, .515), (.55, .505), (.935, .505)], [(.935, .505), (.945, .36), (.935, .200)], [(.935, .200), (.55, .215), (.24, .205)], r=.005)
    r.add(shell(f, o), 'armor2', b)
    # elbow blade: the wing again, in small; the forearm ends in it
    r.add(vane([F @ Vector((-.047, -.006, L * .74)), F @ Vector((-.064, -.008, L * .46)), F @ Vector((-.080, -.009, L * .12)), F @ Vector((-.094, -.010, -L * .44))],
               [(0, .003, .003, .0018), (.20, .019, .012, .0050), (.48, .027, .022, .0066), (.78, .016, .017, .0044), (1, .0014, .002, .0010)], tuple(F.to_3x3() @ Vector((1, 0, 0)))), None, b)
    r.add(band(.0295, .0300, L * .955, L * .975, .008, F), 'gold', b)
    t = 'forearm_twist_L'
    r.add(lathe([(0, L * .94), (.0235, L * .94), (.0235, L * .985, .002), (0, L * .985)], 40), 'steel', t, xf=F)
    r.add(P.bellows(F @ Vector((0, 0, L * .97)), F @ Vector((0, 0, L + .016)), (t, 'hand_L'), (.0205, .0215), 4, .10, (.019, .021)), module='arm_L')


def _bl(a, b, t):
    return lens(a, b, t)


def finger(L, r0, r1, bone, kind):
    """One phalanx along +Z, back towards -Y. Slim shell over a dark core, gold pin at the joint."""
    g = Group()
    X = M(rot=(0, 90, 0))
    n = 20 if Q.radial >= 1 else 12
    g.add(geo.lathe([(0, -r0 * .86), (r0 * .80, -r0 * .86), (r0 * .92, -r0 * .70), (r0 * .92, r0 * .70), (r0 * .80, r0 * .86), (0, r0 * .86)] if Q.radial >= 1 else [(0, -r0 * .86), (r0 * .92, -r0 * .86), (r0 * .92, r0 * .86), (0, r0 * .86)], n * 2 if Q.radial >= 1 else 12, False), 'gold' if kind == 'near' else 'steel', xf=X)
    tip = kind == 'tip'
    if tip:                                              # last joint: a bare titanium claw
        e = L * 1.38
        c = Form([ring(r0 * .30, r0 * .60, r0 * .60, r0 * .66, nf=3, nb=3), ring(e * .30, r0 * .66, r0 * .66, r0 * .76, nf=3, nb=3, y=-r0 * .04), ring(e * .68, r1 * .46, r1 * .46, r1 * .52, nf=2.4, nb=2.4, y=r0 * .02), ring(e, r1 * .10, r1 * .10, r1 * .10, y=r0 * .26)])
        g.add(body(c, 0, 1, r1 * .06), 'steel')
        return Group([(a, m, bone) for a, m, _ in g.items])
    c = Form([ring(r0 * .35, r0 * .68, r0 * .68, r0 * .56, nf=3, nb=3), ring(L * .38, r0 * .74, r0 * .74, r0 * .66, nf=3, nb=3), ring(L * .78, r1 * .74, r1 * .74, r1 * .66, nf=3, nb=3), ring(L - r1 * .15, r1 * .56, r1 * .56, r1 * .52, nf=3, nb=3)])
    g.add(body(c, 0, 1, r1 * .12), 'dark')
    o = line([(.27, .60), (.18, .75), (.27, .90)], [(.27, .90), (.55, .925), (.84, .885)], [(.84, .885), (.95, .75), (.84, .615)], [(.84, .615), (.55, .575), (.27, .60)], r=r0 * .2)
    g.add(plate(c, o, r0 * .24, r0 * .05, r0 * .10), 'armor')
    if Q.grooves:
        g.add(plate(c, oval(.20, .88, .12, .38, 3, 20), r0 * .12, -r0 * .02, r0 * .05), 'rubber')
    return Group([(a, m, bone) for a, m, _ in g.items])


def hand(r, S):
    b, F, p = 'hand_L', S.frame('hand_L'), S.p
    A, sp = p['palm'], p['finger_spread']
    # local X towards the thumb side, +Y palm, -Y back of the hand
    W = sp * 1.98
    B = Form([ring(.006, W * .46, W * .46, .013, .015, 2.6, 2.6), ring(A * .30, W * .70, W * .66, .0145, .0165, 3, 3), ring(A * .66, W * .92, W * .90, .0135, .0155, 3.2, 3.2), ring(A * .93, W * .96, W * .95, .0105, .0115, 3.4, 3.4)], F)
    r.lofts['H'] = B
    r.add(body(B, 0, 1, .003), 'dark', b)
    back = line([(.12, .60), (.07, .75), (.12, .90)], [(.12, .90), (.45, .955), (.82, .965)], [(.82, .965), (.845, .86), (.85, .75), (.845, .64), (.82, .535)], [(.82, .535), (.45, .545), (.12, .60)], r=.004)
    r.add(shell(B, back, thickness=.0042, lift=.002), 'armor', b)
    # striking bar across the knuckles, bare titanium
    r.add(plate(B, line([(.875, .555), (.865, .75), (.875, .945)], [(.875, .945), (.985, .940)], [(.985, .940), (.995, .75), (.985, .560)], [(.985, .560), (.875, .555)], r=.004), .0075, .0005, .0026), 'steel', b)
    r.add(plate(B, oval(.14, .86, .08, .42, 3.2, 28), .0022, -.0003, .0009), 'rubber', b)
    r.add(lathe([(0, -.012), (.0205, -.012, .003), (.0225, 0, .004), (.0200, .010, .003), (0, .010)], 40), 'steel', b, xf=F @ Matrix.Diagonal((1, .86, 1, 1)))
    for i, f in enumerate(('index', 'middle', 'ring', 'pinky')):
        rf = sp * .465 * (1.0, 1.03, .98, .88)[i]
        for j in (1, 2, 3):
            n = f'{f}_{j:02d}_L'
            q = 1 - .08 * (j - 1)
            r.add(finger(S.length(n), rf * q, rf * q * .93, n, ('near', 'mid', 'tip')[j - 1]), xf=S.frame(n))
    for j in (1, 2, 3):
        n = f'thumb_{j:02d}_L'
        q = 1.12 - .09 * (j - 1)
        r.add(finger(S.length(n) * (1, 1, 1.15)[j - 1], sp * .46 * q, sp * .46 * q * .93, n, ('mid', 'near', 'tip')[j - 1]), xf=S.frame(n) @ M(rot=(0, 0, -90)))


def arms(r, S):
    shoulder(r, S), upperarm(r, S), forearm(r, S), hand(r, S)
