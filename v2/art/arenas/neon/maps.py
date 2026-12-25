"""Surface maps for NEON HEIGHTS, made with numpy only (system python3, no Blender).

    python3 maps.py OUT_DIR [name ...]        floor roof wall galv steel shaft sky

Row 0 is the top of the picture; +v is up. Writes <name>_bc/_nm/_orm.png.
"""
import json
import os
import sys
import numpy as np
try:
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
except ImportError:                                        # Blender's python, which only calls water()
    pass

PAD = dict(x0=-8.0, x1=8.0, z0=-4.8, z1=4.8)          # metres covered by the two floor maps
FONT = '/System/Library/Fonts/Avenir Next Condensed.ttc'


def fbm(shape, metres, seed, beta=1.7, lo=0., hi=1e9, stretch=(1, 1)):
    """Periodic noise, spectrum 1/f^beta between lo and hi cycles per metre; mean 0, std 1."""
    h, w = shape
    mx, my = metres
    r = np.random.default_rng(seed)
    fy, fx = np.fft.fftfreq(h) * h / my, np.fft.rfftfreq(w) * w / mx
    f = np.hypot(fx[None] * stretch[0], fy[:, None] * stretch[1])
    f[0, 0] = 1e9
    a = f ** (-beta) * (f >= lo) * (f <= hi)
    s = np.fft.irfft2(np.fft.rfft2(r.standard_normal(shape)) * a, s=shape)
    return ((s - s.mean()) / s.std()).astype('f4')


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return (t * t * (3 - 2 * t)).astype('f4')


def mix(a, b, t):
    a, b = np.asarray(a, 'f4'), np.asarray(b, 'f4')
    if np.ndim(t) == 2 and max(a.ndim, b.ndim) != 2:
        t = t[..., None]
    if a.ndim == 0 and b.ndim == 0:
        return a + (b - a) * t
    return a + (b - a) * t


def normal(h, metres, strength=1.0):
    """Tangent normal, +Y up, from heights in metres on a periodic map."""
    dx, dy = metres[0] / h.shape[1] * 2, metres[1] / h.shape[0] * 2
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / dx * strength
    gy = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) / dy * strength      # up is row - 1
    v = np.stack([-gx, -gy, np.ones_like(h)], -1)
    return v / np.linalg.norm(v, axis=-1, keepdims=True) * .5 + .5


def srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)


def png(path, a):
    a = np.clip(a, 0, 1)
    d = np.random.default_rng(1).random(a.shape[:2])[..., None] - .5          # dither: night colours band easily
    Image.fromarray(np.clip(a * 255 + .5 + d * .8, 0, 255).astype('u1')).save(path)


def save(out, name, c, r, m, h, metres, ao=None, strength=1.0):
    full = lambda v: np.broadcast_to(np.asarray(v, 'f4'), h.shape)
    png(f'{out}/{name}_bc.png', srgb(c))
    png(f'{out}/{name}_nm.png', normal(h, metres, strength))
    png(f'{out}/{name}_orm.png', np.stack([full(1 if ao is None else ao), full(r), full(m)], -1))
    print(name, 'mean albedo', np.round(c.mean((0, 1)), 3), 'rough', round(float(np.mean(r)), 3), flush=True)


def scratches(shape, seed, count, length, w=1):
    r = np.random.default_rng(seed)
    im = Image.new('L', (shape[1], shape[0]))
    d = ImageDraw.Draw(im)
    for _ in range(count):
        x, y, a, L = r.random() * shape[1], r.random() * shape[0], r.random() * 6.28, length * r.random() ** 2 + 6
        p = []
        for i in range(8):
            p.append((x, y))
            x, y, a = x + np.cos(a) * L / 8, y + np.sin(a) * L / 8, a + (r.random() - .5) * .3
        d.line(p, fill=int(60 + 195 * r.random()), width=w)
    return np.asarray(im, 'f4') / 255


