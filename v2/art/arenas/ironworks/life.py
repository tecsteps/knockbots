"""Starts the works: gives the GLB of build.py its movement; needs only python3 with numpy and Pillow.   life.py BAKE_DIR OUT_DIR
Vertex colour = node, light channel, amount and kind of sway (engine/src/life/format.h). The module names come from mill.py.
Ladle, founder, slab and press keep one timetable of MASTER seconds; at a K.O. it stands still for a while."""
import json, math, os, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '../neon/live')]; sys.dont_write_bytecode = True
from glb import Glb, comps
RAW, OUT = sys.argv[1:3]; NAME = 'ironworks'; os.makedirs(OUT, exist_ok=True)
# the numbers of mill.py, which needs Blender's mathutils
HY = -8.0; YAW = math.radians(16.0); FOUNDER = np.array([-3.1, HY + .3, -41.0]); SX, SY, UP, LOW = 2.45, 8.35, 2.75, 2.95; LADLE = np.array([1.75, .95, -39.4]); TIP = 62.0; PRESS, FURN = np.array([-10.4, 1.5, -25.0]), np.array([11.6, 1.7, -27.0]); EDGE = -6.2; T = 40.0
g = Glb(f'{RAW}/{NAME}.glb'); chans, cid, nodes, nid, reacts, tracks = [], {}, [], {}, [], []
R = lambda p: [round(float(v), 4) for v in p]
def chan(n, script='steady', **k): cid[n] = len(chans); chans.append(dict(name=n, script=script, **k))
def node(n, kind='fixed', **k): nid[n] = len(nodes) + 1; nodes.append(dict(name=n, kind=kind, **k))
def on(ev, what, target='', **k): reacts.append(dict(on=ev, what=what, target=target, **k))
def rotY(a, p): return np.array([p[0] * math.cos(a) + p[2] * math.sin(a), p[1], -p[0] * math.sin(a) + p[2] * math.cos(a)])
def place(c, ry, p): return np.asarray(c) + rotY(math.radians(ry), np.asarray(p, float))
def body(p): return FOUNDER + rotY(YAW, np.asarray(p, float))
def thin(keys):
    """Leaves out the keys that lie on the straight way between their neighbours (half a millimetre, a fiftieth of a degree)."""
    out = [keys[0]]; i = 0
    while i < len(keys) - 1:
        j = i + 1
        while j + 1 < len(keys) and all(len(k) == 6 and k[5] == 0 for k in keys[i + 1:j + 2]) and keys[i][5] == 0 and all(abs(k[c] - (keys[i][c] + (keys[j + 1][c] - keys[i][c]) * (k[0] - keys[i][0]) / (keys[j + 1][0] - keys[i][0]))) < (.0005 if c < 4 else .0004) for k in keys[i + 1:j + 1] for c in (1, 2, 3, 4)): j += 1
        out.append(keys[j]); i = j
    return out
def move(n, keys, period=T, phase=0): tracks.append(dict(node=n, period=period, phase=phase, keys=thin([[round(float(k[0]), 3)] + [round(float(v), 4) for v in k[1:5]] + list(k[5:]) for k in keys])))
def glow(n, keys, period=T, phase=0): tracks.append(dict(channel=n, period=period, phase=phase, keys=[list(k) for k in keys]))
OFF = -1000

# ------------------------------------------------------------------- light
chan('steady'); chan('day', 'hum', level=.30, hum=.22, humHz=.03); chan('day1', 'hum', level=.20, hum=.3, humHz=.021); chan('day2', 'hum', level=.13, hum=.3, humHz=.017)
for n, l in (('fire', 1.0), ('billet', .85), ('melt', .8), ('slab', 1.0), ('slabB', .82)): chan(n, 'hum', level=l, hum=.10, humHz=.9)
chan('eye', 'blink', period=7.1, duty=.975); chan('runner0', 'hum', level=.9, hum=.18, humHz=.35); chan('runner1', 'hum', level=.75, hum=.22, humHz=.27)
for n in ('haze', 'swell', 'ember', 'pour2', 'weld', 'stream', 'pour', 'basin', 'strike', 'grind', 'mouth0', 'mouth1', 'mouth2', 'dust0', 'dust1', 'dust2'): chan(n, 'track')
for k in range(8): chan(f'lamp{k}', 'neon' if k in (1, 4) else 'tube' if k == 6 else 'hum', level=(1, .9, 1, .8, .9, 1, .8, .9)[k], hum=.05, humHz=1.7 + .13 * k, **(dict(stutter=6, every=(0, 41, 0, 0, 67, 0, 53)[k], dark=(0, 5, 0, 0, 9, 0, 14)[k], pos=[0, 3, -30]) if k in (1, 4, 6) else {}))
for i in range(3): chan(f'row{i}', 'hum', level=(.8, .65, .9)[i], hum=.06, humHz=.7 + .2 * i)
for i in range(2): chan(f'gauge{i}', 'hum', hum=.12, humHz=.5)
for i in range(3): chan(f'desk{i}', 'blink', period=(3.7, 5.9, 2.9)[i], duty=(.6, .75, .45)[i], phase=.3 * i)

