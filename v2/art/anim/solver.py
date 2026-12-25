"""Motion solver for the shared fight clips. Plain numpy, no Blender.

A clip is authored as a few body-mechanics channels (pelvis, chest, head, wrists,
elbows, feet) with keys on their OWN frames, in stage space. The solver
  1. samples every channel once per game tick (cubic, no overshoot, 'hit' keys arrive fast),
  2. builds the torso, plants the feet in stage space while the engine moves the
     root, and solves arms and legs with two-bone IK,
  3. runs a spring pass: head, shoulder armour, clavicles, free arms and jaw are
     masses that lag behind the frame and ring after a stop,
  4. pins the striking effector to its contact point,
  5. returns local quaternions for every bone and frame.

Stage space: x forward, y to the robot's left, z up, metres. The origin is the
root position at frame 0. Hip and foot keys give x relative to the ROOT at that
key's frame (`ref=` changes that) and are interpolated in stage space, so the
engine's root motion never drags a planted foot. Wrist keys are offsets from the
middle of the shoulder line along the stage axes, stored in chest space.
"""
import json
import hashlib
import math
import pickle
import os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.environ.get('KB_ANIM_WORK', os.path.expanduser('~/.cache/knockbots/anim'))
BODY = os.environ.get('KB_BODY', 'volt')          # which skeleton to solve for: rigs/<name>.json
D2R = math.pi / 180


# ---------------------------------------------------------------- small maths
def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def rx(a):
    a = np.asarray(a, float) * D2R; c, s, o, z = np.cos(a), np.sin(a), np.ones_like(a), np.zeros_like(a)
    return np.stack([np.stack([o, z, z], -1), np.stack([z, c, -s], -1), np.stack([z, s, c], -1)], -2)


def ry(a):
    a = np.asarray(a, float) * D2R; c, s, o, z = np.cos(a), np.sin(a), np.ones_like(a), np.zeros_like(a)
    return np.stack([np.stack([c, z, s], -1), np.stack([z, o, z], -1), np.stack([-s, z, c], -1)], -2)


def rz(a):
    a = np.asarray(a, float) * D2R; c, s, o, z = np.cos(a), np.sin(a), np.ones_like(a), np.zeros_like(a)
    return np.stack([np.stack([c, -s, z], -1), np.stack([s, c, z], -1), np.stack([z, z, o], -1)], -2)


def ypr(v):
    v = np.asarray(v, float)
    return rz(v[..., 0]) @ ry(v[..., 1]) @ rx(v[..., 2])


def T(m):
    return np.swapaxes(m, -1, -2)


def mv(m, v):
    return np.einsum('...ij,...j->...i', m, v)


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def perp(v, y):
    return v - y * np.sum(v * y, -1, keepdims=True)


def hinge(y, x):
    """Bone frame from its direction and the joint axis; never degenerates."""
    y = unit(y); x = unit(perp(x, y))
    return np.stack([x, y, np.cross(x, y)], -1)


def basis(y, z):
    y = unit(y); z = unit(perp(z, y))
    return np.stack([np.cross(y, z), y, z], -1)


def m2q(m):
    """(..., 3, 3) to quaternion wxyz."""
    t = m[..., 0, 0] + m[..., 1, 1] + m[..., 2, 2]
    q = np.stack([1 + t, 1 + 2 * m[..., 0, 0] - t, 1 + 2 * m[..., 1, 1] - t, 1 + 2 * m[..., 2, 2] - t], -1)
    i = np.argmax(q, -1); o = np.empty_like(q); s = 2 * np.sqrt(np.maximum(np.max(q, -1), 1e-12))
    a, b, c = m[..., 2, 1] - m[..., 1, 2], m[..., 0, 2] - m[..., 2, 0], m[..., 1, 0] - m[..., 0, 1]
    d, e, f = m[..., 0, 1] + m[..., 1, 0], m[..., 0, 2] + m[..., 2, 0], m[..., 1, 2] + m[..., 2, 1]
    R = [(s / 4, a / s, b / s, c / s), (a / s, s / 4, d / s, e / s), (b / s, d / s, s / 4, f / s), (c / s, e / s, f / s, s / 4)]
    for k, r in enumerate(R):
        o = np.where((i == k)[..., None], np.stack(r, -1), o)
    return o


def q2m(q):
    q = q / np.linalg.norm(q, axis=-1, keepdims=True)
    w, x, y, z = np.moveaxis(q, -1, 0)
    return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], -1),
                     np.stack([2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], -1),
                     np.stack([2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1)], -2)


def part(m, w):
    """Fraction w of a rotation matrix (from identity)."""
    q = m2q(m); q = np.where(q[..., :1] < 0, -q, q)
    a = np.arccos(np.clip(q[..., 0], -1, 1)); s = np.sin(a); w = np.broadcast_to(np.asarray(w, float), a.shape)
    k = np.where(s > 1e-6, np.sin(a * w) / np.maximum(s, 1e-9), w)
    return q2m(np.concatenate([np.cos(a * w)[..., None], q[..., 1:] * k[..., None]], -1))


def mix(a, b, w):
    return a @ part(T(a) @ b, w)


def rot(axis, deg):
    """Rotation about unit axis (N,3) by deg (N,)."""
    h = np.asarray(deg, float) * D2R / 2
    return q2m(np.concatenate([np.cos(h)[..., None], np.asarray(axis) * np.sin(h)[..., None]], -1))


def curve(keys, t):
    """keys: [(frame, value, mode)]. Cubic Hermite, monotone tangents, so a value
    never leaves the range of its neighbours. Modes: '' auto, 'hit' arrives at full
    speed and stops, 'go' leaves at full speed, 'lin' straight, 'flat' zero slope."""
    keys = sorted(keys, key=lambda k: k[0])
    x = np.array([k[0] for k in keys], float)
    v = np.array([np.atleast_1d(np.asarray(k[1], float)) for k in keys])
    md = [k[2] if len(k) > 2 else '' for k in keys]
    n = len(x)
    if n == 1:
        return np.repeat(v, len(t), 0)
    assert np.all(np.diff(x) > 0), f'keys on the same frame {x}'
    s = np.diff(v, axis=0) / np.diff(x)[:, None]
    m0 = np.zeros_like(v); m1 = np.zeros_like(v)          # tangents: leaving, arriving
    for i in range(1, n - 1):
        a, b = s[i - 1], s[i]; h0, h1 = x[i] - x[i - 1], x[i + 1] - x[i]
        w0, w1 = 2 * h1 + h0, h1 + 2 * h0
        with np.errstate(divide='ignore', invalid='ignore'):
            g = np.where(a * b > 0, (w0 + w1) / (w0 / a + w1 / b), 0)
        m0[i] = m1[i] = np.nan_to_num(g)
    for i, m in enumerate(md):
        if m == 'hit' and i:
            m1[i] = s[i - 1] * 1.15; m0[i] = 0
        elif m == 'go' and i < n - 1:
            m0[i] = s[i] * 1.2; m1[i] = 0
        elif m == 'lin':
            if i: m1[i] = s[i - 1]
            if i < n - 1: m0[i] = s[i]
        elif m == 'flat':
            m0[i] = m1[i] = 0
    t = np.clip(t, x[0], x[-1])
    i = np.clip(np.searchsorted(x, t, 'right') - 1, 0, n - 2)
    h = (x[i + 1] - x[i])[:, None]; u = ((t - x[i]) / h[:, 0])[:, None]
    return ((2 * u ** 3 - 3 * u ** 2 + 1) * v[i] + (u ** 3 - 2 * u ** 2 + u) * h * m0[i]
            + (3 * u ** 2 - 2 * u ** 3) * v[i + 1] + (u ** 3 - u ** 2) * h * m1[i + 1])


def spring(drive, hz, zeta, sub=8):
    """Response of a damped mass to an acceleration signal (N, k), per frame^2.
    Returns the displacement, same unit. Starts at rest."""
    w = 2 * math.pi * hz / HEAVY ** .5 / 60; x = np.zeros(drive.shape[1]); v = x * 0; o = np.zeros_like(drive); dt = 1 / sub
    for i in range(len(drive)):
        o[i] = x
        for _ in range(sub):
            v = v + (-w * w * x - 2 * zeta * w * v + drive[i]) * dt
            x = x + v * dt
    return o


