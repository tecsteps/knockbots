"""RONIN's skull, mask, neck guard and war hat."""
import glow
from lac import *

HAT = 'x_brace_hat'                                                        # stem 'brace' = keyed in the engine
BRIM = .272                                                                # radius of the brim
RISE = .166                                                                # brim above the head bone
TILT = 5.0                                                                 # degrees, brim down in front
NOTCH = math.radians(-47)                                                  # the old cut in the brim


def hat_frame(S):
    o = S.head('head')
    return Matrix.Translation(o + Vector((.008, 0, RISE))) @ Matrix.Rotation(math.radians(TILT), 4, 'Y')


def skull(r, S):
    b, o = 'head', S.head('head')
    F = Matrix.Translation(o)
    q = [(-.022, .070, .030, .030), (.004, .092, .062, .052), (.040, .106, .086, .068), (.082, .110, .100, .0755), (.120, .106, .108, .0770), (.158, .094, .108, .0735), (.192, .070, .094, .060), (.214, .040, .064, .038), (.224, .016, .030, .016)]
    h, uz = column([(z, dict(front=f, back=k, left=w, nf=1.9, nb=2.2, k=20)) for z, f, k, w in q], F)
    U = lambda e: [(uz(z), v) for z, v in e]
    r.lofts['h'] = h
    hi = inner(h, .005)
    r.add(body(hi, 0, 1, .004), 'iron', b)
    # skull cap: two pressed halves, mostly in the shade of the hat
    r.add(lame(h, line(U([(.126, .012), (.128, .10), (.120, .20), (.108, .30), (.104, .40), (.104, .488)]), U([(.104, .488), (.200, .486)]), U([(.200, .486), (.212, .25), (.200, .014)]), U([(.200, .014), (.126, .012)]), r=.004), rim=False, lift=.001, thickness=.0045), 'armor2', b, mirror=True)
    # visor: a black slot from temple to temple, a blade of light on each side
    r.add(plate(h, line(U([(.072, -.205), (.068, -.10), (.064, 0), (.068, .10), (.072, .205)]), U([(.078, .205), (.108, .205)]), U([(.108, .205), (.110, .10), (.108, 0), (.110, -.10), (.108, -.205)]), U([(.108, -.205), (.078, -.205)]), r=.003), .0022, -.0030, .0006), 'visor', b)
    e = [(.0815, .026), (.0835, .060), (.0870, .100), (.0915, .146)]
    P_ = np.array(e)
    t = np.linspace(0, 1, 14 if Q.radial >= 1 else 8)
    zz, vv = np.interp(t, [0, .3, .65, 1], P_[:, 0]), np.interp(t, [0, .3, .65, 1], P_[:, 1])
    P3 = np.array([h.point(uz(z), v, .0010) for z, v in zip(zz, vv)])
    r.add(glow.lamp(sweep(P3, [(-.0016, -.0052), (.0016, -.0052), (.0016, .0052), (-.0016, .0052)], up=(0, 0, 1), scale=np.interp(t, [0, .25, .75, 1], [.60, 1, .82, .18])), P3, .0052), 'light', b, mirror=True)
    # brow bar over the slot
    r.add(lame(h, line(U([(.106, -.215), (.104, -.10), (.098, 0), (.104, .10), (.106, .215)]), U([(.106, .215), (.132, .205)]), U([(.132, .205), (.132, 0), (.132, -.205)]), U([(.132, -.205), (.106, -.215)]), r=.004), lift=.0045, thickness=.0065, rim=False), 'ink', b)
    # mask: two cheek plates over a chin guard, breathing slots
    ck = line(U([(.066, .012), (.070, .080), (.075, .150), (.077, .205)]), U([(.077, .205), (.050, .215), (.020, .190)]), U([(.020, .190), (.022, .130), (.036, .060), (.046, .012)]), U([(.046, .012), (.066, .012)]), r=.004)
    r.add(lame(h, ck, lift=.0055, thickness=.0060, groove=(.0042, .0020, .0012)), 'menpo', b, mirror=True)
    ch = line(U([(.040, 0), (.030, .060), (.016, .130), (.012, .185)]), U([(.012, .185), (-.006, .160), (-.016, .080), (-.019, 0)]), U([(-.019, 0), (-.016, -.080), (-.006, -.160), (.012, -.185)]), U([(.012, -.185), (.016, -.130), (.030, -.060), (.040, 0)]), r=.004)
    r.add(lame(h, ch, lift=.0035, thickness=.0070, groove=(.0042, .0020, .0012)), 'mask', b)
    # nose guard: a keeled plate that ties the two cheeks together
    no, nz = column([(.094, dict(front=.107, back=.02, left=.030, nf=1.25, x=.004)), (.070, dict(front=.118, back=.02, left=.036, nf=1.2, x=.004)), (.046, dict(front=.127, back=.02, left=.043, nf=1.2, x=.004)), (.034, dict(front=.118, back=.02, left=.044, nf=1.25, x=.004))], F)
    r.add(lame(no, line([(nz(.090), -.050), (nz(.091), 0), (nz(.090), .050)], [(nz(.090), .050), (nz(.064), .085), (nz(.044), .135)], [(nz(.044), .135), (nz(.040), .060), (nz(.036), 0), (nz(.040), -.060), (nz(.044), -.135)], [(nz(.044), -.135), (nz(.064), -.085), (nz(.090), -.050)], r=.004), lift=0, thickness=.0060, rim=False), 'menpo', b)
    # the moustache of the mask: two gilt blades from the nose outwards, read as a face from ten metres
    q = [np.array(h.point(uz(z), v, o_)) for z, v, o_ in ((.0530, .028, .0260), (.0500, .060, .0190), (.0455, .100, .0150), (.0440, .140, .0140), (.0480, .172, .0120))]
    c_ = curve([tuple(x) for x in q], 14 if Q.radial >= 1 else 5)
    r.add(sweep(c_, [(-.0022, -.0052), (.0030, 0), (-.0022, .0052)], up=(0, 0, 1), scale=np.interp(np.linspace(0, 1, len(c_)), [0, .25, .7, 1], [.75, 1.1, .8, .12])), 'gold', b, mirror=True)
    # gilt lip along the upper edge of the mask
    for s in (1, -1):
        r.add(seam(h, U([(.0655, s * .060), (.0690, s * .085), (.0735, s * .150), (.0755, s * .200)]), .0036, .0122), 'gold', b)
    for i in range(4):
        r.add(slits(h, uz(.050 - .006 * i), .085 + .024 * i, 1, w=.0038, l=.013, h=.0118), None, b, mirror=True)
    # ear: bearing of the mask with the cord anchor
    ear = h.frame(uz(.070), .262, .000)
    r.add(lathe([(0, 0), (.0225, 0), (.0225, .0085, .002), (.0180, .0110, .001), (.0160, .0085, .001), (.0090, .0085), (.0080, .0120, .001), (0, .0120)], 48), 'gold', b, mirror=True, xf=ear)
    # throat: two small lames on cords
    for i, (x, w, z) in enumerate(((.078, .056, -.012), (.086, .064, -.040))):
        g, gz = column([(z + .012, dict(front=x - .004, back=.03, left=w - .004, nf=2.0)), (z - .026, dict(front=x + .006, back=.03, left=w + .006, nf=2.0))], F)
        r.add(lame(g, rect(.02, .98, -.200, .200, .006, .004), lift=-.012 - .004 * (1 - i), thickness=.0046, groove=(.0042, .0020, .0012)), 'armor', b)
    # neck guard: three flared lames round the back
    for i in range(3):
        z0, z1 = .118 - .036 * i, .118 - .036 * (i + 1) - .012
        a0, a1 = .112 + .020 * i, .112 + .020 * (i + 1) + .010
        g, gz = column([(z0, dict(front=a0 * .8, back=a0, left=a0 * .86, nb=2.1)), (z1, dict(front=a1 * .8, back=a1, left=a1 * .86, nb=2.1))], F, pad=.006)
        k = .275 + .012 * i
        r.add(lame(g, line([(.0, k), (.0, .5), (.0, 1 - k)], [(.0, 1 - k), (1, 1 - k - .012)], [(1, 1 - k - .012), (1, .5), (1, k + .012)], [(1, k + .012), (.0, k)], r=.010), lift=.0060 * (2 - i) - .006, thickness=.0046), 'armor' if i != 1 else 'armor', b)
        if i:
            r.add(lacing(g, [(.24, v) for v in (.37, .50, .63)], L=.026, h=.0060 * (2 - i) + .0075, w=.0064, pair_=.013, drop=.0086), None, b)
    r.add(lathe([(0, -.052), (.040, -.052, .004), (.046, -.034, .006), (.046, .010), (0, .010)], 48), 'steel', b, xf=F @ M((-.004, 0, -.006)))


