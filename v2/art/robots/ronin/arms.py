"""RONIN's shoulder, arm, blade and hand (left side; the kit mirrors; the blade is right only)."""
from lac import *

J_ = J


def arm_axes():
    q = math.radians(32)
    return Vector((0, math.sin(q), -math.cos(q))), Vector((0, math.cos(q), math.sin(q)))       # down the arm, outwards


def shoulder(r, S):
    sj, c, pb = S.head('upperarm_L'), 'clavicle_L', 'pauldron_L'
    F = S.frame('upperarm_L')
    r.add(sweep(curve([(-.012, .070, sj.z - .010), (-.008, .135, sj.z - .002), (0, sj.y - .040, sj.z)], 8), ngon(28 if Q.radial >= 1 else 12, .046), up=(0, 0, 1)), 'frame', c)
    with coarse(36, .8):
        r.add(P.drive(.060, .092, 6, 'cast', 'steel'), None, c, xf=M((0, sj.y - .044, sj.z), (-90, 0, 0)))
    r.add(P.actuator(S, 'shoulder', .0105, .42), None)
    # cap: a domed sheet over the joint; it turns with the arm by 70 %
    d, dz = column([(-.094, dict(front=.030, back=.030, left=.040, right=.014, nf=2.2)), (-.084, dict(front=.062, back=.062, left=.055, right=.044, nf=2.2)), (-.058, dict(front=.087, back=.087, left=.062, right=.070, nf=2.3)),
                    (-.015, dict(front=.102, back=.102, left=.070, right=.084, nf=2.5)), (.040, dict(front=.110, back=.110, left=.070, right=.092, nf=2.7))], F)
    r.lofts['d'] = d
    o = line([(dz(-.086), .600), (dz(-.089), .750), (dz(-.086), .900)], [(dz(-.086), .900), (dz(-.050), .945), (dz(.030), .935)], [(dz(.030), .935), (dz(.034), .75), (dz(.030), .565)], [(dz(.030), .565), (dz(-.050), .555), (dz(-.086), .600)], r=.010)
    r.add(lame(d, o, lift=.008, thickness=.0064), 'armor', pb)
    r.add(plate(d, line([(dz(-.080), .620), (dz(-.084), .750), (dz(-.080), .880)], [(dz(-.080), .880), (dz(-.050), .930), (dz(.024), .920)], [(dz(.024), .920), (dz(.026), .75), (dz(.024), .580)], [(dz(.024), .580), (dz(-.050), .570), (dz(-.080), .620)], r=.008), .004, .001, .001), 'dark', pb)
    r.add(studs(d, [(dz(-.052), .665), (dz(-.052), .835)], .015, .0146), None, pb)
    # hanging shield: three lames on cords, each on its own hinge
    H = [(.022, .108), (.096, .176), (.164, .246)]
    for i, (z0, z1) in enumerate(H):
        bn = f'x_sode_{i + 1:02d}_L'
        w = .102 + .004 * i
        out = .096 + .008 * i
        g, gz = column([(z0, dict(front=w - .003, back=w - .003, left=.05, right=out, nf=3.2)), (z0 + .018, dict(front=w, back=w, left=.05, right=out + .003, nf=3.2)), (z1, dict(front=w + .004, back=w + .004, left=.05, right=out + .012, nf=3.2))], F, pad=.006)
        l = .008 - .008 * i
        r.add(lame(g, line([(0, .590), (0, .750), (0, .910)], [(0, .910), (1, .912)], [(1, .912), (1.0, .750), (1, .588)], [(1, .588), (0, .590)], r=.010), lift=l, thickness=.0056), 'armor_out', bn, module='pauldron_L')
        r.add(lacing(g, [(.15, v) for v in (.640, .750, .860)], L=.036, h=l + .0165, drop=.0106), None, bn, module='pauldron_L')
        r.lofts['s%d' % i] = (g, gz, l)
        p = S.head(bn)
        r.add(lathe([(0, -.080), (.0050, -.080, .001), (.0050, .080, .001), (0, .080)], 14), 'steel', bn, 'pauldron_L', xf=look(p, (1, 0, 0)))
    r.add(plate(d, [(dz(-.030), .690, .006, .004), (dz(-.030), .810, .006, .004), (dz(.020), .810, .006, .004), (dz(.020), .690, .006, .004)], .012, -.014, .002), 'dark', pb)