def follow(p, hz, zeta, sub=8):
    """A mass pulled towards the moving point p (N, 3)."""
    w = 2 * math.pi * hz / HEAVY ** .5 / 60; x = p[0].copy(); v = p[min(1, len(p) - 1)] * 0; o = np.zeros_like(p); dt = 1 / sub
    for i in range(len(p)):
        a, b = p[max(i - 1, 0)], p[i]
        if i:
            for s in range(sub):
                g = a + (b - a) * (s + 1) / sub; gv = b - a
                v = v + (w * w * (g - x) + 2 * zeta * w * (gv - v)) * dt
                x = x + v * dt
        o[i] = x
    return o


# ----------------------------------------------------------------------- rig
class Rig:
    def __init__(self, path=None):
        d = json.load(open(path or os.path.join(HERE, 'rigs', BODY + '.json')))
        self.names, self.parent = d['names'], d['parent']
        self.i = {n: k for k, n in enumerate(self.names)}
        R = np.array(d['rest']); self.R, self.h = R[:, :3, :3], R[:, :3, 3]
        self.tail, self.len, self.p = np.array(d['tail']), d['length'], d['props']
        n = len(self.names)
        self.off = np.zeros((n, 3)); self.rel = np.zeros((n, 3, 3))
        for b in range(n):
            q = self.parent[b]
            if q < 0:
                self.off[b], self.rel[b] = self.h[b], self.R[b]
            else:
                self.off[b], self.rel[b] = self.R[q].T @ (self.h[b] - self.h[q]), self.R[q].T @ self.R[b]
        g = lambda a, b: float(np.linalg.norm(self.h[self.i[b]] - self.h[self.i[a]]))
        self.arm = g('upperarm_L', 'forearm_L'), g('forearm_L', 'hand_L')
        self.leg = g('thigh_L', 'shin_L'), g('shin_L', 'foot_L')
        self.hipz = self.h[self.i['hips']][2]
        self.ball = self.h[self.i['toe_L']] - self.h[self.i['foot_L']]     # ankle to ball
        self.order = sorted(range(n), key=lambda b: self.depth(b))
        self.keyed = [k for k in self.names if not (k.startswith('act_') or '_twist_' in k or k.startswith('kneecap'))]

    def depth(self, b):
        k = 0
        while self.parent[b] >= 0:
            b, k = self.parent[b], k + 1
        return k


RIG = Rig() if os.path.exists(os.path.join(HERE, 'rigs', BODY + '.json')) else None
HULL = {}
if RIG and os.path.exists(os.path.join(HERE, 'rigs', BODY + '_hull.npz')):
    with np.load(os.path.join(HERE, 'rigs', BODY + '_hull.npz')) as _h:
        HULL = {k: _h[k] for k in _h.files}
FIST = 1.25 * float(np.linalg.norm(RIG.h[RIG.i['middle_01_L']] - RIG.h[RIG.i['hand_L']])) if RIG else .150      # wrist to the front of the closed knuckles, as the runtime has it
FISTS = {q: 1.25 * float(np.linalg.norm(RIG.h[RIG.i['middle_01_' + q]] - RIG.h[RIG.i['hand_' + q]])) for q in 'LR'} if RIG else dict(L=.15, R=.15)      # a robot may have one bigger fist
SOLE = float(RIG.h[RIG.i['toe_L']][2]) if RIG else .035      # ball joint above the sole
_b = RIG.h[RIG.i['toe_L']] if RIG else np.zeros(3)
HEEL = float(_b[0] - HULL['foot_L'][:, 0].min()) if HULL else .212            # ball joint to the back edge of the heel
WIDE = (float(HULL['foot_L'][:, 1].max() - _b[1]), float(_b[1] - HULL['foot_L'][:, 1].min())) if HULL else (.056, .056)     # outer and inner edge
TOES = float(HULL['toe_L'][:, 0].max() - _b[0]) if HULL else .086
KNEE, ELBOW, PALM = (.135, .115, .115) if HULL else (.085, .075, .058)      # armour radius at the joints: how close they come to the floor
if HULL and 'shin_L' in HULL:                                                 # a thicker frame keeps its knees higher
    _k = np.array(HULL['shin_L']) - RIG.h[RIG.i['shin_L']]; _k = _k[np.abs(_k[:, 2]) < .15]; KNEE = max(.10, float(np.abs(_k[:, :2]).max()) * 1.10 + .003)
FOLD = .345 if HULL else .20      # closest the wrist comes to the shoulder: armour stops the elbow
FOLLOW = RIG.p['pauldron_follow'][0][2] if RIG and RIG.p.get('pauldron_follow') else .30
FINGERS = ('index', 'middle', 'ring', 'pinky')

# The fighting stance. Everything starts and ends here (idle frame 0).
STANCE = dict(
    hip=(-.020, -.015, -.150), pel=(-36, 7, 0), chest=(-32, 15, 0), head=(-8, 6, 0),
    hL=(.560, .200, -.125), hR=(.245, -.345, -.165), eL=(-.10, .75, -1), eR=(-.35, .80, -1),
    tL=(30,), tR=(30,), bL=(0, 0), bR=(0, 0), gL=(1,), gR=(1,), uL=(4, 1), uR=(3, 1),
    kL=(0,), kR=(0,), kfL=(0,), kfR=(0,), nL=(0,), nR=(0,), jaw=(0,), loose=(1,), lie=(0, 0, 0),
)
FEET = dict(L=(.360, .150, -10), R=(-.350, -.205, -50))      # ball x, y, yaw
HEELUP = dict(L=0, R=12)
if BODY == 'volt':                                            # ready, not covering: fists at the height of the chest, the face is open (docs/CONTRACT.md 8.3)
    STANCE.update(hL=(.500, .150, -.290), hR=(.270, -.300, -.310), eL=(-.35, .80, -1), eR=(-.45, .75, -1))
import styles                                             # noqa: E402
import bodies                                             # noqa: E402
STYLE = styles.STYLES.get(BODY, {}); HEAVY = bodies.MASS.get(BODY, 1.0)      # own posture; mass against Volt
for _k, _v in STYLE.items():
    if _k == 'feet':
        FEET.update(_v)
    elif _k == 'heel':
        HEELUP.update(_v)
    elif _k in STANCE:
        STANCE[_k] = _v if isinstance(_v, tuple) else (_v,)
for _k in ('hL', 'hR'):                                   # chest space to stage space, as Clip.k expects it
    if _k in STYLE:
        _v = STYLE[_k]; STANCE[_k] = tuple(float(x) for x in ypr(np.array(STANCE['chest'], float)) @ np.array([_v[0], _v[1] * (1 if _k == 'hL' else -1), _v[2]]))
ROOTS = json.load(open(os.path.join(HERE, 'roots.json')))


