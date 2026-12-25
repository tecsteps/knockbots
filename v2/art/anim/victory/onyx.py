"""Onyx's ten victory moves: no pose, no joke, no camera until it finds you. It has not calmed down, it has only run out of enemy. See v2/docs/VICTORY.md.
It hangs forward from the hips, the claws reach the knees; the only time it stands up is `roar`. LIDS says what the bellows on its shoulder blades do (robots/onyx/bellows.py), FIRE how far its fire swells."""
import math
import layers
own = layers.own('onyx/own.py')                             # its stance first
import base as B                                            # noqa: E402
from base import *                                          # noqa: E402,F403

TABLE = dict(stillhungry=dict(mood='big'), roar=dict(mood='big', more=dict(p=5)), tearfloor=dict(mood='big', without='ab'), halves=dict(mood='medium', without='ab'), hornhide=dict(mood='medium', without='h', more=dict(t=5)), quench=dict(mood='medium', without='b'),
             circle=dict(mood='medium', without='abcd'), closewound=dict(mood='small', more=dict(c=6)), almostcalm=dict(mood='small'), turnback=dict(mood='small', without='cd', more=dict(w=5)))
CAMERA = dict(stillhungry=[(0, 0, 4.9, 1.10, .95, 0), (50, 0, 4.6, 1.10, 1.0, 0), (70, 0, 4.0, 1.18, 1.15, 0), (112, 0, 3.8, 1.16, 1.15, 0)], roar=[(0, 0, 4.9, 1.10, .95, 0), (24, 0, 4.8, 1.20, 1.10, 0), (60, 0, 4.4, 1.30, 1.2, 0)],
              tearfloor=[(0, 0, 4.9, 1.05, .9, 0), (28, 0, 4.8, .90, .7, 0), (104, 0, 4.6, 1.0, .85, 0)], halves=[(0, 0, 4.8, 1.10, 1.0, 0), (24, 0, 4.0, 1.20, 1.15, 0)], hornhide=[(0, 0, 4.8, 1.12, 1.0, 0), (30, 0, 4.0, 1.25, 1.15, 0)],
              quench=[(0, 0, 4.8, 1.08, .95, 0), (30, 0, 4.2, 1.0, .9, 0)], circle=[(0, 0, 5.0, 1.05, .85, 0), (30, 0, 5.4, 1.0, .75, .1), (120, 0, 5.2, 1.0, .8, .1)], closewound=[(0, 0, 4.7, 1.15, 1.05, 0), (24, 0, 4.0, 1.20, 1.1, 0)],
              almostcalm=[(0, 0, 4.8, 1.10, 1.0, .1), (34, 0, 4.4, 1.14, 1.05, .1)], turnback=[(0, 0, 4.8, 1.15, 1.0, 0), (40, 0, 5.2, 1.15, .95, 0)])
# The last look: round to his front, where no shoulder covers the face.
for _m, _k in dict(stillhungry=[(158, 30, 3.8, 1.16, 1.3, 0)], roar=[(68, 0, 4.4, 1.3, 1.2, 0), (118, 20, 4.4, 1.3, 1.2, 0)], tearfloor=[(176, 38, 4.6, 1, 1, 0)], halves=[(74, 0, 4, 1.2, 1.15, 0), (124, 22, 4, 1.2, 1.15, 0)], quench=[(74, 0, 4.2, 1, 0.9, 0), (124, 32, 4.2, 1, 1, 0)], closewound=[(44, 0, 4, 1.2, 1.1, 0), (94, 24, 4, 1.2, 1.1, 0)], almostcalm=[(62, 0, 4.4, 1.14, 1.05, 0.1), (112, 36, 4.4, 1.14, 1.15, 0.1)]).items():
    CAMERA[_m] += _k
