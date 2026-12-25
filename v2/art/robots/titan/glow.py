"""Emissive picture for TITAN's two headlamps and the fracture faces.

One 1024 x 1024 sRGB image, used as glTF emissiveTexture by titan_light (the good lamp), titan_light2
(the weak one, cracked, half full of water) and titan_hot. Top left: good lamp, bottom left: weak lamp,
right top: heat from the core (left) to the cold rim (right), right bottom: plain amber.

A glow part carries its UV in Geo.edge (one float per vertex survives mirroring and joining):
code(u, v), decoded into the UV map by uv_from_code()."""
import os
import numpy as np

W, H = 1024, 1024
STRENGTH = dict(light=5.0, light2=2.6, hot=6.5)


def code(u, v):
    return 2 + np.round(np.clip(u, 0, 1) * 1023) + np.clip(v, 0, 1) * .998


def decode(e):
    i = np.floor(e + 1e-4)
    u, v = (i - 2) / 1023, (e - i) / .998
    plain = e < 1.5
    return np.where(plain, .75, u), np.clip(np.where(plain, .25, v), 0, 1)


def optic(geo, R):
    """Project a lit part of an optic (axis Z, radius R) onto the iris picture."""
    geo.edge = code(.25 + geo.v[:, 0] / R * .245, .75 + geo.v[:, 1] / R * .245)
    return geo


def optic2(geo, R):
    """The weak lamp's picture."""
    geo.edge = code(.25 + geo.v[:, 0] / R * .245, .25 + geo.v[:, 1] / R * .245)
    return geo


def heat(geo, t, seed=0.0):
    """t: 0 hot core, 1 cold rim."""
    a = np.arctan2(geo.v[:, 1], geo.v[:, 0])
    geo.edge = code(.505 + .49 * np.clip(t, 0, 1), .75 + .22 * np.sin(a + seed))
    return geo


def _noise(shape, k, seed):
    r = np.random.default_rng(seed)
    g = r.random((k[0] + 2, k[1] + 2))
    y, x = np.linspace(0, k[0], shape[0], endpoint=False), np.linspace(0, k[1], shape[1], endpoint=False)
    j, i = y.astype(int), x.astype(int)
    f = lambda t: t * t * (3 - 2 * t)
    b, a = f(y - j)[:, None], f(x - i)[None]
    return (g[j][:, i] * (1 - a) + g[j][:, i + 1] * a) * (1 - b) + (g[j + 1][:, i] * (1 - a) + g[j + 1][:, i + 1] * a) * b


def _cells(shape, k, seed):
    """Two nearest feature distances of a jittered grid, cell id brightness."""
    r = np.random.default_rng(seed)
    gx, gy = r.random((k + 2, k + 2)), r.random((k + 2, k + 2))
    br = r.random((k + 2, k + 2))
    y, x = np.mgrid[0:shape, 0:shape] * k / shape + 1.0
    d1, d2, b = np.full((shape, shape), 9.), np.full((shape, shape), 9.), np.zeros((shape, shape))
    for j in (-1, 0, 1):
        for i in (-1, 0, 1):
            cy, cx = np.clip(y.astype(int) + j, 0, k + 1), np.clip(x.astype(int) + i, 0, k + 1)
            q = np.hypot(x - cx - gx[cy, cx], y - cy - gy[cy, cx])
            near = q < d1
            d2 = np.where(near, d1, np.minimum(d2, q))
            b = np.where(near, br[cy, cx], b)
            d1 = np.minimum(d1, q)
    return d1, d2, b


