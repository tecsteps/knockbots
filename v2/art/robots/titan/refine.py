"""The second hand on the finished model: larger, a face that reads from the ring side, a tow chain. Paint and UVs stay, so no picture is cooked again.

    python3 refine.py EXPORT          changes EXPORT/titan.glb and titan.json in place; refuses a second run (asset.extras.refined)
                                      after a new make.py / rust.py / trim.py / values.py it has to run again, then clips.sh, mesh.py, engine tables below

* GROW: the whole robot, bones included. He was shorter than Halo; now he looks down on everybody. Clips of any size fit him: the engine scales by the hip.
* The good lamp (his right one, always towards the camera, because a robot that faces left is mirrored) is a big searchlight, turned outwards. The weak one stays
  the small old one, a little larger than before. The lids over them grew with them and close far enough to blink.
* Four links of tow chain with a grab hook hang from the rear edge of the turquoise crate (bones x_chain_1 .. 4, the engine and the menus let them swing).
Tables that hold his measures: engine/src/app/own.h (lens), engine/src/fx/fx.cpp (Titan's emitters), engine/src/lights/robotlights.txt, all in rest pose metres."""
import json
import math
import struct
import sys
import numpy as np

GROW = 1.12
K = {5120: ('i1', 1), 5121: ('u1', 1), 5122: ('i2', 2), 5123: ('u2', 2), 5125: ('u4', 4), 5126: ('f4', 4)}
N = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
EYES = dict(R=dict(at=(.178, 1.7185, .060), to=(.200, 1.722, .087), size=1.72, yaw=27, hinge=(.206, 1.792, .087), lid=1.62),
            L=dict(at=(.178, 1.7185, -.060), to=(.190, 1.7185, -.060), size=1.22, yaw=10, hinge=(.193, 1.794, -.064), lid=1.18))
STEEL = (.829, .383, .013)                                      # a rubbed steel disc with a rim of rust in atlas b: middle and half width


def ry(deg):                                                    # x forward, y up, z to his right: positive turns the front to his right
    a = math.radians(deg); return np.array([[math.cos(a), 0, -math.sin(a)], [0, 1, 0], [math.sin(a), 0, math.cos(a)]])


def islands(pos, idx):
    key = np.unique(np.round(pos * 1e5).astype(np.int64), axis=0, return_inverse=True)[1].ravel(); f = key[idx.reshape(-1, 3)]; p = np.arange(key.max() + 1)
    while True:
        q = p.copy(); m = p[f].min(1)
        for k in range(3): np.minimum.at(q, f[:, k], m)
        r = p.copy(); np.minimum.at(r, p, q); q = np.minimum(q, r[r][p])
        if (q == p).all(): return p[key]
        p = q


class Glb:
    def __init__(s, path):
        d = open(path, 'rb').read(); n = struct.unpack_from('<I', d, 12)[0]; s.g = json.loads(d[20:20 + n]); s.b = bytearray(d[28 + n:])

    def at(s, i):
        a = s.g['accessors'][i]; v = s.g['bufferViews'][a['bufferView']]; t, w = K[a['componentType']]; n = N[a['type']]
        return a, np.ndarray((a['count'], n), '<' + t, s.b, v.get('byteOffset', 0) + a.get('byteOffset', 0), (v.get('byteStride', n * w), w))

    def add(s, x, kind, comp, target=None, **k):
        x = np.ascontiguousarray(x); s.b += b'\0' * (-len(s.b) % 4); v = dict(buffer=0, byteOffset=len(s.b), byteLength=x.nbytes)
        if target: v['target'] = target
        s.b += x.tobytes(); s.g['bufferViews'].append(v); s.g['accessors'].append(dict(bufferView=len(s.g['bufferViews']) - 1, componentType=comp, count=len(x), type=kind, **k)); return len(s.g['accessors']) - 1

    def save(s, path):
        s.b += b'\0' * (-len(s.b) % 4); s.g['buffers'][0]['byteLength'] = len(s.b); j = json.dumps(s.g, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4)
        open(path, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(j) + len(s.b)) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(s.b), b'BIN\0') + s.b)