def upperarm(r, S):
    b, F, L, sj = 'upperarm_L', S.frame('upperarm_L'), S.length('upperarm_L'), S.head('upperarm_L')
    r.add(ball(.050), 'iron', b, xf=M(sj))
    a, az = column([(L * t, dict(front=f, back=k, left=m, right=l, nf=2.4, nb=2.4)) for t, f, k, m, l in ((.08, .040, .040, .036, .038), (.22, .055, .051, .046, .050), (.42, .059, .053, .050, .053), (.64, .054, .047, .046, .049), (.84, .043, .037, .038, .039), (.93, .037, .034, .035, .035))], F)
    r.add(body(a, 0, 1, .005), 'frame', b)
    # sleeve: three long iron splints on the outside, one lacquered plate over the biceps
    for v0, v1 in ((.640, .705), (.720, .785), (.800, .865)):
        r.add(plate(a, rect(az(L * .20), az(L * .86), v0, v1, .006, .006), .0055, .001, .0020), 'iron', b)
    r.add(lame(a, line([(az(L * .24), -.120), (az(L * .21), 0), (az(L * .24), .150)], [(az(L * .24), .150), (az(L * .47), .135)], [(az(L * .47), .135), (az(L * .51), 0), (az(L * .47), -.110)], [(az(L * .47), -.110), (az(L * .24), -.120)], r=.008), lift=.008), 'armor2', b)
    # below the plate the two tendons that bend the arm: brass sleeves, bright rods
    for v in (-.055, .070):
        q = [np.array(a.point(az(L * t_), v, h_)) for t_, h_ in ((.40, .0040), (.62, .0085), (.70, .0100), (.86, .0130))]
        r.add(pipe([tuple(q[0]), tuple(q[1]), tuple(q[2])], .0098, 'brass', 6), None, b)
        r.add(pipe([tuple(q[1]), tuple(q[2]), tuple(q[3])], .0056, 'chrome', 6), None, b)
        r.add(pipe([tuple(q[2] * .9 + q[3] * .1), tuple(q[2] * .75 + q[3] * .25)], .0118, 'steel', 4), None, b)
    r.add(P.actuator(S, 'elbow', .0110, .42), None)
    r.add(P.lug(S.acts['elbow'][0], F @ Vector((-.030, 0, L * .30)), .012, .010), None, b)
    # elbow: drum in a fork
    G, e = S.frame('forearm_L'), 'forearm_L'
    r.add(pivot(.040, .098, b, e), xf=G @ J)
    for q in (J, JM):
        r.add(bracket([(-.020, -.092, .008), (.020, -.092, .008), (.028, -.010, .012), (.020, .018, .012), (-.020, .018, .012), (-.028, -.010, .012)], .008, .002), 'steel', b, xf=G @ q @ M((0, 0, .042)))
    for s in (1, -1):                                                   # wheel on the forearm, pinion on the upper arm
        r.add(gear(.0330, 14), None, e, xf=G @ look(Vector((0, s * .0570, 0)), (0, s, 0)))
        r.add(gear(.0160, 8, .0066, 'steel', 0), None, b, xf=G @ look(Vector((-.011, s * .0572, -.0470)), (0, s, 0)) @ M(rot=(0, 0, 9)))
    r.add(P.lug(S.acts['elbow'][1], G @ Vector((-.022, 0, S.length('forearm_L') * .22)), .012, .010), None, e)
    r.add(hose([F @ Vector((.030, .034, L * .60)), F @ Vector((.048, .040, L * .82)), G @ Vector((.052, .040, .020)), G @ Vector((.034, .036, .070))], .0060, (b, e), 'braided'))


