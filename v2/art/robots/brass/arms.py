"""BRASS's shoulders, arms and fists. Left: a riveted copper barrel. Right: the working arm,
a steam cylinder with crosshead and slide bars drives a cuff the size of a bucket."""
from forms import *

BIG = 1.14                                         # the right fist, scaled about the wrist
YZ = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))


def dome(R, a0, a1, t, n=26, lip=0.0):
    """Shell of revolution about Z: outer radius R, from polar angle a0 to a1 (degrees)."""
    if Q.radial < 1:
        n = max(2, int((a1 - a0) / 14))
    a = np.radians(np.linspace(a0, a1, n + 1))
    o = [(R * math.sin(x), R * math.cos(x)) for x in a]
    i = [((R - t) * math.sin(x), (R - t) * math.cos(x)) for x in a[::-1]]
    if Q.radial < 1:
        i = [i[0], i[len(i) // 2], i[-1]]
        return geo.lathe(([*o, *i] if a0 < .1 else [*o, *i, o[0]])[::-1], 40, False)
    e = [(*o[-1], .0025)]
    return geo.lathe(([*o[:-1], *e, *i] if a0 < .1 else [*o[:-1], *e, *i, o[0]])[::-1], 110)


def on_dome(xf, R, a, n, start=0.0, arc=360.0):
    return [xf @ M(rot=(0, 0, start + arc * i / (n if arc >= 360 else n - 1))) @ M(rot=(0, a, 0)) @ M((0, 0, R)) for i in range(n)]


def shoulder(r, S):
    sj, c, pb = S.head('upperarm_L'), 'clavicle_L', 'pauldron_L'
    # trunnion: a turned iron neck with a stuffing-box gland, a leather boot against the boiler
    N = M((0, 0, sj.z), (-90, 0, 0))                                          # Z = robot's left
    r.add(lathe([(0, .10), (.070, .10), (.070, .238), (.088, .246, .004), (.088, .262, .004), (.066, .270, .005), (.062, sj.y - .046), (0, sj.y - .046)], 44), 'frame', c, xf=N)
    r.add(domes(circle(N @ M((0, 0, .2615)), .0775, 10), .0110, 'bolt', bake=True), None, c)
    r.add(lathe([(.120, .196), (.126, .204, .004), (.112, .226, .004), (.092, .230, .003), (.092, .200)], 52), 'bronze', B_, xf=N, mirror=True)
    with coarse(36, .85):
        r.add(lathe([(0, -.045), (.052, -.045), (.066, -.036, .004), (.066, .020, .004), (.058, .034, .004), (0, .034)], 44), 'cast', c, xf=M(sj) @ M(rot=(-90, 0, 0)))
    # pauldron: a dished boiler end, concentric with the joint. Three courses, lapped and riveted
    ax = Vector((.02, .60, .80)).normalized()
    G = look(sj, ax, (1, 0, 0)) @ Matrix.Diagonal((1.06, 1, 1, 1))
    R = .158
    r.add(dome(R, 14, 52, .008), 'jacket', pb, xf=G)
    r.add(dome(R + .006, 48.5, 57, .010), 'brass', pb, xf=G)
    r.add(dome(R - .003, 54, 82, .008), 'jacket', pb, xf=G)
    r.add(dome(R + .004, 78, 84, .012), 'brass', pb, xf=G)
    r.add(dome(R - .012, 20, 80, .004), 'dark', pb, xf=G)
    r.add(domes(on_dome(G, R + .006, 52.7, 20), .0145), None, pb)              # one row on the lap; the enamel stays quiet
    # crown: cast brass boss, scarred, with a lifting eye
    T = G @ M((0, 0, R))
    r.add(lathe([(0, -.012), (.048, -.012), (.049, -.004, .003), (.040, .006, .005), (.026, .010, .004), (.022, .018, .004), (0, .020)], 44), 'brass_hit', pb, xf=T)
    r.add(domes(circle(T @ M((0, 0, .0035)), .0380, 6), .0100, 'bolt', bake=True), None, pb)
    # ribs: straps from crown to rim, front and back
    for a in (0, 180):
        o = [(R + .0075) * np.array([math.sin(x), 0, math.cos(x)]) for x in np.radians(np.linspace(17, 77, 5 if Q.radial < 1 else 24))]
        r.add(sweep(o, [(-.004, -.0125), (.004, -.0125), (.004, .0125), (-.004, .0125)] if Q.radial < 1 else fillet([(-.004, -.0125, .002), (.004, -.0125, .002), (.004, .0125, .002), (-.004, .0125, .002)], True), up=(0, 1, 0)), 'bronze', pb, xf=G @ M(rot=(0, 0, a)))


B_ = 'spine_03'


def drum(r, S, bone, rows, mat, hoops, rivets, module=None, put=None, hoopmat='brass'):
    """Riveted barrel round a limb: rows (z share, rx, ry, x), hoops (z, w), rivet rows z."""
    F, L = S.frame(bone), S.length(bone)
    D = Loft([sec(L * z, a, b, 2.15, x, *y) for z, a, b, x, *y in rows], F, None)
    z0, z1 = rows[0][0], rows[-1][0]
    u = lambda z: (z - z0) / (z1 - z0)
    put = put or (lambda part, m=None: r.add(part, m, bone, module))
    put(sleeve(D, .0, 1.0, .0075, .001, .0028), mat)
    for z, w in hoops:
        put(hoop(D, max(0, u(z - w / 2 / L)), min(1, u(z + w / 2 / L)), .0062, .0080, mat=hoopmat), None)
    for z in rivets:
        put(domes(ringrow(D, u(z), .0085), .0125), None)
    return D, u


def upperarm(r, S):
    b, F, L, sj = 'upperarm_L', S.frame('upperarm_L'), S.length('upperarm_L'), S.head('upperarm_L')
    r.add(lathe([(0, -.050), (.030, -.046, .006), (.052, -.018, .016), (.052, .018, .016), (.030, .046, .006), (0, .050)], 48), 'steel', b, xf=M(sj) @ M(rot=(90, 0, 0)))
    for q in (J, JM):                                                        # forged fork
        r.add(bracket([(-.036, -.022, .026), (.036, -.022, .026), (.046, .030, .014), (.040, .100, .010), (-.040, .100, .010), (-.046, .030, .014)], .015, .004, [(0, 0, .016)]), 'frame', b, xf=F @ q @ M((0, 0, .046)))
        r.add(lathe([(0, 0), (.030, 0), (.030, .008, .003), (.018, .012, .003), (.018, .018, .003), (0, .019)], 28), 'brass', b, xf=F @ q @ M((0, 0, .053)))
    with coarse():
        r.add(P.strut(S, b, .074, .078, (.22, .88), .82, mat='cast'))
    D, u = drum(r, S, b, [(.27, .070, .070, 0), (.40, .081, .081, 0), (.60, .084, .084, 0), (.80, .074, .074, 0)], 'copper', [(.31, .022), (.765, .022)], [])
    r.lofts['ua'] = D
    r.add(plate(D, rect(.17, .81, .455, .545, .004), .0050, .0085, .0018), 'bronze', b)             # butt strap at the back
    for v in (.475, .525):
        r.add(domes(linerow(D, (.24, v), (.74, v), .0135), .0100), None, b)
    r.add(plate(D, sym([(.20, .062, .010, .010), (.80, .062, .010, .010)]), .0060, .0085, .0022, groove=(.007, .0024, .0014)), 'jacket', b)
    r.add(domes([D.frame(x, v, .0150) for x in (.27, .73) for v in (-.040, .040)], .0110), None, b)
    # elbow: a big-end bearing with two half shells and an oiler
    e, G, LF = 'forearm_L', S.frame('forearm_L'), S.length('forearm_L')
    with coarse(36, .8):
        g = P.hinge(.056, .150, b, e, mat='iron', cap='brass', bolts=8)
        r.add(g, xf=G @ J)
    r.add(oilcup(.034, .0115), None, b, xf=M(G @ Vector((.0, -.060, -.052))) @ M(rot=(0, 0, 0)))
    left(r, ram(S, 'elbow', .0180, .165, .190))
    for y in (.027, -.027):                                                  # the working arm has two rams
        right(r, ram(S, 'elbow', .0165, .165, .190), xf=M((G.to_3x3() @ Vector((0, 1, 0))) * y))
    fork = [(-.050, -.100, .012), (.050, -.100, .012), (.062, -.010, .020), (.046, .050, .024), (-.046, .050, .024), (-.062, -.010, .020)]
    for q in (.086, -.086):                                                  # and a forked cast housing: two heavy cheeks round the bearing
        right(r, bracket(fork, .024, .005, [(0, 0, .024)]), 'cast', b, xf=G @ J @ M((0, 0, q)))
        right(r, lathe([(.024, -.016), (.044, -.016, .003), (.044, .016, .004), (.024, .016)], 40), 'iron', b, xf=G @ J @ M((0, 0, q)))
        right(r, domes([G @ J @ M((x_, y_, q + math.copysign(.012, q)), (0 if q > 0 else 180, 0, 0)) for x_, y_ in ((-.036, -.082), (.036, -.082))], .0170, 'bolt'), None, b)
    r.add(P.lug(S.acts['elbow'][0], F @ Vector((-.050, 0, L * .30)), .018, .015), None, b)
    r.add(P.lug(S.acts['elbow'][1], G @ Vector((-.045, 0, LF * .23)), .018, .015), None, e)
    # live steam to the forearm: swivel unions, armoured hose across the elbow
    p = [F @ Vector((.070, -.045, L * .70)), F @ Vector((.092, -.048, L * .88)), G @ Vector((.096, -.048, LF * .06)), G @ Vector((.080, -.044, LF * .24))]
    r.add(hose(p, .0095, (b, e), 'braided'))
    for q, d, bn in ((p[0], p[1] - p[0], b), (p[3], p[2] - p[3], e)):
        r.add(union(q, d, .0095), None, bn)
    # the steam main reaches the arm through a swivel union and a short armoured hose under the shoulder armour
    m1 = Vector((.066, .262, 1.462))
    e1 = F @ Vector((.070, .020, L * .37))
    r.add(hose([m1 + Vector((0, 0, .004)), m1 + Vector((.016, .010, -.040)), F @ Vector((.108, .034, L * .12)), F @ Vector((.108, .026, L * .27)), e1], .0135, ('clavicle_L', b), 'braided'))
    r.add(union(m1 + Vector((.002, .001, -.006)), (.25, .15, -1), .0125, 'bronze'), None, 'clavicle_L')
    r.add(union(e1, (F @ Vector((.108, .026, L * .27))) - e1, .0125), None, b)
    # a feed pipe down the outside of the upper arm
    r.add(pipe([F @ Vector((.020, -.083, L * .24)), F @ Vector((.020, -.100, L * .34)), F @ Vector((.020, -.106, L * .55)), F @ Vector((.036, -.100, L * .72)), F @ Vector((.062, -.062, L * .74))], .0080, (True, True), (.45,)), None, b)


def wristwork(r, S, k, put, rad):
    """Cuff mouth, turning ring and boot at the wrist; k scales the right one."""
    F, L = S.frame('forearm_L'), S.length('forearm_L')
    t = 'forearm_twist_L'
    put(lathe([(.070, L * .84), (rad * .92, L * .86, .003), (rad * .92, L * .945, .003), (rad * .84, L * .965, .003), (.070, L * .965)], 56), 'steel', t, F)
    put(P.bellows(F @ Vector((0, 0, L * .95)), F @ Vector((0, -.008, L + .036 * k)), (t, 'hand_L'), (.106 * k, .100 * k), 4, .10, (.094 * k, .080 * k), mat='leather'))
    put(lathe([(.080 * k, .018 * k), (.102 * k, .018 * k, .003), (.106 * k, .024 * k, .003), (.106 * k, .038 * k, .003), (.100 * k, .044 * k, .003), (.080 * k, .044 * k)], 56), 'brass', 'hand_L', S.frame('hand_L') @ M((0, -.008 * k, 0)) @ Matrix.Diagonal((1.0, .86, 1, 1)))


def forearm_left(r, S):
    b, F, L = 'forearm_L', S.frame('forearm_L'), S.length('forearm_L')
    put = lambda part, m=None, bn=None, xf=None: left(r, part, m, bn or b, None, xf) if xf is not None or m or not any(q[2] for q in Group().add(part).items) else left(r, part)
    D, u = drum(r, S, b, [(.15, .078, .082, -.004), (.27, .102, .106, -.002), (.45, .119, .122, 0), (.68, .124, .126, 0), (.86, .122, .122, 0), (.95, .118, .118, 0)], 'copper',
                [(.185, .026)], [(.345)], put=lambda p, m=None: left(r, p, m, b))
    r.lofts['fl'] = D
    # enamelled gauntlet over the front half
    G = Loft([sec(L * .50, .1285, .1315, 2.15), sec(L * .68, .1335, .1355, 2.15), sec(L * .84, .1330, .1335, 2.15)], F, None)
    r.lofts['gl'] = G
    put(sleeve(G, .0, 1.0, .0080, .000, .0030), 'jacket')
    for x in (.10, .90):
        put(domes(ringrow(G, x, .0085, phase=.5 * (x > .5)), .0130), None)
    # the cuff: turned brass ring with a rolled lip, scarred
    put(lathe([(.110, L * .820), (.142, L * .820, .004), (.146, L * .835, .004), (.146, L * .925, .005), (.151, L * .940, .004), (.151, L * .972, .005), (.138, L * .985, .004), (.112, L * .970), (.110, L * .820)], 76), 'brass_hit', None, F @ Matrix.Diagonal((1, 1.01, 1, 1)))
    put(domes([F @ M(rot=(0, 0, a)) @ M((.146, 0, L * .880), (0, 90, 0)) for a in np.arange(0, 360, 40) + 20], .0185, 'bolt'), None)
    # inspection port with wing nuts on the outside, pipe and drain cock
    p = D.frame(u(.63), .75, .0)
    X = G.frame(.50, .75, .008)
    put(bracket([(-.036, -.028, .014), (.036, -.028, .014), (.036, .028, .014), (-.036, .028, .014)], .010, .003), 'iron', None, X)
    put(lathe([(0, 0), (.020, 0), (.020, .010, .003), (.012, .014, .003), (0, .015)], 28), 'brass', None, X @ M((0, 0, .003)))
    put(domes([X @ M((x, y, .005)) for x in (-.027, .027) for y in (-.019, .019)], .0110, 'bolt'), None)
    a = [F @ Vector(q) for q in ((.086, .050, L * .20), (.112, .058, L * .26), (.128, .066, L * .40), (.130, .068, L * .47), (.118, .062, L * .52))]
    put(pipe(a, .0085, (True, True), (.5,)), None)
    with coarse():
        put(P.strut(S, b, .074, .080, (.10, .92), .84, mat='cast'))
    wristwork(r, S, 1.0, put, .118)


def forearm_right(r, S):
    """Built as a left arm, placed on the right."""
    b, F, L = 'forearm_L', S.frame('forearm_L'), S.length('forearm_L')
    put = lambda part, m=None, bn=None, xf=None: right(r, part, m, bn or b, None, xf) if xf is not None or m or not any(q[2] for q in Group().add(part).items) else right(r, part)
    with coarse():
        put(P.strut(S, b, .080, .086, (.10, .92), .88, mat='cast'))
    D, u = drum(r, S, b, [(.15, .080, .078, -.004), (.26, .100, .092, -.002), (.45, .108, .098, 0), (.66, .108, .098, 0)], 'copper', [(.185, .026)], [(.575)], put=lambda p, m=None: right(r, p, m, b))
    # steam cylinder on the outside: X front, Y inwards, so it lies along -Y
    yc = -.150
    C = F @ M((0, yc, 0))
    z0, z1 = L * .100, L * .455
    put(lathe([(0, z0 - .006), (.018, z0 - .006), (.018, z0 - .001, .002), (.052, z0, .003), (.062, z0 + .003, .003), (.062, z0 + .017, .003), (.054, z0 + .020, .002), (.054, z1 - .020, .002), (.062, z1 - .017, .003), (.062, z1 - .003, .003), (.050, z1, .003), (.022, z1 + .002, .002), (.022, z1 + .020, .003), (.013, z1 + .024, .002), (.013, z1 + .024), (0, z1 + .024)], 64), 'jacket', None, C)
    for z in (z0 + .017, z1 - .017):
        put(lathe([(.050, z - .0135), (.0635, z - .0135, .002), (.0635, z + .0005, .002), (.050, z + .0005)], 64), 'brass', None, C)
    for z, d in ((z0 + .0025, 180), (z1 - .0025, 0)):
        put(domes(circle(C @ M((0, 0, z), (d, 0, 0)), .0555, 10), .0110, 'bolt'), None)
    for z in ((z0 * .62 + z1 * .38), (z0 * .38 + z1 * .62)):
        put(lathe([(.050, z - .008), (.0580, z - .008, .002), (.0580, z + .008, .002), (.050, z + .008)], 64), 'brass', None, C)
    for z in (z0 + .030, z1 - .030):                                          # saddles to the barrel
        put(bracket([(-.048, 0, .006), (.048, 0, .006), (.058, .052, .010), (-.058, .052, .010)], .020, .003), 'iron', None, F @ M((0, yc + .012, z)))
    # steam chest and its valve spindle, piped from the elbow
    put(bracket([(z0 + .022, -.028, .006), (z1 - .022, -.028, .006), (z1 - .022, .028, .006), (z0 + .022, .028, .006)], .034, .004), 'iron', None, F @ M((.062, yc, 0)) @ Matrix(((0, 0, 1, 0), (0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 0, 1))) @ Matrix.Diagonal((1, 1, 1, 1)))
    zc = (z0 + z1) / 2
    put(domes([F @ M((.079, yc + y, zc + z), (0, 90, 0)) for y in (-.020, .020) for z in (-.034, 0, .034)], .0100, 'bolt'), None)
    put(oilcup(.034, .010), None, None, F @ M((.026, yc - .046, zc), (90, 0, 0)))
    put(pipe([F @ Vector(q) for q in ((.080, -.050, L * .27), (.104, -.062, L * .29), (.110, -.104, L * .285), (.094, yc + .002, L * .275), (.078, yc + .002, L * .275))], .0095, (True, True)), None)
    # slide bars and crosshead: the crosshead has its own bone and rides on every punch
    x = 'x_crosshead_L'
    s0, s1 = z1 - .004, L * .830
    for a in (1, -1):
        put(lathe([(0, s0), (.0095, s0), (.0095, s1), (0, s1)], 18), 'steel', None, C @ M((a * .038, 0, 0)))
        put(lathe([(.006, s1 - .014), (.0150, s1 - .014, .002), (.0150, s1 - .002, .002), (.006, s1 - .002)], 20), 'brass', None, C @ M((a * .038, 0, 0)))
    zx = L * .600
    put(bracket([(-.056, -.022, .008), (.056, -.022, .008), (.056, .022, .008), (-.056, .022, .008)], .040, .005), 'brass', x, C @ M((0, 0, zx)))
    put(lathe([(0, zx - .090), (.0105, zx - .090), (.0105, zx - .018), (.020, zx - .018), (.020, zx - .030, .003), (.013, zx - .034, .002), (.0105, zx - .034)][:4], 22), 'steel', x, C)
    put(lathe([(0, zx - .034), (.020, zx - .034, .003), (.020, zx - .018), (0, zx - .018)], 28), 'brass', x, C)
    # connecting rod: from the crosshead to an eye on the pin of a clevis that is cast onto the cuff. The pin runs in a
    # slot, so the crosshead can stroke while the cuff stays on the forearm
    ze = L * .775
    put(lathe([(0, zx + .018), (.0230, zx + .018), (.0230, zx + .030, .003), (.0165, zx + .036, .003), (.0165, ze - .018), (0, ze - .018)], 26), 'steel', x, C)
    put(lathe([(0, -.013), (.0260, -.013, .003), (.0260, .013, .003), (0, .013)], 30), 'steel', x, C @ M((0, 0, ze), (90, 0, 0)))
    put(lathe([(0, -.040), (.0115, -.040), (.0115, .040), (0, .040)], 18), 'steel', x, C @ M((0, 0, ze), (90, 0, 0)))
    put(lathe([(0, 0), (.019, 0), (.019, .008, .003), (.011, .011, .002), (0, .011)], 24), 'steel', x, C @ M((0, -.022, zx), (90, 0, 0)))
    # the bucket: brass mouth that takes the rod, iron band, rolled lip
    W = C @ Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))                          # X front, Y down the arm, Z towards the arm
    for a in (.024, -.024):                                              # two ears, slotted
        slot_ = [(.0125 * math.cos(t), (.026 if math.sin(t) > 0 else -.026) + ze + .0125 * math.sin(t), .001) for t in (np.arange(8 if Q.radial < 1 else 24) + .5) * TAU / (8 if Q.radial < 1 else 24)]
        put(bracket([(-.026, ze - .050, .012), (.026, ze - .050, .012), (.040, L * .845, .010), (-.040, L * .845, .010)], .013, .003, [slot_]), 'iron', None, W @ M((0, 0, a)))
    put(bracket([(-.064, -.040, .012), (.064, -.040, .012), (.080, .060, .012), (-.080, .060, .012)], .022, .004), 'iron', None, C @ M((0, 0, L * .832)))         # thrust pad on the cuff
    put(domes([C @ M((x_, .0, L * .832 + .011)) for x_ in (-.050, .050)], .0165, 'bolt'), None)
    cu = F @ Matrix.Diagonal((1, 1.0, 1, 1))
    put(lathe([(.108, L * .690), (.122, L * .690, .004), (.128, L * .705, .006), (.150, L * .800, .010), (.156, L * .815, .004), (.108, L * .815), (.108, L * .690)], 80), 'jacket', None, cu)
    put(lathe([(.120, L * .800), (.160, L * .800, .004), (.164, L * .812, .004), (.164, L * .925, .005), (.171, L * .940, .005), (.171, L * .976, .006), (.156, L * .992, .005), (.124, L * .975), (.120, L * .800)], 84), 'brass_hit', None, cu)
    put(domes([F @ M(rot=(0, 0, a)) @ M((.1635, 0, L * .870), (0, 90, 0)) for a in np.arange(0, 360, 36) + 18], .0205, 'bolt'), None)
    put(domes([F @ M(rot=(0, 0, a)) @ M((.1315, 0, L * .730), (0, 78, 0)) for a in np.arange(0, 360, 36)], .0140), None)
    wristwork(r, S, BIG, put, .134)


