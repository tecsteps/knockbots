"""Anubis's ten victory moves: it has been weighed. One thing moves at a time, slowly, to its place, and stays there a little too long. See v2/docs/VICTORY.md.
The trunk is a pillar, the right palm does what matters, the left hand stays low. Ears, collar and cloth come from robots/anubis/layer.py; EARS and LEAVES say what they do on purpose."""
import layers
own = layers.own('anubis/own.py')                           # his stance first
import base as B                                            # noqa: E402
from base import *                                          # noqa: E402,F403
import fit                                                  # noqa: E402

TABLE = dict(weighing=dict(mood='big'), lights=dict(mood='big', without='b', more=dict(p=5)), collar=dict(mood='big', without='h'), handfuls=dict(mood='medium', without='ab'), summon=dict(mood='medium', without='b', more=dict(w=5)),
             silence=dict(mood='medium', without='bh', more=dict(t=5)), statue=dict(mood='medium', without='cd'), earturn=dict(mood='small', without='h'), straighten=dict(mood='small', more=dict(c=6)), sinkhand=dict(mood='small'))
CAMERA = dict(weighing=[(0, 0, 4.9, 1.30, 1.05, 0), (28, 0, 4.5, 1.30, 1.10, .15), (124, 0, 4.2, 1.26, 1.05, .15)], lights=[(0, 0, 4.9, 1.30, 1.05, 0), (34, 0, 5.2, 1.36, 1.05, 0), (110, 0, 5.2, 1.36, 1.05, 0)],
              collar=[(0, 0, 4.8, 1.34, 1.1, 0), (34, 0, 4.2, 1.46, 1.2, 0), (98, 0, 3.7, 1.56, 1.3, 0)], handfuls=[(0, 0, 4.8, 1.30, 1.05, 0), (30, 0, 4.0, 1.24, 1.1, 0), (90, 0, 3.8, 1.28, 1.15, 0)],
              summon=[(0, 0, 4.8, 1.30, 1.05, 0), (24, 0, 4.4, 1.32, 1.1, 0), (80, 0, 4.0, 1.30, 1.1, 0)], silence=[(0, 0, 4.8, 1.34, 1.1, 0), (30, 0, 3.8, 1.52, 1.25, 0), (100, 0, 3.8, 1.52, 1.25, 0)],
              statue=[(0, 0, 4.9, 1.28, 1.0, 0), (44, 0, 4.9, 1.28, 1.0, 0)], earturn=[(0, 0, 4.7, 1.36, 1.1, 0), (24, 0, 3.9, 1.50, 1.25, 0)], straighten=[(0, 0, 4.7, 1.30, 1.05, 0), (40, 0, 4.2, 1.42, 1.15, 0)],
              sinkhand=[(0, 0, 4.7, 1.32, 1.05, 0), (30, 0, 4.4, 1.32, 1.05, 0)])
# move -> [(frame, left ear, right ear)] degrees outwards; move -> [(frame, degrees)] how far the collar stands open. The hold: EARS[m + '_hold'], the collar keeps its last value.
EARS = dict(weighing=[(0, 0, 0), (142, 0, 0)], weighing_hold=[(0, 0, 0), (52, 0, 0), (56, 0, 30), (74, 0, 30), (82, 0, 0), (120, 0, 0)], lights=[(0, 0, 0), (138, 0, 0)], collar=[(0, 0, 0), (100, 0, 0), (108, 8, 8), (126, 8, 8)],
            collar_hold=[(0, 8, 8), (30, 8, 8), (34, 34, 8), (48, 34, 8), (54, 8, 8), (120, 8, 8)], handfuls=[(0, 0, 0), (104, 0, 0), (108, 0, 18), (118, 0, 18), (124, 0, 0), (132, 0, 0)], summon=[(0, 0, 0), (114, 0, 0)],
            silence=[(0, 0, 0), (76, 0, 0), (80, 40, 0), (104, 40, 0), (110, 0, 0), (132, 0, 0)], silence_hold=[(0, 0, 0), (40, 0, 0), (44, 0, 36), (70, 0, 36), (76, 0, 0), (120, 0, 0)], statue=[(0, 0, 0), (108, 0, 0)],
            earturn=[(0, 0, 0), (24, 0, 0), (28, 44, 0), (48, 44, 0), (52, 0, 0), (72, 0, 0)], earturn_hold=[(0, 0, 0), (70, 0, 0), (74, 0, 24), (90, 0, 24), (94, 0, 0), (120, 0, 0)],
            straighten=[(0, 0, 0), (6, -10, -14), (30, -10, -14), (42, 0, 0), (90, 0, 0)], sinkhand=[(0, 0, 0), (84, 0, 0)])