def picture(S=2):
    """Linear RGB, bottom row first."""
    w, h, q = W * S, H * S, 512 * S
    im = np.zeros((h, w, 3))
    y, x = np.mgrid[0:q, 0:q] + .5
    x, y = (x / q - .5) / .49, (y / q - .5) / .49
    r, a = np.hypot(x, y), np.arctan2(y, x)
    st = lambda v, lo, hi: np.clip((v - lo) / (hi - lo), 0, 1) ** 2 * (3 - 2 * np.clip((v - lo) / (hi - lo), 0, 1))
    rgb = lambda k, c: k[..., None] * np.array(c)
    # headlamp: fluted reflector round a hot bulb behind yellowed glass; the horizontal filament is the pupil
    def lamp(hot, haze, seed):
        rib = .74 + .26 * np.cos(x * 46) * (1 - st(r, .80, .98))
        bulb = np.exp(-((x / .30) ** 2 + (y / .20) ** 2))
        P = rgb(bulb * hot, (1.0, .74, .30)) + rgb(np.exp(-(r / .62) ** 2) * rib * .62 * hot, (1.0, .42, .050))
        P += rgb((1 - st(r, .80, 1.0)) * rib * .20, (1.0, .30, .020))
        P += rgb(np.exp(-((r - .86) / .035) ** 2) * .16, (1.0, .34, .03))
        n = .6 * _noise((q, q), (7, 9), seed) + .4 * _noise((q, q), (26, 31), seed + 1)
        return P * (1 - haze * st(n - y * .30, .34, .78))[..., None] * (r < 1.0)[..., None]
    im[q:, :q] = lamp(1.0, .35, 3)
    P = lamp(.34, .80, 8)
    crack = np.abs(y - .30 * x - .10 + .10 * np.sign(np.sin(x * 9))) * (x > -.3) + 9 * (x <= -.3)      # the weak one is cracked and has water in it
    P *= (1 - .75 * np.exp(-(crack / .012) ** 2))[..., None]
    P *= (1 - .55 * st(-y, .38, .42))[..., None]
    im[:q, :q] = P
    # heat ramp with slag and bright cracks
    u = np.linspace(0, 1, q)[None] * np.ones((q, 1))
    n = .55 * _noise((q, q), (14, 9), 1) + .30 * _noise((q, q), (34, 23), 2) + .15 * _noise((q, q), (80, 52), 3)
    T = np.clip(1.06 - u * 1.02 + (n - .5) * .62, 0, 1.25)
    k = .5 * _noise((q, q), (18, 13), 5) + .30 * _noise((q, q), (42, 29), 6) + .20 * _noise((q, q), (94, 61), 7)
    crack = np.exp(-((k - .5) / .012) ** 2) * (1 - st(u, .55, .95)) * st(_noise((q, q), (10, 7), 8), .35, .7)
    T = np.clip(T + crack * .28, 0, 1.3)
    im[q:, q:] = np.stack([np.clip(T ** 3.2, 0, 1), np.clip(T ** 5.0 * .36, 0, .62), np.clip(T ** 9 * .10, 0, .26)], -1)
    im[:q, q:] = np.array([1.0, .40, .04]) * .20
    return im.reshape(H, S, W, S, 3).mean((1, 3))


def uv_from_code(ob):
    """UV map of a glow object from its kb_edge attribute."""
    me = ob.data
    e, vi = np.empty(len(me.vertices), 'f'), np.empty(len(me.loops), 'i')
    me.attributes['kb_edge'].data.foreach_get('value', e)
    me.loops.foreach_get('vertex_index', vi)
    u, v = decode(e.astype(float))
    uv = me.uv_layers.active or me.uv_layers.new(name='UVMap')
    uv.data.foreach_set('uv', np.c_[u, v][vi].astype('f').ravel())


def material(name, path, strength):
    """glTF-ready emitter: black base, emissive texture."""
    import bpy
    m = bpy.data.materials.new(name)
    if m.node_tree is None:
        m.use_nodes = True
    t = m.node_tree
    b = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED')
    n = t.nodes.new('ShaderNodeTexImage')
    n.image = bpy.data.images.load(path, check_existing=True)
    n.image.colorspace_settings.name = 'sRGB'
    t.links.new(n.outputs[0], b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = strength
    b.inputs['Base Color'].default_value = (.012, .011, .011, 1) if 'hot' in name else (.02, .02, .022, 1)
    b.inputs['Roughness'].default_value = .85 if 'hot' in name else .28
    m['kb_kind'] = 'glow'
    return m


def preview(objs):
    """Source previews: show the glow parts with their picture."""
    import os
    import tempfile
    from kit import bake
    path = os.path.join(tempfile.mkdtemp(prefix='titan_em_'), 'titan_em.png')
    bake.save_png(path, picture(), True)
    mats = {k: material(f'preview_{k}', path, STRENGTH[k]) for k in STRENGTH}
    for o in objs:
        for i, m in enumerate(o.data.materials):
            for k in STRENGTH:
                if m.name.split('.')[0].endswith('_' + k):
                    o.data.materials[i] = mats[k]
                    if not o.get('glow_uv'):
                        uv_from_code(o)
                        o['glow_uv'] = 1


if __name__ == '__main__':
    import sys
    from PIL import Image
    p = picture()[::-1]
    p = np.where(p <= .0031308, p * 12.92, 1.055 * np.maximum(p, 1e-8) ** (1 / 2.4) - .055)
    Image.fromarray((np.clip(p, 0, 1) * 255).astype('u1')).resize((1024, 1024), 3).save(sys.argv[1])
