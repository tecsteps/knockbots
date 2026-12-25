"""Writes the arena sidecar neon_heights.json: measured bake data plus the hand-written runtime.json.
    python3 spec.py BAKE_DIR"""
import json
import math
import os
import struct
import sys
out = sys.argv[1]
rt = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'runtime.json')))
a = json.load(open(f'{out}/arena.json'))
d = open(f'{out}/neon_heights.glb', 'rb').read()
g = json.loads(d[20:20 + struct.unpack('<I', d[12:16])[0]])


def light(l):
    n = [l['right'][1] * l['up'][2] - l['right'][2] * l['up'][1], l['right'][2] * l['up'][0] - l['right'][0] * l['up'][2], l['right'][0] * l['up'][1] - l['right'][1] * l['up'][0]]
    p, D = l['pos'], math.dist(l['pos'], (0, 1.2, 0))
    to = [(p[i] - (0, 1.2, 0)[i]) / D for i in range(3)]
    area = 4 * l['w'] * l['h']
    E = [round(c * area * abs(sum(x * y for x, y in zip(n, to))) / D ** 2, 3) for c in l['color']]
    return dict(rect=l, dir_to_light=[round(x, 4) for x in to], distance=round(D, 3), irradiance_at_chest=E)


tri, prims = {}, 0
for n in g['nodes']:
    if 'mesh' in n:
        P = g['meshes'][n['mesh']]['primitives']
        prims += len(P)
        tri[n['name']] = sum(g['accessors'][p['indices']]['count'] // 3 for p in P)
s = dict(name='neon_heights', units='metres, y up, camera on +z; light values are linear, scene-referred', engine_env='arena.json',
         exposure_ev=round(math.log2(a['grade']['exposure']), 3), grade=a['grade'], fog=a['fog'], key=light(a['key']), rim=dict(light(a['rim']), affects='fighters only'),
         probes=a['probes'], reflections=a['reflections'], lightmaps=a['lightmaps'], keymasks=a['keymasks'],
         dynamic_lights=rt['lights'], fx=rt['fx'], emissive=rt['emissive'], colour_script=rt['colour_script'], colour_script_blend_s=rt['colour_script_blend_s'],
         floor=rt['floor'], ambience=rt['ambience'],
         counts=dict(triangles=sum(tri.values()), by_node=tri, primitives=prims, materials=len(g['materials']), images=len(g['images'])))
json.dump(s, open(f'{out}/neon_heights.json', 'w'), indent=1, ensure_ascii=False)
print(json.dumps(s['counts']))
print('key/fill check', s['key']['irradiance_at_chest'], s['rim']['irradiance_at_chest'])
