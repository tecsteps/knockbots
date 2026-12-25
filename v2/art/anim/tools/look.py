"""The review renderer's view of a robot: VOLT's finished GLB with its own maps (tools/look.cpp),
for the nine robots without a model that same mesh stretched to their bible proportions and repainted.
   KB_GLB=ROBOT.glb   the finished robot (default WORK/volt.glb). No Blender, no other input."""
import io
import json
import os
import struct
import subprocess
import sys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import numpy as np
from PIL import Image
import bodies
import dump_glb as D
import pack
import preview as PV
import solver as S

GLB = os.environ.get('KB_GLB', S.WORK + '/volt.glb'); FOE = (.05, .13, .52); TEX = 2048
_mesh = {}


def source():
    """Every triangle the game shows on an intact or legless robot. Wound collars appear with the lost leg."""
    j, blob = pack.read(GLB); N = j['nodes']; par = {c: i for i, n in enumerate(N) for c in n.get('children', [])}; R = S.RIG if 'KB_GLB' in os.environ else S.Rig(os.path.join(S.HERE, 'rigs/volt.json')); I = R.i      # Frost's rig has more bones than Volt's
    J = j['skins'][0]['joints']

    def shared(i):
        while N[i]['name'] not in I:
            i = par[i]
        return I[N[i]['name']]
    to = np.array([shared(i) for i in J]); o = {k: [] for k in 'PNTUWBMV'}; flat = np.zeros((16, 8), 'f4'); texmat = {}; sets = []
    for m, mt in enumerate(j['materials']):
        b = mt.get('pbrMetallicRoughness', {})
        if 'baseColorTexture' in b:
            texmat[m] = len(sets); im = lambda t: j['textures'][t['index']]['source']; sets.append([im(b['baseColorTexture']), im(mt['normalTexture']), im(b['metallicRoughnessTexture'])])
    n = len(sets); fm = {}
    for m, mt in enumerate(j['materials']):
        if m not in texmat:
            b = mt.get('pbrMetallicRoughness', {}); e = np.array(mt.get('emissiveFactor', [0, 0, 0])) * mt.get('extensions', {}).get('KHR_materials_emissive_strength', {}).get('emissiveStrength', 1)
            k = 15 if b.get('baseColorFactor', [1] * 4)[3] < .9 else n + len(fm); fm[m] = k; flat[k] = [*b.get('baseColorFactor', [1] * 4)[:3], b.get('metallicFactor', 1), b.get('roughnessFactor', 1), *e]
    for q in N:
        nm = q.get('name', '')
        if 'mesh' not in q or 'skin' not in q or '_cap' in nm or '_decal' in nm or ('_wound' in nm and '_leg_' not in nm):
            continue
        s = 'L' if '_L' in nm else 'R'; vis = 0 if not any(k in nm for k in ('_leg_', '_shin_')) else (3 if '_wound' in nm else 1) + (s == 'R')
        for p in j['meshes'][q['mesh']]['primitives']:
            A = p['attributes']; g = lambda k: D.acc(j, blob, A[k]); t = D.acc(j, blob, p['indices']).reshape(-1, 3).astype(int); w = g('WEIGHTS_0'); w = w / (np.iinfo(w.dtype).max if w.dtype.kind == 'u' else 1); ji = g('JOINTS_0').astype(int); k = np.argsort(-w, 1)[:, :2]; ji, w = np.take_along_axis(ji, k, 1), np.take_along_axis(w, k, 1); w = w / w.sum(1, keepdims=True)
            v = len(w); T = g('TANGENT') if 'TANGENT' in A else np.tile([1, 0, 0, 1.], (v, 1)); U = g('TEXCOORD_0') if 'TEXCOORD_0' in A else np.zeros((v, 2)); T = np.concatenate([T[:, :3] @ D.C.T, T[:, 3:]], 1)
            for key, x in zip('PNTUWB', (g('POSITION') @ D.C.T, g('NORMAL') @ D.C.T, T, U, w, to[ji])):
                o[key].append(x[t].reshape(-1, x.shape[1]))
            o['M'].append(np.full(len(t), texmat.get(p['material'], fm.get(p['material'])))); o['V'].append(np.full(len(t), vis))
    tex = S.WORK + '/look_tex.bin'
    if not os.path.exists(tex) or os.path.getmtime(tex) < os.path.getmtime(GLB):
        with open(tex, 'wb') as f:
            f.write(struct.pack('i', n))
            for s in sets:
                f.write(struct.pack('i', TEX))
                for i in s:
                    v = j['bufferViews'][j['images'][i]['bufferView']]; a = v.get('byteOffset', 0); f.write(np.asarray(Image.open(io.BytesIO(blob[a:a + v['byteLength']])).convert('RGB').resize((TEX, TEX), Image.BOX)).tobytes())
    return {k: np.concatenate(v) for k, v in o.items()}, flat


