"""Contact sheet of finished clips from the GLB and poses.npz, no Blender: a small rasteriser (ras.cc, from VIPER).

    python3 sheet.py titan.glb poses.npz OUT.jpg view clip[:f,f,..] ... [size=WxH] [h=2.6] [z=1.1]"""
import os
import struct
import subprocess
import sys
import json
import io
import math
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
C = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0.]])
VIEWS = dict(front=0, front34=-38, side=-90, back34=-142, back=180, far34=38, far=90)
CT = {5120: 'i1', 5121: 'u1', 5123: '<u2', 5125: '<u4', 5126: '<f4'}
K = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4, MAT4=16)


def exe():
    p = os.path.join(os.environ.get('KB_ANIM_WORK', '/tmp'), 'ras')
    if not os.path.exists(p) or os.path.getmtime(p) < os.path.getmtime(HERE + '/ras.cc'):
        subprocess.run(['clang++', '-O3', '-std=c++20', '-w', '-ffast-math', HERE + '/ras.cc', '-o', p], check=True)
    return p


def load(path):
    """Triangles with skin, colour, roughness, metalness and light, in stage axes."""
    raw = open(path, 'rb').read(); n = struct.unpack('<I', raw[12:16])[0]; j, b = json.loads(raw[20:20 + n]), raw[28 + n:]

    def acc(i):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]
        x = np.frombuffer(b, CT[a['componentType']], a['count'] * K[a['type']], v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, K[a['type']])
        return x / np.iinfo(x.dtype).max if a.get('normalized') else x
    img = {}

    def tex(t):
        k = j['textures'][t['index']]['source']
        if k not in img:
            v = j['bufferViews'][j['images'][k]['bufferView']]; o = v.get('byteOffset', 0); img[k] = np.asarray(Image.open(io.BytesIO(b[o:o + v['byteLength']])).convert('RGB').resize((1024, 1024), Image.BOX)) / 255.
        return img[k]
    J = [j['nodes'][i]['name'] for i in j['skins'][0]['joints']]; out = []
    for q in j['nodes']:
        if 'mesh' not in q or any(k in q['name'] for k in ('_wound', '_cap_', '_decal_flip')):
            continue
        for p in j['meshes'][q['mesh']]['primitives']:
            A = p['attributes']; t = acc(p['indices']).reshape(-1, 3).astype(int); m = j['materials'][p['material']]; pb = m.get('pbrMetallicRoughness', {})
            c = np.tile([*pb.get('baseColorFactor', [1, 1, 1, 1])[:3], pb.get('roughnessFactor', 1), pb.get('metallicFactor', 1), 0], (len(t), 1)).astype(float)
            if 'TEXCOORD_0' in A and 'baseColorTexture' in pb:
                u = np.clip((acc(A['TEXCOORD_0'])[t].mean(1) * 1024).astype(int), 0, 1023); c[:, :3] = tex(pb['baseColorTexture'])[u[:, 1], u[:, 0]] ** 2.2
                if 'metallicRoughnessTexture' in pb:
                    c[:, 3:5] = tex(pb['metallicRoughnessTexture'])[u[:, 1], u[:, 0]][:, 1:]
            if 'emissiveFactor' in m:
                c[:] = (1, .55, .14, .5, 0, 1.4)
            w = acc(A['WEIGHTS_0']).astype(float); w = w / w.sum(1, keepdims=True)
            out.append((acc(A['POSITION']) @ C.T, acc(A['NORMAL']) @ C.T, acc(A['JOINTS_0']).astype(int), w, t, c, q['name']))
    return J, out


def soup(model, names, M, hide=()):
    J, parts = model; ix = np.array([names.index(n) if n in names else 0 for n in J]); X = M[ix]; rows = []
    for V, N, ji, w, t, c, nm in parts:
        if any(h in nm for h in hide):
            continue
        S = np.einsum('nk,nkij->nij', w, X[ji]); P = np.einsum('nij,nj->ni', S[:, :3, :3], V) + S[:, :3, 3]; Q = np.einsum('nij,nj->ni', S[:, :3, :3], N)
        rows.append(np.concatenate([P[t].reshape(-1, 9), Q[t].reshape(-1, 9), c], 1))
    return rows


def shot(rows, cam, tgt, foc, size, out):
    q = 9
    rows = rows + [np.array([[*np.array(t).ravel(), *(0, 0, 1) * 3, .05, .05, .054, .5, 0, 0]]) for t in (((-q, -q, 0), (q, -q, 0), (q, q, 0)), ((-q, -q, 0), (q, q, 0), (-q, q, 0)))]
    D = np.concatenate(rows).astype('<f4'); cam, tgt = np.array(cam, float), np.array(tgt, float)
    f = tgt - cam; f /= np.linalg.norm(f); r = np.cross(f, (0, 0, 1.)); r /= np.linalg.norm(r); u = np.cross(r, f); tmp = out + '.in'
    with open(tmp, 'wb') as h:
        h.write(struct.pack('<3i', *size, len(D)) + np.array([*cam, *r, *u, *f, foc], '<f4').tobytes() + D.tobytes())
    subprocess.run([exe(), tmp, out + '.ppm'], check=True); im = Image.open(out + '.ppm').copy(); os.remove(tmp), os.remove(out + '.ppm')
    return im


def look(rows, view, x0, size, out, H=2.6, z=1.1):
    a, e, d = math.radians(VIEWS[view]), math.radians(4), 7.2
    return shot(rows, (x0 + d * math.cos(a) * math.cos(e), d * math.sin(a) * math.cos(e), z + d * math.sin(e)), (x0, 0, z), d / H, size, out)


def main():
    a = [x for x in sys.argv[1:] if '=' not in x]; o = dict(x.split('=') for x in sys.argv[1:] if '=' in x)
    size = tuple(int(q) for q in o.get('size', '300x390').split('x')); model = load(a[0]); d = np.load(a[1]); names = list(d['names']); rows = []
    for it in a[4:]:
        n, _, fr = it.partition(':'); M = d['c_' + n]; m = len(M); fr = [min(m - 1, int(x)) for x in fr.split(',')] if fr else np.linspace(0, m - 1, 8).astype(int); h = names.index('hips'); ims = []
        for f in fr:
            q = M[f][h][:3, :3] @ np.array([-.02, 0, .95]) + M[f][h][:3, 3]      # where the hips are: follow=1 keeps him in the picture
            ims.append(look(soup(model, names, M[f]), a[3], float(q[0]) + .1 if 'follow' in o else float(M[0][h][0, 3]) + float(o.get('x', .2)), size, a[2] + '.t', float(o.get('h', 2.6)), max(1.1, float(q[2]) + .15) if 'follow' in o else float(o.get('z', 1.1))))
        rows.append(ims)
    w, h = size; im = Image.new('RGB', (w * max(map(len, rows)), h * len(rows)))
    for y, r in enumerate(rows):
        for x, i in enumerate(r):
            im.paste(i, (x * w, y * h))
    im.save(a[2], quality=88)


if __name__ == '__main__':
    main()
