"""Rest skeleton, preview mesh and contact hull of a FINISHED robot, straight from its GLB. No Blender.
   python3 tools/dump_glb.py ROBOT.glb NAME        writes rigs/NAME.json, rigs/NAME_hull.npz, WORK/mesh_NAME.npz
The shared skeleton keeps its 86 bones; vertices of a robot's own secondary bones (x_*) go to the
shared parent. mesh: triangles with a flat colour read from the base colour map, for tools/preview.py.
hull: convex hull points per bone, used for floor contact by the solver and the fall simulation."""
import io
import json
import os
import sys
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import numpy as np
from PIL import Image
from scipy.spatial import ConvexHull
import pack
import solver as S

C = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0.]])                # glTF to stage axes
TYPE = {5121: 'u1', 5123: '<u2', 5125: '<u4', 5126: '<f4'}


def acc(j, b, i):
    a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; k = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}[a['type']]; t = np.dtype(TYPE[a['componentType']])
    o = v.get('byteOffset', 0) + a.get('byteOffset', 0); s = v.get('byteStride', 0)
    if s and s != k * t.itemsize:
        return np.stack([np.frombuffer(b, t, k, o + s * q) for q in range(a['count'])])
    return np.frombuffer(b, t, a['count'] * k, o).reshape(-1, k)


def quat(q):
    return S.q2m(np.array([q[3], q[0], q[1], q[2]], float))


