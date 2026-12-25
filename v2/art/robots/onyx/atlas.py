"""What every texel of an exported robot belongs to, read back from the GLB. System python with numpy, Pillow and scipy.

    A = Atlas('titan', EXPORT)          reads titan.glb and textures/, rasterises both atlases (about 40 s)
    q = A['a']                          pos, nrm (rest space, glTF axes: Y up, +X front), part, ok; P: one row per part
    q.rim, q.crease                     metres to the next convex and the next concave edge of the same part
Used by values.py. Parts are the connected pieces of the mesh; mirrored limbs share their texels."""
import json
import os
import struct
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

TYPES = {5120: 'i1', 5121: 'u1', 5122: 'i2', 5123: 'u2', 5125: 'u4', 5126: 'f4'}


def lin(a):
    return np.where(a <= .04045, a / 12.92, ((np.maximum(a, 0) + .055) / 1.055) ** 2.4)


def srgb(a):
    return np.where(a <= .0031308, a * 12.92, 1.055 * np.maximum(a, 1e-8) ** (1 / 2.4) - .055)


def step(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    t = np.asarray(t)
    return a + (b - a) * (t[..., None] if np.ndim(b) > 0 and np.ndim(t) == np.ndim(a) - 1 else t)


def noise(p, f, seed=0, octaves=1, gain=.5):
    """Value noise on points, 0..1, mean about .5."""
    out, amp, tot = 0, 1., 0.
    for o in range(octaves):
        q = p * f * 2.03 ** o + 17.3 * (seed + 5 * o)
        i = np.floor(q).astype(np.int64)
        w = q - i
        w = w * w * w * (w * (w * 6 - 15) + 10)
        v = 0
        for c in range(8):
            d = np.array([c & 1, c >> 1 & 1, c >> 2])
            k = i + d
            h = (k[..., 0] * 374761393 + k[..., 1] * 668265263 + k[..., 2] * 1274126177 + seed * 9176531) & 0xffffffff
            h = ((h ^ (h >> 13)) * 1103515245) & 0xffffffff
            h = ((h ^ (h >> 16)) & 0xffff) / 65535.
            v = v + h * np.prod(np.where(d, w, 1 - w), -1)
        out, tot, amp = out + amp * v, tot + amp, amp * gain
    return np.clip(.5 + (out / tot - .5) * (1.0 if octaves == 1 else 1.35), 0, 1)


def fill(a, ok):
    """Gutters take the colour of the islands next to them, smooth further out."""
    lv = [(a * ok[..., None], ok.astype('f4'))]
    f = lambda x: x[0::2, 0::2] + x[1::2, 0::2] + x[0::2, 1::2] + x[1::2, 1::2]
    while min(lv[-1][1].shape) > 1:
        c, w = f(lv[-1][0]), f(lv[-1][1])
        k = np.minimum(w, 1)
        lv.append((c / np.maximum(w, 1e-6)[..., None] * k[..., None], k))
    c = lv[-1][0]
    for q, w in lv[-2::-1]:
        c = np.repeat(np.repeat(c, 2, 0), 2, 1)
        c = q + (c + np.roll(c, 1, 0) + np.roll(c, 1, 1) + np.roll(c, (1, 1), (0, 1))) / 4 * (1 - w[..., None])
    return c


class Q:
    pass


class Atlas:
    def __init__(self, name, export, n=2048):
        self.name, self.dir = name, export
        raw = open(f'{export}/{name}.glb', 'rb').read()
        k = struct.unpack('<I', raw[12:16])[0]
        j, blob = json.loads(raw[20:20 + k]), raw[28 + k:]

        def acc(i):
            a = j['accessors'][i]
            v = j['bufferViews'][a['bufferView']]
            t, c = np.dtype(TYPES[a['componentType']]), dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4)[a['type']]
            o, s = v.get('byteOffset', 0) + a.get('byteOffset', 0), v.get('byteStride') or t.itemsize * c
            return np.lib.stride_tricks.as_strided(np.frombuffer(blob, t, offset=o, count=(s * (a['count'] - 1)) // t.itemsize + c), (a['count'], c), (s, t.itemsize)).copy()
        bones = [j['nodes'][i]['name'] for i in j['skins'][0]['joints']]
        G = [p['attributes']['POSITION'] for m in j['meshes'] for p in m['primitives'] if j['materials'][p['material']]['name'] == f'{name}_light']
        self.lights = np.concatenate([acc(g) for g in G]) if G else np.zeros((0, 3), 'f4')      # vertices of everything that glows
        self.set = {t: self._read(t, j, acc, bones, n) for t in 'ab'}

    def __getitem__(self, t):
        return self.set[t]

    def _read(self, t, j, acc, bones, n):
        q = Q()
        q.pos, q.nrm, q.part = np.zeros((n, n, 3), 'f4'), np.zeros((n, n, 3), 'f4'), np.full((n, n), -1, 'i4')
        q.P, soup = [], {}
        for m in j['meshes']:
            for p in m['primitives']:
                if j['materials'][p['material']]['name'] != f'{self.name}_{t}' or m['name'].endswith('_R') and 'pauldron' not in m['name']:
                    continue
                A = p['attributes']
                P, N, U, B, W = (acc(A[k]) for k in ('POSITION', 'NORMAL', 'TEXCOORD_0', 'JOINTS_0', 'WEIGHTS_0'))
                I = acc(p['indices']).reshape(-1, 3).astype(np.int64)
                _, w = np.unique((P * 1e5).round().astype(np.int64), axis=0, return_inverse=True)
                w = w.ravel()
                e = np.concatenate([w[I[:, [0, 1]]], w[I[:, [1, 2]]]])
                _, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (w.max() + 1,) * 2))
                lab, bone = lab[w], B[np.arange(len(B)), W.argmax(1)]
                fl = lab[I[:, 0]]
                for l in np.unique(fl):
                    T = I[fl == l]
                    v = np.unique(T)
                    pid = len(q.P)
                    q.P.append(dict(mesh=m['name'], bone=bones[np.bincount(bone[v]).argmax()], lo=P[v].min(0), hi=P[v].max(0), tris=len(T)))
                    soup[pid] = self._edges(P, N, T, w)
                    self._raster(q, pid, P, N, U, T, n)
        q.ok = q.part >= 0
        q.rim, q.crease = np.full((n, n), .1, 'f4'), np.full((n, n), .1, 'f4')
        for pid, sets in soup.items():
            at = np.nonzero(q.part == pid)
            if not len(at[0]):
                continue
            for pts, out in zip(sets, (q.rim, q.crease)):
                if len(pts):
                    d, i = cKDTree(pts[:, :3]).query(q.pos[at], k=4, distance_upper_bound=.1)
                    own = (np.concatenate([pts[:, 3:], np.zeros((1, 3))])[i] * q.nrm[at][:, None]).sum(-1) > .25      # not the edge on the back of a thin plate
                    out[at] = np.where(own, d, .1).min(1).clip(0, .1)
        for k in ('bc', 'orm', 'wm'):
            a = np.asarray(Image.open(f'{self.dir}/textures/{self.name}_{t}_{k}.png').convert('RGB'), 'f4') / 255
            setattr(q, k, lin(a).astype('f4') if k == 'bc' else a)
        ids = np.where(q.ok, q.part, len(q.P)).ravel()
        cnt = np.maximum(np.bincount(ids, minlength=len(q.P) + 1), 1)
        mean = lambda a: (np.bincount(ids, a.ravel(), len(q.P) + 1) / cnt)[:-1]
        for r, *v in zip(q.P, cnt, mean(q.wm[..., 2]), mean(q.orm[..., 2]), mean(q.orm[..., 1]), *(mean(q.bc[..., c]) for c in range(3))):
            r.update(texels=int(v[0]), cov=v[1], metal=v[2], rough=v[3], rgb=np.array(v[4:]))
        return q

    @staticmethod
    def _edges(P, N, T, w, turn=.20):
        """Points along the convex and the concave edges of a part, every 2 mm. The shading must turn there too: slivers
        inside a flat plate have wild face normals but calm vertex normals. A bevel has a narrow strip on one side."""
        a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
        n = np.cross(b - a, c - a)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
        f = np.tile(np.arange(len(T)), 3)
        sh = N[T].sum(1)
        sh /= np.maximum(np.linalg.norm(sh, axis=1, keepdims=True), 1e-12)
        K = np.sort(w[E], 1)
        o = np.lexsort((K[:, 1], K[:, 0]))
        E, f, K = E[o], f[o], K[o]
        i = np.nonzero((K[1:] == K[:-1]).all(1))[0]
        f0, f1 = f[i], f[i + 1]
        cen = (a + b + c) / 3
        bend = np.arccos(np.clip((n[f0] * n[f1]).sum(1), -1, 1))
        long = np.linalg.norm(P[E[i, 0]] - P[E[i, 1]], axis=1)
        area = np.linalg.norm(np.cross(b - a, c - a), axis=1)
        strip = np.minimum(area[f0], area[f1]) / np.maximum(long, 1e-6)
        bend = np.where((strip < .007) | (bend > .75), bend, 0)         # a fold of a coarse curved plate is no edge
        bend = np.minimum(bend, np.arccos(np.clip((sh[f0] * sh[f1]).sum(1), -1, 1)) * 1.6)
        up = ((cen[f1] - cen[f0]) * n[f0]).sum(1) < 0
        out = []
        for s in (up, ~up):
            k = i[(bend > turn) & s]
            p0, p1 = P[E[k, 0]], P[E[k, 1]]
            m = np.maximum(np.ceil(np.linalg.norm(p1 - p0, axis=1) / .002).astype(int), 1)
            r = np.repeat(np.arange(len(k)), m)
            u = (np.arange(len(r)) - np.repeat(np.cumsum(m) - m, m) + .5) / m[r]
            g = sh[f[k]] + sh[f[k + 1]]
            g /= np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)
            out.append(np.c_[p0[r] + (p1[r] - p0[r]) * u[:, None], g[r]])
        return out

    @staticmethod
    def _raster(q, pid, P, N, U, T, n):
        for a, b, c in T:
            uv = U[[a, b, c]] * n - .5
            x0, y0 = np.maximum(np.floor(uv.min(0)).astype(int) - 1, 0)
            x1, y1 = np.minimum(np.ceil(uv.max(0)).astype(int) + 2, n)
            d = (uv[1, 0] - uv[0, 0]) * (uv[2, 1] - uv[0, 1]) - (uv[2, 0] - uv[0, 0]) * (uv[1, 1] - uv[0, 1])
            if abs(d) < 1e-9 or x1 <= x0 or y1 <= y0:
                continue
            y, x = np.mgrid[y0:y1, x0:x1]
            s = ((x - uv[0, 0]) * (uv[2, 1] - uv[0, 1]) - (uv[2, 0] - uv[0, 0]) * (y - uv[0, 1])) / d
            t = ((uv[1, 0] - uv[0, 0]) * (y - uv[0, 1]) - (x - uv[0, 0]) * (uv[1, 1] - uv[0, 1])) / d
            r = 1 - s - t
            pad = .6 / max(np.sqrt(abs(d)), .6)         # half a texel over the border
            k = (s > -pad) & (t > -pad) & (r > -pad)
            k &= (q.part[y0:y1, x0:x1] != pid) | ((s >= 0) & (t >= 0) & (r >= 0))
            if not k.any():
                continue
            W = np.stack([r[k], s[k], t[k]], 1)
            at = y[k], x[k]
            q.pos[at], q.nrm[at], q.part[at] = W @ P[[a, b, c]], W @ N[[a, b, c]], pid

    def table(self, t, key):
        """A value per part, spread over the texels."""
        q = self[t]
        return np.array([key(p) for p in q.P] + [0], 'f4')[q.part]

    def save(self, t, **maps):
        """Writes the maps. Texels no light reaches (deep in a joint, behind a plate) take the plain value of their part: that
        pays for the detail added where it is seen, so the cooked files do not grow."""
        q = self[t]
        hid = (1 - step(q.orm[..., 0], .02, .07)) * q.ok
        ids = np.where(q.ok, q.part, len(q.P))
        for k, a in maps.items():
            for c in range(3):
                if k == 'orm' and c == 0:
                    continue
                m = (np.bincount(ids.ravel(), (a[..., c] * hid).ravel(), len(q.P) + 1) / np.maximum(np.bincount(ids.ravel(), hid.ravel(), len(q.P) + 1), 1e-3))[ids]
                a[..., c] = a[..., c] + (m - a[..., c]) * hid
        for k, a in maps.items():
            a = fill(a.astype('f4'), q.ok)
            a = srgb(a) if k == 'bc' else a
            Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('u1')).save(f'{self.dir}/textures/{self.name}_{t}_{k}.png', compress_level=6)
