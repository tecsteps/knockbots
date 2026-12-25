"""What is left when a limb comes off: a torn forged edge, the iron tube under it, a glowing core, one snapped shaft,
hoses and tendons. Local Z points out of the body. Under 1100 triangles each."""
import random
from forge import *
from forms import _tube
import glow


def stump(r, h, seed, kind='arm', cap=False):
    lo, rnd, g = Q.radial < 1, random.Random(seed), Group()
    nt = 10 if cap else 12                                                  # five or six tongues, no two alike
    ka = np.sort((np.arange(nt) + [rnd.uniform(.1, .9) for _ in range(nt)]) * TAU / nt)
    kz = np.array([rnd.uniform(.45, 1.0) if i % 2 else rnd.uniform(-.10, .22) for i in range(nt)]) * h * (.62 if kind != 'arm' else .75)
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
    kf = np.array([(rnd.uniform(.10, .46) if rnd.random() < .7 else rnd.uniform(-.22, -.08)) if i % 2 else 0 for i in range(nt)])     # most are bent out, one or two in
    flare = r * (1.0 + per(a, ka, kf) * np.clip(H / h, 0, 1) ** 1.3)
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
    # a pit, not a lid: the rim is crusted, the heat sits deep between the shaft and the tube
    P_ = np.concatenate([col(R * .97, h * .16, m, b), col(R * .74, -h * .16, m, b), col(R * .36, -h * .22, m, b), [[0, 0, -h * .22]]])
    q = Geo(P_, strip(2, m) + [(2 * m + j, 2 * m + (j + 1) % m, 3 * m) for j in range(m)])
    glow.heat(q, np.r_[.72 + .2 * np.sin(b * 3 + seed), np.full(m, .22), np.full(m, .04), 0.0], seed)
    g.add(q, 'hot')
    # drive shaft, snapped at an angle
    s, top = r * (.24 if kind == 'head' else .30), h * (1.75 if kind == 'leg' and not cap else .86 if kind == 'leg' else .76)      # the snapped hip shaft hangs below the skirt
    tilt = lambda V: V + np.c_[0 * V[:, 0], 0 * V[:, 0], (1.35 * V[:, 0] - .62 * V[:, 1])]
    m = 10 if lo else 72
    b = np.arange(m) * TAU / m
    jg = h * .05 * (np.sin(b * 3 + seed) + .6 * np.sin(b * 5)) + np.array([rnd.uniform(-.07, .07) for _ in range(10)])[(np.arange(m) * 10 // m)] * h
    g.add(Geo(np.concatenate([col(s, 0 * b, m, b), tilt(col(s, top + jg, m, b))]), strip(1, m)), 'steel')
    P_ = np.concatenate([tilt(col(s, top + jg, m, b)), tilt(col(s * .55, top + h * .05, m, b)), [[0, 0, top + h * .02]]])
    q = Geo(P_, strip(1, m) + [(m + j, m + (j + 1) % m, 2 * m) for j in range(m)])
    glow.heat(q, np.r_[np.full(m, .86), np.full(m, .62), .45], seed + 1)
    g.add(q, 'hot')
    c = h * (.46 if kind != 'leg' else .52)
    g.add(geo.lathe([(s * 1.02, c), (s * 1.42, c), (s * 1.42, c + h * .13), (s * 1.02, c + h * .13)], 14 if lo else 64, False), 'steel')
    # tendons bent outwards; two scraps of lame still hang on them
    for i in range(3):
        t = TAU * (i + rnd.uniform(-.2, .2)) / 3 + .4
        e, u = Vector((math.cos(t), math.sin(t), 0)), Vector((0, 0, 1))
        l = h * rnd.uniform(.75, 1.15)
        g.add(sweep([e * R + u * h * .1, e * R * 1.10 + u * l * .75, e * R * 1.42 + u * l], geo.ngon(3 if lo else 10, .0021), caps=True), 'steel')
        if i == 0:                                                             # two of them still glow, each differently
            q = .72 if i else 1.0
            tip = geo.lathe([(.0021 * q, -.003), (.0024 * q, .001), (.0010 * q, .0052 * q), (0, .0062 * q)], 5 if lo else 16, False)
            glow.heat(tip, np.full(len(tip.v), .22 if i else .42), seed + i)
            g.add(tip, 'hot', xf=look(e * R * 1.42 + u * l, (e + u).normalized()))
        if i == 1:
            X = look(e * R * 1.20 + u * l * .80, (e + u * .35).normalized())
            g.add(prism([(-.021, -.013), (.015, -.019), (.022, .008), (-.006, .020)], .0052, 0 if lo else .0008), 'armor', xf=X)
    R_ = (.0050, .0038, .0030)
    for i, (t, l, lean) in enumerate(((.9, 1.35, .55), (3.4, 1.05, .46), (5.0, 1.75, .28), (2.1, .80, .62), (4.2, 1.45, .12), (5.7, .62, .70))[:4 if cap else 6]):
        e, u = Vector((math.cos(t + seed), math.sin(t + seed), 0)), Vector((0, 0, 1))
        sd = Vector((-e.y, e.x, 0)) * r * (.45 if i % 2 else -.35)
        c_, q = _tube([e * r * .45, e * r * .52 + u * l * h * .55, e * r * (.60 + lean) + sd * .5 + u * l * h * .92, e * r * (.62 + lean * 1.5) + sd + u * l * h * (.84 - .16 * (i % 3))], R_[i % 3], 4 if lo else 14, 4 if lo else 14, 'rubber')
        g.add(q, 'cable' if i in (1, 4) else 'rubber')
        d = (Vector(c_[-1]) - Vector(c_[-2])).normalized()
        q = geo.lathe([(R_[i % 3], 0), (R_[i % 3] * .8, .0030), (0, .0042)], 4 if lo else 20, False)      # charred end, copper strands stand out of it
        if i == 0:
            glow.heat(q, np.full(len(q.v), .30), seed)
        X = look(Vector(c_[-1]), d)
        g.add(q, 'hot' if i == 0 else 'burnt', xf=X)
        for j in range(3 if lo else 7):
            a_ = TAU * j / (3 if lo else 7) + i
            e_ = Vector((math.cos(a_), math.sin(a_), 0))
            g.add(sweep([e_ * .0016, e_ * .0030 + Vector((0, 0, .010)), e_ * (.007 + .004 * ((i + j) % 3)) + Vector((0, 0, .016 + .005 * ((i * 2 + j) % 3)))][::2 if lo else 1], ngon(3 if lo else 6, .0013 if lo else .0009), caps=not lo), 'copper', xf=X)
    return g


def neck(S, seed=8):
    """Head loss: the neck column leans out of the collar, the leather boot is burst, the fire stands open in it."""
    g = Group()
    n = S.head('neck')
    C = look(n + Vector((.062, 0, .070)), (.62, -.12, .85))
    g.add(stump(.062, .060, seed, 'head').xf(C))
    k = 11 if Q.radial < 1 else 72
    g.add(geo.lathe([(.072, -.110), (.074, -.060), (.068, -.052), (.068, -.036), (.062, -.030), (.062, .004)], k, False), 'iron', xf=C)
    lo, rnd = Q.radial < 1, random.Random(seed)
    m = 14 if lo else 216                                                         # leather: rolled down over the iron, ripped in tongues
    a = np.arange(m) * TAU / m
    kz = np.array([rnd.uniform(.012, .050) for _ in range(9)])
    H = np.interp(a, np.linspace(0, TAU, 10), np.r_[kz, kz[0]])
    ring_ = lambda R, z: np.c_[R * np.cos(a), R * np.sin(a), z + np.zeros(m)]
    q = Geo(np.concatenate([ring_(.064, -.012), ring_(.080, -.016), ring_(.090 + H * .15, -.026 - H)]), [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(2) for j in range(m)])
    f = q.f[m]
    if np.cross(q.v[f[1]] - q.v[f[0]], q.v[f[2]] - q.v[f[1]]) @ (q.v[f[0]] * (1, 1, 0)) < 0:
        q.f = [x[::-1] for x in q.f]
    g.add(q, 'leather', xf=C)
    return g
