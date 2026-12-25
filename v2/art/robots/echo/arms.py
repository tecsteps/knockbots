"""ECHO's shoulder, arm and hand (left side; the kit mirrors). Thin arms on purpose: she fights with her feet."""
from shape import *


def shoulder(r, S):
    sj, c, pb = S.head('upperarm_L'), 'clavicle_L', 'pauldron_L'
    r.add(sweep(curve([(-.008, .056, sj.z - .006), (-.004, .110, sj.z), (0, sj.y - .030, sj.z)], 8), ngon(20 if Q.radial >= 1 else 9, .026), up=(0, 0, 1)), 'frame', c)
    r.add(lathe([(0, -.028), (.034, -.028, .004), (.039, -.016, .003), (.039, .006, .003), (.032, .012, .002), (0, .012)], 56), 'steel', c, xf=M((0, sj.y - .036, sj.z), (-90, 0, 0)))
    r.add(P.actuator(S, 'shoulder', .0080, .42), None)
    # shoulder pad: a drum cap over the joint, axis outwards and up; white ring, magenta dome, steel boss
    q = math.radians(33)
    e2, dn = Vector((0, math.cos(q), math.sin(q))), Vector((0, math.sin(q), -math.cos(q)))
    G = Matrix((Vector((1, 0, 0)), dn, e2)).transposed().to_4x4()
    G.translation = sj + Vector((0, .004, .002))
    p = Form([ring(.066 * z, .083 * k, .083 * k, .077 * k, .080 * k, nf=2.3, nb=2.3, k=18) for z, k in ((-.12, .985), (.10, 1.0), (.36, .965), (.60, .87), (.80, .71), (.92, .52), (.985, .30))], G)
    r.lofts['p'] = p
    with fine(11, .10, points=5):
        r.add(sleeve(p, .0, .235, .0076, .0, .0030), 'white', pb)
        r.add(sleeve(p, .250, .985, .0076, .0, .0030), 'armor', pb)
    with coarse(30):
        r.add(sleeve(p, .02, .97, .0040, -.0062, .0010), 'polymer', pb)
    r.add(lathe([(0, .042), (.0270, .042), (.0270, .0690, .003), (.0160, .0730, .002), (0, .0730)], 40), 'steel', pb, xf=G)
    r.add(pins(p, [(.13, v) for v in np.arange(8) / 8 + .06], d=.0070, h=.0080), None, pb)
    ring_ = np.linspace(0, 1, 420, endpoint=False)
    r.add(trace(p, np.c_[0 * ring_ + .375, ring_], .0076), None, pb)                          # border line, then a bolted seam front and back
    if Q.radial >= 1:
        for v in (.0, .5):
            r.add(trace(p, np.c_[np.linspace(.40, .955, 90), np.full(90, v + .02)], .0076, .0022, closed=False), None, pb)
        r.add(pins(p, [(.52, .055), (.80, .065), (.52, .555), (.80, .565)], d=.0062, h=.0078), None, pb)
        r.add(slits(p, .70, .75, 3, .0095, l=.026, h=.0078), None, pb)
    r.add(sweep(curve([sj, sj + e2 * .050], 4), ngon(10, .012), up=(1, 0, 0)), 'steel', pb)


