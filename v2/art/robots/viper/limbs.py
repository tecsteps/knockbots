"""VIPER's shoulders, arms with injector fangs, claws, legs and talons (left side; the kit mirrors)."""
from scales import *


def shoulder(r, S):
    sj, c, pb = S.head('upperarm_L'), 'clavicle_L', 'pauldron_L'
    n = S.length(c)
    y = Loft([box8(-.004, .092, .080, .42, .010), box8(n * .45, .076, .064, .42, .010), box8(n - .046, .066, .062, .42, .008)], S.frame(c), .01)
    r.add(body(y, bevel=.004), 'frame', c)
    with coarse(36, .85):
        r.add(P.drive(.036, .060, 5, 'cast', 'frame'), None, c, xf=M((0, sj.y - .034, sj.z), (-90, 0, 0)))
    r.add(ram(S, 'shoulder', .0095, .128, .128))
    r.add(P.lug(S.acts['shoulder'][0], Vector((-.036, .100, sj.z - .012)), .010, .009), None, c)
    r.add(P.lug(S.acts['shoulder'][1], S.frame('upperarm_L') @ Vector((-.012, 0, S.length('upperarm_L') * .44)), .010, .009), None, 'upperarm_L')
    # three scales over the joint, the upper one covers the next; all follow the swing of the arm
    ball = lambda yaw, pit, rad: sj + Vector((math.sin(yaw) * math.cos(pit), math.cos(yaw) * math.cos(pit), math.sin(pit))) * rad
    for i, (x, dy, dz, L, W, down, m, k) in enumerate((
            (-.004, -.042, .079, .214, .172, .52, 'armor', .20), (-.004, .000, .044, .190, .146, 1.05, 'armor2', .10), (-.004, .036, -.006, .172, .122, 1.9, 'armor', .05))):
        X = Vector((-.06, 1, -down))
        Z = Vector((0, down, 1))
        g, _ = scale(aimed(sj + Vector((x, dy, dz)), X, Z), L, W, 'shield', .0072 if i == 0 else .0060, (52, 50, 48)[i], .009, k, m, kw=.13)
        r.add(g, None, pb)
        if i == 0:
            r.lofts['p'] = _
    # carrier: an arm from the joint's hub under the upper scale
    for x in (-.036, .036):
        r.add(P.cable([sj + Vector((x, -.028, .004)), sj + Vector((x * .9, .000, .024)), sj + Vector((x * .7, .036, .006))], .0075, 'plain', False), 'dark', pb)


