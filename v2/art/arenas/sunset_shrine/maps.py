"""Pictures of Sunset Shrine, all made here with numpy and PIL: no downloads.   maps.py OUT_DIR [draft] [name ...]
Arrays have row 0 at the bottom (v = 0). A set is <name>_bc, _nm, _orm; cards have alpha in _bc."""
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy import ndimage as nd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); OUT = sys.argv[1]; DRAFT = 'draft' in sys.argv; ONLY = [a for a in sys.argv[2:] if a != 'draft']; os.makedirs(OUT, exist_ok=True)


def fbm(n, seed, beta=1.7, lo=1, hi=None, stretch=(1, 1), m=None):
    """Periodic noise, spectrum 1/f^beta, mean 0, std 1. m: height when not square."""
    m = m or n; r = np.random.default_rng(seed); fy, fx = np.fft.fftfreq(m) * m, np.fft.rfftfreq(n) * n
    f = np.hypot(fx[None] * stretch[0], fy[:, None] * stretch[1]); f[0, 0] = 1
    s = np.fft.irfft2(np.fft.rfft2(r.standard_normal((m, n))) * f ** (-beta) * (f >= lo) * (f <= (hi or n)), s=(m, n)); return ((s - s.mean()) / s.std()).astype('f4')


def step(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def mix(a, b, t): a, b = np.asarray(a, 'f4'), np.asarray(b, 'f4'); t = t[..., None] if np.ndim(t) == 2 and max(a.ndim, b.ndim) != 2 else t; return a + (b - a) * t
def srgb(c): c = np.clip(c, 0, 1); return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)
def lin(c): c = np.asarray(c, 'f4'); return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
def blur(a, s): return nd.gaussian_filter(a, s, mode='wrap')
def png(name, a): Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('u1')[::-1]).save(f'{OUT}/{name}.png')


def normal(h, metres, k=1.0):
    d = metres / h.shape[1] * 2; v = np.stack([-(np.roll(h, -1, 1) - np.roll(h, 1, 1)) / d * k, -(np.roll(h, -1, 0) - np.roll(h, 1, 0)) / d * k, np.ones_like(h)], -1); return v / np.linalg.norm(v, axis=-1, keepdims=True) * .5 + .5


def save(name, c, r, m, h, metres, ao=1.0, k=1.0):
    f = lambda v: np.broadcast_to(np.asarray(v, 'f4'), h.shape); png(name + '_bc', srgb(c)); png(name + '_nm', normal(h, metres, k)); png(name + '_orm', np.stack([f(ao), f(r), f(m)], -1))


# ------------------------------------------------------------------ surfaces
def paving():
    """12 x 12 m of old granite slabs, four courses to a bay, worn by feet along the fight lane, moss in the joints, a few leaves pressed flat."""
    n, M = (1024 if DRAFT else 2048), 12.0; r = np.random.default_rng(5); y, x = np.mgrid[0:n, 0:n].astype('f4') * (M / n)
    warp = blur(fbm(n, 1, 1.4, 4, 90), n / 700) * .010; X, Y = x + warp, y + blur(fbm(n, 2, 1.4, 4, 90), n / 700) * .010
    rows = np.cumsum([0, 1.5, 1.2, 1.65, 1.35, 1.2, 1.5, 1.35, 1.05, 1.2]); joint = np.full((n, n), 9., 'f4'); ident = np.zeros((n, n), 'i4'); k = 0
    for a, b in zip(rows[:-1], rows[1:]):
        inrow = (Y >= a) & (Y < b); w = []
        while sum(w) < M - .1: w.append(r.uniform(1.1, 2.5))
        e = np.cumsum([0] + w) * (M / sum(w)) + r.uniform(0, 1.5)
        for q in range(len(w)):
            u = np.mod(X - e[q], M); s = inrow & (u < e[q + 1] - e[q]); d = np.minimum(np.minimum(u, e[q + 1] - e[q] - u), np.minimum(Y - a, b - Y)); joint[s] = d[s]; ident[s] = k; k += 1
    joint = np.minimum(joint, np.minimum(np.abs(Y), np.abs(Y - M)) + 1e3 * 0); wear = np.exp(-((y - 6.0) / 2.1) ** 2)      # v = .5 is the fight lane
    big, mid, fine, grit = fbm(n, 3, 1.8, 1, 40), fbm(n, 4, 1.15, 8, 420), fbm(n, 6, .35, 100), fbm(n, 7, 0, 260)
    tone, tilt, lift = r.uniform(.70, 1.22, k)[ident], r.uniform(-1, 1, (k, 2))[ident], r.uniform(-1, 1, k)[ident]; warm = r.uniform(-1, 1, k)[ident]
    chips = step(1.30, 1.7, fbm(n, 8, 1.3, 6, 220) - joint * 14); edge = step(.010, .034 + .012 * np.clip(mid, -1, 1), joint) * (1 - chips * .7)
    c = np.array([.245, .225, .215], 'f4') * (tone * (1 + .10 * big + .09 * mid + .06 * fine))[..., None] * (1 + np.stack([.09 * warm, 0 * warm, -.11 * warm], -1))
    c = mix(c, c * np.array([1.35, 1.32, 1.28]), step(1.5, 2.6, grit) * .5); c = mix(c, c * .55, step(1.7, 2.7, fbm(n, 31, 0, 260)) * .6)
    lichen = step(1.15, 1.7, fbm(n, 9, 1.25, 5, 160) + .3 * big) * (1 - wear * .9); c = mix(c, np.array([.30, .30, .235]) * (1 + .15 * mid[..., None]), lichen * .55)
    stain = step(.4, 2.0, fbm(n, 10, 1.7, 2, 60)); c = mix(c, c * np.array([.62, .58, .56]), stain * .55)
    moss = (1 - step(.004, .055 + .035 * mid, joint)) * step(-.5, .8, fbm(n, 11, 1.4, 3, 50) - wear * 1.6) ; soil = np.array([.060, .050, .040]) * (1 + .3 * fine[..., None])
    c = mix(soil, c, edge); c = mix(c, np.array([.055, .085, .022]) * (1 + .5 * fine[..., None]), np.clip(moss, 0, 1) * .85)
    rough = .64 + .09 * lift + .05 * mid + .05 * fine - .25 * wear * edge * step(-1.2, 1.2, big + mid * .6) + .1 * lichen + .12 * stain * (1 - wear)
    h = .0045 * lift + .0011 * (tilt[..., 0] * np.mod(x, 1.5) + tilt[..., 1] * np.mod(y, 1.2)) * 0 + .0018 * big + .00042 * mid * (1 - .55 * wear) + .00020 * fine * (1 - .6 * wear) - .018 * (1 - edge) + .006 * np.clip(moss, 0, 1) - .004 * chips
    # comb marks of the stone mason, still there where nobody walks
    comb = np.sin((X * np.cos(.5 + lift * .5) + Y * np.sin(.5 + lift * .5)) * 2 * math.pi / .045) * .00022 * (1 - wear) * edge; save('paving', c, np.clip(np.where(edge > .5, rough, .92), .3, 1), 0, h + comb, M, np.clip(.45 + .55 * step(0, .05, joint), 0, 1))


