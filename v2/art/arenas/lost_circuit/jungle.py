"""Geometry of Lost Circuit: a raised road through a flooded forest, and what lies beside it. Engine axes, metres. The Sleeper himself is in sleeper.py."""
import math
import numpy as np
import skylight, trees
from mathutils import Vector
from sculpt import noise as noise3
WY = -7.0; EDGE = -6.2; rnd = np.random.default_rng(4); U = lambda a, b: float(rnd.uniform(a, b))
n2 = lambda x, z, f=1.0, k=0.0, o=3: float(noise3(np.array([[x, 0, z]], 'f4'), f, o, k)[0])
CELL = dict(ficus=(0, 0), feather=(1, 0), palm=(0, 1), climber=(1, 1))


def card(m, g, cell, root, d, w, L, side=None, droop=.25, parts=2, mat='leaves'):
    """One spray: hangs on at `root`, grows along d and bends down towards its tip."""
    u0, v0 = (q / 2 + .003 for q in CELL[cell]); d = Vector(d).normalized(); s = Vector(side) if side else d.cross(Vector((0, 1, 0))); s = (s - d * s.dot(d)); s = s.normalized() if s.length > 1e-3 else d.orthogonal().normalized(); q, R = Vector(root), []
    for i in range(parts + 1): R.append((q.copy(), i / parts)); d = (d + Vector((0, -droop, 0)) * (2 / parts)).normalized(); q = q + d * L / parts
    for (a, f), (b, h) in zip(R, R[1:]): m.add(g, mat, [b - s * w / 2, b + s * w / 2, a + s * w / 2, a - s * w / 2], [(0, 1, 2, 3)], [[(u0, v0 + .494 * (1 - h)), (u0 + .494, v0 + .494 * (1 - h)), (u0 + .494, v0 + .494 * (1 - f)), (u0, v0 + .494 * (1 - f))]])


