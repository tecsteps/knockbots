"""ONYX's head: a hood of forged sheet, two hot points deep in one black slot, a furnace grate for a mouth, one horn and the stump of its twin."""
from forge import *
from trunk import fire, ember
import glow

EYE = [(.118, .036), (.1005, .078)]


def head(r, S):
    with fine(12, .075, points=4.4):
        skull(r, S), jaw(r, S)
    horns(r, S)


def skull(r, S):
    b, o = 'head', S.head('head')
    F = Matrix.Translation(o)
    q = [(-.030, .092, .050, .046, .010), (.004, .124, .072, .060, .008), (.040, .140, .092, .0705, .004), (.075, .136, .104, .0770, .000), (.108, .122, .118, .0800, -.004), (.136, .100, .124, .0770, -.012),
         (.164, .074, .118, .0680, -.028), (.188, .050, .092, .0520, -.046), (.204, .022, .048, .0240, -.062)]
    h, uz = column([(z, dict(front=f, back=k, left=w, nf=1.62, nb=2.2, k=18, x=x)) for z, f, k, w, x in q], F)
    U = lambda e: [(uz(z), v) for z, v in e]
    r.lofts['h'], r.lofts['hz'] = h, uz
    hi = inner(h, .030)                                                     # the face lies 30 mm behind the brow
    with coarse(44, 1.0):
        r.add(body(hi, 0, 1, .004), 'visor', b)
    # hood: two sheets, welded along the crown; the lower edge is the brow and falls towards the nose
    for s, m, l in ((1, 'armor', .004), (-1, 'armor2', .007)):
        w = lambda e: U([(z, v * s) for z, v in e])
        r.add(forged(h, line(w([(.076, .004), (.086, .046), (.101, .100), (.110, .165), (.102, .235)]), w([(.108, .235), (.070, .275), (.010, .300)]), w([(.010, .300), (.004, .390), (.010, .494)]), w([(.010, .494), (.110, .494), (.194, .480)]), w([(.194, .480), (.200, .250), (.194, .004)]), w([(.194, .004), (.130, .004), (.076, .004)]), r=.004), .0100, l, .0040), m, b)
    # the two halves hang on one square bar over the crown
    z_ = np.linspace(.100, .186, 9 if Q.radial >= 1 else 4)
    q_ = [Vector(h.point(uz(z), 0, .012)) for z in z_] + [Vector(h.point(uz(z), .5, .012)) for z in ((.170, .130, .080) if Q.radial < 1 else np.linspace(.180, .080, 9))]
    r.add(sweep(curve(q_, 4 if Q.radial >= 1 else 1), fillet([(-.0095, -.007, .002), (.0095, -.007, .002), (.0095, .007, .002), (-.0095, .007, .002)], True), up=(0, 1, 0)), 'iron', b)
    # two bent plates over the dome, the rear one under the front one; soot between them
    for a, b_, l in ((.150, .189, .0240), (.172, .2035, .0175)):
        r.add(forged(h, line(U([(a, -.235 if l > .02 else -.33), (a - .006, 0), (a, .235 if l > .02 else .33)]), U([(a, .235 if l > .02 else .33), (b_, .262)]), U([(b_, .262), (b_, 0), (b_, -.262)]), U([(b_, -.262), (a, -.235 if l > .02 else -.33)]), r=.005), .0070, l, .0034), 'armor_soft', b)
    r.add(P.bolts_on(h, U([(.166, .205), (.166, -.205), (.164, .100), (.164, -.100)]), .013, 'rivet', .0310), None, b)
    # nose guard: a narrow ground keel, tied under the brow
    no, nz = column([(.094, dict(front=.146, back=.02, left=.020, nf=1.4, x=.002)), (.060, dict(front=.166, back=.02, left=.024, nf=1.3, x=.002)), (.022, dict(front=.168, back=.02, left=.028, nf=1.3, x=.002)), (.004, dict(front=.156, back=.02, left=.026, nf=1.4, x=.002))], F)
    r.add(forged(no, line([(nz(.090), -.110), (nz(.092), 0), (nz(.090), .110)], [(nz(.090), .110), (nz(.066), .120), (nz(.050), .090), (nz(.044), 0)], [(nz(.044), 0), (nz(.050), -.090), (nz(.066), -.120), (nz(.090), -.110)], r=.003), .0085, 0, .0036), 'mask', b)
    # cheek irons: from the ear to the corner of the grate; the left one is split and riveted
    for s in (1, -1):
        w = lambda e: U([(z, v * s) for z, v in e])
        r.add(forged(h, line(w([(.062, .060), (.074, .110), (.086, .170), (.084, .228)]), w([(.084, .228), (.040, .262), (-.012, .268)]), w([(-.012, .268), (-.022, .200), (-.010, .150)]), w([(-.010, .150), (.030, .108), (.042, .066), (.062, .060)]), r=.004), .0095, .004, .0038), 'mask', b)
        r.add(P.bolts_on(h, w([(.060, .215), (.010, .235)]), .013, 'rivet', .0135), None, b)
    # eyes: two slits cut by the brow; the point inside is almost white. The one under the broken horn is half shut
    for s, k in ((1, .72), (-1, 1.0)):
        E_ = [(.0650, .040), (.0705, .074), (.0770, .110), (.0840, .148)]
        P3 = np.array([hi.point(uz(z), v * s, .0040) for z, v in E_])
        c = curve(P3, 6 if Q.radial >= 1 else 3)
        t = np.linspace(0, 1, len(c))
        g = sweep(c, [(-.0015, -.0074 * k), (.0015, -.0074 * k), (.0015, .0074 * k), (-.0015, .0074 * k)], up=(0, 0, 1), scale=np.interp(t, [0, .25, .70, 1], [.55, 1, .85, .25]))
        r.add(glow.lamp(g, c, .0074), 'light', b)
        # socket: a burnt iron lid over and under the slit, so the light sits in a hole
        for dz_, w in ((.0135 * k, .0052), (-.0135 * k, .0044)):
            Q3 = np.array([hi.point(uz(z + dz_), v * s, .0050) for z, v in E_])
            r.add(sweep(curve(Q3, 6 if Q.radial >= 1 else 3), fillet([(-.0040, -w, .0015), (.0065, -w * .7, .0015), (.0065, w * .7, .0015), (-.0040, w, .0015)], True), up=(0, 0, 1)), 'burnt', b)
    # ear drums: pivot of the jaw
    e = h.frame(uz(.004), .262, .002)
    r.add(lathe([(0, -.012), (.0300, -.012), (.0300, .0080, .003), (.0220, .0120, .002), (.0200, .0090, .001), (.0110, .0090), (.0100, .0145, .001), (0, .0145)], 48), 'steel', b, mirror=True, xf=e)
    with coarse(36, .8):
        r.add(P.around(P.bolt(.0085, 'hex'), 5, .0255, 8), None, b, mirror=True, xf=e @ M((0, 0, .0090)))
    # jaw ram: the cylinder hangs on the cheek, its rod pulls at the bow
    a_, b_ = JAWRAM(o)
    d_ = (b_ - a_).normalized()
    r.add(lathe([(0, -.006), (.0100, -.006), (.0112, -.002, .002), (.0112, .030, .002), (.0085, .034), (0, .034)], 24), 'cast', b, mirror=True, xf=look(a_, d_))
    r.add(lathe([(0, -.009), (.0078, -.009, .002), (.0078, .009, .002), (0, .009)], 20), 'bolt', b, mirror=True, xf=look(a_, (0, 1, 0)))
    fire_at(o + Vector((.128, 0, .000)), .088)
    # upper row of the grate: ground bars, fixed under the nose
    r.add(fire(hi, U([(.004, -.150), (.000, 0), (.004, .150)]), [.044, .052, .044], .0040, 21, cool=.12), 'light', b)
    lip = line(U([(.006, -.170), (.020, -.09), (.030, 0), (.020, .09), (.006, .170)]), U([(.006, .170), (.028, .172)]), U([(.028, .172), (.040, .09), (.050, 0), (.040, -.09), (.028, -.172)]), U([(.028, -.172), (.006, -.170)]), r=.003)
    r.add(forged(h, lip, .0085, .003, .0034), 'iron', b)
    # neck seat
    r.add(lathe([(0, -.050), (.050, -.050, .004), (.058, -.030, .006), (.058, .010), (0, .010)], 40), 'iron', b, xf=F @ M((-.004, 0, -.004)))


