"""Makes the shrine live: works on the GLB of build.py, needs only python3 with numpy.   life.py BAKE_DIR OUT_DIR
Vertex colour = node, light channel, amount and kind of sway (engine/src/life/format.h). The module name of a piece (site_.py)
decides what it does. Writes the tagged GLB and life.json."""
import json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '../neon/live'))
from glb import Glb
sys.path.insert(0, os.path.join(HERE, '..')); from figure import Figure, HX, thin
RAW, OUT = sys.argv[1:3]; NAME = 'sunset_shrine'; os.makedirs(OUT, exist_ok=True); WY = -6.0
LEAF, WAVE, BANNER, DRIFT = 5, 6, 7, 3
g = Glb(f'{RAW}/{NAME}.glb'); chans, cid, nodes, nid, paths, reacts, tracks = [], {}, [], {}, [], [], []
R = lambda p: [round(float(v), 4) for v in p]
def chan(n, script='steady', **k): cid[n] = len(chans); chans.append(dict(name=n, script=script, **k))
def node(n, kind, **k): nid[n] = len(nodes) + 1; nodes.append(dict(name=n, kind=kind, **k))
def on(ev, what, target='', **k): reacts.append(dict(on=ev, what=what, target=target, **k))
def turned(c, ry, p): a = math.radians(ry); return R((c[0] + p[0] * math.cos(a) + p[2] * math.sin(a), c[1] + p[1], c[2] - p[0] * math.sin(a) + p[2] * math.cos(a)))

# ------------------------------------------------------------------- light
chan('steady')
chan('sun', 'hum', level=1, hum=.13, humHz=.021)                              # thin cloud goes past the sun
chan('shaft', 'hum', parent='sun', hum=.35, humHz=.09)
chan('toro0', 'neon', hum=.10, humHz=2.3, stutter=19, every=70, dark=5, pos=[-4.25, 1.75, -5.75])
chan('toro1', 'tube', hum=.07, humHz=1.9, stutter=8, every=38, dark=7, pos=[4.55, 1.75, -5.85])
chan('lantern', 'hum', hum=.16, humHz=1.4); chan('boat', 'hum', hum=.22, humHz=1.1)
for i, (period, duty) in enumerate(((23.0, .34), (31.0, .22), (17.3, .16), (41.0, .30), (27.7, .12), (37.1, .26), (19.9, .20))): chan(f'mem{i}', 'blink', period=period, duty=duty, phase=round(i * .381966 % 1, 3))      # what is left in the batteries
chan('monk', 'blink', period=5.3, duty=.965)

