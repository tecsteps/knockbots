"""ANUBIS's shoulder, arm and hand (left side; the kit mirrors; the gravity coil sits in the right palm only)."""
import glow
from temple import *


def shoulder(r, S):
    sj, c, pb = S.head('upperarm_L'), 'clavicle_L', 'pauldron_L'
    F = S.frame('upperarm_L')
    r.add(sweep(curve([(-.010, .068, sj.z - .010), (-.006, .130, sj.z - .004), (0, sj.y - .038, sj.z)], 8), ngon(28 if Q.radial >= 1 else 12, .042), up=(0, 0, 1)), 'frame', c)
    with coarse(36, .8):
        r.add(P.drive(.054, .084, 6, 'cast', 'gold'), None, c, xf=M((0, sj.y - .042, sj.z), (-90, 0, 0)))
    r.add(P.actuator(S, 'shoulder', .0105, .42), None)
    # cap: a smooth dome that lies under the collar and ends in a wide gold band
    d, dz = column([(-.078, dict(front=.024, back=.024, left=.036, right=.012, nf=2.1)), (-.068, dict(front=.052, back=.052, left=.050, right=.038, nf=2.1)), (-.044, dict(front=.078, back=.078, left=.058, right=.068, nf=2.1)),
                    (-.004, dict(front=.095, back=.095, left=.064, right=.086, nf=2.2)), (.046, dict(front=.101, back=.101, left=.066, right=.094, nf=2.3)), (.092, dict(front=.101, back=.101, left=.066, right=.096, nf=2.3)), (.114, dict(front=.111, back=.111, left=.070, right=.107, nf=2.3))], F)
    r.lofts['d'] = d
    with fine(13, .04):
        o = line([(dz(-.072), .600), (dz(-.075), .750), (dz(-.072), .900)], [(dz(-.072), .900), (dz(-.036), .955), (dz(.046), .960)], [(dz(.046), .960), (dz(.046), .75), (dz(.046), .540)], [(dz(.046), .540), (dz(-.036), .545), (dz(-.072), .600)], r=.010)
        r.add(lame(d, o, lift=.007, thickness=.0066), 'armor', pb)
        o = line([(dz(.0485), .535), (dz(.0485), .75), (dz(.0485), .965)], [(dz(.0485), .965), (dz(.104), .955)], [(dz(.104), .955), (dz(.112), .85), (dz(.1135), .75), (dz(.112), .65), (dz(.104), .545)], [(dz(.104), .545), (dz(.0485), .535)], r=.008)
        r.add(lame(d, o, lift=.0015, thickness=.0066), 'golden', pb)
    if Q.radial >= 1:                                                       # feathers of the wing go on over the dome, let in as gold wire
        for i in range(5):
            v0 = .610 + .056 * i
            r.add(seam(d, [(dz(-.040), v0), (dz(.008), v0 + .006), (dz(.030), v0 + .028), (dz(.008), v0 + .050), (dz(-.040), v0 + .056)], .0024, .0139, 40), 'gold', pb)
    r.add(pins(d, [(dz(-.050), .690), (dz(-.050), .810), (dz(.010), .600), (dz(.010), .900)], d=.0068, h=.0136), None, pb)
    o = [(dz(.058), .575, .004), (dz(.058), .925, .004), (dz(.088), .925, .004), (dz(.088), .575, .004)]
    r.add(lame(d, o, lift=.0086, thickness=.0030, rim=False, bevel=.0008), 'lapis2', pb)
    r.add(plate(d, line([(dz(-.066), .620), (dz(-.070), .750), (dz(-.066), .880)], [(dz(-.066), .880), (dz(-.036), .940), (dz(.090), .945)], [(dz(.090), .945), (dz(.092), .75), (dz(.090), .555)], [(dz(.090), .555), (dz(-.036), .560), (dz(-.066), .620)], r=.008), .004, -.003, .001), 'dark', pb)
    r.add(plate(d, [(dz(-.030), .690, .006, .004), (dz(-.030), .810, .006, .004), (dz(.030), .810, .006, .004), (dz(.030), .690, .006, .004)], .016, -.018, .002), 'dark', pb)