def forearm(r, S):
    b, F, L = 'forearm_L', S.frame('forearm_L'), S.length('forearm_L')
    f, fz = column([(L * t, dict(front=a, back=k, left=m, right=l, nf=2.1, nb=2.1)) for t, a, k, m, l in ((.10, .040, .040, .036, .038), (.22, .052, .050, .047, .050), (.38, .0575, .0545, .051, .055), (.60, .053, .050, .047, .051), (.80, .045, .042, .040, .043), (.95, .038, .036, .036, .037))], F)
    r.lofts['f'], r.lofts['fz'] = f, fz
    r.add(body(inner(f, .004), 0, 1, .004), 'frame', b)
    # sleeve armour: one calm shell outside, flared over the elbow, a narrow one along the inside
    U = lambda t: fz(L * t)
    o = line([(U(.115), -.360), (U(.085), -.250), (U(.115), -.130), (U(.17), .035)], [(U(.17), .035), (U(.55), .050), (U(.93), .040)], [(U(.93), .040), (U(.95), -.18), (U(.93), -.390)], [(U(.93), -.390), (U(.55), -.395), (U(.115), -.360)], r=.009)
    g, gz = column([(L * t, dict(front=a, back=k, left=m, right=l, nf=1.9, nb=2.1)) for t, a, k, m, l in ((.06, .056, .050, .044, .066), (.18, .060, .052, .049, .0610), (.38, .0605, .0545, .052, .0590), (.60, .056, .050, .048, .0550), (.80, .048, .042, .041, .0475), (.97, .044, .040, .039, .0440))], F)
    U = lambda t: gz(L * t)
    o = line([(U(.115), -.360), (U(.080), -.250), (U(.115), -.130), (U(.17), .035)], [(U(.17), .035), (U(.55), .050), (U(.93), .040)], [(U(.93), .040), (U(.95), -.18), (U(.93), -.390)], [(U(.93), -.390), (U(.55), -.395), (U(.115), -.360)], r=.009)
    r.lofts['g'] = g
    r.add(lame(g, o, lift=.004, thickness=.0064), 'armor', b)
    r.add(plate(g, line([(U(.16), -.330), (U(.135), -.250), (U(.16), -.120), (U(.20), .010)], [(U(.20), .010), (U(.90), .015)], [(U(.90), .015), (U(.90), -.360)], [(U(.90), -.360), (U(.16), -.330)], r=.006), .0035, .0002, .001), 'dark', b)
    r.add(studs(g, [(U(.22), -.250), (U(.84), -.250), (U(.84), -.050)], .013, .0122), None, b)
    r.add(lame(f, line([(U(.24), .115), (U(.21), .20), (U(.24), .300)], [(U(.24), .300), (U(.90), .290)], [(U(.90), .290), (U(.90), .120)], [(U(.90), .120), (U(.24), .115)], r=.008), lift=.003), 'armor2', b)
    r.add(plate(f, rect(U(.30), U(.88), .395, .500, .006, .006), .0060, .000, .0020), 'iron', b)
    # wrist
    r.add(band(.0405, .0400, L * .945, L * .972, .010, F), 'gold', b)
    t = 'forearm_twist_L'
    r.add(lathe([(0, L * .94), (.0300, L * .94), (.0300, L * .985, .003), (0, L * .985)], 40), 'steel', t, xf=F)
    r.add(P.bellows(F @ Vector((0, 0, L * .968)), F @ Vector((0, 0, L + .016)), (t, 'hand_L'), (.0275, .0290), 4, .10, (.0250, .0285)), module='arm_L')


PIV = (-.066, .010, .855)                                                 # blade pivot in the forearm frame, z in lengths


def blade_line(S, side='R'):
    """Back of the blade: from the pivot at the wrist along the forearm and out behind the elbow (forearm frame)."""
    L = S.length('forearm_L')
    return [(-.066, .010, L * .905), (-.0725, .008, L * .60), (-.080, .004, L * .25), (-.093, -.002, -L * .15), (-.113, -.008, -L * .52)]