# ------------------------------------------------------------------ movement
PAV = ((11.6, 0, -2.4), -24)
bell = turned(*PAV, (0, 3.5, 0)); ax = R((math.cos(math.radians(24)), 0, math.sin(math.radians(24))))      # swings along the beam
sw = R((-math.sin(math.radians(24)), 0, math.cos(math.radians(24))))
node('bell', 'swing', pivot=bell, axis=sw, amp=.006, period=3.1); node('beam', 'swing', pivot=turned(*PAV, (-1.7, 3.5, 0)), axis=sw, amp=.03, period=2.6)
for i, p in enumerate(((-2.05, 3.17, 1.85), (2.05, 3.17, 1.85), (-2.05, 3.17, -1.75))): node(f'lantern{i}', 'swing', pivot=turned(*PAV, p), axis=[.5, 0, 1], amp=.07, period=round(1.9 + .23 * i, 2), phase=round(.3 * i, 2))
for i, x in enumerate((-1.0, .1, 1.1)): node(f'chime{i}', 'swing', pivot=turned(*PAV, (x, 2.66, 1.60)), axis=[.3, 0, 1], amp=.16, period=round(.93 + .11 * i, 2), phase=round(.4 * i, 2))
node('rope', 'swing', pivot=[2.6, WY + 8.55, -52], axis=[1, 0, .1], amp=.02, period=5.7)
# the keeper: up and down behind the court, for ever
paths.append(dict(name='round', speed=.30, face=1, points=[[-3.1, 0, -5.3], [-.6, 0, -5.2], [2.6, 0, -5.35], [3.3, 0, -5.6], [2.8, 0, -6.0], [.4, 0, -6.1], [-1.3, 0, -5.8], [-3.2, 0, -5.55], [-3.1, 0, -5.3]]))
node('monk', 'travel', path='round', pivot=[0, 0, 0], phase=.22, gap=[0, 0]); node('monkhead', 'swing', parent='monk', pivot=[0, .9, 0], axis=[0, 1, 0], amp=.45, period=7.3); node('monkarm', 'swing', parent='monk', pivot=[0, .74, 0], axis=[0, 1, 0], amp=.42, period=1.7)
# a giant wades home. Its picture in the water is the same machine upside down, so its legs turn the other way.
WP = [[-240, 0, -262], [-120, 0, -250], [-20, 0, -232], [90, 0, -222], [230, 0, -212]]; paths.append(dict(name='home', speed=1.9, face=1, points=WP)); s = 1.12; wy = WY - .2
for m, k in (('walk', 1), ('down', -1)):
    y = lambda v: wy + v * s if k > 0 else 2 * WY - (wy + v * s); w = m + 'er'; node(w, 'travel', path='home', pivot=[0, 0, 0], gap=[0, 0], phase=.27, event='giant' if k > 0 else '', eventAt=200)
    for i, (x, z) in enumerate(((-4.6, -3.2), (4.6, -3.2), (-4.6, 3.2), (4.6, 3.2))):
        ph = (.0, .5, .5, .0)[i]; kx = x - .8 if x > 0 else x - 1.0; node(f'{m}{i}a', 'swing', parent=w, pivot=R((x * s, y(19.4), z * s)), axis=[0, 0, k], amp=.20, period=7.6, phase=ph); node(f'{m}{i}b', 'swing', parent=f'{m}{i}a', pivot=R((kx * s, y(11.2), z * s)), axis=[0, 0, k], amp=.13, period=7.6, phase=round((ph + .22) % 1, 2))
# its calf wades in a ring on the near water and shows itself whole in the opening of the gate
CP = [[-34, 0, -84], [-12, 0, -74], [4, 0, -72], [20, 0, -78], [27, 0, -91], [21, 0, -107], [0, 0, -117], [-26, 0, -112], [-39, 0, -98], [-34, 0, -84]]; paths.append(dict(name='ring', speed=1.3, face=1, points=CP)); s = .40; wy = WY - .1
for m, k in (('walkc', 1), ('downc', -1)):
    y = lambda v: wy + v * s if k > 0 else 2 * WY - (wy + v * s); node(m, 'travel', path='ring', pivot=[0, 0, 0], gap=[0, 0], phase=.10)
    for i, (x, z) in enumerate(((-4.6, -3.2), (4.6, -3.2), (-4.6, 3.2), (4.6, 3.2))):
        ph = (.0, .5, .5, .0)[i]; kx = x - .8 if x > 0 else x - 1.0; node(f'{m}{i}a', 'swing', parent=m, pivot=R((x * s, y(5.4), z * s)), axis=[0, 0, k], amp=.24, period=2.0, phase=ph); node(f'{m}{i}b', 'swing', parent=f'{m}{i}a', pivot=R((kx * s, y(1.98), z * s)), axis=[0, 0, k], amp=.16, period=2.0, phase=round((ph + .22) % 1, 2))
# birds of tin: pass by on their own now and then, and leave the gate when something falls hard
for i in range(9):
    x0, y0, z0 = 2.6 - 8 + 2.0 * i, WY + 13.4 + .3 * math.sin(i * 2), -52.5; side = -1 if i % 3 else 1; q = lambda t, h, d: [round(x0 + side * t, 2), round(y0 + h + math.sin(i * 1.7 + t) * .8, 2), round(z0 + d, 2)]
    paths.append(dict(name=f'flight{i}', speed=round(7.5 + .35 * (i % 4), 2), face=1, points=[[x0, y0 - .6, z0]] + [q(3, 2.0, 2), q(9, 4.2, 7), q(18, 5.0, 9), q(29, 3.6, 2), q(42, 4.6, -14), q(60, 7, -40), q(85, 11, -80)]))
    node(f'bird{i}', 'travel', path=f'flight{i}', pivot=[0, 0, 0], gap=[70, 70.001], phase=round(17 + .22 * i, 2), event='birds' if i == 0 else '', eventAt=1)
    for w, sg in (('a', -1), ('b', 1)): node(f'bird{i}{w}', 'swing', parent=f'bird{i}', pivot=[0, .05, .05 * sg], axis=[1, 0, 0], amp=.8 * sg, period=round(.30 + .013 * i, 3), phase=round(i * .17 % 1, 2))
    on('ko', 'go', f'bird{i}', delay=round(.15 + .07 * i, 2)); on('slam', 'go', f'bird{i}', least=1.1, delay=round(.2 + .09 * i, 2))
