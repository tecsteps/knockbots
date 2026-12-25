"""Makes the baked arena live. Works on the finished GLB, needs only python3 with numpy.

    python3 live.py PACKED_DIR TEX_DIR [RAW_BAKE_DIR]      PACKED_DIR: result of pack.py; RAW_BAKE_DIR: shares.json and *_share* of live/bake.py
Writes neon_heights_live.glb, life.json and arena_live.json next to the bake (the originals stay).

    vertex colour = node, emissive channel, amount or window seed, kind of sway      (engine/src/life/format.h)

It finds things by what they are (picture cell, place), not by index, so it can run on any later bake.
"""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from glb import Glb, comps
OUT, TEX = sys.argv[1:3]; RAW = sys.argv[3] if len(sys.argv) > 3 else OUT; NAME = 'neon_heights'
g = Glb(f'{OUT}/{NAME}.glb'); KC = json.load(open(f'{TEX}/kit.json'))['cells']; SG = json.load(open(f'{TEX}/signs.json'))['cells']
R = np.random.default_rng(77); STREET, A = -24.0, np.radians(-6.0)
CABLE, CLOTH, DRIFT, TINT = 1, 2, 3, 4
MAT = {m['name'][len(NAME) + 1:]: i for i, m in enumerate(g.mats)}

def world(p):                                                # street axes to world
    x, y, z = p; z += 50; return [round(float(v), 4) for v in (x * np.cos(A) + z * np.sin(A), y, -50 - x * np.sin(A) + z * np.cos(A))]
def street(P):
    x, z = P[..., 0], P[..., 2] + 50; return np.stack([x * np.cos(A) - z * np.sin(A), P[..., 1], x * np.sin(A) + z * np.cos(A) - 50], -1)
def cell(C, u, v):
    for n, c in C.items():
        if c[0] - 1e-3 <= u <= c[2] + 1e-3 and c[1] - 1e-3 <= v <= c[3] + 1e-3: return n

# -------------------------------------------------------------- channels, nodes
chans, cid, nodes, nid = [], {}, [], {}
def chan(name, script='steady', **k):
    if name not in cid: cid[name] = len(chans); chans.append(dict(name=name, script=script, **k))
    return cid[name]
def node(name, kind, **k): nid[name] = len(nodes) + 1; nodes.append(dict(name=name, kind=kind, **k)); return nid[name]
r3 = lambda v: [round(float(x), 3) for x in v]
chan('steady')
chan('nh07', 'neon', hum=.03, humHz=.4, stutter=44, every=95, dark=4.5, big=1, event='sign_nh07', pos=[-10.25, 4.3, -3.5])
chan('takane', 'neon', hum=.035, humHz=.9, stutter=19, every=70, dark=5, big=1, event='sign_takane', pos=[11, 6.3, -5.6])
for i in range(3): chan(f'aviation{i}', 'blink', period=2.4, duty=.5, phase=.37 * i)
for i in range(8): chan(f'rim{i}', 'chase', period=5, index=i, count=8, duty=.45, dark=.30)
chan('spokes', 'hum', hum=.16, humHz=.13, level=.50); chan('lead', 'hum', hum=.10, humHz=.13, level=1.25)      # every fourth spoke is brighter, so the eye can follow the turning
for n in ('main', 'walk'):
    for c in ('red', 'amber', 'green'): chan(f'{n}_{c}')
HERO = dict(kazemi=dict(every=80, dark=6, stutter=32), aoi=dict(every=120, dark=7, stutter=68), tsuki=dict(every=100, dark=5, stutter=41), yakou=dict(every=110, dark=6, stutter=51), karaoke=dict(every=130, dark=5, stutter=85),
            men=dict(every=85, dark=4, stutter=34), hotel=dict(every=120, dark=6, stutter=44))
pool = [chan(f'pool{i}', 'neon', hum=.04, humHz=.3 + .07 * i, phase=i * .13, stutter=90 + 9 * i, every=70 + 9 * i, dark=4) for i in range(10)]

signs = []                                                   # (centre, size, channel)
def sign_channel(name, c, size):
    """One script per sign: what kind of lamp it is decides how it behaves."""
    near = c[2] > -60; key = f'{name}@{int(round(c[0]))},{int(round(c[2]))}'
    for k, (p, s, ch) in enumerate(signs):
        if abs(p[0] - c[0]) < .3 and abs(p[1] - c[1]) < .3 and abs(p[2] - c[2]) < 1.2: return ch      # its other face
    s = street(np.array(c, 'f8')); pos = r3(c)
    if near and name == 'noktura': ch = chan(name, 'hum', parent='takane', hum=.03, humHz=.5)      # one circuit: the big sign out of the picture throws the magenta light, so the one in the picture goes with it
    elif near and name in HERO: ch = chan(name, 'neon', hum=.03, humHz=.5, phase=round(R.random(), 3), big=1, event='sign_' + name, pos=pos, **HERO[name])
    elif name in ('live', 'calm'): ch = chan('screen_' + name, 'screen', hum=.10, humHz=.35, level=1)
    elif name == 'cross': ch = chan(key, 'chase', period=2.6, duty=.5, dark=.35, phase=round(R.random(), 3))
    elif name == 'ticker': ch = chan(key, 'screen', hum=.12, humHz=1.1)
    elif abs(s[0]) < 22 and -240 < s[2] < -56 or near: ch = chan(key, 'neon', hum=.03, humHz=round(R.uniform(.3, .9), 2), phase=round(R.random(), 3), stutter=round(R.uniform(160, 420)), every=round(R.uniform(90, 260)), dark=round(R.uniform(2.5, 8), 1), event='tube' if s[2] > -130 else '', pos=pos)
    else: ch = pool[int(R.integers(10))]
    signs.append((np.array(c), size, ch)); return ch

