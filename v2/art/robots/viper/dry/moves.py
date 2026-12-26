"""VIPER's own layer on the shared clips: hood, injector fangs, jaw, tail and open claws.

    python moves.py SOLVED.glb OUT.glb        (dry/README line in ../README.md: needs numpy and mathutils)

SOLVED.glb comes from anim/export_clips.py on VIPER's own skeleton. The solver knows only the 86 shared
bones; this adds the x_ bones as joints and keys them. The engine's springs move the tail on top.
"""
import json
import math
import os
import struct
import sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dry as D
import pose as PO
from mathutils import Matrix, Quaternion, Vector

FING = ('index', 'middle', 'ring', 'pinky', 'thumb')
st = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def read(p):
    b = open(p, 'rb').read()
    n = struct.unpack('<I', b[12:16])[0]
    return json.loads(b[20:20 + n]), b[28 + n:]


def acc(j, b, i):
    a = j['accessors'][i]
    v = j['bufferViews'][a['bufferView']]
    k = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}[a['type']]
    return np.frombuffer(b, '<f4', a['count'] * k, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, k)


def quat(q):
    return Quaternion((q[3], q[0], q[1], q[2]))


class Clips:
    """Clips of a GLB as pose basis values on the dry armature."""
    def __init__(self, path, arm):
        self.arm = arm
        self.j, self.b = read(path)
        N = self.j['nodes']
        self.rest = {n['name']: quat(n.get('rotation', (0, 0, 0, 1))) for n in N}
        self.anim = {a['name']: a for a in self.j['animations']}
        self.hip = [n for n in N if n['name'] == 'hips'][0]['translation']

    def get(self, name):
        a, out = self.anim[name], {}
        for c in a['channels']:
            s = a['samplers'][c['sampler']]
            n, v = self.j['nodes'][c['target']['node']]['name'], acc(self.j, self.b, s['output'])
            if c['target']['path'] == 'rotation':
                r = self.rest[n].inverted()
                out[n] = [r @ quat(q) for q in v]
            else:
                out['@hips'] = v
        return out

    def pose(self, c, f):
        """Shared bones of clip data c at frame f; driven bones by PO.solve and here."""
        P = self.arm.pose.bones
        for b in P:
            b.matrix_basis = Matrix.Identity(4)
        for n, q in c.items():
            if n != '@hips' and n in P:
                P[n].matrix_basis = q[f].to_matrix().to_4x4()
        h = c['@hips'][f] - np.array(self.hip)
        M = P['hips'].matrix_basis.copy()
        w = Vector((h[0], h[1], h[2]))                                                 # root space of the file
        root = self.arm.data.bones['root'].matrix_local.to_quaternion()
        d = root @ w                                                                   # stage
        M.translation = P['hips'].bone.matrix_local.to_3x3().inverted() @ d
        P['hips'].matrix_basis = M


driven = PO.solve


# ------------------------------------------------------------------ the layer
LOOPS = ('idle', 'walk_f', 'walk_b', 'duck', 'block', 'block_low', 'select', 'one_leg_L', 'one_leg_R', 'no_legs', 'win_a_hold', 'win_b_hold', 'one_leg_L_f', 'one_leg_L_b', 'one_leg_R_f', 'one_leg_R_b', 'no_legs_f', 'no_legs_b')


def track(m, keys):
    """Smooth curve through (frame, value)."""
    x, y = zip(*keys)
    t = np.arange(m, dtype=float)
    i = np.clip(np.searchsorted(x, t, side='right') - 1, 0, len(x) - 2)
    x, y = np.array(x, float), np.array(y, float)
    u = np.clip((t - x[i]) / (x[i + 1] - x[i]), 0, 1)
    u = u * u * (3 - 2 * u)
    return y[i] * (1 - u) + y[i + 1] * u