def upperarm(r, S):
    b, F, L, sj = 'upperarm_L', S.frame('upperarm_L'), S.length('upperarm_L'), S.head('upperarm_L')
    r.add(lathe([(0, -.036), (.020, -.034, .004), (.037, -.013, .010), (.037, .013, .010), (.020, .034, .004), (0, .036)], 40), 'chrome', b, xf=M(sj) @ M(rot=(90, 0, 0)))
    for q in (J, JM):
        r.add(bracket([(-.020, -.013, .012), (.020, -.013, .012), (.028, .022, .010), (.024, .086, .008), (-.024, .086, .008), (-.028, .022, .010)], .010, .002, [(0, .004, .009)]), 'frame', b, xf=F @ q @ M((0, 0, .036)))
        with coarse():
            r.add(P.hub(.018, .009, 5), None, b, xf=F @ q @ M((0, 0, .041)))
    with coarse():
        r.add(P.strut(S, b, .044, .050, (.14, .88), .78))
    a = Loft([sec(L * .16, .040, .040, 2.6), sec(L * .36, .053, .050, 2.5, -.002), sec(L * .62, .050, .047, 2.5, -.004), sec(L * .90, .037, .037, 2.6, -.004)], F, None)
    r.add(body(Loft([sec(L * .20, .030, .030), sec(L * .38, .041, .040), sec(L * .62, .039, .037), sec(L * .84, .028, .028)], F, None), bevel=.004), 'rubber', b)
    # four scales outside, each over the next lower one; a dark plate on the front, rubber between them
    for i, (u, l, w, m) in enumerate(((.07, .112, .112, 'armor'), (.27, .104, .106, 'armor3'), (.455, .094, .096, 'armor'), (.625, .092, .082, 'armor3'))):
        g, _ = scale(on(a, u, .75, .0135 - .0008 * i, 0, 3.2), l, w, 'shield', .0062, 62 - 2 * i, .006, .05, m, kw=.15)
        r.add(g, None, b)
    front = smooth([(.16, -.030), (.13, .06), (.18, .185), (.45, .215), (.72, .160), (.90, .085, 1), (.76, .010), (.45, -.030)], 2)
    r.add(plate(a, front, .0062, .0030, .0024, groove=(.006, .0022, .0013)), 'armor2', b)
    rear = smooth([(.20, .270), (.16, .36), (.22, .440), (.55, .430), (.86, .350, 1), (.60, .275)], 2)
    r.add(plate(a, rear, .0058, .0028, .0022, recess=(.007, .0016)), 'polymer', b)
    r.add(P.bolts_on(a, [(.24, .085), (.70, .095)], .0085, h=.0118), None, b)
    r.add(carrier(a, [(.30, .75), (.74, .75), (.28, .08), (.70, .09), (.35, .35)], .020, .018, .008), None, b)
    # elbow
    e, G, LF = 'forearm_L', S.frame('forearm_L'), S.length('forearm_L')
    with coarse(36, .8):
        r.add(P.hinge(.035, .094, b, e, bolts=6), xf=G @ J)
    r.add(ram(S, 'elbow', .0115, .142, .150))
    r.add(P.lug(S.acts['elbow'][0], F @ Vector((-.010, 0, L * .30)), .012, .010), None, b)
    r.add(P.lug(S.acts['elbow'][1], G @ Vector((-.014, 0, LF * .24)), .012, .010), None, e)
    for m, k in ((-.026, .0062), (.026, .0055)):
        r.add(hose([F @ Vector((.018, m, L * .66)), F @ Vector((.036, m * 1.05, L * .86)), G @ Vector((.044, m * 1.05, LF * .06)), G @ Vector((.028, m * .9, LF * .26))], k, (b, e), 'corrugated' if m < 0 else 'braided'))