# ------------------------------------------------- the founder: ladle and arms
def ease(t, *k):      # keys (time, value), soft from one to the next
    for (t0, a), (t1, b) in zip(k, k[1:]):
        if t <= t1: u = max(0, (t - t0) / (t1 - t0)); return a + (b - a) * u * u * (3 - 2 * u)
    return k[-1][1]
def settle(t, t0, amp, hz, tau): return amp * math.exp(-(t - t0) / tau) * math.sin((t - t0) * 2 * math.pi * hz) if t > t0 else 0      # heavy things do not stop at once
def tilt(t): return ease(t, (4.4, 0), (5.2, -2.5), (8.4, 47), (11.6, 62), (15.0, 59), (19.2, 0)) + settle(t, 19.2, 3.0, .55, 1.1)
def lean(t): return ease(t, (0, 0), (2.2, .6), (4.4, -2.4), (5.4, -2.9), (8.6, 1.7), (12, 2.3), (15.2, 1.9), (19.4, -.9), (22, 0)) + settle(t, 19.4, .5, .5, 1.2) + .22 * math.sin(2 * math.pi * t / 5)      # degrees about z, + = away from the ladle; he goes into it first, then lifts with his back
HIP = body((0, 4.5, 0)); times = np.concatenate([np.arange(0, 24.01, .4), np.arange(25, 40, 1.0), [40]])
def about_hip(a, p): a = math.radians(a); d = np.asarray(p) - HIP; return HIP + np.array([d[0] * math.cos(a) - d[1] * math.sin(a), d[0] * math.sin(a) + d[1] * math.cos(a), d[2]])
node('founder', 'track', pivot=R(HIP), axis=[0, 0, 1]); move('founder', [[t, 0, 0, 0, math.radians(lean(t)), 0] for t in times]); node('fhead', 'track', parent='founder', pivot=R(body((0, 9.3, .1))), axis=[0, 1, 0])
sh = body((SX, SY, .25)); hinge = -rotY(YAW, [1, 0, 0]); node('turnR', 'track', parent='founder', pivot=R(sh), axis=[0, 1, 0]); node('armR', 'track', parent='turnR', pivot=R(sh), axis=R(hinge)); node('foreR', 'track', parent='armR', pivot=R(sh - [0, UP, 0]), axis=R(hinge))
ks = [[], [], []]; err = 0
for t in times:
    a = -math.radians(tilt(t)); hx, hy = -1.86, .05; grip = about_hip(-lean(t), LADLE + np.array([hx * math.cos(a) - hy * math.sin(a), hx * math.sin(a) + hy * math.cos(a), .15])); rest = sh + rotY(YAW, [.05, -4.9, 1.5]); w = ease(t, (.8, 0), (4.0, 1), (20.6, 1), (23.6, 0)); h = rest + (grip - rest) * w + np.array([0, 0, .9 * math.sin(math.pi * w)]); d = h - sh; r_ = min(np.linalg.norm(d), (UP + LOW) * .995)
    flat = np.array([d[0], 0, d[2]]); psi = math.atan2(flat[0], flat[2]) - YAW; el = math.acos(np.clip((UP ** 2 + LOW ** 2 - r_ * r_) / (2 * UP * LOW), -1, 1)); up_ = math.atan2(np.linalg.norm(flat), -d[1]); q = up_ - math.acos(np.clip((UP ** 2 + r_ * r_ - LOW ** 2) / (2 * UP * r_), -1, 1)); ks[0].append([t, 0, 0, 0, psi, 0]); ks[1].append([t, 0, 0, 0, q, 0]); ks[2].append([t, 0, 0, 0, math.pi - el, 0])
    f = np.array([math.sin(psi + YAW), 0, math.cos(psi + YAW)]); e = sh + UP * (math.sin(q) * f - math.cos(q) * np.array([0, 1, 0])); q2 = q + math.pi - el; err = max(err, np.linalg.norm(e + LOW * (math.sin(q2) * f - math.cos(q2) * np.array([0, 1, 0])) - h))
