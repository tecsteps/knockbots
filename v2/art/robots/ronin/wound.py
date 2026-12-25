"""What is left when a limb comes off: a torn lacquer edge, the iron tube under it, a glowing core, one snapped shaft,
hoses and a cut lacing cord. Local Z points out of the body. Under 1100 triangles each."""
import random
from lac import *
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
        g.add(q, 'cord' if i == 1 else 'rubber')
        d = (Vector(c_[-1]) - Vector(c_[-2])).normalized()
        q = geo.lathe([(.0040, 0), (.0033, .0030), (.0012, .0066 + .0025 * i), (0, .0070 + .0025 * i)], 7 if lo else 20, False)      # frayed end: charred, only one with a spark in it
        if i == 0:
            glow.heat(q, np.full(len(q.v), .30), seed)
        g.add(q, 'hot' if i == 0 else 'burnt', xf=look(Vector(c_[-1]), d))
    return g


def hang(hj, seed=5):
    """Leg loss: the lower half of the snapped hip shaft and a hose still hang straight down, a hand's breadth below the skirt."""
    lo, g = Q.radial < 1, Group()
    y, top, end = hj.y - .012, hj.z - .055, .770
    m = 10 if lo else 72
    b = np.arange(m) * TAU / m
    s = .0150
    ring = lambda q, z, dx=0., dy=0.: np.c_[q * np.cos(b) + .010 + dx, q * np.sin(b) + y + dy, z + np.zeros(m)]
    strip = lambda c: [(i * m + j, (i + 1) * m + j, (i + 1) * m + (j + 1) % m, i * m + (j + 1) % m) for i in range(c) for j in range(m)]
    jag = .011 * np.sin(b * 2 + .6) + .005 * np.sin(b * 3 + seed)
    g.add(Geo(np.concatenate([ring(s, top), ring(s, end + .062), ring(s * 1.05, end + jag, .004, -.004)]), strip(2)), 'steel')
    for z in (end + .060, end + .098):                                            # two collars, the upper one gilt
        g.add(geo.lathe([(s * 1.02, 0), (s * 1.34, .0012), (s * 1.34, .0108), (s * 1.02, .012)], 12 if lo else 64, False), 'gold' if z > end + .08 else 'iron', xf=M((.010, y, z)))
    q = Geo(np.concatenate([ring(s * 1.05, end + jag, .004, -.004), ring(s * .55, end + .010 + jag * .4, .004, -.004), [[.014, y - .004, end + .012]]]), strip(1) + [(m + j, 2 * m, m + (j + 1) % m) for j in range(m)])
    glow.heat(q, np.r_[np.full(m, .60), np.full(m, .24), .05], seed + 2)
    g.add(q, 'hot')
    c_, q = _tube([(-.022, y + .006, top + .01), (-.026, y + .004, end + .07), (-.018, y - .004, end + .018), (-.030, y - .010, end - .012)], .0042, 6 if lo else 14, 5 if lo else 14, 'rubber')
    g.add(q, 'rubber')
    q = geo.lathe([(.0042, 0), (.0034, .003), (.0010, .008), (0, .0085)], 7 if lo else 20, False)
    g.add(q, 'burnt', xf=look(Vector(c_[-1]), (Vector(c_[-1]) - Vector(c_[-2])).normalized()))
    return g


def neck(S, seed=8):
    """Head loss: the neck column stands a hand's width out of the scarf and leans, the cloth is ripped open on the camera's
    side, singed along the tear and hangs down over the ring in tongues."""
    lo, rnd, g = Q.radial < 1, random.Random(seed), Group()
    n = S.head('neck')
    C = look(n + Vector((.004, 0, .078)), (.10, -.14, 1))
    g.add(stump(.050, .058, seed, 'head').xf(C))
    k = 14 if lo else 72                                                          # iron column with two bands, from the collar seat up to the tear
    g.add(geo.lathe([(.052, -.090), (.052, -.052), (.0545, -.050), (.0545, -.040), (.050, -.038), (.050, .004)] if not lo else [(.053, -.090), (.0535, -.040), (.050, -.036), (.050, .004)], k, False), 'iron', xf=C)
    # cloth: a strip from inside the ring over its crest and down the outside; the lower edge is torn
    m, rows = (34, 6) if lo else (260, 26)
    a = np.linspace(-2.75, 1.15, m)                                                # open towards the back; +x is front, -y the camera
    st = lambda x, p, q: (lambda y: y * y * (3 - 2 * y))(np.clip((x - p) / (q - p), 0, 1))
    ka = np.linspace(-2.75, 1.15, 15)
    kl = np.array([.02] + [rnd.uniform(.70, 1.0) if i % 2 else rnd.uniform(.22, .48) for i in range(13)] + [.02])
    kl[3:8] = [1.0, .42, 1.25, .55, 1.05]                                         # the long rip on the camera's side
    ln = np.interp(a, ka, kl)
    if not lo:
        ln = ln - .05 * np.abs(np.sin(a * 41)) * np.abs(np.sin(a * 13))
    t = np.linspace(0, 1, rows)
    V = []
    for i, x in enumerate(a):
        s = t * ln[i] * .118                                                       # arc length over the roll of the ring, radius 38 mm
        th = 2.2 - s / .038
        rr, zz = .038 * np.cos(np.maximum(th, -.45)), .038 * np.sin(np.maximum(th, -.45)) - np.maximum(0, -.45 - th) * .034
        wob = .0035 * np.sin(x * 9 + t * 3) + .0025 * np.sin(x * 23) * t
        q = .101 + rr + wob + .004
        V.append(np.c_[q * np.cos(x) - .006, q * 1.06 * np.sin(x), n.z + .052 + zz - .024 * np.cos(x) + .003])
    V = np.concatenate(V)
    F = [(i * rows + j, i * rows + j + 1, (i + 1) * rows + j + 1, (i + 1) * rows + j) for i in range(m - 1) for j in range(rows - 1)]
    q = Geo(V, F)
    f = F[len(F) // 2]
    if np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[1]]) @ (V[list(f)].mean(0) - np.array([-.006, 0, n.z + .03])) < 0:
        q.f = [x[::-1] for x in q.f]
    q.edge = np.concatenate([np.clip(np.r_[t] * (.35 + .65 * (l > .3)), 0, 1) for l in ln])
    g.add(q, 'singed')
    return g
