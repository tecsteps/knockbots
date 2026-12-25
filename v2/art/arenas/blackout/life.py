"""Makes the hall live: on the GLB of build.py, needs only python3 with numpy.   life.py BAKE_DIR OUT_DIR
Vertex colour = node, emissive channel, sway amount, kind of sway (engine/src/life/format.h). Which piece belongs to which
node and channel follows from its module name. Writes the tagged GLB, life.json and the share of the emergency lamp."""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '../neon/live'))
from glb import Glb
RAW, OUT = sys.argv[1:3]; NAME = 'blackout'; os.makedirs(OUT, exist_ok=True)
g = Glb(f'{RAW}/{NAME}.glb'); chans, cid, nodes, nid = [], {}, [], {}
def chan(n, script='steady', **k): cid[n] = len(chans); chans.append(dict(name=n, script=script, **k))
def node(n, kind, **k): nid[n] = len(nodes) + 1; nodes.append(dict(name=n, kind=kind, **k))
chan('steady')
# The lamp over the far gate: dark most of the time, then it strikes, burns some seconds and dies again.
chan('alarm', 'neon', hum=.10, humHz=1.3, stutter=3.5, every=7, dark=15, big=1, event='alarm', pos=[0, 7.3, -65.6])
# Eyes open, look, close. Periods without a common beat, so never two hands on one clock.
for i, (c, period, duty) in enumerate(zip('abcdefghij', (13.1, 17.3, 23.9, 19.7, 29.3, 9.7, 11.9, 21.1, 26.3, 31.7), (.34, .26, .40, .30, .34, .42, .36, .5, .4, .28))): chan('eyes_' + c, 'blink', period=period, duty=duty, phase=round((i * .381966) % 1, 3))
for i, (period, duty) in enumerate(((27.0, .30), (18.5, .45), (33.0, .5), (39.0, .3), (22.0, .36))): chan(f'robot{i}', 'blink', period=period, duty=duty, phase=round((.17 + i * .27) % 1, 3))
chan('crawler', 'hum', hum=.12, humHz=.7)
for i, (p, t) in enumerate((((-3.75, 1.2, -12.9), 11), ((3.3, 1.6, -9.3), 17), ((2.9, 1.6, -22), 13), ((-13.7, 6.3, -9.4), 19), ((-12.6, 1.2, .2), 15))): node(f'head{i}', 'swing', pivot=p, axis=[0, 1, 0], amp=.55, period=t, phase=round(i * .3 % 1, 2))
node('hook', 'swing', pivot=[2.6, 10.6, -16.6], axis=[.4, 0, 1], amp=.030, period=5.0)
node('cable', 'swing', pivot=[-4.4, 9.4, -9.8], axis=[1, 0, .5], amp=.05, period=4.3, phase=.4)
for i, (x, z) in enumerate(((-2.6, -7.0), (3.0, -20.0), (3.2, -6.6))): node(f'shade{i}', 'swing', pivot=[x, 13.6, z], axis=[1, 0, .7 * (-1) ** i], amp=(.04, .03, .022)[i], period=round(4.7 + i * .4, 2), phase=i * .37)
for i, (x, z) in enumerate(((-4.6, -10.0), (.6, -8.7), (5.2, -11.4))): node(f'drum{i}', 'swing', pivot=[x, .1, z], axis=[1, 0, .4], amp=.10, period=round(3.1 + i * .7, 2), phase=i * .3)
node('fan', 'spin', pivot=[9.4, 6.9, -65.55], axis=[0, 0, 1], period=9)
paths = [dict(name='sweep', speed=.62, face=0, points=[[-15, 0, -10.6], [-3.0, 0, -10.9], [.2, 0, -10.6], [3.6, 0, -10.6], [15, 0, -10.9]])]
node('crawler', 'travel', path='sweep', pivot=[-15, 0, -10.6], gap=[12, 34], phase=4, event='crawler', eventAt=12)
for i in range(6):
    x, y, z = -30.0, round(7.2 + .5 * float(np.sin(i * 2.1)), 3), round(-9.5 - 1.3 * i, 2)
    paths.append(dict(name=f'flight{i}', speed=8.5 + .4 * i, face=1, points=[[x, y, z], [-14 + i, y + .6, z + .5], [-4 + i * .8, y - 1.1 + .2 * i, z + 2.4], [6 + i * .5, y + .4, z + .3], [16, y + 1.5, z - 3], [34, y + 2, z - 4]]))
    node(f'bat{i}', 'travel', path=f'flight{i}', pivot=[x, y, z], gap=[31, 31.001], phase=round(9 + .35 * i, 2), event='bats' if i == 0 else '', eventAt=20)
    for w, s in (('a', -1), ('b', 1)): node(f'bat{i}{w}', 'swing', parent=f'bat{i}', pivot=[x, y + .01, z + .02 * s], axis=[1, 0, 0], amp=.85 * s, period=round(.21 + .013 * i, 3), phase=round(i * .17 % 1, 2))