for n, k in zip(('turnR', 'armR', 'foreR'), ks): move(n, k)
print('hand misses by', round(err, 3), 'm; swing of shoulder', [round(x[4], 2) for x in ks[0][::8]])
LOOK, WORK, HALL = -.22, .72, -.80      # to the fight, to the ladle, to the press
move('fhead', [[0, 0, 0, 0, LOOK, 1], [1.6, 0, 0, 0, LOOK, 1], [3.0, 0, 0, 0, WORK, 1], [12.0, 0, 0, 0, WORK + .05, 1], [12.7, 0, 0, 0, LOOK, 1], [14.0, 0, 0, 0, LOOK, 1], [14.8, 0, 0, 0, WORK, 1], [20.5, 0, 0, 0, WORK, 1], [21.6, 0, 0, 0, LOOK, 1], [26.0, 0, 0, 0, LOOK + .05, 1], [27.2, 0, 0, 0, HALL, 1], [30.0, 0, 0, 0, HALL, 1], [31.4, 0, 0, 0, LOOK, 1], [39, 0, 0, 0, LOOK, 1]])
shl = body((-SX, SY, .25)); node('armL', 'swing', parent='founder', pivot=R(shl), axis=R(hinge), amp=.05, period=8.3); node('foreL', 'swing', parent='armL', pivot=R(shl - [0, UP, 0]), axis=R(hinge), amp=.07, period=8.3, phase=.2); node('rabble', parent='foreL')
node('yoke', 'swing', pivot=R(LADLE + [0, 9.8, 0]), axis=[0, 0, 1], amp=.003, period=5.1); node('ladle', 'track', parent='yoke', pivot=R(LADLE), axis=[0, 0, 1]); move('ladle', [[0, 0, 0, 0, 0, 0]] + [[t, 0, 0, 0, -math.radians(tilt(t)), 0] for t in times[(times > 4) & (times < 24)]] + [[40, 0, 0, 0, 0, 0]])
def lip(t): a = math.radians(tilt(t)); return np.array([1.73 * math.cos(a) + 1.52 * math.sin(a), -1.73 * math.sin(a) + 1.52 * math.cos(a), 0])      # where the metal leaves the ladle: the stream goes with it
LIP = np.array([2.14, -.74, 0]); ts = np.arange(7.8, 16.41, .43); node('stream', 'track'); move('stream', [[0, 0, OFF, 0, 0, 3]] + [[t, *(lip(t) - LIP), 0, 0] + (['pour'] if i == 0 else []) for i, t in enumerate(ts)] + [[16.45, 0, OFF, 0, 0, 3]])
for n, fall, per in (('beads', .8, .10), ('drips', 1.0, .14)): node(n, 'track', parent='stream'); move(n, [[0, 0, 0, 0, 0, 0], [per, 0, -fall, 0, 0, 0]], per)      # one step down and again: drops without end
glow('stream', [[0, 0, 3], [7.8, .1, 1], [8.3, 1, 0], [15.4, .95, 1], [16.4, .15, 3], [16.5, 0, 3]]); glow('pour', [[0, 0, 3], [7.9, 0, 1], [9.0, .92, 1], [10.6, 1.05, 1], [12.4, .93, 1], [14.6, 1.0, 1], [16.6, 0, 3]]); glow('haze', [[0, 0, 3], [7.8, 0, 1], [11, .44, 1], [15.2, .40, 1], [20, 0, 3]]); glow('swell', [[0, 0, 3], [7.6, 0, 1], [10.4, 1, 1], [15.2, .96, 1], [19.5, 0, 3]]); glow('ember', [[0, .10, 1], [8.0, .06, 1], [12.5, 1, 1], [16.0, 1.05, 1], [30, .16, 1]]); glow('pour2', [[0, 0, 3], [9, 0, 1], [10.5, 1, 1], [18, .9, 1], [19.5, 0, 3]], 29, .1); glow('weld', [[0, 0, 3], [4, 0, 1], [4.3, 1, 1], [5.0, .55, 1], [5.7, 1, 1], [6.5, .6, 1], [7.4, 1, 1], [7.9, 0, 3]], 13); glow('basin', [[0, .30, 1], [8.0, .24, 1], [9.4, 1.6, 1], [16.4, 1.5, 1], [28, .5, 1]])

# --------------------------------------------------------------- slab and press
for n, ph in (('slabA', .05), ('slabB', .55)):      # one comes through every ten seconds
    node(n, 'track', pivot=[0, .30, -8.2], axis=[1, 0, 0]); move(n, [[0, 0, OFF, 0, 0, 3], [2.0, -21, 0, 0, 0, 0, 'slab'], [19.5, 21, 0, 0, 0, 3], [19.6, 0, OFF, 0, 0, 3]], 20, ph)
