"""Starts the station: gives the GLB of build.py its movement; needs only python3 with numpy and Pillow.   life.py BAKE_DIR OUT_DIR
Vertex colour = node, light channel, amount and kind of sway (engine/src/life/format.h). The module names come from moon.py.
Catcher, parcel, rover and the three with the marks keep one timetable of T seconds; at a K.O. it stands still for a while. Everything thrown, dropped or driven falls with 1.62 m/s2."""
import json, math, os, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '../neon/live')]; sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(HERE, '..'))
from glb import Glb
from figure import Figure, curve, sway, ry as turnY, HIP, HX
RAW, OUT = sys.argv[1:3]; NAME = 'earthrise'; os.makedirs(OUT, exist_ok=True)
# the numbers of moon.py, which needs Blender's mathutils
HY, YAW, T, MOON = -7.7, math.radians(8.0), 40.0, 1.62; C = np.array([-1.8, HY, -56.0]); ANKLE, BONE, WAIST, UPPER, LOWER = .35, 1.85, 4.5, 1.9, 2.0; SX, SY = 1.75 + .28, 7.35
BED = C + [3.3, 1.75, 2.1]; POD0 = np.array([-1.8, 40.0, -54.0]); PADX = np.array([-34, HY + 3.6, -96.0]); THROW = (np.array([-12.4, -1.9, -24]), np.array([-7.2, -1.9, -24])); DIG = np.array([-15.1, -1.9, -25.6]); WATCH = np.array([[5.7, -.75, -13.05], [7.0, -.35, -13.25], [8.3, -.75, -12.95]]); EARTH = np.array([9, -36, -600.0]); SUN = np.array([-.86, .43, .26])
g = Glb(f'{RAW}/{NAME}.glb'); chans, cid, nodes, nid, reacts, tracks = [], {}, [], {}, [], []
R = lambda p: [round(float(v), 4) for v in p]
def chan(n, script='steady', **k): cid[n] = len(chans); chans.append(dict(name=n, script=script, **k))
def node(n, kind='fixed', **k): nid[n] = len(nodes) + 1; nodes.append(dict(name=n, kind=kind, **k))
def on(ev, what, target='', **k): reacts.append(dict(on=ev, what=what, target=target, **k))
def rotY(a, p): return np.array([p[0] * math.cos(a) + p[2] * math.sin(a), p[1], -p[0] * math.sin(a) + p[2] * math.cos(a)])
def body(p): return C + rotY(YAW, np.asarray(p, float))
def key(k): return [round(float(k[0]), 3)] + [round(float(v), 4) for v in k[1:5]] + list(k[5:])
def move(n, keys, period=T, phase=0): tracks.append(dict(node=n, period=period, phase=phase, keys=[key(k) for k in keys]))
def glow(n, keys, period=T, phase=0): tracks.append(dict(channel=n, period=period, phase=phase, keys=[list(k) for k in keys]))
OFF = -1000
def ease(t, *k):      # keys (time, value), soft from one to the next
    for (t0, a), (t1, b) in zip(k, k[1:]):
        if t <= t1: u = max(0, (t - t0) / (t1 - t0)); return a + (b - a) * u * u * (3 - 2 * u)
    return k[-1][1]
def settle(t, t0, amp, hz, tau): return amp * math.exp(-(t - t0) / tau) * math.sin((t - t0) * 2 * math.pi * hz) if t > t0 else 0
def fly(t, t0, t1, a, b): u = t - t0; d = t1 - t0; return np.asarray(a) + (np.asarray(b) - a) * u / d + np.array([0, .5 * MOON * u * (d - u), 0])      # thrown at t0, caught at t1

# ------------------------------------------------------------------- light
chan('steady'); chan('tide0', 'hum', level=.62, hum=.38, humHz=.026); chan('tide1', 'hum', level=.55, hum=.42, humHz=.026, phase=.5); chan('hall', 'hum', hum=.03, humHz=.3); chan('dusk')
for i in range(3): chan(f'edge{i}', 'hum', level=.8, hum=.2, humHz=.21, phase=i / 3); chan(f'pad{i}', 'hum', level=.55, hum=.45, humHz=.5, phase=i / 3); chan(f'star{i}', 'hum', level=.8, hum=.2, humHz=.31 + .1 * i)
chan('room0', 'tube', event='lamp', stutter=5, every=61, dark=13, pos=[44, -4, -78]); chan('room1', 'hum', level=.9, hum=.05, humHz=.7); chan('room2', 'blink', period=83, duty=.72)
chan('flood0', 'neon', event='lamp', stutter=6, every=47, dark=7, pos=[-12.6, 9.3, -7.6]); chan('flood1', 'hum', hum=.03, humHz=1.1); chan('beacon', 'blink', period=2.6, duty=.22); chan('eye', 'blink', period=6.3, duty=.97); chan('brow', 'hum', hum=.05, humHz=1); chan('green', 'hum', level=.85, hum=.15, humHz=.12); chan('locklamp', 'track'); chan('lamp', 'steady')
for i in range(3): chan(f'desk{i}', 'blink', period=(3.7, 5.9, 2.9)[i], duty=(.8, .75, .5)[i], phase=.3 * i)
for i in range(4): chan(f'way{i}', 'hum', level=.75, hum=.25, humHz=.4, phase=-i / 4)
for n in ('puff', 'flame', 'thud', 'blast', 'wheels', 'wheels2', 'lock', 'spade'): chan(n, 'track')

# ------------------------------------------------- the catcher and his parcel
CATCH, SET = 10.0, 20.6; dx, dz = BED[0] - C[0], BED[2] - C[2]; REACH = math.hypot(dx, dz); PLACE = math.atan2(dx, dz) - YAW
def sink(t): return .10 + ease(t, (4, 0), (8.5, .28), (9.8, .06), (10.05, .10), (10.9, 1.05), (12.8, .06), (17.2, .1), (20.4, 1.12), (21.4, 1.0), (24, 0)) + .03 * math.sin(2 * math.pi * t / 5)
def waist(t): return ease(t, (3.0, 0), (5.0, -.05), (13.6, 0), (17.4, PLACE), (21.8, PLACE), (25.4, .05), (27.2, 0), (31.0, 2.75), (36.0, 2.75), (39.6, 0)) + (.05 * math.sin((t - 4) * 1.6) if 4 < t < 9.4 else 0)
def bend(t): return ease(t, (4, .02), (7, -.10), (9.9, -.08), (10.9, .14), (12.8, .02), (17.0, .05), (20.5, .76), (21.4, .72), (24, .02), (31, .02), (33, -.10), (36, -.08), (39, .02)) + settle(t, 24, .03, .5, 1.0)
def M(t):      # rest place of a point of the chest -> where it is at t
    def f(p): q = np.asarray(p, float) - body((0, WAIST, 0)); a = bend(t); q = rotY(-YAW, q); q = np.array([q[0], q[1] * math.cos(a) - q[2] * math.sin(a), q[1] * math.sin(a) + q[2] * math.cos(a)]); return body((0, WAIST - sink(t), 0)) + rotY(YAW + waist(t), q)
    return f
