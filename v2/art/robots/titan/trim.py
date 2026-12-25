"""Brings the wounds under the budget: takes the smallest loose bits (nuts, wire ends) out until 1100 triangles are left.
    python3 trim.py titan.glb          changes the file in place, only the index lists of titan_wound_*"""
import json
import struct
import sys
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

p, LIMIT = sys.argv[1], 1095
raw = bytearray(open(p, 'rb').read()); n = struct.unpack('<I', raw[12:16])[0]; j = json.loads(raw[20:20 + n]); base = 28 + n
CT = {5121: 'u1', 5123: '<u2', 5125: '<u4', 5126: '<f4'}


def view(i, k):
    a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; o = base + v.get('byteOffset', 0) + a.get('byteOffset', 0)
    return np.frombuffer(raw, CT[a['componentType']], a['count'] * k, o), o, a


for q in j['nodes']:
    if 'mesh' not in q or '_wound_' not in q['name'] or q['name'].endswith('_glow'):
        continue
    prims = j['meshes'][q['mesh']]['primitives']; total = sum(j['accessors'][m['indices']]['count'] // 3 for m in prims); parts = []
    total += sum(j['accessors'][m['indices']]['count'] // 3 for g in j['nodes'] if g['name'] == q['name'] + '_glow' for m in j['meshes'][g['mesh']]['primitives'])         # both draw together
    before = total
    for k, m in enumerate(prims):
        t = view(m['indices'], 1)[0].reshape(-1, 3); P = view(m['attributes']['POSITION'], 3)[0].reshape(-1, 3)
        w = np.unique(np.round(P * 2e4).astype(int), axis=0, return_inverse=True)[1].reshape(-1); s = w[t]; N = w.max() + 1
        c = connected_components(coo_matrix((np.ones(len(s) * 2), (np.r_[s[:, 0], s[:, 1]], np.r_[s[:, 1], s[:, 2]])), (N, N)), directed=False)[1][s[:, 0]]
        parts += [(int((c == i).sum()), k, c == i) for i in np.unique(c)]
    drop = {}
    for size, k, mask in sorted(parts, key=lambda x: x[0]):
        if total <= LIMIT:
            break
        if size < 6:
            continue
        drop[k] = drop.get(k, False) | mask; total -= size
    for k, mask in drop.items():
        t, o, a = view(prims[k]['indices'], 1); t = t.reshape(-1, 3)[~mask].copy(); raw[o:o + t.nbytes] = t.tobytes(); a['count'] = int(t.size)
        a.pop('min', None), a.pop('max', None)
    print(q['name'], before, '->', total)
s = json.dumps(j, separators=(',', ':')).encode(); s += b' ' * (-len(s) % 4); body = bytes(raw[base - 8:])
open(p, 'wb').write(struct.pack('<4sII', b'glTF', 2, 20 + len(s) + len(body)) + struct.pack('<I4s', len(s), b'JSON') + s + body)
