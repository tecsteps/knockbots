"""Shared skeleton. One hierarchy and one rest pose for all robots, different
proportions. See v2/docs/CONTRACT.md for the names and rules.

Blender space: +X is the robot's front, +Y its left, +Z up, metres, root on the
floor at the origin. Every bone's local Y runs along the bone and local Z points
to the robot's front.

    S = Skeleton(shoulder_w=.26, shin=.44)   proportions override
    S.head('forearm_L'), S.tail(...), S.length(...)
    S.frame('forearm_L')     mount frame for geometry: Z down the bone, X front
    arm = S.armature('volt') real armature object with actuator constraints
"""
import math
import bpy
import numpy as np
from mathutils import Matrix, Vector, Quaternion

SIDES = ('L', 'R')
FINGERS = ('thumb', 'index', 'middle', 'ring', 'pinky')
ACTS = {            # actuator pair: parent of the barrel, parent of the rod
    'shoulder': ('spine_03', 'upperarm'),
    'elbow': ('upperarm', 'forearm'),
    'waist': ('hips', 'spine_03'),
    'knee': ('thigh', 'shin'),
    'ankle': ('shin', 'foot'),
}
CENTRE = [('root', None), ('hips', 'root'), ('spine_01', 'hips'), ('spine_02', 'spine_01'),
          ('spine_03', 'spine_02'), ('neck', 'spine_03'), ('head', 'neck'), ('jaw', 'head')]
LIMB = [('clavicle', 'spine_03'), ('pauldron', 'clavicle'), ('upperarm', 'clavicle'),
        ('upperarm_twist', 'upperarm'), ('forearm', 'upperarm'), ('forearm_twist', 'forearm'),
        ('hand', 'forearm'),
        *[(f'{f}_{i:02d}', 'hand' if i == 1 else f'{f}_{i - 1:02d}') for f in FINGERS for i in (1, 2, 3)],
        ('thigh', 'hips'), ('thigh_twist', 'thigh'), ('kneecap', 'thigh'), ('shin', 'thigh'), ('shin_twist', 'shin'),
        ('foot', 'shin'), ('toe', 'foot')]


def _side(name, s):
    return name if name in dict(CENTRE) else f'{name}_{s}'


HIERARCHY = CENTRE + [(f'{b}_{s}', _side(p, s)) for s in SIDES for b, p in LIMB] + \
    [(f'act_{a}_{s}_{e}', _side(p, s)) for s in SIDES for a, pq in ACTS.items() for e, p in zip('ab', pq)]
PARENT = dict(HIERARCHY)

# Detachable module of every shared bone. A module disappears as a whole.
MODULES = ('core', 'head', 'arm_L', 'arm_R', 'pauldron_L', 'pauldron_R',
           'leg_L', 'leg_R', 'shin_L', 'shin_R')


def module_of(bone):
    """Module for a bone. 'shin' (armour) and 'pauldron' are chosen explicitly,
    except for the pauldron bone itself."""
    b = bone
    while b:
        s = b[-1] if b[-2:] in ('_L', '_R') else (b[-3] if b.startswith('act_') else '')
        stem = b[:-2] if s and not b.startswith('act_') else b
        if stem in ('head', 'jaw'):
            return 'head'
        if stem == 'pauldron':
            return 'pauldron_' + s
        if stem in ('upperarm', 'forearm', 'hand'):
            return 'arm_' + s
        if stem in ('thigh', 'kneecap', 'shin', 'foot', 'toe'):
            return 'leg_' + s
        b = PARENT.get(b)
    return 'core'


def swap(name):
    """Mirror a bone, module or part name between left and right."""
    if name is None:
        return None
    t = name.split('_')
    return '_'.join({'L': 'R', 'R': 'L'}.get(x, x) for x in t)


MIRROR = Matrix.Scale(-1, 4, (0, 1, 0))


class Flex(tuple):
    """Two-bone blend for hoses, bellows and cloth: (bone a, bone b, p0, p1).
    Weights go from a at point p0 to b at point p1 (rest space)."""

    def __new__(cls, a, b, p0, p1):
        return tuple.__new__(cls, (a, b, tuple(p0), tuple(p1)))

    def mirrored(self):
        f = lambda p: (p[0], -p[1], p[2])
        return Flex(swap(self[0]), swap(self[1]), f(self[2]), f(self[3]))

    def weights(self, V):
        p, q = np.array(self[2]), np.array(self[3])
        t = np.clip((V - p) @ (q - p) / ((q - p) @ (q - p)), 0, 1)
        return t * t * (3 - 2 * t)