def split(p, vs, n, axis_v=True):
    """Cuts a quad (4 vertices) into n strips along its picture's height, so that every letter can have its own lamp."""
    uv = p['TEXCOORD_0'][vs]; o = np.lexsort((uv[:, 0], uv[:, 1])); a, b, c, d = np.array(vs)[o]         # a, b top row (small v), c, d bottom
    base = len(p['POSITION']); new = {k: [v] for k, v in p.items() if k not in ('mat', 'idx', 'drop')}
    for i in range(n + 1):
        t = i / n
        for l, m in ((a, c), (b, d)):
            for k in new: new[k].append((p[k][l] * (1 - t) + p[k][m] * t)[None].astype(p[k].dtype))
    for k in new: p[k] = np.concatenate(new[k])
    tri = p['idx'].reshape(-1, 3); own = np.isin(tri, vs).all(1); t0 = tri[own][0]
    up = np.cross(p['POSITION'][t0[1]] - p['POSITION'][t0[0]], p['POSITION'][t0[2]] - p['POSITION'][t0[0]])
    out = []; rows = []
    for i in range(n):                                       # strips share no vertices, each has one channel
        q = [base + 2 * i, base + 2 * i + 1, base + 2 * i + 2, base + 2 * i + 3]; s = len(p['POSITION'])
        for k in new: p[k] = np.concatenate([p[k], p[k][q]])
        q = [s, s + 1, s + 2, s + 3]; f = [(q[0], q[2], q[3]), (q[0], q[3], q[1])]; P = p['POSITION']
        if np.dot(np.cross(P[f[0][1]] - P[f[0][0]], P[f[0][2]] - P[f[0][0]]), up) < 0: f = [x[::-1] for x in f]
        out += f; rows.append(q)
    p['idx'] = np.concatenate([tri[~own], np.array(out, 'u4')]).ravel().astype('u4'); return rows

# ------------------------------------------------------------------- tag what is there
DROP_CARS = os.environ.get('DROP_CARS')                      # first tests on a bake that still has the parked cars
hub = None; cabs = []; fans = []; haze_nodes = []
for n in g.nodes:
    kind = n['d']['name'][len(NAME) + 1:]
    for p in n['prims']:
        p['life'] = np.zeros((len(p['POSITION']), 4), 'u1')
        if kind == 'anim_wheel' and p['mat'] == MAT['signs']:
            P = p['POSITION']; c = comps(P, p['idx'])
            for k in range(c.max() + 1):
                s = c == k; uv = p['TEXCOORD_0'][s].mean(0)
                cl = cell(SG, uv[0], 1 - uv[1])
                if cl == 'sw_white' and s.sum() > 40: hub = (P[s].min(0) + P[s].max(0)) / 2
                if cl == 'sw_dimwarm': cabs.append((P[s].min(0) + P[s].max(0)) / 2)
WX = np.array([np.cos(A), 0, -np.sin(A)]); WZ = np.array([np.sin(A), 0, np.cos(A)])
hub = hub - WZ * np.dot(hub - np.array(world((3, 0, -352))), WZ)                 # middle of the axle
TURN_S = 36                                                  # seconds per turn: slow enough for a wheel of 60 m, quick enough to be seen between two punches
wheel = node('wheel', 'spin', pivot=r3(hub), axis=r3(WZ), period=-TURN_S)
cabins = []
assert len(cabs) == 16, len(cabs)
for i in range(16):
    q = cabs[i] - (0, .2, 0); cabins.append(q)
    node(f'cabin{i}', 'level', parent='wheel', pivot=r3(q), axis=r3(WZ), period=round(3.1 + .13 * (i * 7 % 16), 2), amp=.035, phase=round(i * .37 % 1, 2))
train = [node('train', 'travel', pivot=world((-30, 0, -249)), path='rail_east', gap=[16, 30], phase=5, event='train', eventAt=150), node('train_back', 'travel', pivot=world((-30, 0, -249)), path='rail_west', gap=[20, 38], phase=19, event='train', eventAt=150)]
NH = [-11.18, -10.5, -10.1, -9.7, -9.2]; LET = dict(kazemi=4, noktura=7)
for i in range(5): chan(f'nh07_{i}', 'tube' if i == 4 else 'steady', parent='nh07', **(dict(hum=.02, stutter=17, event='tube', pos=[-9.2, 4.3, -3.8]) if i == 4 else {}))
chan('takane_ko', 'steady', parent='takane'); chan('takane_mine', 'tube', parent='takane', hum=.03, stutter=26, every=60, dark=3, event='tube', pos=[12.7, 6.3, -5.7])
for i in range(12): chan(f'tower{i}', 'write', parent='takane', index=i, count=12, period=24, duty=.24)