def layer(name, m, ex):
    """Per frame: hood opening of three ribs, flare, fang L and R, jaw degrees (None = as solved), claws."""
    t = np.arange(m)
    H, fl, fa, jaw, wave = np.ones((m, 3)), np.zeros(m), np.zeros((m, 2)), np.zeros(m), 1.0
    s, act = ex.get('kb_startup'), ex.get('kb_active')
    breath = lambda amp, cyc=1: amp * np.sin(2 * np.pi * (t / (m - 1))[:, None] * cyc - np.arange(3) * .8)
    if name == 'taunt':
        H = np.stack([track(m, [(0, .95), (8, .55), (18, .55), (26, 1.05), (m - 1, .95)])] * 3, 1)
        fl = track(m, [(0, 0), (20, 0), (27, .8), (44, .2), (m - 1, 0)])
        jaw = track(m, [(0, 3), (22, 3), (29, 16), (50, 10), (m - 1, 3)])
    elif name in LOOPS:
        o = dict(block=.62, block_low=.45, duck=.80, no_legs=.45, one_leg_L=.60, one_leg_R=.60, win_a_hold=.45, win_b_hold=1.0).get(name.rsplit('_', 1)[0] if name[-2:] in ('_f', '_b') and name[0] in 'on' else name, .95)
        H = o + breath(.045 if o < .9 else .05, 1 if m > 60 else 1)
        jaw = 3 + 1.5 * np.sin(2 * np.pi * t / (m - 1))
        if name == 'idle':                                            # it breathes with every circle; while she counts the ribs sink one after the other, when she asks they stand up
            H = .88 + .09 * np.sin(2 * np.pi * (t / 72)[:, None] - np.arange(3) * .9)
            H = H - .42 * np.stack([track(m, [(0, 0), (90 + d, 0), (118 + d, 1), (176 + d, 1), (196 + d, 0), (m - 1, 0)]) for d in (0, 5, 10)], 1)
            H = H + .12 * track(m, [(0, 0), (240, 0), (248, 1), (296, 1), (312, 0), (m - 1, 0)])[:, None]
            fl = track(m, [(0, 0), (240, 0), (250, .9), (296, .5), (314, 0), (m - 1, 0)])
            jaw = 3 + 1.2 * np.sin(2 * np.pi * t / 72) + 9 * track(m, [(0, 0), (242, 0), (250, 1), (286, .5), (304, 0), (m - 1, 0)])
    elif s:                                                           # shut for speed, open over the bite
        e, a = m - 1, s + act
        base = track(m, [(0, .95), (max(2, s * .7), .06), (s, .06), (s + 4, 1.0), (e, .95)])
        H = np.stack([np.interp(np.clip(t - d, 0, e), t, base) for d in (0, .5, 1.0)], 1)
        fl = track(m, [(0, 0), (s, 0), (s + 5, 1.0), (min(e, s + 14), .0)] + ([(e, 0)] if e > s + 14 else []))
        f = track(m, [(0, 0), (max(1, s - 1), 1), (a + 1, 1), (min(e, a + 9), 0)] + ([(e, 0)] if e > a + 9 else []))
        side = {'L': (1, 0), 'R': (0, 1)}.get(name[-1], (0, 1))
        if name.startswith(('jab', 'low', 'backfist', 'airjab', 'upper')):
            fa = f[:, None] * side
        elif name.startswith(('throw', 'headbutt')):
            fa = f[:, None] * (1, 1)
        jaw = track(m, [(0, 3), (s, 26 if name == 'headbutt' else 16), (min(e, s + 8), 6), (e, 3)] if e > s + 8 else [(0, 3), (s, 16), (e, 3)])
    elif name.startswith(('hit', 'guard', 'tripped')):
        o = track(m, [(0, .5), (3, .02), (m * .45, .05), (m - 1, .95)])
        H = np.stack([np.interp(np.clip(t - d, 0, m), t, o) for d in (0, 1, 2)], 1)
        jaw = track(m, [(0, 8), (4, 20), (m - 1, 5)])
    elif name.startswith(('block_hit', 'block_low_hit')):
        H[:] = track(m, [(0, .5), (2, .2), (m - 1, .6)])[:, None]
    elif name == 'block_perfect':
        H[:] = track(m, [(0, .6), (3, 1.0), (m - 1, .95)])[:, None]
        fl = track(m, [(0, 0), (4, 1.3), (m - 1, 0)])
    elif name.startswith('ko'):
        H[:] = track(m, [(0, .3), (5, .02), (m * .35, .10), (m * .6, .90), (m - 1, .97)])[:, None] + (.03 * np.sin(t * .9) * np.exp(-t / 25))[:, None]
        jaw = track(m, [(0, 12), (8, 22), (m - 1, 15)])                # without power the servos let go: the hood falls open and lies flat under her
        wave = 0
    elif name.startswith('thrown'):
        H[:] = track(m, [(0, .5), (5, .05), (m - 8, .05), (m - 1, .8)])[:, None]
        jaw = track(m, [(0, 8), (6, 20), (m - 1, 5)])
    elif name.startswith('throw_lift'):
        H[:] = track(m, [(0, .95), (8, .3), (24, .3), (30, 1), (m - 1, .95)])[:, None]
    elif name == 'intro':                                             # already there; the hood opens rib by rib
        H = np.stack([track(m, [(0, 0), (a, 0), (a + 13, 1.0), (m - 1, .95)]) for a in (12, 21, 30)], 1)
        fl = track(m, [(0, 0), (40, 0), (47, .9), (60, 0), (m - 1, 0)])
        jaw = track(m, [(0, 0), (40, 0), (47, 14), (m - 1, 3)])
    elif name == 'win_a':                                             # the hood sinks as she does and stays half shut: she listens
        H = np.stack([track(m, [(0, .95), (24 + d, .95), (60 + d, .35), (m - 1, .45)]) for d in (0, 4, 8)], 1)
        jaw = track(m, [(0, 3), (m - 1, 3)])
    elif name == 'win_b':                                             # shut on the way up, then all three ribs at once
        H = np.stack([track(m, [(0, .95), (14, .05), (57 + d, .05), (63 + d, 1.08), (74, 1.0), (m - 1, 1.0)]) for d in (0, 1, 2)], 1)
        fl = track(m, [(0, 0), (58, 0), (64, 1.2), (80, 0), (m - 1, 0)])
        jaw = track(m, [(0, 3), (58, 3), (65, 24), (84, 6), (m - 1, 3)])
    elif name.startswith('jump') or name.startswith('land'):
        a, b = dict(jump_start=(.95, .10), jump_rise=(.10, .35), jump_apex=(.35, .9), jump_fall=(.9, 1), jump=(.95, .3), jump_f=(.95, .3), jump_b=(.95, .3), land_f=(1, .95), land_b=(1, .95), land=(1, .95), land_hard=(1, .95)).get(name, (1, 1))
        H[:] = track(m, [(0, a), (m - 1, b)])[:, None]
        if name.startswith('land'):
            fl = track(m, [(0, .2), (3, .8), (m - 1, 0)])
    return H, fl, fa, jaw, wave


