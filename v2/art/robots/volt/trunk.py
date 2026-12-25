"""VOLT's pelvis, waist, chest, back pack, neck and head."""
from forms import *
from arms import PL, PT


HEAD = dict(turn=10.5, span=.060, small=.010, radial=1.0 - 1e-6)       # the face is seen closest


def pelvis(r, S):
    b, hj = 'hips', S.head('thigh_L')
    F = M((0, 0, hj.z))
    core = Loft([box8(-.070, .100, .080, .45, .012), box8(-.022, .155, .144, .40, .014), box8(.040, .170, .224, .40, .014), box8(.086, .155, .224, .45, .014)], F, .012)
    r.add(body(core, bevel=.006), 'frame', b)
    # hip axles and motors
    r.add(lathe([(0, 0), (.054, 0, .004), (.054, hj.y - .055, .003), (.064, hj.y - .050, .003), (.064, hj.y - .038), (0, hj.y - .038)], 44), 'cast', b, xf=M((0, 0, hj.z), (-90, 0, 0)), mirror=True)
    with coarse(36, .85):
        r.add(P.drive(.066, .080, 5, 'cast', 'steel'), None, b, xf=M((hj.x, hj.y - .014, hj.z), (-90, 0, 0)))
    # rubber boot from the pelvis flange into the hip housing: no void when the leg swings out
    r.add(P.bellows(Vector((0, hj.y - .082, hj.z)), Vector((0, hj.y - .028, hj.z)), ('hips', 'thigh_L'), (.070, .070), 3, .12, (.086, .086)))
    # front: buckle plate between two guards
    fr = Loft([box8(-.128, .090, .060, .5, .010, .024), box8(-.060, .170, .104, .42, .014, .012), box8(.026, .196, .150, .38, .020, .010), box8(.092, .202, .226, .36, .020, .010)], F, .012)
    r.add(plate(fr, sym([(.03, .055, .005, .006), (.50, .070, .005), (.96, .082, .006, .010)]), .0085, .005, .003, recess=(.010, .0026)), 'armor2', b)
    side = [(.10, .070, .006), (.55, .086, .006), (.97, .100, .006, .008), (.97, .205, .008, .012), (.52, .205, .008, .018), (.20, .150, .008, .012)]
    r.add(plate(fr, side, **PL, lift=.005), 'armor', b, mirror=True)
    r.add(P.bolts_on(fr, [(.86, .125), (.86, .180), (.44, .160)], .0110, h=.0150), None, b, mirror=True)
    r.add(slot(fr, .56, 0, .006, .040, .0135), None, b)
    # champion's belt: dark strap in four links, bright plate with the bolt
    bt = Loft([box8(.050, .262, .318, .40, .020, .004), box8(.082, .270, .328, .40, .020, .004), box8(.114, .262, .320, .40, .020, .004)], F, .010)
    for q in (1, -1):
        r.add(plate(bt, [(.10, q * .066, .005, .006), (.90, q * .066, .005, .006), (.90, q * .148, .005, .005), (.10, q * .148, .005, .005)], .0095, .000, .0034, recess=(.009, .0022)), 'armor2', b)
        r.add(plate(bt, [(.10, q * .155, .005, .005), (.90, q * .155, .005, .005), (.82, q * .236, .005, .010), (.18, q * .236, .005, .010)], .0095, .000, .0034, recess=(.009, .0022)), 'armor2', b)
        r.add(P.bolts_on(bt, [(.28, q * .140), (.72, q * .140), (.50, q * .222)], .0095, h=.0100), None, b)
        r.add(bracket([(.030, -.008, .004), (.128, -.008, .004), (.128, .012, .004), (.030, .012, .004)], .012, .002), 'frame', b, xf=M((0, q * .082 + .006, hj.z + .066), (90, 0, 0)))
    bk = bt.frame(.5, 0, 0)
    r.add(lathe([(0, 0), (.058, 0), (.058, .010, .003), (.052, .017, .003), (.047, .017, .002), (.045, .0135, .001), (0, .0135)], 56), 'knuckle', b, xf=bk)
    r.add(P.around(P.bolt(.0085, 'socket', washer=False), 8, .0515, 22.5), None, b, xf=bk @ M((0, 0, .0165)))
    n = bk.to_3x3().col[2]
    g = Geo([tuple(bk.translation + n * .0142 + Vector((0, (x - .48) * .064, (y - .49) * .064))) for x, y in BOLT], [(2, 5, 6, 0), (1, 2, 0), (3, 4, 5, 2)], smooth=False)
    p = [Vector(g.v[i]) for i in g.f[0][:3]]
    if (p[1] - p[0]).cross(p[2] - p[0]).dot(n) < 0:
        g.f = [q[::-1] for q in g.f]
    r.add(g, 'armor2', b)
    # rear: guard with cooling slot, tail bumper
    r.add(plate(fr, [(.22, .575, .008, .016), (.22, .425, .008, .016), (.97, .392, .008, .010), (.97, .608, .008, .010)], **PL, lift=.005, holes=[cut(fr, .66, .5, .048, .066)]), 'armor', b)
    r.add(louvre(fr, .66, .5, .070, .052, 4, .0145), None, b)
    r.add(P.bolts_on(fr, [(.90, .420), (.90, .580), (.36, .450), (.36, .550)], .0105, h=.0150), None, b)
    # hip guard: a fender bent round the hip axle. It is concentric with the joint, so the thigh
    # turns under it in a high kick; two forged arms and four bolts carry it
    y0, R = hj.y + .098, .113
    A0, A1 = math.radians(-86), math.radians(47)                 # angle from straight up, front is positive

    def arcs(u, v):
        t, y = A0 + (A1 - A0) * v, hj.y - .006 + (y0 + .010 - (hj.y - .006)) * u
        rr = R - .012 * np.clip((u - .80) / .20, 0, 1) ** 2       # outer lip turns down
        return np.c_[rr * np.sin(t), y, hj.z + rr * np.cos(t)]
    fd = Loft.from_fn(arcs, 1)
    if fd.normal(.5, .5)[2] < 0:
        fd = Loft.from_fn(arcs, -1)
    with form(corner=3):
        r.add(plate(fd, [(.02, .03, .010, .012), (.02, .97, .010, .012), (.60, .985, .012), (.985, .86, .016, .022), (.985, .16, .016, .022), (.60, .015, .012)], .0100, .0, .0036, groove=(.0100, .0040, .0022)), 'armor', b, mirror=True)
        r.add(plate(fd, [(.30, .26, .008, .012), (.30, .74, .008, .012), (.80, .66, .008, .012), (.80, .34, .008, .012)], .0060, .0090, .0024, recess=(.007, .0020)), 'armor2', b, mirror=True)
    r.add(P.bolts_on(fd, [(.16, .14), (.16, .86), (.80, .20), (.80, .80)], .0120, 'hex', h=.0100), None, b, mirror=True)
    r.add(plate(fd, rect(.05, .93, .06, .94, .010, .012), .0055, -.0062, .002), 'dark', b, mirror=True)
    XZ = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))                    # outline in X, Z; thickness along Y
    for y in (hj.y + .006, y0 - .016):                             # two ribs under the fender, tied to the pelvis
        arc = [((R - .008) * math.sin(t), (R - .008) * math.cos(t)) for t in np.linspace(A0 + .10, A1 - .42, 5 if Q.radial < 1 else 24)]
        inn = [((R - .026) * math.sin(t), (R - .026) * math.cos(t)) for t in np.linspace(A1 - .42, A0 + .10, 5 if Q.radial < 1 else 24)]
        r.add(bracket(arc + inn, .009, .0016), 'frame', b, xf=M((0, y, hj.z)) @ XZ, mirror=True)
    YZ = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))        # outline in Y, Z; thickness along X
    for x in (-.052, .030):
        r.add(bracket([(.076, .050, .006), (.076, .094, .008), (hj.y - .010, .118, .010), (y0 - .010, .110, .008), (y0 - .010, .092, .006), (hj.y - .016, .094, .012), (.110, .056, .008)], .016, .0024, [(.094, .073, .006)]),
              'frame', b, xf=M((x, 0, hj.z)) @ YZ, mirror=True)


