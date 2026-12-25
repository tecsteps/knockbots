"""v2/tools/blender.sh v2/art/kit/tests/test_kit.py: geometry, rig, mirror, camera."""
import math
import numpy as np
import bpy
from mathutils import Matrix, Vector
from kit import *
from kit import parts as P, rig, render as R, scene, materials as MT
from bpy_extras.object_utils import world_to_camera_view

fails = []


def check(name, ok, info=''):
    print(('ok   ' if ok else 'FAIL ') + name, info, flush=True)
    if not ok:
        fails.append(name)


def volume(g):
    t = 0.0
    for f in g.f:
        a = g.v[f[0]]
        for i in range(1, len(f) - 1):
            t += a @ np.cross(g.v[f[i]], g.v[f[i + 1]]) / 6
    return t


def open_edges(g):
    e = {}
    for f in g.f:
        for a, b in zip(f, f[1:] + f[:1]):
            e[(a, b)] = e.get((a, b), 0) + 1
    return sum(1 for (a, b) in e if (b, a) not in e), sum(1 for v in e.values() if v > 1)


reset()
MT.palette('test')
S = Skeleton()

# --- closed parts face outwards, in both qualities
L = Loft([sec(0, .05, .04), sec(.1, .06, .05), sec(.2, .04, .03)])
for q in ('high', 'game'):
    with quality(q):
        solids = dict(
            body=body(L), lathe=lathe([(0, 0), (.02, 0, .003), (.02, .05, .003), (0, .05)]), prism=prism(ngon(6, .02), .01),
            rings=geo.rings([(0, 0), (geo.hexr(.02), 0), (geo.hexr(.02), .01), (0, .01)], 24), sweep=sweep([(0, 0, 0), (.1, 0, .02), (.2, .05, 0)], ngon(8, .01)),
            bracket=bracket([(0, 0), (.1, 0), (.1, .05), (0, .05)], .01, holes=[(.05, .025, .01)]))
        for n, g in solids.items():
            check(f'{q} {n} outward', volume(g) > 0, f'{volume(g):.2e}')
            check(f'{q} {n} manifold winding', open_edges(g)[1] == 0, open_edges(g))
        for sgn, F in ((1, None), (-1, rig.MIRROR)):
            s = Loft([sec(0, .05, .04), sec(.2, .04, .03)], F)
            pl = plate(s, rect(.2, .8, .1, .4), .006, .004, .002, groove=(.006, .0015, .001), holes=[rect(.45, .55, .22, .28)])
            n = [np.cross(pl.v[f[1]] - pl.v[f[0]], pl.v[f[2]] - pl.v[f[0]]) for f in pl.f]
            top = sum((k @ s.normal(.5, .25)) for k in n)
            check(f'{q} plate faces out (det {sgn})', top > 0)
            check(f'{q} plate winding (det {sgn})', open_edges(pl)[1] == 0)

with quality('high'):
    s = Loft([sec(0, .05, .04), sec(.2, .04, .03)])
    sq = geo._max_inset(s, [(.4, .1), (.4, .3), (.6, .3), (.6, .1)])
    check('inset limit is half the short side', .012 < sq < .022, round(sq, 4))
    pl = plate(s, rect(.45, .55, .2, .3, .002, .004), .004, .002, .001, groove=(.003, .0015, .001))
    n = [np.cross(pl.v[f[1]] - pl.v[f[0]], pl.v[f[2]] - pl.v[f[0]]) for f in pl.f if min(pl.v[i] @ s.normal(.5, .25) for i in f) > max(pl.v @ s.normal(.5, .25)) - .002]
    check('small plate top does not fold', sum((k @ s.normal(.5, .25)) < -1e-9 for k in n) == 0)