def upperarm(r, S):
    b, F, L, sj = 'upperarm_L', S.frame('upperarm_L'), S.length('upperarm_L'), S.head('upperarm_L')
    r.add(ball(.048), 'warm', b, xf=M(sj))
    a, az = column([(L * t, dict(front=f, back=k, left=m, right=l, nf=2.1, nb=2.2)) for t, f, k, m, l in ((.10, .038, .038, .034, .036), (.24, .051, .048, .043, .048), (.42, .056, .051, .047, .052), (.62, .051, .046, .044, .048), (.82, .041, .037, .037, .039), (.93, .035, .033, .033, .034))], F)
    U = lambda t: az(L * t)
    core = inner(a, .017)
    r.add(body(core, 0, 1, .005), 'frame', b)
    # the shell is open along the outside: in the slot run the ram and the strut that carry the arm. A collar and the armlet tie both halves
    with fine(16, .07):
        r.add(lame(a, line([(U(.20), -.212), (U(.17), -.10), (U(.17), .0), (U(.20), .160)], [(U(.20), .160), (U(.50), .175), (U(.80), .160)], [(U(.80), .160), (U(.83), 0), (U(.83), -.10), (U(.80), -.212)], [(U(.80), -.212), (U(.50), -.205), (U(.20), -.212)], r=.009), lift=.000, thickness=.0066), 'armor', b)
        r.add(lame(a, line([(U(.23), -.375), (U(.21), -.340), (U(.22), -.305)], [(U(.22), -.305), (U(.50), -.312), (U(.79), -.305)], [(U(.79), -.305), (U(.80), -.340), (U(.78), -.375)], [(U(.78), -.375), (U(.50), -.392), (U(.23), -.375)], r=.006), lift=.000, thickness=.0066), 'armor', b)
        r.add(lame(a, rect(U(.150), U(.215), -.385, .175, .004), lift=.0050, thickness=.0050, rim=False), 'golden', b)
    f_ = F.to_3x3() @ Vector((-.05, -1, 0))
    r.add(slotram(core, U(.20), U(.80), -.258, .0068, .0070, .0072, f_), None, b)
    r.add(lame(a, rect(U(.24), U(.78), .195, .330, .008), lift=-.001, thickness=.0056, rim=False), 'warm', b)
    r.add(pins(a, [(U(.25), -.190), (U(.25), .100), (U(.49), -.185), (U(.49), .120)], d=.0060, h=.0066), None, b)
    # armlet: a gold ring with a lapis belly just below the biceps
    r.add(lame(a, rect(U(.555), U(.690), -.385, .185, .004), lift=.0066, thickness=.0052, rim=False), 'golden', b)
    r.add(lame(a, rect(U(.595), U(.650), -.365, .165, .003), lift=.0108, thickness=.0022, rim=False, bevel=.0008), 'lapis2', b)
    r.add(P.actuator(S, 'elbow', .0110, .42), None)
    r.add(P.lug(S.acts['elbow'][0], F @ Vector((-.030, 0, L * .30)), .012, .010), None, b)
    # elbow: bronze drum in a fork
    G, e = S.frame('forearm_L'), 'forearm_L'
    r.add(pivot(.036, .092, b, e), xf=G @ J)
    for q in (J, JM):
        r.add(bracket([(-.020, -.092, .008), (.020, -.092, .008), (.026, -.010, .012), (.018, .016, .012), (-.018, .016, .012), (-.026, -.010, .012)], .008, .002), 'warm', b, xf=G @ q @ M((0, 0, .040)))
    r.add(P.lug(S.acts['elbow'][1], G @ Vector((-.022, 0, S.length('forearm_L') * .22)), .012, .010), None, e)
    r.add(hose([F @ Vector((.028, .032, L * .62)), F @ Vector((.045, .038, L * .84)), G @ Vector((.049, .038, .020)), G @ Vector((.032, .034, .070))], .0058, (b, e), 'braided'))


