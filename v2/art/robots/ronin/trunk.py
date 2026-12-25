"""RONIN's pelvis, waist, cuirass, back, rail, rope and scarf (centre parts; side parts are mirrored)."""
from lac import *
from kit.rig import Flex
import glow

Z3 = 1.270                                                                 # base of spine_03


# ------------------------------------------------------------------- pelvis
def pelvis(r, S):
    b, hj = 'hips', S.head('thigh_L')
    p, uz = column([(.920, dict(front=.034, back=.044, left=.030, nf=1.9)), (.965, dict(front=.056, back=.066, left=.056, nf=1.9)), (1.010, dict(front=.076, back=.084, left=.088, nf=2.0)),
                    (1.055, dict(front=.092, back=.096, left=.118, nf=2.1)), (1.100, dict(front=.092, back=.094, left=.120, nf=2.1)), (1.125, dict(front=.084, back=.088, left=.110, nf=2.1))])
    r.lofts['p'] = p
    r.add(body(p, 0, 1, .006), 'frame', b)
    # crotch and seat guards: narrow iron shields
    r.add(lame(p, line([(uz(1.045), -.085), (uz(1.045), .085)], [(uz(1.045), .085), (uz(.985), .098), (uz(.935), .05), (uz(.924), 0)], [(uz(.924), 0), (uz(.935), -.05), (uz(.985), -.098), (uz(1.045), -.085)], r=.004)), 'armor2', b)
    r.add(lame(p, line([(uz(1.060), .400), (uz(1.060), .600)], [(uz(1.060), .600), (uz(.985), .600), (uz(.938), .5)], [(uz(.938), .5), (uz(.985), .400), (uz(1.060), .400)], r=.004)), 'armor2', b)
    # hip bearing
    r.add(lathe([(.030, -.016), (.056, -.016, .003), (.060, .006, .003), (.050, .012, .002), (.030, .012)], 48), 'steel', b, xf=look(hj + Vector((0, -.034, .012)), (0, 1, -.35)))
    r.add(studs(p, [(uz(1.02), .16), (uz(1.045), .20), (uz(1.045), .30)], .012, .0002), None, b, mirror=True)


# ---------------------------------------------------------------------- waist
def waist(r, S):
    with quality(Q.name, turn=2.5 if Q.radial >= 1 else 12, span=.02 if Q.radial >= 1 else Q.span, small=Q.small, radial=Q.radial):      # black gloss shows every facet
        _waist(r, S)


def _waist(r, S):
    r.add(P.bellows((0, 0, 1.110), (0, 0, 1.300), ('hips', 'spine_03'), (.066, .082), 9, .10, (.070, .088)))
    # three hoops of the cuirass, the upper one always outside the next: front and back sheets, open at the flank
    H = (('spine_01', 1.108, 1.176, .0980, .1230, 0), ('spine_02', 1.166, 1.232, .1020, .1270, 1), ('spine_03', 1.222, 1.290, .1100, .1350, 2))
    for b, z0, z1, f, w, i in H:
        g, uz = column([(z0, dict(front=f + .007, back=f * .93 + .004, left=w + .005, nf=1.95, nb=2.3)), (z0 + .020, dict(front=f + .003, back=f * .93 + .001, left=w + .001, nf=1.95, nb=2.3)),
                        (z1, dict(front=f - .004, back=f * .93 - .004, left=w - .006, nf=1.95, nb=2.3))], pad=.006)
        r.add(lame(g, [(.0, -.205, .007), (.0, .205, .007), (1, .200, .007), (1, -.200, .007)], thickness=.0060), 'armor2', b)
        r.add(lame(g, [(.0, .315, .007), (.0, .685, .007), (1, .680, .007), (1, .320, .007)], thickness=.0060), 'armor2', b)
        for v0, v1 in ((.215, .305),):                                     # dark flank slats slide under both sheets
            r.add(plate(g, rect(.18, .82, v0 - .02, v1 + .02, .004), .004, -.006, .0014), 'steel', b, mirror=True)
        if i:
            q_, _ = column([(z0 - .030, dict(front=f + .007, back=f * .93 + .004, left=w + .005, nf=1.95, nb=2.3)), (z0 + .030, dict(front=f + .007, back=f * .93 + .004, left=w + .005, nf=1.95, nb=2.3))])      # stands on the lower edge of this hoop and reaches down to the next
            r.add(lacing(q_, [(.53, v) for v in (-.150, -.075, .075, .150, .37, .445, .555, .63)], L=.032, h=.0092, low=-1, drop=.0122 if i == 1 else .0160), None, b)
    r.add(P.actuator(S, 'waist', .0105, .42), None)
    a_ = S.acts['waist'][0]
    r.add(P.lug(a_, a_ + Vector((.010, -.030, -.030)), .013, .011), None, 'hips', mirror=True)