stat = {}
for n in g.nodes:
    kind = n['d']['name'][len(NAME) + 1:]
    for p in n['prims']:
        mat = g.mats[p['mat']]['name'][len(NAME) + 1:]; P, L = p['POSITION'], p['life']
        if kind == 'anim_train': L[:, 0] = train[0]
        elif mat.startswith('fac_'):
            t = p['idx'].reshape(-1, 3); lab = np.arange(len(P))
            while True:                                      # one seed per piece of facade
                m = lab[t].min(1); new = lab.copy()
                for c in range(3): np.minimum.at(new, t[:, c], m)
                if (new == lab).all(): break
                lab = new
            L[:, 2] = (lab * 2654435761 >> 7) % 251
        elif mat == 'haze':
            c = comps(P, p['idx'])
            for k in range(c.max() + 1):
                s = np.flatnonzero(c == k); w = np.ptp(P[s], 0); mid = (P[s].min(0) + P[s].max(0)) / 2
                q = street(mid)
                if DROP_CARS and abs(q[0]) < 9 and -24 < q[1] < -22 and len(s) == 4: p['drop'] = np.append(p.get('drop', []), s)
                haze_nodes.append((p, s, mid, w))
        elif kind == 'anim_wheel' or mat in ('signs', 'kit') or mat == 'steel' and 'thin' in kind:
            c = comps(P, p['idx']) if len(P) else np.zeros(0, int)
            order = np.argsort(c, kind='stable'); cut = np.searchsorted(c[order], np.arange(c.max() + 2)); todo = []
            for k in range(c.max() + 1):
                s = order[cut[k]:cut[k + 1]]; Q = P[s]; lo, hi = Q.min(0), Q.max(0); mid = (lo + hi) / 2; u, v = p['TEXCOORD_0'][s].mean(0); v = 1 - v
                cl = cell(SG if mat == 'signs' else KC, u, v) if mat != 'steel' else None
                if kind == 'anim_wheel':
                    L[s, 0] = wheel; d = np.linalg.norm(np.array(cabins) - mid, axis=1); i = d.argmin()
                    if d[i] < 1.0: L[s, 0] = nid[f'cabin{i}']
                    elif cl == 'sw_magenta': a = np.arctan2(mid[1] - hub[1], np.dot(mid - hub, WX)); L[s, 1] = cid[f'rim{int(round(a / (2 * np.pi) * 32)) % 8}']
                    elif cl in ('sw_cyan', 'sw_violet'):
                        a = np.arctan2(mid[1] - hub[1], np.dot(mid - hub, WX)); L[s, 1] = cid['lead' if np.linalg.norm(hi - lo) > 5 and int(round(a / (2 * np.pi) * 32)) % 4 == 0 else 'spokes']
                    continue
                if mat == 'signs':
                    if cl is None or cl == 'road': continue
                    if kind == 'near_neon':
                        if cl == 'sw_cyan': L[s, 1] = cid[f'nh07_{int(np.abs(np.array(NH) - mid[0]).argmin())}']
                        elif cl == 'sw_magenta': L[s, 1] = cid['takane_ko' if mid[0] < 11 else 'takane_mine']
                        elif cl == 'sw_tubew' and mid[2] < -5: L[s, 1] = cid[f'tower{min(11, int((mid[0] - 9.15) / (13.15 - 9.15) * 12))}']
                    elif kind.endswith('city') and hi[1] - lo[1] > 8 and max(hi[0] - lo[0], hi[2] - lo[2]) < 2 and abs(np.arctan2(mid[0], 7 - mid[2]) - np.arctan2(hub[0], 7 - hub[2])) < .13 and mid[2] < hub[2]:
                        p['drop'] = np.append(p.get('drop', []), s); stat['strip'] = stat.get('strip', 0) + 1      # line of light on a tower behind the wheel: would float between its spokes
                    elif cl == 'sw_red': L[s, 1] = cid[f'aviation{int(abs(mid[0]) * 7) % 3}']
                    elif not cl.startswith(('sw_', 'shops', 'train', 'mon', 'exit')) and kind != 'near':
                        ch = sign_channel(cl, mid, hi - lo); L[s, 1] = ch; stat[cl] = stat.get(cl, 0) + 1
                        if cl in LET and mid[2] > -60 and len(s) == 4: todo.append((cl, s, mid))
                    if DROP_CARS and cl in ('sw_carw', 'sw_carr', 'sw_amber', 'sw_white', 'train', 'sw_dimwarm'):
                        q = street(Q)
                        if np.abs(q[:, 0]).max() < 10.2 and q[:, 1].max() < STREET + 3.2 and -262 < mid[2] < -52: p['drop'] = np.append(p.get('drop', []), s)
                elif mat == 'kit':
                    q = street(Q)
                    if DROP_CARS and 'city' in kind and np.abs(q[:, 0]).max() < 11.3 and q[:, 1].max() < STREET + 3.3 and -262 < mid[2] < -50: p['drop'] = np.append(p.get('drop', []), s)
                    elif cl == 'fan' and len(s) == 4: fans.append((kind, mid, hi - lo, p['NORMAL'][s[0]].astype('f8')))
                    elif cl == 'c_rubber' and 'thin' in kind:
                        w = np.ptp(Q, 0); ax = w[:3:2].argmax() * 2; t = (Q[:, ax] - lo[ax]) / max(w[ax], .01); L[s, 2] = (4 * t * (1 - t) * (255 if w[0] > 5 else 60)).astype('u1'); L[s, 3] = CABLE
            for cl, s, mid in todo:
                ch = p['life'][s[0], 1]; k = LET[cl]; rows = split(p, list(s), k)
                for i, q in enumerate(rows):
                    nm = f'{cl}_{i}'
                    if cl == 'noktura': chan(nm, 'write', parent=cl, index=i, count=k, period=33, duty=.13, phase=.4)
                    elif i == 2: chan(nm, 'tube', parent=cl, hum=.04, humHz=1.3, stutter=23, every=55, dark=3.5, event='tube', pos=r3(mid))
                    else: chan(nm, 'steady', parent=cl)
                    p['life'][q, 1] = cid[nm]
        if 'drop' in p:
            d = np.zeros(len(p['POSITION']), bool); d[p.pop('drop').astype(int)] = True; t = p['idx'].reshape(-1, 3); p['idx'] = t[~d[t].any(1)].ravel()

# glow cards belong to the nearest sign; wide mist drifts
own = [(np.array([-10.25, 4.3, -3.4]), cid['nh07']), (np.array([11.1, 6.2, -5.4]), cid['takane'])] + [(c, ch) for c, _, ch in signs]
for p, s, mid, w in haze_nodes:
    d = [np.linalg.norm((c - mid) * (1, 1, .5)) for c, _ in own]; i = int(np.argmin(d))
    if max(w) > 32: p['life'][s, 2], p['life'][s, 3] = min(255, int(max(w) * 2)), DRIFT
    elif d[i] < 2.6: p['life'][s, 1] = own[i][1]
    elif np.linalg.norm(mid - hub) < 9: p['life'][s, 1] = cid['spokes']

