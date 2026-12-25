"""Everything in Blackout that moves or looks back, and the wreckage around the stage. Module names tell life.py which node
and channel a piece belongs to: eyes_<x>, move_<node>, move_headeye<n>, lamp_alarm."""
import math
from mathutils import Vector
from hall import FAR


def fan(m, name, mat, centre, rim): m.add(name, mat, [centre] + rim, [(0, i + 1, (i + 1) % len(rim) + 1) for i in range(len(rim))])


def eyes(m, name, p, gap=.09, r=.017, face=(0, 0, 1)):
    f = Vector(face).normalized(); up = Vector((0, 1, 0)); t = up.cross(f).normalized(); n = 10
    for s in (-1, 1): c = Vector(p) + t * s * gap / 2; fan(m, name, 'pale', c + f * r * .5, [c + t * math.cos(q) * r + up * math.sin(q) * r * .55 for q in [2 * math.pi * i / n for i in range(n)]])


def old_robot(m, i, p, ry, sit=False):
    """A dead maintenance robot; its head still turns and its one eye opens."""
    g, h, y = 'props', f'move_head{i}', -.42 if sit else 0
    with m.at(p, ry=ry):
        if sit: m.box(g, 'concrete', (0, .15, -.12), (.75, .34, .55), .04, ry=8)
        m.box(g, 'yellow', (0, 1.16 + y, 0), (.52, .62, .34), .07); m.box(g, 'dark', (0, .80 + y, 0), (.34, .18, .26), .04); m.box(g, 'steel', (0, 1.18 + y, .18), (.30, .30, .04), .02)
        for s in (-1, 1):
            a = (s * .42, .98 + y, .10 + .06 * s); m.tube(g, 'steel', [(s * .30, 1.40 + y, 0), (s * .42, 1.36 + y, 0)], .085, 10, True); m.tube(g, 'machine', [(s * .42, 1.36 + y, 0), a], .055, 8); m.tube(g, 'steel', [a, (s * .36, .62 + y, .30)], .045, 8); m.box(g, 'dark', (s * .36, .56 + y, .32), (.11, .13, .13), .03)
            if sit: m.tube(g, 'machine', [(s * .14, .36, .02), (s * .20, .46, .46)], .075, 8); m.tube(g, 'steel', [(s * .20, .46, .46), (s * .22, .05, .60)], .06, 8); m.box(g, 'dark', (s * .22, .05, .68), (.16, .10, .30), .03)
            else: m.tube(g, 'machine', [(s * .14, .74, 0), (s * .16, .40, .06)], .075, 8); m.tube(g, 'steel', [(s * .16, .40, .06), (s * .16, .06, -.02)], .06, 8); m.box(g, 'dark', (s * .16, .05, .06), (.16, .10, .30), .03)
        m.tube(g, 'dark', [(0, 1.45 + y, 0), (0, 1.60 + y, .02)], .06, 8)
        m.box(h, 'yellow', (0, 1.72 + y, .04), (.30, .24, .30), .05); m.box(h, 'dark', (0, 1.72 + y, .185), (.24, .15, .03), .012); m.tube(h, 'steel', [(.16, 1.80 + y, 0), (.20, 2.02 + y, -.04)], .008, 5)
        with m.at((0, 1.72 + y, .204)): fan(m, f'move_headeye{i}', 'amber', Vector((0, 0, .012)), [Vector((math.cos(2 * math.pi * q / 14) * .042, math.sin(2 * math.pi * q / 14) * .042, 0)) for q in range(14)])


def crawler(m):
    """The only one still on duty: a knee-high sweeper that crosses the hall behind the first machines."""
    g = 'move_crawler'
    with m.at((-15, 0, -10.6)):
        m.box(g, 'yellow', (0, .30, 0), (.72, .26, .50), .06); m.box(g, 'dark', (0, .12, 0), (.60, .14, .56), .03); m.tube(g, 'steel', [(-.15, .43, 0), (-.15, .74, 0)], .02, 6); m.box(g, 'machine', (-.12, .78, 0), (.16, .11, .15), .025)
        for s in (-1, 1): m.tube(g, 'dark', [(.44, .10, s * .20), (.44, .10, s * .02)], .10, 12, True)
        m.box('move_crawlereye', 'amber', (-.03, .78, 0), (.02, .045, .10), .008); m.box('move_crawlereye', 'alarm', (-.37, .36, .12), (.012, .025, .05))


def bats(m):
    for i in range(6):
        with m.at((-30.0, 7.2 + .5 * math.sin(i * 2.1), -9.5 - 1.3 * i)):
            m.tube(f'move_bat{i}', 'dark', [(-.07, 0, 0), (.0, .01, 0), (.07, .015, 0)], [.012, .030, .014], 6, True)
            for s, w in ((-1, 'a'), (1, 'b')): V = [(.05, .01, s * .02), (-.05, .01, s * .02), (-.10, .0, s * .20), (-.02, .0, s * .30), (.06, .01, s * .17)]; m.add(f'move_bat{i}{w}', 'dark', V + V, [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5)])