def back(t):
    def f(p): q = rotY(-YAW - waist(t), np.asarray(p, float) - body((0, WAIST - sink(t), 0))); a = -bend(t); q = np.array([q[0], q[1] * math.cos(a) - q[2] * math.sin(a), q[1] * math.sin(a) + q[2] * math.cos(a)]); return body((0, WAIST, 0)) + rotY(YAW, q)
    return f
def front(t, h, r): return C + np.array([0, h - sink(t), 0]) + rotY(YAW + waist(t), [0, 0, r])
SETY = BED[1] + .92 - HY; H = lambda t: ease(t, (10.0, 10.15), (11.2, 7.9), (12.8, 6.35), (17.2, 6.3), (SET, SETY + sink(SET))); RR = lambda t: ease(t, (10.0, 1.75), (11.2, 2.35), (12.8, 2.45), (17.2, 2.6), (SET, REACH))
def pod(t):
    if t >= SET: return BED + [0, .92, 0]
    if t >= CATCH: return front(t, H(t), RR(t))
    q = CATCH - t; return front(CATCH, H(CATCH), RR(CATCH)) + np.array([1.5 * (q / 7) ** 1.5 * math.cos(q * .9), 1.35 * q + .115 * q * q, 0])
times = np.concatenate([np.arange(0, 26.01, .3), np.arange(26.6, 40, .7), [40]])
node('hips', 'track', pivot=R(body((0, 4, 0)))); move('hips', [[t, 0, -sink(t), 0, 0, 0] for t in times]); hinge = rotY(YAW, [1, 0, 0])
for i, q in enumerate((-1, 1)):      # knees: both bones equally long
    x = q * .95; a = [math.acos(min(1, (3.65 - sink(t)) / (2 * BONE))) for t in times]; node(f'thigh{i}', 'track', parent='hips', pivot=R(body((x, ANKLE + 2 * BONE - .05, 0))), axis=R(hinge)); move(f'thigh{i}', [[t, 0, 0, 0, -k, 0] for t, k in zip(times, a)]); node(f'shin{i}', 'track', parent=f'thigh{i}', pivot=R(body((x, ANKLE + BONE, 0))), axis=R(hinge)); move(f'shin{i}', [[t, 0, 0, 0, 2 * k, 0] for t, k in zip(times, a)])
node('waist', 'track', parent='hips', pivot=R(body((0, WAIST, 0))), axis=[0, 1, 0]); move('waist', [[t, 0, 0, 0, waist(t), 0] for t in times]); node('torso', 'track', parent='waist', pivot=R(body((0, WAIST, 0))), axis=R(hinge)); move('torso', [[t, 0, 0, 0, bend(t), 0] for t in times])
node('head', 'track', parent='torso', pivot=R(body((0, 8, 0))), axis=[0, 1, 0]); FIGHT = -.05
move('head', [[0, 0, 0, 0, FIGHT, 1], [2.6, 0, 0, 0, FIGHT, 1], [3.6, 0, 0, 0, 0, 1], [13.4, 0, 0, 0, 0, 1], [14.6, 0, 0, 0, .35, 1], [18, 0, 0, 0, 0, 1], [21.6, 0, 0, 0, 0, 1], [23.0, 0, 0, 0, .35, 1], [25.6, 0, 0, 0, .55, 1], [27.0, 0, 0, 0, FIGHT, 1], [28.2, 0, 0, 0, FIGHT, 1], [30, 0, 0, 0, .3, 1], [31.6, 0, 0, 0, .28, 1], [36, 0, 0, 0, .30, 1], [37.6, 0, 0, 0, -.35, 1], [39.4, 0, 0, 0, FIGHT, 1]])
node('nod', 'track', parent='head', pivot=R(body((0, 8.4, 0))), axis=R(hinge)); move('nod', [[0, 0, 0, 0, .10, 1], [2.8, 0, 0, 0, .10, 1], [4.2, 0, 0, 0, -.42, 1], [8.0, 0, 0, 0, -.50, 1], [9.8, 0, 0, 0, -.62, 1], [10.6, 0, 0, 0, -.2, 1], [11.6, 0, 0, 0, .30, 1], [13.0, 0, 0, 0, .24, 1], [13.6, 0, 0, 0, .02, 1], [17.4, 0, 0, 0, .15, 1], [20, 0, 0, 0, .05, 1], [22.0, 0, 0, 0, .10, 1], [22.5, 0, 0, 0, .32, 1], [23.0, 0, 0, 0, .05, 1], [23.5, 0, 0, 0, .28, 1], [24.2, 0, 0, 0, .06, 1], [28, 0, 0, 0, .10, 1], [31, 0, 0, 0, -.16, 1, 'gaze'], [36, 0, 0, 0, -.12, 1], [39, 0, 0, 0, .10, 1]])
err = 0; low = 9
for i, q in enumerate((-1, 1)):
    sh = body((q * SX, SY, 0)); ks = [[], [], []]; last = None
    for t in times:
        w = ease(t, (4.6, 0), (9.0, 1), (21.0, 1), (22.6, 0)); rest = body((q * (SX + .25), SY - 3.62, .75 + .12 * math.sin(2 * math.pi * t / 8 + i))); side = rotY(YAW + waist(t), [q * (1.16 if t >= CATCH - .25 else 1.16 + .5 * ease(t, (8.6, 1), (9.75, 0))), 0, 0]); aim = pod(t) if t >= 8.6 else front(t, 9.7, 1.7); aim = aim if t < 8.6 or t >= 9.7 else front(t, 9.7, 1.7) + (pod(9.7) - front(9.7, 9.7, 1.7)) * ease(t, (8.6, 0), (9.7, 1)); grip = back(t)(aim + side + [0, -.30, 0]); h = rest + (grip - rest) * w; d = h - sh; r_ = min(np.linalg.norm(d), (UPPER + LOWER) * .996); d = d / np.linalg.norm(d) * r_; miss = np.linalg.norm(sh + d - h); err = max(err, miss * (w > .99))
        flat = rotY(-YAW, [d[0], 0, d[2]]); psi = math.atan2(flat[0], flat[2]); psi = psi if last is None else last + (psi - last + math.pi) % (2 * math.pi) - math.pi; last = psi; el = math.acos(np.clip((UPPER ** 2 + LOWER ** 2 - r_ * r_) / (2 * UPPER * LOWER), -1, 1)); up_ = math.atan2(math.hypot(flat[0], flat[2]), -d[1]); a = up_ - math.acos(np.clip((UPPER ** 2 + r_ * r_ - LOWER ** 2) / (2 * UPPER * r_), -1, 1)); low = min(low, el); ks[0].append([t, 0, 0, 0, psi, 0]); ks[1].append([t, 0, 0, 0, -a, 0]); ks[2].append([t, 0, 0, 0, -(math.pi - el), 0])
    node(f'turn{i}', 'track', parent='torso', pivot=R(sh), axis=[0, 1, 0]); node(f'arm{i}', 'track', parent=f'turn{i}', pivot=R(sh), axis=R(hinge)); node(f'fore{i}', 'track', parent=f'arm{i}', pivot=R(sh - [0, UPPER, 0]), axis=R(hinge)); [move(n, k) for n, k in zip((f'turn{i}', f'arm{i}', f'fore{i}'), ks)]; print('arm', i, 'turn', [round(k[4], 2) for k in ks[0][::8]])
