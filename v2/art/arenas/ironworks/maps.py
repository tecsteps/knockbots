"""Pictures of Ironworks, all made here with numpy and PIL: no downloads.   maps.py OUT_DIR [draft] [name ...]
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
def grid(n, M): y, x = np.mgrid[0:n, 0:n].astype('f4') * (M / n); return x, y
def text(n, items, font='/System/Library/Fonts/Supplemental/DIN Condensed Bold.ttf'):
    """Lettering as a mask, 0..1. items: (string, u, v, height as share of n, angle)."""
    o = np.zeros((n, n), 'f4')
    for s, u, v, h, a in items:
        f = ImageFont.truetype(font, max(8, int(h * n))); im = Image.new('L', (n, n)); ImageDraw.Draw(im).text((u * n, (1 - v) * n), s, 255, f, 'mm'); o = np.maximum(o, np.asarray(im.rotate(a, center=(u * n, (1 - v) * n)), 'f4')[::-1] / 255)
    return o


def floor():
    """12 x 12 m of rolled tread plates, 1.5 x 3 m each: the tread is worn flat and bright where the robots walk, scratches run along the lane, seams with bolts, burnt spots, a thin film of oil."""
    n, M = (1024 if DRAFT else 2048), 12.0; r = np.random.default_rng(3); x, y = grid(n, M); W, H = 3.0, 1.5; row = np.floor(y / H).astype(int); X = x + (row % 2) * 1.5; col = np.floor(np.mod(X, M) / W).astype(int); ident = (row * 4 + col) % 32
    dx, dy = np.minimum(np.mod(X, W), W - np.mod(X, W)), np.minimum(np.mod(y, H), H - np.mod(y, H)); joint = np.minimum(dx, dy); wear = np.exp(-((y - 6.0) / 1.9) ** 2)
    big, mid, fine = fbm(n, 3, 1.8, 1, 40), fbm(n, 4, 1.15, 8, 420), fbm(n, 6, .4, 100); tone, heat, lift = r.uniform(.72, 1.25, 32)[ident], r.uniform(0, 1, 32)[ident], r.uniform(-1, 1, 32)[ident]; smooth = (r.random(32) < .16)[ident]
    q = .085; a, b = np.mod(x, 2 * q) - q, np.mod(y, 2 * q) - q; a2, b2 = np.mod(x + q, 2 * q) - q, np.mod(y + q, 2 * q) - q; lens = lambda u, v: step(1.0, .45, (u / .050) ** 2 + (v / .0135) ** 2); up = np.maximum(lens((a + b) * .7071, (a - b) * .7071), lens((a2 - b2) * .7071, (a2 + b2) * .7071)) * (1 - smooth) * step(.03, .06, joint)
    c = np.array([.052, .054, .058], 'f4') * (tone * (1 + .06 * big + .03 * mid + .03 * fine))[..., None]; new = (r.random(32) < .10)[ident]; c = mix(c, np.array([.105, .108, .112]) * (1 + .03 * mid)[..., None], new * .75); grime = (1 - up) * (1 - .55 * wear); c = mix(c, c * .52, grime * (.55 + .15 * mid)); near = np.exp(-joint / .07)
    dirt = np.clip(1.15 * np.exp(-joint / .16) * (.6 + .4 * step(-1, 1, big)) * (1 - .45 * wear), 0, 1); c = mix(c, c * .42, dirt * .8); rust = step(1.1, 2.0, fbm(n, 9, 1.35, 4, 260) + .3 * big - 1.3 * wear + 1.5 * near - .5) * (1 - .6 * up) * (1 - new); c = mix(c, np.array([.040, .023, .016]) * (1 + .3 * mid[..., None]), rust * .85); blue = step(.80, 1.0, heat); c = mix(c, c * np.array([.80, .90, 1.16]), blue * .6)
    burn = np.zeros((n, n), 'f4')
    for _ in range(18): cx, cy, rr = r.random() * M, r.random() * M, r.uniform(.10, .42); u, v = np.mod(x - cx + 6, 12) - 6, np.mod(y - cy + 6, 12) - 6; burn = np.maximum(burn, step(1.15, .4, np.hypot(u, v) / rr + .16 * mid))
    c = mix(c, c * .35, burn * .8); oil = step(.9, 2.3, fbm(n, 21, 1.95, 1, 40, (.7, 1)) + .35 * wear); c = mix(c, c * .66, oil * .8)
    top = np.clip(up * (.22 + .78 * wear) * (.75 + .25 * step(-1, 1, mid)), 0, 1) * (1 - burn) * (1 - .7 * rust); c = mix(c, np.array([.33, .325, .315]), top * .72)      # only the tops of the tread shine
    def lines(k, st, lo): g = blur(np.abs(fbm(n, k, .55, 40, None, st)), .5); return step(lo, lo + .8, g)
    marks = np.clip(lines(31, (.03, 1.0), 1.75) * (.20 + 1.1 * wear) + .5 * lines(32, (.05, 1.0), 2.1) + .45 * lines(33, (1.0, .04), 2.2) * wear, 0, 1); drag = np.zeros((n, n), 'f4')
    for _ in range(26):      # feet and dropped limbs: long shallow arcs along the lane
        cx, cy, l, sl, w = r.random() * M, 6 + r.normal(0, 1.5), r.uniform(.5, 2.2), r.uniform(-.25, .25), r.uniform(.004, .013); u = np.mod(x - cx + 6, 12) - 6; v = y - cy - sl * u - .12 * u * u; drag = np.maximum(drag, step(w * 1.8, w * .5, np.abs(v)) * step(l / 2, l / 2 * .6, np.abs(u)))
    marks = np.clip(np.maximum(marks, drag * (.5 + .5 * step(-.5, .5, mid))), 0, 1); c = mix(c, np.array([.36, .355, .35]), marks * .5 * (1 - .5 * grime))
    line = step(.055, .045, np.abs(y - 3.15)) + step(.055, .045, np.abs(y - 8.85)); num = text(n, [(f'{k:02d}', .125 + .25 * (k % 4) + (.125 if (k // 4) % 2 else 0) - (1 if k % 4 == 3 and (k // 4) % 2 else 0), .0625 + .125 * (k // 4) + .03, .020, 0) for k in range(0, 32, 3)]); chip = step(-.5, .5, fbm(n, 41, 1.0, 12, 400) + .1 - 1.1 * up - .4 * wear)
    c = mix(c, np.array([.36, .20, .02]) * (.85 + .15 * mid[..., None]), np.clip(line, 0, 1) * chip * .75); c = mix(c, np.array([.30, .29, .27]), num * chip * .7)
    bolt = np.hypot(np.minimum(np.abs(np.mod(X, W) - .09), np.abs(np.mod(X, W) - W + .09)), np.minimum(np.abs(np.mod(y, H) - .09), np.abs(np.mod(y, H) - H + .09))); head = step(.026, .021, bolt); gap = step(.012, .005, joint); c = mix(c, np.array([.010, .010, .010]), gap)
    rough = .58 + .09 * lift - .10 * new - .13 * wear * step(-1, 1.2, big) + .10 * dirt + .03 * mid + .03 * fine + .18 * rust + .10 * burn + .06 * grime - .22 * top - .12 * marks - .27 * oil * (1 - rust); metal = np.clip(.60 + .35 * top + .3 * marks + .2 * blue - .55 * rust - .6 * np.clip(line, 0, 1) * chip, 0, 1); rough = np.where(gap > .5, .9, rough)
    h = .0021 * up * (1 - .40 * wear) + .003 * head - .012 * gap + .0011 * lift * step(0, .02, joint) + .0008 * big + .00016 * mid + .00010 * fine - .00025 * marks; save('floor', c, np.clip(rough, .15, .95), metal, h, M, np.clip(.4 + .6 * step(0, .03, joint), 0, 1))


def painted(name, seed, paint, primer=(.105, .048, .026), gloss=.40):
    """4 x 4 m of painted machine plates, 2 x 1 m each. Gravity tells the story: water and rust run down from seams and rivets, soot lies in the upper part of each plate, the lower edge is knocked bare."""
    n, M = (512 if DRAFT else 1024), 4.0; r = np.random.default_rng(seed); x, y = grid(n, M); big, mid, fine = fbm(n, seed + 1, 1.8, 1, 30), fbm(n, seed + 2, 1.1, 8, 300), fbm(n, seed + 3, .4, 60); row = np.floor(y).astype(int); X = np.mod(x + (row % 2) * 1.0, M); k = (row * 2 + np.floor(X / 2).astype(int)) % 8; u, v = np.mod(X, 2), np.mod(y, 1)
    joint = np.minimum(np.minimum(u, 2 - u), np.minimum(v, 1 - v)); tone = r.uniform(.78, 1.22, 8)[k]; c = np.array(paint, 'f4') * (tone * (1 + .05 * mid + .03 * fine))[..., None]; down = 1 - v      # below the upper seam
    px = np.mod(u + .08, .16) - .08; ry = np.minimum(np.abs(v - .06), np.abs(v - .94)); rx = np.minimum(np.abs(u - .06), np.abs(u - 1.94)); py = np.mod(v + .08, .16) - .08; riv = np.maximum(step(.019, .012, np.hypot(px, ry)), step(.019, .012, np.hypot(rx, py)))
    streak = np.clip(fbm(n, seed + 5, .9, 8, 260, (1.0, .03)[::-1]) * .5 + .15, 0, 1); run = streak * np.exp(-down / .42) * step(-.6, .9, fbm(n, seed + 8, 1.5, 2, 20)); soot = np.clip(np.exp(-down / .30) * .55 + .28 * step(-.8, 1.5, big) + .5 * run, 0, 1); c = mix(c, c * np.array([.30, .29, .30]), soot * .85)
    drip = np.clip(run * 1.5 - .35, 0, 1); c = mix(c, np.array(primer) * .9, drip * .75); edge = np.exp(-joint / .018); low = np.exp(-v / .05); chip = step(1.25, 1.7, fbm(n, seed + 7, 1.15, 6, 260) * .8 + .9 * edge + 1.1 * low * step(-.3, .8, big)); core = step(1.75, 2.1, fbm(n, seed + 7, 1.15, 6, 260) * .8 + .9 * edge + 1.1 * low * step(-.3, .8, big))
    c = mix(c, np.array(primer) * (1 + .25 * mid[..., None]), chip * .9); c = mix(c, np.array([.32, .31, .30]), core * .8); gap = step(.010, .004, joint); scr = step(1.9, 2.6, blur(np.abs(fbm(n, seed + 11, .6, 30, None, (.08, 1.0))), .5)) * step(-.2, 1, big); c = mix(c, np.array(paint) * 1.7 + .03, scr * .5)
    rough = gloss + .05 * mid + .26 * soot + .25 * chip - .22 * core - .06 * riv; save(name, c * (1 - .85 * gap)[..., None], np.clip(rough, .22, .95), np.clip(core * .9 + .05, 0, 1), .0045 * riv - .007 * gap + .0010 * big + .00025 * mid - .0007 * chip, M, np.clip(.5 + .5 * step(0, .03, joint), 0, 1))


def steel(): painted('steel', 8, (.080, .104, .112))
def scorch(): painted('scorch', 60, (.054, .053, .054), primer=(.085, .042, .026), gloss=.55)
def cream(): painted('cream', 40, (.32, .285, .235), gloss=.33)


def worn():
    """1 x 1 m: edges of the machines, paint gone, steel polished by hands, chains and other edges."""
    n = 256; mid, big, fine = fbm(n, 2, 1.1, 5, 90), fbm(n, 3, 1.6, 1, 12), fbm(n, 4, .4, 30); left = step(.1, .9, mid + .4 * big); c = np.array([.33, .325, .315], 'f4') * (1 + .12 * mid + .06 * fine)[..., None]; c = mix(c, np.array([.075, .085, .083]), left * .85); c = mix(c, np.array([.11, .055, .03]), step(.9, 1.5, fbm(n, 6, 1.2, 4, 60)) * .7); save('worn', c, np.clip(.36 + .22 * left + .06 * mid, .2, .9), np.clip(.95 - .85 * left, 0, 1), .0006 * mid, 1.0)


def dial():
    """Faces of four gauges, 2 x 2, each with ticks, a warm sector and a name."""
    n = 512; y, x = np.mgrid[0:n, 0:n].astype('f4') / n; u, v = np.mod(x * 2, 1) - .5, np.mod(y * 2, 1) - .5; d = np.hypot(u, v) * 2; a = np.degrees(np.arctan2(u, v)); c = np.ones((n, n, 3), 'f4') * np.array([.60, .55, .43]); t = np.abs(np.mod(a + 7.5, 15) - 7.5) / 15 * d; big = np.abs(np.mod(a + 22.5, 45) - 22.5) / 45 * d; ok = np.abs(a) < 137
    c = mix(c, np.array([.55, .09, .03]), (step(.70, .72, d) * step(.86, .84, d) * (a > 80) * ok)); c = mix(c, np.array([.02, .02, .02]), np.maximum(step(.030, .022, t) * step(.74, .76, d) * step(.88, .86, d), step(.014, .010, big) * step(.62, .64, d) * step(.88, .86, d)) * ok); c = mix(c, np.array([.02, .02, .02]), text(n, [('BAR', .25, .14, .045, 0), ('°C', .75, .14, .05, 0), ('kA', .25, .64, .05, 0), ('m³/h', .75, .64, .04, 0)]))
    c = c * (1 - .45 * step(.7, 1.05, d))[..., None] * (1 + .06 * fbm(n, 3, 1.4, 2, 60))[..., None]; png('dial_bc', srgb(np.clip(c, 0, 1)))


def disc():
    """6 x 6 m, the turntable: eight segments of plain steel, turned marks, a rim with degrees, a ring of bolts, the number of the hall."""
    n, M = 1024, 6.0; y, x = (np.mgrid[0:n, 0:n].astype('f4') + .5) / n * M - M / 2; d, a = np.hypot(x, y), np.arctan2(y, x); big, mid, fine = fbm(n, 1, 1.8, 1, 30), fbm(n, 2, 1.1, 8, 300), fbm(n, 3, .4, 60); r = np.random.default_rng(2); seg = np.floor((a + math.pi) / (2 * math.pi) * 8).astype(int) % 8; tone = r.uniform(.82, 1.18, 8)[seg]; lift8 = r.uniform(-1, 1, 8)[seg]
    turn = np.interp((d * 60) % 256, np.arange(257), np.append(r.standard_normal(256), 0)).astype('f4'); arc = np.abs(np.mod(a + math.pi, math.pi / 4) - 0) * d; arc = np.minimum(arc, math.pi / 4 * d - arc); inner = d < 2.36; gap = np.maximum(step(.010, .004, arc) * inner * (d > .55), np.maximum.reduce([step(.012, .005, np.abs(d - q)) for q in (.55, 2.36, 2.80)]))
    c = np.array([.060, .062, .066], 'f4') * (tone * (1 + .06 * big + .04 * mid + .018 * turn))[..., None]; band = (d >= 2.36) & (d < 2.80); c = np.where(band[..., None], np.array([.10, .10, .102]) * (1 + .08 * mid + .06 * fine)[..., None], c); deg = np.degrees(a) % 360; tick = lambda s, w, lo, hi: step(w, w * .6, np.abs(np.mod(deg + s / 2, s) - s / 2) * math.pi / 180 * d) * (d > lo) * (d < hi)
    marks = np.maximum(tick(5, .006, 2.42, 2.52), np.maximum(tick(15, .010, 2.42, 2.58), tick(45, .017, 2.42, 2.72))); im = Image.new('L', (n, n)); f = ImageFont.truetype('/System/Library/Fonts/Supplemental/DIN Condensed Bold.ttf', int(n * .024))
    for q in range(0, 360, 45): w = Image.new('L', (n, n)); ImageDraw.Draw(w).text((n / 2 + n * .058, n / 2 - 2.655 / M * n), f'{q:03d}', 255, f, 'mm'); im = Image.fromarray(np.maximum(np.asarray(im), np.asarray(w.rotate(-q))))
    num = np.asarray(im, 'f4')[::-1] / 255; chip = step(-.9, .3, fbm(n, 9, 1.1, 8, 300) + .3); paint = np.maximum(marks, num) * chip; c = mix(c, np.array([.42, .24, .03]), np.clip(paint, 0, 1) * .85); logo = text(n, [('3', .5, .5, .085, 0)]) * chip * step(.2, -.2, d - .55); c = mix(c, np.array([.42, .24, .03]), logo * .7)
    wear = np.exp(-(y / 1.0) ** 2); scr = step(1.8, 2.7, blur(np.abs(fbm(n, 31, .6, 40, None, (.04, 1.0))), .5)) * (.25 + .9 * wear) + .5 * step(2.0, 2.8, blur(np.abs(fbm(n, 32, .6, 40, None, (1.0, .2))), .5)); scr = np.clip(scr, 0, 1); c = mix(c, np.array([.30, .295, .29]), scr * .5); soot = step(.3, 1.7, big); c = mix(c, c * .55, soot * .7); oil = step(.9, 2.1, fbm(n, 21, 1.95, 1, 30)); c = mix(c, c * .62, oil * .8)
    bolt = np.zeros((n, n), 'f4')
    for q in range(24): b = 2 * math.pi * (q + .5) / 24; bolt = np.maximum(bolt, step(.036, .030, np.hypot(x - 2.27 * math.cos(b), y - 2.27 * math.sin(b))))
    for q in range(8): b = 2 * math.pi * (q + .5) / 8; bolt = np.maximum(bolt, step(.036, .030, np.hypot(x - .45 * math.cos(b), y - .45 * math.sin(b))))
    c = mix(c, np.array([.16, .16, .16]), bolt * .6); c = mix(c, np.array([.008, .008, .008]), gap); rough = .50 + .05 * lift8 + .05 * mid + .012 * turn * inner + .20 * soot - .10 * band - .20 * oil - .06 * scr + .2 * np.clip(paint, 0, 1); save('disc', c, np.clip(np.where(gap > .5, .9, rough), .16, .95), np.clip(.80 + .1 * scr - .5 * soot - .7 * np.clip(paint, 0, 1), 0, 1), .003 * bolt - .010 * gap + .00010 * turn * inner + .0006 * big + .00014 * mid, M, np.clip(1 - .5 * gap, 0, 1))


def window():
    """4 x 4 m of old factory glass: panes 0.5 x 0.8 m, each dirty in its own way, some new, some gone. Radiance."""
    n = 512; x, y = grid(n, 4.0); r = np.random.default_rng(6); u, v = np.mod(x, .5), np.mod(y, .8); k = (np.floor(y / .8).astype(int) * 8 + np.floor(x / .5).astype(int)) % 40; tone = r.uniform(.25, .75, 40)[k]; hue = r.uniform(0, 1, 40)[k]; gone = (r.random(40) < .14)[k]; dirt = .75 + .25 * np.tanh(fbm(n, 2, 1.6, 2, 60)); e = np.minimum(np.minimum(u, .5 - u), np.minimum(v, .8 - v)); c = mix(np.array([.50, .70, .86]), np.array([.60, .72, .66]), hue) * (tone * dirt * (.55 + .45 * step(0, .16, e)))[..., None]; c = mix(c, np.array([.86, .95, 1.0]), gone.astype('f4')); png('window_bc', srgb(np.clip(c * step(.018, .026, e)[..., None], 0, 1)))


def iron():
    """2 x 2 m of cast and rolled iron, dark, warm rust in the hollows, bright edges where it rubs."""
    n, M = (512 if DRAFT else 1024), 2.0; big, mid, fine = fbm(n, 11, 1.7, 1, 40), fbm(n, 12, 1.1, 8, 300), fbm(n, 13, .4, 60); rust = step(.2, 1.7, fbm(n, 14, 1.35, 3, 220) + .4 * big); rub = step(1.1, 2.0, fbm(n, 15, 1.2, 5, 90)); c = np.array([.085, .082, .082], 'f4') * (1 + .15 * big + .12 * mid + .08 * fine)[..., None]
    c = mix(c, np.array([.125, .058, .030]) * (1 + .3 * mid[..., None]), rust * .85); c = mix(c, np.array([.33, .32, .31]), rub * (1 - rust) * .7); save('iron', c, np.clip(.50 + .08 * mid + .26 * rust - .20 * rub, .22, .95), np.clip(.85 - .8 * rust, 0, 1), .0012 * big + .0007 * mid + .0003 * fine, M, np.clip(1 - .3 * rust, 0, 1))


def brick():
    """2.4 x 2.4 m refractory brick, glazed and burnt."""
    n, M = 512, 2.4; r = np.random.default_rng(4); x, y = grid(n, M); H, W = .12, .30; row = np.floor(y / H).astype(int); X = np.mod(x + (row % 2) * W / 2, M); col = np.floor(X / W).astype(int); k = (row * 8 + col) % 160; joint = np.minimum(np.minimum(np.mod(X, W), W - np.mod(X, W)), np.minimum(np.mod(y, H), H - np.mod(y, H))); mid, big = fbm(n, 2, 1.1, 6, 200), fbm(n, 3, 1.8, 1, 12)
    c = np.array([.150, .108, .086], 'f4') * (r.uniform(.6, 1.3, 160)[k] * (1 + .15 * mid))[..., None]; c = mix(c, c * np.array([.32, .30, .32]), step(-.6, 1.2, big)); e = step(.004, .014, joint); c = mix(np.array([.055, .050, .047]), c, e); save('brick', c, np.clip(.78 + .06 * mid - .25 * step(.8, 1.6, big), .3, 1), 0, .006 * e + .001 * mid, M, .5 + .5 * e)


def concrete():
    """6 x 6 m, floor and walls of the hall: slag dust, tracks, water stains."""
    n, M = (512 if DRAFT else 1024), 6.0; x, y = grid(n, M); big, mid, fine = fbm(n, 1, 1.8, 1, 20), fbm(n, 2, 1.1, 8, 300), fbm(n, 3, .3, 80); c = np.array([.135, .130, .128], 'f4') * (1 + .22 * big + .12 * mid + .08 * fine)[..., None]; st = step(.3, 1.6, fbm(n, 4, 1.6, 2, 50)); c = mix(c, c * .45, st * .8); crack = step(.05, .02, np.abs(fbm(n, 6, 1.6, 2, 60))) * step(.2, 1, big); c = mix(c, c * .4, crack)
    save('concrete', c, np.clip(.80 + .06 * mid - .35 * step(1.0, 1.7, fbm(n, 9, 1.8, 1, 14)), .2, 1), 0, .003 * big + .0010 * mid - .004 * crack, M)


def roof():
    """3 x 3 m corrugated sheet, rusty."""
    n, M = 512, 3.0; x, y = grid(n, M); w = np.sin(x * 2 * math.pi / .15); big, mid = fbm(n, 1, 1.7, 1, 30), fbm(n, 2, 1.0, 8, 200, (.15, 1)); run = fbm(n, 5, 1.2, 3, 200, (.05, 1)); lap = np.mod(y, 1.5); rust = np.clip(step(.2, 1.8, run + .4 * big + .3 * mid) * .8 + .7 * np.exp(-lap / .10) * step(-.8, .8, run), 0, 1); c = mix(np.array([.085, .096, .102], 'f4') * (1 + .08 * mid + .08 * big)[..., None], np.array([.075, .040, .025]) * (1 + .25 * mid)[..., None], rust * .8); c = c * (1 - .5 * step(.02, .0, np.abs(lap - .02)))[..., None]; save('roof', c * (.82 + .18 * w)[..., None], np.clip(.5 + .3 * rust, 0, 1), np.clip(.7 - .7 * rust, 0, 1), .012 * w, M)


def hazard():
    """1.2 x 1.2 m of black and yellow stripes, knocked about."""
    n = 512; x, y = grid(n, 1.2); s = step(-.06, .06, np.sin((x + y) * 2 * math.pi / .3)); mid = fbm(n, 2, 1.1, 4, 200); chip = step(.9, 1.4, fbm(n, 3, 1.1, 5, 160)); soot = step(-.3, 1.7, fbm(n, 4, 1.7, 1, 12)); c = mix(np.array([.022, .021, .020]), np.array([.36, .20, .018]), s) * (1 + .1 * mid)[..., None]; c = mix(c, np.array([.11, .055, .03]), chip * .85); c = mix(c, c * .4, soot * .55)
    save('hazard', c, np.clip(.50 + .3 * chip + .1 * soot, 0, 1), 0, .0006 * mid - .001 * chip, 1.2)


def molten():
    """Glowing metal, tiles in both directions. Linear radiance in 0..1; build.py gives the strength. _bc only."""
    n = 512; a, b = fbm(n, 1, 1.5, 2, 60, (1.0, .45)), fbm(n, 2, 1.2, 6, 160, (1.0, .5)); skin = step(-.1, 1.1, a + .55 * b); t = np.clip(.95 - .62 * skin + .06 * b, 0, 1); c = np.stack([np.clip(t, 0, 1) ** 1.0, .62 * np.clip(t, 0, 1) ** 2.4, .22 * np.clip(t, 0, 1) ** 5.0], -1); png('molten_bc', srgb(c))
    # slab: one whole face of a hot bar, not a tile (hot_face in life.py lays it on): white-hot in the middle, orange body, dark red towards edges and corners, dark scale that breaks open in thin bright cracks
    y, x = (np.mgrid[0:n, 0:n].astype('f4') + .5) / n; w1, w2 = fbm(n, 21, 1.5, 2, 30), fbm(n, 22, 1.15, 5, 130); ex, ey = np.minimum(x, 1 - x), np.minimum(y, 1 - y); edge = (np.exp(-ex / .060) + np.exp(-ey / .130)); T = 1.02 - .62 * np.clip(edge, 0, 1.15) + .045 * w1 + .02 * w2
    f, g = fbm(n, 5, 1.55, 3, 90), fbm(n, 6, 1.2, 10, 220); skin = .5 + .20 * f + .045 * g + .34 * np.clip(edge, 0, 1); flake = step(.66, .74, skin); rim = step(.60, .66, skin) - flake; crack = step(.13, .03, np.abs(fbm(n, 15, 1.6, 2, 40))) * flake; T = T * (1 - .40 * flake * (1 - .80 * crack)) + .05 * np.clip(rim, 0, 1); T = np.clip(T, .16, 1.0)
    K = np.array([0, .25, .45, .65, .82, 1.0]); c = np.stack([np.interp(T, K, v) for v in ((.004, .040, .20, .62, .95, 1.0), (.000, .0025, .017, .110, .30, .64), (.000, .0004, .0015, .007, .040, .25))], -1); png('slab_bc', srgb(np.clip(c, 0, 1)))


def air():
    """Cards with alpha: smoke, light shaft, soft spot, spark, falling dust."""
    n = 256; y, x = np.mgrid[0:n, 0:n].astype('f4') / n; f = fbm(n, 1, 1.6, 1, 40); e = np.clip(np.minimum(np.minimum(x, 1 - x), np.minimum(y, 1 - y)) * 4, 0, 1); a = np.clip(.5 + .33 * f, 0, 1) * step(0, 1, e); png('mist_bc', np.dstack([srgb(np.repeat(np.full((n, n, 1), .16), 3, 2) * np.array([1.0, .98, .98])), a * .55]))
    k = np.exp(-((x - .5) / .155) ** 2) * step(0, .75, y) * step(0, .38, 1 - y) * np.clip(.72 + .22 * blur(fbm(n, 4, 1.7, 1, 14, (.6, 1)), 3) + .06 * blur(fbm(n, 5, 1.4, 2, 24, (.05, 1)), 3), 0, 1); png('shaft_bc', np.dstack([srgb(np.ones((n, n, 3)) * np.array([.62, .80, 1.0])), np.clip(k, 0, 1)]))
    d = np.hypot(x - .5, y - .5) * 2; png('halo_bc', np.dstack([srgb(np.ones((n, n, 3)) * np.array([1.0, .42, .11])), np.clip(1 - d, 0, 1) ** 2.4])); png('glare_bc', np.dstack([srgb(np.ones((n, n, 3)) * np.array([.70, .85, 1.0])), np.clip(1 - d, 0, 1) ** 2.6]))
    m = 64; y, x = np.mgrid[0:m, 0:m].astype('f4') / (m - 1); s = np.clip(1 - np.abs(x - .5) * 2, 0, 1) ** 1.2 * np.clip(1 - np.abs(y - .5) * 2, 0, 1) ** .7; png('spark_bc', np.dstack([srgb(np.stack([np.ones((m, m)), .30 + .42 * y, .05 + .33 * y ** 2], -1)), s]))
    y, x = np.mgrid[0:n, 0:n].astype('f4') / n; g = blur(fbm(n, 9, 1.7, 1, 16, (.35, 1.0)), 2); png('dust_bc', np.dstack([srgb(np.ones((n, n, 3)) * np.array([.60, .60, .62])), np.clip(.16 + .10 * g, 0, 1) * step(0, 1, np.clip(np.minimum(x, 1 - x) * 2.2, 0, 1)) * step(0, .7, y) * step(0, .35, 1 - y)]))


def outside():
    """What stands behind the open end of the hall: a cold morning, chimneys that smoke and another mill in three depths. Linear 0..1. And the clouds over the broken roof."""
    w, h = 1024, 512; y, x = np.mgrid[0:h, 0:w].astype('f4'); v = y / h; f = fbm(w, 1, 1.6, 2, 60, (.7, 1.6), h); c = mix(np.array([.70, .56, .42]), np.array([.13, .20, .29]), step(.12, .85, v)); c = mix(c, np.array([.58, .60, .62]), step(-.2, 1.6, f) * .45); c = mix(c, np.array([.22, .27, .33]), step(.3, 1.9, -f) * .5); r = np.random.default_rng(5)
    for d, (col, base) in enumerate(((.36, .34), (.20, .25), (.085, .15))):
        top = np.full(w, base * h); q = 0; puff = np.zeros((h, w), 'f4')
        while q < w: s = int(r.uniform(14, 90)); top[q:q + s] = h * base * r.uniform(.55, 1.25); q += s
        im = Image.fromarray(((y < top[None]) * 255).astype('u1')); D = ImageDraw.Draw(im)
        for _ in range((10, 7, 5)[d]):
            cx, hh, ww = r.uniform(0, w), h * r.uniform(base * 1.3, base * 2.1 + .12), (4, 7, 12)[d]; D.polygon([(cx - ww, 0), (cx + ww, 0), (cx + ww * .6, hh), (cx - ww * .6, hh)], 255); l = np.clip((x - cx) / 170, 0, 1); puff = np.maximum(puff, np.exp(-((y - hh - 45 * l ** .6) / (4 + 34 * l)) ** 2) * (x > cx - 3) * (1 - l) ** .7)
        for _ in range((5, 4, 2)[d]): a = r.uniform(0, w); D.line([(a, 0), (a, h * base * 1.5), (a + 60, h * base * 1.5)], 255, (1, 2, 4)[d]); D.line([(a, h * base * 1.62), (a + 60, h * base * 1.5)], 255, 1)
        k = np.asarray(im.filter(ImageFilter.GaussianBlur(.7)), 'f4') / 255; c = mix(c, np.array([.62, .62, .62]) * (1 - .22 * d), np.clip(puff * (.75 + .25 * f), 0, 1) * .65); c = mix(c, np.array([col * .82, col * .96, col * 1.08]) * (1 + .6 * (.35 - v))[..., None], k)
        if d: win = (np.random.default_rng(d).random((h // 7 + 1, w // 6 + 1)) < .06).repeat(7, 0).repeat(6, 1)[:h, :w] & (np.mod(y, 7) > 3) & (np.mod(x, 6) > 2) & (y < top[None] - 6); c = np.where(win[..., None], np.array([.95, .62, .26]) * (.55, .75)[d - 1], c)
    png('outside_bc', srgb(np.clip(c, 0, 1))); n = 512; f, g = fbm(n, 7, 1.7, 1, 80), fbm(n, 8, 1.3, 4, 120); c = mix(np.array([.20, .30, .44]), np.array([.70, .76, .80]), step(-.7, 1.2, f + .3 * g)); c = mix(c, np.array([.26, .32, .39]), step(.5, 1.9, f - .5 * g) * .7); png('heaven_bc', srgb(np.clip(c, 0, 1)))


ALL = [floor, disc, window, steel, scorch, cream, worn, dial, iron, brick, concrete, roof, hazard, molten, air, outside]
for f in ALL:
    if not ONLY or f.__name__ in ONLY: f(); print(f.__name__, flush=True)
