"""Pictures of Lost Circuit, all made here with numpy and PIL: no downloads.   maps.py OUT_DIR [draft] [name ...]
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
    f = lambda v: np.broadcast_to(np.asarray(v, 'f4'), h.shape); png(name + '_bc', srgb(c)); o = np.stack([f(ao), f(r), f(m)], -1); big = name in ('slabs', 'cliff', 'bark') and not DRAFT      # the download: what the eye does not miss at half size
    png(name + '_nm', normal(blur(h, .8)[::2, ::2] if big else h, metres, k)); png(name + '_orm', o[::2, ::2] if big else o)

def grid(n, M): y, x = np.mgrid[0:n, 0:n].astype('f4') * (M / n); return x, y


# ------------------------------------------------------------------ surfaces
def blocks(n, M, rows, seed, wob=.02):
    """Masonry, courses of unequal height, blocks of unequal length: distance to the joint in metres, a number per block."""
    r = np.random.default_rng(seed); x, y = grid(n, M); w = wob * fbm(n, seed + 1, 1.6, 2, 60); cut = np.cumsum(r.uniform(.7, 1.3, rows)); cut = np.r_[0, cut / cut[-1]] * M; yy = (y + w) % M; row = np.clip(np.searchsorted(cut, yy, 'right') - 1, 0, rows - 1); e = np.minimum(yy - cut[row], cut[row + 1] - yy); ton = np.zeros((n, n), 'f4'); ex = np.full((n, n), 9., 'f4')
    for q in range(rows):
        k = int(r.integers(5, 8)); c = np.cumsum(r.uniform(.6, 1.4, k)); c = np.r_[0, c / c[-1]] * M; t = row == q; xx = (x + w + r.uniform(0, M))[t] % M; i = np.clip(np.searchsorted(c, xx, 'right') - 1, 0, k - 1); ex[t] = np.minimum(xx - c[i], c[i + 1] - xx); ton[t] = r.random(k)[i]
    return np.minimum(e, ex), ton


def stone():
    """Sandstone masonry of the statue, 8 m: courses of about 70 cm, rain streaks in black and white, lichen, moss that starts in the joints. Fine relief only: he is thirty metres long."""
    n = 512 if DRAFT else 1024; M = 8.0; e, ton = blocks(n, M, 11, 19); big, mid, fine, grit = fbm(n, 21, 1.8, 1, 30), fbm(n, 22, .9, 30, 400), fbm(n, 23, .35, 90), fbm(n, 24, 0, 200); warm = fbm(n, 29, 1.7, 1, 20); joint = step(.030, .004, e + .010 * mid)
    c = mix(np.array([.215, .198, .165]), np.array([.262, .205, .135]), step(-1, 1.4, warm)) * ((.74 + .52 * ton) * (1 + .14 * big + .10 * mid + .08 * fine))[..., None]
    run = step(.2, 1.9, fbm(n, 25, 1.35, 3, 200, (.06, 1)) + .45 * fbm(n, 30, 1.6, 1, 12)); c = mix(c, np.array([.052, .052, .046]) * (1 + .2 * fine[..., None]), run * .82); pale = step(1.0, 2.0, fbm(n, 31, 1.35, 3, 200, (.07, 1))); c = mix(c, np.array([.42, .40, .34]), pale * .4 * (1 - run))
    li = step(1.15, 1.45, fbm(n, 26, .9, 24, 220)); c = mix(c, mix(np.array([.36, .37, .28]), np.array([.36, .24, .07]), step(.0, 1, fbm(n, 32, 1.5, 2, 20))), li * .6); mo = np.clip(step(.9, 1.8, fbm(n, 27, 1.4, 3, 200) + .5 * step(.10, 0, e) + .3 * mid) + step(.05, .01, e) * step(-.3, .8, big) * .7, 0, 1); c = mix(c, np.array([.045, .080, .018]) * (1 + .4 * fine[..., None]), mo * .85); c = mix(c, np.array([.030, .028, .020]), joint * .7)
    pit = step(1.7, 2.5, fbm(n, 33, .4, 60, 300)); c = mix(c, c * .5, pit); save('stone', c, np.clip(.84 + .05 * mid - .22 * run, .4, 1), 0, .004 * mid + .002 * fine + .010 * ton - .022 * joint - .008 * pit + .005 * mo, M, 1 - .5 * np.maximum(pit * .6, joint))


def cliff():
    """Limestone wall, 30 m: ledges, upright cracks, black and rusty water streaks, green on every step."""
    n = 512 if DRAFT else 1024; M = 30.0; y, x = np.mgrid[0:n, 0:n].astype('f4') / n; r = np.random.default_rng(200); big, mid, fine = fbm(n, 205, 1.8, 1, 12), fbm(n, 203, 1.2, 6, 300), fbm(n, 204, .4, 60); warp = .030 * fbm(n, 201, 1.7, 1, 24) + .004 * mid
    cut = np.cumsum(r.uniform(.4, 1.6, 9)); cut = np.r_[0, cut / cut[-1]]; yy = (y + warp) % 1; i = np.clip(np.searchsorted(cut, yy, 'right') - 1, 0, 8); f = (yy - cut[i]) / (cut[i + 1] - cut[i]); up = (cut[i + 1] - yy) * M; low = (yy - cut[i]) * M      # nine beds, each leans out towards its top
    ex = np.full((n, n), 9., 'f4'); ton = np.zeros((n, n), 'f4'); xx = x + .022 * fbm(n, 209, 1.7, 1, 30, (1, .35)) + .003 * mid
    for q in range(9): k = int(r.integers(3, 6)); c = np.sort(r.random(k)); c = np.r_[c, c[0] + 1]; t = i == q; v = (xx[t] - c[0]) % 1 + c[0]; j = np.clip(np.searchsorted(c, v, 'right') - 1, 0, k - 1); ex[t] = np.minimum(v - c[j], c[j + 1] - v) * M; ton[t] = r.random(k)[j]      # broken into blocks of 5 to 10 m
    cleft, under = step(.42, .05, ex + .10 * mid), step(.9, .0, low + .15 * mid); face = fbm(n, 202, 1.6, 3, 60)
    c = mix(np.array([.120, .124, .122]), np.array([.150, .114, .080]), step(-.2, 1.6, big + ton - .5)) * ((.70 + .50 * ton) * (1 + .12 * face + .11 * mid + .07 * fine))[..., None]; c = mix(c, np.array([.050, .052, .050]), step(.7, 2.1, fbm(n, 206, 1.4, 2, 60, (.16, 1)) + .6 * fbm(n, 207, 1.7, 1, 8)) * .70)
    c = mix(c, c * .28, np.clip(cleft + .8 * under, 0, 1)); g = np.clip(step(.80, .10, up + .30 * mid) * step(-.7, .5, big + .5 * face) + step(1.5, 2.3, face + .5 * mid) * .8, 0, 1); c = mix(c, np.array([.026, .052, .016]) * (1 + .45 * mid + .3 * fine)[..., None], g * .94)
    save('cliff', np.clip(c, .004, 1), .92, 0, .55 * f + .25 * ton + .10 * face + .05 * mid - .60 * cleft - .30 * under + .12 * g, M, 1 - .55 * np.clip(cleft + under, 0, 1), .5)


def bronze():
    """Old bronze: brown where hands and rain rub, green salt in the hollows, runs downwards. 3 m."""
    n = 512; big, mid, fine = fbm(n, 41, 1.7, 1, 30), fbm(n, 42, 1.2, 6, 250), fbm(n, 43, .4, 60); run = step(.1, 1.7, fbm(n, 44, 1.4, 2, 200, (.08, 1)) + .4 * mid); gr = np.clip(step(-.5, 1.1, big + .6 * mid) * .75 + run * .5, 0, 1)
    c = mix(np.array([.190, .098, .038]) * (1 + .2 * mid + .1 * fine)[..., None], np.array([.070, .140, .112]) * (1 + .25 * mid + .15 * fine)[..., None], gr); c = mix(c, np.array([.05, .035, .025]), step(1.1, 2.2, fbm(n, 45, 1.3, 3, 150)) * .8); save('bronze', c, np.clip(.36 + .40 * gr + .05 * fine, .2, 1), .92 - .85 * gr, .0012 * mid + .0006 * fine + .0012 * gr, 3.0)


def slabs(name, M, cols, seed, wet=.0):
    """Paving of the raised road: worn slabs, no two alike, engraved with the lines of a circuit; earth and moss in the joints, puddles in the hollows."""
    n = 1024 if DRAFT else 2048; r = np.random.default_rng(seed); x, y = grid(n, M); S = M / cols; wob = .035 * fbm(n, seed + 1, 1.8, 1, 20); row = np.floor((y + wob) / S).astype(int) % cols; sh = r.uniform(0, 1, cols)[row] * S; col = np.floor((x + sh + wob) / S).astype(int) % cols; u, v = (x + sh + wob) % S, (y + wob) % S; e = np.minimum(np.minimum(u, S - u), np.minimum(v, S - v))
    rag = fbm(n, seed + 2, 1.2, 10, 300); big, mid, fine = fbm(n, seed + 3, 1.8, 1, 30), fbm(n, seed + 4, 1.2, 6, 300), fbm(n, seed + 5, .35, 80); e = e + .010 * rag; k = r.random((cols, cols)); ton, lift = k[row, col], r.random((cols, cols))[row, col]; tilt = (r.uniform(-1, 1, (cols, cols))[row, col] * (u / S - .5) + r.uniform(-1, 1, (cols, cols))[row, col] * (v / S - .5)) * .010
    im = Image.new('L', (n, n), 0); d = ImageDraw.Draw(im); px = n / M
    for i in range(cols):      # circuit lines cut into some of the slabs: right angles and 45 degrees, pads at the ends
        for j in range(cols):
            if r.random() < .45: continue
            ox, oy = (j * S - r.random() * 0) * px, i * S * px; s = S * px
            for q in range(int(r.integers(2, 5))):
                X, Y = r.integers(1, 8, 2) / 8; P = [(X, Y)]; a = int(r.integers(4)) * 2
                for t in range(4):
                    L = r.integers(1, 4) / 8; X, Y = np.clip(X + L * [1, 1, 0, -1, -1, -1, 0, 1][a], .1, .9), np.clip(Y + L * [0, 1, 1, 1, 0, -1, -1, -1][a], .1, .9); P.append((X, Y)); a = (a + int(r.choice((-1, 1)))) % 8
                sx = -(sh[int((i + .5) * S * px), 0]) * px; P = [((ox + sx + p[0] * s), oy + p[1] * s) for p in P]
                for w in (-n, 0, n):
                    Q = [(p[0] + w, p[1]) for p in P]; d.line(Q, fill=255, width=max(2, int(.022 * px)), joint='curve')
                    for p in (Q[0], Q[-1]): R = .034 * px; d.ellipse([p[0] - R, p[1] - R, p[0] + R, p[1] + R], fill=255)
    cut = np.asarray(im.filter(ImageFilter.GaussianBlur(n / 1500)), 'f4') / 255 * step(-1.6, -.2, big + .6 * mid)      # worn away in places
    crack = np.exp(-(np.abs(fbm(n, seed + 6, 1.5, 2, 60)) / .022) ** 2) * step(.62, .70, k[col, row]); joint = step(.030, .006, e); c = np.array([.150, .142, .120]) * (.62 + .55 * ton)[..., None] * (1 + .13 * big + .07 * mid + .05 * fine)[..., None]; c = mix(c, c * np.array([1.15, .95, .72]), step(.2, 1.5, fbm(n, seed + 7, 1.7, 1, 20)) * .6)
    mo = np.clip(step(.13, .0, e + .035 * mid - .03 * big) * 1.1 + step(1.9, 2.9, big + .5 * mid) * .25, 0, 1); c = mix(c, np.array([.060, .066, .036]) * (1 + .22 * fine + .2 * mid)[..., None], mo * .85); c = mix(c, np.array([.050, .042, .030]), np.clip(joint * .50 + crack * .35 + cut * .22, 0, 1)); li = step(1.35, 1.7, fbm(n, seed + 8, 1.0, 12, 160)); c = mix(c, np.array([.40, .41, .32]), li * .22 * (1 - joint))
    h = .012 * lift + tilt + .0020 * mid + .0008 * fine - .017 * joint - .010 * crack - .009 * cut + .005 * mo; lev = blur(h, n / 60) - h + .010 * fbm(n, seed + 9, 1.8, 1, 12); w = step(.004, .013, lev) * wet      # rain stands in the low places
    c = mix(c, c * .42, w * .9); damp = step(-.004, .010, lev) * wet; c = mix(c, c * .70, damp * .7); h = mix(h, blur(h, n / 200), w); save(name, c, mix(np.clip(.82 + .06 * mo - .30 * damp, .2, 1), .045, w), 0, h, M, 1 - .55 * np.clip(joint + crack, 0, 1))


def bark():
    """Rainforest bark, 2.4 m: smooth grey plates, long furrows, lichen in white and green, wet dark runs."""
    n = 512 if DRAFT else 1024; g = fbm(n, 81, 1.2, 4, None, (.12, 1)); w = np.abs(fbm(n, 82, 1.4, 3, 90, (.16, 1))); fine, big = fbm(n, 83, .5, 40), fbm(n, 86, 1.7, 1, 20); c = np.array([.200, .165, .122]) * (1 + .24 * g + .12 * fine + .12 * big)[..., None]; c = mix(c * .28, c, step(.03, .35, w)); c = mix(c, np.array([.045, .038, .030]), step(.7, 2, fbm(n, 87, 1.4, 2, 100, (.08, 1))) * .7)
    li = step(1.0, 1.3, fbm(n, 85, 1.1, 5, 120)); c = mix(c, np.array([.40, .42, .34]), li * .6); mo = step(.35, 1.5, fbm(n, 84, 1.6, 2, 90) + .2 * g); c = mix(c, np.array([.055, .095, .020]) * (1 + .4 * fine[..., None]), mo * .85); save('bark', c, np.clip(.84 + .05 * g, .5, 1), 0, .012 * step(0, .45, w) + .003 * g + .003 * mo, 2.4)


# ------------------------------------------------------------------ green
def bleed(a): i = nd.distance_transform_edt(a[..., 3] < .5, return_distances=False, return_indices=True); o = a.copy(); o[..., :3] = a[..., :3][i[0], i[1]]; return o


def leaves():
    """Four kinds of rainforest green, 2 x 2 cells, each hanging from the top edge of its cell: ficus, feathers, palm frond, climber. forest.py rendered them; here their light is brought to the strength of a plain leaf colour."""
    N = 512; out = np.zeros((2 * N, 2 * N, 4), 'f4')
    for i in range(4): a = np.load(f'{OUT}/cells/spray{i}.npy'); al = np.clip(a[..., 3], 0, 1); c = a[..., :3] / np.maximum(al, 1e-3)[..., None]; al = nd.gaussian_filter(al, 1.3); c = c * (.066 / c[al > .5].mean(0)[1]); out[i // 2 * N:i // 2 * N + N, i % 2 * N:i % 2 * N + N] = np.dstack([srgb(np.clip(c, .002, 1)), al])
    png('leaves_bc', bleed(out))


def canopy():
    """Rainforest from far away, 60 m: round crowns of all sizes, each lit from its upper left, emergents, a few in flower."""
    n = 512 if DRAFT else 1024; r = np.random.default_rng(161); H = np.zeros((n, n), 'f4') - 9; C = np.zeros((n, n, 3), 'f4') + np.array([.012, .026, .010], 'f4'); y, x = np.mgrid[0:n, 0:n].astype('f4') / n; lump = fbm(n, 162, 1.1, 12, 160); fine = fbm(n, 163, .5, 60)
    for k in range(1100):
        cx, cy, R = r.random(), r.random(), r.uniform(.016, .040) * (1.35 if r.random() < .12 else 1); dx, dy = (x - cx + .5) % 1 - .5, (y - cy + .5) % 1 - .5; q = (dx * dx + dy * dy) / R ** 2; h = np.sqrt(np.clip(1 - q, 0, 1)) * R * 26 + r.uniform(0, .45) + .16 * lump; t = (q < 1 + .22 * lump) & (h > H)
        g = np.array([(.030, .070, .018), (.044, .088, .018), (.024, .058, .022), (.065, .098, .022), (.036, .072, .030)][r.integers(5)]) * r.uniform(.75, 1.25); li = np.clip(.52 - .55 * dx / R + .55 * dy / R + .25 * lump, .10, 1.6); H = np.where(t, h, H); C = np.where(t[..., None], g * li[..., None] * (1 + .22 * fine[..., None]), C)
    png('canopy_bc', srgb(np.clip(C * .62, .002, 1)))


def grove():
    """Whole trees for shores and ridges: forest.py rendered them one by one, here they come onto one sheet, straight alpha. Not under a certain blackness, or the haze would be the only thing left of the shade."""
    import trees; N = 512; out = np.zeros((N * trees.SIDE, N * trees.SIDE, 4), 'f4')
    for i in range(len(trees.CELLS)):
        a = np.load(f'{OUT}/cells/{i}.npy'); al = np.clip(a[..., 3], 0, 1); c = a[..., :3] / np.maximum(al, 1e-3)[..., None]; lb, k = nd.label(al < .5); size = np.bincount(lb.ravel()); q = (lb > 0) & (size[lb] < 90); j = nd.distance_transform_edt(al < .5, return_distances=False, return_indices=True); c = np.where(q[..., None], c[j[0], j[1]] * .6, c); al = np.where(nd.binary_dilation(q, iterations=2) & (al >= .5) | q, 1, al)      # pinholes in a crown let the bright lake flicker through: closed
        g = c @ np.array([.3, .6, .1]); m = g[al > .5].mean(); wood = step(.98, 1.12, c[..., 0] / np.maximum(c[..., 1], 1e-4))[..., None]; c = np.clip(c * 1.12 * (np.maximum(g, 1e-4) / m)[..., None] ** .35, 0, .75); f, b, mo = fbm(N, 900 + i, .9, 4, 200, (.10, 1)), fbm(N, 930 + i, 1.0, 8, 120), step(.1, 1.1, fbm(N, 960 + i, 1.2, 5, 90)); w = c * .46 * np.clip(.95 + .34 * f + .30 * b, .22, 1.7)[..., None]; w = mix(w, w.mean(-1, keepdims=True) * np.array([.62, 1.25, .36]), mo * .75); c = mix(c, w, wood[..., 0]);      # bark: furrows, blotches of lichen, moss
        y, x = i // trees.SIDE * N, i % trees.SIDE * N; out[y:y + N, x:x + N] = np.dstack([srgb(np.clip(c, .002, 1)), al])
    png('grove_bc', bleed(out))


# ------------------------------------------------------------------ people
PAINT = dict(sand=(.42, .33, .19), straw=(.55, .42, .20), teal=(.05, .22, .22), rust=(.40, .13, .05), cream=(.60, .55, .44), dark=(.035, .035, .038), steel=(.30, .31, .32), plum=(.20, .08, .16), leafy=(.13, .22, .07), white=(.78, .77, .72), beak=(.70, .36, .05), wood=(.17, .115, .070), sky=(.16, .30, .42), pack=(.24, .17, .09), glass=(.10, .55, .60), black=(.012, .012, .014))
def paint():
    """16 colours, 4 x 4 cells of 128: weave, wear and dirt, so that cloth is not plastic. Centre of a cell = its plain colour."""
    n = 128; out = np.zeros((512, 512, 3)); y, x = np.mgrid[0:n, 0:n]
    for i, (k, c) in enumerate(PAINT.items()):
        f = fbm(n, 700 + i, 1.5, 2, 40); w = np.sin(x * math.pi / 2) * np.sin(y * math.pi / 2) if k not in ('white', 'beak', 'glass', 'steel') else 0; g = fbm(n, 720 + i, 1.0, 1, 60, (1, .1)) if k in ('wood', 'straw') else 0; out[i // 4 * n:i // 4 * n + n, i % 4 * n:i % 4 * n + n] = (np.array(c) * .62 + np.mean(c) * .20 if k not in ('white', 'glass', 'black', 'dark', 'beak') else np.array(c)) * np.clip(1 + .14 * f + .10 * w + .16 * g, .4, 1.6)[..., None]
    png('paint_bc', srgb(out))


# ------------------------------------------------------------------ air
def sky():
    import skylight; c = skylight.dome(1024, 512); r = np.random.default_rng(1); v = ((np.arange(512) + .5) / 512)[:, None]; f = fbm(1024, 301, 1.7, 2, 200, (1, .45), m=512) + .35 * fbm(1024, 302, 1.2, 12, 300, (1, .6), m=512); cl = step(.15, 1.5, f) * step(.05, .22, v) * step(.98, .7, v); lit = np.clip(.62 + .30 * (f - np.roll(f, -9, 0)) * 2.2, .35, 1.1); c = mix(c * np.array([.80, .88, .96]), lit[..., None] * np.array([1.30, 1.18, 1.00]), cl * .85);      # torn morning clouds, brighter above than below
    png('sky_bc', srgb(c / skylight.PEAK) + (r.random(c.shape) - .5) / 255)


def eye():
    """What lies behind his glass: old coils, an iris of blades, dim light deep inside. No pupil painted on: it is dark because it is deep."""
    n = 512; y, x = (np.mgrid[0:n, 0:n] + .5) / n * 2 - 1; r0 = np.hypot(x, y); y = (y + .24) * 1.05; r, a = np.hypot(x, y), np.arctan2(y, x); f = fbm(n, 171, 1.4, 2, 200); bl = (a + 2.2 * r) / (2 * np.pi) * 9 % 1; blades = (.55 + .45 * bl) * step(0, .05, np.minimum(bl, 1 - bl)); c = np.array([.018, .030, .028]) * (blades * (1 + .3 * f))[..., None]
    c = mix(c, np.array([.10, .62, .50]) * (.7 + .3 * np.cos(a * 60))[..., None], np.exp(-((r - .46) / .07) ** 2) * .9); c = mix(c, np.array([.004, .008, .008]), step(.38, .30, r)); c += np.array([.10, .75, .60]) * (np.exp(-(r / .13) ** 2) * .9)[..., None]; c = mix(c, np.array([.02, .02, .015]), step(.90, .99, r0)); c *= (1 + .25 * f * (r > .3))[..., None]; png('eye_bc', srgb(c)); png('eye_orm', np.dstack([np.ones((n, n)), np.full((n, n), .12), np.zeros((n, n))])); png('eye_nm', normal(-.05 * np.clip(r, 0, 1) ** 2, 1.0))



def air():
    """Everything white and soft on one picture, 512. Left: falling water, tiles along v: dense threads for the lip, torn strands for the way down. Right, below: a bank of mist. Right, above: spray, and the dark wet rock behind a fall."""
    w, n = 128, 512; out = np.zeros((n, n, 4), 'f4'); x = ((np.arange(w) + .5) / w)[None]; edge = lambda q, k: step(0, k, q) * step(1, 1 - k, q)
    th = lambda s, lo, hi, k=.05: fbm(w, s, .9, lo, hi, (k, 1), m=n)      # noise that is long along v
    a, b, g = th(191, 2, 60), th(192, 3, 90, .10), fbm(w, 193, 1.6, 1, 8, (.5, 1), m=n); q = x + .07 * g + .02 * a
    out[:, :w] = np.dstack([srgb(np.array([.93, .97, 1.0]) * np.clip(.62 + .26 * a + .10 * b, .22, 1)[..., None]), np.clip(.70 + .26 * a + .08 * b, 0, 1) * edge(q, .30)])
    t = np.clip(.5 + .42 * a + .20 * b, 0, 1) * step(-1.1, .7, g + .5 * fbm(w, 194, 1.3, 2, 24, (.35, 1), m=n)); out[:, w:2 * w] = np.dstack([srgb(np.array([.90, .95, 1.0]) * np.clip(.66 + .22 * a, .3, 1)[..., None]), np.clip(t, 0, 1) * edge(q, .42)])
    h = n // 2; y, x = (np.mgrid[0:h, 0:h] + .5) / h; f = fbm(h, 151, 1.8, 1, 16, (1, .5)); out[:h, h:] = np.dstack([np.ones((h, h, 3)) * srgb(np.array([.225, .270, .265])), np.clip(.24 + .17 * f, 0, 1) * np.sin(np.pi * y) ** 1.6 * np.sin(np.pi * x) ** 1.1])
    y, x = (np.mgrid[0:h, 0:w] + .5) / np.array([h, w])[:, None, None]; f = fbm(w, 152, 1.7, 1, 30, m=h); d = np.hypot((x - .5) * 2, (y - .36) * np.where(y < .36, 2.9, 1.62)); out[h:, h:h + w] = np.dstack([np.ones((h, w, 3)) * srgb(np.array([.40, .425, .43])), np.clip(1.0 - d - .16 * f - .06, 0, 1) ** 1.1 * step(0, .06, y) * step(1, .90, y) * step(0, .14, x) * step(1, .86, x)])
    f = fbm(w, 153, 1.5, 1, 30, (.3, 1), m=h); out[h:, h + w:] = np.dstack([np.ones((h, w, 3)) * srgb(np.array([.006, .008, .008])), np.clip(edge(x + .06 * f, .40) * step(0, .10, y) * step(1, .90, y) * .74, 0, 1)]); png('air_bc', out)


def shaft():
    """A beam of the low sun in the mist: soft at the sides, uneven along its way, gone at both ends."""
    n = 256; y, x = (np.mgrid[0:n, 0:n] + .5) / n; k = sum(w * np.exp(-((x - c - .02 * fbm(n, 4, 2.4, 1, 2)) / q) ** 2) for c, q, w in ((.50, .19, .62), (.40, .055, .30), (.61, .075, .34))) * step(0, .35, y) * step(1, .55, y); k = .24 * np.clip(k, 0, 1); png('shaft_bc', np.dstack([srgb(np.ones((n, n, 3)) * np.array([.40, .39, .345])), k]))      # bright but thin: a dense beam hides the forest behind a veil


JOBS = dict(cliff=cliff, grove=grove, paint=paint, air=air, shaft=shaft, stone=stone, bronze=bronze, slabs=lambda: slabs('slabs', 9.6, 7, 51, 1.0), bark=bark, leaves=leaves, canopy=canopy, sky=sky, eye=eye)
for k, f in JOBS.items():
    if not ONLY or k in ONLY: f(); print(k, flush=True)
