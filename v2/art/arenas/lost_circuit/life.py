"""Wakes the forest and the Sleeper: gives the GLB of build.py its movement; needs only python3 with numpy.   life.py BAKE_DIR OUT_DIR
Vertex colour = node, light channel, amount and kind of sway (engine/src/life/format.h)."""
import json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '../neon/live')]; sys.dont_write_bytecode = True
from glb import Glb
import people as pe, poses, skylight, sleeper as S
RAW, OUT = sys.argv[1:3]; NAME = 'lost_circuit'; os.makedirs(OUT, exist_ok=True); WY, T = S.HY, 40.0; DRIFT, LEAF, WAVE, FLOW = 3, 5, 6, 9
g = Glb(f'{RAW}/{NAME}.glb'); chans, cid, nodes, nid, reacts, tracks = [], {}, [], {}, [], []
R = lambda p: [round(float(v), 4) for v in p]
def chan(n, script='steady', **k): cid[n] = len(chans); chans.append(dict(name=n, script=script, **k))
def node(n, kind='track', **k): nid[n] = len(nodes) + 1; nodes.append(dict(name=n, kind=kind, **k))
def on(ev, what, target='', **k): reacts.append(dict(on=ev, what=what, target=target, **k))
def move(n, keys, period=T, phase=0): tracks.append(dict(node=n, period=period, phase=phase, keys=[[round(float(k[0]), 3)] + [round(float(v), 4) for v in k[1:5]] + list(k[5:]) for k in keys]))

chan('steady'); chan('sun', 'hum', level=1, hum=.16, humHz=.023)
# ------------------------------------------------------------ the Sleeper
USED = ('nose', 'belly', 'shrug', 'thumb', 'near'); HINGE = {p: poses.solve(poses.POSES[p])[0] for p in USED}
node('nod', pivot=R(S.hd(-1.6, -1.9, -.2)), axis=R(S.M[0])); node('head', 'swing', parent='nod', pivot=R(S.hd(0, -1.6, -.2)), axis=R(S.M[1]), amp=.015, period=9.0)
for i in range(2): s = (-1, 1)[i]; node(f'lid{i}', parent='head', pivot=R(S.hd(S.EX * s, S.EY, S.EZ - .06)), axis=R(S.M[0]))
for j in ('arm1', 'arm2', 'palm', 'f0', 'f1', 'f2', 'f3'):      # one hinge per gesture, one behind the other; the last one breathes
    up = {'arm1': '', 'arm2': 'arm1', 'palm': 'arm2'}.get(j, 'palm')
    for p in USED: h = next(q for q in HINGE[p] if q[0] == j); node(f'{j}_{p}', parent=up, pivot=R(h[1]), axis=R(h[2])); up = f'{j}_{p}'
    if j[0] == 'f': node(f'{j}_drum', parent=up, pivot=R(h[1]), axis=[0, 0, 1]); up = f'{j}_drum'
    h = HINGE[USED[0]]; h = next(q for q in h if q[0] == j); node(j, 'swing', parent=up, pivot=R(h[1]), axis=[0, 0, 1], amp=.008 if j == 'arm1' else .012, period=7.0, phase=round(.07 * len(nid) % 1, 2))
