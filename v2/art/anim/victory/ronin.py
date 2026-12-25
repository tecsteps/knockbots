"""Ronin's ten victory moves: nothing is wasted, except by the thumb. See v2/docs/VICTORY.md. The left hand lives on the rail at his hip; every gesture stops dead.
Hat, blade, skirt, scarf and thumb come from robots/ronin/layer.py; BLADE and BRIM say what the blade and the hat do on purpose."""
import layers
own = layers.own('ronin/own.py')                            # his stance first
import base as B                                            # noqa: E402
from base import *                                          # noqa: E402,F403
import fit                                                  # noqa: E402
import numpy as np                                          # noqa: E402

TABLE = dict(sheathe=dict(mood='big', without='b'), hatfall=dict(mood='big', without='bcdh', more=dict(c=5)), candle=dict(mood='big', without='abcd'), lastbow=dict(mood='medium'), drawline=dict(mood='medium', without='cd'),
             rethink=dict(mood='medium', without='b'), impatient=dict(mood='medium', without='abcd', more=dict(t=6)), hatdown=dict(mood='small', without='bh'), turnaway=dict(mood='small', more=dict(p=4)), halfbreath=dict(mood='small', more=dict(c=6)))
CAMERA = dict(sheathe=[(0, 0, 4.8, 1.22, 1.0, 0), (22, 0, 5.4, 1.20, .95, -.10), (50, 0, 5.2, 1.22, .95, -.10), (66, 0, 4.0, 1.36, 1.2, 0), (92, 0, 4.0, 1.36, 1.2, 0), (108, 0, 4.7, 1.26, 1.05, 0)],
              hatfall=[(0, 0, 4.7, 1.30, 1.1, 0), (26, 0, 4.2, 1.36, 1.2, 0), (84, 0, 4.2, 1.36, 1.2, 0), (112, 0, 4.4, 1.36, 1.15, 0)], candle=[(0, 0, 4.8, 1.20, 1.0, 0), (30, 0, 4.6, 1.20, .95, .14), (100, 0, 4.6, 1.20, .95, .14)],
              lastbow=[(0, 0, 4.8, 1.24, 1.0, .10), (60, 0, 4.6, 1.14, 1.0, .14), (92, 0, 4.4, 1.20, 1.05, .10)], drawline=[(0, 0, 4.8, 1.20, .9, 0), (40, 0, 5.0, 1.10, .8, .10), (74, 0, 5.2, 1.10, .75, 0)],
              rethink=[(0, 0, 4.7, 1.32, 1.1, .20), (90, 0, 4.7, 1.32, 1.1, .20), (112, 0, 4.7, 1.30, 1.1, .05)], impatient=[(0, 0, 4.7, 1.24, 1.05, 0), (14, 0, 3.9, 1.20, 1.05, 0), (58, 0, 3.9, 1.20, 1.05, 0), (72, 0, 4.8, 1.16, .9, 0)],
              hatdown=[(0, 0, 4.7, 1.32, 1.1, 0), (26, 0, 4.0, 1.42, 1.2, 0)], turnaway=[(0, 0, 4.7, 1.28, 1.05, 0), (34, 0, 4.5, 1.30, 1.1, 0)], halfbreath=[(0, 0, 4.6, 1.30, 1.1, 0), (30, 0, 4.2, 1.34, 1.15, 0)])
CAMERA['turnaway'] += [(110, 52, 4.5, 1.3, 1.1, 0)]      # the last look: round to the side where the face is free
BLADE = dict(sheathe=[(0, 0), (20, 0), (22.5, 172), (92, 172), (98, 0)], candle=[(0, 0), (98, 0), (101, 172), (128, 172), (134, 0)], drawline=[(0, 0), (72, 0), (76, 172)])
BRIM = dict(sheathe=[(0, 0), (12, -5), (30, -2), (110, -2)], hatfall=[(0, 0)], candle=[(0, 0), (30, -8), (94, -8), (101, 6), (126, 0)], lastbow=[(0, 0), (62, 0), (68, 10), (90, 12)], drawline=[(0, 0), (20, -5), (60, -4)], rethink=[(0, 0)], impatient=[(0, 0), (14, -4), (44, -6)],
            hatdown=[(0, 0), (18, 10), (26, 10), (32, 0), (50, -4)], turnaway=[(0, 0), (40, -4), (56, 10)], halfbreath=[(0, 0), (12, 6), (34, -6), (48, -6), (54, 4), (70, 4), (78, 0)])