def waist(r, S):
    w0, w1 = S.head('spine_01'), S.head('spine_03')
    r.add(P.bellows(w0 + Vector((-.002, 0, -.012)), w1 + Vector((.004, 0, .022)), ('hips', 'spine_03'), (.080, .106), 8, .12, (.092, .120)))
    # vertebrae with side horns
    for b in ('spine_01', 'spine_02'):
        for k in range(2):
            z = S.head(b).z + S.length(b) * (.10 + .50 * k)
            v = Loft([box8(0, .056, .078, .5, .008), box8(.028, .062, .086, .5, .008), box8(.036, .048, .070, .5, .008)], M((-.106, 0, z), (0, -4, 0)), .004)
            r.add(body(v, bevel=.003), 'steel' if k else 'dark', b)
            r.add(bracket([(-.028, -.008, .004), (.018, -.008, .004), (.018, .016, .004), (-.028, .012, .004)], .010, .002), 'frame', b, xf=M((-.120, .046, z + .012), (90, 0, 0)), mirror=True)
    r.add(hose([(-.136, 0, w0.z - .020), (-.136, 0, w0.z + .08), (-.134, 0, w1.z - .05), (-.128, 0, w1.z + .036)], .0125, ('hips', 'spine_03'), 'braided'))
    r.add(ram(S, 'waist', .0200, .160, .200))
    # hoses: big return lines at the front corners, looms behind
    for (x, y), (x1, y1), k, kind in (((.040, .112), (.066, .140), .0115, 'corrugated'), ((.004, .122), (.020, .156), .0090, 'braided')):
        r.add(hose([(x, y, w0.z - .006), (x + .024, y + .016, w0.z + .070), (x1 + .010, y1 + .004, w1.z - .040), (x1, y1, w1.z + .036)], k, ('hips', 'spine_03'), kind), mirror=True)
    r.add(lathe([(.040, 0), (.088, 0, .004), (.097, .012, .004), (.097, .024, .004), (.076, .030), (.040, .030)], 64), 'steel', 'hips', xf=M((0, 0, w0.z - .022)) @ Matrix.Diagonal((1.0, 1.26, 1, 1)))
    # belly guard: three lames, each on its own vertebra, lower one behind the upper
    z = w0.z
    for i, (b, z0, z1, d, w) in enumerate((('spine_01', z - .004, z + .092, .232, .322), ('spine_02', z + .066, z + .168, .250, .344), ('spine_03', z + .142, z + .238, .264, .356))):
        a = Loft([box8(z0, d - .014, w - .020, .44, .020, .004), box8((z0 + z1) / 2, d, w, .42, .022, .006), box8(z1, d - .004, w - .004, .42, .022, .006)], None, .02)
        o = sym([(.04, .118, .008, .014), (.55, .150, .008), (.96, .142, .006)])
        r.add(plate(a, o, .0075, .001, .003, groove=(.0085, .0031, .0017)), 'armor2', b)
        r.add(P.bolts_on(a, [(.52, .122), (.52, -.122)], .0100, h=.0085), None, b)
        r.add(plate(a, sym([(.10, .020, .004, .005), (.88, .024, .004, .005)]), .0060, .0080, .0022), 'steel' if i == 1 else 'frame', b)
        for q in (1, -1):
            r.add(inlay(a, [(.22, q * .036, .003, .004), (.22, q * .088, .003, .008), (.80, q * .096, .003, .006), (.80, q * .038, .003, .004)], .0085, 'armor2', .0022), None, b)
            if (i + (q > 0)) % 2:                              # breathing slots, staggered
                r.add(slot(a, .50, q * .062, .006, .026, .0100), None, b)
        r.add(bracket([(-.030, -.006, .004), (.092, -.006, .004), (.092, .008, .004), (-.030, .012, .004)], .010, .002), 'dark', b, xf=M((0, .088 + i * .008, (z0 + z1) / 2), (90, 0, 0)), mirror=True)
        # oblique guard: a short lame on the flank, rides on the same vertebra
        r.add(plate(a, [(.16, .190, .008, .012), (.88, .186, .008, .010), (.88, .286, .008, .016), (.22, .276, .008, .018)], .0070, -.004, .0028, recess=(.008, .0020)), 'armor2', b, mirror=True)
        r.add(P.bolts_on(a, [(.52, .206), (.52, .264)], .0095, h=.0030), None, b, mirror=True)