LEAVES = dict(collar=[(0, 0), (36, 0), (66, 46), (126, 46)], lights=[(0, 0), (26, 0), (38, 16), (92, 16), (106, 0), (138, 0)], straighten=[(0, 0), (4, 3), (8, -2), (12, 4), (16, -2), (20, 3), (24, 0), (36, 10), (48, 0), (90, 0)],
              sinkhand=[(0, 0), (30, 12), (52, 12), (70, 0), (84, 0)])
SAND = ('hand_R', 0, 1.0, 0); EAR = ('head', 0, 1.92, -.07)
SAND = ('hand_R', 0, .9565, .4927, 0, -1, 0)
# never with `again`: that repeats through the hold too
AIR = dict(handfuls=[('sand', 34, 92, 0, 1, *SAND)], summon=[('stamp', f, f + 1, 0, .4, q, .4, 0, z, -1, .4, 0) for f in range(26, 66, 8) for q, z in (('toe_L', -.2), ('toe_R', .3))], statue=[('sand', 62, 104, 0, .7, 'x_ear_L', .0042, 1.9794, -.0682, 0, -1, 0)],
           sinkhand=[('stamp', 40, 41, 0, .8, 'toe_L', .1, 0, 0, 0, 1, 0), ('stamp', 40, 41, 0, .8, 'toe_R', .1, 0, 0, 0, 1, 0)], straighten=[('puff', f, f + 3, 0, .3, 'spine_03', .16, 1.44, 0, 1, -.4, 0) for f in (5, 13)])
BONES = {}


def solved(name):
    """As in base, and then his own second pass: the arms find a way round his own chest, head, belt and thighs."""
    if name not in B._done:
        c = B.hold_of(name[:-5], solved(name[:-5])[0]) if name.endswith('_hold') else MOVES[name]()
        c, s = CL.off_floor(c, S.solve(c)); s = s if c.loop else CL.falls.arms_clear(c, s, 0, c.n); B._done[name] = c, fit.refit(name, c, s)
    return B._done[name]


B.solved = solved


def extra(eye):
    return []


def post(glb):
    layers.anubis(glb, EARS, LEAVES)


cs, UP, LOWL, LOWR, OFFER, OVER = own.cs, own.UP, own.DOWN, own.DOWNR, own.OFFER, own.OVER
FACE = dict(hip=(-.02, -.01, -.018), pel=(-52, -1, 0), chest=(-54, -3, 0), head=(-58, 2, 0))           # the pillar, turned to the camera
SIDE = dict(hip=(-.02, -.01, -.018), pel=(-34, -1, 0), chest=(-30, -3, 0))                             # half way: he and the loser are both in the picture
OUT = {k: own.WIN_A[k] for k in ('hR', 'eR', 'tR', 'bR', 'gR', 'uR')}


def rise(c, f=4, face=FACE, R=(-.11, -.10, -76), L=(.12, .08, -34)):
    """Two short steps, one after the other, and he stands at his full height."""
    c.step('R', f, f + 10, x=R[0], y=R[1], yaw=R[2], ref=0, lift=.03, land='flat', peel=16); c.step('L', f + 11, f + 21, x=L[0], y=L[1], yaw=L[2], ref=0, lift=.03, land='flat', peel=14)
    c.k(f + 8, hip=(-.04, -.012, -.050)); c.k(f + 22, **{k: v for k, v in face.items() if k != 'head'})


@move('weighing', 142, hold=(.4, 120, []))
def weighing(c):
    """Holds out the palm to the loser and lets it sink, very slowly, all the way down, as if the weight of him lay on it. Heavy enough."""
    rise(c, 4, SIDE, (-.13, -.10, -44), (.10, .09, -10)); c.k(12, head=(-10, 6, 0)); c.k(26, **LOWL, head=(-8, 2, 0)); c.k(28, **OFFER); c.event(28, 'relay', .5); c.k(42, **OFFER, head=(-8, 2, 0)); c.k(54, head=(-11, 13, 0)); c.event(44, 'creak', .7)
    c.k(86, hR=cs(.455, .205, -.215), tR=(118,), bR=(-8, 0), uR=(4, 0), chest=(-29, -3, 0)); c.k(104, hR=cs(.430, .210, -.340)); c.k(124, **OUT); c.k(122, head=(-13, 21, 0)); c.event(124, 'ringing', .8)
    c.k(134, head=(-14, 20, 0)); c.k(142, **SIDE, **OUT, **LOWL, head=(-14, 20, 0))


