"""A year of kicking, painted over the clean bake: chips with primer round them, scrapes in the direction of the kick, paint of other robots
on her shins and toes, grease out of the joints, dust from the floor up, polished and dull places. Runs after make.py, about half a minute, no Blender.

    python3 wear.py [RAW]       RAW: folder with echo.glb and echo_{a,b}_{bc,nm,orm,wm}.png as make.py wrote them (default: export and export/textures); echo_em.png too

Every texel knows where on her it lies (uvmap.cc), so each mark stands where something causes it. The wear map (_wm) stays as it is. The
finished pictures carry the word "worn" and are not painted a second time: bake again, or give the clean ones as RAW."""
import json
import os
import struct
import subprocess
import sys
import tempfile
import numpy as np
from PIL import Image, PngImagePlugin
from scipy import ndimage as nd

HERE = os.path.dirname(os.path.abspath(__file__)); X = HERE + '/export'; T = X + '/textures'; RAW = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else None
MODEL = (RAW or X) + '/echo.glb'; N = 2048
lin = lambda x: np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4)
srgb = lambda x: np.where(x <= .0031308, x * 12.92, 1.055 * np.clip(x, 0, 1) ** (1 / 2.4) - .055)
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def load(k, n):
    im = Image.open(f'{RAW or T}/echo_{k}_{n}.png'); assert 'worn' not in im.info, 'painted already: give the clean pictures as RAW'
    return np.asarray(im.convert('RGB'), np.float32) / 255


def hash3(i, s):
    h = (i[0] * 73856093) ^ (i[1] * 19349663) ^ (i[2] * 83492791) ^ (s * 2654435761 & 0xffffffff); h = (h ^ (h >> 13)) * 1274126177 & 0xffffffff; return ((h ^ (h >> 16)) & 0xffff).astype(np.float32) / 65535


def noise(p, f, s=0):
    q = p * f; i = np.floor(q).astype(np.int64); u = (q - i).astype(np.float32); u = u * u * (3 - 2 * u); o = 0
    for c in range(8):
        d = [(c >> k) & 1 for k in range(3)]; w = 1
        for k in range(3):
            w = w * (u[k] if d[k] else 1 - u[k])
        o = o + w * hash3([i[k] + d[k] for k in range(3)], s)
    return o


def fbm(p, f, s=0, n=3):
    return sum(noise(p, f * 2.1 ** k, s + k * 7) * .5 ** k for k in range(n)) / sum(.5 ** k for k in range(n))


# ------------------------------------------------------------------ the model as a map
blob = open(MODEL, 'rb').read(); jn = struct.unpack_from('<I', blob, 12)[0]; J = json.loads(blob[20:20 + jn]); B = blob[28 + jn:]
CT = {5120: 'i1', 5121: 'u1', 5123: '<u2', 5125: '<u4', 5126: '<f4'}; SZ = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4)