# ------------------------------------------------------- the fight is felt here
for i in range(3): on('slam', 'swing', f'lantern{i}', least=.6, amount=.22, seconds=2.4); on('ko', 'swing', f'lantern{i}', amount=.4, seconds=3.5); on('hit', 'swing', f'chime{i}', least=.9, amount=.5, seconds=1.6); on('slam', 'swing', f'chime{i}', amount=.8, seconds=2.2)
on('ko', 'swing', 'beam', amount=.5, seconds=1.6); on('ko', 'swing', 'bell', amount=.10, seconds=5, delay=.65); on('slam', 'swing', 'bell', least=1.0, amount=.03, seconds=4)
on('ko', 'gust', amount=1.0, seconds=6, delay=.3); on('slam', 'gust', least=1.2, amount=.35, seconds=2.5); on('victory', 'gust', amount=.7, seconds=7, delay=1)
for t in ('toro0', 'toro1'): on('slam', 'dip', t, least=.8, amount=.8, seconds=.35); on('ko', 'dip', t, amount=1.0, seconds=.9)
for i in range(7): on('ko', 'dip', f'mem{i}', amount=-1.6, seconds=2.2, delay=round(.5 + .13 * i, 2))      # for a moment they all look up
# --------------------------------------- two walk over the pier to the gate and back again
def move(n, keys, period, phase=0): tracks.append(dict(node=n, period=round(period, 3), phase=round(phase, 4), keys=[[round(float(q), 4) if i != 5 else int(q) for i, q in enumerate(k)] for k in keys]))
PA, PB = np.array((43, WY + .83, -65.7)), np.array((11.6, WY + .83, -57.05)); D = PB - PA; LEN = float(np.hypot(D[0], D[2])); D = D / LEN; SIDE = np.array((-D[2], 0, D[0])); HEAD = math.degrees(math.atan2(D[0], D[2]))
for k, (v, two, phase, kw) in enumerate(((.92, 1.34, .30, dict(carry=[(-.30, .82, .20), (.27, 1.02, .36)], lean=.08, lift=.12)), (.74, 1.52, .93, dict(carry=[(-.20, 1.16, .22), (.30, .92, .24)], lean=.24, lift=.10, bounce=.028)))):
    f = Figure(f'pil{k}', PA, HEAD, 1.12 - .08 * k); f.nodes(node, 'track'); r = .42; off = .42; way = []; t = 0      # there on one side, back on the other, a small turn at both ends
    for leg in (1, -1):
        a, b = (0, LEN) if leg > 0 else (LEN, 0); way += [(t, a, off * leg, 0 if leg > 0 else math.pi)]; t += LEN / v; way += [(t, b, off * leg, 0 if leg > 0 else math.pi)]
        for i in range(1, 9): w = i / 8 * math.pi; t += off * math.pi / 8 / v; way += [(t, b + leg * off * math.sin(w), off * leg * math.cos(w), (0 if leg > 0 else math.pi) + w)]
    way.pop(); way.append((t, 0, off, 2 * math.pi)); f.walk(move, v / f.s, two, **kw)
    move(f.n, [[q[0], *((D * q[1] + SIDE * q[2]) * (1, 0, 1)), q[3], 0] for q in way], t, phase); print(f.n, 'round', round(t, 1), 's', f.keys, 'keys')
    on('ko', 'pose', f'pil{k}_head', amount=(-.9, .9)[k], seconds=5, delay=.3 + .2 * k); on('ko', 'pose', f'pil{k}_up0', amount=-1.5, seconds=3.5, delay=.5 + .3 * k); on('slam', 'swing', f'pil{k}_nod', least=.8, amount=.16, seconds=.8)