# move -> (period in frames, [(frame, middle, swing)]): how the lids pump, degrees. The hold: LIDS[m + '_hold'], or the last key with a period of 40.
LIDS = dict(stillhungry=(30, [(0, 11, 9), (60, 11, 9), (74, 2, 1), (94, 2, 1), (112, 12, 9)]), roar=(16, [(0, 9, 6), (20, 14, 9), (44, 24, 2), (48, 24, 2), (54, 0, 0), (114, 1, 1)]), tearfloor=(30, [(0, 11, 9)]), halves=(36, [(0, 11, 8), (60, 7, 5)]),
            hornhide=(24, [(0, 11, 8), (30, 4, 3), (102, 4, 3)]), quench=(48, [(0, 9, 7), (40, 6, 4)]), circle=(24, [(0, 11, 9)]), closewound=(30, [(0, 14, 9), (24, 12, 7), (70, 1, 1)]), almostcalm=(24, [(0, 12, 9), (24, 4, 3), (36, 0, 0), (70, 0, 0), (82, 13, 10)]), turnback=(24, [(0, 11, 9)]))
FIRE = dict(stillhungry=[(0, 1), (56, 1), (70, 2.2), (126, 1.6)], roar=[(0, 1), (18, 1.4), (46, 3.2), (50, .12), (114, .3)], tearfloor=[(0, 1), (26, 2), (104, 1.2)], halves=[(0, 1), (90, .8)], hornhide=[(0, 1), (30, .6), (102, .7)], quench=[(0, 1), (30, 1.6), (92, .6)],
            circle=[(0, 1)], closewound=[(0, 2.2), (30, 1.7), (50, 1.1), (72, .5), (90, .5)], almostcalm=[(0, 1.4), (34, .22), (70, .22), (84, 1.5)], turnback=[(0, 1.2), (78, .8)])
CLAW = ('middle_03_R', .0223, .6803, .8335, 0, 1, .2)
# never with `again`: that repeats through the hold too
AIR = dict(quench=[('puff', 36, 40, 0, .8, *CLAW), ('leak', 38, 88, 0, 1, *CLAW)], tearfloor=[('stamp', 26, 27, 0, 1, 'toe_L', .45, 0, 0, 0, 1, 0)] + [('stamp', f, f + 1, 0, .4, 'toe_L', .25, 0, 0, -.6, .6, 0) for f in range(38, 96, 8)],
           roar=[('puff', 44, 47, 0, .8, 'spine_03', -.25, 1.5, 0, -1, .8, 0)] + [('smoke', f, f + 3, 0, .4, 'spine_03', -.2, 1.55, 0, 0, 1, 0) for f in (56, 70, 84)], closewound=[('leak', 14, 66, 0, .6, 'spine_03', .15, 1.35, 0, 1, .3, 0)], turnback=[('stamp', 50, 51, 0, .6, 'toe_L', .1, 0, 0, 0, 1, 0)])
BONES = {}


def extra(eye):
    return []


def post(glb):
    layers.onyx(glb, LIDS)


cs, LOW, WIN_A, WIN_B, ST = own.cs, own.LOW, own.WIN_A, own.WIN_B, own.STANCE
ARMS = {k: LOW[k] for k in ('hL', 'hR', 'eL', 'eR', 'gL', 'gR')}
CAM = {**LOW, 'pel': (-38, 30, 0), 'chest': (-46, 54, 0), 'head': (-58, -6, 6), 'hip': (-.075, -.015, -.300), 'jaw': (3,)}           # low, face to you


def turn(c, f=2, R=(-.30, -.23, -62), L=(.26, .20, -26)):
    """Drags the feet round: the claws point at the camera."""
    c.hold('R', f, heel=own.HEELUP['R']); c.step('R', f, f + 9, x=R[0], y=R[1], yaw=R[2], ref=0, lift=.05, heel=14, land='ball', peel=26); c.step('L', f + 10, f + 20, x=L[0], y=L[1], yaw=L[2], ref=0, lift=.05, heel=0, land='flat', peel=18)