D = math.radians; HALF, OPEN, SHUT = D(-4), D(-34), D(86)
# The guide of the visitors turns round at 8 and at 21 and looks away again at 13 and 26: what he sees is a statue.
move('lid0', [[t, 0, 0, 0, a, 1] for t, a in ((0, HALF), (1.8, HALF), (2.5, OPEN), (4.4, OPEN), (4.8, HALF), (7.9, HALF), (8.15, SHUT), (13.4, SHUT), (14.4, HALF), (17.0, HALF), (17.2, SHUT), (17.5, HALF), (20.4, HALF), (21.1, OPEN), (24.8, OPEN), (25.0, SHUT), (25.3, OPEN), (26.6, OPEN), (27.6, HALF), (29, HALF), (30, SHUT), (32.5, SHUT), (33.4, HALF))])
move('lid1', [[t, 0, 0, 0, a, 1] for t, a in ((0, HALF + .1), (7.9, HALF + .1), (8.2, SHUT), (13.6, SHUT), (14.9, HALF), (17.05, HALF), (17.25, SHUT), (17.6, HALF), (20.5, HALF), (21.15, OPEN), (24.8, OPEN), (25.0, SHUT), (25.3, OPEN), (26.6, OPEN), (27.8, HALF), (29, HALF), (30.1, SHUT), (32.6, SHUT), (33.8, HALF + .1))])
for i in range(4): move(f'f{i}_drum', [[0, 0, 0, 0, 0, 1]] + [k for r in range(4) for t in [4.0 + .95 * r + .13 * (3 - i)] for k in ([t, 0, 0, 0, 0, 1], [t + .16, 0, 0, 0, .42, 1] + (['drum'] if i == 3 else []), [t + .30, 0, 0, 0, 0, 2])])
SCENES = (('belly', 13.6, 15.2, 17.9, 18.9, .10, 15.2, 5), ('nose', 18.7, 20.7, 28.6, 30.4, .08, 26.4, 4))      # gesture; off, there, leaves, back; rubs so far, from then on, so often
for p, t0, t1, t2, t3, rub, tr, n in SCENES:
    for j, piv, ax, a in HINGE[p]:
        k = [[0, 0, 0, 0, 0, 1], [t0 + (.3 if j == 'arm2' else .6 if j == 'palm' else 0), 0, 0, 0, 0, 1], [t1, 0, 0, 0, a, 1]]
        if j in ('arm2', 'palm', 'f0'): k += [[max(tr, t1 + .01), 0, 0, 0, a, 1]] + [[tr + (t2 - tr) * (i + 1) / (n + 1), 0, 0, 0, a + rub * (1 if i % 2 else -1) * {'arm2': .4, 'palm': 1, 'f0': 1.8}[j], 1] for i in range(n)]
        move(f'{j}_{p}', k + [[t2, 0, 0, 0, a, 1], [t3 - (.4 if j[0] == 'f' else 0), 0, 0, 0, 0, 1]])

