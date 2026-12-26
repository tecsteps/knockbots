"""ANUBIS's leg: long black thigh, gold knee and greave, three-toed paw (left side; the kit mirrors). Limb frames: Z down, X front, +Y medial."""
from temple import *


def thigh(r, S):
    b, F, L, hj = 'thigh_L', S.frame('thigh_L'), S.length('thigh_L'), S.head('thigh_L')
    r.add(ball(.044), 'warm', b, xf=M(hj))
    t, tz = column([(L * q, dict(front=f, back=k, left=m, right=l, nf=2.4, nb=2.4)) for q, f, k, m, l in ((.05, .046, .048, .042, .046), (.18, .058, .056, .050, .054), (.40, .060, .055, .050, .055), (.66, .050, .045, .044, .047), (.93, .040, .036, .037, .039))], F)
    r.lofts['t'] = t
    U = lambda q: tz(L * q)
    r.add(body(t, 0, 1, .006), 'frame', b)
    for i in range(5):                                                     # rungs of the beam on the inside
        with coarse(40, .7):
            g_ = plate(t, rect(U(.26 + .105 * i), U(.26 + .105 * i + .066), .19, .33, .004, .003), .006, -.001, .002)
        r.add(g_, 'cast', b)
    r.add(plate(t, rect(U(.22), U(.80), .40, .58, .008, .010), .007, .000, .002, recess=(.012, .003)), 'iron', b)
    # hip disc: the thigh's own bearing cover, a gold wheel seen from the side
    D = look(hj + Vector((0, .074, .004)), (0, 1, -.05), (1, 0, 0))
    r.add(lathe([(0, -.054), (.0480, -.054), (.0480, -.024), (.0560, -.022), (.0600, -.010, .004), (.0580, .0040, .003), (.0500, .0085, .002), (.0470, .0060, .001), (.0290, .0060, .001), (.0270, .0110, .002), (.0120, .0140, .003), (0, .0145)], 72), 'gold', b, xf=D)
    r.add(lathe([(.0295, .0058), (.0465, .0058), (.0465, .0070), (.0295, .0070)], 60), 'lapis2', b, xf=D)
    # cuisse: one long shell round the front and the outside, a second one behind it
    g, gz = column([(L * q, dict(front=f, back=k, left=m, right=l, nf=2.0, nb=2.2)) for q, f, k, m, l in ((.13, .080, .069, .056, .074), (.24, .089, .074, .060, .0825), (.40, .0895, .073, .060, .0825), (.60, .0795, .064, .055, .0725), (.78, .066, .055, .049, .060), (.92, .061, .050, .046, .055))], F)
    V = lambda q: gz(L * q)
    r.lofts['g_leg'] = g
    with fine(16, .07):
        o = line([(V(.270), -.256), (V(.215), -.200), (V(.165), -.050), (V(.185), .100)], [(V(.185), .100), (V(.50), .125), (V(.86), .105)], [(V(.86), .105), (V(.885), 0), (V(.875), -.17), (V(.84), -.256)], [(V(.84), -.256), (V(.55), -.262), (V(.270), -.256)], r=.010)
        r.add(lame(g, o, lift=.002, thickness=.0072), 'armor', b)
        if Q.radial >= 1:                                                   # three folded feathers let in as gold wire: the mark of the weighing house, only in the bake
            for i in range(4):
                a_, w_ = .300 + .075 * i, .070 - .006 * i
                r.add(seam(g, [(V(a_), -.035 - w_), (V(a_ + .050), -.035 - w_ * .62), (V(a_ + .072), -.035), (V(a_ + .050), -.035 + w_ * .62), (V(a_), -.035 + w_)], .0026, .0095, 40), 'gold', b)
            r.add(seam(g, [(V(.285), -.035), (V(.45), -.035), (V(.63), -.035)], .0018, .0094, 30), 'gold', b)
            r.add(pins(g, [(V(.235), -.150), (V(.225), .020), (V(.52), .090), (V(.80), -.215), (V(.80), .060)], d=.0085, h=.0096), None, b)
        o = line([(V(.30), .664), (V(.28), .55), (V(.31), .440)], [(V(.31), .440), (V(.55), .425), (V(.82), .440)], [(V(.82), .440), (V(.84), .55), (V(.82), .664)], [(V(.82), .664), (V(.55), .656), (V(.30), .664)], r=.009)
        r.add(lame(g, o, lift=-.002, thickness=.0062, rim=False), 'armor2', b)
    with fine(11, .045, points=6):
        # knee band: the lower end of the shell is a gold cuff with a flared lip
        c, cz = column([(L * q, dict(front=f, back=k, left=m, right=l, nf=2.0, nb=2.2)) for q, f, k, m, l in ((.78, .068, .056, .050, .062), (.86, .066, .054, .049, .060), (.925, .073, .058, .053, .067))], F, pad=.004)
        r.add(lame(c, line([(0, -.330), (-.0, -.10), (0, .125)], [(0, .125), (1, .125)], [(1, .125), (1.0, -.10), (1, -.330)], [(1, -.330), (0, -.330)], r=.006), lift=.0100, thickness=.0062, rim=False), 'golden', b)
    # the slot down the outside of the thigh: ram and strut, two gold clamps tie the shells over it
    r.add(slotram(t, U(.20), U(.86), -.298, .0085, .0110, .0088, F.to_3x3() @ Vector((-.28, -1, 0))), None, b)
    for q in (.300, .790):
        r.add(lame(g, rect(V(q), V(q + .044), -.362, -.234, .004), lift=.0092, thickness=.0046, rim=False), 'golden', b)
    # hip shield: hangs from the bearing cover, stands off the thigh and swings with it
    h, hz = column([(L * q, dict(front=.072, back=.072, left=.05, right=l, nf=2.0, nb=2.0)) for q, l in ((-.02, .092), (.08, .101), (.20, .112), (.34, .125))], F)
    W = lambda q: hz(L * q)
    with fine(16, .07):
        r.add(lame(h, line([(W(.020), -.345), (W(.050), -.300), (W(.066), -.25), (W(.050), -.200), (W(.020), -.155)], [(W(.020), -.155), (W(.12), -.125), (W(.225), -.128)], [(W(.225), -.128), (W(.285), -.185), (W(.325), -.25), (W(.285), -.315), (W(.225), -.372)], [(W(.225), -.372), (W(.12), -.375), (W(.020), -.345)], r=.006), lift=.0, thickness=.0072, back='full', groove=(.0082, .0026, .0010)), 'armor', b)
        r.add(lame(h, line([(W(.120), -.290), (W(.108), -.25), (W(.120), -.210)], [(W(.120), -.210), (W(.225), -.196)], [(W(.225), -.196), (W(.268), -.25), (W(.225), -.304)], [(W(.225), -.304), (W(.120), -.290)], r=.004), lift=.0064, thickness=.0034, bevel=.0010, groove=(.0044, .0020, .0008)), 'lapis', b)
    for q, v in ((.13, -.335), (.13, -.165)):
        p_, n_ = Vector(h.point(np.array(W(q)), np.array(v), np.array(.0))), Vector(h.normal(np.array(W(q)), np.array(v)))
        r.add(rod(p_ + n_ * .002, p_ - n_ * .046, .0062, 'steel'), None, b)
    r.add(hatch(g, (V(.40), V(.66), -.230, -.118), .0092), None, b)
    r.add(slits(g, V(.755), -.176, 3, pitch=.0085, w=.0034, l=.034, h=.0092), None, b)
    r.add(pins(g, [(V(.24), .060), (V(.30), -.215), (V(.76), .075)], d=.0068, h=.0092), None, b)
    for q in (.42, .70):
        r.add(P.standoffs(g, [(V(q), -.25), (V(q), -.02)], .020, .012), None, b)
    r.add(P.actuator(S, 'knee', .0125, .44), None)
    r.add(P.lug(S.acts['knee'][0], F @ Vector((-.025, 0, L * .36)), .014, .012), None, b)
    # knee: drum between two cheeks
    G, e = S.frame('shin_L'), 'shin_L'
    r.add(pivot(.043, .096, b, e), xf=G @ J)
    for q in (J, JM):
        r.add(bracket([(-.024, -.115, .008), (.024, -.115, .008), (.030, -.010, .012), (.020, .022, .012), (-.020, .022, .012), (-.030, -.010, .012)], .0095, .0026), 'warm', b, xf=G @ q @ M((0, 0, .042)))
    kc = 'kneecap_L'
    k, kz = column([(-.066, dict(front=.030, back=.02, left=.036, nf=1.9, x=.026)), (-.036, dict(front=.040, back=.02, left=.050, nf=1.8, x=.026)), (.005, dict(front=.045, back=.02, left=.054, nf=1.7, x=.026)), (.050, dict(front=.041, back=.02, left=.047, nf=1.7, x=.027)), (.090, dict(front=.030, back=.02, left=.030, nf=1.7, x=.030))], G)
    with fine(11, .045, points=4.4):
        r.add(lame(k, line([(kz(-.058), -.12), (kz(-.063), 0), (kz(-.058), .12)], [(kz(-.058), .12), (kz(-.015), .215), (kz(.040), .200), (kz(.078), .10)], [(kz(.078), .10), (kz(.088), 0), (kz(.078), -.10)], [(kz(.078), -.10), (kz(.040), -.200), (kz(-.015), -.215), (kz(-.058), -.12)], r=.006), lift=.002, thickness=.0072), 'golden', kc)
        r.add(lame(k, oval(kz(-.030), kz(.052), -.090, .090, 2.2, 36, pin=.55), lift=.0074, thickness=.0036, bevel=.0012, groove=(.0044, .0020, .0008)), 'lapis', kc)
    r.add(bracket([(-.004, -.024, .006), (.046, -.016, .006), (.046, .016, .006), (-.004, .024, .006)], .010, .0015), 'steel', kc, xf=G @ Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1))))


