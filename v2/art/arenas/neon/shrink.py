"""Brings maps to the size their distance deserves (GPU memory and the 16 MB download limit). Safe to run twice.
Use 512, 1024 or 2048: kbcook stores 510, 1020 or 2040, anything between is scaled up again.
    python3 shrink.py TEX_DIR"""
import io
import json
import struct
import sys
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
SIZE = dict(sky_e=2048, signs_bc=1024, kit_e=1024, roof_bc=1024, roof_nm=512, roof_orm=512, wall_bc=1024, wall_nm=512, wall_orm=512, kit_nm=1024, kit_orm=512, floor_a_orm=1024, floor_b_orm=1024,
            galv_bc=512, galv_nm=512, galv_orm=512, steel_bc=512, steel_nm=512, steel_orm=512)
for k in 'abcd':
    SIZE.update({f'fac_{k}_nm': 512, f'fac_{k}_orm': 512})
for k in 'abcd':                                             # 2 to 7 texels per screen pixel at 2048 in the fight, intro and KO cameras
    SIZE.update({f'fac_{k}_bc': 1024, f'fac_{k}_e': 1024})


def area(a, w):
    """Box filter to width w for any ratio, keeps the aspect."""
    for ax, n in ((0, a.shape[0] * w // a.shape[1]), (1, w)):
        m = a.shape[ax]
        if m == n:
            continue
        c = np.concatenate([np.zeros_like(a.take([0], ax)), np.cumsum(a, ax, dtype='f8')], ax)
        x = np.arange(n + 1) * m / n
        i = np.minimum(x.astype(int), m - 1)
        t = (x - i).reshape([-1 if k == ax else 1 for k in range(a.ndim)])
        c = c.take(i, ax) * (1 - t) + c.take(i + 1, ax) * t
        a = (np.diff(c, axis=ax) * n / m)
    return a.astype('f4')


def fit(im, w, kind):
    """Box filter in the right space: colours in linear light, normals as vectors."""
    a = np.asarray(im.convert('RGB'), 'f4') / 255
    if kind in ('bc', 'e'):
        a = np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
    a = area(a, w)
    if kind == 'nm':
        n = a * 2 - 1
        a = n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-6) * .5 + .5
    elif kind in ('bc', 'e'):
        a = np.where(a <= .0031308, a * 12.92, 1.055 * np.maximum(a, 0) ** (1 / 2.4) - .055)
    return Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('u1'))


def glb(f):
    """The same sizes for the maps inside a finished GLB (its lightmap UVs belong to the bake, so no new export)."""
    d = open(f, 'rb').read()
    n = struct.unpack('<I', d[12:16])[0]
    j, b = json.loads(d[20:20 + n]), d[28 + n:]
    new = {}
    for i in j['images']:
        v = j['bufferViews'][i['bufferView']]
        im = Image.open(io.BytesIO(b[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']]))
        if SIZE.get(i['name'], 9999) < im.width:
            o = io.BytesIO()
            fit(im, SIZE[i['name']], i['name'].rsplit('_', 1)[1]).save(o, 'PNG')
            new[i['bufferView']] = o.getvalue()
    out = b''
    for k, v in enumerate(j['bufferViews']):
        q = new.get(k, b[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']])
        v['byteOffset'], v['byteLength'] = len(out), len(q)
        out += q + b'\0' * (-len(q) % 4)
    j['buffers'][0]['byteLength'] = len(out)
    t = json.dumps(j, separators=(',', ':')).encode()
    t += b' ' * (-len(t) % 4)
    open(f, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(t) + len(out)) + struct.pack('<I4s', len(t), b'JSON') + t + struct.pack('<I4s', len(out), b'BIN\0') + out)
    return len(new)


if __name__ == '__main__':
    T = sys.argv[1]
    for f, w in SIZE.items():
        im = Image.open(f'{T}/{f}.png')
        if im.width > w:
            fit(im, w, f.rsplit('_', 1)[1]).save(f'{T}/{f}.png')
            print(f, im.size, '->', w)
