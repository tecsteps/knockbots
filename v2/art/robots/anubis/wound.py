"""What is left when a limb comes off: a torn bronze edge, the iron tube under it, a glowing core, one snapped shaft,
hoses and a bared copper winding. Local Z points out of the body. Under 1100 triangles each."""
import random
from temple import *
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
    if not lo:                                                                     # small bites in the edge
        H = H - h * .035 * np.abs(np.sin(a * 17 + seed)) * np.abs(np.sin(a * 5 + 1)) ** .5
    col = lambda R, z, k=n, b=a: np.c_[R * np.cos(b), R * np.sin(b), z + np.zeros(k)]
    strip = lambda c, k: [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(c) for j in range(k)]
    w = .0085
    flare = r * (1.0 + .10 * np.clip(H / h, 0, 1))
    g.add(Geo(np.concatenate([col(r * .985, -h * .50), col(r, -h * .10), col(flare, H - .0010)]), strip(2, n)), 'armor')
    g.add(Geo(np.concatenate([col(flare, H - .0010), col(flare - w * .55, H + .0006), col(flare - w, H - .0045), col(r - w, -h * .30)]), strip(3, n)), 'torn')
    # iron tube of the limb, torn higher than the lacquer
    m = 14 if lo else 224
    b = np.arange(m) * TAU / m
    kb = (ka + .37) % TAU
    o = np.argsort(kb)
    HL = per(b, kb[o], (kz * .55 + h * np.array([rnd.uniform(.25, .75) for _ in range(nt)]))[o])
    R = r * .74
    if lo:
        q = Geo(np.concatenate([col(R, -h * .40, m, b), col(R * 1.04, HL, m, b), col(R * 1.04 - .0022, HL, m, b), col(R - .0022, -h * .40, m, b)]), strip(3, m))
        g.add(q, 'torn')
    else:                                                                         # sheet iron, torn in tongues and rolled outwards
        k = 24
        T = np.linspace(0, 1, k)[:, None]
        Z = -h * .40 + (HL + h * .40) * T
        rad = R * (1 + .04 * T + .16 * T ** 5) + .0008 * np.sin(b[None] * 31 + 9 * T)
        V = np.stack([rad * np.cos(b), rad * np.sin(b), Z], -1).reshape(-1, 3)
        top = rad[-1]
        q = Geo(np.concatenate([V, col(top - .0030, HL + .0004, m, b), col(R - .0030, -h * .40, m, b)]), strip(k + 1, m))
        g.add(q, 'torn')
    # core: a pool of heat behind everything
    m = 12 if lo else 64
    b = np.arange(m) * TAU / m
    P_ = np.concatenate([col(R * .97, h * .06, m, b), col(R * .68, h * .30, m, b), col(R * .34, h * .40, m, b), [[0, 0, h * .40]]])
    q = Geo(P_, strip(2, m) + [(2 * m + j, 2 * m + (j + 1) % m, 3 * m) for j in range(m)])
    glow.heat(q, np.r_[np.full(m, .50), np.full(m, .20), np.full(m, .05), 0.0], seed)
    g.add(q, 'hot')
    # drive shaft, snapped at an angle
    s, top = r * (.24 if kind == 'head' else .30), h * (1.75 if kind == 'leg' and not cap else .86 if kind == 'leg' else .76)      # the snapped hip shaft hangs below the skirt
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
    # tendons bent outwards; two scraps of lame still hang on them
    for i in range(3 if cap else 5):
        t = TAU * (i + rnd.uniform(-.2, .2)) / 5 + .4
        e, u = Vector((math.cos(t), math.sin(t), 0)), Vector((0, 0, 1))
        l = h * rnd.uniform(.75, 1.15)
        g.add(sweep([e * R + u * h * .1, e * R * 1.10 + u * l * .75, e * R * 1.42 + u * l], geo.ngon(3 if lo else 10, .0021), caps=True), 'steel')
        if i in (0, 3):                                                             # two of them still glow, each differently
            q = .72 if i else 1.0
            tip = geo.lathe([(.0021 * q, -.003), (.0024 * q, .001), (.0010 * q, .0052 * q), (0, .0062 * q)], 5 if lo else 16, False)
            glow.heat(tip, np.full(len(tip.v), .22 if i else .42), seed + i)
            g.add(tip, 'hot', xf=look(e * R * 1.42 + u * l, (e + u).normalized()))
        if i in (1, 3):
            X = look(e * R * 1.20 + u * l * .80, (e + u * .35).normalized())
            g.add(prism([(-.021, -.013), (.015, -.019), (.022, .008), (-.006, .020)], .0052, 0 if lo else .0008), 'armor', xf=X)
    for i, (t, l, lean) in enumerate(((.9, 1.35, .55), (3.4, 1.10, .40), (5.0, 1.55, .30))[:2 if cap else 3]):
        e, u = Vector((math.cos(t + seed), math.sin(t + seed), 0)), Vector((0, 0, 1))
        sd = Vector((-e.y, e.x, 0)) * r * (.45 if i % 2 else -.35)
        c_, q = _tube([e * r * .45, e * r * .52 + u * l * h * .55, e * r * (.60 + lean) + sd * .5 + u * l * h * .92, e * r * (.62 + lean * 1.5) + sd + u * l * h * .84], .0040, 6 if lo else 14, 5 if lo else 14, 'rubber')
        g.add(q, 'copper' if i == 1 else 'rubber')
        d = (Vector(c_[-1]) - Vector(c_[-2])).normalized()
        q = geo.lathe([(.0040, 0), (.0033, .0030), (.0012, .0066 + .0025 * i), (0, .0070 + .0025 * i)], 7 if lo else 20, False)      # frayed end: charred, only one with a spark in it
        if i == 0:
            glow.heat(q, np.full(len(q.v), .30), seed)
        g.add(q, 'hot' if i == 0 else 'burnt', xf=look(Vector(c_[-1]), d))
    return g