# ---------------------------------------------------------------- fight floor
def _hash(x):
    x = x.astype(np.uint32)
    x ^= x >> 16
    x *= np.uint32(0x7feb352d)
    x ^= x >> 15
    x *= np.uint32(0x846ca68b)
    return x ^ (x >> 16)


def _detail_noise(u, v, p, octaves, seed):
    """fbm() of engine/tools/cook/detail.cpp: the micro-surface the engine adds and its water film reads."""
    r, a, n = np.zeros_like(u), .5, 0.
    for k in range(octaves):
        x, y = u * p, v * p
        ix, iy = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
        fx, fy = x - ix, y - iy
        fx, fy = (t * t * t * (t * (t * 6 - 15) + 10) for t in (fx, fy))

        def at(i, j):
            c = (ix + i) % p * 73856093 ^ (iy + j) % p * 19349663 ^ (seed + k) * 83492791
            return _hash(c & 0xffffffff) / 4294967295.
        r += a * ((at(0, 0) * (1 - fx) + at(1, 0) * fx) * (1 - fy) + (at(0, 1) * (1 - fx) + at(1, 1) * fx) * fy)
        n += a
        a *= .5
        p *= 2
    return r / n


WET = 3.0                                                 # kb_wetness of the floor. High on purpose: the film saturates, so texture
                                                          # compression cannot make it flicker between wet and dry, and there is no half wet zone


def _film_noise(u, v):
    d4 = lambda a, b: .5 + (_detail_noise(a, b, 6, 7, 21) - .5) * .45 + step(.70, .78, _detail_noise(a, b, 40, 2, 23)) * .1
    d2 = lambda a, b: .5 + (_detail_noise(a, b, 9, 5, 5) - .5) * .34 + (_detail_noise(a, b, 3, 4, 8) - .5) * .3
    return .62 * d4(u * .37 % 1, v * .37 % 1) + .30 * d2(u * .083 % 1, v * .083 % 1)


def wet_drive(w, u, v):
    """orm.r that makes the engine's water film (mesh.wgsl, kb_wetness WET) appear exactly where w says.
    The engine mixes orm.r with two noise layers; their shape is known, so it is taken out here."""
    x = np.clip(w / 1.35 / WET, 0, 1)
    t = np.sqrt(x / 3)
    for _ in range(8):                                                    # inverse smoothstep
        t = np.clip(t - (t * t * (3 - 2 * t) - x) / np.maximum(6 * t * (1 - t), .05), 0, 1)
    h = np.where(w < .01, .66, np.where(w > .985, .50, .62 - .22 * t))    # clear margins on both sides
    return np.clip((h - _film_noise(u, v)) / .22, 0, 1)


def water(orm_r, u, v):
    """The film the engine shows for this orm.r. u, v: texture coordinates of the material."""
    return np.clip(1.35 * WET * (1 - step(.40, .62, _film_noise(u, v) + .22 * orm_r)), 0, 1)