# ---------------------------------------------------------------------- chest
def chest(r, S):
    b = 'spine_03'
    rows = [(1.262, .110, .096, .134), (1.300, .121, .102, .150), (1.360, .140, .112, .177), (1.420, .154, .121, .196), (1.480, .158, .126, .203), (1.535, .148, .125, .204), (1.580, .124, .116, .184), (1.612, .096, .102, .138), (1.632, .076, .086, .092)]
    c, uz = column([(z, dict(front=f, back=k, left=w, nf=1.72, nb=2.4)) for z, f, k, w in rows])
    r.lofts['c'], r.lofts['uz'] = c, uz
    U = lambda e: [(uz(z), v) for z, v in e]
    ci = inner(c, .012)
    r.add(body(ci, 0, 1, .008), 'frame', b)
    # ribs in the open flank under the arm
    for i in range(5):
        z = 1.315 + .044 * i
        r.add(plate(ci, rect(uz(z), uz(z + .026), .175, .345, .004), .007, 0, .002), 'cast', b, mirror=True)
    # cuirass: three wide bands, each over the next lower one
    lo = line(U([(1.272, -.200), (1.272, 0), (1.272, .200)]), U([(1.272, .200), (1.330, .196), (1.392, .186)]), U([(1.392, .186), (1.392, 0), (1.392, -.186)]), U([(1.392, -.186), (1.330, -.196), (1.272, -.200)]), r=.008)
    r.add(lame(c, lo, lift=.002, thickness=.0060), 'armor', b)
    mid_ = line(U([(1.376, -.196), (1.370, -.10), (1.366, 0), (1.370, .10), (1.376, .196)]), U([(1.376, .196), (1.440, .184), (1.490, .164), (1.532, .142)]), U([(1.532, .142), (1.520, .07), (1.514, 0), (1.520, -.07), (1.532, -.142)]), U([(1.532, -.142), (1.490, -.164), (1.440, -.184), (1.376, -.196)]), r=.008)
    r.add(lame(c, mid_, lift=.0095, thickness=.0066), 'armor', b)
    top = line(U([(1.516, -.128), (1.506, -.06), (1.502, 0), (1.506, .06), (1.516, .128)]), U([(1.516, .128), (1.560, .118), (1.606, .112)]), U([(1.606, .112), (1.592, .05), (1.588, 0), (1.592, -.05), (1.606, -.112)]), U([(1.606, -.112), (1.560, -.118), (1.516, -.128)]), r=.007)
    r.add(lame(c, top, lift=.0175, thickness=.0060), 'armor2', b)
    r.add(lacing(c, [(uz(1.376), v) for v in (-.150, .150)], L=.036, h=.0166, low=-1, drop=.0081), None, b)
    r.add(lacing(c, [(uz(1.513), v) for v in (-.090, .090)], L=.036, h=.0240, low=-1, drop=.0074), None, b)
    r.add(studs(c, U([(1.570, .085), (1.570, -.085)]), .013, .0236), None, b)
    # riveted joints of the cuirass: engraved lines that follow the bands
    if Q.radial >= 1:
        for z, w, h in ((1.332, .182, .0072), (1.452, .150, .0154)):
            for q in ((-w, -.052), (.052, w)):
                if z > 1.4:
                    r.add(seam(c, U([(z - .003, q[0]), (z, sum(q) / 2), (z - .003, q[1])]), .0034, h + .0010), 'black', b)
                else:
                    r.add(seam(c, U([(z, q[0]), (z, sum(q) / 2), (z, q[1])]), .0034, h + .0010), 'black', b)
        r.add(studs(c, U([(1.332, v) for v in (-.165, -.115, .115, .165)]), .0075, .0072), None, b)
    # collar yoke: covers the shoulder drive from above
    for a in (1,):
        y, yz = column([(.0, dict(front=.064, back=.062, left=.056, nf=2.5, nb=2.5)), (.040, dict(front=.077, back=.071, left=.063, nf=2.5, nb=2.5)), (.098, dict(front=.080, back=.074, left=.066, nf=2.5, nb=2.5))], look((-.004, .108, 1.527), (0, 1, .02), (1, 0, 0)))
        r.add(lame(y, line([(.04, -.200), (.0, 0), (.04, .200)] if False else [(.05, .06), (.0, .25), (.05, .44)], [(.05, .44), (.97, .46)], [(.97, .46), (1, .25), (.97, .04)], [(.97, .04), (.05, .06)], r=.008) if False else line([(.05, .54), (.0, .75), (.05, .96)], [(.05, .96), (.97, .97)], [(.97, .97), (1, .75), (.97, .53)], [(.97, .53), (.05, .54)], r=.008), lift=.004), 'armor2', b, mirror=True)
    # heart: an openwork sword guard over the furnace
    H = c.frame(uz(1.446), 0, .0150)
    H = look(H.translation, H.to_3x3().col[2], (0, 0, 1))
    r.add(lathe([(.036, -.004), (.0530, -.004), (.0530, .0050, .0022), (.0455, .0068, .0014), (.0440, .0046, .0008), (.036, .0046, .001)], 72), 'gold', b, xf=H)
    r.add(glow.optic(lathe([(0, .0002), (.0435, .0002), (.0435, .0010), (0, .0010)], 40), .0435), 'light', b, xf=H)
    r.add(lathe([(.0085, .001), (.0140, .001), (.0140, .0062, .001), (.0085, .0062, .001)], 40), 'iron', b, xf=H)
    n = 6
    for i in range(n):                                                     # six bent petals leave narrow gaps for the light
        a0 = TAU * i / n
        q = [(ra * math.cos(a0 + d), ra * math.sin(a0 + d)) for ra, d in ((.0135, -.30), (.0290, -.36), (.0445, -.44), (.0445, .30), (.0290, .34), (.0135, .30))]
        r.add(prism(q, .0044, .0008), 'iron', b, xf=H @ M((0, 0, .0012)))
    # shoulder straps: iron beams that hang the cuirass on the shoulders
    for s in (1,):
        e = [c.point(uz(1.585), .105, .016), Vector((.052, .098, 1.632)), Vector((-.012, .104, 1.646)), Vector((-.066, .100, 1.622)), Vector((-.100, .092, 1.572))]
        q = curve(e, 6 if Q.radial >= 1 else 3)
        r.add(sweep(q, fillet([(-.021, -.0045, .003), (.021, -.0045, .003), (.021, .0045, .003), (-.021, .0045, .003)], True), up=(0, 1, 0)), 'ink', b, mirror=True)
        r.add(latch(c, uz(1.590), .100, .0255, 0, .034, .022), None, b, mirror=True)
    # collar seat of the neck
    r.add(band(.068, .072, 1.612, 1.640, .014), 'iron', b)
    r.add(P.bellows((0, 0, 1.625), (.004, 0, 1.712), (b, 'head'), (.046, .048), 7, .12, (.044, .046)))