P = 5.0; node('ram', 'track'); move('ram', [[0, 0, 0, 0, 0, 0], [2.55, 0, 0, 0, 0, 2], [3.0, 0, -1.56, 0, 0, 3, 'press'], [3.5, 0, -1.56, 0, 0, 1], [4.9, 0, 0, 0, 0, 0]], P); node('billet'); glow('strike', [[0, 0, 3], [2.97, 0, 0], [3.05, 1, 1], [4.2, 0, 3]], P)
for i in range(3): node(f'dust{i}', 'track'); d = .15 + .2 * i; move(f'dust{i}', [[0, 0, OFF, 0, 0, 3], [d, 0, 0, 0, 0, 2], [3.6 + d, .3, -7.5, 0, 0, 3], [3.7 + d, 0, OFF, 0, 0, 3]], P, .4); glow(f'dust{i}', [[0, 0, 0], [d, 0, 1], [d + .5, .42 - .08 * i, 1], [3.5 + d, 0, 3]], P, .4)
for i in range(4): node(f'needle{i}', 'swing', pivot=[round(float(v), 4) for v in place((-6.6, 0, -5.35), 14, (-.585 + .39 * i, 1.385, -.15))], axis=R(rotY(math.radians(14), [0, 0, 1])), amp=(.35, .16, .5, .1)[i], period=(4.1, 2.3, 7.7, .9)[i], phase=.2 * i); on('slam', 'swing', f'needle{i}', amount=.7, seconds=1.2); on('ko', 'swing', f'needle{i}', amount=1.3, seconds=2.5); on('hit', 'swing', f'needle{i}', least=.8, amount=.3, seconds=.7)
for i in range(3):
    node(f'door{i}', 'track'); per, ph, lo = ((31, .2, .14), (20, .55, .16), (43, .7, .14))[i]; move(f'door{i}', [[0, 0, .05, 0, 0, 0], [3, 0, .05, 0, 0, 1, 'door'] if i == 1 else [3, 0, .05, 0, 0, 1], [4.6, 0, 1.95, 0, 0, 0], [11, 0, 1.95, 0, 0, 2], [11.9, 0, .05, 0, 0, 0]], per, ph); glow(f'mouth{i}', [[0, lo, 0], [3, lo, 1], [4.8, 1, 1], [8, .9, 1], [11, 1, 1], [12, lo, 0]], per, ph)

# -------------------------------------------------------------------- the shift
# Everybody is a jointed figure (../figure.py): hands on their tool, weight on one foot, then on the other, a look at the fight in the pauses.
sys.path.insert(0, os.path.join(HERE, '..')); from figure import Figure, HX, curve, sway, thin as fewer
def keys(n, ks, period, phase=0): move(n, fewer(ks, .008, .012), period, phase)
def tool(name, f, pivot, at, period, phase=0):      # at(t) -> offset in own metres and pitch about the hands
    node(name, 'track', parent=f.n, pivot=R(f.at(pivot)), axis=R(f.R @ [1, 0, 0])); keys(name, [[float(t), *(f.R @ (np.array(at(t % period)[:3], float) * f.s)), float(at(t % period)[3]), 0] for t in np.append(np.arange(0, period, .1), period)], period, phase)
def on_tool(at, pivot, p, t): x, y, z, a = at(t); d = np.subtract(p, pivot); return np.add(pivot, [x, y, z]) + [d[0], d[1] * math.cos(a) - d[2] * math.sin(a), d[1] * math.sin(a) + d[2] * math.cos(a)]
TOL = dict(step=.1, dp=.012, da=.03)

