"""Does every moving part hang on its hinge? A part that turns about a point away from itself or from its
carrier flies off when it moves, and no penetration check sees that.

    python3 attached.py anubis.glb        distance pivot to own surface and to the carrier's surface, mm"""
import json
import struct
import sys
import numpy as np

r = open(sys.argv[1], 'rb').read()
n = struct.unpack('<I', r[12:16])[0]
j, blob = json.loads(r[20:20 + n]), r[28 + n:]
T = {5121: 'u1', 5123: '<u2', 5125: '<u4', 5126: '<f4'}


def acc(i):
    a = j['accessors'][i]
    v = j['bufferViews'][a['bufferView']]
    k = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}[a['type']]
    d = np.dtype(T[a['componentType']])
    o = v.get('byteOffset', 0) + a.get('byteOffset', 0)
    st = v.get('byteStride', 0) or d.itemsize * k
    return np.ndarray((a['count'], k), d, blob, o, (st, d.itemsize))


names = [j['nodes'][i]['name'] for i in j['skins'][0]['joints']]
ib = acc(j['skins'][0]['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
piv = {n: np.linalg.inv(m.astype(float))[:3, 3] for n, m in zip(names, ib)}
par = {j['nodes'][c]['name']: x['name'] for x in j['nodes'] for c in x.get('children', [])}
tri = {}
for nd in j['nodes']:
    if 'mesh' not in nd or nd['name'].startswith(('wound', 'cap')):
        continue
    for p in j['meshes'][nd['mesh']]['primitives']:
        a = p['attributes']
        P, J, W = acc(a['POSITION']).astype(float), acc(a['JOINTS_0']), acc(a['WEIGHTS_0'])
        m = J[np.arange(len(J)), W.argmax(1)]
        F = acc(p['indices']).reshape(-1, 3)
        for b in np.unique(m):
            tri.setdefault(names[b], []).append(P[F[(m[F] == b).all(1)]])


def dist(p, t):
    """point to triangles, by dense sampling: good to about a tenth of an edge"""
    g = [(a / 8, b / 8) for a in range(9) for b in range(9 - a)]
    q = np.concatenate([t[:, 0] + (t[:, 1] - t[:, 0]) * u + (t[:, 2] - t[:, 0]) * v for u, v in g])
    return np.linalg.norm(q - p, axis=1).min() * 1000


bad = 0
for b in names:
    if b not in tri or b not in par:
        continue
    c = par[b]
    while c not in tri and c in par:
        c = par[c]
    if c not in tri:
        continue
    d = [dist(piv[b], np.concatenate(tri[k])) for k in (b, c)]
    # judged: hinged parts. The ring is a rotor about an empty centre; spine, neck and brace turn inside hollow bodies.
    off = b.startswith(('x_tasset', 'x_sode', 'x_fang', 'x_brace')) and max(d) > 30
    bad += off
    print(f'{b:18s} own {d[0]:6.1f}   {c:14s} {d[1]:6.1f}{"   <<" if off else ""}')
print('hinged parts away from their hinge:', bad)
