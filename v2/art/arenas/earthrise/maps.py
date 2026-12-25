"""Pictures of Earthrise, made here with numpy and PIL.   maps.py OUT_DIR [draft] [name ...]
The coastlines come from coast.json: Natural Earth 1:110m land, public domain (naturalearthdata.com), rounded to 0.1 degree.
Arrays have row 0 at the bottom (v = 0). A set is <name>_bc, _nm, _orm; cards have alpha in _bc."""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as nd
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = sys.argv[1]; DRAFT = 'draft' in sys.argv; ONLY = [a for a in sys.argv[2:] if a != 'draft']; os.makedirs(OUT, exist_ok=True)
FONT = '/System/Library/Fonts/Supplemental/DIN Condensed Bold.ttf'


def fbm(n, seed, beta=1.7, lo=1, hi=None, stretch=(1, 1), m=None):
    """Periodic noise, spectrum 1/f^beta, mean 0, std 1. m: height when not square."""
    m = m or n; r = np.random.default_rng(seed); fy, fx = np.fft.fftfreq(m) * m, np.fft.rfftfreq(n) * n
    f = np.hypot(fx[None] * stretch[0], fy[:, None] * stretch[1]); f[0, 0] = 1
    s = np.fft.irfft2(np.fft.rfft2(r.standard_normal((m, n))) * f ** (-beta) * (f >= lo) * (f <= (hi or n)), s=(m, n)); return ((s - s.mean()) / s.std()).astype('f4')


def step(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def mix(a, b, t): a, b = np.asarray(a, 'f4'), np.asarray(b, 'f4'); t = t[..., None] if np.ndim(t) == 2 and max(a.ndim, b.ndim) != 2 else t; return a + (b - a) * t
def srgb(c): c = np.clip(c, 0, 1); return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)
def blur(a, s): return nd.gaussian_filter(a, s, mode='wrap')
def png(name, a): Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('u1')[::-1]).save(f'{OUT}/{name}.png')
def grid(n, M): y, x = np.mgrid[0:n, 0:n].astype('f4') * (M / n); return x, y
def normal(h, metres, k=1.0):
    d = metres / h.shape[1] * 2; v = np.stack([-(np.roll(h, -1, 1) - np.roll(h, 1, 1)) / d * k, -(np.roll(h, -1, 0) - np.roll(h, 1, 0)) / d * k, np.ones_like(h)], -1); return v / np.linalg.norm(v, axis=-1, keepdims=True) * .5 + .5
def save(name, c, r, m, h, metres, ao=1.0, k=1.0):
    f = lambda v: np.broadcast_to(np.asarray(v, 'f4'), h.shape); png(name + '_bc', srgb(c)); png(name + '_nm', normal(h, metres, k)); png(name + '_orm', np.stack([f(ao), f(r), f(m)], -1))
def text(n, items):
    """Lettering as a mask, 0..1. items: (string, u, v, height as share of n, angle)."""
    o = np.zeros((n, n), 'f4')
    for s, u, v, h, a in items: f = ImageFont.truetype(FONT, max(8, int(h * n))); im = Image.new('L', (n, n)); ImageDraw.Draw(im).text((u * n, (1 - v) * n), s, 255, f, 'mm'); o = np.maximum(o, np.asarray(im.rotate(a, center=(u * n, (1 - v) * n)), 'f4')[::-1] / 255)
    return o
def scatter(n, M, count, seed, lo, hi, f, power=2.2):
    """Adds f(distance / radius, radius) for many round things on a tile that repeats."""
    r = np.random.default_rng(seed); o = np.zeros((n, n), 'f4'); px = n / M
    for _ in range(count):
        s = lo * (hi / lo) ** (r.random() ** power); cx, cy = r.random(2) * n; w = int(s * 2.2 * px) + 2; i, j = np.arange(int(cx) - w, int(cx) + w + 1), np.arange(int(cy) - w, int(cy) + w + 1); q = np.hypot((i[None] - cx), (j[:, None] - cy)) / (s * px); o[np.ix_(j % n, i % n)] += f(q, s)
    return o


# ------------------------------------------------------------------ surfaces
def boots(n, M, count, seed, area):
    """Tracks of robot feet: pairs of ribbed soles along short walks."""
    r = np.random.default_rng(seed); o = np.zeros((n, n), 'f4'); px = n / M
    for _ in range(count):
        x, y, a = r.random() * M, area[0] + r.random() * (area[1] - area[0]), r.uniform(0, 2 * math.pi)
        for k in range(r.integers(4, 9)):
            a += r.normal(0, .12); x += math.cos(a) * .55; y += math.sin(a) * .55; sx, sy = x - math.sin(a) * .15 * (-1) ** k, y + math.cos(a) * .15 * (-1) ** k; w = int(.26 * px) + 2; i, j = np.arange(int(sx * px) - w, int(sx * px) + w + 1), np.arange(int(sy * px) - w, int(sy * px) + w + 1); u, v = i[None] / px - sx, j[:, None] / px - sy; p, q = u * math.cos(a) + v * math.sin(a), -u * math.sin(a) + v * math.cos(a)
            sole = step(1.0, .86, np.maximum(np.abs(p) / .19, np.abs(q) / .085)) * (.55 + .45 * (np.sin(p * 2 * math.pi / .055) > -.2)); b = np.ix_(j % n, i % n); o[b] = np.maximum(o[b], sole)
    return o


def apron(): floor('apron', 0)