def between(a, b, cap=None):
    a, b = a.normalized(), b.normalized()
    ang = a.angle(b, 0)
    if ang < 1e-5:
        return Quaternion()
    ax = a.cross(b)
    if ax.length < 1e-6:
        ax = Vector((0, 1, 0))
    return Quaternion(ax.normalized(), min(ang, cap) if cap else ang)


# The tail is her second face. In a stance and on the move it lies on the floor and draws a slow line; in a blow it is the
# counterweight: it winds up against the body and cracks after it, link by link; a hit runs out through it last.
NOW = {}
SWING = dict(idle=(2.6, 5), walk_f=(2.4, 1), walk_b=(2.4, 1), duck=(2.2, 1), block=(.9, 1), block_low=(.9, 1), select=(1.6, 2))     # how wide, how many lines in one loop


def crack(name, m, ex):
    """(yaw, pitch) of the tail in degrees at the tip, per frame."""
    s, act = ex.get('kb_startup'), ex.get('kb_active')
    if name in ('ko', 'ko_floor', 'ko_floor_over', 'ko_trip'):                           # the tail is the last part of her that gives up: two sweeps over the floor, each weaker
        e = m - 1
        return track(m, [(0, 0), (e * .55, 0), (e * .66, -34), (e * .78, 26), (e * .88, -11), (e, 0)]), track(m, [(0, 0), (e, 0)])
    if name.startswith(('throw', 'sig_', 'ko')) or name.endswith('_add') or m < 8:
        return None
    side = -1 if name.endswith('_R') or name in ('roundhouse', 'sweep', 'upper') else 1
    if s:
        e, big = m - 1, 1.5 if name in ('roundhouse', 'sweep') or name.startswith(('backfist', 'boot', 'upper')) else 1.0
        a = min(e - 2, s + 2)
        return track(m, [(0, 0), (max(1, s * .7), -46 * side * big), (a, 70 * side * big), (a + max(1.0, (e - a) * .30), -34 * side * big), (a + max(2.0, (e - a) * .62), 14 * side * big), (e, 0)]), track(m, [(0, 0), (max(1, s * .7), 10), (a, 30 * big), (a + max(1.0, (e - a) * .35), -6), (e, 0)])
    if name.startswith(('hit_high', 'hit_mid', 'hit_low', 'hit_heavy')):
        k = 1.4 if name == 'hit_heavy' else 1.0
        return track(m, [(0, 0), (5, -46 * k), (11, 66 * k), (18, -34 * k), (25, 12), (m - 1, 0)]), track(m, [(0, 0), (4, -8), (9, 34 * k), (17, 4), (m - 1, 0)])
    return None


