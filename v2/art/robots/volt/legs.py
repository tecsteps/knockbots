"""VOLT's leg and boot (left side)."""
from forms import *
from arms import PL, PT


def thigh(r, S):
    b, F, L = 'thigh_L', S.frame('thigh_L'), S.length('thigh_L')
    # hip housing: a split ring that clasps the pelvis drive. It runs down into the thigh beam;
    # the yellow cap turns with the leg under the pelvis fender
    C = F @ J                                                                  # Z out of the body, Y down the thigh
    r.add(lathe([(.0745, -.044), (.0890, -.044, .004), (.0945, -.034, .004), (.0945, .026, .004), (.0860, .040, .006), (.0745, .040), (.0745, -.044)], 48), 'frame', b, xf=C)
    r.add(lathe([(.0935, -.020), (.0975, -.018, .001), (.0975, -.004, .001), (.0935, -.002)], 48), 'steel', b, xf=C)
    r.add(lathe([(.0, .034), (.070, .034), (.0905, .038, .003), (.0905, .0445, .003), (.0800, .0530, .004), (.0560, .0560, .004), (.0520, .0500, .002), (0, .0500)], 48), 'armor_hit', b, xf=C)
    with coarse(36, .9):
        r.add(P.hub(.0500, .020, 8, 'steel', 'dark'), None, b, xf=C @ M((0, 0, .0495)))
    if Q.radial >= 1:
        r.add(P.around(P.bolt(.0100, 'hex'), 8, .0700, 22.5), None, b, xf=C @ M((0, 0, .0540)))
    for a in (1, -1):                                                          # clamp ears with their bolt
        r.add(bracket([(-.020, -.016, .004), (.020, -.016, .004), (.020, .016, .004), (-.020, .016, .004)], .012, .002), 'frame', b, xf=C @ M((a * .0085, -.101, -.006), (0, 90, 0)))
    r.add(P.bolt(.0140, 'hex'), None, b, xf=C @ M((.0150, -.104, -.006), (0, 90, 0)))
    # forged femur from the ring down to the knee, a gusset on each face: it carries the torso
    hb = Loft([box8(.052, .166, .080, .40, .016, 0, .006), box8(.092, .146, .096, .40, .018, 0, .003), box8(.140, .122, .108, .40, .018), box8(.215, .106, .108, .40, .016)], F, .016)
    r.add(body(hb, bevel=.005), 'frame', b)
    for a in (1, -1):
        m = .5 + a * .25
        r.add(plate(hb, [(.12, m - .085, .006, .010), (.12, m + .085, .006, .010), (.88, m + .062, .006, .008), (.88, m - .062, .006, .008)], .006, -.0005, .002, recess=(.007, .0022)), 'cast', b)
        r.add(P.bolts_on(hb, [(.28, m), (.74, m)], .0125, 'hex', h=.0050), None, b)
    r.add(P.strut(S, b, .100, .110, (.14, .90), .84))
    t = Loft([box8(L * .18, .214, .190, .46, .028, .000, -.010), box8(L * .34, .252, .226, .40, .036, .002, -.010), box8(L * .56, .236, .216, .40, .036, .002, -.006), box8(L * .80, .186, .172, .44, .028), box8(L * .91, .162, .150, .46, .024)], F, .025)
    r.lofts['t'] = t
    # cuisse: one shell from the inside of the thigh round the front to the back of the outside.
    # Its upper edge follows the hip cap, its lower edge the knee drive
    cuisse = [(.03, -.075, .012, .018), (.03, .078, .010, .018), (.26, .138, .012), (.70, .128, .012), (.975, .080, .008, .016), (.975, -.082, .008, .014), (.875, -.150, .012), (.865, -.262, .012, .014),
              (.76, -.340, .012, .020), (.38, -.372, .014), (.15, -.352, .014, .020), (.105, -.270, .014), (.105, -.165, .012)]
    with form(corner=2):
        r.add(plate(t, cuisse, .0120, .005, .0042, groove=(.0130, .0042, .0024)), 'armor', b)
    r.add(plate(t, [(.10, -.055, .010, .014), (.10, .070, .010, .014), (.86, .066, .008, .012), (.86, -.060, .008, .012), (.75, -.120, .010), (.66, -.305, .010, .014), (.42, -.330, .012), (.24, -.310, .012, .014), (.22, -.170, .012)], .0055, -.0095, .002, recess=(.011, .0022)), 'cast', b)      # liner
    r.add(plate(t, sym([(.22, .058, .006, .010), (.70, .040, .006, .010)]), .0060, .0165, .0024, recess=(.0065, .002)), 'armor2', b)
    r.add(plate(t, [(.30, -.318, .008, .012), (.30, -.168, .008, .012), (.64, -.158, .008, .012), (.64, -.300, .008, .014)], .0055, .0168, .0026), 'armor', b)                          # bolted doubler on the outside
    r.add(P.bolts_on(t, [(.12, .088), (.12, -.092), (.80, .098), (.82, -.105), (.24, -.335), (.76, -.300)], .0125, 'hex', h=.0172), None, b)
    r.add(P.bolts_on(t, [(.34, -.300), (.34, -.186), (.60, -.176), (.60, -.282)], .0100, 'rivet', h=.0222), None, b)
    # inner guard: hinged to the shell on the inside, dark
    r.add(plate(t, [(.22, .170, .010, .014), (.20, .300, .010), (.26, .412, .010, .014), (.54, .418, .010, .012), (.86, .330, .008, .016), (.90, .180, .008, .014), (.60, .158, .010)], .0090, .003, .0032, groove=(.0090, .0032, .0018)), 'armor2', b)
    r.add(P.bolts_on(t, [(.32, .205), (.33, .382), (.76, .200), (.58, .372)], .0105, h=.0120), None, b)
    for u in (.36, .60):
        r.add(knuckle_hinge(t, u, .149, .0130, .040, .0066), None, b)
    r.add(carrier(t, [(.17, .030, .058), (.17, -.120, .056), (.70, .055, .048), (.70, -.090, .048), (.34, -.340, .062), (.62, -.325, .060), (.36, .375, .056), (.62, .350, .050), (.34, .215, .058), (.72, .215, .046)], .055, .030, .012), None, b)
    r.add(inlay(t, patch(t, .47, -.236, .070, .062), .0225), None, b)
    r.add(chevrons(t, .85, 0, 3, .012, .013, .0170, rot=90), None, b)
    r.add(slot(t, .55, .275, .006, .040, .0122), None, b)
    # hamstring line pair with clamp block
    with coarse():
        r.add(P.cable([F @ Vector((-.046, -.050, L * .22)), F @ Vector((-.074, -.056, L * .40)), F @ Vector((-.074, -.054, L * .64)), F @ Vector((-.050, -.048, L * .82))], .0095, 'braided', clamps=2), None, b)