def acc(i):
    a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; c = SZ[a['type']]; d = np.dtype(CT[a['componentType']]); st = v.get('byteStride', 0) or c * d.itemsize; o = v.get('byteOffset', 0) + a.get('byteOffset', 0)
    x = np.lib.stride_tricks.as_strided(np.frombuffer(B, d, (len(B) - o) // d.itemsize, o), (a['count'], c), (st, d.itemsize)).copy(); return x.astype(np.float32) / np.iinfo(d).max if a.get('normalized') else x


tmp = tempfile.mkdtemp(); subprocess.run(['clang++', '-O2', '-std=c++20', HERE + '/uvmap.cc', '-o', tmp + '/uvmap'], check=True)
PARTS = ['core', 'head', 'arm', 'pauldron', 'leg', 'shin']; tri = dict(a=[], b=[], eyes=[])
for q in J['nodes']:
    n = q.get('name', '').removeprefix('echo_').split('_')[0]; eyes = q.get('name') == 'echo_head_glow'
    if 'mesh' not in q or n not in PARTS or q['name'].endswith('glow') and not eyes:
        continue
    for p in J['meshes'][q['mesh']]['primitives']:
        m = 'eyes' if eyes else J['materials'][p['material']]['name'][-1]; at = p['attributes']; f = acc(p['indices']).reshape(-1, 3).astype(int); st = lambda v: np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1)
        P, Q, U = st(acc(at['POSITION'])), st(acc(at['NORMAL'])), acc(at['TEXCOORD_0']); tri[m].append(np.concatenate([P[f].reshape(-1, 9), Q[f].reshape(-1, 9), U[f].reshape(-1, 6), np.full((len(f), 1), PARTS.index(n))], 1).astype('<f4'))


def atlas(k, N=N):
    t = np.concatenate(tri[k]); open(tmp + '/in', 'wb').write(struct.pack('<i', len(t)) + t.tobytes()); subprocess.run([tmp + '/uvmap', tmp + '/in', tmp + '/out', str(N)], check=True)
    return np.fromfile(tmp + '/out', '<f4').reshape(N, N, 8)


# ------------------------------------------------------------------ what happened to her
YELLOW, TEAL, RED, RUBBER = (.60, .36, .02), (.03, .26, .24), (.30, .02, .015), (.018, .017, .017)          # Volt, Brass, Ronin, floors


def paint(k):
    M = atlas(k); on = M[..., 6] != 0; p = M[on][:, :3].T; n = M[on][:, 3:6].T; n /= np.maximum(np.linalg.norm(n, axis=0), 1e-6); size = np.abs(M[on][:, 6]); part = np.round(M[on][:, 7]).astype(int)
    bc, orm, nm, wm = (load(k, q) for q in ('bc', 'orm', 'nm', 'wm')); c = lin(bc[on]).T.astype(np.float32); ao, ro, me = orm[on].T.copy(); edge, _, skin = wm[on].T; g = bc[on].T
    x, y, z = p; pink = ss(.15, .30, g[0] - g[1]) * ss(.3, .7, skin); white = ss(.55, .70, g.min(0)) * ss(.3, .7, skin); coat = ss(.3, .7, skin); h = np.zeros_like(x); r = np.random.default_rng(5 if k == 'a' else 6)
    leg, shin, arm, pau, core, head = (part == PARTS.index(q) for q in ('leg', 'shin', 'arm', 'pauldron', 'core', 'head')); foot = leg & (z < .33)
    # how much a place has to bear: toes, soles and shins most, then knees, shoulder tops, forearms, the rims of the ears
    bear = np.full_like(x, .22); bear[shin] = .55 + .40 * ss(-.3, .8, n[0][shin]); bear[foot] = .60 + .40 * ss(.10, .24, x[foot]); t = leg & (z > .33); bear[t] = .30 + .45 * np.exp(-((z[t] - .62) / .07) ** 2) + .15 * ss(.0, .7, n[0][t])
    bear[arm] = .35 + .30 * ss(1.15, .95, z[arm]); bear[pau] = .35 + .30 * ss(0, .8, n[2][pau]); bear[head] = .16 + .35 * ss(1.95, 2.25, z[head])
    f1, f2, f3, f4 = fbm(p, 9, 1), fbm(p, 34, 2), fbm(p, 120, 3), noise(p, 420, 4)

    # 1 the coat itself: candy magenta that is deeper towards its rims, polished where cloth and hands pass, dull where nobody wipes
    c *= 1 + pink * (.34 * (f1 - .5) - .22 * (1 - ao)); c[1] *= 1 - .25 * pink * (1 - f1); c *= 1 + white * (.16 * (f1 - .5)); c[2] *= 1 - .07 * white * f2
    ro += coat * (.26 * (f1 - .5) + .12 * (f2 - .5)); ro += (.05 - .08 * ss(.45, .75, f1)) * white; ro = np.where(coat > .5, np.clip(ro, .20, .75), ro)

    # 2 grease and dirt in every corner the brush does not reach; runs downwards on steep plates
    cave = np.clip(1 - ao, 0, 1); dirt = ss(.16, .62, cave + .42 * (f2 - .42)) * (.55 + .45 * f3); run = ss(.62, .85, fbm(p * np.array([[1], [1], [.07]]), 95, 9)) * ss(.45, .1, np.abs(n[2])) * coat * (.25 + .5 * f1)
    grease = np.maximum(dirt * .88, run * .34); c = c * (1 - grease) + np.array([[.026], [.020], [.016]]) * grease; ro = ro * (1 - .7 * grease) + (.46 + .25 * f2) * .7 * grease

    # 3 scrapes: seeds where she bears most, along the way of a kick
    line, wide = np.zeros_like(x), np.zeros_like(x); mark = np.zeros((4, len(x)), np.float32); w = bear ** 2.2 * coat * size ** 2 * (np.abs(M[on][:, 6]) == M[on][:, 6]); w /= w.sum()

    def stroke(o, d, long, thick, soft=0.):
        near = np.flatnonzero((np.abs(x - o[0]) < long) & (np.abs(y - o[1]) < long) & (np.abs(z - o[2]) < long) & (n.T @ m_ > .55)); q = p[:, near] - o[:, None]; a = d @ q; side = q - d[:, None] * a; e = np.linalg.norm(side - m_[:, None] * (m_ @ side) * .8, axis=0)
        u = np.clip(np.abs(a) / (long / 2), 0, 1); b = thick * (1 - u ** 3) + 1e-6; return near, ss(1.25, .6, e / np.maximum(b, size[near] * .55)) * (u < 1), a, side
    for i in range(190 if k == 'b' else 80):
        s = r.choice(len(x), p=w); o, m_ = p[:, s], n[:, s]; d = np.array([r.normal(.2, .5), r.normal(0, .35), r.normal(1, .35)]) if not foot[s] else np.array([1, r.normal(0, .5), r.normal(.2, .3)]); d -= m_ * (m_ @ d); d /= np.linalg.norm(d)
        long = float(np.clip(r.lognormal(-3.55, .6), .012, .15)); deep = r.random() < .30; near, v, _, _ = stroke(o, d, long, r.uniform(.0009, .0017) if deep else r.uniform(.0004, .0008)); v = v * (.55 + .6 * f4[near]) * (1. if deep else .62); (line if not deep else wide)[near] = np.maximum((line if not deep else wide)[near], v)
    # 4 what others left on her: broad brushes of parallel hairs
    for i in range(40 if k == 'b' else 12):
        s = r.choice(len(x), p=w); o, m_ = p[:, s], n[:, s]; d = np.array([1., r.normal(0, .5), r.normal(.6, .5)]); d -= m_ * (m_ @ d); d /= np.linalg.norm(d); col = [YELLOW, RUBBER, RUBBER, TEAL, RED, RUBBER, YELLOW, RUBBER][i % 8]
        if pink[s] > .5 and col is RED: col = YELLOW
        near, v, a, side = stroke(o, d, r.uniform(.03, .085), r.uniform(.004, .010)); hair = noise(np.stack([a * 12, np.cross(d, m_) @ side * 900, a * 0]), 1, i); v = v * ss(.42, .70, hair + .25 * (f3[near] - .5)) * r.uniform(.55, .9)
        c[:, near] = c[:, near] * (1 - v * .85) + np.array(col)[:, None] * v * .85; ro[near] = ro[near] * (1 - v) + .55 * v

    # 5 chips: rims first, then stone chips on what bears most. Dark primer round bare metal; white polymer shows its grey core
    order = edge * .72 + .55 * (f3 - .5) + .30 * (f2 - .5) + .10 * (f4 - .5) + .26 * bear; prime = ss(.700, .735, order) * coat; bare = ss(.765, .800, order) * coat
    peck = noise(p, 250, 12) * .45 + noise(p, 80, 13) * .35 + .34 * ss(.42, .72, fbm(p, 15, 14, 2)) + .16 * bear + .10 * (f3 - .5); spot = ss(.895, .930, peck) * coat; prime = np.maximum(prime, spot * .9); bare = np.maximum(bare, ss(.945, .975, peck) * coat)      # in clusters: one kick, one place
    prime = np.maximum(prime, np.maximum(wide, line * .55)); bare = np.maximum(bare, ss(.45, .9, wide) * .9)
    under = np.where(white > .5, .135, .040) * np.array([[1.], [.80], [.92]]); c = c * (1 - prime) + under * prime; ro = ro * (1 - prime) + .62 * prime
    metal = np.where(white > .5, .35, 1.) * bare; steel = (.44 + .22 * f3) * np.array([[1.], [.97], [.94]]); steel = np.where(white > .5, steel * .62, steel); c = c * (1 - bare) + steel * bare; ro = ro * (1 - bare) + (.30 + .16 * f4) * bare; me = np.maximum(me, metal)
    h -= .00030 * np.maximum(ss(.67, .72, order) * coat, spot) + .00022 * np.maximum(wide, .5 * line)

    # 6 her past in a test lab: a quartered target and her tally on the outside of the thigh, screws on the breastplates
    def spot_at(o, d):
        o, d = np.array(o, float), np.array(d, float); d /= np.linalg.norm(d); q = p - o[:, None]; far = np.linalg.norm(q - d[:, None] * (d @ q), axis=0); ok = (far < .008) & (d @ n < -.2) & (coat > .5); return np.flatnonzero(ok)[np.argmin((d @ q)[ok])] if ok.any() else None

    def texel(u, v):      # a free place on a plate, read off the picture
        i = np.full((N, N), -1); i[on] = np.arange(len(x)); return i[v, u]

    def plane(s, rad):
        m_ = n[:, s]; up = np.array([0, 0, 1.]) - m_ * m_[2]; up /= np.linalg.norm(up); ri = np.cross(up, m_); near = np.flatnonzero((np.abs(p - p[:, s:s + 1]).max(0) < rad) & (n.T @ m_ > .4)); q = p[:, near] - p[:, s:s + 1]; return near, ri @ q, up @ q
    if k == 'b':
        s = texel(880, 1800); print('target', np.round(p[:, s], 3), np.round(n[:, s], 2))
        if s is not None:
            near, a, b = plane(s, .05); d = np.hypot(a, b); keep = (1 - .85 * prime[near]) * (1 - .6 * grease[near]) * ss(.30, .42, f3[near] + .25 * f2[near]); disc = ss(.0262, .0252, d) * keep; dark = ((a > 0) == (b > 0)) | (d > .0232); e = ss(.0, .0009, np.minimum(np.abs(a), np.abs(b))); col = np.where(dark, .016, .52)
            c[:, near] = c[:, near] * (1 - disc) + col * disc; ro[near] = ro[near] * (1 - disc) + .5 * disc
        s = texel(965, 1890); print('tally', np.round(p[:, s], 3))
        if s is not None:
            near, a, b = plane(s, .07); v = np.zeros_like(a)
            for q in range(3):
                x0 = -.040 + q * .030
                for j in range(4):
                    v = np.maximum(v, ss(.0011, .0006, np.abs(a - x0 - j * .0055 - .06 * b * ((j % 2) - .5))) * (np.abs(b) < .009))
                if q < 2:
                    v = np.maximum(v, ss(.0011, .0006, np.abs(b - (a - x0 - .008) * .55) * .88) * (np.abs(a - x0 - .008) < .013))
            v *= ss(.2, .45, f4[near] + .3); c[:, near] = c[:, near] * (1 - v) + .50 * v; ro[near] = ro[near] * (1 - v) + .6 * v
    else:
        for o, d in [((.5, s_ * .030, 1.548), (-1, 0, 0)) for s_ in (1, -1)] + [((.5, 0, 1.405), (-1, 0, .1)), ((.02, .5, 1.945), (0, -1, -.35)), ((-.05, .5, 1.92), (0, -1, -.35))]:
            s = spot_at(o, d)
            if s is None:
                print('no plate', o); continue
            near, a, b = plane(s, .02); d_ = np.hypot(a, b); head_ = ss(.0062, .0056, d_); gap = ss(.0078, .0070, d_) * (1 - head_); hexa = ss(.0031, .0027, np.maximum(np.abs(a), np.abs(a * .5 + b * .866)).clip(np.abs(a * .5 - b * .866))); stain = ss(.022, .007, np.hypot(a, np.where(b < 0, b * .45, b))) * .45 * f2[near]
            c[:, near] = (c[:, near] * (1 - stain) + .03 * stain) * (1 - np.maximum(head_, gap)) + (.38 * head_ + .010 * gap) * (1 - .93 * hexa * head_); me[near] = np.maximum(me[near] * (1 - gap), head_ * (1 - hexa)); ro[near] = ro[near] * (1 - head_) + .34 * head_; h[near] += .0009 * ss(.0064, .0044, d_) - .0009 * gap - .0013 * hexa * head_

    # 7 dust and dried mud from the floor up, none on the chrome that rubs itself clean
    dust = np.exp(-np.maximum(z - .02, 0) / .13) * ss(.30, .72, f1 * .5 + f2 * .5) * .55 + .10 * ss(.3, .9, n[2]) * ss(.45, .75, f2); dust *= .5 + .5 * f3; c = c * (1 - dust) + np.array([[.105], [.088], [.072]]) * dust; ro = ro * (1 - dust) + .80 * dust; me = me * (1 - .8 * dust)

    # the depth of chips, grooves and screws goes into the normal map: slope in texels of this place
    H = np.zeros((N, N), np.float32); H[on] = h / np.maximum(size, 1e-5); I = (~on).astype(bool); dx = nd.sobel(H, 1) / 8; dy = nd.sobel(H, 0) / 8; solid = nd.binary_erosion(on, iterations=2); dx, dy = np.where(solid, dx, 0), np.where(solid, dy, 0)
    v = nm * 2 - 1; s_ = np.stack([-v[..., 0] / np.maximum(v[..., 2], .2) + dx, -v[..., 1] / np.maximum(v[..., 2], .2) - dy], -1); s_ = np.clip(s_, -2.5, 2.5); v2 = np.dstack([-s_[..., 0], -s_[..., 1], np.ones((N, N))]); v2 /= np.linalg.norm(v2, axis=-1, keepdims=True); hit = (np.abs(dx) + np.abs(dy) > 1e-4)[..., None]; nm = np.where(hit, v2 * .5 + .5, nm)
    keep = M[..., 6] != 0; bc[keep] = srgb(np.clip(c, 0, 1)).T; orm[keep] = np.clip(np.stack([ao, ro, me], 1), 0, 1); print(k, 'bare metal %.1f %% of the coat, primer %.1f, dirt %.1f' % tuple(100 * float((q * coat).sum() / coat.sum()) for q in (bare, prime, grease)))
    return dict(bc=bc, orm=orm, nm=nm)


def eyes():
    """The menus have no shader for her eyes (engine/shaders/mesh.wgsl, echoEye): iris, rim and pupil of the resting look are painted here."""
    im = Image.open(f'{RAW or T}/echo_em.png'); assert 'worn' not in im.info; em = np.asarray(im.convert('RGB'), np.float32) / 255; h, w, _ = em.shape; M = atlas('eyes', w)
    big = np.asarray(im.convert('RGB').resize((w, w)), np.float32) / 255; on = (M[..., 6] != 0) & (M[..., 2] > 1.70) & (M[..., 2] < 1.80); y, z = M[on][:, 1], M[on][:, 2]; s = np.where(y > 0, 1, -1)
    q = np.stack([(np.abs(y) - .0365) / .0205, (z - 1.751) / .0262]); r_ = (np.abs(q) ** 2.7).sum(0) ** (1 / 2.7); pr = np.hypot(q[0], q[1] * 1.12); iris = ss(.40, .50, pr) * (.30 + .40 * ss(1.15, .45, pr)); rim = ss(.72, .90, r_) * ss(1.02, .94, r_); spark = ss(.20, .11, np.hypot(-s * q[0] + .16, q[1] - .20))
    c = big[on] * 0 + np.outer(iris, (.03, .22, .60)) + np.outer(rim, (.05, .30, .60)) + np.outer(spark, (.75, .95, 1.)); lum = nd.zoom(em.max(-1), (w / h, 1), order=1); led = np.clip(lum / np.maximum(nd.maximum_filter(lum, (72, 36)), .05), 0, 1)[on][:, None]; c *= .30 + .85 * ss(.45, .95, led); big[on] = srgb(np.clip(c, 0, 1)); return big, (w, h)


out = {}
for k in 'ab':
    for n, a in paint(k).items():
        i = PngImagePlugin.PngInfo(); i.add_text('worn', '1'); f = f'{T}/echo_{k}_{n}.png'; Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(f, pnginfo=i, compress_level=6); out[f'echo_{k}_{n}'] = open(f, 'rb').read()
a, z = eyes(); i = PngImagePlugin.PngInfo(); i.add_text('worn', '1'); f = f'{T}/echo_em.png'; Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).resize(z, Image.LANCZOS).save(f, pnginfo=i); out['echo_em'] = open(f, 'rb').read()
swap = {i['bufferView']: out[i['name']] for i in J['images'] if i.get('name') in out}; new, at = [], 0
for i, v in enumerate(J['bufferViews']):
    d = swap.get(i) or B[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']]; v['byteOffset'], v['byteLength'] = at, len(d); d += b'\0' * (-len(d) % 4); new.append(d); at += len(d)
J['buffers'] = [dict(byteLength=at)]; js = json.dumps(J, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
with open(X + '/echo.glb', 'wb') as f:
    f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + at) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', at, b'BIN\0')); f.writelines(new)
print('echo.glb', 28 + len(js) + at, 'bytes,', len(swap), 'pictures')