def swap_bone(b):
    return b.mirrored() if isinstance(b, Flex) else swap(b)

_AIM = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))

DEFAULT = dict(
    # legs: joint heights come from ankle + shin + thigh
    ankle=.105, shin=.425, thigh=.425, hip_w=.112, foot_w=.128, knee_x=.012,
    toe_x=.115, toe_z=.035, toe_len=.085,
    # torso, stacked
    pelvis=.045, spine_1=.085, spine_2=.10, spine_3=.12, chest=.26, neck=.070, head=.25,
    lean=0.0, head_x=.02,
    # arms
    shoulder_w=.235, shoulder_z=.165, shoulder_x=0.0, clav_y=.05,
    upperarm=.295, forearm=.275, palm=.105, arm_out=32.0,
    finger=.100, finger_spread=.0285, thumb=.088,
)


class Skeleton:
    def __init__(self, secondary=(), acts=None, **prop):
        """secondary: [(name, parent, head, tail[, front])] in rest space; names
        start with x_. Entries ending in _L are mirrored to _R.
        acts: {'elbow': ((x,y,z) barrel end, (x,y,z) rod end)} for the LEFT side
        in the limb frames of the two parents; replaces the default anchors."""
        bad = set(prop) - set(DEFAULT)
        if bad:
            raise KeyError(f'unknown proportions {sorted(bad)}')
        p = self.p = {**DEFAULT, **prop}
        J, F = {}, {}
        X, Z = Vector((1, 0, 0)), Vector((0, 0, 1))

        def bone(n, h, t, front=X):
            J[n], F[n] = (Vector(h), Vector(t)), Vector(front)

        hz = p['ankle'] + p['shin'] + p['thigh']
        z = hz + p['pelvis']
        bone('root', (0, 0, 0), (0, 0, .1))
        lean = lambda d: Vector((math.sin(math.radians(p['lean'])) * d, 0, math.cos(math.radians(p['lean'])) * d))
        a = Vector((0, 0, z))
        for n, k in (('hips', 'spine_1'), ('spine_01', 'spine_2'), ('spine_02', 'spine_3'), ('spine_03', 'chest'), ('neck', 'neck')):
            b = a + lean(p[k])
            bone(n, a, b)
            a = b
        a = a + Vector((p['head_x'], 0, 0))
        bone('head', a, a + Vector((0, 0, p['head'])))
        bone('jaw', a + Vector((p['head'] * .1, 0, p['head'] * .22)), a + Vector((p['head'] * .55, 0, p['head'] * .1)), Z)
        chest = J['spine_03'][0]
        sh = chest + lean(p['shoulder_z']) + Vector((p['shoulder_x'], p['shoulder_w'], 0))
        bone('clavicle_L', chest + lean(p['shoulder_z']) + Vector((p['shoulder_x'], p['clav_y'], 0)), sh)
        bone('pauldron_L', sh, sh + Vector((0, .12, .02)))
        q = math.radians(p['arm_out'])
        d = Vector((0, math.sin(q), -math.cos(q)))
        el, wr = sh + d * p['upperarm'], sh + d * (p['upperarm'] + p['forearm'])
        kn = wr + d * p['palm']
        bone('upperarm_L', sh, el)
        bone('upperarm_twist_L', (sh + el) / 2, el)
        bone('forearm_L', el, wr)
        bone('forearm_twist_L', (el + wr) / 2, wr)
        bone('hand_L', wr, kn)
        n = Vector((0, -math.cos(q), -math.sin(q)))        # palm normal, medial
        for i, f in enumerate(FINGERS[1:]):
            L = p['finger'] * (.93, 1, .94, .78)[i]
            o = kn + X * p['finger_spread'] * (1.5 - i) + d * (-.006 * abs(i - 1))
            fan = (d + X * (.05 * (1.2 - i))).normalized()
            for k, r in enumerate((.42, .32, .26), 1):
                e = o + fan * L * r * 1.0
                bone(f'{f}_{k:02d}_L', o, e, X)
                o = e
        t = p['thumb']
        o = wr + d * p['palm'] * .28 + X * p['finger_spread'] * 1.45 + n * .012
        for k, (r, v) in enumerate(((.38, (.80, .45, .5)), (.34, (.45, .32, .85)), (.28, (.25, .25, .95))), 1):
            v = (X * v[0] + n * v[1] + d * v[2]).normalized()
            bone(f'thumb_{k:02d}_L', o, o + v * t * r, n)
            o = o + v * t * r
        hip = Vector((0, p['hip_w'], hz))
        ank = Vector((0, p['foot_w'], p['ankle']))
        knee = hip.lerp(ank, p['thigh'] / (p['thigh'] + p['shin'])) + Vector((p['knee_x'], 0, 0))
        bone('thigh_L', hip, knee)
        bone('thigh_twist_L', (hip + knee) / 2, knee)
        bone('shin_L', knee, ank)
        bone('kneecap_L', knee, knee.lerp(ank, .25))
        bone('shin_twist_L', (knee + ank) / 2, ank)
        ball = Vector((p['toe_x'], p['foot_w'] + .012, p['toe_z']))
        bone('foot_L', ank, ball, Z)
        bone('toe_L', ball, ball + Vector((p['toe_len'], .006, 0)), Z)
        self.J, self.F = J, F
        # Actuator anchors in limb frames: (x front, y medial, z along the bone).
        k = .295 / p['upperarm']
        A = {
            'shoulder': ((-.075, .10, .03), (-.045, -.012, p['upperarm'] * .42)),
            'elbow': ((-.052, .0, p['upperarm'] * .30), (-.055, 0, p['forearm'] * .16)),
            'waist': ((-.055, .085, .02), (-.075, .115, .02)),
            'knee': ((-.066, 0, p['thigh'] * .36), (-.072, 0, p['shin'] * .24)),
            'ankle': ((-.058, 0, p['shin'] * .52), (-.062, 0, .0)),
        }
        A.update(acts or {})
        self.acts = {}
        for name, (pa, pb) in A.items():
            na, nb = ACTS[name]
            fa, fb = self.frame(_side(na, 'L')), self.frame(_side(nb, 'L'))
            if name == 'ankle':          # rod end: heel lug, given in rest space from the ankle
                b = J['foot_L'][0] + Vector((pb[0], pb[1], pb[2]))
            else:
                b = fb @ Vector(pb)
            a = fa @ Vector(pa)
            u = (b - a).normalized()
            J[f'act_{name}_L_a'], J[f'act_{name}_L_b'] = (a, a + u * .06), (b, b - u * .06)
            F[f'act_{name}_L_a'] = F[f'act_{name}_L_b'] = X
            self.acts[name] = (a, b)
        self.secondary = []
        for e in secondary:
            n, par, h, t = e[:4]
            assert n.startswith('x_'), f'secondary bone {n} must start with x_'
            bone(n, h, t, e[4] if len(e) > 4 else X)
            self.secondary.append((n, par))
            if n.split('_')[-1] == 'L' or '_L_' in n:
                self.secondary.append((swap(n), swap(par)))
        for n in list(J):
            m = swap(n)
            if m != n:
                fl = lambda v: Vector((v.x, -v.y, v.z))
                J[m], F[m] = tuple(fl(v) for v in J[n]), fl(F[n])

    def head(self, b):
        return self.J[b][0]

    def tail(self, b):
        return self.J[b][1]

    def length(self, b):
        return (self.tail(b) - self.head(b)).length

    def frame(self, b, at=0.0):
        """Rest-space mount frame: Z runs down the bone, X to the robot's front.
        On left limbs local +Y is medial (towards the body); right limbs return the
        mirrored frame, so the same local geometry fits both sides. Centre bones:
        local +Y is the robot's left. at: position along the bone, 0..1."""
        if swap(b) != b and (b.endswith('_R') or '_R_' in b):
            return MIRROR @ self.frame(swap(b), at)
        h, t = self.J[b]
        z = (t - h).normalized()
        x = self.F[b]
        x = (x - z * x.dot(z)).normalized()
        m = Matrix((x, z.cross(x), z)).transposed().to_4x4()
        m.translation = h.lerp(t, at)
        return m

    def between(self, a, b, front=(1, 0, 0)):
        """Frame at point a with Z towards b."""
        a, b = Vector(a), Vector(b)
        z = (b - a).normalized()
        x = Vector(front)
        x = (x - z * x.dot(z)).normalized()
        m = Matrix((x, z.cross(x), z)).transposed().to_4x4()
        m.translation = a
        return m

    @property
    def bones(self):
        return HIERARCHY + self.secondary

    @property
    def height(self):
        return self.tail('head').z

    def armature(self, name='rig'):
        """Create the armature object. Actuator and twist bones get constraints so
        any pose keeps pistons aligned; the exporter bakes them."""
        data = bpy.data.armatures.new(name)
        ob = bpy.data.objects.new(name, data)
        bpy.context.scene.collection.objects.link(ob)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.mode_set(mode='EDIT')
        for n, par in self.bones:
            e = data.edit_bones.new(n)
            e.head, e.tail = self.J[n]
            e.align_roll(self.F[n])
            if par:
                e.parent = data.edit_bones[par]
            if n.startswith('act_'):       # helper target, breaks the aim cycle; not exported
                k = data.edit_bones.new('mch' + n[3:])
                k.head, k.tail = self.J[n]
                k.parent, k.use_deform = data.edit_bones[par], False
        bpy.ops.object.mode_set(mode='OBJECT')
        for pb in ob.pose.bones:
            pb.rotation_mode = 'QUATERNION'
            n = pb.name
            if n.startswith('act_'):
                c = pb.constraints.new('DAMPED_TRACK')
                c.target, c.subtarget, c.track_axis = ob, 'mch' + n[3:-1] + {'a': 'b', 'b': 'a'}[n[-1]], 'TRACK_Y'
            elif n.startswith('kneecap'):         # patella follows half the knee angle
                c = pb.constraints.new('COPY_ROTATION')
                c.target, c.subtarget, c.influence = ob, 'shin' + n[-2:], .5
                c.owner_space = c.target_space = 'LOCAL'
            elif '_twist_' in n:
                stem, s = n.split('_twist_')
                c = pb.constraints.new('COPY_ROTATION')
                child = {'upperarm': 'forearm', 'forearm': 'hand', 'thigh': 'shin', 'shin': 'foot'}[stem]
                c.target, c.subtarget, c.influence = ob, f'{child}_{s}', .5
                c.use_x = c.use_z = False
                c.owner_space = c.target_space = 'LOCAL'
        ob['kb_skeleton'] = name
        return ob