def rock():
    n = 512 if DRAFT else 1024; M = 3.0; big, mid, fine = fbm(n, 21, 1.8, 1, 30), fbm(n, 22, 1.2, 6, 300), fbm(n, 23, .3, 80); grit = fbm(n, 24, 0, 200)
    c = np.array([.215, .205, .20], 'f4') * (1 + .16 * big + .12 * mid + .07 * fine)[..., None]; c = mix(c, c * 1.5, step(1.6, 2.6, grit) * .5); c = mix(c, c * .5, step(1.7, 2.6, fbm(n, 28, 0, 200)) * .6)
    run = step(.5, 2.1, fbm(n, 25, 1.5, 2, 160, (.1, 1))); c = mix(c, c * np.array([.45, .43, .42]), run * .7)
    li = step(1.0, 1.6, fbm(n, 26, 1.3, 4, 130)); c = mix(c, np.array([.30, .305, .23]) * (1 + .2 * mid[..., None]), li * .6); mo = step(1.0, 2.0, fbm(n, 27, 1.5, 2, 90) + .3 * mid); c = mix(c, np.array([.055, .080, .024]) * (1 + .4 * fine[..., None]), mo * .7)
    save('rock', c, np.clip(.80 + .05 * mid + .05 * fine, .5, 1), 0, .0022 * big + .0008 * mid + .0003 * fine + .001 * li + .002 * mo, M)


def coat(name, col, seed, rough=.46, chips=.5, under=(.105, .060, .040), M=3.0, n=1024, bare=.0):
    """Old paint on steel: sun-bleached, chalked, chipped, rust runs."""
    n = 512 if DRAFT else n; big, mid, fine = fbm(n, seed, 1.7, 1, 30), fbm(n, seed + 1, 1.2, 8, 300), fbm(n, seed + 2, .4, 60); f = fbm(n, seed + 3, 1.35, 4, 260) + .5 * big; t = 2.7 - 1.5 * chips
    ch = step(t, t + .10, f); halo = step(t - .6, t, f) * (1 - ch); run = step(.6, 2.2, fbm(n, seed + 4, 1.5, 2, 200, (.07, 1)) + .45 * f)
    c = np.asarray(col, 'f4') * (1 + .10 * big + .07 * mid)[..., None]; c = mix(c, c * .6 + np.array([.16, .13, .11]) * .55, step(.2, 2.0, fbm(n, seed + 6, 1.6, 1, 30, (.4, 1))) * .30); c = mix(c, c * np.array([.55, .42, .38]), run * .6); c = mix(c, np.array([.12, .045, .02]), halo * .35)
    c = mix(c, np.asarray(under, 'f4') * (1 + .35 * mid + .2 * fine)[..., None], ch); save(name, c, np.clip(rough + .06 * mid + .14 * run + .25 * ch + .05 * fine, .2, 1), ch * bare, .00016 * mid + .00006 * fine - .0004 * ch + .0004 * big, M)


def iron():
    n = 512; big, mid, fine = fbm(n, 61, 1.7, 1, 30), fbm(n, 62, 1.2, 8, 200), fbm(n, 63, .4, 60); ru = step(-.2, 1.6, big + .7 * mid)
    c = mix(np.array([.17, .16, .155]) * (1 + .1 * mid[..., None]), np.array([.135, .062, .034]) * (1 + .3 * mid + .2 * fine)[..., None], ru * .85); save('iron', c, np.clip(.42 + .34 * ru + .06 * fine, .2, 1), 1 - ru * .85, .0004 * mid + .0002 * fine, 2.0)