PATS = dict(sheathe=(70,), lastbow=(24, 34, 41, 47, 52, 80, 86, 91, 95, 98, 101), impatient=(66,), turnaway=(74, 84), hatfall=(96,), hatdown=(60, 74, 82), halfbreath=(96, 104, 109, 113), rethink=(40, 52))      # the thumb in the hold
BR = ('neck', -.02, 1.63, 0, -.5, .5, 0); CHEST = ('spine_03', .17, 1.446, 0, 1, .2, 0)
AIR = dict(halfbreath=[('leak', 30, 44, 0, 1.2, *BR), ('leak', 30, 44, 0, 1.2, *CHEST)], drawline=[('stamp', f, f + 1, 0, .28, 'toe_L', .06, 0, -.10, 0, 1, 0) for f in range(18, 40, 2)] + [('stamp', 62, 63, 0, .5, 'toe_R', .05, 0, .1, 0, 1, 0)], impatient=[('stamp', f, f + 1, 0, .2, 'toe_L', .05, 0, -.1, 0, 1, 0) for f in (72, 80, 87, 93, 98, 103)],
           candle=[('thread', 42, 101, 0, 1, 'hand_L', .02, .93, -.62, 0, 1, 0), ('stamp', 28, 29, 0, .5, 'shin_R', .05, .1, .1, 0, 1, 0)])
BONES = {}


def solved(name):
    """As in base, and then his own second pass: hand bolted to the rail, arms round his own body."""
    if name not in B._done:
        if name.endswith('_hold'):
            b = name[:-5]; c = B.hold_of(b, solved(b)[0])
            if b in PATS: own.pat(c, *PATS[b])
        else:
            c = MOVES[name]()
            for ch, v in own.RAILK.items(): c.ch[ch] = [(0, v, '')] + [q for q in c.ch[ch] if q[0] > 0]      # at home from the first frame, whatever the chest does
        c, s = CL.off_floor(c, S.solve(c)); s = s if c.loop else CL.falls.arms_clear(c, s, 0, c.n); B._done[name] = c, fit.refit(name, c, s)
    return B._done[name]


B.solved = solved


def extra(eye):
    return []


def post(glb):
    layers.ronin(glb, BLADE, BRIM); BONES['hatfall'] = hat_way(glb)


cs, UP, RAILK = own.cs, own.UP, own.RAILK
ARM = {k: UP[k] for k in ('hR', 'eR', 'tR', 'bR', 'gR', 'uR')}                              # the right arm at the seam
STAND = dict(hip=(.0, -.01, -.030), pel=(-62, 0, 0), chest=(-66, 0, 0), head=(-64, 5, 0))
IN = dict(L=(.12, .01, -42), R=(-.13, -.05, -92))


def slide(c, f=3, at=IN):
    """Two sliding steps, hips at one height: chest to the camera."""
    x, y, w = at['R']; c.step('R', f, f + 8, x=x, y=y, yaw=w, ref=0, lift=.03, land='flat', peel=16); x, y, w = at['L']; c.step('L', f + 9, f + 17, x=x, y=y, yaw=w, ref=0, lift=.03, land='flat', peel=14)
    c.k(f + 4, hip=(.03, -.01, -.14)); c.k(f + 12, hip=(-.05, -.01, -.10))