ev = lambda ks, **at: [k + ([at[q]] if (q := f't{k[0]:g}'.replace('.', '_')) in at else []) for k in ks]
move('nod', ev([[t, 0, 0, 0, a, 1] for t, a in ((0, 0), (2.5, 0), (13.6, 0), (15.2, .02), (18.7, 0), (20.6, .05), (28.6, .03), (30, .09), (33, .09), (34.2, .02), (36.8, .02), (37.4, -.05), (37.7, .10), (38.4, 0))], t2_5='eye', t15_2='scratch', t30='doze', t37_7='blow'))
# ------------------------------------------------------------ the visitors
W = pe.WALK
def at(n, p): f = pe.FOLK[n]; a = math.radians(f['ry']); x, y, z = np.array(p) * f['s']; return np.array([f['x'] + x * math.cos(a) + z * math.sin(a), W[3] + y, W[2] - x * math.sin(a) + z * math.cos(a)])
def ax(n, v): return R((at(n, v) - at(n, (0, 0, 0))) / pe.FOLK[n]['s'])
for n in pe.FOLK: node(n, pivot=R(at(n, (0, 0, 0))), axis=[0, 1, 0]); node(n + 'head', parent=n, pivot=R(at(n, (0, pe.NECK, 0))), axis=[0, 1, 0]); [node(n + a, parent=n, pivot=R(at(n, (s * .31, pe.SHOULDER, 0))), axis=ax(n, (1, 0, 0))) for a, s in (('armr', -1), ('arml', 1))]
def turns(n, *k): move(n, [[t, 0, y, 0, a, 1] + e for t, a, y, *e in k])
def hops(*ts, h=.30): return [q for t in ts for q in ((t, 0, 0), (t + .17, 0, h), (t + .34, 0, 0))]
Q = math.pi / 2; wob = lambda f, n=14, a=.06, s=0: [(round(T * i / n + .7 * math.sin(i * 2.3 + s), 2) if i else 0, a * math.sin(i * 2.4 + f), 0) for i in range(n)]
turns('guide', (0, 0, 0), (7.4, 0, 0), (7.9, Q * .8, 0, 'turn'), (8.3, Q, 0, 'freeze'), (12.8, Q, 0), (13.5, 0, 0), (20.3, 0, 0), (20.9, Q * .8, 0, 'turn'), (21.3, Q, 0, 'freeze'), (26.0, Q, 0), (26.8, 0, 0)); turns('guidehead', *wob(0, a=.25)); turns('guidearmr', *wob(1, 20, .22)); turns('guidearml', (0, 0, 0), (2, -.5, 0), (3, .1, 0), (5, -.6, 0), (6.4, 0, 0), (15, -.5, 0), (16.5, 0, 0), (23.4, 0, 0), (24, -.9, 0, 'shrug'), (24.9, -.9, 0), (25.4, 0, 0), (30, -.5, 0), (32, 0, 0))
turns('small', *sorted([(0, 0, 0)] + hops(2.9, 3.3, 3.7, 14.9, 15.3, 15.7, 19.3, 19.7, 26.9, 27.3))); turns('smallarmr', (0, 0, 0), (8.6, 0, 0), (9.6, 1.25, 0), (14.2, 1.25, 0), (14.6, 0, 0), (21.6, 0, 0), (23, 1.25, 0), (26.4, 1.25, 0), (26.8, 0, 0)); turns('smallhead', (0, 0, 0), (3.9, 0, 0), (4.3, 1.0, 0), (6.6, 1.0, 0), (7, 0, 0), (16.2, 0, 0), (16.5, 1.0, 0), (18.6, 1.0, 0), (19, 0, 0), (24.6, 0, 0), (25, -1.0, 0), (26, -1.0, 0), (26.5, 0, 0)); turns('smallarml', *wob(2))
turns('tall', (0, 0, 0), (30, 0, 0), (31.5, -.5, 0), (34, -.5, 0), (35, 0, 0)); turns('tallhead', (0, 0, 0), (4.9, 0, 0), (5.6, -.9, 0), (6.8, -.9, 0), (7.4, 0, 0), (16.9, 0, 0), (17.6, -.9, 0), (19.0, -.9, 0), (19.8, 0, 0)); turns('tallarmr', *wob(3, 10, .05)); turns('tallarml', *wob(3, 10, .05))
turns('scratch', *wob(4, 9, .08)); turns('scratchhead', *wob(5, 9, .16)); turns('scratcharmr', *[(round(i * .22 + (6 if i > 24 else 0) + (12 if i > 50 else 0), 2), .14 * (i % 2), 0) for i in range(74)]); turns('scratcharml', *wob(6))
turns('hips', *wob(7, 8, .07, 1)); turns('hipshead', (0, 0, 0), (8.8, 0, 0), *[(9.4 + .4 * i, .35 * (-1) ** i, 0) for i in range(5)], (11.8, 0, 0), (22, 0, 0), *[(22.4 + .4 * i, .35 * (-1) ** i, 0) for i in range(5)], (25, 0, 0)); turns('hipsarmr', *wob(8, 6, .03)); turns('hipsarml', *wob(9, 6, .03))
# --------------------------------------------------------------- herons
Z_ = np.load(f'{RAW}/sleeper.npz')
def top(part, x, z, r=.35): V = Z_[part + '|V']; q = V[(np.abs(V[:, 0] - x) < r) & (np.abs(V[:, 2] - z) < r)]; return np.array([x, q[:, 1].max() - .04, z])
def heron(i, spot, t0, t1, frm, to, yaw, e0='', e1=''):      # comes, stands, goes; twice as big as life would have them, or nobody sees them
    node(f'sit{i}', pivot=[0, 0, 0], axis=[0, 1, 0]); node(f'fly{i}', pivot=[0, 0, 0], axis=[0, 1, 0]); far = [0, -1000, 0]; k = [[0, *far, 0, 3], [t0, *spot, yaw, 1] + ([e0] if e0 else []), [t0 + 1.2, *spot, yaw + .5, 1], [t0 + 2.4, *spot, yaw, 1]]; move(f'sit{i}', k + ([[t1 - .6, *spot, yaw - .3, 3]] if t1 - .6 > t0 + 2.4 else []) + [[t1, *far, 0, 3]])
    def leg(a, b, ta, tb, n, land): P = [(1 - u) ** 2 * a + 2 * u * (1 - u) * ((a + b) / 2 + [0, 2.2 if land else 1.0, 0]) + u * u * b for u in np.linspace(0, 1, n)]; return [[ta + (tb - ta) * (1 - (1 - j / (n - 1)) ** 1.5 if land else (j / (n - 1)) ** .75), *P[j], math.atan2(-(P[min(j + 1, n - 1)] - P[max(j - 1, 0)])[2], (P[min(j + 1, n - 1)] - P[max(j - 1, 0)])[0]), 0] for j in range(n)]
    s = np.array(spot) + [0, .5, 0]; A, B_ = leg(np.array(frm, float), s, t0 - 4.2, t0, 9, True), leg(s, np.array(to, float), t1, min(t1 + 4, T - .05), 9, False); K = A + [[t0 + .01, *far, 0, 3]] + B_; K[8][5] = 3; K[0][5] = 0
    for a, b in zip(K, K[1:]):
        while abs(b[2]) < 900 and abs(a[2]) < 900 and b[4] - a[4] > math.pi: b[4] -= 2 * math.pi
        while abs(b[2]) < 900 and abs(a[2]) < 900 and b[4] - a[4] < -math.pi: b[4] += 2 * math.pi
    K[-1][5] = 3; move(f'fly{i}', [[0, *far, 0, 3]] + K + [[K[-1][0] + .02, *far, 0, 3]])
    for w, sg in (('a', -1), ('b', 1)): node(f'fly{i}{w}', 'swing', parent=f'fly{i}', pivot=[0, .07, .06 * sg], axis=[1, 0, 0], amp=.62 * sg, period=round(.46 + .02 * i, 3), phase=round(.3 * i, 2))