def floor(name='floor', marks_=1):
    """12 x 12 m of landing deck: dark anodised plates 2 x 2 m with tie-down cups, dust in the seams and corners, soles in the dust, soot where ferries stood, a worn landing ring."""
    n, M = (1024 if DRAFT or name == 'apron' else 2048), 12.0; r = np.random.default_rng(3); x, y = grid(n, M); W = 2.0; col, row = np.floor(x / W).astype(int), np.floor(y / W).astype(int); k = row * 6 + col; big, mid, fine = fbm(n, 3, 1.8, 1, 40), fbm(n, 4, 1.15, 8, 420), fbm(n, 6, .4, 100)
    dx, dy = np.minimum(np.mod(x, W), W - np.mod(x, W)), np.minimum(np.mod(y, W), W - np.mod(y, W)); joint = np.minimum(dx, dy); tone, lift = r.uniform(.80, 1.18, 36)[k], r.uniform(-1, 1, 36)[k]; u, v = x - 6, y - 6; d = np.hypot(u, v); lane = np.exp(-(v / 1.7) ** 2)
    c = np.array([.050, .053, .059], 'f4') * (tone * (1 + .05 * big + .03 * mid + .03 * fine))[..., None]; new = (r.random(36) < .12)[k]; c = mix(c, np.array([.095, .098, .103]) * (1 + .03 * mid)[..., None], new * .7)
    ring = step(.075, .060, np.abs(d - 4.4)) + step(.022, .014, np.abs(d - 4.05)); a = np.degrees(np.arctan2(v, u)); tick = step(.05, .035, np.abs(np.mod(a + 5, 10) - 5) * math.pi / 180 * d) * (d > 4.05) * (d < 4.35); cross = (step(.05, .038, np.abs(u)) + step(.05, .038, np.abs(v))) * (d > 4.55) * (d < 5.3); num = text(n, [('E 7', .545, .148, .030, 0), ('EARTHRISE', .435, .905, .017, 0), ('NO JUMPING', .115, .118, .013, 0), ('REALLY.', .115, .100, .009, 0)])
    chip = step(-2.05, -1.75, fbm(n, 41, 1.0, 14, 600) - .75 * lane * step(-.5, 1, big)); paint = np.clip(ring + tick + cross + num, 0, 1) * chip * marks_; c = mix(c, np.array([.50, .50, .475]) * (1 + .04 * mid[..., None]), paint * .90)
    cup = np.hypot(np.mod(x, W) - 1, np.mod(y, W) - 1); hole = step(.062, .054, cup); rimc = step(.082, .076, cup) * (1 - hole); c = mix(c, np.array([.30, .30, .30]), rimc * .8); c = mix(c, np.array([.008, .008, .009]), hole)
    soot = np.exp(-((np.hypot(u - 2.6, v + .4) - .2) / 1.3) ** 2) * .5 + np.exp(-(np.hypot(u + 3.1, v - 2.2) / 1.0) ** 2) * .5; ray = .6 + .4 * np.sin(np.arctan2(v + .4, u - 2.6) * 23 + 2 * mid); c = mix(c, c * .42, np.clip(soot * ray, 0, 1) * .8)
    marks = step(1.8, 2.6, blur(np.abs(fbm(n, 31, .6, 40, None, (.04, 1.0))), .5)) * (.2 + .9 * lane) + .4 * step(2.0, 2.8, blur(np.abs(fbm(n, 32, .6, 40, None, (1.0, .15))), .5)); marks = np.clip(marks, 0, 1); c = mix(c, np.array([.34, .34, .335]), marks * .45)
    drift = np.clip(1.15 * np.exp(-joint / (.030 + .020 * step(-1, 1.5, big))) * (.45 + .55 * step(-1, .8, mid + big)) + .55 * step(.7, 2.6, fbm(n, 9, 1.25, 2, 400) + .5 * big - 1.3 * lane), 0, 1); sole = boots(n, M, 20, 8, (0, 12)); dust = np.clip(drift * (1 - .75 * sole) + .12 * step(-1.5, 1.5, fbm(n, 12, 1.9, 1, 60)) * (1 - sole) + .22 * sole * (1 - drift), 0, 1); c = mix(c, np.array([.150, .146, .140]) * (1 + .08 * mid + .06 * fine)[..., None], dust * .80)
    gap = step(.011, .005, joint); c = mix(c, np.array([.02, .02, .02]), gap * (1 - .6 * dust)); rough = .50 + .07 * lift - .10 * new + .03 * mid - .10 * marks + .12 * paint + .40 * dust + .1 * soot
    save(name, c, np.clip(rough, .2, .97), np.clip(.55 - .5 * dust - .5 * paint + .2 * marks, 0, 1), .0009 * lift * step(0, .02, joint) - .009 * gap - .02 * hole + .003 * rimc + .0035 * dust * (1 + .25 * fine) + .0005 * big + .00012 * mid, M, np.clip(.5 + .5 * step(0, .03, joint), 0, 1) * (1 - .5 * hole))


def regolith():
    """8 x 8 m of ground: fine dark powder, craters in all sizes, stones, clods. The colour hardly changes, the shape does the work."""
    n, M = (1024 if DRAFT else 2048), 8.0; big, mid, fine = fbm(n, 1, 1.9, 1, 30), fbm(n, 2, 1.25, 6, 400), fbm(n, 3, .5, 80)
    crater = scatter(n, M, 520, 4, .015, .15, lambda q, s: s * np.where(q < 1, -.24 * (1 - q ** 2.2) + .06, .06 * np.exp(-((q - 1) / .30) ** 2)) * (q < 2), 3.4); stone = scatter(n, M, 3800, 5, .007, .085, lambda q, s: s * .75 * np.sqrt(np.clip(1 - q * q, 0, 1)), 3.6); st = step(.002, .008, stone); inside = step(0, -.04, crater)
    c = np.array([.096, .093, .088], 'f4') * (1 + .09 * big + .07 * mid + .07 * fine)[..., None]; c = mix(c, c * 1.25, step(.006, .03, crater) * .6); c = mix(c, c * .86, inside * .6); c = mix(c, np.array([.120, .116, .110]) * (1 + .2 * mid[..., None]), st * .6); save('regolith', c, .97, 0, .026 * big + .010 * mid + .0022 * fine + crater + stone, M, np.clip(1 - .4 * inside, 0, 1), 1.0)


