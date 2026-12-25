"""FROST's trunk: a cold-room cabinet with a real door, two dewars on the back, a square clerk's head
with a peak, two tired lamps behind a window and an icicle moustache under the breath grille."""
from forms import *
import glow

CX = .010                                                                   # middle of the cabinet
DEW = Vector((-.262, .118, 0))
DZ = (1.150, 1.560)                                                          # dewar shell, bottom and top
CREST = (Vector((.050, 0, 1.962)), Vector((-.010, 0, 1.966)), Vector((-.075, 0, 1.950)))
COLD_OUT = (Vector((-.060, .166, 1.696)), Vector((.02, .62, .78)))             # where the cold line leaves the roof
LID = Vector((.130, 0, 1.896))
TAG = Vector((.105, -.150, .985))


def pelvis(r, S):
    b, hj = 'hips', S.head('thigh_L')
    hz = hj.z
    H = Loft([box8(hz - .085, .096, .110, .3, .014), box8(hz - .030, .180, .156, .3, .018), box8(hz + .060, .215, .250, .3, .020), box8(hz + .098, .205, .250, .3, .020)], M(), .012)
    r.add(body(H, bevel=.006), 'cast', b)
    X = look(Vector((0, .060, hz)), (0, 1, 0))
    r.add(lathe([(0, 0), (.078, 0, .004), (.078, hj.y - .078, .004), (.086, hj.y - .072, .003), (.086, hj.y - .058, .003), (0, hj.y - .058)], 40), 'cast', b, xf=X, mirror=True)
    r.add(P.around(bolt(.014, leak=False), 8, .078), None, b, xf=X @ M((0, 0, hj.y - .058)), mirror=True)
    # apron: enamel shield in an aluminium frame, buckle with the seal of office
    fr = Loft([box8(hz - .118, .170, .190, .22, .014, .016), box8(hz - .040, .210, .224, .22, .016, .010), box8(hz + .050, .240, .276, .22, .020, .006), box8(hz + .118, .250, .300, .22, .020, .004)], M(), .014)
    r.lofts['apron'] = fr
    o = sym([(.02, .092, .008, .010), (.50, .106, .010), (.965, .100, .010, .008)])
    r.add(plate(fr, o, .012, .004, .0036, groove=(.010, .0030, .0016)), 'enamel', b)
    r.add(P.standoffs(fr, [(.80, .06), (.80, -.06), (.30, .03), (.30, -.03)], .040, .016), None, b)
    # belt: aluminium band with a clasp, white pads on the flanks
    v0 = .128
    r.add(jacket(fr, .42, .97, v0, .345, 2, 3, .012, .001, .006), None, b, mirror=True)
    r.add(plate(fr, rect(.66, .965, .365, .635, .008, .010), .012, .003, .0034, groove=(.010, .0030, .0016)), 'enamel', b)
    r.add(plate(fr, rect(.10, .60, .400, .600, .008, .012), .010, .002, .0030), 'navy', b)
    F = fr.frame(.80, 0, .016)
    r.add(bracket(octa(.052, .088, .012, .005), .010, .0030), 'alu', b, xf=F @ M((0, 0, .004)))
    r.add(lathe([(0, 0), (.0185, 0, .001), (.0185, .005, .0015), (.0155, .0065, .001), (.0150, .0045), (0, .0045)], 28), 'strike', b, xf=F @ M((0, 0, .008)))
    r.add(P.bolts_on(fr, [(.90, .078), (.90, -.078), (.30, .052), (.30, -.052)], .012, 'hex', h=.016), None, b)
    # ring with the tags he hands out; right hip only
    T = TAG
    r.add(P.lug(T + Vector((0, 0, .012)), T + Vector((-.004, .034, .020)), .009, .008, 'dark', side=(1, 0, 0)), None, b, mirror=False)
    n = 16 if Q.radial < 1 else 48
    a = np.arange(n) * TAU / n
    ring_ = sweep(np.c_[0 * a, np.cos(a) * .020, np.sin(a) * .020], geo.ngon(5 if Q.radial < 1 else 14, .0026), closed=True, caps=False)
    r.add(ring_, 'steel', 'x_rope_01', 'core', mirror=False, xf=M(T + Vector((0, -.004, -.008))))
    for i, (m, w_, rot, dx) in enumerate((('tag', 0, (4, 5, 8), 0), ('red', 1, (-9, 10, -14), .004), ('tag', 2, (13, -6, 24), -.004))):
        o = [(-.018, -.088 - .006 * i, .003), (.018, -.088 - .006 * i, .003), (.018, -.014, .003), (.009, .000, .003), (-.009, .000, .003), (-.018, -.014, .003)]
        r.add(bracket(o, .0030, .0008, [(0, -.010, .0036)]).xf(XZ), m, 'x_rope_01', 'core', mirror=False, xf=M(T + Vector((dx, -.008 - .006 * i, -.022)), rot))