def shin(r, S):
    t, F, L = 'thigh_L', S.frame('thigh_L'), S.length('thigh_L')
    s, G, LS = 'shin_L', S.frame('shin_L'), S.length('shin_L')
    with coarse(36, .8):
        r.add(P.hinge(.066, .174, t, s, light=None, bolts=8), xf=G @ J)
    r.add(ram(S, 'knee', .0215, .152, .150))
    r.add(P.lug(S.acts['knee'][0], F @ Vector((-.026, 0, L * .36)), .021, .017), None, t)
    r.add(P.lug(S.acts['knee'][1], G @ Vector((-.030, 0, LS * .22)), .021, .017), None, s)
    # knee guard on its half-angle bracket
    kc = Loft([box8(-.092, .092, .104, .5, .018, .040), box8(-.042, .128, .146, .42, .026, .036), box8(.032, .130, .148, .42, .026, .036), box8(.088, .090, .102, .5, .018, .042)], G, .02)
    kn = sym([(.04, .092, .010, .014), (.36, .182, .012, .010), (.64, .182, .012, .010), (.955, .088, .010, .014)])
    r.add(plate(kc, kn, .0120, .004, .0042, groove=(.012, .0036, .0020)), 'armor2', 'kneecap_L')
    r.add(plate(kc, sym([(.16, .060, .006, .010), (.40, .112, .008), (.62, .112, .008), (.83, .058, .006, .010)]), .0085, .0152, .0036), 'knuckle', 'kneecap_L')
    r.add(P.bolts_on(kc, [(.50, .150), (.50, -.150), (.27, 0), (.72, 0)], .0120, 'hex', h=.0160), None, 'kneecap_L')
    for q in (1, -1):
        r.add(bracket([(-.020, -.016, .008), (.060, -.020, .006), (.060, .020, .006), (-.020, .016, .008)], .010, .002), 'dark', 'kneecap_L', xf=G @ M((.014, q * .058, 0), (90, 0, 0)))
    for y, k, kind in ((.048, .0100, 'corrugated'), (-.048, .0085, 'corrugated')):
        r.add(hose([F @ Vector((-.030, y, L * .68)), F @ Vector((-.064, y * 1.28, L * .88)), G @ Vector((-.066, y * 1.28, LS * .10)), G @ Vector((-.034, y * .9, LS * .30))], k, (t, s), kind))
    # shin core: complete without the armour
    with coarse():
        r.add(P.strut(S, s, .086, .096, (.13, .92), .82))
    with coarse():
        r.add(P.cable([G @ Vector((.038, .042, LS * .20)), G @ Vector((.054, .048, LS * .42)), G @ Vector((.050, .046, LS * .68)), G @ Vector((.036, .040, LS * .86))], .0080, 'braided', clamps=2), None, s)
    with coarse():
        r.add(P.cable([G @ Vector((.038, -.042, LS * .20)), G @ Vector((.054, -.048, LS * .42)), G @ Vector((.050, -.046, LS * .68)), G @ Vector((.036, -.040, LS * .86))], .0065, 'spiral', clamps=1), None, s)
    r.add(coil(.024, .070, 6, .011), None, s, xf=G @ M((.012, 0, LS * .40)) @ M((.040, 0, 0)))
    # forged ankle guard on the strut: fills the arch of the greave, stays when the armour is gone
    ag = Loft([box8(LS * .56, .112, .112, .42, .018, .006), box8(LS * .76, .126, .128, .42, .022, .008), box8(LS * .915, .108, .118, .44, .018, .006)], G, .02)
    r.add(plate(ag, [(.02, -.225, .008, .012), (.02, .225, .008, .012), (.72, .235, .010), (.985, .130, .008, .012), (.985, -.130, .008, .012), (.72, -.235, .010)], .0100, .002, .0036, groove=(.0100, .0034, .0019)), 'armor2', s)
    r.add(P.bolts_on(ag, [(.86, .105), (.86, -.105), (.40, .170), (.40, -.170)], .0110, 'hex', h=.0120), None, s)
    r.add(slot(ag, .66, 0, .006, .034, .0122), None, s)
    # greave: one mass with the calf high up and a clear taper to the ankle. The front edge is
    # cut out over the instep so that the ankle can bend; the sides reach further down
    c = Loft([box8(LS * .13, .176, .166, .46, .026, -.004), box8(LS * .26, .238, .218, .40, .036, -.006), box8(LS * .42, .258, .238, .37, .040, -.008), box8(LS * .62, .240, .226, .37, .038, -.002), box8(LS * .80, .210, .206, .38, .034, .002), box8(LS * .92, .194, .196, .40, .030, .002)], G, .03)
    r.lofts['c'] = c
    k = 'shin_L'
    front = sym([(.035, .125, .010, .018), (.20, .205, .014), (.36, .272, .014), (.74, .276, .012), (.945, .262, .010, .016), (.955, .205, .010, .014), (.715, .085, .016)])
    with form(corner=2):
        r.add(plate(c, front, .0130, .006, .0044, groove=(.0135, .0040, .0022)), 'armor_leg', s, k)
    r.add(plate(c, sym([(.09, .080, .010, .016), (.26, .170, .012), (.40, .232, .012), (.70, .236, .012), (.86, .226, .010, .012), (.62, .070, .014)]), .0055, -.0090, .002, recess=(.011, .0022)), 'cast', s, k)      # liner
    # strike ridge down the middle, one doubler on each side
    r.add(plate(c, sym([(.09, .062, .008, .016), (.48, .050, .010), (.635, .032, .008, .010)]), .0095, .0190, .0040), 'armor_hit', s, k)
    r.add(P.bolts_on(c, [(.16, 0), (.56, 0)], .0130, 'hex', h=.0287), None, s, k)
    r.add(P.bolts_on(c, [(.11, .100), (.11, -.100), (.82, .175), (.82, -.175), (.42, .248), (.42, -.248)], .0125, 'hex', h=.0192), None, s, k)
    for a in (1, -1):
        o = [(u, a * v, *q) for u, v, *q in ((.165, .290, .012), (.125, .340, .014), (.125, .400, .014), (.165, .452, .014), (.42, .462, .014), (.70, .440, .012), (.945, .410, .010, .018), (.945, .292, .010, .012), (.36, .290, .012))]
        if a < 0:
            o = o[::-1]
        r.add(plate(c, o, .0110, .005, .0044, holes=[cut(c, .36, a * .372, .044, .056)]), 'armor_leg', s, k)
        r.add(P.bolts_on(c, [(.16, a * .425), (.58, a * .432), (.86, a * .320), (.86, a * .398)], .0110, h=.0160), None, s, k)
        r.add(louvre(c, .36, a * .372, .060, .048, 4, .0160), None, s, k)
        r.add(inlay(c, patch(c, .68, a * .348, .064, .060), .0160), None, s, k)
        for u in (.44, .64):                                   # the calf swings open on two hinges
            r.add(knuckle_hinge(c, u, a * .283, .0140, .040, .0068), None, s, k)
    r.add(latch(c, .80, -.283, .0165, 90, .038, .018), None, s, k)
    r.add(carrier(c, [(.17, .060, .064), (.17, -.060, .064), (.60, .100, .058), (.60, -.100, .058), (.40, .215, .066), (.40, -.215, .066), (.26, .400, .072), (.26, -.400, .072), (.72, .400, .056), (.72, -.400, .056)], .060, .032, .012), None, s, k)