def chest(r, S):
    b, F = 'spine_03', S.frame('spine_03')
    core = Loft([box8(-.012, .160, .210, .5, .020), box8(.060, .232, .304, .45, .025), box8(.175, .284, .364, .42, .03), box8(.305, .256, .348, .42, .03), box8(.372, .160, .246, .5, .02, -.006)], F, .02)
    r.add(body(core, bevel=.008), 'frame', b)
    for i in range(4):
        with coarse(30):
            r.add(sleeve(core, .20 + .135 * i, .20 + .135 * i + .058, .006, 0, .002), 'steel' if i % 2 else 'dark', b)
    sh = Loft([box8(-.020, .220, .280, .46, .028, .006), box8(.050, .290, .360, .42, .034, .010), box8(.145, .346, .420, .38, .040, .012), box8(.240, .362, .426, .38, .042, .010), box8(.318, .318, .392, .40, .040, .002),
               box8(.384, .216, .308, .46, .032, -.012)], F, .028)
    # breast bridge: one calm plate across the front, carries the number
    bridge = sym([(.585, .100, .010, .012), (.640, .158, .010, .010), (.800, .162, .010), (.945, .118, .010, .022)])
    r.add(plate(sh, bridge, .0125, .010, .0040, groove=(.013, .0042, .0024)), 'armor', b)
    r.add(P.bolts_on(sh, [(.680, .134), (.680, -.134), (.885, .112), (.885, -.112)], .0135, 'hex', h=.0232), None, b)
    # flanks of the breast: shoulder-side plates
    flank = [(.500, .140, .008, .010), (.500, .245, .010, .016), (.760, .262, .010), (.880, .225, .010, .018), (.830, .176, .008), (.625, .172, .008, .008), (.570, .118, .008)]
    r.add(plate(sh, flank, .0105, .006, .0036, groove=(.0105, .0034, .0019)), 'armor', b, mirror=True)
    r.add(P.bolts_on(sh, [(.555, .175), (.555, .228), (.775, .235)], .0115, h=.0170), None, b, mirror=True)
    # reactor window under the bridge, armoured octagon
    q = sh.frame(.390, 0, .006) @ M(rot=(0, 0, 90))
    r.add(bracket(octa(.176, .150, .036, .008), .022, .0042, [octa(.106, .106, .031, .006)]), 'armor2', b, xf=q)
    r.add(lathe([(0, -.020), (.054, -.020), (.054, .008, .002), (.047, .012, .002), (.043, .004, .002), (.040, -.012), (0, -.012)], 48), 'steel', b, xf=q)
    r.add(optic(.036, .0138, .020, guard=True), None, b, xf=q @ M((0, 0, .001)))
    r.add(P.around(P.bolt(.0125, 'hex'), 4, .0880, 0), None, b, xf=q @ M((0, 0, .0110)))
    # ribs: yellow lower plates beside the window, then intakes
    rib = [(.085, .062, .008, .012), (.070, .160, .010, .014), (.300, .232, .010, .012), (.480, .232, .008, .008), (.480, .128, .008, .010), (.330, .118, .008, .010)]
    r.add(plate(sh, rib, .0100, .004, .0034, groove=(.0100, .0034, .0019), holes=[cut(sh, .345, .178, .038, .056)]), 'armor', b, mirror=True)
    r.add(louvre(sh, .345, .178, .060, .042, 4, .0140), None, b, mirror=True)
    r.add(P.bolts_on(sh, [(.140, .092), (.140, .160), (.430, .155), (.430, .215)], .0100, h=.0140), None, b, mirror=True)
    # open flank: gas strut and power line on the ribs
    r.add(P.piston(sh.point(.16, .285, -.004), sh.point(.60, .300, -.012), .0120, (b, b), .4), mirror=True)
    r.add(P.cable([core.point(.15, .33, .006), sh.point(.30, .330, -.002), sh.point(.48, .335, -.002), core.point(.74, .34, .006)], .0085, 'spiral'), None, b, mirror=True)
    # gorget: collar segments that protect the neck, high at the back
    col = Loft([box8(.334, .260, .320, .46, .036, -.004), box8(.388, .236, .270, .46, .036, -.004), box8(.432, .230, .252, .46, .036, -.006)], F, .015)
    r.add(sleeve(col, .03, .55, .011, .000, .0036), 'armor2', b)
    r.add(plate(col, [(.20, .190, .008, .010), (.20, .345, .008, .010), (.97, .350, .008, .016), (.80, .200, .008, .020)], .010, .010, .0034, groove=(.009, .0031, .0017)), 'armor', b, mirror=True)
    r.add(plate(col, [(.20, .372, .008, .010), (.20, .628, .008, .010), (.97, .610, .008, .018), (.97, .390, .008, .018)], .010, .010, .0034, recess=(.010, .0024)), 'armor2', b)
    r.add(P.bolts_on(col, [(.36, .225), (.36, .315)], .0105, h=.0200), None, b, mirror=True)
    r.add(lathe([(.060, 0), (.098, 0, .004), (.098, .016, .004), (.084, .022, .003), (.060, .022)], 64), 'steel', b, xf=F @ M((-.004, 0, .378)))
    # back: shoulder-blade plates, spine channel
    blade = [(.13, .345, .008, .016), (.13, .440, .008, .008), (.86, .440, .008, .008), (.92, .395, .008, .012), (.84, .312, .010, .018), (.48, .318, .010)]
    r.add(plate(sh, blade, .0105, .006, .0036, groove=(.0105, .0034, .0019)), 'armor', b, mirror=True)
    r.add(P.bolts_on(sh, [(.20, .368), (.20, .422), (.82, .345), (.84, .415)], .0115, h=.0170), None, b, mirror=True)
    pack(r, S, sh, b, F)
    # baked secondary detail: access panels, slots, tick marks
    for v in (.128, -.128):
        r.add(slot(sh, .620, v * .92, .006, .034, .0225), None, b)
    r.add(inlay(sh, patch(sh, .700, .232, .060, .036), .0165), None, b, mirror=True)
    r.add(inlay(sh, patch(sh, .56, .385, .090, .052), .0165), None, b, mirror=True)
    r.add(chevrons(sh, .30, .385, 3, .013, .013, .0165), None, b, mirror=True)
    # number
    r.decal(stencil(sh, .760, 0, 'V-01', .062, .0225), b)
    r.decal(stencil(sh, .868, 0, 'HIGH VOLTAGE', .0165, .0225), b)
    r.decal(stencil(sh, .700, .232, 'HV-400', .0125, .0182), b)


