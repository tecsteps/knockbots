"""TITAN's trunk: a recovery tank's hull on a cast hip gearbox, the winch at the belly, diesel at
the back, a cupola for a head."""
from forms import *

STACK = (Vector((-.205, .135, 1.500)), Vector((-.235, .135, 1.700)))
FLAP = Vector((-.232, .135, 1.868))
HATCH = Vector((-.040, .012, 1.614))
VISOR = Vector((.187, .066, 1.794))                      # hinge axis of the brow flaps
HOOK = Vector((.300, -.040, 1.010))
BEACON = Vector((-.155, .0, 1.735))
WINCH = Vector((.188, 0, 1.010))

ROWS = [(1.135, quad(-.205, .215, -.215, .215)), (1.275, quad(-.275, .318, -.272, .272)), (1.350, quad(-.285, .322, -.262, .262)), (1.600, quad(-.235, .112, -.186, .186))]


def pelvis(r, S):
    b, hz = 'hips', S.head('thigh_L').z
    H = Hull([(hz - .075, octo(.080, .060, .026)), (hz - .010, octo(.146, .096, .034)), (hz + .092, octo(.156, .150, .050)), (hz + .140, octo(.120, .130, .044))])
    r.lofts['pel'] = H
    r.add(H.core(.000), None, b)
    # hip trunnions: a big flanged bearing on each side
    for z in (1,):
        F = look(Vector((0, .086, hz)), (0, 1, 0))
        r.add(lathe([(0, 0), (.094, 0, .004), (.094, .018, .004), (.076, .026, .006), (.070, .044, .004), (0, .044)], 40), 'cast', b, xf=F, mirror=True)
        r.add(P.around(bolt(.017), 8, .084), None, b, xf=F @ M((0, 0, .018)), mirror=True)
    # front plate with tow eyes, bolted on; the lower edge is chewed by ditches
    r.add(bracket([(-.150, -.030, .010), (-.080, -.112, .010), (.080, -.112, .010), (.150, -.030, .010), (.150, .078, .008), (-.150, .078, .008)], .022, .0036, [(-.062, -.052, .014), (.062, -.052, .014)]), 'olive', b, xf=M((.163, 0, hz + .040)) @ YZ)
    r.add(Group().add(bolt(.020), xf=M((.174, y, hz + z), (0, 90, 0))) if False else Group([q for y in (-.126, .126) for z in (.094, .026) for q in Group().add(bolt(.020), xf=M((.174, y, hz + z), (0, 90, 0))).items]), None, b)
    for y in (-.062, .062):
        r.add(shackle(.021, .0095), None, b, xf=M((.176, y, hz - .012), (0, -8, 0)), mirror=False)
    # rear: counterweight block with a towing jaw
    B = Hull([(hz - .045, quad(-.180, -.100, -.085, .085)), (hz + .020, quad(-.215, -.100, -.105, .105)), (hz + .110, quad(-.205, -.100, -.105, .105))])
    r.add(B.core(.0), None, b)
    for z in (.052, .012):
        r.add(bracket([(-.045, -.030, .012), (.052, -.030, .024), (.052, .030, .024), (-.045, .030, .012)], .013, .003, [(.026, 0, .011)]).xf(M(rot=(0, 0, 180))), 'steelw', b, xf=M((-.245, 0, hz + z)))
    r.add(lathe([(0, -.036), (.0105, -.036), (.0105, .034), (.019, .034, .002), (.019, .042, .003), (0, .042)], 18), 'bolt', b, xf=M((-.271, 0, hz + .030)))
    # skirt lames over the hips: old track links hung on a bar, front and rear of the thigh free
    for i, x in enumerate((-.060, .015)):
        pass


def waist(r, S):
    """Three rubber-canvas folds between hip gearbox and hull, two hydraulic rams, a drive shaft."""
    a, c, d, e = 'hips', 'spine_01', 'spine_02', 'spine_03'
    z = [S.head(n).z for n in (a, c, d, e)]
    with coarse(30):
        r.add(P.bellows((-.010, 0, .905), (-.010, 0, 1.020), (a, c), (.160, .176), 3, .12, (.158, .180), mat='canvas'))
        r.add(P.bellows((-.010, 0, 1.015), (-.015, 0, 1.165), (d, e), (.160, .182), 3, .12, (.186, .206), mat='canvas'))
        r.add(lathe([(.130, -.012), (.198, -.012, .004), (.198, .012, .004), (.130, .012)], 44), 'cast', c, xf=M((-.010, 0, 1.018)) @ Matrix.Diagonal((.84, 1, 1, 1)))
    r.add(ram(S, 'waist', .0200, .095, .100))
    r.add(P.lug(S.acts['waist'][0], Vector((-.130, .100, S.acts['waist'][0].z)), .020, .016), None, a, mirror=True)
    r.add(P.lug(S.acts['waist'][1], Vector((-.200, .165, 1.195)), .020, .016), None, e, mirror=True)