# ------------------------------------------------------------------- posing
def world(arm, bone):
    return arm.pose.bones[bone].matrix.copy()


def update():
    bpy.context.view_layer.update()


def turn(arm, bone, axis, degrees):
    """Rotate a bone about an armature-space axis through its head (adds to the
    current pose)."""
    pb = arm.pose.bones[bone]
    update()
    m = pb.matrix.copy()
    o = m.translation.copy()
    pb.matrix = Matrix.Translation(o) @ Matrix.Rotation(math.radians(degrees), 4, Vector(axis)) @ Matrix.Translation(-o) @ m
    update()


def pose(arm, table):
    """table: {bone: (x, y, z)} local Euler degrees, XYZ order, on the rest pose.
    'hips' and 'root' accept a fourth value: (dx, dy, dz) translation in rest space."""
    for b, r in table.items():
        pb = arm.pose.bones[b]
        q = Quaternion()
        for a, ax in zip(r[:3], ((1, 0, 0), (0, 1, 0), (0, 0, 1))):
            q = q @ Quaternion(ax, math.radians(a))
        pb.rotation_quaternion = q
        if len(r) > 3:
            pb.location = pb.bone.matrix_local.to_3x3().inverted() @ Vector(r[3])
    update()


def ik(arm, upper, lower, target, pole):
    """Analytic two-bone IK in armature space. The lower bone's tail lands on
    target; the middle joint points towards pole. Works for upperarm/forearm and
    thigh/shin and keeps each bone's front axis in the bend plane."""
    update()
    pu, pl = arm.pose.bones[upper], arm.pose.bones[lower]
    a, t, p = pu.matrix.translation.copy(), Vector(target), Vector(pole)
    # joint distances, not bone lengths: glTF import does not keep bone tails
    r = {n: arm.data.bones[n].head_local for n in (upper, lower)}
    end_bone = {'forearm': 'hand', 'shin': 'foot'}[lower[:-2]] + lower[-2:]
    l1, l2 = (r[lower] - r[upper]).length, (arm.data.bones[end_bone].head_local - r[lower]).length
    d = t - a
    L = max(abs(l1 - l2) + 1e-4, min(d.length, (l1 + l2) * .9995))
    u = d.normalized()
    side = p - a
    side = (side - u * side.dot(u)).normalized()
    c = (l1 * l1 + L * L - l2 * l2) / (2 * l1 * L)
    mid = a + (u * c + side * math.sqrt(max(0, 1 - c * c))) * l1
    end = a + u * L
    knee = upper.startswith('thigh')
    for pb, h, e in ((pu, a, mid), (pl, mid, end)):
        y = (e - h).normalized()
        # local Z is the bone's front: knees bend towards it, elbows away from it
        f = side if knee else -side
        z = (f - y * f.dot(y)).normalized()
        m = Matrix((y.cross(z), y, z)).transposed().to_4x4()
        m.translation = h
        pb.matrix = m
        update()
    return end