def main(path, name):
    j, blob = pack.read(path); N = j['nodes']; par = {c: i for i, n in enumerate(N) for c in n.get('children', [])}
    W = {}

    def world(i):
        if i not in W:
            n = N[i]; M = np.eye(4); M[:3, :3] = quat(n.get('rotation', [0, 0, 0, 1])); M[:3, 3] = n.get('translation', [0, 0, 0])
            W[i] = world(par[i]) @ M if i in par else M
        return W[i]
    joints = j['skins'][0]['joints']; nm = [N[i]['name'] for i in joints]
    order = []                                                    # parents first, shared bones only

    def walk(i):
        if i in joints and not N[i]['name'].startswith(('x_', 'mch_')):
            order.append(i)
        for c in N[i].get('children', []):
            walk(c)
    walk(next(i for i in joints if N[i]['name'] == 'root'))
    names = [N[i]['name'] for i in order]; up = lambda i: i if i in order else up(par[i])
    rest = []
    for i in order:
        M = np.eye(4); M[:3, :3] = C @ world(i)[:3, :3]; M[:3, 3] = C @ world(i)[:3, 3]; rest.append(M)
    side = json.load(open(path[:-4] + '.json')); info = {b['name']: b for b in side['bones']}
    tail = [list(map(float, C @ np.array(info[n]['tail']))) for n in names]
    ln = [float(np.linalg.norm(np.array(info[n]['tail']) - np.array(info[n]['head']))) for n in names]
    g = lambda a, b: float(np.linalg.norm(rest[names.index(a)][:3, 3] - rest[names.index(b)][:3, 3]))
    props = dict(head=ln[names.index('head')], pauldron_follow=side.get('pauldron_follow'))
    P, NN, B, WT, CO, OWN = [], [], [], [], [], []; img = {}; extra = np.array([N[i]['name'].startswith('x_') for i in joints])
    to = np.array([order.index(up(i)) for i in joints])
    for n in N:
        if 'mesh' not in n or 'skin' not in n or any(k in n['name'] for k in ('_wound', '_cap', '_decal')):
            continue
        for p in j['meshes'][n['mesh']]['primitives']:
            A = p['attributes']; v, nn = acc(j, blob, A['POSITION']) @ C.T, acc(j, blob, A['NORMAL']) @ C.T
            ji, w = acc(j, blob, A['JOINTS_0']).astype(int), acc(j, blob, A['WEIGHTS_0']).astype(float); w = w / (255 if acc(j, blob, A['WEIGHTS_0']).dtype == np.uint8 else 65535 if acc(j, blob, A['WEIGHTS_0']).dtype == np.uint16 else 1)
            o = np.argsort(-w, 1)[:, :2]; ji, w = np.take_along_axis(ji, o, 1), np.take_along_axis(w, o, 1)
            t = acc(j, blob, p['indices']).reshape(-1, 3).astype(int); m = j['materials'][p['material']]; bc = m.get('pbrMetallicRoughness', {})
            col = np.repeat(np.array(bc.get('baseColorFactor', [1, 1, 1, 1])[:3])[None], len(t), 0)
            if 'baseColorTexture' in bc:
                k = j['textures'][bc['baseColorTexture']['index']]['source']
                if k not in img:
                    q = j['bufferViews'][j['images'][k]['bufferView']]; img[k] = np.asarray(Image.open(io.BytesIO(blob[q.get('byteOffset', 0):q.get('byteOffset', 0) + q['byteLength']])).convert('RGB').resize((1024, 1024), Image.BOX)) / 255.
                uv = acc(j, blob, A['TEXCOORD_0'])[t].mean(1); T = img[k]; x = np.clip((uv * 1024).astype(int), 0, 1023); col = T[x[:, 1], x[:, 0]] ** 2.2
            e = np.array(m.get('emissiveFactor', [0, 0, 0]))
            if e.max() > 0:
                col = np.repeat((e * 1.6)[None], len(t), 0)
            P.append(v[t]); NN.append(nn[t]); B.append(to[ji][t]); WT.append(w[t]); CO.append(col); OWN.append(~extra[ji[t][:, :, 0]])
    P, NN, B, WT, CO = (np.concatenate(x) for x in (P, NN, B, WT, CO)); OWN = np.concatenate(OWN).ravel()
    hull = {}
    for b, n in enumerate(names):
        q = np.unique(np.round(P.reshape(-1, 3)[(B.reshape(-1, 2)[:, 0] == b) & OWN], 4), axis=0)
        if len(q) >= 8 and not n.startswith('act_'):
            h = q[ConvexHull(q).vertices]
            if len(h) > 40:                                       # the extremes of 90 even directions are enough
                i = np.arange(90) + .5; ph = np.arccos(1 - 2 * i / 90); th = math_pi5 * i; d = np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1); h = h[np.unique((h @ d.T).argmax(0))]
            hull[n] = h
    own = [dict(name=N[i]['name'], parent=N[par[i]]['name'], rotation=N[i].get('rotation', [0, 0, 0, 1]), translation=N[i].get('translation', [0, 0, 0])) for i in joints if N[i]['name'].startswith('x_')]
    json.dump(dict(names=names, own=own, parent=[names.index(N[par[i]]['name']) if par.get(i) in order else -1 for i in order], rest=[m.tolist() for m in rest], length=ln, tail=tail, props=props, body=name, source=os.path.basename(path)), open(os.path.join(S.HERE, 'rigs', name + '.json'), 'w'))
    for n in ('spine_01', 'spine_02', 'neck'):                    # hidden inside a boiler: a small core stands in for the body the falls need
        if n not in hull:
            c = rest[names.index(n)][:3, 3]; hull[n] = c + .06 * np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)])
    np.savez(os.path.join(S.HERE, 'rigs', name + '_hull.npz'), **hull)
    np.savez(os.path.join(S.WORK, f'mesh_{name}.npz'), P=P.astype('f4'), N=NN.astype('f4'), B=B.astype('i4'), W=WT.astype('f4'), C=CO.astype('f4'), own=OWN.reshape(-1, 3))
    print(name, 'bones', len(names), 'tris', len(P), 'top', round(float(P[..., 2].max()), 3), 'low', round(float(P[..., 2].min()), 4), 'hull', sum(map(len, hull.values())), 'arm', round(g('upperarm_L', 'forearm_L'), 3), round(g('forearm_L', 'hand_L'), 3))


math_pi5 = np.pi * (1 + 5 ** .5)
if __name__ == '__main__':
    main(*sys.argv[1:3])
