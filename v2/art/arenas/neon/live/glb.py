"""Minimal GLB reader and writer with numpy: enough to retag and extend a baked arena without Blender."""
import json, struct
import numpy as np
T = {5120: 'i1', 5121: 'u1', 5122: '<i2', 5123: '<u2', 5125: '<u4', 5126: '<f4'}
W = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4, MAT4=16)
class Glb:
    def __init__(s, file):
        b = open(file, 'rb').read()
        n = struct.unpack('<I', b[12:16])[0]
        s.j = json.loads(b[20:20 + n]); s.bin = b[28 + n:]
        j = s.j
        s.images = [s.bin[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']] for v in (j['bufferViews'][i['bufferView']] for i in j['images'])]
        s.mats = j['materials']; s.nodes = []
        for d in j['nodes']:
            p = [dict(mat=q['material'], idx=s.acc(q['indices']).astype('u4').ravel(), **{k: s.acc(a) for k, a in q['attributes'].items()}) for q in j['meshes'][d['mesh']]['primitives']] if 'mesh' in d else []
            s.nodes.append(dict(d=d, prims=p))
    def acc(s, i):
        a = s.j['accessors'][i]; v = s.j['bufferViews'][a['bufferView']]; w = W[a['type']]; t = np.dtype(T[a['componentType']])
        st = v.get('byteStride', 0) or t.itemsize * w; o = v.get('byteOffset', 0) + a.get('byteOffset', 0)
        raw = np.frombuffer(s.bin, 'u1', count=(a['count'] - 1) * st + t.itemsize * w, offset=o)
        ix = np.arange(a['count'])[:, None] * st + np.arange(t.itemsize * w)
        x = raw[ix].copy().view(t).reshape(-1, w)
        return x.astype('f4') / {1: 255, 2: 65535}[t.itemsize] if a.get('normalized') else x
    def save(s, file):
        j = {k: v for k, v in s.j.items() if k not in ('accessors', 'bufferViews', 'meshes', 'nodes', 'images', 'buffers', 'scenes')}
        out, views, accs = bytearray(), [], []
        def view(b):
            while len(out) % 4: out.append(0)
            views.append(dict(buffer=0, byteOffset=len(out), byteLength=len(b))); out.extend(b); return len(views) - 1
        def acc(x, ty, ct, norm=False, box=False):
            a = dict(bufferView=view(x.tobytes()), componentType=ct, count=len(x), type=ty)
            if norm: a['normalized'] = True
            if box: a['min'], a['max'] = x.min(0).astype(float).tolist(), x.max(0).astype(float).tolist()
            accs.append(a); return len(accs) - 1
        j['images'] = [dict({k: v for k, v in i.items() if k != 'bufferView'}, bufferView=view(b)) for i, b in zip(s.j['images'], s.images)]
        j['meshes'], j['nodes'] = [], []
        for n in s.nodes:
            d = {k: v for k, v in n['d'].items() if k != 'mesh'}; ps = []
            for p in n['prims']:
                if not len(p['idx']): continue
                at = dict(POSITION=acc(p['POSITION'].astype('<f4'), 'VEC3', 5126, box=True), NORMAL=acc(p['NORMAL'].astype('<f4'), 'VEC3', 5126))
                for k in ('TEXCOORD_0', 'TEXCOORD_1'):
                    if k in p: at[k] = acc(p[k].astype('<f4'), 'VEC2', 5126)
                if 'life' in p: at['COLOR_0'] = acc(p['life'].astype('u1'), 'VEC4', 5121, norm=True)
                ps.append(dict(attributes=at, indices=acc(p['idx'].astype('<u4')[:, None], 'SCALAR', 5125), material=p['mat']))
            if ps:
                j['meshes'].append(dict(primitives=ps, name=d['name'])); d['mesh'] = len(j['meshes']) - 1
            elif n['prims']: continue
            j['nodes'].append(d)
        j['scenes'] = [dict(nodes=list(range(len(j['nodes']))))]; j['scene'] = 0
        j.update(accessors=accs, bufferViews=views, buffers=[dict(byteLength=len(out))])
        t = json.dumps(j, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4); out.extend(b'\0' * (-len(out) % 4))
        open(file, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(t) + len(out)) + struct.pack('<I4s', len(t), b'JSON') + t + struct.pack('<I4s', len(out), b'BIN\0') + bytes(out))
def comps(P, idx, eps=2e-3):
    """Component number per vertex: triangles that share a place belong together."""
    k = np.unique(np.round(P / eps).astype('i8'), axis=0, return_inverse=True)[1].ravel()
    t = k[idx.reshape(-1, 3)]; lab = np.arange(k.max() + 1)
    while True:
        m = lab[t].min(1); new = lab.copy()
        for c in range(3): np.minimum.at(new, t[:, c], m)
        new = new[new]
        if (new == lab).all(): break
        lab = new
    return np.unique(lab[k], return_inverse=True)[1].ravel()
