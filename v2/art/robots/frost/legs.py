"""FROST's leg (left side): square and planted. White jacket and enamel cuisse, square knee block, a
framed greave, a safety boot with an aluminium cap and ice cleats."""
from forms import *


def thigh(r, S):
    b, F, L = 'thigh_L', S.frame('thigh_L'), S.length('thigh_L')
    C = F @ J
    r.add(lathe([(0, -.052), (.080, -.052, .004), (.084, -.042, .004), (.084, .040, .004), (.074, .054, .006), (0, .056)], 40), 'cast', b, xf=C)
    A = Loft([box8(L * .11, .148, .146, .26, .024, .002, -.006), box8(L * .26, .208, .190, .20, .030, .008, -.006), box8(L * .58, .202, .188, .20, .030, .010, -.004), box8(L * .77, .150, .150, .26, .024, .006, -.002)], F, .02)
    r.lofts['T'] = A
    r.add(body(A, bevel=.005), 'cast', b)
    U = lambda d: ul(A, F, d)
    # jacket all round, laced at the back
    r.add(jacket(A, U(L * .150), U(L * .745), .53, 1.47, 4, 7, .013, .001, .0090), None, b)
    r.add(lacing(A, U(L * .185), U(L * .640), .462, .538, 5, .012), None, b)
    # drive cap at the hip: the axle of the whole leg, in bare metal
    r.add(lathe([(0, .050), (.066, .050), (.070, .080, .004), (.082, .086, .004), (.082, .098, .004), (.066, .106, .004), (.050, .106, .002), (.048, .100, .002), (.030, .100, .002), (.028, .112, .003), (0, .112)], 40), 'strike', b, xf=C)
    r.add(P.around(bolt(.0125, leak=False), 8, .0735), None, b, xf=C @ M((0, 0, .0985)))
    # cuisse: enamel slab over front and outside, carried by two forged arms
    o = [(U(L * .245), .800, .012, .016), (U(L * .245), 1.115, .012, .016), (U(L * .640), 1.105, .012, .010), (U(L * .765), 1.060, .012, .010), (U(L * .765), .850, .012, .012), (U(L * .640), .790, .012, .010)]
    with form(corner=2, round=True):
        r.add(plate(A, o, .0125, .0245, .0044, groove=(.0125, .0032, .0018)), 'enamel', b)      # one calm sheet: a raised field on top cut through it
    q = [(U(L * .290), .835), (U(L * .290), 1.080), (U(L * .690), .862), (U(L * .690), 1.045)]
    r.add(bolts(A, q, .0135, .037, leak=False), None, b)
    r.add(P.standoffs(A, q, .030, .020, .025), None, b)
    # inspection hatch on the slab, over-centre latch; the right leg has the pressure gauge of the leg circuit above it
    hv = .955
    r.add(plate(A, rect(U(L * .430), U(L * .620), hv - .062, hv + .062, .010, .006), .0052, .0362, .0020, groove=(.0070, .0022, .0012)), 'enamel', b)
    r.add(bolts(A, [(U(L * .450), hv - .048), (U(L * .600), hv - .048)], .0085, .0410, leak=False), None, b)
    r.add(latch(A, U(L * .525), hv + .064, .0405, 90, .040, .020), None, b)
    X = A.frame(U(L * .350), hv, .0365)
    dial = Group()
    dial.add(lathe([(0, 0), (.0225, 0, .001), (.0225, .010, .0025), (.0190, .0115, .001), (.0180, .0070), (0, .0070)], 26), 'alu')
    dial.add(lathe([(0, .0060), (.0178, .0060), (.0178, .0074), (0, .0074)], 22), 'decal' if False else 'quilt')
    dial.add(slab([(-.0012, -.004), (.0012, -.004), (.0007, .0145), (-.0007, .0145)], .0008, .0002), 'red', xf=M((0, 0, .0080), (0, 0, 38)))
    if Q.grooves:
        for i in range(9):
            a_ = math.radians(-120 + 30 * i)
            dial.add(slab([(-.0006, .0125), (.0006, .0125), (.0006, .0162), (-.0006, .0162)], .0004, .0001), 'black', xf=M((0, 0, .0077), (0, 0, math.degrees(a_))))
    right(r, dial, None, b, None, X)
    left(r, idplate(A, U(L * .350), hv, .050, .024, .0375), None, b)
    # straps behind the cuisse
    for d, v in ((.285, .60), (.665, .60)):
        r.add(band(A, U(L * d), .022, .0036, .0190, .52, 1.48, buckle=v), None, b)
    # knee fork: two cheeks on the axle
    for s in (1, -1):
        r.add(bracket([(-.046, L * .70, .010), (.046, L * .70, .010), (.060, L * .93, .018), (.048, L + .040, .030), (0, L + .058, .030), (-.048, L + .040, .030), (-.060, L * .93, .018)], .018, .0038, [(0, L * .84, .012)]).xf(XZ), 'cast', b, xf=F @ M((0, s * .072, 0)))
        r.add(lathe([(0, 0), (.041, 0, .003), (.041, .011, .003), (.029, .016, .003), (.027, .012, .001), (0, .012)], 30), 'strike', b, xf=F @ M((0, s * .080, L)) @ M(rot=(-90 * s, 0, 0)))
        r.add(P.around(bolt(.0100, leak=False), 6, .0345), None, b, xf=F @ M((0, s * .0905, L)) @ M(rot=(-90 * s, 0, 0)))
    r.add(ram(S, 'knee', .0200))
    r.add(P.lug(S.acts['knee'][0], F @ Vector((-.050, 0, L * .30)), .018, .015), None, b)