def neck(S, seed=8):
    """Head loss: the snapped neck column leans in the ring of the collar, which closes over it in the game."""
    lo, g = Q.radial < 1, Group()
    n = S.head('neck')
    C = look(n + Vector((.004, 0, .034)), (.10, -.14, 1))
    g.add(stump(.052, .062, seed, 'head').xf(C))
    k = 14 if lo else 72
    # the top race of the neck: torn open on one side, its rim bent out in tongues of different length
    n_ = 16 if lo else 220
    b = np.arange(n_) * TAU / n_
    rnd = random.Random(21)
    kn = 7
    ka = np.sort((np.arange(kn) + [rnd.uniform(.15, .85) for _ in range(kn)]) * TAU / kn)
    kh = np.array([rnd.uniform(.60, 1) if i % 2 else rnd.uniform(-.25, .20) for i in range(kn)])
    H = np.interp(b, np.r_[ka - TAU, ka, ka + TAU], np.r_[kh, kh, kh]) * .052
    if not lo:
        H = H - .0016 * np.abs(np.sin(b * 23)) * np.abs(np.sin(b * 7 + 1))
    out = np.clip(H / .052, 0, 1) ** 1.3 * .036 + .0045 * np.sin(b * 2 + .6) + .002
    W0, sq = -.034, 1 + .05 * np.cos(2 * b + .5)
    row = lambda R, z: np.c_[R * sq * np.cos(b), R * sq * np.sin(b), z + np.zeros(n_)]
    R1 = .0650
    strip = lambda c: [(i * n_ + j, i * n_ + (j + 1) % n_, (i + 1) * n_ + (j + 1) % n_, (i + 1) * n_ + j) for i in range(c) for j in range(n_)]
    g.add(Geo(np.concatenate([row(R1 - .002, W0), row(R1, W0 + .012), row(R1 + out * .35, W0 + .020 + (H - W0 - .020) * .5), row(R1 + out, H)]), strip(3)), 'gold', xf=C)
    g.add(Geo(np.concatenate([row(R1 + out, H), row(R1 + out - .0040, H + .0008), row(R1 + out * .3 - .0055, W0 + .020 + (H - W0 - .020) * .5), row(R1 - .0070, W0 + .004)]), strip(3)), 'torn', xf=C)
    return g
