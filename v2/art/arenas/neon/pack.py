"""Copies a finished bake to its delivery folder: EXR maps as half float with ZIP compression
(arena.py writes them uncompressed), lamp hot spots cut at 12 (far above display white).
    python3 pack.py BAKE_DIR DELIVERY_DIR"""
import glob
import os
import shutil
import struct
import sys
import zlib
import numpy as np
from PIL import Image
from develop import read
from shrink import area, glb

LIMIT = 12.0
PAD_KEY = .78                                                # share of the key light the stage gets; the fighters get all of it, so they stand out and the neon colours the slab
LM = 1152                                                    # lightmap size that ships; baked at 2048


def write(f, a):
    h, w = a.shape[:2]
    a = a.astype('<f2')
    s = lambda n, t, d: n.encode() + b'\0' + t.encode() + b'\0' + struct.pack('<i', len(d)) + d
    box = struct.pack('<4i', 0, 0, w - 1, h - 1)
    ch = b''.join(c.encode() + b'\0' + struct.pack('<iBBBBii', 1, 0, 0, 0, 0, 1, 1) for c in 'BGR') + b'\0'
    head = struct.pack('<ii', 20000630, 2) + s('channels', 'chlist', ch) + s('compression', 'compression', b'\3') + s('dataWindow', 'box2i', box) + s('displayWindow', 'box2i', box) \
        + s('lineOrder', 'lineOrder', b'\0') + s('pixelAspectRatio', 'float', struct.pack('<f', 1)) + s('screenWindowCenter', 'v2f', struct.pack('<ff', 0, 0)) + s('screenWindowWidth', 'float', struct.pack('<f', 1)) + b'\0'
    blocks = []
    for y in range(0, h, 16):
        raw = np.frombuffer(a[y:y + 16, :, ::-1].transpose(0, 2, 1).tobytes(), 'u1')      # per line: B row, G row, R row
        t = np.concatenate([raw[0::2], raw[1::2]]).astype('i2')
        t[1:] = (t[1:] - t[:-1] + 128) & 255
        z = zlib.compress(t.astype('u1').tobytes(), 9)
        if len(z) >= len(raw):
            z = raw.tobytes()
        blocks.append(struct.pack('<ii', y, len(z)) + z)
    at, tab = len(head) + 8 * len(blocks), []
    for b in blocks:
        tab.append(at)
        at += len(b)
    with open(f, 'wb') as o:
        o.write(head + struct.pack(f'<{len(tab)}Q', *tab) + b''.join(blocks))


if __name__ == '__main__':
    src, dst = sys.argv[1:3]
    os.makedirs(dst, exist_ok=True)
    for f in glob.glob(f'{dst}/neon_heights*'):              # nothing stale from an older layout
        os.remove(f)
    for f in sorted(glob.glob(f'{src}/neon_heights_*.exr')):
        n = os.path.basename(f)
        if '_look_' in n or '_cal' in n or '_ref_' in n or n.endswith('lmkey1.exr'):
            continue
        a = np.minimum(read(f), LIMIT)
        if n.endswith('_lm1.exr'):                           # city: walls right beside a sign keep their colour instead of burning out
            y = a.max(-1, keepdims=True)
            q = np.maximum(y - 1.0, 0)
            a = a * np.where(y > 1.0, (1.0 + q / (1 + q / 1.6)) / np.maximum(y, 1e-6), 1)
        if '_lm' in n:
            a = area(a, LM)
        if '_lmkey' in n:
            a = a * PAD_KEY
        write(f'{dst}/{n}', a)
        b = read(f'{dst}/{n}')
        assert np.abs(a - b).max() <= a.max() / 1024, n
        print(n, a.shape, 'max', round(float(a.max()), 2), round(os.path.getsize(f'{dst}/{n}') / 1e6, 1), 'MB')
    for n in ['neon_heights.glb', 'arena.json', 'neon_heights_sh.bin']:
        shutil.copy2(f'{src}/{n}', dst)
    print('maps resized in the GLB', glb(f'{dst}/neon_heights.glb'))
    for k in range(2):
        a = np.asarray(Image.open(f'{src}/neon_heights_key{k}.png').convert('RGB'), 'f4')
        Image.fromarray((area(a, LM) * PAD_KEY + .5).clip(0, 255).astype('u1')).save(f'{dst}/neon_heights_key{k}.png')