def timber():
    """Planks, dark cedar, grey where the weather reaches: 8 boards of 25 cm across 2 m, grain along v."""
    n = 512 if DRAFT else 1024; r = np.random.default_rng(71); y, x = np.mgrid[0:n, 0:n].astype('f4') / n; b = np.floor(x * 8).astype(int); e = np.minimum(x * 8 % 1, 1 - x * 8 % 1) / 4; ton = r.uniform(.7, 1.25, 8)[b]
    g = np.stack([np.roll(fbm(n, 72, 1.0, 5, None, (.045, 1)), int(r.integers(n)), 0) for _ in range(1)])[0]; g = np.take_along_axis(g, (np.mgrid[0:n, 0:n][0] + r.integers(0, n, 8)[b]) % n, 0); big, fine = fbm(n, 73, 1.6, 1, 40, (.3, 1)), fbm(n, 74, .5, 60, None, (.1, 1))
    c = np.array([.105, .066, .045]) * (ton * (1 + .22 * g + .1 * big))[..., None]; c = mix(c, np.array([.175, .160, .150]) * (ton * (1 + .2 * g))[..., None], step(-.6, 1.6, big) * .5); gap = step(.0, .012, e)
    save('timber', mix(np.array([.012, .009, .008]), c, gap), np.clip(.72 + .07 * g, .4, 1), 0, .0007 * g + .0002 * fine - .006 * (1 - gap), 2.0, .4 + .6 * step(0, .03, e))


def bark():
    n = 512; g = fbm(n, 81, 1.1, 5, None, (.16, 1)); w = np.abs(fbm(n, 82, 1.4, 4, 90, (.22, 1))); fine = fbm(n, 83, .5, 40); c = np.array([.125, .088, .068]) * (1 + .28 * g + .1 * fine)[..., None]; c = mix(c * .3, c, step(.05, .5, w)); mo = step(.7, 1.7, fbm(n, 84, 1.6, 2, 60)); c = mix(c, np.array([.07, .085, .03]), mo * .5)
    save('bark', c, np.clip(.86 + .04 * g, .5, 1), 0, .006 * step(0, .6, w) + .0015 * g, 1.2)


def ground():
    """Forest floor: moss, needles, a carpet of maple leaves in places."""
    n = 512 if DRAFT else 1024; big, mid, fine = fbm(n, 91, 1.8, 1, 30), fbm(n, 92, 1.1, 8, 300), fbm(n, 93, .3, 60); c = mix(np.array([.060, .044, .030]), np.array([.050, .072, .022]), step(-.7, .7, big + .4 * mid)) * (1 + .3 * fine + .15 * mid)[..., None]; h = .006 * mid + .003 * fine
    im = Image.new('RGBA', (n, n), (0, 0, 0, 0)); d = ImageDraw.Draw(im); r = np.random.default_rng(94)
    for _ in range(900 if DRAFT else 2600):
        p, a, s = r.random(2) * n, r.random() * 6.3, n / 3.0 * .055 * r.uniform(.6, 1.1); col = LEAF[r.integers(len(LEAF))] * r.uniform(.5, .95); q = tuple(int(255 * v) for v in srgb(col)) + (255,)
        if big[int(p[1]) % n, int(p[0]) % n] < -.5 and r.random() < .7: continue
        for ox in (-n, 0, n):
            for oy in (-n, 0, n):
                if -30 < p[0] + ox < n + 30 and -30 < p[1] + oy < n + 30: d.polygon([(p[0] + ox + s * X, p[1] + oy + s * Y) for X, Y in maple(a)], fill=q)
    a = np.asarray(im, 'f4') / 255; k = a[..., 3]; save('ground', mix(c, lin(a[..., :3]), k), .85, 0, h + .004 * blur(k, .7), 3.0)


def roof():
    n = 512; y, x = np.mgrid[0:n, 0:n].astype('f4') / n; big, mid = fbm(n, 101, 1.6, 1, 30), fbm(n, 102, 1.1, 8, 200); u = x * 6 % 1; v = y * 5 % 1; h = .02 * np.sqrt(np.clip(1 - (2 * u - 1) ** 2, 0, 1)) + .012 * (1 - v)
    c = mix(np.array([.115, .080, .058]), np.array([.105, .205, .170]), step(-.9, .9, big + .5 * mid)) * (1 + .1 * mid[..., None]) * (.45 + .55 * step(0, .16, v) * step(0, .2, np.minimum(u, 1 - u) * 2))[..., None]; save('roof', c, np.clip(.62 + .06 * mid, .3, 1), .25, h, 2.0)


# ---------------------------------------------------------------------- cards
LEAF = [np.array(c, 'f4') for c in ((.48, .200, .024), (.56, .295, .030), (.36, .125, .020), (.60, .39, .048), (.44, .165, .020), (.42, .045, .020))]