@move('sheathe', 126, hold=(.5, 120, [(30, 0, 0, 0), (44, 36, 4, 0), (76, 36, 4, 0), (90, 0, 0, 0)]))
def sheathe(c):
    """One flat draw at nobody, a held breath. Wipes the blade along the elbow, pushes it home. Click."""
    c.step('L', 1, 9, x=.36, y=-.02, yaw=-20, ref=0, lift=.03, land='flat', peel=14); c.k(10, hip=(-.02, -.02, -.30), pel=(-40, 14, 0), chest=(-22, 26, 4), head=(-60, 8, 0)); c.k(17, hip=(-.03, -.02, -.33), pel=(-38, 16, 0), chest=(-14, 30, 5), head=(-60, 10, 0))
    c.k(10, hR=cs(.26, -.17, -.32), eR=(.1, .9, -.4), tR=70, gR=.9, uR=(4, 4), bR=(0, 0)); c.k(17, hR=cs(.25, -.20, -.34), gR=1, tR=70); c.event(4, 'grip', .6)
    c.k(20.5, hR=cs(.50, -.14, -.06), eR=(.1, .9, -.4), chest=(-48, 24, 2)); c.k(22.5, 'hit', hR=cs(.44, .40, .14), eR=(-.4, .8, -.6), tR=60, uR=(4, 6)); c.k(26, hR=cs(.10, .80, .06), eR=(-.6, .5, -.8), uR=(-6, 8)); c.k(50, hR=cs(.08, .80, .05), uR=(-6, 8))
    c.step('R', 19, 24, x=-.44, y=-.10, yaw=-112, ref=0, lift=.03, land='flat', peel=18); c.k(23, 'hit', hip=(-.10, -.02, -.27), pel=(-74, 8, 0), chest=(-94, 10, -3), head=(-124, 2, 0)); c.k(50, hip=(-.10, -.02, -.275), pel=(-74, 8, 0), chest=(-94, 10, -3), head=(-124, 2, 0)); c.event(21, 'swish', 1).event(23, 'silence', 1)
    c.ring(23, 'chest', (2, 0, 0), 9, .2)
    # through the crook of the left arm, slowly
    W = dict(hip=(-.02, -.02, -.10), pel=(-60, 3, 0), chest=(-64, 6, 0)); c.hold('R', 52); c.step('R', 52, 61, x=-.15, y=-.06, yaw=-92, ref=0, lift=.03, land='flat', peel=16); c.hold('L', 60); c.step('L', 61, 68, x=.13, y=.0, yaw=-42, ref=0, lift=.03, land='flat', peel=14)
    c.k(62, **W, head=(-52, 20, 0), hR=cs(.44, .06, .06), eR=(-.1, 1, -.1), tR=60, uR=(6, 6)); c.k(56, **RAILK); c.k(66, hL=cs(.40, .16, .16), eL=(.2, 1, .1), tL=30, bL=(0, 0), gL=.35, uL=(10, 10)); c.k(70, hR=cs(.44, .06, .06)); c.event(70, 'wipe', .8); c.k(86, hR=cs(.38, .44, .06), head=(-76, 14, 0)); c.k(86, hL=cs(.40, .16, .16))
    c.k(91, hR=cs(.38, .44, .06)); c.k(98, 'hit', hR=cs(.40, .30, -.22), tR=30, uR=(4, -2)); c.event(98, 'sheathe', 1).event(101, 'tick', .6); c.k(100, **RAILK); c.k(104, hR=cs(.40, .30, -.22), chest=(-64, 4, 0), head=(-70, 12, 0)); c.k(116, **ARM); c.k(114, **STAND); c.k(126, **STAND, **ARM, **RAILK)


@move('hatfall', 138, hold=(.6, 120, [(24, 0, 0, 0), (36, 40, 0, 0), (66, 40, 0, 0), (80, 0, 0, 0)]))
def hatfall(c):
    """The hat has been cut loose. It slides off, he catches it at the hip without looking, looks at it, and puts it back on. Close."""
    slide(c); c.k(22, **STAND, **ARM); c.k(30, **STAND); c.event(28, 'creak', .5); c.k(33, hR=cs(.34, .30, -.40), eR=(-.4, 1, -.4)); c.k(40, 'hit', hR=cs(.46, .34, -.24), eR=(-.2, 1, -.5), tR=-60, gR=.25, uR=(4, 4), bR=(0, 0)); c.event(42, 'catch', 1); c.k(44, hR=cs(.46, .34, -.31), hip=(.0, -.01, -.05)); c.k(48, hR=cs(.46, .34, -.27), hip=STAND['hip'])
    c.k(54, head=(-64, 5, 0)); c.k(62, 'hit', head=(-92, 22, 0)); c.k(76, hR=cs(.46, .34, -.22), chest=(-68, 4, 0)); c.k(74, head=(-92, 22, 0)); c.k(82, head=(-88, -2, 0)); c.event(76, 'close', .6)
    c.k(90, hR=cs(.40, .36, .30), eR=(-.1, 1, -.2), tR=-20, uR=(4, 16), head=(-70, 6, 0), chest=(-66, -2, 0)); c.k(98, 'hit', hR=cs(.22, .33, .46), uR=(0, 20), head=(-64, 8, 0)); c.event(99, 'felt', .8); c.k(103, hR=cs(.22, .33, .43), head=(-64, 14, 0)); c.k(108, hR=cs(.22, .33, .43), head=(-64, 14, 0)); c.k(114, hR=cs(.36, .40, .20), eR=(-.3, 1, -.4)); c.k(124, **ARM); c.k(120, **STAND); c.k(138, **STAND, **ARM)


