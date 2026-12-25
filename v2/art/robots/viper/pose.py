"""Poses for review images and range checks. Works on the source rig and on the
rig imported from the GLB (joint positions only)."""
import math
from mathutils import Matrix, Quaternion, Vector
from kit import rig
from kit.rig import turn, pose, ik, aim, grip, update


class Rest:
    """Joint positions from an armature object."""
    def __init__(self, arm):
        b = arm.data.bones
        self.h = lambda n: b[n].head_local
        self.ankle, self.toe_x, self.toe_z = self.h('foot_L').z, self.h('toe_L').x, self.h('toe_L').z


def clear(arm):
    for pb in arm.pose.bones:
        pb.matrix_basis.identity()
    update()


FOLLOW = .70          # share of the upper arm's swing, also written to the sidecar


def pauldrons(arm, k=FOLLOW):
    """The shoulder shell follows the swing (not the twist) of the upper arm by a
    fixed share. Clips should key it the same way."""
    update()
    for s in 'LR':
        u, p, c = (arm.pose.bones[n + s] for n in ('upperarm_', 'pauldron_', 'clavicle_'))
        inv = c.matrix.to_quaternion().inverted()
        ci = c.bone.matrix_local.to_quaternion().inverted()
        e = 'forearm_' + s
        now = inv @ (arm.pose.bones[e].head - u.head)
        rest = ci @ (arm.data.bones[e].head_local - u.bone.head_local)
        q = Quaternion().slerp(rest.rotation_difference(now), k)
        m = (c.matrix.to_quaternion() @ q @ (ci @ p.bone.matrix_local.to_quaternion())).to_matrix().to_4x4()
        m.translation = p.matrix.translation
        p.matrix = m
        update()


def foot(arm, s, yaw, lift=0.0, drop=0.0):
    z = Rest(arm)
    r = math.radians(yaw)
    f = Vector((math.cos(r), math.sin(r), 0))
    side = Vector((-f.y, f.x, 0)) * (.012 if s == 'L' else -.012)
    drop = min(z.ankle - z.toe_z + lift, .985 * math.hypot(z.toe_x, z.ankle - z.toe_z))          # the ball of the foot stays on the floor
    flat = math.sqrt(max(1e-4, z.toe_x ** 2 + .012 ** 2 + (z.ankle - z.toe_z) ** 2 - drop ** 2))
    aim(arm, f'foot_{s}', f * flat + side + Vector((0, 0, -drop)), (0, 0, 1))
    aim(arm, f'toe_{s}', f, (0, 0, 1))


def leg(arm, s, x, y, yaw, lift=0.0, knee=(1.0, .25, .4)):
    z = Rest(arm)
    t = Vector((x, y, z.ankle + lift))
    ik(arm, f'thigh_{s}', f'shin_{s}', t, t + Vector((knee[0], knee[1] * (1 if s == 'L' else -1), knee[2])))
    foot(arm, s, yaw, lift)


def shape(arm, bone, R):
    """Rotate a bone by R, given in rest-space axes, on top of its parent."""
    pb = arm.pose.bones[bone]
    q = pb.bone.matrix_local.to_quaternion()
    pb.rotation_quaternion = q.inverted() @ R @ q


AX = dict(x=Vector((1, 0, 0)), y=Vector((0, 1, 0)), z=Vector((0, 0, 1)))


def rot(axis, deg):
    return Quaternion(AX[axis], math.radians(deg))


CLOSED = ((119, -88), (104, -51), (88, -22))        # per rib: degrees back about the hinge line, degrees up along the fan


def hood(arm, open_=1.0, flare=0.0):
    """open_: 1 spread, 0 shut behind the neck; a triple opens rib by rib. flare: past open, forward."""
    o = open_ if hasattr(open_, '__len__') else (open_,) * 3
    fl = flare if hasattr(flare, '__len__') else (flare, flare)
    for i, (back, up) in enumerate(CLOSED):
        for s, k, f in (('L', 1, fl[0]), ('R', -1, fl[1])):
            c = 1 - o[i]
            shape(arm, f'x_hood_{i + 1:02d}_{s}', rot('z', k * (back * c - f * 9)) @ rot('x', k * (up * c + min(f, 1.5) * (4, 0, -4)[i])))


def fang(arm, s, out=0.0):
    """0 folded over the wrist, 1 swung out and forward."""
    b = arm.data.bones['forearm_' + s].matrix_local.to_3x3()
    n = Vector((1, 0, 0))
    k = 1 if s == 'L' else -1
    shape(arm, 'x_fang_' + s, Quaternion(n, math.radians(k * 24 * out)))


def jaw(arm, deg):
    shape(arm, 'jaw', rot('y', deg))


def tail(arm, pitch, yaw):
    for i in range(8):
        shape(arm, f'x_tail_{i + 1:02d}', rot('z', yaw[i]) @ rot('y', pitch[i]))


