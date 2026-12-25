"""VOLT's shoulder, arm and glove (left side; the kit mirrors)."""
from forms import *

PL = dict(thickness=.0095, bevel=.0034, groove=(.0095, .0034, .0019))
PT = dict(thickness=.0075, bevel=.0026, groove=(.0075, .0028, .0015))


def shoulder(r, S):
    sj, c, pb = S.head('upperarm_L'), 'clavicle_L', 'pauldron_L'
    yk = S.frame(c)
    n = S.length(c)
    # clavicle: cast yoke that carries the drive, with a gusset and pressure lines
    y = Loft([box8(0, .135, .125, .4, .012), box8(n * .45, .120, .105, .4, .012), box8(n - .085, .105, .100, .4, .010)], yk, .01)
    r.add(body(y, bevel=.005), 'frame', c)
    with coarse(36, .85):
        r.add(P.drive(.068, .110, 6, 'cast', 'frame'), None, c, xf=M((0, sj.y - .052, sj.z), (-90, 0, 0)))
    # pressure lines: from a block on the yoke root into a block on the drive housing
    for a in (1, -1):
        p0, p1 = Vector((a * .062, .128, sj.z + .034)), Vector((a * .050, sj.y - .086, sj.z + .060))
        r.add(port(p0, (a * .35, .25, .90), .0080), None, c)
        r.add(port(p1, (a * .30, -.35, .90), .0080), None, c)
        with coarse():
            r.add(P.cable([p0, p0 + Vector((a * .010, .014, .030)), p1 + Vector((a * .010, -.020, .028)), p1], .0080, 'braided'), None, c)
    r.add(ram(S, 'shoulder', .0140, .186, .186))
    r.add(P.lug(S.acts['shoulder'][0], Vector((-.050, .150, sj.z + .010)), .015, .012), None, c)
    r.add(P.lug(S.acts['shoulder'][1], S.frame('upperarm_L') @ Vector((-.020, 0, S.length('upperarm_L') * .44)), .015, .012), None, 'upperarm_L')
    # pauldron: one calm shell over a drum. X up, Y front, Z outwards
    G = Matrix(((0, 1, 0, 0), (0, 0, 1, sj.y), (1, 0, 0, sj.z), (0, 0, 0, 1)))
    d = Loft([box8(-.058, .254, .262, .52, .024, .020), box8(-.028, .300, .312, .46, .034, .022), box8(.070, .308, .322, .46, .034, .020),
              box8(.112, .270, .284, .48, .030, .018), box8(.146, .176, .188, .52, .024, .014)], G, .012)
    r.lofts['d'] = d
    shell = sym([(.045, .335, .010, .016), (.36, .395, .010), (.60, .385, .010, .018)])
    with form(corner=2):
        r.add(plate(d, shell, .011, .004, .004, groove=(.012, .0040, .0022)), 'armor', pb)
    # inner liner with ribs: from behind or below the shell is a made part, not a thin skin
    with coarse(24):
        r.add(plate(d, sym([(.055, .395, .010, .016), (.36, .420, .010), (.63, .410, .010, .016)]), .006, -.012, .002, recess=(.012, .0022)), 'cast', pb)
    for u in (.13, .47):
        with coarse(24):
            r.add(plate(d, rect(u - .020, u + .020, -.36, .36, .004, .008), .010, -.022, .003), 'dark', pb)
    # raised strike cap on top, bolted through
    r.add(plate(d, sym([(.12, .085, .006, .012), (.30, .115, .006), (.50, .085, .006, .012)]), .008, .0165, .003, recess=(.009, .0022)), 'armor_hit', pb)
    r.add(P.bolts_on(d, [(.17, 0), (.45, 0)], .013, 'hex', h=.0225), None, pb)
    r.add(P.bolts_on(d, [(.11, .28), (.11, -.28), (.54, .31), (.54, -.31), (.10, .15), (.10, -.15)], .0115, h=.0155), None, pb)
    # outer face: chamfer ring, drive cap with the status ring
    with form(corner=2):
        r.add(plate(d, sym([(.655, .385, .008, .010), (.985, .415, .008, .016)]), .011, .002, .0036, groove=(.010, .0036, .0020)), 'armor', pb)
    r.add(P.bolts_on(d, [(.80, .125), (.80, -.125), (.76, .345), (.76, -.345)], .0125, 'hex', h=.0132), None, pb)
    r.add(lathe([(0, -.030), (.088, -.030), (.088, .004, .003), (.080, .012, .003), (.069, .012, .002), (.067, .002, .002), (0, .002)], 48), 'dark', pb, xf=G @ M((.014, 0, .146)))
    r.add(P.hub(.060, .026, 8, 'steel', 'dark', 'light'), None, pb, xf=G @ M((.014, 0, .149)))
    for a in (1, -1):
        r.add(inlay(d, patch(d, .36, a * .250, .080, .092), .015), None, pb)
    r.add(latch(d, .565, 0, .0152, 0, .038, .020), None, pb)
    # lower lames, shingled under the shell
    for a in (1, -1):
        lame = [(.10, a * .355, .008, .012), (.10, a * .415, .008, .016), (.54, a * .425, .008, .018), (.54, a * .365, .008, .008)]
        r.add(plate(d, lame, .007, -.007, .0026, recess=(.008, .002)), 'armor2', pb)
        r.add(P.bolts_on(d, [(.20, a * .400), (.45, a * .405)], .0085, h=.0002), None, pb)
    # carrier arms between shell and drive
    for x in (-.040, .086):
        r.add(bracket([(-.014, -.122, .006), (.124, -.128, .010), (.142, 0, .02), (.124, .128, .010), (-.014, .122, .006), (.060, .058, .02), (.064, 0, .02), (.060, -.058, .02)], .009, .002), 'dark', pb, xf=G @ M((0, 0, x)))