def hat_way(glb):
    """Where the hat is between leaving the head and coming back: slides forward off the skull, falls, lies on the open hand."""
    c, s = solved('hatfall'); C = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0.]]); I = S.RIG.i; H = s['X'][:, I['hand_R']] + s['G'][:, I['hand_R']][:, :, 1] * .09; H = H @ C.T; keep = {}; sm = lambda u: float(np.clip(u, 0, 1) ** 2 * (3 - 2 * np.clip(u, 0, 1)))

    def rx(a, ax): return S.rot(np.array(ax, float), a)

    def way(f, X, R):
        X = np.asarray(X, float)
        if f < 28 or f > 100: return X, R
        side = np.array([-.10, .035, .16]); lie = H[f] + side; tip = lambda a: rx(-a, (0, 0, 1)) @ R            # brim down in front: about the axis to his side
        if f <= 36: u = sm((f - 28) / 8.); return X + np.array((.03, -.01, .16)) * u, rx(26 * u, (1, 0, 0)) @ R
        if f <= 42:
            u = (f - 36) / 6.; a = X + np.array((.03, -.01, .16)); keep['a'] = keep.get('a', a); p = keep['a'] * (1 - u) + lie * u; p[1] = keep['a'][1] + (lie[1] - keep['a'][1]) * u * u; keep['R'] = keep.get('R', R); return p, rx(26 * (1 - u), (1, 0, 0)) @ R
        if f <= 86: return lie, R if f < 54 else keep.setdefault('hold', R)
        u = sm((f - 86) / 12.); return lie * (1 - u) + X * u + np.array((0, .10, 0)) * 4 * u * (1 - u), R
    return layers.loose(glb, 'hatfall', 'x_brace_hat', way)


@move('candle', 144, hold=(.5, 120, []))
def candle(c):
    """Kneels, holds up a fist, and his own steam rises from it in one straight thread. He waits. Then he cuts the thread in two."""
    c.step('L', 2, 11, x=.34, y=-.04, yaw=-50, ref=0, lift=.03, land='flat', peel=14); c.k(12, hip=(.0, -.01, -.16), pel=(-64, 4, 0), chest=(-70, 8, 0)); c.k(28, 'hit', hip=(-.06, .04, -.48), pel=(-70, 2, 0), chest=(-72, 4, 0), head=(-60, 14, 0)); c.hold('R', 11); c.fk('R', 27, -.42, .02, SOLE, -72, 62); c.event(28, 'kneel', .6); c.k(16, **RAILK)
    F = dict(hL=cs(.32, .46, .16), eL=(-.1, .7, -1), tL=20, bL=(0, 0), gL=.95, uL=(8, 4)); c.k(36, 'hit', **F); c.k(30, **ARM); c.k(36, hR=cs(.20, .34, -.40), eR=(-.5, 1, -.3), gR=.1, tR=40); c.event(38, 'breath', .7); B_ = dict(hip=(-.06, .04, -.485), pel=(-70, 2, 0), chest=(-72, 5, 0), head=(-52, 10, 0)); c.k(44, **B_); c.k(82, **B_, **F)
    c.k(90, hR=cs(.10, .52, .20), eR=(-.5, 1, .1), tR=20, gR=.02, uR=(0, 12), chest=(-88, 4, 0), pel=(-76, 2, 0), head=(-52, 8, 0)); c.k(98, hR=cs(.06, .54, .26)); c.k(101.5, 'hit', hR=cs(.52, -.02, .32), eR=(-.1, 1, .0), tR=70, chest=(-46, 8, 0), uR=(10, 14), head=(-56, 2, 0)); c.event(100, 'swish', .9).event(102, 'tick', .7)
    c.k(104, hR=cs(.50, -.10, .30)); c.k(127, hR=cs(.50, -.10, .30), chest=(-44, 8, 0)); c.k(104, **F); c.k(122, **F); c.k(134, **RAILK); c.k(138, hR=cs(.30, .30, -.38), eR=(-.4, 1, -.4), tR=30, gR=.3, uR=(2, 0)); E = dict(hip=(-.06, .04, -.48), pel=(-68, 2, 0), chest=(-68, 6, 0), head=(-64, 10, 0)); c.k(137, **E); c.k(144, **E)