# at the press: four blows. He holds the block, gives with the blow, draws back; after the third he straightens up and looks over
S20 = 20.0; f = Figure('smith', place(PRESS, 10, (3.9, -3.35, 1.9)), -60, 1.25); f.nodes(node); GR = (0, 1.0, .40); s1, s2 = sway(S20, .025, 41), sway(S20, .05, 42); ks = []
for b in range(4): t0 = 5.0 * b; w = (0, .03, -.02, .02)[b]; ks += [(t0 + .3, (.0, .0, .02 + w, .02)), (t0 + 1.4, (.02 * (-1) ** b, .02, .10 + w, .03)), (t0 + 2.7, (0, .0, .12 + w, .02)), (t0 + 3.0, (0, -.04, .11 + w, .05)), (t0 + 3.18, (0, .05, .03 + w, -.05)), (t0 + 3.5, (0, .01, -.02 + w, .0))] + ([(t0 + 4.4, (0, .02, -.13, .07))] if b != 2 else [(t0 + 3.9, (0, -.10, -.18, .16)), (t0 + 4.8, (0, -.12, -.18, .17))])
tg = curve(S20, *ks); brace = curve(S20, *[q for b in range(4) for q in ((5 * b + .2, .15), (5 * b + 2.4, .9), (5 * b + 3.05, 1.25), (5 * b + 3.5, .6), (5 * b + 4.4, .15))]); look = curve(S20, (0, 0), (12.9, 0), (13.8, 1), (15.2, 1), (15.9, 0), (18.3, 0), (18.7, .45), (19.2, 0))
def pose(t): b = brace(t); g = tg(t); l = look(t); return dict(hip=(.05 * math.sin(2 * math.pi * t / 10 + .8) + s1(t), -.03 - .07 * b, -.06 * b + .35 * g[2]), yaw=.12 + .10 * l, bend=.10 + .16 * b - .06 * l, twist=-.10 + .28 * l, head=1.05 * l + s2(t), nod=.16 - .18 * l - .05 * b, hands=(on_tool(tg, GR, (-.09, 1.0, .30), t), on_tool(tg, GR, (.085, 1.0, .53), t)), feet=((-HX - .04, 0, .20), (HX + .05, 0, -.16)))
f.act(move, pose, S20, marks=(3.0, 8.0, 13.0, 18.0), **TOL); tool('tongs', f, GR, tg, S20); print('smith', f.keys, 'keys, hands miss by', round(f.miss, 2))

# at the furnace, when the middle door opens: rake in, pull, rake in, pull; then he leans on the rake, shakes an arm and looks round
f = Figure('stoker', place(FURN, -9, (-1.3, -4.84, 2.5)), 163, 1.2); f.nodes(node); GK = (0, 1.03, .40); s1, s2 = sway(S20, .03, 43), sway(S20, .05, 44)
rk = curve(S20, (0, (0, -.04, -.26, .06)), (3.6, (0, .0, -.24, .03)), (4.6, (0, .06, -.22, .02)), (5.6, (.02, .02, .22, .04)), (6.0, (.05, -.02, .24, .07)), (6.9, (.04, -.05, -.20, .06)), (7.4, (-.02, .05, -.20, .02)), (8.2, (-.04, .02, .25, .04)), (8.6, (-.06, -.02, .26, .07)), (9.6, (-.02, -.05, -.24, .06)), (10.4, (0, .06, -.30, -.02)), (12.0, (.02, -.02, -.28, .10)), (19.2, (.02, -.02, -.28, .10)))
look = curve(S20, (0, .0), (11.6, 0), (12.8, 1), (16.4, 1), (17.6, 0)); wipe = curve(S20, (0, 0), (17.4, 0), (18.0, 1), (18.9, 1), (19.6, 0))
def pose(t):
    g = rk(t); l, w = look(t), wipe(t); q = np.clip((g[2] + .26) / .5, 0, 1); a, b = on_tool(rk, GK, (-.02, 1.05, .12), t), on_tool(rk, GK, (.02, 1.03, .56), t)
    return dict(hip=(.05 * l + s1(t), -.04 - .07 * q, -.10 + .26 * q), yaw=-.10 - .45 * l, bend=.08 + .30 * q - .05 * l + .06 * w, twist=.12 * (1 - 2 * q) - .55 * l, head=-1.15 * l + s2(t), nod=.10 - .2 * q - .05 * l + .2 * w, hands=(a, b * (1 - w) + np.array([.14, 1.50 + .03 * math.sin(9 * t), .26]) * w), feet=((-HX - .03, 0, .24), (HX + .05, 0, -.20)))
f.act(move, pose, S20, phase=.55, **TOL); tool('rake', f, GK, rk, S20, .55); print('stoker', f.keys, 'keys, hands miss by', round(f.miss, 2))