def yoke(r, S):
    """What carries the hull: a cast horn on each side of the hip gearbox and a thick ram from there to the bow. The winch only hangs between them."""
    a, e = 'hips', 'spine_03'
    p, q = (Vector(v) for v in S.acts['yoke'])
    r.add(ram(S, 'yoke', .0320, .150, .225))
    r.add(P.lug(p, p + Vector((-.004, -.012, -.070)), .030, .022, 'cast'), None, a, mirror=True)
    H = Hull([(p.z - .125, quad(p.x - .075, p.x + .050, .100, .172)), (p.z - .062, quad(p.x - .062, p.x + .046, .120, .226)), (p.z - .036, quad(p.x - .040, p.x + .038, .150, .228))])
    r.add(H.core(.0, 'cast'), None, a, mirror=True)
    for x in (-.040, .034):
        r.add(bolt(.019), None, a, xf=M((p.x + x, .2275, p.z - .062), (-82, 0, 0)), mirror=True)
    r.add(P.lug(q, q + Vector((.010, .0, .075)), .030, .022, 'cast'), None, e, mirror=True)
    r.add(bracket([(-.052, -.046, .012), (.052, -.046, .012), (.052, .046, .012), (-.052, .046, .012)], .022, .004), 'cast', e, xf=M(q + Vector((.0, -.008, .040))), mirror=True)


def winch(r, S):
    """The winch he was built around: flanged drum, fourteen turns of rope, ratchet, hook stowed on its bar."""
    b, o, w = 'spine_01', WINCH, .130
    X = M(o, (-90, 0, 0))
    r.add(lathe([(0, -w), (.082, -w, .003), (.082, -w + .013, .003), (.050, -w + .014), (.050, w - .014), (.082, w - .013, .003), (.082, w, .003), (0, w)], 40), 'steelw', b, xf=X)
    if Q.radial < 1:
        r.add(lathe([(.050, -w + .015), (.070, -w + .018), (.070, w - .018), (.050, w - .015)], 24), 'rope', b, xf=X)
    else:
        n = 15
        for k, R in ((0, .0640), (1, .0600)):
            a = np.linspace(0, n * TAU, n * 64)
            y = -w + .020 + (2 * w - .040) * (a / a[-1])
            y = y + .0016 * np.sin(a * .37 + k)
            q = sweep(np.c_[R * np.cos(a), R * np.sin(a) * (1 if k == 0 else -1), y], geo.ngon(10, .0074), caps=True)
            r.add(q, 'rope', b, xf=X)
        t = np.linspace(0, 1, 60)
    # ratchet wheel and motor on the ends
    m = 14
    ang = np.arange(m * 2) * TAU / (m * 2)
    teeth = [((.086 if i % 2 else .072) * math.cos(a), (.086 if i % 2 else .072) * math.sin(a), .002) for i, a in enumerate(ang)]
    r.add(bracket(teeth, .012, .002), 'steelw', b, xf=X @ M((0, 0, w + .010)))
    r.add(lathe([(0, -w - .046), (.044, -w - .046, .006), (.050, -w - .036, .004), (.050, -w - .002), (0, -w - .002)], 32), 'cast', b, xf=X)
    r.add(P.around(bolt(.013), 5, .034), None, b, xf=X @ M((0, 0, -w - .046), (180, 0, 0)))
    # side cheeks that carry it, welded to the ring
    for s, m_ in ((1, 'olive'), (-1, 'olive')):
        r.add(bracket([(-.180, -.034, .010), (.040, -.056, .020), (.062, -.020, .030), (.048, .046, .030), (-.020, .058, .020), (-.180, .040, .010)], .014, .003, [(0, 0, .020)]), m_, b, xf=M(o + Vector((0, s * (w + .024), 0))) @ XZ, mirror=False)
        r.add(bolt(.026), None, b, xf=M(o + Vector((0, s * (w + .031), 0)), (-90 * s, 0, 0)), mirror=False)
    # roller fairlead under the drum and the hook on its stowing bar
    r.add(lathe([(0, -w), (.0135, -w, .002), (.0135, w, .002), (0, w)], 20), 'steelw', b, xf=M(o + Vector((.060, 0, .062)), (-90, 0, 0)))
    k = 'x_hook_01'
    h = HOOK
    r.add(tube([o + Vector((.030, -.040, .058)), o + Vector((.088, -.040, .052)), h + Vector((-.002, 0, .030))], .0074, 'rope', 7), None, b, mirror=False)
    r.add(lathe([(0, .040), (.013, .038, .003), (.016, .010, .003), (.012, -.012, .003), (0, -.014)], 20), 'cast', k, xf=M(h), mirror=False)
    a = np.linspace(1.75, -2.9, 9 if Q.radial < 1 else 60)
    q = np.c_[.030 * np.cos(a), 0 * a, .030 * np.sin(a)]
    s = np.interp(np.linspace(0, 1, len(a)), [0, .25, .7, 1], [.80, 1.15, 1.0, .40])
    r.add(sweep(np.r_[[[0, 0, .044]], q], geo.ngon(7 if Q.radial < 1 else 24, .0135), scale=np.r_[.8, s]), 'cast', k, xf=M(h + Vector((0, 0, -.052)), (0, 0, 90)), mirror=False)