def mesh(body):
    p = S.WORK + f'/look_{body}.bin'
    if body not in _mesh:
        me = [GLB, os.path.abspath(__file__), os.path.join(S.HERE, 'bodies.py')]
        if not os.path.exists(p) or os.path.getmtime(p) < max(map(os.path.getmtime, me)):
            o, flat = _mesh.get('src') or source(); _mesh['src'] = (o, flat); P = o['P'].astype(float)
            if body != 'volt':
                bodies.stretch(body, S.WORK); P = bodies.DEFORM(P, o['B'], o['W'])
            with open(p, 'wb') as f:
                f.write(struct.pack('ii', len(o['M']), len(S.RIG.names)))
                for x, t in ((P, 'f4'), (o['N'], 'f4'), (o['T'], 'f4'), (o['U'], 'f4'), (o['W'], 'f4'), (o['B'], 'i4'), (o['M'], 'i4'), (o['V'], 'i4'), (flat, 'f4')):
                    f.write(np.ascontiguousarray(x, t).tobytes())
        _mesh[body] = p
    return _mesh[body]


def exe():
    src = os.path.join(S.HERE, 'tools/look.cpp'); e = S.WORK + '/look'
    if not os.path.exists(e) or os.path.getmtime(e) < os.path.getmtime(src):
        subprocess.run(['clang++', '-O3', '-ffast-math', '-std=c++20', '-w', '-o', e, src], check=True)
    return e


def render(cells, w, h):
    """cells: [(eye, pitch, centre, px per metre at the fighters, [(body, matrices, tint or None, lost)])] -> (n, h, w, 3)"""
    names = sorted({b[0] for c in cells for b in c[4]}); job, out = (S.WORK + f'/look{os.getpid()}.{k}' for k in ('job', 'rgb'))
    with open(job, 'wb') as f:
        f.write(struct.pack('iiii', len(names), len(cells), w, h))
        for n in names:
            p = mesh(n).encode(); f.write(struct.pack('i', len(p)) + p)
        for eye, pitch, c, ppm, bs in cells:
            q = PV.project(eye, pitch, np.array(c)); f.write(struct.pack('i', len(bs))); f.write(struct.pack('12f', *eye, -pitch, 1, q[0], q[1], ppm * abs(c[1] - eye[1]), 0, 0, 0, 0))
            for b, M, tint, lost in bs:
                f.write(struct.pack('i6f', names.index(b), *(tint or (1, 1, 1)), float(tint is not None), 'L' in lost, 'R' in lost)); f.write(np.ascontiguousarray(M, 'f4').tobytes())
    subprocess.run([exe(), S.WORK + '/look_tex.bin', job, out], check=True); a = np.fromfile(out, 'u1').reshape(len(cells), h, w, 3); os.remove(job); os.remove(out)
    return a


if __name__ == '__main__':
    import time
    import lib as LB
    L = LB.lib(); a = []
    for f, n in ((0, 'idle'), (5, 'jab_L'), (12, 'boot_R'), (20, 'win_b')):
        Q, H = L.pose(n, f); G, X = S.fk(S.RIG, Q[None], H[None]); a.append(((.6, -7, 2.2), -.14, (.15, 0, 1.0), 330, [('volt', PV.skin(G[0], X[0]), None, ''), ('volt', PV.skin(G[0], X[0], (1.3, 0, 0), -1), FOE, '')]))
    t = time.time(); r = render(a, 480, 620); print(round(time.time() - t, 1), 's'); Image.fromarray(np.concatenate(list(r), 1)).save(sys.argv[1])
