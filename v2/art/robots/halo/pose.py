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


def thumb(arm, s):
    """The thumb clamps the closed index finger from the outside, its tip on the middle finger."""
    m = arm.pose.bones[f'hand_{s}'].matrix
    k = 1 if s == 'L' else -1
    ax = lambda v: (m.col[2].xyz * v[0] + m.col[0].xyz * v[1] * k + m.col[1].xyz * v[2]).normalized()
    for n, d, pad in THUMB:
        aim(arm, f'thumb_{n:02d}_{s}', ax(d), ax(pad))


# directions in the hand (index side, palm, along the hand) of each thumb bone and of its pad
THUMB = ((1, (.80, .35, .48), (-.5, .3, .7)), (2, (.02, .80, .60), (-1, 0, .1)), (3, (-.74, .62, .26), (-.55, -.80, .20)))


def fist(arm, s, target, pole, back, close=.9):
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
    grip(arm, s, close)
    if close > .85:
        thumb(arm, s)


def stance(arm, crouch=.070):
    """HALO's own stance: upright on the balls of the feet, hands open and low, chin up."""
    clear(arm)
    pose(arm, {'hips': (0, 0, 0, (.0, -.01, -crouch))})
    turn(arm, 'hips', (0, 0, 1), -30)
    for b in ('spine_01', 'spine_02', 'spine_03'):
        turn(arm, b, (0, 0, 1), 1)
        turn(arm, b, (0, 1, 0), 1.0)
    turn(arm, 'neck', (0, 0, 1), 12)
    turn(arm, 'head', (0, 0, 1), 13)
    turn(arm, 'head', (0, 1, 0), 3)
    leg(arm, 'L', .27, .115, -8, lift=.040, knee=(1, .10, .2))
    leg(arm, 'R', -.23, -.14, -42, lift=.050, knee=(.8, .30, .3))
    c = arm.pose.bones['spine_03'].matrix.translation.copy()
    fist(arm, 'L', c + Vector((.43, .27, .02)), c + Vector((-.05, .60, -.60)), (.25, .75, .55), .30)
    fist(arm, 'R', c + Vector((.24, -.40, -.13)), c + Vector((-.45, -.60, -.45)), (.35, -.85, .25), .30)
    pauldrons(arm)
    update()


def guard(arm, crouch=.125):
    """Boxing guard, left lead: weight forward, back rounded, chin behind the gloves, lens free."""
    clear(arm)
    pose(arm, {'hips': (0, 0, 0, (-.03, 0, -crouch))})
    turn(arm, 'hips', (0, 0, 1), -26)
    turn(arm, 'hips', (0, 1, 0), 6)
    for b in ('spine_01', 'spine_02', 'spine_03'):
        turn(arm, b, (0, 0, 1), -3.5)
        turn(arm, b, (0, 1, 0), 5.5)
    turn(arm, 'neck', (0, 0, 1), 12)
    turn(arm, 'neck', (0, 1, 0), -4)
    turn(arm, 'head', (0, 0, 1), 14)
    turn(arm, 'head', (0, 1, 0), -8)
    turn(arm, 'clavicle_L', (1, 0, 0), 5)
    turn(arm, 'clavicle_R', (1, 0, 0), -5)
    leg(arm, 'L', .34, .15, -6)
    leg(arm, 'R', -.32, -.22, -50, lift=.020, knee=(.7, .55, .4))
    c = arm.pose.bones['spine_03'].matrix.translation.copy()
    fist(arm, 'L', c + Vector((.62, .33, .27)), c + Vector((.15, .80, -.80)), (.45, .75, .15))
    fist(arm, 'R', c + Vector((.44, -.47, .27)), c + Vector((-.05, -1.0, -.75)), (.30, -.90, .15))
    pauldrons(arm)
    update()


def open_guard(arm):
    """Guard with the fists apart: shows chest and waist."""
    guard(arm)
    c = arm.pose.bones['spine_03'].matrix.translation.copy()
    fist(arm, 'L', c + Vector((.47, .42, .20)), c + Vector((.0, 1.1, -.55)), (.35, .85, .15))
    fist(arm, 'R', c + Vector((.12, -.52, .06)), c + Vector((-.45, -.9, -.4)), (.20, -.95, .15))
    pauldrons(arm)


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


POSES = dict(stance=stance, rest=clear, open=open_guard, guard=guard, punch=punch, kick=kick, crouch=crouch)

# ----------------------------------------------------------------------- wings
W_REST, W_OPEN, W_FOLD = (79., 64., 50., 37., 25., 14.), (152., 131., 110., 89., 68., 47.), (17., 14.5, 12., 9.5, 7., 4.5)
SPLAY = 24.0


def wing(arm, k=0.0, splay=None, tilt=0.0, sides='LR', lag=0.0):
    """k: -1 folded, 0 rest (a mantle), 1 open. splay: degrees between the wing plane and straight back,
    90 = flat like a sail across the back. Call it last: it only sets x_ bones."""
    pb = arm.pose.bones
    splay = SPLAY + 26 * max(k, 0) - 12 * max(-k, 0) if splay is None else splay
    for s in sides:
        q = 1 if s == 'L' else -1
        w = pb['x_wing_' + s]
        w.matrix_basis.identity()
        r = w.bone.matrix_local.to_3x3()
        up = r.inverted() @ Vector((0, 0, 1))
        w.rotation_mode = 'QUATERNION'
        w.rotation_quaternion = Quaternion(up, math.radians(-q * (splay - SPLAY)))
        for i in range(6):
            f = pb[f'x_feather_{i + 1:02d}_{s}']
            kk = max(-1, min(1, k + lag * (i / 5 - .5)))
            a = W_REST[i] + ((W_OPEN[i] - W_REST[i]) * kk if kk > 0 else (W_REST[i] - W_FOLD[i]) * kk)
            sp = math.radians(SPLAY)
            n = Vector((math.sin(sp), q * math.cos(sp), 0))            # outward normal of the wing plane at rest
            f.rotation_mode = 'QUATERNION'
            f.rotation_quaternion = Quaternion(f.bone.matrix_local.to_3x3().inverted() @ n, math.radians(-q * (a - W_REST[i])))
    update()


def early(arm):
    stance(arm)
    wing(arm, .52, 60)


def spread(arm):
    stance(arm)
    wing(arm, 1.0)


def folded(arm):
    stance(arm)
    wing(arm, -1.0)


POSES.update(early=early, spread=spread, folded=folded)


# the four poses that decide what is visible and where shade falls also move the wings
_guard, _kick, _crouch, _open = guard, kick, crouch, open_guard
POSES.update(guard=lambda a: (stance(a), wing(a, 1.0)), kick=lambda a: (_kick(a), wing(a, .5)), crouch=lambda a: (_crouch(a), wing(a, 0)), open=lambda a: (_open(a), wing(a, .35)), punch=lambda a: (punch(a), wing(a, .3)))
