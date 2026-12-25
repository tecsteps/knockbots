"""VOLT, the boxer. Contract entry points: skeleton(), PALETTE, build(S).

    v2/tools/blender.sh v2/art/robots/volt/make.py            full export
    v2/tools/blender.sh v2/art/robots/volt/preview.py OUT ... source previews
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from forms import *
from forms import PALETTE            # noqa: F401  part of the contract
from arms import arms, marks
from trunk import trunk
from legs import legs

UA, FA, TH, SH = .285, .300, .390, .390


def skeleton():
    sz, z3 = .284, .140 + SH + TH + .055 + .075 + .080 + .090
    sj = Vector((0, .322, z3 + sz))
    q = math.radians(32)
    d = Vector((0, math.sin(q), -math.cos(q)))
    el = sj + d * UA
    out = Vector((0, math.cos(q), math.sin(q)))
    head_z = z3 + .392 + .044
    eye = Vector((.030 + .130 + .074, 0, head_z + .098))
    rec = el + d * FA * .30 + out * .118
    ant = Vector((-.180, .112, z3 + .350))
    sec_ = [('x_antenna_L', 'spine_03', ant, ant + Vector((0, 0, .12))),
            ('x_recoil_L', 'forearm_L', rec, rec + d * .10),
            ('x_shutter_01', 'head', eye + Vector((0, 0, .055)), eye + Vector((0, 0, .015)), (1, 0, 0)),
            ('x_shutter_02', 'head', eye + Vector((0, 0, -.055)), eye + Vector((0, 0, -.015)), (1, 0, 0))]
    acts = {'shoulder': ((-.100, .170, .100), (-.060, .010, UA * .40)),
            'elbow': ((-.084, 0, UA * .33), (-.094, 0, FA * .20)),
            'waist': ((-.066, .128, .012), (-.100, .166, .020)),
            'knee': ((-.086, 0, TH * .40), (-.086, 0, SH * .115)),
            'ankle': ((-.086, 0, SH * .50), (-.096, 0, -.012))}
    return Skeleton(secondary=sec_, acts=acts, ankle=.140, shin=SH, thigh=TH, hip_w=.150, foot_w=.210, knee_x=.014, toe_x=.176, toe_z=.048, toe_len=.144,
                    pelvis=.055, spine_1=.075, spine_2=.080, spine_3=.090, chest=.392, neck=.044, head=.250, head_x=.030,
                    shoulder_w=.322, shoulder_z=sz, clav_y=.110, upperarm=UA, forearm=FA, palm=.172, finger=.196, finger_spread=.069, thumb=.176)


def damage(r, S):
    sj, hj, n = S.head('upperarm_L'), S.head('thigh_L'), S.head('neck')

    def put(name, bone, xf, size, seed, fn):
        with coarse(*((40, .7) if fn == r.cap else (30, .9))):
            fn(name, bonded(torn(*size, seed, name.split('_')[0], fn == r.cap).xf(xf), bone))
    put('arm_L', 'clavicle_L', M((0, sj.y + .010, sj.z), (-90, 0, 0)), (.066, .070), 3, r.wound)
    put('leg_L', 'hips', M((0, hj.y + .010, hj.z), (-120, 0, 0)), (.072, .075), 5, r.wound)
    put('head', 'spine_03', M(n + Vector((0, 0, .006))), (.070, .070), 8, r.wound)
    put('arm_L', 'upperarm_L', look(sj + Vector((0, .006, -.002)), (0, -1, .35)), (.054, .060), 11, r.cap)
    put('leg_L', 'thigh_L', look(hj + Vector((0, -.004, .012)), (0, -.45, 1)), (.062, .062), 13, r.cap)
    put('head', 'head', M(S.head('head') + Vector((-.006, 0, .012)), (180, 0, 0)), (.062, .055), 17, r.cap)


def build(S, cls=Robot):
    r = cls("volt", S)
    r.lofts = {}
    trunk(r, S), arms(r, S), legs(r, S), marks(r, S), damage(r, S)
    return r