def knee(r, S):
    """Square block in front of the axle, on two arms; follows half the bend."""
    b, F = 'kneecap_L', S.frame('kneecap_L')
    K = Loft([box8(-.060, .056, .104, .26, .012, .078), box8(-.034, .074, .128, .22, .016, .082), box8(.036, .074, .128, .22, .016, .082), box8(.064, .054, .102, .26, .012, .076)], F, .010)
    with form(crisp=1.0):
        r.add(body(K, bevel=.0060), 'strike', b)
    r.add(plate(K, [(.16, -.115, .006, .008), (.16, .115, .006, .008), (.84, .115, .006, .008), (.84, -.115, .006, .008)], .007, .000, .0030, groove=(.007, .0022, .0012)), 'enamel', b)
    r.add(P.bolts_on(K, [(.5, .30), (.5, -.30)], .0125, 'hex', h=.0005), None, b)
    for s in (1, -1):
        r.add(bracket([(-.020, -.022, .020), (.004, -.030, .012), (.080, -.022, .008), (.080, .022, .008), (.004, .030, .012), (-.020, .022, .020)], .010, .0024).xf(XZ), 'cast', b, xf=F @ M((0, s * .0565, 0)))


def shin(r, S):
    b, F, L, a = 'shin_L', S.frame('shin_L'), S.length('shin_L'), 'shin_L'
    r.add(lathe([(0, -.060), (.060, -.060, .003), (.060, .060, .003), (0, .060)], 34), 'steel', b, xf=F @ J)
    r.add(P.strut(S, b, .080, .088, (.05, .97), .80, 'cast'), None, b)
    r.add(P.lug(S.acts['knee'][1], F @ Vector((-.034, 0, L * .24)), .018, .015), None, b)
    # behind the armour: hot gas line down to the boot heater, clamps
    for s in (1, -1):
        r.add(pipe([F @ Vector((-.030, s * .046, L * .20)), F @ Vector((-.046, s * .052, L * .32)), F @ Vector((-.046, s * .050, L * .66)), F @ Vector((-.030, s * .040, L * .80))], .0085, 'copper' if s < 0 else 'pipe', 7, frost=False, clamps=(.35, .75)), None, b)
    r.add(ram(S, 'ankle', .0170))
    r.add(P.lug(S.acts['ankle'][0], F @ Vector((-.032, 0, L * .44)), .016, .013), None, b)
    G = Loft([box8(L * .115, .170, .168, .20, .026, .018, -.000), box8(L * .22, .204, .196, .16, .030, .018, -.002), box8(L * .64, .204, .194, .16, .030, .018, -.002), box8(L * .845, .172, .168, .20, .026, .014, -.000)], F, .014)
    r.lofts['G'] = G
    U = lambda d: ul(G, F, d)
    u0, u1 = U(L * .135), U(L * .815)
    vf = [vat(G, .5, .125, d) for d in (-.018, .018)]
    # greave: front door with corner profiles, white flanks, open behind
    with form(corner=2):
        r.add(plate(G, rect(u0, u1, vf[0], vf[1], .005), .0145, .001, .0040), 'alu', b, a)
        r.add(plate(G, rect(u0, u1, -vf[1], -vf[0], .005), .0145, .001, .0040), 'alu', b, a)
        r.add(plate(G, rect(u0, u1, -vf[0], vf[0], .006), .0120, .001, .0032, .0020, groove=(.0115, .0030, .0017)), 'enamel', b, a)
    r.add(plate(G, rect(U(L * .30), U(L * .66), -.060, .060, .010, .010), .006, .0125, .0024, recess=(.007, .0016)), 'enamel', b, a)
    r.add(bolts(G, [(U(L * .175), .5 * (vf[0] + vf[1])), (U(L * .775), .5 * (vf[0] + vf[1])), (U(L * .175), -.5 * (vf[0] + vf[1])), (U(L * .775), -.5 * (vf[0] + vf[1]))], .0130, .0145, leak=False), None, b, a)
    for v0, v1 in ((vf[1] + .003, .400), (.600, 1 - vf[1] - .003)):
        r.add(plate(G, rect(u0, u1, v0, v1, .010), .006, -.005, .002), 'dark', b, a)
        r.add(jacket(G, U(L * .155), U(L * .795), v0 + .006, v1 - .006, 4, 2, .010, .0045, .0075), None, b, a)
    # rear edge rails with the hinges of the flanks
    for v in (.405, .595):
        r.add(plate(G, rect(u0, u1, v - .014, v + .014, .004), .0125, -.004, .0026), 'alu', b, a)
    with form(corner=2):
        r.add(plate(G, rect(U(L * .118), U(L * .160), -.415, .415, .005), .0170, .000, .0040), 'navy', b, a)
        r.add(plate(G, rect(U(L * .790), U(L * .832), -.415, .415, .005), .0170, .000, .0040), 'navy', b, a)
    r.add(carrier(G, [(U(L * .24), .0), (U(L * .70), .0), (U(L * .24), .25), (U(L * .24), .75), (U(L * .70), .25), (U(L * .70), .75)], .034, .026, .010, mat='cast'), None, b)