def aim(arm, bone, y, z):
    """Set a bone's armature-space direction (local Y) and front (local Z)."""
    update()
    pb = arm.pose.bones[bone]
    y = Vector(y).normalized()
    z = Vector(z)
    z = (z - y * z.dot(y)).normalized()
    m = Matrix((y.cross(z), y, z)).transposed().to_4x4()
    m.translation = pb.matrix.translation
    pb.matrix = m
    update()


def grip(arm, side, amount=1.0, spread=0.0, thumb=None):
    """Curl the fingers: 0 open, 1 fist."""
    s = 1 if side == 'L' else -1
    for i, f in enumerate(FINGERS[1:]):
        k = amount * (1 + .04 * i)
        pose(arm, {f'{f}_{n:02d}_{side}': (0, 0, s * CURL * a * k) for n, a in ((1, 80), (2, 100), (3, 66))})
        if spread:
            turn(arm, f'{f}_01_{side}', arm.pose.bones[f'hand_{side}'].matrix.col[0].xyz, spread * (1.5 - i) * s)
    k = amount if thumb is None else thumb
    # The thumb folds across the closed fingers. Directions in the hand's frame:
    # (front, palm, along the hand) for the bone and for its pad.
    update()
    m = arm.pose.bones[f'hand_{side}'].matrix
    ax = lambda v: m.col[2].xyz * v[0] + m.col[0].xyz * v[1] * s + m.col[1].xyz * v[2]
    h = arm.data.bones[f'hand_{side}'].matrix_local.to_3x3().inverted()
    for n, d, pad in ((1, (.30, .72, .62), (-.7, .5, -.2)), (2, (-.62, .52, .58), (-.5, -.8, .1)), (3, (-.97, .02, .25), (-.1, -1, 0))):
        b = f'thumb_{n:02d}_{side}'
        r = h @ arm.data.bones[b].matrix_local.to_3x3()
        d0, p0 = m.to_3x3() @ r.col[1], m.to_3x3() @ r.col[2]
        aim(arm, b, d0.lerp(ax(d).normalized(), k), p0.lerp(ax(pad).normalized(), k))