def back(r, S):
    b, c, uz = 'spine_03', r.lofts['c'], r.lofts['uz']
    U = lambda e: [(uz(z), v) for z, v in e]
    for i, (z0, z1, a0, a1, l) in enumerate(((1.274, 1.392, .318, .322, .002), (1.376, 1.496, .322, .350, .0090), (1.480, 1.598, .345, .385, .0160))):
        o = line(U([(z0, a0), (z0, .435)]), U([(z0, .435), (z1, .435)]), U([(z1, .435), (z1, a1)]), U([(z1, a1), ((z0 + z1) / 2, (a0 + a1) / 2 - .004), (z0, a0)]), r=.007)
        r.add(lame(c, o, lift=l, thickness=.0062), 'armor', b, mirror=True)
        if i:
            r.add(lacing(c, [(uz(z0 + .003), .395)], L=.036, h=l + .0067, low=-1, drop=.0070), None, b, mirror=True)
    # spine: gear train under vertebra covers, breather on top
    sp, sz = column([(1.268, dict(front=.03, back=.030, left=.030, nf=3, nb=3, x=-.100)), (1.33, dict(front=.03, back=.040, left=.034, nf=3, nb=3, x=-.106)), (1.48, dict(front=.03, back=.046, left=.036, nf=3, nb=3, x=-.116)),
                     (1.58, dict(front=.03, back=.040, left=.034, nf=3, nb=3, x=-.108)), (1.622, dict(front=.03, back=.022, left=.026, nf=3, nb=3, x=-.090))])
    r.add(body(sp, 0, 1, .005), 'frame', b)
    for i in range(6):
        z = 1.282 + .050 * i
        r.add(plate(sp, rect(sz(z), sz(z + .038), .355, .645, .006, .006), .008, .0, .0026, recess=(.007, .0016)), 'iron', b)
        r.add(P.bolts_on(sp, [(sz(z + .019), .40), (sz(z + .019), .60)], .0085, h=.0082), None, b)
    r.add(P.vent(.058, .040, 4, .010), None, b, xf=look(Vector((-.151, 0, 1.584)), (-1, 0, .35), (0, 1, 0)) if False else sp.frame(sz(1.597), .5, .002) @ M(rot=(0, 0, 90)))
    # hoses beside the spine to the pelvis
    for y, k, m in ((.060, .0070, 'rubber'), (.080, .0056, 'braided')):
        r.add(hose([Vector((-.096, y, 1.320)), Vector((-.116, y * 1.05, 1.250)), Vector((-.106, y * 1.05, 1.170)), Vector((-.080, y, 1.110))], k, (b, 'hips'), m), mirror=True)