# on the near bench: grinds along the casting while the sparks fly, lifts the grinder, runs a hand over it, looks up at the fight
S11 = 11.0; f = Figure('grinder', (4.75, -1.15, -11.55), -70, 1.3); f.nodes(node); GG = (0, .90, .45); s1, s2 = sway(S11, .02, 45), sway(S11, .04, 46)
gr = curve(S11, (0, (.08, .22, -.02, -.2)), (1.4, (.05, .12, .06, .0)), (2.0, (.05, .035, .10, .02)), (2.9, (-.05, .03, .15, .02)), (3.7, (.06, .035, .10, .0)), (4.6, (-.05, .03, .16, .03)), (5.6, (.05, .035, .12, .0)), (6.3, (.12, .20, .02, -.2)), (7.4, (.16, .10, -.12, -.4)), (10.0, (.16, .10, -.12, -.4)))
work = curve(S11, (0, .3), (1.9, 1), (5.7, 1), (6.6, .55), (7.9, .55), (8.7, 0), (10.2, 0)); feel = curve(S11, (0, 0), (6.2, 0), (6.8, 1), (8.0, 1), (8.6, 0)); look = curve(S11, (0, .4), (1.2, 0), (8.2, 0), (9.0, 1), (10.3, 1))
def pose(t):
    w, h, l = work(t), feel(t), look(t); a, b = on_tool(gr, GG, (-.13, .90, .54), t), on_tool(gr, GG, (.0, .93, .32), t); s_ = np.array([-.12 + .12 * math.sin(2.6 * t), .80, .58])
    return dict(hip=(.03 * math.sin(2 * math.pi * t / 5.5) + s1(t), -.04 - .05 * w, -.10 * w), yaw=.05 + .12 * l, bend=.10 + .34 * w + .04 * h, twist=.06 * math.sin(1.9 * t) * w + .28 * l, head=.72 * l + s2(t), nod=.26 * w - .10 * l, hands=(a * (1 - h) + s_ * h if l < .02 else a * (1 - l) + np.array([-.30, .80, .16]) * l, b), feet=((-HX - .05, 0, .14), (HX + .05, 0, -.14)))
f.act(move, pose, S11, marks=(2.0, 5.6), **TOL); tool('grindtool', f, GG, gr, S11); print('grinder', f.keys, 'keys, hands miss by', round(f.miss, 2)); glow('grind', [[0, 0, 3], [2, 0, 1], [2.3, 1, 1], [5.4, .9, 1], [5.7, 0, 3]], 11)

# two on the gallery and one in the hall walk to and fro: real steps, a turn at the end
for k, (n, a, b, sz, v, two, ph, kw) in enumerate((('gal0', (-14.2, -3.0, -61.7), (14.2, -3.0, -61.7), 1.15, 1.05, 1.24, .22, dict(arms=.20)), ('gal1', (14.2, -3.0, -62.3), (-14.2, -3.0, -62.3), 1.2, .86, 1.40, .60, dict(arms=.24, lean=.04)), ('hall0', (9.5, HY, -34), (3.0, HY, -100), 1.2, 1.15, 1.30, .10, dict(lean=.14, carry=[(-.36, 1.40, .06), (.36, 1.38, .06)])))):
    a, b = np.array(a, float), np.array(b, float); d = b - a; LEN = float(np.hypot(d[0], d[2])); d /= LEN; e = np.array((-d[2], 0, d[0])); f = Figure(n, a, math.degrees(math.atan2(d[0], d[2])), sz); f.nodes(node, 'track'); off = .22; way = []; t = 0
    for leg in (1, -1):
        p, q = (0, LEN) if leg > 0 else (LEN, 0); h = 0 if leg > 0 else math.pi; way.append((t, p, off * leg, h)); t += LEN / v; way.append((t, q, off * leg, h))
        for i in range(1, 6): w = i / 5 * math.pi; t += .22; way.append((t, q + leg * off * math.sin(w), off * leg * math.cos(w), h + w))
    f.walk(move, v / sz, two, **kw); move(n, [[q[0], *(d * q[1] + e * (q[2] - off)), q[3], 0] for q in way], t, ph); print(n, 'round', round(t, 1), 's', f.keys, 'keys')
for i, (x, l) in enumerate(((-4.3, 2.35), (5.35, 2.05), (9.9, 2.6))): node(f'hoist{i}', 'swing', pivot=[x, 9, EDGE - .7], axis=[.4, 0, 1], amp=.008, period=round(4.9 + .3 * i, 2), phase=.3 * i); on('slam', 'swing', f'hoist{i}', least=.6, amount=.035, seconds=3); on('ko', 'swing', f'hoist{i}', amount=.08, seconds=5)
node('crane', 'track'); move('crane', [[0, -9.5, 0, 0, 0, 1, 'crane'], [16, 9.5, 0, 0, 0, 0], [27, 9.5, 0, 0, 0, 1], [43, -9.5, 0, 0, 0, 0]], 56, .30)
paths, kinds, lanes = [], [], []
vents = [dict(pos=[-8.0, -.9, -9.6], size=.7, height=3.4, rate=14, opacity=.10), dict(pos=[8.9, -.9, -9.8], size=.6, height=3.0, rate=12, opacity=.09), dict(pos=[4.4, -4.6, -39], size=1.6, height=6.0, rate=16, opacity=.10)]