def optic(R, depth, front, guard=False):
    """Lit bowl behind two glasses. The picture (iris, light ring, falloff on the wall) is an
    emissive texture projected along the axis; see glow.py. Local Z out.
    depth: how deep the bowl goes (0.9 of it), front: height of the glass dome."""
    g = Group()
    n = 28 if Q.radial < 1 else 96
    g.add(geo.lathe([(R * 1.0, front * .30), (R * .97, front * .16), (R * .93, depth * .10)], n, False), 'steel')
    for z, q in ((.02, .905), (-.16, .885), (-.33, .865)) if Q.radial >= 1 else ():       # baffle rings of the barrel
        g.add(lathe([(R * (q + .02), depth * (z + .05)), (R * q, depth * (z + .04), .0004), (R * q, depth * z, .0004), (R * (q + .02), depth * (z - .01))], n), 'dark')
    # bowl: wall, step, iris cone, pupil
    g.add(glow.optic(geo.lathe([(R * .93, depth * .10), (R * .88, -depth * .42), (R * .80, -depth * .56), (R * .62, -depth * .60), (R * .58, -depth * .74), (R * .30, -depth * .90), (R * .26, -depth * .80), (R * .12, -depth * .72), (0, -depth * .70)], n, False), R), 'light')
    # separate light ring in front of the iris: gives parallax
    g.add(glow.optic(geo.lathe([(R * .80, -depth * .40), (R * .79, -depth * .30), (R * .65, -depth * .30), (R * .64, -depth * .40)], n, False), R), 'light')
    g.add(geo.lathe([(R * .97, front * .22), (R * .97, front * .34), (R * .84, front * .56), (R * .62, front * .73), (R * .34, front * .84), (0, front * .88)], n, False), 'glass')
    if guard:                                               # protective bars over the glass
        for x in (-R * .42, R * .42):
            g.add(bracket([(-R * 1.16, -.0035, .002), (R * 1.16, -.0035, .002), (R * 1.16, .0035, .002), (-R * 1.16, .0035, .002)], .006, .0014), 'dark', xf=M((x, 0, front * 1.04), (0, 0, 90)))
    return g