def shin(r, S):
    b, F, L, m = 'shin_L', S.frame('shin_L'), S.length('shin_L'), 'shin_L'
    i, iz = column([(L * q, dict(front=f, back=k, left=w, nf=2.6, nb=2.6)) for q, f, k, w in ((.10, .032, .034, .034), (.25, .032, .032, .032), (.55, .026, .026, .027), (.95, .024, .024, .027))], F)
    r.lofts['i'] = i
    r.add(body(i, 0, 1, .004), 'frame', b)
    r.add(P.actuator(S, 'ankle', .0110, .42), None)
    # under the greave: a damper with a bright rod, two struts, two lines. All of it stays when the armour is gone
    at = lambda x, y, q: F @ Vector((x, y, L * q))
    a_, b_ = at(.0500, 0, .20), at(.0335, 0, .86)
    d_ = (b_ - a_).normalized()
    m_ = a_.lerp(b_, .56)
    r.add(rod(a_, m_, .0120, 'cast'), None, b), r.add(rod(m_ - d_ * .006, m_ + d_ * .008, .0142, 'gold'), None, b), r.add(rod(m_, b_, .0062, 'chrome'), None, b)
    r.add(rod(a_.lerp(b_, .10), a_.lerp(b_, .14), .0136, 'gold'), None, b)
    for q, x in ((.20, .0500), (.86, .0335)):
        r.add(rod(at(.010, 0, q), at(x, 0, q), .0105, 'steel'), None, b), r.add(rod(at(x, -.016, q), at(x, .016, q), .0088, 'steel'), None, b)
    for s_ in (1, -1):
        r.add(flatbar(at(.012, s_ * .0415, .165), at(.008, s_ * .0330, .90), .0190, .0052, F.to_3x3() @ Vector((.25, s_, 0)), 'warm'), None, b)
        for q, w_ in ((.24, .0410), (.83, .0338)):
            r.add(rod(at(.011, 0, q), at(.011, s_ * (w_ + .0045), q), .0062, 'gold'), None, b)
        with coarse(30.0):
            r.add(P.cable([at(.018, s_ * .024, .13), at(.040, s_ * .0255, .24), at(.041, s_ * .0235, .46), at(.031, s_ * .0225, .70), at(.020, s_ * .0200, .89)], .0044, 'braided' if s_ > 0 else 'rubber'), None, b)
    r.add(P.lug(S.acts['ankle'][0], F @ Vector((-.020, 0, L * .50)), .012, .010), None, b)
    r.add(P.lug(S.acts['knee'][1], F @ Vector((-.026, 0, L * .27)), .014, .012), None, b)
    # greave: a gold pylon with a flared cornice under the knee
    s, sz = column([(L * q, dict(front=f, back=k, left=md, right=l, nf=1.80, nb=2.1)) for q, f, k, md, l in ((.115, .089, .056, .061, .075), (.165, .078, .056, .058, .067), (.24, .073, .062, .058, .066), (.38, .071, .066, .058, .066), (.56, .060, .054, .050, .054), (.76, .050, .042, .042, .045), (.90, .047, .037, .040, .042), (.975, .051, .037, .042, .045))], F)
    r.lofts['s'], U = s, (lambda q: sz(L * q))
    r.lofts['sU'] = U
    with fine(13, .05):
        o = line([(U(.175), -.270), (U(.140), -.15), (U(.118), 0), (U(.140), .15), (U(.175), .270)], [(U(.175), .270), (U(.52), .262), (U(.90), .250)], [(U(.90), .250), (U(.945), .14), (U(.965), 0), (U(.945), -.14), (U(.90), -.250)], [(U(.90), -.250), (U(.52), -.262), (U(.175), -.270)], r=.010)
        r.add(lame(s, o, lift=.002, thickness=.0076), 'golden', b, m)
        o = line([(U(.290), -.085), (U(.262), 0), (U(.290), .085)], [(U(.290), .085), (U(.55), .080), (U(.80), .060)], [(U(.80), .060), (U(.835), 0), (U(.80), -.060)], [(U(.80), -.060), (U(.55), -.080), (U(.290), -.085)], r=.007)
        r.add(lame(s, o, lift=.0082, thickness=.0036, bevel=.0012, groove=(.0050, .0022, .0008)), 'lapis', b, m)
        r.add(pins(s, [(U(.215), -.185), (U(.215), .185), (U(.885), -.175), (U(.885), .175)], d=.0068, h=.0096), None, b, m)
        # calf: black shell behind the greave
        o = line([(U(.25), .305), (U(.20), .40), (U(.20), .60), (U(.25), .695)], [(U(.25), .695), (U(.50), .710), (U(.70), .690)], [(U(.70), .690), (U(.74), .60), (U(.74), .40), (U(.70), .310)], [(U(.70), .310), (U(.50), .290), (U(.25), .305)], r=.010)
        r.add(lame(s, o, lift=.002, thickness=.0066), 'armor', b, m)
    r.add(plate(s, rect(U(.24), U(.70), .262, .318, .003), .0038, -.0030, .001), 'iron', b, m, mirror=True)
    r.add(plate(s, rect(U(.24), U(.70), .682, .738, .003), .0038, -.0030, .001), 'iron', b, m, mirror=True)
    r.add(P.standoffs(s, [(U(.30), -.20), (U(.30), .20), (U(.78), -.18), (U(.78), .18), (U(.36), .5), (U(.62), .5)], .026, .010), None, b, m)
    r.add(ovalband(.0360, .0385, [(-.012, L * .940), (.0040, L * .940, .002), (.0056, L * .957, .003), (.0040, L * .974, .002), (-.012, L * .974)], F), 'gold', b, m)


