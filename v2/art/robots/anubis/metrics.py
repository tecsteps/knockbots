"""Measure the exported asset (plain python3 with numpy, Pillow for WebP).

    python3 v2/art/robots/anubis/metrics.py [EXPORT_DIR]"""
import glob
import gzip
import io
import json
import os
import struct
import sys
import numpy as np
from PIL import Image

d = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'export')
raw = open(f'{d}/anubis.glb', 'rb').read()
n = struct.unpack('<I', raw[12:16])[0]
j = json.loads(raw[20:20 + n])
blob = raw[20 + n + 8:]
acc = j['accessors']
rows, area = {}, {}
for node in j['nodes']:
    if 'mesh' not in node:
        continue
    k = node.get('extras', {}).get('kb_module') or j['meshes'][node['mesh']].get('extras', {}).get('kb_module') or node['name']
    for p in j['meshes'][node['mesh']]['primitives']:
        if not k.startswith(('wound', 'cap', 'decal_flip')):
            q = acc[p['attributes']['POSITION']]
            w = j['bufferViews'][q['bufferView']]
            P = np.frombuffer(blob, 'f4', q['count'] * 3, w.get('byteOffset', 0) + q.get('byteOffset', 0)).reshape(-1, 3)
            q = acc[p['indices']]
            w = j['bufferViews'][q['bufferView']]
            I = np.frombuffer(blob, {5123: 'u2', 5125: 'u4'}[q['componentType']], q['count'], w.get('byteOffset', 0) + q.get('byteOffset', 0)).reshape(-1, 3)
            T = P[I]
            m = j['materials'][p['material']]['name']
            area[m] = area.get(m, 0) + float(np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1).sum() / 2)
        t, v = acc[p['indices']]['count'] // 3, acc[p['attributes']['POSITION']]['count']
        rows.setdefault(k, []).append((t, v, j['materials'][p['material']]['name'], sorted(p['attributes'])))
vis = {k: r for k, r in rows.items() if not k.startswith(('wound', 'cap', 'decal_flip'))}
tri = lambda R: sum(q[0] for r in R.values() for q in r)
ver = lambda R: sum(q[1] for r in R.values() for q in r)
print('modules', {k: sum(q[0] for q in r) for k, r in rows.items()})
print(f'visible: {tri(vis)} triangles, {ver(vis)} vertices, {sum(len(r) for r in vis.values())} draw calls; all: {tri(rows)} triangles, {ver(rows)} vertices')
print('skins', len(j['skins']), 'joints', len(j['skins'][0]['joints']), 'materials', [m['name'] for m in j['materials']], 'tangents on textured', all('TANGENT' in q[3] for r in rows.values() for q in r if '_a' in q[2] or '_b' in q[2]))
print('mch nodes', [x['name'] for x in j['nodes'] if 'mch_' in x.get('name', '')])
print(f'emissive share of the surface {sum(a for m, a in area.items() if "light" in m or "hot" in m) / sum(area.values()) * 100:.2f} %')
imgs = {im['bufferView'] for im in j.get('images', []) if 'bufferView' in im}
g = b''.join(blob[b.get('byteOffset', 0):b.get('byteOffset', 0) + b['byteLength']] for i, b in enumerate(j['bufferViews']) if i not in imgs)
print(f'GLB {len(raw) / 1e6:.1f} MB (images {sum(j["bufferViews"][i]["byteLength"] for i in imgs) / 1e6:.1f}); geometry {len(g) / 1e6:.2f} MB raw, {len(gzip.compress(g, 9)) / 1e6:.2f} MB gzip')
tot = 0
for f in sorted(glob.glob(f'{d}/textures/*.png')):
    im = Image.open(f).convert('RGB')
    b = io.BytesIO()
    im.save(b, 'WEBP', quality=82, method=4)
    tot += len(b.getvalue())
    print(f'  {os.path.basename(f)} {im.size[0]}x{im.size[1]} png {os.path.getsize(f) / 1e6:.2f} MB webp82 {len(b.getvalue()) / 1e6:.2f} MB')
print(f'textures as WebP q82: {tot / 1e6:.2f} MB')
for s in 'ab':
    try:
        w = np.asarray(Image.open(f'{d}/textures/anubis_{s}_wm.png').convert('RGB')) / 255
        o = np.asarray(Image.open(f'{d}/textures/anubis_{s}_orm.png').convert('RGB')) / 255
        print(f'  set {s}: baked paint coverage mean of painted texels {w[..., 2][w[..., 2] > .02].mean():.3f}')
    except FileNotFoundError:
        pass
