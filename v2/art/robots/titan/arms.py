"""TITAN's arm: an excavator's boom. Two shoulder blocks that never belonged together, a bollard of a
forearm, a hand the size of a shovel. Left side is modelled; right() adds what only the right has."""
from forms import *

TILT = 16.0                                              # rest pose holds the arms 32 deg out; the block is square when they hang


def clavicle(r, S):
    b, j = 'clavicle_L', S.head('upperarm_L')
    X = look(Vector((0, .205, j.z)), (0, 1, 0))
    r.add(lathe([(0, 0), (.080, 0), (.080, .052, .004), (.090, .056, .003), (.090, .070, .003), (0, .070)], 40), 'steelw', b, xf=X)


def block(r, S, s):
    """Shoulder block, s = +1 left: olive tank armour. -1 right: faded turquoise from a harbour crane."""
    b, j, m = 'pauldron_L', S.head('upperarm_L'), 'pauldron_L'
    F = M(j, (TILT, 0, 0))
    put = left if s > 0 else right
    t = .017
    if s > 0:
        H = Hull([(-.165, quad(-.150, .150, -.078, .196)), (-.120, quad(-.172, .176, -.094, .214)), (.150, quad(-.172, .176, -.094, .206)), (.215, quad(-.128, .130, -.078, .150))], F)
        p, w = 'olive', 'weld'
    else:
        H = Hull([(-.175, quad(-.165, .165, -.088, .204)), (-.135, quad(-.175, .176, -.094, .212)), (.170, quad(-.175, .176, -.094, .212)), (.200, quad(-.160, .160, -.088, .192))], F)
        p, w = 'teal', 'weld'
    r.lofts['block' + 'LR'[s < 0]] = H
    for i in range(3):
        for k in (0, 1, 3):
            hole = []
            if s < 0 and i == 1 and k == 0:
                hole = [ragged(.10, .80, .045, .075, 12, 9)]
            put(r, H.plate(i, k, t, .002, .008 if i != 1 else .005, holes=hole), p, b, m)
        put(r, H.plate(i, 2, .010, .003, .008, o=rect(.02 if i != 0 else .4, 1, .02, .98, .008)), 'scale', b, m)
        for k in (0, 1, 2, 3):
            put(r, H.edge(i, k, True, .006), None, b, m)
    for i in (1, 2):
        for k in (0, 1, 3):
            put(r, H.edge(i, k, False, .008, r=.0050), None, b, m)
    c, G = H.cap(3, .017, .012, 0, .005)
    put(r, c, p, b, m)
    # inside: a rib cage of angle iron, seen from below; keeps the box from being hollow
    I = Hull([(-.044, quad(-.140, .140, -.060, .176)), (.150, quad(-.140, .140, -.066, .176))], F)
    put(r, I.core(0, 'black'), None, b, m)
    # closed from below: bearing plate high up in the box, a bolted ring round the rubber boot of the arm, gussets to the walls, a lip round the mouth
    zb, za, yi, yo, xo = -.052, (-.155 if s > 0 else -.165), -.074, (.186 if s > 0 else .184), .148
    ang = np.radians(np.linspace(222, -42, 9 if Q.radial < 1 else 40))
    arc = [(.106 * math.cos(a), .106 * math.sin(a), .001) for a in ang]
    put(r, bracket([(-xo, yi, .003), *arc, (xo, yi, .003), (xo, yo, .003), (-.100, yo, .003), (-.100, .078, .006), (-xo, .056, .006)], .012, .002), 'redox', b, m, xf=F @ M((0, 0, zb)))
    put(r, bracket([(.104 * math.cos(a), .104 * math.sin(a), .001) for a in ang] + [(.124 * math.cos(a), .124 * math.sin(a), .001) for a in ang[::-1]], .012, .0024), 'steelw', b, m, xf=F @ M((0, 0, zb - .011)))
    put(r, Group([q for a in np.radians((18, 62, 108, 166)) for q in Group().add(bolt(.0145), xf=F @ M((.1125 * math.cos(a), .1125 * math.sin(a), zb - .017), (180, 0, 0))).items]), None, b, m)
    for x in (-.062, .062):
        put(r, bracket([(yo + .004, za + .012, .004), (yo + .004, zb - .006, .002), (.128, zb - .006, .002), (.128, zb - .022, .008), (yo - .022, za + .012, .008)], .009, .002), 'cast', b, m, xf=F @ M((x, 0, 0)) @ YZ)
    put(r, bracket([(xo, za + .012, .004), (xo, zb - .006, .002), (.124, zb - .006, .002), (.124, zb - .026, .006), (xo - .012, za + .012, .004)], .009, .002).xf(XZ), 'cast', b, m, xf=F @ M((0, .020, 0)))
    W_ = Hull([(za, quad(-xo - .004, xo + .004, yi - .002, yo + .006)), (zb, quad(-xo - .004, xo + .004, yi - .002, yo + .006))], F)
    g_ = W_.core(0, 'scale').items[0][0]                                    # the walls from inside
    put(r, Group([(Geo(g_.v, [f[::-1] for f in g_.f[:4]], smooth=False), 'redox', None)]), None, b, m)
    lip = lambda a, b_: bracket([(a[0], a[1], .002), (b_[0], a[1], .002), (b_[0], b_[1], .002), (a[0], b_[1], .002)], .008, .002)
    for a, b_ in (((-xo - .004, yo - .018), (xo + .004, yo + .004)), ((xo - .016, yi), (xo + .004, yo - .018)), ((-xo - .004, yi), (-xo + .012, yo - .018))):
        put(r, lip(a, b_), 'steelw', b, m, xf=F @ M((0, 0, za + .004)))
    f0, f1, f3 = H.face(1, 0), H.face(1, 3), H.face(1, 1)
    if s > 0:
        # outer face: bolted armour slab with the lamp-sized boss; reactive bricks on the front
        put(r, plate(f0, [(.10, .10, .014), (.10, .90, .014), (.78, .90, .014), (.92, .74, .014), (.92, .26, .014), (.78, .10, .014)], .016, .000, .0042), 'olive', b, m)
        put(r, bolts(f0, [(.19, .19), (.19, .81), (.74, .19), (.74, .81), (.19, .50)], .025, .016), None, b, m)
        put(r, plate(f1, rect(.08, .92, .10, .90, .012, .014), .013, .0, .0038), 'olive', b, m)
        put(r, bolts(f1, [(.17, .20), (.17, .80), (.83, .20), (.83, .80)], .022, .013), None, b, m)
        put(r, eye(.026, .016), None, b, m, xf=M((-.070, .040, .218)) if False else F @ M((.055, .036, .222), (0, 0, 90)))
        put(r, eye(.026, .016), None, b, m, xf=F @ M((-.075, .036, .222), (0, 0, 90)))
        # step rung on the back
        put(r, tube([f3.point(.40, .25, .0), f3.point(.40, .25, .036), f3.point(.40, .75, .036), f3.point(.40, .75, .0)], .0085, 'steelw', 6), None, b, m)
    else:
        # crane counterweight box: pressed ribs, a square patch welded over a hole, a handle, a rating plate
        for v in (.20, .80):
            put(r, plate(f0, rect(.05, .95, v - .055, v + .055, .008), .011, .0, .0042), 'teal', b, m)
        for x in (-1, 1):                                                    # corner castings of a freight box: it was made to be lifted by them
            for y, z_ in ((.204, .172), (.204, -.148), (-.070, .172)):
                c0_ = F @ M((x * .160, y, z_))
                put(r, bracket([(-.022, -.021, .004), (.022, -.021, .004), (.022, .021, .004), (-.022, .021, .004)], .044, .0032, [(0, 0, .0085)] if y > 0 else []), 'cast', b, m, xf=c0_ @ M(rot=(-90, 0, 0)))
        put(r, plate(f0, [(.36, .345, .006), (.33, .655, .006), (.80, .675, .006), (.78, .330, .006)], .008, .0, .0020), 'redox', b, m)
        for a, c_ in (((.36, .345), (.33, .655)), ((.33, .655), (.80, .675)), ((.80, .675), (.78, .330)), ((.78, .330), (.36, .345))):
            put(r, bead(f0.point(*a, .004), f0.point(*c_, .004), .0052, int(a[0] * 90)), None, b, m)
        put(r, plate(f1, rect(.05, .95, .06, .22, .008), .011, .0, .0042), 'teal', b, m)
        put(r, plate(f1, rect(.05, .95, .78, .94, .008), .011, .0, .0042), 'teal', b, m)
        put(r, tube([f1.point(.66, .34, .0), f1.point(.66, .34, .034), f1.point(.66, .66, .034), f1.point(.66, .66, .0)], .0080, 'steelw', 6), None, b, m)
        put(r, plate(f1, rect(.16, .36, .34, .66, .005), .004, .0, .0012), 'zinc', b, m)
        for x in (-.085, .085):
            put(r, lathe([(0, 0), (.024, 0, .002), (.024, .012, .003), (.012, .016, .002), (.012, .022, .002), (0, .022)], 20), 'bolt', b, m, xf=F @ M((x, .050, .204)))
        # a ratchet strap over the whole box: without it the lid would be gone
        ps = [H.face(1, 0).point(.0, .30, .014), H.face(1, 0).point(.97, .30, .014), H.face(2, 0).point(1., .32, .010)]
        ps += [np.array(F @ Vector((.070, .150, .213))), np.array(F @ Vector((.070, -.060, .213)))]
        put(r, Group([(sweep([Vector(p_) for p_ in ps], [(-.019, -.0016), (.019, -.0016), (.019, .0016), (-.019, .0016)] if False else [(-.0018, -.019), (.0018, -.019), (.0018, .019), (-.0018, .019)], up=(1, 0, 0)), 'strap', None)]), None, b, m)
        put(r, slab([(-.024, -.026), (.030, -.026), (.030, .026), (-.024, .026)], .018, .004), 'steelw', b, m, xf=f0.frame(.55, .30, .021))
        put(r, lathe([(0, -.032), (.009, -.032, .001), (.009, .032, .001), (0, .032)], 12), 'steelw', b, m, xf=f0.frame(.55, .30, .030) @ M((.012, 0, 0), (90, 0, 0)))