def floor(out):
    """Helipad: broom-finished slabs 2.0 x 2.4 m, sealed joints, worn markings, rain water standing
    where the slab sags. One unique map, no repeat. Grain finer than 8 mm comes from the engine's
    concrete layer; water is a wide damp gradient, not an edge."""
    W, H = 4096, 2048
    size = (PAD['x1'] - PAD['x0'], PAD['z1'] - PAD['z0'])
    s = (H, W)
    X = PAD['x0'] + (np.arange(W, dtype='f4') + .5) / W * size[0]
    Zv = PAD['z0'] + (np.arange(H, dtype='f4') + .5) / H * size[1]         # row 0 = far side
    X, Z = np.meshgrid(X, Zv)
    n = lambda k, b, lo, hi, st=(1, 1): fbm(s, size, k, b, lo, hi, st)
    cloud, mid, fine = n(1, 1.9, .06, 4), n(2, 1.2, 2, 40), n(3, .35, 25, 1e3)
    broom = n(4, .3, 12, 1e3, (1, .05))                                   # finish lines across the slab
    # joints
    jx, jz = np.abs((X + 100) % 2.0 - 1.0), np.abs((Z + 4.8) % 2.4 - 1.2)
    wob = .0016 * mid
    d = np.minimum(1.0 - jx, 1.2 - jz) + wob                              # distance to the nearest joint
    joint = 1 - step(.0045, .0075, d)
    chamfer = 1 - step(.006, .020, d)
    spall = step(1.25, 1.6, n(5, 1.2, 1.2, 60)) * (1 - step(.01, .06, d))
    slab = np.random.default_rng(8).normal(0, 1, (6, 12))
    tint = slab[np.clip(((Z + 4.8) // 2.4).astype(int), 0, 5), np.clip(((X + 8) // 2).astype(int), 0, 11)]
    pores = step(1.9, 2.4, n(6, .5, 25, 160))
    # hairline cracks: two families, only in some slabs
    crack = np.maximum(1 - step(.0, .030, np.abs(n(7, 1.55, .25, 60))), .7 * (1 - step(.0, .022, np.abs(n(17, 1.7, .4, 90)))))
    crack = crack * step(.7, 1.4, n(9, 1.8, .1, .8))
    aggr = step(.95, 1.5, n(18, .15, 40, 127))                           # stones in the worn skin
    grit = step(1.2, 2.0, n(21, .1, 60, 260))
    # concrete
    c = np.asarray((.150, .154, .160), 'f4') * (1 + .12 * cloud + .10 * mid + .08 * fine + .08 * tint)[..., None]
    c = mix(c, c * np.array([.66, .66, .65], 'f4'), step(.2, 1.9, n(10, 1.3, .6, 30) + .3 * cloud) * .55)
    c = mix(c, c * np.array([1.62, 1.56, 1.46], 'f4'), aggr * step(-1.1, .7, cloud + .4 * mid) * .95)
    c = mix(c, c * .5, grit * .8)
    c = mix(c, c * .50, pores)
    c = mix(c, c * .30, crack * .85)
    c = mix(c, c * 1.5, spall)
    # markings: ring, H, border. Paint survives in the pits and is gone on the ridges.
    im = Image.new('L', (W, H))
    g = ImageDraw.Draw(im)
    P = lambda x, z: ((x - PAD['x0']) / size[0] * W, (z - PAD['z0']) / size[1] * H)
    for r0, r1 in ((3.82, 3.46),):
        g.ellipse([*P(-r0, -r0), *P(r0, r0)], fill=255)
        g.ellipse([*P(-r1, -r1), *P(r1, r1)], fill=0)
    for a, b in (((-1.25, -1.5), (-.83, 1.5)), ((.83, -1.5), (1.25, 1.5)), ((-.9, -.21), (.9, .21))):
        g.rectangle([*P(*a), *P(*b)], fill=255)
    for sx in (-1, 1):
        for sz in (-1, 1):                                                # aiming ticks
            g.rectangle([*P(*sorted((sx * 5.2, sx * 6.6))[:1], sz * 3.1 - .11), *P(max(sx * 5.2, sx * 6.6), sz * 3.1 + .11)], fill=255)
    f = ImageFont.truetype(FONT, 150, index=0)
    t = Image.new('L', (900, 200))
    ImageDraw.Draw(t).text((450, 100), 'NH-07   12.5 t', 255, f, anchor='mm')
    t = t.resize((int(2.6 / size[0] * W), int(.58 / size[1] * H)))
    im.paste(t, (int(P(4.05, 0)[0]), int(P(0, 2.72)[1])))
    white = np.asarray(im.filter(ImageFilter.GaussianBlur(1.1)), 'f4') / 255
    im = Image.new('L', (W, H))
    g = ImageDraw.Draw(im)
    e = lambda q: [P(-7.55 + q, -2.35 + q * .4), P(-5.5 + q * .4, -4.35 + q), P(5.5 - q * .4, -4.35 + q), P(7.55 - q, -2.35 + q * .4), P(7.55 - q, 2.35 - q * .4), P(5.5 - q * .4, 4.35 - q), P(-5.5 + q * .4, 4.35 - q), P(-7.55 + q, 2.35 - q * .4)]
    g.polygon(e(0), fill=255)
    g.polygon(e(.16), fill=0)
    yellow = np.asarray(im.filter(ImageFilter.GaussianBlur(1.1)), 'f4') / 255
    wearn = .75 * n(11, 1.35, .35, 90) + .45 * mid + .35 * broom + .9 * np.exp(-(Z / 1.3) ** 2) - .35     # feet wear the middle
    keep = 1 - step(-.10, .55, wearn)
    pw, py = white * (.16 + .84 * keep) * (1 - joint), yellow * (.12 + .88 * keep) * (1 - joint)
    dirt = (1 + .10 * cloud - .12 * step(0, 2, mid))[..., None]
    c = mix(c, np.array([.50, .495, .47], 'f4') * dirt, pw * .86)
    c = mix(c, np.array([.42, .235, .028], 'f4') * dirt, py * .86)
    # scuffs, tyre marks, dark fan of dirt round the drains
    scr = scratches(s, 12, 900, 420, 1)
    c = mix(c, c * 1.30, scr * .5)
    for k, (x0, z0, bend, w) in enumerate(((-6, 1.7, .10, .11), (-6, 2.35, .10, .11), (1.2, -3.0, -.13, .10))):
        q = np.abs(Z - (z0 + bend * (X - x0) + .035 * (X - x0) ** 2 * np.sign(bend) * .4))
        mark = (1 - step(w * .7, w, q)) * step(-.6, .9, n(20 + k, 1.2, .5, 60)) * step(x0, x0 + 1.5, X) * (1 - step(x0 + 6, x0 + 8, X))
        c = mix(c, c * .50, mark * .7)
    joint_c = np.array([.018, .018, .019], 'f4')
    c = mix(c, joint_c, joint)
    c = mix(c, c * .66, chamfer * (1 - joint) * .5)
    drain = np.full(s, 9., 'f4')
    for px, pz in DRAINS:                                                 # the grate itself is geometry
        drain = np.minimum(drain, np.hypot(X - px, Z - pz))
    c = c * (1 - .45 * np.exp(-(drain / .28) ** 2) * (1 + .25 * mid))[..., None]
    c = mix(c, np.array([.006, .006, .006], 'f4'), 1 - step(.135, .150, drain))
    for x0, z0, w, d in ((-4.6, 1.35, 1.5, .8), (2.7, -2.0, 1.1, .7), (5.4, 1.0, .9, 1.7)):       # repaired fields, trowelled smooth
        q = step(0, .012, np.minimum(np.minimum(X - x0, x0 + w - X), np.minimum(Z - z0, z0 + d - Z)) + .004 * mid)
        c = mix(c, c * .35 + np.array([.105, .108, .115], 'f4') * .65 * (1 + .06 * mid)[..., None], q * .8 * (1 - pw * .8))
        c = mix(c, c * .6, q * (1 - step(.006, .016, np.minimum(np.minimum(X - x0, x0 + w - X), np.minimum(Z - z0, z0 + d - Z)))) * .7)
    # water: the slab sags a little between the joints. The film runs out over a hand's width; round it the concrete is
    # soaked dark but rough. The engine flattens the grain as the film rises, so the thin part does not break into speckle.
    sag = .70 * n(13, 2.6, .10, 1.4) + .20 * n(14, 2.4, .7, 7) + .006 * mid + .22 * (np.cos(np.pi * jx) * .5 + np.cos(np.pi * jz / 1.2) * .5)
    sag = sag - .8 * np.exp(-(drain / .45) ** 2)
    c = c * np.array([.76, .82, .88], 'f4')                               # night concrete: cool
    c = c * .74
    lane = .60 * np.exp(-(Z / .70) ** 2) + .9 * step(4.0, 4.6, np.abs(Z)) - .10 * step(1.6, 3.4, Z)
    level = -.46 - lane
    pool = 1 - step(level - .045, level + .050, sag + .012 * fine)         # 1 = standing water; the film thins out over 6 to 10 cm, the pores drown last
    soak = 1 - step(level + .08, level + .27, sag + .10 * n(22, 1.5, 1, 40))       # capillary fringe, ragged but sharp
    damp = np.maximum(soak, .62 * (1 - step(level + .25, level + 1.5, sag + .05 * mid)))
    streak = step(.6, 1.9, n(19, 1.3, .3, 20, (1, .10)))                    # run-off towards the drains
    damp = np.maximum(damp, .50 * streak * (1 - .8 * np.exp(-(Z / .8) ** 2)))
    c = c * (1 - .52 * damp)[..., None]                                    # the engine darkens the pools further
    r = .70 + .05 * mid + .05 * fine + .03 * broom - .09 * pw + .05 * joint
    r = mix(r, .37 + .03 * mid + .03 * fine, damp ** .7)
    r = mix(r, .055, pool)
    h = .0011 * cloud + .00026 * mid + .000085 * fine + .00010 * broom - .0010 * pores - .0045 * joint - .0025 * chamfer * (1 - joint) - .0022 * crack - .0024 * spall + .00025 * pw - .0001 * scr + .00022 * aggr
    swell = .0022 * n(15, 2.4, .3, 1.8)                                      # long soft ripples; the engine keeps 3.5 % of them
    h = mix(h * (1 - .45 * damp * (1 - joint)), swell, pool)
    nm = normal(h, size, 1.0)
    half = lambda a: a.reshape(H // 2, 2, W // 2, 2, *a.shape[2:]).mean((1, 3))
    nm = half(nm)
    wet = half(pool)
    r, m0 = half(r), np.zeros((H // 2, W // 2), 'f4')
    v, u = np.mgrid[0:H // 2, 0:W // 4].astype('f8')
    u, v = (u + .5) / (W // 4), 1 - (v + .5) / (H // 2)
    rgb = srgb(c)
    for k, name in enumerate('ab'):                                       # two square maps, left and right half
        q, p = slice(k * W // 2, (k + 1) * W // 2), slice(k * W // 4, (k + 1) * W // 4)
        png(f'{out}/floor_{name}_bc.png', rgb[:, q])
        png(f'{out}/floor_{name}_nm.png', nm[:, p])
        png(f'{out}/floor_{name}_orm.png', np.stack([wet_drive(wet[:, p], u, 1 - v), np.clip(r[:, p], .03, 1), m0[:, p]], -1))
    print('floor: pools', round(float(pool.mean()), 3), 'damp', round(float(damp.mean()), 3), 'albedo', c.mean((0, 1)).round(3), flush=True)


DRAINS = ((-2.0, 2.4), (2.0, 2.4), (-6.0, -2.4), (6.0, -2.4))


def roof(out):
    """Waterproofing sheets with welded laps, grit, ponds. 4 m tile."""
    n, m = 2048, 4.0
    s, q = (n, n), (m, m)
    X, Y = np.meshgrid((np.arange(n) + .5) / n * m, (np.arange(n) + .5) / n * m)
    cloud, mid, fine = fbm(s, q, 31, 1.9, .2, 5), fbm(s, q, 32, 1.2, 3, 60), fbm(s, q, 33, .1, 60)
    lap = np.abs(X % 1.0 - .5)
    seam = 1 - step(.0, .006, .5 - lap + .001 * mid)
    band = step(.40, .405, lap) * (X % 1 > .5)
    ycut = (Y + 1.3 * np.floor(X)) % 4.0
    seam = np.maximum(seam, 1 - step(0, .007, np.abs(ycut - .7) + .001 * mid))
    c = np.asarray((.060, .062, .066), 'f4') * (1 + .16 * cloud + .12 * mid + .22 * fine)[..., None]
    c = mix(c, np.array([.115, .112, .105], 'f4') * (1 + .2 * fine)[..., None], step(.5, 2.4, cloud + .5 * mid) * .35)
    c = mix(c, c * .45, seam)
    sag = .8 * fbm(s, q, 34, 2.3, .2, 6) + .05 * mid
    water = 1 - step(-1.02, -.94, sag)
    damp = 1 - step(-.85, .7, sag + .1 * mid)
    c = c * (1 - .30 * damp - .25 * water)[..., None]
    r = mix(.78 + .05 * mid, .36 + .06 * fine, damp)
    r = mix(r, .17, water)                                 # wind keeps the thin film uneven: soft shapes, no patches of flat colour
    h = .0009 * cloud + .0003 * mid + .00032 * fine + .0022 * band - .001 * seam
    h = mix(h, 0 * h, 1 - step(-.70, -.50, sag))
    save(out, 'roof', c, np.clip(r, .03, 1), 0, h, q, 1 - .5 * seam)


def wall(out):
    """Rendered and painted concrete, rain runs, patched cracks. 4 m tile."""
    n, m = 2048, 4.0
    s, q = (n, n), (m, m)
    X, Y = np.meshgrid((np.arange(n) + .5) / n * m, (np.arange(n) + .5) / n * m)
    cloud, mid, fine = fbm(s, q, 41, 1.9, .2, 6), fbm(s, q, 42, 1.2, 3, 90), fbm(s, q, 43, .4, 40)
    runs = fbm(s, q, 44, 1.1, .4, 60, (1, 14))
    run = step(.35, 1.9, runs + .35 * cloud)
    jx, jy = np.abs(X % 2.0 - 1.0), np.abs(Y % 2.0 - 1.0)
    joint = 1 - step(.006, .010, np.minimum(1 - jx, 1 - jy))
    tie = np.zeros(s, 'f4')
    for a in (.4, 1.6, 2.4, 3.6):
        for b in (.5, 1.5, 2.5, 3.5):
            tie = np.maximum(tie, 1 - step(.017, .020, np.hypot(X - a, Y - b)))
    peel = step(1.55, 1.75, fbm(s, q, 45, 1.35, .5, 80) + .25 * cloud)
    c = np.asarray((.255, .262, .270), 'f4') * (1 + .06 * cloud + .05 * mid + .03 * fine)[..., None]
    c = mix(c, c * np.array([.50, .47, .42], 'f4'), run * .75)
    c = mix(c, np.array([.17, .165, .155], 'f4') * (1 + .1 * mid)[..., None], peel)
    c = mix(c, c * .28, np.maximum(joint, tie))
    r = .62 + .05 * mid - .16 * run + .10 * peel
    h = .0011 * cloud + .00035 * mid + .00012 * fine - .004 * joint - .006 * tie - .0006 * peel
    save(out, 'wall', c, np.clip(r, .2, 1), 0, h, q, 1 - .6 * np.maximum(joint, tie))


def galv(out):
    """Weathered zinc and light grey enamel. 2 m tile."""
    n, m = 1024, 2.0
    s, q = (n, n), (m, m)
    r0 = np.random.default_rng(50)
    p = r0.random((900, 2)) * n                                            # spangle: nearest-seed cells
    small = 256
    yy, xx = np.mgrid[0:small, 0:small] * (n / small)
    best, idx = np.full((small, small), 1e9), np.zeros((small, small), int)
    for i, (a, b) in enumerate(p):
        dx, dy = np.abs(xx - a), np.abs(yy - b)
        d = np.minimum(dx, n - dx) ** 2 + np.minimum(dy, n - dy) ** 2
        k = d < best
        best[k], idx[k] = d[k], i
    sp = np.asarray(Image.fromarray(r0.random(900)[idx].astype('f4')).resize((n, n), Image.BILINEAR)) - .5
    cloud, mid, fine = fbm(s, q, 51, 1.8, .4, 8), fbm(s, q, 52, 1.2, 4, 90), fbm(s, q, 53, .4, 60)
    run = step(.5, 2.0, fbm(s, q, 54, 1.1, .8, 90, (1, 12)) + .3 * cloud)
    c = np.asarray((.40, .415, .43), 'f4') * (1 + .16 * sp + .06 * cloud + .05 * mid)[..., None]
    c = mix(c, c * np.array([.55, .50, .43], 'f4'), run * .7)
    rust = step(2.0, 2.5, fbm(s, q, 55, 1.3, 1, 90) + .3 * cloud)
    c = mix(c, np.array([.17, .075, .032], 'f4') * (1 + .3 * fine)[..., None], rust)
    r = .43 + .10 * sp + .06 * cloud + .10 * run + .25 * rust
    save(out, 'galv', c, np.clip(r, .15, 1), np.clip(.85 - .5 * run - .8 * rust, 0, 1), .00005 * mid + .00003 * fine + .0002 * cloud - .0002 * rust, q)


def steel(out):
    """Dark painted structural steel with chips on a wet skin. 2 m tile."""
    n, m = 1024, 2.0
    s, q = (n, n), (m, m)
    cloud, mid, fine = fbm(s, q, 61, 1.8, .4, 8), fbm(s, q, 62, 1.2, 4, 100), fbm(s, q, 63, .4, 60)
    f = fbm(s, q, 64, 1.35, 1.5, 130) + .4 * cloud
    chip, halo = step(2.15, 2.26, f), step(1.6, 2.15, f)
    run = step(.7, 2.1, fbm(s, q, 65, 1.1, .8, 90, (1, 12)))
    c = np.asarray((.052, .062, .072), 'f4') * (1 + .12 * cloud + .08 * mid)[..., None]
    c = mix(c, np.array([.14, .058, .024], 'f4') * (1 + .3 * fine)[..., None], halo * (1 - chip) * .65 + run * .22)
    c = mix(c, np.array([.20, .13, .085], 'f4') * (1 + .3 * fine)[..., None], chip)
    r = .36 + .06 * mid + .08 * cloud + .30 * chip + .1 * halo
    save(out, 'steel', c, np.clip(r, .12, 1), chip * .35, .00005 * fine + .00012 * mid - .00022 * chip, q)


def shaft(out):
    """Additive cards, one sheet and one material for all mist: a lamp cone with wisps in it, round
    glows in the colours of the city. Steam is a runtime effect (runtime.json)."""
    n = 256
    v, u = np.mgrid[0:n, 0:n].astype('f4') / (n - 1)
    wisp = np.clip(1 + .30 * fbm((n, n), (1, 1), 5, 2.1, 1, 24, (1, .35)), .25, 1.9)
    edge = np.clip(1 - np.abs(u - .5) * 2, 0, 1)
    beam = (step(0, .75, edge) * .75 + .25 * step(0, .25, edge)) * (1 / (1 + 9 * v) - .10 * v) * step(0, .03, v) * wisp      # row 0 is the lamp end
    d = np.hypot(u - .5, v - .5) * 2
    halo = np.clip(1 - d, 0, 1) ** 2.6
    cloud = np.clip(.55 + .45 * fbm((n, n), (1, 1), 8, 1.7, 1, 30), 0, 2)
    halo_w = halo * (.70 + .30 * cloud)
    tints = dict(beam=(1, .90, .74), magenta=(1, .09, .45), cyan=(.05, .60, .87), warm=(.95, .50, .20), white=(.52, .59, .70), blue=(.15, .23, .56), red=(1, .07, .035), sodium=(.85, .38, .10))
    im = np.zeros((2 * n, 4 * n, 4), 'f4')
    for i, (k, c) in enumerate(tints.items()):
        cell = im[(i // 4) * n:(i // 4 + 1) * n, (i % 4) * n:(i % 4 + 1) * n]
        cell[..., :3] = srgb(np.asarray(c, 'f4'))
        cell[..., 3] = np.clip(beam * .62 if k == 'beam' else halo * .95 if k == 'red' else halo_w * .40, 0, 1) * step(0, .03, np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v)))
    Image.fromarray((im * 255 + .5).astype('u1')).save(f'{out}/shaft_bc.png')


# ------------------------------------------------------------------------ sky
def sky(out):
    """Broken cloud deck above a city at night: lit from below by the streets,
    dark blue gaps with a few stars. Equirect, engine axes (u .5 = -Z). Emission
    is colour x peak; the horizon haze comes from the runtime fog."""
    W, H = 4096, 2048
    lon = ((np.arange(W, dtype='f4') + .5) / W - .5) * 2 * np.pi
    lat = (.5 - (np.arange(H, dtype='f4') + .5) / H) * np.pi
    lon, lat = np.meshgrid(lon, lat)
    d = np.stack([np.sin(lon) * np.cos(lat), np.sin(lat), -np.cos(lon) * np.cos(lat)], -1)
    n, L = 2048, 16000.
    big = fbm((n, n), (L, L), 71, 2.05, 0, 1 / 60)
    det = fbm((n, n), (L, L), 72, 1.55, 1 / 2400, 1 / 20)
    warp = fbm((n, n), (L, L), 73, 2.0, 0, 1 / 500)

    def tap(f, x, z):
        x, z = x / L * n, z / L * n
        i, j = np.floor(x).astype(int), np.floor(z).astype(int)
        a, b = x - i, z - j
        return f[j % n, i % n] * (1 - a) * (1 - b) + f[j % n, (i + 1) % n] * a * (1 - b) + f[(j + 1) % n, i % n] * (1 - a) * b + f[(j + 1) % n, (i + 1) % n] * a * b
    y = np.maximum(d[..., 1], .012)
    R, base = 60000., 620.                                                # curved layer: no infinite stretch at the horizon
    t = -R * y + np.sqrt(R * R * y * y + 2 * R * base + base * base)
    x, z = d[..., 0] * t, d[..., 2] * t
    wx = tap(warp, x, z) * 170
    dens = lambda ox, oz: tap(big, x + wx + ox, z + wx * .6 + oz) + .42 * tap(det, x + ox, z + oz)
    a = dens(0, 0)
    a2 = dens(95, -60)                                                    # relief from the brighter side of the city
    cover = step(-1.35, .15, a)
    thick = step(.0, 2.0, a)
    relief = np.clip((a - a2) * .62, -1, 1)
    low = np.exp(-np.maximum(d[..., 1], 0) / .22)
    az = np.arctan2(d[..., 0], -d[..., 2])
    warm = np.exp(-((az - .35) / .9) ** 2)                                # downtown lies right of the axis
    glow = np.array([.050, .046, .060], 'f4') * (.55 + 1.5 * low)[..., None] + np.array([.085, .046, .040], 'f4') * (warm * low)[..., None] + np.array([.028, .012, .034], 'f4') * (np.exp(-((az + .9) / .5) ** 2) * low)[..., None]
    cloud = glow * (.62 + .55 * relief + .35 * thick)[..., None]
    clear = np.array([.0048, .0082, .0185], 'f4') * (1 + 1.6 * low)[..., None]
    r = np.random.default_rng(74)
    stars = np.zeros((H, W), 'f4')
    k = 1500
    sy = (r.random(k) * .44 * H).astype(int)
    stars[sy, r.integers(0, W, k)] = r.random(k) ** 7 * .8
    c = clear * (1 - cover[..., None]) + cloud * cover[..., None] + (stars * (1 - cover))[..., None] * np.array([.8, .9, 1], 'f4')
    c = np.where(d[..., 1:2] < .012, c * np.exp(np.minimum(d[..., 1:2] - .012, 0) * 9), c)
    c = np.maximum(c, 0)
    np.save(f'{out}/sky.npy', c.astype('f2'))
    peak = float(np.percentile(c, 99.95))
    im = np.clip(srgb(c / peak), 0, 1)
    png(f'{out}/sky_e.png', im)
    json.dump(dict(peak=peak), open(f'{out}/sky.json', 'w'))
    print('sky mean', c[: H // 2].mean((0, 1)).round(4), 'peak', round(peak, 3), flush=True)


if __name__ == '__main__':
    o = sys.argv[1]
    os.makedirs(o, exist_ok=True)
    for k in sys.argv[2:] or ('floor', 'roof', 'wall', 'galv', 'steel', 'shaft', 'sky'):
        globals()[k](o)