CURL = -1        # finger flexion sign about local Z, left side; see tests/test_kit.py


def orthodox(arm, S, lean=8.0, crouch=.10, width=.30, yaw=34.0):
    """Reference fighting stance: left side leads (+X), chest open to the camera."""
    H = S.J['hips'][0].z
    for pb in arm.pose.bones:                   # start from rest, whatever the pose was
        pb.matrix_basis.identity()
    update()
    pose(arm, {'hips': (0, 0, 0, (0.0, 0, -crouch))})
    turn(arm, 'hips', (0, 0, 1), -yaw * .75)
    for b, k in (('spine_01', .3), ('spine_02', .35), ('spine_03', .35)):
        turn(arm, b, (0, 0, 1), -yaw * .25 * k)
        turn(arm, b, (0, 1, 0), lean * k * 1.6)
    turn(arm, 'neck', (0, 0, 1), yaw * .4)
    turn(arm, 'head', (0, 0, 1), yaw * .45)
    turn(arm, 'head', (0, 1, 0), 4)
    az = S.p['ankle']
    for s, x, y, a in (('L', width, .10, -8), ('R', -width, -.13, -48)):
        z = az + (.035 if s == 'R' else 0)
        t = Vector((x, y, z))
        ik(arm, f'thigh_{s}', f'shin_{s}', t, t + Vector((1.2, .3 * (1 if s == 'L' else -.9), .5)))
        r = math.radians(a)
        f = Vector((math.cos(r), math.sin(r), 0))
        drop = Vector((0, 0, S.tail('foot_L').z - S.head('foot_L').z - (.035 if s == 'R' else 0)))
        aim(arm, f'foot_{s}', f * S.p['toe_x'] + drop, (0, 0, 1))
        aim(arm, f'toe_{s}', f, (0, 0, 1))
    c = world(arm, 'spine_03').translation
    for s, t, pole in (('L', (c.x + .40, c.y - .02, c.z + .20), (c.x, c.y + .55, c.z - .7)),
                       ('R', (c.x + .22, c.y - .20, c.z + .14), (c.x - .3, c.y - .7, c.z - .6))):
        ik(arm, f'upperarm_{s}', f'forearm_{s}', t, pole)
        fd = (arm.pose.bones[f'hand_{s}'].head - arm.pose.bones[f'forearm_{s}'].head).normalized()
        aim(arm, f'hand_{s}', fd * .8 + Vector((.35, 0, .05)), (0, 0, 1))
        grip(arm, s, 1.0)
    update()
