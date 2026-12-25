"""v2/tools/blender.sh v2/art/kit/tests/test_export.py [OUT_DIR]: clip and static export, read back from the GLB."""
import json, os, struct, sys, tempfile
import numpy as np
from kit import *
from kit import export, materials as MT, rig

out = (args() or [tempfile.mkdtemp()])[0]
os.makedirs(out, exist_ok=True)
fails = 0


def check(name, ok, info=''):
    global fails
    fails += not ok
    print('ok  ' if ok else 'FAIL', name, info)


def read(path):
    d = open(path, 'rb').read()
    n = struct.unpack('<I', d[12:16])[0]
    j, b = json.loads(d[20:20 + n]), d[28 + n:]

    def acc(i):
        a = j['accessors'][i]
        v = j['bufferViews'][a['bufferView']]
        c = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4, MAT4=16)[a['type']]
        t = {5126: '<f4', 5123: '<u2', 5125: '<u4', 5121: 'u1'}[a['componentType']]
        return np.frombuffer(b, t, a['count'] * c, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, c)
    return j, acc


reset()
S = Skeleton()
arm = S.armature('test')
rig.orthodox(arm, S)
rest = {b.name: b.matrix_basis.copy() for b in arm.pose.bones}


def stance():
    for b in arm.pose.bones:
        b.matrix_basis = rest[b.name].copy()


for name in ('boot_R', 'sig_ascension', 'idle'):
    with export.Clip(arm, name, length=96 if name == 'idle' else None) as c:
        stance(); c.key(0)
        arm.pose.bones['shin_R'].matrix_basis = arm.pose.bones['shin_R'].matrix_basis @ M(rot=(-40, 0, 0))
        c.key(c.timing[0] if c.timing else 48)
        stance(); c.key(c.length)
j, acc = read(export.clips(out + '/clips.glb', arm))
A = {a['name']: a for a in j['animations']}
check('clip names', set(A) == {'boot_R', 'sig_ascension', 'idle'}, sorted(A))
for n, frames in (('boot_R', 36), ('sig_ascension', 43), ('idle', 96)):
    a = A.get(n)
    if not a:
        continue
    end = max(acc(s['input']).max() for s in a['samplers'])
    start = min(acc(s['input']).min() for s in a['samplers'])
    check(f'{n} runs 0..{frames}/60 s', abs(end - frames / 60) < 1e-3 and abs(start) < 1e-6, (round(float(start), 4), round(float(end), 4)))
check('boot extras', [A['boot_R'].get('extras', {}).get('kb_' + k) for k in ('startup', 'active', 'duration')] == [12, 6, 36], A['boot_R'].get('extras'))
names = [n.get('name', '') for n in j['nodes']]
check('no helper bones', not [n for n in names if n.startswith('mch_')])
animated = {names[c['target']['node']] for a in j['animations'] for c in a['channels']}
driven = sorted(n for n in animated if n.startswith('act_') or '_twist_' in n or n.startswith('kneecap'))
print('driven bones with channels (the converter must drop them):', len(driven))
try:
    export.Clip(arm, 'jab_L', length=30)
    check('wrong length refused', False)
except ValueError:
    check('wrong length refused', True)

# static: axes, two UV sets, tangents
reset()
MT.palette('t')
g = Group().add(prism(ngon(4, .5), 2.0), 'steel')
ob = obj(g, 'arena_near_post', 'steel')
ob.location = (0, -3, 0)
import bpy
bpy.context.view_layer.update()
for uv in ('UVMap', 'light'):
    if uv not in ob.data.uv_layers:
        ob.data.uv_layers.new(name=uv)
j, acc = read(export.static(out + '/static.glb', [ob]))
p = j['meshes'][0]['primitives'][0]['attributes']
check('static attributes', {'POSITION', 'NORMAL', 'TEXCOORD_0', 'TEXCOORD_1'} <= set(p), sorted(p))
v = acc(p['POSITION'])
check('up is +Y', abs(v[:, 1].max() - 2) < .02, v.max(0).round(3).tolist())
n = next(n for n in j['nodes'] if n.get('name') == 'arena_near_post')
check('Blender -Y is +Z', abs(n.get('translation', [0, 0, 0])[2] - 3) < 1e-4, n.get('translation'))
# materials: colours survive the export
reset()
MT.palette('t', light=MT.glow((.1, .6, 1), 2.4), decal=MT.solid((.03, .04, .05), .5))
obs = [obj(Group().add(prism(ngon(4, .5), 1.0), s), s, s) for s in ('light', 'decal', 'glass')]
for o in obs:
    MT.flatten(o.data.materials[0])
j, acc = read(export.static(out + '/mats.glb', obs))
m = {q['name']: q for q in j['materials']}
check('glow colour', np.allclose(m['t_light'].get('emissiveFactor', (1, 1, 1)), (.1, .6, 1), atol=.01), m['t_light'].get('emissiveFactor'))
check('glow strength', abs(m['t_light']['extensions']['KHR_materials_emissive_strength']['emissiveStrength'] - 2.4) < .01)
check('decal colour', np.allclose(m['t_decal']['pbrMetallicRoughness'].get('baseColorFactor', (1, 1, 1, 1))[:3], (.03, .04, .05), atol=.01))
check('glass blends', m['t_glass'].get('alphaMode') == 'BLEND', m['t_glass'].get('alphaMode'))
print('ALL OK' if not fails else f'{fails} FAILED')
sys.exit(1 if fails else 0)
