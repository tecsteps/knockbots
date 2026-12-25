"""M-00, the reference robot: shows how a fighter is assembled from the kit.

    v2/tools/blender.sh v2/art/kit/examples/mannequin.py OUT_DIR [mode ...]
modes: studio, close, hands, loss, rest, stats, export [size]
The gameplay view is made from the exported GLB by check_glb.py.
"""
import math
import sys
import time
from mathutils import Matrix, Vector
from kit import *
from kit import parts as P, materials as MT, rig, render as R

PALETTE = dict(
    armor=MT.paint((.60, .59, .555), .36, wear=.42, grime=.55),
    armor2=MT.paint((.040, .044, .052), .44, wear=.45, grime=.5, primer=(.16, .15, .14)),
    accent=MT.paint((.80, .155, .012), .34, wear=.5, grime=.5),
    light=MT.glow((.12, .60, 1.0), 2.4),
    decal=MT.solid((.030, .031, .034), .5, grime=.2, edge=0),
)
EDGE = dict(groove=(.0075, .0018, .0012))


def skeleton():
    return Skeleton(spine_1=.070, spine_2=.082, spine_3=.095, chest=.285, shoulder_w=.232, shoulder_z=.180,
                    hip_w=.108, foot_w=.128, pelvis=.050)


def build(S):
    r = Robot('mannequin', S)
    hips(r, S), torso(r, S), head(r, S), arm(r, S), leg(r, S), damage(r, S)
    return r


def pair(points):
    """The same outline on both sides of v=0."""
    return [(u, -v, *k) for u, v, *k in points]


# ------------------------------------------------------------------- pelvis
def hips(r, S):
    b = 'hips'
    hj = S.head('thigh_L')
    F = M((0, 0, hj.z))
    core = Loft([box8(-.060, .085, .070, .45, .010), box8(-.020, .130, .118, .40, .012), box8(.045, .140, .176, .40, .012),
                 box8(.082, .120, .160, .45, .012)], F, .012)
    r.add(body(core, bevel=.005), 'frame', b)
    # hip axle housing between the two drives
    r.add(lathe([(0, 0), (.046, 0, .004), (.046, hj.y - .050, .003), (.052, hj.y - .046, .003), (.052, hj.y - .034), (0, hj.y - .034)], 40), 'cast', b, xf=M((0, 0, hj.z), (-90, 0, 0)), mirror=True)
    # front guard: two plates over a keel
    fr = Loft([box8(-.105, .085, .040, .5, .008, .020), box8(-.050, .150, .090, .42, .012, .012), box8(.030, .172, .150, .36, .014, .010), box8(.080, .160, .165, .36, .014, .008)], F, .010)
    keel = [(.02, -.045, .004), (.02, .045, .004), (.95, .075, .004, .006), (.95, -.075, .004, .006)]
    r.add(plate(fr, keel, .007, .004, .0022, recess=(.007, .0022)), 'armor2', b)
    side = [(.10, .058, .005), (.95, .090, .005), (.95, .205, .006, .010), (.42, .195, .006, .014), (.16, .110, .006, .010)]
    r.add(plate(fr, side, .007, .009, .0024, **EDGE), 'armor', b, mirror=True)
    r.add(P.bolts_on(fr, [(.82, .105), (.82, .185), (.42, .172)], .0095, h=.0162), None, b, mirror=True)
    r.add(P.bolts_on(fr, [(.80, 0), (.24, 0)], .011, 'hex', h=.0088), None, b)
    # rear guard and cooling
    r.add(plate(fr, [(.30, .565, .006, .014), (.30, .435, .006, .014), (.96, .400, .006, .008), (.96, .600, .006, .008)], .007, .006, .0024, **EDGE), 'armor', b)
    r.add(P.vent(.048, .046, 4), None, b, xf=fr.frame(.68, .5, .0125) @ M(rot=(0, 0, 90)))
    # hip drives: motor on the pelvis, flange on the thigh
    r.add(P.drive(.060, .072, 5, 'cast', 'steel'), None, b, xf=M((hj.x, hj.y - .018, hj.z), (-90, 0, 0)))
    r.items = [i for i in r.items]
    # side skirt, hung on the pelvis, clears the thigh swing
    sk = Loft([box8(0, .120, .030, .5, .008), box8(-.060, .150, .034, .4, .008, 0, .010), box8(-.135, .118, .030, .5, .008, -.004, .020)], M((0, hj.y + .046, hj.z + .070)), .010)
    r.add(plate(sk, [(.03, .16, .006, .010), (.03, .34, .006, .010), (.60, .365, .006), (.97, .30, .006, .012), (.97, .20, .006, .012), (.60, .135, .006)], .0065, .002, .0022, **EDGE), 'armor', b, mirror=True)
    r.add(plate(sk, rect(.12, .46, .20, .30, .005, .006), .004, .0085, .0014), 'armor2', b, mirror=True)
    r.add(P.bolts_on(sk, [(.12, .175), (.12, .325)], .0095, h=.0088), None, b, mirror=True)
    r.add(bracket([(-.020, -.012, .004), (.020, -.012, .004), (.014, .034, .004), (-.014, .034, .004)], .010, .0015), 'dark', b, xf=M((0, hj.y + .026, hj.z + .062), (62, 0, 0)), mirror=True)
    r.add(P.standoffs(sk, [(.14, .20), (.14, .30)], .040), None, b, mirror=True)