def forearm(r, S):
    b, F, L = 'forearm_L', S.frame('forearm_L'), S.length('forearm_L')
    with coarse():
        r.add(P.strut(S, b, .042, .048, (.12, .94), .80))
    f = Loft([sec(L * .06, .037, .037, 2.6, -.004), sec(L * .22, .056, .050, 2.5, -.006), sec(L * .42, .058, .051, 2.5, -.004), sec(L * .70, .044, .041, 2.5), sec(L * .97, .031, .031, 2.6)], F, None)
    r.lofts['f'] = f
    r.add(body(Loft([sec(L * .16, .032, .032, 2.4, -.004), sec(L * .36, .046, .042, 2.4, -.005), sec(L * .66, .034, .033, 2.4), sec(L * .90, .023, .024, 2.4)], F, None), bevel=.004), 'polymer', b)
    # the shell is a drop: broad behind the elbow, a point over the wrist
    out = smooth([(.09, .650), (.05, .75), (.09, .850), (.28, .950), (.52, .945), (.80, .875), (.975, .795, 1), (.86, .760), (.62, .762), (.40, .764), (.34, .750, 1), (.40, .736), (.62, .738), (.86, .740), (.975, .705, 1), (.80, .625), (.52, .555), (.28, .550)], 2)
    r.add(plate(f, out, .0078, .0045, .0028, groove=(.0066, .0024, .0014)), 'armor', b)
    inn = smooth([(.14, .055), (.10, .17), (.15, .30), (.40, .405), (.66, .370), (.94, .250, 1), (.70, .110), (.40, .035)], 2)
    r.add(plate(f, inn, .0062, .0030, .0024, groove=(.006, .0022, .0013)), 'armor2', b)
    r.add(P.bolts_on(f, [(.20, .665), (.20, .835), (.60, .600), (.60, .900), (.24, .16), (.62, .22)], .0082, h=.0122), None, b)
    r.add(carrier(f, [(.22, .66), (.22, .84), (.70, .66), (.70, .84), (.22, .17), (.66, .22)], .022, .018, .008), None, b)
    # venom line: a lit vial in the gap on the front
    at = lambda u, v, h: Vector(f.point(u, v, h))
    p, q = at(.20, .985, -.002), at(.66, .985, -.002)
    r.add(lathe([(0, 0), (.0068, 0, .001), (.0068, .012, .001), (.0052, .014), (.0052, (q - p).length - .012), (.0068, (q - p).length - .010, .001), (.0068, (q - p).length, .001), (0, (q - p).length)], 18), 'steel', b, xf=look(p, q - p))
    r.add(lathe([(.0056, .015), (.0060, .015), (.0060, (q - p).length - .013), (.0056, (q - p).length - .013)], 14), 'light', b, xf=look(p, q - p))
    # injector fang: root in the slot of the shell, folded it reaches just over the wrist; x_fang swings it out
    k = 'x_fang_L'
    h = S.head(k)
    Y = lambda y, z: F @ Vector((0, -y, z))                              # outwards, down the arm
    r.add(P.hub(.0150, .010, 5, 'steel', 'dark'), None, b, xf=M(h) @ (F.to_3x3() @ M(rot=(0, 90, 0)).to_3x3()).to_4x4() @ M((0, 0, .012)))
    r.add(P.hub(.0150, .010, 5, 'steel', 'dark'), None, b, xf=M(h) @ (F.to_3x3() @ M(rot=(0, -90, 0)).to_3x3()).to_4x4() @ M((0, 0, .012)))
    r.add(lathe([(0, -.0105), (.0165, -.0105, .002), (.0165, .0105, .002), (0, .0105)], 24), 'dark', k, 'arm_L', xf=M(h) @ (F.to_3x3() @ M(rot=(0, 90, 0)).to_3x3()).to_4x4())
    z0 = L * .27
    pts = [Y(.052, z0 - .010), Y(.074, z0 + .055), Y(.078, z0 + .125), Y(.066, z0 + .200), Y(.040, z0 + .282)]
    r.add(blade(pts, [.024, .042, .036, .022, .0020], [.0150, .0140, .0115, .0075, .0014], F.to_3x3() @ Vector((1, 0, 0)), 'fang', edge=(.15, 1), flat=.30), None, k, 'arm_L')
    for s in (1, -1):                                         # venom groove along the fang
        q = [Y(.066, z0 + .040) + F.to_3x3() @ Vector((s * .0062, 0, 0)), Y(.074, z0 + .100) + F.to_3x3() @ Vector((s * .0058, 0, 0)), Y(.069, z0 + .165) + F.to_3x3() @ Vector((s * .0044, 0, 0))]
        r.add(blade(q, [.0030, .0040, .0012], [.0030, .0026, .0014], F.to_3x3() @ Vector((1, 0, 0)), 'light', edge=(.2, .2)), None, k, 'arm_L')
    # spur at the elbow
    r.add(blade([F @ Vector((-.034, 0, L * .20)), F @ Vector((-.058, 0, L * .06)), F @ Vector((-.074, 0, -L * .10))], [.046, .034, .002], [.020, .013, .002], F.to_3x3() @ Vector((0, 1, 0)), 'armor2', edge=(1, .5)), None, b)
    # wrist
    t = 'forearm_twist_L'
    r.add(lathe([(.020, L * .925), (.034, L * .93, .002), (.034, L * .975, .002), (.029, L * .985, .002), (.020, L * .985)], 36), 'steel', t, xf=F)
    r.add(P.bellows(F @ Vector((0, 0, L * .98)), F @ Vector((0, 0, L + .016)), (t, 'hand_L'), (.028, .027), 3, .12, (.028, .024)), module='arm_L')