def of(module):
    if module.startswith('eyes_'): return 0, cid[module]
    if module.startswith('glow_'): return 0, cid['steady']      # the far lights never change
    if module == 'lamp_alarm': return 0, cid['alarm']
    if module.startswith('move_headeye'): i = module[12:]; return nid['head' + i], cid['robot' + i]
    if module == 'move_crawlereye': return nid['crawler'], cid['crawler']
    if module.startswith('move_'): return nid[module[5:]], 0
    return None
def lit_air(p, near=False):      # strength (u) -> normal: the engine fades such a card with smoothstep(0, .55, |n . v|)
    P = p['POSITION'].astype('f8'); s = np.clip(p['TEXCOORD_0'][:, 0], 0, 1); x = np.linspace(0, 1, 512); e = np.interp(s, x * x * (3 - 2 * x), x * .56)
    see = np.array((0, 2.3, 7.0)) - P; see /= np.linalg.norm(see, axis=1, keepdims=True); t = np.cross(see, (1.0, 0, 0) if near else (0, 1.0, 0)); t /= np.linalg.norm(t, axis=1, keepdims=True); p['NORMAL'] = (see * e[:, None] + t * np.sqrt(1 - e * e)[:, None]).astype('f4')
for n in g.nodes:
    if n['d'].get('extras', {}).get('kb_module', '').startswith('glow_'):
        for p in n['prims']:
            if g.mats[p['mat']]['name'].endswith('air'): lit_air(p, 'near' in n['d']['extras']['kb_module'])      # near cards lean up and down: the camera goes sideways past them, and their edge must stay dark
for n in g.nodes:
    e = n['d'].setdefault('extras', {}); mod = e.get('kb_module', ''); k = of(mod)
    if k is None: continue
    e['kb_life'] = 1
    if mod.startswith('move_'): e['kb_module'] = 'move_all'      # one module: all of it is small, none of it is culled
    if mod.startswith('eyes_'): e['kb_module'] = 'eyes'
    for p in n['prims']: a = np.zeros((len(p['POSITION']), 4), 'u1'); a[:, 0], a[:, 1] = k; p['life'] = a
for q in g.mats:                                   # red of the floor pictures is the water map, not occlusion
    if q['name'].endswith(('_deck', '_flood')) and 'occlusionTexture' in q: q['occlusionTexture']['strength'] = 0
# One node per material for everything that lives: the vertex colour tells the pieces apart, so the renderer needs few draws.
for module in ('move_all', 'eyes'):
    ns = [n for n in g.nodes if n['d']['extras'].get('kb_module') == module]; by = {}
    for n in ns:
        for p in n['prims']: by.setdefault(p['mat'], []).append(p)
    out = []
    for mat, ps in by.items():
        base = np.cumsum([0] + [len(p['POSITION']) for p in ps]); keys = [k for k in ('POSITION', 'NORMAL', 'TEXCOORD_0', 'life') if all(k in p for p in ps)]
        out.append(dict(mat=mat, idx=np.concatenate([p['idx'] + b for p, b in zip(ps, base)]), **{k: np.concatenate([p[k] for p in ps]) for k in keys}))
    ns[0]['prims'] = out
    for n in ns[1:]: n['prims'] = [dict(idx=np.zeros(0, 'u4'), mat=0)]
g.save(f'{OUT}/{NAME}.glb')
L = dict(seed=11, wind=[.12, 0, .05], rain=.035, prewarm=0, nodes=nodes, paths=paths, channels=chans)
if os.path.exists(f'{RAW}/probes_red.npy'):       # what the lamp adds to the probes, one number per coefficient, times its colour
    a = np.load(f'{RAW}/probes_red.npy').reshape(-1, 4, 3); col = a[:, 0].mean(0); col = col / col.max(); share = (a * col).sum(-1) / (col * col).sum(); share.astype('<f4').tofile(f'{OUT}/share_sh.bin')
    L['shares'] = dict(probes='share_sh.bin', scale=1); L['groups'] = [dict(name='alarm', channel='alarm', point=0, color=[round(float(v), 5) for v in col], scale=1)]
else: L['groups'] = [dict(name='alarm', channel='alarm', point=0, color=[0, 0, 0], scale=1)]
json.dump(L, open(f'{OUT}/life.json', 'w'), indent=0); print(len(nodes), 'nodes', len(chans), 'channels')