# ------------------------------------------------------- the fight is felt here
on('ko', 'hold', seconds=6.5); on('ko', 'swing', 'fhead', amount=-.5, seconds=2.6, delay=.4); on('slam', 'swing', 'fhead', least=1.0, amount=.12, seconds=1.4)
for i, (n, turn) in enumerate((('smith', 1.0), ('stoker', -1.2), ('grinder', .75), ('gal0', -1.1), ('gal1', 1.1), ('hall0', .6))):      # the works stand still at a KO; the people do not
    on('ko', 'pose', f'{n}_head', amount=turn, seconds=round(5.4 - .2 * i, 1), delay=round(.15 + .13 * i, 2)); on('ko', 'pose', f'{n}_twist', amount=round(turn * .35, 2), seconds=round(5.4 - .2 * i, 1), delay=round(.25 + .13 * i, 2)); on('slam', 'swing', f'{n}_nod', least=.8, amount=.16, seconds=.8, delay=round(.05 * i, 2))
    if n in ('stoker', 'grinder', 'gal1'): on('ko', 'pose', f'{n}_up0', amount=-2.2, seconds=round(3.6 - .2 * i, 1), delay=round(.6 + .2 * i, 2)); on('ko', 'hop', n, amount=.10, seconds=.7, delay=round(.8 + .2 * i, 2))
for k in range(8): on('ko', 'dip', f'lamp{k}', amount=.85, seconds=round(.7 + .08 * k, 2), delay=round(.05 * k, 2)); on('slam', 'dip', f'lamp{k}', least=1.0, amount=.22, seconds=.6)
on('ko', 'gust', amount=.8, seconds=5); on('ko', 'dip', 'fire', amount=-1.0, seconds=3.0, delay=.5); on('victory', 'dip', 'melt', amount=-.8, seconds=5, delay=.5)
for i in range(3): on('slam', 'dip', f'desk{i}', amount=-1.0, seconds=.6); on('ko', 'dip', f'desk{i}', amount=-1.5, seconds=3)

# ------------------------------------------------------------------- tagging
PEOPLE = tuple('node:' + n for n in ('smith', 'stoker', 'grinder', 'gal', 'hall', 'tongs', 'rake', 'grindtool')); DRIFT, SPARK, FLOW = 3, 8, 9; ALIAS = {'fire': 'fire', 'eye': 'eye', 'melt': 'melt', 'slab': 'slab', 'billet': 'billet'}
def of(mod):
    a = mod.split('#')[0].split('|')[0].split(':')
    if a[0] == 'node': return nid[a[1]], cid[a[2]] if len(a) > 2 else cid[a[1]] if a[1] == 'stream' else 0
    return (0, cid[a[1]]) if a[0] == 'chan' else (0, 0)
def hot_face(p):
    """Glowing bars and furnace mouths show the picture of one hot face from edge to edge: white-hot in the middle, dark red at the rim. Thin sides take only its colder border."""
    P, N, uv = p['POSITION'].astype('f8'), p['NORMAL'], p['TEXCOORD_0'].copy(); lab = comps(P, p['idx'])
    for c in np.unique(lab):
        q = np.nonzero(lab == c)[0]; lo, ext = P[q].min(0), np.ptp(P[q], 0); r = (P[q] - lo) / np.maximum(ext, 1e-6); ax = np.abs(N[q]).argmax(1)
        for a in range(3):
            k = ax == a
            if not k.any(): continue
            u, v = ((2, 1), (0, 2), (0, 1))[a]; s = ext[v] / max(ext[u], 1e-6); uv[q[k]] = np.stack([r[k, u], .06 + .20 * r[k, v] if s < .15 else r[k, v]], 1)
    p['TEXCOORD_0'] = uv.astype('f4')