def claw(arm, s, target, pole, back, curl=.45, spread=6.0, twist=.5):
    """Arm to a wrist target; `back`: where the back of the hand faces. Open, hooked fingers."""
    ik(arm, f'upperarm_{s}', f'forearm_{s}', target, pole)
    p = arm.pose.bones
    d = (p[f'hand_{s}'].head - p[f'forearm_{s}'].head).normalized()
    b = Vector(back)
    b = (b - d * b.dot(d)).normalized()
    z = b.cross(d) if s == 'R' else d.cross(b)
    aim(arm, f'hand_{s}', d, z)
    fa = p[f'forearm_{s}']
    z0 = fa.matrix.col[2].xyz
    aim(arm, f'forearm_{s}', d, z0 * (1 - twist) + z * twist)
    aim(arm, f'hand_{s}', d, z)
    grip(arm, s, curl, spread)


def bend(arm, wrist, s):
    """Tip the hand towards the palm by `wrist` degrees."""
    m = arm.pose.bones[f'hand_{s}'].matrix
    turn(arm, f'hand_{s}', m.col[2].xyz, wrist * (-1 if s == 'L' else 1))


def chest(arm):
    return arm.pose.bones['spine_03'].matrix.translation.copy()


def guard(arm, crouch=.245, hood_=1.0):
    """The coil: pelvis low and turned away, the spine winds back to the front, the head hangs
    level in front of the lead claw; the rear claw waits beside the jaw."""
    clear(arm)
    pose(arm, {'hips': (0, 0, 0, (-.06, .0, -crouch))})
    turn(arm, 'hips', (0, 0, 1), -46)
    turn(arm, 'hips', (0, 1, 0), 16)
    for b, k in (('spine_01', 6), ('spine_02', 9), ('spine_03', 10)):
        turn(arm, b, (0, 0, 1), 5)
        turn(arm, b, (0, 1, 0), k)
    turn(arm, 'neck', (0, 0, 1), 12)
    turn(arm, 'neck', (0, 1, 0), -22)
    turn(arm, 'head', (0, 0, 1), 14)
    turn(arm, 'head', (0, 1, 0), -14)
    turn(arm, 'clavicle_L', (0, 0, 1), -6)
    leg(arm, 'L', .40, .13, -8, knee=(1.0, .35, .5))
    leg(arm, 'R', -.36, -.20, -62, lift=.012, knee=(.55, .75, .4))
    c = chest(arm)
    claw(arm, 'L', c + Vector((.57, .15, .10)), c + Vector((.10, .75, -.85)), (.25, .55, .8), .40)
    claw(arm, 'R', c + Vector((.34, -.30, .02)), c + Vector((-.55, -.9, -.6)), (.35, -.85, .4), .50)
    bend(arm, 26, 'L')
    bend(arm, 18, 'R')
    pauldrons(arm)
    hood(arm, hood_)
    jaw(arm, 6)
    tail(arm, (6, 10, 4, -8, -16, -16, -12, -10), (-10, -12, 6, 20, 24, 22, 16, 10))
    update()


def open_guard(arm):
    """Upright and open: shows chest and waist."""
    clear(arm)
    pose(arm, {'hips': (0, 0, 0, (-.02, 0, -.10))})
    turn(arm, 'hips', (0, 0, 1), -18)
    turn(arm, 'hips', (0, 1, 0), 6)
    for b in ('spine_01', 'spine_02', 'spine_03'):
        turn(arm, b, (0, 1, 0), 3)
    leg(arm, 'L', .26, .15, 0)
    leg(arm, 'R', -.26, -.20, -40, lift=.01, knee=(.7, .55, .4))
    c = chest(arm)
    claw(arm, 'L', c + Vector((.34, .42, -.12)), c + Vector((-.4, 1.0, -.7)), (.2, .9, .3), .3)
    claw(arm, 'R', c + Vector((.24, -.50, -.20)), c + Vector((-.5, -1.0, -.5)), (.2, -.9, .3), .3)
    pauldrons(arm)
    hood(arm, .55)
    tail(arm, (0,) * 8, (6, 8, 8, 0, -8, -10, -8, -6))
    update()


def punch(arm):
    """The bite: rear claw at full stretch, 1.42 m, fang out, hood flat against the neck."""
    clear(arm)
    pose(arm, {'hips': (0, 0, 0, (.12, 0, -.19))})
    turn(arm, 'hips', (0, 0, 1), 34)
    turn(arm, 'hips', (0, 1, 0), 12)
    for b in ('spine_01', 'spine_02', 'spine_03'):
        turn(arm, b, (0, 0, 1), 9)
        turn(arm, b, (0, 1, 0), 6)
    turn(arm, 'neck', (0, 0, 1), -28)
    turn(arm, 'head', (0, 0, 1), -30)
    turn(arm, 'neck', (0, 1, 0), -10)
    turn(arm, 'head', (0, 1, 0), -16)
    leg(arm, 'L', .48, .16, 2, knee=(1, .30, .2))
    leg(arm, 'R', -.40, -.14, 8, lift=.060, knee=(1, -.1, .1))
    c = chest(arm)
    claw(arm, 'R', c + Vector((1.2, .02, .17)), c + Vector((.3, -.8, -.4)), (0, -.25, 1), .22, 4)
    claw(arm, 'L', c + Vector((.18, .38, .12)), c + Vector((-.40, .95, -.9)), (.35, .85, .2), .6)
    bend(arm, 14, 'R')
    pauldrons(arm)
    fang(arm, 'R', 1)
    hood(arm, (.75, .85, .9))
    jaw(arm, 24)
    tail(arm, (-10, -8, -8, -6, -4, -2, 0, 0), (4, 8, 8, 4, -4, -10, -12, -12))
    update()