hs = S.hd(.2, 2.35, .2); heron(0, top('head', hs[0], hs[2]), 33.8, 37.75, (-34, 6, -60), (-16, 9, -30), .4, 'bird'); heron(1, top('limbs', 15.6, -43.2), 6.2, 23.0, (44, 8, -66), (30, 9, -70), 2.6); heron(2, top('torso', -.4, -43.9), 10.6, 13.9, (-20, 7, -70), (-30, 8, -62), 2.2)
paths = []; O = [[-70, 3, -100], [-22, 1.0, -84], [26, 2.4, -92], [66, 7, -122], [34, 10, -170], [-34, 7, -166], [-84, 5, -132], [-70, 3, -100]]
for i in range(3, 10):
    k = i - 3; o = np.array([-1.9 * abs(k - 3) , .5 * math.sin(k * 2.1), 1.7 * (k - 3)]); paths.append(dict(name=f'way{i}', speed=9.0, face=1, points=[R(np.array(p) + [o[0] * .3, o[1], o[2]]) for p in O])); node(f'fly{i}', 'travel', path=f'way{i}', pivot=[0, 0, 0], gap=[0, 0], phase=round((.12 - .006 * abs(k - 3)) % 1, 4))
    for w, sg in (('a', -1), ('b', 1)): node(f'fly{i}{w}', 'swing', parent=f'fly{i}', pivot=[0, .07, .06 * sg], axis=[1, 0, 0], amp=.5 * sg, period=round(.62 + .017 * k, 3), phase=round(k * .13 % 1, 2))
