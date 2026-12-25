"""What is left when a limb comes off: a broken porcelain rim, the torn titanium lattice under it, a glowing core,
one snapped shaft and a few cables. Local Z points out of the body. About 800 triangles, 700 on the part that flew off."""
import random
from organic import *
from forms import _tube
import glow


def stump(r, h, seed, kind='arm', cap=False):
    lo, rnd, g = Q.radial < 1, random.Random(seed), Group()
    nt = 8 if cap else 10
    ka = np.sort((np.arange(nt) + [rnd.uniform(.1, .9) for _ in range(nt)]) * TAU / nt)
    kz = np.array([rnd.uniform(.62, 1.0) if i % 2 else rnd.uniform(.02, .34) for i in range(nt)]) * h * (.62 if kind != 'arm' else .75)
    per = lambda a, k, y: np.interp(a % TAU, np.r_[k - TAU, k, k + TAU], np.r_[y, y, y])
    a = np.sort(np.r_[ka, ka + np.diff(np.r_[ka, ka[0] + TAU]) * .5]) % TAU if lo else np.arange(240) * TAU / 240
    a = np.sort(a)
    n = len(a)
    H = per(a, ka, kz)
    if not lo:                                                                     # conchoidal bites in the edge
        H = H - h * .035 * np.abs(np.sin(a * 17 + seed)) * np.abs(np.sin(a * 5 + 1)) ** .5
    col = lambda R, z, k=n, b=a: np.c_[R * np.cos(b), R * np.sin(b), z + np.zeros(k)]
    strip = lambda c, k: [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(c) for j in range(k)]
    w = .0085
    flare = r * (1.0 + .10 * np.clip(H / h, 0, 1))
    g.add(Geo(np.concatenate([col(r * .985, -h * .50), col(r, -h * .10), col(flare, H - .0010)]), strip(2, n)), 'armor')
    g.add(Geo(np.concatenate([col(flare, H - .0010), col(flare - w * .55, H + .0006), col(flare - w, H - .0045), col(r - w, -h * .30)]), strip(3, n)), 'biscuit')
    # titanium lattice, torn higher than the shell
    m = 14 if lo else 224
    b = np.arange(m) * TAU / m
    kb = (ka + .37) % TAU
    o = np.argsort(kb)
    HL = per(b, kb[o], (kz * .55 + h * np.array([rnd.uniform(.25, .75) for _ in range(nt)]))[o])
    R = r * .74
    if lo:
        q = Geo(np.concatenate([col(R, -h * .40, m, b), col(R * 1.04, HL, m, b), col(R * 1.04 - .0022, HL, m, b), col(R - .0022, -h * .40, m, b)]), strip(3, m))
        q.edge = np.zeros(4 * m)
        g.add(q, 'lattice')
    else:
        k = 60
        T = np.linspace(0, 1, k)[:, None]
        Z = -h * .40 + (HL + h * .40) * T
        x, y = Z / .0085, b[None] * R / .0085
        ny = max(1, round(TAU * R / .0085))
        y = b[None] / TAU * ny
        S_ = _weave(x, y, .30)
        rad = R * (1 + .04 * T) + .0014 * S_
        V = np.stack([rad * np.cos(b), rad * np.sin(b), Z], -1).reshape(-1, 3)
        q = Geo(np.concatenate([V, col(R * 1.04 - .0022, HL, m, b), col(R - .0022, -h * .40, m, b)]), strip(k + 1, m))
        q.edge = np.r_[S_.ravel(), np.full(m, .9), np.zeros(m)]
        g.add(q, 'lattice')
    # core: a pool of heat behind everything
    m = 12 if lo else 64
    b = np.arange(m) * TAU / m
    P_ = np.concatenate([col(R * .97, h * .06, m, b), col(R * .68, h * .30, m, b), col(R * .34, h * .40, m, b), [[0, 0, h * .40]]])
    q = Geo(P_, strip(2, m) + [(2 * m + j, 2 * m + (j + 1) % m, 3 * m) for j in range(m)])
    glow.heat(q, np.r_[np.full(m, .50), np.full(m, .20), np.full(m, .05), 0.0], seed)
    g.add(q, 'hot')
    # drive shaft, snapped at an angle
    s, top = r * (.24 if kind == 'head' else .30), h * (.86 if kind == 'leg' else .76)
    tilt = lambda V: V + np.c_[0 * V[:, 0], 0 * V[:, 0], (.55 * V[:, 0] - .30 * V[:, 1])]
    m = 10 if lo else 72
    b = np.arange(m) * TAU / m
    jg = h * .05 * (np.sin(b * 3 + seed) + .6 * np.sin(b * 5))
    g.add(Geo(np.concatenate([col(s, 0 * b, m, b), tilt(col(s, top + jg, m, b))]), strip(1, m)), 'steel')
    P_ = np.concatenate([tilt(col(s, top + jg, m, b)), tilt(col(s * .55, top + h * .05, m, b)), [[0, 0, top + h * .02]]])
    q = Geo(P_, strip(1, m) + [(m + j, m + (j + 1) % m, 2 * m) for j in range(m)])
    glow.heat(q, np.r_[np.full(m, .60), np.full(m, .22), .05], seed + 1)
    g.add(q, 'hot')
    c = h * (.46 if kind != 'leg' else .52)
    g.add(geo.lathe([(s * 1.02, c), (s * 1.42, c), (s * 1.42, c + h * .13), (s * 1.02, c + h * .13)], 14 if lo else 64, False), 'gold')
    # lattice strands bent outwards, two shards that still hang on them
    for i in range(3 if cap else 5):
        t = TAU * (i + rnd.uniform(-.2, .2)) / 5 + .4
        e, u = Vector((math.cos(t), math.sin(t), 0)), Vector((0, 0, 1))
        l = h * rnd.uniform(.75, 1.15)
        g.add(sweep([e * R + u * h * .1, e * R * 1.10 + u * l * .75, e * R * 1.42 + u * l], geo.ngon(3 if lo else 10, .0021), caps=True), 'steel')
        tip = geo.lathe([(.0030, -.004), (.0034, .002), (0, .006)], 4 if lo else 16, False)          # the torn ends still glow
        glow.heat(tip, np.full(len(tip.v), .16), seed)
        g.add(tip, 'hot', xf=look(e * R * 1.42 + u * l, (e + u).normalized()))
        if i in (1, 3):
            X = look(e * R * 1.20 + u * l * .80, (e + u * .35).normalized())
            g.add(prism([(-.021, -.013), (.015, -.019), (.022, .008), (-.006, .020)], .0052, 0 if lo else .0008), 'armor', xf=X)
    for i, (t, l, lean) in enumerate(((.9, 1.35, .55), (3.4, 1.10, .40), (5.0, 1.55, .30))[:2 if cap else 3]):
        e, u = Vector((math.cos(t + seed), math.sin(t + seed), 0)), Vector((0, 0, 1))
        sd = Vector((-e.y, e.x, 0)) * r * (.45 if i % 2 else -.35)
        c_, q = _tube([e * r * .45, e * r * .52 + u * l * h * .55, e * r * (.60 + lean) + sd * .5 + u * l * h * .92, e * r * (.62 + lean * 1.5) + sd + u * l * h * .84], .0040, 6 if lo else 14, 5 if lo else 14, 'rubber')
        g.add(q, 'rubber')
        d = (Vector(c_[-1]) - Vector(c_[-2])).normalized()
        q = geo.lathe([(.0040, 0), (.0026, .0060), (0, .0085)], 5 if lo else 20, False)
        glow.heat(q, np.full(len(q.v), .10), seed)
        g.add(q, 'hot', xf=look(Vector(c_[-1]), d))
    return g


from organic import _weave                                                        # noqa: E402