# -------------------------------------------------------------------- new things
class Part:
    """Triangles of one new node, flat shaded, by material."""
    def __init__(s): s.m = {}
    def add(s, mat, V, F, uv, life=(0, 0, 0, 0), smooth=None):
        """uv: one place for all, or one per corner of every face; life: one, or one per vertex."""
        o = s.m.setdefault(mat, dict(P=[], N=[], U=[], L=[])); V = np.array(V, 'f8'); many = np.ndim(life) == 2
        for fi, f in enumerate(F):
            nrm = np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]); nrm = nrm / max(np.linalg.norm(nrm), 1e-9)
            for t in range(1, len(f) - 1):
                for c in (0, t, t + 1):
                    o['P'].append(V[f[c]]); o['N'].append(smooth[f[c]] if smooth is not None else nrm); o['U'].append(uv[fi][c] if np.ndim(uv) > 1 else uv); o['L'].append(life[f[c]] if many else life)
    def box(s, mat, c, d, uv, life=(0, 0, 0, 0), skip=''):
        x, y, z = np.array(d) / 2; V = [(c[0] + a * x, c[1] + b * y, c[2] + e * z) for a in (-1, 1) for b in (-1, 1) for e in (-1, 1)]
        F = dict(x=(0, 1, 3, 2), X=(4, 6, 7, 5), y=(0, 4, 5, 1), Y=(2, 3, 7, 6), z=(0, 2, 6, 4), Z=(1, 5, 7, 3)); s.add(mat, V, [f for k, f in F.items() if k not in skip], uv, life)
    def quad(s, mat, a, b, c, d, rect, life=(0, 0, 0, 0), smooth=None):
        x0, y0, x1, y1 = rect[:4]; s.add(mat, [a, b, c, d], [(0, 1, 2, 3)], [[(x0, 1 - y0), (x1, 1 - y0), (x1, 1 - y1), (x0, 1 - y1)]], life, None if smooth is None else [smooth] * 4)
    def node(s, name, module, life=True):
        g.nodes.append(dict(d=dict(name=f'{NAME}_{name}', extras=dict(kb_module=module)), prims=[dict(mat=MAT[m], idx=np.arange(len(o['P']), dtype='u4'), POSITION=np.array(o['P'], 'f4'), NORMAL=np.array(o['N'], 'f4'), TEXCOORD_0=np.array(o['U'], 'f4'), life=np.array(o['L'], 'u1')) for m, o in s.m.items()]))
        return sum(len(o['P']) // 3 for o in s.m.values())
mid = lambda c: ((c[0] + c[2]) / 2, 1 - (c[1] + c[3]) / 2)
K = lambda n: mid(KC['c_' + n]); S = lambda n: mid(SG['sw_' + n])
def blob(k):
    i = ('beam', 'magenta', 'cyan', 'warm', 'white', 'blue', 'red', 'sodium').index(k); return (i % 4) / 4 + .004, 1 - (i // 4) / 2 - .496, (i % 4) / 4 + .246, 1 - (i // 4) / 2 - .004
HEAD, TAIL, ROOF, PAINT = (0, 1, 0, 0), (0, 2, 0, 0), (0, 3, 0, 0), (0, 0, 0, TINT)
total = {}

CARS = dict(                                                 # rear to front: station, belt line, roof line, half width at the roof (build.py)
    sedan=(.90, ((-2.30, .62, .64, .70), (-1.45, .95, .99, .76), (-.80, .96, 1.40, .60), (.30, .94, 1.43, .60), (1.12, .90, .97, .74), (2.02, .74, .79, .72), (2.28, .50, .53, .68))),
    suv=(.94, ((-2.30, .66, .68, .74), (-1.95, 1.05, 1.66, .68), (.35, 1.03, 1.72, .68), (1.10, 1.02, 1.12, .80), (2.05, .92, .98, .78), (2.30, .58, .62, .74))),
    kei=(.74, ((-1.70, .60, .62, .64), (-1.52, .98, 1.72, .60), (.72, .96, 1.76, .60), (1.28, .94, 1.06, .66), (1.68, .72, .76, .64), (1.74, .48, .50, .62))),
    van=(.93, ((-2.40, .60, .62, .82), (-2.30, 1.08, 2.02, .76), (1.15, 1.06, 2.06, .76), (1.95, 1.02, 1.12, .82), (2.36, .72, .78, .78), (2.42, .48, .50, .76))))
UPV = (0., .55, .835)
def lights(q, w, f, r, y, wide=.23):
    """Lamps, their glow in the mist, the pool of light in front and their long mirror images on the wet road."""
    def flat(a, b, y0, z0, z1, k, h, part, spread=1.5):      # card on the road; its normals lean along the road, so it does not fade at a flat view
        c = blob(k); d = np.sign(z1 - z0); v0, v1 = ((c[1] + c[3]) / 2, c[3]) if part == 'half' else (c[1], c[3])
        v = [(a - b, y0, z0), (a + b, y0, z0), (a + b * spread, y0, z1), (a - b * spread, y0, z1)]
        q.add('haze', v, [(0, 1, 2, 3) if d < 0 else (3, 2, 1, 0)], [[(c[0], 1 - v0), (c[2], 1 - v0), (c[2], 1 - v1), (c[0], 1 - v1)][:: 1 if d < 0 else -1]], h, [(0, .5, .866 * d)] * 4)
    for s in (-1, 1):
        a = s * w * .66
        q.quad('signs', (a - wide, y - .12, f), (a + wide, y - .12, f), (a + wide, y + .09, f), (a - wide, y + .09, f), SG['sw_carw'], HEAD)
        q.quad('signs', (a + wide, y, r), (a - wide, y, r), (a - wide, y + .19, r), (a + wide, y + .19, r), SG['sw_carr'], TAIL)
        for k, h, z0, z1 in (('white', HEAD, f + .2, f + 13), ('red', TAIL, r - .1, r - 11)):
            flat(a, .55, .13, z0, z1, k, h, 'half', 1.4)     # mirror image: once wide, once narrow and bright
            flat(a, .26, .15, z0, z0 + (z1 - z0) * .7, k, h, 'half', 1.3)
    flat(0, 1.7, .11, f + .4, f + 10, 'white', HEAD, 'all', 1.7)
    flat(0, 1.5, .11, r - .2, r - 5, 'red', TAIL, 'all', 1.2)
    for z, k, h, sz in ((f + .5, 'white', HEAD, 2.3), (r - .5, 'red', TAIL, 2.2)): q.quad('haze', (-sz, y - sz * .6, z), (sz, y - sz * .6, z), (sz, y + sz * .6, z), (-sz, y + sz * .6, z), blob(k), h)
    for s in (-1, 1):
        for z, k, h in ((f + .3, 'white', HEAD), (r - .3, 'red', TAIL)): a, e = s * w * .66, .62; q.quad('haze', (a - e, y - e, z), (a + e, y - e, z), (a + e, y + e, z), (a - e, y + e, z), blob(k), h)
    q.box('signs', (0, y - .12, r - .01), (.46, .11, .03), S('dimwarm'), HEAD)       # number plate lamp
def wheels(q, w, zs, r=.33):
    for s in (-1, 1):
        for z in zs:
            n = 8; V = [(s * (w + .01), r + r * np.sin(2 * np.pi * i / n), z + r * np.cos(2 * np.pi * i / n)) for i in range(n)]
            q.add('kit', V, [tuple(range(n)) if s < 0 else tuple(range(n))[::-1]], K('rubber'))
def soft(q, mat, V, F, uv, life=(0, 0, 0, 0), crease=38):
    """Like Part.add, but faces that meet at less than the crease angle share their shading."""
    V = np.array(V, 'f8'); N = []
    for f in F: n = np.cross(V[f[2]] - V[f[0]], V[f[-1]] - V[f[1]]) if len(f) == 4 else np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]); N.append(n / max(np.linalg.norm(n), 1e-9))
    at = {}
    for i, f in enumerate(F):
        for c in f: at.setdefault(c, []).append(i)
    k = np.cos(np.radians(crease)); o = q.m.setdefault(mat, dict(P=[], N=[], U=[], L=[]))
    for i, f in enumerate(F):
        for t in range(1, len(f) - 1):
            for c in (f[0], f[t], f[t + 1]): n = sum(N[j] for j in at[c] if N[j] @ N[i] > k); o['P'].append(V[c]); o['N'].append(n / np.linalg.norm(n)); o['U'].append(uv); o['L'].append(life)