def upperarm(r, S):
    b, F, L, sj = 'upperarm_L', S.frame('upperarm_L'), S.length('upperarm_L'), S.head('upperarm_L')
    r.add(ball(.034), 'steel', b, xf=M(sj))
    a = Form([ring(L * t, f, k, m, l, 2.1, 2.2, k=16) for t, f, k, m, l in ((.06, .031, .031, .029, .031), (.20, .038, .038, .035, .036), (.42, .0425, .0420, .0380, .0400), (.64, .0400, .0385, .0365, .0385), (.84, .0335, .0320, .0315, .0330), (.93, .0300, .0290, .0290, .0295))], F)
    # a cast beam carries the load; two half shells stand off it, front seam open for the cable, back open for the ram
    ai = Form([ring(L * t, f, k, w, nf=2.8, nb=2.8, x=x) for t, f, k, w, x in ((.06, .029, .030, .029, 0), (.16, .025, .020, .026, .003), (.34, .021, .014, .023, .006), (.66, .021, .014, .023, .006), (.84, .024, .020, .026, .002), (.93, .028, .028, .028, 0))], F)
    r.add(body(ai, 0, 1, .004), 'cast', b)
    with fine(20, .14, points=3.4):
        o = line([(.335, -.405), (.285, -.25), (.275, -.12), (.300, -.012)], [(.300, -.012), (.58, .004), (.835, -.012)], [(.835, -.012), (.850, -.18), (.825, -.405)], [(.825, -.405), (.58, -.420), (.335, -.405)], r=.006)
        r.add(armour(a, o, d=.0070, thickness=.0062, bevel=.0028), 'armor2', b)
        o = line([(.300, .062), (.285, .20), (.335, .345)], [(.335, .345), (.58, .355), (.825, .345)], [(.825, .345), (.850, .20), (.835, .062)], [(.835, .062), (.58, .078), (.300, .062)], r=.006)
        r.add(armour(a, o, d=.0070, thickness=.0062, bevel=.0028), 'armor2', b)
    for u in (.40, .74):                                                                     # steel straps clamp the halves over the cable
        r.add(plate(a, rect(u - .026, u + .026, -.055, .105, .003), .0030, .0098, .0010), 'steel', b)
        r.add(pins(a, [(u, -.036), (u, .086)], d=.0066, h=.0130), None, b)
    r.add(sleeve(a, .872, .918, .0060, -.0010, .0020), 'guard', b)
    r.add(P.cable([a.point(u, .025, h) for u, h in ((.10, -.004), (.20, .006), (.34, .0035), (.60, .0025), (.80, .0030), (.90, .0085))], .0052, 'braided'), None, b)
    r.add(slits(a, .57, -.215, 3, .0105, l=.030, h=.0104), None, b)
    r.add(P.actuator(S, 'elbow', .0112, .42), None)
    G, e = S.frame('forearm_L'), 'forearm_L'
    r.add(lathe([(0, -.029), (.025, -.029, .003), (.030, -.019, .006), (.030, .019, .006), (.025, .029, .003), (0, .029)], 56), 'frame', e, xf=G @ J)
    for q in (J, JM):
        r.add(bracket([(-.013, -.070, .006), (.013, -.070, .006), (.0215, -.004, .012), (.015, .016, .012), (-.015, .016, .012), (-.0215, -.004, .012)], .0065, .0018), 'dark', b, xf=G @ q @ M((0, 0, .0345)))
        r.add(lathe([(0, 0), (.0170, 0, .0008), (.0170, .0040, .0012), (.0135, .0050, .0008), (.0125, .0040), (.0050, .0040), (0, .0046)], 40), 'steel', b, xf=G @ q @ M((0, 0, .0375)))