print('hands miss by', round(err, 3), 'm, tightest elbow', round(math.degrees(low)), 'deg')
ks = [[0, 0, OFF, 0, 0, 3]]; ev = {5.1: 'puff', 6.9: 'puff', 8.4: 'puff', CATCH: 'catch'}
for t in sorted(set(np.round(np.arange(2.4, SET, .3), 3)) | set(ev) | {CATCH + .15, CATCH + .45}): ks.append([t, *(pod(t) - POD0), ease(t, (2.4, -1.4), (9.2, 0)), 0] + ([ev[t]] if t in ev else []))
ks += [[SET, *(BED + [0, .92, 0] - POD0), 0, 3], [SET + .001, 0, OFF, 0, 0, 3]]; node('pod', 'track', pivot=R(POD0)); move('pod', ks)
def shadow(p, y): h = p[1] - y; return np.array([p[0] - SUN[0] / SUN[1] * h, y, p[2] - SUN[2] / SUN[1] * h])
node('podshade', 'track'); s0 = np.array([POD0[0], HY + .10, POD0[2]]); move('podshade', [[0, 0, OFF, 0, 0, 3]] + [[t, *(shadow(pod(t) - [0, .7, 0], HY + .10) - s0), 0, 0] for t in np.arange(2.4, 18.6, .4)] + [[18.8, 0, OFF, 0, 0, 3]])
glow('puff', [[0, 0, 3], [3.0, .12, 1], [5.0, .15, 1], [5.35, .9, 1], [6.0, .12, 1], [6.8, .15, 1], [7.2, 1, 1], [8.0, .2, 1], [8.3, .3, 1], [8.7, 1, 1], [9.7, .7, 1], [9.95, 0, 3]]); glow('thud', [[0, 0, 3], [CATCH + .1, 0, 1], [CATCH + .7, .9, 1], [CATCH + 2.0, .5, 1], [CATCH + 4.2, 0, 3]])

# ----------------------------------------------------------- the rover: backs in, waits, drives home with it
def drive(t0, t1, x0, x1, hops, back_=False):      # hops are free falls: height and time belong together
    out = []
    for t in np.arange(t0, t1 + .01, .2):
        x = ease(t, (t0, x0), (t1, x1)); y = 0; pitch = 0
        for a, d in hops:
            if a < t < a + d: u = t - a; y = .5 * MOON * u * (d - u); pitch = -.05 * math.cos(math.pi * u / d) * (-1 if back_ else 1)
        out.append([t, x, y, 0, pitch, 0])
    return out
HOPS = ((3.4, 1.2), (4.9, 1.0)), ((27.6, 1.1), (29.0, 1.6), (30.9, 1.2)); ks = [[0, 31, 0, 0, 0, 1, 'rover']] + drive(1.0, 8.4, 31, 0, HOPS[0], True) + [[SET, 0, 0, 0, 0, 1], [SET + .3, 0, -.09, 0, 0, 1], [SET + .9, 0, 0, 0, 0, 1], [25.0, 0, 0, 0, 0, 1, 'rover']] + drive(25.2, 33.4, 0, 31, HOPS[1]) + [[40, 31, 0, 0, 0, 1]]
node('rover', 'track', pivot=R([BED[0] + 1.35, HY, BED[2]]), axis=[0, 0, 1]); move('rover', ks); node('cargo', 'track', parent='rover', pivot=R(POD0 + [0, 12, 0])); at = BED + [0, .92, 0] - (POD0 + [0, 12, 0]); move('cargo', [[0, 0, OFF, 0, 0, 3], [SET, *at, 0, 3, 'set'], [34, 0, OFF, 0, 0, 3]]); node('rovershade', 'track'); move('rovershade', [[k[0], k[1] + .5 * k[2] * 1.3, 0, -.75 * k[2], 0, 0] for k in ks])
for i, x in enumerate((-.65, 1.35, 3.30)): node(f'wheel{i}', 'track', parent='rover', pivot=R([BED[0] + x, HY + .62, BED[2]]), axis=[0, 0, 1]); move(f'wheel{i}', [[k[0], 0, 0, 0, -(k[1] - 31) / .62, 0] for k in ks])
glow('wheels2', [[0, 0, 3], [1.2, 0, 1], [2.4, .8, 1], [6.8, .8, 1], [8.6, .1, 1], [9.4, 0, 3]]); glow('wheels', [[0, 0, 3], [25.3, 0, 1], [26.4, .8, 1], [32, .8, 1], [33.4, 0, 3]])

