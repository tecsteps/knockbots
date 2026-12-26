"""RONIN's leg: flared thigh plates, ridged greave, split-toe boot (left side; the kit mirrors). Limb frames: Z down, X front, +Y medial."""
from lac import *


def thigh(r, S):
    b, F, L, hj = 'thigh_L', S.frame('thigh_L'), S.length('thigh_L'), S.head('thigh_L')
    r.add(ball(.046), 'steel', b, xf=M(hj))
    # core: cast beam with visible sides
    t, tz = column([(L * q, dict(front=f, back=k, left=m, right=l, nf=2.6, nb=2.6)) for q, f, k, m, l in ((.06, .050, .052, .046, .050), (.18, .062, .058, .054, .058), (.40, .063, .056, .054, .058), (.65, .054, .046, .048, .050), (.92, .044, .037, .040, .042))], F)
    r.lofts['t'] = t
    U = lambda q: tz(L * q)
    r.add(body(t, 0, 1, .006), 'frame', b)
    for i in range(6):
        if Q.radial >= 1:
            r.add(plate(t, rect(U(.22 + .095 * i), U(.22 + .095 * i + .060), .19, .33, .004, .003), .006, -.001, .002), 'cast', b)
    r.add(plate(t, rect(U(.20), U(.80), .40, .60, .008, .010), .007, .000, .002, recess=(.012, .003)), 'iron', b)
    # the drive: a train of three brass wheels on the inner side of the beam, which the fight camera sees on the leading leg; outside a rod runs down to the knee
    for i in range(6):
        if Q.radial >= 1:
            r.add(plate(t, rect(U(.22 + .095 * i), U(.22 + .095 * i + .060), -.335, -.185, .004, .003), .005, -.001, .002), 'cast', b)
    for q, rr, n_, a_ in ((.375, .0255, 12, 0), (.505, .0330, 16, 11), (.640, .0275, 13, 4)):
        r.add(gear(rr, n_), None, b, xf=t.frame(U(q), .255, .0030) @ M(rot=(0, 0, a_)))
    p0, p1 = t.point(U(.640), -.215, .0190), t.point(U(.900), -.250, .0230)
    r.add(pipe([p0, tuple((np.array(p0) + np.array(p1)) / 2), p1], .0050, 'chrome', 6), None, b)
    r.add(pipe([tuple(np.array(p0) * .55 + np.array(p1) * .45), tuple(np.array(p0) * .25 + np.array(p1) * .75), tuple(np.array(p0) * .08 + np.array(p1) * .92)], .0085, 'dark', 6), None, b)
    # apron: three lames, the lower one flares over the knee; each stands under the next higher one
    Z = ((.36, .70, .080, .073, .003), (.63, .955, .082, .077, -.003))
    for i, (a, e, f, l, h) in enumerate(Z):
        k = .010 + .004 * i
        g, gz = column([(L * a, dict(front=f - .008, back=.066, left=.050, right=l - .006, nf=1.95, nb=2.2)), (L * (a + .09), dict(front=f - .001, back=.068, left=.054, right=l, nf=1.95, nb=2.2)), (L * (a * .35 + e * .65), dict(front=f - .002, back=.068, left=.054, right=l, nf=1.95, nb=2.2)), (L * e, dict(front=f + k, back=.070, left=.056, right=l + k, nf=1.95, nb=2.2))], F, pad=.006)
        lo, hi_ = -.170 + .010 * i, .125                       # in front only, tied on: the outer side of the thigh is open and shows the drive
        o = line([(0, lo + .02), (.0, -.03), (0, hi_ - .02)], [(0, hi_ - .02), (.5, hi_), (.97, hi_ + .010)], [(.97, hi_ + .010), (1, .02), (1, -.08), (.97, lo)], [(.97, lo), (.5, lo), (0, lo + .02)], r=.010)
        r.add(lame(g, o, lift=h, thickness=.0062), 'armor2', b)
        if i:
            r.add(lacing(g, [(.18, v) for v in (-.115, .0, .085)], L=.040, h=.0212, drop=.0178), None, b)
        r.lofts['h%d' % i] = g
    r.add(lame(t, line([(U(.15), -.150), (U(.13), 0), (U(.15), .150)], [(U(.15), .150), (U(.40), .130)], [(U(.40), .130), (U(.42), 0), (U(.40), -.150)], [(U(.40), -.150), (U(.15), -.150)], r=.010), lift=.003, thickness=.0060), 'armor2', b)          # root plate of the thigh, behind the skirt
    r.add(plate(t, rect(U(.16), U(.40), .66, .80, .008, .008), .007, .000, .002, recess=(.010, .0026)), 'iron', b)
    for q in (.52, .78):                                              # brackets between the beam and the apron
        r.add(P.standoffs(t, [(U(q), -.11), (U(q), .03)], .020, .012), None, b)
    r.add(P.actuator(S, 'knee', .0125, .44), None)
    r.add(P.lug(S.acts['knee'][0], F @ Vector((-.025, 0, L * .36)), .014, .012), None, b)
    # knee: drum between two cheeks
    G, e = S.frame('shin_L'), 'shin_L'
    r.add(pivot(.046, .100, b, e), xf=G @ J)
    for q in (J, JM):
        r.add(bracket([(-.024, -.115, .008), (.024, -.115, .008), (.032, -.010, .012), (.022, .024, .012), (-.022, .024, .012), (-.032, -.010, .012)], .0095, .0026), 'steel', b, xf=G @ q @ M((0, 0, .044)))
    # the wheel on the knee turns with the shin, the pinion stays on the thigh
    for s in (1, -1):
        r.add(gear(.0360, 16), None, e, xf=G @ look(Vector((0, s * .0580, 0)), (0, s, 0)))
        r.add(gear(.0175, 8, .0066, 'steel', 0), None, b, xf=G @ look(Vector((-.012, s * .0582, -.0515)), (0, s, 0)) @ M(rot=(0, 0, 9)))
    # knee cap: one ridged plate, its lower edge stands off like a visor
    kc = 'kneecap_L'
    k, kz = column([(-.074, dict(front=.030, back=.02, left=.040, nf=1.7, x=.026)), (-.040, dict(front=.041, back=.02, left=.056, nf=1.7, x=.028)), (.005, dict(front=.046, back=.02, left=.061, nf=1.7, x=.029)), (.050, dict(front=.045, back=.02, left=.058, nf=1.7, x=.030)), (.088, dict(front=.040, back=.02, left=.046, nf=1.7, x=.036))], G)
    r.add(lame(k, line([(kz(-.066), -.13), (kz(-.072), 0), (kz(-.066), .13)], [(kz(-.066), .13), (kz(-.02), .215), (kz(.040), .205), (kz(.074), .12)], [(kz(.074), .12), (kz(.086), 0), (kz(.074), -.12)], [(kz(.074), -.12), (kz(.040), -.205), (kz(-.02), -.215), (kz(-.066), -.13)], r=.006), lift=.002, thickness=.0066), 'armor_leg', kc)
    r.add(studs(k, [(kz(-.006), .135), (kz(-.006), -.135)], .013, .0092), None, kc)
    r.add(bracket([(-.004, -.024, .006), (.050, -.016, .006), (.050, .016, .006), (-.004, .024, .006)], .010, .0015), 'steel', kc, xf=G @ Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1))))