def track():
    """Two wheel lines, 2.7 m wide and twice as long: chevrons of a wire wheel pressed into the powder. Alpha leaves the ground between them alone."""
    n, m = 256, 512; y, x = np.mgrid[0:m, 0:n].astype('f4'); u, v = x / n * 2.7, y / m * 5.4; a = 0; h = 0
    for c0 in (.42, 2.28): d = np.abs(u - c0); w = step(.27, .22, d + .015 * fbm(n, 3, 1.2, 4, 60, m=m)); a = np.maximum(a, w); h = h + w * (-.045 + .020 * (np.sin((v + d * .8) * 2 * math.pi / .225) > .1)) + .03 * np.exp(-((d - .29) / .05) ** 2)
    t = blur(h, .8); mid = fbm(n, 5, 1.1, 4, 100, m=m); c = np.array([.095, .092, .087], 'f4') * (1 + .10 * mid)[..., None] * (1 + 5 * t)[..., None]; png('track_bc', np.dstack([srgb(c), np.clip(a + step(.40, .30, np.minimum(np.abs(u - .42), np.abs(u - 2.28))) * .5, 0, 1)])); png('track_nm', normal(t, 2.7, 1.0)); png('track_orm', np.stack([np.ones_like(a), np.full_like(a, .97), np.zeros_like(a)], -1))


def soles():
    """A walked line, .9 m wide, 1.8 m long: ribbed soles left and right."""
    n, m = 256, 512; y, x = np.mgrid[0:m, 0:n].astype('f4'); u, v = x / n * .9 - .45, y / m * 1.8; a = np.zeros((m, n), 'f4'); h = a.copy()
    for q, c1 in ((-1, .30), (1, .75), (-1, 1.20), (1, 1.65)): d = np.maximum(np.abs(u - q * .13) / .085, np.abs(v - c1) / .17); w = step(1.06, .94, d); a = np.maximum(a, step(1.35, 1.2, d)); h += w * (-.035 + .014 * (np.sin(v * 2 * math.pi / .048) > 0)) + .010 * np.exp(-((d - 1.14) / .10) ** 2)
    c = np.array([.098, .095, .090], 'f4') * (1 + .08 * fbm(n, 5, 1.1, 4, 100, m=m))[..., None] * (1 + 6 * h)[..., None]; png('soles_bc', np.dstack([srgb(c), a])); png('soles_nm', normal(blur(h, .7), .9)); png('soles_orm', np.stack([np.ones_like(a), np.full_like(a, .97), np.zeros_like(a)], -1))


def quilt(name, paint, seed, dust=.25, q=.30):
    """1.2 x 1.2 m of quilted insulation: cloth over many layers of film, stitched in squares, tapes over every second seam, small creases that run from stitch to stitch, soiled by powder."""
    n, M = (512 if DRAFT else 1024), 1.2; x, y = grid(n, M); big, mid, fine = fbm(n, seed, 1.7, 1, 20), fbm(n, seed + 1, 1.15, 6, 300), fbm(n, seed + 2, .4, 90); wx, wy = x + .006 * fbm(n, seed + 3, 1.6, 2, 20), y + .006 * fbm(n, seed + 4, 1.6, 2, 20); a, b = np.mod(wx, q) / q, np.mod(wy, q) / q; j = np.minimum(np.minimum(a, 1 - a), np.minimum(b, 1 - b)) * q
    puff = np.clip(np.sin(a * math.pi) * np.sin(b * math.pi), 0, 1) ** .45; ang = fbm(n, seed + 5, 1.5, 3, 40); crease = np.abs(fbm(n, seed + 6, 1.35, 5, 120, (1, .45)) + .3 * ang); crease = step(.16, .0, crease) * (.35 + .65 * step(-.6, .8, big + .4 * ang)); weave = np.sin(x * 2 * math.pi / .0045) * np.sin(y * 2 * math.pi / .0045)
    tape = step(.019, .016, np.minimum(np.mod(wy, 2 * q), 2 * q - np.mod(wy, 2 * q))); edge = step(.0022, .0010, np.abs(np.minimum(np.mod(wy, 2 * q), 2 * q - np.mod(wy, 2 * q)) - .0175)); st = step(.0024, .0012, np.abs(j - .006)) * (np.sin((x + y) * 2 * math.pi / .012) > -.1)
    c = np.array(paint, 'f4') * (1 + .035 * mid + .02 * weave + .04 * big)[..., None]; c = mix(c, c * np.array([1.02, .95, .84]), step(-.2, 1.6, fbm(n, seed + 8, 1.7, 1, 12)) * .6); c = mix(c, c * .62, crease * .55); c = mix(c, c * .40, step(.0045, .0, j) * .8); c = mix(c, c * .55, st * .6); c = mix(c, c * .5, edge * .7); soil = np.clip(dust * (.7 + .5 * big + .35 * mid) + .5 * dust * np.exp(-j / .02), 0, 1); c = mix(c, np.array([.165, .160, .150]) * (1 + .06 * fine)[..., None], soil)
    save(name, c, np.clip(.62 + .05 * mid + .25 * soil, 0, 1), 0, .012 * puff - .0030 * crease + .0008 * mid + .0010 * tape + .00012 * weave, M, np.clip(.45 + .55 * step(0, .03, j), 0, 1) * (1 - .25 * crease))
def mli(): quilt('mli', (.50, .495, .475), 11, .13)
def dusty(): quilt('dusty', (.50, .49, .47), 31, .78)
def pad(): quilt('pad', (.50, .150, .030), 51, .24, .15)


def cuff():
    """1 x 1 m of coated cloth, dark, folds of a bellows, powder in the grooves."""
    n = 256; mid, big = fbm(n, 2, 1.1, 5, 90), fbm(n, 3, 1.6, 1, 12); x, y = grid(n, 1.0); rib = np.sin(y * 2 * math.pi / .025); c = np.array([.135, .138, .145], 'f4') * (1 + .10 * mid + .10 * rib)[..., None]; c = mix(c, np.array([.20, .195, .185]), step(-.2, 1.6, big + .4 * mid) * .55); save('cuff', c, .80, 0, .0010 * rib + .0008 * mid, 1.0)


def strap():
    n = 256; x, y = grid(n, .25); w = np.sin((x + y) * 2 * math.pi / .010); mid = fbm(n, 3, 1.1, 4, 90); c = np.array([.36, .335, .27], 'f4') * (1 + .10 * w + .10 * mid)[..., None]; c = mix(c, np.array([.17, .165, .155]), step(-.2, 1.8, mid) * .5); save('strap', c, .78, 0, .0003 * w, .25)


