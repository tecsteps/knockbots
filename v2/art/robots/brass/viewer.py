"""Plain GLB for a web viewer: model, 1K textures and a few clips, with the bones that the game
computes itself (rods, twists, kneecaps) and his own machinery (needles, flywheel, crosshead) baked in.

    KB_BODY=brass KB_ANIM_WORK=WORK python3 viewer.py EXPORT_DIR ANIM_DIR OUT.glb clip clip ...
ANIM_DIR: folder with solver.py and rigs/brass.json of this robot."""
import io
import json
import math
import os
import struct
import sys
import numpy as np
from PIL import Image

exp, anim, out, *names = sys.argv[1:]
sys.path[:0] = [anim, os.path.join(anim, 'tools')]
import clips
import solver as S

raw = open(f'{exp}/brass.glb', 'rb').read()
n = struct.unpack('<I', raw[12:16])[0]
j, blob = json.loads(raw[20:20 + n]), raw[28 + n:]
CT = {5120: 'i1', 5121: 'u1', 5123: '<u2', 5125: '<u4', 5126: '<f4'}
K = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}


def acc(i):
    a = j['accessors'][i]
    v = j['bufferViews'][a['bufferView']]
    return np.frombuffer(blob, CT[a['componentType']], a['count'] * K[a['type']], v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, K[a['type']])


bins, views, accs, size = [], [], [], 0


def view(b, target=None, stride=None):
    global size
    b = b + b'\0' * (-len(b) % 4)
    views.append(dict(buffer=0, byteOffset=size, byteLength=len(b), **({'target': target} if target else {}), **({'byteStride': stride} if stride else {})))
    bins.append(b)
    size += len(b)
    return len(views) - 1