def rock(c, a, b, base, amp=1.0, per=40):
    """Rocks as if hung on a chain, from frame a to b, round a pose."""
    for f in range(a, b + 1, 5):
        w = math.sin(math.tau * (f - a) / per); c.k(f, hip=add(base['hip'], (.014 * w * amp, .008 * w * amp, 0)), chest=add(base['chest'], (-2.2 * w * amp, 1.2 * w * amp, -1.8 * w * amp)))


@move('stillhungry', 126, hold=(1, 40, [(40, 0, 0, 0), (60, 0, -2, 8), (90, 0, -2, 8), (110, 0, 0, 0)]))
def stillhungry(c):
    """Goes on looking for something to hit: left, right, turns the head further than it should, and sees you. One step nearer."""
    c.k(12, hip=(-.06, .02, -.300), pel=(-10, 30, 3), chest=(22, 54, 4), head=(48, 10, -6), hR=cs(.60, .28, -.02), eR=(-.2, 1, -.1), gR=.08, hL=cs(.42, .44, -.20)); c.k(20, head=(54, 8, -9), chest=(26, 55, 4)); c.event(9, 'servo', .7)
    c.k(30, hip=(-.05, -.05, -.310), pel=(-30, 31, -3), chest=(-40, 56, -5), head=(-10, 12, 8), hL=cs(.60, .26, -.02), eL=(-.2, 1, -.1), gL=.08, hR=cs(.44, .44, -.20), gR=.3); c.event(28, 'servo', .6); c.k(48, pel=(-44, 31, -3), chest=(-74, 57, -5), head=(-136, 8, 14)); c.event(42, 'creak', .7); c.k(58, head=(-136, 8, 14), chest=(-74, 57, -5))
    c.k(68, 'hit', head=(-62, -4, 3)); c.event(68, 'silence', 1); c.k(66, **ARMS); c.k(74, pel=(-40, 32, 0), chest=(-50, 57, 0), hip=(-.07, -.02, -.320)); c.k(92, head=(-62, -6, 14), jaw=2); c.k(94, chest=(-50, 58, 0), hip=(-.07, -.02, -.325)); c.hold('L', 94); c.step('L', 94, 110, x=.36, y=.05, yaw=-52, ref=0, lift=.07, heel=0, land='heel', peel=24); c.event(110, 'boot_l', .8)
    E = dict(hip=(.02, -.06, -.300), pel=(-44, 31, 2), chest=(-52, 56, 0), head=(-60, -9, 14), jaw=(8,)); c.hold('R', 112, heel=30); c.k(114, **E); c.k(126, **E, **ARMS)


@move('roar', 114, hold=(.3, 120, []))
def roar(c):
    """Rears up for the only time, claws open, all seams flare, and the roar never comes: the fire goes silent instead."""
    turn(c, 1); c.k(14, hip=(-.08, -.01, -.340), pel=(-38, 40, 0), chest=(-46, 74, 0), head=(-54, 34, 0), hL=cs(.40, .20, -.30), hR=cs(.38, .20, -.34), gL=.8, gR=.8); c.event(12, 'inhale', .8); c.k(22, hip=(-.08, -.01, -.350), chest=(-46, 76, 0)); c.event(26, 'fan_open', .7)
    U = dict(hip=(-.02, -.01, -.060), pel=(-44, 2, 0), chest=(-54, -4, 0), head=(-58, -20, 0), hL=cs(.20, .68, .16), hR=cs(.18, .70, .20), eL=(-.4, .5, -.8), eR=(-.4, .5, -.8), gL=.02, gR=.02, tL=(60,), tR=(60,), uL=(4, 14), uR=(4, 14), jaw=(22,)); c.k(42, **U); c.event(40, 'boom', .8); c.k(48, **{**U, 'chest': (-54, -8, 0), 'head': (-58, -24, 0)}); c.event(49, 'silence', 1)
    c.k(70, **{**U, 'chest': (-54, -7, 0), 'head': (-58, -22, 0)}); c.k(84, head=(-58, 4, 0), jaw=(4,)); c.event(80, 'creak', .4); E = dict(CAM, hip=(-.07, -.015, -.240), chest=(-48, 44, 0), pel=(-40, 24, 0), head=(-60, -2, -8), tL=ST['tL'], tR=ST['tR'], uL=ST['uL'], uR=ST['uR'], bL=ST['bL'], bR=ST['bR'])
    c.k(80, hL=U['hL'], hR=U['hR'], hip=U['hip'], pel=U['pel'], chest=(-54, -4, 0), gL=.02, gR=.02); c.k(102, **{k: v for k, v in E.items() if k != 'jaw'}); c.k(114, **E)