def build(m):
    for c, p, gap, r, f in (('a', (-5.35, 3.12, -3.75), .10, .020, (.5, 0, 1)), ('b', (3.35, .16, -7.2), .075, .016, (-.3, 0, 1)), ('c', (-12.9, 5.0, -4.2), .11, .022, (.9, 0, .5)), ('d', (13.2, 5.0, -9.5), .11, .022, (-.8, 0, .6)), ('e', (.7, 10.80, -14.62), .12, .024, (0, -.2, 1)),
                            ('f', (1.6, .16, -10.0), .06, .014, (-.1, 0, 1)), ('g', (-3.1, .14, -8.6), .06, .014, (.2, 0, 1)), ('h', (-5.9, 3.34, -15.1), .10, .024, (.3, 0, 1)), ('i', (5.8, 3.34, -15.2), .10, .024, (-.3, 0, 1)), ('j', (6.75, 5.30, -4.55), .10, .020, (-.4, 0, 1))): eyes(m, 'eyes_' + c, p, gap, r, f)
    for i, (p, ry, sit) in enumerate((((-3.75, 0, -12.9), 18, True), ((3.3, 0, -9.3), -20, False), ((2.9, 0, -22.0), -12, False), ((-13.7, 4.69, -9.4), 62, False), ((-12.6, 0, .2), 80, True))): old_robot(m, i, p, ry, sit)
    crawler(m); bats(m)
    # loose cable and lamp shades, all in the draught
    m.cable('move_cable', 'dark', (-4.4, 9.4, -9.8), (-3.7, 4.3, -9.6), -.05, .022, 10, 6); m.box('move_cable', 'steel', (-3.7, 4.2, -9.6), (.06, .16, .06), .01)
    for i, (x, z) in enumerate(((-2.6, -7.0), (3.0, -20.0), (3.2, -6.6))):
        g = f'move_shade{i}'; m.tube(g, 'dark', [(x, 13.6, z), (x, 7.0, z)], .012, 5)
        with m.at((x, 6.55, z)): m.lathe(g, 'machine', [(.52, .0), (.50, .03), (.24, .26), (.10, .34), (.07, .5), (.0, .5)], 24); m.lathe(g, 'dark', [(.0, .24), (.23, .23), (.50, .01)][::-1], 24); m.lathe(g, 'white', [(.0, -.02), (.06, .02), (.075, .10), (.04, .2)], 12)
    # drums that rock in the flood, crates, a fallen beam
    for i, (x, z, a) in enumerate(((-4.6, -10.0, 30), (.6, -8.7, 100), (5.2, -11.4, 70))):
        with m.at((x, .10, z), ry=a):
            with m.at(rz=90): m.lathe(f'move_drum{i}', ('machine', 'steel', 'yellow')[i], [(.0, -.44), (.27, -.44), (.29, -.42), (.29, -.15), (.305, -.13), (.29, -.11), (.29, .11), (.305, .13), (.29, .15), (.29, .42), (.27, .44), (.0, .44)], 20)
    for p, s, a in (((-2.6, .33, -7.0), (.9, .66, .7), 12), ((-2.75, .87, -7.05), (.6, .42, .5), -8), ((12.2, .5, .9), (1.3, 1.0, 1.0), 20), ((-12.2, .35, 3.4), (1.0, .7, .9), -15)):
        m.box('props', 'machine', p, s, .03, ry=a)
        for d in (-1, 1): m.box('props', 'steel', (p[0], p[1] + d * s[1] * .36, p[2]), (s[0] + .02, .05, s[2] + .02), .005, ry=a)
    m.ibeam('props', 'steel', (1.4, .1, -11.6), (5.6, 2.2, -13.0), .3, .4); m.box('props', 'concrete', (5.7, .5, -13.2), (1.5, 1.2, 1.1), .06, ry=25); m.box('props', 'concrete', (4.4, .25, -12.3), (.8, .5, .7), .05, ry=-20)
    # fan in the far wall, still turned by the draught; the emergency lamp over the gate
    with m.at((9.4, 6.9, FAR + .45)):
        with m.at(rx=90): m.lathe('end', 'steel', [(1.9, -.1), (2.05, -.1), (2.05, .3), (1.9, .3)], 40)
        for j in range(5):
            with m.at(rz=72 * j): m.box('move_fan', 'steel', (.95, 0, .05), (1.7, .5, .03), .008)
        with m.at(rx=90): m.lathe('move_fan', 'dark', [(.26, -.05), (.26, .28), (.0, .3)], 20)
    m.box('lamp_alarm', 'alarm', (0, 7.33, FAR + .335), (.34, .18, .05), .02)