# ------------------------------------------------------- three who give marks
def mix(a, b, u): return np.asarray(a, float) * (1 - u) + np.asarray(b, float) * u
def hinge2(p, a): c, s_ = math.cos(a), math.sin(a); return np.array([p[0], p[1] * c - p[2] * s_, p[1] * s_ + p[2] * c])      # turned about x
GRIP = np.array([0, HIP + .27, .42])
for i, p in enumerate(WATCH):
    s = (1.0, 1.12, .92)[i]; d = (.0, .5, 1.3)[i]; f = Figure(f'judge{i}', p + [0, (.13 - HIP) * s, 0], (-14, -20, -27)[i], s, legs=False); f.nodes(node); hx = f.R @ [1, 0, 0]
    node(f'legs{i}', 'swing', parent=f'judge{i}_hip', pivot=R(f.at((0, HIP - .02, .5))), axis=R(hx), amp=(.28, .10, .34)[i], period=(1.9, 3.1, 1.5)[i], phase=.2 * i); node(f'mark{i}', 'track', parent=f'judge{i}', pivot=R(f.at(GRIP)), axis=R(hx))
    # the card: flat on the knees, up for the mark, back again. One always gives it a last look before it goes up
    board = curve(T, (0, (0, -.20, .06, 1.42)), (10.7 + d, (0, -.20, .06, 1.42)), (11.5 + d, (0, -.04, -.06, .62)), (12.2 + d, (0, .22, .02, -.10)), (12.6 + d, (0, .17, .04, .03)), (15.2 + d, (.05 * (i - 1), .20, .04, .0)), (17.2 + .5 * d, (0, .16, .03, .02)), (18.3 + .5 * d, (0, -.20, .06, 1.42)), (30, (0, -.20, .06, 1.42)))
    # what each does the rest of the time: one drums on his knees and points at the ring, one is all calm and leans over to the others, one crosses his arms and shakes his head
    free = [curve(T, (0, 0), (1.5, 0), (2.4, 1), (4.6, 1), (5.6, 0), (20.2, 0), (21.2, 1), (24.0, 1), (25.0, 0), (30.5, 0), (31.3, 1), (34.4, 1), (35.6, 0)), curve(T, (0, 0), (6.4, 0), (7.6, 1), (10.0, 1), (10.9, 0), (24.4, 0), (25.8, 1), (29.6, 1), (30.8, 0)), curve(T, (0, 1), (8.6, 1), (9.9, 0), (20.4, 0), (21.8, 1), (39.5, 1))][i]
    look = [curve(T, (0, -.25), (3.0, .20), (6.2, .0), (8.8, .75), (10.4, .70), (11.6, .05), (15, .30), (19, -.30), (23, .25), (27, -.1), (32, .55), (36, .1)), curve(T, (0, .1), (4, -.25), (8.2, -.65), (10.4, -.55), (11.4, .55), (12.4, .05), (16, .5), (20, -.1), (26.6, .60), (29.4, .55), (32, -.2), (37, .2)), curve(T, (0, .25), (3, .0), (7, .3), (10.2, -.5), (12.4, .0), (14.3, .1), (16.4, -.55), (19.4, -.5), (21, .1), (25, .35), (28, -.60), (31, -.55), (34, .15))][i]
    down = [curve(T, (0, .12), (3, .05), (8, .1), (11.2 + d, .42), (12.4 + d, .02), (16, .05), (22, .25), (28, .0), (33, .15)), curve(T, (0, .10), (5, .16), (11.3 + d, .45), (12.4 + d, .0), (20, .12), (27, .2), (34, .02)), curve(T, (0, .2), (6, .3), (11.4 + d, .5), (12.6 + d, .05), (17, .32), (24, .25), (30, .05), (36, .3))][i]
    lean = [curve(T, (0, .10), (3, .22), (6, .05), (13, -.05), (16, .06), (22, .26), (26, .05), (32, .16), (37, .04)), curve(T, (0, .03), (8, .10), (13, -.04), (19, .05), (27, .14), (34, .0)), curve(T, (0, -.08), (7, -.02), (13, .05), (18, -.06), (28, .04), (34, -.10))][i]
    turn = curve(T, *[(q, .35 * look(q + .35)) for q in np.arange(0, 40, 2.0)]); w1, w2 = sway(T, .035, 10 + i), sway(T, .03, 20 + i); shake = (lambda t: .16 * math.sin((t - 18.6) * 5.2) * max(0, 1 - abs(t - 20.0) / 1.5)) if i == 2 else (lambda t: 0)
    def pose(t, i=i, board=board, free=free, look=look, down=down, lean=lean, turn=turn, w1=w1, w2=w2, shake=shake):
        b = board(t); k = free(t); g = GRIP + b[:3]; hands = [g + hinge2((q * .055, 0, -.01), b[3]) for q in (-1, 1)]; beat = lambda f, p=0: max(0, math.sin(2 * math.pi * f * t + p))
        if i == 0: on = 1 if t < 10 else 0; o = [(-.16, HIP + .13 + .05 * beat(2.0), .44), (.17, HIP + .13 + .05 * beat(2.0, math.pi), .44)] if 20 < t < 26 else [hands[0], (.30, HIP + .46 + .03 * math.sin(t * 5), .50 + .05 * math.sin(t * 5))]
        elif i == 1: o = [hands[0], (.24, HIP + .56, .20 + .02 * math.sin(t * 3))] if t < 15 else [(-.38, HIP + .30, .26 + .06 * math.sin(t * 2.6)), hands[1]]
        else: o = [(.10, HIP + .32, .30), (-.10, HIP + .36, .33)]
        hands = [mix(a, c, k) for a, c in zip(hands, o)]; return dict(hip=(0, 0, 0), yaw=.4 * turn(t), bend=lean(t) + w1(t), twist=.6 * turn(t) + w2(t), head=look(t) * .75 + shake(t), nod=down(t) - .6 * lean(t), hands=hands)
    f.act(move, pose, T, step=.2, dp=.01, da=.022); print(f'judge{i}', f.keys, 'keys, hands miss by', round(f.miss, 2)); q = [f.at(GRIP + board(t)[:3]) - f.at(GRIP) for t in np.arange(0, 40.1, .25)]; from figure import thin; move(f'mark{i}', [k + (['marks'] if k[0] == 12.0 + d - d % .25 else []) for k in thin([[float(t), *a, float(board(t % 40)[3]), 0] for t, a in zip(np.arange(0, 40.1, .25), q)])]); marks_ = tracks[-1]['keys']
    if not any(len(k) > 6 for k in marks_): min(marks_, key=lambda k: abs(k[0] - 12.0 - d)).append('marks')
    on('ko', 'hop', f'judge{i}', amount=(.45, .30, .60)[i], seconds=(1.49, 1.22, 1.72)[i], delay=(.15, .5, .0)[i]); on('ko', 'swing', f'judge{i}_bend', amount=.16, seconds=1.6, delay=.2); on('slam', 'swing', f'judge{i}_nod', least=.8, amount=.16, seconds=.8, delay=.05 * i); on('ko', 'pose', f'judge{i}_up{i % 2}', amount=-2.75, seconds=(5.2, 3.6, 4.4)[i], delay=(.1, .7, .3)[i]); on('ko', 'pose', f'judge{i}_fo{i % 2}', amount=-.45, seconds=(5.2, 3.6, 4.4)[i], delay=(.1, .7, .3)[i]); on('ko', 'pose', f'judge{i}_head', amount=(.0, .35, -.3)[i], seconds=5, delay=.1 * i)

