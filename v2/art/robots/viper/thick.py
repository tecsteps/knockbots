"""Stronger limbs: thigh, shin, upper arm and forearm swell around their bone, nothing at the joints, most in the middle.

    python3 thick.py        changes positions in export/viper.glb once (asset.extras.thick); then coat.py, kbcook, sharp.py, cook_shells.py, bodies.py

Seen from where a fight is seen her limbs were thinner than the smear of their own movement. Every part of a limb moves outward in the same proportion
(plates, rods and wounds alike), so nothing that lay apart meets, the joints and all lengths stay and no clip has to know."""
import json, os, struct, sys
import numpy as np
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'export/viper.glb')
#        bone         to the next   more in the middle
LIMB = {'thigh': ('shin', .15), 'shin': ('foot', .24), 'upperarm': ('forearm', .15), 'forearm': ('hand', .20)}
b = bytearray(open(P, 'rb').read()); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); at = 28 + n
if j['asset'].setdefault('extras', {}).get('thick'): sys.exit('thick.py has already run on this model')
T = {5121: 'u1', 5123: '<u2', 5125: '<u4', 5126: '<f4'}; C = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
def view(i):
    a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; t = np.dtype(T[a['componentType']]); c = C[a['type']]
    return np.ndarray((a['count'], c), t, b, at + v.get('byteOffset', 0) + a.get('byteOffset', 0), (v.get('byteStride') or t.itemsize * c, t.itemsize))
skin = j['skins'][0]; name = [j['nodes'][i]['name'] for i in skin['joints']]; inv = view(skin['inverseBindMatrices']).reshape(-1, 4, 4).astype(float).transpose(0, 2, 1); head = np.linalg.inv(inv)[:, :3, 3]
axis = {}
for k, (to, q) in LIMB.items():
    for s in 'LR': axis[name.index(f'{k}_{s}')] = head[name.index(f'{k}_{s}')], head[name.index(f'{to}_{s}')], q
seen, most = set(), 0
for m in j['meshes']:
    for p in m['primitives']:
        a = p['attributes']; i = a['POSITION']
        if i in seen or 'JOINTS_0' not in a: continue
        seen.add(i); X, J, W = view(i), view(a['JOINTS_0']), view(a['WEIGHTS_0']); w = W / {'<f4': 1, '|u1': 255, '<u2': 65535}[W.dtype.str]; o = X.astype(float); d = np.zeros_like(o)
        for k, (h, e, q) in axis.items():
            g = (w * (J == k)).sum(1); L = np.linalg.norm(e - h); u = (e - h) / L; t = (o - h) @ u / L; r = o - h - np.outer((o - h) @ u, u); s = np.clip(t, 0, 1); d += (g * q * np.sin(np.pi * s) ** .8)[:, None] * r
        X[:] = (o + d).astype('<f4'); most = max(most, np.linalg.norm(d, axis=1).max()); A = j['accessors'][i]; A['min'], A['max'] = [[float(v) for v in f(0)] for f in (X.min, X.max)]
j['asset']['extras']['thick'] = 1; js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4); data = bytes(b[at:])
open(P, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(data)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(data), b'BIN\0') + data); print(len(seen), 'meshes, most', round(most * 1000, 1), 'mm')
