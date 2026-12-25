"""FROST, the sentinel. Contract entry points: skeleton(), PALETTE, build(S).

    v2/tools/blender.sh v2/art/robots/frost/make.py            full export
    v2/tools/blender.sh v2/art/robots/frost/preview.py OUT ... source previews
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from forms import *
import base
from forms import PALETTE            # noqa: F401  part of the contract
import trunk as T
import arms as A_
import legs as L_
from kit import rig as _rig

_rig.ACTS['yoke'] = ('hips', 'spine_03')                     # front pair of rams: the cabinet stands on four
for _s in 'LR':
    for _e, _p in zip('ab', _rig.ACTS['yoke']):
        _rig.HIERARCHY.append((f'act_yoke_{_s}_{_e}', _p)), _rig.PARENT.__setitem__(f'act_yoke_{_s}_{_e}', _p)

UA, FA, TH, SH = .300, .310, .395, .390
# pivot distances over all 82 clips (check.py prints them), with a little to spare
base.REACH.update(shoulder=(.142, .505), elbow=(.290, .360), waist=(.120, .385), yoke=(.150, .408), knee=(.146, .330), ankle=(.120, .342))


def skeleton():
    acts = {'shoulder': ((-.120, .150, .165), (-.060, .010, UA * .46)),
            'elbow': ((-.084, 0, UA * .30), (-.106, 0, FA * .24)),
            'waist': ((-.106, .158, .010), (-.120, .180, .030)),
            'yoke': ((.076, .172, .010), (.092, .190, .020)),
            'knee': ((-.096, 0, TH * .36), (-.098, 0, SH * .20)),
            'ankle': ((-.090, 0, SH * .46), (-.108, 0, -.020))}
    Z = (0, 0, 1)
    F = M((0, .285, 1.580), (A_.TILT, 0, 0))
    w = F @ A_.WHEEL
    sec_ = [('x_crest_01', 'head', T.CREST[0], T.CREST[0] + Vector((-.02, 0, .08)), (1, 0, 0)),
            ('x_crest_02', 'head', T.CREST[1], T.CREST[1] + Vector((-.04, 0, .10)), (1, 0, 0)),
            ('x_crest_03', 'head', T.CREST[2], T.CREST[2] + Vector((-.08, 0, .10)), (1, 0, 0)),
            ('x_valve_L', 'pauldron_L', w, w + F.to_3x3() @ Vector((0, .06, 0)), Z),
            ('x_shutter_01', 'head', T.LID, T.LID + Vector((0, 0, -.03)), (1, 0, 0)),
            ('x_rope_01', 'hips', T.TAG, T.TAG + Vector((0, 0, -.10)), (1, 0, 0))]
    return Skeleton(secondary=sec_, acts=acts, ankle=.135, shin=SH, thigh=TH, hip_w=.150, foot_w=.196, knee_x=.012, toe_x=.150, toe_z=.044, toe_len=.125,
                    pelvis=.050, spine_1=.080, spine_2=.080, spine_3=.085, chest=.440, neck=.065, head=.240, head_x=.022,
                    shoulder_w=.285, shoulder_z=.365, clav_y=.110, upperarm=UA, forearm=FA, palm=.128, finger=.158, finger_spread=.0480, thumb=.138)


HOAR = {('arm_L', False): ((3.6, .80, .024), (3.05, .92, .015), (4.2, .95, .017)), ('arm_L', True): ((3.6, .8, .018),), ('leg_L', False): ((3.9, .85, .020), (4.4, 1.0, .014)), ('head', False): ((2.75, .85, .018), (3.3, .95, .013))}


def damage(r, S):
    sj, hj, n = S.head('upperarm_L'), S.head('thigh_L'), S.head('neck')

    def put(name, bone, xf, size, seed, fn):
        with coarse(*((40, .7) if fn == r.cap else (36, .80))):
            g = torn(*size, seed, name.split('_')[0], fn == r.cap)
            for i, (a, o, q) in enumerate(HOAR.get((name, fn == r.cap), ())):            # the cold line tore too: hoar and frozen spill at its root
                a += seed
                g.add(rime(q, q * .8, q * .62, 90 + i, n=None if Q.radial >= 1 else 7), None, None, M((o * size[0] * math.cos(a), o * size[0] * math.sin(a), -.004)))
            fn(name, bonded(g.xf(xf), bone))
    put('arm_L', 'clavicle_L', M((0, sj.y - .050, sj.z), (-90, 0, 0)), (.084, .084), 3, r.wound)
    put('leg_L', 'hips', M((0, hj.y + .024, hj.z), (-94, 0, 0)), (.078, .078), 5, r.wound)
    put('head', 'spine_03', M(n + Vector((.010, 0, .006))), (.078, .070), 8, r.wound)
    put('arm_L', 'upperarm_L', look(sj + Vector((0, .006, -.002)), (0, -1, .35)), (.062, .062), 11, r.cap)
    put('leg_L', 'thigh_L', look(hj + Vector((0, -.004, .012)), (0, -.45, 1)), (.066, .064), 13, r.cap)
    put('head', 'head', M(S.head('head') + Vector((.010, 0, .012)), (180, 0, 0)), (.066, .050), 17, r.cap)


def build(S, cls=Robot):
    r = cls("frost", S)
    r.lofts = {}
    T.trunk(r, S), A_.arms(r, S), L_.legs(r, S), damage(r, S)
    return r