# --- skeleton
names = [n for n, _ in S.bones]
check('bone count', len(names) == len(set(names)) <= 90, len(names))
check('all joints placed', set(names) == set(S.J))
arm = S.armature('t_rig')
check('left is +Y', S.head('upperarm_L').y > 0 > S.head('upperarm_R').y)
for b in ('upperarm_L', 'forearm_R', 'thigh_L', 'shin_R', 'index_02_L'):
    y, z = arm.data.bones[b].matrix_local.col[1].xyz, arm.data.bones[b].matrix_local.col[2].xyz
    check(f'{b} local Z is front', z.x > .9, tuple(round(v, 2) for v in z))
check('modules', [module_of(b) for b in ('hips', 'jaw', 'index_01_R', 'toe_L', 'act_knee_R_a', 'act_shoulder_L_a', 'act_shoulder_L_b', 'pauldron_R', 'clavicle_L', 'kneecap_R')]
      == ['core', 'head', 'arm_R', 'leg_L', 'leg_R', 'core', 'arm_L', 'pauldron_R', 'core', 'leg_R'])

# --- pose helpers: elbow and knee flex about local X
rest = arm.pose.bones['forearm_L'].tail.copy()
rig.pose(arm, {'forearm_L': (60, 0, 0)})
check('elbow: +X flexes forward', arm.pose.bones['forearm_L'].tail.x > rest.x + .1)
rest = arm.pose.bones['shin_R'].tail.copy()
rig.pose(arm, {'shin_R': (-60, 0, 0)})
check('knee: -X flexes backward', arm.pose.bones['shin_R'].tail.x < rest.x - .1)
for s in 'LR':
    n = Vector((0, -1 if s == 'L' else 1, 0))
    a = arm.pose.bones[f'middle_03_{s}'].tail.copy()
    rig.grip(arm, s, .5)
    check(f'fingers curl to the palm {s}', (arm.pose.bones[f'middle_03_{s}'].tail - a).dot(n) > .01)
    a = arm.pose.bones[f'thumb_03_{s}'].tail
    c = arm.pose.bones[f'middle_01_{s}'].head
    rig.grip(arm, s, 1.0)
    d1 = (arm.pose.bones[f'thumb_03_{s}'].tail - arm.pose.bones[f'middle_02_{s}'].tail).length
    check(f'thumb closes over the fist {s}', d1 < .075, round(d1, 3))
t = Vector((.45, .10, 1.5))
rig.ik(arm, 'upperarm_L', 'forearm_L', t, (0, .8, .8))
check('ik reaches', (arm.pose.bones['forearm_L'].tail - t).length < .002)
rig.orthodox(arm, S)
for a, (x, y) in ((f'{n}_{s}', (f'act_{n}_{s}_a', f'act_{n}_{s}_b')) for n in rig.ACTS for s in 'LR'):
    p, q = arm.pose.bones[x], arm.pose.bones[y]
    d = (q.head - p.head).normalized()
    check(f'actuator {a} aligned', d.dot((p.tail - p.head).normalized()) > .9999 and d.dot((q.tail - q.head).normalized()) < -.9999)
    r0 = (arm.data.bones[y].head_local - arm.data.bones[x].head_local).length
    k = (q.head - p.head).length / r0
    check(f'actuator {a} stroke', .60 < k < 1.55, round(k, 2))
low = min(arm.pose.bones[f'toe_{s}'].tail.z for s in 'LR')
check('stance on the floor', -.01 < low < .06, round(low, 3))
check('left leads', arm.pose.bones['foot_L'].head.x > arm.pose.bones['foot_R'].head.x)

# --- mirror and mesh attributes
r = Robot('t', S)
r.add(P.bolt(.02), None, 'forearm_L')
r.add(body(L), 'armor', 'spine_03')
r.add(P.flex(P.cable([(0, .1, 1.3), (.05, .12, 1.4), (0, .1, 1.5)], .006), 'spine_03', 'upperarm_L', (0, .1, 1.3), (0, .1, 1.5)))
_, ob = r.build(arm)
check('mirrored modules', set(ob) == {'core', 'arm_L', 'arm_R'}, sorted(ob))
c = np.empty(len(ob['core'].data.vertices), 'f')
ob['core'].data.attributes['kb_curv'].data.foreach_get('value', c)
check('curvature marks edges', c.max() > .25, (float(c.min()), float(c.max())))
w = [sum(g.weight for g in v.groups) for v in ob['arm_L'].data.vertices]
check('weights sum to 1', abs(min(w) - 1) < 1e-4 and abs(max(w) - 1) < 1e-4)