# ------------------------------------------------------------ skirt of plates
def tassets(r, S):
    """Four hanging panels of three lames, each on its own hinge."""
    def panel(bone, G, w, h, n, mat, flare=.016, mirror=None, taper=.0):
        o0 = 0
        for i in range(n):
            z0, z1 = h * i / n, h * (i + 1) / n + .012
            k = 1 + taper * i / max(1, n - 1)
            f, uz = column([(z0 - .010, dict(front=.030 + flare * (i / n) - .003, back=.03, left=w * k, right=w * k, nf=3.6, nb=3)), (z0 + .012, dict(front=.030 + flare * (i / n) + .001, back=.03, left=w * k, right=w * k, nf=3.6, nb=3)),
                            (z1, dict(front=.030 + flare * ((i + 1) / n) + .003, back=.03, left=w * k * 1.03, right=w * k * 1.03, nf=3.6, nb=3))], G, pad=.006)
            l = .0070 * (n - 1 - i)
            r.add(lame(f, line([(.02, -.185), (.0, 0), (.02, .185)], [(.02, .185), (.98, .188)], [(.98, .188), (1.0, 0), (.98, -.188)], [(.98, -.188), (.02, -.185)], r=.009), lift=l, thickness=.0052), mat, bone, mirror=mirror)
            if i:
                r.add(lacing(f, [(.17, v) for v in ((-.105, .105) if w > .08 else (-.07, .07))], L=.034, h=l + .0176, drop=.0106), None, bone, mirror=mirror)
        r.lofts[bone] = f
    hinge_ = lambda o, x, w: lathe([(0, -w), (.0062, -w, .001), (.0062, w, .001), (0, w)], 20).xf(look(o, x))
    for b, G, w, h, n, mat, mi in ((*frames(S)['F'], .070, .235, 3, 'armor_out', None), (*frames(S)['B'], .078, .215, 3, 'armor_out', None), (*frames(S)['S'], .098, .250, 3, 'armor_out', None)):
        panel(b, G, w, h, n, mat, taper=.10 if b.endswith('_L') else .0)
        r.add(hinge_(G.translation + G.to_3x3() @ Vector((.030, 0, -.004)), G.to_3x3().col[1], w * .92), 'steel', b)