@move('lights', 138, hold=(.4, 120, []))
def lights(c):
    """Raises one palm: wait. He alone stays lit. He lets everybody wait, and lowers it: now."""
    rise(c); c.k(18, head=(-20, 5, 0)); c.k(30, head=FACE['head']); c.k(24, **LOWL, **LOWR)
    P = dict(hR=cs(.330, .345, .300), eR=(-.1, 1, -.5), tR=(0,), bR=(-46, 0), gR=(.02,), uR=(8, 12)); c.k(40, **P); c.event(28, 'relay', .5).event(40, 'silence', 1); c.k(92, **P); c.k(40, head=(-58, -5, 0)); c.k(92, head=(-58, -5, 0), chest=(-54, -4, 0))
    c.k(106, hR=cs(.330, .260, .020), eR=(-.2, 1, -.5), bR=(-20, 0), uR=(3, 4)); c.k(116, **LOWR); c.event(104, 'relay', .4).event(116, 'boom', .7); c.k(112, head=(-58, 7, 0)); c.k(124, head=FACE['head']); c.k(138, **FACE, **LOWL, **LOWR)


@move('collar', 126, hold=(.4, 120, []))
def collar(c):
    """Turns the face away, spreads the golden collar plate by plate, turns the face back into the frame of it and holds."""
    rise(c); c.k(24, **LOWL, **LOWR); c.k(16, head=(-20, 5, 0)); c.k(34, head=(34, 10, 0)); c.k(72, head=(36, 9, 0))
    for i in range(6): c.event(38 + 5 * i, 'feather_tick', .4 + .08 * i)
    c.event(68, 'ringing', .6); c.k(96, head=(-58, -1, 0)); c.event(98, 'silence', .7); c.k(74, chest=(-54, -5, 0)); c.k(126, **{**FACE, 'chest': (-54, -5, 0), 'head': (-58, -1, 0)}, **LOWL, **LOWR)


@move('handfuls', 132, hold=(.4, 120, []))
def handfuls(c):
    """Lets sand run from one hand into the other until both weigh the same. One grain is left over. He looks at it. Lets it fall."""
    rise(c); c.k(16, head=(-30, 6, 0)); c.k(32, hR=OVER['R'], tR=(116,), gR=(.16,), bR=(-12, 0), eR=(-.3, 1, -.55)); c.k(28, hL=OVER['L'], tL=(112,), gL=(.20,), bL=(4, 0), eL=(-.35, .9, -.7)); c.k(36, head=(-55, 13, 0))
    c.k(42, tR=(52,), bR=(-4, 0), hR=cs(.375, .150, -.105)); c.k(78, tR=(34,), bR=(-2, 0), hR=cs(.375, .155, -.070)); c.event(36, 'scrape', .3); c.k(44, hL=cs(.355, .085, -.330), tL=(113,)); c.k(82, hL=cs(.360, .090, -.392), tL=(113,), gL=(.24,))
    c.k(78, head=(-55, 14, 0)); LV = dict(tL=(116,), bL=(4, 0)); c.k(94, hR=cs(.385, .215, -.255), tR=(114,), bR=(-4, 0), gR=(.10,), eR=(-.45, .9, -.75)); c.k(94, hL=cs(.375, .215, -.257), **LV); c.event(94, 'relay', .5); c.k(96, head=(-58, 3, 0))
    c.k(106, head=(-70, 15, 0), hR=cs(.385, .215, -.250)); c.k(114, head=(-70, 15, 0)); c.k(112, tR=(114,), hR=cs(.385, .215, -.250)); c.k(118, tR=(70,)); c.event(120, 'ting', .3); c.k(126, tR=(114,), hR=cs(.385, .215, -.255)); c.k(126, head=(-58, 3, 0))
    c.k(132, **{**FACE, 'head': (-58, 3, 0)}, hL=cs(.375, .215, -.257), hR=cs(.385, .215, -.255), tR=(114,), gL=(.24,), **LV)


@move('summon', 114, hold=(.4, 120, []))
def summon(c):
    """Calls the dust of the fight into his fist from all sides, closes it, opens it: a small black ball. He does not look at it. Drops it."""
    rise(c); c.k(16, head=(-26, 5, 0)); c.k(28, **LOWL, head=(-58, 0, 0)); P = dict(hR=cs(.455, .240, .010), eR=(-.2, .9, -.8), tR=(120,), bR=(-16, 0), uR=(8, 4)); c.k(26, **P, gR=(.02,)); c.event(26, 'inhale', .8); c.k(62, **P, gR=(.02,)); c.k(70, **P, gR=(1,)); c.event(69, 'clack', .8)
    c.k(82, **P, gR=(1,)); c.k(88, **P, gR=(.10,)); c.event(88, 'silence', .4); c.k(94, tR=(118,), hR=P['hR'], gR=(.10,)); c.k(100, tR=(20,), hR=cs(.450, .245, -.005), bR=(0, 0)); c.event(103, 'thud', .7); c.k(104, tR=(20,), hR=cs(.450, .245, -.005))
    c.k(114, **{**FACE, 'head': (-58, 0, 0)}, **LOWL, hR=cs(.400, .250, -.300), eR=(-.4, .9, -.6), tR=(20,), bR=(0, 0), gR=(.14,), uR=(0, 0))