# --- plates on box sections: no folds, outline keeps its size in metres
def folds(g):
    """Edges between two faces over 0.5 mm2 that point in nearly opposite
    directions. Smaller overlaps occur in groove walls at short corner cuts."""
    V, E = np.asarray(g.v), {}
    for f in g.f:
        q = V[list(f)]
        m = sum(np.cross(a - q[0], b - q[0]) for a, b in zip(q[1:], q[2:]))
        if np.linalg.norm(m) > 1e-6:
            for a, b in zip(f, (*f[1:], f[0])):
                E.setdefault(frozenset((a, b)), []).append(m / np.linalg.norm(m))
    return sum(len(n) == 2 and n[0] @ n[1] < -.6 for n in E.values())


for q in ('game', 'high'):
    with quality(q):
        bx = Loft([box8(0, .040, .105, .42, .010), box8(.05, .038, .100, .5, .012), box8(.085, .021, .076, .6, .010)], None, .02)
        for nm, o in (('across', rect(.03, .95, -.12, .12, .005, .006)), ('corner', rect(.05, .95, .04, .30, .006, .008)), ('side', rect(.1, .9, .18, .32, .004))):
            check(f'{q} plate {nm} has no folds', folds(plate(bx, o, .005, .002, .002, groove=(.006, .0016, .0011))) == 0)
P1 = bx.point(np.full(41, .5), np.linspace(0, .25, 41))
step = np.linalg.norm(np.diff(P1, axis=0), axis=1)
check('v is even in metres', step.max() < 1.6 * step.min(), (round(step.min(), 5), round(step.max(), 5)))

# --- helpers can be called again
arm2 = S.armature('again')
rig.orthodox(arm2, S)
p1 = [b.head.copy() for b in arm2.pose.bones]
rig.orthodox(arm2, S)
check('orthodox is repeatable', max((a - b.head).length for a, b in zip(p1, arm2.pose.bones)) < 1e-4)
R.studio(2)
n1 = len(bpy.data.objects)
R.studio(2)
check('studio replaces itself', len(bpy.data.objects) == n1)
R.clear()

# --- gameplay camera equals v1's projection
for x1, x2, h in ((-1.52, 1.52, 0), (-4.6, 4.6, 0), (-.6, .54, .9)):
    cam = R.gameplay_camera(x1, x2, h)
    bpy.context.view_layer.update()
    asp = 16 / 9
    sc = min(3.95, 14 * asp / (abs(x1 - x2) + 2.26), 3.92 - 1.04 * h)
    cy = 1.23 + .44 * h
    tl = max((.49 - cy) / 7, .15)
    worst = 0
    for X, Y, Z in ((x1, 0, 0), (x2, 1.9, 0), (0, 1, -2.6), (x1, .4, .6)):
        Vx, Vy, z = (x1 + x2) / 2 - X, cy + tl * 7 - Y, 7 - Z
        dd = z + tl * Vy
        ref = (-Vx * sc / asp / dd, (-Vy + tl * z) * sc / dd)
        q = world_to_camera_view(bpy.context.scene, cam, Vector((X, -Z, Y)))
        worst = max(worst, abs(q.x * 2 - 1 - ref[0]), abs(q.y * 2 - 1 - ref[1]))
    check(f'v1 framing {x1}..{x2}', worst < .02, round(worst, 4))

print('FAILED ' + ', '.join(fails) if fails else 'ALL OK')
if fails:
    raise SystemExit(1)