def upperarm(r, S):
    b, F, L, sj = 'upperarm_L', S.frame('upperarm_L'), S.length('upperarm_L'), S.head('upperarm_L')
    r.add(lathe([(0, -.050), (.030, -.046, .006), (.052, -.018, .016), (.052, .018, .016), (.030, .046, .006), (0, .050)], 48), 'chrome', b, xf=M(sj) @ M(rot=(90, 0, 0)))
    # fork that grips the ball, then the strut
    for q in (J, JM):
        r.add(bracket([(-.034, -.030, .026), (.034, -.030, .026), (.044, .030, .012), (.036, .110, .010), (-.036, .110, .010), (-.044, .030, .012)], .014, .003, [(0, 0, .016)]), 'frame', b, xf=F @ q @ M((0, 0, .047)))
        with coarse():
            r.add(P.hub(.026, .013, 5), None, b, xf=F @ q @ M((0, 0, .054)))
    with coarse():
        r.add(P.strut(S, b, .068, .074, (.14, .86), .78))
    a = Loft([box8(L * .22, .124, .126, .46, .016, -.004), box8(L * .42, .160, .158, .42, .022, -.006), box8(L * .66, .158, .162, .42, .022, -.012), box8(L * .87, .122, .136, .46, .018, -.018)], F, .02)
    r.add(plate(a, [(.16, .585, .008, .014), (.16, .925, .008, .014), (.50, .980, .008), (.98, .890, .008, .016), (.98, .610, .008, .016), (.50, .535, .008)], **{**PL, 'lift': .004}), 'armor', b)
    r.add(plate(a, [(.27, .680, .006, .008), (.27, .840, .006, .008), (.68, .815, .006, .010), (.68, .700, .006, .010)], .005, .0135, .002, recess=(.006, .0018)), 'armor2', b)
    r.add(P.bolts_on(a, [(.25, .625), (.25, .890), (.84, .655), (.84, .855)], .0105, h=.0135), None, b)
    # biceps cover: dark, split by a visible twin cylinder
    r.add(plate(a, [(.10, .045, .008, .010), (.10, .200, .008, .012), (.70, .185, .008, .014), (.70, .060, .008, .010)], .0075, .002, .0026, recess=(.009, .0022)), 'armor2', b)
    r.add(plate(a, [(.10, .265, .008, .010), (.10, .420, .008, .012), (.70, .405, .008, .014), (.70, .285, .008, .010)], .0075, .002, .0026, recess=(.009, .0022)), 'armor2', b)
    r.add(P.bolts_on(a, [(.20, .085), (.20, .165), (.62, .100), (.62, .150)], .0085, h=.0100), None, b)
    r.add(carrier(a, [(.25, .640), (.25, .870), (.80, .680), (.80, .830), (.20, .12), (.62, .13), (.20, .34), (.62, .34)], .034, .022, .009), None, b)
    r.add(P.cable([F @ Vector((.056, -.020, L * .13)), F @ Vector((.074, -.022, L * .30)), F @ Vector((.062, -.018, L * .60)), F @ Vector((.036, -.010, L * .82))], .0085, 'corrugated'), None, b)
    # elbow: axle, triceps cylinder, guard on the forearm
    e, G, LF = 'forearm_L', S.frame('forearm_L'), S.length('forearm_L')
    with coarse(36, .8):
        r.add(P.hinge(.052, .150, b, e, light=None, bolts=8), xf=G @ J)
    r.add(ram(S, 'elbow', .0180, .170, .200))
    r.add(P.lug(S.acts['elbow'][0], F @ Vector((-.016, 0, L * .30)), .018, .015), None, b)
    r.add(P.lug(S.acts['elbow'][1], G @ Vector((-.022, 0, LF * .24)), .018, .015), None, e)
    for m, k in ((-.040, .0085), (.040, .0068)):
        r.add(hose([F @ Vector((.024, m, L * .62)), F @ Vector((.050, m * 1.05, L * .84)), G @ Vector((.064, m * 1.05, LF * .05)), G @ Vector((.040, m * .9, LF * .27))], k, (b, e), 'corrugated' if m < 0 else 'braided'))


