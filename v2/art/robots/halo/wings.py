"""HALO's wings: six blades a side on one shoulder-blade hinge.

Wing plane frame (rest): X backwards and outwards, Y up, Z out of the plane to the outside.
Feather angle: 0 hangs straight down, 90 points backwards, 180 straight up.
"""
from organic import *

ROOT, SPLAY = Vector((-.158, .086, 1.556)), 24.0
LEN = (.92, .87, .79, .69, .58, .47)
REST = (79., 64., 50., 37., 25., 14.)                    # half open: a mantle, not a fan
OPEN = (158., 136., 114., 92., 70., 48.)
FOLD = (17., 14.5, 12., 9.5, 7., 4.5)
PIV = ((.050, .052), (.058, .032), (.060, .010), (.056, -.012), (.047, -.032), (.033, -.048))


def plane(splay=SPLAY):
    s = math.radians(splay)
    F = Matrix(((-math.cos(s), 0, math.sin(s)), (math.sin(s), 0, math.cos(s)), (0, 1, 0))).to_4x4()
    F.translation = ROOT
    return F


def direction(a):
    a = math.radians(a)
    return Vector((math.sin(a), -math.cos(a), 0))


def layer(i):
    return .0215 - i * .0082                             # blades lie in their own planes, so they fold flat


def pivot(i):
    return plane() @ Vector((*PIV[i], layer(i)))


def feather_bones():
    W = plane()
    out = [('x_wing_L', 'spine_03', ROOT, W @ Vector((.06, 0, 0)), (0, 0, 1))]
    for i in range(6):
        o, d = pivot(i), W.to_3x3() @ direction(REST[i])
        out.append((f'x_feather_{i + 1:02d}_L', 'x_wing_L', o, o + d * LEN[i], tuple(W.to_3x3() @ Vector((0, 0, 1)))))
    return out


LAST = [None]


def _long(*e):
    """Plate outline with points close enough for a smooth edge in both meshes."""
    old, LN[0] = LN[0], 7
    try:
        return line(*e, r=.003)
    finally:
        LN[0] = old


def blade(i, bent=False):
    """Local frame: Z along the blade, X leading edge, Y thickness."""
    L = LEN[i]
    k = (.55 + .45 * L / LEN[0])
    pts = [(0, 0, 0), (.010 * L, 0, L * .30), (.004 * L, 0, L * .62), (-.045 * L, 0, L)]
    if bent:                                             # the one she keeps: a kink two thirds down, never repaired
        pts = [(0, 0, 0), (.010 * L, 0, L * .30), (.006 * L, .002, L * .56), (.002 * L, .006, L * .625), (-.030 * L, .052, L * .75), (-.085 * L, .118, L * .955)]
    rows = [(0, .013, .013, .0042), (.05, .0135, .0140, .0043), (.13, .024, .030, .0042), (.26, .032, .054, .0038), (.45, .033, .067, .0034), (.66, .0305, .067, .0029), (.82, .026, .055, .0024), (.92, .020, .034, .0018), (.975, .012, .012, .0013), (1, .0030, .001, .0009)]
    f = spine(pts, [(t, lens(a * k, b * k, th)) for t, a, b, th in rows])
    LAST[0] = f
    g = Group()
    if Q.radial >= 1:
        g.add(body(f, 0, 1, .0006), 'gold')
    else:                                                # game mesh: eight points around, denser where the outline turns
        us, vs = (0, .05, .10, .16, .22, .29, .37, .45, .53, .61, .69, .76, .82, .87, .91, .945, .97, .988, 1), (0, .10, .25, .40, .5, .60, .75, .90)
        V = np.concatenate([f.point(np.full(8, a), np.array(vs)) for a in us])
        F = [(a * 8 + j, a * 8 + (j + 1) % 8, a * 8 + 8 + (j + 1) % 8, a * 8 + 8 + j) for a in range(len(us) - 1) for j in range(8)]
        g.add(Geo(V, F + [tuple(range(len(V) - 8, len(V)))]), 'gold')
    for v0, v1 in ((.030, .455), (.545, .970)):
        o = _long([(.115, v0 + .10), (.16, v0 + .02), (.30, v0), (.60, v0), (.965, v0 + .10)], [(.965, v0 + .10), (.975, (v0 + v1) / 2), (.965, v1 - .10)], [(.965, v1 - .10), (.60, v1), (.30, v1), (.16, v1 - .02), (.115, v1 - .10)], [(.115, v1 - .10), (.108, (v0 + v1) / 2), (.115, v0 + .10)])
        g.add(plate(f, o, .0022, .0002, .0009, gap=.0008) if Q.radial >= 1 else petal(f, o, .0022, .0006, 26 if bent else 22), 'armor')
    u = np.linspace(.30, .955, 40 if Q.radial >= 1 else 14)
    e = np.array([f.point(q, .5, .0002) for q in u])
    y = np.array([f.normal(q, .5) for q in u])
    k_ = np.clip(np.minimum((u - u[0]) / .13, (u[-1] - u) / .09), 0, 1)[:, None] ** .6 * .97 + .03       # the light runs out to a point at both ends
    n = np.array([0, 1, 0]) * .0011 * k_
    y = y * k_
    V = np.concatenate([e - n, e + y * .0022 - n, e + y * .0022 + n, e + n])
    m = len(u)
    F = [(a * m + j, a * m + j + 1, b * m + j + 1, b * m + j) for a, b in ((0, 1), (1, 2), (2, 3)) for j in range(m - 1)]
    q = Geo(V, F)
    c = np.cross(q.v[q.f[m - 1][1]] - q.v[q.f[m - 1][0]], q.v[q.f[m - 1][2]] - q.v[q.f[m - 1][1]])
    if c @ y[0] < 0:
        q.f = [a[::-1] for a in q.f]
    g.add(q, 'light')
    # root: a flat titanium eye on the hinge pin
    g.add(lathe([(0, -.0036), (.0155, -.0036, .0008), (.0155, .0036, .0008), (0, .0036)], 32), 'steel', xf=M((0, 0, 0), (90, 0, 0)))
    return g