def car(name, taxi=None):
    """Body lofted through rings of 14 points: sill, flank, shoulder, glass, roof edge, crown."""
    q = Part(); w, st = CARS[name]; V, P, D = [], [], []; M_ = 14
    for i, (s, b, t, wr) in enumerate(st):
        f = .90 if i in (0, len(st) - 1) else 1.0; h = t - b; e = min(1, h / .30)
        half = [(w * .92 * f, .22), (w * f, .42), (w * f, max(b - .08, .43)), (w * .955 * f, b), (max(w * .89 * f, wr), b + .02 * e), (wr, t - .055 * e), (wr * .70, t + .012)]
        V += [(-x, y, s) for x, y in half] + [(x, y, s) for x, y in half[::-1]]
    for i in range(len(st) - 1):
        _, b0, t0, _ = st[i]; _, b1, t1, _ = st[i + 1]
        for j in range(M_ - 1):
            a = i * M_ + j; glass = j in (4, 8) and (t0 - b0 + t1 - b1) / 2 > .15 or j in (5, 6, 7) and abs(t0 - t1) > .28
            (D if glass else P).append((a, a + 1, a + M_ + 1, a + M_))
    n = len(V) - M_; P += [tuple(range(M_)), tuple(n + i for i in range(M_))]
    V = np.array(V)
    def fix(F):                                              # outwards
        out = []
        for f in F:
            c = V[list(f)].mean(0); n_ = np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]); end = np.ptp(V[list(f)][:, 2]) < 1e-6
            if np.linalg.norm(n_) < 1e-9: n_ = np.cross(V[f[2]] - V[f[0]], V[f[3]] - V[f[0]])
            out.append(f if n_ @ (np.array([0, 0, c[2]]) if end else c - np.array([0, .6, c[2]])) > 0 else f[::-1])
        return out
    P = fix(P); soft(q, 'kit', V, P[:-2], K('white'), PAINT); q.add('kit', V, P[-2:], K('white'), PAINT); soft(q, 'kit', V, fix(D), K('glass'))
    f, r = st[-1][0], st[0][0]
    lights(q, w, f + .02, r - .02, .62); wheels(q, w, (r + .85, f - .82))
    q.box('kit', (0, .36, f + .01), (w * 1.5, .17, .06), K('dark')); q.box('kit', (0, .38, r - .01), (w * 1.5, .17, .06), K('dark'))
    z = next(a[0] for a, b in zip(st[::-1], st[-2::-1]) if b[2] - a[2] > .28)       # foot of the windscreen: mirrors
    for s in (-1, 1): q.box('kit', (s * (w + .07), st[-3][1] + .08, z - .25), (.16, .12, .09), K('white'), PAINT)
    if taxi: q.box('signs', (0, 1.56, -.2), (.50, .20, .18), S(taxi), ROOF, 'y')
    return q
def truck():
    q = Part(); q.box('kit', (0, 1.85, -1.0), (2.2, 2.3, 4.4), K('off'), skip='y'); q.box('kit', (0, 1.35, 2.25), (2.0, 1.75, 1.6), K('white'), PAINT); q.box('kit', (0, 1.75, 2.66), (1.78, .66, .82), K('black')); q.box('kit', (0, .55, -.2), (1.9, .5, 6), K('dark'))
    for s in (-1, 1): q.box('signs', (s * .95, 3.02, -3.1), (.16, .08, .05), S('amber'), ROOF)
    lights(q, 1.1, 3.09, -3.26, 1.0); wheels(q, 1.02, (-2.2, 2.0), .46); return q
def bus():
    q = Part(); L = 10.4; q.box('kit', (0, 1.70, 0), (2.44, 2.7, L), K('white'), PAINT, 'y'); c = SG['train']
    r = (c[0], c[1] + (c[3] - c[1]) * .42, c[0] + (c[2] - c[0]) * .3, c[3] - (c[3] - c[1]) * .2)
    for s in (-1, 1): q.quad('signs', (s * 1.23, 1.45, s * L * .47), (s * 1.23, 1.45, -s * L * .47), (s * 1.23, 2.45, -s * L * .47), (s * 1.23, 2.45, s * L * .47), r)
    q.box('kit', (0, 1.95, L / 2), (2.2, 1.15, .06), K('black')); q.box('signs', (0, 2.78, L / 2 + .02), (1.5, .24, .05), S('amber'), ROOF)
    q.quad('signs', (1.0, 1.75, -L / 2 - .02), (-1.0, 1.75, -L / 2 - .02), (-1.0, 2.5, -L / 2 - .02), (1.0, 2.5, -L / 2 - .02), SG['sw_dimwarm'])
    lights(q, 1.22, L / 2 + .04, -L / 2 - .04, .95); wheels(q, 1.23, (-3.3, 3.2), .46); return q
def lathe(q, prof, n, uv, life=(0, 0, 0, 0), at=(0, 0, 0), sq=(1, 1)):
    V = [(at[0] + r * np.cos(2 * np.pi * i / n) * sq[0], at[1] + y, at[2] + r * np.sin(2 * np.pi * i / n) * sq[1]) for r, y in prof for i in range(n)]
    q.add('kit', V, [((a) * n + (i + 1) % n, a * n + i, (a + 1) * n + i, (a + 1) * n + (i + 1) % n) for a in range(len(prof) - 1) for i in range(n)], uv, life)
