"""ONYX's legs: heavy bowed thigh sheets, a knee ram, greaves with a ground ridge, three-clawed feet (left side; the kit mirrors)."""
from forge import *


def thigh(r, S):
    b, F, L, hj = 'thigh_L', S.frame('thigh_L'), S.length('thigh_L'), S.head('thigh_L')
    r.add(ball(.056), 'steel', b, xf=M(hj))
    t, tz = column([(L * q, dict(front=f, back=k, left=m, right=l, nf=2.7, nb=2.7)) for q, f, k, m, l in ((.05, .060, .064, .054, .058), (.20, .074, .072, .062, .066), (.45, .070, .064, .058, .062), (.72, .058, .050, .050, .052), (.92, .050, .042, .046, .047))], F)
    U = lambda e: [(tz(L * z), v) for z, v in e]
    r.add(body(t, 0, 1, .007), 'iron', b)
    r.add(plate(t, rect(tz(L * .22), tz(L * .80), .17, .32, .010, .010), .010, .000, .003, recess=(.014, .004)), 'cast', b)
    r.add(plate(t, rect(tz(L * .22), tz(L * .66), .42, .58, .010, .010), .009, .000, .003), 'cast', b)
    # one big bowed sheet over front and outside, its lower edge drawn to a point above the knee
    g, gz = column([(L * a, dict(front=f, back=.080, left=.062, right=l, hew=KEEL)) for a, f, l in ((.10, .092, .088), (.28, .106, .104), (.52, .102, .098), (.76, .090, .084), (.97, .090, .080))], F, pad=.006)
    G = lambda e: [((gz(L * z) - g.pad[0]) / (g.pad[1] - g.pad[0]), v) for z, v in e]
    r.lofts['h'] = g
    r.add(forged(g, line(G([(.150, -.150), (.115, -.040), (.170, .100)]), G([(.170, .100), (.50, .120), (.80, .095)]), G([(.80, .095), (.945, .010), (.860, -.130)]), G([(.860, -.130), (.50, -.170), (.150, -.150)]), r=.010), .0120, .002, .0052), 'armor', b)
    # the outer sheet overlaps it: crimson, straight cut, pulled over the hip
    r.add(forged(g, line(G([(.235, -.390), (.110, -.260), (.130, -.125)]), G([(.130, -.125), (.45, -.118), (.700, -.145)]), G([(.700, -.145), (.800, -.240), (.700, -.365)]), G([(.700, -.365), (.45, -.400), (.235, -.390)]), r=.010), .0120, .0140, .0050), 'armor2', b)
    r.add(plate(g, rect(gz(L * .400), gz(L * .610), -.090, .062, .006, .006), .0040, .0125, .0016, recess=(.010, .0022)), 'scale', b)      # lid over the grease nipple of the hip shaft
    r.add(P.bolts_on(g, [(gz(L * z), v) for z, v in ((.420, -.074), (.590, .046))], .011, 'socket', .0165), None, b)
    r.add(P.bolts_on(g, [(gz(L * z), v) for z, v in ((.26, -.300), (.24, -.185), (.62, -.300))], .016, 'rivet', .0260), None, b)
    r.add(P.standoffs(g, [(gz(L * z), v) for z, v in ((.32, -.24), (.32, 0), (.68, -.20), (.68, 0))], .034, .018), None, b)
    r.add(P.actuator(S, 'knee', .0185, .44), None)
    r.add(P.lug(S.acts['knee'][0], F @ Vector((-.034, 0, L * .34)), .021, .017), None, b)
    # knee: heavy drum between two forged cheeks
    G_, e = S.frame('shin_L'), 'shin_L'
    r.add(pivot(.058, .126, b, e), xf=G_ @ J)
    for q in (J, JM):
        r.add(bracket([(-.030, -.130, .010), (.030, -.130, .010), (.042, -.012, .014), (.028, .032, .014), (-.028, .032, .014), (-.042, -.012, .014)], .012, .003), 'iron', b, xf=G_ @ q @ M((0, 0, .054)))
    kc = 'kneecap_L'
    k, kz = column([(-.096, dict(front=.040, back=.02, left=.046, hew=KEEL, x=.030)), (-.050, dict(front=.054, back=.02, left=.068, hew=KEEL, x=.032)), (.005, dict(front=.060, back=.02, left=.074, hew=KEEL, x=.033)), (.060, dict(front=.056, back=.02, left=.066, hew=KEEL, x=.034)), (.100, dict(front=.048, back=.02, left=.050, hew=KEEL, x=.040))], G_)
    K = lambda e: [(kz(z), v) for z, v in e]
    r.add(forged(k, line(K([(-.070, -.14), (-.088, 0), (-.070, .14)]), K([(-.070, .14), (-.010, .215), (.050, .190)]), K([(.050, .190), (.094, 0)]), K([(.094, 0), (.050, -.190)]), K([(.050, -.190), (-.010, -.215), (-.070, -.14)]), r=.006), .0115, .003, .0048), 'armor_hard', kc)
    r.add(bracket([(-.004, -.030, .008), (.056, -.020, .008), (.056, .020, .008), (-.004, .030, .008)], .014, .002), 'steel', kc, xf=G_ @ Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1))))
    q = G_ @ Vector((.094, 0, -.030))                                        # short blade on the knee: the strike point
    D = G_.to_3x3()
    r.add(talon([q - D @ Vector((.012, 0, 0)), q + D @ Vector((.034, 0, -.030)), q + D @ Vector((.056, 0, -.084))], [(0, .060), (.5, .040), (1, .004)], [(0, .024), (.6, .015), (1, .003)], D @ Vector((1, 0, .4)), n=4), 'blade', kc)