def forearm(r, S):
    b, F, L = 'forearm_L', S.frame('forearm_L'), S.length('forearm_L')
    f, fz = column([(L * t, dict(front=a, back=k, left=m, right=l, nf=2.1, nb=2.1)) for t, a, k, m, l in ((.10, .038, .038, .034, .036), (.22, .049, .047, .044, .047), (.38, .053, .050, .047, .051), (.60, .047, .044, .042, .045), (.80, .039, .036, .035, .037), (.95, .034, .032, .032, .033))], F)
    r.add(body(inner(f, .004), 0, 1, .004), 'frame', b)
    # vambrace: a long gold pylon, wide at the elbow, with a flared lip; a lapis field on the outside
    g, gz = column([(L * t, dict(front=a, back=k, left=m, right=l, nf=1.9, nb=2.1)) for t, a, k, m, l in ((.05, .074, .058, .046, .081), (.12, .066, .054, .046, .072), (.24, .0625, .052, .047, .0665), (.42, .0585, .0495, .0460, .0610), (.62, .0510, .0440, .0415, .0520), (.82, .0415, .0375, .0365, .0420), (.955, .0390, .0360, .0355, .0395))], F)
    U = lambda t: gz(L * t)
    r.lofts['g'], r.lofts['gz'] = g, U
    with fine(13, .05):
        o = line([(U(.10), -.400), (U(.060), -.250), (U(.075), -.120), (U(.14), .050)], [(U(.14), .050), (U(.55), .065), (U(.94), .055)], [(U(.94), .055), (U(.945), -.18), (U(.94), -.410)], [(U(.94), -.410), (U(.55), -.420), (U(.10), -.400)], r=.009)
        r.add(lame(g, o, lift=.003, thickness=.0072), 'golden', b)
        r.add(lame(g, line([(U(.215), -.325), (U(.185), -.235), (U(.215), -.125)], [(U(.215), -.125), (U(.55), -.140), (U(.80), -.165)], [(U(.80), -.165), (U(.83), -.225), (U(.80), -.290)], [(U(.80), -.290), (U(.55), -.310), (U(.215), -.325)], r=.006), lift=.0088, thickness=.0036, bevel=.0012, groove=(.0046, .0020, .0008)), 'lapis', b)
    r.add(pins(g, [(U(.135), -.055), (U(.90), -.020), (U(.90), -.350), (U(.15), -.365)], d=.0060, h=.0102), None, b)
    r.add(plate(g, line([(U(.14), -.380), (U(.11), -.250), (U(.13), -.120), (U(.18), .030)], [(U(.18), .030), (U(.90), .035)], [(U(.90), .035), (U(.90), -.390)], [(U(.90), -.390), (U(.14), -.380)], r=.006), .0035, -.001, .001), 'dark', b)
    r.add(lame(f, line([(U(.22), .110), (U(.20), .20), (U(.22), .290)], [(U(.22), .290), (U(.90), .300)], [(U(.90), .300), (U(.90), .105)], [(U(.90), .105), (U(.22), .110)], r=.008), lift=.001, thickness=.0056), 'armor', b)
    r.add(plate(f, rect(U(.28), U(.88), .385, .500, .006, .006), .0060, .000, .0020), 'iron', b)
    # wrist: two gold rings with a dark one between them
    r.add(ovalband(.0365, .0358, [(-.012, L * .925), (.0040, L * .925, .002), (.0055, L * .940, .003), (.0040, L * .955, .002), (-.012, L * .955)], F), 'gold', b)
    t = 'forearm_twist_L'
    r.add(lathe([(0, L * .94), (.0290, L * .94), (.0290, L * .985, .003), (0, L * .985)], 40), 'steel', t, xf=F)
    r.add(P.bellows(F @ Vector((0, 0, L * .968)), F @ Vector((0, 0, L + .016)), (t, 'hand_L'), (.0265, .0280), 4, .10, (.0240, .0275)), module='arm_L')


def finger(L, r0, r1, bone, kind):
    """Phalanx along +Z, back towards -Y: a bronze drum at the joint, a slim shell; the last one wears a pointed gold cap."""
    g = Group()
    X = M(rot=(0, 90, 0))
    n = 40 if Q.radial >= 1 else 12
    g.add(geo.lathe([(0, -r0 * .90), (r0 * .84, -r0 * .90), (r0 * .95, -r0 * .76), (r0 * .95, r0 * .76), (r0 * .84, r0 * .90), (0, r0 * .90)] if Q.radial >= 1 else [(0, -r0 * .90), (r0 * .95, -r0 * .90), (r0 * .95, r0 * .90), (0, r0 * .90)], n, False), 'warm', xf=X)
    if Q.radial >= 1:
        for s in (1, -1):
            g.add(geo.lathe([(0, 0), (r0 * .34, 0), (r0 * .40, r0 * .10), (0, r0 * .14)], 24, False), 'gold', xf=X @ M((0, 0, r0 * .89 * s), (0 if s > 0 else 180, 0, 0)))
    tip = kind == 'tip'
    end = L * 1.34 if tip else L - r1 * .15
    if tip:
        c = Form([ring(r0 * .30, r0 * .70, r0 * .70, r0 * .64, nf=2.6, nb=2.6), ring(end * .30, r0 * .82, r0 * .82, r0 * .76, nf=2.4, nb=2.4), ring(end * .66, r1 * .66, r1 * .66, r1 * .60, nf=2.2, nb=2.2), ring(end * .92, r1 * .34, r1 * .34, r1 * .34, nf=2, nb=2, y=r1 * .10), ring(end, r1 * .12, r1 * .12, r1 * .12, nf=2, nb=2, y=r1 * .14)])
        g.add(body(c, 0, 1, r1 * .08), 'golden')
        return Group([(a, m, bone) for a, m, _ in g.items])
    c = Form([ring(r0 * .30, r0 * .70, r0 * .70, r0 * .62, nf=2.8, nb=2.8), ring(end * .40, r0 * .76, r0 * .76, r0 * .70, nf=2.8, nb=2.8), ring(end * .80, r1 * .74, r1 * .74, r1 * .68, nf=2.6, nb=2.6), ring(end, r1 * .58, r1 * .58, r1 * .54, nf=2.4, nb=2.4)])
    g.add(body(c, 0, 1, r1 * .12), 'dark')
    g.add(plate(c, [(.20, .58, r0 * .2, r0 * .2), (.20, .92, r0 * .2, r0 * .2), (.90, .91, r0 * .2, r0 * .3), (.90, .59, r0 * .2, r0 * .3)], r0 * .30, r0 * .04, r0 * .12), 'armor2')
    if Q.grooves:
        g.add(plate(c, oval(.16, .90, .12, .38, 3, 20), r0 * .12, -r0 * .02, r0 * .05), 'leather')
    return Group([(a, m, bone) for a, m, _ in g.items])