@move('silence', 132, hold=(.3, 120, [(24, 0, 0, 0), (50, 16, 0, 0), (74, 16, 0, 0), (100, 0, 0, 0)]))
def silence(c):
    """One finger to the muzzle. Everybody waits. He waits longer. One ear turns: is anybody still talking?"""
    rise(c); c.k(16, head=(-24, 5, 0)); c.k(28, **LOWL, head=(-54, 5, 0)); P = dict(hR=cs(.405, -.035, .165), eR=(.1, 1, -.6), tR=(20,), bR=(-8, 0), gR=(.55,), uR=(8, 8)); c.k(20, **LOWR); c.k(40, **P); c.event(40, 'silence', 1); c.k(116, **P)
    c.k(48, head=(-38, 5, 0)); c.k(74, head=(-78, 5, 0)); c.k(88, head=(-78, 5, 0)); c.k(80, chest=(-54, -3, 0)); c.event(80, 'tick', .4); c.k(106, head=(-58, 5, 0)); c.event(110, 'tick', .3); c.k(132, **{**FACE, 'head': (-58, 5, 0)}, **LOWL, **P)


@move('statue', 108, hold=(0, 120, []))
def statue(c):
    """Steps back into profile, one foot forward, palm flat, and becomes a relief. Sand runs out of one ear. He does not notice."""
    c.step('R', 4, 15, x=-.24, y=-.09, yaw=-6, ref=0, lift=.03, land='flat', peel=18); c.step('L', 17, 28, x=.22, y=.08, yaw=0, ref=0, lift=.03, land='flat', peel=18); c.k(14, hip=(-.06, -.01, -.050)); c.k(30, hip=(-.01, -.01, -.040), pel=(-14, 0, 0)); c.k(40, chest=(-58, 0, 0)); c.k(44, head=(-2, 1, 0))
    A = dict(hR=cs(.110, .300, -.520), eR=(-.7, .9, -.2), tR=(0,), bR=(0, 0), gR=(.98,), uR=(-2, -2)); F = dict(hL=cs(.300, .400, -.150), eL=(-.4, 1, -.5), tL=(110,), bL=(-6, 0), gL=(.04,), uL=(4, 4)); c.k(40, **A); c.k(50, **F); c.event(28, 'clack', .5).event(40, 'clack', .6).event(52, 'stop', .9)
    c.event(64, 'scrape', .3); E = dict(hip=(-.01, -.01, -.040), pel=(-14, 0, 0), chest=(-58, 0, 0), head=(-2, 1, 0)); c.k(54, **E); c.k(108, **E, **A, **F)


@move('earturn', 72, hold=(.3, 120, []))
def earturn(c):
    """Does nothing. One ear turns to the loser. Then back. Sentence confirmed."""
    rise(c, 2); c.k(14, head=(-26, 5, 0)); c.k(22, head=FACE['head']); c.k(24, **LOWL, **LOWR); c.event(26, 'tick', .5).event(51, 'tick', .4); c.k(72, **FACE, **LOWL, **LOWR)


@move('straighten', 90, hold=(.5, 60, []))
def straighten(c):
    """Trembles in the gold, stands up straighter than before, closes the hand over the wound and looks past you."""
    c.k(2, hip=add(own.STANCE['hip'], (.0, 0, -.03)))
    for i, f in enumerate(range(3, 24, 3)): c.k(f, chest=(-42 + (-1) ** i * 1.6, 6, (-1) ** i * 1.2), head=(-14 + (-1) ** i * 2, 12, 0))
    c.event(4, 'rattle', .6).event(14, 'rattle', .4); rise(c, 24); c.k(34, chest=(-46, 4, 0), head=(-30, 9, 0)); c.k(50, chest=(-52, -6, 0), head=(-46, -4, 0)); c.event(48, 'ringing', .6).event(56, 'silence', .5); W = dict(hR=cs(.235, -.050, -.185), eR=(-.1, 1, -.4), tR=(70,), bR=(0, 0), gR=(.35,), uR=(4, 0))
    c.k(46, **LOWL); c.k(60, **W); c.k(90, **{**FACE, 'chest': (-52, -6, 0), 'head': (-36, -4, 0)}, **LOWL, **W)