def hull(r, S):
    b = 'spine_03'
    H = Hull(ROWS)
    r.lofts['hull'] = H
    r.add(H.core(.018, 'scale'), None, b)
    T_ = .018
    # --- glacis: one thick sloping plate, a riveted-on lower lip, a rust hole at its right foot
    g = H.face(2, 3)
    hole = ragged(.105, .150, .036, .052, 13, 5)
    r.add(H.plate(2, 3, T_, .003, .010, holes=[hole] if Q.radial >= 1 or True else []), 'olive', b)
    r.add(H.plate(1, 3, T_, .003, .006, out=.0), 'olive', b)
    r.add(H.plate(0, 3, T_, .003, .010), 'olive', b)
    for s in (0, 2):
        r.add(H.plate(2, s, T_, .003, .010), 'olive', b)
        r.add(H.plate(1, s, T_, .003, .006), 'olive', b)
        r.add(H.plate(0, s, T_, .003, .010), 'olive', b)
    for i in (0, 1, 2):
        r.add(H.plate(i, 1, .012, .004, .008), 'scale', b)
        for j in range(4):
            r.add(H.edge(i, j, True, .008), None, b, mirror=False)
    for i, js in ((1, (0, 2, 3)), (2, (0, 2, 3))):
        for j in js:
            r.add(H.edge(i, j, False, .010, r=.0050), None, b, mirror=False)
    # applique plate, bolted over an old hit: mismatched, still in red primer
    r.add(plate(g, [(.20, .555, .010), (.20, .905, .010), (.62, .885, .010), (.72, .760, .012), (.70, .560, .010)], .011, .001, .0032), 'redox', b)
    r.add(bolts(g, [(.255, .600), (.255, .862), (.60, .845), (.655, .600), (.44, .592)], .019, .011), None, b)
    # driver's vision block and the stencilled square
    r.add(slab([(-.020, -.052), (.020, -.052), (.020, .052), (-.020, .052)], .026, .005), 'cast', b, xf=g.frame(.80, .30, .010))
    r.add(slab([(-.007, -.042), (.007, -.042), (.007, .042), (-.007, .042)], .004, .001), 'black', b, xf=g.frame(.80, .30, .0236))
    # bow: two welded tow eyes with shackles, spare track links as extra armour
    n = H.face(1, 3)
    for v in (.155, .845):
        r.add(eye(.025, .015), None, b, xf=n.frame(.52, v, -.002) @ M(rot=(0, 0, 0)), mirror=False)
        r.add(shackle(.021, .0095), None, b, xf=M(n.point(.52, v, .028)) @ M(rot=(0, -10, 0)), mirror=False)
    l = H.face(0, 3)
    r.add(slab([(-.006, -.150), (.006, -.150), (.006, .150), (-.006, .150)], .012, .002), 'steelw', b, xf=l.frame(.90, .5, .006))
    for i in range(3):
        r.add(link(.090, .078, .030), None, b, xf=l.frame(.50, .5 + (i - 1) * .215, .016) @ M(rot=(0, 180, 0)), mirror=False)
    # --- roof: thick plate with the neck ring; the edge overhangs
    c, F = H.cap(3, .016, .010, 0, .004)
    r.add(c, 'olive', b)
    # turret ring for the head
    N = S.head('neck')
    r.add(lathe([(.070, 0), (.128, 0, .004), (.128, .012, .004), (.112, .020, .004), (.112, .030, .003), (.070, .030)], 48), 'cast', b, xf=M((N.x + .068, 0, 1.602)))
    r.add(P.around(bolt(.012), 14, .119), None, b, xf=M((N.x + .068, 0, 1.614)))
    # hull side: shoulder drive housing, bolted flange
    for z in (1,):
        X = look(Vector((0, .195, S.head('upperarm_L').z)), (0, 1, 0))
        r.add(lathe([(0, -.030), (.112, -.030, .004), (.112, -.006, .004), (.096, .002, .006), (.088, .020, .004), (0, .020)], 44), 'cast', b, xf=X, mirror=True)
    # tool on the left flank: a tow bar with clamps; on the right an old strap that keeps a plate from falling off
    f = H.face(0, 0)
    r.add(bracket([(-.080, -.040, .010), (.080, -.040, .010), (.080, .040, .010), (-.080, .040, .010)], .009, .0024), 'teal', b, xf=H.face(0, 2).frame(.52, .50, .008) @ M(rot=(0, 0, 90)), mirror=False)
    r.add(bolts(H.face(0, 2), [(.30, .26), (.74, .26), (.30, .74)], .015, .012), None, b, mirror=False)
    return H