def tail(arm, frames, m, loop, wave, hang):
    """Direction chase in stage space. frames: hips matrices of the clip. Each link looks at the hips a
    little later than the one before; the floor and a bend limit per joint are kept."""
    P = arm.pose.bones
    names = [f'x_tail_{i + 1:02d}' for i in range(8)]
    B = [P[n].bone for n in names]
    L = [(b.tail_local - b.head_local).length for b in B]
    rest = [(b.tail_local - b.head_local).normalized() for b in B]
    LIM = (.082, .076, .068, .060, .052, .046, .046, .050)
    EL = np.radians([-26, -36, -38, -28, -14, -6, -3, -2])
    name = NOW.get('n', '')
    wide, lines = SWING.get(name, (1.0, 1))
    low = name in SWING and name != 'select'
    if low:
        EL = np.radians([-58, -70, -72, -68, -54, -36, -18, -2])
    hit = crack(name, m, NOW.get('ex', {}))
    out = {n: [] for n in names}
    hr = P['hips'].bone.matrix_local.to_quaternion()
    for f in range(m):
        q, pos = frames[f][0] @ hr.inverted(), frames[f][1]                             # rotation of the hips from rest, position
        o = pos + q @ (B[0].head_local - P['hips'].bone.head_local)
        R = q.copy()                                                                    # accumulated rotation of the parent link
        for i, n in enumerate(names):
            k = f - 1.6 * i
            k = (k % (m - 1)) if loop else max(0, k)
            q2 = frames[int(k)][0].slerp(frames[min(m - 1, int(k) + 1)][0], k % 1) @ hr.inverted()
            back = q2 @ Vector((-1, 0, 0))
            flat = Vector((back.x, back.y, 0))
            up = (q2 @ Vector((0, 0, 1))).z                                             # 1 upright, 0 lying
            yaw = math.radians(wave * (5 + 3.2 * i)) * wide * math.sin(2 * math.pi * f / max(m - 1, 1) * lines - .55 * i) if loop else math.radians(4) * math.sin(-.62 * i)
            yaw *= .55
            lift = 0.0
            if hit is not None:                                                        # each link a little later than the one before it
                kf = min(m - 1.0, max(0.0, f - .55 * i)); share = ((i + 1) / 8) ** .8 * math.sin(math.pi * min(1, (m - 1 - f) / max(1, (m - 1) * .25)) / 2)
                yaw += math.radians(float(np.interp(kf, np.arange(m), hit[0]))) * share; lift = math.radians(float(np.interp(kf, np.arange(m), hit[1]))) * share
            if flat.length > .05:
                flat.normalize()
                flat = Quaternion((0, 0, 1), yaw) @ flat
                w = flat * math.cos(EL[i] + lift) + Vector((0, 0, math.sin(EL[i] + lift)))
            else:
                w = back
            own = R @ rest[i]
            k_ = max(0.0, min(1.0, up * 1.6)) * ((.75 if low else .45) if i == 0 else (1 if low else .8) if i == 1 else 1)
            w = (own * (1 - k_) + w * k_).normalized()
            if hit is not None and name.startswith('ko'):
                w = Quaternion((0, 0, 1), math.radians(float(np.interp(max(0.0, f - .8 * i), np.arange(m), hit[0]))) * .22) @ w
            r = between(own, w, math.radians(17))
            d = (r @ own).normalized()
            # look ahead: descend only as steeply as the remaining links, bending by their limit, can level out above the floor
            step = 18 if up > .55 else 25
            e = e0 = math.degrees(math.asin(max(-1, min(1, d.z))))
            while e < 70:
                z, a_ = o.z, e
                for j_ in range(i, 8):
                    z += L[j_] * math.sin(math.radians(a_))
                    if z < LIM[j_] - .004:
                        break
                    a_ = max(a_, min(0, a_ + step * .9))
                else:
                    break
                e += 3
            if e > e0:
                h = Vector((d.x, d.y, 0))
                h = h.normalized() if h.length > 1e-3 else Vector((-1, 0, 0))
                d = h * math.cos(math.radians(e)) + Vector((0, 0, math.sin(math.radians(e))))
                r = between(own, d, None if i == 0 else math.radians(40))
                d = (r @ own).normalized()
            if i:                                                                   # no link bends further than a real joint of this size can
                a = d.angle(way, 0)
                cap = math.radians(18 if up > .55 else 25)
                if a > cap:
                    d = (Quaternion(way.cross(d).normalized(), cap) @ way).normalized()
                    r = between(own, d)
            way = d
            R2 = r @ R
            b = B[i].matrix_local.to_quaternion()
            pb = B[i].parent.matrix_local.to_quaternion()
            par = (R if i else q) @ pb                                                  # posed parent
            loc = par.inverted() @ (R2 @ b)
            off = pb.inverted() @ b
            out[n].append(off.inverted() @ loc)
            R, o = R2, o + d * L[i]
    return out