def lens():
    """A lamp from the front: glass with fine rings, a dimpled reflector, a small hot filament. Radiance."""
    n = 512; y, x = (np.mgrid[0:n, 0:n] + .5) / n * 2 - 1; d, a = np.hypot(x, y), np.arctan2(y, x); core = 1.0 * np.exp(-(d / .13) ** 2); ring = np.exp(-((d - .30) / .05) ** 2) * .30; facet = .5 + .5 * np.cos(a * 18) * np.cos(d * 34); refl = step(.95, .85, d) * (.07 + .13 * facet) * (1.05 - .6 * d); prism = 1 + .18 * np.sin(x * 46); glint = .30 * np.exp(-(np.hypot(x + .42, y - .48) / .10) ** 2); g = (core + ring + refl) * prism; c = g[..., None] * np.array([1.0, .74, .42]) + core[..., None] * np.array([.0, .20, .42]) + glint[..., None] * np.array([.4, .5, .6]); c = c * step(1.0, .93, d)[..., None]; png('lens_bc', srgb(np.clip(c, 0, 1)))


def leaf():
    """The garden, four pictures side by side: lettuce, a seedling, a tomato on its string, maize. Drawn leaf by leaf, eight times as large as needed."""
    N = 512; pic = []
    r = np.random.default_rng(12)
    def blade(d, p, a, l, w, c, bend=.5, k=14, vein=True):
        """One leaf from p in direction a (0 = up): a curved midrib with two halves, one lighter."""
        P, L, R = [], [], []; x, y, q = p[0], p[1], a
        for i in range(k + 1): t = i / k; h = w * math.sin(math.pi * min(1, t * .94 + .06)) ** .75 * (1 - .25 * t); n = (math.cos(q), math.sin(q)); P.append((x, y)); L.append((x - n[0] * h, y - n[1] * h)); R.append((x + n[0] * h, y + n[1] * h)); x += math.sin(q) * l / k; y -= math.cos(q) * l / k; q += bend / k * (1 if a >= 0 else -1)
        f = r.uniform(.75, 1.15); c = tuple(v * f for v in c); g = lambda c: tuple(int(255 * v + .5) for v in srgb(np.array(c))) + (255,)
        d.polygon(P + L[::-1], fill=g(c)); d.polygon(P + R[::-1], fill=g(tuple(v * 1.45 for v in c)))
        if vein: d.line(P, fill=g(tuple(v * 2.3 for v in c)), width=max(2, int(w * .10)))
    for kind in range(4):
        im = Image.new('RGBA', (N, N), (46, 78, 30, 0)); d = ImageDraw.Draw(im); C = N / 2; G = (.030, .115, .016)
        if kind == 0:
            for i in range(34): t = i / 33; a = r.uniform(-1.5, 1.5) * (1.15 - .75 * t); blade(d, (C + a * 26, N - 6), a, N * (.52 + .20 * t) * r.uniform(.8, 1.05), N * r.uniform(.085, .125), (.045 + .05 * t, .16 + .09 * t, .018 + .012 * t), .9)
        elif kind == 1:
            for a, l in ((-1.05, .62), (1.0, .60), (-.55, .78), (.62, .80), (-.12, .92), (.22, .72)): blade(d, (C, N - 4), a, N * l, N * .060, (.040, .15, .020), .8)
        else:
            d.line([(C, N), (C + 5, N * .5), (C - 4, 14)], fill=(92, 110, 52, 255), width=9)
            for i in range(30 if kind == 2 else 13):
                t = (i + .5) / (30 if kind == 2 else 13); y = N * (.94 - .86 * t); a = (1 if i % 2 else -1) * r.uniform(.75, 1.7)
                if kind == 2:
                    l = N * .30 * (1.15 - .75 * t) * r.uniform(.8, 1.15); x1, y1 = C + math.sin(a) * l * .55, y - math.cos(a) * l * .3 + 8; d.line([(C, y), (x1, y1)], fill=(70, 96, 40, 255), width=4); [blade(d, (C + (x1 - C) * u, y + (y1 - y) * u), a + o, l * .62, N * .030, G, .7, 9, False) for u, o in ((.45, -.8), (.55, .7), (.8, -.6), (.9, .5), (1, 0))]
                else: blade(d, (C, y), a * .62, N * .62 * (1.05 - .55 * t), N * .034, (.040, .135, .016), 1.9 - .5 * t, 18)
            if kind == 2:
                for i in range(9): t = r.uniform(.12, .75); x, y, q = C + r.normal() * N * .10, N * (.94 - .86 * t), N * r.uniform(.026, .036); c = ((205, 40, 18), (214, 88, 22), (112, 140, 40))[i % 3]; d.ellipse([x - q, y - q, x + q, y + q], fill=(*[int(v * .72) for v in c], 255)); d.ellipse([x - q * .9, y - q * .95, x + q * .55, y + q * .5], fill=(*c, 255))
            else: d.polygon([(C - 3, 60), (C - 26, 6), (C - 6, 34), (C, 0), (C + 7, 34), (C + 26, 8)], fill=(170, 150, 80, 255))
        a = np.asarray(im, 'f4').reshape(128, 4, 128, 4, 4) / 255; w = a[..., 3:]; k = w.mean((1, 3)); c = (a[..., :3] ** 2.2 * w).sum((1, 3)) / np.maximum(w.sum((1, 3)), 1e-3); c = np.where(k > .02, c, np.array([.03, .08, .015])); c = (c * .82 + c.mean(2, keepdims=True) * .18) * .66; pic.append(np.dstack([c ** (1 / 2.2), k])[::-1])
    p = np.concatenate(pic, 1); p[..., 3] = np.clip(p[..., 3] * 1.25, 0, 1); png('leaf_bc', p); f = np.ones(p.shape[:2]); png('leaf_nm', np.dstack([f * .5, f * .5, f])); png('leaf_orm', np.dstack([f, f * .55, f * 0]))