def shin(r, S):
    b, F, L, m = 'shin_L', S.frame('shin_L'), S.length('shin_L'), 'shin_L'
    i, iz = column([(L * q, dict(front=f, back=k, left=w, nf=2.6, nb=2.6)) for q, f, k, w in ((.10, .034, .036, .036), (.25, .034, .034, .034), (.55, .028, .028, .029), (.95, .026, .026, .029))], F)
    r.lofts['i'] = i
    r.add(body(i, 0, 1, .004), 'frame', b)
    r.add(P.actuator(S, 'ankle', .0110, .42), None)
    r.add(P.lug(S.acts['ankle'][0], F @ Vector((-.020, 0, L * .50)), .012, .010), None, b)
    r.add(P.lug(S.acts['knee'][1], F @ Vector((-.026, 0, L * .27)), .014, .012), None, b)
    # greave: three splints joined to one shell with a hard ridge; top edge flared over the knee
    s, sz = column([(L * q, dict(front=f, back=k, left=md, right=l, nf=1.62, nb=2.1)) for q, f, k, md, l in ((.13, .080, .050, .057, .062), (.20, .070, .058, .057, .062), (.33, .071, .064, .057, .062), (.52, .064, .056, .051, .055), (.74, .053, .044, .043, .046), (.90, .050, .038, .041, .044), (.975, .055, .038, .044, .048))], F)
    r.lofts['s'], U = s, (lambda q: sz(L * q))
    o = line([(U(.21), -.300), (U(.175), -.17), (U(.14), 0), (U(.175), .17), (U(.21), .300)], [(U(.21), .300), (U(.52), .312), (U(.90), .290)], [(U(.90), .290), (U(.945), .16), (U(.965), 0), (U(.945), -.16), (U(.90), -.290)], [(U(.90), -.290), (U(.52), -.312), (U(.21), -.300)], r=.010)
    r.add(lame(s, o, lift=.002, thickness=.0068), 'armor_leg', b, m)
    # two leather straps with plates behind, open calf with the ram
    for q in (.36, .72):
        r.add(plate(s, rect(U(q), U(q + .055), .27, .73, .002), .0038, -.0015, .001), 'leather', b, m)
        r.add(latch(s, U(q + .0275), .345, .0030, 0, .030, .020), None, b, m)
    r.add(studs(s, [(U(.27), -.225), (U(.27), .225), (U(.85), -.215), (U(.85), .215)], .012, .0112), None, b, m)
    r.add(P.standoffs(s, [(U(.30), -.20), (U(.30), .20), (U(.80), -.20), (U(.80), .20)], .026, .010), None, b, m)
    r.add(band(.034, .038, L * .955, L * .985, .012, F), 'gold', b, m)