CLEARED, LEFT = None, {}                                              # clear.Body, set when the file is written
CLEAR = dict(hit_mid=[('upperarm_L', (1, 0, 0), 36)])


def _tips():
    F = D.Fan(D.skeleton().head('neck').z + .112)
    out = {}
    for s, k in (('L', 1), ('R', -1)):
        out[s] = {i + 1: [(x + h, k * y, z) for r in (.55, 1.0) for h in (-.03, .01) for x, y, z in F.point(ph, r * float(F.radius(ph)))] for i, ph in enumerate(F.RIB)}
        out[s][3] += [(x, k * y, z) for x, y, z in F.point(-60, float(F.radius(-60)))]
    return out


TIPS = _tips()


FINGERS = ('idle', 'select', 'taunt', 'win_a_hold', 'win_b_hold', 'intro')


def claws(arm, name, s, f, m, fold):
    """Single claws: a ripple from the little finger to the first one while she waits, the stretched
    first claw of the taunt. fold: fingers clenched, forearms are up."""
    for k, n in enumerate(('index', 'middle', 'ring', 'pinky')):
        u = 0.0
        if name in ('idle', 'win_a_hold', 'win_b_hold', 'select'):
            per = 36 if name == 'select' and s == 'R' else 72 if m > 130 else 60
            u = 26 * max(0, math.sin(2 * math.pi * (f / per - (3 - k) * .11 - (.5 if s == 'L' else 0)))) ** 3
        elif name == 'taunt' and s == 'L':
            w = float(st(f, 12, 20) * (1 - st(f, 54, 62)))
            u = (-26 if k == 0 else 34) * w
        elif name == 'intro':
            t0 = (38 if s == 'L' else 45) + (3 - k) * 2
            u = 40 * float(1 - st(f, t0 - 6, t0) + .0) - 14 * float(st(f, t0 - 2, t0 + 3) * (1 - st(f, t0 + 6, t0 + 16)))
        if name == 'idle' and s == 'R':                               # counting: they run in the time of the taps
            w = float(st(f, 98, 108) * (1 - st(f, 186, 198))); u = u * (1 - w) + w * 30 * max(0, math.sin(2 * math.pi * (f / 10 - (3 - k) * .2))) ** 2
        if name == 'idle' and s == 'L':                               # the long first claw points
            w = float(st(f, 238, 250) * (1 - st(f, 296, 310))); u = u * (1 - w) + (-24 if k == 0 else 36) * w
        u += 30 * fold
        for j, a in ((1, .7), (2, 1.0), (3, .6)):
            b = arm.pose.bones[f'{n}_{j:02d}_{s}']
            b.matrix_basis = b.matrix_basis @ Quaternion((0, 0, 1), math.radians((-1 if s == 'L' else 1) * a * u)).to_matrix().to_4x4()