def shin(r, S):
    b, F, L, m = 'shin_L', S.frame('shin_L'), S.length('shin_L'), 'shin_L'
    i, iz = column([(L * q, dict(front=f, back=k, left=w, nf=2.6, nb=2.6)) for q, f, k, w in ((.10, .046, .046, .046), (.28, .048, .046, .044), (.60, .040, .038, .038), (.96, .036, .036, .038))], F)
    r.add(body(i, 0, 1, .005), 'iron', b)
    r.add(plate(i, rect(iz(L * .26), iz(L * .82), .17, .33, .008, .008), .008, .000, .003, recess=(.010, .003)), 'cast', b)
    r.add(plate(i, rect(iz(L * .26), iz(L * .82), .67, .83, .008, .008), .008, .000, .003, recess=(.010, .003)), 'cast', b)
    r.add(P.actuator(S, 'ankle', .0165, .42), None)
    r.add(P.lug(S.acts['ankle'][0], F @ Vector((-.026, 0, L * .46)), .018, .015), None, b)
    r.add(P.lug(S.acts['knee'][1], F @ Vector((-.034, 0, L * .28)), .021, .017), None, b)
    s, sz = column([(L * q, dict(front=f * 1.05, back=k * 1.05, left=md * 1.14, right=l * 1.14, hew=KEEL)) for q, f, k, md, l in ((.10, .098, .060, .070, .078), (.22, .096, .074, .074, .084), (.42, .090, .074, .070, .080), (.66, .074, .058, .058, .064), (.88, .070, .050, .054, .058), (.985, .078, .050, .058, .064))], F)
    U = lambda e: [(sz(L * z), v) for z, v in e]
    r.lofts['s'] = s
    o = line(U([(.215, -.310), (.185, -.170), (.120, 0)]), U([(.120, 0), (.185, .170), (.215, .290)]), U([(.215, .290), (.52, .300), (.86, .270)]), U([(.86, .270), (.930, .15), (.970, 0)]), U([(.970, 0), (.930, -.15), (.86, -.290)]), U([(.86, -.290), (.52, -.325), (.215, -.310)]), r=.010)
    r.add(forged(s, o, .0125, .003, .0052), 'armor_leg', b, m)
    for q in (.36, .74):
        r.add(plate(s, rect(*(sz(L * (q + k)) for k in (0, .075)), .255, .745, .002), .0060, -.0025, .0015), 'scale', b, m)
    # lower half: a second sheet that overlaps the first, its upper edge drawn to a point
    r.add(forged(s, line(U([(.640, -.270), (.600, -.120), (.545, 0)]), U([(.545, 0), (.600, .120), (.640, .255)]), U([(.640, .255), (.80, .262), (.905, .245)]), U([(.905, .245), (.965, .12), (.995, 0)]), U([(.995, 0), (.965, -.12), (.905, -.262)]), U([(.905, -.262), (.80, -.280), (.640, -.270)]), r=.008), .0095, .0165, .0046), 'armor_leg', b, m)
    # two hammered clamps hold the greave, their rivets sit where the frame is
    for q in (.335,):
        for v0, v1 in ((-.268, -.022), (.022, .235)):                          # cut at the ridge
            r.add(plate(s, rect(sz(L * q), sz(L * (q + .058)), v0, v1, .003, .003), .0052, .0145, .0018), 'scale', b, m)
    r.add(P.bolts_on(s, U([(.363, .205), (.363, -.235)]), .015, 'rivet', .0215), None, b, m)
    r.add(P.bolts_on(s, U([(.700, .195), (.700, -.215), (.860, .190), (.860, -.205)]), .015, 'rivet', .0265), None, b, m)
    r.add(P.standoffs(s, U([(.32, -.20), (.32, .20), (.78, -.18), (.78, .18)]), .034, .015), None, b, m)
    # spur blade down the calf
    D = lambda x, y, z: F @ Vector((x, y, L * z))
    r.add(talon([D(-.050, -.044, .30), D(-.082, -.050, .46), D(-.120, -.052, .44)], [(0, .050), (.5, .042), (1, .004)], [(0, .020), (.6, .013), (1, .003)], F.to_3x3() @ Vector((0, 0, 1)), n=4), 'blade', b, m)