def frames(S):
    """Hinge frames of the panels: Z down the panel, X outwards."""
    def F(o, out, tilt):
        out = Vector(out).normalized()
        z = (Vector((0, 0, -1)) + out * tilt).normalized()
        x = (out - z * out.dot(z)).normalized()
        m = Matrix((x, z.cross(x), z)).transposed().to_4x4()
        m.translation = Vector(o)
        return m
    return dict(F=('x_tasset_F', F((.082, 0, 1.078), (1, 0, 0), .16)), B=('x_tasset_B', F((-.080, 0, 1.078), (-1, 0, 0), .20)),
                S=('x_tasset_L', F((.012, .126, 1.080), (.12, .99, 0), .30)))


# ------------------------------------------------------------- rope and rail
def twist(pts, rad, lay, n=3, ends=True):
    """Rope of n strands along a curve. lay: length of one turn."""
    c = np.asarray(pts, float)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
    hi = Q.radial >= 1
    m = max(4, int(d[-1] / (lay / (30 if hi else 5.0))))
    P_ = np.c_[[np.interp(np.linspace(0, d[-1], m + 1), d, c[:, i]) for i in range(3)]].T
    if not hi:
        return sweep(P_, ngon(8, rad * .97), caps=ends)
    T = np.gradient(P_, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    x = np.cross(T[0], [.31, .52, .79])
    X = []
    for t in T:
        x = x - t * (x @ t)
        x /= np.linalg.norm(x)
        X.append(x)
    X = np.array(X)
    Y = np.cross(T, X)
    a = np.linspace(0, d[-1], m + 1)[:, None] / lay * TAU
    g = None
    for i in range(n):
        q = a + TAU * i / n
        s = sweep(P_ + (X * np.cos(q) + Y * np.sin(q)) * rad * .50, ngon(18, rad * .53), caps=True)
        g = s if g is None else g + s
    return g


def rope(r, S):
    b = 'hips'
    n = 44 if Q.radial >= 1 else 24
    a = np.linspace(0, TAU, n + 1)
    z = 1.093 - .006 * np.cos(a)
    ringp = np.c_[.108 * np.cos(a) * (1 + .02 * np.cos(2 * a)), .136 * np.sin(a), z]
    r.add(twist(ringp, .0190, .075, ends=False), 'rope', b)
    k = Vector((.116, -.060, 1.092))                                       # knot: two loops pressed together, seen from the camera's side
    for q, s in (((0, 26, 14), 1), ((0, -24, -20), -1)):
        t = np.linspace(0, TAU, (30 if Q.radial >= 1 else 13))
        L = np.c_[.013 * np.sin(t * 2) + .010, .036 * np.sin(t) * 1.0, .025 * np.cos(t)]
        r.add(twist(L, .0125, .050, ends=False), 'rope', b, xf=M(k) @ M(rot=(q[0], q[1], q[2])))
    r.add(twist(curve([(.112, -.060, 1.120), (.142, -.058, 1.108), (.147, -.060, 1.088), (.120, -.060, 1.066)], 6), .0135, .05), 'rope', b)
    for i, (x0, y0, dx, dy) in enumerate(((.128, -.050, .016, .020), (.126, -.074, .018, -.022))):
        b1, b2 = f'x_rope_{2 * i + 1:02d}', f'x_rope_{2 * i + 2:02d}'
        p0, p1, p2 = S.head(b1), S.head(b2), S.tail(b2)
        mid = curve([p0, p0.lerp(p1, .5) + Vector((.004, 0, 0)), p1, p1.lerp(p2, .55)], 7 if Q.radial >= 1 else 3)
        g = Group([(twist(mid, .0112, .046), 'rope', None)])
        r.add(P.flex(g, b1, b2, p0.lerp(p1, .55), p1.lerp(p2, .25)), mirror=False)
        d = (p2 - p1).normalized()
        e = look(p1.lerp(p2, .50), d)
        r.add(lathe([(0, -.012), (.0150, -.010, .003), (.0165, 0, .004), (.0150, .010, .003), (0, .012)], 32), 'gold', b2, xf=e)
        nn = 40 if Q.radial >= 1 else 12                                   # tassel: a fluted bell
        ta = lambda rr, k_: (lambda q: rr * (1 + k_ * np.sin(q * nn / 2))) if Q.radial >= 1 else rr
        L_ = (p2 - p1).length * .5
        r.add(rings([(0, .008), (ta(.0120, .05), .010), (ta(.0165, .10), .030), (ta(.0195, .13), L_ * .75), (ta(.0205, .16), L_ * 1.1), (0, L_ * 1.06)], nn * 6 if Q.radial >= 1 else 12), 'rope', b2, xf=e)


RAIL = [(.238, .188, 1.166), (.150, .2045, 1.128), (.045, .216, 1.082), (-.080, .228, 1.022), (-.210, .236, .955), (-.320, .240, .893), (-.405, .240, .842)]      # mouth in front, hangs behind the hip
GRIP = (.066, .262)                                                        # the leather on the rail, share of its length; own.py closes the hand round it
LEATHER = (.0262, .0172)                                                   # half height and half width there


def rail_axis():
    """at(t), dirn(t), F(t): points and frames along the rail, t 0..1 from the mouth. X up, Z along the rail."""
    p = np.asarray(curve(RAIL, 9))
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    at = lambda t: Vector([np.interp(t * d[-1], d, p[:, i]) for i in range(3)])
    dirn = lambda t: (at(min(1, t + .02)) - at(max(0, t - .02))).normalized()
    return at, dirn, lambda t: look(at(t), dirn(t), (0, 0, 1))


def rail(r, S):
    """Blade rail on the left hip: the capacitor bank of the Crimson Arc, carried like a scabbard. The forearm blade is
    drawn and charged in it: two cheeks with an open slot at the mouth, a collar, then the leather for the hand."""
    b = 'hips'
    at, dirn, F = rail_axis()
    hi = Q.radial >= 1
    def tube(t0, t1, prof, m, mat, bev=.004):
        rows = []
        for q in np.linspace(t0, t1, m if hi else max(3, int(m * .62))):
            f = np.array(F(q))
            a, b_ = prof(q)
            R = ring(0, a, a, b_, nf=2.5, nb=2.1)
            rows.append(R @ f[:3, :3].T + f[:3, 3])
        s = Form(rows, t=np.linspace(t0, t1, len(rows)), sign=1)
        r.add(body(s, 0, 1, bev), mat, b)
        return s
    w = lambda q: (.0305 - .007 * q, .0170 - .003 * q)
    s = tube(.270, .955, w, 11, 'ink')
    tube(.036, .066, lambda q: (.0318, .0215), 3, 'gold', .003)            # collar of the mouth: the thumb lies on it
    tube(.258, .276, lambda q: (.0310, .0195), 3, 'gold', .002)
    tube(.945, .995, lambda q: (.0270, .0165), 3, 'gold', .005)
    tube(.585, .612, lambda q: (w(q)[0] + .0035, w(q)[1] + .0035), 3, 'gold', .002)
    h = tube(*GRIP, lambda q: (LEATHER[0] - .0006, LEATHER[1] - .0006), 6, 'leather')   # the hand is solved for the full size, the windings give way
    # the open mouth: cheeks that guide the blade in, a dark slot between them, a line of charge at its bottom
    E = F(.018)
    L_ = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))      # outline (up, along), thickness across
    for y in (.0085, -.0085):
        r.add(bracket([(-.0190, -.030, .007), (.0245, -.040, .010), (.0275, -.012, .006), (.0275, .022, .003), (-.0265, .022, .003), (-.0265, -.010, .008)], .0062, .0016), 'iron', b, xf=E @ M((0, y, 0)) @ L_)
    r.add(prism([(-.022, -.010), (.0225, -.010), (.0225, .020), (-.022, .020)], .0115, 0), 'black', b, xf=E @ L_ @ M((0, 0, -.00575)))
    r.add(prism([(-.018, -.0108), (.019, -.0108), (.019, -.0098), (-.018, -.0098)], .0042, 0), 'light', b, xf=E @ L_ @ M((0, 0, -.0021)))
    if hi:                                                                 # crossed wrap of the leather
        for i in range(7):
            for v0, v1 in ((.0, .5), (.5, 1.0)):
                for k in (1, -1):
                    u = np.linspace(.08 + .12 * i, .08 + .12 * (i + 1), 14)
                    v = v0 + (v1 - v0) * (np.linspace(0, 1, 14) if k > 0 else np.linspace(1, 0, 14))
                    r.add(sweep(h.point(u, v, .0008), [(-.0052, -.0012), (.0052, -.0012), (.0052, .0008), (-.0052, .0008)], up=(0, 1, 0)), 'leather', b)
    for i in range(6):                                                     # charge windows
        q = .10 + .050 * i
        r.add(plate(s, rect(q, q + .026, .715, .785, .0015), .0012, .0002, .0004), 'light', b)
    for t, x0 in ((.335, .020), (.545, -.075)):                            # two brackets over the rope to the pelvis
        q = at(t)
        r.add(sweep(curve([Vector((x0 + .01, .098, 1.112)), Vector((x0 + .004, .150, 1.124)), Vector((q.x + .004, q.y - .020, (1.124 + q.z) / 2 + .010)), q + Vector((0, -.012, .004))], 6), fillet([(-.012, -.0065, .003), (.012, -.0065, .003), (.012, .0065, .003), (-.012, .0065, .003)], True), up=(1, 0, 0)), 'steel', b)
        r.add(P.bolt(.013, 'hex'), None, b, xf=look(q + Vector((0, w(t)[1] - .001, 0)), (0, 1, 0)))
    r.lofts['rail'] = s