def upperarm(r, S):
    b, F, L = 'upperarm_L', S.frame('upperarm_L'), S.length('upperarm_L')
    r.add(lathe([(0, -.060), (.078, -.060, .004), (.084, -.040, .006), (.084, .040, .006), (.070, .056, .006), (0, .056)], 36), 'cast', b, xf=F @ J)
    # rubber boot between arm and box: round about the joint, so it fills the ring wherever the arm points
    pl = [(0, -.050), (.078, -.050), (.094, -.026, .010), (.0985, -.004, .008), (.0900, .010, .004), (.0970, .022, .006), (.0860, .034, .004), (.0920, .045, .006), (.0800, .056, .004), (.0850, .064, .005), (.0740, .074, .003), (0, .074)]
    r.add(lathe(pl, 30), 'rubber', b, xf=F)
    r.add(lathe([(.076, .064), (.0870, .064, .002), (.0870, .078, .002), (.076, .078)], 30), 'steelw', b, xf=F)
    H = Hull([(.040, octo(.070, .062, .024)), (.105, octo(.082, .070, .026)), (.215, octo(.076, .070, .026)), (.262, octo(.058, .062, .022))], F)
    r.add(H.core(.006, 'cast'), None, b)
    for j in (4, 5, 6, 7, 0):
        r.add(H.plate(1, j, .012, .002, .006, out=.004), 'olive', b)
    for j in (5, 6, 7, 0):
        r.add(H.edge(1, j, True, .006, pull=.0005), None, b)
    f = H.face(1, 5)
    r.add(bolts(f, [(.16, .20), (.16, .80), (.84, .20), (.84, .80)], .017, .004), None, b)
    # twin lift rams, front and back
    r.add(ram(S, 'shoulder', .0190, .140, .120))
    r.add(P.lug(S.acts['shoulder'][1], F @ Vector((-.040, .006, L * .56)), .018, .015), None, b)
    # elbow fork
    for q in (1, -1):
        r.add(bracket([(-.052, L * .66, .010), (.052, L * .66, .010), (.066, L * .92, .020), (.054, L + .046, .036), (0, L + .068, .036), (-.054, L + .046, .036), (-.066, L * .92, .020)], .020, .004).xf(XZ), 'cast', b, xf=F @ M((0, q * .072, 0)))
        r.add(lathe([(0, 0), (.040, 0, .003), (.040, .011, .004), (.022, .016, .004), (0, .016)], 26), 'steelw', b, xf=F @ M((0, q * .081, L)) @ M(rot=(-90 * q, 0, 0)))
        r.add(P.around(bolt(.011), 5, .030), None, b, xf=F @ M((0, q * .092, L)) @ M(rot=(-90 * q, 0, 0)))