# ------------------------------------------------------------------- the fists
TURN = Matrix(((0, 1, 0, 0), (-1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))


def segment(L, r0, r1, bone, kind, w, root=False):
    """Finger segment along +Z, axle along X, back towards -Y: cast barrels between turned pins."""
    g = Group()
    n = 12 if Q.radial < 1 else 72
    X = M(rot=(0, 90, 0))
    rb = r0 * (1.08 if root else .98)
    with coarse(50, .8), form(groove=False):
        h = w * (.33 if root else .30)
        g.add(geo.lathe([(0, -h), (rb, -h), (rb, h), (0, h)], n, False) if Q.radial < 1 else lathe([(0, -h), (rb * .93, -h), (rb, -h * .86, .002), (rb, h * .86, .002), (rb * .93, h), (0, h)], n), 'steel', xf=X)
        end = L if kind == 'tip' else L - r1 * .72
        core = Loft([sec(r0 * .55, r0 * .62, w * .29, 3), sec(L * .5, r0 * .68, w * .41, 3), sec(end, r1 * .62, w * (.36 if kind == 'tip' else .41), 3)], TURN, .004)
        g.add(body(core, bevel=.0024), 'frame')
        if kind != 'tip':
            for s in (1, -1):
                g.add(geo.lathe([(0, -w * .085), (r1 * .98, -w * .085), (r1 * .98, w * .085), (0, w * .085)], 10, False) if Q.radial < 1 else
                      lathe([(0, -w * .085), (r1 * .98, -w * .085, .001), (r1 * .98, w * .060, .0014), (r1 * .84, w * .085, .001), (r1 * .50, w * .085), (r1 * .46, w * .125, .0015), (0, w * .130)], 64), 'iron', xf=M((s * w * .365, 0, L)) @ M(rot=(0, 90 * s, 0)))
    t = {'near': .0085, 'mid': .0075, 'tip': .0065}[kind]
    top = {'near': (.16, .84), 'mid': (.13, .82), 'tip': (.12, .97)}[kind]
    k0, k1, w1 = {'near': (.98, .94, .46), 'mid': (.96, .90, .45), 'tip': (.93, .66, .38)}[kind]
    with form(crisp=1.0, groove=False), coarse(34):
        shell = Loft([sec(-r0 * .24, r0 * k0 * .95, w * .455, 2.5), sec(L * .22, r0 * (k0 + .06), w * .485, 2.5), sec(L * .62, r0 * k0, w * .48, 2.5), sec(L * (1.0 if kind != 'tip' else 1.04), r1 * k1, w * w1, 2.5)], TURN, .008)
        side = .240 if kind != 'tip' else .230
        g.add(plate(shell, sym([(top[0], side * .94, .004, .003), (top[1], side * .94, .004, .003)]), t, -t * .55, .0028), {'near': 'iron_hit', 'mid': 'brass_hit', 'tip': 'iron_hit'}[kind])
        if kind == 'near' and Q.grooves:                       # cast rib rows
            for u in (.34, .52, .70):
                g.add(plate(shell, rect(u - .035, u + .035, -.17, .17, .003), .0040, t * .40, .0016), 'iron_hit')
        if kind == 'mid' and Q.grooves:
            g.add(P.bolts_on(shell, [(.30, .10), (.30, -.10), (.66, .10), (.66, -.10)], .0068, 'rivet', h=t * .45), None)
    return Group([(a, m, bone) for a, m, _ in g.items])


def fist(S):
    """One hand in the left hand's rest space, as a group with bones."""
    r = Group()
    b, F, p = 'hand_L', S.frame('hand_L'), S.p
    A, sp = p['palm'], p['finger_spread']
    rr, K, c = sp * .485, sp / .050, -.022
    kb = lambda z, d, w, n, x=0, y=0: sec(z, d * K / 2, w * K / 2, n, x, y * K)
    B = Loft([kb(.004, .130, .068, 2.7, 0, c + .004), kb(A * .28, .178, .074, 2.8, 0, c), kb(A * .62, .200, .070, 3.0, 0, c), kb(A * .74, .192, .054, 3.2, 0, c + .002)], F, .015)
    r.add(body(B, bevel=.004), 'frame', b)
    # prongs that carry the finger drums
    fi = F.inverted()
    j = [fi @ S.head(f'{f}_01_L') for f in ('index', 'middle', 'ring', 'pinky')]
    e = [j[0] + (j[0] - j[1]) * .5] + [(q + s) / 2 for q, s in zip(j, j[1:])] + [j[3] + (j[3] - j[2]) * .5]
    for i, q in enumerate(e):
        rc, y0, outer = rr * .98, c * K, i in (0, 4)
        t = sp * (.20 if outer else .30)
        x = q.x - (sp * .07 if i == 0 else -sp * .07 if i == 4 else 0)
        o = [(y0 - .036, A * .66, .006), (y0 + .034, A * .66, .006), (q.y + rc, q.z - rc * .35, .012), (q.y + rc, q.z + rc * .42, .014), (q.y + rc * .42, q.z + rc, .014), (q.y - rc * .42, q.z + rc, .014), (q.y - rc, q.z + rc * .42, .012)]
        r.add(bracket(o, t, .003), 'iron', b, xf=F @ M((x, 0, 0)) @ YZ)
        if outer:
            r.add(P.bolt(.028, 'hex'), None, b, xf=F @ M((x + math.copysign(t / 2, x), q.y, q.z), (0, 90 if x > 0 else -90, 0)))
    r.add(plate(B, rect(.10, .84, .055, .445, .010), .006, -.001, .0024), 'leather', b)                 # leather palm
    r.add(domes([B.frame(u, v, .0045) for u in (.18, .76) for v in (.085, .20, .30, .415)], .0100, 'brass', bake=True), None, b)
    # back of the hand: one cast hood, round like a loaf, with the pierced disc he is known for
    H = Loft([kb(-.012, .156, .096, 2.4, 0, c - .004), kb(A * .22, .212, .124, 2.4, 0, c - .008), kb(A * .56, .232, .134, 2.45, 0, c - .010), kb(A * .82, .226, .122, 2.5, 0, c - .008)], F, .02)
    back = [(.03, .535, .010, .006), (.03, .965, .010, .006), (.965, .985, .010, .004), (.965, .515, .010, .004)]
    r.add(plate(H, back, .012, .001, .0046, groove=(.012, .0040, .0022)), 'iron_hit', b)
    r.add(domes([H.frame(u, v, .013) for u, v in ((.14, .575), (.14, .925), (.50, .540), (.50, .960), (.86, .555), (.86, .945))], .0165, 'brass'), None, b)
    X = H.frame(.44, .75, .0110)
    R = .060 * K
    with form(sag=.30, cap=52):
        r.add(lathe([(0, 0), (R, 0), (R, .006, .003), (R * .92, .0120, .003), (R * .80, .0120, .002), (R * .76, .0080, .002), (0, .0110)], 72), 'brass_hit', b, xf=X)
    for m, q, d in ((1, 0, .2), (6, .32, .10), (10, .58, .10)):                                         # vent holes
        for f in circle(X @ M((0, 0, .0092)), R * q, m) if q else [X @ M((0, 0, .0112))]:
            if q and Q.radial < 1 and m == 10:
                continue
            r.add(geo.lathe([(R * d * .82, .0), (R * d * .82, .0008), (0, .0008)], 18 if not q else 8, False) if Q.radial < 1 else lathe([(0, -.004), (R * d, -.004), (R * d, .0020, .001), (R * d * .8, .0022, .0008), (R * d * .72, -.001), (0, -.001)], 28), 'black' if q and Q.radial < 1 else 'brass_hit' if not q else 'dark', b, xf=f)
    # knuckles: four domed boiler ends, riveted on. They land first
    for i, q in enumerate(j):
        kr = sp * (.500, .515, .495, .455)[i]
        o = Vector((q.x, q.y - rr * .55 - kr * .30, q.z - rr * .30))
        N = F @ look(o, (0, -.86, .50), (1, 0, 0))
        r.add(lathe([(0, -kr * .62), (kr * .94, -kr * .62), (kr, -kr * .50, .003), (kr, -kr * .10, .003), (kr * .92, kr * .02, .002), (kr * .88, kr * .22, kr * .3), (kr * .62, kr * .56, kr * .3), (kr * .22, kr * .70, kr * .2), (0, kr * .72)], 44), 'brass_hit', b, xf=N)
        r.add(lathe([(kr * .92, -kr * .42), (kr * 1.06, -kr * .42, .0015), (kr * 1.06, -kr * .16, .0015), (kr * .92, -kr * .16)], 44), 'iron', b, xf=N)
    x0, x1 = j[3].x - sp * .36, j[0].x + sp * .36
    z = j[1].z - rr * .62
    r.add(bracket([(x0, z - .040, .010), (x1, z - .040, .010), (x1, z + .018, .010), (x0, z + .018, .010)], rr * 1.35, .006), 'iron', b, xf=F @ M((0, j[1].y - rr * .72, 0)) @ Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1))))
    for i, f in enumerate(('index', 'middle', 'ring', 'pinky')):
        w, rf = sp * (.95, .96, .92, .84)[i], rr * (1.0, 1.03, .98, .90)[i]
        for k in (1, 2, 3):
            n, q = f'{f}_{k:02d}_L', 1 - .055 * (k - 1)
            r.add(segment(S.length(n), rf * q, rf * q * .95, n, ('near', 'mid', 'tip')[k - 1], w * (1 - .03 * (k - 1)), k == 1), xf=S.frame(n))
    for k in (1, 2, 3):
        n, q = f'thumb_{k:02d}_L', 1.24 - .07 * (k - 1)
        r.add(segment(S.length(n) * (1, 1, 1.42)[k - 1], rr * q, rr * q * .95, n, ('mid', 'near', 'tip')[k - 1], sp * (1.10, 1.12, 1.06)[k - 1]), xf=S.frame(n) @ M(rot=(0, 0, -90)))
    r.add(lathe([(0, -.034), (.038, -.034, .003), (.038, -.006, .003), (.030, .004, .003), (0, .004)]), 'iron', b, xf=look(S.head('thumb_01_L'), S.F['thumb_01_L']))
    return r


def causes(S):
    e, G, L = S.head('forearm_L'), S.frame('forearm_L'), S.length('forearm_L')
    return [('oil', 'cloud', G @ Vector((0, -.080, .012)), (.075, .050, .075), True),                       # elbow bearing
            ('oil', 'cloud', G @ Vector((.0, -.150, L * .66)), (.085, .050, .085), True)]                     # crosshead slides


def arms(r, S):
    shoulder(r, S), upperarm(r, S), forearm_left(r, S), forearm_right(r, S)
    # the right fist is the mirrored left one, scaled about the wrist: same UVs, more reach
    n0, w = len(r.items), S.head('hand_R')
    r.add(fist(S))
    K = M(w) @ Matrix.Scale(BIG, 4) @ M(-w)
    for i in range(n0, len(r.items)):
        g, m, b, mod = r.items[i]
        if mod == 'arm_R':
            r.items[i] = (g.xf(K), m, b, mod)