def person(umbrella):
    q = Part()
    for s in (-1, 1): q.box('kit', (s * .09, .42, s * .09), (.13, .84, .16), K('dark'), skip='yY')
    lathe(q, ((.17, .78), (.23, 1.30), (.09, 1.50)), 6, K('gun') if umbrella else K('white'), (0, 0, 0, 0) if umbrella else PAINT, sq=(1, .7)); lathe(q, ((.07, 1.50), (.115, 1.62), (.05, 1.77)), 6, K('dark'))
    if umbrella: lathe(q, ((.56, 1.86), (.50, 1.95), (.28, 2.09), (.01, 2.16)), 8, K('white'), PAINT)
    return q
PAINTS = [[.90, .91, .92], [.90, .91, .92], [.66, .68, .71], [.34, .36, .39], [.16, .17, .19], [.14, .27, .52], [.66, .08, .06], [.78, .72, .60], [.22, .40, .40]]
COATS = [[.16, .17, .20], [.30, .28, .26], [.36, .12, .10], [.14, .20, .32], [.55, .52, .46]]
BROLLY = [[.80, .82, .84], [.80, .82, .84], [.08, .08, .10], [.10, .16, .34], [.78, .56, .10], [.55, .10, .12], [.60, .66, .70]]
kinds = []
def kind(name, part, **k): total[name] = part.node('live_' + name, 'live@' + name); kinds.append(dict(name=name, module='live@' + name, **k))
for n, w, L in (('sedan', 5, 4.6), ('suv', 3, 4.6), ('kei', 4, 3.45), ('van', 2, 4.85)): kind(n, car(n), length=L, radius=14, weight=w, lights=1, tints=PAINTS)
kind('taxi', car('sedan', 'amber'), length=4.6, radius=14, weight=1.6, lights=1, tints=[[.95, .62, .06], [.95, .62, .06], [.10, .34, .20]])
kind('truck', truck(), length=6.4, radius=14, weight=.8, speed=.88, lights=1, tints=[[.8, .8, .8], [.12, .25, .45]]); kind('bus', bus(), length=10.6, radius=16, weight=.5, speed=.85, lights=1, tints=[[.16, .42, .30], [.75, .72, .62]])
kind('walker', person(False), length=.6, radius=1.4, weight=1, tints=COATS); kind('umbrella', person(True), length=1, radius=1.6, weight=2.6, tints=BROLLY)

live = Part()                                                # rigid extras: fan rotors, traffic lights, aircraft, windsock
def basis(n): n = n / np.linalg.norm(n); a = np.cross([0, 1, 0] if abs(n[1]) < .9 else [1, 0, 0], n); a /= np.linalg.norm(a); return a, np.cross(n, a), n
made = 0
def rank(f): return np.linalg.norm(f[1] - (0, 2, 7)) / f[2].max()
for k, (kd, c, sz, n) in enumerate(sorted(fans, key=rank)):
    size = sz.max(); a, b, n = basis(n); at = lambda x, y, z: c + a * x + b * y + n * z; near = 'city' not in kd
    if not near and (made >= 40 or c[2] < -80 or np.dot(np.array([0, 2.3, 6]) - c, n) <= 0): continue
    r = size * .405; made += 1; nd = node(f'fan{k}', 'spin', pivot=r3(c), axis=r3(n), period=round(R.uniform(.38, .9) * (1.6 if size > .9 else 1), 3), phase=round(R.random(), 2)); m = 20 if near else 12
    ring = lambda q, z: [at(q * np.cos(2 * np.pi * i / m), q * np.sin(2 * np.pi * i / m), z) for i in range(m)]
    live.add('kit', ring(r, .006), [tuple(range(m))], K('black'))
    B = 5
    for i in range(B):                                       # blades: twisted, wide at the tip
        V = []
        for q, w, tw in ((.22, .20, .042), (.60, .36, .036), (.95, .40, .024)):
            for s in (-1, 1): t = 2 * np.pi * i / B + s * w * .5 / max(q, .3); V.append(at(r * q * np.cos(t), r * q * np.sin(t), .012 + size * (.03 + s * tw * .6)))
        live.add('kit', V, [(0, 1, 3, 2), (2, 3, 5, 4)], K('off2' if near else 'zinc'), (nd, 0, 0, 0))
    h = .012 + size * .075; live.add('kit', ring(r * .24, h * .8), [tuple(range(m))], K('gun'), (nd, 0, 0, 0))
    if near:                                                 # grille in front: rings and four bars
        for q in np.linspace(.18, 1.0, 9):
            t = .0035 + size * .002; V = ring(r * q - t, h) + ring(r * q + t, h); live.add('kit', V, [(i, i + m, (i + 1) % m + m, (i + 1) % m)[::-1] if np.dot(np.cross(V[i + m] - V[i], V[(i + 1) % m] - V[i]), n) < 0 else (i, i + m, (i + 1) % m + m, (i + 1) % m) for i in range(m)], K('gun'))
        for i in range(8): t = np.pi * i / 4 + .2; d, e = np.array([np.cos(t), np.sin(t)]), np.array([-np.sin(t), np.cos(t)]) * (.003 + size * .002); live.add('kit', [at(*(d * r * .16 - e), h + .001), at(*(d * r + -e), h + .001), at(*(d * r + e), h + .001), at(*(d * r * .16 + e), h + .001)], [(0, 1, 2, 3)], K('gun'))
print('fans', made, 'of', len(fans))
sx = lambda p: np.array(world(p))
def sbox(c, d, mat, uv, life=(0, 0, 0, 0)):                  # box in street axes
    t = Part(); t.box(mat, (0, 0, 0), d, uv, life); o = live.m.setdefault(mat, dict(P=[], N=[], U=[], L=[])); q = t.m[mat]
    Rm = np.stack([WX, [0, 1, 0], WZ], 1); o['P'] += [Rm @ v + sx(c) for v in q['P']]; o['N'] += [Rm @ v for v in q['N']]; o['U'] += q['U']; o['L'] += q['L']