# -------------------------------------------------------------------- torso
def torso(r, S):
    w0, w1 = S.head('spine_01'), S.head('spine_03')
    # flexible waist: bellows, articulated spine, four pistons, looms
    r.add(P.bellows(w0 + Vector((.004, 0, -.012)), w1 + Vector((.006, 0, .020)), ('hips', 'spine_03'), (.052, .066), 9, .13, (.060, .078)))
    for i, b in enumerate(('spine_01', 'spine_02')):
        for k in range(2):
            z = S.head(b).z + S.length(b) * (.18 + .5 * k)
            v = Loft([box8(0, .040, .050, .5, .006), box8(.030, .046, .058, .5, .006), box8(.038, .036, .046, .5, .006)], M((-.074, 0, z), (0, -4, 0)), .004)
            r.add(body(v, bevel=.003), 'steel' if k else 'dark', b)
            r.add(bracket([(-.020, -.006, .003), (.012, -.006, .003), (.012, .014, .003), (-.020, .010, .003)], .008, .0015), 'frame', b, xf=M((-.088, .030, z + .012), (90, 0, 0)), mirror=True)
    r.add(P.actuator(S, 'waist', .0125, .42))
    a, c = Vector((.052, .070, w0.z + .004)), Vector((.062, .098, w1.z + .030))
    r.add(P.flex(P.cable([a, (.078, .086, w0.z + .07), (.074, .092, w1.z - .05), c], .0075, 'corrugated'), 'hips', 'spine_03', a, c), mirror=True)
    a, c = Vector((.010, .078, w0.z + .002)), Vector((.012, .112, w1.z + .035))
    r.add(P.flex(P.cable([a, (.022, .100, w0.z + .08), (.018, .106, w1.z - .03), c], .0055, 'braided'), 'hips', 'spine_03', a, c), mirror=True)
    r.add(lathe([(.030, 0), (.058, 0, .003), (.064, .010, .003), (.064, .020, .003), (.048, .024), (.030, .024)], 64), 'steel', 'hips', xf=M((0, 0, w0.z - .018)) @ Matrix.Diagonal((1.0, 1.24, 1, 1)))

    b, F = 'spine_03', S.frame('spine_03')
    core = Loft([sec(-.010, .066, .090, 2.8), sec(.050, .084, .124, 3.0), sec(.140, .098, .152, 3.0), sec(.220, .090, .148, 3.0), sec(.275, .060, .094, 2.8)], F, .02)
    r.add(body(core, bevel=.006), 'frame', b)
    # ribs: machined bows that stay visible in the flank gap
    for i in range(4):
        r.add(sleeve(core, .16 + .125 * i, .16 + .125 * i + .050, .005, 0, .0018), 'steel' if i % 2 else 'dark', b)
    sh = Loft([sec(-.028, .076, .098, 2.9, .012), sec(.030, .104, .134, 3.1, .012), sec(.110, .133, .170, 3.2, .012), sec(.175, .139, .181, 3.1, .008), sec(.235, .118, .164, 2.8, -.002),
               sec(.285, .074, .106, 2.6, -.008)], F, .02)
    pec = [(.50, .052, .008, .016), (.505, .186, .008, .010), (.66, .212, .008), (.90, .160, .010, .014), (.955, .085, .008, .010), (.86, .030, .006, .012), (.62, .030, .006, .014)]
    r.add(plate(sh, pec, .010, .010, .0032, groove=(.010, .0022, .0014)), 'armor', b, mirror=True)
    r.add(plate(sh, [(.70, .080, .006, .008), (.68, .160, .006, .008), (.84, .132, .006, .008), (.87, .082, .006, .008)], .004, .0185, .0016, recess=(.0045, .0014)), 'armor2', b, mirror=True)
    rib = [(.12, .040, .006, .010), (.13, .165, .008, .012), (.34, .214, .008, .010), (.475, .190, .006, .006), (.47, .052, .006, .012)]
    r.add(plate(sh, rib, .0085, .005, .0028, **EDGE), 'armor', b, mirror=True)
    r.add(plate(sh, [(.02, .012, .004), (.02, .125, .006, .008), (.095, .150, .006, .008), (.095, .012, .004)], .007, .003, .002), 'armor2', b, mirror=True)
    stern = [(.105, -.030, .004), (.105, .030, .004), (.44, .040, .004), (.52, .020, .004), (.60, .020, .004), (.86, .020, .004), (.93, .060, .004), (.93, -.060, .004), (.86, -.020, .004), (.60, -.020, .004), (.52, -.020, .004), (.44, -.040, .004)]
    r.add(plate(sh, stern, .005, .002, .0016), 'dark', b)
    r.add(P.lens(.026, .020), None, b, xf=sh.frame(.515, 0, .013))
    r.add(plate(sh, [(.40, -.036, .003), (.40, .036, .003), (.31, .026, .003, .004), (.31, -.026, .003, .004)], .005, .0075, .0014), 'accent', b)
    r.add(P.bolts_on(sh, [(.54, .072), (.55, .170), (.66, .196), (.87, .140), (.92, .092)], .0100, h=.0205), None, b, mirror=True)
    r.add(P.bolts_on(sh, [(.17, .060), (.17, .150), (.43, .180), (.43, .072)], .0085, h=.0140), None, b, mirror=True)
    r.add(P.light_bar(.036, .006, 3), None, b, xf=sh.frame(.30, .125, .0155) @ M(rot=(0, 0, 90)), mirror=True)
    r.add(P.vent(.052, .032, 4, .010), None, b, xf=sh.frame(.37, .110, .0145) @ M(rot=(0, 0, 90)), mirror=True)
    # flank: open structure with a gas strut and hose
    r.add(P.piston(sh.point(.20, .245, -.006), sh.point(.62, .262, -.012), .0085, (b, b), .4), mirror=True)
    r.add(P.cable([core.point(.15, .29, .004), sh.point(.30, .285, -.004), sh.point(.45, .30, -.004), core.point(.70, .30, .002)], .006, 'spiral'), None, b, mirror=True)
    # collar, neck ring
    r.add(sleeve(Loft([sec(.258, .076, .106, 2.6, -.008), sec(.296, .060, .072, 2.3, -.004)], F, .01), .05, .95, .008, .001, .0026), 'armor2', b)
    # back: spine cover, power unit, exhaust vents
    r.add(plate(sh, [(.10, .335, .006, .012), (.10, .455, .006), (.80, .455, .006), (.90, .420, .006, .010), (.82, .330, .008, .014), (.45, .300, .008)], .009, .006, .0028, **EDGE), 'armor', b, mirror=True)
    r.add(P.bolts_on(sh, [(.16, .352), (.16, .438), (.76, .345), (.76, .440)], .0100, h=.0155), None, b, mirror=True)
    pk = Loft([box8(.030, .050, .100, .45, .008, -.130), box8(.062, .076, .136, .36, .010, -.136), box8(.180, .084, .146, .36, .010, -.136), box8(.226, .056, .108, .5, .008, -.122)], F, .008)
    r.add(body(pk, bevel=.005), 'cast', b)
    r.add(plate(pk, rect(.10, .60, .395, .605, .006, .010), .006, .001, .002, recess=(.008, .0026)), 'armor2', b)
    r.add(P.vent(.052, .058, 6, .012), None, b, xf=pk.frame(.36, .5, .0052) @ M(rot=(0, 0, 90)))
    r.add(P.connector(.0095), None, b, xf=pk.frame(.80, .47, 0), mirror=True)
    r.add(P.handle(.070, .020), None, b, xf=pk.frame(.90, .5, -.004) @ M(rot=(0, 0, 90)))
    for a in (.40, .62):
        r.add(P.cable([pk.point(a, .30, -.004), pk.point(a + .06, .285, .022), sh.point(.52 + a * .3, .335, .030), sh.point(.62 + a * .3, .315, .008)], .0062, 'braided'), None, b, mirror=True)
    # shoulder socket on the clavicle
    c, sj = 'clavicle_L', S.head('upperarm_L')
    yoke = Loft([box8(0, .100, .070, .4, .010), box8(.050, .092, .080, .4, .010), box8(sj.y - S.head(c).y - .050, .080, .085, .4, .010)], S.frame(c), .01)
    r.add(body(yoke, bevel=.005), 'frame', c)
    r.add(P.drive(.050, .072, 5, 'cast', 'steel'), None, c, xf=M((0, sj.y - .034, sj.z), (-90, 0, 0)))
    r.decal(P.text(sh, .765, .121, 'M-00', .021, .0226, mat='decal2'), b)