def digit(r, S, name, rr, back, claw):
    """One finger: slim links under pointed scales, the last link is all talon."""
    X_, Y_ = (Vector((1, 0, 0)), Vector((0, 1, 0))) if back == .75 else (Vector((0, 1, 0)), Vector((1, 0, 0)))      # hinge axis, palm side
    ax = M(rot=(0, 90, 0)) if back == .75 else M(rot=(90, 0, 0))
    for k in (1, 2, 3):
        b = f'{name}_{k:02d}_L'
        F, L, q = S.frame(b), S.length(b), rr * (1 - .10 * (k - 1))
        with coarse(40, .8):
            r.add(lathe([(0, -q * .98), (q * .80, -q * .98, q * .10), (q * .80, q * .98, q * .10), (0, q * .98)], 24), 'steel', b, xf=F @ ax)
        if k == 3:
            tip = L + claw
            r.add(blade([F @ (Y_ * (-q * .10)), F @ (Vector((0, 0, tip * .34)) - Y_ * q * .42), F @ (Vector((0, 0, tip * .72)) - Y_ * q * .15), F @ (Vector((0, 0, tip)) + Y_ * q * 1.05)],
                        [q * 1.75, q * 1.62, q * 1.05, .0010], [q * 1.45, q * 1.20, q * .72, .0010], F.to_3x3() @ X_, 'fang', edge=(.35, .9), n=8 if Q.radial < 1 else None), None, b)
            r.add(blade([F @ (Vector((0, 0, -q * .2)) - Y_ * q * .80), F @ (Vector((0, 0, L * .42)) - Y_ * q * 1.12), F @ (Vector((0, 0, L * .92)) - Y_ * q * .95)],
                        [q * .50, q * .56, q * .16], [q * 1.62, q * 1.50, q * .16], F.to_3x3() @ X_, 'armor2', edge=(.5, .5), n=4 if Q.radial < 1 else None), None, b)
            continue
        with coarse(40, .8):
            B = Loft([sec(q * .30, q * .62, q * .62, 3), sec(L * .40, q * .68, q * .66, 3), sec(L - q * .72, q * .60, q * .58, 3)], F, None)
            r.add(body(B, bevel=q * .16), 'frame', b)
            r.add(plate(B, rect(.10, .92, back - .5 - .14, back - .5 + .14, q * .3) if back == .75 else rect(.10, .92, -.14, .14, q * .3), q * .16, 0, q * .08), 'rubber', b)
        # scale: a roof with a point that reaches over the next joint
        Z = -(F.to_3x3() @ Y_)
        o = F @ (Vector((0, 0, -q * .35)) - Y_ * q * .92)
        g, _ = scale(aimed(o, F.to_3x3() @ Vector((0, 0, 1)), Z), L + q * .75, q * (2.15 if k == 1 else 2.0), 'leaf', .0032, 66, .0016, -.02, 'armor' if k == 1 else 'armor2', kw=.2, groove=False)
        r.add(g, None, b)


