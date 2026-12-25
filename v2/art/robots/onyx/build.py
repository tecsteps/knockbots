"""ONYX, the demon. Contract entry points: skeleton(), PALETTE, build(S).

    v2/tools/blender.sh v2/art/robots/onyx/make.py            full export
    v2/tools/blender.sh v2/art/robots/onyx/preview.py OUT ... source previews
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from forge import *
from forge import PALETTE          # noqa: F401  part of the contract
from arms import arms
from trunk import trunk, STAPLE, ROWS
from head import head
from legs import legs

UA, FA, TH, SH, ANK, HIP_W = .340, .335, .415, .405, .125, .128


def skeleton():
    base = dict(ankle=ANK, shin=SH, thigh=TH, hip_w=HIP_W, foot_w=.168, knee_x=.012, toe_x=.150, toe_z=.036, toe_len=.125,
                pelvis=.045, spine_1=.080, spine_2=.085, spine_3=.095, chest=.345, neck=.060, head=.240, head_x=.118,
                shoulder_w=.290, shoulder_z=.300, clav_y=.080, upperarm=UA, forearm=FA, palm=.125, finger=.190, finger_spread=.0400, thumb=.150)
    acts = {'shoulder': ((-.112, .165, .175), (-.050, .006, UA * .36)),
            'elbow': ((-.074, 0, UA * .32), (-.074, 0, FA * .19)),
            'waist': ((.064, .098, .046), (.070, .116, .050)),
            'knee': ((-.088, 0, TH * .40), (-.084, 0, SH * .22)),
            'ankle': ((-.070, 0, SH * .50), (-.082, 0, .004))}
    P0 = Skeleton(acts=acts, **base)
    c, uz = column([(z, dict(front=f, back=k, left=w, nf=1.86, nb=2.3, x=x)) for z, f, k, w, x in ROWS])
    v = Vector(c.point(uz(1.612), .392, .016))
    sec_ = [('x_vent_L', 'spine_03', v, Vector(c.point(uz(1.350), .420, .016)), (0, 1, 0))]
    F = P0.frame('upperarm_R')
    for i, (z, o) in enumerate(((.012, .160), (.084, .160), (.152, .158))):
        h = F @ Vector((0, -o, z + .008))
        sec_.append((f'x_shoulder_{i + 1:02d}_R', 'pauldron_R' if not i else f'x_shoulder_{i:02d}_R', h, h + F.to_3x3().col[2] * .080, (1, 0, 0)))
    n = STAPLE + Vector((-.026, 0, -.012))
    for i in range(4):
        q = n + Vector((-.004, 0, -.118))
        sec_.append((f'x_mane_{i + 1:02d}', 'spine_03' if not i else f'x_mane_{i:02d}', n, q, (1, 0, 0)))
        n = q
    return Skeleton(secondary=sec_, acts=acts, **base)


def damage(r, S):
    from wound import stump, neck
    sj, hj = S.head('upperarm_L'), S.head('thigh_L')

    def put(name, bone, xf, size, seed, fn):
        with coarse(*((40, .7) if fn == r.cap else (30, .9))):
            fn(name, bonded(stump(*size, seed, name.split('_')[0], fn == r.cap).xf(xf), bone))
    put('arm_L', 'clavicle_L', M((0, sj.y - .004, sj.z), (-90, 0, 0)), (.066, .066), 3, r.wound)
    put('leg_L', 'hips', M((.004, hj.y - .002, hj.z + .002), (-148, 0, 0)), (.074, .072), 5, r.wound)
    with coarse(30, .9):
        r.wound('head', bonded(neck(S), 'spine_03'))
    put('arm_L', 'upperarm_L', look(sj + Vector((0, .006, -.002)), (0, -1, .35)), (.054, .054), 11, r.cap)
    put('leg_L', 'thigh_L', look(hj + Vector((0, -.004, .012)), (0, -.45, 1)), (.060, .058), 13, r.cap)
    put('head', 'head', M(S.head('head') + Vector((-.004, 0, -.040)), (180, 0, 0)), (.050, .050), 17, r.cap)


def build(S, cls=Robot):
    r = cls("onyx", S)
    r.lofts = {}
    trunk(r, S), head(r, S), arms(r, S), legs(r, S)
    if os.environ.get('KB_WOUNDS', '1') == '1':
        damage(r, S)
    return r
