"""Small plain GLB for a web viewer: shown modules only, 8 bit normals, JPEG maps, a few clips.

    python viewer.py export/viper.glb export/viper_clips.glb OUT.glb [clip,clip] [texture size]"""
import io
import json
import os
import struct
import sys
import numpy as np
from PIL import Image

T = {5120: 'i1', 5121: 'u1', 5123: '<u2', 5125: '<u4', 5126: '<f4'}
K = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}


def read(p):
    b = open(p, 'rb').read()
    n = struct.unpack('<I', b[12:16])[0]
    return json.loads(b[20:20 + n]), b[28 + n:]


def acc(j, b, i):
    a = j['accessors'][i]
    v = j['bufferViews'][a['bufferView']]
    return np.frombuffer(b, T[a['componentType']], a['count'] * K[a['type']], v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, K[a['type']])


def driven(clips, names, rest):
    """Pistons, kneecaps and twist bones: the engine solves them live, a plain viewer needs keys."""
    sys.argv = sys.argv[:1]
    sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dry')]
    import dry
    import moves
    from mathutils import Quaternion
    arm = dry.Arm(dry.skeleton())
    C = moves.Clips(clips, arm)
    P = arm.pose.bones
    out = {}
    for name in names:
        c = C.get(name)
        B = [b for b in P if b.name.startswith('act_') or 'twist' in b.name or b.name.startswith('kneecap')]
        out[name] = {b.name: [] for b in B}
        for f in range(len(c['@hips'])):
            C.pose(c, f)
            moves.driven(arm)
            for b in B:
                q = b.parent
                m = (q.matrix @ (q.bone.matrix_local.inverted() @ b.bone.matrix_local)).inverted() @ b.matrix
                r = rest[b.name]
                v = Quaternion((r[3], r[0], r[1], r[2])) @ m.to_quaternion()
                v = np.array([v.x, v.y, v.z, v.w])
                if out[name][b.name] and out[name][b.name][-1] @ v < 0:
                    v = -v
                out[name][b.name].append(v)
    return out