# ------------------------------------------------------- the fight is felt here
on('ko', 'hold', seconds=9); on('ko', 'gust', amount=.9, seconds=5, delay=.2); on('slam', 'gust', least=1.1, amount=.4, seconds=2.4); on('victory', 'gust', amount=.6, seconds=6, delay=1)
for k, n in enumerate(pe.FOLK): on('ko', 'hop', n, amount=-.34 * pe.FOLK[n]['s'], seconds=1.7, delay=.10 + .05 * k); on('slam', 'hop', n, least=1.0, amount=-.16 * pe.FOLK[n]['s'], seconds=.7, delay=.04 * k)
for j, *_ in HINGE['thumb']: [move(f'{j}_{p}', [[0, 0, 0, 0, 0, 1]]) for p in ('thumb', 'near', 'shrug') if not any(t['node'] == f'{j}_{p}' for t in tracks if 'node' in t)]      # a joint without a timetable does not listen
# After a K.O. he holds his breath with wide eyes. Only when the camera of the victory has come to rest and shows him (reaction "watch") he winks and puts a thumb up:
# beside his chin when his head is free in the picture ("seen"), else further right ("seen2"). The guide turns round, and the thumb stays up.
SEC = 6.2; node('see_near', pivot=R(S.hd(.9, .3, 2.0)), axis=[0, 1, 0]); node('see_far', pivot=[5.4, 1.0, -39.5], axis=[0, 1, 0])
def still(on_, sec, but=None):
    for p in USED:
        for j, piv, a_, a in HINGE[p]: on(on_, 'pose', f'{j}_{p}', amount=round(a, 4) if p == but else 0, seconds=sec, delay=.25 + (.15 if j == 'arm2' else .3 if j[0] == 'f' else 0) if but else .5)
    for i in range(4): on(on_, 'pose', f'f{i}_drum', amount=0, seconds=sec, delay=.25)
    for i in range(2): on(on_, 'pose', f'lid{i}', amount=OPEN, seconds=sec, delay=0 if but else .3)
    on(on_, 'pose', 'nod', amount=.02, seconds=sec, delay=.2)
still('ko', 12)
for on_, node_, k in (('seen', 'see_near', 0), ('seen2', 'see_far', 1)): on('victory', 'watch', node_, amount=k, seconds=4, delay=.6, event='thumb')
for on_, p in (('seen', 'near'), ('seen2', 'thumb')): still(on_, SEC, p); on(on_, 'hold', seconds=7); on(on_, 'pose', 'lid1', amount=SHUT, seconds=2.1, delay=2.0); on(on_, 'pose', 'lid1', amount=OPEN, seconds=2.2, delay=3.0); on(on_, 'pose', 'guide', amount=Q, seconds=3.6, delay=2.6)


# ------------------------------------------------------------------- tagging
def shade(P):      # how much of the crown lies between a spray and the light: second UV, x = 0 open, 1 deep inside
    C = P.reshape(-1, 4, 3).mean(1); q = np.zeros(len(C)); size = np.ptp(P, 0).max()
    for d, w in ((np.array(skylight.SUN), .5), (np.array((0, 1.0, 0)), .5)):
        d = d / np.linalg.norm(d); v = C[None] - C[:, None]; t = v @ d; off = np.linalg.norm(v - t[..., None] * d, axis=2); q += w * ((t > .03 * size) * np.exp(-(off / (.06 * size)) ** 2)).sum(1)
    return np.clip(q / max(np.percentile(q, 88), 1e-6), 0, 1).repeat(4)