# --------------------------------------------------------------------- head
def head(r, S):
    n = S.head('neck')
    r.add(lathe([(.020, -.028), (.046, -.028, .003), (.046, -.010, .003), (.038, -.006), (.020, -.006)], 48), 'steel', 'spine_03', xf=M(n))
    r.add(P.bellows(n + Vector((.004, 0, -.012)), S.head('head') + Vector((-.004, 0, .012)), ('spine_03', 'head'), (.033, .036), 6, .14, (.032, .035)))
    for y, x in ((.044, .020), (.040, -.034)):
        r.add(P.piston(n + Vector((x, y, -.018)), S.head('head') + Vector((x * .8, y * .95, .018)), .0060, ('neck', 'neck'), .4, ports=False), module='head', mirror=True)
    a, c = n + Vector((-.050, .022, -.012)), S.head('head') + Vector((-.055, .020, .035))
    r.add(P.flex(P.cable([a, a + Vector((-.026, .004, .03)), c + Vector((-.026, .002, -.03)), c], .0055, 'corrugated'), 'spine_03', 'head', a, c), mirror=True)
    b, F = 'head', S.frame('head')
    k = Loft([box8(.004, .100, .078, .5, .010, .010), box8(.045, .150, .108, .45, .014, .010), box8(.105, .178, .128, .42, .018, .006), box8(.165, .172, .126, .42, .020, .000),
              box8(.205, .130, .096, .5, .018, -.006), box8(.234, .098, .072, .5, .012, -.011)], F, .02)
    r.add(body(k, bevel=.006), 'polymer', b)
    o = Loft([box8(.000, .108, .084, .5, .010, .012), box8(.045, .162, .118, .46, .014, .012), box8(.100, .190, .138, .42, .020, .008), box8(.165, .186, .138, .42, .024, .000),
              box8(.212, .142, .106, .5, .022, -.008), box8(.240, .076, .054, .5, .014, -.012)], F, .02)
    # cranium in two halves with a centre ridge, brow lip
    crown = [(.600, .024, .006, .004), (.585, .115, .006, .010), (.640, .215, .008), (.560, .330, .008, .010), (.560, .475, .006), (.985, .470, .006), (.985, .030, .006)]
    r.add(plate(o, crown, .007, .004, .0026, **EDGE), 'armor', b, mirror=True)
    r.add(plate(o, [(.575, -.020, .003), (.575, .020, .003), (.99, .024, .003), (.99, -.024, .003)], .010, .004, .0024), 'accent', b)
    r.add(plate(o, [(.30, .525, .005), (.30, .475, .005), (.99, .475, .005), (.99, .525, .005)], .006, .003, .002), 'armor2', b)
    # visor: glossy cover with two optics and a scan bar behind the brow
    r.add(plate(o, [(.375, -.055, .006, .008), (.375, .055, .006, .008), (.44, .150, .006, .004), (.585, .165, .006, .006), (.590, .020, .006), (.590, -.020, .006), (.585, -.165, .006, .006), (.44, -.150, .006, .004)], .004, .0015, .0016), 'visor', b)
    r.add(P.light_bar(.040, .0075, 3), None, b, xf=o.frame(.505, .098, .0045) @ M(rot=(0, 0, 90)), mirror=True)
    r.add(P.lens(.0085, .008, glass=False), None, b, xf=o.frame(.460, .0, .005))
    # jaw guard on the jaw bone, cheeks on the head
    j = [(.03, -.060, .005, .006), (.03, .060, .005, .006), (.20, .100, .005), (.345, .060, .005, .008), (.345, -.060, .005, .008), (.20, -.100, .005)]
    r.add(plate(o, j, .008, .005, .0024), 'armor', 'jaw')
    r.add(P.vent(.040, .017, 3, .007), None, 'jaw', xf=o.frame(.20, 0, .0128) @ M(rot=(0, 0, 90)))
    r.add(plate(o, [(.06, .118, .005, .006), (.10, .205, .006), (.34, .232, .006, .010), (.555, .205, .006, .010), (.39, .125, .006), (.22, .118, .005)], .007, .004, .0024, **EDGE), 'armor', b, mirror=True)
    r.add(P.bolts_on(o, [(.14, .150), (.36, .205)], .0080, h=.0112), None, b, mirror=True)
    # ear drives
    r.add(P.drive(.027, .026, 3, 'cast', 'steel', 'light', 6), None, b, xf=o.frame(.470, .262, .006), mirror=True)
    r.add(plate(o, [(.10, .300, .005), (.10, .440, .005, .010), (.52, .455, .005, .008), (.52, .335, .005, .008)], .006, .003, .002, recess=(.006, .002)), 'armor2', b, mirror=True)
    r.add(lathe([(0, 0), (.0042, 0), (.0042, .010, .001), (.0020, .014), (.0014, .085), (0, .086)], 10), 'dark', b, xf=o.frame(.52, .335, .004) @ M(rot=(0, -62, 0)))