def blade(r, S):
    """One edge along the right forearm. It rides in an iron rail, turns about a pin at the wrist and swings out for
    the cut; the point stands behind the elbow. Asymmetric: only the right arm carries it."""
    b, k, F, L = 'forearm_R', 'x_fang_blade_R', S.frame('forearm_R'), S.length('forearm_R')
    hi = Q.radial >= 1
    # rail: two cheeks with a slot, bolted to the back of the sleeve
    for y in (.0125, -.0125):
        r.add(bracket([(-.036, L * .14, .008), (-.040, L * .92, .008), (-.070, L * .945, .010), (-.079, L * .86, .012), (-.080, L * .60, .010), (-.066, L * .52, .010), (-.070, L * .30, .010), (-.078, L * .16, .010), (-.058, L * .10, .008)], .0075, .0020), 'iron', b, mirror=False,
              xf=F @ M((0, .009 + y, 0)) @ Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1))))
    for z in (.24, .72):
        r.add(P.bolt(.012, 'hex'), None, b, mirror=False, xf=F @ look(Vector((-.055, -.008, L * z)), (0, -1, 0)))
    pv = F @ Vector((PIV[0], .009, L * PIV[2]))
    ax = F.to_3x3() @ Vector((0, 1, 0))
    r.add(lathe([(0, -.0225), (.0125, -.0225, .002), (.0125, .0225, .002), (0, .0225)], 32), 'gold', b, mirror=False, xf=look(pv, ax))
    # blade
    pts = blade_line(S)
    c = np.asarray(curve(pts, 16 if hi else 6))
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
    t = d / d[-1]
    T = np.gradient(c, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    X = np.cross([0, 1., 0], T)
    X /= np.linalg.norm(X, axis=1, keepdims=True)
    X = X * (-1 if X[0][0] > 0 else 1)                                      # out of the back of the arm: the edge
    Y = np.cross(T, X)
    w = np.interp(t, [0, .05, .60, .86, .95, 1], [.034, .038, .040, .038, .022, .0010])
    e0 = np.interp(t, [0, .86, .95, 1], [0, 0, .0045, .0165])               # the back drops to the point
    #   chord 0 = back, 1 = edge: back, ridge line at .62, edge
    pr = [(0, .0032), (.10, .0040), (.60, .0036), (1.0, .00025)]
    pr = pr + [(x, -y) for x, y in pr[::-1]]
    V, E_ = [], []
    for i in range(len(c)):
        V.append(c[i] + np.outer([(e0[i] + x * w[i]) for x, _ in pr], X[i]) + np.outer([y * (1 if t[i] < .8 else np.interp(t[i], [.8, 1], [1, .12])) for _, y in pr], Y[i]))
        E_.append([x for x, _ in pr])
    V, m = np.concatenate(V), len(pr)
    F_ = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(len(c) - 1) for j in range(m)] + [tuple(reversed(range(m)))]
    g = Geo(V, F_, True)
    f = F_[2]
    if np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[1]]) @ (V[list(f)].mean(0) - c[0] - X[0] * .02) < 0:
        g.f = [q[::-1] for q in g.f]
    g.edge = np.concatenate(E_)
    r.add(g, 'blade', k, 'arm_R', mirror=False, xf=F)
    # collar at the root and the lever of the drive
    q = Vector(c[2 if hi else 1])
    Hb = Matrix((Vector(X[2]), Vector(Y[2]), Vector(T[2]))).transposed().to_4x4()
    Hb.translation = q
    r.add(prism([(-.004, -.0062), (.044, -.0052), (.044, .0052), (-.004, .0062)], .024, .0012), 'gold', k, 'arm_R', mirror=False, xf=F @ Hb)
    r.add(lathe([(0, -.0075), (.0165, -.0075, .001), (.0165, .0075, .001), (0, .0075)], 40), 'steel', k, 'arm_R', mirror=False, xf=look(pv, ax))
    r.lofts['blade'] = (pv, ax)


