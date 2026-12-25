"""Tileable surface maps made with numpy: no downloads. Every function returns
arrays (H, W, 3) in 0..1; save() writes the _bc, _nm, _orm triple."""
import os
import numpy as np
import bpy


def fbm(n, seed, beta=1.7, lo=1, hi=None, stretch=(1, 1)):
    """Periodic noise with spectrum 1/f^beta between lo and hi cycles, mean 0, std 1."""
    r = np.random.default_rng(seed)
    fy, fx = np.fft.fftfreq(n) * n, np.fft.rfftfreq(n) * n
    f = np.hypot(fx[None] * stretch[0], fy[:, None] * stretch[1])
    f[0, 0] = 1
    a = f ** (-beta) * (f >= lo) * (f <= (hi or n))
    s = np.fft.irfft2(np.fft.rfft2(r.standard_normal((n, n))) * a, s=(n, n))
    return ((s - s.mean()) / s.std()).astype('f4')


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    a, b = np.asarray(a, 'f4'), np.asarray(b, 'f4')
    t = t[..., None] if a.ndim != t.ndim or b.ndim != t.ndim else t
    return a + (b - a) * t


def normal(h, metres, strength=1.0):
    """Tangent normal (+Y up) from a height field in metres on a periodic tile."""
    n = h.shape[0]
    d = metres / n * 2
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / d * strength
    gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / d * strength
    v = np.stack([-gx, -gy, np.ones_like(h)], -1)       # row 0 is the bottom row (Blender)
    return v / np.linalg.norm(v, axis=-1, keepdims=True) * .5 + .5


def blobs(n, seed, count, r0, r1, soft=.35):
    """Periodic field of soft discs, 0..1."""
    r = np.random.default_rng(seed)
    o = np.zeros((n, n), 'f4')
    y, x = np.mgrid[0:n, 0:n].astype('f4')
    for _ in range(count):
        cx, cy, rad = r.random() * n, r.random() * n, (r0 + (r1 - r0) * r.random() ** 2) * n
        k = int(rad * 1.5) + 2
        ix, iy = (np.arange(int(cx) - k, int(cx) + k) % n), (np.arange(int(cy) - k, int(cy) + k) % n)
        X, Y = np.meshgrid(np.arange(-k, k) + int(cx) - cx, np.arange(-k, k) + int(cy) - cy)
        d = np.hypot(X, Y) / rad
        o[np.ix_(iy, ix)] = np.maximum(o[np.ix_(iy, ix)], 1 - step(1 - soft, 1, d))
    return o


def scratches(n, seed, count, length=.3, width=1.0):
    r = np.random.default_rng(seed)
    o = np.zeros((n, n), 'f4')
    for _ in range(count):
        a, L = r.random() * np.pi, length * n * r.random() ** 2 + 8
        c, bend, w = r.random(2) * n, (r.random() - .5) * .6, .3 + .7 * r.random()
        t = np.linspace(0, 1, int(L * 1.4))
        ang = a + bend * t
        x, y = c[0] + np.cumsum(np.cos(ang)) * .7, c[1] + np.cumsum(np.sin(ang)) * .7
        k = w * np.sin(np.pi * t) ** .5
        for dx in range(int(np.ceil(width))):
            o[(y.astype(int)) % n, (x.astype(int) + dx) % n] = np.maximum(o[(y.astype(int)) % n, (x.astype(int) + dx) % n], k)
    return o


def srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)


def image(path, rgb, alpha=None):
    h, w = rgb.shape[:2]
    im = bpy.data.images.new(os.path.basename(path), w, h, alpha=alpha is not None)
    im.alpha_mode = 'CHANNEL_PACKED'
    im.colorspace_settings.name = 'Non-Color'
    px = np.ones((h, w, 4), 'f4')
    px[..., :3] = np.clip(rgb, 0, 1)
    if alpha is not None:
        px[..., 3] = np.clip(alpha, 0, 1)
    im.pixels.foreach_set(px.ravel())
    im.filepath_raw, im.file_format = path, 'PNG'
    im.save()
    bpy.data.images.remove(im)
    return path


def save(folder, name, color, rough, metal, height, metres, ao=None, strength=1.0):
    os.makedirs(folder, exist_ok=True)
    full = lambda v: np.broadcast_to(np.asarray(v, 'f4'), height.shape)
    p = {k: os.path.join(folder, f'{name}_{k}.png') for k in ('bc', 'nm', 'orm')}
    image(p['bc'], srgb(color))
    image(p['nm'], normal(height, metres, strength))
    image(p['orm'], np.stack([full(1 if ao is None else ao), full(rough), full(metal)], -1))
    return p