def put(a, ct, typ, target=None, norm=False, box=False):
    a = np.ascontiguousarray(a)
    w = a.reshape(len(a), -1)
    pad = -w.shape[1] * a.dtype.itemsize % 4
    st = None
    if pad and target == 34962:
        w = np.concatenate([w, np.zeros((len(w), pad // a.dtype.itemsize), a.dtype)], 1)
        st = w.shape[1] * a.dtype.itemsize
    accs.append(dict(bufferView=view(w.tobytes(), target, st), componentType=ct, count=len(a), type=typ, **({'normalized': True} if norm else {}),
                     **(dict(min=a.min(0).tolist(), max=a.max(0).tolist()) if box else {})))
    return len(accs) - 1


def jpg(name, s, q):
    b = io.BytesIO()
    Image.open(f'{exp}/textures/{name}.png').convert('RGB').resize((s, s), Image.LANCZOS).save(b, 'JPEG', quality=q, subsampling=0 if name.endswith('nm') else 2)
    return dict(bufferView=view(b.getvalue()), mimeType='image/jpeg', name=name)


tex, images = {}, []
for t, s, q in (('a_bc', 1536, 84), ('a_nm', 1536, 84), ('a_orm', 1024, 80), ('b_bc', 1536, 84), ('b_nm', 1536, 84), ('b_orm', 1024, 80), ('em', 1024, 88)):
    if os.path.exists(f'{exp}/textures/brass_{t}.png'):
        tex[t] = len(images)
        images.append(jpg('brass_' + t, s, q))
mats = []
for m in j['materials']:
    k = m['name'].split('brass_')[-1]
    d = dict(name=m['name'])
    if k in ('a', 'b') and k + '_bc' in tex:
        d.update(pbrMetallicRoughness=dict(baseColorTexture=dict(index=tex[k + '_bc']), metallicRoughnessTexture=dict(index=tex[k + '_orm'])), normalTexture=dict(index=tex[k + '_nm']), occlusionTexture=dict(index=tex[k + '_orm']))
    elif 'glass' in k:
        d.update(pbrMetallicRoughness=dict(baseColorFactor=[1, 1, 1, .08], metallicFactor=0, roughnessFactor=.05), alphaMode='BLEND')
    elif 'emissiveFactor' in m or 'light' in k or 'hot' in k:
        d.update(pbrMetallicRoughness=dict(baseColorFactor=[.01, .01, .01, 1], metallicFactor=0, roughnessFactor=.4), emissiveFactor=[1, 1, 1], extensions=dict(KHR_materials_emissive_strength=dict(emissiveStrength=3.0)), **(dict(emissiveTexture=dict(index=tex['em'])) if 'em' in tex else {}))
    else:
        d.update({q: m[q] for q in ('pbrMetallicRoughness', 'doubleSided') if q in m and 'Texture' not in json.dumps(m[q])})
    mats.append(d)
nodes, meshes = [], []
for q in j['nodes']:
    q = {k: v for k, v in q.items() if k != 'extras'}
    if 'mesh' in q:
        o = j['meshes'][q['mesh']]
        if any(k in q['name'] for k in ('_wound', '_cap_', '_decal_flip')):
            q.pop('mesh'), q.pop('skin', None)
        else:
            P = []
            for p in o['primitives']:
                A = p['attributes']
                nm = np.clip(np.round(acc(A['NORMAL']) * 127), -127, 127).astype('i1')
                w = acc(A['WEIGHTS_0']).astype(float)
                w = w / w.sum(1, keepdims=True)
                w8 = np.round(w * 255).astype(int)
                w8[np.arange(len(w8)), w8.argmax(1)] += 255 - w8.sum(1)
                at = dict(POSITION=put(acc(A['POSITION']), 5126, 'VEC3', 34962, box=True), NORMAL=put(nm, 5120, 'VEC3', 34962, True), JOINTS_0=put(acc(A['JOINTS_0']).astype('u1'), 5121, 'VEC4', 34962), WEIGHTS_0=put(w8.astype('u1'), 5121, 'VEC4', 34962, True))
                if 'TEXCOORD_0' in A:
                    at['TEXCOORD_0'] = put(np.round(np.clip(acc(A['TEXCOORD_0']), 0, 1) * 65535).astype('<u2'), 5123, 'VEC2', 34962, True)
                i = acc(p['indices']).ravel()
                P.append(dict(attributes=at, indices=put(i.astype('<u2') if i.max() < 65535 else i.astype('<u4'), 5123 if i.max() < 65535 else 5125, 'SCALAR', 34963), material=p['material']))
            meshes.append(dict(name=o.get('name', q['name']), primitives=P))
            q['mesh'] = len(meshes) - 1
    nodes.append(q)
sk = [dict(joints=s['joints'], inverseBindMatrices=put(acc(s['inverseBindMatrices']), 5126, 'MAT4'), **({'skeleton': s['skeleton']} if 'skeleton' in s else {})) for s in j['skins'][:1]]
idx = {q['name']: i for i, q in enumerate(nodes)}
r = S.RIG
C = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0.]])
xyzw = lambda M: S.m2q(M)[:, [1, 2, 3, 0]]
rest = {b: np.array(nodes[idx[b]].get('rotation', [0, 0, 0, 1]), float) for b in idx}
anims = []
for name in names:
    c, s = clips.solved(name)
    G, X = S.driven(r, s['G'], s['X'] - s['root'][:, None])                    # on the spot: the page does not move him
    N = len(G)
    f = np.arange(0, N, 1 if N < 90 else 2)
    if f[-1] != N - 1:
        f = np.r_[f, N - 1]
    G, X = G[f], X[f]
    W = [C.T @ G[:, i] for i in range(len(r.names))]                            # glTF world rotation; bone axes are the same
    tm = put((f / 30).astype('<f4')[:, None], 5126, 'SCALAR', box=True)         # the game plays 30 ticks a second
    ch, sm = [], []

    def key(b, q, path='rotation'):
        if path == 'rotation':
            q = q / np.linalg.norm(q, axis=1, keepdims=True)
            for k in range(1, len(q)):
                if q[k] @ q[k - 1] < 0:
                    q[k] *= -1
            a = put(np.round(q * 32767).astype('<i2'), 5122, 'VEC4', norm=True)
        else:
            a = put(q.astype('<f4'), 5126, 'VEC3')
        sm.append(dict(input=tm, output=a, interpolation='LINEAR'))
        ch.append(dict(sampler=len(sm) - 1, target=dict(node=idx[b], path=path)))
    for i, b in enumerate(r.names):
        if r.parent[i] >= 0 and b in idx:
            key(b, xyzw(S.T(W[r.parent[i]]) @ W[i]))
    h = r.names.index('hips')
    pw = W[r.parent[h]]
    key('hips', S.mv(S.T(pw), (X[:, h] - X[:, r.parent[h]]) @ C), 'translation')

    p = f / max(N - 1, 1)
    hit = c.info.get('marks', [0])[0] if c.info.get('marks') else 0
    kick = np.exp(-np.maximum(f - hit, 0) / 9.0) * (f >= hit) if hit else np.zeros(len(f))
    if 'x_flywheel' in idx:                                                      # what the clip keys (anim.patch: brass.py), and the ram that only the game can slide
        import brass
        R_ = {b: S.q2m(rest[b][None][:, [3, 0, 1, 2]])[0] for b in rest if b.startswith('x_')}
        g_ = brass.gears(c, s)
        for b in [k for k in g_ if not k.endswith('.x') and k in idx]:
            M = np.repeat(R_[b][None], len(f), 0)
            for k in (b, b + '.x'):
                if k in g_:
                    M = M @ S.rot(np.repeat(np.array(g_[k][0], float)[None], len(f), 0), g_[k][1][f])
            key(b, S.m2q(M)[:, [1, 2, 3, 0]])
        t = np.array(nodes[idx['x_crosshead_R']]['translation'])
        amp = .028 * kick + .010 * np.sin(2 * math.pi * p * max(1, round((N - 1) / 24)))
        key('x_crosshead_R', t + np.outer(amp, R_['x_crosshead_R'][:, 1]), 'translation')
    anims.append(dict(name=name, channels=ch, samplers=sm))
g = dict(asset=dict(version='2.0', generator='knockbots brass viewer'), extensionsUsed=['KHR_mesh_quantization', 'KHR_materials_emissive_strength'], extensionsRequired=['KHR_mesh_quantization'], scene=0, scenes=j['scenes'], nodes=nodes, meshes=meshes, skins=sk,
         materials=mats, textures=[dict(source=i, sampler=0) for i in range(len(images))], samplers=[dict(magFilter=9729, minFilter=9987)], images=images, animations=anims, accessors=accs, bufferViews=views, buffers=[dict(byteLength=size)])
if not images:
    g.pop('images'), g.pop('textures')
js = json.dumps(g, separators=(',', ':')).encode()
js += b' ' * (-len(js) % 4)
with open(out, 'wb') as fo:
    fo.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + size) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', size, b'BIN\0') + b''.join(bins))
print(out, round(os.path.getsize(out) / 1e6, 2), 'MB', len(anims), 'clips', sum(len(p['primitives']) for p in meshes), 'primitives')