def wings(r, S):
    W, b = plane(), 'x_wing_L'
    R3 = W.to_3x3()
    n = R3 @ Vector((0, 0, 1))
    # hinge: trunnion on the back, bearing on the wing
    r.add(lathe([(0, -.040), (.017, -.040, .002), (.017, -.026, .002), (.013, -.024), (.013, .024), (.017, .026, .002), (.017, .040, .002), (0, .040)], 40), 'steel', 'spine_03', mirror=True, xf=M(ROOT))
    r.add(bracket([(-.052, -.022, .008), (.010, -.016, .012), (.016, 0, .012), (.010, .016, .012), (-.052, .022, .008)], .012, .003), 'steel', 'spine_03', mirror=True, xf=M(ROOT + Vector((0, 0, .032))) @ Matrix.Rotation(math.pi, 4, 'Z'))
    r.add(bracket([(-.052, -.022, .008), (.010, -.016, .012), (.016, 0, .012), (.010, .016, .012), (-.052, .022, .008)], .012, .003), 'steel', 'spine_03', mirror=True, xf=M(ROOT - Vector((0, 0, .032))) @ Matrix.Rotation(math.pi, 4, 'Z'))
    r.add(lathe([(0, -.0225), (.0205, -.0225, .003), (.0205, .0225, .003), (0, .0225)], 40), 'gold', b, xf=M(ROOT))
    # two cheeks carry the pins; the outer one is the shoulder blade, one calm shell
    o = [(.004, -.020), (.028, -.066), (.056, -.066), (.080, -.034), (.084, .010), (.074, .052), (.050, .078), (.030, .070), (.008, .022)]
    P_ = _loop(o, 44 if Q.radial >= 1 else 22)
    for z, t, m in ((-.0315, .0050, 'dark'), (.0300, .0040, 'dark')):
        r.add(prism(P_, t, .0012), m, b, xf=W @ M((0, 0, z)))
    c = np.mean(P_, 0)
    rows = [(1.05, .0), (1.085, .004), (1.06, .0085), (.90, .0130), (.62, .0165), (.30, .0182)]
    V = np.concatenate([np.c_[c + (P_ - c) * k, np.full(len(P_), z)] for k, z in rows] + [np.array([[*c, .0186]])])
    m = len(P_)
    F = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(len(rows) - 1) for j in range(m)]
    F += [((len(rows) - 1) * m + j, (len(rows) - 1) * m + (j + 1) % m, len(rows) * m) for j in range(m)]
    r.add(Geo(V, F), 'armor', b, xf=W @ M((0, 0, .0344)))
    for i in range(6):
        d = R3 @ direction(REST[i])
        x = n.cross(d) * -1                              # leading edge looks forward and up
        X = Matrix((x, n, x.cross(n))).transposed().to_4x4()
        X = Matrix((-(n.cross(d)), n, d)).transposed().to_4x4()
        if X.determinant() < 0:
            X = Matrix((n.cross(d), n, d)).transposed().to_4x4()
        X.translation = pivot(i)
        nm = f'x_feather_{i + 1:02d}_L'
        if i == 2:
            r.add(blade(i, True), None, nm, mirror=False, xf=X)
            r.add(blade(i).xf(X).xf(MIRROR_Y), None, nm[:-1] + 'R', mirror=False)
        else:
            r.add(blade(i), None, nm, xf=X)
            if i == 0:                                   # the outside of the first blade as a loft, for its mark
                f = LAST[0]
                a = np.array(X)
                f._table(f.P @ a[:3, :3].T + a[:3, 3])
                f.sign = 1
                r.lofts['w'] = f
        r.add(lathe([(0, -.0335), (.0048, -.0335), (.0048, .0335), (0, .0335)], 16), 'gold', b, xf=W @ M((*PIV[i], 0)))


MIRROR_Y = Matrix.Scale(-1, 4, (0, 1, 0))


def _loop(p, n):
    """Closed smooth curve through points, resampled to n."""
    from organic import _spline
    p = np.array(p, float)
    q = np.concatenate([p[-3:], p, p[:4]])
    t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    P_ = _spline(t, q, np.linspace(t[3], t[3 + len(p)], n, endpoint=False))
    a = (P_[:, 0] * np.roll(P_[:, 1], -1) - np.roll(P_[:, 0], -1) * P_[:, 1]).sum()
    return P_ if a > 0 else P_[::-1]
