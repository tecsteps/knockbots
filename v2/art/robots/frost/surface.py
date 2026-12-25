"""Paint FROST's maps from the baked data with paint.cc. Runs without Blender.

    python3 surface.py WORK TEXTURES          write the PNGs
    python3 surface.py WORK TEXTURES GLB      ... and swap them inside an exported GLB
WORK is the work folder of make.py (FROST_WORK), it holds the baked data."""
import json
import os
import struct
import subprocess
import sys
import tempfile
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))


def pushpull(a, ok):
    levels = [(a * ok[..., None], ok.astype('f4'))]
    while min(levels[-1][1].shape) > 1:
        c, w = levels[-1]
        f = lambda x: x[0::2, 0::2] + x[1::2, 0::2] + x[0::2, 1::2] + x[1::2, 1::2]
        c, w = f(c), f(w)
        k = np.minimum(w, 1)
        levels.append((c / np.maximum(w, 1e-6)[..., None] * k[..., None], k))
    c = levels[-1][0]
    for q, w in levels[-2::-1]:
        c = np.repeat(np.repeat(c, 2, 0), 2, 1)
        c = (c + np.roll(c, 1, 0) + np.roll(c, 1, 1) + np.roll(c, (1, 1), (0, 1))) / 4
        c = q + c * (1 - w[..., None])
    return c


def blur(a, ok):
    w = ok.astype('f4')
    x, k = a * w[..., None], w
    for ax in (0, 1):
        x = 2 * x + np.roll(x, 1, ax) + np.roll(x, -1, ax)
        k = 2 * k + np.roll(k, 1, ax) + np.roll(k, -1, ax)
    return x / np.maximum(k, 1e-6)[..., None]


def tool():
    exe = os.path.join(tempfile.gettempdir(), f'frost_paint_{os.getuid()}')
    src = os.path.join(HERE, 'paint.cc')
    if not os.path.exists(exe) or os.path.getmtime(exe) < os.path.getmtime(src):
        subprocess.run(['clang++', '-O3', '-std=c++20', '-ffast-math', '-march=native', '-w', src, '-o', exe], check=True)
    return exe


def paint(z, texel=900.):
    n = z['ids'].shape[0]
    C = z['contact']
    ok = C[..., 3] > .5
    c = pushpull(blur(C[..., :3], ok).astype('f4'), ok)
    c = np.repeat(np.repeat(c, 2, 0), 2, 1)
    c = (c + np.roll(c, 1, 0) + np.roll(c, 1, 1) + np.roll(c, (1, 1), (0, 1))) / 4
    np_, d = len(z['kind']), tempfile.mkdtemp(prefix='frost_surface_')
    a, b = os.path.join(d, 'in'), os.path.join(d, 'out')
    P = np.zeros(np_, dtype=[('k', 'i4'), ('g', 'i4'), ('d', 'f4', 3), ('s', 'f4'), ('w', 'f4'), ('r', 'f4', 3), ('t', 'f4', 3)])
    P['k'], P['g'], P['d'], P['s'], P['r'], P['t'] = z['kind'], z['group'], z['down'], (np.arange(np_) * .618034) % 1, z['root'], z['tip']
    keep = dict(forearm=.035, hand=.05, foot=.045, toe=.05, shin=.025, thigh=.0, head=-.02, spine=-.015)      # which plates get the knocks
    P['w'] = [next((v for k, v in keep.items() if str(z['bones'][g]).startswith(k)), 0) for g in z['group']]
    with open(a, 'wb') as f:
        f.write(np.array([n, np_, len(z['bp']), len(z['sp']), 0, 0, 0, 0], 'i4').tobytes() + np.array([texel], 'f4').tobytes() + P.tobytes())
        for k in ('bp', 'bo', 'sp', 'so', 'ss', 'pos', 'nrm', 'nm'):
            f.write(z[k].tobytes())
        f.write(c[..., :3].astype('f4').tobytes() + z['ids'].tobytes() + z['curv'].tobytes() + z['ao'].tobytes())
    subprocess.run([tool(), a, b], check=True)
    r = np.fromfile(b, 'f4').reshape(4, n, n, 3)
    for q in (a, b):
        os.remove(q)
    os.rmdir(d)
    return dict(zip(('bc', 'orm', 'wm', 'nm'), r)), z['ids'] >= 0


def save(path, a, srgb):
    if srgb:
        a = np.where(a <= .0031308, a * 12.92, 1.055 * np.maximum(a, 1e-8) ** (1 / 2.4) - .055)
    Image.fromarray((np.clip(a[::-1], 0, 1) * 255 + .5).astype('u1')).save(path, compress_level=6)


def swap(glb, tex):
    """Replace the pictures of a GLB by name."""
    raw = open(glb, 'rb').read()
    n = struct.unpack('<I', raw[12:16])[0]
    j, blob = json.loads(raw[20:20 + n]), raw[28 + n:]
    bv = [blob[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']] for v in j['bufferViews']]
    for im in j['images']:
        p = os.path.join(tex, im['name'].split('.')[0] + '.png')
        if os.path.exists(p):
            bv[im['bufferView']], im['mimeType'] = open(p, 'rb').read(), 'image/png'
    out = b''
    for v, b in zip(j['bufferViews'], bv):
        v['byteOffset'], v['byteLength'] = len(out), len(b)
        out += b + b'\0' * (-len(b) % 4)
    j['buffers'][0]['byteLength'] = len(out)
    js = json.dumps(j, separators=(',', ':')).encode()
    js += b' ' * (-len(js) % 4)
    open(glb, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(js) + len(out)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(out), 0x004E4942) + out)


if __name__ == '__main__':
    work, tex = sys.argv[1:3]
    os.makedirs(tex, exist_ok=True)
    for tag in 'ab':
        z = np.load(os.path.join(work, f'frost_{tag}.npz'))
        m, ok = paint(z)
        for k, a in m.items():
            a = a * .5 + .5 if k == 'nm' else a
            save(os.path.join(tex, f'frost_{tag}_{k}.png'), pushpull(a, ok), k == 'bc')
        pk = np.isin(z['kind'][np.maximum(z['ids'], 0)], (0, 1, 15)) & ok
        print(f"MAPS {tag} coverage {ok.mean():.3f}, paint left on painted plates {m['wm'][..., 2][pk].mean():.2f}, bare metal {(m['orm'][..., 2] > .5)[ok].mean():.3f}, mean colour {m['bc'][ok].mean(0).round(3)}", flush=True)
    if len(sys.argv) > 3:
        swap(sys.argv[3], tex)
        print('swapped into', sys.argv[3])