def waist(r, S):
    """Rubber folds, three navy lames over them like a roller shutter, four rams that carry the cabinet."""
    a, c, d, e = 'hips', 'spine_01', 'spine_02', 'spine_03'
    with coarse(30):
        r.add(P.bellows((-.004, 0, .985), (-.004, 0, 1.075), (a, c), (.092, .100), 3, .12, (.090, .098)))
        r.add(P.bellows((-.004, 0, 1.070), (.000, 0, 1.180), (d, e), (.090, .098), 3, .12, (.108, .118)))
        r.add(lathe([(.080, -.011), (.106, -.011, .003), (.106, .011, .003), (.080, .011)], 40), 'cast', c, xf=M((-.004, 0, 1.074)) @ Matrix.Diagonal((.94, 1, 1, 1)))
    # a square way cover like on a machine tool: aluminium frame on the hips, three boxes sliding over each other, closed all round
    W = Loft([box8(.985, .262, .288, .20, .020, .002), box8(1.060, .250, .272, .20, .020, .000), box8(1.110, .256, .280, .20, .020, .002), box8(1.190, .290, .322, .20, .020, .006)], M(), .02)
    with form(corner=2):
        r.add(sleeve(W, uz(W, .990), uz(W, 1.016), .014, .000, .0040), 'alu', a)
    r.add(bolts(W, [(uz(W, 1.003), v) for v in (.05, -.05, .20, .30, -.20, -.30, .45, .55)], .010, .0135, leak=False), None, a)
    for z0, z1, bn, lf in ((1.006, 1.082, c, -.010), (1.056, 1.132, d, .000), (1.106, 1.182, e, .010)):
        with form(corner=2):
            r.add(sleeve(W, uz(W, z0), uz(W, z1), .0085, lf, .0028), 'navy', bn)
            r.add(sleeve(W, uz(W, z0) - .004, uz(W, z0 + .013), .0100, lf, .0024), 'alu', bn)                      # wiper lip in bare metal
    r.add(ram(S, 'waist', .0215, 'alu'))
    p, q = S.acts['waist']
    r.add(P.lug(p, p + Vector((.040, -.018, -.030)), .018, .015), None, a, mirror=True)
    r.add(P.lug(q, q + Vector((.030, -.012, .040)), .018, .015), None, e, mirror=True)
    r.add(ram(S, 'yoke', .0235, 'alu'))
    p, q = S.acts['yoke']
    r.add(P.lug(p, p + Vector((-.030, -.030, -.030)), .020, .016, 'cast'), None, a, mirror=True)
    r.add(P.lug(q, q + Vector((-.010, .004, .040)), .020, .016, 'cast'), None, e, mirror=True)