# ---------------------------------------------------------------------- arm
def arm(r, S):
    sj, L, F = S.head('upperarm_L'), S.length('upperarm_L'), S.frame('upperarm_L')
    # pauldron: three shingled shells on an arm bracket
    G = M((0, sj.y + .024, sj.z + .004), (-8, 0, 0))
    d = Loft([sec(-.088, .070, .060, 2.7), sec(-.040, .084, .076, 2.8), sec(.015, .086, .078, 2.8), sec(.060, .068, .060, 2.6), sec(.088, .034, .030, 2.4)], G, .02)
    pb = 'pauldron_L'
    r.add(plate(d, [(.50, .985, .008, .012), (.50, 1.515, .008, .012), (.70, 1.540, .008), (.975, 1.52, .008), (.975, .98, .008), (.70, .96, .008)], .008, .013, .003, **EDGE), 'armor', pb)
    r.add(plate(d, [(.27, 1.010, .008, .014), (.27, 1.490, .008, .014), (.555, 1.515, .006), (.555, .985, .006)], .007, .0065, .0026, **EDGE), 'armor', pb)
    r.add(plate(d, [(.03, 1.050, .008, .016), (.03, 1.450, .008, .016), (.33, 1.480, .006), (.33, 1.020, .006)], .0065, .0005, .0024, **EDGE), 'armor2', pb)
    r.add(plate(d, [(.56, 1.185, .004, .006), (.56, 1.315, .004, .006), (.90, 1.300, .004, .004), (.90, 1.200, .004, .004)], .004, .0205, .0016), 'accent', pb)
    r.add(P.bolts_on(d, [(.55, 1.04), (.55, 1.46), (.84, 1.05), (.84, 1.45)], .0100, 'hex', h=.0212), None, pb)
    r.add(body(Loft([sec(.070, .058, .050, 2.6), sec(.094, .040, .035, 2.5)], G, 0), bevel=.005), 'armor2', pb)
    r.add(P.bolt(.022, 'hex'), None, pb, xf=G @ M((0, 0, .094)))
    r.add(P.bolts_on(d, [(.32, 1.05), (.32, 1.45)], .0090, h=.0138), None, pb)
    r.decal(P.text(d, .415, 1.25, '07', .034, .0137), pb, both=True)
    # upper arm: ball, yoke, strut, shell
    b = 'upperarm_L'
    r.add(lathe([(0, -.040), (.022, -.036, .004), (.040, -.014, .012), (.040, .014, .012), (.022, .036, .004), (0, .040)], 48), 'chrome', b, xf=M(sj) @ M(rot=(90, 0, 0)))
    r.add(P.strut(S, b, .050, .054, (.10, .84)))
    r.add(P.hub(.036, .016, 6), None, b, xf=F @ M((0, -.026, .030), (90, 0, 0)))
    a = Loft([sec(L * .20, .046, .044, 2.8), sec(L * .36, .056, .052, 2.8), sec(L * .58, .053, .049, 2.8), sec(L * .80, .043, .041, 2.8)], F, .02)
    r.add(plate(a, [(.04, .545, .006, .012), (.04, .955, .006, .012), (.60, .985, .006), (.97, .90, .006, .012), (.97, .60, .006, .012), (.60, .515, .006)], .0065, .003, .0024, **EDGE), 'armor', b)
    r.add(plate(a, [(.12, .02, .006, .008), (.12, .28, .006, .008), (.80, .26, .006, .010), (.80, .04, .006, .010)], .006, .002, .0022, recess=(.007, .002)), 'armor2', b)
    r.add(P.bolts_on(a, [(.14, .60), (.14, .90), (.88, .66), (.88, .84)], .0085, h=.0100), None, b)
    r.add(plate(a, rect(.30, .62, .69, .81, .005, .005), .0035, .0088, .0013), 'armor2', b)
    r.add(P.standoffs(a, [(.14, .60), (.14, .90), (.88, .66), (.88, .84), (.22, .08), (.22, .22), (.70, .10), (.70, .20)], .026), None, b)
    # elbow
    e, FF, LF = 'forearm_L', S.frame('forearm_L'), S.length('forearm_L')
    J = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))        # local Z to -Y (outwards)
    r.add(P.hinge(.034, .092, b, e, light='light'), xf=FF @ J)
    r.add(P.actuator(S, 'elbow', .0105, .46))
    r.add(P.lug(S.acts['elbow'][0], F @ Vector((-.012, 0, L * .27)), .012, .010), None, b)
    r.add(P.lug(S.acts['elbow'][1], FF @ Vector((-.018, 0, LF * .20)), .012, .010), None, e)
    q0, q1 = F @ Vector((.034, .020, L * .55)), FF @ Vector((.040, .016, LF * .30))
    r.add(P.flex(P.cable([q0, F @ Vector((.056, .022, L * .82)), FF @ Vector((.062, .020, LF * .10)), q1], .0062, 'corrugated'), b, e, q0, q1))
    # forearm: strut, clamshell, cuff
    r.add(P.strut(S, e, .044, .048, (.10, .92)))
    f = Loft([sec(LF * .10, .044, .043, 2.8), sec(LF * .30, .058, .054, 2.9), sec(LF * .55, .054, .050, 2.9), sec(LF * .88, .040, .039, 2.8)], FF, .02)
    r.add(plate(f, [(.02, .60, .006, .014), (.02, .90, .006, .014), (.24, .985, .008), (.70, .97, .008), (.97, .92, .006, .008), (.97, .58, .006, .008), (.70, .53, .008), (.24, .515, .008)], .0075, .004, .0028, **EDGE), 'armor', e)
    r.add(plate(f, [(.22, .655, .005, .006), (.22, .845, .005, .006), (.80, .83, .005, .008), (.80, .67, .005, .008)], .0045, .0115, .0016, recess=(.005, .0016)), 'accent', e)
    r.add(plate(f, [(.10, .07, .006, .010), (.10, .43, .006, .010), (.93, .41, .006, .008), (.93, .09, .006, .008)], .0065, .003, .0024, **EDGE), 'armor2', e)
    r.add(P.bolts_on(f, [(.12, .66), (.12, .84), (.90, .63), (.90, .87)], .0085, h=.0120), None, e)
    r.add(P.bolts_on(f, [(.17, .13), (.17, .37), (.86, .14), (.86, .36)], .0080, h=.0100), None, e)
    r.add(P.standoffs(f, [(.12, .66), (.12, .84), (.90, .63), (.90, .87), (.17, .13), (.17, .37), (.86, .14), (.86, .36)], .026), None, e)
    r.add(P.cable([f.point(.12, .0, -.004), f.point(.3, .01, .004), f.point(.7, -.005, .004), f.point(.94, .0, -.004)], .0052, 'braided', clamps=2), None, e)
    r.add(lathe([(.020, LF * .87), (.036, LF * .87, .002), (.039, LF * .89, .002), (.039, LF * .955, .002), (.034, LF * .965, .002), (.020, LF * .965)], 48), 'steel', 'forearm_twist_L', xf=FF)
    r.add(P.hand(S))