def hand(r, S):
    b, F, A = 'hand_L', S.frame('hand_L'), S.p['palm']
    W, q = S.p['finger_spread'] * 2.0, .0122
    B = Loft([sec(-A * .02, W * .56, q * 1.15, 3.0), sec(A * .26, W * .80, q * 1.32, 3.2), sec(A * .64, W * .98, q * 1.22, 3.6), sec(A * .90, W * .97, q * .95, 4)], F, .02)
    r.add(body(B, bevel=.004), 'frame', b)
    # knuckle bridge, palm pads
    r.add(plate(B, rect(.66, .985, .545, .955, .006, .006), .0085, .0020, .0026, groove=(.006, .0018, .0012)), 'armor2', b)
    for u0, u1, v0, v1 in ((.12, .56, .07, .235), (.12, .56, .265, .43), (.62, .92, .07, .43)):
        r.add(plate(B, rect(u0, u1, v0, v1, .008), .0045, 0, .0018, groove=(.004, .0014, .0010)), 'rubber', b)
    with coarse(40, .85):
        r.add(lathe([(0, -A * .20), (.0290, -A * .20), (.0335, -A * .13, .002), (.0335, -A * .05, .002), (.027, 0), (0, 0)], 32), 'steel', b, xf=F)
    # one scale over the back of the hand, root at the wrist, its point on the middle finger
    Z = F.to_3x3() @ Vector((0, -1, 0))
    g, _ = scale(aimed(F @ Vector((0, -.0285, -A * .14)), F.to_3x3() @ Vector((0, 0, 1)), Z), A * 1.02, .082, 'shield', .0058, 40, .007, .10, 'armor', kw=.17)
    r.add(g, None, b)
    for i, f in enumerate(('index', 'middle', 'ring', 'pinky')):
        digit(r, S, f, q * (1, 1.04, 1, .90)[i], .75, .044 * (1, 1.05, .98, .85)[i])
    digit(r, S, 'thumb', q * 1.12, .5, .040)
    o = S.head('thumb_01_L')
    with coarse(40, .8):
        r.add(lathe([(0, -q * 1.2), (q * 1.2, -q * 1.2, q * .2), (q * 1.2, q, q * .2), (0, q)], 24), 'steel', b, xf=look(o, S.F['thumb_01_L']))