def back(r, S):
    """Diesel at the back: finned block, radiator grille, two stacks, tow rack with the beacon."""
    b, H = 'spine_03', r.lofts['hull']
    E = Hull([(1.200, octo(.055, .150, .026, -.318)), (1.262, octo(.080, .178, .030, -.322)), (1.440, octo(.080, .178, .030, -.316)), (1.520, octo(.050, .150, .026, -.290))])
    r.add(E.core(.0, 'cast'), None, b)
    # radiator: heavy frame and seven thick bars
    F = M((-.404, 0, 1.352), (0, -90, 0)) @ M(rot=(0, 0, 180))
    o = lambda w, h, q: [(-h / 2, -w / 2, q), (h / 2, -w / 2, q), (h / 2, w / 2, q), (-h / 2, w / 2, q)]
    r.add(bracket(o(.330, .180, .016), .024, .004, [o(.264, .124, .008)]), 'olive', b, xf=F)
    r.add(slab([p[:2] for p in o(.270, .130, 0)], .004, .001), 'black', b, xf=F @ M((0, 0, -.006)))
    for i in range(6):
        r.add(slab([(-.0055, -.140), (.0055, -.140), (.0055, .140), (-.0055, .140)], .013, .003), 'scale', b, xf=F @ M(((i - 2.5) * .0200, 0, .003), (0, 32, 0)))
    r.add(Group([q for x in (-.077, .077) for y in (-.148, .148) for q in Group().add(bolt(.018), xf=F @ M((x, y, .012))).items]), None, b)
    # stacks: bottle silencer, clamp, pipe, rain flap
    e = 'x_exhaust_L'
    p0, p1, f = STACK[0], STACK[1], FLAP
    r.add(tube([(-.270, .100, 1.430), (-.300, .125, 1.450), (-.262, .137, 1.478), p0 + Vector((-.002, 0, .004))], .026, 'pipew', 9), None, b, mirror=True)
    X = look(p0, (p1 - p0), (1, 0, 0))
    r.add(lathe([(0, 0), (.030, 0), (.034, .006), (.048, .030, .010), (.048, .168, .010), (.031, .192, .006), (.029, .200)], 26), 'pipew', e, xf=X)
    r.add(lathe([(.0482, .056), (.0530, .056, .002), (.0530, .076, .002), (.0482, .076)], 26), 'steelw', e, xf=X)
    r.add(slab([(-.010, -.008), (.018, -.008), (.018, .008), (-.010, .008)], .012, .002), 'steelw', e, xf=X @ M((-.056, 0, .066), (90, 0, 0)))
    top = f - (p1 - p0).normalized() * .004
    n_ = 26 if Q.radial < 1 else 56
    def dent(g, a0, z0, d, w=.55, h=.020):                                   # something fell on it, long ago
        v = g.v; a, R = np.arctan2(v[:, 1], v[:, 0]), np.hypot(v[:, 0], v[:, 1])
        k = d * np.exp(-((((a - a0 + np.pi) % TAU - np.pi) / w) ** 2) - ((v[:, 2] - z0) / h) ** 2)
        g.v = np.c_[v[:, :2] * (1 - k / np.maximum(R, 1e-6))[:, None], v[:, 2]]
        return g
    r.add(dent(lathe([(.027, .190), (.0275, .240), (.0275, .262), (.0275, .284), (.0275, .306), (.0275, .330), (.0275, .360), (.0325, .362, .002), (.0330, .371, .002), (.0290, .374, .002), (.0245, .372), (.0235, .32), (0, .32)], n_), .9, .372, .0085, .5, .018), 'pipew', e, xf=X)
    r.add(lathe([(.0276, .205), (.0325, .205, .0016), (.0325, .223, .0016), (.0276, .223)], 26), 'steelw', e, xf=X)
    for k_ in (0, 1):
        r.add(slab([(-.009, -.0035), (.013, -.0035), (.013, .0035), (-.009, .0035)], .018, .0014), 'steelw', e, xf=X @ M(rot=(0, 0, 215)) @ M((.040, .0075 * (1 - 2 * k_), .214)))
    r.add(bolt(.0125), None, e, xf=X @ M(rot=(0, 0, 215)) @ M((.044, .0110, .214), (-90, 0, 0)))
    r.add(bracket([(.030 * math.cos(a) - .002, .030 * math.sin(a), 0) for a in np.arange(16 if Q.radial < 1 else 40) * TAU / (16 if Q.radial < 1 else 40)], .0045, .0012), 'scale', 'x_flap_L', xf=M(f + Vector((.028 - .030, 0, .012))))
    r.add(slab([(-.056, -.0055), (-.020, -.0055), (-.020, .0055), (-.056, .0055)], .010, .002), 'steelw', 'x_flap_L', xf=M(f + Vector((.000, 0, .010))))
    # engine hatches on the roof
    h = 'x_hatch_L'
    r.add(bracket([(-.166, .014, .008), (-.004, .014, .008), (-.004, .110, .008), (-.166, .110, .008)], .012, .003), 'olive', h, xf=M((HATCH.x, 0, 1.6195)))
    r.add(slab([(-.120, .054), (-.050, .054), (-.050, .064), (-.120, .064)], .012, .003), 'steelw', h, xf=M((HATCH.x, 0, 1.631)))
    r.add(lathe([(0, -.040), (.0075, -.040, .001), (.0075, .040, .001), (0, .040)], 12), 'steelw', b, xf=M((HATCH.x, .062, 1.6165), (90, 0, 0)), mirror=True)
    # tow rack behind the head: bent pipe, cross beam, sheave, beacon
    y = .098
    r.add(tube([(-.180, y, 1.602), (-.180, y, 1.690), (-.172, y * .82, 1.724), (-.155, 0, 1.728), (-.172, -y * .82, 1.724), (-.180, -y, 1.690), (-.180, -y, 1.602)], .0150, 'steelw', 8), None, b, mirror=False)
    r.add(lathe([(0, 0), (.026, 0, .003), (.026, .010, .003), (0, .010)], 16), 'cast', b, xf=M((-.180, y, 1.608)), mirror=True)
    q = 'x_beacon_01'
    r.add(lathe([(0, 0), (.036, 0, .002), (.036, .014, .003), (.030, .018), (0, .018)], 26), 'cast', q, xf=M(BEACON), mirror=False)
    r.add(lathe([(.028, .016), (.029, .040, .006), (.022, .060, .012), (0, .066)], 24), 'amber', q, xf=M(BEACON), mirror=False)
    r.add(Group([z for a in range(4) for z in Group().add(tube([(.034, 0, .012), (.036, 0, .044), (.022, 0, .070), (0, 0, .076)], .0030, 'steelw', 4), xf=M(BEACON, (0, 0, 90 * a + 20))).items]), None, q, mirror=False)
    # coiled tow rope over the left stack bracket, jerrycan-sized filter on the right
    r.add(lathe([(0, 0), (.040, 0, .008), (.042, .012, .006), (.042, .100, .006), (.036, .112, .008), (.012, .114), (.012, .126, .003), (0, .126)], 28), 'teal', b, xf=M((-.330, -.215, 1.235)), mirror=False)
    r.add(lathe([(.0425, .040), (.0460, .040, .0015), (.0460, .058, .0015), (.0425, .058)], 28), 'steelw', b, xf=M((-.330, -.215, 1.235)), mirror=False)
    r.add(hose([(-.330, -.215, 1.355), (-.318, -.208, 1.410), (-.290, -.180, 1.430), (-.270, -.150, 1.420)], .0095, (b, b)) if False else tube([(-.330, -.215, 1.350), (-.322, -.208, 1.405), (-.296, -.182, 1.430), (-.285, -.140, 1.425)], .0098, 'rubber', 7), None, b, mirror=False)
    a = np.linspace(0, TAU * 3, 26 if Q.radial < 1 else 220)
    c = np.c_[-.385 - .010 * np.cos(a * .33), .165 + .058 * np.cos(a) * (1 + .05 * np.sin(a * .33)), 1.265 + .070 * np.sin(a) + .010 * np.sin(a / 3)]
    r.add(sweep(c, geo.ngon(5 if Q.radial < 1 else 14, .0105)), 'rope', b, mirror=False)
    r.add(slab([(-.012, -.050), (.012, -.050), (.012, .050), (-.012, .050)], .012, .003), 'strap', b, xf=M((-.398, .165, 1.318), (0, 90, 0)), mirror=False)