@move('sinkhand', 84, hold=(.4, 120, []))
def sinkhand(c):
    """Turns the open palm downwards. That is all. The dust round him lies down flat."""
    rise(c, 2, SIDE, (-.13, -.10, -52), (.11, .085, -16)); c.k(14, head=(-14, 5, 0)); c.k(24, **LOWL, head=(-34, 4, 0)); c.k(26, **OFFER); c.k(36, tR=(-20,), bR=(10, 0), hR=cs(.465, .210, -.020), eR=(-.3, 1, -.4), gR=(.02,)); c.event(34, 'relay', .4)
    D = dict(hR=cs(.420, .240, -.330), eR=(-.4, 1, -.3), tR=(-20,), bR=(24, 0), gR=(.02,), uR=(0, 0)); c.k(54, **D); c.event(40, 'boom', .6); c.k(56, head=(-34, 15, 0)); c.k(70, head=(-34, 6, 0)); c.k(84, **SIDE, head=(-34, 6, 0), **LOWL, **D)


# The end pose goes on (base.BEATS): he looks at the one who lost, and something small happens a second time.
B.BEATS.update(
    weighing=dict(head=[(70, None), (88, (-50, -8, 0)), (150, (-50, -8, 0)), (168, None)], ev=[(68, 'servo', .3)]), lights=dict(head=[(60, None), (78, (46, 8, 0)), (130, (46, 8, 0)), (148, None)], ev=[(60, 'servo', .3)]), collar=dict(head=[(40, None), (56, (40, 8, 0)), (90, (40, 8, 0)), (106, None)], ev=[(118, 'clack', .4), (160, 'clack', .5)]),
    handfuls=dict(head=[(40, None), (54, (12, 14, 0)), (120, (12, 14, 0)), (134, None)], gR=[(50, None), (62, .5), (84, .5), (96, None)], ev=[(62, 'hiss', .3)], air=[('sand', 62, 90, .8, *SAND)]),
    summon=dict(head=[(30, None), (46, (44, 10, 0)), (120, (44, 10, 0)), (136, None)], gR=[(60, None), (68, .7), (78, .1), (88, .7), (98, .1), (108, .7), (120, None)], ev=[(68, 'servo', .3), (88, 'servo', .3), (108, 'servo', .3)]),
    silence=dict(head=[(40, None), (60, (16, 0, 0)), (90, (16, 0, 0)), (110, None), (150, (0, 0, 0)), (166, (34, 6, 0)), (196, (34, 6, 0)), (214, None)], ev=[(44, 'silence', .4)]), statue=dict(n=240, ev=[(150, 'hiss', .2)], air=[('sand', 150, 176, .6, 'x_ear_L', .0042, 1.9794, -.0682, 0, -1, 0)]),
    earturn=dict(head=[(80, None), (98, (46, 6, 0)), (140, (46, 6, 0)), (158, None)]), straighten=dict(head=[(110, None), (126, (40, 8, 0)), (160, (40, 8, 0)), (176, None)], hR=[(40, None), (52, (0, .05, .07)), (62, (0, -.02, .05)), (74, None)], ev=[(60, 'clack', .4)]),
    sinkhand=dict(head=[(70, None), (86, (-24, -6, 0)), (130, (-24, -6, 0)), (146, None)], hR=[(60, None), (100, (0, 0, -.10)), (150, (0, 0, -.10)), (190, None)]))
_ = lambda *k: [(0, 0, 0), *[(a + d, *e) for a, b, l, r in k for d, e in ((0, (0, 0)), (4, (l, r)), (b - a, (l, r)), (b - a + 6, (0, 0)))], (240, 0, 0)]
EARS.update({m + '_hold': k for m, k in dict(weighing=_((50, 70, 0, 30), (180, 200, 34, 0)), lights=_((44, 66, 36, 0), (170, 194, 0, 28)), handfuls=_((100, 124, 0, 24)), summon=_((20, 44, 38, 0), (150, 170, 0, 26)), silence=_((26, 70, 0, 36), (134, 170, 36, 36)),
    statue=_((90, 124, 30, 0)), earturn=_((50, 72, 0, 34), (74, 110, 44, 10), (190, 210, 0, 24)), straighten=_((90, 116, 30, 0)), sinkhand=_((54, 80, 0, 30), (176, 200, 28, 0))).items()})
LEAVES['collar_hold'] = [(0, 46), (112, 46), (124, 14), (150, 14), (166, 50), (178, 46), (240, 46)]
B.living(AIR)