def forearm(r, S):
    b, t, G, L = 'forearm_L', 'upperarm_L', S.frame('forearm_L'), S.length('forearm_L')
    F, LU = S.frame('upperarm_L'), S.length('upperarm_L')
    r.add(lathe([(0, -.060), (.062, -.060, .003), (.062, .060, .003), (0, .060)], 34), 'steelw', b, xf=G @ J)
    r.add(ram(S, 'elbow', .0215, .120, .115))
    r.add(P.lug(S.acts['elbow'][0], F @ Vector((-.055, 0, LU * .34)), .020, .017), None, t)
    r.add(P.lug(S.acts['elbow'][1], G @ Vector((-.050, 0, L * .30)), .020, .017), None, b)
    # bollard: grows towards the wrist
    H = Hull([(.040, octo(.064, .060, .024)), (.098, octo(.104, .096, .036, .006, -.004)), (.262, octo(.128, .120, .044, .010, -.008)), (.312, octo(.108, .102, .038, .006, -.006))], G)
    r.lofts['fore'] = H
    r.add(H.core(.016, 'cast'), None, b)
    for i in (0, 1, 2):
        for j in range(8):
            if i == 0 and j == 3:
                continue
            r.add(H.plate(i, j, .015, .002, .006), 'olive', b)
        if i == 1:
            for j in range(8):
                r.add(H.edge(1, j, True, .006), None, b)
    for j in range(8):
        r.add(H.edge(1, j, False, .006, r=.0046), None, b)
        r.add(H.edge(2, j, False, .006, r=.0046), None, b)
    # rubbing strake on the outside: thick wear bar, bare
    f = H.face(1, 5)
    r.add(plate(f, [(.08, .20, .010), (.08, .80, .010), (.92, .80, .010), (.92, .20, .010)], .013, .0, .0040), 'olive', b)
    r.add(bolts(f, [(.18, .32), (.18, .68), (.82, .32), (.82, .68)], .021, .013), None, b)
    # front face: checker plate patch on the right arm, plain slab on the left
    g = H.face(1, 7)
    o = [(.14, .08, .010), (.14, .92, .010), (.86, .92, .010), (.86, .08, .010)]
    left(r, plate(g, o, .010, .0, .0032), 'olive', b)
    right(r, plate(g, o, .009, .0, .0026), 'tread', b)
    if Q.grooves:
        for i in range(9):
            for k in range(6):
                u, v = .20 + i * .075, .18 + k * .128
                right(r, slab([(-.0070, -.0014), (.0070, -.0014), (.0070, .0014), (-.0070, .0014)], .0026, .0010), 'tread', b, xf=g.frame(u, v, .0098) @ M(rot=(0, 0, 45 if (i + k) % 2 else -45)))
    r.add(bolts(g, [(.20, .16), (.20, .84), (.80, .16), (.80, .84)], .016, .010), None, b)
    # wrist: bare turntable
    r.add(lathe([(0, .296), (.084, .296, .003), (.084, .322, .003), (.074, .328), (.074, L + .010, .003), (0, L + .010)], 40), 'steelw', b, xf=G)
    # pressure line along the back, patched with a clamp and tape
    a, c = F @ Vector((-.052, .052, LU * .62)), G @ Vector((-.070, .058, L * .34))
    r.add(hose([a, F @ Vector((-.112, .064, LU * .84)), G @ Vector((-.128, .064, L * .10)), c], .0125, (t, b)))


