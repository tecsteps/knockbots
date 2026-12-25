"""VIPER, the cobra. Contract entry points: skeleton(), PALETTE, build(S).

    v2/tools/blender.sh v2/art/robots/viper/make.py            full export
    v2/tools/blender.sh v2/art/robots/viper/preview.py OUT ... source previews
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from forms import *
from forms import PALETTE            # noqa: F401  part of the contract
from scales import Fan
import trunk
import limbs

UA, FA, TH, SH, ANK = .308, .300, .428, .422, .112
TAIL = [(.150, -36), (.158, -52), (.158, -58), (.150, -46), (.145, -28), (.138, -11), (.130, 2), (.150, 12)]     # length, pitch


def skeleton():
    hip = ANK + SH + TH
    z3 = hip + .048 + .082 + .096 + .108
    zn = z3 + .292
    p, sec_ = Vector((-.078, 0, hip + .028)), []
    for i, (l, a) in enumerate(TAIL):
        q = p + Vector((-math.cos(math.radians(a)), 0, math.sin(math.radians(a)))) * l
        sec_.append((f'x_tail_{i + 1:02d}', 'hips' if i == 0 else f'x_tail_{i:02d}', p, q, (0, 0, 1)))
        p = q
    fan = Fan(zn + .112)
    for i, a in enumerate(Fan.RIB):
        o, t = (Vector(fan.point(a, r)[0]) for r in (0.0, .10))
        sec_.append((f'x_hood_{i + 1:02d}_L', 'neck', o, t))
    sj = Vector((0, .212, z3 + .208))
    q = math.radians(32)
    d, out = Vector((0, math.sin(q), -math.cos(q))), Vector((0, math.cos(q), math.sin(q)))
    f0 = sj + d * (UA + FA * .27) + out * .050
    sec_.append(('x_fang_L', 'forearm_L', f0, f0 + d * .12))
    acts = {'shoulder': ((-.072, .118, .100), (-.042, .006, UA * .40)),
            'elbow': ((-.052, 0, UA * .34), (-.056, 0, FA * .19)),
            'waist': ((-.040, .078, .016), (-.052, .098, .012)),
            'knee': ((-.058, 0, TH * .42), (-.060, 0, SH * .13)),
            'ankle': ((-.052, 0, SH * .54), (-.062, 0, .006))}
    return Skeleton(secondary=sec_, acts=acts, ankle=ANK, shin=SH, thigh=TH, hip_w=.104, foot_w=.122, knee_x=.012, toe_x=.112, toe_z=.034, toe_len=.082,
                    pelvis=.048, spine_1=.082, spine_2=.096, spine_3=.108, chest=.292, neck=.112, head=.190, head_x=.044,
                    shoulder_w=.212, shoulder_z=.208, clav_y=.050, upperarm=UA, forearm=FA, palm=.104, finger=.122, finger_spread=.0275, thumb=.098)


def damage(r, S):
    sj, hj, n = S.head('upperarm_L'), S.head('thigh_L'), S.head('neck')

    def put(name, bone, xf, size, seed, fn):
        with coarse(*((40, .7) if fn == r.cap else (30, .9))):
            fn(name, bonded(torn(*size, seed, name.split('_')[0], fn == r.cap).xf(xf), bone))
    put('arm_L', 'clavicle_L', M((0, sj.y + .004, sj.z), (-90, 0, 0)), (.046, .052), 23, r.wound)
    put('leg_L', 'hips', M((0, hj.y + .002, hj.z - .008), (-150, 0, 0)), (.048, .044), 25, r.wound)
    put('head', 'neck', M(S.head('head') + Vector((-.026, 0, .016)), (0, 14, 0)), (.046, .052), 28, r.wound)
    put('arm_L', 'upperarm_L', look(sj + Vector((0, .006, -.002)), (0, -1, .35)), (.040, .044), 31, r.cap)
    put('leg_L', 'thigh_L', look(hj + Vector((0, -.004, .010)), (0, -.45, 1)), (.046, .046), 33, r.cap)
    put('head', 'head', M(S.head('head') + Vector((-.020, 0, .022)), (180, 0, 0)), (.044, .040), 37, r.cap)


def marks(r):
    """Service lettering, small and only where a mechanic looks for it."""
    L = r.lofts
    r.decal(stencil(L['f'], .33, .662, 'VENOM LINE', .0095, .0124, rot=90), 'forearm_L', both=True)
    r.decal(stencil(L['hip'], .52, .50, 'KG 210', .0150, .0095, rot=0), 'hips', both=True)
    r.decal(stencil(L['c'], .625, .175, 'VIPER', .0125, .0170), 'spine_03')
    r.decal(stencil(L['p'], .66, .30, '04', .0300, .0110, rot=0), 'pauldron_L', both=True)


def build(S, cls=Robot):
    r = cls("viper", S)
    r.lofts = {}
    trunk.trunk(r, S), limbs.limbs(r, S), damage(r, S), marks(r)
    return r