@move('tearfloor', 132, hold=(1, 40, []))
def tearfloor(c):
    """Drives both claws into the floor and pulls four furrows towards itself, slowly, with a look at nobody. Then it looks up."""
    c.k(16, hip=(-.10, -.01, -.120), pel=(-32, 8, 0), chest=(-28, 20, 0), head=(-6, 24, 0), hL=cs(.26, .58, .24), hR=cs(.22, .60, .28), eL=(-.4, 1, -.3), eR=(-.4, 1, -.3), gL=.05, gR=.05, uL=(0, 14), uR=(0, 14), jaw=10)
    c.k(26, hip=(-.02, -.012, -.390), pel=(-26, 48, 0), chest=(-20, 84, 0), head=(-6, 62, 0), gL=.42, gR=.42, eL=(-.4, 1, .2), eR=(-.4, 1, .2), bL=(-24, 0), bR=(-24, 0), jaw=(0, 'hit')); c.k(36, hip=(-.03, -.012, -.400), pel=(-26, 48, 0), chest=(-20, 85, 0), head=(-6, 64, 0)); c.k(66, chest=(-24, 84, 5), head=(-8, 62, 4))
    c.k(96, hip=(-.200, -.012, -.420), pel=(-26, 44, 0), chest=(-18, 80, 0), head=(-6, 58, 0), gL=.55, gR=.55); c.k(108, hip=(-.150, -.015, -.410), chest=(-17, 74, 0), head=(-20, 34, -4)); E = {**WIN_B, 'head': (-52, -4, -12)}; c.k(124, **E); c.k(132, **E); z = .030
    c.strike('L', [(0, (.4, .3, .8)), (18, (.62, .34, 1.30)), (26, (.78, .20, z), 'hit'), (36, (.78, .20, z)), (96, (.36, .24, z)), (104, (.34, .26, .06)), (118, (.36, .30, .26))], [(16, 0), (24, 1), (98, 1), (118, 0)]); c.strike('R', [(0, (.3, -.3, .8)), (18, (.58, -.36, 1.30)), (26, (.72, -.22, z), 'hit'), (38, (.72, -.22, z)), (98, (.28, -.27, z)), (106, (.27, -.29, .06)), (120, (.30, -.32, .26))], [(16, 0), (24, 1), (100, 1), (120, 0)])
    c.hold('R', 20, heel=20); c.hold('R', 30, heel=42); c.hold('R', 132, heel=42); c.ring(26, 'chest', (0, 2.0, 0), 7, .2); c.event(26, 'boom', .8)
    for f in (40, 58, 76): c.event(f, 'scratch', .7)
    c.event(116, 'servo', .4)