def tube(path, r, closed, sides=8):
    """A round bar along a path: positions, normals, uv 0..1, triangles."""
    P = np.array(path, float); n = len(P); T = (np.roll(P, -1, 0) - np.roll(P, 1, 0)) if closed else np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    m = np.linalg.svd(P - P.mean(0))[2][2]; V, NN, U = [], [], []; rings = n + 1 if closed else n
    for i in range(rings):
        k = i % n; b = m - T[k] * (m @ T[k]); b /= np.linalg.norm(b); c = np.cross(T[k], b); q = r[k] if np.ndim(r) else r
        for s in range(sides + 1):
            a = 2 * math.pi * s / sides; d = b * math.cos(a) + c * math.sin(a); V.append(P[k] + d * q); NN.append(d); U.append((abs(2 * ((i * 2 / rings) % 1) - 1), abs(2 * s / sides - 1)))
    F = [(i * (sides + 1) + s, (i + 1) * (sides + 1) + s, (i + 1) * (sides + 1) + s + 1, i * (sides + 1) + s, (i + 1) * (sides + 1) + s + 1, i * (sides + 1) + s + 1) for i in range(rings - 1) for s in range(sides)]
    return np.array(V), np.array(NN), np.array(U), np.array(F).reshape(-1, 3)


def link(y, turn, l=.062, w=.021, r=.0088):
    """One chain link that hangs from y downwards, an oval in the plane given by turn."""
    a = np.linspace(0, 2 * math.pi, 14, endpoint=False); s = l / 2 - w; p = np.stack([np.cos(a) * w, np.where(np.sin(a) >= 0, s, -s) + np.sin(a) * w - l / 2 + y, 0 * a], 1); return tube(p @ ry(turn).T, r, True)


def hook(y):
    a = np.radians(np.linspace(100, -160, 13)); c = np.stack([.036 * np.cos(a), -.092 + .036 * np.sin(a), 0 * a], 1); p = np.vstack([[[0, 0, 0], [0, -.022, 0], [0, -.045, 0]], c[1:]]); p[:, 1] += y
    return tube(p, np.concatenate([[.010, .011, .012], np.linspace(.013, .005, 12)]), False)