def foot(r, S):
    a, t = S.head('foot_L'), S.head('toe_L')
    b, tb, y = 'foot_L', 'toe_L', a.y
    # ankle
    r.add(lathe([(0, -.030), (.028, -.032, .003), (.032, -.020, .004), (.032, .020, .004), (.028, .032, .003), (0, .030)], 48), 'dark', b, xf=M(a, (90, 0, 0)))
    for s in (1, -1):
        r.add(bracket([(-.020, -.016, .010), (.020, -.016, .010), (.025, .002, .012), (.022, .078, .006), (-.022, .078, .006), (-.027, .002, .012)], .0110, .0022), 'steel', 'shin_L', xf=Matrix(((1, 0, 0, a.x), (0, 0, 1, a.y + s * .0390), (0, 1, 0, a.z), (0, 0, 0, 1))))
        r.add(lathe([(0, 0), (.0175, 0, .0008), (.0175, .0070, .0016), (0, .0070)], 40), 'gold', 'shin_L', xf=look(a + Vector((0, s * .0440, 0)), (0, s, 0)))
    # boot: low vamp with a ridge, heel block, thick sole
    k = spine([(-.075, y, .044), (-.030, y, .058), (.030, y + .002, .060), (.085, y + .006, .046), (.142, y + .011, .036)],
              [(0, ring(0, .024, .030, .034, nf=2.3)), (.22, ring(0, .036, .040, .044, nf=2.1)), (.50, ring(0, .036, .044, .049, nf=1.9)), (.76, ring(0, .026, .030, .054, nf=1.9)), (1, ring(0, .020, .020, .056, nf=2.0))], up=(0, 0, 1))
    r.lofts['k'] = k
    r.add(body(k, 0, 1, .006), 'dark', b)
    # vamp lames, scale over scale towards the ankle
    for i, (u0, u1, h) in enumerate(((.76, .995, .002), (.58, .80, .0055), (.40, .62, .0090))):
        w = .270 - .010 * i
        r.add(lame(k, line([(u0, -w), (u0 - .010, 0), (u0, w)], [(u0, w), (u1 - .02, w)], [(u1 - .02, w), (u1, 0), (u1 - .02, -w)], [(u1 - .02, -w), (u0, -w)], r=.006), lift=h, thickness=.0050, groove=(.0048, .0020, .0012)), 'armor2' if i else 'armor_out', b)
    # heel counter
    h, hz = column([(.018, dict(front=.03, back=.050, left=.046, nb=2.4, x=-.052, y=y)), (.050, dict(front=.03, back=.047, left=.045, nb=2.4, x=-.052, y=y)), (.092, dict(front=.03, back=.038, left=.040, nb=2.4, x=-.044, y=y))])
    r.add(lame(h, line([(.0, .285), (.0, .5), (.0, .715)], [(0, .715), (.70, .690)], [(.70, .690), (1, .56), (1, .5), (1, .44), (.70, .310)], [(.70, .310), (0, .285)], r=.007), lift=.001, thickness=.0058), 'armor_leg', b)
    r.add(P.lug(S.acts['ankle'][1], Vector((-.040, y, .070)), .011, .010), None, b)
    # sole: heel and ball, with a step between
    q = [(-.106, .037), (-.062, .050), (.030, .049), (.090, .055), (.138, .063)], [(.138, -.047), (.090, -.047), (.030, -.047), (-.062, -.049), (-.106, -.037)]
    r.add(_pad(*[[(x * .985 - .001, v * .95) for x, v in e] for e in q], 0, .0155, y), 'rubber', b)      # tread, set back
    r.add(_pad(*q, .0135, .0145, y), 'dark', b)                             # welt: the edge one sees
    for i in range(6 if Q.radial >= 1 else 0):
        x = -.082 + .036 * i
        r.add(prism([(x, y - .049), (x + .010, y - .049), (x + .010, y + .051), (x, y + .051)], .008, .001), 'black', b, xf=M((0, 0, .004)))
    # split toe: big toe inside, the others in one block
    x0, x1 = t.x + .006, t.x + .006 + S.p['toe_len'] * .92
    for ya, yb, e in ((.0075, .058, -.004), (-.050, .0015, -.014)):
        c, w = y + .012 * .9 + (ya + yb) / 2 - .003, (yb - ya) / 2
        q = spine([(x0 - .012, c, .026), (x0 + .030, c, .026), (x1 + e - .012, c, .0215), (x1 + e, c, .019)],
                  [(0, ring(0, .024, .018, w, nf=2.3, nb=3)), (.35, ring(0, .023, .018, w, nf=2.3, nb=3)), (.86, ring(0, .017, .014, w * .92, nf=2.3, nb=3)), (1, ring(0, .009, .009, w * .66, nf=2.2, nb=2.6))], up=(0, 0, 1))
        r.add(body(q, 0, 1, .004), 'dark', tb)
        r.add(lame(q, line([(.10, -.235), (.08, 0), (.10, .235)], [(.10, .235), (.80, .225)], [(.80, .225), (.93, 0), (.80, -.225)], [(.80, -.225), (.10, -.235)], r=.006), lift=.001, thickness=.0046, groove=(.0044, .0020, .0012)), 'armor2', tb)
        r.add(_pad([(x0 - .006, w - .002), (x1 + e - .014, w - .004), (x1 + e - .002, w * .55)], [(x1 + e - .002, -w * .55), (x1 + e - .014, -w + .004), (x0 - .006, -w + .002)], 0, .0185, c), 'rubber', tb)
    r.add(lathe([(0, -.050), (.0100, -.050, .001), (.0100, .050, .001), (0, .050)], 24), 'steel', b, xf=M((t.x, y + .010, .026), (90, 0, 0)))


def _pad(a, c, z, h, y):
    q = np.array([(p[0], p[1] + y) for p in c + a])
    s = (q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]).sum()
    return prism(q if s > 0 else q[::-1], h, .002).xf(M((0, 0, z)))


def legs(r, S):
    thigh(r, S), shin(r, S), foot(r, S)