# ---------------------------------------------------------------------- leg
def leg(r, S):
    b, F, L = 'thigh_L', S.frame('thigh_L'), S.length('thigh_L')
    J = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    # head of the thigh: yoke that wraps the drive flange
    r.add(P.hub(.052, .020, 8, light=None), None, b, xf=F @ J @ M((0, 0, .020)))
    r.add(bracket([(-.050, -.020, .020), (-.040, .046, .030), (.040, .046, .030), (.050, -.020, .020), (.036, -.100, .010), (-.036, -.100, .010)], .018, .003), 'frame', b, xf=F @ J @ M((0, 0, .020)))
    r.add(P.strut(S, b, .062, .070, (.12, .90)))
    t = Loft([sec(L * .08, .066, .060, 2.9), sec(L * .22, .083, .073, 2.9), sec(L * .45, .080, .070, 2.9), sec(L * .70, .066, .058, 2.8), sec(L * .87, .056, .052, 2.8)], F, .02)
    r.add(plate(t, [(.10, -.120, .008, .014), (.10, .120, .008, .014), (.40, .165, .010), (.78, .150, .008), (.97, .085, .006, .010), (.97, -.085, .006, .010), (.78, -.150, .008), (.40, -.165, .010)], .0085, .005, .0030, groove=(.010, .0022, .0014)), 'armor', b)
    r.add(plate(t, [(.34, -.052, .005, .010), (.34, .052, .005, .010), (.86, .036, .005, .008), (.86, -.036, .005, .008)], .005, .0130, .0018, recess=(.005, .0016)), 'armor2', b)
    r.add(plate(t, [(.02, .640, .008, .012), (.02, .800, .008, .012), (.42, .812, .008), (.80, .800, .008, .012), (.72, .640, .008, .014), (.36, .600, .008)], .0075, .004, .0028, **EDGE), 'armor', b)
    r.add(plate(t, [(.20, .205, .008, .012), (.20, .390, .008, .012), (.76, .380, .008, .014), (.76, .200, .008, .012)], .0065, .002, .0024, **EDGE), 'armor2', b)
    r.add(P.bolts_on(t, [(.17, -.085), (.17, .085), (.76, -.115), (.76, .115)], .0105, 'hex', h=.0140), None, b)
    r.add(P.bolts_on(t, [(.10, .675), (.10, .770), (.70, .690), (.70, .775)], .0095, h=.0120), None, b)
    r.add(P.standoffs(t, [(.17, -.085), (.17, .085), (.76, -.115), (.76, .115), (.10, .675), (.10, .77), (.70, .69), (.70, .775), (.28, .24), (.28, .35), (.68, .24), (.68, .35)], .036, .012), None, b)
    r.add(P.light_bar(.050, .006, 4), None, b, xf=t.frame(.36, .715, .0118))
    # knee: hinge, piston, cap on a swing bracket
    s, G, LS = 'shin_L', S.frame('shin_L'), S.length('shin_L')
    r.add(P.hinge(.046, .118, b, s, light='light'), xf=G @ J)
    r.add(P.actuator(S, 'knee', .0145, .47))
    r.add(P.lug(S.acts['knee'][0], F @ Vector((-.020, 0, L * .33)), .015, .012), None, b)
    r.add(P.lug(S.acts['knee'][1], G @ Vector((-.022, 0, LS * .30)), .015, .012), None, s)
    kc = Loft([sec(-.070, .036, .036, 2.8, .024), sec(-.030, .054, .050, 2.8, .020), sec(.025, .054, .050, 2.8, .020), sec(.066, .034, .036, 2.8, .024)], G, .02)
    r.add(plate(kc, [(.02, -.10, .006, .012), (.02, .10, .006, .012), (.45, .185, .010), (.97, .10, .006, .012), (.97, -.10, .006, .012), (.45, -.185, .010)], .0085, .004, .0032, groove=(.009, .002, .0014)), 'accent', 'kneecap_L')
    r.add(P.bolts_on(kc, [(.45, -.135), (.45, .135)], .0105, 'hex', h=.0130), None, 'kneecap_L')
    r.add(bracket([(-.012, -.010, .004), (.034, -.010, .004), (.034, .012, .004), (-.012, .016, .004)], .008, .0016), 'dark', 'kneecap_L', xf=G @ M((.022, .046, .012), (90, 0, 0)))
    r.add(bracket([(-.012, -.010, .004), (.034, -.010, .004), (.034, .012, .004), (-.012, .016, .004)], .008, .0016), 'dark', 'kneecap_L', xf=G @ M((.022, -.046, .012), (90, 0, 0)))
    q0, q1 = F @ Vector((-.030, .040, L * .60)), G @ Vector((-.030, .034, LS * .30))
    r.add(P.flex(P.cable([q0, F @ Vector((-.052, .054, L * .84)), G @ Vector((-.054, .050, LS * .10)), q1], .0068, 'corrugated'), b, s, q0, q1))
    # shin: core stays when the armour module is gone
    r.add(P.strut(S, s, .054, .060, (.10, .94)))
    r.add(P.cable([G @ Vector((.026, .030, LS * .18)), G @ Vector((.036, .034, LS * .4)), G @ Vector((.032, .030, LS * .7)), G @ Vector((.022, .026, LS * .9))], .0055, 'braided', clamps=2), None, s)
    c = Loft([sec(LS * .12, .058, .053, 2.8, .002), sec(LS * .28, .071, .062, 2.8, -.006), sec(LS * .48, .066, .058, 2.8, -.004), sec(LS * .78, .049, .047, 2.8, .002), sec(LS * .97, .046, .045, 2.8, .004)], G, .02)
    k = 'shin_L'
    r.add(plate(c, [(.00, -.130, .008, .012), (.00, .130, .008, .012), (.30, .172, .010), (.70, .155, .010), (.975, .185, .006, .010), (.975, -.185, .006, .010), (.70, -.155, .010), (.30, -.172, .010)], .0085, .005, .0030, groove=(.010, .0022, .0014)), 'armor', s, k)
    r.add(plate(c, [(.12, -.045, .005, .010), (.12, .045, .005, .010), (.80, .030, .005, .006), (.80, -.030, .005, .006)], .005, .0130, .0018, recess=(.005, .0016)), 'armor2', s, k)
    for a in (1, -1):
        r.add(plate(c, [(u, a * v, *q) for u, v, *q in ((.05, .215, .008, .012), (.03, .420, .008, .010), (.48, .435, .010), (.68, .330, .010), (.93, .300, .006, .008), (.93, .225, .006, .008), (.60, .195, .008))], .0075, .004, .0028, **EDGE), 'armor', s, k)
        r.add(P.bolts_on(c, [(.12, a * .250), (.12, a * .385), (.84, a * .262)], .0095, h=.0120), None, s, k)
    r.add(P.standoffs(c, [(.07, -.095), (.07, .095), (.92, -.15), (.92, .15), (.12, .25), (.12, .385), (.12, -.25), (.12, -.385)], .028, .011), None, s, k)
    r.add(P.vent(.044, .026, 4, .008), None, s, k, xf=c.frame(.36, .670, .0118))
    r.add(P.bolts_on(c, [(.07, -.095), (.07, .095), (.92, -.150), (.92, .150)], .0100, 'hex', h=.0140), None, s, k)
    # ankle: cross joint, achilles cylinder, foot
    A = S.head('foot_L')
    r.add(P.hinge(.030, .084, 'foot_L', s), xf=M(A) @ M(rot=(90, 0, 0)))
    r.add(P.actuator(S, 'ankle', .0110, .42))
    r.add(P.lug(S.acts['ankle'][0], G @ Vector((-.014, 0, LS * .47)), .012, .010), None, s)
    r.add(P.lug(S.acts['ankle'][1], A + Vector((-.045, 0, -.030)), .012, .010), None, 'foot_L')
    for a in (1, -1):
        r.add(bracket([(-.026, -.050, .004), (.030, -.050, .004), (.020, .010, .016), (-.018, .010, .016)], .010, .002), 'frame', 'foot_L', xf=M(A + Vector((0, a * .037, 0)), (90, 0, 0)))
    r.add(P.foot(S))


