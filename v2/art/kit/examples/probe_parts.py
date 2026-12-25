import time
from mathutils import Vector
from kit import *
from kit import parts as P, render as R
out = args()[0]
reset(); R.cycles(48, (1600, 900)); R.studio(.5, key=.09)
t = time.time()
row = [P.bolt(.05, 'hex'), P.bolt(.05), P.bolt(.05, 'button'), P.bearing(.04), P.hub(.045, .025), P.drive(.05, .08), P.lens(.045), P.vent(.10, .07), P.grille(.09, .06), P.light_bar(.09, .016), P.connector(.02), P.spring(.025, .1, 6, .008), P.stump(.05, .05)]
for i, g in enumerate(row):
    x, z = (i % 7 - 3) * .16, .38 - (i // 7) * .17
    ob = obj(g, f'p{i}')
    ob.location = (x, -.0, z); ob.rotation_euler = (1.2, 0, .35)
g = P.piston((0, 0, 0), (.32, 0, .05), .018)
g.add(P.cable([(0, -.02, -.06), (.1, -.05, -.1), (.2, -.0, -.05), (.32, -.02, -.09)], .011, 'corrugated'))
g.add(P.cable([(0, -.02, -.12), (.1, -.05, -.15), (.2, -.0, -.11), (.32, -.02, -.14)], .009, 'spiral'))
g.add(P.loom([(.4, 0, 0), (.5, -.05, -.05), (.6, 0, .0), (.7, 0, -.05)], .006))
g.add(P.hinge(.05, .1, 'a', 'b', light='light'), xf=M((.85, 0, 0), (65, 0, 20)))
ob = obj(g); ob.location = (-.48, 0, .12)
print('BUILD', time.time() - t)
R.camera((0, -2.2, .5), (0, 0, .24), 62)
R.shot(out)
