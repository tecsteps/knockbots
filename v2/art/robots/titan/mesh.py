"""Cooks only his mesh into the engine; every picture stays the file it is (seconds instead of minutes).

    python3 mesh.py EXPORT WORK       -> engine/assets/fighters/titan.kbm with the texture names it had. After new pictures: cook.sh and engine/tools/sharp.py"""
import io, json, os, re, struct, subprocess, sys
from PIL import Image
E, W = map(os.path.abspath, sys.argv[1:3]); ENG = os.path.normpath(os.path.dirname(os.path.abspath(__file__)) + '/../../../engine'); os.makedirs(W + '/textures', exist_ok=True)
d = open(E + '/titan.glb', 'rb').read(); n = struct.unpack_from('<I', d, 12)[0]; j = json.loads(d[20:20 + n]); blob = d[28 + n:]; out = bytearray(); pic = {im['bufferView']: im for im in j['images']}
for i, v in enumerate(j['bufferViews']):
    o = v.get('byteOffset', 0); x = blob[o:o + v['byteLength']]
    if i in pic: f = io.BytesIO(); Image.open(io.BytesIO(x)).convert('RGB').resize((16, 16)).save(f, 'PNG'); x = f.getvalue()
    v['byteOffset'], v['byteLength'] = len(out), len(x); out += x; out += b'\0' * (-len(out) % 4)
for k in 'ab': Image.open(f'{E}/textures/titan_{k}_wm.png').resize((16, 16)).save(f'{W}/textures/titan_{k}_wm.png')
j['buffers'][0]['byteLength'] = len(out); s = json.dumps(j, separators=(',', ':')).encode(); s += b' ' * (-len(s) % 4)
open(W + '/titan.glb', 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(s) + len(out)) + struct.pack('<I4s', len(s), b'JSON') + s + struct.pack('<I4s', len(out), b'BIN\0') + out)
subprocess.run([ENG + '/build/kbcook', 'model', W + '/titan.glb', W + '/titan.kbm', '--mode', 'xuastc6', '--quality', '26'], check=True)
find = lambda b: [m for m in re.finditer(rb'titan_([cnoew])_[0-9a-f]{12}\.ktx2', b[:1 << 16])]; T = ENG + '/assets/fighters/titan.kbm'; old, new = open(T, 'rb').read(), bytearray(open(W + '/titan.kbm', 'rb').read()); a, b = find(old), find(bytes(new))
assert [m[1] for m in a] == [m[1] for m in b], ([m[0] for m in a], [m[0] for m in b])
for p, q in zip(a, b): new[q.start():q.end()] = p[0]
open(T, 'wb').write(new); print(T, len(old), '->', len(new), 'bytes')
