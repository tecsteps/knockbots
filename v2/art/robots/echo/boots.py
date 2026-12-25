"""ECHO's boot (left side; the kit mirrors): a sport shoe built as a machine.

outsole   two pressure rings under heel and toes, replaceable strike pads, lugs between them
midsole   moulded white wedge with a lit pressure cell on both sides
upper     magenta quarter shells over a dark liner, tongue, two ratchet straps, white shell toe on its own hinge
heel      a pack of three leaf springs (x_heel): she stands on it, it opens in the air
ankle     big coil between boot and shin, carried by both bones; ram behind it (act_ankle)
"""
from shape import *


def plan(x0, x1, lat, med, n0, n1, y=0.0):
    """Closed outline of a sole seen from above, front first, then the inner side."""
    c, s = np.cos(_A2), np.sin(_A2)
    n = np.where(c >= 0, n1, n0)
    x = (x0 + x1) / 2 + (x1 - x0) / 2 * np.sign(c) * np.abs(c) ** (2 / n)
    w = np.where(s >= 0, np.interp(x, *zip(*med)), np.interp(x, *zip(*lat)))
    return np.c_[x, y + np.sign(s) * w * np.abs(s) ** (2 / n)]


_A2 = np.arange(1024) * TAU / 1024
LATERAL = [(-.09, .052), (-.03, .056), (.03, .056), (.10, .071), (.15, .078), (.20, .073), (.25, .058)]
MEDIAL = [(-.09, .051), (-.03, .053), (.03, .049), (.10, .062), (.15, .070), (.20, .069), (.25, .058)]
low = lambda x: .0150 + .016 * np.clip((x - .195) / .065, 0, 1) ** 2 + .010 * np.clip((-.055 - x) / .034, 0, 1) ** 2
high = lambda x: np.interp(x, [-.09, -.04, .03, .10, .15, .20, .262], [.076, .073, .063, .055, .052, .052, .056])


def inset(P, d):
    q = np.linspace(0, len(P), len(P), endpoint=False)
    T = np.roll(P, -4, 0) - np.roll(P, 4, 0)
    T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9)
    return P - np.c_[T[:, 1], -T[:, 0]] * d


def wedge(O, rows, z0=low, z1=high):
    """Body between two height curves. rows = [(t 0..1, inset)]."""
    out = []
    for t, d in rows:
        P = inset(O, d)
        out.append(np.c_[P, z0(P[:, 0]) * (1 - t) + z1(P[:, 0]) * t])
    f = Form.__new__(Form)
    S = np.stack(out)
    t = np.array([r[0] for r in rows], float)
    f.t = t
    f.sign = 1
    from shape import _spline
    f._table(_spline(t, S, np.linspace(0, 1, f.NU)))
    return f


def pressure_ring(r):
    """Under the sole, local Z down: tread ring, lit groove, strike pad with three screws."""
    g = Group()
    g.add(lathe([(r * .98, .0), (r, .0135, .0016), (r * .80, .0135, .0016), (r * .78, .003)], 72), 'tread')
    g.add(lathe([(r * .80, .0020), (r * .80, .0046, .0006), (r * .56, .0046, .0006), (r * .56, .0020)], 64), 'light')
    if Q.radial >= 1:
        for z in (.63, .72):
            g.add(lathe([(r * z - .0012, .0040), (r * z - .0012, .0058, .0004), (r * z + .0012, .0058, .0004), (r * z + .0012, .0040)], 64), 'dark')
    g.add(lathe([(r * .55, .003), (r * .55, .0135, .0020), (r * .30, .0135, .0016), (r * .28, .0100, .001), (0, .0100)], 56), 'tread')
    g.add(P.around(P.bolt(.0060, 'socket', washer=False), 3, r * .14), None, xf=M((0, 0, .0092)))
    return g


KX, KY, KZ = 1.15, 1.27, 1.24                                         # the shoe is drawn at shoe size and built larger; ankle at .165 there


class Scaled:
    """Robot whose parts are given in the shoe's own size around the point below the ankle."""
    def __init__(self, r, y):
        self.r, self.lofts = r, r.lofts
        self.m = Matrix.Translation((0, y, 0)) @ Matrix.Diagonal((KX, KY, KZ, 1)) @ Matrix.Translation((0, -y, 0))

    def add(self, part, mat=None, bone=None, module=None, xf=None):
        g = Group().add(part, mat, bone, xf)
        out = Group()
        for q, m, b in g.items:
            out.items.append((q.xf(self.m), m, Flex(b[0], b[1], self.m @ Vector(b[2]), self.m @ Vector(b[3])) if isinstance(b, Flex) else b))
        return self.r.add(out, module=module)