class Clip:
    def __init__(self, name, frames, root=None, loop=False, start=True, end=True, ry=None, **info):
        self.name, self.n, self.loop, self.info = name, frames, loop, info
        t = self.t = np.arange(frames + 1.0)
        self.rx, self.ry = np.zeros(frames + 1), np.zeros(frames + 1)
        if isinstance(root, str):
            r = ROOTS[root]
            x = np.array(r['x'] + [r['x'][-1]] * (frames + 1))[:frames + 1]
            y = np.array(r['y'] + [r['y'][-1]] * (frames + 1))[:frames + 1]
            self.rx, self.ry = x, y
        elif callable(root):
            self.rx = np.array([root(k) for k in t])
        elif root is not None:
            self.rx = np.asarray(root, float)
        if ry is not None:
            self.ry = np.asarray(ry, float)
        self.ch = {k: [] for k in STANCE}
        self.w = {'L': [], 'R': []}
        self.foot = {'L': [], 'R': []}         # (frame, x, y, z, yaw, pitch, roll, mode) stage space
        self.plants = {'L': [], 'R': []}       # planted intervals
        self.events, self.add, self.contacts = [], [], []
        self.kpole = {'L': [], 'R': []}
        self.point = {}                          # side -> keys of a stretched index finger, 0 to 1
        self.leg = {'L': [], 'R': []}          # ankle in pelvis space, weight channel kfL / kfR
        self.gain = {}
        self.fit = None                          # (frames + 1, 3): hips lifted off the floor on this body, found by clips.solved
        self.nudge_hip = self.nudge_limb = None  # (frames + 1, 3): corrections found by clips.meet
        self.has = dict(start=start, end=end)
        if start:
            self.k(0)
            for s in 'LR':
                self.place(s, 0)
        if end:
            self.k(frames)

    def R(self, f):
        return float(np.interp(f, self.t, self.rx))

    def H(self, f):
        return float(np.interp(f, self.t, self.ry))

    # -- keys
    def k(self, f, m='', **kw):
        """Key channels at frame f. Without channels: the full stance."""
        kw = kw or STANCE
        for c, v in kw.items():
            if c not in self.ch:
                raise KeyError(c)
            mode = m
            if isinstance(v, tuple) and v and isinstance(v[-1], str):
                v, mode = v[:-1], v[-1]
            if np.isscalar(v):
                v = (v,)
            self.ch[c] = [q for q in self.ch[c] if q[0] != f] + [(f, tuple(v), mode)]
        return self

    def hit(self, side, keys):
        """World targets of the striking knuckles, root-relative: [(frame, (x,y,z), mode)]
        with the pin weight from key(kL=...)."""
        self.w[side] = [(k[0], (k[1][0] + self.R(k[0]), k[1][1], k[1][2] + self.H(k[0])), k[2] if len(k) > 2 else '') for k in keys]

    def strike(self, side, keys, pin):
        """keys: knuckle targets as in hit(); pin: [(frame, weight, mode)]."""
        self.hit(side, keys)
        for q in pin:
            self.k(q[0], q[2] if len(q) > 2 else '', **{'k' + side: (q[1],)})
        return self

    def legkey(self, side, f, x, y, z, pitch=20, m=''):
        """Ankle relative to the hip joint in pelvis space (x front, y outwards, z up),
        foot pitch relative to the pelvis. Used where kfL / kfR is above 0."""
        self.leg[side].append((f, (x, y, z, pitch), m))
        return self

    def fk(self, side, f, x, y, z=SOLE, yaw=0, pitch=0, roll=0, m='', ref=None, air=False):
        """Foot key: ball joint position (x relative to the root at `ref`), yaw, pitch
        (positive lifts the heel, -90 shows the sole forward), roll."""
        X = x + self.R(f if ref is None else ref)
        self.foot[side] = [q for q in self.foot[side] if q[0] != f] + [(f, (X, y, z + (self.H(f) if air else 0), yaw, pitch, roll), m)]
        return self

    def place(self, side, f, x=None, y=None, yaw=None, heel=None, ref=None):
        a = FEET[side]
        return self.fk(side, f, a[0] if x is None else x, a[1] if y is None else y, SOLE, a[2] if yaw is None else yaw,
                       HEELUP[side] if heel is None else heel, ref=ref)

    def last(self, side, f):
        q = [k for k in self.foot[side] if k[0] <= f]
        return max(q, key=lambda k: k[0])

    def hold(self, side, f, yaw=None, heel=None, m='', roll=None):
        """Same ball position as before: planted until f. yaw pivots on the ball."""
        q = self.last(side, f)[1]
        self.foot[side] = [k for k in self.foot[side] if k[0] != f] + \
            [(f, (q[0], q[1], q[2], q[3] if yaw is None else yaw, q[4] if heel is None else heel, q[5] if roll is None else roll), m)]
        return self

    def step(self, side, f0, f1, x=None, y=None, yaw=None, heel=None, lift=.06, ref=None, land='ball', peel=28):
        """Lift off at f0, land at f1 and stay. Default target: the stance at the end
        of the clip."""
        ref = self.n if ref is None else ref
        a = FEET[side]
        if f0 > self.last(side, f0)[0]:
            self.hold(side, f0)
        p = self.last(side, f0)[1]
        X = (a[0] if x is None else x) + self.R(ref); Y = a[1] if y is None else y
        yaw = a[2] if yaw is None else yaw; heel = HEELUP[side] if heel is None else heel
        d = f1 - f0
        up, dn = f0 + d * .30, f0 + d * .68
        e = lambda u: u
        pt = {'ball': 12, 'heel': -14, 'flat': 2}[land]
        dx, dy = X - p[0], Y - p[1]
        self.foot[side] += [(up, (p[0] + dx * .20, p[1] + dy * .2, SOLE + lift * .85, p[3] + (yaw - p[3]) * .2, max(p[4], peel), 0), ''),
                            (dn, (p[0] + dx * .80, p[1] + dy * .8, SOLE + lift * .80, p[3] + (yaw - p[3]) * .8, pt + 4, 0), ''),
                            (f1, (X, Y, SOLE, yaw, pt if land != 'flat' else 0, 0), 'hit'),
                            (f1 + max(1.5, d * .25), (X, Y, SOLE, yaw, heel, 0), '')]
        self.events.append((f1, f'step_{side}', round(min(1, abs(dx) * 2 + lift * 3), 2)))
        return self

    def settle(self, t, amp=1.0, twist=0.0, yaw=0, slide=0.0):
        """Overlapping arrival in the stance. The hips land first (lowest at t), the chest
        runs on for another fifth of the time that is left, the gloves drop past the
        guard last; each then rebounds a little and stops at the end of the clip.
        twist: degrees the shoulders overshoot, yaw: 360 after a full turn."""
        # a heavier frame sinks deeper, runs on longer and comes to rest later
        T_ = self.n; amp *= HEAVY ** .8; t = min(t - (HEAVY - 1) * 1.6, T_ - 5); L = T_ - t; B = STANCE
        for ch in ('hip', 'pel', 'chest', 'head', 'hL', 'hR', 'eL', 'eR', 'uL', 'uR'):
            self.ch[ch] = [q for q in self.ch[ch] if q[0] <= t - .01 or q[0] == T_]
        add = lambda ch, *d: tuple(a + b * amp for a, b in zip(B[ch], d))
        y = lambda v: (v[0] + yaw, *v[1:])
        self.k(t, hip=add('hip', -.022 + slide, 0, -.058), pel=y(add('pel', twist * .5, 4.5, 0)))
        self.k(t + .56 * L, hip=add('hip', .010, 0, .012), pel=y(add('pel', -twist * .15, -1, 0)))
        self.k(t + .20 * L, chest=y(add('chest', twist, 9, .12 * twist)))
        self.k(t + .72 * L, chest=y(add('chest', -twist * .22, -2.6, 0)))
        self.k(t + .26 * L, head=y(add('head', 0, -4, 0)))
        self.k(t + .75 * L, head=y(add('head', 0, 1.5, 0)))
        self.k(t + .42 * L, hL=add('hL', -.045, .01, -.085), hR=add('hR', .01, -.03, -.070), eL=(-.1, .6, -1), eR=(-.25, .6, -1))
        self.k(t + .82 * L, hL=add('hL', .010, 0, .014), hR=add('hR', 0, .004, .012), eL=B['eL'], eR=B['eR'], uL=B['uL'], uR=B['uR'])
        return self

    def ring(self, f, ch, amp, hz=7, decay=.16, delay=0):
        """Metallic overshoot after a stop: damped wave added to a channel."""
        self.add.append((f + delay, ch, np.atleast_1d(np.asarray(amp, float)), hz, decay))
        return self

    def event(self, f, name, v=1.0):
        self.events.append((f, name, v))
        return self


GAIN = dict(head=1.0, pauldron=1.0, arms=1.0, clav=1.0, jaw=1.0)