def garden(r, S):
    """A pocket of wet earth between roof and left shoulder block: moss, and one plant. He knows about it."""
    b, o = 'spine_03', Vector((-.085, .150, 1.622))
    lo = Q.radial < 1
    rnd = np.random.default_rng(4)
    n = 12 if lo else 48
    a = np.arange(n) * TAU / n
    R = 1 + .18 * np.sin(a * 3 + 1) + .10 * np.sin(a * 5)
    rows = [(1.0, 0), (.86, .008), (.55, .013), (.2, .015)]
    V = np.concatenate([np.c_[.050 * k * R * np.cos(a), .028 * k * R * np.sin(a), np.full(n, z)] for k, z in rows] + [[[0, 0, .015]]])
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(3) for j in range(n)] + [(3 * n + j, 3 * n + (j + 1) % n, 4 * n) for j in range(n)]
    r.add(Geo(V, F), 'soil', b, xf=M(o), mirror=False)
    for i, (x, y, s) in enumerate(((-.024, .008, .015), (-.008, .000, .012), (.012, -.006, .014), (.028, .002, .011), (.002, .017, .011), (-.041, -.004, .010), (.042, .010, .009), (-.034, .013, .009), (.018, .013, .010), (-.018, -.013, .009))):
        m = 13 if lo else 40                                                 # cushions of moss, each torn into lobes
        q = lathe([(s, -.002), (s * 1.04, s * .22), (s * .86, s * .46), (s * .50, s * .66), (0, s * .70)], m, False)
        a_ = np.arctan2(q.v[:, 1], q.v[:, 0]); R_ = np.hypot(q.v[:, 0], q.v[:, 1]) / s
        k_ = 1 + (.17 * np.sin(3 * a_ + i * 1.7) + .13 * np.sin(5 * a_ + i * 2.9) + .08 * np.sin(8 * a_ + i)) * np.minimum(1, R_ * 1.4)
        q.v = np.c_[q.v[:, 0] * k_ * 1.15, q.v[:, 1] * k_ * .92, q.v[:, 2] * (1 + .28 * np.sin(4 * a_ + i * 1.1) * R_)]
        if not lo:
            q.v = q.v + rnd.normal(0, .0007, q.v.shape)
        r.add(q, 'moss', b, xf=M(o + Vector((x, y, .008))), mirror=False)

    def leaf(L, w):
        """Six cross rows: rises, arches over and hangs; folded along the rib."""
        t = np.array([0, .16, .36, .58, .80, 1.0]); half = np.array([.10, .62, 1.0, .92, .55, 0]) * w
        x, z = L * (t - .16 * t ** 3), L * (.42 * t - .62 * t ** 2.2)
        V = np.concatenate([np.c_[x, half, z + half * .42], np.c_[x, 0 * x, z], np.c_[x, -half, z + half * .42]])
        n = len(t); F = [(i, n + i, n + i + 1, i + 1) for i in range(n - 2)] + [(n + i, 2 * n + i, 2 * n + i + 1, n + i + 1) for i in range(n - 2)]
        return Geo(V, F + [(n - 2, 2 * n - 2, 2 * n - 1), (2 * n - 2, 3 * n - 2, 2 * n - 1)])
    dbl = lambda g: g + Geo(g.v - np.array([0, 0, .0006]), [f[::-1] for f in g.f])
    st = o + Vector((-.006, .000, .012))
    tip = st + Vector((.012, .006, .088))
    r.add(tube([st, st + Vector((.002, .001, .045)), tip], .0022, 'leaf', 4), None, b, mirror=False)
    for i, (z, L) in enumerate(((.012, .042), (.020, .046), (.034, .040), (.048, .034), (.060, .026), (.010, .036))):
        r.add(dbl(leaf(L, L * .24)), 'leaf', b, xf=M(st.lerp(tip, z / .088), (0, -28 - 5 * i, 137 * i)), mirror=False)
    for i in range(6):
        r.add(dbl(leaf(.013, .0050)), 'petal', b, xf=M(tip, (0, -20, 60 * i)), mirror=False)
    r.add(lathe([(0, 0), (.0038, .001), (.0034, .0046), (0, .0060)], 8), 'strap', b, xf=M(tip + Vector((0, 0, .001))), mirror=False)