def giant_tree(m, i, p, H, R, seed, n=200, kind='ficus', size=2.6, lean=(0, 0), butt=1.0, vines=5, seg=12, g='near'):
    """An emergent of the rainforest: buttress roots, a bare pillar, few great limbs high up, a flat crown of separate clouds with sky between them."""
    r = np.random.default_rng(seed); x, y, z = p; T = H * .036; lf = f'leaf{i}'; top = Vector((x + lean[0], y + H * .66, z + lean[1])); P = [Vector((x, y - 1.0, z)).lerp(top, f) + Vector((math.sin(f * 5 + seed) * .35, 0, math.cos(f * 4 + seed) * .3)) * f for f in np.linspace(0, 1, 9)]
    m.tube(g, 'bark', P, [T * (1.30 - .55 * f) for f in np.linspace(0, 1, 9)], seg); c0 = P[1]
    for k in range(int(6 * butt)):      # buttresses: tall thin walls of root that run out over the ground
        a = 2 * math.pi * (k + r.uniform(-.25, .25)) / max(1, int(6 * butt)); o = Vector((math.cos(a), 0, math.sin(a))); L, h = T * r.uniform(3.4, 5.2), T * r.uniform(4.0, 6.5) * (.45 if g == 'woods' else 1); w = o.cross(Vector((0, 1, 0))); V, F, uv = [], [], []; N = 7
        for q in range(N + 1):
            f = q / N; c = Vector((x, y, z)) + o * (T * .7 + L * f) + w * (math.sin(f * 4 + k) * T * .5 * f); t = T * (.24 - .13 * f); hh = h * (1 - f) ** 1.9 + T * .22
            V += [c - w * t * 1.5 - Vector((0, .4, 0)), c - w * t + Vector((0, hh * .75, 0)), c + Vector((0, hh, 0)), c + w * t + Vector((0, hh * .75, 0)), c + w * t * 1.5 - Vector((0, .4, 0))]
            if q:
                for s in range(4): b = 5 * q + s; F.append((b - 5, b - 4, b + 1, b)); uv.append([(L * f / 2.4, (0, .75, 1, .75, 0)[s] * hh / 2.4 + s * .1), (L * f / 2.4, (0, .75, 1, .75, 0)[s + 1] * hh / 2.4 + s * .1), (L * (f - 1 / N) / 2.4, (0, .75, 1, .75, 0)[s + 1] * hh / 2.4 + s * .1), (L * (f - 1 / N) / 2.4, (0, .75, 1, .75, 0)[s] * hh / 2.4 + s * .1)][::-1])
        m.add(g, 'bark', V, F, uv)
    clouds = []; M = 6 if n > 90 else 4
    for k in range(M):
        a = 2 * math.pi * (k + r.uniform(-.3, .3)) / M; o = Vector((math.cos(a), 0, math.sin(a))); st = P[6 + k % 3]; e = Vector((x + lean[0], y + H * r.uniform(.80, .95), z + lean[1])) + o * R * r.uniform(.42, .78); mid = st.lerp(e, .55) + Vector((0, -H * .02, 0)) + o * R * .06; q = [st, st.lerp(mid, .5) + Vector((0, H * .01, 0)), mid, mid.lerp(e, .6) + Vector((0, H * .02, 0)), e]
        m.tube(g, 'bark', q, [T * .50, T * .40, T * .30, T * .2, T * .1], max(5, seg // 2)); rr = R * r.uniform(.36, .52); clouds.append((e, rr))
        for b in range(3): a2 = a + r.uniform(-1.3, 1.3); f = mid + Vector((math.cos(a2) * rr, H * r.uniform(.05, .11), math.sin(a2) * rr)); m.tube(g, 'bark', [mid, mid.lerp(f, .5) + Vector((0, .2, 0)), f], [T * .2, T * .13, T * .05], 4); clouds.append((f, rr * .8)) if b == 0 else None
    clouds.append((top + Vector((0, H * .26, 0)), R * .5)); m.tube(g, 'bark', [P[-1], P[-1].lerp(top + Vector((0, H * .24, 0)), .5), top + Vector((0, H * .24, 0))], [T * .55, T * .35, T * .1], 6); W = np.array([c[1] ** 2 for c in clouds]); W /= W.sum()
    for k in range(n):
        c, rr = clouds[int(r.choice(len(clouds), p=W))]; a = r.random() * 2 * math.pi; el = r.uniform(-.25, 1) ** 1; o = Vector((math.cos(a) * math.sqrt(1 - min(1, el * el)), el * .55, math.sin(a) * math.sqrt(1 - min(1, el * el)))); s = size * r.uniform(.8, 1.25); q = c + Vector((o.x * rr * .72, o.y * rr * .75, o.z * rr * .72)); d = o + Vector((r.uniform(-.5, .5), r.uniform(-.25, .35), r.uniform(-.5, .5))); card(m, lf, kind if r.random() < .8 else 'feather', q, d, s, s * .95, (r.normal(), r.normal() * .5, r.normal()), .32)
    for k in range(vines):      # lianas: a thick rope of two stems from a limb to the ground, green all the way down, fuller towards the top
        c, rr = clouds[int(r.integers(len(clouds)))]; q = c.lerp(P[-1], r.uniform(.25, .6)); L = q.y - y - r.uniform(.0, .35) * H * .5; sw = [Vector((math.sin(f * 5 + k) * .22, -L * f, math.cos(f * 4 + k) * .22)) for f in np.linspace(0, 1, 9)]
        for h in (0, 1): m.tube(g, 'bark', [q + v + Vector((.07 * math.cos(6 * j / 8 * 2 + 3.1 * h), 0, .07 * math.sin(6 * j / 8 * 2 + 3.1 * h))) for j, v in enumerate(sw)], .055 - .015 * h, 4)
        N = int(L / .55)
        for j in range(N): f = j / N; e = q + sw[0].lerp(sw[-1], f) + Vector((math.sin(f * 5 + k) * .22, 0, math.cos(f * 4 + k) * .22)); w = 1.25 - .55 * f; b = 2.4 * j + k; card(m, lf + 'v', ('climber', 'feather', 'ficus')[j % 3], e, (math.cos(b) * .75, -.75, math.sin(b) * .75), w, w * 1.15, None, .35, 2)
    for k in range(int(18 * butt)): f = r.uniform(.05, .66); a = r.random() * 6.3; c = P[0].lerp(P[-1], f); card(m, lf + 'v', ('climber', 'feather')[k % 2], c + Vector((math.cos(a) * T * 1.1, 1.0, math.sin(a) * T * 1.1)), (math.cos(a) * .45, -1, math.sin(a) * .45), 1.5, 1.9, (-math.sin(a), 0, math.cos(a)), .10, 2)      # climbers on the trunk


def palm(m, i, p, H, seed, n=13, L=3.4, lean=.5, g='near'):
    r = np.random.default_rng(seed); x, y, z = p; a = r.random() * 6.3; P = [Vector((x + math.cos(a) * lean * f * f * H * .25, y - .5 + (H + .5) * f, z + math.sin(a) * lean * f * f * H * .25)) for f in np.linspace(0, 1, 7)]; m.tube(g, 'bark', P, [.17, .14, .13, .125, .12, .12, .13], 7); t = P[-1]
    for k in range(n): b = 2.4 * k; e = 1.75 - 1.95 * k / n; l = L * r.uniform(.8, 1.1); card(m, f'leaf{i}', 'palm', t, (math.cos(b), e, math.sin(b)), l * .46, l, None, .80, 5)


def fern(m, i, p, s, seed, n=9): r = np.random.default_rng(seed); [card(m, f'leaf{i}', 'palm' if k % 3 else 'climber', p, (math.cos(2.4 * k), r.uniform(.4, 1.2), math.sin(2.4 * k)), s * .42, s * r.uniform(.7, 1.1), None, .45, 3) for k in range(n)]


# ------------------------------------------------------------- the land
PEAKS = [(-62, -150, 60, 23), (-22, -235, 80, 30), (36, -186, 56, 25), (78, -140, 72, 25), (-105, -230, 98, 36), (112, -260, 104, 38), (8, -330, 96, 34), (-58, -400, 130, 46), (62, -390, 122, 44), (-170, -330, 124, 52), (185, -360, 134, 52), (-130, -110, 50, 27), (140, -120, 62, 30), (-14, -150, 23, 13), (58, -112, 26, 12)]      # x, z, height, radius of the karst towers


def tower(k):
    """Karst: walls as steep as they stand, a waist where the water gnaws, broken shoulders, a wild top. Gives place(angle, height 0..1)."""
    px, pz, h, R = PEAKS[k]; r = np.random.default_rng(300 + k); lean = r.uniform(-.22, .22, 2); ax, tw = r.uniform(.75, 1.3), r.random() * 3.1; cut = r.uniform(.55, .8); side = r.random() * 6.3
    def place(a, s):
        c = math.cos(a - side); hh = h * (1 - .24 * max(0, c)); q = max(0, (s - cut) / (1 - cut)); rr = R * (1.10 - .26 * s + .16 * max(0, .12 - s) / .12) * math.sqrt(max(0, 1 - q ** 2.4)); u, v = math.cos(a - tw) * rr * ax, math.sin(a - tw) * rr / ax; x, z = px + u * math.cos(tw) - v * math.sin(tw), pz + u * math.sin(tw) + v * math.cos(tw); y = WY - 4 + (hh + 4) * s
        n1, n2_, n3 = n2(x + .5 * y, z + .3 * y, .9 / R, k), n2(x, z, 2.6 / R, k + 1), n2(x + y, z - y, 7.0 / R, k + 2, 2); w = R * (.30 * n1 + .16 * n2_ + .07 * n3) * (1 - .6 * q); ln = math.hypot(x - px, z - pz) + 1e-6; led = .05 * R * abs(math.sin(y * 9 / R + 3 * n1)); return (x + (x - px) / ln * (w + led) + lean[0] * (y - WY) * .5, y + (.10 * h * (n1 + .8 * n2_ + .4 * n3)) * min(1, s * 2.2) * (.4 + q), z + (z - pz) / ln * (w + led) + lean[1] * (y - WY) * .5)
    return place


def puff(m, g, x, y, z, r, kind=None, ridge=False, size=1.0, at=None):
    """A whole tree as one upright picture turned to the road (trees.py)."""
    p = np.array([c[4 if ridge else 3] for c in trees.CELLS]); i = int(r.choice(trees.BUSHES)) if kind else int(r.choice(len(p), p=p / p.sum())); _, h0, h1 = trees.CELLS[i][:3]; H = r.uniform(h0, h1) * size; i, H = at or (i, H); u, v, c = trees.cell(i); w = H * r.uniform(.47, .58)
    d = Vector((-x, 0, 7 - z)).normalized(); s = Vector((d.z, 0, -d.x)) * w; b, t = Vector((x, y - H * .05, z)), Vector((r.uniform(-.05, .05) * H, H, 0)); ua, ub = u, u + c      # never turned round: the sun is in the picture
    m.add(g, 'grove', [b - s, b + s, b + s + t, b - s + t], [(0, 1, 2, 3)], [[(ua, v), (ub, v), (ub, v + c), (ua, v + c)]])


def land_y(x, z):
    """Shores round the lake; the towers stand in and behind them."""
    s = max(0, abs(x) - (30 + .22 * max(0, -z - 40) - 14 * math.exp(-((z + 75) / 26) ** 2) * (x > 0))) / 9; b = max(0, -z - 118 - 14 * math.sin(x * .05)) / 14; e = min(1, max(s, b)); return WY - 3 + 5.2 * e + 3.0 * n2(x, z, .035, 1) * e + 7 * min(1.5, max(s, b) * .22) + 6.5 * e * abs(n2(x, z, .10, 7, 2))


def land(m):
    X = np.linspace(-1, 1, 89); X = np.sign(X) * np.abs(X) ** 1.5 * 430; D = np.concatenate([np.linspace(-20, 28, 7)[:-1], np.linspace(0, 1, 52) ** 1.5 * 400 + 28]); V = [(float(x * (.50 + .5 * min(1, max(0, d) / 220))), 0, -float(d)) for d in D for x in X]; V = [(x, land_y(x, z), z) for x, _, z in V]; w = len(X); F, uv = [], []
    for j in range(len(D) - 1):
        for i in range(w - 1):
            a = j * w + i; f = (a, a + 1, a + w + 1, a + w)
            if max(V[k][1] for k in f) < WY - 1.2: continue
            n = (Vector(V[f[2]]) - Vector(V[f[0]])).cross(Vector(V[f[3]]) - Vector(V[f[1]])); F.append(f); T = 14 if V[a][2] > -70 else 60; steep = abs(n.y) < .45 * n.length; uv.append([((V[k][2] if abs(n.x) > abs(n.z) else V[k][0]) / T, V[k][1] / T) if steep else (V[k][0] / T, -V[k][2] / T) for k in f])
    m.add('land', 'canopy', V, F, uv); r = np.random.default_rng(77)
    for k, (px, pz, h, R) in enumerate(PEAKS):
        far = -pz > 300; A, S = (36, 13) if far else (56, 22); P = tower(k); V = [P(2 * math.pi * i / A, (j / S)) for j in range(S + 1) for i in range(A)]; part = dict(cliff=([], []), canopy=([], []))
        for j in range(S):
            for i in range(A):
                f = (j * A + i, j * A + (i + 1) % A, (j + 1) * A + (i + 1) % A, (j + 1) * A + i); p = [Vector(V[q]) for q in f]; n = (p[2] - p[0]).cross(p[3] - p[1])
                if n.length < 1e-6 or p[0].z < pz - R * .55: continue      # nobody sees the back
                ny = abs(n.y) / n.length; c = (p[0] + p[2]) / 2; s = (j + .5) / S; rock = s > .05 and ny < .64; F, U = part['cliff' if rock else 'canopy']; T = 30 if rock else 60; F.append(f[::-1]); U.append([(2 * math.pi * R * (q[0] / A) / T, V[q[1]][1] / T) for q in ((i, f[0]), (i + 1, f[1]), (i + 1, f[2]), (i, f[3]))][::-1])
        for mat, (F, U) in part.items():
            if F: used = sorted({q for f in F for q in f}); ix = {q: i for i, q in enumerate(used)}; m.add('land', mat, [V[q] for q in used], [tuple(ix[q] for q in f) for f in F], U)
        for q in range(64 if not far else 34):      # single trees on the ridge, on ledges and at the foot
            a = r.uniform(.05, 3.09); s = r.choice((r.uniform(.80, .99), r.uniform(.35, .85), .10), p=(.62, .30, .08)); x, y, z = P(a, min(s, .94)); puff(m, 'grove', x, y - (2.4 if s > .7 else .6), z + 1.0, r, None if s > .2 else 'bush', True, (.62 if s > .2 else 1) * (1.35 if far else 1))
    c = 0
    while c < 420:      # the wall of trees along the water
        x, z = r.uniform(-1, 1), -r.uniform(2, 190); x = x * (70 + .5 * -z); y = land_y(x, z)
        if WY - .4 < y < WY + 10 and not (z < -100 and any(abs(x / -z - q) < .035 for q in GAPS)): puff(m, 'grove', x, y, z, r, size=1 if z < -60 else .85); c += 1
    c = 0
    while c < 900:      # undergrowth: nobody sees bare ground from the road
        x, z = r.uniform(-1, 1), r.uniform(-150, 14); x = x * (75 + .5 * max(0, -z)); y = land_y(x, z)
        if WY - .1 < y < WY + 13 and abs(x) > 17: puff(m, 'grove', x, y, z, r, 'bush', size=r.uniform(.55, 1.1)); c += 1


GAPS = (.135, -.028, -.34, .55)      # where the view to falling water stays open: x over depth
def falls(m):
    """Water over the rock faces. Each fall is a few drops from ledge to ledge; in each, wide slow veils and narrow fast threads lie over each other, longer and faster the deeper they fall. White spray where it lands, mist over it.
    The name of the group carries the speed: fall|n = n / 64 lengths of the picture per second."""
    r = np.random.default_rng(31)
    for k, a, s1, w, drops in ((2, 2.42, .74, 5.5, 2), (13, .80, .90, 3.6, 2), (13, 1.02, .55, 1.3, 1), (0, 1.0, .68, 5.5, 3), (14, 2.2, .85, 3.2, 1)):
        P = tower(k); top, foot = Vector(P(a, s1)), Vector(P(a, .05)); foot.y = max(foot.y, WY); rock = [P(.05 + 3.04 * i / 70, j / 40) for i in range(71) for j in range(41)]
        front = lambda x, y, ww: max([c for x_, y_, c in rock if abs(x_ - x) < ww * .5 + 1.2 and abs(y_ - y) < 2.4] + [min(top.z, foot.z)])
        cuts = [0] + sorted(r.uniform(.3, .75, drops - 1)) + [1]; x = top.x; zb = None
        for q, (f0, f1) in enumerate(zip(cuts, cuts[1:])):
            y0, y1 = top.y + (foot.y - top.y) * f0, top.y + (foot.y - top.y) * f1; x1 = x + (foot.x - top.x) * .3 * (f1 - f0); wd = w * (1 + .35 * q); z = max(front(x + (x1 - x) * t, y0 + (y1 - y0) * t, wd) for t in np.linspace(0, 1, 7)) + 1.0
            H0 = y0 - y1; m.quad('wet', 'air', (x - wd * 1.25, y0 + 1.0, z - .7), (x - wd * 1.25, y1 - 2.0, z - .7), (x1 + wd * 1.35, y1 - 2.0, z - .7), (x1 + wd * 1.35, y0 + 1.0, z - .7), uv=(.752, .502, .998, .998)) if H0 > 0 else None
            # threads from the lip, each thins out at its own height; below only torn strands, wider and faster
            LAY = [(1, w_, o_, sp, 0, 1) for w_, o_, sp in ((.20, -.78, 41), (.15, .80, 47))] + [(0, r.uniform(.30, .52), (i - 3) * .125 + r.uniform(-.05, .05), (24, 27, 29, 33, 36, 38)[r.integers(6)], 0, r.uniform(.40, 1)) for i in range(7)] + [(1, w_, o_, sp, b_, 1) for w_, o_, sp, b_ in ((1.25, 0, 27, .10), (1.0, .10, 36, .28), (.8, -.16, 46, .40))]
            for lay, (torn, rel, off, speed, t0, t1) in enumerate(LAY):
                V, uv = [], []; ww = wd * rel; v0 = r.random(); lip = r.uniform(-.7, .5); sway = r.uniform(-.10, .10); ua = .25 * torn + .004; ub = ua + .242
                for j in range(9):
                    q_ = (j / 8) ** 1.5; t = t0 + (t1 - t0) * q_; c = Vector((x + (x1 - x) * t + wd * (off * (.8 + .5 * t) + sway * math.sin(7 * t + 9 * v0) * t), y0 + (y1 - y0) * t + (lip if j == 0 else 0), z + .22 * lay - (1.6 if t < .02 else 0))); h = ww * ((.46 * (1 - q_ ** 2.2) + .03) * (.34 if j == 0 else .74 if j == 1 else 1) if not torn else (.10 + .46 * min(1, q_ * 2.2) ** .8)); V += [c - Vector((h, 0, 0)), c + Vector((h, 0, 0))]; uv.append(v0 - (y0 - y1) / 24 * t ** .62)
                for j in range(1, 9): m.add(f'fall|{speed}' + ('|a' if j == 1 else '|b' if j == 2 else '|y' if j == 7 else '|z' if j == 8 else ''), 'air', V[2 * j - 2:2 * j + 2], [(2, 3, 1, 0)], [[(ua, uv[j]), (ub, uv[j]), (ub, uv[j - 1]), (ua, uv[j - 1])]])      # the letter: both ends fade, see life.py
            for i in range(5 if q == drops - 1 else 4): W = wd * (.85 + .35 * i); H = W * (.95 - .1 * i); cx = x1 + r.uniform(-.25, .25) * wd; m.quad('spray', 'air', *[(cx + sx * W, y1 - H * .32 + sy * H, z + 1.8 + .7 * i) for sx, sy in ((-1, 0), (1, 0), (1, 1), (-1, 1))], uv=(.502, .502, .748, .998))
            for i in range(3): W = wd * r.uniform(.28, .45); cx = x1 + (i - 1) * wd * .42; m.quad('spray', 'air', *[(cx + sx * W, y1 - W * .5 + sy * W * 1.3, z + 1.4 + .2 * i) for sx, sy in ((-1, 0), (1, 0), (1, 1), (-1, 1))], uv=(.502, .502, .748, .998))      # foam where it lands
            for i in range(2): W = wd * r.uniform(.45, .6); cx = x + (i - .5) * wd * .5; m.quad('spray', 'air', *[(cx + sx * W, y0 - W * .75 + sy * W * 1.2, z + 1.2 + .2 * i) for sx, sy in ((-1, 0), (1, 0), (1, 1), (-1, 1))], uv=(.502, .502, .748, .998))      # it already breaks at the lip
            if q == 0:
                for i, o_ in enumerate((-.78, -.2, .34, .82)): puff(m, 'grove', x + o_ * wd, y0 - (.2 if i in (0, 3) else 1.0), z + 1.3 + .1 * i, r, at=(int(r.choice(trees.BUSHES)), wd * r.uniform(.42, .62)))      # bushes on the lip: no fall begins with a cut
            x = x1
        for i in range(2): W = 9 + 5 * i; m.quad('mist', 'air', *[(x + sx * W, max(foot.y, WY) - 1.5 + sy * (6 + 2 * i), z + 4 + i) for sx, sy in ((-1, 0), (1, 0), (1, 1), (-1, 1))], uv=(.502, .002, .998, .498))
    for x, y, z, w, h in ((3.2, -5.6, -36.4, 8.5, 2.6), (14.5, -5.9, -39.6, 11, 3.8), (21, -6.0, -46.5, 12, 4.6), (-13, -6.4, -56, 17, 5.0), (4, -6.6, -62, 26, 5.5), (-40, -6, -118, 44, 13), (30, -6, -125, 46, 14), (0, -4, -205, 90, 24), (-70, -2, -290, 110, 38), (75, -2, -300, 110, 38)): m.quad('mist', 'air', (x - w, y, z), (x + w, y, z), (x + w, y + h, z), (x - w, y + h, z), uv=(.502, .002, .998, .498))


def beams(m):
    """The low sun comes in from the left, between the crowns, and shows in the mist round the Sleeper."""
    s = Vector(skylight.SUN); r = np.random.default_rng(23)
    for x, y, z, W, L in ((-5.5, -6.5, -37, 3.6, 40), (5, -6.5, -39, 5.2, 46), (17, -6.5, -47, 4.0, 48), (-4, -6.5, -72, 8, 64)):
        a = Vector((x, y - 2, z)); b = a + s * L; e = Vector((0, 2, 7)); d = (b - a).cross((a + b) / 2 - e).normalized() * W; m.quad('shaft', 'shaft', tuple(a - d), tuple(a + d), tuple(b + d * 1.25), tuple(b - d * 1.25), uv=(0, 0, 1, 1))


# ------------------------------------------------------------- the visitors
def cellof(name): import maps_paint as mp; i = mp.index(name); return ((i % 4 + .3) / 4, (i // 4 + .3) / 4, (i % 4 + .7) / 4, (i // 4 + .7) / 4)


def folk(m):
    import people as pe
    x0, x1, z, y = pe.WALK; C = cellof; wd = C('wood')
    for i in range(int((x1 - x0) / .32)): m.box('walk', 'paint', (x0 + .16 + .32 * i, y - .05 + U(-.012, .012), z), (.28, .07, 2.3 + U(-.12, .12)), cell=wd)
    for dz in (-.8, .8): m.box('walk', 'paint', ((x0 + x1) / 2, y - .16, z + dz), (x1 - x0, .16, .14), cell=wd)
    for i in range(6):
        for dz in (-1.0, 1.0): m.tube('walk', 'paint', [(x0 + .3 + 1.6 * i, WY - 1, z + dz + U(-.05, .05)), (x0 + .3 + 1.6 * i, y + (.95 if dz < 0 else .04), z + dz)], .07, 6, True, cell=wd)
    m.cable('walk', 'paint', (x0 + .3, y + .85, z - 1), (x0 + 8.3, y + .85, z - 1), .10, .02, 10, 4, cell=C('straw'))
    for n_, (name, f) in enumerate(pe.FOLK.items()):
        a, b, hat = f['c']; A, B_, D, S, PK = C(a), C(b), C('dark'), C('steel'), C('pack'); G = f'node:{name}|'; H = f'node:{name}head|'; R, L = f'node:{name}armr|', f'node:{name}arml|'; k = f['arms']; r = np.random.default_rng(500 + n_)
        def cloth(g, rings, cell, folds=.05, seg=18, seed=0):      # a piece of clothing: rings (x, y, z, half width, half depth), folds grow downwards
            V, F, uv = [], [], []; ph = r.uniform(0, 6, 4); N = len(rings)
            for j, (x_, y_, z_, w_, d_) in enumerate(rings):
                for i in range(seg): q = 2 * math.pi * i / seg; fo = 1 + folds * (.35 + .9 * j / (N - 1)) * (math.sin(5 * q + ph[0] + 1.3 * j / N) + .7 * math.sin(3 * q + ph[1] - 2.2 * j / N) + .5 * math.sin(8 * q + ph[2]) ** 3 * 1.3); V.append((x_ + math.cos(q) * w_ * fo, y_ + .012 * math.sin(4 * q + ph[3]) * (j == N - 1), z_ + math.sin(q) * d_ * fo))
            uq = lambda i, j: (cell[0] + (cell[2] - cell[0]) * abs(2 * i / seg - 1), cell[1] + (cell[3] - cell[1]) * j / (N - 1))
            for j in range(N - 1): F += [(j * seg + i, j * seg + (i + 1) % seg, (j + 1) * seg + (i + 1) % seg, (j + 1) * seg + i) for i in range(seg)]; uv += [[uq(i, j), uq(i + 1, j), uq(i + 1, j + 1), uq(i, j + 1)] for i in range(seg)]
            m.add(g, 'paint', V, F, uv)
        with m.at((f['x'], y, z), f['ry'], s=f['s']):
            st = .10 if k in ('camera', 'selfie') else .02
            for s in (-1, 1):      # boots, knees, wide trousers that end in a fold over the boot
                fx = s * (.13 + st * .5); fz = .05 + s * st * .8; m.box(G, 'paint', (fx, .06, fz + .03), (.17, .12, .33), .05, cell=D); m.box(G, 'paint', (fx, .015, fz + .03), (.19, .03, .36), cell=C('rust')); m.tube(G, 'paint', [(fx, .10, fz - .03), (s * .13, .50, .02)], [.05, .05], 6, cell=S)
                cloth(G, [(s * .10, .90, 0, .12, .13), (s * .115, .66, .02, .105, .115), (s * .125, .48, .03, .098, .105), (fx * .98, .30, fz * .6, .10, .11), (fx, .19, fz - .01, .115, .125)], B_, .07, 12)
            long_ = k in ('flag', 'scratch'); cloth(G, [(0, 1.45, 0, .09, .09), (0, 1.41, 0, .20, .13), (0, 1.33, 0, .27, .16), (0, 1.14, .01, .245, .17), (0, .99, .01, .225, .165), (0, .88, .01, .25, .185)] + ([(0, .70, .01, .285, .21)] if long_ else []), A, .045, 20)
            m.tube(G, 'paint', [(.235 * math.cos(q), .97 + .01 * math.sin(3 * q), .01 + .18 * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 15)], .020, 4, cell=PK); m.box(G, 'paint', (0, .97, .195), (.06, .06, .02), cell=C('straw'))
            m.tube(G, 'paint', [(0, 1.36, 0), (0, 1.54, 0)], .055, 8, cell=S); m.tube(G, 'paint', [(.13 * math.cos(q), 1.45 + .02 * math.cos(q * 2), .12 * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 11)], .040, 6, cell=B_ if k != 'camera' else C('beak'))      # collar or scarf
            if k in ('camera', 'point', 'scratch'):      # rucksack: sack, lid, pocket, rolled mat, straps
                cloth(G, [(0, 1.40, -.25, .06, .05), (0, 1.38, -.25, .15, .09), (0, 1.22, -.27, .185, .125), (0, 1.02, -.27, .19, .13), (0, .92, -.25, .14, .09), (0, .91, -.25, .02, .02)], PK, .035, 14); m.box(G, 'paint', (0, 1.36, -.27), (.31, .07, .21), .03, cell=C('rust')); m.box(G, 'paint', (0, 1.06, -.405), (.21, .16, .06), .025, cell=C('rust')); m.tube(G, 'paint', [(-.24, 1.455, -.27), (.24, 1.455, -.27)], .065, 10, True, cell=C('leafy')); [m.tube(G, 'paint', [(q, 1.455, -.27 + .068 * math.cos(e)) if 0 else (q, 1.455 + .069 * math.sin(e), -.27 + .069 * math.cos(e)) for e in np.linspace(0, 6.28, 9)], .010, 3, cell=D) for q in (-.13, .13)]; [m.tube(G, 'paint', [(s * .11, 1.40, -.18), (s * .14, 1.44, .0), (s * .15, 1.32, .165), (s * .17, 1.10, .16), (s * .19, .98, -.10)], .022, 4, cell=D) for s in (-1, 1)]; m.tube(G, 'paint', [(.215, 1.0, -.27), (.215, 1.18, -.27)], .035, 8, True, cell=C('sky'))
            else:      # a satchel at the side on one long strap
                m.tube(G, 'paint', [(-.20, 1.42, -.05), (-.05, 1.30, .185), (.14, 1.08, .20), (.27, .90, .10)], .020, 4, cell=D); m.tube(G, 'paint', [(-.20, 1.42, -.05), (-.02, 1.25, -.18), (.16, 1.05, -.18), (.28, .90, -.02)], .020, 4, cell=D); m.box(G, 'paint', (.31, .80, .04), (.11, .24, .30), .035, cell=PK); m.box(G, 'paint', (.372, .85, .04), (.02, .14, .30), .01, cell=C('rust'))
            m.box(H, 'paint', (0, 1.665, .01), (.235, .255, .245), .10, cell=C('cream') if b != 'cream' else C('sand')); m.box(H, 'paint', (0, 1.555, .07), (.19, .07, .17), .03, cell=S); m.box(H, 'paint', (0, 1.685, .118), (.20, .085, .05), .03, cell=C('black')); [m.tube(H, 'paint', [(s * .05, 1.685, .13), (s * .05, 1.685, .156)], .024, 8, True, cell=C('glass')) for s in (-1, 1)]; [m.tube(H, 'paint', [(s * .11, 1.66, 0), (s * .145, 1.66, 0)], .045, 8, True, cell=S) for s in (-1, 1)]
            if hat:      # straw or felt: a crown with a dent, a band, a brim that is not flat
                N = 18; prof = [(.27, 0), (.21, .012), (.140, .03), (.132, .09), (.120, .135), (.08, .145), (0, .12)]; V = [(rr * math.cos(q) * 1.04, 1.785 + h_ + (.035 * math.cos(2 * q) - .02 * math.sin(q)) * (rr > .2) * rr / .35, rr * math.sin(q)) for rr, h_ in prof for q in np.linspace(0, 2 * math.pi, N, False)]; F = [(j * N + i, (j + 1) * N + i, (j + 1) * N + (i + 1) % N, j * N + (i + 1) % N) for j in range(len(prof) - 1) for i in range(N)]
                cc = C(hat); uv = [[(cc[0] + (cc[2] - cc[0]) * ((v_ % N) / N), cc[1] + (cc[3] - cc[1]) * (v_ // N) / 6) for v_ in f_] for f_ in F]; band = lambda i: N * 2 <= i < N * 3; uv = [[(C('rust')[0], C('rust')[1])] * 4 if band(i) else u_ for i, u_ in enumerate(uv)]; m.add(H, 'paint', V, F, uv); m.add(H, 'paint', V[:2 * N], [f_[::-1] for f_ in F[:N]], [[(PK[0], PK[1])] * 4] * N); m.tube(H, 'paint', [(-.15, 1.79, .02), (-.13, 1.60, .11), (0, 1.50, .13), (.13, 1.60, .11), (.15, 1.79, .02)], .007, 3, cell=D)
            elif k == 'camera': cloth(H, [(0, 1.86, .0, .02, .02), (0, 1.85, 0, .10, .10), (0, 1.79, 0, .165, .165), (0, 1.75, 0, .172, .172)], C('rust'), .01, 16); m.box(H, 'paint', (0, 1.765, .22), (.26, .018, .18), .008, cell=C('rust'))      # a cap
            else: m.tube(H, 'paint', [(.10, 1.78, -.05), (.12, 2.02, -.08)], .012, 4, cell=D); m.box(H, 'paint', (.12, 2.04, -.08), (.06, .06, .06), .02, cell=C('beak')); cloth(H, [(0, 1.83, -.02, .03, .03), (0, 1.81, -.02, .13, .13), (0, 1.77, -.02, .155, .155)], C('teal'), .02, 14)
            def arm(gr, s, e, w):      # sleeve to over the elbow, bare forearm, a hand with three fingers
                sh = Vector((s * .275, pe.SHOULDER, 0)); e, w = Vector(e), Vector(w); d = (e - sh); q = [sh.lerp(e, t) for t in (0, .35, .7, 1.0)] + [e.lerp(w, .22)]; m.tube(gr, 'paint', [sh - d * .12] + q, [.05, .095, .083, .078, .082, .086], 10, cell=A); m.tube(gr, 'paint', [e, w], [.042, .036], 8, cell=S); u = (w - e).normalized(); n = u.orthogonal().normalized(); m.box(gr, 'paint', tuple(w), (.085, .085, .085), .03, cell=D); [m.tube(gr, 'paint', [w + n * o * .028, w + n * o * .040 + u * .06, w + n * o * .03 + u * .105 + Vector((0, -.015, 0))], [.016, .015, .010], 5, cell=D) for o in (-1, 0, 1)]
            if k == 'flag': arm(R, -1, (-.46, 1.45, .20), (-.42, 1.74, .30)); m.tube(R, 'paint', [(-.42, 1.45, .30), (-.42, 2.75, .30)], .022, 6, cell=C('wood')); V = [(-.42 + .03 * math.sin(4 * t), 2.72 - .13 * t - (.0 if up else .27 * (1 - t)), .30 + .50 * t) for up in (1, 0) for t in np.linspace(0, 1, 6)]; F = [(i, i + 1, 7 + i, 6 + i) for i in range(5)]; bk = [(C('beak')[0], C('beak')[1])] * 4; m.add(f'node:{name}armr|cloth', 'paint', V + V, F + [tuple(12 + q for q in f_[::-1]) for f_ in F], [bk] * 10); arm(L, 1, (.46, 1.14, .10), (.52, 1.22, .40))
            elif k == 'camera': arm(R, -1, (-.42, 1.18, .20), (-.13, 1.60, .32)); arm(L, 1, (.42, 1.16, .20), (.12, 1.56, .40)); m.box(R, 'paint', (0, 1.655, .34), (.25, .16, .11), .02, cell=C('black')); m.box(R, 'paint', (.02, 1.75, .34), (.09, .05, .08), .01, cell=C('black')); m.tube(R, 'paint', [(0, 1.645, .38), (0, 1.645, .47), (0, 1.645, .60)], [.055, .062, .070], 10, True, cell=S)
            elif k == 'scratch': arm(R, -1, (-.54, 1.52, .05), (-.24, 1.84, .02)); arm(L, 1, (.40, 1.08, -.04), (.33, .90, .16)); m.quad(L, 'paint', (.20, .84, .32), (.46, .86, .30), (.48, 1.04, .20), (.22, 1.02, .22), cell_uv(C('cream'))); m.quad(L, 'paint', (.46, .86, .30), (.20, .84, .32), (.22, 1.02, .22), (.48, 1.04, .20), cell_uv(C('straw')))      # a map he does not understand
            elif k == 'point': arm(R, -1, (-.36, 1.48, .24), (-.34, 1.64, .52)); arm(L, 1, (.42, 1.10, .04), (.40, .90, .16))
            else: arm(R, -1, (-.46, 1.42, .24), (-.40, 1.72, .48)); m.tube(R, 'paint', [(-.40, 1.70, .48), (-.36, 1.98, .84)], .014, 5, cell=S); m.box(R, 'paint', (-.36, 2.03, .87), (.11, .20, .025), .01, cell=C('black')); arm(L, 1, (.52, 1.18, -.02), (.62, 1.44, .10))      # a picture of himself with the giant


def cell_uv(c): return (c[0], c[1], c[2], c[3])


def birds(m):
    """White herons: one body with folded wings (sits), one with two wings (flies). life.py swaps them."""
    C = cellof; W, K = C('white'), C('beak'); c = lambda q, n: [[(q[0], q[1])] * n]
    for i in range(3):
        g = f'node:sit{i}|'; m.tube(g, 'paint', [(-.42, .40, 0), (-.18, .50, 0), (.12, .56, 0), (.22, .72, 0), (.20, .92, 0), (.30, .98, 0)], [.03, .13, .10, .04, .035, .045], 6, True, cell=W); m.tube(g, 'paint', [(.33, .98, 0), (.60, .94, 0)], [.025, .004], 4, cell=K); [m.tube(g, 'paint', [(0, .50, s * .05), (.02, 0, s * .06)], .014, 4, cell=C('dark')) for s in (-1, 1)]
    for i in range(3 + 7):
        n = f'fly{i}'; g = f'node:{n}|'; m.tube(g, 'paint', [(-.62, .02, 0), (-.30, .02, 0), (.05, .05, 0), (.34, .08, 0), (.44, .10, 0)], [.02, .07, .10, .06, .04], 6, True, cell=W); m.tube(g, 'paint', [(.46, .10, 0), (.72, .07, 0)], [.02, .004], 4, cell=K); m.tube(g, 'paint', [(-.6, .0, 0), (-1.0, -.04, 0)], .014, 3, cell=C('dark'))
        for s, w in ((-1, 'a'), (1, 'b')): V = [(.20, .08, s * .06), (-.20, .06, s * .06), (-.26, .07, s * .52), (-.20, .07, s * 1.02), (.02, .08, s * 1.08), (.20, .09, s * .58)]; m.add(f'node:{n}{w}|', 'paint', V + V, [(0, 1, 2, 3, 4, 5), (11, 10, 9, 8, 7, 6)], c(W, 6) * 2)


def on_him(m, tops):
    """What grows on the Sleeper: tufts on everything that faces the sky, a tree on his knee, one on his side. tops: (x, y, z, node)."""
    r = np.random.default_rng(55); tops = [tops[i] for i in r.permutation(len(tops))]; kept = []
    for x, y, z, nd in tops:
        if len(kept) > 150: break
        if noise3(np.array([[x, y, z]], 'f4'), .45, 2, 3)[0] < -.05 or any(abs(x - a) + abs(z - c) < .42 for a, c in kept): continue
        kept.append((x, z)); s = r.uniform(.35, .85); g = f'leafs|{nd}'
        for k in range(4): a = 1.57 * k + r.uniform(-.5, .5); card(m, g, ('palm', 'feather', 'ficus', 'climber')[int(r.integers(4))], (x, y - .05, z), (math.cos(a), r.uniform(.5, 1.6), math.sin(a)), s * .55, s, None, .5, 2)
    for x, y, z, H, sd in ((16.7, 1.55, -42.9, 3.3, 5), (4.3, -.35, -44.9, 2.4, 6)):
        puff(m, 'grove', x, y - .1, z, r, at=(1 if sd == 5 else 7, H * 1.35))
    for x, y0, y1, z in ((-4.55, -5.2, WY, -41.3), (17.0, -.8, WY + .8, -42.4), (-.4, -5.4, WY + .4, -42.0)): m.add('fall|40', 'air', [(x - .035, y1, z), (x + .035, y1, z), (x + .035, y0, z), (x - .035, y0, z)], [(0, 1, 2, 3)], [[(.10, 0), (.15, 0), (.15, .5), (.10, .5)]])      # drips


def kerb(m, *a):
    m.box('near', 'stone', *a); V, F, uv = m.groups['near']['stone'][-1]; U = []
    for f in F: p = [Vector(V[q]) for q in f]; n = (p[1] - p[0]).cross(p[2] - p[0]); k = max(range(3), key=lambda e: abs(n[e])); U.append([((q.z if k == 0 else q.x) / 5.2, (-q.z if k == 1 else q.y) / 5.2) for q in p])
    m.groups['near']['stone'][-1] = (V, F, U)


def road(m):
    """The raised road the fight stands on: deck, broken kerb, edge."""
    V, F, uv = [], [], []; nx, nz = 36, 18; x0, x1, z0, z1 = -14, 14, EDGE, 10
    m.add('floor', 'slabs', [(x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1)], [(3, 2, 1, 0)], [[(x0 / 9.6, z1 / -9.6), (x1 / 9.6, z1 / -9.6), (x1 / 9.6, z0 / -9.6), (x0 / 9.6, z0 / -9.6)]])
    x = -14.0
    while x < 14: L = U(1.1, 2.1); h = U(.16, .34) if rnd.random() < .8 else .06; kerb(m, (x + L / 2, h / 2 - .6, EDGE - .05 + U(-.05, .05)), (L - .05, h + 1.2, U(.42, .56)), .10, U(-1.5, 1.5)); x += L
    kerb(m, (0, -4.2, EDGE + 1.0), (28, 8, 2.2), .1)


def everything(m, tops):
    N = 48; R = 900; dome = lambda f, a: (R * math.cos(f) * math.sin(a), R * math.sin(f) - 30 * math.cos(f), -R * math.cos(f) * math.cos(a)); V, F, uv = [], [], []
    for j in range(13):
        for i in range(N + 1): V.append(dome((j / 12) ** 2 * math.pi / 2, (i / N * 2 - 1) * math.pi))
    for j in range(12):
        for i in range(N): a = j * (N + 1) + i; F.append((a + N + 1, a + N + 2, a + 1, a)[::-1]); uv.append([(i / N, j / 12), ((i + 1) / N, j / 12), ((i + 1) / N, (j + 1) / 12), (i / N, (j + 1) / 12)])
    m.add('sky', 'sky', V, F, uv); m.add('lake', 'lake', [(-420, WY, 40), (420, WY, 40), (420, WY, -430), (-420, WY, -430)], [(0, 1, 2, 3)], [[(0, 0), (1, 0), (1, 1), (0, 1)]]); road(m); land(m)
    giant_tree(m, 0, (-12.6, -.6, -9.2), 21, 8.5, 5, 430, 'ficus', 1.95, (1.5, 1.0), vines=3)
    giant_tree(m, 1, (13.4, WY - .5, -25), 25, 8.0, 9, 300, 'ficus', 2.2, (1.0, 0), vines=3)
    r = np.random.default_rng(17); s0 = Vector(skylight.SUN)
    for k in range(19):      # crowns that once threw the shade on the road; build.py drops them (painted now, shade.py). They stay because everything after them takes its chance from the same numbers
        c = Vector((r.uniform(-12, 12), 0, r.uniform(-4, 9))) + s0 * r.uniform(15, 20)
        for q in range(26): o = Vector((r.normal(), r.normal() * .4, r.normal())) * 1.15; card(m, 'shadeleaf', 'ficus', c + o, o + Vector((0, .2, 0)), 1.9, 1.9, (r.normal(), r.normal(), r.normal()), .3)
    g = np.random.default_rng(61)
    for x, y, z, R, far in ((5.4, -2.8, -41, 2.0, 7), (9.6, -3.6, -42, 2.7, 13), (12.4, -5.4, -41, 1.9, 13), (-8.2, -6.0, -40, 1.5, 17)):      # crowns out of the picture that lay shade across the Sleeper: head, belly and knee stay in the sun. Only for the bake
        c = Vector((x, y, z)) + s0 * far
        for q in range(34): o = Vector((g.normal(), g.normal() * .6, g.normal())) * R * .5; card(m, 'gobo', 'ficus', c + o, o + Vector((0, .2, 0)), R * .95, R * .95, (g.normal(), g.normal(), g.normal()), .3)
    palm(m, 2, (-11.6, -1.2, -11.6), 4.6, 3, 13, 3.0); palm(m, 2, (11.8, -2.0, -11.5), 5.6, 8, 13, 3.2)
    for k, (x, z, s) in enumerate(((-9.2, -6.9, 1.2), (-11.0, -6.6, 1.5), (9.6, -6.8, 1.3), (12.0, -6.5, 1.6), (-12.6, -5.2, 1.3))): fern(m, 2, (x, .1 if z > -6.5 else -.35, z), s, 40 + k)
    for x, z, H, i in ((-24, -60, 25, 6), (-33, -78, 27, 1), (34, -64, 26, 0), (27, -86, 25, 7), (-15, -99, 24, 3), (44, -88, 30, 6), (-43, -66, 29, 2), (-29, -56, 15, 9), (22, -62, 13, 10), (38, -58, 19, 4), (-20, -72, 20, 5)): puff(m, 'grove', x, max(WY - .5, land_y(x, z)), z, r, at=(i, H))      # the tall ones behind him
    for k, (x, z, s) in enumerate(((-10.6, -8.0, 1.9), (-13.2, -7.6, 2.1), (-9.0, -9.2, 1.4), (12.6, -7.8, 1.7), (14.4, -6.6, 1.8))): fern(m, 2, (x, -.5, z), s, 70 + k, 11)
    falls(m); beams(m); folk(m); birds(m); on_him(m, tops)