def forearm(r, S):
    b, F, L = 'forearm_L', S.frame('forearm_L'), S.length('forearm_L')
    f = Form([ring(L * t, a, k, m, l, nf=2.0, nb=2.1, k=16) for t, a, k, m, l in ((.10, .034, .036, .033, .035), (.24, .044, .049, .0410, .0450), (.42, .0475, .0520, .0440, .0480), (.62, .0460, .0480, .0425, .0460), (.82, .0400, .0400, .0375, .0400), (.95, .0310, .0300, .0310, .0315))], F)
    r.lofts['f'] = f
    fi = inner(f, .006)
    r.add(body(fi, 0, 1, .004), 'core', b)
    r.add(ribs(fi, .16, .88, .160, .225, 8, .5, .0035, mat='frame'), None, b)
    o = line([(.19, .245), (.14, .36), (.12, .5), (.14, .64), (.17, .80), (.20, .95), (.22, 1.04), (.24, 1.135)], [(.24, 1.135), (.55, 1.150), (.93, 1.135)], [(.93, 1.135), (.945, .95), (.945, .60), (.93, .245)], [(.93, .245), (.55, .232), (.19, .245)], r=.007)
    e = [(.66, .20), (.60, .40), (.56, .64), (.62, .90), (.70, 1.18)]
    up, lo = cut(o, e, .0032 / L)
    with fine(15, .11, points=4):
        r.add(armour(f, up), 'white', b)
        lo, rim = cut(lo, [(.868, .20), (.872, .64), (.868, 1.18)], .0030 / L)
        r.add(armour(f, lo, d=.0070), 'armor', b)
    with coarse(26):
        r.add(shell(f, rim, thickness=.0074, bevel=.0026), 'guard', b)
    r.add(hatch(f, line([(.235, .655), (.225, .74), (.245, .835)], [(.245, .835), (.36, .845), (.50, .835)], [(.50, .835), (.485, .75), (.465, .665)], [(.465, .665), (.35, .650), (.235, .655)], r=.005), .0106, 'armor2', [(.265, .680), (.270, .812), (.462, .815), (.440, .690)]), None, b)
    r.add(slits(f, .365, .745, 4, .0095, l=.022, h=.0120), None, b)
    r.add(pins(f, [(.24, .56), (.905, .50), (.905, .95)], d=.0064, h=.0106), None, b)
    t = 'forearm_twist_L'
    r.add(lathe([(0, L * .93), (.0245, L * .93), (.0245, L * .985, .002), (0, L * .985)], 40), 'steel', t, xf=F)
    r.add(P.bellows(F @ Vector((0, 0, L * .97)), F @ Vector((0, 0, L + .016)), (t, 'hand_L'), (.0205, .0215), 4, .10, (.019, .021)), module='arm_L')


def finger(L, r0, r1, bone, kind):
    """One phalanx along +Z, back towards -Y. Slim shell over a dark core, gold pin at the joint."""
    g = Group()
    X = M(rot=(0, 90, 0))
    n = 20 if Q.radial >= 1 else 12
    g.add(geo.lathe([(0, -r0 * .86), (r0 * .80, -r0 * .86), (r0 * .92, -r0 * .70), (r0 * .92, r0 * .70), (r0 * .80, r0 * .86), (0, r0 * .86)] if Q.radial >= 1 else [(0, -r0 * .86), (r0 * .92, -r0 * .86), (r0 * .92, r0 * .86), (0, r0 * .86)], n * 2 if Q.radial >= 1 else 12, False), 'steel', xf=X)
    tip = kind == 'tip'
    if tip:                                              # last joint: a blunt rubber tip in a steel cup
        c = Form([ring(r0 * .30, r0 * .62, r0 * .62, r0 * .66, nf=3, nb=3), ring(L * .34, r0 * .74, r0 * .74, r0 * .76, nf=2.8, nb=2.8), ring(L * .72, r1 * .74, r1 * .72, r1 * .74, nf=2.5, nb=2.5), ring(L * .97, r1 * .56, r1 * .54, r1 * .58, nf=2.2, nb=2.2), ring(L * 1.08, r1 * .20, r1 * .20, r1 * .22)])
        g.add(body(c, 0, 1, r1 * .08), 'rubber')
        return Group([(a, m, bone) for a, m, _ in g.items])
    c = Form([ring(r0 * .35, r0 * .68, r0 * .68, r0 * .56, nf=3, nb=3), ring(L * .38, r0 * .74, r0 * .74, r0 * .66, nf=3, nb=3), ring(L * .78, r1 * .74, r1 * .74, r1 * .66, nf=3, nb=3), ring(L - r1 * .15, r1 * .56, r1 * .56, r1 * .52, nf=3, nb=3)])
    g.add(body(c, 0, 1, r1 * .12), 'dark')
    with few(1.3):
        o = line([(.27, .60), (.18, .75), (.27, .90)], [(.27, .90), (.55, .925), (.84, .885)], [(.84, .885), (.95, .75), (.84, .615)], [(.84, .615), (.55, .575), (.27, .60)], r=r0 * .2)
    with coarse(44):
        g.add(plate(c, o, r0 * .24, r0 * .05, r0 * .10), 'armor2')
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
    r.add(shell(B, back, thickness=.0042, lift=.002), 'white', b)
    # knuckle bar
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