out = {}; rng = np.random.default_rng(6)
for n in g.nodes:
    e = n['d'].setdefault('extras', {}); mod = e.get('kb_module', ''); nd, ch = of(mod)
    if mod.startswith('live@'):
        e['kb_life'] = 1
        for p in n['prims']: p['life'] = np.zeros((len(p['POSITION']), 4), 'u1')
        continue
    if mod == 'floor': continue
    lit = 'kb_lightmap' in e
    for p in n['prims']:
        P_, uv = p['POSITION'], p.get('TEXCOORD_0'); N = len(P_); t = np.zeros((N, 4), 'u1'); t[:, 0], t[:, 1] = nd, ch; mat = g.mats[p['mat']]['name'].split('_', 1)[1]
        if mat == 'spark':
            sp, lf = map(float, mod.split('|')[2:4]); seeds = rng.permutation(np.arange(N // 4) % 251 + 1); c = P_.reshape(-1, 4, 3).mean(1); p['POSITION'] = c.repeat(4, 0).astype('f4'); t[:, 2] = seeds.repeat(4); t[:, 3] = SPARK; p['TEXCOORD_1'] = np.tile(np.array([sp / 24, lf / 4], 'f4'), (N, 1))
        elif mat == 'mist': t[:, 2], t[:, 3] = 230, DRIFT
        elif mat in ('stream', 'streamrim', 'runner'): t[:, 2], t[:, 3] = (6 if mat == 'runner' else 18, FLOW)      # 18: one second of the fall (v .28) in a second
        if mat in ('dark', 'rubber', 'eye', 'bulb', 'warm', 'ember', 'signal', 'drop') and uv is not None: p['TEXCOORD_0'] = np.zeros_like(uv)      # no picture on them
        if mat in ('slab', 'fire', 'cooling'): hot_face(p)
        if mat in ('drop', 'stream', 'streamrim', 'spark'): p['NORMAL'] = np.tile(np.array([0, 0, 1], 'f4'), (N, 1))      # they only glow: no size for normals
        p['life'] = t; kind = 'mill' if lit else 'people' if mod.startswith(PEOPLE) and mat != 'eye' else 'sparks' if mat == 'spark' else 'cards' if mat in ('halo', 'glare', 'shaft', 'dust', 'mist') else 'glow'; out.setdefault(kind, {}).setdefault(p['mat'], []).append(p)
    n['prims'] = [dict(idx=np.zeros(0, 'u4'), mat=0)]; n['free'] = lit
# One node per kind and one draw per material: the vertex colour tells the pieces apart.
for kind, by in out.items():
    n = next(n for n in g.nodes if n.get('free') == (kind == 'mill') and not n.get('used')); n['used'] = 1; e = n['d']['extras']; e['kb_life'], e['kb_module'] = 1, kind; prims = []
    for mat, ps in by.items():
        base = np.cumsum([0] + [len(p['POSITION']) for p in ps]); keys = [k for k in ('POSITION', 'NORMAL', 'TEXCOORD_0', 'TEXCOORD_1', 'life') if all(k in p for p in ps)]
        prims.append(dict(mat=mat, idx=np.concatenate([p['idx'] + b for p, b in zip(ps, base)]), **{k: np.concatenate([p[k] for p in ps]) for k in keys}))
    n['prims'] = prims; print(kind, len(prims), 'draws', sum(len(p['idx']) for p in prims) // 3, 'triangles')
g.save(f'{OUT}/{NAME}.glb')

# ------------------------------------------------------------- light of the fires
HOT = [1.0, .30, .055]; groups = [dict(name='slab', channel='slab', point=0, color=[0, 0, 0], scale=1), dict(name='slabB', channel='slabB', point=3, color=[0, 0, 0], scale=1)] + [dict(name=n, channel=n, point=q, color=HOT, scale=1.35 if n == 'swell' else 1, slot=[-1, -1]) for n, q in (('swell', 1), ('strike', 2), ('mouth1', 4))]; shares = None
if os.path.exists(f'{RAW}/share_sh.bin'):
    S = 704; pic = []
    for l in range(2):
        a = np.load(f'{RAW}/share{l}.npy')[::-1];      # Blender's rows start at the bottom
        a = np.stack([np.asarray(Image.fromarray(a[..., c]).resize((S, S), Image.BOX)) for c in range(3)] + [np.zeros((S, S), 'f4')], -1); pic.append(np.clip(a, 0, 30))
        for c in range(3): groups[2 + c]['slot'][l] = c
    a = np.concatenate(pic, 0); sc = float(np.percentile(a, 99.95)); Image.fromarray((np.sqrt(np.clip(a / sc, 0, 1)) * 255 + .5).astype('u1'), 'RGBA').save(f'{OUT}/{NAME}_share.png'); sh_ = np.fromfile(f'{RAW}/share_sh.bin', '<f4').reshape(-1, 4, 3)
    np.concatenate([0 * sh_[:, :, 0].ravel()] * 2 + [sh_[:, :, c].ravel() for c in range(3)]).astype('<f4').tofile(f'{OUT}/{NAME}_share.bin'); shares = dict(map=f'{NAME}_share.png', scale=round(sc, 4), probes=f'{NAME}_share.bin'); print('share scale', round(sc, 3))
L = dict(seed=7, wind=[.25, 0, .10], prewarm=60, sky=0, nodes=nodes, paths=paths, channels=chans, kinds=kinds, lanes=lanes, vents=vents, tracks=tracks, ride=['slabA', '', '', 'slabB'], heat=1, rimChannel='swell', rimBase=.30, reacts=reacts, gust=.35, moving=-1, groups=groups, **(dict(shares=shares) if shares else {}))
json.dump(L, open(f'{OUT}/life.json', 'w'), indent=0); print(len(nodes), 'nodes', len(chans), 'channels', len(reacts), 'reactions', len(tracks), 'tracks')