def foot(r, S):
    a, t = S.head('foot_L'), S.head('toe_L')
    b, tb, y = 'foot_L', 'toe_L', a.y
    r.add(lathe([(0, -.030), (.027, -.032, .003), (.031, -.020, .004), (.031, .020, .004), (.027, .032, .003), (0, .030)], 48), 'dark', b, xf=M(a, (90, 0, 0)))
    for s in (1, -1):
        r.add(bracket([(-.020, -.016, .010), (.020, -.016, .010), (.025, .002, .012), (.022, .078, .006), (-.022, .078, .006), (-.027, .002, .012)], .0110, .0022), 'warm', 'shin_L', xf=Matrix(((1, 0, 0, a.x), (0, 0, 1, a.y + s * .0390), (0, 1, 0, a.z), (0, 0, 0, 1))))
        r.add(lathe([(0, 0), (.0195, 0, .0008), (.0195, .0070, .0016), (.0130, .0070, .001), (.0120, .0050), (0, .0050)], 40), 'gold', 'shin_L', xf=look(a + Vector((0, s * .0440, 0)), (0, s, 0)))
    # paw: a long arched instep, heel block, thick sole
    k = spine([(-.078, y, .046), (-.030, y, .062), (.030, y + .002, .064), (.088, y + .006, .048), (.144, y + .011, .036)],
              [(0, ring(0, .024, .030, .032, nf=2.2)), (.22, ring(0, .036, .040, .042, nf=2.0)), (.50, ring(0, .037, .044, .047, nf=1.9)), (.76, ring(0, .028, .030, .053, nf=1.9)), (1, ring(0, .021, .020, .057, nf=2.0))], up=(0, 0, 1))
    r.add(body(k, 0, 1, .006), 'dark', b)
    # instep: two scales, the upper one with a gold tongue
    w = .265
    with fine(14, .04):
        r.add(lame(k, line([(.60, -w), (.585, 0), (.60, w)], [(.60, w), (.985, w - .010)], [(.985, w - .010), (1.0, 0), (.985, -w + .010)], [(.985, -w + .010), (.60, -w)], r=.007), lift=.0015, thickness=.0056), 'armor', b)
        r.add(lame(k, line([(.330, -w), (.315, 0), (.330, w)], [(.330, w), (.60, w), (.66, .120)], [(.66, .120), (.700, 0), (.66, -.120)], [(.66, -.120), (.60, -w), (.330, -w)], r=.007), lift=.0065, thickness=.0060), 'golden', b)
    h, hz = column([(.018, dict(front=.03, back=.050, left=.044, nb=2.3, x=-.052, y=y)), (.050, dict(front=.03, back=.047, left=.043, nb=2.3, x=-.052, y=y)), (.094, dict(front=.03, back=.038, left=.038, nb=2.3, x=-.044, y=y))])
    r.add(lame(h, line([(.0, .285), (.0, .5), (.0, .715)], [(0, .715), (.70, .690)], [(.70, .690), (1, .56), (1, .5), (1, .44), (.70, .310)], [(.70, .310), (0, .285)], r=.007), lift=.001, thickness=.0062), 'golden', b)
    r.add(P.lug(S.acts['ankle'][1], Vector((-.040, y, .070)), .011, .010), None, b)
    q = [(-.106, .035), (-.062, .048), (.030, .047), (.090, .054), (.138, .063)], [(.138, -.047), (.090, -.046), (.030, -.045), (-.062, -.047), (-.106, -.035)]
    # sole: a bronze pan, on it a heel pad, a ball pad and an edge of rubber with cut tread; the arch between them stays clear of the floor
    r.add(_pad(*[[(x * .985 - .001, v * .95) for x, v in e] for e in q], .0080, .0075, y), 'dark', b)
    pads = (([(-.099, .030), (-.062, .041), (-.036, .040)], [(-.036, -.039), (-.062, -.041), (-.099, -.030)], (-.092, -.044, 4)),
            ([(.034, .040), (.090, .046), (.131, .055)], [(.131, -.041), (.090, -.040), (.034, -.038)], (.040, .125, 7)))
    for a_, c_, (x0, x1, k) in pads:
        r.add(_pad(a_, c_, .0032, .0060, y), 'rubber', b)
        w0 = lambda x: (float(np.interp(x, [p[0] for p in a_], [p[1] for p in a_])), float(np.interp(x, [p[0] for p in c_[::-1]], [p[1] for p in c_[::-1]])))
        for i in range(k):                                                   # bars of the tread, set in a V towards the toes
            x, h_ = x0 + (x1 - x0) * (i + .5) / k, (x1 - x0) / k * .31
            for s_ in (1, -1):
                e_ = w0(x)[0 if s_ > 0 else 1] - s_ * .004
                P4 = [(x - h_ + .006, y + s_ * .004), (x + h_ + .006, y + s_ * .004), (x + h_ - .004, y + e_), (x - h_ - .004, y + e_)]
                r.add(block(P4 if s_ > 0 else P4[::-1], .0050), 'rubber', b)
    r.add(_pad(*q, .0135, .0145, y), 'warm', b)
    # three toes, each with a gold claw cap that takes the wear
    x0 = t.x + .006
    x1 = x0 + S.p['toe_len'] * .92
    for ya, yb, e, z in ((.0235, .0600, -.010, 0), (-.0160, .0205, .004, .002), (-.0530, -.0190, -.012, 0)):
        c, w = y + .012 * .9 + (ya + yb) / 2 - .003, (yb - ya) / 2
        q = spine([(x0 - .012, c, .027 + z), (x0 + .034, c, .031 + z), (x1 + e - .020, c, .024), (x1 + e + .004, c, .015)],
                  [(0, ring(0, .024, .020, w, nf=2.2, nb=3)), (.40, ring(0, .024, .022, w, nf=2.1, nb=3)), (.80, ring(0, .018, .016, w * .92, nf=2.1, nb=3)), (1, ring(0, .006, .006, w * .50, nf=2.0, nb=2.6))], up=(0, 0, 1))
        with coarse(30, .85):
            r.add(body(q, 0, 1, .004), 'dark', tb)
            r.add(lame(q, line([(.08, -.240), (.06, 0), (.08, .240)], [(.08, .240), (.44, .245)], [(.44, .245), (.50, 0), (.44, -.245)], [(.44, -.245), (.08, -.240)], r=.005), lift=.0005, thickness=.0044, groove=(.0044, .0020, .0008)), 'armor', tb)
            r.add(sleeve(q, .52, .985, .0046, .0006, .0018), 'golden', tb)
            r.add(ball(1.0, 32), 'golden', tb, xf=M((x1 + e + .0005, c, .0152)) @ Matrix.Diagonal((.0110, w * .50 + .0036, .0094, 1)))      # closed claw
            r.add(_pad([(x0 - .006, w - .002), (x1 + e - .030, w - .004), (x1 + e - .010, w * .55)], [(x1 + e - .010, -w * .55), (x1 + e - .030, -w + .004), (x0 - .006, -w + .002)], .0035, .0135, c), 'rubber', tb)
            for i in range(3):
                x = x0 + .010 + .021 * i
                r.add(block([(x, c - w * .80), (x + .012, c - w * .80), (x + .012, c + w * .80), (x, c + w * .80)], .0050), 'rubber', tb)
    r.add(lathe([(0, -.050), (.0100, -.050, .001), (.0100, .050, .001), (0, .050)], 24), 'steel', b, xf=M((t.x, y + .010, .026), (90, 0, 0)))


def block(P4, h):
    """Tread bar: four-sided, stands on the floor, open above where it sits in the pad."""
    e = .0009 if Q.radial >= 1 else 0
    P4 = np.array(P4, float)
    c = P4.mean(0)
    k = 1 - e / np.linalg.norm(P4 - c, axis=1).mean() * 1.6
    rows = [(c + (P4 - c) * k, 0.0)] + ([(P4, e)] if e else []) + [(P4, h)]
    V = np.concatenate([np.c_[p, np.full(4, z)] for p, z in rows])
    F = [(i * 4 + j, i * 4 + (j + 1) % 4, i * 4 + 4 + (j + 1) % 4, i * 4 + 4 + j) for i in range(len(rows) - 1) for j in range(4)]
    return Geo(V, F + [(3, 2, 1, 0)])


def _pad(a, c, z, h, y):
    q = np.array([(p[0], p[1] + y) for p in c + a])
    s = (q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]).sum()
    return prism(q if s > 0 else q[::-1], h, .002).xf(M((0, 0, z)))


def legs(r, S):
    thigh(r, S), shin(r, S), foot(r, S)