@move('lastbow', 112, hold=(.4, 120, [(20, 0, 0, 0), (30, -34, -2, 0), (54, -34, -2, 0), (66, 0, 0, 0)]))
def lastbow(c):
    """Turns to the loser and bows, deep. Waits for the answer. None comes. The thumb begins."""
    c.step('R', 2, 10, x=-.06, y=-.10, yaw=-24, ref=0, lift=.03, land='flat', peel=16); c.step('L', 10, 18, x=.07, y=.075, yaw=-10, ref=0, lift=.03, land='flat', peel=14); F = dict(pel=(-20, 0, 0), chest=(-18, 0, 0), head=(-14, 2, 0), hip=(.0, -.01, -.026)); c.k(19, **F, **ARM); c.k(24, **F)
    D = dict(hip=(-.14, -.01, -.06), pel=(-20, 30, 0), chest=(-18, 56, 0)); c.k(38, 'hit', **D, head=(-14, 56, 0), hR=cs(.16, .25, -.52)); c.event(30, 'bow', .8).event(38, 'silence', .8); c.k(62, **D, head=(-14, 56, 0), hR=cs(.16, .25, -.52)); c.k(68, 'hit', head=(-14, 22, 0)); c.k(86, **D, head=(-14, 22, 0)); own.pat(c, 72, 80, 86, 91, 95, 98)
    P = dict(hip=(-.10, -.01, -.05), pel=(-22, 20, 0), chest=(-24, 38, 0)); c.k(98, 'hit', **P, head=(-60, 12, 0), hR=cs(.10, .30, -.53)); c.k(112, **P, head=(-60, 12, 0), hR=cs(.10, .30, -.53))


@move('drawline', 104, hold=(.4, 120, []))
def drawline(c):
    """Draws a line on the floor with the toe, steps back behind it and sinks into his stance, blade out. Again. Slower."""
    c.k(8, hip=(-.10, .0, -.10), pel=(-50, 2, 0), chest=(-56, 4, 0)); c.hold('R', 4); c.step('R', 4, 12, x=-.16, y=-.04, yaw=-96, ref=0, lift=.03, land='flat', peel=14); c.fk('L', 14, -.14, -.34, SOLE, -60, 24); c.k(14, **ARM, hip=(-.14, .03, -.12)); c.k(17, head=(-50, 26, 0)); c.fk('L', 18, -.14, -.36, SOLE - .004, -60, 26)
    c.fk('L', 40, .56, -.36, SOLE - .004, -30, 26); c.k(40, hip=(-.05, .02, -.17), pel=(-40, 6, -3), chest=(-46, 12, 4), head=(-26, 28, 0)); c.event(18, 'scrape', 1); c.fk('L', 45, .54, -.24, SOLE + .10, -30, 10); c.k(48, head=(-26, 24, 0))
    c.fk('L', 54, .28, .0, SOLE, -26, 0); c.hold('L', 57); c.hold('R', 54); c.step('R', 54, 64, x=-.52, y=-.06, yaw=-100, ref=0, lift=.04, land='flat', peel=20); c.k(56, hip=(.04, .0, -.14)); c.k(66, 'hit', hip=(-.10, -.01, -.34), pel=(-54, 6, 0), chest=(-60, 10, 0), head=(-18, 8, 0)); c.event(66, 'settle', .8)
    c.k(62, hR=cs(.24, .20, -.30), eR=(-.4, 1, -.4), gR=.9, tR=60); c.k(72, hR=cs(.40, .10, -.06), eR=(-.1, 1, -.2)); c.k(77, 'hit', hR=cs(.12, .74, -.20), eR=(-.5, .7, .2), tR=60, uR=(-4, 2), chest=(-74, 8, 0)); c.event(75, 'swish', .7); E = dict(hip=(-.10, -.01, -.35), pel=(-56, 6, 0), chest=(-74, 9, 0), head=(-16, 9, 0)); c.k(88, **E); c.k(104, **E)