# ------------------------------------------------------------ out on the water
kinds = [dict(name='boat', module='live@boat', length=.7, radius=1.8, speed=1, weight=1)]
lanes = [{'from': [9.5, WY, -58], 'to': [-34, WY, -175], 'speed': .75, 'gap': 9, 'wander': 3.0, 'spread': .2, 'walk': 1, 'fade': 6, 'kinds': ['boat']}, {'from': [6, WY, -60], 'to': [30, WY, -190], 'speed': .6, 'gap': 12, 'wander': 4, 'spread': .2, 'walk': 1, 'fade': 6, 'kinds': ['boat']},
         {'from': [-2, WY, -56], 'to': [-40, WY, -84], 'speed': .5, 'gap': 10, 'wander': 2, 'spread': .2, 'walk': 1, 'fade': 5, 'kinds': ['boat']}]
vents = [dict(pos=[-2.05, .5, -6.05], size=.35, height=1.7, rate=16, opacity=.13)]

# ------------------------------------------------------------------- tagging
def of(mod):
    """module -> node, channel"""
    if mod.startswith('move_'):
        n = mod[5:]
        if n == 'monkeye': return nid['monkhead'], cid['monk']
        if n.startswith('lantern'): return nid[n], cid['lantern']
        return nid[n], 0
    if mod.startswith('down_'): n = mod[5:]; return nid[n.replace('walk', 'down')], 0
    if mod.startswith('eye_'): return 0, cid['mem' + mod[4:]]
    if mod == 'lamp_shaft': return 0, cid['shaft']
    if mod.startswith('lamp_'): return 0, cid[mod[5:]]
    if mod.startswith('live@boat'): return 0, cid['boat']
    return 0, 0
def sway(mod, mat, P, uv):
    n = len(P); a, k = np.zeros(n), np.zeros(n)
    if mod.startswith('leaf'): v = uv[:, 1] % .5 * 2; a[:] = np.where(v > .5, 1.0, .45); k[:] = LEAF      # glTF: v grows downwards, the tip of a spray hangs
    elif mod == 'cloth_bib': a[:] = np.clip((.62 - (P[:, 1] % 1.0)) * 1.4, 0, .25); k[:] = BANNER
    elif mod.startswith('cloth_banner'): x = (P[:, 0] - P[:, 0].min()) / np.ptp(P[:, 0]); y = (P[:, 1].max() - P[:, 1]) / np.ptp(P[:, 1]); a[:] = np.clip(x * .75 + .25 * y, 0, 1) * np.clip(y * 5, 0, 1); k[:] = BANNER
    elif mod == 'cloth_shide': a[:] = np.where(uv[:, 1] > np.median(uv[:, 1]), 1, .0); k[:] = BANNER
    elif mod == 'mist': a[:] = .9; k[:] = DRIFT
    elif mod in ('far', 'below') or mod.startswith('down_'):
        low = P[:, 1] < WY - .05; a[low] = np.clip((WY - P[low, 1]) / 12, 0, 1); k[low] = WAVE
        if mat.endswith('conifer'): up = ~low; a[up] = np.where(uv[up, 1] < .5, .8, 0); k[up] = LEAF
    return a, k