def thigh(r, S):
    b, F, L, hj = 'thigh_L', S.frame('thigh_L'), S.length('thigh_L'), S.head('thigh_L')
    # clamp on the hip drive
    r.add(lathe([(.048, -.024), (.055, -.024, .003), (.055, .020, .003), (.048, .020)], 44), 'frame', b, xf=M(hj + Vector((0, .010, 0)), (90, 0, 0)))
    r.add(P.hub(.040, .014, 6, 'steel', 'dark'), None, b, xf=M(hj + Vector((0, .036, 0)), (-90, 0, 0)))
    with coarse():
        r.add(P.strut(S, b, .054, .060, (.13, .90), .80))
    t = Loft([sec(L * .10, .054, .046, 2.7, .000), sec(L * .24, .078, .062, 2.5, .004), sec(L * .42, .080, .062, 2.5, .002), sec(L * .66, .064, .052, 2.5, -.002), sec(L * .92, .046, .042, 2.6, -.002)], F, None)
    r.lofts['t'] = t
    r.add(body(Loft([sec(L * .16, .044, .042), sec(L * .36, .060, .050), sec(L * .62, .050, .042), sec(L * .84, .034, .034)], F, None), bevel=.005), 'rubber', b)
    # round cap over the hip drive: it turns about the joint and leaves with the leg
    g, _ = scale(aimed(hj + Vector((-.004, .047, .062)), (-.02, .14, -1), (0, 1, .12)), .122, .122, 'round', .0062, 34, .003, .04, 'armor')
    r.add(g, None, b)
    # front cuisse: four keeled scales from the hip to the knee, each over the next lower one
    for i, (u, l, w, a_, m) in enumerate(((.115, .132, .140, 66, 'armor'), (.300, .122, .134, 64, 'armor3'), (.470, .112, .118, 62, 'armor'), (.630, .108, .100, 60, 'armor3'))):
        g, _ = scale(on(t, u, .0 - .006, .0160 - .0010 * i, 0, 3.0), l, w, 'shield', .0070, a_, .009, .05, m, kw=.13)
        r.add(g, None, b)
    # outer flank: three scales, each over the next lower one, getting smaller
    for i, (u, v, l, w, m) in enumerate(((.13, .690, .130, .104, 'armor2'), (.31, .680, .122, .096, 'armor'), (.48, .668, .108, .084, 'armor2'), (.63, .660, .096, .070, 'armor3'))):
        g, _ = scale(on(t, u, v, .0150 - .0014 * i, -2 + 4 * i, 2.6), l, w, 'leaf', .0058, 42, .006, .10, m, kw=.14)
        r.add(g, None, b)
    inner = smooth([(.16, .245), (.12, .32), (.20, .415), (.46, .425), (.74, .345, 1), (.46, .245)], 2)
    r.add(plate(t, inner, .0060, .0030, .0024, groove=(.006, .0022, .0013)), 'armor2', b)
    r.add(P.bolts_on(t, [(.24, .34), (.60, .33)], .0095, h=.0112), None, b)
    r.add(carrier(t, [(.18, .06), (.18, -.08), (.74, .0), (.30, .66), (.62, .66), (.28, .33)], .026, .022, .009), None, b)
    # knee
    e, G, LS = 'shin_L', S.frame('shin_L'), S.length('shin_L')
    with coarse(36, .85):
        r.add(P.hinge(.043, .106, b, e, bolts=6), xf=G @ J)
    r.add(ram(S, 'knee', .0135, .150, .165))
    r.add(P.lug(S.acts['knee'][0], F @ Vector((-.014, 0, L * .39)), .014, .011), None, b)
    r.add(P.lug(S.acts['knee'][1], G @ Vector((-.016, 0, LS * .17)), .014, .011), None, e)
    r.add(hose([F @ Vector((-.020, .030, L * .62)), F @ Vector((-.040, .036, L * .84)), G @ Vector((-.046, .036, LS * .10)), G @ Vector((-.022, .028, LS * .30))], .0075, (b, e), 'corrugated'))
    kc = S.frame('kneecap_L')
    g, _ = scale(kc @ M((.050, 0, -.064)) @ Matrix(((0, 0, 1, 0), (0, -1, 0, 0), (1, 0, 0, 0), (0, 0, 0, 1))), .140, .092, 'leaf', .0080, 58, .012, .10, 'armor', kw=.16)
    r.add(g, None, 'kneecap_L')
    r.add(bracket([(-.020, -.030, .006), (.030, -.030, .008), (.046, 0, .012), (.030, .030, .008), (-.020, .030, .006), (.010, 0, .01)], .012, .002), 'dark', 'kneecap_L', xf=kc @ M((.008, 0, -.004)))


