"""One jointed figure for the background of every arena: people who work, wait and walk. No Blender needed.

    geometry (moon.py, mill.py)     hangs its shapes on the groups `node:NAME_part`, drawn in the rest pose: legs straight, arms hanging, facing +z
    movement (life.py)              Figure(name, place, heading, size).act(node, move, pose, period): both hands and both feet are reached by calculation

A pose is a function of time: dict(hip=(x, y, z), yaw, bend, twist, roll, head, nod, hands=(L, R), feet=(L, R)) in metres and radians of a figure of
size 1. What is left out stays as in STAND. Between keys everything is even, so `act` samples and then leaves out what a straight line gives anyway."""
import math
import numpy as np
HIP, WAIST, NECK, THIGH, SHIN, HX = .80, .90, 1.40, .35, .35, .12                 # heights of the joints, half distance of the hips
SX, SY, UPPER, FORE = .28, 1.28, .29, .31                                         # shoulders; the hand is held at the end of FORE
SOLE = HIP - THIGH - SHIN                                                         # ankle above the ground
PARTS = ('hip', 'bend', 'twist', 'head', 'nod') + tuple(f'{p}{i}' for i in (0, 1) for p in ('sw', 'up', 'fo', 'th', 'sh', 'ft'))
STAND = dict(hip=(0, -.02, 0), yaw=0., bend=.04, twist=0., head=0., nod=.05, hands=((-.33, .74, .12), (.33, .74, .12)), feet=((-HX, 0, .0), (HX, 0, .0)))


def ry(a): c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rx(a): c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def curve(period, *keys):
    """A soft periodic curve through (time, value) keys; it never swings past a key. Values are numbers or tuples."""
    from scipy.interpolate import PchipInterpolator
    k = sorted(keys, key=lambda q: q[0]); t = np.array([q[0] for q in k], float); v = np.array([np.atleast_1d(np.asarray(q[1], float)) for q in k]); n = len(t)
    f = PchipInterpolator(np.concatenate([t - period, t, t + period]), np.concatenate([v] * 3)); one = np.ndim(k[0][1]) == 0
    return lambda x: (float(f(x % period)[0]) if one else f(x % period))


def sway(period, amp, seed, n=3):
    """Nobody stands still: a slow sum of waves that fits the period."""
    r = np.random.default_rng(seed); k = [(max(1, round(period / q)), r.uniform(0, 6.28), 1 / (i + 1)) for i, q in enumerate((4.6, 2.9, 1.9)[:n])]
    return lambda t: amp * sum(a * math.sin(2 * math.pi * f * t / period + p) for f, p, a in k)