CROSS = -186.0
for s in (-1, 1):                                            # signals over the crossing: mast, arm, three lamps, one for the people
    z = CROSS + 6; x = s * 11.6
    sbox((x, STREET + 3.2, z), (.2, 6.4, .2), 'steel', (0, 0)); sbox((x - s * 2.6, STREET + 6.2, z), (5.2, .14, .14), 'steel', (0, 0)); sbox((x - s * 4.6, STREET + 6.2, z + .1), (1.75, .62, .3), 'kit', K('black'))
    for i, c in enumerate(('red', 'amber', 'green')): sbox((x - s * 4.6 + (i - 1) * .52, STREET + 6.2, z + .28), (.40, .40, .08), 'signs', S(c), (0, cid['main_' + c], 0, 0))
    sbox((x + s * .3, STREET + 2.6, z), (.45, .9, .3), 'kit', K('black'))
    for i, c in enumerate(('red', 'green')): sbox((x + s * .3, STREET + 2.8 - .4 * i, z + .18), (.34, .34, .06), 'signs', S(c), (0, cid['walk_' + c], 0, 0))
chan('strobe', 'blink', period=1.4, duty=.06, dark=0); chan('beacon', 'blink', period=1.9, duty=.4, phase=.5)
pl = node('plane', 'travel', pivot=[0, 0, 0], path='flight', gap=[24, 60], phase=9, event='plane', eventAt=260)
for c, d, m, u, l in (((0, 0, 0), (34, 3.4, 3.6), 'kit', K('off2'), 0), ((-1, -.3, 0), (6, .5, 32), 'kit', K('off2'), 0), ((-15.5, 4.2, 0), (4, 6, .5), 'kit', K('off2'), 0), ((17.2, 0, 0), (1.0, 1.4, 1.4), 'signs', S('white'), 0), ((-1, -.2, 16.4), (1.6, 1.0, 1.0), 'signs', S('green'), 0), ((-1, -.2, -16.4), (1.6, 1, 1), 'signs', S('red'), 0), ((0, 2.4, 0), (1.6, 1.2, 1.6), 'signs', S('red'), cid['beacon']), ((-17.6, 1, 0), (1.6, 1.6, 1.6), 'signs', S('white'), cid['strobe']), ((2, .5, 1.85), (24, .5, .1), 'signs', S('dimwarm'), 0)): live.box(m, c, d, u, (pl, l, 0, 0))
for i in range(2):                                            # parcel drones over the side streets, for the intro and the end of a fight
    dr = node(f'drone{i}', 'travel', pivot=[0, 0, 0], path=f'air{i}', gap=[5, 16], phase=2 + 7 * i, event='drone', eventAt=30)
    live.box('kit', (0, 0, 0), (.9, .28, .7), K('white'), (dr, 0, 0, 0)); live.box('kit', (0, -.36, 0), (.5, .4, .5), K('orange'), (dr, 0, 0, 0)); live.box('kit', (0, .1, 0), (2.2, .07, .09), K('dark'), (dr, 0, 0, 0)); live.box('kit', (0, .1, 0), (.09, .07, 1.9), K('dark'), (dr, 0, 0, 0))
    for x, z, c, ch in ((1.1, 0, 'green', 0), (-1.1, 0, 'red', 0), (0, .95, 'white', cid['beacon']), (0, -.95, 'red', cid['beacon'])): live.box('signs', (x, .02, z), (.16, .16, .16), S(c), (dr, ch, 0, 0))
# windsock on the rail: a cone of cloth that lifts and twists in the wind
base = np.array([7.0, 2.55, -7.35]); live.box('steel', base - (0, 1.15, 0), (.045, 2.5, .045), (0, 0))
sw = node('sock', 'swing', pivot=r3(base), axis=[0, 1, 0], period=6.3, amp=.28); d = np.array([.94, -.16, .28]); d /= np.linalg.norm(d); a, b, _ = basis(d); m, seg = 10, 6
for i in range(seg):
    V, L = [], []
    for t in (i / seg, (i + 1) / seg):
        rad = .155 - .065 * t; c = base + (0, .02, 0) + d * (.06 + .95 * t) - np.array([0, .10 * t * t, 0])
        for j in range(m): V.append(c + a * rad * np.cos(2 * np.pi * j / m) + b * rad * np.sin(2 * np.pi * j / m)); L.append((sw, 0, int(170 * t ** 1.5), CLOTH))
    F = [(j, (j + 1) % m, (j + 1) % m + m, j + m) for j in range(m)]; live.add('kit', V, F + [f[::-1] for f in F], K('orange' if i % 2 == 0 else 'white'), L)
total['extras'] = live.node('live_extras', 'move_extras')
for n in g.nodes:                                            # second train, other track, other way; wheel and train move: never culled by their rest place
    if n['d']['name'].endswith('anim_train') and n['prims']:
        n['d']['extras']['kb_module'] = 'move_train'; two = []
        for p in n['prims']:
            q = {k: (v.copy() if hasattr(v, 'copy') else v) for k, v in p.items()}; P = q['POSITION'] - np.array(world((0, 0, -249)), 'f4') * (1, 0, 1); q['POSITION'] = (P - WZ * 3.7 + np.array(world((0, 0, -249))) * (1, 0, 1)).astype('f4'); q['life'][:, 0] = train[1]; two.append(q)
        g.nodes.append(dict(d=dict(name=f'{NAME}_train_back', extras=dict(kb_module='move_train')), prims=two))
    elif n['d']['name'].endswith('anim_wheel'): n['d']['extras']['kb_module'] = 'move_wheel'
for n in g.nodes:
    if n['prims']: n['d'].setdefault('extras', {})['kb_life'] = 1
for k, f in dict(a=3.6, b=3.0, c=3.0, d=4.0).items(): g.mats[MAT['fac_' + k]].setdefault('extras', {})['kb_windows'] = 1200 + round(36 / f)
g.mats[MAT['sky']]['extras']['kb_drift'] = 1