def shin(r, S):
    b, F, L, m = 'shin_L', S.frame('shin_L'), S.length('shin_L'), 'shin_L'
    with coarse():
        r.add(P.strut(S, b, .046, .054, (.11, .92), .72))
    r.add(ram(S, 'ankle', .0105, .130, .128))
    r.add(P.lug(S.acts['ankle'][0], F @ Vector((-.014, 0, L * .50)), .011, .009), None, b)
    r.add(P.lug(S.acts['ankle'][1], S.head('foot_L') + Vector((-.026, 0, -.024)), .011, .009), None, 'foot_L')
    r.add(P.cable([F @ Vector((.012, .026, L * .22)), F @ Vector((.020, .034, L * .40)), F @ Vector((.014, .030, L * .66)), F @ Vector((.004, .024, L * .86))], .0062, 'braided'), None, b)
    # sabre greave: a sharp front edge from the knee to the instep
    s = Loft([box8(L * .10, .092, .080, .74, .012, .008, 0, .5), box8(L * .26, .106, .098, .78, .012, .006, 0, .5), box8(L * .46, .100, .090, .78, .012, .006, 0, .5), box8(L * .72, .080, .068, .76, .010, .008, 0, .5), box8(L * .95, .066, .056, .72, .010, .010, 0, .5)], F, .03)
    r.lofts['s'] = s
    for i, (u, l, w, a_, k, q) in enumerate(((-.005, .128, .112, 60, .017, 'armor_leg'), (.205, .118, .110, 60, .017, 'armor_leg'), (.400, .110, .100, 60, .016, 'armor_leg'), (.580, .100, .088, 58, .014, 'armor3'), (.740, .098, .076, 58, .012, 'armor_leg'))):
        g, _ = scale(on(s, max(u, .001), .0, .0120 - .0008 * i, 0, 3.0), l, w, 'shield', .0072, a_, k, .02, q, kw=.30)
        r.add(g, None, b, m)
    r.add(carrier(s, [(.18, .09), (.18, -.10), (.70, .06), (.70, -.06)], .024, .020, .009), None, b)
    # calf: two scales outside, one inside, a fin that cuts backwards
    c = Loft([sec(L * .08, .048, .044, 2.6, -.014), sec(L * .24, .060, .052, 2.5, -.020), sec(L * .50, .048, .044, 2.5, -.014), sec(L * .85, .034, .034, 2.6, -.006)], F, None)
    r.add(body(Loft([sec(L * .13, .030, .030, 2.4, -.018), sec(L * .26, .046, .042, 2.4, -.022), sec(L * .50, .036, .034, 2.4, -.016), sec(L * .74, .018, .020, 2.4, -.012)], F, None), bevel=.004), 'rubber', b)
    for i, (u, v, l, w, q) in enumerate(((.04, .640, .130, .100, 'armor2'), (.23, .648, .120, .088, 'armor_leg'), (.41, .655, .110, .070, 'armor3'))):
        g, _ = scale(on(c, u, v, .0085 - .0018 * i, 2, -2), l, w, 'leaf', .0060, 46, .006, .08, q, kw=.14)
        r.add(g, None, b, m)
    g, _ = scale(on(c, .06, .350, .0060, -2, -3), .205, .086, 'long', .0058, 44, .005, .08, 'armor2')
    r.add(g, None, b, m)
    r.add(blade([F @ Vector((-.058, 0, L * .20)), F @ Vector((-.086, 0, L * .36)), F @ Vector((-.103, 0, L * .54)), F @ Vector((-.106, 0, L * .74))], [.040, .056, .034, .002], [.014, .012, .008, .002], F.to_3x3() @ Vector((0, 1, 0)), 'armor2', edge=(.4, 1)), None, b, m)      # the fin points down: the knee folds past 100 degrees
    # ankle
    a = S.head('foot_L')
    with coarse(36, .85):
        r.add(P.hinge(.027, .078, b, 'foot_L', bolts=5), xf=M(a, (90, 0, 0)))


