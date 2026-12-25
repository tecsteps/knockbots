"""Plate through plate and depth below the floor in every clip, on his finished mesh with hat and blade as keyed.
Only contacts that do not exist in the rest pose count. Parts the engine moves by itself (skirt, sleeve lames, scarf, rope) are left out.

    v2/tools/blender.sh v2/art/robots/ronin/clash.py ronin.glb poses.npz [step] [clip ...]"""
import ast
import json
import os
import re
import struct
import sys
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
C = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0.]])
CT = {5120: 'i1', 5121: 'u1', 5123: '<u2', 5125: '<u4', 5126: '<f4'}
K = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4, MAT4=16)


def load(path):
    raw = open(path, 'rb').read()
    n = struct.unpack('<I', raw[12:16])[0]
    j, b = json.loads(raw[20:20 + n]), raw[28 + n:]

    def acc(i):
        a = j['accessors'][i]
        v = j['bufferViews'][a['bufferView']]
        x = np.frombuffer(b, CT[a['componentType']], a['count'] * K[a['type']], v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, K[a['type']])
        return x / np.iinfo(x.dtype).max if a.get('normalized') else x
    out = []
    for q in j['nodes']:
        if 'mesh' in q and not any(k in q['name'] for k in ('_wound', '_cap_', '_decal')):
            for p in j['meshes'][q['mesh']]['primitives']:
                A = p['attributes']
                w = acc(A['WEIGHTS_0']).astype(float)
                out.append((acc(A['POSITION']) @ C.T, acc(A['JOINTS_0']).astype(int), w / w.sum(1, keepdims=True), acc(p['indices']).reshape(-1, 3).astype(int)))
    return [j['nodes'][i]['name'] for i in j['skins'][0]['joints']], out


J, parts_ = load(argv[0])
z = np.load(argv[1])
step = int(argv[2]) if len(argv) > 2 else 3
want = argv[3:]
names = list(z['names'])
FREE = ('act_', 'x_tasset', 'x_sode', 'x_scarf', 'x_rope', 'mch_')
G = {}
for V, ji, w, t in parts_:
    b = ji[np.arange(len(ji)), w.argmax(1)]
    ok = (w.max(1) > .99)[t].all(1) & (b[t] == b[t[:, :1]]).all(1)
    for i in np.unique(b[t[ok][:, 0]]):
        n = J[i]
        if not n.startswith(FREE):
            G.setdefault(n, []).append(V[t[ok & (b[t[:, 0]] == i)]])
P = {}
for n, L in G.items():
    v = np.concatenate(L)
    u, inv = np.unique(np.round(v.reshape(-1, 3), 5), axis=0, return_inverse=True)
    P[n] = (u, inv.reshape(-1, 3).tolist(), names.index(n))


def grp(n):
    s = n[-2:]
    return 'hand' + s if n.split('_')[0] in ('index', 'middle', 'ring', 'pinky', 'thumb', 'hand') else n


keys = sorted(P)
pairs = [(a, b) for i, a in enumerate(keys) for b in keys[i + 1:] if grp(a) != grp(b)]


def posed(M):
    o = {}
    for n, (v, f, i) in P.items():
        x = v @ M[i][:3, :3].T + M[i][:3, 3]
        o[n] = (x, BVHTree.FromPolygons(x.tolist(), f), x.min(0), x.max(0))
    return o


def hits(o):
    r = {}
    for a, b in pairs:
        A, B = o[a], o[b]
        if (A[2] > B[3]).any() or (B[2] > A[3]).any():
            continue
        q = A[1].overlap(B[1])
        if q:
            r[a, b] = set(q)
    return r


# ---- the left hand on the leather of the scabbard rail, measured on the finished mesh
_src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'trunk.py')).read()
_num = lambda k: np.array(ast.literal_eval(re.search(r'^' + k + r' = (.*?[\])])\s*(#.*)?$', _src, re.M).group(1)), float)
RAIL, GRIP = _num('RAIL'), _num('GRIP')
_l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(RAIL, axis=0), axis=1))]
AXIS = np.stack([np.interp(np.linspace(GRIP[0], GRIP[1], 60) * _l[-1], _l, RAIL[:, k]) for k in range(3)], 1)
_v, _f, HIPS = P['hips']
_near = np.array([np.linalg.norm(AXIS - x, axis=1).min() < .040 for x in _v])
LEATHER = BVHTree.FromPolygons(_v.tolist(), [t for t in _f if _near[t].all()])
FINGERS = {k: [n for n in P if n.startswith(k) and n.endswith('_L')] for k in ('index', 'middle', 'ring', 'pinky', 'thumb')}