def pack(r, S, sh, b, F):
    """Power pack: housing on the spine, two winding drums, heat sink, antennas."""
    pk = Loft([box8(.040, .070, .130, .45, .012, -.158), box8(.085, .110, .176, .36, .014, -.176), box8(.235, .122, .190, .36, .014, -.180), box8(.300, .084, .150, .5, .012, -.166)], F, .010)
    r.add(body(pk, bevel=.006), 'cast', b)
    r.add(plate(pk, rect(.60, .97, .385, .615, .008, .014), .0095, .002, .0034, groove=(.009, .0031, .0017)), 'armor', b)
    r.add(P.bolts_on(pk, [(.70, .415), (.70, .585)], .0110, h=.0125), None, b)
    r.add(idplate(pk, .80, .5, .046, .070, .0118), None, b)
    r.add(fins(.112, .108, .026, 9), None, b, xf=pk.frame(.33, .5, -.001) @ M(rot=(0, 0, 90)))
    r.add(bracket(octa(.128, .130, .012), .008, .002, [octa(.110, .112, .008)]), 'dark', b, xf=pk.frame(.33, .5, .010))
    for y in (.1235,):
        z0 = F @ Vector((-.186, y, .070))
        r.add(coil(.034, .150, 11, .012), None, b, xf=M(z0), mirror=True)
        for z in (.055, .222):
            r.add(lathe([(0, 0), (.041, 0, .003), (.041, .012, .003), (.030, .017, .002), (0, .017)], 36), 'dark', b, xf=F @ M((-.186, y, z)), mirror=True)
        for a in (-35, 180, 75):                            # cage rods
            c, s = math.cos(math.radians(a)) * .0385, math.sin(math.radians(a)) * .0385
            r.add(lathe([(0, 0), (.0034, 0), (.0034, .170), (0, .170)], 10), 'steel', b, xf=F @ M((-.186 + c, y + s, .062)), mirror=True)
        r.add(bracket([(-.020, -.012, .004), (.060, -.012, .004), (.060, .012, .004), (-.020, .012, .004)], .010, .002), 'dark', b, xf=F @ M((-.170, y - .030, .232)), mirror=True)
    for u, v1, k in ((.55, .345, .0095), (.72, .330, .0080)):
        q0, q1 = pk.point(u, .30, .004), sh.point(.905 + (u - .55) * .30, .285, .012)
        with coarse():
            r.add(P.cable([q0, pk.point(u + .10, .270, .034), sh.point(.70 + (u - .55) * .5, .345, .046), sh.point(.82 + (u - .55) * .5, .315, .050), q1], k, 'braided', clamps=1), None, b, mirror=True)
        r.add(port(Vector(q0), pk.normal(u, .30), k), None, b, mirror=True)
        r.add(port(Vector(q1), sh.normal(.90, .285), k), None, b, mirror=True)
    r.add(P.handle(.096, .028, .0065), None, b, xf=pk.frame(.985, .5, -.004) @ M(rot=(0, 0, 90)))
    # antennas: tall whip on the right, stub on the left, both on spring bases
    for s, L in ((-1, .430), (1, .120)):
        a = S.head('x_antenna_L')
        o = Vector((a.x, a.y * s, a.z))
        n = 'x_antenna_' + ('L' if s > 0 else 'R')
        r.add(lathe([(0, -.030), (.019, -.030, .003), (.019, -.006, .003), (.012, 0, .002), (0, 0)], 28), 'dark', b, xf=M(o), mirror=False)
        g = Group()
        with coarse():
            g.add(lathe([(0, 0), (.0110, 0, .001), (.0110, .012, .001), (.0070, .014), (0, .014)], 20), 'steel')
            g.add(P.spring(.0090, .034, 5, .0040) if Q.radial >= 1 else sweep([(.0090 * math.cos(i * TAU / 7), .0090 * math.sin(i * TAU / 7), .002 + .030 * i / 35) for i in range(36)], geo.ngon(4, .0023), caps=False), None if Q.radial >= 1 else 'steel', xf=M((0, 0, .014)))
            g.add(lathe([(0, .044), (.0100, .044, .002), (.0100, .066, .002), (.0066, .070, .002), (.0066, L * .55, .001), (.0084, L * .55 + .001, .001), (.0084, L * .55 + .013, .001), (.0046, L * .55 + .016, .001),
                             (.0040, L - .012), (.0072, L - .010, .002), (.0072, L + .004, .003), (0, L + .006)], 16), 'dark')
        r.add(g, None, n, 'core', mirror=False, xf=M(o))