# ------------------------------------------------------------------------ life.json
far, near = -330.0, -57.0
def lane(x, d, **k): a, b = ((x, STREET + .03, near), (x, STREET + .03, far)); a, b = (b, a) if d > 0 else (a, b); return {'from': world(a), 'to': world(b), 'walk': 0, 'kinds': [], 'stops': [dict(at=round((far - CROSS) * -1 - 7.5 if d > 0 else near - CROSS - 7.5, 1), signal='cross', side=0)], 'fade': 26, **k}
cars = ['sedan', 'suv', 'kei', 'van', 'taxi']
lanes = [lane(-8.25, -1, speed=9.5, gap=5, kinds=cars + ['truck', 'bus']), lane(-4.95, -1, speed=11.5, gap=5.5, kinds=cars + ['truck']), lane(-1.75, -1, speed=13, gap=7, kinds=cars),
         lane(1.75, 1, speed=13, gap=8, kinds=cars), lane(4.95, 1, speed=11.5, gap=7.5, kinds=cars + ['truck']), lane(8.25, 1, speed=9.5, gap=8, kinds=cars + ['truck', 'bus'])]
for l in lanes: l.update(wander=.18, spread=.12)
folk = ['walker', 'umbrella']
for x in (-14.6, -13.2, 13.2, 14.6):
    for d in (-1, 1): l = lane(x + .35 * d, d, speed=1.35, gap=8.5, kinds=folk, wander=.35, spread=.22, walk=1, stops=[], fade=2); a, b = (-56, -236)[::-1] if d > 0 else (-56, -236); l['from'], l['to'] = world((x + .35 * d, STREET + .02, a)), world((x + .35 * d, STREET + .02, b)); lanes.append(l)
for z, d in ((CROSS - 1.2, 1), (CROSS + 1.2, -1), (CROSS + .2, 1), (CROSS - .3, -1)):                       # over the crossing, only on green
    a, b = (-16.4, 16.4)[::d]; lanes.append({'from': world((a, STREET + .02, z)), 'to': world((b, STREET + .02, z)), 'speed': 1.45, 'gap': 4.5, 'wander': .7, 'spread': .2, 'walk': 1, 'fade': 1, 'kinds': folk, 'stops': [dict(at=4.4, signal='cross', side=1)]})
for z, d in ((-271, 1), (-274.6, -1)): a, b = (-150, 150)[::d]; lanes.append({'from': world((a, STREET + .03, z)), 'to': world((b, STREET + .03, z)), 'speed': 12.5, 'gap': 11, 'wander': .15, 'spread': .15, 'walk': 0, 'fade': 26, 'kinds': cars + ['truck'], 'stops': []})
rail = lambda a, b: [world((a, 0, -249)), world((b, 0, -249))]
life = dict(note='written by live/live.py; units: metres, seconds; names of nodes, channels and events are the ones the sound uses', seed=5, wind=[.9, 0, .3], rain=1, windows=dict(period=75, lit=.80), street=dict(color=[1.0, .66, .40], below=-14), sky=1.1e-4, prewarm=70,
            paths=[dict(name='rail_east', speed=15, points=rail(-235, 235)), dict(name='rail_west', speed=15, points=rail(235, -235)), dict(name='flight', speed=62, face=0, points=[[-330, 96, -760], [560, 58, -900]]), dict(name='air0', speed=6.5, points=[[-37, 20, 34], [-31, 9, -2], [-29, 8, -24], [-60, 26, -34]]), dict(name='air1', speed=6, points=[[50, 30, -33], [27, 13, -24], [26, 10, -4], [47, 24, 30]])],
            nodes=nodes, channels=chans, signals=[dict(name='cross', cycle=38, offset=0, green=25, amber=2.6, main='main_red', side='walk_red', event='signal')], kinds=kinds, lanes=lanes,
            vents=[dict(pos=[-15, 2.95, -1.6], size=1.7, height=3.4, rate=6, opacity=.11), dict(pos=[14.5, 2.1, -2.3], size=1.6, height=3.2, rate=6.5, opacity=.10), dict(pos=[-3.4, .34, -6.05], size=1, height=1.7, rate=5.5, opacity=.05), dict(pos=[2.1, .22, -6.05], size=1, height=1.7, rate=5.5, opacity=.05), dict(pos=world((-6.6, STREET, -150)), size=5, height=9, rate=9, opacity=.13), dict(pos=world((9.6, STREET, -208)), size=6, height=11, rate=10, opacity=.12), dict(pos=[-22, -7.5, -70], size=3.4, height=7, rate=7, opacity=.15), dict(pos=[27, 13.2, -40], size=2.6, height=5, rate=7, opacity=.12)])
GROUPS = dict(nh07=dict(point=0), takane=dict(point=1), kazemi={}, aoi={}, noktura={}, tsuki={}); AIM = {n: c for c, _, ch in signs for n in GROUPS if cid.get(n) == ch}; AIM.update(nh07=np.array([-10.25, 4.3, -3.4]), takane=np.array([11.1, 6.3, -5.5]))
groups = []
for n, q in GROUPS.items():
    if n not in cid: continue
    v = AIM[n] - (0, 1, 0); groups.append(dict(name=n, channel=n, color=[1, 1, 1], scale=1, dir=r3(v / np.linalg.norm(v)), angle=round(float(np.degrees(np.arctan(max(2.2, 5) / np.linalg.norm(v)))), 1), slot=[-1, -1], **q))
if os.path.exists(f'{RAW}/shares.json'):
    from shares import pack
    life['shares'] = pack(OUT, NAME, groups, RAW)
life['groups'] = groups
fmt = lambda o: json.dumps(o, separators=(', ', ': ')); body = ',\n'.join(f' {json.dumps(k)}: ' + ('[\n  ' + ',\n  '.join(fmt(x) for x in v) + '\n ]' if isinstance(v, list) and v and isinstance(v[0], dict) else fmt(v)) for k, v in life.items())
open(f'{OUT}/life.json', 'w').write('{\n' + body + '\n}\n')
a = json.load(open(f'{OUT}/arena.json')); a.update(model=f'{NAME}.kbm', life='life.json'); json.dump(a, open(f'{OUT}/arena_live.json', 'w'), indent=1)
g.save(f'{OUT}/{NAME}_live.glb')
print('signs', len(signs), 'channels', len(chans), 'nodes', len(nodes), 'new triangles', total, 'hub', r3(hub), 'lost stat', stat)