def boot(r, S):
    s, G, LS = 'shin_L', S.frame('shin_L'), S.length('shin_L')
    A, f, t = S.head('foot_L'), 'foot_L', 'toe_L'
    y, bx, tl, az = A.y, S.p['toe_x'], S.p['toe_len'], A.z
    with coarse(36, .8):
        r.add(P.hinge(.044, .124, f, s, bolts=6), xf=M(A) @ M(rot=(90, 0, 0)))
    r.add(ram(S, 'ankle', .0165, .145, .155))
    r.add(P.lug(S.acts['ankle'][0], G @ Vector((-.020, 0, LS * .47)), .017, .014), None, s)
    r.add(P.lug(S.acts['ankle'][1], A + Vector((-.062, 0, -.040)), .017, .014), None, f)
    for a in (1, -1):
        r.add(bracket([(-.042, -.062, .006), (.052, -.062, .006), (.034, .016, .024), (-.026, .016, .024)], .014, .003), 'frame', f, xf=M(A + Vector((0, a * .054, 0)), (90, 0, 0)))
    w, he, so = .208, .144, .024
    F = Matrix(((0, 0, 1, 0), (0, -1, 0, y + .004), (1, 0, 0, 0), (0, 0, 0, 1)))       # X up, Y towards the body, Z forward
    up = lambda h, z0=so: z0 + h / 2
    B = Loft([box8(-he, .070, w * .74, .5, .014, up(.070)), box8(-he * .60, .100, w * .92, .42, .018, up(.100)), box8(-.006, .108, w * .96, .40, .018, up(.108)), box8(bx * .46, .086, w * .99, .40, .018, up(.092)), box8(bx - .012, .080, w * 1.0, .42, .016, up(.070))], F, .02)
    r.add(body(B, bevel=.006), 'frame', f)
    # instep: two shingles; heel cup; flanks
    r.add(plate(B, rect(.745, .985, -.190, .190, .008, .012), .0095, .003, .0034, groove=(.0085, .0031, .0017)), 'armor_leg', f)
    r.add(plate(B, sym([(.560, .150, .008, .012), (.800, .165, .008, .010)]), .0095, .0125, .0034, groove=(.0085, .0031, .0017)), 'armor_leg', f)
    for a in (1, -1):
        o = [(.10, a * .210, .008, .010), (.06, a * .335, .008, .010), (.94, a * .335, .008, .008), (.96, a * .225, .008, .010), (.62, a * .190, .008, .010), (.42, a * .210, .008, .010)]
        r.add(plate(B, o, .0090, .003, .0036), 'armor_leg', f)
        r.add(P.bolts_on(B, [(.16, a * .270), (.50, a * .275), (.88, a * .280)], .0110, h=.0125), None, f)
        r.add(plate(B, rect(.24, .40, a * .235, a * .305, .004, .005), .004, .0125, .0014, recess=(.004, .0014)), 'armor2', f)
    H = Loft([box8(-he - .022, .070, w * .62, .5, .014, up(.066)), box8(-he + .006, .096, w * .86, .44, .018, up(.084)), box8(-he + .040, .102, w * .98, .42, .018, up(.092))], F, .012)
    r.add(body(H, bevel=.007), 'armor2', f)
    r.add(P.bolts_on(H, [(.45, .25), (.45, .75)], .0110, h=.0004), None, f)
    heel = Loft([box8(.012, w * .62, .030, .5, .008, 0), box8(.040, w * .66, .040, .44, .010, 0), box8(.078, w * .50, .030, .5, .008, 0)], Matrix(((0, -1, 0, -he - .016), (1, 0, 0, y + .004), (0, 0, 1, so), (0, 0, 0, 1))), .006)
    r.add(body(heel, bevel=.004), 'rubber', f)
    r.add(plate(H, [(.30, -.170, .008, .012), (.30, .170, .008, .012), (.98, .185, .008, .008), (.98, -.185, .008, .008)], .0085, .001, .0032, groove=(.0085, .0031, .0017)), 'armor_leg', f)
    # sole: rubber lugs under a steel plate
    def tread(x0, x1, bone, taper=1.0, n=None):
        ww = w * 1.06
        o = octa(x1 - x0, ww * (1 + taper) / 2, .016, .008)
        r.add(bracket([(p + (x0 + x1) / 2, q, k) for p, q, k in o], .013, .0026), 'dark', bone, xf=M((0, y + .004, .0235)))
        n = n or max(2, int((x1 - x0) / .034))
        for i in range(n):
            a, b = x0 + (x1 - x0) * (i + .09) / n, x0 + (x1 - x0) * (i + .91) / n
            for q in (1, -1):
                e = ww * .49 * (1 - (1 - taper) * (a - x0) / (x1 - x0) * .8)
                r.add(slab([(a, q * ww * .05, .003), (b, q * ww * .05, .003), (b + .004, q * e, .005), (a + .004, q * e, .005)][::q], .018, .0026).xf(M((0, y + .004, .009), (180, 0, 0)) @ Matrix.Diagonal((1, -1, 1, 1))) if Q.radial < 1 else bracket([(a, q * ww * .05, .003), (b, q * ww * .05, .003), (b + .004, q * e, .005), (a + .004, q * e, .005)], .018, .0026).xf(M((0, y + .004, .009))), 'rubber', bone)
    tread(-he * 1.04, bx - .008, f)
    r.add(lathe([(0, -w * .48), (.018, -w * .48, .003), (.018, w * .48, .003), (0, w * .48)]), 'steel', f, xf=M((bx, y + .004, .044), (90, 0, 0)))
    T = Loft([box8(bx + .010, .078, w * 1.0, .42, .016, up(.068)), box8(bx + tl * .50, .078, w * .98, .44, .020, up(.068)), box8(bx + tl * .90, .058, w * .86, .5, .018, up(.058)), box8(bx + tl * 1.03, .040, w * .72, .5, .012, up(.040))], F, .018)
    r.add(body(T, bevel=.006), 'frame', t)
    # steel toe cap over two yellow plates
    r.add(plate(T, sym([(.40, .215, .008, .010), (.985, .200, .008, .014)]), .0110, .004, .0042, groove=(.0100, .0034, .0019)), 'knuckle', t)
    r.add(plate(T, sym([(.02, .225, .008, .012), (.46, .230, .008, .008)]), .0085, .0015, .0032), 'armor_hit', t)
    r.add(P.bolts_on(T, [(.18, .150), (.18, -.150)], .0115, h=.0100), None, t)
    for a in (1, -1):
        r.add(plate(T, [(.06, a * .255, .006, .006), (.06, a * .345, .006, .006), (.80, a * .345, .006, .008), (.70, a * .255, .006, .008)], .0075, .002, .0028), 'armor2', t)
    tread(bx + .010, bx + tl * 1.02, t, .80, 3)


def legs(r, S):
    thigh(r, S), shin(r, S), boot(r, S)