SEG = ((.38, .27, .30), (.44, .30, .32))


def finger(r, S, n, bone, L, w, rr, kind, mat='hand', side=None, xf=None, pad='cast'):
    """One link: drum across, forged body, thick plate on the back. Local +Y is the palm side."""
    put = r.add if side is None else (lambda *a, **k: (left if side == 'L' else right)(r, *a, **k))
    X = M(rot=(0, 90, 0))
    k = {'near': 1.0, 'mid': .95, 'tip': .90}[kind]
    d, a = rr * k, w * .485
    put(lathe([(0, -w * .47), (d * .92, -w * .47, .002), (d * .92, w * .47, .002), (0, w * .47)], 18), 'steelw', bone, xf=xf @ X)
    bk = -d * 1.22
    if kind != 'tip':
        rows = [(-d * .10, [(a * .86, -d * .10), (-a * .86, -d * .10), (-a, bk * .92), (a, bk * .92)]), (L * .46, [(a * .92, d * .86), (-a * .92, d * .86), (-a, bk), (a, bk)]),
                (L - d * .10, [(a * .86, -d * .05), (-a * .86, -d * .05), (-a, bk * .92), (a, bk * .92)])]
    else:
        rows = [(-d * .10, [(a * .86, -d * .10), (-a * .86, -d * .10), (-a, bk * .92), (a, bk * .92)]), (L * .44, [(a * .92, d * .90), (-a * .92, d * .90), (-a, bk * .94), (a, bk * .94)]),
                (L * 1.02, [(a * .72, d * .52), (-a * .72, d * .52), (-a * .80, -d * .42), (a * .80, -d * .42)])]
    H = Hull(rows, xf)
    c = H.core(0, mat)
    put(c, None, bone)
    for i in (0, 1):
        f = H.face(i, 2)
        put(plate(f, rect(.05, .97, .05, .95, .005), .0062, .0, .0030), mat, bone)
    if kind == 'near':
        put(bolt(.0150, 'hex'), None, bone, xf=H.face(1, 2).frame(.30, .5, .0060))
    if Q.grooves and kind != 'near':
        for i in range(3):
            f = H.face(1, 0)
            put(slab([(-.0030, -a * .72), (.0030, -a * .72), (.0030, a * .72), (-.0030, a * .72)], .004, .0014), mat, bone, xf=f.frame(.22 + i * .28, .5, .0006))