def hull():
    """4 x 4 m of white hull that has stood here for years: plates of different depth, hatches, ribs, rows of bolts, a vent, scorched streaks, small stones' pits.
    The picture begins at the ground (all houses stand near a multiple of four metres): thrown up powder up to the knee, thinner up to the hip, blown off where boots and hoses touch."""
    n, M = (512 if DRAFT else 1024), 4.0; r = np.random.default_rng(7); x, y = grid(n, M); big, mid, fine = fbm(n, 11, 1.8, 1, 30), fbm(n, 12, 1.1, 8, 300), fbm(n, 13, .4, 60)
    row = np.floor(y).astype(int); X = np.mod(x + (row % 2) * .5, M); col = np.floor(X).astype(int); k = (row * 4 + col) % 16; u, v = np.mod(X, 1), np.mod(y, 1); joint = np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v))
    lift = r.permutation(np.linspace(-1, 1, 16))[k]; tone = r.uniform(.74, 1.10, 16)[k]; c = np.array([.46, .455, .435], 'f4') * (tone * (1 + .04 * mid + .02 * fine + .05 * big))[..., None]; old = (r.random(16) < .30)[k]; c = mix(c, c * np.array([1.0, .90, .70]), old * .8); grey = np.isin(k, (2, 7, 13)); c = mix(c, np.array([.20, .205, .215]) * (1 + .06 * mid)[..., None], grey * .85)
    # hatches with rounded corners, a vent with slats, ribs pressed into some plates
    d = np.maximum(np.abs(u - .5), np.abs(v - .5)); q = np.hypot(np.maximum(np.abs(u - .5) - .24, 0), np.maximum(np.abs(v - .5) - .24, 0)); hatch = np.isin(k, (0, 6, 9, 15)); rim = hatch * step(.022, .012, np.abs(q - .06)); inner = hatch * step(.055, .045, q); vent = np.isin(k, (4, 11)) * step(.34, .32, d); slat = vent * (.5 + .5 * np.sin(v * 2 * math.pi / .085)); rib = np.isin(k, (3, 12)) * step(.42, .38, d) * step(-.2, .5, np.sin(u * 2 * math.pi / .165)); c = mix(c, c * .42, rim * .8); c = mix(c, c * .30, vent * step(.45, .1, slat)); hinge = hatch * step(.05, .04, np.abs(u - .14)) * step(.03, .02, np.abs(np.abs(v - .5) - .18)); c = mix(c, np.array([.12, .12, .125]), hinge)
    px = np.mod(u + .0833, .1667) - .0833; e = np.minimum(np.abs(v - .055), np.abs(v - .945)); py = np.mod(v + .0833, .1667) - .0833; f = np.minimum(np.abs(u - .055), np.abs(u - .945)); bolt = np.maximum(step(.017, .011, np.hypot(px, e)), step(.017, .011, np.hypot(f, py))); c = mix(c, np.array([.17, .17, .175]), bolt * .85); ring = np.maximum(step(.030, .018, np.hypot(px, e)), step(.030, .018, np.hypot(f, py))) - bolt; c = mix(c, c * .62, np.clip(ring, 0, 1) * .7)
    run = np.clip(fbm(n, 5, .9, 8, 260, (.03, 1.0)) * .55 - .15, 0, 1) * step(-.8, 1.2, big); c = mix(c, np.array([.115, .105, .095]), run * .55); burn = np.isin(k, (8, 15, 4)) * np.exp(-((u - .5) / (.10 + .12 * v)) ** 2) * step(.02, .5, v) * (.6 + .4 * np.clip(mid, -1, 1)); c = mix(c, np.array([.055, .050, .046]), np.clip(burn, 0, 1) * .62)
    scuff = step(1.9, 2.6, np.abs(fbm(n, 31, .6, 40, None, (.10, 1.0)))) * step(2.2, .6, y); c = mix(c, np.array([.30, .30, .30]), scuff * .5); chip = step(1.75, 2.15, fbm(n, 41, 1.0, 14, 500) + 1.3 * np.exp(-joint / .035)); c = mix(c, np.array([.25, .25, .26]), chip * .75)
    pit = np.clip(scatter(n, M, 420, 9, .004, .020, lambda q, s: step(1, .6, q), 2.0), 0, 1); halo_ = np.clip(scatter(n, M, 420, 9, .004, .020, lambda q, s: step(2.2, .8, q), 2.0), 0, 1); c = mix(c, c * .6, halo_ * .5); c = mix(c, np.array([.06, .06, .065]), pit * .9); w = text(n, [('LOCK 2', .125, .64, .045, 0), ('LOX', .75, .375, .080, 0), ('07', .25, .375, .130, 0), ('LIFT HERE', .50, .80, .030, 0)]); c = mix(c, np.array([.10, .11, .13]), w * .85 * step(-1, 0, mid + .5))
    low = y + .10 * big + .06 * mid; knee = step(1.05, .10, low) * .92 + .30 * step(2.0, .6, low); ledge = .7 * np.exp(-v / .07) * step(-1.2, .6, big + .4 * mid); seam = .75 * np.exp(-joint / .020); dust = np.clip(np.maximum(knee, np.maximum(ledge, seam)) + .16 * step(.2, 1.8, big), 0, 1); dust = dust * (1 - .55 * step(1.0, 1.8, fbm(n, 17, 1.4, 3, 90)) * (y < 1.2)); c = mix(c, np.array([.150, .146, .138]) * (1 + .10 * mid + .06 * fine)[..., None], dust * .86); gap = step(.014, .006, joint)
    save('hull', c * (1 - .9 * gap)[..., None], np.clip(.34 + .07 * mid + .10 * old + .45 * dust + .2 * pit - .10 * scuff, .2, .97), np.clip(.5 * bolt + .3 * chip, 0, 1) * (1 - dust), .0055 * lift * step(.004, .022, joint) + .0050 * bolt + .0060 * rim - .0040 * inner + .010 * rib - .012 * vent * (1 - slat) + .004 * hinge - .012 * gap + .0018 * big + .0003 * mid - .005 * pit + .004 * dust * (1 + .25 * fine), M, np.clip(.42 + .58 * step(0, .035, joint), 0, 1) * (1 - .4 * vent * (1 - slat)) * (1 - .25 * rim))