def finger(L, r0, r1, bone, kind):
    """Iron phalanx along +Z, back towards -Y: a drum at the joint, a ridged cover over the back."""
    g = Group()
    X = M(rot=(0, 90, 0))
    n = 40 if Q.radial >= 1 else 12
    g.add(geo.lathe([(0, -r0 * .90), (r0 * .84, -r0 * .90), (r0 * .95, -r0 * .76), (r0 * .95, r0 * .76), (r0 * .84, r0 * .90), (0, r0 * .90)] if Q.radial >= 1 else [(0, -r0 * .90), (r0 * .95, -r0 * .90), (r0 * .95, r0 * .90), (0, r0 * .90)], n, False), 'iron', xf=X)
    if Q.radial >= 1:
        for s in (1, -1):
            g.add(geo.lathe([(0, 0), (r0 * .34, 0), (r0 * .40, r0 * .10), (0, r0 * .14)], 24, False), 'bolt', xf=X @ M((0, 0, r0 * .89 * s), (0 if s > 0 else 180, 0, 0)))
    tip = kind == 'tip'
    end = L * 1.22 if tip else L - r1 * .15
    c = Form([ring(r0 * .30, r0 * .70, r0 * .70, r0 * .62, nf=3.2, nb=3.2), ring(end * .40, r0 * .78, r0 * .78, r0 * .72, nf=3.4, nb=3.4), ring(end * .80, r1 * (.60 if tip else .78), r1 * (.60 if tip else .78), r1 * (.60 if tip else .70), nf=3, nb=3), ring(end, r1 * (.26 if tip else .60), r1 * (.26 if tip else .60), r1 * (.26 if tip else .56), nf=2.6, nb=2.6)])
    g.add(body(c, 0, 1, r1 * .12), 'dark')
    o = [(.24, .60, r0 * .2, r0 * .2), (.24, .90, r0 * .2, r0 * .2), (.86, .89, r0 * .2, r0 * .3), (.86, .61, r0 * .2, r0 * .3)]
    g.add(plate(c, o, r0 * .30, r0 * .04, r0 * .12), 'iron' if kind != 'near' else 'armor')
    if Q.grooves:
        g.add(plate(c, oval(.16, .90, .12, .38, 3, 20), r0 * .12, -r0 * .02, r0 * .05), 'rubber')
    return Group([(a, m, bone) for a, m, _ in g.items])


def hand(r, S):
    b, F, p = 'hand_L', S.frame('hand_L'), S.p
    A, sp = p['palm'], p['finger_spread']
    W = sp * 1.98
    B = Form([ring(.004, W * .50, W * .50, .016, .018, 2.8, 2.8), ring(A * .30, W * .74, W * .70, .018, .020, 3.2, 3.2), ring(A * .66, W * .94, W * .92, .0165, .0190, 3.4, 3.4), ring(A * .94, W * .98, W * .97, .0130, .0145, 3.6, 3.6)], F)
    r.lofts['H'] = B
    r.add(body(B, 0, 1, .004), 'dark', b)
    # back of the hand: lacquered guard, its front edge stands over the knuckles
    r.add(lame(B, line([(.06, .600), (.02, .75), (.06, .900)], [(.06, .900), (.45, .965), (.80, .970)], [(.80, .970), (.83, .75), (.80, .530)], [(.80, .530), (.45, .535), (.06, .600)], r=.006), thickness=.0050, lift=.003, groove=(.0050, .0022, .0012)), 'armor', b)
    r.add(plate(B, line([(.855, .545), (.850, .75), (.855, .955)], [(.855, .955), (.995, .950)], [(.995, .950), (1.0, .75), (.995, .550)], [(.995, .550), (.855, .545)], r=.005), .0088, .0008, .0030), 'steel', b)
    r.add(plate(B, oval(.14, .86, .08, .42, 3.2, 28), .0024, -.0003, .0009), 'leather', b)
    r.add(lathe([(0, -.014), (.0240, -.014, .003), (.0265, 0, .004), (.0235, .012, .003), (0, .012)], 40), 'steel', b, xf=F @ Matrix.Diagonal((1, .86, 1, 1)))
    for i, f in enumerate(('index', 'middle', 'ring', 'pinky')):
        rf = sp * .470 * (1.0, 1.03, .98, .88)[i]
        for j in (1, 2, 3):
            n = f'{f}_{j:02d}_L'
            q = 1 - .07 * (j - 1)
            r.add(finger(S.length(n), rf * q, rf * q * .94, n, ('near', 'mid', 'tip')[j - 1]), xf=S.frame(n))
    for j in (1, 2, 3):
        n = f'thumb_{j:02d}_L'
        q = 1.16 - .08 * (j - 1)
        r.add(finger(S.length(n) * (1, 1, 1.05)[j - 1], sp * .47 * q, sp * .47 * q * .94, n, ('mid', 'mid', 'tip')[j - 1]), xf=S.frame(n) @ M(rot=(0, 0, -90)))


def arms(r, S):
    shoulder(r, S), upperarm(r, S), forearm(r, S), blade(r, S), hand(r, S)