JAWRAM = lambda o: (o + Vector((.004, .083, .028)), o + Vector((.052, .073, -.030)))


def jaw(r, S):
    """The lower half of the furnace door: a thick forged bow with its own bars. It opens on the ear drums."""
    b, o = 'jaw', S.head('head')
    F = Matrix.Translation(o)
    j, jz = column([(-.050, dict(front=.092, back=.03, left=.050, nf=1.7, x=.012)), (-.030, dict(front=.122, back=.05, left=.066, nf=1.62, x=.010)), (-.006, dict(front=.140, back=.06, left=.074, nf=1.58, x=.008)), (.012, dict(front=.142, back=.06, left=.077, nf=1.58, x=.006))], F, pad=.004)
    U = lambda e: [((jz(z) - j.pad[0]) / (j.pad[1] - j.pad[0]), v) for z, v in e]
    r.add(forged(j, line(U([(-.024, -.205), (-.018, -.10), (-.014, 0), (-.018, .10), (-.024, .205)]), U([(-.024, .205), (-.036, .222), (-.047, .190)]), U([(-.047, .190), (-.050, .09), (-.050, 0), (-.050, -.09), (-.047, -.190)]), U([(-.047, -.190), (-.036, -.222), (-.024, -.205)]), r=.004), .0120, -.004, .0042), 'mask', b)
    for s in (1, -1):                                                       # the arms of the bow up to the drums
        p = Vector(j.point(jz(-.028), .185 * s, .004))
        q = o + Vector((-.006, .079 * s, .002))
        r.add(sweep(curve([p, (p + q) / 2 + Vector((0, .006 * s, -.004)), q], 6 if Q.radial >= 1 else 3), fillet([(-.005, -.013, .002), (.005, -.013, .002), (.005, .013, .002), (-.005, .013, .002)], True), up=(0, 0, 1)), 'iron', b)
    a_, b_ = JAWRAM(o)
    d_ = (b_ - a_).normalized()
    r.add(lathe([(0, .020), (.0058, .020), (.0058, (b_ - a_).length), (0, (b_ - a_).length)], 20), 'steel', b, mirror=True, xf=look(a_, d_))
    r.add(lathe([(0, -.010), (.0090, -.010, .002), (.0090, .010, .002), (0, .010)], 20), 'bolt', b, mirror=True, xf=look(b_, (0, 1, 0)))
    h, uz = r.lofts['h'], r.lofts['hz']
    # teeth: bars out of the scrap box, behind the lip. No two alike, one is gone (its stump is left), one was bent
    for v, w, top, bend in ((-.140, .0050, .92, 0), (-.103, .0066, 1.0, 0), (-.064, .0046, .97, .0), (-.024, .0070, 1.0, 0), (.016, .0056, .30, 0), (.055, .0070, .96, -.0075), (.098, .0048, 1.0, 0), (.138, .0062, .90, .002)):
        A, B = Vector(j.point(jz(-.032), v, -.012)), Vector(h.point(uz(.036 - .80 * v * v), v, -.0130))
        B = A + (B - A) * top + Vector((0, bend, 0))
        l = (B - A).length
        r.add(bracket([(-w, 0, .001), (w, 0, .001), (w * .96, l * .45, .001), (w * .52, l, .001), (-w * .40, l * (.93 if top > .5 else .80), .001), (-w * .94, l * .45, .001)], .0105, .0018), 'steel' if top > .5 else 'torn', b, xf=look(A, B - A, Vector((-A.y + o.y, A.x - o.x + .06, 0))) @ Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1))))


