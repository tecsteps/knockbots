"""Brass in the menus wears what mesh.wgsl draws on him in a fight (rows with gaze.w == 6): steel joints, the hot shell and the soot round his fire door,
the bare spot where he drums, light in the tubes of his eyes and fire behind the grate. Baked into his maps, so it needs to know where on him a texel lies."""
import json, struct
import numpy as np
from PIL import Image
step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
_places = {}


def places(glb, s=1024):
    """material -> (s, s, 3) place on the standing robot in metres, NaN where nothing lies."""
    if glb in _places: return _places[glb]
    d = open(glb, 'rb').read(); n = struct.unpack('<I', d[12:16])[0]; j = json.loads(d[20:20 + n]); b = d[28 + n:]; out = {}
    def read(i):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; t = {5126: '<f4', 5125: '<u4', 5123: '<u2'}[a['componentType']]; k = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3}[a['type']]
        return np.frombuffer(b, t, a['count'] * k, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, k)
    for node in j['nodes']:
        if 'mesh' not in node or '_cap_' in node['name'] or '_wound_' in node['name']: continue
        for q in j['meshes'][node['mesh']]['primitives']:
            m = j['materials'][q['material']]['name']
            if m[-2:] not in ('_a', '_b'): continue
            P = out.setdefault(m, np.full((s, s, 3), np.nan, np.float32)); T = read(q['indices']).reshape(-1, 3); X, U = read(q['attributes']['POSITION']), read(q['attributes']['TEXCOORD_0']) * s - .5
            for t in T:
                u, x = U[t], X[t]; lo = np.maximum(np.floor(u.min(0)).astype(int), 0); hi = np.minimum(np.ceil(u.max(0)).astype(int) + 1, s)
                if (hi <= lo).any(): continue
                e, f = u[1] - u[0], u[2] - u[0]; det = e[0] * f[1] - e[1] * f[0]
                if abs(det) < 1e-9: continue
                gx, gy = np.meshgrid(np.arange(lo[0], hi[0]) - u[0, 0], np.arange(lo[1], hi[1]) - u[0, 1]); a = (gx * f[1] - gy * f[0]) / det; c = (gy * e[0] - gx * e[1]) / det
                on = (a > -.6) & (c > -.6) & (a + c < 1.6) if hi[0] - lo[0] < 4 and hi[1] - lo[1] < 4 else (a > -.12) & (c > -.12) & (a + c < 1.12)
                P[lo[1]:hi[1], lo[0]:hi[0]][on] = (x[0] + a[..., None] * (x[1] - x[0]) + c[..., None] * (x[2] - x[0]))[on]
    _places[glb] = out; return out


def lump(p):
    """The value noise of the shader: another roll of the same dice."""
    i = np.floor(p).astype(np.int64); f = p - i; f = f * f * (3 - 2 * f); v = 0
    for k in range(8):
        o = np.array([k & 1, k >> 1 & 1, k >> 2]); q = i + o; h = np.sin(q @ np.array([127.1, 311.7, 74.7])) * 43758.5453; v = v + (h - np.floor(h)) * np.prod(np.where(o, f, 1 - f), -1)
    return v


def wear(glb, k, c, o):
    """c: linear colour, o: occlusion, roughness, metal; both square. Returns both and the glow."""
    P = places(glb)[f'brass_{k}']; near = lambda s: P[(np.arange(s) * P.shape[0] // s)][:, np.arange(s) * P.shape[0] // s]; mixes = lambda a, b, t: a + (b - a) * t[..., None]
    def masks(l):
        l = np.nan_to_num(l, nan=-9.); g = lump(l * 95) * .5 + lump(l * 31) * .5; hub = l[..., 1:] - np.array([1.14, 0]); r = np.linalg.norm(hub, axis=-1); ahead = step(.24, .34, l[..., 0]); body = l[..., 1] > 0
        heat = ahead * step(.155, .165, r) * (1 - step(.17, .245, r + (g - .5) * .05)); soot = ahead * (1 - step(.02, .115, abs(hub[..., 1]) - .1 * np.maximum(hub[..., 0], 0) + (g - .5) * .09)) * step(.13, .19, hub[..., 0]) * (1 - step(.2, .4, hub[..., 0]))
        rub = 1 - step(.38, .72, np.linalg.norm((l - np.array([.40, 1.215, .235])) * np.array([.7, 1, 1]), axis=-1) / .15 + (g - .5) * .7); return l, g, r, heat * body, soot * body, rub * (1 + (step(.35, .55, g) - 1) * .4) * .85 * body
    l, g, r, heat, soot, bare = masks(near(c.shape[0])); top = c.max(-1); metal = np.asarray(Image.fromarray((o[..., 2] * 255).astype(np.uint8)).resize(c.shape[:2]), np.float32) / 255
    iron = metal * (1 - step(.25, .45, (top - c.min(-1)) / np.maximum(top, 1e-3))) * (1 - step(.06, .13, top)) * (l[..., 1] < 1.62) * (l[..., 1] > 0); c = mixes(c, c * np.array([1.75, 1.92, 2.15]) + .012, iron)
    grey = (c @ np.array([.2126, .7152, .0722]))[..., None]; c = mixes(c, grey * mixes(np.array([1.55, 1.05, .42]), np.array([.62, .72, 1.35]), 1 - step(.175, .215, r)), heat * .72)
    c = mixes(c * (1 - .84 * .85 * soot)[..., None], np.array([.40, .262, .115]) * (.55 + .8 * g)[..., None], bare)
    l, g, r, heat, soot, bare = masks(near(o.shape[0])); o = o.copy(); o[..., 1] = o[..., 1] + (.36 - o[..., 1]) * heat * .6; o[..., 1] += (.82 - o[..., 1]) * soot * .8; o[..., 1] += (.27 - o[..., 1]) * bare; o[..., 2] = o[..., 2] * (1 - .6 * soot); o[..., 2] += (1 - o[..., 2]) * bare
    s = np.where(l[..., 2] < 0, -1., 1.); e = l - np.stack([np.full_like(s, .107), np.full_like(s, 1.806), s * .059], -1); d = np.stack([np.ones_like(s), np.full_like(s, -.03), s * .17], -1); d /= np.linalg.norm(d, axis=-1, keepdims=True); a = (e * d).sum(-1); q = np.linalg.norm(e - a[..., None] * d, axis=-1) / .037
    tube = (1 - step(.93, 1.02, q)) * step(-.034, -.028, a) * (1 - step(.018, .026, a)) * (.50 - .43 * step(-.024, .012, a)); lip = step(.016, .022, a) * (1 - step(.031, .037, a)) * (1 - step(1.0, 1.32, q)) * (q > .93) * (1 - step(-.006, .010, e[..., 1])) * .16
    w = np.hypot((l[..., 0] - .011) / .133, l[..., 2] / .121); bed = (1 - step(.87, .955, w)) * step(.74, .78, w) * step(.035, .060, l[..., 0]) * step(1.648, 1.658, l[..., 1]) * (1 - step(1.716, 1.730, l[..., 1]))
    coal = .45 + .9 * lump(l * np.array([90, 70, 90])) * (1 - step(1.664, 1.726, l[..., 1])); return c, o, np.array([.05, 1., .16]) * (tube + lip)[..., None] + np.array([1., .235, .03]) * (bed * coal)[..., None]