def boot(r0, S):
    a = S.head('foot_L')
    b, tb, y = 'foot_L', 'toe_L', a.y
    r = Scaled(r0, y)
    X0, XB, X1 = -.088, .150, .262
    down = lambda x, z: M((x, y, z), (180, 0, 0))
    # ---- midsole
    prof = [(0, .0060), (.10, .0016), (.30, .0), (.55, .0008), (.80, .0036), (.93, .0066), (1, .0100)]
    m0 = wedge(plan(X0, XB - .002, LATERAL, MEDIAL, 2.7, 9, y), prof)
    m1 = wedge(plan(XB + .003, X1, LATERAL, MEDIAL, 9, 2.25, y), prof)
    r.lofts['mid'] = m0
    r.add(body(m0, 0, 1, .003), 'white_leg', b)
    r.add(body(m1, 0, 1, .003), 'white_leg', tb)
    for v in (.75, .25):                                              # lit pressure cell in the heel, seen from both sides
        k = 1 if v == .75 else -1
        c = v + k * .045
        w = m0.dv(.5, c, .036)
        r.add(plate(m0, oval(.24, .76, c - w, c + w, 3.4, 30), .0022, -.0012, .0008, gap=0), 'black', b)
        with coarse(40):
            for i in range(3):
                q = c + (i - 1) * w * .56
                r.add(plate(m0, oval(.37, .63, q - w * .22, q + w * .22, 3.4, 18), .0012, .0012, .0004, gap=0, back=None), 'light', b)
    if Q.grooves:
        for M_, n_ in ((m0, b), (m1, tb)):                            # moulded parting line
            vv = np.linspace(.035, .965, 220) if M_ is m1 else np.linspace(.145, .855, 260)
            for u in (.90,):
                r.add(sweep([M_.point(u, q, .0002) for q in vv], ngon(6, .0009), caps=False), 'black', n_)
    # ---- outsole
    ob = wedge(plan(X0 + .004, XB - .004, LATERAL, MEDIAL, 2.7, 9, y), [(0, .0036), (.5, .0016), (1, .0036)], lambda x: low(x) - .006, lambda x: low(x) + .001)
    ot = wedge(plan(XB + .005, X1 - .003, LATERAL, MEDIAL, 9, 2.25, y), [(0, .0036), (.5, .0016), (1, .0036)], lambda x: low(x) - .006, lambda x: low(x) + .001)
    r.add(body(ob, 0, 1, .001), 'tread', b), r.add(body(ot, 0, 1, .001), 'tread', tb)
    with coarse(24):
        r.add(pressure_ring(.0400), None, b, xf=down(-.034, .0135))
        r.add(pressure_ring(.0440), None, tb, xf=down(.200, .0135))
    with coarse(40):
        for x in (.030, .062, .094, .126):                            # lugs between the rings, chevrons to the front
            wl, wm = float(np.interp(x, *zip(*LATERAL))), float(np.interp(x, *zip(*MEDIAL)))
            for w, s in ((wl, -1), (wm, 1)):
                p = [(x - .010, s * .003), (x + .010, s * .003), (x + .002, s * (w - .009)), (x - .018, s * (w - .009))]
                r.add(slab([(q[0], q[1] + y, .002) for q in (p if s > 0 else p[::-1])], .012, .0014), 'tread', b, xf=M((0, 0, .0062)))
    # ---- upper
    A = Matrix(((0, 0, 1, 0), (0, -1, 0, y), (1, 0, 0, 0), (0, 0, 0, 1)))           # X up, Z forward, +Y outwards
    zc = .086
    row = lambda x, top, wl, wm, nf=2.15: ring(x, top - zc, zc - .048, wl, wm, nf=nf, nb=3.0, x=zc, k=18)
    up = Form([row(x, h, l, m) for x, h, l, m in ((-.090, .108, .020, .020), (-.083, .136, .039, .038), (-.062, .172, .050, .048), (-.022, .190, .0540, .0515), (.020, .183, .0535, .0490), (.060, .160, .0560, .0500), (.100, .131, .0635, .0560), (.144, .106, .0700, .0630))], A)
    r.lofts['up'] = up
    X = lambda x: float(np.interp(x, np.linspace(-.090, .144, 200), np.linspace(0, 1, 200)))
    with coarse(36):
        r.add(body(inner(up, .0015), 0, 1, .004), 'core', b)
    U = lambda e: [(X(x), v) for x, v in e]
    # quarters: one shell a side, open in front for the tongue
    for s in (1, -1):
        o = line(U([(-.078, s * .035), (-.040, s * .040), (.000, s * .098), (.050, s * .120), (.096, s * .128), (.139, s * .115)]), U([(.139, s * .115), (.141, s * .24), (.139, s * .365)]), U([(.139, s * .365), (.03, s * .372), (-.060, s * .350)]), U([(-.060, s * .350), (-.078, s * .24), (-.084, s * .13), (-.078, s * .035)]), r=.006)
        e = U([(-.052, s * .02), (-.030, s * .14), (-.018, s * .26), (-.016, s * .40)])
        rear, front = cut(o, e, .0030 / .234)
        r.add(armour(up, front, thickness=.0072, bevel=.0032), 'armor_leg', b)
        r.add(shell(up, rear, thickness=.0072, bevel=.0032), 'white_leg', b)
        if s == 1:
            r.add(slits(up, X(.060), s * .245, 4, .0095, l=.030, h=.0112), None, b)
    # tongue and vamp under the straps
    o = line(U([(.018, -.090), (.012, 0), (.018, .090)]), U([(.018, .090), (.06, .108), (.10, .116), (.137, .100)]), U([(.137, .100), (.140, 0), (.137, -.100)]), U([(.137, -.100), (.10, -.116), (.06, -.108), (.018, -.090)]), r=.005)
    r.add(armour(up, o, thickness=.0040, lift=.0015), 'armor2', b)
    if Q.grooves:
        for x in (.040, .052, .064, .100, .112):
            r.add(plate(up, oval(X(x - .0022), X(x + .0022), -.070, .070, 4, 24), .0014, .0050, .0005, back=None), 'rubber', b)
    for x, w in ((.034, .0125), (.082, .0125)):                       # straps with a ratchet buckle outside
        o = line(U([(x - w - .004, -.225), (x - w, -.10), (x - w, .10), (x - w - .004, .235)]), U([(x - w - .004, .235), (x + w - .004, .235)]), U([(x + w - .004, .235), (x + w, .10), (x + w, -.10), (x + w - .004, -.225)]), U([(x + w - .004, -.225), (x - w - .004, -.225)]), r=.004)
        r.add(plate(up, o, .0042, .0118, .0014, gap=.0004), 'white_leg', b)
        with coarse(30):
            r.add(latch(up, X(x - .002), .205, .0158, 90, .044, .022), None, b)
        if Q.grooves:
            for k in range(7):
                r.add(plate(up, U([(x - w * .55, -.02 - k * .014), (x + w * .55, -.02 - k * .014), (x + w * .55, -.014 - k * .014), (x - w * .55, -.014 - k * .014)]), .0010, .0158, .0003, back=None), 'black', b)
    # shell toe on its own hinge
    zt = .080
    row = lambda x, top, wl, wm, lo=.047: ring(x, top - zt, zt - lo, wl, wm, nf=2.2, nb=3.0, x=zt, k=18) if top > zt else ring(x, (top - lo) / 2, (top - lo) / 2, wl, wm, nf=2.2, nb=2.6, x=(top + lo) / 2, k=18)
    tp = Form([row(x, h, l, m) for x, h, l, m in ((.156, .1040, .0705, .0635), (.182, .0985, .0700, .0650), (.210, .0870, .0635, .0615), (.234, .0725, .0500, .0500), (.249, .0615, .0330, .0330), (.256, .0555, .0140, .0140))], A)
    r.lofts['toe'] = tp
    with coarse(36):
        r.add(body(inner(tp, .001), 0, 1, .003), 'core', tb)
    r.add(sleeve(tp, .035, .985, .0062, .002, .0026), 'white_leg', tb)
    if Q.grooves:                                                     # ribs of the toe cap
        for k in range(4):
            v = np.linspace(-.20, .20, 60)
            r.add(sweep([tp.point(.30 + k * .10, q, .0080) for q in v], ngon(8, .0013), caps=False), 'white_leg', tb)
    with coarse(50):                                                  # rubber gaiter over the toe hinge
        r.add(P.bellows(Vector((XB - .010, y, .072)), Vector((XB + .012, y, .072)), (b, tb), (.026, .064), 2, .08, (.025, .063), front=(0, 0, 1)), module='leg_L')
    # ---- collar: padded rim, higher at the back and in front
    n = 72 if Q.radial >= 1 else 26
    q = np.arange(n) * TAU / n
    C = np.c_[-.004 + .0560 * np.cos(q), y + .0500 * np.sin(q), .1890 + .0075 * np.cos(2 * q) - .004 * np.cos(q)]
    r.add(sweep(C, [(.0115 * x, .0135 * z) for x, z in ngon(16 if Q.radial >= 1 else 7, 1)], closed=True), 'rubber', b)
    # ---- heel spring
    hb, w = 'x_heel_L', .054
    r.add(bracket([(-.110, .100, .006), (-.076, .096, .004), (-.070, .132, .004), (-.096, .138, .008), (-.112, .126, .006)], w + .014, .0024), 'frame', b, xf=Matrix(((1, 0, 0, 0), (0, 0, 1, y), (0, 1, 0, 0), (0, 0, 0, 1))))
    n = 36 if Q.radial >= 1 else 13
    for k, (off, end, th, ww) in enumerate(((0, 1.0, .0046, 1.0), (.0054, .80, .0040, .92), (.0102, .58, .0036, .84))):
        c = [(-.090, .1185), (-.116, .1230), (-.143, .1120), (-.157, .0830), (-.151, .0500), (-.130, .0240), (-.100, .0095), (-.086, .0075)]
        P_ = curve([(x, 0, z) for x, z in c], 6)
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P_, axis=0), axis=1))]
        s = np.linspace(0, d[-1] * end, n)
        P_ = np.c_[[np.interp(s, d, P_[:, i]) for i in range(3)]].T
        T = np.gradient(P_, axis=0)
        T /= np.linalg.norm(T, axis=1, keepdims=True)
        N_ = np.c_[T[:, 2], 0 * T[:, 0], -T[:, 0]]                    # to the inside of the C
        N_ *= np.sign(N_[n // 2] @ np.array([1, 0, 0]))
        P_ = P_ + N_ * off + (0, y, 0)
        e = .0010
        h, g = th / 2, w * ww / 2
        r.add(sweep(P_, [(-h, -g + e), (-h + e, -g), (h - e, -g), (h, -g + e), (h, g - e), (h - e, g), (-h + e, g), (-h, g - e)] if Q.radial >= 1 else [(-h, -g), (h, -g), (h, g), (-h, g)], up=(0, 1, 0)), 'steel', hb)
    for x, z, k in ((-.1475, .1055, 38), (-.1535, .0660, 100)):         # clips that hold the pack
        r.add(slab([(-.007, -.0335, .002), (.007, -.0335, .002), (.007, .0335, .002), (-.007, .0335, .002)], .020, .0016), 'dark', hb, xf=M((x + .004, y, z), (0, k, 0)))
    r.add(slab([(-.128, -.030, .010), (-.092, -.030, .004), (-.092, .030, .004), (-.128, .030, .010)], .0085, .0018), 'tread', hb, xf=M((.004, y, .0052)))
    for q in (.017, -.017):
        r.add(P.bolt(.011, 'hex'), None, b, xf=M((-.100, y + q, .1335), (0, -14, 0)))
    # ---- ankle: axle in the boot, coil seat, spring
    r = r0
    F, L = S.frame('shin_L'), S.length('shin_L')
    r.add(lathe([(0, -.031), (.024, -.031, .003), (.029, -.020, .004), (.029, .020, .004), (.024, .031, .003), (0, .031)], 48), 'steel', b, xf=M(a, (90, 0, 0)))
    c0, c1 = a + Vector((0, 0, .030)), F @ Vector((0, 0, L * .645))
    r.add(lathe([(.020, -.010), (.067, -.010, .002), (.067, .0, .002), (.0345, .0015, .001), (.0325, .010, .002), (.020, .010)], 56), 'dark', b, xf=M(c0))
    r.add(spring(c0, c1, .0560, .0155, 3.2, (b, 'shin_L')), module='leg_L')
    # ram behind the coil
    r.add(P.actuator(S, 'ankle', .0105, .50), None)
    e = S.acts['ankle'][1]
    for k in (.0125, -.0125):
        r.add(bracket([(-.012, -.030, .004), (.010, -.030, .004), (.010, .008, .008), (-.010, .010, .008)], .005, .0012), 'frame', b, xf=Matrix(((1, 0, 0, e.x), (0, 0, 1, e.y + k), (0, 1, 0, e.z), (0, 0, 0, 1))))
