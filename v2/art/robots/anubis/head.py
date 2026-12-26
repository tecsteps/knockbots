"""ANUBIS's head: jackal skull with a long muzzle, a hinged jaw, lit eye slots with a gold line, a striped nape guard and two turning ears."""
import glow
from temple import *

EAR = (-.014, .054, .194)                                                  # ear bearing in the head frame, left
EAR_DIR = (-.10, .22, 1.0)                                                 # ear axis: up, a little out
EAR_L = .285


def skull_form(o):
    """Upper head as one loft from the nape to the nose; u runs forward, v = 0 is the ridge, .25 the right side, .5 below."""
    pts = [(-.104, 0, .128), (-.050, 0, .134), (.010, 0, .134), (.070, 0, .130), (.130, 0, .118), (.200, 0, .108), (.262, 0, .102)]
    #            up    down  half width  nf (top)  nb
    rows = [(0.0, (.030, .030, .034, 2.0, 2.2)), (.07, (.056, .046, .054, 2.0, 2.3)), (.20, (.076, .056, .0720, 2.0, 2.5)), (.34, (.083, .060, .0780, 1.95, 2.6)), (.45, (.077, .056, .0740, 1.9, 2.7)),
            (.545, (.057, .046, .0600, 1.8, 2.8)), (.64, (.040, .036, .0465, 1.75, 3.0)), (.80, (.0335, .028, .0370, 1.8, 3.0)), (.93, (.0300, .024, .0310, 1.9, 2.8)), (.98, (.0240, .020, .0250, 2.0, 2.6)), (1.0, (.014, .013, .0150, 2.0, 2.2))]
    P3 = [Vector(p) + o for p in pts]
    return spine(P3, [(t, ring(0, a, b, w, nf=f, nb=k, k=22)) for t, (a, b, w, f, k) in rows], up=(0, 0, 1))


EYE_R = .0212


def eye_axis(S):
    """Centre of the left eyeball and the way its pupil looks at rest: mostly sideways, where the fight camera stands, a third to the front."""
    o = S.head('head')
    h = skull_form(o)
    X = np.linspace(0, 1, 200)
    px = h.point(X, np.full(200, .25))[:, 0] - o.x
    u = float(np.interp(EYE_AT[0], px, X))
    p = np.array(h.point(np.array([u]), np.array([EYE_AT[1]]), 0.))[0]
    q = np.array(h.point(np.array([u]), np.array([EYE_AT[1]]), .01))[0]
    n = (q - p) / np.linalg.norm(q - p)
    p[1], n[1] = abs(p[1]), abs(n[1])                                       # v < .5 lies on the right of the loft: the left eye is its mirror
    ax = n + np.array([.42, 0, -.10]); ax /= np.linalg.norm(ax)
    return Vector(p - n * EYE_IN), Vector(ax)


EYE_AT, EYE_IN = (.066, .211), .0070                                       # metres before the head bone, place round the skull; how deep the centre sits