def hat(r, S):
    H = hat_frame(S)
    hi = Q.radial >= 1
    a = np.arange(288 if hi else 84) * TAU / (288 if hi else 84)
    cut = NOTCH % TAU + np.array([-.0504, -.0496, -.0447, .0447, .072])     # corners of the cut in the brim lie on vertices
    a = np.sort(np.r_[a[np.abs(a[:, None] - cut).min(1) > (.004 if hi else .030)], cut])
    n = len(a)
    ribs_ = 16
    w = (a - NOTCH + math.pi) % TAU - math.pi
    notch = np.clip(1 - np.abs(w - .012 * np.sign(w)) / .060, 0, 1)
    out = BRIM * (1 - .070 * np.minimum(1, notch * 2.2) * (w > -.05))      # one clean cut: a flat step in the round rim
    ell = 1.0
    prof = [(.030, .1330), (.052, .1255), (.082, .1040), (.118, .0765), (.156, .0520), (.196, .0310), (.232, .0155), (.258, .0070), (1.0, .0030)]
    def shell_(prof, sgn, mat, edge):
        rows, V = [], []
        for k, (q, z) in enumerate(prof):
            rad = (out - .0002) if q == 1.0 else np.minimum(q, out - .010 - .002 * (len(prof) - 1 - k))
            fl = np.clip((q if q < 1 else BRIM) / BRIM, 0, 1)
            dz = .0060 * (np.abs(np.sin(a * 4)) ** .6 - .75) * math.sin(math.pi * min(.93, fl)) ** .8          # eight forged sheets, each bulges between two seams
            V.append(np.c_[rad * np.cos(a), rad * np.sin(a) * ell, z + (dz if sgn > 0 else 0 * dz)])
        V = np.concatenate(V)
        m = len(prof)
        F_ = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(m - 1) for j in range(n)]
        if sgn > 0:
            F_ = [f[::-1] for f in F_]
        g = Geo(V, F_)
        g.edge = np.repeat(edge, n)
        return g
    if hi:                                                                 # denser rows, same line
        rr = np.r_[np.linspace(.030, .258, 40), 1.0]
        pr = [(q, float(np.interp(q if q < 1 else BRIM, [p[0] if p[0] < 1 else BRIM for p in prof], [p[1] for p in prof]))) for q in rr]
        z = np.array([p[1] for p in pr])
        z[1:-1] = (z[:-2] + 2 * z[1:-1] + z[2:]) / 4
        pr = [(q, float(k)) for (q, _), k in zip(pr, z)]
    else:
        pr = prof
    ed = np.array([max(0., 1 - (BRIM - (q if q < 1 else BRIM)) / RIM) for q, _ in pr])
    top = shell_(pr, 1, 'armor_out', ed)
    r.add(top, 'armor_out', HAT, 'head', xf=H)
    under = [(1.0, -.0010), (.254, .0020), (.200, .0230), (.150, .0480), (.100, .0760), (.050, .0980)]
    g = shell_(under, -1, 'iron', np.zeros(len(under)))
    f = g.f[len(g.f) // 2]
    if np.cross(g.v[f[1]] - g.v[f[0]], g.v[f[2]] - g.v[f[1]])[2] > 0:
        g.f = [q[::-1] for q in g.f]
    r.add(g, 'ink', HAT, 'head', xf=H)
    f = top.f[len(top.f) // 2]
    if np.cross(top.v[f[1]] - top.v[f[0]], top.v[f[2]] - top.v[f[1]])[2] < 0:
        k = [i for i, it in enumerate(r.items) if it[2] == HAT and it[1] == 'armor_out']
        for i in k:
            r.items[i][0].f = [q[::-1] for q in r.items[i][0].f]
    # rolled gold rim: a wire hemmed into the edge
    ringp = np.c_[out * np.cos(a), out * np.sin(a) * ell, np.full(n, .0008)]
    r.add(sweep(ringp, ngon(16 if hi else 6, .0042), closed=True), 'gold', HAT, 'head', xf=H)
    # raised seams between the sheets, gilt
    for i in range(ribs_ // 2):
        t = TAU * (i + .0) / (ribs_ // 2) + TAU / ribs_ * 0
        q = np.linspace(.045, .2255, 26 if hi else 7)
        z = np.interp(q, [p[0] if p[0] < 1 else BRIM for p in pr], [p[1] for p in pr]) + .0008
        P_ = np.c_[q * math.cos(t), q * math.sin(t), z]
        r.add(sweep(P_, fillet([(-.0042, -.008, .001), (.0042, -.008, .001), (.0042, .0024, .0016), (-.0042, .0024, .0016)], True, 3 if hi else 1), up=(0, 0, 1), scale=np.interp(q, [.045, .2255], [1.0, .75])), 'armor2', HAT, 'head', xf=H)
    # iron hoop above the rim, riveted: it holds the sheets
    q0, q1 = .2235, .2375
    zz = lambda q: float(np.interp(q, [p[0] if p[0] < 1 else BRIM for p in pr], [p[1] for p in pr]))
    k = 144 if hi else 48
    ta = np.arange(k) * TAU / k
    sec = fillet([(q0, zz(q0) - .003), (q0, zz(q0) + .0040, .0012), (q1, zz(q1) + .0040, .0012), (q1, zz(q1) - .003)]) if hi else [(q0, zz(q0) - .003), (q0, zz(q0) + .0040), (q1, zz(q1) + .0040), (q1, zz(q1) - .003)]
    sec = [p[:2] for p in sec]
    V = np.concatenate([np.c_[q * np.cos(ta), q * np.sin(ta), np.full(k, z)] for q, z in sec])
    g = Geo(V, [(i * k + (j + 1) % k, i * k + j, (i + 1) * k + j, (i + 1) * k + (j + 1) % k)[::-1] for i in range(len(sec) - 1) for j in range(k)])
    f = g.f[len(g.f) // 2]
    if np.cross(g.v[f[1]] - g.v[f[0]], g.v[f[2]] - g.v[f[1]])[2] < 0:
        g.f = [p[::-1] for p in g.f]
    r.add(g, 'ink', HAT, 'head', xf=H)
    if hi:
        for i in range(24):
            t = TAU * (i + .5) / 24
            r.add(lathe([(0, 0), (.0042, 0), (.0040, .0012), (0, .0030)], 20), 'gold', HAT, 'head', xf=H @ look((.2305 * math.cos(t), .2305 * math.sin(t), zz(.2305) + .0038), (.4 * math.cos(t), .4 * math.sin(t), 1)))
    # finial
    r.add(lathe([(0, .118), (.054, .1215), (.0555, .1265, .002), (.047, .1330, .003), (.034, .1365, .002), (.030, .1440, .002), (.0325, .1490, .003), (.024, .1580, .005), (.010, .1625, .003), (0, .1630)], 64), 'gold', HAT, 'head', xf=H)
    if hi:
        for i in range(16):
            t = TAU * (i + .5) / 16
            r.add(lathe([(0, 0), (.0042, 0), (.0042, .0014, .001), (0, .0030)], 18), 'gold', HAT, 'head', xf=H @ M((.0505 * math.cos(t), .0505 * math.sin(t), .1285)))
    # gimbal between skull and hat: ball post, three struts to the under side
    r.add(lathe([(0, -.020), (.030, -.020, .003), (.034, 0, .004), (.034, .060, .004), (.026, .070), (0, .070)], 40), 'steel', HAT, 'head', xf=H @ M((0, 0, .020)))
    for t in (45, 135, 225, 315):                                          # four struts to a ring that carries the sheets
        c, s = math.cos(math.radians(t)), math.sin(math.radians(t))
        r.add(pipe([(c * .030, s * .030, .062), (c * .075, s * .075, .058), (c * .128, s * .128, .0535)], .0060, 'steel', 4), None, HAT, 'head', xf=H)
    ra = np.arange(96 if hi else 32) * TAU / (96 if hi else 32)
    r.add(sweep(np.c_[.128 * np.cos(ra), .128 * np.sin(ra), np.full(len(ra), .0535)], ngon(16 if hi else 5, .0070), closed=True), 'iron', HAT, 'head', xf=H)
    zu = lambda q: float(np.interp(q, [.050, .100, .150, .200, .254, BRIM], [.0980, .0760, .0480, .0230, .0020, -.0010]))
    for i in range(12):                                                    # ribs from the hub to the rim
        t = TAU * (i + .5) / 12
        q = np.linspace(.048, .259, 24 if hi else 4)
        r.add(sweep(np.c_[q * np.cos(t), q * np.sin(t), [zu(x) - .0015 for x in q]], [(-.0042, -.0045), (.0042, -.0045), (.0042, .004), (-.0042, .004)], up=(0, 0, 1)), 'armor2', HAT, 'head', xf=H)
    r.add(sweep(np.c_[.2475 * np.cos(ra), .2475 * np.sin(ra), np.full(len(ra), zu(.2475) - .001)], [(-.0070, -.0030), (.0070, -.0030), (.0070, .0030), (-.0070, .0030)] if not hi else fillet([(-.0070, -.0030, .001), (.0070, -.0030, .001), (.0070, .0030, .001), (-.0070, .0030, .001)], True), closed=True), 'gold', HAT, 'head', xf=H)
    r.add(ball(.024), 'chrome', 'head', xf=H @ M((0, 0, .020)))
    crest(r, S, H)


def crest(r, S, H):
    """Crescent horns, forged from one gilt sheet, on a bolted mount in front of the crown."""
    b = HAT
    base = Vector((.1420, 0, .0640))
    hi = Q.radial >= 1
    def horn(side):
        pts = [(0, .000, .004), (-.004, .046, .016), (-.010, .090, .056), (-.014, .118, .112), (-.012, .126, .172), (-.004, .118, .226), (.006, .100, .268)]
        c = curve([base + Vector((x, y * side, z)) for x, y, z in pts], 24 if hi else 4)
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
        t = d / d[-1]
        w = np.interp(t, [0, .10, .30, .60, .85, 1], [.0165, .0175, .0170, .0125, .0065, .0012])
        T = np.gradient(c, axis=0)
        T /= np.linalg.norm(T, axis=1, keepdims=True)
        X = np.cross(T, [1., 0, 0])                                        # width lies in the front plane
        X /= np.linalg.norm(X, axis=1, keepdims=True)
        N_ = np.cross(X, T)
        rows = []
        prof = [(-1, 0), (-.72, .30), (0, .60), (.72, .30), (1, 0), (.72, -.26), (0, -.40), (-.72, -.26)]
        if hi:
            prof = [tuple(p) for p in fillet([(x, y, .12) for x, y in prof], True, 4)]
        th = np.interp(t, [0, .12, .35, .70, 1], [.0190, .0285, .0285, .0200, .0022])      # deep as a blade: 28 mm fore and aft, so that the crescent still reads from the side
        V = np.concatenate([c[i] + np.outer([p[0] * w[i] for p in prof], X[i]) + np.outer([p[1] * th[i] for p in prof], N_[i]) for i in range(len(c))])
        k = len(prof)
        F_ = [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(len(c) - 1) for j in range(k)] + [tuple(reversed(range(k))), tuple(range((len(c) - 1) * k, len(c) * k))]
        g = Geo(V, F_)
        f = g.f[k * (len(c) // 2) + 1]
        nn = np.cross(g.v[f[1]] - g.v[f[0]], g.v[f[2]] - g.v[f[1]])
        if nn @ (g.v[list(f)].mean(0) - c[len(c) // 2]) < 0:
            g.f = [q[::-1] for q in g.f]
        return g
    for s in (1, -1):
        r.add(horn(s), 'gold', b, 'head', xf=H)
    G = look(base + Vector((.004, 0, .010)), (1, 0, .42), (0, 1, 0))
    r.add(bracket([(-.030, -.020, .008), (.030, -.020, .008), (.036, .010, .010), (0, .034, .008), (-.036, .010, .010)], .012, .0024), 'iron', b, 'head', xf=H @ G)
    r.add(lathe([(0, 0), (.0170, 0), (.0170, .0060, .002), (.0130, .0085, .002), (.0120, .0065), (.0050, .0065), (0, .0080)], 48), 'gold', b, 'head', xf=H @ G @ M((0, .002, .006)))
    r.add(bracket([(-.016, -.040, .006), (.016, -.040, .006), (.012, .010, .006), (-.012, .010, .006)], .010, .002), 'iron', b, 'head', xf=H @ look(base + Vector((-.012, 0, .004)), (.45, 0, 1), (0, 1, 0)))


def head(r, S):
    with fine(13, .08, points=4.2):
        skull(r, S)
    hat(r, S)