# ---------------------------------------------------------------------- scarf
def scarf(r, S):
    b = 'spine_03'
    # roll round the neck: folded cloth, thicker behind the knot
    hi = Q.radial >= 1
    m, n = (260, 56) if hi else (92, 17)
    a, t = np.arange(m) * TAU / m, np.arange(n) * TAU / n
    st = lambda x, p, q: (lambda y: y * y * (3 - 2 * y))(np.clip((x - p) / (q - p), 0, 1))
    #        ring radii, height, thickness, phase, tilt; creases: (angle, slant, depth, width); lap: where the cloth ends lie one over the other
    for rx, ry, z, k, ph, tl, creases, lap in ((.104, .112, 1.640, .033, .0, .022, ((-.95, .30, .30, .060), (-.62, -.22, .22, .045), (.55, .26, .28, .055), (1.15, -.30, .20, .05), (2.3, .2, .25, .06)), .10),
                                               (.092, .098, 1.676, .028, 1.9, .028, ((-.30, -.32, .28, .055), (.18, .24, .24, .045), (-1.5, .25, .26, .055), (1.7, -.2, .24, .06)), -1.15)):
        A_, T_ = np.meshgrid(a, t, indexing='ij')
        R_ = 1 + .09 * np.sin(3 * A_ + ph) * np.cos(T_ - .4) + .06 * np.sin(5 * A_ + 2 * ph) + .055 * np.sin(4 * T_ + 1.6 * A_ + ph)
        for a0, sl, dp, wd in ((x0, x1, x2 * .85, x3 * 1.55) for x0, x1, x2, x3 in creases):                                       # pressed in, with a bulge on both sides
            q = (A_ - a0 - sl * np.sin(T_) + math.pi) % TAU - math.pi
            R_ *= 1 - dp * np.exp(-(q / wd) ** 2) + dp * .34 * np.exp(-((np.abs(q) - wd * 2.1) / (wd * 1.1)) ** 2)
        q = (A_ - lap - .16 * np.sin(T_) + math.pi) % TAU - math.pi          # lap: a flat edge that lies on the cloth below it
        R_ *= 1 + .17 * st(q, -.035, .035) * (1 - st(q, .25, 1.0))
        if hi:
            R_ += .012 * np.sin(23 * A_ + 9 * np.sin(2 * T_)) * np.sin(T_ + ph) ** 2
        rr, hh = R_ * k * .92 * np.cos(T_), R_ * k * np.sin(T_) * (1 - .12 * np.cos(T_))
        P_ = np.stack([(rx + rr) * np.cos(A_) - .006, (ry + rr) * np.sin(A_), z + tl * -np.cos(A_) + .005 * np.sin(2 * A_ + ph) + hh], -1)
        r.add(Geo(P_.reshape(-1, 3), [(i * n + j, (i + 1) % m * n + j, (i + 1) % m * n + (j + 1) % n, i * n + (j + 1) % n) for i in range(m) for j in range(n)]), 'cloth', b)
    # tail: a long strip on eight bones, folded lengthwise
    B = [f'x_scarf_{i:02d}' for i in range(1, 9)]
    pts = [S.head(q) for q in B] + [S.tail(B[-1])]
    k0 = Vector(pts[0])
    r.add(ball(.034), 'cloth', b, xf=M(k0 + Vector((.010, .004, .004))) @ Matrix.Diagonal((.85, 1.1, .95, 1)))
    P3 = np.array(pts)
    side0 = Vector((.25, 1, .30)).normalized()
    nu, nv = (12, 28) if hi else (3, 12)
    W = lambda s: .040 + .034 * min(1, s / .9) + .004 * math.sin(s * 5)   # half width
    for i in range(8):
        p0, p1 = P3[i], P3[i + 1]
        V, rows = [], np.linspace(0, 1, nu + 1)
        e = []
        for u in rows:
            s = i + u
            q = p0 + (p1 - p0) * u
            t = P3[min(i + 1, 8)] - P3[i]
            t = t / np.linalg.norm(t)
            x = np.array(side0) - t * (np.array(side0) @ t)
            x /= np.linalg.norm(x)
            y = np.cross(t, x)
            w = W(s)
            v = np.linspace(-1, 1, nv + 1)
            fold = (.016 * np.sin(v * 5.2 + s * .55) + .007 * np.sin(v * 9 - s * .8)) * (1 - .35 * s / 8) + (.0015 * np.sin(v * 17 + s) if hi else 0)
            end = .030 * abs(1) * (v * .5 + .5) * u if i == 7 else 0        # cut at a slant
            V.append(q + np.outer(v * w, x) + np.outer(fold, y) + np.outer(np.broadcast_to(end, len(v)), t))
            e.append(np.full(len(v), s))
        V = np.concatenate(V)
        c = nv + 1
        F_ = [(a_ * c + j, a_ * c + j + 1, (a_ + 1) * c + j + 1, (a_ + 1) * c + j) for a_ in range(nu) for j in range(nv)]
        g = Geo(V, F_)
        t = (P3[i + 1] - P3[i]) / np.linalg.norm(P3[i + 1] - P3[i])
        # a thin solid: the other side lies 3 mm deeper
        x = np.cross(V[c] - V[0], V[1] - V[0])
        y = np.cross(t, np.array(side0))
        y /= np.linalg.norm(y)
        up = Geo(V + y * .0016, F_), Geo(V - y * .0016, [f[::-1] for f in F_])
        q_ = np.array(up[0].f)                                                 # all faces decide: a single one may lie in a fold
        if np.cross(up[0].v[q_[:, 1]] - up[0].v[q_[:, 0]], up[0].v[q_[:, 2]] - up[0].v[q_[:, 1]]).sum(0) @ y < 0:
            up = Geo(up[0].v, [f[::-1] for f in up[0].f]), Geo(up[1].v, [f[::-1] for f in up[1].f])
        bone = Flex(B[i], B[i + 1], pts[i], pts[i + 1]) if i < 7 else B[7]
        mat = 'cloth2' if i == 6 else 'cloth'
        for q in up:
            r.add(Group([(q, mat, bone)]), mirror=False)


def trunk(r, S):
    pelvis(r, S), waist(r, S), chest(r, S), back(r, S), tassets(r, S), rope(r, S), rail(r, S), scarf(r, S)