@move('rethink', 122, hold=(.5, 120, [(24, 0, 0, 0), (36, -40, 14, 0), (66, -40, 14, 0), (80, 0, 0, 0)]))
def rethink(c):
    """Repeats the last blow in slow motion, stops halfway, corrects the wrist by two degrees, and does it again. Nods. Early."""
    c.step('L', 2, 9, x=.30, y=.03, yaw=-14, ref=0, lift=.03, land='flat', peel=12); R0 = dict(hR=cs(.20, .30, -.10), eR=(-.6, .6, -.7), tR=20, gR=.97, bR=(0, 0), uR=(-6, 2)); G = dict(hip=(-.06, -.01, -.16), pel=(-62, 4, 0), chest=(-74, 5, 0), head=(-14, 6, 0)); c.k(14, **G, **R0); c.k(20, **G, **R0); c.event(20, 'gears', .8)
    H1 = dict(hR=cs(.42, .12, .10), eR=(-.3, .8, -.6), tR=48, uR=(4, 4)); c.k(42, 'hit', **H1, hip=(.0, -.01, -.16), pel=(-44, 4, 0), chest=(-42, 5, 0)); c.event(42, 'stop', .6); c.k(48, **H1, chest=(-42, 5, 0), head=(-24, 16, 0)); c.k(53, 'hit', hR=cs(.42, .12, .10), tR=72, bR=(-10, 0)); c.event(53, 'tick', 1); c.k(60, **{**H1, 'tR': 72}, chest=(-42, 5, 0), head=(-24, 16, 0))
    c.k(70, **G, **{**R0, 'tR': 30, 'bR': (0, 0)}); c.k(74, **G, **{**R0, 'tR': 30}); c.k(79, 'hit', hR=cs(.60, .0, .12), eR=(-.2, .8, -.7), tR=78, uR=(14, 6), hip=(.10, -.01, -.18), pel=(-24, 5, 0), chest=(-8, 6, 0), head=(-10, 5, 0)); c.event(77, 'whoosh', .9).event(79, 'right', .8); c.hold('R', 74); c.hold('R', 79, heel=30); c.hold('R', 94, heel=30); c.hold('R', 102, heel=0)
    c.k(92, hR=cs(.60, .0, .12), hip=(.10, -.01, -.18), pel=(-24, 5, 0), chest=(-8, 6, 0), head=(-10, 5, 0)); c.k(98, head=(-10, 20, 0)); E = dict(hip=(.0, -.01, -.10), pel=(-50, 2, 0), chest=(-54, 3, 0)); c.k(106, **ARM, **E, head=(-30, 5, 0)); c.k(112, **E, head=(-54, 18, 0)); c.k(122, **E, **ARM, head=(-54, 7, 0))


@move('impatient', 118, hold=(.4, 120, [(20, 0, 0, 0), (28, 0, -14, 0), (50, 0, -14, 0), (58, 0, 0, 0)]))
def impatient(c):
    """Stands perfectly still. The thumb pats. He holds the thumb down with the other hand. Now the foot begins."""
    slide(c, 0); c.k(18, **STAND, **ARM); own.pat(c, 24, 32, 38, 43, 47); c.k(46, **STAND); c.k(50, 'hit', head=(-46, 28, 0)); c.event(50, 'notices', .5); c.k(54, **ARM); K = dict(hR=cs(.36, -.14, -.36), eR=(.0, 1, -.2), tR=50, bR=(-10, 0), gR=.45, uR=(14, -2)); c.k(61, 'hit', **K); c.event(61, 'hand', .9); c.k(64, chest=(-62, 6, 0), head=(-46, 26, 0)); c.k(68, head=(-64, 5, 0))
    x, y, w = IN['L']; c.hold('L', 66)
    for f in (72, 80, 87, 93, 98, 103): c.fk('L', f - 3.5, x, y - .02, SOLE + .055, w, -24); c.fk('L', f, x, y - .02, SOLE, w, 0, m='hit'); c.event(f, 'tap', .7)
    c.k(66, hip=(-.05, -.01, -.035)); c.k(104, hip=(-.05, -.01, -.035), **K, chest=(-62, 6, 0), head=(-64, 5, 0)); E = dict(hip=(-.03, -.01, -.035), pel=(-62, 2, 0), chest=(-62, 8, 0), head=(-44, 32, 0)); c.k(110, 'hit', **E); c.k(118, **E, **K)