@move('halves', 120, hold=(.8, 60, [(20, 0, 0, 0), (32, 14, 8, 0), (52, 14, 8, 0), (64, 0, 0, 0)]))
def halves(c):
    """Holds up its own two claws and looks from one to the other. Then at your two hands. Lowers one."""
    turn(c, 1); K_ = dict(hip=(-.05, -.015, -.200), pel=(-40, 18, 0), chest=(-50, 34, 0)); c.k(24, **K_); G = dict(eL=(-.2, 1, -.5), eR=(-.2, 1, -.5), tL=(110,), tR=(110,), bL=(-10, 0), bR=(-10, 0), uL=(8, 8), uR=(8, 8)); c.k(28, **G, hL=cs(.46, .32, .12), hR=cs(.44, .32, .16), gL=.12, gR=.12); c.event(26, 'fists_up', .4)
    c.k(18, head=(-40, 6, 0)); c.k(34, head=(-28, 10, -6)); c.k(46, head=(-28, 10, -6), gL=.45); c.event(42, 'clack', .4); c.k(52, gL=.10); c.k(54, head=(-86, 10, 6)); c.k(66, head=(-86, 10, 6), gR=.45); c.event(62, 'clack', .4); c.k(72, gR=.10); c.k(76, head=(-58, 14, 0)); c.k(82, head=(-58, 14, 0)); c.k(80, **G, hL=cs(.46, .32, .12), hR=cs(.44, .32, .16)); c.event(80, 'silence', .6)
    D = dict(hL=LOW['hL'], eL=LOW['eL'], tL=ST['tL'], bL=ST['bL'], uL=ST['uL'], gL=.16); c.k(98, **D); c.k(96, head=(-58, -6, 12)); c.event(94, 'servos_down', .4); rock(c, 88, 108, K_, .5); c.k(120, **K_, **D, head=(-58, -6, 12), hR=cs(.44, .32, .15), eR=G['eR'], tR=G['tR'], bR=G['bR'], uR=G['uR'], gR=.10)


@move('hornhide', 102, hold=(.4, 120, [(30, 0, 0, 0), (42, 16, -4, 0), (60, 16, -4, 0), (74, 0, 0, 0)]))
def hornhide(c):
    """The light falls on the broken horn. It turns that side away and pulls a shoulder in front of it."""
    turn(c, 1); K_ = dict(hip=(-.06, -.015, -.260), pel=(-40, 26, 0), chest=(-50, 46, 0)); c.k(24, **K_, **ARMS); c.k(22, head=(-58, -4, 4)); c.k(36, head=(-58, -4, 4)); c.k(35, chest=(-50, 46, 0)); c.event(34, 'silence', .5); c.k(41, 'hit', head=(-100, 14, -8), chest=(-72, 48, 6)); c.event(40, 'creak', .8); T = dict(hL=cs(.44, -.02, .16), eL=(.0, 1, .0), gL=.45, uL=(20, 26), tL=(60,), bL=(0, 0))
    c.k(40, **{k: ARMS[k] for k in ('hL', 'eL', 'gL')}, uL=ST['uL'], tL=ST['tL'], bL=ST['bL']); c.k(56, **T); E = dict(hip=(-.07, .0, -.290), pel=(-48, 28, 2), chest=(-80, 50, 8), head=(-104, 16, -10)); c.k(58, **E); c.event(56, 'clank', .5); c.k(102, **E, **T, hR=ARMS['hR'], eR=ARMS['eR'], gR=ARMS['gR'])


@move('quench', 120, hold=(.8, 60, []))
def quench(c):
    """Presses the glowing claw against its own thigh until it stops glowing. No reaction. It looks at you all the time."""
    turn(c, 1, (-.30, -.23, -50), (.30, .20, -14)); K_ = dict(hip=(-.07, -.02, -.230), pel=(-32, 26, 0), chest=(-32, 48, 2), head=(-54, 2, 0)); c.k(24, **K_, hL=LOW['hL'], eL=LOW['eL'], gL=.2); c.k(20, hR=cs(.46, .36, .06), eR=(-.3, 1, -.3), gR=.05, tR=(60,)); c.event(16, 'crackle', .5)
    Q = dict(eR=(-.6, 1, .1), tR=(62,), gR=(.34,), bR=(16, 0)); c.k(36, 'hit', **Q, hR=cs(.330, .215, -.420)); c.event(36, 'tss', 1).event(40, 'hiss', .9); c.k(86, **Q, hR=cs(.315, .200, -.430)); c.k(40, head=(-56, -2, 6)); c.k(84, head=(-56, -2, 8)); rock(c, 44, 84, K_, .6); c.event(64, 'hiss', .4).event(88, 'quiet', .5)
    c.k(102, hR=LOW['hR'], eR=LOW['eR'], tR=ST['tR'], bR=ST['bR'], gR=.3); c.k(108, gR=.08); c.k(120, **{**K_, 'head': (-56, -2, 8)}, hR=LOW['hR'], eR=LOW['eR'], tR=ST['tR'], bR=ST['bR'], gR=.2, hL=LOW['hL'], eL=LOW['eL'], gL=.2)


