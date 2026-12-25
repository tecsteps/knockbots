"""Emissive picture for the two eyes (dot matrix behind the goggle), light rings and fracture faces.

One 1024 x 512 sRGB image, used as glTF emissiveTexture by <robot>_light and
<robot>_hot. Left half: one eye. Right top: heat
from the core (left) to the cold rim (right). Right bottom: plain status light.

A glow part carries its UV in Geo.edge (one float per vertex survives mirroring
and joining): code(u, v), decoded into the UV map by uv_from_code()."""
import numpy as np

W, H = 1024, 512
STRENGTH = dict(light=6.5, hot=6.5)


def code(u, v):
    return 2 + np.round(np.clip(u, 0, 1) * 1023) + np.clip(v, 0, 1) * .998


def decode(e):
    i = np.floor(e + 1e-4)
    u, v = (i - 2) / 1023, (e - i) / .998
    plain = e < 1.5
    return np.where(plain, .75, u), np.clip(np.where(plain, .25, v), 0, 1)


def optic(geo, R):
    """Project a lit part of an optic (axis Z, radius R) onto the iris picture."""
    geo.edge = code(.25 + geo.v[:, 0] / R * .245, .5 + geo.v[:, 1] / R * .49)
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


def picture(S=2):
    """Linear RGB, bottom row first."""
    w, h = W * S, H * S
    im = np.zeros((h, w, 3))
    y, x = np.mgrid[0:h, 0:h] + .5
    x, y = (x / h - .5) / .49, (y / h - .5) / .49                 # the eye fills x +-.72, y +-1 (trunk.eye)
    st = lambda q, lo, hi: np.clip((q - lo) / (hi - lo), 0, 1) ** 2 * (3 - 2 * np.clip((q - lo) / (hi - lo), 0, 1))
    X = x / .72
    d = (np.abs(X) ** 2.7 + np.abs(y) ** 2.7) ** (1 / 2.7)          # 1 = border of the lit eye
    body_ = 1 - st(d, .86, .94)
    rim = np.exp(-((d - .78) / .10) ** 2)
    core = np.exp(-((X * .9) ** 2 + ((y + .06) * 1.15) ** 2) / .16)
    P = body_[..., None] * (np.array([.012, .22, .62]) * .55 + rim[..., None] * np.array([.05, .42, .90]) * .60 + core[..., None] * np.array([.50, .92, 1.0]) * .95)
    n = 9.0                                                        # dot matrix: round lamps on a dark board
    cx, cy = (X * n * .72) % 1 - .5, (y * n) % 1 - .5
    dot = 1 - st(np.hypot(cx, cy), .30, .48)
    P *= (.34 + .74 * dot)[..., None]
    im[:, :h] = P
    # heat ramp with slag and bright cracks
    hh, n = h // 2, None
    u = np.linspace(0, 1, h)[None] * np.ones((hh, 1))
    n = .55 * _noise((hh, h), (7, 9), 1) + .30 * _noise((hh, h), (17, 23), 2) + .15 * _noise((hh, h), (40, 52), 3)
    T = np.clip(1.06 - u * 1.02 + (n - .5) * .62, 0, 1.25)
    q = .5 * _noise((hh, h), (9, 13), 5) + .30 * _noise((hh, h), (21, 29), 6) + .20 * _noise((hh, h), (47, 61), 7)
    crack = np.exp(-((q - .5) / .012) ** 2) * (1 - st(u, .55, .95)) * st(_noise((hh, h), (5, 7), 8), .35, .7)
    T = np.clip(T + crack * .28, 0, 1.3)
    im[hh:, h:] = np.stack([np.clip(T ** 3.2, 0, 1), np.clip(T ** 5.0 * .36, 0, .62), np.clip(T ** 9 * .10, 0, .26)], -1)
    im[:hh, h:] = np.array([.38, .80, 1.0]) * .30                                                                          # status light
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
    path = os.path.join(tempfile.mkdtemp(prefix='echo_em_'), 'echo_em.png')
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
    Image.fromarray((np.clip(p, 0, 1) * 255).astype('u1')).resize((1536, 768), 3).save(sys.argv[1])
