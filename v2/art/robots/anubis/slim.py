"""Copy of the export for the cook, with the maps at the size they need: colour 2048 (limbs 1536), normal and ORM 1280 for trunk and
head (a), 1024 for the limbs (b), wear 512 (kbcook takes it from textures/ next to the file; it bakes the roughness at the
size of the normals, so both share one size). kbcook then snaps every map to 2040, 1020 or 510.
System python with Pillow:  python3 slim.py IN.glb OUT.glb"""
import io
import json
import os
import struct
import sys
from PIL import Image
SIZE = {'bc': 2048, 'nm': 1280, 'orm': 1280}
EXTRA = {'b_bc': 1536, 'b_nm': 1024, 'b_orm': 1024}
WEAR = 1024                                                  # the cracks are 6 mm wide: at 512 they blur


def main(a, b):
    d = open(a, 'rb').read(); n = struct.unpack_from('<I', d, 12)[0]; j = json.loads(d[20:20 + n]); blob = d[28 + n:]; V = j['bufferViews']; new = {}
    for im in j['images']:
        k = im['name'].replace('anubis_', ''); v = V[im['bufferView']]; o = v.get('byteOffset', 0); p = Image.open(io.BytesIO(blob[o:o + v['byteLength']]))
        s = EXTRA.get(k, SIZE.get(k.split('_')[-1], 9999))
        if p.width > s:
            q = p.resize((s, s), Image.LANCZOS if k.endswith('bc') else Image.BOX); f = io.BytesIO(); q.save(f, 'PNG'); new[im['bufferView']] = f.getvalue(); im['mimeType'] = 'image/png'
        print(k, p.size, '->', s if im['bufferView'] in new else 'same')
    t = os.path.join(os.path.dirname(os.path.abspath(b)), 'textures'); os.makedirs(t, exist_ok=True)
    for k in 'ab':
        Image.open(os.path.join(os.path.dirname(os.path.abspath(a)), 'textures', f'anubis_{k}_wm.png')).resize((WEAR, WEAR), Image.BOX).save(f'{t}/anubis_{k}_wm.png')
    out = bytearray()
    for i, v in enumerate(V):
        o = v.get('byteOffset', 0); x = new.get(i, blob[o:o + v['byteLength']]); v['byteOffset'], v['byteLength'] = len(out), len(x); out += x; out += b'\0' * (-len(out) % 4)
    j['buffers'][0]['byteLength'] = len(out); s = json.dumps(j, separators=(',', ':')).encode(); s += b' ' * (-len(s) % 4)
    open(b, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(s) + len(out)) + struct.pack('<I4s', len(s), b'JSON') + s + struct.pack('<I4s', len(out), b'BIN\0') + out)


if __name__ == '__main__':
    main(*sys.argv[1:3])