def solve(c, rig=None, secondary=True):
    """Cached by the clip's keys, this file and the skeleton: a rebuild only solves what changed."""
    d = {k: v for k, v in vars(c).items() if k != 'info' and (k != 'point' or v)}; d.update(air=c.info.get('air'), skid=c.info.get('skid'))
    d = {k: v.tobytes() if isinstance(v, np.ndarray) else repr(v) for k, v in d.items()}
    f = os.path.join(WORK, 'solved', hashlib.sha1(repr((d, secondary, _stamp(rig))).encode()).hexdigest() + '.pkl')
    if os.path.exists(f):
        with open(f, 'rb') as h:
            return pickle.load(h)
    o = _solve(c, rig, secondary)
    os.makedirs(os.path.dirname(f), exist_ok=True); t = f + str(os.getpid())
    with open(t, 'wb') as h:
        pickle.dump(o, h)
    os.replace(t, f)
    return o


def _stamp(rig):
    if rig is not None:
        return rig.names, rig.R.tobytes(), rig.h.tobytes()
    if 'x' not in _STAMP:
        _STAMP['x'] = [hashlib.sha1(open(q, 'rb').read()).hexdigest() for q in (os.path.abspath(__file__), os.path.join(HERE, 'rigs', BODY + '.json'), os.path.join(HERE, 'styles.py'), os.path.join(HERE, 'bodies.py'))]
    return _STAMP['x']


_STAMP = {}