def chest(r, S):
    b = 'spine_03'
    C = Loft([box8(1.160, .270, .330, .20, .030, CX), box8(1.205, .345, .415, .17, .040, CX), box8(1.300, .368, .436, .16, .044, CX), box8(1.545, .368, .436, .16, .044, CX), box8(1.612, .340, .410, .17, .040, CX), box8(1.646, .270, .340, .20, .030, CX)], M(), .02)
    r.lofts['C'] = C
    r.add(body(C, bevel=.008), 'dark', b)
    lo, hi = uz(C, 1.206), uz(C, 1.606)
    v1 = vat(C, .5, .125, -.026)
    v2 = vat(C, .5, .125, .026)
    # corner profiles: bare aluminium from floor to lintel, front and back
    with form(corner=2):
        r.add(plate(C, rect(lo, hi, v1, v2, .005), .015, .001, .0040), 'alu', b, mirror=True)
        r.add(plate(C, rect(lo, hi, .5 - v2, .5 - v1, .005), .015, .001, .0040), 'alu', b, mirror=True)
    for v in (.125, .375):
        r.add(bolts(C, [(lo + .035, v), (hi - .035, v)], .013, .016, leak=False), None, b, mirror=True)
    # gasket and door
    with form(corner=3, round=True):
        r.add(plate(C, rect(uz(C, 1.218), uz(C, 1.594), -v1 + .004, v1 - .004, .020), .010, .000, .004), 'rubber', b)
        dz0, dz1 = 1.232, 1.582
        dv = v1 - .010
        door = rect(uz(C, dz0), uz(C, dz1), -dv, dv, .026)
        r.add(plate(C, door, .022, .008, .0070, groove=(.017, .0040, .0022)), 'enamel', b)
    top = .030
    r.lofts['dtop'] = top
    # hinges on his right, lever latch on his left
    for z in (1.300, 1.515):
        F = C.frame(uz(C, z), -v1 + .001, .024)
        r.add(lathe([(0, -.034), (.0105, -.034, .002), (.0105, .034, .002), (0, .034)], 18), 'strike', b, xf=F @ M(rot=(0, 90, 0)) @ M((0, 0, 0)), mirror=False)
        for k in (-1, 1):
            r.add(bracket([(-.012, -.004, .003), (.012, -.004, .003), (.012, .050 if k > 0 else .034, .008), (-.012, .050 if k > 0 else .034, .008)], .006, .0018), 'alu', b, xf=F @ M((k * .016, 0, .0085)) @ (M() if k > 0 else Matrix.Scale(-1, 4, (0, 1, 0))), mirror=False)
            r.add(bolt(.0105, 'hex', leak=False), None, b, xf=F @ M((k * .016, k * .030, .0115)), mirror=False)
    F = C.frame(uz(C, 1.412), v1 - .012, top)
    r.add(bracket(octa(.074, .036, .008, .004), .012, .0030), 'alu', b, xf=F @ M((0, 0, .004)), mirror=False)
    r.add(lathe([(0, 0), (.0125, 0, .001), (.0125, .020, .002), (0, .020)], 18), 'strike', b, xf=F @ M((0, 0, .008)), mirror=False)
    lev = [(-.128, -.0105, .009), (-.118, .0105, .009), (.016, .0135, .009), (.016, -.0135, .009)]
    r.add(bracket(lev, .0130, .0042), 'strike', b, xf=F @ M((0, 0, .030), (0, 0, 0)), mirror=False)
    r.add(bolt(.013, 'hex', leak=False), None, b, xf=F @ M((0, 0, .0365)), mirror=False)
    # inspection lamp: the light that goes on when somebody opens the door
    F = C.frame(uz(C, 1.352), 0, top)
    bar = bracket(octa(.110, .030, .006, .004), .0024, .0007)
    bar.edge = glow.code((bar.v[:, 0] / .110 + .5) * .47 + .015, .015 + (bar.v[:, 1] / .030 + .5) * .47)
    X_ = F @ M(rot=(0, 0, 90))
    r.add(bar, 'light2', b, xf=X_ @ M((0, 0, .0015)), mirror=False)
    r.add(bracket(octa(.134, .050, .010, .005), .0070, .0022, [octa(.112, .032, .007, .004)]), 'alu', b, xf=X_ @ M((0, 0, .0030)), mirror=False)
    # breath louvre low in the door; what leaves it freezes at the sill
    U = uz(C, 1.268)
    r.add(cold(Group([(bracket(octa(.140, .040, .006, .003), .006, .0016, [octa(.128, .028, .003, .002)]), 'alu', None)]), [(-.05, -.016, 0), (-.02, -.016, 0), (.015, -.018, 0), (.045, -.016, 0)]), None, b, xf=C.frame(U, 0, top + .002) @ M(rot=(0, 0, 90)))
    for i in range(3):
        r.add(slab([(-.063, -.0036), (.063, -.0036), (.063, .0036), (-.063, .0036)], .0030, .0008), 'dark', b, xf=C.frame(U, 0, top + .0015) @ M((0, 0, 0), (0, 0, 90)) @ M((0, -.0095 + i * .0095, .001), (32, 0, 0)))
    r.add(Group([(bracket(octa(.128, .028, .003, .002), .001, .0002), 'black', None)]), None, b, xf=C.frame(U, 0, top + .0008) @ M(rot=(0, 0, 90)))
    # white insulation on the flanks, strapped
    for z0, z1, n in ((1.222, 1.400, 3), (1.408, 1.500, 2)):
        r.add(jacket(C, uz(C, z0, .25), uz(C, z1, .25), v2 + .003, .5 - v2 - .003, n, 3, .012, .001, .0075, r=0), None, b, mirror=True)
    r.add(plate(C, rect(uz(C, 1.395, .25), uz(C, 1.413, .25), v2 - .002, .5 - v2 + .002, .003), .004, .017, .0012), 'alu', b, mirror=True)
    # sill and lintel
    with form(corner=2):
        r.add(sleeve(C, uz(C, 1.172), uz(C, 1.204), .014, .0, .0040), 'navy', b)
        r.add(sleeve(C, uz(C, 1.608), uz(C, 1.634), .016, .0, .0050), 'enamel', b)
    r.add(fringe([C.point(uz(C, 1.176), .058, .006), C.point(uz(C, 1.176), -.045, .006)], [.020, .040, .062, .030, .048, .022], .0052, 4), None, b, mirror=False)
    # roof plate with the neck ring
    r.add(bracket(octa(.262, .330, .050, .012), .016, .0040), 'navy', b, xf=M((CX, 0, 1.648)))
    r.add(lathe([(.060, -.004), (.098, -.004, .003), (.098, .010, .004), (.086, .018, .003), (.060, .018)], 44), 'alu', b, xf=M((S.head('neck').x + .010, 0, 1.655)))
    q = lathe([(.092, 1.655), (.128, 1.655, .004), (.124, 1.700, .006), (.108, 1.704, .005), (.100, 1.690, .004), (.092, 1.672)], 44)
    q.v[:, 2] -= np.clip(q.v[:, 2] - 1.66, 0, 1) * q.v[:, 0] * 6.0                                 # gorget: high behind, low under the chin
    r.add(q, 'enamel', b, xf=M((S.head('neck').x + .012, 0, 0)))
    # shoulder yokes: the load goes from the cabinet frame into the arm drive
    c, sj = 'clavicle_L', S.head('upperarm_L')
    X = look(Vector((0, .195, sj.z)), (0, 1, 0))
    r.add(lathe([(0, 0), (.084, 0, .004), (.084, .016, .004), (.070, .022, .004), (.070, sj.y - .195 - .066, .003), (.078, sj.y - .195 - .062, .003), (.078, sj.y - .195 - .052, .003), (0, sj.y - .195 - .052)], 40), 'cast', c, xf=X)
    r.add(P.around(bolt(.012, leak=False), 8, .077), None, c, xf=X @ M((0, 0, .016)))