def lid(S, a0, a1, s):
    """A shell of an eyelid: part of a sphere round the eye. a0, a1: from the open edge to the root, radians off the pupil; s: +1 from above, -1 from below."""
    c, ax = eye_axis(S)
    ax = np.array(ax); side = np.array([1., 0, 0]) - ax[0] * ax; side /= np.linalg.norm(side); up = np.cross(ax, side); up *= np.sign(up[2]) * s
    n, m = (40, 14) if Q.radial >= 1 else (12, 4)
    V, W = [], []
    for rad, tag in ((EYE_R + .0030, 0), (EYE_R + .0010, 1)):
        for i in range(m):
            a = a0 + (a1 - a0) * i / (m - 1)
            for j in range(n):
                t = -1.18 + 2.36 * j / (n - 1)                              # along the eye, corner to corner
                a_ = a + (.16 * (t / 1.18) ** 2 if s > 0 else -.10 * (t / 1.18) ** 2) * (1 - i / (m - 1))      # the edge is a flat bow
                d = side * math.sin(t) + math.cos(t) * (ax * math.cos(a_) + up * math.sin(a_))
                V.append(np.array(c) + d * rad)
    f = []
    k = lambda q, i, j: q * m * n + i * n + j
    for i in range(m - 1):
        for j in range(n - 1):
            f.append((k(0, i, j), k(0, i, j + 1), k(0, i + 1, j + 1), k(0, i + 1, j)))
    for j in range(n - 1):
        f.append((k(1, 0, j), k(1, 0, j + 1), k(0, 0, j + 1), k(0, 0, j)))
    V = np.array(V); g = f[(m // 2) * (n - 1) + n // 2]
    if np.cross(V[g[1]] - V[g[0]], V[g[2]] - V[g[1]]) @ (V[g[0]] - np.array(c)) < 0:
        f = [q[::-1] for q in f]
    o = Geo(V, f); o.edge = np.clip(1 - np.array([(v % (m * n)) // n for v in range(len(V))]) * EYE_R * (a1 - a0) / (m - 1) / RIM, 0, 1)
    return o


def skull(r, S):
    b, o = 'head', S.head('head')
    h = skull_form(o)
    r.lofts['h'] = h
    # u from x (metres in front of the head bone), measured on the ridge line
    X = np.linspace(0, 1, 200)
    px = h.point(X, np.full(200, .25))[:, 0] - o.x
    U = lambda x: float(np.interp(x, px, X))
    r.lofts['U'] = U
    r.add(body(inner(h, .006), 0, 1, .004), 'leather', b)
    L = lambda e: [(U(x), v) for x, v in e]
    # crown: one calm plate per side from the nape to the brow, a gold crest between them
    crown = line(L([(-.092, .026), (-.094, .110), (-.088, .200)]), L([(-.088, .200), (-.040, .222), (.004, .206), (.034, .176)]), L([(.034, .176), (.064, .156), (.098, .130)]), L([(.098, .136), (.106, .085), (.108, .022)]), L([(.108, .022), (.010, .022), (-.092, .026)]), r=.006)
    with fine(10, .035, points=5):
        r.add(lame(h, crown, lift=.001, thickness=.0062), 'armor', b, mirror=True)
    # bridge of the muzzle: gold plane from brow to nose, the light runs along it
    br = line(L([(.096, -.030), (.092, 0), (.096, .030)]), L([(.096, .030), (.130, .050), (.200, .058), (.246, .050)]), L([(.246, .050), (.252, 0), (.246, -.050)]), L([(.246, -.050), (.200, -.058), (.130, -.050), (.096, -.030)]), r=.004)
    r.add(lame(h, br, lift=.0030, thickness=.0062, groove=None), 'golden', b)
    r.add(lame(h, line(L([(-.094, -.016), (-.096, 0), (-.094, .016)]), L([(-.094, .016), (.0, .0135), (.084, .012)]), L([(.084, .012), (.090, 0), (.084, -.012)]), L([(.084, -.012), (.0, -.0135), (-.094, -.016)]), r=.003), lift=.0020, thickness=.0072, groove=None), 'golden', b)
    # flank of the muzzle
    fl = line(L([(.124, .080), (.121, .140), (.114, .196), (.104, .232)]), L([(.104, .232), (.103, .278), (.114, .318), (.170, .338), (.216, .342)]), L([(.216, .342), (.226, .250), (.228, .140), (.224, .080)]), L([(.224, .080), (.180, .090), (.124, .080)]), r=.005)
    with fine(10, .035, points=5):
        r.add(lame(h, fl, lift=.0008, thickness=.0058), 'armor', b, mirror=True)
    # nose: dark cap with two intakes
    z0 = .1045
    nz = spine([o + Vector(p) for p in ((.246, 0, z0 + .002), (.260, 0, z0 + .001), (.274, 0, z0 - .002), (.286, 0, z0 - .0075))],
               [(0, ring(0, .0275, .015, .0235, nf=2.4, nb=2.2, k=12)), (.40, ring(0, .0265, .014, .0240, nf=2.7, nb=2.2, k=12)), (.70, ring(0, .0215, .0125, .0208, nf=2.6, nb=2.2, k=12)), (.88, ring(0, .0140, .0095, .0145, nf=2.4, nb=2.1, k=12)), (.97, ring(0, .0066, .0052, .0072, nf=2.1, nb=2.0, k=10)), (1, ring(0, .0016, .0014, .0018, nf=2, nb=2, k=8))], up=(0, 0, 1))
    with fine(14, .02):
        r.add(body(nz, 0, 1, .0004), 'dark', b)
    for s in (1, -1):                                                      # nostrils: a slanting black cut on each side of the tip, flush with the surface, nothing set on
        r.add(plate(nz, oval(.62, .885, s * .135 - .026, s * .135 + .026, 1.7, 26, skew=s * .050), .0005, -.0001, .0001, back=None), 'black', b)
    # cheek: the big plate over the hinge of the jaw
    ck = line(L([(-.078, .245), (-.060, .330), (-.028, .372)]), L([(-.028, .372), (.030, .365), (.080, .320)]), L([(.080, .320), (.092, .298), (.094, .270)]), L([(.094, .270), (.066, .292), (.030, .284), (-.030, .264), (-.078, .245)]), r=.006)
    with fine(10, .035, points=5):
        r.add(lame(h, ck, lift=.0020, thickness=.0062), 'armor', b, mirror=True)
    # eye: the inner corner of the slot is lit like a tear line and ends at the ball, so the iris stands alone; the gold line runs round it and back to the ear
    e0 = [(.1085, .166), (.088, .194), (.056, .218), (.018, .236)]            # its front end lies on the turn of the muzzle: both eyes read from the front
    path = _spline(np.linspace(0, 1, 4), np.array(e0), np.linspace(0, 1, 16 if Q.radial >= 1 else 8))
    uu = np.array([U(x) for x in path[:, 0]])
    P3 = h.point(uu, path[:, 1], .0026)
    r.lofts['eye'] = P3
    r.add(glow.lamp(sweep(P3, [(-.0016, -.0056), (.0016, -.0056), (.0016, .0056), (-.0016, .0056)], up=(0, 0, 1), scale=np.interp(np.linspace(0, 1, len(P3)), [0, .08, .20, .32, .42, 1], [.16, .46, .60, .46, .07, .03])), P3, .0056), 'light', b, mirror=True)
    # the eyeball: a dark ball bearing in the slot with a lit iris round a dark pupil. It turns to where he looks (x_eye_*); two gold
    # shells on the same centre are his lids (x_shutter_01 upper, 02 lower), both run in under the brow and the cheek plate
    c, ax = eye_axis(S)
    F = look(c, ax, (0, 0, 1))                                            # Z out of the pupil, X up
    R_ = EYE_R
    cap = lambda rad, a0, a1, n: [(rad * math.sin(a), rad * math.cos(a)) for a in np.linspace(a0, a1, n)]
    r.add(lathe([(0, -R_ * .5), *[(x, z) for x, z in cap(R_, 2.0, .86, 9)], (R_ * .70, R_ * .665), (R_ * .30, R_ * .80), (0, R_ * .80)], 44), 'dark', 'x_eye_L', module='head', xf=F)
    r.add(glow.optic(lathe([(R_ * .705, R_ * .60), (R_ * .705, R_ * .690), (R_ * .62, R_ * .745), (R_ * .30, R_ * .860), (0, R_ * .860)], 40), R_ * .80), 'light', 'x_eye_L', module='head', xf=F)
    r.add(lathe([(0, R_ * .80), (R_ * .20, R_ * .80), (R_ * .24, R_ * .93, .0004), (R_ * .16, R_ * .97, .0004), (0, R_ * .955)], 28), 'black', 'x_eye_L', module='head', xf=F)
    r.add(lathe([(R_ * .69, R_ * .60), (R_ * .75, R_ * .74, .0003), (R_ * .83, R_ * .66, .0003), (R_ * .80, R_ * .55)], 44), 'gold', 'x_eye_L', module='head', xf=F)
    for q, (nm, a0, a1) in enumerate((('x_shutter_01_L', .40, 1.50), ('x_shutter_02_L', .74, 1.62))):
        r.add(lid(S, a0, a1, 1 if q == 0 else -1), 'golden' if q == 0 else 'warm', nm, module='head')
    lidu = line(L([(.1185, .143), (.092, .168), (.058, .189), (.010, .214)]), L([(.010, .214), (.008, .203)]), L([(.008, .203), (.050, .160), (.086, .132), (.116, .114)]), L([(.116, .114), (.1185, .143)]), r=.002)
    with fine(8, .024, points=6):
        r.add(lame(h, lidu, lift=.0062, thickness=.0066, groove=None), 'golden', b, mirror=True)        # brow: its inner corner is pulled down over the eye
    k = [(.1130, .184), (.094, .222), (.062, .254), (.022, .262), (-.026, .246), (-.066, .222)]
    r.add(seam(h, [(U(x), v) for x, v in k], .0052, .0085, 40 if Q.radial >= 1 else 14), 'gold', b, mirror=True)
    # jaw bearing
    J_ = o + Vector((.004, .070, .086))
    r.add(lathe([(0, -.030), (.0250, -.030), (.0250, .0060, .002), (.0200, .0090, .001), (.0175, .0065, .001), (.0100, .0065), (.0085, .0110, .001), (0, .0110)], 48), 'gold', b, mirror=True, xf=look(J_, (0, 1, -.06)))
    for i in range(3):                                                     # cooling slots behind the cheek
        r.add(slits(h, U(-.066 + .012 * i), .228, 1, w=.0040, l=.020, h=.0076), None, b, mirror=True)
    # throat: three rings that slide into each other like a telescope, and the two rams that open the jaw
    T_ = o + Vector((-.006, 0, .012))
    for z0_, z1_, r_, m_ in ((.022, .064, .0605, 'dark'), (.004, .030, .0535, 'cast'), (-.014, .012, .0465, 'dark')):
        r.add(lathe([(0, z0_), (r_ - .0025, z0_), (r_, z0_ + .0025, .001), (r_, z1_), (0, z1_)], 48), m_, b, xf=M(T_))
        r.add(lathe([(r_ - .004, z0_ + .0045), (r_ + .0022, z0_ + .0045, .0008), (r_ + .0022, z0_ + .0100, .0008), (r_ - .004, z0_ + .0100)], 48), 'gold', b, xf=M(T_))
    for s in (1, -1):
        a_, b_ = o + Vector((.030, s * .0500, .010)), o + Vector((.096, s * .0290, .0440))
        r.add(rod(o + Vector((.010, s * .038, .012)), a_, .0075, 'steel'), None, b), r.add(rod(a_ - Vector((0, .009, 0)), a_ + Vector((0, .009, 0)), .0088, 'steel'), None, b)
        m_ = a_.lerp(b_, .60)
        r.add(rod(a_, m_, .0082, 'cast'), None, b), r.add(rod(m_ - (b_ - a_) * .06, m_ + (b_ - a_) * .04, .0098, 'gold'), None, b)
        r.add(rod(m_, b_, .0042, 'chrome'), None, 'jaw'), r.add(rod(b_ - Vector((0, .008, 0)), b_ + Vector((0, .008, 0)), .0068, 'steel'), None, 'jaw')


def jaw(r, S):
    """Lower jaw: a gold-rimmed boat under the muzzle, on its own bearing; a row of blunt teeth stops it."""
    b, o = 'jaw', S.head('head')
    P3 = [o + Vector(p) for p in ((-.010, 0, .073), (.060, 0, .066), (.130, 0, .066), (.200, 0, .070), (.246, 0, .076))]
    j = spine(P3, [(0, ring(0, .020, .022, .058, nf=3, nb=2.2)), (.30, ring(0, .016, .024, .052, nf=3, nb=2.0)), (.60, ring(0, .011, .017, .036, nf=3, nb=2.0)), (.90, ring(0, .009, .013, .026, nf=3, nb=2.0)), (1, ring(0, .006, .008, .016, nf=3, nb=2.0))], up=(0, 0, 1))
    r.add(body(inner(j, .003), 0, 1, .004), 'leather', b)
    r.add(lame(j, line([(.05, .270), (.04, .5), (.05, .730)], [(.05, .730), (.5, .735), (.96, .720)], [(.96, .720), (.985, .5), (.96, .280)], [(.96, .280), (.5, .265), (.05, .270)], r=.005), lift=.0010, thickness=.0056), 'armor', b)
    r.add(seam(j, [(q, .238) for q in np.linspace(.18, .985, 6)] , .0042, .0045, 30 if Q.radial >= 1 else 9), 'gold', b, mirror=True)
    for i in range(7 if Q.radial >= 1 else 0):
        q = .52 + .068 * i
        r.add(prism([(-.0040, -.0024), (.0040, -.0024), (.0040, .0024), (-.0040, .0024)], .0075 - .0004 * i, .0012), 'steel', b, mirror=True, xf=j.frame(q, .205, -.002))


def nape(r, S):
    """Striped guard behind the head: five bars, lapis and gold in turn, spread from the skull down to the collar."""
    b, o = 'head', S.head('head')
    F = M(o + Vector((-.004, 0, 0)))
    for i in range(5):
        z0, z1 = .122 - .0335 * i, .122 - .0335 * (i + 1) - .008
        a0, a1 = .110 + .0085 * i, .110 + .0085 * (i + 1) + .0040
        w0, w1 = .086 + .0080 * i, .086 + .0080 * (i + 1) + .0030
        g, gz = column([(z0, dict(front=a0 * .8, back=a0, left=w0, nb=2.1)), (z1, dict(front=a1 * .8, back=a1, left=w1, nb=2.1))], F, pad=.005)
        k = .262 - .007 * i
        r.add(lame(g, line([(.0, k), (.0, .5), (.0, 1 - k)], [(.0, 1 - k), (1, 1 - k + .008)], [(1, 1 - k + .008), (1, .5), (1, k - .008)], [(1, k - .008), (.0, k)], r=.006), lift=.0036 * (4 - i) - .006, thickness=.0050, back='full', groove=(.0042, .0022, .0010) if i % 2 == 0 else None), 'lapis' if i % 2 == 0 else 'golden', b)
    for s in (1,):                                                         # carrier of the bars
        r.add(sweep(curve([o + Vector((-.050, .066, .110)), o + Vector((-.086, .062, .060)), o + Vector((-.098, .060, -.020))], 7), [(-.005, -.004), (.005, -.004), (.005, .004), (-.005, .004)], up=(0, 1, 0)), 'dark', b, mirror=True)


def ear(r, S):
    """An acoustic cup: a tall black bronze blade, hollow in front, gold inside with sound ribs. It turns about its own axis on a bronze bearing."""
    b = 'x_ear_L'
    F = S.frame(b)                                                         # Z along the ear, X to the front
    hi = Q.radial >= 1
    r.add(lathe([(0, -.030), (.0300, -.030), (.0320, -.012, .004), (.0290, .000, .002), (.0290, .0035, .001), (0, .0035)], 48), 'gold', 'head', xf=F, module='head', mirror=True)
    r.add(lathe([(0, .0035), (.0235, .0035), (.0235, .0120, .002), (.0180, .0150, .002), (0, .0150)], 40), 'steel', b, module='head', xf=F)
    L = EAR_L
    m, n = (72, 60) if hi else (35, 11)
    t = np.linspace(0, 1, m) if hi else 1 - (1 - np.linspace(0, 1, m)) ** 1.0
    if not hi:                                                            # points where the outline turns: broad root and tip
        t = np.interp(np.linspace(0, 1, m), [0, .38, .72, 1], [0, .26, .72, 1])
    # half width (across), depth of the cup, both in metres; the outer edge is fuller than the inner one
    W = np.interp(t, [0, .07, .17, .30, .50, .72, .88, .97, 1], [.0260, .0420, .0500, .0480, .0375, .0232, .0112, .0036, .0008])      # broad root, straight taper: a jackal, not a hare
    D = np.interp(t, [0, .10, .25, .60, .90, 1], [.0220, .0340, .0370, .0240, .0080, .0010])
    # both meshes take the same smooth outline from a dense curve: no corners at the key widths
    td = np.linspace(0, 1, 400)
    ker = np.hanning(43)[1:-1]; ker /= ker.sum()
    even = lambda y: np.interp(t, td, np.convolve(np.pad(y, 20, 'reflect', reflect_type='odd'), ker, 'valid'))
    W = np.maximum(even(np.interp(td, [0, .07, .17, .30, .50, .72, .88, .97, 1], [.0260, .0420, .0500, .0480, .0375, .0232, .0112, .0036, .0008])), .0008)
    D = np.maximum(even(np.interp(td, [0, .10, .25, .60, .90, 1], [.0220, .0340, .0370, .0240, .0080, .0010])), .0010)
    lean = -.010 * np.sin(t * math.pi) + .010 * t ** 2                     # the blade bends back in the middle and forward at the tip
    side = .007 * np.sin(t * math.pi)
    v = np.linspace(-1, 1, n)
    def skin(d):
        """d: 0 outer skin, 1 inner skin."""
        P_ = []
        for i in range(m):
            q = v * (1 - .10 * d)
            y = W[i] * q
            x = -D[i] * (1 - np.abs(v) ** 2.2) * (1 - .22 * d) + .0035 * d * (1 - np.abs(v) ** 6) + lean[i]
            P_.append(np.c_[x, y + side[i], np.full(n, .012 + t[i] * L)])
        return np.concatenate(P_)
    A, B = skin(0), skin(1)
    f = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(m - 1) for j in range(n - 1)]
    dist = np.concatenate([np.minimum((1 - np.abs(v)) * W[i], (1 - t[i]) * L) for i in range(m)])
    e = np.clip(1 - dist / RIM, 0, 1)
    out = Geo(A, f)
    q = np.cross(A[f[0][1]] - A[f[0][0]], A[f[0][2]] - A[f[0][1]])
    mid_ = f[(m // 3) * (n - 1) + n // 2]
    if np.cross(A[mid_[1]] - A[mid_[0]], A[mid_[2]] - A[mid_[1]])[0] > 0:   # the back of the cup faces backwards
        out.f = [w[::-1] for w in out.f]
    out.edge = e
    r.add(out, 'armor', b, module='head', xf=F)
    inn = Geo(B, [w[::-1] for w in out.f])
    r.add(inn, 'golden', b, module='head', xf=F)
    # rim: a rolled gold bead round the blade, from the bearing over the tip and back
    rimL = [(lean[i], -W[i] + side[i], .012 + t[i] * L) for i in range(m)]
    rimR = [(lean[i], W[i] + side[i], .012 + t[i] * L) for i in range(m)][::-1]
    pts = np.array(rimL + rimR[1:])
    r.add(sweep(pts, ngon(14 if hi else 5, .0032)), 'gold', b, module='head', xf=F)
    if hi:                                                                 # sound ribs in the cup
        for i in range(9):
            z = .16 + .072 * i
            w = float(np.interp(z, t, W))
            y = np.linspace(-.80, .80, 26)
            dd = float(np.interp(z, t, D))
            x = -dd * (1 - np.abs(y) ** 2.2) * .78 + .0035 + float(np.interp(z, t, lean))
            r.add(sweep(np.c_[x + .0008, y * w * .90 + float(np.interp(z, t, side)), np.full(26, .012 + (z - .03 * (1 - y ** 2)) * L)], ngon(10, .0016)), 'gold', b, module='head', xf=F)
    r.add(bracket([(-.012, .006, .004), (.012, .006, .004), (.0085, .050, .006), (-.0085, .050, .006)], .0120, .002), 'warm', b, module='head', xf=F @ M((-.012, 0, 0)) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))))


from temple import _spline                                                    # noqa: E402


def head(r, S):
    skull(r, S), jaw(r, S), nape(r, S), ear(r, S)