def foot(r, S):
    """A talon, not a boot: narrow tarsus, three spread toes on one axle, a spur that takes the load behind."""
    a, p = S.head('foot_L'), S.p
    y, bx, l = a.y + .006, p['toe_x'], p['toe_len']
    F = Matrix(((0, 0, 1, 0), (0, -1, 0, y), (1, 0, 0, 0), (0, 0, 0, 1)))                    # X up, Y outwards, Z forward
    f = 'foot_L'
    A = Loft([box8(-.056, .040, .040, .5, .010, .040), box8(-.030, .066, .056, .5, .012, .052), box8(.008, .078, .060, .5, .012, .056), box8(.056, .058, .064, .48, .012, .044), box8(bx - .012, .036, .076, .45, .010, .031)], F, .016)
    r.add(body(A, bevel=.005), 'frame', f)
    # shingles run down the instep, each over the next one
    for x, z, L, w, tilt, m in ((.066, .066, .070, .078, .42, 'armor2'), (.030, .088, .078, .080, .56, 'armor_leg'), (-.002, .112, .080, .078, .72, 'armor_leg')):
        g, _ = scale(aimed((x, y, z), (1, 0, -tilt), (tilt, 0, 1)), L, w, 'shield', .0062, 54, .006, .05, m, kw=.15)
        r.add(g, None, f)
    for k in (1, -1):
        o = smooth([(.10, .180), (.08, .30), (.22, .365), (.60, .335), (.90, .250, 1), (.55, .190)], 2)
        r.add(plate(A, [(u, k * v, *q) for u, v, *q in o], .0052, .0025, .0020, groove=(.0050, .0018, .0011)), 'armor2', f)
    # ball and heel pads
    with coarse(36, .85):
        r.add(slab([(bx - .058, y - .034), (bx - .008, y - .038), (bx - .008, y + .038), (bx - .058, y + .034)], .014, .003), 'rubber', f, xf=M((0, 0, .0072)))
        r.add(slab([(-.060, y - .016), (-.026, y - .021), (-.026, y + .021), (-.060, y + .016)], .014, .003), 'rubber', f, xf=M((0, 0, .0072)))
        r.add(slab([(-.056, y - .013), (.100, y - .024), (.100, y + .024), (-.056, y + .013)], .012, .002), 'dark', f, xf=M((0, 0, .0200)))
        r.add(lathe([(0, -.044), (.0155, -.044, .002), (.0155, .044, .002), (0, .044)], 28), 'steel', f, xf=M((bx, y, .030), (90, 0, 0)))
        for k in (1, -1):
            r.add(P.hub(.0125, .008, 5, 'steel', 'dark'), None, f, xf=M((bx, y + k * .044, .030), (-90 * k, 0, 0)))
    # spur
    r.add(blade([Vector((-.044, y, .058)), Vector((-.082, y, .058)), Vector((-.110, y, .036)), Vector((-.126, y, .004))], [.040, .030, .018, .002], [.024, .017, .010, .002], (0, 1, 0), 'fang', edge=(.4, .7)), None, f)
    t = 'toe_L'
    for i, (q, L) in enumerate(((-1, .088), (0, .102), (1, .084))):
        o = Matrix(((0, 0, 1, bx), (0, -1, 0, y - q * .0275), (1, 0, 0, 0), (0, 0, 0, 1))) @ M(rot=(-q * 13, 0, 0))
        T = Loft([box8(-.002, .038, .0235, .45, .006, .028), box8(L * .40, .040, .0250, .5, .006, .028), box8(L * .78, .028, .0200, .5, .006, .022)], o, .01)
        with coarse(40, .85):
            r.add(body(T, bevel=.003), 'frame', t)
            r.add(lathe([(0, -.0115), (.0190, -.0115, .002), (.0190, .0115, .002), (0, .0115)], 24), 'cast', t, xf=o @ M((.029, 0, .002), (90, 0, 0)))
            r.add(slab([(-.013, L * .22), (.013, L * .22), (.012, L * .84), (-.012, L * .84)], .012, .003), 'rubber', t, xf=o @ Matrix(((0, 0, 1, .0062), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))))
        up = o.to_3x3() @ Vector((1, 0, 0))
        for z, x, LL, w, tilt, m in ((L * .42, .0500, L * .56, .034, .16, 'armor2'), (-.012, .0535, L * .66, .038, .02, 'armor_leg')):
            g, _ = scale(aimed(o @ Vector((x, 0, z)), o.to_3x3() @ Vector((-tilt, 0, 1)), up), LL, w, 'leaf', .0048, 62, .004, .06, m, kw=.2, groove=False)
            r.add(g, None, t)
        r.add(blade([o @ Vector((.026, 0, L * .66)), o @ Vector((.034, 0, L * .98)), o @ Vector((.026, 0, L * 1.32)), o @ Vector((.0015, 0, L * 1.60))], [.028, .027, .017, .0015], [.0190, .0150, .0095, .0015], o.to_3x3() @ Vector((0, 1, 0)), 'fang', edge=(.4, .9)), None, t)


def limbs(r, S):
    shoulder(r, S), upperarm(r, S), forearm(r, S), hand(r, S), thigh(r, S), shin(r, S), foot(r, S)