@move('circle', 132, hold=(1, 40, []))
def circle(c):
    """Walks a tight half circle, low, like something on a chain, and stops where the chain would end. It pulls once. Nothing."""
    H = dict(hip=(-.05, -.01, -.360), pel=(-20, 42, 0), chest=(-14, 72, 0)); A = dict(hL=cs(.60, .26, .00), hR=cs(.56, .28, -.06), eL=(-.3, 1, .1), eR=(-.3, 1, .1), gL=.10, gR=.10); c.k(12, **H, **A, head=(10, 10, 0)); c.k(4, head=(0, 8, 0))
    # The right boot is the heavy one: a long slow drag and a drop. The left hurries after it. Between the pairs it waits and listens to the chain; the last step is dragged, half as far.
    W_ = [('L', 6, 9, .22, .02, -34, 0), ('R', 17, 16, -.12, -.30, -76, 1), ('L', 34, 8, .17, -.14, -70, 0), ('R', 54, 18, -.21, -.15, -108, 1), ('L', 73, 8, .03, -.23, -101, 0), ('R', 87, 15, -.24, -.03, -128, .6)]; yaw = [-34, -52, -70, -88, -100, -112]
    for i, (s, f, n, x, y, w, load) in enumerate(W_):
        g = f + n; c.hold(s, f); c.step(s, f, g, x=x, y=y, yaw=w, ref=0, lift=.05 + .05 * load, heel=8 if s == 'R' else 0, land='ball' if s == 'R' else 'flat', peel=24); r = (4 + 5 * load) * (1 if s == 'L' else -1); z = yaw[i]
        c.k(f + n * .55, hip=(-.05, -.04 - .012 * i, -.352 + .024 * load), pel=(z + 14, 41, r * .6), chest=(z + 4, 71 - 3 * load, r), head=(max(-150, z - 18), 12, -r))      # it rises over the boot that carries
        c.k(g + 2, hip=(-.05, -.045 - .012 * i, -.350 - .026 * load), pel=(z + 13, 42, -r * .3), chest=(z + 2, 72 + 4 * load, -r * .4))      # and drops onto the one that lands
        a = 'hR' if s == 'L' else 'hL'; c.k(f + n * .5, **{a: cs(.70, .24, .04)}); c.k(g + 4, **{a: cs(.50, .28, -.06)})
    c.k(47, chest=(-74, 70, 2), head=(-128, 2, 6))      # a look over the shoulder, back along the chain
    c.k(108, 'hit', hip=(-.02, -.11, -.330), pel=(-98, 34, 0), chest=(-108, 58, 6), head=(-88, -4, 10)); c.event(108, 'clank', .9); c.k(113, hip=(-.08, -.09, -.350), chest=(-104, 64, -4)); E = dict(hip=(-.06, -.10, -.345), pel=(-96, 38, 0), chest=(-102, 64, 0), head=(-76, -6, 8)); c.event(118, 'silence', .6); c.k(122, **E); c.k(132, **E, **A)


