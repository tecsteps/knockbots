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


FOLLOW = .40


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


def thumb(arm, s):
    """The thumb clamps the closed index finger from the outside, its tip on the middle finger."""
    m = arm.pose.bones[f'hand_{s}'].matrix
    k = 1 if s == 'L' else -1
    ax = lambda v: (m.col[2].xyz * v[0] + m.col[0].xyz * v[1] * k + m.col[1].xyz * v[2]).normalized()
    for n, d, pad in THUMB:
        aim(arm, f'thumb_{n:02d}_{s}', ax(d), ax(pad))


# directions in the hand (index side, palm, along the hand) of each thumb bone and of its pad
THUMB = ((1, (.80, .35, .48), (-.5, .3, .7)), (2, (.02, .80, .60), (-1, 0, .1)), (3, (-.74, .62, .26), (-.55, -.80, .20)))


def fist(arm, s, target, pole, back, wrist=0.0):
    """Arm to a wrist target; `back`: where the back of the hand faces."""
    ik(arm, f'upperarm_{s}', f'forearm_{s}', target, pole)
    p = arm.pose.bones
    d = (p[f'hand_{s}'].head - p[f'forearm_{s}'].head).normalized()
    # local Z is the thumb side; the back of the hand is -X on the left, +X on the right
    b = Vector(back)
    b = (b - d * b.dot(d)).normalized()
    z = b.cross(d) if s == 'R' else d.cross(b)
    aim(arm, f'hand_{s}', d, z)
    fa = p[f'forearm_{s}']                       # half of the roll goes into the forearm
    z0 = fa.matrix.col[2].xyz
    aim(arm, f'forearm_{s}', d, z0 * .5 + z * .5)
    aim(arm, f'hand_{s}', d, z)
    grip(arm, s, 1.0)
    thumb(arm, s)


def hand(arm, s, target, pole, back, close=.35, spread=5.0):
    """Arm to a wrist target with the hand open."""
    fist(arm, s, target, pole, back)
    for n in ('thumb', 'index', 'middle', 'ring', 'pinky'):
        for i in (1, 2, 3):
            arm.pose.bones[f'{n}_{i:02d}_{s}'].matrix_basis.identity()
    grip(arm, s, close, spread)


def upright(arm, yaw=0.0, crouch=.045, x=.0, pitch=2.0, look=(0, 0)):
    """The cupboard: trunk in one piece, turned as a whole over square feet. Only the head tilts."""
    clear(arm)
    pose(arm, {'hips': (0, 0, 0, (x, 0, -crouch))})
    turn(arm, 'hips', (0, 0, 1), yaw * .45)
    turn(arm, 'spine_01', (0, 0, 1), yaw * .55)
    turn(arm, 'spine_01', (0, 1, 0), pitch)
    turn(arm, 'neck', (0, 1, 0), look[0] * .4)
    turn(arm, 'head', (0, 1, 0), look[0] * .6)
    turn(arm, 'head', (0, 0, 1), look[1] - yaw * .8)


def at(arm, x, y, z):
    """Point in the frame of the chest, world axes turned with it."""
    m = arm.pose.bones['spine_03'].matrix @ arm.pose.bones['spine_03'].bone.matrix_local.inverted()
    q = arm.pose.bones['spine_03'].bone.head_local
    return m @ (q + Vector((x, y, z)))


def stance(arm):
    """Standing on duty: feet square, both elbows at the same right angle, fists low in front."""
    upright(arm, -16, .055, .0, 3)
    leg(arm, 'L', .15, .235, 4, knee=(1.0, .20, .4))
    leg(arm, 'R', -.15, -.235, -20, knee=(.9, .30, .4))
    fist(arm, 'L', at(arm, .36, .40, .010), at(arm, -.5, .85, -.7), (.10, .95, .25))
    fist(arm, 'R', at(arm, .36, -.40, .010), at(arm, -.5, -.85, -.7), (.10, -.95, .25))
    pauldrons(arm)
    update()


def write(arm):
    """Left forearm held level as a desk, right index on it: noted."""
    upright(arm, -8, .040, .0, 2, (20, 14))
    leg(arm, 'L', .13, .225, 4, knee=(1.0, .20, .4))
    leg(arm, 'R', -.12, -.225, -18, knee=(.9, .30, .4))
    fist(arm, 'L', at(arm, .43, .080, .080), at(arm, .1, .9, -.6), (.35, -.1, 1))
    hand(arm, 'R', at(arm, .44, -.115, .245), at(arm, -.2, -.95, -.5), (-.2, -.7, .7), .85)
    for i in (1, 2, 3):
        arm.pose.bones[f'index_{i:02d}_R'].matrix_basis.identity()
    pauldrons(arm)
    update()