def trunk(r, S):
    pelvis(r, S), waist(r, S), yoke(r, S), winch(r, S), hull(r, S), back(r, S), garden(r, S)


# ---------------------------------------------------------------- head
def head(r, S):
    """A cupola on a turret ring. The slit is a hood's shadow with two lamps in it; heavy boxer's jaw."""
    b, h = 'head', S.head('head')
    cx, z0 = h.x - .010, h.z + .030
    # neck: ball race
    r.add(lathe([(0, -.036), (.092, -.036), (.096, -.010, .004), (.100, .010, .004), (.100, .040), (0, .040)], 40), 'dark', 'neck', xf=M((h.x - .005, 0, h.z)))
    U = Hull([(z0, octo(.118, .112, .045, cx)), (z0 + .070, octo(.136, .128, .050, cx)), (z0 + .128, octo(.136, .128, .050, cx)), (z0 + .200, octo(.098, .096, .042, cx - .014))])
    r.lofts['skull'] = U
    r.add(U.core(.034, 'dark', (False, True)), None, b)
    t = .016
    # brow and skull: face-hardened plates, thick, with their welds
    for j in range(8):
        r.add(U.plate(2, j, t, .002, .006), 'olive', b, mirror=False)
    for j in range(8):
        r.add(U.edge(2, j, True, .006, r=.0045), None, b, mirror=False)
    for j in (1, 2, 3, 4, 5):                                                # cheeks and nape close below; the face stays open for the slit
        r.add(U.plate(1, j, t, .002, .005), 'olive', b, mirror=False)
        r.add(U.plate(0, j, t, .002, .006), 'olive', b, mirror=False)
    for j in (0, 6, 7):
        r.add(U.plate(0, j, t, .002, .006, out=.002), 'cast', b, mirror=False)
    for j in (1, 6):
        r.add(U.edge(1, j, True, .004, r=.0045), None, b, mirror=False)
        r.add(U.edge(0, j, True, .004, r=.0045), None, b, mirror=False)
    c, F = U.cap(3, .016, .012, 0, .004)
    r.add(c, 'olive', b)
    # commander's hatch: the lid of the skull, one hinge, one handle
    r.add(lathe([(0, 0), (.066, 0), (.070, .004, .003), (.070, .012, .004), (.050, .021, .008), (0, .025)], 40), 'olive', b, xf=M((cx - .020, 0, z0 + .203)))
    r.add(tube([(cx + .008, -.022, z0 + .222), (cx + .010, -.022, z0 + .240), (cx + .010, .022, z0 + .240), (cx + .008, .022, z0 + .222)], .0048, 'steelw', 6), None, b, mirror=False)
    for y in (.022, -.022):
        r.add(slab([(-.018, -.007), (.018, -.007), (.018, .007), (-.018, .007)], .013, .003), 'steelw', b, xf=M((cx - .090, y, z0 + .212)), mirror=False)
    # the slit: two round lamps far inside, bars between
    zs = z0 + .098
    r.add(slab([(-.020, -.100), (.020, -.100), (.020, .100), (-.020, .100)], .006, .001), 'black', b, xf=M((cx + .094, 0, zs), (0, 90, 0)))
    for y, m in ((.060, 'light2'), (-.060, 'light')):                       # out to the edge of the slit: one of them is seen from the fight camera
        E = M((cx + .113, y, zs), (0, 90, 0))
        r.add(lathe([(0, -.022), (.027, -.022), (.030, -.006, .004), (.030, .002), (0, .002)], 28), 'cast', b, xf=E, mirror=False)
        r.add(lathe([(.020, 0), (.031, 0, .002), (.031, .016, .003), (.025, .018, .002), (.023, .006), (.020, .004)], 36, exact=True), 'steelw', b, xf=E, mirror=False)
        r.add((glow.optic if m == 'light' else glow.optic2)(lathe([(.0235, .008), (.0205, .0165), (.0120, .0230), (0, .0255)], 30, False, exact=True), .0235), m, b, xf=E, mirror=False)
    # thick rolled sill under the slit and side posts
    sill = Hull([(z0 + .047, [(cx + .142, .086), (cx + .092, .132), (cx + .078, .118), (cx + .118, .078), (cx + .118, -.078), (cx + .078, -.118), (cx + .092, -.132), (cx + .142, -.086)]),
                 (z0 + .066, [(cx + .138, .084), (cx + .090, .128), (cx + .078, .116), (cx + .118, .076), (cx + .118, -.076), (cx + .078, -.116), (cx + .090, -.128), (cx + .138, -.084)])])
    r.add(sill.core(0, 'cast', (False, False)), None, b)
    # visor flaps: eyebrows of plate, each on a hinge you can see: barrel in three knuckles, two straps on the flap, two feet on the skull
    v, k = VISOR, 'x_visor_L'
    T_ = M(v, (0, 15, 0))
    brow = [(.008, -.054, .005), (.058, -.058, .009), (.052, .064, .010), (.006, .058, .005)]
    left(r, bracket(brow, .0100, .0028), 'olive', k, xf=T_ @ M((0, 0, -.002)))
    # the right one was bent down at its outer corner and hammered back, nearly
    right(r, bracket([(.008, -.054, .005), (.058, -.058, .009), (.055, .022, .003), (.007, .042, .003)], .0100, .0028), 'olive', k, xf=T_ @ M((0, 0, -.002)))
    right(r, bracket([(.0, -.002, .002), (.0515, -.002, .002), (.044, .040, .010), (.003, .018, .004)], .0100, .0028), 'olive', k, xf=T_ @ M((.0065, .042, -.002), (-27, 0, -22.6)))
    for y0, y1, bn in ((-.054, -.026, k), (-.024, .026, b), (.028, .058, k)):
        r.add(lathe([(0, y0), (.0098, y0, .0016), (.0098, y1, .0016), (0, y1)], 18), 'steelw', bn, xf=M(v) @ M((0, 0, .004), (-90, 0, 0)), mirror=True)
    for y in (-.040, .043):
        r.add(bracket([(-.002, -.0095, .002), (.036, -.0085, .007), (.036, .0085, .007), (-.002, .0095, .002)], .0060, .0016), 'steelw', k, xf=T_ @ M((0, y, .0062)))
        r.add(bolt(.0115), None, k, xf=T_ @ M((.026, y, .0088)))
    r.add(bracket([(-.030, -.022, .004), (.004, -.022, .004), (.004, .022, .004), (-.030, .022, .004)], .0080, .0020), 'steelw', b, xf=M(v + Vector((-.006, 0, .012)), (0, 36, 0)), mirror=True)
    # periscope on the right, broken stump of an aerial on the left
    G = M((cx - .060, -.088, z0 + .186), (12, 0, 0))
    r.add(slab([(-.020, -.017), (.020, -.017), (.020, .017), (-.020, .017)], .050, .004), 'cast', b, xf=G @ M((0, 0, .018)), mirror=False)
    r.add(slab([(-.010, -.012), (.010, -.012), (.010, .012), (-.010, .012)], .003, .0006), 'black', b, xf=G @ M((.0215, 0, .026), (0, 90, 0)), mirror=False)
    r.add(lathe([(0, 0), (.015, 0, .002), (.015, .010, .002), (.008, .014, .002), (.0052, .050), (.0028, .074), (0, .074)], 12), 'steelw', b, xf=M((cx - .066, .088, z0 + .186), (-14, -9, 0)), mirror=False)
    # jaw: thick forged lip with four slots, hinged at the cheeks
    j = 'jaw'
    zj = h.z - .002
    lip = [(cx + .176, .072), (cx + .122, .124), (cx - .020, .134), (cx - .020, .112), (cx + .104, .100), (cx + .140, .058), (cx + .140, -.058), (cx + .104, -.100), (cx - .020, -.112), (cx - .020, -.134), (cx + .122, -.124), (cx + .176, -.072)]
    top = [(x + (.004 if x > cx + .13 else 0), y) for x, y in lip]
    bot = [(x - (.030 if x > cx + .11 else .004), y * .93) for x, y in lip]
    J_ = Hull([(zj - .034, bot), (zj + .010, lip), (zj + .058, top)])
    r.lofts['jaw'] = J_
    V = np.concatenate(J_.P)
    n = J_.n
    F_ = [(i * n + q, i * n + (q + 1) % n, (i + 1) * n + (q + 1) % n, (i + 1) * n + q) for i in range(2) for q in range(n)] + [tuple(reversed(range(n))), tuple(range(2 * n, 3 * n))]
    r.add(Geo(V, F_, smooth=False), 'cast', j)
    f = J_.face(1, n - 1)
    r.add(plate(f, rect(.10, .94, .06, .94, .008), .008, .0, .003), 'olive', j)
    for y in (-.33, -.11, .11, .33):
        r.add(slab([(-.013, -.0065), (.013, -.0065), (.013, .0065), (-.013, .0065)], .004, .001), 'black', j, xf=f.frame(.52, .5 + y, .0072), mirror=False)
    for q in (0, n - 2):
        g = J_.face(1, q)
        r.add(plate(g, rect(.10, .94, .06, .94, .008), .008, .0, .003), 'olive', j, mirror=False)
        r.add(bolts(g, [(.52, .5)], .020, .008), None, j, mirror=False)
    r.add(lathe([(0, 0), (.026, 0, .003), (.026, .012, .004), (.012, .016, .003), (0, .016)], 24), 'steelw', j, xf=M((cx + .002, .132, zj + .022), (-90, 0, 0)), mirror=True)