def maple(a=0, seed=None):
    """Outline of a Japanese maple leaf, seven long toothed lobes, size 1 from stalk to tip."""
    o = []; lobes = [(-2.25, .42), (-1.45, .72), (-.70, .92), (0, 1.0), (.70, .92), (1.45, .72), (2.25, .42)]
    for i, (t, l) in enumerate(lobes):
        for f, w in ((.30, -.34), (.55, -.17), (.52, -.13), (.80, -.075), (1, 0), (.80, .075), (.52, .13), (.55, .17), (.30, .34)):
            if (i, w) in ((0, -.34), (6, .34)): continue
            rr = l * f if abs(w) < .3 else .27; tt = t + w * (1.0 if abs(w) < .3 else 1.02); o.append((rr * math.sin(tt), rr * math.cos(tt)))
    o += [(.03, -.05), (.02, -.45), (-.02, -.45), (-.03, -.05)]; c, s = math.cos(a), math.sin(a); return [(c * x - s * y, s * x + c * y) for x, y in o]


def leaves():
    """Four sprays of maple, 2 x 2 cells. Twigs hang from the top edge of a cell."""
    S = 4 if not DRAFT else 2; n = 1024; N = n * S // 2; bc = np.zeros((n, n, 4), 'f4'); r = np.random.default_rng(111)
    for cell in range(4):
        im = Image.new('RGBA', (N, N), (70, 20, 12, 0)); d = ImageDraw.Draw(im); pts = []
        for b in range(5):
            x, y, a, L = N * (.5 + (b - 2) * .05), N * .985, -math.pi / 2 + (b - 2) * .42 + r.uniform(-.12, .12), N * r.uniform(.55, .82) * (1 - .10 * abs(b - 2))
            for q in range(14): x2, y2 = x + math.cos(a) * L / 14, y + math.sin(a) * L / 14; a += r.uniform(-.13, .13) - .02 * math.cos(a); d.line([(x, y), (x2, y2)], fill=(52, 30, 24, 255), width=max(1, int(N * .006 * (1 - q / 18)))); x, y = x2, y2; (pts.append((x, y, a)) if q > 0 else None)
        r.shuffle(pts)
        for layer in range(3):
            for x, y, a in pts[layer::3] + (pts[(layer + 1) % 3::3] if cell != 3 else []):
                s = N * r.uniform(.075, .115); aa = a - math.pi / 2 + r.uniform(-1.3, 1.3); px, py = x + r.uniform(-.05, .05) * N, y + r.uniform(-.05, .05) * N; fx = r.uniform(.45, 1)      # turned leaves are narrower
                col = LEAF[r.choice(len(LEAF), p=[(.3, .2, .2, .05, .2, .05), (.2, .35, .05, .2, .15, .05), (.2, .05, .4, 0, .15, .2), (.1, .3, .02, .45, .12, .01)][cell])] * r.uniform(.72, 1.18) * (.62 + .19 * layer); th = r.random() * 3.14; R = lambda X, Y: ((X * math.cos(th) + Y * math.sin(th)) * fx, -X * math.sin(th) + Y * math.cos(th))
                P = [R(X, Y) for X, Y in maple(aa)]; P = [(px + s * X, py + s * Y) for X, Y in P]; d.polygon(P, fill=tuple(int(255 * v) for v in srgb(col)) + (255,))
                for t in (-1.45, -.7, 0, .7, 1.45): X, Y = R(.8 * math.sin(t) * math.cos(aa) - .8 * math.cos(t) * math.sin(aa), .8 * math.sin(t) * math.sin(aa) + .8 * math.cos(t) * math.cos(aa)); d.line([(px, py), (px + s * X, py + s * Y)], fill=tuple(int(255 * v) for v in srgb(col * 1.5)) + (255,), width=max(1, int(N * .0014)))
        m = np.asarray(im.resize((n // 2, n // 2), Image.LANCZOS), 'f4') / 255; bc[(cell // 2) * n // 2:(cell // 2 + 1) * n // 2, (cell % 2) * n // 2:(cell % 2 + 1) * n // 2] = m
    c = lin(bc[..., :3]); r = c[..., :1]; bc[..., :3] = srgb(np.concatenate([r * .94, c[..., 1:2] + r * .10, c[..., 2:3] + r * .13], -1))      # a little less pure red: a throw swings the camera past this tree, and saturated red counts as a flash
    png('leaves_bc', bleed(bc))


def bleed(a):
    """Colour runs on under the transparent part, so mip levels have no dark seam."""
    i = nd.distance_transform_edt(a[..., 3] < .5, return_distances=False, return_indices=True); o = a.copy(); o[..., :3] = a[..., :3][i[0], i[1]]; return o


def cliff():
    """9 x 9 m of the hill that stands in the lake: rock broken into faces of three sizes, each tilted its own way; shade and wet dark under the overhangs, moss on what carries it, pale lichen on what looks to the sun."""
    from scipy.spatial import cKDTree
    n, M = 1024, 9.0; y, x = np.mgrid[0:n, 0:n].astype('f4') / n; r = np.random.default_rng(301); big, mid, fine = fbm(n, 302, 1.8, 1, 30), fbm(n, 303, 1.2, 6, 300), fbm(n, 304, .5, 80); wx, wy = fbm(n, 305, 1.7, 2, 60), fbm(n, 306, 1.7, 2, 60); h = .05 * big; joint = np.zeros((n, n), 'f4')
    for count, flat, amp, warp in ((26, 1.5, 1.0, .013), (170, 1.7, .60, .006), (1300, 1.4, .24, .003)):      # faces: planes that meet with a step, not stones with a gap round each
        P = r.random((count, 2)); Q = np.concatenate([P + (a, b) for a in (-1, 0, 1) for b in (-1, 0, 1)]) * (1, flat); u, v = x + warp * wx, y + warp * wy + .10 * np.sin(2 * math.pi * x) * .5
        d, k = cKDTree(Q).query(np.stack([u, v * flat], -1).reshape(-1, 2), k=2); e = ((d[:, 1] - d[:, 0]) * M).reshape(n, n); k = (k[:, 0] % count).reshape(n, n); dx, dy = (u - P[k, 0] + .5) % 1 - .5, (v - P[k, 1] + .5) % 1 - .5; t = r.normal(0, 1, (count, 3)); size = M / math.sqrt(count)
        h += amp * (.20 * t[k, 2] + (.42 * t[k, 0] * dx + (.62 + .30 * t[k, 1]) * dy) * M / size * .42); joint = np.maximum(joint, np.exp(-e / (.030 + .02 * amp)) * (r.random(count)[k] < .45) * amp ** .5)
    h += .020 * mid + .008 * fine - .10 * joint; up = blur(h, 1.5); drop = lambda q: (np.roll(up, -q, 0) - up)
    shade = np.clip(drop(9) * 2.8, 0, 1) * .55 + np.clip(drop(26) * 1.1, 0, 1) * .4; ledge = np.clip(-(np.roll(up, -8, 0) - np.roll(up, 3, 0)) * 2.6 - .10, 0, 1)
    c = mix(np.array([.150, .143, .130]), np.array([.205, .165, .125]), step(-1.4, 1.4, big + .5 * mid)) * (1 + .13 * mid + .09 * fine + .10 * wx)[..., None]; hair = step(.05, .0, np.abs(fbm(n, 307, 1.6, 3, 40))) * step(-.2, 1.2, wy)
    lich = step(1.25, 2.0, fbm(n, 308, 1.0, 9, 300) + .4 * big); c = mix(c, np.array([.34, .33, .27]), lich * .5); wet = np.clip(fbm(n, 309, .9, 5, 200, (.06, 1.0)) - .7 + .4 * big, 0, 1); c = mix(c, c * .45, wet * .7); c = mix(c, c * .10, np.clip(shade * 1.25, 0, 1) * .92); c = mix(c, c * .25, np.maximum(joint * .8, hair * .5))
    moss = np.clip(ledge * 1.8, 0, 1) * step(-.9, .7, wx + .5 * mid) * step(-1.8, .2, fine + .5 * mid); moss = np.maximum(moss, .7 * step(1.2, 2.1, fbm(n, 310, 1.35, 3, 200) + .3 * wy)) * (1 - .7 * shade); c = mix(c, mix(np.array([.040, .056, .016]), np.array([.105, .098, .026]), step(-1, 1.4, mid)) * (1 + .30 * fine)[..., None], moss * .9)
    save('cliff', c, np.clip(.86 - .22 * wet + .08 * moss, .4, .98), 0, h * .55 + .02 * moss * (1 + .3 * fine), M, np.clip(1 - .75 * shade - .4 * joint, .1, 1), .9)


def conifer():
    """Eight trees side by side for the shores: cedars, a red pine with its flat clouds, maples in two colours on branches one can see, a birch, a dead one. Row 0 is the foot. Light comes from the left."""
    S = 3; w, h = 1024, 512; N = (w * S, h * S); im = Image.new('RGBA', N, (0, 0, 0, 0)); d = ImageDraw.Draw(im); r = np.random.default_rng(121); cw = N[0] / 8; ink = lambda c: tuple(int(255 * v) for v in srgb(c)) + (255,)
    for t in range(8):
        cx, H = (t + .5) * cw, N[1] * (.98 if t in (0, 3) else r.uniform(.84, .95)); lean = r.uniform(-.05, .05) * cw
        def wood(p, a, L, W, depth, tips, up, seg):      # branches that fork; every end is remembered for its leaves
            for i in range(7):
                q = (p[0] + math.cos(a) * L / 7, p[1] + math.sin(a) * L / 7); seg.append((p, q, W * (1 - .07 * i))); p = q; a += r.normal(0, .10) + (up - a) * .05
                if depth and i >= 2: tips.append(p)
                if depth < 3 and i in ((2, 3, 4, 5, 6) if depth == 0 else (3, 5, 6)): wood(p, a + r.choice((-1, 1)) * r.uniform(.45, .95), L * r.uniform(.45, .62), W * .55, depth + 1, tips, up, seg)
        if t in (2, 6, 7):      # leaves in small loose heaps along the branches; the sky and the wood show through
            tips, seg = [], []; wood((cx, 0), 1.57 + r.uniform(-.08, .08), H * (.60 if t != 7 else .74), cw * (.055 if t != 7 else .035), 0, tips, 1.57, seg); T = np.array(tips); fx = min(1.6, .40 * cw / np.percentile(np.abs(T[:, 0] - cx), 93)); fy = H * .92 / T[:, 1].max(); fit = lambda p: (cx + np.clip((p[0] - cx) * fx, -.43 * cw, .43 * cw), p[1] * fy)
            for p, q, W in seg: d.line([fit(p), fit(q)], fill=(44, 33, 28, 255), width=max(3, int(W)))
            T = np.array([fit(p) for p in tips]); base = {2: (LEAF[1] * .6 + LEAF[3] * .4) * .62, 6: np.array([.44, .075, .022]) * .80, 7: np.array([.42, .27, .045]) * .72}[t]; r.shuffle(T); T = T[:170]; mid_ = T.mean(0); T = T[np.argsort(-np.abs(T[:, 0] - mid_[0]) - .3 * T[:, 1])]
            for X, Y in T:
                X = cx + np.clip(X - cx, -.39 * cw, .39 * cw) * r.uniform(.8, 1); R = cw * r.uniform(.05, .11); hue = base * r.uniform(.70, 1.25) * np.array([1, r.uniform(.8, 1.2), 1]); deep = np.clip(.62 - .55 * (X - mid_[0]) / (.45 * cw) * .8 + .42 * (Y - mid_[1]) / (.3 * H), .22, 1.35)
                for q in range(64): a, p = r.random() * 6.3, math.sqrt(r.random()); x, y = X + math.cos(a) * p * R * 1.35, min(H, Y + math.sin(a) * p * R * .80); lit = deep * (.62 + .45 * math.sin(a) * p - .22 * math.cos(a) * p); s2 = cw * r.uniform(.0055, .013); d.ellipse([x - s2, y - s2 * .6, x + s2, y + s2 * .6], fill=ink(hue * max(.12, lit) * r.uniform(.72, 1.30)))
            continue
        if t == 4:      # red pine: a bent bare trunk, needles in flat clouds
            pts = [(cx, 0)]; a = 1.45
            for i in range(16): a += r.normal(0, .16) + (1.57 - a) * .25; pts.append((pts[-1][0] + math.cos(a) * H * .058, pts[-1][1] + math.sin(a) * H * .058))
            for i in range(16): d.line(pts[i:i + 2], fill=(96 - 2 * i, 52, 34, 255), width=int(cw * (.080 - .0034 * i)))
            for i, f in ((5, -1), (7, 1), (9, -1), (11, 1), (12, -1), (14, 1), (15, -1), (16, 0)):
                p = pts[i]; L = cw * r.uniform(.20, .34) * (1.15 - .035 * i); q = (np.clip(p[0] + f * L, cx - .33 * cw, cx + .33 * cw), p[1] + H * r.uniform(.0, .05)); d.line([p, q], fill=(66, 42, 32, 255), width=int(cw * .024)); R = cw * r.uniform(.21, .29) * (1.1 if f else 1.25)
                for m_ in range(900): b, e = r.uniform(-1, 1), r.random(); x, y = q[0] - f * L * .22 + b * R, q[1] + (e * (1 - b * b) ** .5 - .22) * R * r.uniform(.52, .74); lit = .28 + .85 * e - .25 * b; o = 1.57 - b * .9 + r.normal(0, .35); l = cw * .020; d.line([(x, y), (x + math.cos(o) * l, y + math.sin(o) * l)], fill=ink(np.array([.052, .072, .030]) * max(.2, lit) * r.uniform(.7, 1.4)), width=3)
            continue
        trunk = lambda y: cx + lean * math.sin(y / H * 3); d.line([(trunk(y), y) for y in np.linspace(0, H * .96, 12)], fill=(40, 28, 25, 255), width=int(cw * .035))
        n = 230 if t != 5 else 26; rad = lambda y, s2: cw * (.47 if t % 2 else .41) * max(0, 1 - y) ** .80 * (.74 + .20 * math.sin(y * 23 + t * 2 + s2) + .13 * math.sin(y * 57 + t + 2 * s2)) + 4
        for y0 in np.sort(r.random(n) ** 1.15)[::1] * .88 + .09:      # boughs from the foot up, each a drooping tuft
            u = r.uniform(-1, 1); R = rad(y0, 3 * np.sign(u)); L = R * r.uniform(.34, .60); X, Y = trunk(y0 * H) + u * R * .72, y0 * H; g = np.array([.050, .072, .040]) * r.uniform(.55, 1.25)
            if t == 5: d.line([(trunk(Y), Y), (trunk(Y) + u * R, Y - abs(u) * R * .25)], fill=(50, 40, 36, 255), width=4); L *= .5
            for q in range(64 if t != 5 else 12):
                f = r.uniform(-1, 1); x, y = X + f * L, Y - (u * f + .25) * L * .42 * np.sign(u) * np.sign(u) - r.random() * L * .30; lit = np.clip(.55 - .35 * (x - cx) / (R + 1) + .5 * ((y - Y) / (L * .4) + .5), .12, 1.5); a = -1.57 + r.uniform(-.8, .8) + .5 * u; Q = L * .22 + 3; d.line([(x, y), (x + math.cos(a) * Q, y + math.sin(a) * Q)], fill=ink(g * lit * r.uniform(.75, 1.3)), width=3)
        for y0 in np.linspace(.9, 1, 9): d.line([(trunk(H) - rad(y0, 0) * .3, H * (y0 - .02)), (trunk(H), H * y0), (trunk(H) + rad(y0, 0) * .3, H * (y0 - .02))], fill=(38, 52, 38, 255), width=4)
    a = np.asarray(im.resize((w, h), Image.LANCZOS), 'f4') / 255; png('conifer_bc', bleed(a))


def font(size, bold=True):
    for f in ('/System/Library/Fonts/ヒラギノ明朝 ProN.ttc', '/System/Library/Fonts/Hiragino Sans GB.ttc'):
        if os.path.exists(f): return ImageFont.truetype(f, size, index=2 if 'ProN' in f else 0)


def cloth():
    """Atlas 4 x 4 cells of 256 px, cell 0 at the bottom left: see CELL in site_.py."""
    n = 1024; q = n // 4; im = Image.new('RGBA', (n, n), (0, 0, 0, 0)); d = ImageDraw.Draw(im); r = np.random.default_rng(131)
    def cell(x, y, w=1, h=1): return x * q, n - (y + h) * q, (x + w) * q, n - y * q                         # picture coordinates, y down
    def words(box, s, col, size):
        f = font(size); x0, y0, x1, y1 = box; k = len(s)
        for i, ch in enumerate(s): b = d.textbbox((0, 0), ch, font=f); d.text(((x0 + x1) / 2 - (b[0] + b[2]) / 2, y0 + (y1 - y0) * (i + .5) / k - (b[1] + b[3]) / 2), ch, font=f, fill=col)
    for i, (col, ink, s) in enumerate((((214, 204, 184), (52, 44, 44), '奉納電源大神'), ((44, 54, 84), (236, 226, 206), '感謝長年稼働'))):      # banners, 1 x 3 cells
        b = cell(i, 1, 1, 3); d.rectangle([b[0] + 6, b[1], b[2] - 6, b[3]], fill=col + (255,)); words((b[0], b[1] + 60, b[2], b[3] - 40), s, ink + (255,), 104); d.rectangle([b[0] + 6, b[1], b[2] - 6, b[1] + 22], fill=ink + (255,)); d.rectangle([b[0] + 6, b[3] - 26, b[2] - 6, b[3] - 8], fill=ink + (255,))
    b = cell(0, 0); d.rectangle(b, fill=(92, 98, 122, 255)); [d.line([(b[0], b[1] + 14 + k), (b[2], b[1] + 14 + k)], fill=(196, 190, 176, 255), width=5) for k in (6, 200)]      # bib
    b = cell(1, 0); s = [(.30, 0), (.72, 0), (.72, .26), (.92, .26), (.92, .52), (.70, .52), (.70, .76), (.88, .76), (.88, 1), (.46, 1), (.46, .74), (.26, .74), (.26, .48), (.50, .48), (.50, .24), (.30, .24)]; d.polygon([(b[0] + q * x, b[1] + q * y) for x, y in s], fill=(238, 234, 226, 255))      # shide, folded paper
    b = cell(2, 2, 2, 2); d.rectangle(b, fill=(30, 24, 22, 255)); d.rectangle([b[0] + 26, b[1] + 26, b[2] - 26, b[3] - 26], outline=(196, 150, 60, 255), width=12); words((b[0], b[1] + 60, b[2], b[3] - 60), '電源', (222, 176, 78, 255), 190)      # tablet: "mains supply"
    b = cell(2, 1); d.rectangle(b, fill=(246, 226, 186, 255)); [d.line([(b[0], b[1] + int(q * k / 9)), (b[2], b[1] + int(q * k / 9))], fill=(196, 164, 118, 255), width=4) for k in range(10)]; words((b[0], b[1] + 20, b[2], b[3] - 20), '灯', (40, 26, 20, 255), 150)      # paper lantern
    b = cell(3, 1); d.rectangle(b, fill=(255, 236, 200, 255)); [d.line([(b[0] + int(q * k / 4), b[1]), (b[0] + int(q * k / 4), b[3])], fill=(120, 80, 46, 255), width=8) for k in range(5)]      # lamp of a boat
    b = cell(2, 0); d.rectangle(b, fill=(196, 168, 110, 255)); [d.line([(b[0] + r.random() * q, b[1]), (b[0] + r.random() * q, b[3])], fill=tuple(int(v * g) for v in (196, 168, 110)) + (255,), width=3) for g in r.uniform(.5, 1.15, 160)]      # straw
    b = cell(3, 0); d.rectangle(b, fill=(66, 70, 88, 255))
    a = np.asarray(im, 'f4')[::-1] / 255; w = fbm(n, 132, 1.0, 20, 400); g = 1 + .05 * w + .06 * fbm(n, 133, 1.6, 2, 30); a = a.copy(); a[..., :3] *= np.clip(g, .6, 1.2)[..., None]; a = bleed(a); png('cloth_bc', a)


def sky():
    import skylight; c = skylight.dome(); r = np.random.default_rng(1); png('sky_bc', srgb(c / skylight.PEAK) + (r.random(c.shape) - .5) / 255)


def clouds():
    """Evening clouds, periodic in u: long banks with lit bellies. Colour carries the light of the low sun, alpha the density. v = 0 is the horizon."""
    n, m = 2048 // (2 if DRAFT else 1), 512 // (2 if DRAFT else 1); y = np.linspace(0, 1, m, dtype='f4')[:, None]; a = fbm(n, 141, 2.0, 1, 40, (1, .42), m); b = fbm(n, 142, 1.45, 5, 400, (1, .62), m); cir = fbm(n, 143, 1.5, 2, 400, (1, .16), m)
    band = np.exp(-((y - .17) / .09) ** 2) * .9 + np.exp(-((y - .43) / .15) ** 2) * .9 + np.exp(-((y - .78) / .14) ** 2) * .35 - .62; f = .95 * a + .38 * b + band; d = step(-.10, 1.75, f) ** 1.15; d2 = step(.2, 2.6, cir + .35 * b) * .42 * step(.30, .7, y) * step(1, .85, y)
    up = np.roll(f, max(1, m // 60), 0); under = step(-.10, .75, f - np.roll(f, max(2, m // 22), 0)); thin = 1 - step(.15, .80, d); hot = np.array([1.0, .46, .17]); rose = np.array([.80, .27, .22]); body = np.array([.235, .150, .250]); lit = np.clip(under * .85 + thin * .75, 0, 1)
    c = mix(body * (1 + .12 * b[..., None]), mix(rose, hot, step(.2, .9, lit)), lit); al = np.clip(d * .92, 0, 1); al2 = np.maximum(al, d2); c = mix(c, rose * 1.05, np.clip(d2 - al, 0, 1) / np.maximum(al2, 1e-3)); al2 *= step(0, .06, y) * step(1, .9, y); png('clouds_bc', np.concatenate([srgb(c), al2[..., None]], -1))


def mist():
    n = 256; y, x = np.mgrid[0:n, 0:n].astype('f4') / n; f = fbm(n, 151, 1.7, 1, 40, (1, .5)); al = np.clip(.24 + .26 * f, 0, 1) * (np.sin(np.pi * y) ** 1.7) * (np.sin(np.pi * x) ** .8); png('mist_bc', np.concatenate([np.ones((n, n, 3), 'f4') * srgb(np.array([.62, .37, .30])), al[..., None]], -1))
    # sun shaft: streaks along v, soft on all sides
    s = nd.gaussian_filter1d(np.random.default_rng(152).random(n), 9, mode='wrap'); s = (s - s.min()) / np.ptp(s); al = step(.25, .95, s)[None] * np.sin(np.pi * x) ** 1.2 * step(0, .12, y) * step(1, .35, y); png('shaft_bc', np.concatenate([np.ones((n, n, 3), 'f4') * srgb(np.array([.19, .098, .038])), al[..., None]], -1))


def canopy():
    """Wooded slope from far away: crowns seen from the side, dark, with nests of autumn in it. Light from the left."""
    n = 512 if DRAFT else 1024; S = 2; N = n * S; r = np.random.default_rng(161); im = Image.new('RGB', (N, N), (12, 16, 13)); d = ImageDraw.Draw(im); nest = fbm(64, 162, 1.6, 1, 12); ink = lambda c: tuple(int(255 * v) for v in srgb(c)); T = []
    for _ in range(1500): x, y = r.random(), r.random(); red = nest[int(y * 64), int(x * 64)] + r.normal() * .5 > 1.25; c = LEAF[r.integers(5)] * .13 + np.array([.02, .012, .006]) if red else np.array([.020, .031, .021]) * r.uniform(.6, 1.35); T.append((y, x, red, c * r.uniform(.75, 1.2), r.uniform(.013, .024), r.uniform(.042, .070), r.integers(1 << 30)))
    for y, x, red, c, w, h, seed in sorted([(t[0] + o, *t[1:]) for t in T for o in (-1, 0, 1) if -.1 < t[0] + o < 1.1], key=lambda t: -t[0]):      # v up: nearer crowns stand lower
        q = np.random.default_rng(seed); P = []
        for f in np.linspace(0, 1, 34): b = 1.35 * w * math.sin(math.pi * min(1, .30 + f * .70)) ** .8 if red else w * (1 - f) ** .8 + .001; P += [(f, u * b, .40 - .5 * u + .55 * f) for u in q.uniform(-1, 1, 7)]
        for f, u, lit in P:
            X, Y, s = x + u, y + f * h * (.66 if red else 1), q.uniform(.0018, .0040)
            for ox in (-1, 0, 1):
                if -.05 < X + ox < 1.05: d.ellipse([(X + ox - s) * N, (Y - s * 1.2) * N, (X + ox + s) * N, (Y + s * 1.2) * N], fill=ink(c * max(.15, lit) * 1.9 * q.uniform(.7, 1.3)))
    png('canopy_bc', np.asarray(im.resize((n, n), Image.LANCZOS), 'f4') / 255)


JOBS = dict(paving=paving, rock=rock, vermil=lambda: coat('vermil', (.44, .060, .023), 41, .50, .42, bare=.15), iron=iron, timber=timber, bark=bark, ground=ground, roof=roof, leaves=leaves, conifer=conifer, cliff=cliff, cloth=cloth, sky=sky, clouds=clouds, mist=mist, canopy=canopy)
for k, f in JOBS.items():
    if not ONLY or k in ONLY: f(); print(k, flush=True)