@move('closewound', 90, hold=(.6, 60, []))
def closewound(c):
    """The open seams close from the outside in, one after the other. It watches the last one until it is shut."""
    turn(c, 1); K_ = dict(hip=(-.05, -.015, -.220), pel=(-42, 18, 0), chest=(-52, 34, 0)); c.k(24, **K_, hL=cs(.34, .46, -.30), hR=cs(.32, .48, -.34), eL=LOW['eL'], eR=LOW['eR'], gL=.3, gR=.3)
    for i, (f, y, p) in enumerate(((26, -30, 28), (38, -88, 28), (50, -44, 36), (62, -58, 42))): c.k(f, head=(y, p, 0)); c.k(f + 5, head=(y, p, 0)); c.event(f + 2, 'clack', .4 + .1 * i); c.k(f + 2, chest=(-52, 34, (-1) ** i * 2.5)); c.k(f + 7, chest=(-52, 34, 0))
    c.k(76, head=(-58, 40, 0)); c.event(68, 'quiet', .5); c.k(86, head=(-58, 0, 6)); c.k(90, **K_, head=(-58, 0, 6), hL=cs(.34, .46, -.30), hR=cs(.32, .48, -.34), gL=.3, gR=.3)


@move('almostcalm', 108, hold=(1.6, 40, []))
def almostcalm(c):
    """For one breath the shoulders stop pumping and it looks at the loser almost calmly. Then the bellows start again."""
    c.k(14, chest=(-26, 52, 0), hip=(-.07, -.02, -.230), head=(-8, 10, -3)); c.k(32, hip=(-.05, -.02, -.150), pel=(-34, 14, 0), chest=(-28, 27, 0), head=(-8, 12, 0), hL=cs(.34, .44, -.40), hR=cs(.32, .46, -.42), eL=LOW['eL'], eR=LOW['eR'], gL=.5, gR=.5); c.event(34, 'silence', 1); C_ = dict(hip=(-.05, -.02, -.152), pel=(-34, 14, 0), chest=(-28, 28, 0)); c.k(68, **C_, head=(-8, 13, 7)); c.k(50, head=(-8, 14, 7)); c.k(66, hL=cs(.34, .44, -.40), hR=cs(.32, .46, -.42), gL=.5, gR=.5)
    c.k(76, 'hit', chest=(-24, 52, 5), hip=(-.075, -.015, -.250), pel=(-32, 28, 0), head=(-8, -2, -4)); c.event(74, 'inhale', .9); c.k(80, **ARMS); c.event(86, 'exhale', .7); E = dict(LOW, hip=(-.075, -.015, -.290), chest=(-26, 56, 0), pel=(-32, 30, 0), head=(-8, -6, 6)); rock(c, 84, 98, E, 1.2, 28); c.k(108, **E)


@move('turnback', 84, hold=(.8, 60, []))
def turnback(c):
    """Simply turns round and goes. Two steps, then only the seams are to be seen. It stops there."""
    c.hold('R', 3, heel=own.HEELUP['R']); c.step('R', 3, 14, x=-.24, y=-.22, yaw=-110, ref=0, lift=.05, heel=12, land='ball', peel=26); c.k(10, hip=(-.06, -.02, -.240), pel=(-64, 26, 0), chest=(-60, 46, 0), head=(-20, 4, 0)); c.step('L', 15, 28, x=-.22, y=.20, yaw=-168, ref=0, lift=.07, heel=0, land='flat', peel=24); c.k(26, hip=(-.10, .0, -.250), pel=(-140, 24, 0), chest=(-134, 44, 0), head=(-104, 6, 0))
    c.k(18, **ARMS); c.hold('R', 32, heel=12); c.step('R', 32, 46, x=-.62, y=.10, yaw=-176, ref=0, lift=.07, heel=0, land='heel', peel=34); c.k(40, hip=(-.32, .10, -.250), pel=(-172, 26, -3), chest=(-174, 48, -4), head=(-170, 12, 0)); c.step('L', 48, 62, x=-.78, y=.34, yaw=-180, ref=0, lift=.07, heel=0, land='heel', peel=34)
    E = dict(hip=(-.68, .20, -.270), pel=(-178, 28, 0), chest=(-180, 52, 0), head=(-180, 18, 0)); c.k(58, hip=(-.60, .20, -.250), pel=(-178, 26, 3), chest=(-180, 48, 4), head=(-180, 14, 0)); c.k(72, **E); c.event(72, 'silence', .6); c.k(84, **E, **ARMS)