def shade(p, low=.48):      # how much of the crown lies between a spray and the light: second UV, x = 0 open, 1 deep inside
    P = p['POSITION'].astype('f8'); C = P[:len(P) // 4 * 4].reshape(-1, 4, 3).mean(1); q = np.zeros(len(P))
    for d, w in (((-.850, .262, -.455), .55), ((0, 1, 0), .45)):
        d = np.array(d); v = C[None] - P[:, None]; t = v @ d; off = np.linalg.norm(v - t[..., None] * d, axis=2); size = np.ptp(P, 0).max(); q += w * ((t > .05 * size) * np.exp(-(off / (.07 * size)) ** 2)).sum(1)
    k = np.clip(q / np.percentile(q, 72), 0, 1) ** .8; k = np.clip(low + (1 - low) * k + np.random.default_rng(8).normal(0, .13, len(P) // 4 + 1).repeat(4)[:len(P)], .12, 1); p['TEXCOORD_1'] = np.stack((k, 0 * k), 1).astype('f4'); print('crown shade, mean', round(float(k.mean()), 2))
def rounded(p):
    """A tree is two crossed cards. Their normals go round the trunk like those of a cone, so the light runs over the whole tree and no card is lit as one flat piece.
    The engine turns the normal of a thin card on its back; the camera only ever sees one side of these, so that side is worked out here."""
    P = p['POSITION'].astype('f8'); I = p['idx'].reshape(-1, 3); fn = np.zeros_like(P); f = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]])
    for k in range(3): np.add.at(fn, I[:, k], f)
    q = np.zeros(len(P), 'i4') - 1; q[I[::2].ravel()] = np.arange(len(I) // 2).repeat(3); q[I[1::2].ravel()] = np.arange(len(I) // 2).repeat(3); m = q.max() + 1; C = np.stack([np.bincount(q, P[:, i], m) / np.maximum(np.bincount(q, minlength=m), 1) for i in range(3)], 1)[q]
    out = P - C; out[:, 1] = 0; out /= np.linalg.norm(out, axis=1, keepdims=True) + 1e-9; see = np.array((0, 2.3, 7.0)) - P; see[:, 1] = 0; see /= np.linalg.norm(see, axis=1, keepdims=True); up = np.where(P[:, 1] < WY - .05, -1, 1) * np.where(np.abs(P[:, 1] - WY) > np.abs(C[:, 1] - WY), .75, .12)      # brighter head, darker foot; upside down in the lake
    ang = np.round(np.arctan2(out[:, 0], out[:, 2]) * 8 / np.pi) * np.pi / 8; out = np.stack((np.sin(ang), 0 * ang, np.cos(ang)), 1); see = np.round(see * 6) / 6      # few different directions: small file
    N = out * .95 + see * .55; N[:, 1] = up; N /= np.linalg.norm(N, axis=1, keepdims=True); p['NORMAL'] = (N * np.where((fn * (np.array((0, 2.3, 7.0)) - P)).sum(1) >= 0, 1, -1)[:, None]).astype('f4')
for q in g.mats:      # wet rock of the hill: the stone of the lanterns, much darker
    if q['name'].endswith('_crag'): q['pbrMetallicRoughness']['baseColorFactor'] = [.80, .78, .74, 1]; q['normalTexture']['scale'] = 1.4; q['pbrMetallicRoughness'].pop('metallicRoughnessTexture', 0); q.pop('occlusionTexture', 0); q['pbrMetallicRoughness'].update(roughnessFactor=.88, metallicFactor=0)      # its shade is in the picture: no third one
    if q['name'].endswith('_leaves'): q['pbrMetallicRoughness']['baseColorFactor'] = [.80, .74, .66, 1]
    if q['name'].endswith('_conifer'): q['pbrMetallicRoughness']['baseColorFactor'] = [.80, .82, .84, 1]
for q in g.mats:      # clouds glow in their own colour: one picture is enough, not the same one twice
    if q['name'].endswith('_clouds'): del q['emissiveTexture']; q.pop('emissiveFactor'); q['pbrMetallicRoughness']['baseColorFactor'] = [1.75, 1.75, 1.75, 1]
for n in g.nodes:      # the dome of the sky has no use for normals: without them its corners weld
    if n['d'].get('extras', {}).get('kb_module') == 'air':
        for p in n['prims']: p['NORMAL'][:] = (0, 1, 0)
for n in g.nodes:
    e = n['d'].setdefault('extras', {}); mod = e.get('kb_module', ''); nd, ch = of(mod)
    if mod.startswith('leaf'):      # a crown is lit as one body: normals point out of it, each spray a little off
        for p in n['prims']: P = p['POSITION']; c = np.median(P, 0) - [0, .6, 0]; r = np.random.default_rng(3).normal(0, .28, (len(P) // 4 + 1, 3)).repeat(4, 0)[:len(P)]; N = (P - c) / np.ptp(P, 0) * 2 + r; p['NORMAL'] = (N / np.linalg.norm(N, axis=1, keepdims=True)).astype('f4'); shade(p, .74 if mod == 'leaf1' else .48)      # the right one stands in the full sun
    for p in n['prims']:
        if g.mats[p['mat']]['name'].endswith('conifer') and len(p['idx']) % 6 == 0: rounded(p)
    if mod.startswith('live@'): e['kb_life'] = 1
    for p in n['prims']:
        a, k = sway(mod, g.mats[p['mat']]['name'], p['POSITION'], p.get('TEXCOORD_0')); t = np.zeros((len(p['POSITION']), 4), 'u1'); t[:, 0], t[:, 1], t[:, 2], t[:, 3] = nd, ch, np.round(a * 255), k; p['life'] = t
    if t.any(): e['kb_life'] = 1
    if mod.startswith(('move_', 'down_')): e['kb_module'] = 'move_all'
    elif mod.startswith(('eye_', 'cloth_', 'lamp_toro')): e['kb_module'] = 'cloth_all'
    elif mod.startswith('leaf'): e['kb_module'] = 'leaves'
# One node per material for all that lives: the vertex colour tells the pieces apart, so few draws are needed.
for module in ('move_all', 'cloth_all', 'leaves'):
    ns = [n for n in g.nodes if n['d']['extras'].get('kb_module') == module]; by = {}
    for n in ns:
        for p in n['prims']: by.setdefault(p['mat'], []).append(p)
    out = []
    for mat, ps in by.items():
        base = np.cumsum([0] + [len(p['POSITION']) for p in ps]); keys = [k for k in ('POSITION', 'NORMAL', 'TEXCOORD_0', 'life') + (('TEXCOORD_1',) if module == 'leaves' else ()) if all(k in p for p in ps)]
        out.append(dict(mat=mat, idx=np.concatenate([p['idx'] + b for p, b in zip(ps, base)]), **{k: np.concatenate([p[k] for p in ps]) for k in keys}))
    ns[0]['prims'] = out
    for n in ns[1:]: n['prims'] = [dict(idx=np.zeros(0, 'u4'), mat=0)]
plain = {i for i, q in enumerate(g.mats) if 'baseColorTexture' not in q['pbrMetallicRoughness'] and 'emissiveTexture' not in q and not q['name'].endswith(('_lake', '_paving'))}
for n in g.nodes:      # no picture, no need for its coordinates: more corners weld, the file gets smaller
    for p in n['prims']:
        if p['mat'] in plain and 'TEXCOORD_0' in p: p['TEXCOORD_0'][:] = 0
g.save(f'{OUT}/{NAME}.glb')
x0, x1, z0, z1 = -14.2, 15.5, -6.5, 10.0
masks = json.load(open(f'{RAW}/arena.json')).get('keymasks', [])
L = dict(seed=5, wind=[.85, 0, .30], prewarm=80, sky=.0011, nodes=nodes, paths=paths, channels=chans, kinds=kinds, lanes=lanes, vents=vents, tracks=tracks, sun='sun', gust=.75, moving=2 if len(masks) > 2 else -1, fogSun=[.42, .185, .055], fogSunPower=10,
         floorMap=R((-x0 / (x1 - x0), 1 / (x1 - x0), -z0 / (z1 - z0), 1 / (z1 - z0))) if masks else [0, 0, 0, 0], reacts=reacts,
         groups=[dict(name='toro0', channel='toro0', point=0, color=[0, 0, 0], scale=1), dict(name='toro1', channel='toro1', point=1, color=[0, 0, 0], scale=1)],
         litter=dict(count=900, motes=260, area=[-13, -6.3, 14, 6.5], trees=[[-8.6, 5.0, -8.0, 2.8], [8.4, 5.2, -5.9, 2.4]], size=.075, wind=1, lying=.86, colors=[[.50, .17, .022], [.58, .25, .030], [.62, .34, .045], [.36, .10, .022], [.44, .035, .020], [.40, .20, .05]]))
json.dump(L, open(f'{OUT}/life.json', 'w'), indent=0); print(len(nodes), 'nodes', len(chans), 'channels', len(reacts), 'reactions')