def guard_fold(C, c, name, m):
    return [np.full(m, .6 if name.startswith('block') else 0.0)] * 2


def add(C, name):
    """The clip with VIPER's own tracks: {bone: [quaternion]}."""
    arm = C.arm
    c = C.get(name)
    if name.endswith('_add'):
        return c
    m, ex = len(c['@hips']), C.anim[name].get('extras', {})
    H, fl, fa, jaw, wave = layer(name, m, ex)
    NOW.update(n=name, ex=ex)
    P = arm.pose.bones
    own = [f'x_hood_{i:02d}_{s}' for i in (1, 2, 3) for s in 'LR'] + ['x_fang_L', 'x_fang_R', 'jaw'] + [f'{f}_{k:02d}_{s}' for f in FING for k in (1, 2, 3) for s in 'LR']
    if name in CLEAR:                                                 # shared pose against VIPER's longer forearms: swing the arm off the thigh
        for bone, axis, deg in CLEAR[name]:
            for f in range(m):
                c[bone][f] = c[bone][f] @ Quaternion(axis, math.radians(deg) * float(st(f, 0, 4) * (1 - st(f, m - 9, m - 1))))
    body = dict(c)
    for n in own:
        c[n] = []
    fs = np.stack([fl, fl], 1)
    if name.startswith('ko'):                                         # lying down, the floor pushes each half of the hood forward around the head
        for f in range(0, m, 2):
            C.pose(body, f)
            for i, s in enumerate('LR'):
                for q in np.arange(0, 11.1, .5):
                    v = [0, 0]
                    v[i] = q
                    PO.hood(arm, tuple(np.clip(H[f], 0, 1.1)), tuple(v))
                    low = min((P[f'x_hood_{k:02d}_{s}'].matrix @ (P[f'x_hood_{k:02d}_{s}'].bone.matrix_local.inverted() @ Vector(p)))[2] for k in (1, 2, 3) for p in TIPS[s][k])
                    if low > .004:
                        break
                fs[f:f + 2, i] = q
        ker = np.array([1, 2, 3, 2, 1]) / 9
        fs = np.stack([np.maximum(fs[:, i], np.convolve(np.r_[[fs[0, i]] * 2, fs[:, i], [fs[-1, i]] * 2], ker, 'valid')) for i in (0, 1)], 1)
        fs = np.stack([np.convolve(np.r_[[fs[0, i]] * 2, fs[:, i], [fs[-1, i]] * 2], ker, 'valid') for i in (0, 1)], 1)
    frames = []
    fold = guard_fold(C, c, name, m)
    for f in range(m):
        C.pose({'hips': c['hips'], '@hips': c['@hips']}, f)
        M = P['hips'].matrix
        frames.append((M.to_quaternion(), M.translation.copy()))
        PO.hood(arm, tuple(np.clip(H[f], 0, 1.1)), fs[f])
        for i, s in enumerate('LR'):
            PO.fang(arm, s, fa[f, i])
            PO.grip(arm, s, .42 - .20 * fa[f, i] + (.12 if name.startswith('ko') else 0), 6 + 5 * fa[f, i])      # the bite is an open, hooked claw
            if name in FINGERS or fold[i][f] > 0:
                claws(arm, name, s, f, m, fold[i][f])
        PO.jaw(arm, jaw[f])
        for n in own:
            c[n].append(P[n].matrix_basis.to_quaternion())
    c.update(tail(arm, frames, m, name in LOOPS, wave, 1))
    if CLEARED is not None:
        import clear
        clear.run(C, c, name, CLEARED, driven, LEFT)
    return c


