"""Linear EXR -> picture, with the engine's own display transform (src/render/tonemap.h) and bloom-free.

    python3 develop.py IN.exr OUT.jpg [arena.json]     grade is read from arena.json next to IN when present
"""
import json
import os
import subprocess
import sys
import numpy as np
from PIL import Image


def read(f):
    p = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=width,height,pix_fmt', '-of', 'json', f], capture_output=True, check=True).stdout)['streams'][0]
    w, h = p['width'], p['height']
    half = 'f16' in p['pix_fmt']                             # no conversion in ffmpeg: it clips at 1
    d = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-f', 'rawvideo', '-pix_fmt', 'gbrpf16le' if half else 'gbrpf32le', '-'], capture_output=True, check=True).stdout
    a = np.frombuffer(d, '<f2' if half else '<f4').astype('f4').reshape(3, h, w)
    return np.stack([a[2], a[0], a[1]], -1)


def agx(c, sat, power):
    I = np.array([[.842479062253094, .0784335999999992, .0792237451477643], [.0423282422610123, .878468636469772, .0791661274605434], [.0423756549057051, .0784336, .879142973793104]])
    O = np.array([[1.19687900512017, -.0980208811401368, -.0990297440797205], [-.0528968517574562, 1.15190312990417, -.0989611768448433], [-.0529716355144438, -.0980434501171241, 1.15107367264116]])
    c = np.maximum(c, 0) @ I.T
    c = np.clip((np.log2(np.maximum(c, 1e-10)) + 12.47393) / 16.5, 0, 1)
    x2 = c * c
    x4 = x2 * x2
    c = 15.5 * x4 * x2 - 40.14 * x4 * c + 31.96 * x4 - 6.868 * x2 * c + .4298 * x2 + .1191 * c - .00232
    c = np.maximum(c, 0) ** power
    l = (c @ np.array([.2126, .7152, .0722]))[..., None]
    return np.clip((l + sat * (c - l)) @ O.T, 0, 1)


def grade(c, g):
    c = c * g.get('exposure', 1)
    c = .18 * np.maximum(c / .18, 1e-6) ** g.get('contrast', 1)
    return agx(c, g.get('saturation', 1) * 1.16, 1.10)


if __name__ == '__main__':
    src, out = sys.argv[1:3]
    g = dict(exposure=1.25, contrast=1.08, saturation=1.04)
    j = sys.argv[3] if len(sys.argv) > 3 else os.path.join(os.path.dirname(src), 'arena.json')
    if os.path.exists(j):
        g = json.load(open(j))['grade']
    Image.fromarray((grade(read(src), g) * 255 + .5).astype('u1')).save(out, quality=93)