def forearm(r, S):
    b, F, L = 'forearm_L', S.frame('forearm_L'), S.length('forearm_L')
    with coarse():
        r.add(P.strut(S, b, .070, .078, (.12, .92), .82))
    # gauntlet grows towards the fist
    f = Loft([box8(L * .12, .130, .156, .46, .022, -.026), box8(L * .32, .188, .200, .42, .028, -.020), box8(L * .60, .268, .250, .36, .032, -.004),
              box8(L * .84, .290, .264, .36, .034), box8(L * .985, .264, .238, .42, .030)], F, .02)
    r.lofts['f'] = f
    # outer shell with the coil bay
    bay = [(.27, .690, .007, .010), (.27, .810, .007, .010), (.64, .820, .007, .010), (.64, .680, .007, .010)]
    outer = [(.02, .620, .010, .020), (.02, .880, .010, .020), (.24, .968, .010), (.785, .968, .010, .010), (.785, .532, .010, .010), (.24, .532, .010)]
    r.add(plate(f, outer, .011, .004, .004, groove=(.011, .0040, .0022), holes=[bay]), 'armor', b)
    r.add(P.bolts_on(f, [(.075, .665), (.075, .835), (.72, .575), (.72, .925), (.30, .590), (.30, .910)], .0120, h=.0155), None, b)
    # coil bay: tray, two windings, recoil cylinder between them
    n = f.normal(.45, .75)
    at = lambda u, v, h: Vector(f.point(u, v, h))
    tray = f.frame(.455, .75, -.022)
    r.add(prism([(p[0], p[1]) for p in octa(.126, .082, .008)], .004, .001), 'black', b, xf=tray)
    r.add(bracket(octa(.128, .078, .010), .012, .0016, [octa(.112, .062, .008, .003)]), 'dark', b, xf=f.frame(.455, .75, .001))
    for v in (.727, .773):
        z = at(.60, v, -.010) - at(.31, v, -.010)
        r.add(coil(.0118, z.length, 9, .006), None, b, xf=look(at(.31, v, -.010), z))
    a0, a1 = at(.29, .75, .000), at(.62, .75, .000)
    r.add(lathe([(0, 0), (.0066, 0, .001), (.0066, .058, .001), (.0050, .061), (0, .061)], 20), 'dark', b, xf=look(a0, a1 - a0))
    r.add(lathe([(0, .05), (.0040, .05), (.0040, .092), (.0062, .093, .001), (.0062, .100, .001), (0, .100)], 20), 'chrome', 'x_recoil_L', 'arm_L', xf=look(a0, a1 - a0))
    # hazard cuff: four segments with gaps, the only striped part
    for v0, v1 in ((.545, .955), (.985, 1.235), (.265, .515)):
        r.add(plate(f, rect(.815, .985, v0, v1, .008, .010), .012, .004, .0040), 'hazard', b)
        r.add(P.bolts_on(f, [(.90, v0 + .028), (.90, v1 - .028)], .0115, 'hex', h=.0165), None, b)
    # the cuff is a closed ring: liner under the segments and a wiper seal around the wrist bearing
    r.add(sleeve(f, .795, .992, .006, -.004, .0022), 'dark', b)
    nv = 28 if Q.radial < 1 else 128
    fi = F.inverted()
    O = np.array([fi @ Vector(q) for q in f.point(np.full(nv, .975), np.arange(nv) / nv, -.003)])
    an = np.arctan2(O[:, 1], O[:, 0])
    ringp = lambda k, z: np.c_[O[:, 0] * (1 - k) + .1155 * np.cos(an) * k, O[:, 1] * (1 - k) + .1060 * np.sin(an) * k, np.full(nv, z)]
    rows = [ringp(0, L * .945), ringp(.10, L * .972), ringp(.42, L * .980), ringp(.55, L * .968), ringp(.90, L * .962), ringp(1.0, L * .945)]
    if Q.radial < 1:
        rows = rows[1:]
    s = Geo(np.concatenate(rows), [(i * nv + j, i * nv + (j + 1) % nv, (i + 1) * nv + (j + 1) % nv, (i + 1) * nv + j) for i in range(len(rows) - 1) for j in range(nv)])
    q = s.f[nv + 2]
    if np.cross(s.v[q[1]] - s.v[q[0]], s.v[q[2]] - s.v[q[0]])[2] < 0:
        s.f = [k[::-1] for k in s.f]
    r.add(s.xf(F), 'rubber', b)
    r.add(inlay(f, patch(f, .15, .75, .046, .100), .015), None, b)
    r.add(slot(f, .15, .75, .005, .050, .0165), None, b)
    for v in (.610, .890):
        r.add(slot(f, .52, v, .050, .006, .015), None, b)
    for q in (1, -1):
        r.add(weld(f, [(.20, .75 + q * .175), (.20, .75 + q * .090), (.045, .75 + q * .060)], .0150), None, b)
    r.add(latch(f, .56, .125, .0125, 90, .040, .019), None, b)
    # thumb side, inside and rear plates
    r.add(plate(f, [(.06, -.075, .008, .014), (.06, .075, .008, .014), (.30, .118, .008), (.785, .118, .008, .010), (.785, -.018, .008, .006), (.36, -.018, .008, .006), (.30, -.006, .006), (.26, -.006, .006)], .0085, .003, .0030, **{'groove': (.0085, .0031, .0017)}), 'armor2', b)
    r.add(plate(f, [(.10, .165, .008, .014), (.10, .350, .008, .014), (.30, .400, .008), (.785, .400, .008, .010), (.785, .140, .008, .010), (.30, .140, .008)], .0095, .003, .0034, groove=(.0095, .0034, .0019), holes=[cut(f, .46, .262, .052, .066)]), 'armor', b)
    r.add(louvre(f, .46, .262, .070, .056, 5, .0125), None, b)
    r.add(P.bolts_on(f, [(.16, .200), (.16, .315), (.72, .172), (.72, .370)], .0100, h=.0130), None, b)
    # elbow guard: pointed wedge over the olecranon side
    g = Loft([box8(-L * .10, .070, .084, .5, .012, -.052), box8(L * .06, .100, .110, .44, .016, -.052), box8(L * .34, .086, .110, .44, .016, -.066)], F, .012)
    r.add(plate(g, [(.42, .372, .008, .010), (.42, .628, .008, .010), (.94, .640, .008, .014), (.94, .360, .008, .014)], .010, .004, .0036, groove=(.009, .0034, .0019)), 'armor2', b)
    r.add(plate(f, [(.36, .432, .008, .010), (.36, .508, .008, .010), (.785, .508, .008), (.785, .424, .008)], .0075, .002, .0026, recess=(.008, .002)), 'armor2', b)
    r.add(P.standoffs(f, [(.075, .665), (.075, .835), (.72, .575), (.72, .925), (.16, .200), (.16, .315), (.72, .172), (.72, .370), (.12, 0)], .030, .014), None, b)
    # rolling cuff ring and wrist
    t = 'forearm_twist_L'
    r.add(lathe([(.070, L * .86), (.107, L * .88, .003), (.107, L * .965, .003), (.100, L * .980, .003), (.070, L * .980)], 56), 'steel', t, xf=F @ Matrix.Diagonal((1.05, .96, 1, 1)))
    r.add(P.bellows(F @ Vector((0, 0, L * .97)), F @ Vector((0, -.008, L + .036)), (t, 'hand_L'), (.106, .096), 5, .10, (.094, .078)), module='arm_L')
    r.add(lathe([(.080, .020), (.100, .020, .003), (.1035, .025, .003), (.1035, .037, .003), (.100, .042, .003), (.080, .042)], 56), 'steel', 'hand_L', xf=S.frame('hand_L') @ M((0, -.008, 0)) @ Matrix.Diagonal((1.0, .84, 1, 1)))


