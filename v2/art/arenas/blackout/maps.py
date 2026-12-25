"""Textures of Blackout, made with numpy (engine/tools/bake/tex.py): hatch floor, wet concrete, rock, old machine paint."""
import numpy as np
import bpy
import tex


def deck(T, n):
    """The stage: a round machine hatch in a concrete floor, 18 x 18 m, worn, with puddles, flooded towards its edges.
    Red channel of orm = water map (low = standing water), see kb_wetness in engine/shaders/mesh.wgsl."""
    m = 18.0
    y, x = (np.mgrid[0:n, 0:n].astype('f4') + .5) / n * m - m / 2           # row 0 = near edge (Blender: v up = -z); x right, y = -z
    r, a = np.hypot(x, y), np.arctan2(y, x)
    big, mid, fine = tex.fbm(n, 1, 1.9, 1, 40), tex.fbm(n, 2, 1.1, 8, 400), tex.fbm(n, 3, .3, 120)
    c = np.array([.165, .162, .153], 'f4') * (1 + .15 * big + .08 * mid + .06 * fine)[..., None]
    rough = .62 + .06 * mid + .05 * fine; metal = np.zeros((n, n), 'f4'); h = .0010 * big + .00035 * mid + .00015 * fine
    line = lambda d, w: 1 - tex.step(w * .5, w * .5 + m / n * 1.4, np.abs(d))
    # steel hatch: sectors in two rings, checker plate
    inside = 1 - tex.step(5.20, 5.23, r)
    plate = tex.fbm(n, 5, 1.7, 1, 40); rust = tex.step(.1, 1.7, tex.fbm(n, 6, 1.4, 3, 260) + .6 * plate)
    st = np.array([.195, .205, .205], 'f4') * (1 + .08 * plate + .05 * mid)[..., None]; st = tex.mix(st, np.array([.135, .066, .031], 'f4') * (1 + .2 * mid)[..., None], rust * .75)
    k = 17; u, v = x * k, y * k                                             # short raised bars, alternating, 6 cm apart
    cu, cv = np.floor(u), np.floor(v); fu, fv = u - cu - .5, v - cv - .5; alt = (cu + cv) % 2 > .5
    s = lambda q, a, b: 1 - tex.step(a, b, np.abs(q))
    bar = np.where(alt, s(fu, .34, .42) * s(fv, .07, .15), s(fv, .34, .42) * s(fu, .07, .15)); worn = tex.step(-.8, 1.2, tex.fbm(n, 7, 1.6, 1, 30))
    c = tex.mix(c, tex.mix(st, st * 1.35, bar * worn * .7), inside); rough = rough * (1 - inside) + inside * (.40 + .24 * rust + .05 * mid - .06 * bar * worn); metal = inside * (.85 - .75 * rust); h = h * (1 - inside) + inside * (.0016 * bar * (.4 + .6 * worn) + .0001 * mid)
    seam = np.zeros_like(r)
    for q in (1.35, 3.25, 5.22): seam = np.maximum(seam, line(r - q, .022))
    for cnt, r0, r1, ph in ((6, 0, 1.35, 0), (12, 1.35, 3.25, .13), (24, 3.25, 5.22, 0)):
        d = np.abs((a * cnt / (2 * np.pi) + ph) % 1 - .5) * 2 * np.pi / cnt * r; seam = np.maximum(seam, line(np.pi / cnt * r - d, .016) * (r > r0 + .02) * (r < r1 - .02))
    # ring frame of cast steel, bolts, warning paint
    frame = tex.step(5.23, 5.25, r) * (1 - tex.step(5.62, 5.64, r)); c = tex.mix(c, np.array([.13, .135, .135], 'f4') * (1 + .1 * mid)[..., None], frame * .92); metal = np.maximum(metal * (1 - frame), frame * .7); rough = rough * (1 - frame) + frame * (.46 + .06 * mid); h += frame * .0004
    b = np.hypot((((a / (2 * np.pi) * 72) % 1) - .5) * 2 * np.pi / 72 * 5.43, r - 5.43); bolt = 1 - tex.step(.034, .046, b); ringb = 1 - tex.step(.058, .064, b); h += bolt * .006 - (ringb - bolt) * .0012; c = tex.mix(c, c * .45, (ringb - bolt)); c = tex.mix(c, c * 1.5, bolt * .5)
    haz = tex.step(5.72, 5.735, r) * (1 - tex.step(6.02, 6.035, r)); st2 = tex.step(-.12, .12, np.sin(a * 44 + (r - 5.9) * 9)); keep = 1 - tex.step(.1, 1.35, tex.fbm(n, 8, 1.3, 4, 300) + .5 * tex.fbm(n, 9, 1.7, 1, 12) + .55)
    c = tex.mix(c, np.array([.50, .30, .035], 'f4') * (1 + .08 * mid)[..., None], haz * st2 * keep * .85); c = tex.mix(c, np.array([.022, .021, .02], 'f4') * np.ones_like(c), haz * (1 - st2) * keep * .7); rough = rough - haz * keep * .12
    for q in np.arange(-9, 9.1, 3.0): seam = np.maximum(seam, np.maximum(line(x - q, .018), line(y - q, .018)) * (r > 5.63))      # slab joints outside the hatch
    c = tex.mix(c, c * .22, seam); h -= seam * .006; rough = np.clip(rough + seam * .3, 0, 1); metal = metal * (1 - seam)
    drag = tex.scratches(n, 11, 220 if n > 1500 else 90, .25, 1); c = tex.mix(c, c * 1.35, drag * .35); h -= drag * .0003
    # water: many puddles with ragged edges, also on the fight lane, flood towards the edge
    edge = tex.step(6.3, 8.6, np.maximum(np.abs(x) * .92, np.abs(y))); lo = tex.fbm(n, 12, 1.9, 3, 60)
    dry = .50 + .27 * lo - .95 * edge
    stain = tex.step(.5, 1.6, tex.fbm(n, 13, 1.7, 1, 80) - .3 * lo); c = tex.mix(c, c * np.array([.55, .55, .56], 'f4'), stain * .5)
    return dict(bc=tex.image(f'{T}/deck_bc.png', tex.srgb(c)), nm=tex.image(f'{T}/deck_nm.png', tex.normal(h, m)),
                orm=tex.image(f'{T}/deck_orm.png', np.stack([np.clip(dry, 0, 1), np.clip(rough, .15, 1), np.clip(metal, 0, 1)], -1)))


