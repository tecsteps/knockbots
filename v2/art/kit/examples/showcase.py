"""Kit showcase: every part and the material library on a workbench.

    v2/tools/blender.sh v2/art/kit/examples/showcase.py OUT_DIR
"""
import math
import sys
from mathutils import Matrix, Vector
from kit import *
from kit import parts as P, materials as MT, render as R

out = args()[0]
reset()
MT.palette('show', armor=MT.paint((.74, .33, .012), .33, wear=.55), armor2=MT.paint((.045, .05, .06), .42, wear=.5),
           accent=MT.paint((.30, .012, .018), .20, wear=.35, grime=.4), light=MT.glow((.12, .60, 1), 2.4))
R.cycles(200, (1920, 960))
R.studio(.9, key=.32, floor=(.045, .045, .048))


def put(part, x, y, z=0.0, rot=(0, 0, 0), name='part', mat='steel'):
    ob = obj(part, name, mat)
    ob.matrix_world = M((x, y, z), rot)
    return ob


def tilt(part, x, y, a=52, lift=.0, turn=0):
    """Lean a surface part towards the camera on a small wedge stand."""
    ob = put(part, x, y, .055 + lift, (0, 0, 0))
    ob.matrix_world = M((x, y, .055 + lift)) @ M(rot=(a, 0, 0)) @ M(rot=(0, 0, turn))
    foot = bracket([(-.030, 0, .004), (.030, 0, .004), (.022, .045, .004), (-.022, .045, .004)], .006, .0012)
    st = obj(foot, 'stand', 'dark')
    st.matrix_world = M((x, y + .034, .002 + lift), (68, 0, 0))
    return ob


# back row: complete assemblies
S = Skeleton(finger_spread=.030, palm=.110, finger=.104)
h = P.hand(S).xf(S.frame('hand_L').inverted())
put(h, -.60, .12, .030, (0, 0, 62))   # stands on its cuff
f = P.foot(S)
put(f, .52, .30 - S.p['foot_w'], .0, (0, 0, 0)).matrix_world = M((.52, .13, 0), (0, 0, -118)) @ M((-.02, -S.p['foot_w'], 0))
L = Loft([sec(0, .060, .054, 2.8), sec(.07, .082, .074, 2.9), sec(.18, .078, .068, 2.9), sec(.30, .056, .052, 2.8)])
arm = Group()
arm.add(body(Loft([box8(-.03, .062, .056, .35, .004), box8(.06, .052, .046, .35, .004), box8(.24, .050, .046, .35, .004), box8(.33, .058, .054, .35, .004)]), bevel=.003), 'frame')
arm.add(plate(L, [(.04, -.12, .008, .014), (.04, .12, .008, .014), (.45, .17, .01), (.95, .10, .006, .01), (.95, -.10, .006, .01), (.45, -.17, .01)], .0085, .005, .003, groove=(.010, .0022, .0014)), 'armor')
arm.add(plate(L, [(.25, -.05, .005, .010), (.25, .05, .005, .010), (.80, .035, .005, .006), (.80, -.035, .005, .006)], .005, .013, .0018, recess=(.005, .0016)), 'armor2')
for k in (1, -1):
    arm.add(plate(L, [(u, k * v, *q) for u, v, *q in ((.04, .20, .008, .012), (.04, .42, .008, .010), (.60, .44, .01), (.93, .34, .006, .01), (.93, .21, .006, .01))], .0075, .004, .0028, groove=(.0085, .002, .0013)), 'armor' if k < 0 else 'armor2')
    arm.add(P.bolts_on(L, [(.12, k * .25), (.12, k * .38), (.84, k * .24)], .0095, h=.012))
    arm.add(P.standoffs(L, [(.12, k * .25), (.12, k * .38), (.84, k * .24)], .028))
arm.add(P.bolts_on(L, [(.13, -.08), (.13, .08), (.88, -.065), (.88, .065)], .0105, 'hex', h=.0140))
arm.add(P.vent(.044, .028, 4, .008), xf=L.frame(.40, -.30, .0118))
arm.add(P.hinge(.040, .110, 'a', 'b', light='light'), xf=M((0, 0, -.045), (90, 0, 0)))
arm.add(P.piston((-.082, 0, .235), (-.084, 0, -.075), .0135, stroke=.42))
arm.add(P.cable([(-.030, .040, .22), (-.062, .056, .12), (-.066, .058, .02), (-.030, .048, -.06)], .0070, 'corrugated'))
arm.add(P.text(L, .60, -.30, 'V-01', .030, .0118))
put(arm, .02, .17, .085, (0, 0, -66))
put(P.drive(.068, .100, 7, light='light'), -.27, .20, .0685, (90, 0, -28))
put(P.stump(.052, .060, seed=4), .285, .16, .034, (0, 0, 40))
put(P.spring(.024, .110, 7, .0075), .70, .12, 0)
# middle row
tilt(P.lens(.034), -.47, -.10, 58, .010)
tilt(P.vent(.105, .068, 6, .016), -.34, -.11, 52)
tilt(P.grille(.100, .066, .0085), -.215, -.11, 52)
tilt(P.light_bar(.080, .013, 4), .255, -.11, 58, -.012)
tilt(P.hub(.036, .022, 8, light='light'), .35, -.12, 56, -.006)
put(P.bearing(.038, .024), .45, -.13, .012)
put(P.connector(.014), .545, -.13, 0)
put(P.handle(.080, .026), .64, -.13, 0, (0, 0, 24))
# front row: fasteners, hoses
for i, (k, d) in enumerate((('hex', .026), ('socket', .024), ('button', .024), ('flush', .022), ('rivet', .020))):
    put(P.bolt(d, k), -.66 + i * .050, -.235, .0045)
put(P.cable([(0, 0, 0), (.09, .03, .012), (.18, -.02, .002), (.27, .012, 0)], .0085, 'corrugated'), -.36, -.235, .0095)
put(P.cable([(0, 0, 0), (.09, .025, .008), (.18, -.02, .002), (.27, .01, 0)], .0075, 'spiral'), -.36, -.285, .0085)
put(P.loom([(0, 0, 0), (.09, -.02, .004), (.18, .015, 0), (.28, 0, 0)], .0042, 5), -.03, -.25, .013)
put(P.piston((0, 0, 0), (.24, 0, 0), .0115, stroke=.44), .34, -.245, .0145, (0, 0, 10))
# material samples: rounded blocks with a lip, an edge and a groove
B = Loft([box8(0, .068, .068, .22, .006), box8(.038, .068, .068, .22, .006)])
rows = ('armor', 'accent', 'machined_steel', 'gunmetal', 'cast_iron', 'black_oxide', 'hard_chrome', 'titanium', 'brass', 'copper', 'gold', 'anodised', 'ceramic', 'rubber', 'polymer', 'cloth')
MT.PALETTE['anodised'] = MT.metal((.030, .30, .18), .32, edge=.55)
for i, m in enumerate(rows):
    g = Group().add(body(B, bevel=.004), m)
    g.add(lathe([(0, .034), (.024, .034), (.024, .044, .003), (.017, .044, .002), (.015, .041, .002), (0, .041)]), m)
    put(g, -.675 + i * .090, -.375, 0, (0, 0, 8 if i % 2 else -6))
R.camera((-.02, -2.55, 1.02), (.0, -.060, .098), 56.5, dof=2.72, fstop=16)
R.shot(out + '/kit_showcase.png')
R.camera((.45, -1.15, .44), (.10, .04, .125), 60, dof=1.2, fstop=11)
R.shot(out + '/kit_showcase_close.png')