def toe(r, S, y0, y1, l, w, tb, b):
    """One forward claw: knuckle on the toe bone, forged cover, ground talon that ends on the floor."""
    t = S.head('toe_L')
    d = Vector((1, (y1 - y0) / .13, 0)).normalized()
    p = Vector((t.x + .004, y0, .036))
    g = spine([p - d * .020, p + d * .020 + Vector((0, 0, .004)), p + d * (l * .46), p + d * (l * .62) + Vector((0, 0, -.008))], [(0, ring(0, .024, .028, w * .92, nf=2.2, nb=3)), (.35, ring(0, .028, .030, w, nf=2.0, nb=3)), (.8, ring(0, .022, .024, w * .86, nf=2.0, nb=3)), (1, ring(0, .016, .018, w * .70, nf=2.0, nb=3))], up=(0, 0, 1))
    r.add(body(g, 0, 1, .004), 'dark', tb)
    r.add(forged(g, line([(.04, -.215), (.02, 0), (.04, .215)], [(.04, .215), (.72, .200)], [(.72, .200), (.90, 0)], [(.90, 0), (.72, -.200)], [(.72, -.200), (.04, -.215)], r=.005), .0085, .001, .0036), 'armor', tb)
    q = p + d * (l * .46)
    r.add(talon([q + Vector((0, 0, .002)), q + d * l * .26 + Vector((0, 0, .001)), q + d * l * .52 + Vector((0, 0, -.018)), q + d * l * .66 + Vector((0, 0, -.0335))], [(0, .040), (.4, .036), (.75, .020), (1, .004)], [(0, w * 1.30), (.5, w * .86), (1, .004)], (0, 0, -1), n=5), 'blade', tb)
    r.add(prism([((p + d * a).x, (p + d * a).y + s * w * .80) for a, s in ((-.016, -1), (l * .50, -.9), (l * .50, .9), (-.016, 1))], .0120, .002), 'rubber', tb)