def kick(arm):
    """High front kick with the rear leg, 1.42 m; the tail is the counterweight."""
    clear(arm)
    pose(arm, {'hips': (0, 0, 0, (-.05, 0, -.05))})
    turn(arm, 'hips', (0, 0, 1), 14)
    turn(arm, 'hips', (0, 1, 0), -26)
    for b in ('spine_01', 'spine_02', 'spine_03'):
        turn(arm, b, (0, 1, 0), 0)
        turn(arm, b, (0, 0, 1), -7)
    turn(arm, 'neck', (0, 1, 0), 10)
    turn(arm, 'head', (0, 1, 0), 12)
    leg(arm, 'L', -.03, .10, 14)
    h = arm.pose.bones['thigh_R'].head.copy()
    ik(arm, 'thigh_R', 'shin_R', Vector((h.x + .74, -.09, 1.33)), h + Vector((.3, -.1, 1.2)))
    d = (arm.pose.bones['foot_R'].head - arm.pose.bones['shin_R'].head).normalized()
    up = Vector((0, 0, 1)) - d * d.z
    aim(arm, 'foot_R', up.normalized() * .85 + d * .45, -d)
    aim(arm, 'toe_R', up.normalized() * .92 + d * .20, -d)
    c = chest(arm)
    claw(arm, 'L', c + Vector((.36, .34, .14)), c + Vector((-.05, .95, -.7)), (.4, .8, .1), .5)
    claw(arm, 'R', c + Vector((-.14, -.52, -.12)), c + Vector((-.75, -.55, -.2)), (.1, -.95, .1), .5)
    pauldrons(arm)
    hood(arm, .8)
    tail(arm, (24, 14, 4, -4, -10, -14, -14, -10), (0, -4, -8, -8, -4, 4, 8, 8))
    update()


def crouch(arm):
    """Deep duck, chest over the lead knee."""
    clear(arm)
    pose(arm, {'hips': (0, 0, 0, (-.02, 0, -.40))})
    turn(arm, 'hips', (0, 0, 1), -34)
    turn(arm, 'hips', (0, 1, 0), 28)
    for b in ('spine_01', 'spine_02', 'spine_03'):
        turn(arm, b, (0, 1, 0), 9)
    turn(arm, 'neck', (0, 1, 0), -24)
    turn(arm, 'head', (0, 1, 0), -24)
    turn(arm, 'head', (0, 0, 1), 26)
    leg(arm, 'L', .34, .16, 0, knee=(1, .4, .3))
    leg(arm, 'R', -.46, -.20, -30, lift=.075, knee=(1, .55, -.2))
    c = chest(arm)
    claw(arm, 'L', c + Vector((.56, .24, -.02)), c + Vector((.15, .85, -.6)), (.45, .75, .15), .45)
    claw(arm, 'R', c + Vector((.36, -.34, -.04)), c + Vector((-.3, -1.0, -.3)), (.30, -.90, .15), .5)
    pauldrons(arm)
    hood(arm, .0)
    tail(arm, (34, 24, 8, -8, -14, -16, -14, -10), (-8, -8, -4, 6, 14, 18, 16, 12))
    update()


def solve(arm):
    """The driven bones as the runtime computes them: kneecap, twist, actuators."""
    rig.update()
    pb = arm.pose.bones
    loc = lambda n: (pb[n].parent.matrix @ (pb[n].parent.bone.matrix_local.inverted() @ pb[n].bone.matrix_local)).inverted() @ pb[n].matrix
    for s in 'LR':
        q = loc('shin_' + s).to_quaternion()
        pb['kneecap_' + s].rotation_quaternion = Quaternion().slerp(q, .5)
        for p, c in (('upperarm', 'forearm'), ('forearm', 'hand'), ('thigh', 'shin'), ('shin', 'foot')):
            q = loc(f'{c}_{s}').to_quaternion()
            w = Quaternion((q.w, 0, q.y, 0))
            pb[f'{p}_twist_{s}'].rotation_quaternion = Quaternion().slerp(w.normalized(), .5) if w.magnitude > 1e-6 else Quaternion()
    rig.update()
    for n in rig.ACTS:
        for s in 'LR':
            x, y = (pb[f'act_{n}_{s}_{e}'] for e in 'ab')
            p, q = x.head.copy(), y.head.copy()
            for b, d in ((x, q - p), (y, p - q)):
                rig.aim(arm, b.name, d, b.matrix.col[2].xyz)


POSES = dict(rest=clear, open=open_guard, guard=guard, shut=lambda a: guard(a, hood_=0.0), punch=punch, kick=kick, crouch=crouch)