def boot(r, S):
    f, t, h = 'foot_L', 'toe_L', S.head('foot_L')
    y, tj = h.y + .004, S.head('toe_L')
    r.add(lathe([(0, -.052), (.040, -.052, .004), (.040, .052, .004), (0, .052)], 30), 'steel', f, xf=M(h, (90, 0, 0)))
    # sole: thick rubber slab in two parts, hinge at the ball, steel cleats
    W0, W1 = .082, .088
    r.add(bracket([(-.128, -W0 * .80, .022), (tj.x - .004, -W1, .006), (tj.x - .004, W1, .006), (-.128, W0 * .80, .022)], .034, .005), 'rubber', f, xf=M((0, y, .0185)))
    r.add(bracket([(tj.x + .002, -W1, .006), (tj.x + .108, -W1 * .90, .030), (tj.x + .132, 0, .060), (tj.x + .108, W1 * .90, .030), (tj.x + .002, W1, .006)], .034, .005), 'rubber', t, xf=M((0, y, .0185)))
    for x, bn in ((-.100, f), (-.050, f), (.030, f), (.090, f), (tj.x + .036, t), (tj.x + .078, t)):
        w_ = .058 if x < tj.x + .06 else .050
        r.add(slab([(-.007, -w_), (.007, -w_), (.007, w_), (-.007, w_)], .010, .002), 'strike', bn, xf=M((x, y, .0052)))
    # upper: square enamel box, heel counter, ankle block
    B = Loft([box8(.030, .270, .184, .20, .028, .022, y), box8(.074, .264, .180, .20, .030, .016, y), box8(.112, .200, .160, .22, .030, -.014, y), box8(.134, .138, .124, .26, .024, -.022, y)], M(), .014)
    r.lofts['boot'] = B
    r.add(body(B, bevel=.006), 'navy', f)
    with form(corner=2, round=True):
        r.add(plate(B, [(.05, .165, .010), (.05, .600, .010), (.55, .600, .012), (.80, .520, .012), (.80, .300, .012), (.55, .165, .012)], .0100, .000, .0036, groove=(.010, .0028, .0016)), 'enamel', f, mirror=None)
        r.add(plate(B, [(.05, -.165, .010), (.05, -.395, .010), (.55, -.395, .012), (.80, -.300, .012), (.55, -.165, .012)], .0100, .000, .0036, groove=(.010, .0028, .0016)), 'enamel', f)
    # instep: three shingled plates, white tongue under the greave
    for i, (u0, u1) in enumerate(((.18, .52), (.44, .76), (.68, .96))):
        r.add(plate(B, rect(u0, u1, -.145, .145, .010, .006), .009, .001 + .0065 * i, .0030), ('alu', 'navy', 'navy')[i], f)
    r.add(P.bellows((-.022 + .000, y - .002, .128), (S.head('shin_L').lerp(h, .86).x - .004, h.y - .001, .196), (f, 'shin_L'), (.056, .052), 4, .12, (.048, .046)), module='leg_L')
    # toe: aluminium safety cap, worn bright at the front
    x0 = tj.x
    T = Loft([box8(.030, .148, .186, .28, .030, x0 + .064, y), box8(.066, .142, .182, .30, .032, x0 + .060, y), box8(.096, .114, .162, .34, .032, x0 + .046, y), box8(.108, .080, .130, .40, .026, x0 + .034, y)], M(), .012)
    with form(crisp=1.0):
        r.add(body(T, bevel=.010), 'strike', t)
    r.add(plate(T, rect(.03, .24, -.24, .24, .006), .006, .0, .0022), 'alu', t)
    r.add(P.bolts_on(T, [(.52, .22), (.52, -.22)], .013, 'hex', h=.0), None, t)
    r.add(lathe([(0, -.076), (.017, -.076, .002), (.017, .076, .002), (0, .076)], 20), 'steel', f, xf=M((x0, y, tj.z + .010), (90, 0, 0)))
    # heel: lug of the ankle ram
    q = S.acts['ankle'][1]
    r.add(P.lug(q, Vector((-.078, y, .092)), .016, .013), None, f)


def marks(r, S):
    G, F, L = r.lofts['G'], S.frame('shin_L'), S.length('shin_L')
    r.decal(stencil(G, ul(G, F, L * .72), 0, 'KG 480', .0170, .0131, rot=180), 'shin_L', module='shin_L', both=True)


def legs(r, S):
    thigh(r, S), knee(r, S), shin(r, S), boot(r, S), marks(r, S)