def back(r, S):
    """Two dewars in laced jackets, an evaporator column between them, frosted lines over the shoulder."""
    b = 'spine_03'
    z0, z1 = DZ
    R = .084
    D = Loft([sec(z, R - .010 if z in (z0, z1) else R, R - .010 if z in (z0, z1) else R, 2.0, DEW.x, DEW.y) for z in (z0, z0 + .020, (z0 + z1) / 2, z1 - .020, z1)], M(), .012)
    r.lofts['D'] = D
    r.add(body(D, bevel=.004), 'cast', b, mirror=True)
    r.add(jacket(D, .06, .94, .02, .98, 4, 7, .012, .001, .008), None, b, mirror=True)
    for u, v in ((.075, .46), (.50, .40), (.925, .46)):
        r.add(band(D, u, .024, .0040, .0165, buckle=v), None, b, mirror=True)
    # seam of the jacket, laced over hooks: faces outwards where the hand gets at it
    dome = [(0, .058), (.026, .058, .004), (.034, .048, .006), (.060, .040, .02), (.0835, .016, .014), (.0855, -.004, .003), (.078, -.010), (0, -.010)][::-1]
    r.add(cold(Group([(lathe(dome, 40), 'alu', None)]), [(0, 0, .055), (.03, 0, .05), (-.03, 0, .05), (0, .03, .05), (0, -.03, .05)]), None, b, xf=M((DEW.x, DEW.y, z1 + .004)), mirror=True)
    r.add(lathe([(0, -.046), (.030, -.046, .004), (.062, -.030, .02), (.0835, -.010, .012), (.0855, .004, .003), (.078, .010), (0, .010)], 36), 'alu', b, xf=M((DEW.x, DEW.y, z0 - .002)), mirror=True)
    # neck fitting, elbow and line over the shoulder into the manifold on the roof
    n = Vector((DEW.x, DEW.y, z1 + .060))
    r.add(lathe([(0, 0), (.022, 0, .002), (.022, .012, .002), (.015, .016), (.015, .034), (0, .034)], 20), 'steel', b, xf=M(n), mirror=True)
    m = Vector((-.066, .118, 1.690))
    r.add(pipe([n + Vector((0, 0, .020)), n + Vector((.002, 0, .052)), n + Vector((.026, -.001, .082)), n + Vector((.070, -.002, .088)), m + Vector((-.052, .0, .036)), m + Vector((-.034, 0, .006))], .0150, 'pipe', 18, clamps=(.90,)), None, b, mirror=True)
    r.add(rime(.026, .024, .016, 5, n=None if Q.radial >= 1 else 14), None, b, xf=M(n + Vector((.004, 0, .036))), mirror=True)
    # manifold on the roof: round body on a flange, relief cap, and the outlet that feeds this side's arm
    r.add(lathe([(0, -.030), (.046, -.030, .003), (.046, -.020, .003), (.036, -.016, .003), (.036, .012, .005), (.030, .018, .004), (.014, .020), (.014, .030, .003), (0, .031)], 26), 'cast', b, xf=M(m), mirror=True)
    r.add(P.around(bolt(.0095, leak=False), 6, .0405), None, b, xf=M(m + Vector((0, 0, -.020))), mirror=True)
    r.add(cold(Group([(lathe([(.030, -.008), (.0385, -.008, .002), (.0385, .004, .002), (.030, .004)], 26), 'pipe', None)]), [(.036, 0, 0), (-.036, 0, 0), (0, .036, 0), (0, -.036, 0), (0, 0, .02)]), None, b, xf=M(m), mirror=True)
    o, d = COLD_OUT
    r.add(union(.0125), None, b, xf=look(o, d), mirror=True)
    # evaporator between the dewars: finned column, carried by the back plate
    r.add(bracket([(-.052, 1.180, .010), (.052, 1.180, .010), (.052, 1.600, .010), (-.052, 1.600, .010)], .050, .006), 'cast', b, xf=M((-.196, 0, 0)) @ YZ)
    r.add(lathe([(0, 0), (.026, 0, .002), (.026, .300, .002), (0, .300)], 22), 'pipe', b, xf=M((-.262, 0, 1.215)))
    k = 9
    for i in range(k):
        z = 1.236 + .256 * i / (k - 1)
        r.add(cold(Group([(slab(octa(.074, .070, .012, .004), .0060, .0012), 'alu', None)]), [(0, 0, 0)] if i % 2 else [(-.03, 0, 0)]), None, b, xf=M((-.266, 0, z)))
    # compressor under it: cast pot with a cap, the thing that knocks
    r.add(lathe([(0, -.050), (.040, -.050, .010), (.047, -.036, .006), (.047, .014, .006), (.052, .018, .002), (.052, .026, .002), (.036, .034, .010), (0, .036)], 30), 'navy', b, xf=M((-.232, 0, 1.166)))
    r.add(P.around(bolt(.0095, leak=False), 6, .0455), None, b, xf=M((-.232, 0, 1.192)))
    r.add(P.cable([(-.250, .020, 1.190), (-.300, .030, 1.205), (-.292, .010, 1.300), (-.270, .004, 1.235)], .0075, 'rubber'), None, b, mirror=False)
    # relief wheel on top of the column
    r.add(lathe([(0, 0), (.020, 0, .002), (.020, .030, .002), (.013, .034), (.013, .056), (0, .056)], 18), 'cast', b, xf=M((-.262, 0, 1.512)))
    r.add(wheel(.036, .0085, 4), None, b, xf=M((-.262, 0, 1.580)))