HORN = [(-.022, .050, .160), (-.044, .098, .186), (-.070, .144, .240), (-.074, .172, .318), (-.038, .174, .400), (.030, .154, .464), (.112, .124, .496)]


def horns(r, S):
    b, F = 'head', Matrix.Translation(S.head('head'))
    w = [(0, .036), (.09, .056), (.15, .058), (.40, .046), (.70, .030), (1, .003)]
    bar, _ = twistbar([Vector((x, -y, z)) for x, y, z in HORN], w, .85, n=26)
    r.add(bar, 'blade', b, xf=F)
    bar, face = twistbar([Vector(p) for p in HORN], w, .85, stop=.27, broken=5, n=26)
    r.add(bar, 'blade', b, xf=F)
    r.add(face, 'torn', b, xf=F)
    # sockets: bolted collars; the left one was drawn tight again after the break
    for s in (1, -1):
        p, d = Vector((-.028, .066 * s, .166)), Vector((-.020, .046 * s, .030)).normalized()
        r.add(lathe([(.026, -.060), (.047, -.060, .004), (.046, -.012, .005), (.040, .002, .004), (.026, .002)], 56), 'iron', b, xf=F @ look(p, d))
        with coarse(36, .8):
            r.add(P.around(P.bolt(.009, 'hex'), 6, .0400, 20), None, b, xf=F @ look(p - d * .006, d))