def main(src, clips, out, names, size):
    j, b = read(src)
    c, cb = read(clips)
    bins, views, accs, n = [], [], [], [0]

    def view(raw, **k):
        raw += b'\0' * (-len(raw) % 4)
        views.append(dict(buffer=0, byteOffset=n[0], byteLength=len(raw), **k))
        bins.append(raw)
        n[0] += len(raw)
        return len(views) - 1

    def put(x, typ, ct, norm=False, mm=False, **k):
        x = np.ascontiguousarray(x.astype(T[ct]))
        a = dict(bufferView=view(x.tobytes(), **k), componentType=ct, count=len(x), type=typ)
        if norm:
            a['normalized'] = True
        if mm:
            a['min'], a['max'] = x.reshape(len(x), -1).min(0).tolist(), x.reshape(len(x), -1).max(0).tolist()
        accs.append(a)
        return len(accs) - 1
    s8 = lambda x: np.round(np.clip(x, -1, 1) * 127)
    keep, meshes = {}, []
    for i, nd in enumerate(j['nodes']):
        if 'mesh' not in nd:
            continue
        k = nd.get('extras', {}).get('kb_module') or nd['name']
        if k.startswith(('wound', 'cap', 'decal_flip')):
            keep[i] = None
            continue
        pr = []
        for p in j['meshes'][nd['mesh']]['primitives']:
            A = p['attributes']
            w = acc(j, b, A['WEIGHTS_0'])
            w = w / (1 if w.dtype.kind == 'f' else np.iinfo(w.dtype).max)
            q = np.round(w * 255)
            q[np.arange(len(q)), q.argmax(1)] += 255 - q.sum(1)
            N = np.c_[s8(acc(j, b, A['NORMAL'])), np.zeros(len(w))]
            d = dict(POSITION=put(acc(j, b, A['POSITION']), 'VEC3', 5126, mm=True, target=34962), NORMAL=put(N, 'VEC3', 5120, True, byteStride=4, target=34962),
                     JOINTS_0=put(acc(j, b, A['JOINTS_0']), 'VEC4', 5121, target=34962), WEIGHTS_0=put(q, 'VEC4', 5121, True, target=34962))
            if 'TEXCOORD_0' in A:
                uv = acc(j, b, A['TEXCOORD_0'])
                d['TEXCOORD_0'] = put(np.round(np.clip(uv, 0, 1) * 65535), 'VEC2', 5123, True, target=34962)
            if 'TANGENT' in A:
                g_ = acc(j, b, A['TANGENT']).copy()
                g_[np.linalg.norm(g_[:, :3], axis=1) < .5, :3] = 1, 0, 0          # a few collapsed corners have none
                d['TANGENT'] = put(s8(g_), 'VEC4', 5120, True, target=34962)
            ix = acc(j, b, p['indices'])
            pr.append(dict(attributes=d, indices=put(ix, 'SCALAR', 5123 if ix.max() < 65535 else 5125, target=34963), material=p['material']))
        keep[i] = len(meshes)
        meshes.append(dict(name=nd['name'], primitives=pr))
    images = []
    for im in j.get('images', []):
        v = j['bufferViews'][im['bufferView']]
        p = Image.open(io.BytesIO(b[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']])).convert('RGB')
        if max(p.size) > size:
            p = p.resize((size, size * p.size[1] // p.size[0]), Image.LANCZOS)
        f = io.BytesIO()
        p.save(f, 'JPEG', quality=80, subsampling=0)
        images.append(dict(name=im.get('name', ''), mimeType='image/jpeg', bufferView=view(f.getvalue())))
    nodes = []
    for i, nd in enumerate(j['nodes']):
        nd = {k: v for k, v in nd.items() if k != 'extras'}
        if i in keep:
            if keep[i] is None:
                nd.pop('mesh'), nd.pop('skin', None)
            else:
                nd['mesh'] = keep[i]
        nodes.append(nd)
    skins = [dict(s, inverseBindMatrices=put(acc(j, b, s['inverseBindMatrices']), 'MAT4', 5126)) for s in j['skins']]
    idx = {nd.get('name'): i for i, nd in enumerate(nodes)}
    an = []
    extra = driven(clips, names, {nd['name']: nd.get('rotation', (0, 0, 0, 1)) for nd in nodes if 'name' in nd})
    for name in names:
        a = next(x for x in c['animations'] if x['name'] == name)
        ch, sm, tm = [], [], {}
        for q in a['channels']:
            nn = c['nodes'][q['target']['node']]['name']
            if nn not in idx:
                continue
            s = a['samplers'][q['sampler']]
            if s['input'] not in tm:
                tm[s['input']] = put(acc(c, cb, s['input']) * 2, 'SCALAR', 5126, mm=True)          # the game plays 30 of these frames a second
            v = acc(c, cb, s['output'])
            sm.append(dict(input=tm[s['input']], output=put(np.round(v * 32767), 'VEC4', 5122, True) if q['target']['path'] == 'rotation' and 5122 in T else put(v, 'VEC4' if v.shape[1] == 4 else 'VEC3', 5126), interpolation='LINEAR'))
            ch.append(dict(sampler=len(sm) - 1, target=dict(node=idx[nn], path=q['target']['path'])))
        t0 = tm[a['samplers'][a['channels'][0]['sampler']]['input']]
        for nn, v in extra[name].items():
            sm.append(dict(input=t0, output=put(np.array(v), 'VEC4', 5126), interpolation='LINEAR'))
            ch.append(dict(sampler=len(sm) - 1, target=dict(node=idx[nn], path='rotation')))
        an.append(dict(name=name, channels=ch, samplers=sm))
    data = b''.join(bins)
    mats = [{k: v for k, v in m.items() if k != 'extras'} for m in j['materials']]
    g = dict(asset=dict(version='2.0', generator='knockbots viper viewer.py'), extensionsUsed=sorted(set(j.get('extensionsUsed', [])) | {'KHR_mesh_quantization'}), extensionsRequired=['KHR_mesh_quantization'],
             scene=0, scenes=j['scenes'], nodes=nodes, meshes=meshes, skins=skins, materials=mats, textures=j.get('textures', []), samplers=j.get('samplers', []), images=images, animations=an, accessors=accs, bufferViews=views, buffers=[dict(byteLength=len(data))])
    js = json.dumps(g, separators=(',', ':')).encode()
    js += b' ' * (-len(js) % 4)
    with open(out, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(data)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(data), b'BIN\0') + data)
    print(out, round((28 + len(js) + len(data)) / 1e6, 2), 'MB', [a['name'] for a in an])


if __name__ == '__main__':
    a = sys.argv[1:]
    main(a[0], a[1], a[2], (a[3] if len(a) > 3 else 'idle,walk_f,walk_b,jab_R,backfist_L,roundhouse,sig_sidewinder').split(','), int(a[4]) if len(a) > 4 else 1536)