def _solve(c, rig=None, secondary=True):
    r = rig or RIG
    n = c.n + 1; reps = 3 if c.loop else 1
    t = c.t
    out = {}
    if c.loop:                             # solve three cycles, keep the middle one
        N = c.n * 3 + 1
        tt = np.arange(N) - c.n
    else:
        N, tt = n, t

    def samp(keys, world=False):
        if not keys:
            return None
        if c.loop:
            per = c.rx[-1] if world else 0
            K = []
            base = [k for k in keys if k[0] < c.n - 1e-6]
            for q in range(-2, 4):
                for k in base:
                    v = np.array(k[1], float)
                    if world:
                        v[0] += per * q
                    K.append((k[0] + q * c.n, v, k[2] if len(k) > 2 else ''))
            return curve(K, tt)
        return curve(keys, tt)

    if c.loop:
        rx_, ry_ = np.concatenate([c.rx[:-1] - c.rx[-1], c.rx[:-1], c.rx + c.rx[-1]]), np.concatenate([c.ry[:-1]] * 2 + [c.ry])
    else:
        rx_, ry_ = c.rx, c.ry
    Rt = np.stack([rx_, rx_ * 0, ry_], -1)
    rootat = lambda f: np.array([c.R(f), 0, c.H(f)])

    ch = {}
    for k, keys in c.ch.items():
        keys = keys or [(0, STANCE[k], '')]
        if k in ('hL', 'hR'):
            continue
        if k == 'hip':
            keys = [(f, tuple(np.array(v) + rootat(f)), m) for f, v, m in keys]
            ch[k] = samp(keys, True)
        else:
            ch[k] = samp(keys)
    for f, k, amp, hz, dec in c.add:
        reps_ = [0] if not c.loop else [-c.n, 0, c.n]
        for q in reps_:
            u = np.maximum(tt - f - q, 0)
            w = np.exp(-dec * u) * np.sin(2 * math.pi * hz / 60 * u) * (tt >= f + q)
            if not c.loop and c.has['end']:
                w = w * (1 - smooth((tt - c.n + 6) / 6))
            ch[k] = ch[k] + w[:, None] * amp[None]
    fade = np.ones(N)
    if not c.loop and c.has['end']:
        fade = 1 - smooth((tt - c.n + 7) / 7)
    if not secondary:
        fade = fade * 0

    G = np.repeat(r.R[None], N, 0); X = np.zeros((N, len(r.names), 3))
    I = r.i
    Dp, Dc, Dh = ypr(ch['pel']), ypr(ch['chest']), ypr(ch['head'])
    if np.abs(ch['lie']).max() > 0:        # turn about the body's own long axis (lying poses)
        Dp, Dc, Dh = (D @ rz(ch['lie'][:, k]) for k, D in enumerate((Dp, Dc, Dh)))
    short = min(0, sum(r.leg) / 0.7828 - 1) * 1.6 if HULL else 0            # stubby legs cannot sink as deep, whatever the clip
    if short < -.01 and not c.info.get('air') and not c.info.get('body'):
        ch['hip'][:, 2] -= np.clip(STANCE['hip'][2] - ch['hip'][:, 2], 0, .6) * short
    elif abs(HEAVY - 1) > .01 and not c.info.get('air') and not c.info.get('body') and c.name not in ('duck', 'duck_in', 'sweep') and c.name[:3] not in ('low', 'sig', 'thr') and 'block_low' not in c.name:
        dip = np.clip(STANCE['hip'][2] - ch['hip'][:, 2], 0, .3); ch['hip'][:, 2] -= dip * np.clip((HEAVY - 1) * .45, -.12, .16)
    hip = ch['hip'] + np.array([0, 0, r.hipz]) + (0 if c.nudge_hip is None else c.nudge_hip) + (0 if c.fit is None else c.fit if len(c.fit) == len(ch['hip']) else np.concatenate([np.tile(c.fit[:-1], (len(ch['hip']) // c.n, 1)), c.fit[-1:]]))

    # -- feet
    foot = {}
    for s in 'LR':
        F = samp(c.foot[s], True).copy()
        if c.nudge_limb is not None and c.contacts[0]['effector'] in ('sole' + s, 'instep' + s):
            F[:, :3] += c.nudge_limb
        if BODY in BELLY and c.name.startswith('walk'):      # wide boots: he never walks on a line
            q = 1 if s == 'L' else -1; F[:, 1] += q * softfloor(F[:, 1] * q, BELLY[BODY]['step'], .03)
        yaw, pit, rol = F[:, 3], F[:, 4], F[:, 5]
        D = rz(yaw) @ ry(pit) @ rx(rol)
        kf = np.clip(ch['kf' + s][:, 0], 0, 1)
        if c.leg[s]:
            sg = 1 if s == 'L' else -1
            q = samp(c.leg[s]); hj = hip + mv(Dp, r.h[I['thigh_' + s]] - r.h[I['hips']])
            D2 = Dp @ ry(q[:, 3]); an = hj + mv(Dp, q[:, :3] * np.array([1, sg, 1]))
            D = mix(D, D2, kf)
            F[:, :3] += (an + mv(D2, r.ball * np.array([1, sg, 1])) - F[:, :3]) * kf[:, None]
            pit = pit * (1 - kf)
        flat = np.where(pit > 0, smooth(1 - (F[:, 2] - SOLE) / .05), 0.0)
        if c.info.get('air'):
            flat = flat * 0
        Dt = mix(D, rz(yaw), flat)
        sg = 1 if s == 'L' else -1
        low = np.full(N, 9.0)
        a_, b_ = (WIDE[0], -WIDE[1]) if s == 'L' else (WIDE[1], -WIDE[0])
        for q, m in (((-HEEL, a_, -SOLE), D), ((-HEEL, b_, -SOLE), D), ((0, a_, -SOLE), D), ((0, b_, -SOLE), D), ((TOES, a_, -SOLE), Dt), ((TOES, b_, -SOLE), Dt)):
            low = np.minimum(low, (F[:, 2:3] + mv(m, np.array(q))[:, 2:])[:, 0])
        if not c.info.get('air'):
            F[:, 2] += np.maximum(0, -low)
        # a foot that travels clears the floor: no scuffing just before landing or after lift-off
        if not c.info.get('air') and c.name[:7] != 'no_legs':
            v = np.linalg.norm(np.diff(F[:, :2], axis=0), axis=1); free = np.ones(N)
            for q, i, j in c.info.get('skid', []):
                if q == s:
                    free *= np.where((tt > i - .5) & (tt < j + .5), 0, 1)
            go = np.minimum(np.concatenate([[0], v]), np.concatenate([v, [0]])) * free
            F[:, 2] += np.maximum(0, .014 * smooth((go - .002) / .010) - np.maximum(low, 0)) * (go > .002)
        b = r.ball * np.array([1, sg, 1])
        foot[s] = (F[:, :3], D, Dt, F[:, :3] - mv(D, b), yaw)

    # -- pelvis height: a planted leg must reach
    L1, L2 = r.leg; Lm = (L1 + L2) * .9965
    # short legs: a stride longer than the leg pulls the pelvis along instead of dragging the boot
    if not c.info.get('air'):
        for _ in range(6):
            pull = np.zeros((N, 2))
            for s in 'LR':
                d = (hip + mv(Dp, r.h[I['thigh_' + s]] - r.h[I['hips']]) - foot[s][3])[:, :2]; w = np.linalg.norm(d, axis=1)
                on = (foot[s][0][:, 2] < SOLE + .012) & (ch['kf' + s][:, 0] < .1)
                pull -= d * (np.where(on, np.maximum(w - .90 * Lm, 0), 0) / np.maximum(w, 1e-6))[:, None]
            if np.abs(pull).max() < 1e-4:
                break
            hip[:, :2] += np.stack([np.convolve(np.pad(pull[:, k], 3, 'edge'), [.04, .12, .21, .26, .21, .12, .04], 'same')[3:-3] for k in (0, 1)], -1) * 1.3
    for _ in range(3):
        need = np.zeros(N)
        for s in 'LR':
            hj = hip + mv(Dp, r.h[I['thigh_' + s]] - r.h[I['hips']])
            d = hj - foot[s][3]
            grounded = foot[s][0][:, 2] < .10
            h2 = Lm ** 2 - d[:, 0] ** 2 - d[:, 1] ** 2
            if c.info.get('air'):
                continue
            need = np.maximum(need, np.where(grounded & (h2 > 0) & (ch['kf' + s][:, 0] < .1), d[:, 2] - np.sqrt(np.maximum(h2, 0)), 0))
        if need.max() < 1e-4:
            break
        k = np.maximum(need, 0)
        w = np.array([.06, .24, .40, .24, .06]) if need.max() > .002 else np.array([1.0])
        q = np.convolve(np.pad(k, 2, 'edge'), w, 'same')[2:-2] if len(w) > 1 else k
        hip[:, 2] -= np.maximum(q, k)
    out['drop'] = float(need.max())
    # nor may it sink so low that the armour of thigh and shin would have to pass through each other: the boot would be pushed into the floor
    if not c.info.get('air') and not c.info.get('body') and c.name[:7] != 'no_legs':
        fold = abs(L1 - L2) + .185
        for _ in range(2):
            need = np.zeros(N)
            for s in 'LR':
                d = hip + mv(Dp, r.h[I['thigh_' + s]] - r.h[I['hips']]) - foot[s][3]; h2 = fold ** 2 - d[:, 0] ** 2 - d[:, 1] ** 2
                need = np.maximum(need, np.where((h2 > 0) & (foot[s][0][:, 2] < .35) & (ch['kf' + s][:, 0] < .1), np.sqrt(np.maximum(h2, 0)) - d[:, 2], 0))
            if need.max() < 1e-4:
                break
            hip[:, 2] += np.maximum(np.convolve(np.pad(need, 2, 'edge'), [.06, .24, .40, .24, .06], 'same')[2:-2], need)

    def setb(b, m):
        G[:, I[b]] = m

    def pos(b):
        i = I[b]; q = r.parent[i]
        X[:, i] = (X[:, q] + mv(G[:, q], r.off[i])) if q >= 0 else r.off[i]
        return X[:, i]

    X[:, I['root']] = Rt; setb('root', np.repeat(r.R[I['root']][None], N, 0))
    X[:, I['hips']] = hip; setb('hips', Dp @ r.R[I['hips']])
    rel = T(Dp) @ Dc
    acc = lambda p: np.concatenate([np.zeros((1, 3)), np.diff(p, 2, axis=0), np.zeros((1, 3))]) if len(p) > 2 else p * 0
    for b, w in (('spine_01', .28), ('spine_02', .62), ('spine_03', 1.0)):
        pos(b); setb(b, Dp @ part(rel, w) @ r.R[I[b]])
    pos('neck')
    # -- spring pass: head and armour are masses on the chest
    ca = acc(X[:, I['neck']]); la = mv(T(Dc), ca)
    wv = np.concatenate([np.zeros((1, 3)), unwrap(ch['chest'][1:] - ch['chest'][:-1])]); wa = np.concatenate([np.diff(wv, axis=0), np.zeros((1, 3))])
    g = c.gain
    hs = spring(np.stack([-la[:, 1] * 20 - wa[:, 0] * .25, -la[:, 0] * 130 - wa[:, 1] * .25, la[:, 1] * 110], -1), 4.6, .42) * fade[:, None] * g.get('head', 1)
    hs = 14 * np.tanh(hs / 14)
    Dh = Dh @ ypr(hs)
    setb('neck', mix(Dc, Dh, .45) @ r.R[I['neck']])
    pos('head'); setb('head', Dh @ r.R[I['head']])
    pos('jaw')
    js = spring((-la[:, 2:3] * 60 - la[:, :1] * 40), 9, .3) * fade[:, None]
    setb('jaw', Dh @ ry(np.clip(ch['jaw'][:, 0] + np.clip(js[:, 0], -1, 5), 0, 30)) @ r.R[I['jaw']])

    centre = r.h[I['upperarm_L']] * np.array([1, 0, 1]) - r.h[I['spine_03']]
    C0 = X[:, I['spine_03']] + mv(Dc, centre)
    info = {}
    for s in 'LR':
        sg = 1 if s == 'L' else -1
        # wrist path: keyed relative to the root, stored in chest space, so guards ride on the chest
        keys = []
        for f, v, m in c.ch['h' + s]:
            k = int(round(f)) + (c.n if c.loop else 0); k = min(k, N - 1)
            if len(v) == 4:                 # (x, y, z, 1): already chest space, y outwards
                q = np.array([v[0], v[1] * sg, v[2]])
            else:
                q = Dc[k].T @ np.array(v)
            keys.append((f, tuple(q), m))
        hc = samp(keys)
        W = C0 + mv(Dc, hc)
        pw = ch['k' + s][:, 0]
        loose = np.clip(ch['loose'][:, 0], 0, 1)
        lag = follow(W, 8.5, .62) - W
        lag = lag * (fade * loose * (1 - np.clip(pw * 1.5, 0, 1)) * g.get('arms', 1))[:, None]
        m_ = np.linalg.norm(lag, axis=1, keepdims=True); lag = lag * (.11 * np.tanh(m_ / .11) / np.maximum(m_, 1e-6))
        W = W + lag
        pole = mv(Dc, unit(ch['e' + s]) * np.array([1, sg, 1]))
        un = ch['u' + s]
        # clavicle: keyed shrug + automatic reach + spring
        Dcl = Dc @ rz(-un[:, 0] * sg) @ rx(un[:, 1] * sg)
        for it in range(90):
            if it >= 22 and (not c.w[s] or np.linalg.norm((end + unit(Rh[:, :, 1]) * FISTS[s] * c.info.get('hold', 1.0) - tw)[pw > .999], axis=1).max(initial=0) < 1e-3):
                break
            setb('clavicle_' + s, Dcl @ r.R[I['clavicle_' + s]])
            pos('clavicle_' + s); sh = pos('upperarm_' + s)
            # pinned effector: the knuckles sit on the contact point
            if c.w[s]:
                tw = samp(c.w[s], True)
                if c.nudge_limb is not None and c.contacts[0]['effector'] == 'fist' + s:
                    tw = tw + c.nudge_limb
                hd = info.get('hd' + s)
                if hd is None:
                    hd = unit(tw - sh)
                Wt = W + (tw - hd * FISTS[s] * c.info.get('hold', 1.0) - W) * pw[:, None]
            else:
                Wt = W
            if not c.info.get('air'):      # hands never below the floor
                Wt = Wt + np.stack([Wt[:, 0] * 0, Wt[:, 0] * 0, softfloor(Wt[:, 2], PALM)], -1)
            Wt = sh + mv(Dc, unfold(mv(T(Dc), Wt - sh), (.35, .75 * sg, -.55), FOLD, .03))
            if BODY in BELLY:              # a round boiler: gloves and forearms go around it
                S3 = X[:, I['spine_03']]; q_ = mv(T(Dc), Wt - S3)
                if c.name.startswith('block'):      # two buckets side by side, never one through the other
                    gap = .255 if s == 'L' else .275; q_[:, 1] += sg * softfloor(q_[:, 1] * sg, gap, .06) * (1 - pw)
                q_[:, 1] += sg * softfloor(q_[:, 1] * sg, .15 + .17 * smooth((.20 - q_[:, 2]) / .22) + (.09 if s == 'R' else .03) * smooth((.02 - q_[:, 2]) / .12), .05) * (1 - smooth((q_[:, 0] - .56) / .14)) * (1 - pw * (1 - smooth((np.abs(tt - c.contacts[0]['frame']) - 1) / 2.5) if c.contacts else pw * (.35 if c.name.startswith('throw_lift') else 1)))      # short arms do not reach across it
                Wt = S3 + mv(Dc, off_belly(q_, BELLY[BODY]['wrist'][s]))      # a blow lands outside anyway, only its way there bends
            d = Wt - sh; L = np.linalg.norm(d, axis=1)
            u = d / L[:, None]
            if it == 0:
                e = smooth((L / sum(r.arm) - .80) / .25)
                loc = mv(T(Dc), u)
                fwd = np.clip(loc[:, 0], -.6, 1) * 22 * e; up = np.clip(loc[:, 2] + .15, -.2, 1) * 24 * smooth((L / sum(r.arm) - .5) / .4)
                cs = spring(np.stack([-la[:, 0] * 60, -la[:, 2] * 90], -1), 6, .35) * fade[:, None] * g.get('clav', 1)
                cs = 5 * np.tanh(cs / 5)
                Dcl = Dc @ rz(-(un[:, 0] + fwd + cs[:, 0]) * sg) @ rx((un[:, 1] + up + cs[:, 1]) * sg)
                continue
            miss = np.maximum(0, L - sum(r.arm) * .9985)
            l1, l2 = r.arm; Lc = np.clip(L, abs(l1 - l2) + .06, (l1 + l2) * .9985)
            pp = perp(pole, u); side = unit(pp); sw = np.clip(np.linalg.norm(pp, axis=1) / .55, 0, 1) ** 2
            cc = np.clip((l1 * l1 + Lc * Lc - l2 * l2) / (2 * l1 * Lc), -1, 1)[:, None]
            if not c.info.get('air'):      # nor elbows: swivel the arm just clear of it
                side = clear(sh, u, side, cc, l1, ELBOW + .01)
                sw = np.where(sh[:, 2] < .45, np.maximum(sw, .3), sw)
            if BODY in BELLY:
                side = around(sh, u, side, cc, l1, l2, sh + u * Lc[:, None], (X[:, I['spine_03']], Dc), s); sw = np.maximum(sw, .5)
            side = steady(u, side, sw, pin=not c.loop)
            if BODY in BELLY and not c.loop:              # the calmed path once more past the boiler
                side = around(sh, u, side, cc, l1, l2, sh + u * Lc[:, None], (X[:, I['spine_03']], Dc), s)
            if not c.info.get('air'):
                side = clear(sh, u, side, cc, l1, ELBOW)
            mid = sh + (u * cc + side * np.sqrt(1 - cc * cc)) * l1; end = sh + u * Lc[:, None]
            ax_ = -np.cross(u, side); setb('upperarm_' + s, hinge(mid - sh, ax_)); X[:, I['forearm_' + s]] = mid
            Gf = hinge(end - mid, ax_); setb('forearm_' + s, Gf); X[:, I['hand_' + s]] = end
            # hand: forearm frame, twisted (positive = pronate) and bent
            tw_ = ch['t' + s][:, 0]; bn = ch['b' + s]
            Rh = Gf @ ry(tw_ * -sg) @ rx(bn[:, 0]) @ rz(bn[:, 1] * sg)
            setb('hand_' + s, Rh)
            info['hd' + s] = Rh[:, :, 1] if 'hd' + s not in info else unit(info['hd' + s] * (.65 if it < 22 else .88) + Rh[:, :, 1] * (.35 if it < 22 else .12))
        info['miss' + s] = miss; info['ext' + s] = L / sum(r.arm)
        info['knuckle' + s] = end + Rh[:, :, 1] * FISTS[s] * c.info.get('hold', 1.0)      # hold: a gripping glove meets the body with its middle, not with the knuckles
        # shoulder armour: rides 30 % of the upper arm, then swings on its dampers
        Du = G[:, I['upperarm_' + s]] @ r.R[I['upperarm_' + s]].T
        pos('pauldron_' + s)
        pa = mv(T(Dc), acc(sh))
        ps = spring(np.stack([pa[:, 2] * 260 * sg + pa[:, 1] * 60, -pa[:, 0] * 200], -1), 6.5, .20) * fade[:, None] * g.get('pauldron', 1)
        ps = 9 * np.tanh(ps / 9)
        Dpa = (swing(r, s, Dcl, mid - sh, FOLLOW) if HULL else mix(Dcl, Du, .30)) @ ry(ps[:, 1]) @ rx(ps[:, 0])
        setb('pauldron_' + s, Dpa @ r.R[I['pauldron_' + s]])
        # fingers
        grip = ch['g' + s][:, 0]
        for k_, f in enumerate(FINGERS):
            gr = grip * (1 - samp([(q[0], (q[1],)) for q in c.point[s]])[:, 0]) if f == 'index' and s in c.point else grip
            for j, a in ((1, 80), (2, 100), (3, 66)):
                b = f'{f}_{j:02d}_{s}'; i = I[b]; q = r.parent[i]
                G[:, i] = G[:, q] @ r.rel[i] @ rz(-sg * a * gr * (1 + .04 * k_))
        for j, d_, pad in ((1, (.30, .72, .62), (-.7, .5, -.2)), (2, (-.62, .52, .58), (-.5, -.8, .1)), (3, (-.97, .02, .25), (-.1, -1, 0))):
            b = I[f'thumb_{j:02d}_{s}']; h_ = I['hand_' + s]
            ax = lambda v: Rh[:, :, 2] * v[0] + Rh[:, :, 0] * v[1] * sg + Rh[:, :, 1] * v[2]
            r0 = r.R[h_].T @ r.R[b]
            d0, p0 = mv(Rh, r0[:, 1]), mv(Rh, r0[:, 2]); k__ = np.clip(grip, 0, 1)[:, None]
            G[:, b] = basis(d0 + (unit(ax(d_)) - d0) * k__, p0 + (unit(ax(pad)) - p0) * k__)

    for s in 'LR':
        sg = 1 if s == 'L' else -1
        hj = pos('thigh_' + s); B, D, Dt, ank, yaw = foot[s]
        if not c.name.startswith(('no_legs', 'sweep')):
            d = ank - hj; k = smooth((ank[:, 2] - .16) / .12)[:, None]; e = mv(Dp, unfold(mv(T(Dp), d), (.35, .35 * sg, -.87), .27)) - d
            ank = ank + e * k; foot[s] = (foot[s][0] + e * k, D, Dt, ank, yaw)
        d = ank - hj; L = np.linalg.norm(d, axis=1); u = d / np.maximum(L, 1e-6)[:, None]
        info['lext' + s] = L / (L1 + L2)
        info['lmiss' + s] = np.maximum(0, L - (L1 + L2) * .9995)
        Lc = np.clip(L, abs(L1 - L2) + .18, (L1 + L2) * .9995)
        # knees point between the hip's and the foot's direction
        if c.kpole[s]:
            pole = mv(Dp, unit(samp([(f, v, m) for f, v, m in c.kpole[s]])) * np.array([1, sg, 1]))
        a = foot_dir(D); b = mv(Dp, np.array([1, STYLE.get('bow', .22) * sg, 0])); usual = unit(a * .55 + b * .45) + np.array([0, 0, .25])
        if not c.kpole[s]:
            pole = usual
        elif not c.loop:                       # own knee direction only inside the clip
            k = np.maximum((1 - smooth(tt / 5)) * c.has['start'], (1 - smooth((c.n - tt) / 5)) * c.has['end'])[:, None]
            pole = pole + (usual - pole) * k
        pp = perp(pole, u); sw = np.clip(np.linalg.norm(pp, axis=1) / .5, 0, 1) ** 2
        side = unit(pp)
        nn = ch['n' + s][:, 0] * sg
        side = mv(rot(u, nn), side)
        cc = np.clip((L1 * L1 + Lc * Lc - L2 * L2) / (2 * L1 * Lc), -1, 1)[:, None]
        if not c.info.get('air') and c.name[:7] != 'no_legs':      # knees stay above the floor
            side = clear(hj, u, side, cc, L1, KNEE + .01)
        side = steady(u, side, sw, pin=not c.loop)
        if not c.info.get('air') and c.name[:7] != 'no_legs':
            side = clear(hj, u, side, cc, L1, KNEE)
        mid = hj + (u * cc + side * np.sqrt(1 - cc * cc)) * L1; end = hj + u * Lc[:, None]
        ax_ = np.cross(u, side); setb('thigh_' + s, hinge(mid - hj, ax_)); X[:, I['shin_' + s]] = mid
        setb('shin_' + s, hinge(end - mid, ax_)); X[:, I['foot_' + s]] = end
        setb('foot_' + s, D @ r.R[I['foot_' + s]]); pos('toe_' + s); setb('toe_' + s, Dt @ r.R[I['toe_' + s]])
    for b in r.order:                      # everything not placed yet
        nm = r.names[b]; q = r.parent[b]
        if nm.startswith('act_') or '_twist_' in nm or nm.startswith('kneecap'):
            G[:, b] = G[:, q] @ r.rel[b]
        if q >= 0 and nm != 'hips':
            X[:, b] = X[:, q] + mv(G[:, q], r.off[b])
    sl = slice(c.n, 2 * c.n + 1) if c.loop else slice(None)
    shift = np.zeros(3)
    G, X = G[sl], X[sl] - shift
    out.update(G=G, X=X, root=Rt[sl], foot={s: [q[sl] for q in foot[s]] for s in 'LR'},
               info={k: v[sl] for k, v in info.items()}, ch={k: v[sl] for k, v in ch.items()})
    Q = np.zeros((len(G), len(r.names), 4)); Q[..., 0] = 1
    for b in range(len(r.names)):
        q = r.parent[b]
        Q[:, b] = m2q(r.rel[b].T @ T(G[:, q]) @ G[:, b]) if q >= 0 else m2q(r.R[b].T @ G[:, b])
        for k in range(1, len(Q)):
            if np.dot(Q[k, b], Q[k - 1, b]) < 0:
                Q[k, b] *= -1
    out['Q'] = Q
    out['hips'] = X[:, I['hips']] - Rt[sl]            # root-relative hips position
    return out


def join(a, b, cut):
    """Frames 0..cut-1 of a, then b from its frame 0. For clips whose face flips."""
    o = dict(a)
    for k in ('G', 'X', 'root', 'Q', 'hips'):
        o[k] = np.concatenate([a[k][:cut], b[k]])
    for k in ('info', 'ch'):
        o[k] = {q: np.concatenate([a[k][q][:cut], b[k][q]]) for q in a[k] if q in b[k]}
    o['foot'] = {s: [np.concatenate([p[:cut], q]) for p, q in zip(a['foot'][s], b['foot'][s])] for s in 'LR'}
    o['drop'] = max(a['drop'], b['drop'])
    return o


def driven(r, G, X):
    """The bones the runtime computes, for previews: twists and kneecaps take half, rods point at each other. G, X (N, bones, ..)."""
    G, X = G.copy(), X.copy(); I = r.i
    for n, i in I.items():
        if '_twist_' in n:
            c = I[{'upperarm': 'forearm', 'forearm': 'hand', 'thigh': 'shin', 'shin': 'foot'}[n.split('_')[0]] + '_' + n[-1]]; p = r.parent[i]
            q = m2q(T(r.rel[c]) @ T(G[:, p]) @ G[:, c]); a = 2 * np.arctan2(q[:, 2], q[:, 0]); a = (a + math.pi) % (2 * math.pi) - math.pi
            G[:, i] = G[:, p] @ r.rel[i] @ ry(np.degrees(a) / 2)
        elif n.startswith('kneecap'):
            c = I['shin_' + n[-1]]; p = r.parent[i]; G[:, i] = G[:, p] @ r.rel[i] @ part(T(r.rel[c]) @ T(G[:, p]) @ G[:, c], .5)
    for n, i in I.items():
        if n.startswith('act_') and n.endswith('_a'):
            k = I[n[:-1] + 'b']; d = unit(X[:, k] - X[:, i])
            for j, to in ((i, d), (k, -d)):
                W = G[:, r.parent[j]] @ r.rel[j]; y = W[:, :, 1]; x = np.cross(y, to); sn = np.linalg.norm(x, axis=1); a = np.degrees(np.arctan2(sn, np.sum(y * to, 1)))
                G[:, j] = rot(np.where(sn[:, None] > 1e-6, unit(x), np.array([1., 0, 0])), a) @ W
    return G, X


def swing(r, s, base, now, w):
    """Shoulder shell: follows share w of the arm's swing (not its twist), as pose.pauldrons does."""
    d0 = unit(r.h[r.i['forearm_' + s]] - r.h[r.i['upperarm_' + s]]); d = unit(mv(T(base), now)); d0 = np.repeat(d0[None], len(d), 0)
    x = np.cross(d0, d); sn = np.linalg.norm(x, axis=1); a = np.degrees(np.arctan2(sn, np.sum(d0 * d, 1)))
    return base @ rot(np.where(sn[:, None] > 1e-6, unit(x), np.array([1., 0, 0])), a * w)


def foot_dir(D):
    d = D[:, :, 0].copy()
    d[:, 2] = np.where(d[:, 2] > .3, d[:, 2], 0) * .5
    return unit(d)


def softfloor(z, lim, k=.03):
    """How far to lift a height z so that it stays above lim, blended over k."""
    u = (lim - z) / k
    return np.where(u > 1, lim - z, np.where(u > -1, k * (u + 1) ** 2 / 4, 0))


def unfold(d, pref, lim, k=.05):
    """A joint cannot fold completely. Where the end passes closer than lim to the
    root, it is led around it: pushed at right angles to its own path, on the side it
    already is, or towards pref when it would go straight through. d is given in the
    parent's space (N, 3)."""
    L = np.linalg.norm(d, axis=1); on = L < lim + k; o = d.copy(); a = 0
    while a < len(d):
        if not on[a]:
            a += 1; continue
        b = a
        while b < len(d) and on[b]:
            b += 1
        q = d[max(a - 1, 0):min(b + 1, len(d))]; v = q[-1] - q[0]; vl = np.linalg.norm(v)
        m = q[np.argmin(np.linalg.norm(q, axis=1))]
        f = unit(np.array(pref, float))
        if vl > .10:
            v = v / vl; m = m - v * (m @ v); f = unit(f - v * (f @ v))
        w = smooth((np.linalg.norm(m) - .03) / .07) if vl > .10 else 1.0
        f = unit(f * (1 - w) + unit(m) * w)
        x = d[a:b]; l = L[a:b]; want = l + softfloor(l, lim, k); p = x @ f
        o[a:b] = x + f * (-p + np.sqrt(np.maximum(p * p + want ** 2 - l ** 2, 0)))[:, None]
        a = b
    return o


def clear(a, u, side, cc, l1, lim):
    """Swivel a two-bone chain about its axis until the middle joint is above lim.
    While it is in contact it keeps the side it left on."""
    w = np.cross(u, side); m0 = (a + u * cc * l1)[:, 2]; ra = l1 * np.sqrt(np.maximum(1 - cc[:, 0] ** 2, 0))
    A = ra * np.hypot(side[:, 2], w[:, 2]) + 1e-9; ph = np.arctan2(w[:, 2], side[:, 2])
    low = m0 + ra * side[:, 2]; want = low + softfloor(low, lim); on = want > low + 1e-6
    sg = np.sign(ph + 1e-12); k = 0
    while k < len(on):                     # one direction per contact
        if on[k]:
            e = k
            while e < len(on) and on[e]:
                e += 1
            sg[k:e] = np.sign(np.sum(np.sin(ph[k:e])) + 1e-9); k = e
        else:
            k += 1
    be = np.arccos(np.clip((want - m0) / A, -1, 1)); th = np.where(on, wrap(ph - sg * be), 0)
    return side * np.cos(th)[:, None] + w * np.sin(th)[:, None]


def wrap(a):
    return (a + np.pi) % (2 * np.pi) - np.pi


def steady(u, side, weight, stiff=7.0, tie=.35, pin=True):
    """Remove swivel pops. The bend direction is measured against a frame that is
    carried along the limb without twist; where the pole is nearly parallel to the
    limb the wish has no weight and the swivel is interpolated smoothly."""
    n = len(u)
    if n < 4:
        return side
    r = np.zeros_like(u); r[0] = side[0]
    for k in range(1, n):
        a, b = u[k - 1], u[k]; v = np.cross(a, b); c = float(a @ b); q = r[k - 1]
        q = q * c + np.cross(v, q) + v * (v @ q) / (1 + c + 1e-6)
        q = q - b * (q @ b); r[k] = q / max(np.linalg.norm(q), 1e-9)
    w_ = np.cross(u, r); td = np.arctan2(np.sum(side * w_, 1), np.sum(side * r, 1)); w = np.clip(weight, 1e-3, None).copy()
    if pin:
        w[0] = w[-1] = 60
    last = td[0]
    for k in range(1, n):
        td[k] = last + wrap(td[k] - last)
        if w[k] > .15:
            last = td[k]
    D1 = np.diff(np.eye(n), axis=0); D2 = np.diff(D1, axis=0)
    th = np.linalg.solve(np.diag(w) + tie * D1.T @ D1 + stiff * D2.T @ D2, w * td)
    return r * np.cos(th)[:, None] + w_ * np.sin(th)[:, None]


# ---------------------------------------------------------------- a round body
# BELLY[body]: height above spine_03 -> half depth, half width, forward offset of the trunk, and the radii of the arm
BELLY = dict(brass=dict(z=(-.17, -.145, -.105, -.035, .05, .135, .225, .315, .39, .46, .53), rx=(.10, .18, .248, .302, .332, .336, .312, .278, .245, .205, .15), ry=(.10, .18, .254, .310, .340, .342, .322, .290, .256, .21, .15),
                        x=(.026, .03, .036, .044, .05, .048, .036, .019, .005, -.004, -.008), wrist=dict(L=.156, R=.182), fore=dict(L=(.090, .124, .150), R=(.105, .140, .176)), upper=.092, step=.170))


def _belly(p):
    b = BELLY[BODY]; f = lambda k: np.interp(p[..., 2], b['z'], b[k]); out = np.where(p[..., 2] < b['z'][0], b['z'][0] - p[..., 2], np.where(p[..., 2] > b['z'][-1], p[..., 2] - b['z'][-1], 0))
    return f('rx'), f('ry'), f('x'), out


def off_belly(p, m, k=.05):
    """Chest-space points at least m away from the trunk: pushed out level, blended over k."""
    rx_, ry_, x0, out = _belly(p); m = np.sqrt(np.maximum(m * m - out * out, 0)); d = np.stack([(p[..., 0] - x0) / (rx_ + m), p[..., 1] / (ry_ + m)], -1); l = np.linalg.norm(d, axis=-1)
    e = softfloor(l, 1.0, k) * (m > 0); q = p.copy(); w = 1 + e / np.maximum(l, .05)
    q[..., 0] = x0 + (p[..., 0] - x0) * w; q[..., 1] = p[..., 1] * w
    return q


def around(sh, u, side, cc, l1, l2, o, C, q):
    """Swivel the arm about shoulder-wrist to the side on which upper arm, elbow, forearm and, on the right, the steam
    cylinder beside it clear the trunk. The path over the whole clip is chosen at once: clear first, then calm."""
    b = BELLY[BODY]; A = np.radians(np.arange(-160, 161, 5.0)); w = np.cross(u, side); s2 = np.sqrt(np.maximum(1 - cc * cc, 0))
    v = side[:, None] * np.cos(A)[None, :, None] + w[:, None] * np.sin(A)[None, :, None]; mid = sh[:, None] + ((u * cc)[:, None] + v * s2[:, None]) * l1
    e = np.broadcast_to(o[:, None], mid.shape); pen = np.zeros(mid.shape[:2]); out_ = np.cross(u[:, None], v) * (-1 if q == 'L' else 1)          # away from the body along the elbow pin
    S_ = [(sh[:, None], mid, t, b['upper'], 0) for t in (.55, .8, 1.0)] + [(mid, e, t, float(np.interp(t, (0, .5, 1), b['fore'][q])), 0) for t in (0, .25, .5, .75, .95)] + [(mid, e, t, .070, .150) for t in ((.10, .28, .46, .64) if q == 'R' else ())]
    for a, bb, t, m, off in S_:
        p = np.einsum('nji,nkj->nki', C[1], a + (bb - a) * t + out_ * off - C[0][:, None]); rx_, ry_, x0, out = _belly(p); m = np.sqrt(np.maximum(m * m - out * out, 0))
        r = np.hypot((p[..., 0] - x0) / (rx_ + m), p[..., 1] / (ry_ + m)); pen = np.maximum(pen, np.maximum(0, 1 - r) * .4 * (m > 0))
    cost = pen * 90 + np.maximum(pen - .008, 0) * 420 + np.abs(A)[None] * .45; n, K = cost.shape
    J = np.abs(A[:, None] - A[None]); move = 1.1 * J + 3.0 * np.maximum(J - math.radians(16), 0) ** 2 * 6; best = cost[0].copy(); back = np.zeros((n, K), int)
    for f in range(1, n):
        t = best[:, None] + move; back[f] = t.argmin(0); best = t.min(0) + cost[f]
    k = np.zeros(n, int); k[-1] = best.argmin()
    for f in range(n - 1, 0, -1):
        k[f - 1] = back[f, k[f]]
    th = A[k]
    if n > 6:
        th = np.convolve(np.pad(th, 2, 'edge'), [.10, .22, .36, .22, .10], 'same')[2:-2]
    return side * np.cos(th)[:, None] + w * np.sin(th)[:, None]


def unwrap(d):
    return (d + 180) % 360 - 180


def fk(rig, Q, hips):
    """World rotations and positions (root space) from local quaternions. The driven
    bones are computed exactly as the contract describes for the runtime."""
    r = rig; N = len(Q); n = len(r.names); G = np.zeros((N, n, 3, 3)); X = np.zeros((N, n, 3)); q = Q.copy()
    for b, nm in enumerate(r.names):
        if '_twist_' in nm:
            stem, s = nm.split('_twist_')
            ch = r.i[{'upperarm': 'forearm', 'forearm': 'hand', 'thigh': 'shin', 'shin': 'foot'}[stem] + '_' + s]
            a = np.arctan2(Q[:, ch, 2], Q[:, ch, 0]); a = (a + np.pi / 2) % np.pi - np.pi / 2
            q[:, b] = 0; q[:, b, 0] = np.cos(a / 2); q[:, b, 2] = np.sin(a / 2)
        elif nm.startswith('kneecap'):
            q[:, b] = m2q(part(q2m(Q[:, r.i['shin' + nm[-2:]]]), .5))
        elif nm.startswith('act_'):
            q[:, b] = (1, 0, 0, 0)
    for b in r.order:
        p = r.parent[b]
        if p < 0:
            G[:, b] = r.R[b] @ q2m(q[:, b]); X[:, b] = r.h[b]
        else:
            G[:, b] = G[:, p] @ r.rel[b] @ q2m(q[:, b])
            X[:, b] = X[:, p] + mv(G[:, p], r.off[b]) if r.names[b] != 'hips' else hips
    for b, nm in enumerate(r.names):
        if nm.startswith('act_'):
            o = r.i[nm[:-1] + {'a': 'b', 'b': 'a'}[nm[-1]]]
            G[:, b] = basis(X[:, o] - X[:, b], G[:, b][:, :, 2])
    return G, X