# ------------------------------------------------------------------- damage
def damage(r, S):
    sj, hj, n = S.head('upperarm_L'), S.head('thigh_L'), S.head('neck')
    def put(name, bone, xf, size, seed, fn=r.wound):
        g = P.stump(*size, seed=seed).xf(xf)
        fn(name, Group([(a, m, bone) for a, m, _ in g.items]))
    put('arm_L', 'clavicle_L', M((0, sj.y + .004, sj.z), (-90, 0, 0)), (.047, .050), 3)
    put('leg_L', 'hips', M((0, hj.y + .012, hj.z), (-120, 0, 0)), (.056, .060), 5)
    put('head', 'spine_03', M(n + Vector((0, 0, .022))), (.044, .050), 8)
    put('arm_L', 'upperarm_L', look(sj + Vector((0, .006, -.002)), (0, -1, .25)), (.040, .045), 11, r.cap)
    put('leg_L', 'thigh_L', look(hj + Vector((0, -.006, .010)), (0, -.45, 1)), (.050, .050), 13, r.cap)
    put('head', 'head', M(S.head('head') + Vector((0, 0, .008)), (180, 0, 0)), (.040, .045), 17, r.cap)


if __name__ == '__main__':
    a = args()
    out, modes = a[0], a[1:] or ['studio']
    if 'export' in modes:
        from kit import pipeline
        size = int(modes[-1]) if modes[-1].isdigit() else 2048
        pipeline.robot('mannequin', build, skeleton, PALETTE, out, size)
        sys.exit(0)
    reset()
    MT.palette('mannequin', **PALETTE)
    t = time.time()
    S = skeleton()
    if 'stats' in modes:
        with quality('game'):
            lo = build(S)
        st = lo.stats()
        print('GAME TRIS', sum(v for k, v in st.items() if not k.startswith(('wound', 'cap', 'decal_flip'))), st)
    with quality('high'):
        hi = build(S)
    st = hi.stats()
    print('HIGH TRIS', sum(st.values()), st, 'build s', round(time.time() - t, 1))
    armature, objs = hi.build()
    print('OBJECTS s', round(time.time() - t, 1), flush=True)
    H = S.height
    if 'rest' in modes:
        R.cycles(64, (900, 1200)); R.studio(H)
        R.turntable(out, 'rest', H, ('front', 'side', 'back'))
    if 'studio' in modes:
        rig.orthodox(armature, S)
        R.cycles(160, (1200, 1500)); R.studio(H)
        R.turntable(out, 'stance', H, ('front34', 'side', 'back34'))
    if 'loss' in modes:
        rig.orthodox(armature, S)
        show_loss(objs, 'arm_L', 'head', 'shin_L', 'shin_R')
        R.cycles(160, (1200, 1500)); R.studio(H)
        R.turntable(out, 'loss', H, ('front34',))
        c = armature.pose.bones['spine_03'].matrix.translation
        R.cycles(160, (1500, 1000))
        R.camera(c + Vector((1.5, .55, .55)), c + Vector((.05, .12, .22)), 75); R.shot(out + '/loss_close.png')
        show_loss(objs)
    if 'hands' in modes:
        rig.orthodox(armature, S)
        R.cycles(128, (1500, 1000)); R.studio(H)
        h = armature.pose.bones['hand_L'].matrix.translation
        for i, d in enumerate(((.55, -.45, .12), (-.35, -.62, .15))):
            R.camera(h + Vector(d), h + Vector((.02, .02, .03)), 70); R.shot(out + f'/hand_{i}.png')
        h = armature.pose.bones['foot_L'].matrix.translation
        R.camera(h + Vector((.75, -.75, .30)), h + Vector((.05, 0, -.02)), 70); R.shot(out + '/foot.png')
        c = armature.pose.bones['head'].matrix.translation
        R.camera(c + Vector((.95, -.80, .10)), c + Vector((.0, 0, .08)), 85); R.shot(out + '/head.png')
    if 'close' in modes:
        rig.orthodox(armature, S)
        R.cycles(160, (1500, 1200)); R.studio(H)
        c = armature.pose.bones['spine_03'].matrix.translation
        R.orbit(-48, H, 3.0, 4, 62, target_z=c.z + .08); R.shot(out + '/close_torso.png')
        R.orbit(-60, H, 3.0, 2, 62, target_z=.50); R.shot(out + '/close_legs.png')
        R.orbit(-150, H, 3.0, 8, 62, target_z=c.z + .06); R.shot(out + '/close_back.png')