# --------------------------------------------------- two mechanics, a buggy and one wrench. It flies over the buggy, slowly
P = 18.0; AIR = ((.6, 4.4), (9.4, 13.2)); A, Bm = Figure('thrower0', THROW[0], 90, 1.2), Figure('thrower1', THROW[1], -90, 1.2)
def pick(*k): return curve(P, *k)
W0 = .74      # height of a hand at rest
def watch(t, me):      # how high to look: after the wrench while it flies
    for a, b in AIR:
        if a - .2 < t < b + .3: u = min(1, max(0, (t - a) / (b - a))); return -.55 * math.sin(math.pi * u) ** .7
    return 0
near = dict(A=pick((0, (-.30, .66, -.16)), (.35, (-.34, .72, -.28)), (.6, (-.30, 1.42, .44)), (.9, (-.30, 1.30, .50)), (1.8, (-.32, .78, .16)), (2.6, (-.20, .92, .40)), (3.4, (-.20, .86, .60)), (4.6, (-.10, .88, .66)), (6.2, (-.22, .84, .60)), (7.2, (-.12, .90, .64)), (8.2, (-.32, .80, .20)), (9.6, (-.33, .76, .14)), (11.6, (-.32, .95, .30)), (12.7, (-.30, 1.36, .42)), (13.2, (-.30, 1.40, .40)), (13.6, (-.30, 1.12, .36)), (14.6, (-.16, .92, .60)), (15.1, (-.20, .82, .62)), (15.6, (-.16, .96, .60)), (16.1, (-.20, .82, .62)), (16.6, (-.16, .96, .60)), (17.2, (-.22, .84, .50))),
            B=pick((0, (.32, .78, .16)), (2.4, (.32, .92, .26)), (3.8, (.30, 1.34, .42)), (4.4, (.30, 1.40, .40)), (4.8, (.30, 1.10, .36)), (5.7, (.12, .56, .62)), (6.15, (.12, .47, .58)), (6.6, (.12, .58, .62)), (7.05, (.12, .47, .58)), (7.5, (.12, .58, .62)), (8.0, (.14, .52, .56)), (8.7, (.30, .70, .10)), (9.1, (.34, .72, -.28)), (9.4, (.30, 1.42, .44)), (9.7, (.30, 1.30, .50)), (10.6, (.33, .80, .16)), (12.0, (.16, .62, .60)), (12.5, (.16, .50, .58)), (13.2, (.16, .68, .58)), (13.8, (.16, .52, .58)), (14.8, (.30, .86, .30)), (16.4, (.26, .98, .18))))
far = dict(A=pick((0, (.34, .74, .12)), (.6, (.34, .84, -.05)), (2.4, (.28, .90, .30)), (3.4, (.16, .86, .62)), (4.2, (.24, .92, .58)), (5.2, (.14, .84, .64)), (6.4, (.26, .90, .56)), (7.4, (.18, .86, .60)), (8.4, (.24, .98, .16)), (11.8, (.24, .98, .16)), (13.0, (.34, .90, .22)), (14.4, (.24, .90, .58)), (17.0, (.24, .90, .56))),
           B=pick((0, (-.24, .98, .16)), (3.0, (-.24, .98, .16)), (4.4, (-.34, .86, .16)), (5.6, (-.20, .66, .62)), (8.0, (-.20, .66, .62)), (8.8, (-.34, .76, .10)), (9.4, (-.34, .86, -.04)), (10.8, (-.33, .76, .14)), (12.0, (-.18, .70, .60)), (14.0, (-.18, .70, .60)), (15.0, (-.33, .80, .14)), (16.4, (-.10, 1.42, .24)), (17.0, (-.08, 1.40, .26)), (17.6, (-.30, .90, .18))))
bend_ = dict(A=pick((0, .02), (.35, -.08), (.6, .20), (1.2, .06), (2.4, .10), (3.4, .46), (5.0, .52), (7.0, .46), (8.2, .02), (12.0, -.02), (13.2, -.06), (13.7, .10), (14.8, .44), (16.8, .44), (17.5, .04)), B=pick((0, .0), (3.6, -.02), (4.4, -.06), (4.9, .10), (5.8, .52), (8.0, .52), (8.8, .02), (9.1, -.08), (9.4, .20), (10.0, .04), (11.0, .10), (12.0, .52), (14.0, .50), (15.0, .0), (16.6, -.05)))
drop = dict(A=pick((0, -.05), (.6, -.02), (2.4, -.03), (3.5, -.08), (7.0, -.08), (8.2, -.02), (13.2, -.03), (13.6, -.08), (14.8, -.08), (17.4, -.05)), B=pick((0, -.02), (4.4, -.03), (4.8, -.08), (5.9, -.30), (8.0, -.30), (8.9, -.05), (9.4, -.02), (11.0, -.03), (12.1, -.30), (14.0, -.30), (15.0, -.02)))
twist_ = dict(A=pick((0, .30), (.35, .42), (.6, -.30), (1.6, .0), (4.0, .08), (6.0, -.08), (8.5, .0), (13.2, -.12), (14.4, .10), (16.8, .0)), B=pick((0, -.05), (4.4, .12), (5.8, -.06), (8.4, .0), (9.1, -.42), (9.4, .30), (10.4, .0), (12.5, .08), (14.8, .0), (16.0, .22), (17.2, .1)))
side = dict(A=curve(P, (0, .02), (1.5, -.03), (4.5, .02), (8.0, .035), (10.5, -.03), (13.0, .0), (16.0, -.02)), B=curve(P, (0, -.035), (2.2, .03), (5, .0), (9, .0), (11.0, .02), (15.2, -.03)))
turn_ = dict(A=curve(P, (0, .0), (4, .0), (8.2, -.10), (9.0, -.85), (10.4, -.80), (11.2, .0), (15, .0)), B=curve(P, (0, .85), (1.4, .75), (2.2, .0), (8, .0), (10.6, .0), (14.6, .1), (15.6, .95), (17.2, .90)))      # now and then both look over to the fight
hold = {}
for k, f in (('A', A), ('B', Bm)):
    f.nodes(node); q = 0 if k == 'A' else 1; s1, s2 = sway(P, .02, 3 + q), sway(P, .035, 5 + q)
    def pose(t, k=k, q=q, s1=s1, s2=s2):
        d = drop[k](t); b = bend_[k](t) + s1(t); hands = (near[k](t), far[k](t)) if q == 0 else (far[k](t), near[k](t)); look = watch(t, q); fight = turn_[k](t)
        return dict(hip=(side[k](t), d - .02, -.20 * max(b, 0) + .35 * min(d + .06, 0) * -1 * .5 - .04), yaw=.35 * twist_[k](t), bend=b, twist=twist_[k](t), head=fight * .9 - .5 * twist_[k](t) + s2(t), nod=(look if look else .28 * (b > .3)) - .55 * b * (1 if look else .3) + .02, hands=hands, feet=((-HX - .02, 0, .13 if q else -.10), (HX + .02, 0, -.12 if q else .12)))
    hold[k] = f.act(move, pose, P, step=.1, marks=(.6, 4.4, 9.4, 13.2), dp=.01, da=.022); print(f.n, f.keys, 'keys, hands miss by', round(f.miss, 2))