@move('hatdown', 78, hold=(.5, 120, []))
def hatdown(c):
    """One finger along the brim, from the middle to the edge, until it is exactly level. Done."""
    slide(c, 0); c.k(12, **STAND); c.k(18, **{**STAND, 'chest': (-68, -2, 0), 'head': (-66, -2, 0)}); c.k(14, hR=cs(.40, .20, -.05), eR=(-.1, 1, -.4)); c.k(25, 'hit', hR=cs(.36, .00, .27), eR=(.0, 1, -.4), tR=40, bR=(12, 0), gR=.30, uR=(8, 16)); c.k(29, hR=cs(.36, .00, .27)); c.event(27, 'felt', .6); c.k(32, head=(-66, 6, 0))
    c.k(43, hR=cs(.20, .40, .29), eR=(-.3, 1, -.3), tR=20, uR=(2, 18)); c.k(47, 'hit', hR=cs(.20, .50, .30), gR=.10, bR=(0, 0)); c.event(46, 'tick', .5); c.k(54, hR=cs(.20, .50, .29)); c.k(64, **ARM); E = {**STAND, 'head': (-66, 10, 0)}; c.k(58, **E); c.k(78, **E, **ARM)


@move('turnaway', 84, hold=(.5, 120, [(30, 0, 0, 0), (42, 30, 0, 0), (78, 30, 0, 0), (92, 0, 0, 0)]))
def turnaway(c):
    """Turns his back in one move from the hips. Only the scarf still moves. Over the shoulder the brim lifts one finger."""
    c.k(6, hip=(.0, -.01, -.14), pel=(-52, 2, 0), chest=(-60, 3, 0), head=(-20, 6, 0)); c.k(10, **ARM); c.step('R', 5, 15, x=.10, y=-.12, yaw=40, ref=0, lift=.04, land='flat', peel=20); c.k(16, 'hit', hip=(.0, .0, -.07), pel=(40, 1, 0), chest=(62, 2, 0), head=(62, 5, 0)); c.event(14, 'cloth', 1); c.hold('L', 14, yaw=20); c.step('L', 16, 24, x=-.10, y=.02, yaw=96, ref=0, lift=.03, land='flat', peel=14)
    A = dict(hip=(.0, .0, -.030), pel=(76, 0, 0), chest=(82, 0, 0)); c.k(25, 'hit', **A, head=(82, 5, 0)); c.event(25, 'tick', .5); c.k(46, **A, head=(82, 5, 0)); c.k(56, 'hit', **{**A, 'chest': (66, 0, 0)}, head=(6, 2, 0)); c.k(84, **{**A, 'chest': (66, 0, 0)}, head=(6, 2, 0), **ARM)


@move('halfbreath', 98, hold=(1.0, 60, []))
def halfbreath(c):
    """He has held his breath since the bell. It goes out of him and the whole armour sinks. Did anybody see that?"""
    slide(c, 0); T_ = dict(hip=(.0, -.01, -.012), pel=(-62, -2, 0), chest=(-66, -9, 0), head=(-64, -2, 0)); c.k(20, 'hit', **T_, hR=cs(.05, .36, -.50), uR=(0, 8), eR=(-.6, .9, -.2), tR=0, gR=.7); c.k(29, **T_, uR=(0, 8), hR=cs(.05, .36, -.50)); c.event(30, 'breath', 1).event(34, 'strips', .8)
    D = dict(hip=(-.02, -.01, -.12), pel=(-62, 8, 0), chest=(-66, 24, 0)); c.k(42, 'hit', **D, head=(-64, 26, 0), hR=cs(.18, .30, -.50), uR=(6, -10), eR=(-.5, 1, -.2), gR=.25); c.k(52, **D, head=(-64, 26, 0)); c.k(57, 'hit', head=(-6, 8, 0)); c.k(65, head=(-6, 8, 0)); c.k(70, 'hit', head=(-124, 8, 0)); c.k(77, head=(-124, 8, 0)); c.event(57, 'look', .4).event(70, 'look', .4)
    c.k(72, **{**D, 'chest': (-66, 18, 0)}); c.k(80, 'hit', **STAND, **ARM); c.event(80, 'tick', .5); c.k(98, **STAND, **ARM)