# ----------------------------------------------------------------------- head
def head(r, S):
    with quality(Q.name, **(HEAD if Q.radial < 1 else {})), form(corner=3, round=True, crisp=1.45, sag=.55, cap=56):
        _head(r, S)


def _head(r, S):
    n, h = S.head('neck'), S.head('head')
    with coarse(30, .8):
        r.add(P.bellows(n + Vector((.000, 0, -.030)), h + Vector((-.014, 0, .020)), ('spine_03', 'head'), (.058, .066), 6, .13, (.058, .064)))
    for y, x in ((.060, .044), (.062, -.044)):          # tilt cylinders of the neck
        with coarse():
            r.add(P.piston(n + Vector((x, y, -.024)), h + Vector((x * .9 - .012, y * .98, .022)), .0090, ('neck', 'neck'), .4, ports=False), module='head', mirror=True)
    a, c = n + Vector((-.070, .034, -.016)), h + Vector((-.092, .032, .050))
    with coarse():
        r.add(P.flex(P.cable([a, a + Vector((-.032, .008, .034)), c + Vector((-.034, .002, -.034)), c], .0085, 'corrugated'), 'spine_03', 'head', a, c), mirror=True)
    b, F = 'head', S.frame('head')
    k = Loft([box8(.000, .160, .152, .5, .014, -.004), box8(.028, .216, .204, .45, .020, .000), box8(.084, .238, .230, .42, .024, .002), box8(.152, .236, .230, .42, .028, .000), box8(.198, .200, .198, .46, .030, -.004), box8(.226, .136, .136, .5, .024, -.008)], F, .02)
    with coarse(24):
        r.add(body(k, bevel=.007), 'polymer', b)
    o = Loft([box8(.000, .182, .174, .5, .016, -.002), box8(.030, .238, .226, .44, .024, .002), box8(.086, .262, .254, .38, .032, .003), box8(.154, .260, .256, .38, .036, .000), box8(.202, .222, .220, .42, .038, -.004),
              box8(.233, .160, .156, .5, .030, -.008), box8(.247, .090, .086, .5, .020, -.010)], F, .022)
    # crown: two halves with a centre rail; a thick brow over the optic
    crown = [(.745, .032, .008, .006), (.735, .150, .010, .012), (.640, .205, .010), (.625, .330, .010, .012), (.625, .468, .008), (.955, .455, .006), (.955, .045, .006)]
    r.add(plate(o, crown, .0095, .005, .0036, groove=(.0095, .0034, .0019)), 'armor', b, mirror=True)
    r.add(P.bolts_on(o, [(.800, .100), (.720, .235), (.720, .420)], .0100, h=.0145), None, b, mirror=True)
    r.add(plate(o, sym([(.690, .024, .004, .003), (.985, .030, .004, .004)]), .0120, .005, .0032), 'armor2', b)
    r.add(lathe([(0, 0), (.058, 0), (.058, .012, .004), (.046, .019, .004), (.030, .019, .002), (.028, .014, .002), (0, .014)], 40), 'armor2', b, xf=F @ M((-.010, 0, .2395)))
    r.add(P.around(P.bolt(.0100, 'socket', washer=False), 6, .0385), None, b, xf=F @ M((-.010, 0, .2585)))
    r.add(plate(o, [(.30, .527, .006), (.30, .473, .006), (.985, .465, .006), (.985, .535, .006)], .0090, .004, .0030, recess=(.008, .002)), 'armor2', b)
    brow = [(.700, -.158, .012), (.795, -.092, .014), (.795, .092, .014), (.700, .158, .012), (.632, .140, .012), (.664, .070, .014), (.664, -.070, .014), (.632, -.140, .012)]
    r.add(plate(o, brow, .0140, .012, .0044), 'armor_hit', b)
    r.add(inlay(o, patch(o, .790, .330, .034, .070), .0145), None, b, mirror=True)
    # face: dark mask, optic barrel
    mask = sym([(.150, .100, .008, .010), (.330, .150, .008, .008), (.600, .150, .008, .010), (.640, .070, .006)])
    us = np.linspace(.2, .6, 200)
    ue = us[np.argmin(np.abs(np.array([(F.inverted() @ Vector(o.point(u, 0.0))).z for u in us]) - .098))]      # the lens sits in a hole of the mask
    du, dv = o.du(ue, 0, .0625), o.dv(ue, 0, .0625)
    eye = [(ue + du * math.sin(t), dv * math.cos(t), 0) for t in np.arange(20 if Q.radial < 1 else 72) * TAU / (20 if Q.radial < 1 else 72)]
    r.add(plate(o, mask, .0060, .002, .0024, holes=[eye]), 'polymer', b)
    eye_at = F @ Vector((.130, 0, .098))                      # front of the lens barrel
    E = look(eye_at, (1, 0, -.03), (0, 1, 0))
    R = .058
    r.add(lathe([(0, -.022), (.0820, -.022), (.0820, .010, .003), (.0745, .014, .002), (.0745, .022, .002), (.0690, .024), (.0690, .040, .003), (.0620, .043, .003), (.0595, .028, .002), (.0590, -.012), (0, -.012)], 72), 'dark', b, xf=E)
    kn = lambda q: (lambda a: q * (1 + .014 * np.sign(np.sin(a * 48))))
    r.add(rings([(.069, .0255), (kn(.0722), .0260), (kn(.0722), .0350), (.069, .0355)], 48 * 6 if Q.grooves else 72), 'steel', b, xf=E)
    r.add(P.around(P.bolt(.0088, 'socket', washer=False), 8, .0782, 22.5), None, b, xf=E @ M((0, 0, .0115)))
    r.add(optic(R, .038, .029), None, b, xf=E @ M((0, 0, .026)))
    # shutter lids ride on the barrel
    lid = quality(Q.name, turn=34.0, span=.09, small=Q.small, radial=Q.radial) if Q.radial < 1 else quality(Q.name)
    with lid, form(corner=1, round=False):
      for i, (nm, a0, a1) in enumerate((('x_shutter_01', 29, 151), ('x_shutter_02', 218, 322))):
          n_ = 40 if Q.radial >= 1 else 15
          A = np.radians(np.linspace(a0, a1, n_))
          out, inn = .0755, (.0390 if i == 0 else .0520)
          pts = [(out * math.cos(t), out * math.sin(t), .0008) for t in A]
          yi = inn * (1 if i == 0 else -1)
          xe = math.sqrt(max(.0, .0630 ** 2 - (inn * .62) ** 2))
          pts += [(-.0585, yi * 1.02, .003), (-.018, yi * .82, .010), (.018, yi * .82, .010), (.0585, yi * 1.02, .003)] if i == 0 else [(xe * .86, yi * .80, .003), (xe * .40, yi * .98, .006), (-xe * .40, yi * .98, .006), (-xe * .86, yi * .80, .003)]
          # local X of E is the robot's left, Y is up or down: fix the sign from the frame
          up = 1 if E.col[1].z > 0 else -1
          r.add(bracket([(x, y * up, q) for x, y, q in pts], .0050, .0014), 'armor2' if i else 'armor_hit', nm, 'head', xf=E @ M((0, 0, .0555 if i == 0 else .0490)))
          if i == 0:                                          # wiper lip and bolted stiffener on the upper lid
              edge = [(-.0585, .0398), (-.018, .0320), (.018, .0320), (.0585, .0398)]
              r.add(bracket([(x, (y - .0022) * up, .0008) for x, y in edge] + [(x, (y + .0042) * up, .0008) for x, y in edge[::-1]], .0068, .0012), 'steel', nm, 'head', xf=E @ M((0, 0, .0550)))
              B_ = np.radians(np.linspace(44, 136, 12 if Q.radial < 1 else 30))
              r.add(bracket([(.0655 * math.cos(t), .0655 * math.sin(t) * up, .001) for t in B_] + [(-.038, .0440 * up, .004), (.038, .0440 * up, .004)], .0030, .0012), 'armor2', nm, 'head', xf=E @ M((0, 0, .0600)))
              for x in (-.030, .030):
                  r.add(P.bolt(.0072, 'socket', washer=False), None, nm, 'head', xf=E @ M((x, .0510 * up, .0625)))
    # sensors beside the optic: range finder and microphone slots
    r.add(P.lens(.0095, .010, 'light', glass=False), None, b, xf=o.frame(.560, .128, .008))
    r.add(P.vent(.034, .020, 3, .007), None, b, xf=o.frame(.560, -.130, .0070) @ M(rot=(0, 0, 90)))
    # boxer's head guard: cheek plates, ear drives
    cheek = [(.140, .130, .008, .012), (.120, .285, .014, .018), (.330, .345, .016, .020), (.600, .335, .014, .018), (.600, .185, .010, .008), (.460, .158, .008, .008), (.300, .150, .008, .008)]
    r.add(plate(o, cheek, .0110, .006, .0040, groove=(.010, .0034, .0019)), 'armor', b, mirror=True)
    r.add(P.bolts_on(o, [(.220, .172), (.240, .285), (.540, .200)], .0105, h=.0170), None, b, mirror=True)
    with coarse(15, 1.8), form(sag=.55):
        r.add(P.drive(.039, .030, 3, 'dark', 'frame', 'light', 6), None, b, xf=o.frame(.430, .262, .016), mirror=True)
    with coarse(24):
        r.add(plate(o, [(.110, .365, .008, .010), (.110, .462, .008, .012), (.590, .462, .008, .010), (.590, .365, .008, .010)], .0085, .003, .003, recess=(.008, .0024), holes=[cut(o, .36, .415, .026, .036)]), 'armor2', b, mirror=True)
    with coarse():
        r.add(louvre(o, .36, .415, .040, .030, 3, .0092, .009), None, b, mirror=True)
    # jaw: thick guard with breathing slots, hinged at the ears
    j = Loft([box8(-.008, .188, .164, .5, .018, .012), box8(.024, .262, .226, .44, .024, .012), box8(.056, .286, .238, .42, .026, .012)], F, .014)
    r.add(plate(j, sym([(.060, .085, .008, .012), (.480, .165, .010), (.940, .150, .008, .014), (.940, .110, .008, .006), (.700, .075, .008, .008)]), .0120, .004, .0042, groove=(.0095, .0034, .0019)), 'armor_hit', 'jaw')
    r.add(P.bolts_on(j, [(.55, .135), (.55, -.135)], .0105, h=.0162), None, 'jaw')
    for v in (-.052, -.018, .018, .052):
        with coarse():
            r.add(slab([q[:2] for q in octa(.030, .0085, .003, .002)], .003, .0006), 'black', 'jaw', xf=j.frame(.42, v, .0165))


def trunk(r, S):
    pelvis(r, S), waist(r, S), chest(r, S), head(r, S)