hand0 = THROW[0] + [.60, 1.28, 0]; AT = lambda k, t: hold[k](t)[0 if k == 'A' else 1]; ks = []; TILT = dict(A=lambda t: -.35 + 1.1 * (near['A'](t)[1] - .9) * (13.6 < t < 17.4), B=lambda t: math.pi + .35 - 1.6 * (near['B'](t)[1] - .5) * (5 < t < 8.4)); ang = lambda t: TILT['A'](t) if t <= .6 else TILT['B'](t) - 6 * math.pi if t <= 9.4 else TILT['A'](t) - 8 * math.pi
for t in sorted(set(np.round(np.arange(0, 18.01, .15), 3)) | {.6, 4.4, 9.4, 13.2}):
    for (a, b), (u, v) in zip(AIR, ('AB', 'BA')):
        if a <= t <= b: w = (t - a) / (b - a); q = fly(t, a, b, AT(u, a), AT(v, b)); r = ang(a) + ((TILT[v](b) - (6 if u == 'A' else 8) * math.pi) - ang(a)) * w; break
    else: q, r = AT('A' if t < .6 or t > 13.2 else 'B', t % P), ang(t)
    ks.append([t, *(q - hand0), r, 0])
node('wrench', 'track', pivot=R(hand0), axis=[0, 0, 1]); from figure import thin; ks = thin(ks, .02, .04); ks[-1][4] = ks[0][4] - 8 * math.pi; [k.append('toss') for k in ks if k[0] in (.6, 9.4)]; move('wrench', ks, P)
c = THROW[0] * 0 + [-9.75, -1.92, -24.35] + turnY(math.pi) @ np.array([-1.08, .41, .86]) * 1.2; node('wheelb', 'track', pivot=R(c), axis=[0, 0, 1]); move('wheelb', [[0, 0, 0, 0, 0, 0], [5.7, 0, 0, 0, 0, 0], [6.15, 0, 0, 0, .35, 0], [6.6, 0, 0, 0, .35, 0], [7.05, 0, 0, 0, .7, 0], [7.5, 0, 0, 0, .7, 0], [8.0, 0, 0, 0, 1.0, 0], [12.1, 0, 0, 0, 1.0, 0], [12.5, 0, 0, 0, 2.2, 0], [13.2, 0, 0, 0, 4.0, 0], [13.8, 0, 0, 0, 6.6, 0], [15.2, 0, 0, 0, 10.2, 0], [16.6, 0, 0, 0, 12.1, 0], [17.6, 0, 0, 0, 4 * math.pi, 0], [18, 0, 0, 0, 4 * math.pi, 0]], P)
def shade_of(i, f, k): node(f'shadow{i}', 'track', pivot=R(f.p), axis=[0, 1, 0]); a = np.array([.86, 0, -.26]) / .8985; move(f'shadow{i}', thin([[float(t), *(a * 2.09 * f.s * k(t)), 0, 0] for t in np.append(np.arange(0, 18, .3), 18)], .03) if i < 2 else [[0, 0, 0, 0, 0, 0]], P)      # the shadow gets shorter when he bends down
shade_of(0, A, lambda t: .6 * drop['A'](t % P)); shade_of(1, Bm, lambda t: .6 * drop['B'](t % P))
for i in range(2): n = f'thrower{i}'; on('ko', 'hop', n, amount=.4, seconds=1.4, delay=.3 + .3 * i); on('slam', 'swing', f'{n}_nod', least=.8, amount=.14, seconds=.7); [on('ko', 'pose', f'{n}_{p}{q}', amount=a, seconds=4.6 - i, delay=.2 + .4 * i) for q in (0, 1) for p, a in (('up', -2.6), ('fo', -.5))]; on('ko', 'pose', f'{n}_head', amount=(-.9, .9)[i], seconds=5.2, delay=.1); on('ko', 'pose', f'{n}_bend', amount=.0, seconds=5.0, delay=.1)

# ------------------------------------------------- one digs: the cable has to go under the ground
Q = 16.0; f = Figure('digger', DIG, 62, 1.2); f.nodes(node); node('spade', 'track', parent='digger', pivot=R(DIG), axis=R(f.R @ [1, 0, 0]))
# where the hand at the top of the shaft is, and how far the shaft leans (0 = upright, blade down): dig, lever, lift, throw; the third time he leans on it and looks over to the fight
stroke = lambda o, k: [(o + .0, (0, 1.12, .30, -.22)), (o + .7, (0, .98, .42, -.34)), (o + 1.15, (0, .84, .40, -.50)), (o + 1.75, (0, .72, .22, -.98)), (o + 2.5, (0, .92, .16, -1.30)), (o + 2.95, (0, 1.02, .12, -1.36)), (o + 3.35, (.02 * k, 1.12, .52, -1.86)), (o + 3.75, (0, 1.08, .56, -1.90)), (o + 4.7, (0, 1.10, .34, -.60))]
sp = curve(Q, *stroke(.2, 1), *stroke(5.4, -1), (10.9, (.10, 1.10, .42, -.02)), (14.8, (.10, 1.10, .42, -.02))); rest = curve(Q, (0, 0), (10.0, 0), (11.0, 1), (14.8, 1), (15.8, 0)); s1, s2 = sway(Q, .03, 31), sway(Q, .05, 32)
def shaft(t, l): x, y, z, a = sp(t); return np.array([x, y, z]) + hinge2((0, -l, 0), a)
def pose(t):
    r = rest(t); x, y, z, a = sp(t); low = max(0, 1.10 - y); swing = np.clip((-a - 1.3) / .6, 0, 1); b = .10 + .95 * low + .16 * swing + s1(t) * .5; feet = ((-HX - .03, 0, .16), (HX + .04, 0, -.14)); hands = (shaft(t, .30 - .06 * r) + [-.02, 0, 0], shaft(t, .02) + [.02, 0, 0])
    return dict(hip=(.05 * r + .02 * s2(t), -.03 - .42 * low, -.10 * b - .03 + .06 * swing), yaw=.10 - .1 * r, bend=b * (1 - .7 * r), twist=.24 + .20 * swing - .34 * r, head=.55 * r - .22 * (1 - r) + s2(t), nod=(.30 - .4 * b) * (1 - r) + .02, hands=hands, feet=feet)
