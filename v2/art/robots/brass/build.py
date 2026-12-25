"""BRASS, the steam boiler. Contract entry points: skeleton(), PALETTE, build(S).

    v2/tools/blender.sh v2/art/robots/brass/make.py            full export
    v2/tools/blender.sh v2/art/robots/brass/preview.py OUT ... source previews
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from forms import *
from forms import PALETTE            # noqa: F401  part of the contract
import trunk as T
from arms import arms, BIG
from legs import legs
import arms as A_
import legs as L_
import base as BASE_

UA, FA, TH, SH = .280, .310, .345, .340


def skeleton():
    hz = .135 + SH + TH
    z3, sz = hz + .045 + .060 + .065 + .070, .380
    sj = Vector((0, .335, z3 + sz))
    q = math.radians(32)
    d, out = Vector((0, math.sin(q), -math.cos(q))), Vector((0, math.cos(q), math.sin(q)))
    el = sj + d * UA
    head_z = z3 + .540 + .072
    ga, gb = T.gauge_frames(None)
    n = lambda m: m.to_3x3().col[2].normalized()
    e = Vector((.002, 0, head_z)) + T.EYE
    ed = T.EYE_D
    xh = el + d * FA * .60 + out * .150
    B = T.boiler_loft()
    dz = T.zu(1.140)
    dp = Vector(B.point(dz, 0, 0)) + Vector((.080, -.1240, .030))
    vp, vn = Vector(B.point(T.zu(1.150), .160, .008)), Vector(B.normal(T.zu(1.150), .160))
    Z = (0, 0, 1)
    stack = lambda s: (T.stack_axis(s)[0] + T.stack_axis(s)[1] * .030, T.stack_axis(s)[0] + T.stack_axis(s)[1] * .130)
    sec_ = [('x_gauge_L', 'spine_03', ga.translation, ga.translation + n(ga) * .06, Z),
            ('x_gauge_R', 'spine_03', gb.translation, gb.translation + n(gb) * .04, Z),
            ('x_flywheel', 'spine_03', T.FLY, T.FLY + Vector((0, .08, 0)), (1, 0, 0)),
            ('x_crosshead_L', 'forearm_L', xh, xh + d * .08),
            ('x_valve_01', 'spine_03', dp, dp + Vector((.05, 0, 0)), Z),
            ('x_valve_02', 'spine_03', vp + vn * .104, vp + vn * .154, Z),
            ('x_lid_L', 'head', e, e + ed * .05, Z),
            ('x_stack_L', 'spine_03', *stack(1), (1, 0, 0))]                       # the chimneys rattle on their elbows
    acts = {'shoulder': ((-.225, .262, .070), (-.100, .000, UA * .27)),
            'elbow': ((-.106, 0, UA * .32), (-.116, 0, FA * .23)),
            'waist': ((-.078, .128, -.026), (-.186, .222, -.062)),
            'knee': ((-.128, 0, TH * .42), (-.110, 0, SH * .17)),
            'ankle': ((-.104, 0, SH * .50), (-.100, 0, -.014))}
    S = Skeleton(secondary=sec_, acts=acts, ankle=.135, shin=SH, thigh=TH, hip_w=.185, foot_w=.238, knee_x=.012, toe_x=.172, toe_z=.048, toe_len=.140,
                 pelvis=.045, spine_1=.060, spine_2=.065, spine_3=.070, chest=.540, neck=.072, head=.260, head_x=.002,
                 shoulder_w=.335, shoulder_z=sz, clav_y=.130, upperarm=UA, forearm=FA, palm=.178, finger=.200, finger_spread=.071, thumb=.180)
    # not symmetric: the small gauge sits elsewhere, only the right arm has a crosshead and the big fist
    S.J['x_gauge_R'], S.F['x_gauge_R'] = (gb.translation, gb.translation + n(gb) * .04), Vector(Z)
    S.J['x_stack_R'] = stack(-1)
    S.J['x_gauge_L'] = (ga.translation, ga.translation + n(ga) * .06)
    S.secondary[:] = [q for q in S.secondary if q[0] != 'x_crosshead_L']
    w = S.head('hand_R')
    for b in S.J:
        if b.endswith('_R') and b.split('_')[0] in ('thumb', 'index', 'middle', 'ring', 'pinky'):
            S.J[b] = tuple(w + (p - w) * BIG for p in S.J[b])
    return S


def damage(r, S):
    sj, hj, n = S.head('upperarm_L'), S.head('thigh_L'), S.head('neck')

    def put(name, bone, xf, size, seed, fn):
        with coarse(*((40, .7) if fn == r.cap else (30, .9))):
            fn(name, bonded(torn(*size, seed, name.split('_')[0], fn == r.cap).xf(xf), bone))
    put('arm_L', 'clavicle_L', M((0, sj.y - .006, sj.z), (-90, 0, 0)), (.080, .088), 3, r.wound)
    put('leg_L', 'hips', M((0, hj.y + .010, hj.z), (-120, 0, 0)), (.070, .072), 5, r.wound)
    put('head', 'spine_03', M(n + Vector((-.006, 0, .006))), (.082, .070), 8, r.wound)
    put('arm_L', 'upperarm_L', look(sj + Vector((0, .006, -.002)), (0, -1, .35)), (.054, .060), 11, r.cap)
    put('leg_L', 'thigh_L', look(hj + Vector((0, -.004, .012)), (0, -.45, 1)), (.062, .062), 13, r.cap)
    put('head', 'head', M(S.head('head') + Vector((-.006, 0, .012)), (180, 0, 0)), (.076, .055), 17, r.cap)


def build(S, cls=Robot):
    r = cls("brass", S)
    r.lofts = {}
    BASE_.CAUSES[:] = T.causes() + A_.causes(S) + L_.causes(S)
    T.trunk(r, S), arms(r, S), legs(r, S), damage(r, S)
    return r