def foot(r, S):
    a, t = S.head('foot_L'), S.head('toe_L')
    b, tb, y = 'foot_L', 'toe_L', a.y
    r.add(lathe([(0, -.040), (.042, -.047, .004), (.048, -.032, .005), (.048, .032, .005), (.042, .047, .004), (0, .045)], 48), 'dark', b, xf=M(a, (90, 0, 0)))
    for s in (1, -1):
        r.add(bracket([(-.026, -.020, .012), (.026, -.020, .012), (.032, .002, .014), (.028, .092, .008), (-.028, .092, .008), (-.034, .002, .014)], .0130, .003), 'iron', 'shin_L', xf=Matrix(((1, 0, 0, a.x), (0, 0, 1, a.y + s * .0555), (0, 1, 0, a.z), (0, 0, 0, 1))))
        r.add(lathe([(0, 0), (.0260, 0, .0008), (.0260, .0085, .002), (0, .0085)], 36), 'steel', 'shin_L', xf=look(a + Vector((0, s * .0615, 0)), (0, s, 0)))
    k = spine([(-.082, y, .046), (-.036, y, .062), (.036, y + .002, .066), (.100, y + .006, .052), (t.x, y + .011, .042)],
              [(0, ring(0, .032, .034, .050, nf=2.4)), (.22, ring(0, .046, .048, .062, nf=2.2)), (.50, ring(0, .048, .050, .068, nf=2.0)), (.76, ring(0, .034, .038, .074, nf=2.0)), (1, ring(0, .025, .026, .078, nf=2.2))], up=(0, 0, 1))
    r.add(body(k, 0, 1, .007), 'dark', b)
    # instep: two sheets, the upper one drawn to a ridge
    r.add(forged(k, line([(.60, -.250), (.58, 0), (.60, .250)], [(.60, .250), (.985, .235)], [(.985, .235), (1.0, 0), (.985, -.235)], [(.985, -.235), (.60, -.250)], r=.007), .0095, .002, .0042), 'armor_leg', b)
    r.add(forged(k, line([(.36, -.240), (.33, 0), (.36, .240)], [(.36, .240), (.64, .250)], [(.64, .250), (.72, 0)], [(.72, 0), (.64, -.250)], [(.64, -.250), (.36, -.240)], r=.007), .0095, .010, .0042), 'armor_leg', b)
    # heel: iron block with a claw that grips backwards
    h, hz = column([(.014, dict(front=.03, back=.054, left=.050, nb=2.4, x=-.056, y=y)), (.050, dict(front=.03, back=.052, left=.050, nb=2.4, x=-.056, y=y)), (.100, dict(front=.03, back=.042, left=.044, nb=2.4, x=-.048, y=y))])
    r.add(forged(h, line([(.0, .270), (.0, .5), (.0, .730)], [(0, .730), (.72, .700)], [(.72, .700), (1, .56), (1, .5), (1, .44), (.72, .300)], [(.72, .300), (0, .270)], r=.007), .0100, .001, .0042), 'armor_leg', b)
    r.add(talon([(-.096, y, .064), (-.140, y, .064), (-.176, y, .040), (-.192, y, .0030)], [(0, .046), (.4, .038), (.8, .020), (1, .004)], [(0, .040), (.5, .026), (1, .004)], (.3, 0, -1), n=5), 'blade', b)
    r.add(P.lug(S.acts['ankle'][1], Vector((-.050, y, .078)), .016, .013), None, b)
    # sole
    q = [(-.106, .044), (-.060, .058), (.036, .060), (.100, .068), (t.x - .004, .078)], [(t.x - .004, -.060), (.100, -.056), (.036, -.056), (-.060, -.056), (-.106, -.044)]
    r.add(_pad(*[[(x * .985 - .001, v * .95) for x, v in e] for e in q], 0, .0170, y), 'rubber', b)
    r.add(_pad(*q, .0150, .0160, y), 'iron', b)
    r.add(lathe([(0, -.074), (.0140, -.074, .002), (.0140, .074, .002), (0, .074)], 24), 'steel', b, xf=M((t.x, y + .010, .034), (90, 0, 0)))
    c = y + .011
    toe(r, S, c + .050, c + .066, .186, .0245, tb, b), toe(r, S, c, c - .002, .206, .0255, tb, b), toe(r, S, c - .050, c - .070, .180, .0235, tb, b)


def _pad(a, c, z, h, y):
    q = np.array([(p[0], p[1] + y) for p in c + a])
    s = (q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]).sum()
    return prism(q if s > 0 else q[::-1], h, .002).xf(M((0, 0, z)))


def legs(r, S):
    thigh(r, S), shin(r, S), foot(r, S)