def hand(r, S):
    b, F, p = 'hand_L', S.frame('hand_L'), S.p
    A, sp = p['palm'], p['finger_spread']
    rr = sp * .40
    # palm: a cast shovel. Back plate thick, palm bare from work
    H = Hull([(-.004, octo(.078, .052, .022, 0, -.012)), (.040, octo(.128, .062, .026, .002, -.016)), (A * .80, octo(.138, .060, .026, .002, -.016)), (A * .97, octo(.128, .040, .018, .002, -.018))], F)
    r.lofts['palm'] = H
    r.add(H.core(0, 'hand'), None, b)
    f = H.face(1, 5)
    r.add(plate(f, [(-.42, .20, .012), (-.42, .80, .012), (.02, .985, .012), (.92, .985, .010), (.92, .015, .010), (.02, .015, .012)], .015, .0, .0044), 'olive', b)
    r.add(bolts(f, [(-.20, .30), (-.20, .70), (.78, .10), (.78, .90)], .019, .015), None, b)
    # knuckle bar: one forged beam with four worn humps
    n = 4
    x0 = sp * 1.5
    for i, q in enumerate(('index', 'middle', 'ring', 'pinky')):
        x = sp * (1.5 - i) + .002
        k = (1, 1.04, .98, .90)[i]
        r.add(lathe([(0, -sp * .455), (.022 * k, -sp * .455, .003), (.031 * k, -sp * .24, .012), (.031 * k, sp * .24, .012), (.022 * k, sp * .455, .003), (0, sp * .455)], 24), 'hand', b, xf=F @ M((x, -.044, A * .885), (0, 90, 0)))
    for s in (1, -1):
        r.add(bracket([(-.074, A * .40, .014), (-.030, A * .32, .014), (.010, A * .52, .012), (.010, A * .99, .010), (-.052, A * 1.05, .016), (-.074, A * .94, .014)], .013, .003).xf(YZ), 'cast', b, xf=F @ M((s * .143 + .002, 0, 0)))
    w = sp * .90
    for i, q in enumerate(('index', 'middle', 'ring', 'pinky')):
        k = (1.0, 1.04, .98, .90)[i]
        for j in (1, 2, 3):
            nme = f'{q}_{j:02d}_L'
            kd = ('near', 'mid', 'tip')[j - 1]
            a = dict(w=w * (.98 - .03 * j) * (.6 + .4 * k), rr=rr * k * (1 - .05 * (j - 1)), kind=kd, xf=S.frame(nme))
            if q == 'middle' and j > 1:                          # the right middle finger is a replacement, turned from new stock
                finger(r, S, q, nme, S.length(nme), side='L', **a)
                finger(r, S, q, nme, S.length(nme), side='R', mat='zinc', **a)
            else:
                finger(r, S, q, nme, S.length(nme), **a)
    o = S.head('thumb_01_L')
    r.add(lathe([(0, -.044), (.040, -.044, .004), (.040, -.004, .004), (0, .004)], 24), 'cast', b, xf=look(o, S.F['thumb_01_L']))
    for j in (1, 2, 3):
        nme = f'thumb_{j:02d}_L'
        finger(r, S, 'thumb', nme, S.length(nme) * (1, 1, 1.25)[j - 1], w=sp * (1.02 - .04 * j), rr=rr * (1.12 - .05 * j), kind=('near', 'mid', 'tip')[j - 1], xf=S.frame(nme) @ M(rot=(0, 0, -90)))


def marks(r, S):
    H = r.lofts['blockL']
    r.decal(stencil(H.face(1, 0), .30, .52, 'T-03', .050, .0170, rot=90), 'pauldron_L', both=False)


def arms(r, S):
    clavicle(r, S), block(r, S, 1), block(r, S, -1), upperarm(r, S), forearm(r, S), hand(r, S), marks(r, S)