# ------------------------------------------------------------------- the glove
TURN = Matrix(((0, 1, 0, 0), (-1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))


def segment(L, r0, r1, bone, kind, w, root=False):
    """One finger segment along +Z, axle along X, back of the finger towards -Y. A steel drum turns
    between two dark cheeks at every joint; the armour stops short of it, so the hinge shows."""
    g = Group()
    n = 18 if Q.radial < 1 else 72
    X = M(rot=(0, 90, 0))
    drum = lambda r, b: geo.lathe([(0, -b), (r, -b), (r, b), (0, b)], n, False) if Q.radial < 1 else \
        lathe([(0, -b), (r * .94, -b), (r, -b * .88, r * .04), (r, -b * .24, r * .03), (r * .93, -b * .16, r * .03), (r * .93, b * .16, r * .03), (r, b * .24, r * .03), (r, b * .88, r * .04), (r * .94, b), (0, b)], n)
    rb = r0 * (1.10 if root else 1.0)
    with coarse(), form(groove=False):
        g.add(drum(rb, w * (.30 if root else .25)), 'steel', xf=X)
        end = L if kind == 'tip' else L - r1 * .70
        core = Loft([box8(r0 * .55, r0 * 1.20, w * .56, .4, r0 * .3), box8(L * .5, r0 * 1.34, w * .80, .4, r0 * .3), box8(end, r1 * 1.24, w * (.74 if kind == 'tip' else .82), .4, r1 * .3)], TURN, .004)
        # in this loft v=0 faces the back of the finger (-y), .5 the palm
        g.add(body(core, bevel=.0022), 'frame')
        if Q.grooves:
            g.add(plate(core, rect(.12, .88, .40, .60, .003, .003), .0034, -.0005, .0012), 'rubber')
        if kind != 'tip':                                     # fork that holds the next drum, with pin heads
            for s in (1, -1):
                c = [(0, -w * .085), (r1 * .95, -w * .085), (r1 * .95, w * .085), (0, w * .085)] if Q.radial < 1 else \
                    [(0, -w * .085), (r1 * .95, -w * .085, .001), (r1 * .95, w * .060, .0012), (r1 * .84, w * .085, .001), (r1 * .52, w * .085), (r1 * .50, w * .060), (r1 * .24, w * .060), (r1 * .22, w * .095, .001), (0, w * .095)]
                g.add(geo.lathe(c, 16 if Q.radial < 1 else 64, Q.radial >= 1), 'dark', xf=M((s * w * .365, 0, L)) @ M(rot=(0, 90 * s, 0)))
    t = {'near': .0085, 'mid': .0072, 'tip': .0060}[kind]
    top = {'near': (.17 if root else .12, .84), 'mid': (.13, .82), 'tip': (.14, .97)}[kind]
    k0, k1, w1 = {'near': (1.90, 1.80, .93), 'mid': (1.86, 1.74, .90), 'tip': (1.80, 1.26, .74)}[kind]
    with form(crisp=1.0, groove=False), coarse(26):
        shell = Loft([box8(-r0 * .24, r0 * k0 * .97, w * .92, .40, r0 * .55), box8(L * .22, r0 * (k0 + .10), w * .97, .38, r0 * .60), box8(L * .62, r0 * k0, w * .96, .38, r0 * .55),
                      box8(L * (1.0 if kind != 'tip' else 1.04), r1 * k1, w * w1, .44, r1 * .50)], TURN, .008)
        side = .235 if kind != 'tip' else .220
        m = {'near': 'armor2', 'mid': 'armor_hit', 'tip': 'armor2'}[kind]
        g.add(plate(shell, sym([(top[0], side * .94, .004, .006), (top[1], side * .94, .004, .008)]), t, -t * .55, .0026), m)
        if kind == 'near':                                    # hardened strike pad, bolted to the back
            g.add(plate(shell, sym([(top[0] + .06, .130, .004, .006), (.76, .118, .004, .009)]), .0066, t * .43, .0030), 'knuckle')
            if Q.grooves:
                g.add(P.bolts_on(shell, [(top[0] + .14, 0), (.68, 0)], .0062, 'socket', h=t * .43 + .0066), None)
    return Group([(a, m, bone) for a, m, _ in g.items])


def fork(r, S, F, b, K, c, sp, rr):
    """The five forged prongs of the palm. Every first finger drum turns between two of them."""
    fi, YZ = F.inverted(), Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    j = [fi @ S.head(f'{f}_01_L') for f in ('index', 'middle', 'ring', 'pinky')]
    A = S.p['palm']
    e = [j[0] + (j[0] - j[1]) * .5] + [(p + q) / 2 for p, q in zip(j, j[1:])] + [j[3] + (j[3] - j[2]) * .5]
    for i, q in enumerate(e):
        rc, y0, outer = rr * .98, c * K, i in (0, 4)
        t = sp * (.22 if outer else .36)
        x = q.x - (sp * .07 if i == 0 else -sp * .07 if i == 4 else 0)
        p = [(y0 - .036, A * .66, .006), (y0 + .034, A * .66, .006), (q.y + rc, q.z - rc * .35, .010), (q.y + rc, q.z + rc * .42, .010), (q.y + rc * .42, q.z + rc, .010), (q.y - rc * .42, q.z + rc, .010), (q.y - rc, q.z + rc * .42, .010)]
        r.add(bracket(p, t, .0026), 'dark', b, xf=F @ M((x, 0, 0)) @ YZ)
        if outer:                                             # pin head
            r.add(P.bolt(.026, 'hex'), None, b, xf=F @ M((x + math.copysign(t / 2, x), q.y, q.z), (0, 90 if x > 0 else -90, 0)))


def glove(r, S):
    b, F, p = 'hand_L', S.frame('hand_L'), S.p
    A, sp = p['palm'], p['finger_spread']
    rr = sp * .47
    K = sp / .050
    kb = lambda z, d, w, ch, q, x=0, y=0: box8(z, d * K, w * K, ch, q * K, x, y * K)
    # palm casting: sits towards the back of the hand so that the fist can close
    c = -.022
    B = Loft([kb(.004, .130, .066, .42, .010, 0, c + .004), kb(A * .28, .176, .070, .38, .012, 0, c), kb(A * .62, .198, .066, .36, .012, 0, c), kb(A * .74, .190, .052, .36, .010, 0, c + .002)], F, .015)
    r.add(body(B, bevel=.004), 'frame', b)
    fork(r, S, F, b, K, c, sp, rr)
    r.add(plate(B, rect(.10, .84, .055, .235, .008, .008), .006, -.001, .002, groove=(.007, .0031, .0017)), 'rubber', b)
    r.add(plate(B, rect(.10, .84, .262, .440, .008, .008), .006, -.001, .002, groove=(.007, .0031, .0017)), 'rubber', b)
    # back of the hand: heavy raised shell in two steps
    H = Loft([kb(-.012, .150, .090, .46, .016, 0, c - .004), kb(A * .22, .204, .112, .42, .020, 0, c - .008), kb(A * .60, .222, .118, .40, .022, 0, c - .010), kb(A * .80, .218, .108, .42, .020, 0, c - .008)], F, .015)
    r.lofts['H'] = H
    back = [(.03, .600, .008, .014), (.03, .900, .008, .014), (.34, .985, .008), (.955, .985, .008, .008), (.955, .515, .008, .008), (.34, .515, .008)]
    with form(corner=2):
        r.add(plate(H, back, .011, .001, .0040, groove=(.011, .0040, .0022)), 'armor_hit', b)
    r.add(plate(H, [(.26, .652, .006, .010), (.26, .848, .006, .010), (.78, .870, .006, .010), (.78, .630, .006, .010)], .0065, .0115, .0026), 'armor_hit', b)
    r.add(P.bolts_on(H, [(.15, .640), (.15, .860), (.84, .565), (.84, .935)], .0115, h=.0125), None, b)
    # knuckle guard: a forged bar with one lobe over every knuckle. It sits on the hand's
    # back shell, pushes on two dampers and is held by an arm at each end
    KX = F @ Matrix(((0, 0, -1, .108 * K), (-1, 0, 0, (c - .050) * K), (0, 1, 0, A * .945), (0, 0, 0, 1)))     # X out of the back, Y along the hand, Z index to pinky
    end = .216 * K

    def bar(z, d, w, ch=.44, q=.020):
        return box8(z, d, w, ch, q, d / 2 - .046, w / 2 - .034)
    z0 = .108 * K - sp * 1.5
    zs = [0, .008] + [z0 + sp * (i + t) for i in range(4) for t in ((-.36, -.18, 0, .18, .36) if Q.radial < 1 else (-.36, -.24, -.12, 0, .12, .24, .36)) ]
    zs = sorted([*zs, *(z0 + sp * (i + .5) for i in range(3)), end - .008, end])
    rows = []
    for z in zs:                                              # smooth lobes: a cosine at finger pitch
        u = (z - z0) / sp
        q = (.5 + .5 * math.cos(2 * math.pi * u)) ** .8 if -.5 < u < 3.5 else 0
        e = min(1, z / .012, (end - z) / .012)
        rows.append(bar(z, .056 + .012 * e + .019 * q, .046 + .008 * e + .016 * q, .44, .022))
    with form(crisp=1.0):
        k = Loft(rows, KX, .005)
        with quality(Q.name, turn=18.0, span=.04, small=Q.small, radial=Q.radial) if Q.radial < 1 else quality(Q.name):
            r.add(body(k, bevel=.0050), 'knuckle', b)
    for i in range(4):
        z = .108 * K - sp * (1.5 - i)
        with quality(Q.name, turn=Q.turn, span=Q.span, small=min(Q.small, .012), radial=Q.radial):
            r.add(P.bolt(.0150, 'socket'), None, b, xf=KX @ M((.0395, .002, z), (0, 90, 0)))
    for x in (.080 * K, -.080 * K):
        q0, q1 = F @ Vector((x, (c - .034) * K, A * .62)), F @ Vector((x, (c - .040) * K, A * .88))
        r.add(lathe([(0, 0), (.0115, 0, .002), (.0115, (q1 - q0).length, .002), (0, (q1 - q0).length)], 20), 'chrome', b, xf=look(q0, q1 - q0))
    YZ = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))          # outline in Y, Z of the hand; thickness along X
    for x in (.1035 * K, -.1035 * K):
        y0 = (c - .050) * K
        r.add(bracket([(y0 + .030, A * .52, .008), (y0 - .030, A * .56, .012), (y0 - .030, A * .88, .010), (y0 - .022, A * 1.03, .010), (y0 + .022, A * 1.03, .010), (y0 + .034, A * .80, .012)], .012, .0028, [(y0, A * .955, .010)]), 'dark', b, xf=F @ M((x, 0, 0)) @ YZ)
    for i, f in enumerate(('index', 'middle', 'ring', 'pinky')):
        w = sp * (.93, .94, .89, .80)[i]
        rf = rr * (1.0, 1.03, .97, .88)[i]
        for j in (1, 2, 3):
            n = f'{f}_{j:02d}_L'
            q = 1 - .06 * (j - 1)
            r.add(segment(S.length(n), rf * q, rf * q * .95, n, ('near', 'mid', 'tip')[j - 1], w * (1 - .03 * (j - 1)), j == 1), xf=S.frame(n))
    for j in (1, 2, 3):
        n = f'thumb_{j:02d}_L'
        q = 1.24 - .07 * (j - 1)
        # thumb frames: X is the pad side, so the back is -X
        r.add(segment(S.length(n) * (1, 1, 1.42)[j - 1], rr * q, rr * q * .95, n, ('mid', 'near', 'tip')[j - 1], sp * (1.08, 1.10, 1.04)[j - 1]), xf=S.frame(n) @ M(rot=(0, 0, -90)))
    o = S.head('thumb_01_L')
    r.add(lathe([(0, -.034), (.036, -.034, .003), (.036, -.006, .003), (.030, .004, .003), (0, .004)]), 'dark', b, xf=look(o, S.F['thumb_01_L']))


def marks(r, S):
    """Lettering and the bolt mark; every one exists as decal and decal_flip."""
    f, H, d = r.lofts['f'], r.lofts['H'], r.lofts['d']
    r.decal(stencil(f, .715, .75, 'DISCHARGE', .0150, .0158, rot=180), 'forearm_L', both=True)
    r.decal(emblem(H, .52, .75, .074, .0182, rot=180), 'hand_L', both=True)
    r.decal(stencil(d, .36, .258, '01', .048, .0172, rot=90), 'pauldron_L', both=True)
    r.decal(stencil(r.lofts['c'], .68, -.348, 'L-04', .0190, .0178, rot=90), 'shin_L', module='shin_L', both=True)
    r.decal(stencil(r.lofts['t'], .47, -.236, 'KG 420', .0155, .0242, rot=90), 'thigh_L', both=True)


def arms(r, S):
    shoulder(r, S), upperarm(r, S), forearm(r, S), glove(r, S)