# The end pose goes on (base.BEATS): he looks at the one who lost, and something small happens a second time.
B.BEATS.update(
    stillhungry=dict(head=[(40, None), (50, (46, 4, -10)), (80, (46, 4, -10)), (90, None), (130, (0, 0, 0)), (142, (0, -2, 12)), (190, (0, -2, 12)), (204, None)], gR=[(136, None), (142, .55), (152, .05), (170, None)], ev=[(42, 'servo', .4), (142, 'clack', .4)]),
    roar=dict(chest=[(90, None), (98, (0, -9, 3)), (106, (0, 5, 0)), (120, None)], head=[(30, None), (40, (44, 6, 0)), (66, (44, 6, 0)), (76, None), (90, (0, 0, 0)), (98, (0, -10, 6)), (112, None)], ev=[(98, 'inhale', .5), (106, 'exhale', .6)], air=[('smoke', 106, 109, .5, 'spine_03', -.2, 1.55, 0, 0, 1, 0)]),
    tearfloor=dict(head=[(40, None), (50, (40, 8, 0)), (78, (40, 8, 0)), (88, None)], hR=[(100, None), (108, (.10, 0, -.06)), (126, (-.10, .02, -.06)), (140, None)], ev=[(112, 'scratch', .6)]),
    halves=dict(head=[(40, None), (50, (-26, 10, 0)), (80, (-26, 10, 0)), (90, None), (120, (0, 0, 0)), (132, (40, 10, 0)), (170, (40, 10, 0)), (184, None)], gR=[(50, None), (58, .5), (68, .05), (80, None)], gL=[(136, None), (144, .6), (156, .05), (170, None)], ev=[(58, 'clack', .4), (144, 'clack', .4)]),
    hornhide=dict(head=[(70, None), (80, (26, -8, 0)), (96, (26, -8, 0)), (106, None), (150, (0, 0, 0)), (156, (-8, 8, 0)), (190, (-8, 8, 0)), (204, None)], ev=[(156, 'creak', .5)]),
    quench=dict(head=[(60, None), (70, (10, 26, 0)), (116, (10, 26, 0)), (126, None)], hR=[(60, None), (76, (.06, 0, .12)), (116, (.06, 0, .12)), (134, None)], gR=[(60, None), (76, .05), (96, .5), (106, .05), (134, None)], ev=[(76, 'crackle', .4)]),
    circle=dict(chest=[(100, None), (104, (0, -10, 7)), (110, (0, 6, -4)), (124, None)], hip=[(98, None), (104, (.05, 0, .02)), (112, (-.03, 0, 0)), (126, None)], head=[(30, None), (40, (54, 2, 0)), (70, (54, 2, 0)), (80, None), (98, (0, 0, 0)), (104, (-6, -10, 6)), (118, None)], ev=[(104, 'clank', .7)]),
    closewound=dict(head=[(70, None), (80, (6, 38, 0)), (130, (6, 38, 0)), (140, None)], ev=[(66, 'crackle', .4), (124, 'clack', .5)], air=[('leak', 66, 122, .5, 'spine_03', .15, 1.35, 0, 1, .3, 0)]),
    almostcalm=dict(chest=[(90, None), (110, (0, -14, 0)), (140, (0, -14, 0)), (152, None)], head=[(90, None), (110, (0, 10, 6)), (140, (0, 10, 6)), (150, (0, -6, -6)), (170, None)], ev=[(110, 'quiet', .4), (150, 'exhale', .6)]),
    turnback=dict(head=[(90, None), (112, (62, -4, 0)), (150, (62, -4, 0)), (172, None)], ev=[(94, 'servo', .4)]))
B.living(AIR, FIRE, .35)