def flooded(T, src):
    """The flooded floor: the same concrete, water map 0."""
    im = bpy.data.images.load(src['orm']); im.colorspace_settings.name = 'Non-Color'; w, h = im.size; a = np.empty(w * h * 4, 'f4'); im.pixels.foreach_get(a); a = a.reshape(h, w, 4)[..., :3].copy(); a[..., 0] = 0
    return dict(src, orm=tex.image(f'{T}/flood_orm.png', a))


def rock(T, n, metres=8.0):
    """Blasted granite under sprayed concrete: coarse relief, water veins, lime."""
    big, mid, fine = tex.fbm(n, 31, 2.1, 1, 30), tex.fbm(n, 32, 1.5, 4, 200), tex.fbm(n, 33, .5, 80)
    ridge = 1 - np.abs(tex.fbm(n, 34, 1.9, 2, 60)); vein = np.exp(-(tex.fbm(n, 35, 1.8, 1, 30, (1, .22)) / .10) ** 2) * tex.step(-.2, .8, big); lime = np.exp(-(tex.fbm(n, 36, 1.7, 1, 40, (1, .15)) / .06) ** 2) * tex.step(.2, 1.2, mid + .4)
    c = np.array([.150, .146, .140], 'f4') * (1 + .20 * big + .14 * mid + .08 * fine)[..., None]; c = tex.mix(c, c * np.array([.38, .40, .40], 'f4'), vein * .8); c = tex.mix(c, np.array([.36, .35, .32], 'f4') * np.ones_like(c), lime * .55)
    return tex.save(T, 'rock', c, np.clip(.86 + .05 * fine - .52 * vein, .2, 1), 0, .030 * big + .012 * mid + .012 * ridge + .0012 * fine, metres, np.clip(1 + .18 * big, .5, 1))
