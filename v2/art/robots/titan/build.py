"""TITAN, the recovery tank. Contract entry points: skeleton(), PALETTE, build(S).

    v2/tools/blender.sh v2/art/robots/titan/make.py            full export
    v2/tools/blender.sh v2/art/robots/titan/preview.py OUT ... source previews
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from forms import *
from forms import PALETTE            # noqa: F401  part of the contract
import trunk as T
import arms as A_
import legs as L_
from kit import rig as _rig

_rig.ACTS['yoke'] = ('hips', 'spine_03')                     # his own pair of rams, beside the winch
for _s in 'LR':
    for _e, _p in zip('ab', _rig.ACTS['yoke']):
        _rig.HIERARCHY.append((f'act_yoke_{_s}_{_e}', _p)), _rig.PARENT.__setitem__(f'act_yoke_{_s}_{_e}', _p)

UA, FA, TH, SH = .320, .335, .325, .325


def skeleton():
    z3 = .150 + SH + TH + .070 + .080 + .075 + .075          # 1.100
    acts = {'shoulder': ((-.150, .120, .010), (-.070, .010, UA * .52)),
            'elbow': ((-.092, 0, UA * .30), (-.108, 0, FA * .26)),
            'waist': ((-.160, .110, .000), (-.215, .165, .060)),
            'yoke': ((.085, .212, .045), (.135, .212, .030)),                     # beside the winch, seen from the front: they carry the hull
            'knee': ((-.105, 0, TH * .34), (-.110, 0, SH * .22)),
            'ankle': ((-.098, 0, SH * .46), (-.120, 0, -.030))}
    Z = (0, 0, 1)
    sec_ = [('x_exhaust_L', 'spine_03', T.STACK[0], T.STACK[1], (1, 0, 0)),
            ('x_flap_L', 'x_exhaust_L', T.FLAP, T.FLAP + Vector((-.06, 0, 0)), Z),
            ('x_hatch_L', 'spine_03', T.HATCH, T.HATCH + Vector((-.10, 0, .0)), Z),
            ('x_visor_L', 'head', T.VISOR, T.VISOR + Vector((.05, 0, 0)), Z),
            ('x_brace_L', 'foot_L', L_.BRACE, L_.BRACE + Vector((-.10, 0, 0)), Z),
            ('x_hook_01', 'spine_01', T.HOOK, T.HOOK + Vector((0, 0, -.09)), (1, 0, 0)),
            ('x_beacon_01', 'spine_03', T.BEACON, T.BEACON + Vector((0, 0, .05)), (1, 0, 0))]
    return Skeleton(secondary=sec_, acts=acts, ankle=.150, shin=SH, thigh=TH, hip_w=.168, foot_w=.262, knee_x=.012, toe_x=.190, toe_z=.050, toe_len=.150,
                    pelvis=.070, spine_1=.080, spine_2=.075, spine_3=.075, chest=.445, neck=.045, head=.250, head_x=.085,
                    shoulder_w=.340, shoulder_z=.400, clav_y=.150, upperarm=UA, forearm=FA, palm=.150, finger=.205, finger_spread=.066, thumb=.185)


def damage(r, S):
    sj, hj, n = S.head('upperarm_L'), S.head('thigh_L'), S.head('neck')

    def put(name, bone, xf, size, seed, fn):
        with coarse(*((40, .7) if fn == r.cap else (36, .80))):
            fn(name, bonded(torn(*size, seed, name.split('_')[0], fn == r.cap).xf(xf), bone))
    put('arm_L', 'clavicle_L', M((0, sj.y - .050, sj.z), (-90, 0, 0)), (.092, .092), 3, r.wound)
    put('leg_L', 'hips', M((0, hj.y + .010, hj.z), (-120, 0, 0)), (.078, .078), 5, r.wound)
    put('head', 'spine_03', M(n + Vector((.050, 0, .030))), (.088, .074), 8, r.wound)
    put('arm_L', 'upperarm_L', look(sj + Vector((0, .006, -.002)), (0, -1, .35)), (.066, .066), 11, r.cap)
    put('leg_L', 'thigh_L', look(hj + Vector((0, -.004, .012)), (0, -.45, 1)), (.068, .066), 13, r.cap)
    put('head', 'head', M(S.head('head') + Vector((-.030, 0, .012)), (180, 0, 0)), (.080, .055), 17, r.cap)


def build(S, cls=Robot):
    r = cls("titan", S)
    r.lofts = {}
    T.trunk(r, S), T.head(r, S), A_.arms(r, S), L_.legs(r, S), damage(r, S)
    return r