def foil():
    """1.5 x 1.5 m of gold film, crumpled: flat facets that each mirror another part of the sky."""
    n, M = 512, 1.5; r = np.random.default_rng(3); p = r.random((240, 2)) * n; q = np.concatenate([p + np.array(o) * n for o in [(i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)]]); from scipy.spatial import cKDTree; y, x = np.mgrid[0:n, 0:n]; d, i = cKDTree(q).query(np.stack([x, y], -1).reshape(-1, 2) + 6 * np.stack([fbm(n, 1, 1.6, 2, 40), fbm(n, 2, 1.6, 2, 40)], -1).reshape(-1, 2), k=2); i = (i[:, 0] % 240).reshape(n, n); e = (d[:, 1] - d[:, 0]).reshape(n, n); s = r.normal(0, .26, (240, 2)); h = blur((((x - p[i, 0] + n / 2) % n - n / 2) * s[i, 0] + ((y - p[i, 1] + n / 2) % n - n / 2) * s[i, 1]) * M / n, 1.2); fine = fbm(n, 6, 1.35, 8, 250); wr = np.abs(fbm(n, 7, 1.3, 6, 160)); h = h + .0022 * step(.25, 0, wr)
    c = np.array([.72, .42, .13], 'f4') * (1 + .06 * fine + .10 * r.standard_normal(240)[i])[..., None]; c = mix(c, c * .6, step(3, 0, e) * .6); c = mix(c, np.array([.20, .185, .165]), step(.4, 2.2, fbm(n, 8, 1.6, 1, 60)) * .45); save('foil', c, np.clip(.26 + .05 * fine + .12 * step(3, 0, e), .15, .8), .95, h + .0005 * fine, M, 1, .8)


def gear():
    """2 x 2 m of grey anodised metal, rubbed edges, dust in the hollows."""
    n, M = 512, 2.0; big, mid, fine = fbm(n, 21, 1.7, 1, 40), fbm(n, 22, 1.1, 8, 300), fbm(n, 23, .4, 60); rub = step(1.1, 2.0, fbm(n, 25, 1.2, 5, 90)); dust = step(.0, 1.8, fbm(n, 24, 1.4, 2, 120) + .3 * big); c = np.array([.105, .109, .118], 'f4') * (1 + .10 * big + .08 * mid + .05 * fine)[..., None]; c = mix(c, np.array([.36, .36, .36]), rub * .6); c = mix(c, np.array([.23, .224, .213]), dust * .55); save('gear', c, np.clip(.42 + .06 * mid + .38 * dust - .12 * rub, .2, .95), np.clip(.8 - .8 * dust, 0, 1), .0006 * big + .0003 * mid + .0004 * dust, M)


def hazard():
    n = 512; x, y = grid(n, 1.2); s = step(-.06, .06, np.sin((x + y) * 2 * math.pi / .3)); mid = fbm(n, 2, 1.1, 4, 200); chip = step(1.1, 1.6, fbm(n, 3, 1.1, 5, 160)); dust = step(-.1, 1.9, fbm(n, 4, 1.7, 1, 12)); c = mix(np.array([.030, .030, .032]), np.array([.72, .33, .02]), s) * (1 + .08 * mid)[..., None]; c = mix(c, np.array([.26, .26, .26]), chip * .8); c = mix(c, np.array([.25, .24, .23]), dust * .45); save('hazard', c, np.clip(.5 + .3 * dust, 0, 1), .1, -.0004 * chip, 1.2)


def solar():
    """1 x 1 m: dark blue cells with fine silver lines."""
    n = 512; x, y = grid(n, 1.0); q = .125; u, v = np.mod(x, q) - q / 2, np.mod(y, q) - q / 2; cell = step(.066, .064, np.maximum(np.maximum(np.abs(u), np.abs(v)), (np.abs(u) + np.abs(v)) * .60)); tone = np.random.default_rng(2).uniform(.7, 1.3, 64)[(np.floor(y / q) * 8 + np.floor(x / q)).astype(int)]; c = np.array([.018, .040, .125], 'f4') * tone[..., None]; c = mix(np.array([.30, .30, .31]), c, cell); c = mix(c, np.array([.40, .41, .42]), (step(.0016, .0008, np.abs(np.abs(u) - .022)) + .4 * step(.0008, .0003, np.abs(np.mod(v, .01) - .005))) * cell); save('solar', c, .22, .35, .0004 * cell, 1.0)


def label():
    """Parcel labels, 2 x 2: what Earth writes on them."""
    n = 1024; c = np.ones((n, n, 3), 'f4') * np.array([.74, .70, .60]); y, x = np.mgrid[0:n, 0:n] / n; u, v = np.mod(x, .5) * 2, np.mod(y, .5) * 2; red, ink, amber = np.array([.62, .06, .02]), np.array([.03, .03, .04]), np.array([.80, .36, .02]); left, low = x < .5, y < .5
    c = np.where((~left & low)[..., None], amber, c); c = np.where((left & ~low)[..., None], np.array([.10, .22, .50]), c); band = ((v > .80) & left & low) | ((v < .20) & ~left & ~low); c = np.where(band[..., None], red, c); border = np.maximum(np.abs(u - .5), np.abs(v - .5)) > .47; c = np.where(border[..., None], ink, c)
    dark = text(n, [('EARTH > MOON', .25, .29, .062, 0), ('PLEASE CATCH', .25, .19, .072, 0), ('NO RETURNS', .25, .09, .040, 0), ('THIS SIDE UP', .75, .36, .078, 0), ('(WHICH ONE?)', .75, .10, .050, 0), ('TEA', .75, .80, .19, 0)]); c = mix(c, ink, dark); arrow = ((np.abs(u - .3) < .05) | (np.abs(u - .7) < .05)) & (v > .30) & (v < .48) | (np.minimum(np.abs(u - .3), np.abs(u - .7)) < (.62 - v) * .9) & (v >= .46) & (v < .62); c = np.where((arrow & ~left & low)[..., None], ink, c)
    c = mix(c, np.array([.85, .85, .82]), text(n, [('FRAGILE', .25, .82, .115, 0), ('IT HAS FEELINGS', .25, .68, .052, 0), ('4 PIECES', .75, .555, .048, 0), ('EARTH > MOON', .25, .44, .040, 0)])); w = fbm(n, 4, 1.2, 4, 200); c = mix(c, np.array([.34, .33, .31]), step(1.0, 2.2, w) * .7) * (1 + .03 * w)[..., None]; save('label', c, .6, 0, .0002 * w, 1.0)