# ------------------------------------------------------------------ recipes
def concrete(folder, name, n=2048, metres=4.0, seed=1, tone=(.36, .35, .33), polish=.0, stains=.6):
    """Cast concrete: cloudy cement, aggregate, air holes, water stains."""
    big, mid, fine = fbm(n, seed, 1.9, 1, 40), fbm(n, seed + 1, 1.1, 8, 400), fbm(n, seed + 2, .3, 120)
    holes = blobs(n, seed + 3, 420, .0004, .0022)
    stain = step(.3, 1.9, fbm(n, seed + 4, 1.6, 2, 160) + .5 * big)
    scr = scratches(n, seed + 5, int(500 * polish), .2)
    c = np.asarray(tone, 'f4') * (1 + .13 * big + .07 * mid + .06 * fine)[..., None]
    c = mix(c, c * np.array([.55, .52, .47], 'f4'), stain * stains * .7)
    c = mix(c, c * .35, holes)
    c = mix(c, c * 1.25, scr * .35)
    r = .78 - .50 * polish + .05 * mid + .10 * stain * (1 - polish) - .07 * polish * stain + (.05 - .03 * polish) * fine + .2 * holes + .12 * scr
    h = .0016 * big * (1 - polish) + .00035 * mid * (1 - .8 * polish) + .00016 * fine * (1 - .75 * polish) - .0022 * holes - .00012 * scr
    return save(folder, name, c, np.clip(r, .12, 1), 0, h, metres, 1 - .6 * holes)


def paint(folder, name, color, n=1024, metres=2.0, seed=3, rough=.42, chips=.35, under=(.20, .19, .18), rust=(.16, .065, .025)):
    """Painted steel with chips, runs of rust and handling scratches."""
    big, mid, fine = fbm(n, seed, 1.7, 1, 40), fbm(n, seed + 1, 1.2, 10, 300), fbm(n, seed + 2, .4, 60)
    f = fbm(n, seed + 3, 1.35, 5, 260) + .45 * big
    t = 2.9 - 1.5 * chips
    chip = step(t, t + .12, f)
    halo = step(t - .45, t, f) * (1 - chip)
    streak = step(.8, 2.2, fbm(n, seed + 4, 1.5, 2, 200, (1, .08)) + .4 * f)
    scr = scratches(n, seed + 5, 160, .15)
    c = np.asarray(color, 'f4') * (1 + .06 * big + .05 * mid)[..., None]
    c = mix(c, c * np.array([.62, .56, .48], 'f4'), streak * .45)
    c = mix(c, np.asarray(rust, 'f4') * (1 + .3 * fine)[..., None], halo * .5)
    bare = mix(np.asarray(under, 'f4'), np.asarray(rust, 'f4'), step(-.4, 1.2, mid + fine * .5))
    c = mix(c, bare, chip)
    r = rough + .06 * mid + .12 * streak + chip * .22 + scr * .1
    h = .00005 * fine + .00012 * mid - .00022 * chip - .00006 * scr
    return save(folder, name, c, np.clip(r, .1, 1), chip * step(.2, -.6, mid + fine * .5) * .9, h, metres)


def steel(folder, name, tone=(.44, .43, .42), n=1024, metres=2.0, seed=9, rough=.36, brushed=1.0, dirt=.5):
    """Bare plate: rolling direction, smudges, oxide."""
    big, mid = fbm(n, seed, 1.7, 1, 40), fbm(n, seed + 1, 1.2, 10, 300)
    line = fbm(n, seed + 2, .4, 6, None, (1, .02))
    scr = scratches(n, seed + 3, 420, .22)
    smear = step(.2, 2, big + .6 * mid)
    c = np.asarray(tone, 'f4') * (1 + .05 * big + .04 * line * brushed)[..., None]
    c = mix(c, c * np.array([.45, .38, .31], 'f4'), smear * dirt)
    c = mix(c, c * 1.3, scr * .4)
    r = rough + .07 * big + .035 * line * brushed + .2 * smear * dirt - .06 * scr
    return save(folder, name, c, np.clip(r, .12, 1), 1 - .4 * smear * dirt, .000018 * line * brushed - .00005 * scr + .00006 * mid, metres)
