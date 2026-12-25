"""Whole trees of the far forest: which kinds there are and how each is built, as clusters of leaves in space. forest.py renders them in Cycles to one picture,
with real leaves, real shade between them and light that shines through; jungle.py takes the sizes from here. No Blender in here."""
import math
import numpy as np
import skylight
# cell: kind, height in metres from .. to, how often on shores, how often on ridges
CELLS = [('dome', 9, 14, .10, .08), ('dome', 9, 14, .10, .08), ('umbrella', 12, 17, .08, .12), ('umbrella', 12, 17, .06, .10), ('column', 12, 18, .08, .05), ('column', 12, 18, .08, .04), ('giant', 18, 25, .10, .06), ('tiers', 10, 15, .06, .07), ('tiers', 10, 15, .06, .06), ('palms', 9, 14, .07, .06), ('palms', 9, 14, .05, .04), ('dead', 11, 16, .03, .04), ('bloom', 9, 13, .04, .03), ('bush', 3.5, 6, .05, .08), ('bush', 3.5, 6, .05, .08), ('bush', 3.5, 6, .04, .07)]
SIDE = 4; BUSHES = [i for i, c in enumerate(CELLS) if c[0] == 'bush']
cell = lambda i: (i % SIDE / SIDE + .003, i // SIDE / SIDE + .002, 1 / SIDE - .006)      # u, v, size
SUN = skylight.SUN


def shape(kind, r):
    """Clusters (x, y, z, rx, ry), limbs (points, width), colour, number and length of leaves. The foot stands at (0, 0), the cell is 1 high and 1 wide."""
    C, B = [], []; U = r.uniform
    def limb(a, b, w, sag=.03): a, b = np.array(a, float), np.array(b, float); m = (a + b) / 2 + [0, -sag, 0]; B.append(([a, m, b], w))
    def ring(n, y, R, s, flat=.6, dy=.03, z=1.0): [C.append((R * math.cos(a) * q, y + U(-dy, dy), R * math.sin(a) * q * z, s * U(.75, 1.25), s * flat * U(.8, 1.2))) for a, q in zip(np.linspace(0, 6.28, n, False) + U(0, 6), np.sqrt(r.uniform(.25, 1, n)))]
    if kind == 'dome': ring(7, .52, .34, .11, .6, .06); ring(8, .67, .27, .12, .6, .06); ring(5, .82, .17, .10, .6, .05); trunk = .60; col = (.030, .066, .013); n, L = 5200, .030
    elif kind == 'umbrella': ring(11, .78, .39, .085, .42, .05); ring(6, .88, .22, .09, .40, .035); C.append((-.20, .62, .1, .055, .03)); trunk = .72; col = (.044, .074, .012); n, L = 4300, .026
    elif kind == 'column': [C.append((U(-.10, .10) * (1.25 - f), .22 + .70 * f, U(-.1, .1), .115 * (1.15 - .55 * f) * U(.8, 1.2), .062)) for f in np.linspace(0, 1, 19)]; trunk = .85; col = (.022, .054, .015); n, L = 4600, .028
    elif kind == 'giant': ring(8, .80, .30, .085, .5, .07); ring(4, .92, .15, .07, .5, .02); C.append((-.22, .67, .05, .08, .045)); C.append((.19, .61, .1, .06, .035)); trunk = .80; col = (.036, .070, .016); n, L = 4000, .021
    elif kind == 'tiers': [ring(int(3 + 6 * (1 - f)), .44 + .46 * f, .36 * (1 - .62 * f ** 1.5), .085, .36, .045) for f in (0, .33, .68, 1)]; trunk = .92; col = (.034, .076, .020); n, L = 4200, .027
    elif kind == 'dead': C += [(-.24, .60, 0, .08, .05), (-.14, .54, .1, .05, .04), (.12, .50, .1, .06, .045), (.02, .36, .1, .035, .10)]; trunk = .80; col = (.040, .062, .014); n, L = 900, .024
    elif kind == 'bloom': ring(8, .62, .33, .10, .6, .06); ring(7, .78, .24, .10, .6, .06); trunk = .55; col = (.040, .070, .014); n, L = 4600, .027
    elif kind == 'bush': ring(11, .28, .38, .13, .85, .06); ring(7, .50, .26, .13, .8, .06); ring(3, .68, .12, .10, .8, .04); trunk = .3; col = (.030, .066, .014); n, L = 4800, .042
    else: trunk = 0; col = (.034, .070, .013); n, L = 0, .03
    w = {'giant': .020, 'bush': .008, 'dead': .016}.get(kind, .014)
    if trunk:
        top = np.array((U(-.03, .03), trunk, 0)); B.append(([np.array((0, -.02, 0)), top * [.6, .5, 0] + [U(-.015, .015), 0, 0], top], w * 1.0))
        for c in C: t = min(.98, max(.35, (c[1] - .16) / trunk)); limb(top * [t, t, 0], (c[0], c[1] - c[4] * .3, c[2]), w * .42)
        if kind == 'giant': [B.append(([np.array((s * .055, -.02, .03)), np.array((s * .022, .06, .02)), np.array((s * .006, .16, 0))], .013)) for s in (-1, 1)]
        if kind == 'dead': [limb((0, .45 + .1 * i, 0), (x, y, 0), .008) or limb(((x * .6), (y + .45 + .1 * i) / 2, 0), (x * .7 + .06, y + .03, 0), .004) for i, (x, y) in enumerate(((.22, .92), (-.20, .88), (.06, .97), (-.31, .75)))]
    return C, B, np.array(col), n, L