def write(C, out, names=None):
    j, old = C.j, C.b
    arm, P = C.arm, C.arm.pose.bones
    N = j['nodes']
    idx = {n['name']: i for i, n in enumerate(N)}
    G = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1.]])             # stage to glTF
    bins, views, accs, size = [], [], [], [0]

    def put(x, typ, mm=False):
        x = np.ascontiguousarray(x, '<f4')
        views.append(dict(buffer=0, byteOffset=size[0], byteLength=x.nbytes))
        bins.append(x.tobytes())
        size[0] += x.nbytes
        accs.append(dict(bufferView=len(views) - 1, componentType=5126, count=len(x), type=typ, **(dict(min=[float(x.min())], max=[float(x.max())]) if mm else {})))
        return len(accs) - 1
    ex = [b for b in P if b.name.startswith('x_')]
    skin = j['skins'][0]
    ibm = [m.reshape(4, 4) for m in acc(j, old, skin['inverseBindMatrices'])]
    for b in ex:
        par = b.parent
        L = par.bone.matrix_local.inverted() @ b.bone.matrix_local
        q, t = L.to_quaternion(), L.translation
        idx[b.name] = len(N)
        N.append(dict(name=b.name, rotation=[q.x, q.y, q.z, q.w], translation=list(t)))
        N[idx[par.name]].setdefault('children', []).append(idx[b.name])
        skin['joints'].append(idx[b.name])
        ibm.append((np.linalg.inv(G @ np.array(b.bone.matrix_local))).T)
        C.rest[b.name] = q
    skin['inverseBindMatrices'] = put(np.stack([m.ravel() for m in ibm]), 'MAT4')
    an, times = [], {}
    for name in names or sorted(C.anim):
        c = add(C, name)
        m = len(c['@hips'])
        if m not in times:
            times[m] = put(np.arange(m) / 60, 'SCALAR', True)
        ch, sm = [], []
        for n, qs in c.items():
            if n == '@hips':
                continue
            v = np.array([(lambda q: (q.x, q.y, q.z, q.w))(C.rest[n] @ q) for q in qs])
            for k in range(1, m):
                if v[k] @ v[k - 1] < 0:
                    v[k] *= -1
            sm.append(dict(input=times[m], output=put(v, 'VEC4'), interpolation='LINEAR'))
            ch.append(dict(sampler=len(sm) - 1, target=dict(node=idx[n], path='rotation')))
        sm.append(dict(input=times[m], output=put(c['@hips'], 'VEC3'), interpolation='LINEAR'))
        ch.append(dict(sampler=len(sm) - 1, target=dict(node=idx['hips'], path='translation')))
        an.append(dict(name=name, channels=ch, samplers=sm, **({'extras': C.anim[name]['extras']} if 'extras' in C.anim[name] else {})))
    data = b''.join(bins)
    j = dict(j, animations=an, accessors=accs, bufferViews=views, buffers=[dict(byteLength=len(data))])
    js = json.dumps(j, separators=(',', ':')).encode()
    js += b' ' * (-len(js) % 4)
    with open(out, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(data)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(data), b'BIN\0') + data)
    print(out, len(an), 'clips', len(data) + len(js) + 28, 'bytes')


if __name__ == '__main__':
    import clear
    import sheet
    S, parts = sheet.model()
    CLEARED = clear.Body(parts)
    C = Clips(sys.argv[1], D.Arm(S))
    if len(sys.argv) > 3:                                             # part k of n: only solves and stores the tracks, for several processes
        import pickle
        k, n = map(int, sys.argv[3].split('/'))
        todo = sorted(C.anim, key=lambda a: -len(C.get(a)['@hips']))[k::n]
        pickle.dump({a: [{b: [tuple(v) for v in q] for b, q in add(C, a).items() if b != '@hips'}, print(a, flush=True)][0] for a in todo}, open(f'{sys.argv[2]}.part{k}', 'wb'))
        print('left deeper than 15 mm (mm, frame)', LEFT)
        sys.exit()
    import glob
    import pickle
    done = {}
    for p in glob.glob(sys.argv[2] + '.part*'):
        done.update(pickle.load(open(p, 'rb')))
    if done:
        fresh = add
        add = lambda C, a: {**{b: [Quaternion(v) for v in q] for b, q in done[a].items()}, '@hips': C.get(a)['@hips']} if a in done else fresh(C, a)
    write(C, sys.argv[2])
    print('left deeper than 15 mm (mm, frame)', LEFT)