def sunny(P, v):      # where the low sun reaches the forest: a clearing round the Sleeper and single crowns further off; between them, and below every crown, it is dark
    C = P.reshape(-1, 4, 3).mean(1); r = np.random.default_rng(12); x, z = C[:, 0], C[:, 2]; pool = np.exp(-((x - 5) / 24) ** 2 - ((z + 64) / 24) ** 2); far = np.clip((-z - 110) / 90, 0, 1); wave = .5 + .5 * np.sin(x * .11 + 1.3 * np.sin(z * .07)) * np.cos(z * .09 + .8); s = .92 - .72 * pool - .45 * wave - .35 * far + r.uniform(-.14, .14, len(C)); s = np.clip(s, .02, .86).repeat(4); return np.clip(s + np.where(v < .5, .30, -.10), 0, 1)
def smooth(P):      # normals of palms, ferns and climbers: from the surface itself, turned to the sky, the same where two pieces of a frond meet
    Q = P.reshape(-1, 4, 3); n = np.cross(Q[:, 2] - Q[:, 0], Q[:, 3] - Q[:, 1]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9; n *= np.where(n[:, 1:2] < 0, -1, 1); n = (n * .8 + [-.30, .55, .45]).repeat(4, 0); _, k = np.unique(np.round(P, 3), axis=0, return_inverse=True); k = k.ravel(); t = np.zeros((k.max() + 1, 3)); np.add.at(t, k, n); return t[k]
out = {}
for n in g.nodes:
    e = n['d'].setdefault('extras', {}); mod = e.get('kb_module', '')
    if mod in ('floor', 'sky', 'lake', 'land'): continue
    if mod == 'near': continue
    nd = nid[mod.split('|')[0][5:]] if mod.startswith('node:') else 0
    for p in n['prims']:
        P = p['POSITION'].astype('f8'); N = len(P); t = np.zeros((N, 4), 'u1'); t[:, 0] = nd; kind = 'body'
        if mod.startswith('leaf'):
            v = p['TEXCOORD_0'][:, 1] % .5 * 2; t[:, 2] = np.where(v > .5, 255, 90) if N < 1 else np.clip(255 * (.25 + .75 * v), 0, 255); t[:, 3] = LEAF; kind = 'leaves'; t[:, 0] = nid['head'] if mod.endswith('|head') else 0; NN = np.zeros((N, 3)); K = np.zeros(N); C = P.reshape(-1, 4, 3).mean(1); lab = np.zeros(len(C), int)
            if mod in ('leaf3', 'leaf2'):      # several plants in one group: apart by their place
                from scipy.cluster.vq import kmeans2
                lab = kmeans2(C[:, [0, 2]], 7, seed=2, minit='++')[1]
            for k in range(lab.max() + 1):
                q = (lab == k).repeat(4)
                if mod.endswith('v') or mod.startswith('leafs') or mod == 'leaf2': NN[q] = smooth(P[q]); K[q] = .22
                elif q.any(): c = np.median(P[q], 0) - [0, .10 * np.ptp(P[q][:, 1]), 0]; r = np.random.default_rng(3).normal(0, .22, (q.sum() // 4, 3)).repeat(4, 0); NN[q] = (P[q] - c) / np.ptp(P[q], 0).clip(.5) * 2 + r + [0, .25, 0]; K[q] = shade(P[q])
            p['NORMAL'] = (NN / np.linalg.norm(NN, axis=1, keepdims=True)).astype('f4'); p['TEXCOORD_1'] = np.stack((K, 0 * K + 1), 1).astype('f4')
        elif mod == 'below': low = P[:, 1] < WY - .05; t[low, 2] = np.round(255 * np.clip((WY - P[low, 1]) / 12, 0, 1)); t[low, 3] = WAVE; kind = 'below'
        elif mod == 'grove': kind = 'grove'; v = p['TEXCOORD_0'][:, 1] * 4 % 1; t[:, 2], t[:, 3] = np.where(v < .5, 70, 0), LEAF; p['NORMAL'] = np.tile(np.array([[-.60, .60, .53]], 'f4'), (N, 1)); p['TEXCOORD_1'] = np.stack((sunny(P, v), np.ones(N)), 1).astype('f4')
        elif mod.startswith('fall'):
            kind = 'air'; t[:, 2], t[:, 3] = int(mod.split('|')[1]), FLOW; y = P[:, 1].reshape(-1, 4); top = (y > y.mean(1, keepdims=True)).ravel(); hi, lo = dict(a=(0, .55), b=(.55, 1), y=(1, .6), z=(.6, 0)).get((mod.split('|') + [''])[2], (1, 1)); p['TEXCOORD_1'] = np.stack((np.where(top, hi, lo), np.ones(N)), 1).astype('f4')      # second UV of see-through things: x = how much is there, y = 1 says so
        elif mod == 'spray': kind = 'air'; t[:, 2], t[:, 3] = 7, DRIFT; p['TEXCOORD_1'] = np.ones((N, 2), 'f4')
        elif mod in ('wet', 'shaft'): kind = 'air'
        elif mod == 'mist': kind = 'air'; t[:, 2], t[:, 3] = 40, DRIFT
        elif mod in ('woods', 'walk'): kind = 'woods'
        elif '|eye' in mod: kind = 'glow'
        elif 'kb_lightmap' not in e: kind = 'arm'
        p['life'] = t; out.setdefault(kind, {}).setdefault(p['mat'], []).append(p)
    n['prims'] = [dict(idx=np.zeros(0, 'u4'), mat=0)]; n['free'] = e.get('kb_lightmap', -1)
want = {'body': lambda l: l == 2, 'woods': lambda l: l == 1}
for kind, by in out.items():
    ok = want.get(kind, lambda l: l == -1); n = next(n for n in g.nodes if 'free' in n and ok(n['free']) and not n.get('used')); n['used'] = 1; e = n['d']['extras']; e['kb_life'], e['kb_module'] = 1, kind; prims = []
    for mat, ps in by.items():
        base = np.cumsum([0] + [len(p['POSITION']) for p in ps]); keys = [k for k in ('POSITION', 'NORMAL', 'TEXCOORD_0', 'TEXCOORD_1', 'life') if all(k in p for p in ps)]
        prims.append(dict(mat=mat, idx=np.concatenate([p['idx'] + b for p, b in zip(ps, base)]), **{k: np.concatenate([p[k] for p in ps]) for k in keys}))
    n['prims'] = prims; print(kind, len(prims), 'draws', sum(len(p['idx']) for p in prims) // 3, 'triangles')
g.save(f'{OUT}/{NAME}.glb')
masks = json.load(open(f'{RAW}/arena.json')).get('keymasks', [])
L = dict(seed=9, wind=[.6, 0, .2], prewarm=60, sky=0, nodes=nodes, paths=paths, channels=chans, kinds=[], lanes=[], vents=[], tracks=tracks, sun='sun', fogSun=[.070, .058, .040], fogSunPower=9, gust=.5, heat=0, reacts=reacts, litter=dict(count=130, motes=240, area=[-12, -6.0, 12, 6.5], trees=[[-7.5, 6.5, -4.5, 3.2], [7.5, 7.0, -5.0, 3.0]], size=.055, wind=1, lying=.72, colors=[[.16, .20, .03], [.30, .24, .05], [.22, .12, .04], [.10, .15, .03], [.34, .20, .05], [.20, .16, .05]]), moving=3 if len(masks) > 3 else -1, floorMap=R((14 / 28, 1 / 28, 6.2 / 16.2, 1 / 16.2)) if len(masks) > 3 else [0, 0, 0, 0], groups=[])
json.dump(L, open(f'{OUT}/life.json', 'w'), indent=0); print(len(nodes), 'nodes', len(chans), 'channels', len(reacts), 'reactions', len(tracks), 'tracks')