def mark():
    """Three cards with marks."""
    n = 512; c = np.ones((n, n, 3), 'f4') * np.array([.55, .55, .52]); y, x = np.mgrid[0:n, 0:n] / n; u = np.mod(x * 3, 1); c = np.where(((np.abs(u - .5) > .46) | (np.abs(y - .5) > .46))[..., None], np.array([.70, .20, .02]), c); im = Image.new('L', (n, n))
    for i, s in enumerate(('9', '10', '4')): t = Image.new('L', (400, 400)); ImageDraw.Draw(t).text((200, 200), s, 255, ImageFont.truetype(FONT, 330), 'mm'); im.paste(t.resize((150, 470)).crop((0, 0, 150, 470)), (int((i + .5) * n / 3) - 75, 30))
    w = fbm(n, 5, 1.2, 4, 200); c = mix(c, np.array([.02, .02, .03]), np.asarray(im, 'f4')[::-1] / 255 * step(-1.9, -1.5, w)); c = mix(c, np.array([.20, .195, .185]), step(.6, 2.4, fbm(n, 6, 1.6, 1, 60)) * .6); png('mark_bc', srgb(c)); png('mark_nm', np.ones((n, n, 3)) * np.array([.5, .5, 1])); png('mark_orm', np.ones((n, n, 3)) * np.array([1, .6, 0]))


def screen():
    n = 256; y, x = np.mgrid[0:n, 0:n] / n; c = np.ones((n, n, 3), 'f4') * np.array([.01, .05, .08]); wave = step(.03, .005, np.abs(y - .55 - .16 * np.sin(x * 19) * np.exp(-((x - .5) / .22) ** 2))); d = np.hypot(x - .8, y - .25); c = c + wave[..., None] * np.array([.10, .85, .90]) + (step(.012, .004, np.abs(d - .13)) + step(.06, .05, d) * .7)[..., None] * np.array([.95, .55, .08]) + ((np.mod(x, .125) < .008) | (np.mod(y, .125) < .008))[..., None] * np.array([.01, .08, .10]) + text(n, [('POD 1', .22, .84, .13, 0), ('OK', .16, .20, .13, 0)])[..., None] * np.array([.25, .75, .85]); png('screen_bc', srgb(c))