f.act(move, pose, Q, step=.1, dp=.01, da=.022); print('digger', f.keys, 'keys, hands miss by', round(f.miss, 2)); L_ = 1.0
move('spade', thin([[float(t), *(f.at(shaft(t % Q, L_)) - f.p), float(sp(t % Q)[3]), 0] for t in np.append(np.arange(0, Q, .1), Q)], .008, .012), Q); glow('spade', [[0, 0, 3], [3.2, 0, 1], [3.45, 1, 1], [4.0, .8, 1], [4.6, 0, 3], [8.4, 0, 1], [8.65, 1, 1], [9.2, .8, 1], [9.8, 0, 3]], Q); node('clod', 'fixed', pivot=R(DIG)); shade_of(2, f, None)
on('ko', 'hop', 'digger', amount=.35, seconds=1.3, delay=.7); on('slam', 'swing', 'digger_nod', least=.8, amount=.14, seconds=.7, delay=.1); on('ko', 'pose', 'digger_head', amount=.75, seconds=5, delay=.2)

# ----------------------------------------------- two lope over the plain, as one does up here
for i, (way, period, two, sp_, kw) in enumerate(zip(json.load(open(f'{RAW}/ways.json')), (47.0, 61.0), (1.75, 1.55), (1.0, .9), (dict(bounce=.055, duty=.44, lift=.22, arms=.20, lean=.14), dict(bounce=.03, duty=.58, lift=.15, lean=-.04, carry=[(-.27, 1.00, .42), (.27, 1.00, .42)])))):
    z = way[0][2]; f = Figure(f'walk{i}', (0, HY, z), -90 if way[-1][0] < way[0][0] else 90, 1.15); f.nodes(node, 'track'); v = abs(way[-1][0] - way[0][0]) / (period - 1); f.walk(move, v / 1.15, two, nod=.0, **kw); ts = np.linspace(0, period - 1, len(way)); move(f'walk{i}', [[float(t), x, y - HY + .02, 0, 0, 0] for t, (x, y, _) in zip(ts, way)][:-1] + [[period - 1, 0, OFF, 0, 0, 3]], period, .35 * i + .1); node(f'walkshade{i}', 'track'); move(f'walkshade{i}', [[float(t), x, y - HY + .05, 0, 0, 0] for t, (x, y, _) in zip(ts, way)][:-1] + [[period - 1, 0, OFF, 0, 0, 3]], period, .35 * i + .1); print(f.n, round(v, 2), 'm/s', f.keys, 'keys')

# ----------------------------------------------------- a ferry comes and goes
F = 80.0; DOWN, LIFT = 20.0, 54.0; alt = lambda t: 1.0 * (DOWN - t) + .085 * (DOWN - t) ** 2 if t < DOWN else 0 if t < LIFT else .55 * (t - LIFT) ** 2 * .5
ts = list(np.arange(3, DOWN, .5)) + [DOWN, DOWN + .5, DOWN + 1.2, LIFT] + list(np.arange(LIFT + .5, 72, .5)); ks = [[0, 0, OFF, 0, 0, 3]] + [[t, 5 * (alt(t) / 40) ** 2 * (1 if t < 30 else -1), alt(t) - (.16 if t == DOWN + .5 else 0), 0, 0, 0] + (['descend'] if t == 12 else ['touchdown'] if t == DOWN else ['liftoff'] if t == LIFT else []) for t in ts] + [[72.1, 0, OFF, 0, 0, 3]]
node('ferry', 'track', pivot=R(PADX)); move('ferry', ks, F, .82); node('ferryshade', 'track', pivot=R(PADX)); move('ferryshade', [[k[0], k[1] - SUN[0] / SUN[1] * (k[2] + 1.2), 0, k[3] - SUN[2] / SUN[1] * (k[2] + 1.2), 0, k[5]] if -900 < k[2] < 1.8 else [k[0], 0, OFF, 0, 0, 3] for k in ks], F, .82)
glow('flame', [[0, 0, 3], [3, .5, 1], [12, .7, 1], [DOWN - .3, .85, 1], [DOWN + .2, 0, 3], [LIFT - 1, 0, 1], [LIFT + .4, .9, 1], [70, .6, 1], [72, 0, 3]], F, .82); glow('blast', [[0, 0, 3], [15.5, 0, 1], [18.5, .9, 1], [DOWN + .3, .8, 1], [DOWN + 3.4, 0, 3], [LIFT - .4, 0, 1], [LIFT + 1, .9, 1], [LIFT + 4.5, .2, 1], [LIFT + 7, 0, 3]], F, .82)

# --------------------------------------------------------- door, dish, walkers
node('door', 'track', pivot=[19.0, HY + 1.6, -83.3]); move('door', [[0, 0, 0, 0, 0, 1], [3, 0, 0, 0, 0, 1, 'door'], [6, 0, 2.75, 0, 0, 1], [19, 0, 2.75, 0, 0, 1, 'door'], [22, 0, 0, 0, 0, 1]], 47, .5); glow('lock', [[0, 0, 1], [3, .02, 1], [6, 1, 1], [19, 1, 1], [22, 0, 1]], 47, .5); glow('locklamp', [[0, .35, 1], [1, .35, 1], [2, 1, 1], [22, 1, 1], [23.5, .35, 1]], 47, .5)
node('dish', 'swing', pivot=[43.6, HY + 7.1, -81], axis=R(np.array([.5, 1, .3]) / 1.16), amp=.5, period=71); node('sprout', 'swing', pivot=[-7.25, .9, -5.4], axis=[0, 0, 1], amp=.05, period=5.3); on('slam', 'swing', 'sprout', amount=.5, seconds=1.2); on('land', 'swing', 'sprout', amount=.25, seconds=.9); on('ko', 'swing', 'sprout', amount=.8, seconds=2.4)
tilt = math.radians(20); ax = R([math.sin(tilt), math.cos(tilt), 0]); node('earth', 'spin', pivot=R(EARTH), axis=ax, period=420, phase=.26); node('clouds', 'spin', pivot=R(EARTH), axis=ax, period=330, phase=.4); node('cshade', 'spin', pivot=R(EARTH), axis=ax, period=330, phase=.4035)
kinds, lanes = [], []