def guard(arm, crouch=.12):
    """Two square forearms side by side: a closed shutter."""
    upright(arm, -12, crouch, -.03, 9, (6, 0))
    leg(arm, 'L', .20, .235, 4, knee=(1.0, .25, .4))
    leg(arm, 'R', -.24, -.235, -24, knee=(.8, .5, .4))
    fist(arm, 'L', at(arm, .40, .125, .46), at(arm, .55, .55, -.9), (.75, .55, 0))
    fist(arm, 'R', at(arm, .40, -.125, .46), at(arm, .55, -.55, -.9), (.75, -.55, 0))
    pauldrons(arm)
    update()


def punch(arm):
    """Full rear cross at contact, chest height 1.42 m: the push runs from the ball of the rear foot
    through hip and shoulder; the head sits low behind the punching shoulder, the lead fist at the jaw."""
    clear(arm)
    pose(arm, {'hips': (0, 0, 0, (.12, 0, -.17))})
    turn(arm, 'hips', (0, 0, 1), 40)
    turn(arm, 'hips', (0, 1, 0), 11)
    for b in ('spine_01', 'spine_02', 'spine_03'):
        turn(arm, b, (0, 0, 1), 9)
        turn(arm, b, (0, 1, 0), 5)
    turn(arm, 'neck', (0, 0, 1), -32)
    turn(arm, 'head', (0, 0, 1), -32)
    turn(arm, 'neck', (0, 1, 0), -6)
    turn(arm, 'head', (0, 1, 0), -14)
    leg(arm, 'L', .47, .19, 4, knee=(1, .32, .2))
    turn(arm, 'clavicle_R', (1, 0, 0), -8)
    leg(arm, 'R', -.34, -.15, 14, lift=.070, knee=(1, -.1, .1))
    c = arm.pose.bones['spine_03'].matrix.translation.copy()
    fist(arm, 'R', c + Vector((1.2, .00, .17)), c + Vector((.3, -.8, -.4)), (0, -.35, 1))
    fist(arm, 'L', c + Vector((.24, .46, .30)), c + Vector((-.40, .95, -.9)), (.45, .85, .1))
    pauldrons(arm)


def kick(arm):
    """High front kick with the rear leg, 1.42 m: the pelvis is over the standing foot, the
    trunk leans back against the weight of the leg."""
    clear(arm)
    pose(arm, {'hips': (0, 0, 0, (-.05, 0, -.045))})
    turn(arm, 'hips', (0, 0, 1), 14)
    turn(arm, 'hips', (0, 1, 0), -26)
    for b in ('spine_01', 'spine_02', 'spine_03'):
        turn(arm, b, (0, 1, 0), -1)
        turn(arm, b, (0, 0, 1), -7)
    turn(arm, 'neck', (0, 1, 0), 10)
    turn(arm, 'head', (0, 1, 0), 12)
    leg(arm, 'L', -.03, .13, 14)
    h = arm.pose.bones['thigh_R'].head.copy()
    t = Vector((h.x + .69, -.10, 1.33))
    ik(arm, 'thigh_R', 'shin_R', t, h + Vector((.3, -.1, 1.2)))
    d = (arm.pose.bones['foot_R'].head - arm.pose.bones['shin_R'].head).normalized()
    up = Vector((0, 0, 1)) - d * d.z
    aim(arm, 'foot_R', up.normalized() * .85 + d * .45, -d)
    aim(arm, 'toe_R', up.normalized() * .92 + d * .20, -d)
    c = arm.pose.bones['spine_03'].matrix.translation.copy()
    fist(arm, 'L', c + Vector((.44, .36, .26)), c + Vector((-.05, .95, -.7)), (.4, .8, .1))
    fist(arm, 'R', c + Vector((-.10, -.62, .02)), c + Vector((-.75, -.55, -.2)), (.1, -.95, .1))
    pauldrons(arm)


def crouch(arm):
    """Deep duck: rear knee low over the floor. The rear heel lifts by 40 degrees, shared by the
    toe hinge and the ankle; the hinge never goes past 50."""
    clear(arm)
    pose(arm, {'hips': (0, 0, 0, (.01, 0, -.275))})
    turn(arm, 'hips', (0, 0, 1), -22)
    turn(arm, 'hips', (0, 1, 0), 27)
    for b in ('spine_01', 'spine_02', 'spine_03'):
        turn(arm, b, (0, 1, 0), 7)
    turn(arm, 'neck', (0, 1, 0), -16)
    turn(arm, 'head', (0, 1, 0), -18)
    turn(arm, 'head', (0, 0, 1), 18)
    leg(arm, 'L', .30, .18, 2, knee=(1, .35, .2))
    leg(arm, 'R', -.62, -.23, -14, lift=.098, knee=(1, .25, -.3))
    c = arm.pose.bones['spine_03'].matrix.translation.copy()
    fist(arm, 'L', c + Vector((.64, .40, .12)), c + Vector((.15, .75, -.9)), (.45, .75, .15))
    fist(arm, 'R', c + Vector((.50, -.50, .08)), c + Vector((0, -1.0, -.5)), (.30, -.90, .15))
    pauldrons(arm)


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


POSES = dict(rest=clear, stance=stance, write=write, guard=guard, punch=punch, kick=kick, crouch=crouch)