def grip(M):
    """Per finger the smallest signed distance to the leather in mm: above 0 a gap, below 0 sunk in."""
    B = np.linalg.inv(M[HIPS])
    o = {}
    for k, L in FINGERS.items():
        d = []
        for n in L:
            v, _, i = P[n]
            A = B @ M[i]
            for x in v @ A[:3, :3].T + A[:3, 3]:
                p, nr, _, e = LEATHER.find_nearest(Vector(x), .06)
                if p is not None:
                    d.append(e if (Vector(x) - p).dot(nr) >= 0 or e > .012 else -e)
        o[k] = min(d) * 1000 if d else 99.
    return o


base = hits(posed(np.tile(np.eye(4), (len(names), 1, 1))))
tot, low = {}, []
for k in z.files:
    n = k[2:]
    if not k.startswith('c_') or want and n not in want or n == 'no_legs':
        continue
    M_ = z[k]
    for f in sorted({*range(0, len(M_), step), len(M_) - 1}):
        o = posed(M_[f])
        m, who = min((x[2][2], p) for p, x in o.items())
        low.append((m, n, f, who))
        for p, q in hits(o).items():
            new = q - base.get(p, set())
            if len(new) > 4:
                v = P[p[0]][1]
                x = o[p[0]][0][sorted({c for t in {a for a, _ in new} for c in v[t]})]
                tot.setdefault(p, []).append((len(new), n, f, np.round(x.mean(0), 2).tolist(), round(float(np.ptp(x, 0).max()) * 1000)))
print('left hand on the rail (held = it keeps its place on the rail; gap is above 0, sinking below):')
_h = names.index('hand_L')
_ref = np.linalg.inv(z['c_idle'][0][HIPS]) @ z['c_idle'][0][_h]
_p = P['hand_L'][0].mean(0)
worst = [-99., 99.]
for k in z.files:
    if not k.startswith('c_') or want and k[2:] not in want or k == 'c_no_legs':
        continue
    A = np.linalg.inv(z[k][:, HIPS]) @ z[k][:, _h]
    off = np.linalg.norm((A[:, :3, :3] - _ref[:3, :3]) @ _p + A[:, :3, 3] - _ref[:3, 3], axis=1) * 1000
    for tip in ('index_03_L', 'pinky_03_L', 'thumb_03_L'):
        i = names.index(tip)
        B = np.linalg.inv(z[k][:, HIPS]) @ z[k][:, i]
        R0 = np.linalg.inv(z['c_idle'][0][HIPS]) @ z['c_idle'][0][i]
        q = P[tip][0].mean(0)
        off = np.maximum(off, np.linalg.norm((B[:, :3, :3] - R0[:3, :3]) @ q + B[:, :3, 3] - R0[:3, 3], axis=1) * 1000 * (tip[:5] != 'thumb'))      # the thumb plays with the collar in the idle
    held = np.nonzero(off < .3)[0]                                            # frames in which the hand is still arriving or opening do not count
    if len(held):
        g = [grip(z[k][f]) for f in sorted({held[0], held[len(held) // 2], held[-1], held[off[held].argmax()]})]
        w = max(max(q.values()) for q in g), min(min(q.values()) for q in g)
        worst = [max(worst[0], w[0]), min(worst[1], w[1])]
        print(f'  {k[2:]:18} held {len(held):3} of {len(off):3}  gap {max(w[0], 0):4.1f}  sinking {max(-w[1], 0):4.1f} mm' + ('' if w[0] <= 5 and w[1] >= -3 else '  <-- BAD'))
print(f'  worst gap {worst[0]:.1f} mm (limit 5), worst sinking {-worst[1]:.1f} mm (limit 3)')
print('lowest points:')
seen = set()
for m, n, f, who in sorted(low):
    if n not in seen and m < -.004:
        seen.add(n)
        print(f'  {n:18} #{f:3} {who:14} {m * 1000:6.1f} mm')
for p, t in sorted(tot.items(), key=lambda x: -len(x[1])):
    by = {}
    for x in t:
        by.setdefault(x[1], []).append(x)
    m = max(t)
    print(f'{p[0]:>14} x {p[1]:<16} frames {len(t):4} worst {m[0]:4} in {m[1]}#{m[2]} ext {m[4]} mm | ' + ' '.join(f'{c}:{len(v)}@{max(v)[2]}' for c, v in sorted(by.items(), key=lambda q: -len(q[1]))[:9]))