def hand(r, S):
    b, F, p = 'hand_L', S.frame('hand_L'), S.p
    A, sp = p['palm'], p['finger_spread']
    W = sp * 1.98
    B = Form([ring(.004, W * .48, W * .48, .016, .018, 2.6, 2.6), ring(A * .30, W * .70, W * .66, .018, .020, 2.8, 2.8), ring(A * .66, W * .92, W * .90, .0165, .0190, 3.0, 3.0), ring(A * .94, W * .97, W * .96, .0130, .0145, 3.2, 3.2)], F)
    r.lofts['H'] = B
    r.add(body(B, 0, 1, .004), 'dark', b)
    # back of the hand: a black bronze shield with gold rim, a gold bar over the knuckles
    r.add(lame(B, line([(.06, .600), (.02, .75), (.06, .900)], [(.06, .900), (.45, .965), (.80, .970)], [(.80, .970), (.83, .75), (.80, .530)], [(.80, .530), (.45, .535), (.06, .600)], r=.006), thickness=.0052, lift=.003, groove=(.0050, .0022, .0009)), 'armor', b)
    r.add(plate(B, line([(.855, .545), (.850, .75), (.855, .955)], [(.855, .955), (.995, .950)], [(.995, .950), (1.0, .75), (.995, .550)], [(.995, .550), (.855, .545)], r=.005), .0088, .0008, .0030), 'gold', b)
    r.add(plate(B, oval(.14, .86, .08, .42, 3.2, 28), .0024, -.0003, .0009), 'leather', b)
    r.add(lathe([(0, -.014), (.0230, -.014, .003), (.0255, 0, .004), (.0225, .012, .003), (0, .012)], 40), 'gold', b, xf=F @ Matrix.Diagonal((1, .86, 1, 1)))
    for i, f in enumerate(('index', 'middle', 'ring', 'pinky')):
        rf = sp * .445 * (1.0, 1.03, .98, .88)[i]
        for j in (1, 2, 3):
            n = f'{f}_{j:02d}_L'
            q = 1 - .07 * (j - 1)
            r.add(finger(S.length(n), rf * q, rf * q * .94, n, ('near', 'mid', 'tip')[j - 1]), xf=S.frame(n))
    for j in (1, 2, 3):
        n = f'thumb_{j:02d}_L'
        q = 1.14 - .08 * (j - 1)
        r.add(finger(S.length(n) * (1, 1, 1.05)[j - 1], sp * .45 * q, sp * .45 * q * .94, n, ('mid', 'mid', 'tip')[j - 1]), xf=S.frame(n) @ M(rot=(0, 0, -90)))
    coil(r, S)


def palm_frame(S):
    """Middle of the right palm: Z out of the palm, X along the hand."""
    F = S.frame('hand_R')
    H = S.p['palm']
    o = F @ Vector((0, .0185, H * .52))
    return look(o, F.to_3x3() @ Vector((0, 1, 0)), F.to_3x3() @ Vector((0, 0, 1)))


def coil(r, S):
    """Gravity coil: a ring of windings round a dark well, light only in the gap between them."""
    b, X = 'hand_R', palm_frame(S)
    k = dict(mirror=False)
    r.add(lathe([(0, -.004), (.0330, -.004), (.0330, .0030, .0015), (.0300, .0048, .001), (.0270, .0030, .0008), (.0265, .0002)], 64), 'gold', b, xf=X, **k)
    r.add(glow.optic(lathe([(0, .0004), (.0262, .0004), (.0262, .0010), (0, .0010)], 40), .0262), 'light', b, xf=X, **k)
    r.add(lathe([(0, .0008), (.0090, .0008), (.0090, .0046, .001), (.0065, .0058, .001), (.0040, .0030, .001), (0, .0020)], 40), 'dark', b, xf=X, **k)
    n = 9
    for i in range(n):
        a = TAU * i / n
        w = [(.0105, -.0022), (.0262, -.0036), (.0262, .0036), (.0105, .0022)]
        r.add(prism([(x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)) for x, y in w], .0040, .0010), 'copper', b, xf=X @ M((0, 0, .0008)), **k)


def arms(r, S):
    shoulder(r, S), upperarm(r, S), forearm(r, S), hand(r, S)