def _shard_row(rows, seed):
    g = Group()
    for i, (x, y, z, h, w, t, lean, roll, yaw) in enumerate(rows):
        g.add(floe(h, w, t, seed + i * 7), xf=M((x, y, z), (roll, lean, yaw)))
    return g


def head(r, S):
    b, j, n = 'head', S.head('head'), S.head('neck')
    X = j.x + .012
    # neck: rubber folds, ram each side, white collar jacket on the roof
    r.add(P.bellows((n.x + .010, 0, 1.662), (X, 0, 1.742), ('spine_03', 'head'), (.066, .064), 4, .12, (.060, .058)))
    H = Loft([box8(1.728, .150, .130, .24, .020, X - .004), box8(1.752, .196, .166, .20, .026, X), box8(1.850, .214, .184, .18, .030, X), box8(1.930, .210, .182, .20, .034, X - .002), box8(1.962, .160, .140, .24, .030, X - .006)], M(), .016)
    r.lofts['H'] = H
    r.add(body(H, bevel=.006), 'dark', b)
    U = lambda z: uz(H, z)
    vw = vat(H, U(1.858), .125, .040)                                                                # window runs round to the cheekbone
    with quality(Q.name, turn=12, span=.06, small=.010, radial=.9) if Q.radial < 1 else quality(Q.name), form(corner=3, round=True):
        # hood: one pressing over crown, sides and back
        vb = vw + .012
        r.add(plate(H, [(U(1.752), vb, .012), (U(1.752), 1 - vb, .012), (U(1.905), 1 - vb, .010), (U(1.905), 1.0 - .150, .006), (U(1.948), 1.0 - .150, .014), (U(1.948), .150, .014), (U(1.905), .150, .006), (U(1.905), vb, .010)], .011, .002, .0040, groove=(.010, .0028, .0016)), 'enamel', b)
        r.add(plate(H, rect(U(1.906), U(1.950), -.146, .146, .010), .012, .002, .0040), 'enamel', b)
        # window glass sits back in a rubber seal
        r.add(plate(H, rect(U(1.822), U(1.897), -vw, vw, .012), .008, -.002, .0030, holes=[rect(U(1.831), U(1.889), -vw + .012, vw - .012, .008)]), 'rubber', b)
        r.add(plate(H, rect(U(1.829), U(1.891), -vw + .010, vw - .010, .008), .002, .0000, .0006), 'glassy', b)
    crown = lathe([(0, 0), (.040, 0), (.040, .010, .004), (0, .010)], 30)
    r.add(bracket([(-.099, -.081, .032), (.093, -.081, .032), (.093, .081, .032), (-.099, .081, .032)], .030, .0090), 'enamel', b, xf=M((X - .004, 0, 1.9475)))       # the crown closes the pressing: no gap under the ice
    _ = crown
    # two flat lamps, bent round the corner of the head: one eye reads from the side too
    z0, z1 = U(1.8478), U(1.8668)
    va, ve = vat(H, U(1.857), 0, .022), vat(H, U(1.857), .125, .028)
    with quality(Q.name, turn=12, span=.05, small=.010, radial=.9) if Q.radial < 1 else quality(Q.name), form(corner=2, round=True):
        bar = plate(H, rect(z0, z1, va, ve, .0045), .0024, .0020, .0007)
        p0 = H.point(U(1.857), va, .003)
        s = (bar.v[:, 1] - p0[1]) + np.maximum(0, p0[0] - bar.v[:, 0])                         # way along the lamp, round the corner
        zz = bar.v[:, 2]
        bar.edge = glow.code(np.clip(s / s.max(), 0, 1) * .47 + .015, .515 + (zz - zz.min()) / np.ptp(zz) * .47)
        r.add(bar, 'light', b, mirror=True)
        r.add(plate(H, rect(U(1.8430), U(1.8716), vat(H, U(1.857), 0, .016), vat(H, U(1.857), .125, .034), .006), .0034, .0018, .0010, holes=[rect(U(1.8470), U(1.8676), vat(H, U(1.857), 0, .021), vat(H, U(1.857), .125, .029), .0045)]), 'dark', b, mirror=True)
    # eyelid: the shutter that is always a third down
    lidS = Loft([box8(1.800, .222, .192, .18, .030, X), box8(1.905, .222, .192, .18, .030, X)], M(), .01)
    r.add(plate(lidS, rect(uz(lidS, 1.8650), uz(lidS, 1.899), -vw + .012, vw - .012, .005), .0028, .0008, .0010), 'navy', 'x_shutter_01', 'head')
    # the peak: an official's cap in enamel, rim of bare metal
    pk = [(-.030, -.100, .010), (.036, -.092, .020), (.050, -.050, .030), (.052, .050, .030), (.036, .092, .020), (-.030, .100, .010)]
    r.add(bracket(pk, .011, .0040), 'enamel', b, xf=M((X + .103, 0, 1.908), (0, 11, 0)))
    r.add(bracket([(x * 1.02 - .001, y * 1.02, q) for x, y, q in pk], .0042, .0014), 'alu', b, xf=M((X + .1035, 0, 1.9010), (0, 11, 0)))
    # breath grille and jaw
    J_ = 'jaw'
    r.add(plate(H, rect(U(1.744), U(1.818), -.120, .120, .010, .010), .012, .001, .0036, holes=[rect(U(1.757), U(1.806), -.082, .082, .006)]), 'alu', J_)
    for i in range(4):
        z = 1.7625 + i * .0122
        r.add(plate(H, rect(U(z - .0030), U(z + .0030), -.088, .088, .001), .005, .0025, .0010), 'dark' if False else 'navy', J_)
    r.add(P.bolts_on(H, [(U(1.752), .100), (U(1.752), -.100), (U(1.810), .106), (U(1.810), -.106)], .0085, 'hex', h=.013), None, J_)
    # the moustache: his breath, frozen where it leaves the grille. Every icicle has its own slot and its own age
    rn = random.Random(11)
    rows = [(1.8062, .078, .046, 1.0), (1.8062, .059, .030, .8), (1.8062, .040, .054, 1.15), (1.7935, .024, .022, .7), (1.8062, .010, .015, .7), (1.7935, -.012, .034, .85), (1.8062, -.031, .021, .75), (1.8062, -.047, .058, 1.2), (1.7935, -.062, .017, .6), (1.8062, -.080, .037, .95), (1.7813, .050, .016, .55), (1.7813, -.026, .013, .5)]
    for i, (z, v, l, k) in enumerate(rows):
        p = Vector(H.point(U(z), v, .0085 if z > 1.80 else .0062))
        r.add(icicle(l, .0068 * k + l * .045, 60 + i, sides=6, bend=.05), None, b, xf=M(p, (rn.uniform(-3, 3), rn.uniform(-5, 1), 0)), mirror=False)
        if l > .028:                                                         # the drop that is about to fall
            r.add(rime(.0034 * k, .0034 * k, .0046 * k, i, 'ice', cap=-1, n=None if Q.radial >= 1 else 6), None, b, xf=M(p + Vector((.0005, 0, -l + .0015))), mirror=False)
    for q, (v0, v1, w) in enumerate(((.093, .030, .0074), (-.022, -.090, .0068))):
        lip = [H.point(U(1.8105), v, .0105) for v in np.linspace(v0, v1, 6)]
        r.add(cold(Group([(sweep(lip, geo.ngon(7 if Q.radial < 1 else 24, w), scale=[.35, .85, 1.1, .7, 1.0, .35]), 'rime', None)]), lip), None, b, mirror=False)
    # cheek: a door on a hinge over the hood, vented; frost grows out of the vent
    c0, c1 = vb + .012, .372
    with form(corner=2, round=True):
        r.add(plate(H, [(U(1.764), c0, .008), (U(1.764), c1, .008), (U(1.838), c1, .010), (U(1.838), c0, .006)], .0060, .0125, .0022, groove=(.0065, .0020, .0012), holes=[rect(U(1.780), U(1.812), .238, .328, .004)]), 'navy', b, mirror=True)
    Fv = H.frame(U(1.796), .283, .0135)
    for i in range(4):
        r.add(slab([(-.0165, -.0030), (.0165, -.0030), (.0165, .0030), (-.0165, .0030)], .0022, .0006), 'alu', b, xf=Fv @ M((0, 0, 0), (0, 0, 90)) @ M((0, -.0118 + i * .0079, .0005), (30, 0, 0)), mirror=True)
    r.add(cold(Group([(bracket(octa(.040, .036, .003, .002), .001, .0002), 'black', None)]), [(-.006, 0, 0), (.006, 0, 0)]), None, b, xf=Fv @ M((0, 0, -.0012)), mirror=True)
    for z in (1.776, 1.826):
        r.add(lathe([(0, -.0085), (.0052, -.0085, .001), (.0052, .0085, .001), (0, .0085)], 12), 'strike', b, xf=look(Vector(H.point(U(z), c1 + .004, .0165)), (0, 0, 1)), mirror=True)
    # ear cap above it, with the bolt ring
    F = H.frame(U(1.872), .285, .012)
    r.add(lathe([(0, 0), (.0255, 0, .003), (.0255, .008, .003), (.0200, .011, .002), (.0185, .008, .001), (.009, .008, .001), (.009, .013, .002), (0, .013)], 28), 'alu', b, xf=F, mirror=True)
    r.add(P.around(bolt(.0060, leak=False), 6, .0140), None, b, xf=F @ M((0, 0, .0080)), mirror=True)
    # back of the head: service hatch
    r.add(plate(H, rect(U(1.785), U(1.900), .435, .565, .008, .008), .006, .012, .0022, groove=(.007, .0020, .0012)), 'navy', b)
    r.add(P.bolts_on(H, [(U(1.797), .450), (U(1.797), .550), (U(1.888), .450), (U(1.888), .550)], .0085, h=.018), None, b)