# --------------------------------------------------------------------- Earth
def lands(w):
    """Share of land, equirectangular, row 0 = south."""
    im = Image.new('L', (w * 2, w)); d = ImageDraw.Draw(im)
    for hole, ring in json.load(open(f'{HERE}/coast.json')): d.polygon([((a / 10 + 180) / 360 * w * 2, (90 - b / 10) / 180 * w) for a, b in zip(ring[::2], ring[1::2])], fill=0 if hole else 255)
    return np.asarray(im.resize((w, w // 2), Image.BOX), 'f4')[::-1] / 255


def weather(w, seed):
    """Clouds 0..1: bands of the trade winds, streets, and a handful of storms that wind up."""
    h = w // 2; r = np.random.default_rng(seed); y, x = np.mgrid[0:h, 0:w].astype('f4'); lat = (y + .5) / h * 180 - 90; sx, sy = x.copy(), y.copy()
    for _ in range(22):
        b = r.choice((-1, 1)) * r.uniform(28, 62); cx, cy, s, t = r.random() * w, (b + 90) / 180 * h, r.uniform(.018, .045) * w, r.uniform(2.0, 4.2) * math.copysign(1, b); u = (x - cx + w / 2) % w - w / 2; v = y - cy; k = np.cos(np.radians(b)); d = np.hypot(u * k, v) / s; a = t * np.exp(-d * d); sx += (np.cos(a) - 1) * u - np.sin(a) * v / k; sy += np.sin(a) * u * k + (np.cos(a) - 1) * v
    warp = 9 * w / 2048; f1, f2 = fbm(w, seed + 1, 1.7, 2, 60, m=h), fbm(w, seed + 2, 1.7, 2, 60, m=h); at = lambda a: nd.map_coordinates(a, [(sy + warp * f2) % h, (sx + 2 * warp * f1) % w], order=1, mode='wrap'); n = at(fbm(w, seed + 3, 1.25, 3, 700, (.55, 1.0), m=h)) + .5 * at(fbm(w, seed + 4, .9, 30, None, (.6, 1), m=h)); band = .55 * np.exp(-((lat - 5) / 7) ** 2) - .75 * np.exp(-((np.abs(lat) - 23) / 9) ** 2) + .55 * np.exp(-((np.abs(lat) - 52) / 14) ** 2); return np.clip(step(.35, 2.0, n + band), 0, 1)


def earth():
    """The day side: seas with shallow coasts, deserts, woods, ice, thin low clouds. The high clouds have their own shell."""
    w = 1024 if DRAFT else 2048; h = w // 2; L = lands(w); y, x = np.mgrid[0:h, 0:w]; lat = (y + .5) / h * 180 - 90; big, mid, fine = fbm(w, 1, 1.6, 2, 60, m=h), fbm(w, 2, 1.1, 8, 400, m=h), fbm(w, 3, .6, 60, m=h); al = np.abs(lat); shelf = blur(L, w / 420); sea = mix(np.array([.012, .034, .088]), np.array([.022, .092, .135]), np.clip(shelf * 1.8, 0, 1)) * (1 + .06 * big)[..., None]
    dry = step(-.5, .9, 1.25 * np.exp(-((al - 23) / 9.5) ** 2) + .28 * big - .45); land = mix(np.array([.050, .068, .030]), np.array([.300, .215, .130]), dry); land = mix(land, np.array([.12, .115, .07]), step(38, 58, al + 5 * big) * .8); relief = fbm(w, 9, 1.5, 6, 500, m=h); relief = np.clip((relief - np.roll(relief, -2, 1)) * 1.6, -1, 1); land = land * (1 + .20 * mid + .12 * fine + .22 * relief)[..., None]; land = mix(land, np.array([.62, .66, .70]), step(63, 72, al + 4 * big + 9 * (lat < 0))); c = mix(sea, land, L); c = mix(c, np.array([.60, .66, .72]), step(74, 80, al + 3 * big)); low = weather(w, 30); c = mix(c, np.array([.80, .84, .88]), low * .55); png('earth_bc', srgb(c))


def cloud():
    w = 1024 if DRAFT else 2048; a = weather(w, 60); s = np.clip(.78 + .30 * (a - blur(np.roll(a, 3, 1), 2)), 0, 1); png('cloud_bc', np.dstack([srgb(np.stack([s * .93, s * .965, s], -1)), a * .92]))


def cshade(): w = 512; a = np.asarray(Image.open(f'{OUT}/cloud_bc.png').resize((w, w // 2), Image.BOX), 'f4')[::-1, :, 3] / 255; png('cshade_bc', np.dstack([np.zeros((w // 2, w, 3)), blur(a, .5) * .62]))


def city():
    """Lights of the night side: soft groups along the coasts and in the plains of the north, never a single bright pixel."""
    w = 1024 if DRAFT else 2048; h = w // 2; r = np.random.default_rng(4); L = lands(w); y, x = np.mgrid[0:h, 0:w]; lat = (y + .5) / h * 180 - 90; coast = np.clip(1 - np.abs(blur(L, w / 340) - .5) * 2, 0, 1); p = L * (.06 + coast) * (np.exp(-((lat - 38) / 17) ** 2) + .35 * np.exp(-((lat + 12) / 20) ** 2) + .25 * np.exp(-((lat - 15) / 10) ** 2)) * np.exp(1.5 * fbm(w, 7, 1.3, 4, 90, m=h)); p = p / p.max()
    def drop(count, power, k): n = np.zeros((h, w), 'f4'); q = p ** power; i = r.choice(h * w, count, p=(q / q.sum()).ravel()); np.add.at(n.ravel(), i, np.minimum(r.pareto(1.8, count) + .3, 4)); return blur(n, k * w / 2048)
    towns, near, glow = drop(2900, 1.0, 1.1), drop(1300, 1.3, 1.9), drop(700, 1.5, 4.5); n = .50 * towns + .85 * near * step(-1.2, 1.4, fbm(w, 8, .8, 60, 700, m=h)) + .55 * glow; n = .30 * (1 - np.exp(-n / .30)); png('city_bc', np.dstack([srgb(np.ones((h, w, 3)) * np.array([1.0, .70, .38])), n]))


def dusk():
    """A disc before the Earth, seen from the deck: a wide soft change from day to night, a night side of very dark blue, a thin skin of air that closes the disc. The Earth fills 1 / 1.28 of it."""
    n = 1024 if DRAFT else 2048; y, x = (np.mgrid[0:n, 0:n] + .5) / n * 2 - 1; x, y = x * 1.28, y * 1.28; d = np.hypot(x, y); z = np.sqrt(np.clip(1 - d * d, 0, 1)); S = np.array([-.86, .34, .38]); S = S / np.linalg.norm(S); mu = x * S[0] + y * S[1] + z * S[2]; inside = step(1.018, 1.011, d); day = step(-.22, .78, mu) ** 1.15; a = inside * .984 * (1 - day)
    night = step(.30, -.25, mu); warm = np.exp(-((mu - .03) / .10) ** 2); twilight = np.exp(-((mu - .02) / .20) ** 2); c = inside[..., None] * (night[..., None] * np.array([.0016, .0036, .0092]) * (.55 + .45 * z)[..., None] + warm[..., None] * np.array([.0100, .0044, .0016]) + twilight[..., None] * np.array([.0030, .0080, .0200]))
    # the air begins at 1.009, where the clouds end: they stand a little higher than the ground
    q = d + 1e-5; lit = step(-.45, .55, x / q * S[0] + y / q * S[1] + .08); e = d - 1.009; skin = np.where(e < 0, .62 * np.exp(np.minimum(e, 0) / .024), .62 * np.exp(-np.maximum(e, 0) / .0085)); veil = .14 * np.exp(np.minimum(e, 0) / .16) * step(.010, 0, e); air = np.clip(skin + veil, 0, 1) * (.13 + .87 * lit); tone = mix(np.array([.10, .25, .62]), np.array([.30, .55, .95]), lit); c = c * (1 - air[..., None]) + air[..., None] * tone; a = np.maximum(a, air); a = a * step(1.030, 1.018, d); w = np.clip((a - .08) / .16, 0, 1)[..., None]; f = srgb(np.clip(c / np.maximum(a, 1e-3)[..., None], 0, 1)) * w + np.array([.35, .49, .75]) * (1 - w)      # one colour where it is nearly clear: smaller file
    png('dusk_bc', np.dstack([f, a]))


def halo(): n = 256; y, x = (np.mgrid[0:n, 0:n] + .5) / n * 2 - 1; d = np.hypot(x, y); a = np.clip(.55 * np.exp(-(d / .10) ** 2) + .30 * np.exp(-d / .16) - .30 * math.exp(-1 / .16), 0, 1) * step(1, .8, d); png('halo_bc', np.dstack([np.ones((n, n, 3)), a]))
def shade(): png('shade_bc', np.dstack([np.zeros((16, 16, 3)), np.full((16, 16), .93)]))
def grain(): n = 32; y, x = (np.mgrid[0:n, 0:n] + .5) / n * 2 - 1; png('grain_bc', np.dstack([np.full((n, n, 3), .45), step(1, .1, np.hypot(x, y))]))
def jet(): n = 128; y, x = (np.mgrid[0:n, 0:n] + .5) / n; f = fbm(n, 3, 1.4, 2, 30, (1, .2)); png('jet_bc', np.dstack([np.ones((n, n, 3)) * np.array([.62, .78, 1.0]), np.clip(y ** 1.6 * (.8 + .2 * f) * step(1, .93, y), 0, 1)]))


if __name__ == '__main__':
    for f in (floor, apron, regolith, track, soles, hull, mli, dusty, pad, cuff, strap, foil, gear, hazard, solar, label, mark, screen, lens, leaf, earth, cloud, cshade, city, dusk, halo, shade, grain, jet):
        if not ONLY or f.__name__ in ONLY: f(); print(f.__name__, flush=True)