# ------------------------------------------------------- the fight is felt here
on('ko', 'hold', seconds=6.5); on('ko', 'swing', 'head', amount=-.45, seconds=2.6, delay=.4); on('ko', 'swing', 'nod', amount=.25, seconds=1.8, delay=1.2); on('slam', 'swing', 'head', least=1.0, amount=.12, seconds=1.4)
for n in ('flood0', 'flood1'): on('ko', 'dip', n, amount=.8, seconds=1.4, delay=.1); on('slam', 'dip', n, least=1.0, amount=.2, seconds=.7)
for i in range(3): on('ko', 'dip', f'edge{i}', amount=-.8, seconds=3.5, delay=.2 * i); on('slam', 'dip', f'edge{i}', amount=-.4, seconds=.9); on('ko', 'dip', f'desk{i}', amount=-1.0, seconds=3)

# ------------------------------------------------------------------- tagging
GRAIN = 10; PEOPLE = tuple('node:' + n for n in ('thrower', 'digger', 'judge', 'legs', 'mark', 'walk', 'spade', 'wrench'))
def of(mod):
    a = mod.split('#')[0].split('|')[0].split(':')
    if a[0] == 'node': return nid[a[1]], cid[a[2]] if len(a) > 2 and a[2] in cid else 0
    return (0, cid[a[1]]) if a[0] == 'chan' else (0, 0)
out = {}; rng = np.random.default_rng(6)
for n in g.nodes:
    e = n['d'].setdefault('extras', {}); mod = e.get('kb_module', ''); nd, ch = of(mod)
    if mod in ('floor', 'ground', 'ground2', 'bank'): continue
    lit = 'kb_lightmap' in e
    for p in n['prims']:
        P_ = p['POSITION']; N = len(P_); t = np.zeros((N, 4), 'u1'); t[:, 0], t[:, 1] = nd, ch; mat = g.mats[p['mat']]['name'].split('_', 1)[1]
        if mat == 'grain':
            sp, lf = map(float, mod.split('#')[0].split('|')[1:3]); seeds = rng.permutation(np.arange(N // 4) % 251 + 1); c = P_.reshape(-1, 4, 3).mean(1); p['POSITION'] = c.repeat(4, 0).astype('f4'); t[:, 2] = seeds.repeat(4); t[:, 3] = GRAIN; p['TEXCOORD_1'] = np.tile(np.array([sp / 12, lf / 8], 'f4'), (N, 1))
        p['life'] = t; kind = 'moon' if lit else 'people' if mod.startswith(PEOPLE) and mat not in ('lens', 'shade') else 'grains' if mat == 'grain' else 'cards' if mat in ('halo', 'jet', 'cloud', 'cshade', 'dusk', 'city', 'shade', 'pane') else 'glow'; out.setdefault(kind, {}).setdefault(p['mat'], []).append(p)
    n['prims'] = [dict(idx=np.zeros(0, 'u4'), mat=0)]; n['free'] = lit
# One node per kind and one draw per material: the vertex colour tells the pieces apart.
for kind, by in out.items():
    n = next(n for n in g.nodes if n.get('free') == (kind == 'moon') and not n.get('used')); n['used'] = 1; e = n['d']['extras']; e['kb_life'], e['kb_module'] = 1, kind; prims = []
    for mat, ps in by.items():
        base = np.cumsum([0] + [len(p['POSITION']) for p in ps]); keys = [k for k in ('POSITION', 'NORMAL', 'TEXCOORD_0', 'TEXCOORD_1', 'life') if all(k in p for p in ps)]
        prims.append(dict(mat=mat, idx=np.concatenate([p['idx'] + b for p, b in zip(ps, base)]), **{k: np.concatenate([p[k] for p in ps]) for k in keys}))
    n['prims'] = prims; print(kind, len(prims), 'draws', sum(len(p['idx']) for p in prims) // 3, 'triangles')
g.save(f'{OUT}/{NAME}.glb')

# --------------------------------------------- light of the Earth and of the door
groups = [dict(name=n, channel=n, point=q, color=c, scale=1, slot=[-1, -1]) for n, q, c in (('tide0', 0, [.13, .36, 1.0]), ('tide1', 1, [.42, .80, 1.0]), ('lock', -1, [1.0, .60, .26]))] + [dict(name='puff', channel='puff', point=2, color=[0, 0, 0], scale=1)]; shares = None
if os.path.exists(f'{RAW}/share_sh.bin'):
    S = 704; pic = []
    for l in range(2):
        a = np.load(f'{RAW}/share{l}.npy')[::-1]      # Blender's rows start at the bottom
        a = np.stack([np.asarray(Image.fromarray(a[..., c]).resize((S, S), Image.BOX)) for c in range(3)] + [np.zeros((S, S), 'f4')], -1); pic.append(np.clip(a, 0, 30))
        for c in range(3): groups[c]['slot'][l] = c
    a = np.concatenate(pic, 0); sc = float(np.percentile(a, 99.95)); Image.fromarray((np.sqrt(np.clip(a / sc, 0, 1)) * 255 + .5).astype('u1'), 'RGBA').save(f'{OUT}/{NAME}_share.png'); sh_ = np.fromfile(f'{RAW}/share_sh.bin', '<f4').reshape(-1, 4, 3)
    np.concatenate([sh_[:, :, c].ravel() for c in range(3)] + [0 * sh_[:, :, 0].ravel()]).astype('<f4').tofile(f'{OUT}/{NAME}_share.bin'); shares = dict(map=f'{NAME}_share.png', scale=round(sc, 4), probes=f'{NAME}_share.bin'); print('share scale', round(sc, 3))
L = dict(seed=7, wind=[0, 0, 0], prewarm=60, sky=0, nodes=nodes, paths=[], channels=chans, kinds=kinds, lanes=lanes, vents=[], tracks=tracks, ride=['', '', 'pod'], heat=0, rimChannel='tide0', rimBase=.55, reacts=reacts, gust=0, moving=-1, groups=groups, **(dict(shares=shares) if shares else {}))
json.dump(L, open(f'{OUT}/life.json', 'w'), indent=0); print(len(nodes), 'nodes', len(chans), 'channels', len(reacts), 'reactions', len(tracks), 'tracks')