def crest(r, S):
    """The pressure ridge: ice pushed out of the relief valve on the crown and frozen where it stood. Three masses over each
    other, low and wide, each laid further back; broken edges, no blades."""
    v = Vector((.060, 0, 1.970))
    r.add(cold(Group([(lathe([(0, 0), (.019, 0, .002), (.019, .010, .002), (.0135, .014, .002), (.0135, .024, .002), (.008, .027, .001), (0, .027)], 20), 'strike', None)]), [(0, 0, .01), (-.01, 0, .02)]), None, 'head', xf=M(v))
    r.add(prism(geo.ngon(6, .0105), .008, .0010), 'steel', 'head', xf=M(v + Vector((0, 0, .015))))
    K = [  # bone, lumps, shards: foot, axis, length, half widths, broad direction
        ('x_crest_01', [((.026, .004, 1.986), (.034, .040, .018))],
         [((.034, .016, 1.984), (-.35, .28, 1), .046, .024, .017), ((.028, -.016, 1.984), (-.55, -.30, 1), .058, .027, .018), ((.014, .004, 1.984), (-.85, .05, 1), .074, .030, .020), ((.022, .032, 1.982), (-.6, .95, 1), .040, .018, .014)], 420),
        ('x_crest_02', [((-.012, .002, 1.988), (.040, .050, .022)), ((-.034, -.012, 1.986), (.030, .036, .020))],
         [((-.004, .022, 1.986), (-.95, .42, 1), .078, .030, .020), ((-.012, -.020, 1.986), (-1.05, -.34, 1), .094, .034, .022), ((-.022, .004, 1.986), (-1.25, .06, 1), .112, .036, .024), ((-.018, .040, 1.984), (-1.0, 1.2, 1), .056, .022, .016), ((-.016, -.040, 1.984), (-1.1, -1.25, 1), .052, .022, .016)], 560),
        ('x_crest_03', [((-.056, .000, 1.984), (.040, .046, .024)), ((-.082, .006, 1.974), (.026, .036, .024))],
         [((-.056, .018, 1.984), (-1.7, .34, 1), .112, .034, .022), ((-.060, -.018, 1.982), (-2.0, -.40, 1), .124, .034, .022), ((-.070, .002, 1.976), (-3.0, .10, 1), .120, .036, .022), ((-.074, .034, 1.972), (-2.6, 1.3, .6), .070, .024, .016), ((-.076, -.034, 1.970), (-2.6, -1.4, .5), .064, .022, .015)], 560)]
    for k, (bone, lumps, rows, n) in enumerate(K):
        L_ = [Lump((c[0], c[1], c[2] - .010), (q[0] * 1.12, q[1] * 1.18, q[2] * .84), 80 + k * 5 + i) for i, (c, q) in enumerate(lumps)]
        sh = [Shard(o, a, l, w, t, (0, 1, .1) if i % 2 else (.6, .8, 0), 710 + k * 10 + i, 5 + (i + k) % 3, 2 + i % 3) for i, (o, a, l, w, t) in enumerate(rows)]
        c = np.mean([q[0] for q in lumps], 0)
        a = _dir(rows)
        r.add(mass(sh, L_, (tuple(c - [0, 0, .012]), tuple(c + a * .10)), n, soft=.008, cut=[((0, 0, -1), -1.966)] if k < 2 else [((.55, 0, -1), -(1.966 + .55 * .070))], seed=81 + k), None, bone, 'head', mirror=False)
    for i, (p, q) in enumerate((((.046, .010, 1.984), (.017, .024, .012)), ((-.004, -.036, 1.984), (.030, .014, .012)), ((-.030, .040, 1.983), (.030, .012, .011)))):
        r.add(rime(*q, 21 + i, n=None if Q.radial >= 1 else 11), None, 'head', xf=M(p), mirror=False)


def _dir(rows):
    a = np.sum([np.array(q[1], float) / np.linalg.norm(q[1]) * q[2] for q in rows], 0)
    return a / np.linalg.norm(a)


def marks(r, S):
    C = r.lofts['C']
    r.decal(stencil(C, uz(C, 1.505), 0, 'F-06', .062, .0304), 'spine_03', both=False)
    r.decal(stencil(C, uz(C, 1.452), 0, 'KEEP CLOSED', .0165, .0304), 'spine_03', both=False)


def trunk(r, S):
    pelvis(r, S), waist(r, S), chest(r, S), back(r, S), head(r, S), crest(r, S), marks(r, S)