def main(out):
    g = Glb(out + '/titan.glb'); J = g.g
    if J['asset'].get('extras', {}).get('refined'): sys.exit('refined before: start again from the bake')
    J['asset'].setdefault('extras', {})['refined'] = GROW
    skin = J['skins'][0]; joints = skin['joints']; nodes = J['nodes']; name = [nodes[i]['name'] for i in joints]; ib = g.at(skin['inverseBindMatrices'])[1].reshape(-1, 4, 4).transpose(0, 2, 1).astype(float); W = {n: np.linalg.inv(m) for n, m in zip(name, ib)}
    parent = {nodes[c]['name']: x['name'] for x in nodes for c in x.get('children', [])}
    # --- the face
    for s, e in EYES.items():
        R = ry(e['yaw'] if s == 'R' else -e['yaw']); M = W['x_visor_' + s].copy(); M[:3, :3] = R @ M[:3, :3]; M[:3, 3] = e['hinge']; e['was'] = W['x_visor_' + s][:3, 3].copy(); W['x_visor_' + s] = M; e['R'] = R
    done = set()
    for m in J['meshes']:
        for pr in m['primitives']:
            a = pr['attributes']
            if a['POSITION'] in done: continue
            done.add(a['POSITION']); P, Q, Tn, jo = (g.at(a[k])[1] for k in ('POSITION', 'NORMAL', 'TANGENT', 'JOINTS_0')); idx = g.at(pr['indices'])[1].ravel()
            if m['name'] in ('titan_head', 'titan_head_glow', 'titan_core'):
                I = islands(P, idx); first = np.array(name)[jo[:, 0]]
                for i in np.unique(I):
                    v = I == i; p = P[v].astype(float); lo, hi = p.min(0), p.max(0); mid = (lo + hi) / 2; s = 'R' if mid[2] > 0 else 'L'; e = EYES[s]
                    if 'core' in m['name']:
                        if not first[v][0].startswith('x_visor'): continue
                        s = first[v][0][-1]; e = EYES[s]; k, c, t = e['lid'], e['was'], np.array(e['hinge'])
                        q = p - c; q[:, 1] *= 1 / k ** .5          # wider and longer, hardly thicker
                    elif m['name'] == 'titan_head_glow' or (lo[0] > .160 and hi[0] < .210 and lo[1] > 1.68 and hi[1] < 1.752 and .02 < abs(mid[2]) < .08 and hi[2] - lo[2] < .07): k, c, t = e['size'], np.array(e['at']), np.array(e['to']); q = p - c
                    else: continue
                    P[v] = (q * k) @ e['R'].T + t; Q[v] = Q[v] @ e['R'].T; Tn[v, :3] = Tn[v, :3] @ e['R'].T
            P *= GROW; A = J['accessors'][a['POSITION']]; A['min'], A['max'] = P.min(0).tolist(), P.max(0).tolist()
    # --- the chain
    top = np.array([-.150, 1.372, .560]); ST = .098; B = []
    mi = next(m for m in J['meshes'] if m['name'] == 'titan_pauldron_R'); pr = mi['primitives'][0]; at = pr['attributes']; V, NN, U, F, Jn = [], [], [], [], []
    def put(part, bone):
        v, n, u, f = part; F.append(f + sum(map(len, V))); V.append(v); NN.append(n); U.append(np.array(STEEL[:2]) + (u - .5) * 2 * STEEL[2]); Jn.append(np.full(len(v), bone))
    new = []
    for i in range(4):
        M = np.eye(4); M[:3, :3] = np.diag([1., -1, -1]); M[:3, 3] = top - (0, ST * i, 0); W[f'x_chain_{i + 1}'] = M; parent[f'x_chain_{i + 1}'] = f'x_chain_{i}' if i else 'pauldron_R'; new.append(f'x_chain_{i + 1}')
    put(tube([(0, .030, -.018), (0, .016, -.022), (0, .0, -.016), (0, -.006, 0), (0, .0, .016), (0, .016, .022), (0, .030, .018)], .009, False), name.index('pauldron_R'))       # the eye under the crate
    for k in range(7): put(link(-k * ST / 2 + .004, 90 * (k % 2)), len(name) + min(3, k // 2))
    put(hook(-7 * ST / 2 + .012), len(name) + 3)
    v = np.concatenate(V) + top; n = np.concatenate(NN); u = np.concatenate(U); f = np.concatenate(F); j = np.concatenate(Jn)
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); f = np.where(((fn * n[f[:, 0]]).sum(1) < 0)[:, None], f[:, ::-1], f)
    tan = np.cross(n, (0, 1, 0.)); l = np.linalg.norm(tan, axis=1); tan = np.where(l[:, None] > .05, tan / np.maximum(l, 1e-6)[:, None], (1, 0, 0)); tan = np.concatenate([tan, np.ones((len(tan), 1))], 1)
    count = J['accessors'][at['POSITION']]['count']; extra = dict(POSITION=v * GROW, NORMAL=n, TANGENT=tan, TEXCOORD_0=u, JOINTS_0=np.stack([j, 0 * j, 0 * j, 0 * j], 1), WEIGHTS_0=np.tile([1., 0, 0, 0], (len(v), 1)))
    for k, i in list(at.items()):
        A, x = g.at(i); t = K[A['componentType']][0]; y = extra[k]
        if A.get('normalized') or (k == 'WEIGHTS_0' and t[0] == 'u'): y = np.round(y * {'u1': 255, 'u2': 65535, 'i1': 127, 'i2': 32767}[t])
        z = np.concatenate([x, y.astype('<' + t)]); more = {q: A[q] for q in ('normalized',) if q in A}
        if k == 'POSITION': more |= dict(min=z.min(0).tolist(), max=z.max(0).tolist())
        at[k] = g.add(z, A['type'], A['componentType'], 34962, **more)
    A, x = g.at(pr['indices']); z = np.concatenate([x.ravel(), f.ravel() + count]); big = z.max() > 65535; pr['indices'] = g.add(z.astype('<u4' if big else '<u2')[:, None], 'SCALAR', 5125 if big else 5123, 34963)
    J['asset']['extras']['chain'] = len(f)
    # --- bones: larger, the new hinges, the new links
    by = {x['name']: x for x in nodes}
    for q in new: nodes.append({'name': q}); by[q] = nodes[-1]; joints.append(len(nodes) - 1); by[parent[q]].setdefault('children', []).append(len(nodes) - 1); name.append(q)
    for q in name: W[q][:3, 3] *= GROW
    def quat(m):
        w = np.linalg.eigh(np.array([[m[0, 0] - m[1, 1] - m[2, 2], 0, 0, 0], [m[0, 1] + m[1, 0], m[1, 1] - m[0, 0] - m[2, 2], 0, 0], [m[0, 2] + m[2, 0], m[1, 2] + m[2, 1], m[2, 2] - m[0, 0] - m[1, 1], 0], [m[2, 1] - m[1, 2], m[0, 2] - m[2, 0], m[1, 0] - m[0, 1], np.trace(m)]]) / 3)[1][:, 3]; return w * (1 if w[3] >= 0 else -1)
    for q in name:
        x = by[q]
        if q.startswith(('x_visor', 'x_chain')): L = np.linalg.inv(W[parent[q]]) @ W[q]; x['translation'] = L[:3, 3].tolist(); x['rotation'] = quat(L[:3, :3] / np.linalg.norm(L[:3, :3], axis=0)).tolist()
        elif 'translation' in x: x['translation'] = [GROW * t for t in x['translation']]
    skin['inverseBindMatrices'] = g.add(np.stack([np.linalg.inv(W[q]).T.ravel() for q in name]).astype('<f4'), 'MAT4', 5126)
    g.save(out + '/titan.glb')
    # --- the sidecar
    s = json.load(open(out + '/titan.json')); r = lambda p: [round(GROW * float(q), 4) for q in p]
    for b in s['bones']:
        if b['name'].startswith('x_visor'): e = EYES[b['name'][-1]]; d = e['R'] @ (np.array(b['tail']) - b['head']) * e['lid']; b['head'] = list(e['hinge']); b['tail'] = list(np.array(e['hinge']) + d)
        b['head'], b['tail'] = r(b['head']), r(b['tail'])
    for i, q in enumerate(new): p = W[q][:3, 3] / GROW; s['bones'].append(dict(name=q, parent=parent[q], head=r(p), tail=r(p - (0, ST, 0)))); s['secondary'][q] = 'spring'
    for e in s['emitters']: e['point'] = r(e['point']); e['radius'] = round(e['radius'] * GROW, 4)
    s['height'] = round(s['height'] * GROW, 3); s['triangles'] += len(f); next(m for m in s['meshes'] if m['name'] == 'titan_pauldron_R')['triangles'] += len(f); s['controls']['visor']['yaw'] = {k: e['yaw'] for k, e in EYES.items()}
    json.dump(s, open(out + '/titan.json', 'w'), separators=(',', ':'))
    print('refined', out, 'height', s['height'], 'chain', len(f), 'triangles,', len(name), 'bones')


def rest(src, out):
    """The body the clips are made with (art/anim, throws and victories included): this model without the growth and without the chain, which only hangs."""
    g = Glb(src); J = g.g; k = 1 / J['asset']['extras']['refined']; at = {a['attributes']['POSITION'] for m in J['meshes'] for a in m['primitives']}
    pr = next(m for m in J['meshes'] if m['name'] == 'titan_pauldron_R')['primitives'][0]; J['accessors'][pr['indices']]['count'] -= 3 * J['asset']['extras']['chain']
    for i in at: A, x = g.at(i); x *= k; A['min'], A['max'] = x.min(0).tolist(), x.max(0).tolist()
    for i in {x['inverseBindMatrices'] for x in J['skins']}: _, x = g.at(i); x[:, 12:15] *= k
    for x in J['nodes']:
        if 'translation' in x: x['translation'] = [k * t for t in x['translation']]
    g.save(out); s = json.load(open(src[:-4] + '.json')); s['height'] *= k
    for b in s['bones']: b['head'], b['tail'] = [k * v for v in b['head']], [k * v for v in b['tail']]
    json.dump(s, open(out[:-4] + '.json', 'w'), separators=(',', ':'))


if __name__ == '__main__':
    rest(*sys.argv[2:4]) if sys.argv[1] == '--rest' else main(sys.argv[1])