def thin(keys, dp=.004, da=.006):
    """Leaves out every key that lies on the line between its neighbours (Douglas-Peucker)."""
    K = np.array([k[:5] for k in keys], float); keep = {0, len(K) - 1}; todo = [(0, len(K) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2: continue
        u = ((K[a + 1:b, 0] - K[a, 0]) / (K[b, 0] - K[a, 0]))[:, None]; e = np.abs(K[a + 1:b, 1:] - (K[a, 1:] + (K[b, 1:] - K[a, 1:]) * u)); e = np.maximum(e[:, :3].max(1) / dp, e[:, 3] / da); i = int(e.argmax())
        if e[i] > 1: keep.add(a + 1 + i); todo += [(a, a + 1 + i), (a + 1 + i, b)]
    return [keys[i] for i in sorted(keep)]


class Figure:
    def __init__(s, name, place, heading=0., size=1., legs=True):
        s.n, s.p, s.h, s.s, s.legs = name, np.asarray(place, float), math.radians(heading), size, legs; s.R = ry(s.h); s.miss = 0; s.track = {}

    def at(s, q): return s.p + s.R @ (np.asarray(q, float) * s.s)      # own metres -> world

    def nodes(s, node, root='fixed', **k):
        X, Y = s.R @ [1, 0, 0], np.array([0, 1, 0]); f = lambda v: [round(float(q), 4) for q in v]; put = lambda part, up, p, ax: node(f'{s.n}_{part}', 'track', parent=up if up == s.n else f'{s.n}_{up}', pivot=f(s.at(p)), axis=f(ax))
        node(s.n, root, pivot=f(s.p), **k); put('hip', s.n, (0, HIP, 0), Y); put('bend', 'hip', (0, WAIST, 0), X); put('twist', 'bend', (0, WAIST, 0), Y); put('head', 'twist', (0, NECK, 0), Y); put('nod', 'head', (0, NECK + .06, 0), X)
        for i, q in enumerate((-1, 1)):
            put(f'sw{i}', 'twist', (q * SX, SY, 0), Y); put(f'up{i}', f'sw{i}', (q * SX, SY, 0), X); put(f'fo{i}', f'up{i}', (q * SX, SY - UPPER, 0), X)
            if s.legs: put(f'th{i}', 'hip', (q * HX, HIP, 0), X); put(f'sh{i}', f'th{i}', (q * HX, HIP - THIGH, 0), X); put(f'ft{i}', f'sh{i}', (q * HX, SOLE, 0), X)

    def solve(s, pose, last):
        """Angles of all joints for one pose, and where the hands really are."""
        o = {**STAND, **pose}; hip = np.asarray(o['hip'], float); J = np.array([0, HIP, 0]); W = np.array([0, WAIST, 0]); H = ry(o['yaw']); C = H @ rx(o['bend']) @ ry(o['twist']); out = dict(hip=(*(s.R @ hip * s.s), o['yaw']), bend=(0, 0, 0, o['bend']), twist=(0, 0, 0, o['twist']), head=(0, 0, 0, o['head']), nod=(0, 0, 0, o['nod'])); held = []
        waist = J + hip + H @ (W - J)
        for i, q in enumerate((-1, 1)):
            sh = np.array([q * SX, SY, 0]); d = C.T @ (np.asarray(o['hands'][i], float) - waist) + W - sh; r = float(np.clip(np.linalg.norm(d), .16, (UPPER + FORE) * .997)); s.miss = max(s.miss, abs(np.linalg.norm(d) - r)); d = d / max(np.linalg.norm(d), 1e-6) * r
            psi = math.atan2(d[0], d[2]) if math.hypot(d[0], d[2]) > .03 else last.get(i, 0.); psi = psi if i not in last else last[i] + (psi - last[i] + math.pi) % (2 * math.pi) - math.pi; last[i] = psi
            el = math.acos(np.clip((UPPER ** 2 + FORE ** 2 - r * r) / (2 * UPPER * FORE), -1, 1)); up = math.atan2(math.hypot(d[0], d[2]), -d[1]); a = up - math.acos(np.clip((UPPER ** 2 + r * r - FORE ** 2) / (2 * UPPER * r), -1, 1)); out[f'sw{i}'], out[f'up{i}'], out[f'fo{i}'] = (0, 0, 0, psi), (0, 0, 0, -a), (0, 0, 0, -(math.pi - el)); held.append(waist + C @ (sh + d - W))
            if not s.legs: continue
            f = np.asarray(o['feet'][i], float); d = H.T @ (f[:3] + [0, SOLE, 0] - J - hip) + J - [q * HX, HIP, 0]; r = float(np.clip(math.hypot(d[1], d[2]), .2, (THIGH + SHIN) * .999)); u = math.atan2(d[2], -d[1]); k = math.acos(np.clip((THIGH ** 2 + r * r - SHIN ** 2) / (2 * THIGH * r), -1, 1)); e = math.acos(np.clip((THIGH ** 2 + SHIN ** 2 - r * r) / (2 * THIGH * SHIN), -1, 1))
            out[f'th{i}'], out[f'sh{i}'], out[f'ft{i}'] = (0, 0, 0, -(u + k)), (0, 0, 0, math.pi - e), (0, 0, 0, u + k - math.pi + e + (f[3] if len(f) > 3 else 0))
        return out, held

    def act(s, move, pose, period, phase=0, step=.12, marks=(), **tol):
        """Samples the pose over one period and writes the tracks. marks: times that must be keys. Returns hands(t) in the world."""
        T = sorted(set(np.round(np.append(np.arange(0, period, step), period), 3)) | set(marks)); last, all_ = {}, {}
        for t in T:
            out, _ = s.solve(pose(t % period if t < period else 0.), last)
            for k, v in out.items(): all_.setdefault(k, []).append([t, *v, 0])
        n = 0
        for k, v in all_.items(): v = thin(v, **tol); v = v[:1] if len(v) == 2 and np.allclose(v[0][1:5], v[1][1:5], atol=.004) else v; n += len(v); move(f'{s.n}_{k}', v, period, phase)
        s.keys = n; return lambda t: [s.at(h) for h in s.solve(pose(t % period), {})[1]]

    def walk(s, move, speed, period, bounce=.02, arms=.24, lean=.10, lift=.16, duty=.6, phase=0, carry=None, nod=.05, n=12):
        """Legs and arms for one double step; the way itself is the track of the root. speed in own metres a second."""
        L = speed * period * duty
        def foot(u):
            u %= 1
            if u < duty: return (0, L * (.5 - u / duty), 0)
            w = (u - duty) / (1 - duty); e = w * w * (3 - 2 * w); return (lift * math.sin(math.pi * w) ** 1.2, L * (e - .5), .45 * math.sin(math.pi * w) * (1 - 1.5 * w))
        def pose(t):
            u = t / period; f = [foot(u + .5 * i) for i in (0, 1)]; g = 2 * math.pi * u
            hands = carry or [(q * .33, .80 + .05 * abs(math.cos(g)), .10 - q * arms * math.cos(g + .2)) for q in (-1, 1)]
            return dict(hip=(.015 * math.sin(g), -.055 - .035 * (duty < .5) + bounce * math.cos(2 * g + 2.4), 0), yaw=.10 * math.cos(g), bend=lean, twist=-.17 * math.cos(g) * (.3 if carry else 1), head=.07 * math.cos(g), nod=nod - lean, hands=hands, feet=[(q * HX, *f[i]) for i, q in enumerate((-1, 1))])
        return s.act(move, pose, period, phase, period / n, dp=.002, da=.02)
