"""ONYX's blows. It never learned to box: the trunk stays hung forward from the hips, the arm is thrown long and almost
straight, the fingers are spread on the way and hook shut on what they meet, and then it tears. Contact frames, points and
lengths are the shared ones (clips.py, sigs.py); every path here is its own. own.py loads this file."""
import math
import clips as K
PATCH = K.PATCH                                                                   # own.py puts its patch() there
import sigs
import solver as S
from solver import STANCE, FEET, HEELUP, SOLE, Clip

cs = lambda a, b, c: (a, b, c, 1)
sm = lambda x: float(S.smooth(x))
contact, ease = K.contact, K.ease


def other(c, q, *keys):
    """The arm that does not strike: never a guard. It is thrown back low, claws open, and swings to its knee again."""
    for f, v in keys:
        c.k(f, **{'h' + q: v})
    c.k(1, **{'e' + q: (-.6, 1, -.1)}); c.k(12, **{'e' + q: (-.6, 1, -.1)})
    c.k(2, **{'g' + q: .10}); c.k(9, **{'g' + q: .16})


def tear(c, side, f, g0=.02, end=None):
    """Fingers: spread flat before the contact f, hooked in the plate on it, still hooked while the arm tears, open again."""
    g, b = 'g' + side, 'b' + side; n = end or c.n
    c.k(max(.8, f - 3), **{g: g0, b: (-26, 0)}); c.k(f - .9, **{g: g0}); c.k(f, **{g: .30, b: (-14, 0)}); c.k(f + 2, **{g: .52, b: (16, 0)}); c.k(f + 6, **{g: .46, b: (20, 0)}); c.k(min(f + 12, n - 1), **{g: .16, b: STANCE[b]})


def jab(name, side, style='straight', dist=1.53):
    """straight: the claw comes up from the knee in one line and is dragged down out of the wound. hook: a wide flat rake from
    outside through the face. over: the arm goes up over the horn and comes down through the target like a pick."""
    c = Clip(name, 21, 'jab', marks=[5], active=(5, 8), dist=dist, react='hit_high', stun=11, cx=.42, cells=12)
    x = min(dist, 1.53) - .23; q = (x - .91) / .39; z = 1.44; pt = (x, .0, z); L = side == 'L'; o = 1 if L else -1; r = 'R' if L else 'L'
    h, e, t, u = 'h' + side, 'e' + side, 't' + side, 'u' + side; dx = (1 - q) * -.30
    Y = lambda left, right: left if L else right
    if style == 'straight':
        c.k(2.2, hip=(-.150, -.03 * o, -.270), pel=(Y(-20, -50), 24, 2 * o)); c.k(4.4, hip=(Y(.030, -.040) + dx, .0, -.205), pel=(Y(-46, -4), 25, -2 * o)); c.k(7.5, hip=(Y(.055, -.010) + dx, .0, -.250), pel=(Y(-48, 0), 30, -3 * o)); c.k(11, hip=(-.02, 0, -.250), pel=(Y(-40, -24), 28, 0))
        c.k(2.5, chest=(Y(8, -64), 44, 6 * o)); c.k(5, chest=(Y(-54, 34), 36, -5 * o, 'hit')); c.k(7.6, chest=(Y(-62, 40), 50, -9 * o)); c.k(11.5, chest=(Y(-40, -4), 56, -3 * o))
        c.strike(side, [(0, (.20, .45 * o, .66)), (2.4, (.06, .50 * o, .74)), (3.8, (x - .52, .24 * o, z - .30)), (5, pt), (6.2, (x + .005, -.02 * o, z - .10)), (8.4, (x - .10, -.05 * o, z - .46)), (11.5, (x - .42, .16 * o, z - .74))], [(1.2, 0), (3.0, 1), (8.4, 1), (12.6, 0)])
        c.k(2, **{e: (-.8, 1, -.2), t: 10}); c.k(5, **{e: (-.1, 1, -.35), t: (62, 'hit'), u: (18, 6)}); c.k(8.4, **{e: (-.1, 1, .0), t: 70, u: (10, 0)}); c.k(13, **{t: STANCE[t], u: STANCE[u]})
        other(c, r, (2.4, cs(.46, .36, -.22)), (5.4, cs(.02, .56, -.30)), (8.5, cs(-.02, .56, -.32)), (14, cs(.40, .46, -.24)))
        st, lag = .05, 0
    elif style == 'hook':
        c.k(2.3, hip=(-.10, -.05 * o, -.270), pel=(Y(-2, -66), 24, 5 * o)); c.k(4.5, hip=(Y(-.030, .010) + dx, .02 * o, -.215), pel=(Y(-40, -6), 24, -3 * o)); c.k(7.6, hip=(Y(.09, .05) + dx, .05 * o, -.250), pel=(Y(-74, 34), 26, -7 * o)); c.k(11.5, hip=(.04, .02 * o, -.255), pel=(Y(-60, 6), 27, -2 * o))
        c.k(2.5, chest=(Y(38, -96), 42, 12 * o)); c.k(5, chest=(Y(-34, 18), 40, -10 * o, 'lin')); c.k(7.8, chest=(Y(-98, 78), 44, -14 * o)); c.k(12, chest=(Y(-72, 36), 52, -4 * o)); c.k(15.5, chest=(-30, 48, 0))
        c.strike(side, [(0, (.20, .45 * o, .70)), (2.6, (.20, .96 * o, 1.02)), (3.9, (.80, .74 * o, 1.30)), (5, pt, 'lin'), (5.9, (x - .05, -.32 * o, z - .03)), (7.6, (x - .36, -.68 * o, z - .18)), (11, (x - .72, -.60 * o, z - .56))], [(1.4, 0), (3.0, 1), (7.8, 1), (12.4, 0)])
        c.k(2.4, **{e: (-.8, 1, .2), t: -20, u: (-14, 6)}); c.k(5, **{e: (-.5, 1, -.1), t: 6, u: (16, 8)}); c.k(8, **{e: (-.2, 1, -.4), t: 24, u: (14, 0)}); c.k(14, **{t: STANCE[t], u: STANCE[u]})
        other(c, r, (2.4, cs(.50, .30, -.20)), (5.4, cs(.10, .56, -.26)), (9, cs(-.04, .58, -.22)), (15, cs(.42, .45, -.24)))
        st, lag = .11, 1.4
    else:
        c.k(2.5, hip=(-.10, -.02 * o, -.110), pel=(Y(-22, -46), 6, 3 * o)); c.k(4.6, hip=(Y(.0, -.040) + dx, .0, -.215), pel=(Y(-42, -8), 26, -2 * o)); c.k(7.5, hip=(Y(.03, .0) + dx, .0, -.330), pel=(Y(-44, -2), 38, -4 * o)); c.k(11.5, hip=(.0, .0, -.320), pel=(Y(-38, -22), 36, 0))
        c.k(2.6, chest=(Y(6, -62), 14, 10 * o)); c.k(5, chest=(Y(-50, 30), 40, -8 * o, 'lin')); c.k(7.6, chest=(Y(-60, 38), 70, -12 * o)); c.k(11.5, chest=(Y(-42, 0), 70, -4 * o)); c.k(15.5, chest=(-28, 54, 0))
        c.strike(side, [(0, (.10, .55 * o, 1.0)), (2.7, (.12, .56 * o, 1.92)), (4.0, (x - .46, .34 * o, 1.94)), (5, pt), (6.1, (x - .02, -.06 * o, z - .42)), (7.8, (x - .22, -.12 * o, z - .92)), (11, (x - .55, .06 * o, z - 1.02))], [(1.4, 0), (2.9, 1), (8.2, 1), (12.6, 0)])
        c.k(2.5, **{e: (-.5, 1, .3), t: 10, u: (-6, 22)}); c.k(5, **{e: (-.1, 1, .1), t: (74, 'hit'), u: (16, 16)}); c.k(8, **{e: (-.1, 1, .0), t: 74, u: (14, -4)}); c.k(14, **{t: STANCE[t], u: STANCE[u]})
        other(c, r, (2.5, cs(.40, .40, -.14)), (5.4, cs(.0, .56, -.24)), (8.5, cs(-.06, .56, -.24)), (15, cs(.42, .45, -.24)))
        st, lag = .08, 1.2
    c.settle({'straight': 14.4, 'hook': 16.2, 'over': 15.8}[style], .8, -4 * o)
    for f, v in ((2, (-8, 6, 5 * o)), (5, (-2, 6, -6 * o)), (8, (-2, 12, -9 * o)), (12.5, (-7, 10, -4))):       # low between the shoulders, eyes on what it holds
        c.k(f, head=v)
    c.k(3, jaw=0); c.k(5, jaw=9); c.k(9, jaw=5); c.k(14, jaw=0)
    fl, fr = FEET['L'], FEET['R']
    c.step('L', .8, 4.8, lift=.035, land='heel', peel=8, yaw=(-16 if style != 'hook' else -34) if L else -2, x=fl[0] + st * q); c.hold('L', 8, yaw=-20 if L else 2, heel=0)
    c.hold('R', 1.2, heel=22); c.step('R', 1.4, 5.3, x=fr[0] + (.05 + st * .6) * q, lift=.014, heel=34 if L else 46, yaw=-46 if L else -20, peel=34, ref=5); c.hold('R', 9, heel=36 if L else 50, yaw=-46 if L else -12)
    c.step('R', 9 + lag, 14.6 + lag, lift=.03, peel=44, land='ball'); c.step('L', 12 + lag, 17 + lag, lift=.024, land='ball', peel=12)
    tear(c, side, 5); c.ring(5, 'head', (0, 2.2, 0), 9, .3); c.events.append((7, 'claw', .5))
    contact(c, 5, 'fist' + side, pt, 7 if style == 'straight' else 5)
    return c


def upper(name, side, dist=1.32):
    """From the floor: the claw is dragged low past its own knee, the arm is already long when it hits under the ribs, the trunk
    still hangs. Only then the legs open and it lifts what is hooked on it."""
    c = Clip(name, 34, 'upper', marks=[9], active=(9, 14), dist=dist, react='hit_launch', stun=21, cx=.42, cells=12, cz=1.08)
    x = dist - .23; z = 1.64; R = side == 'R'; o = -1 if R else 1; h, e, t, u = 'h' + side, 'e' + side, 't' + side, 'u' + side; q = 'L' if R else 'R'
    Y = lambda left, right: right if R else left
    c.k(3.8, hip=(-.13, .03 * o, -.400), pel=(Y(-12, -56), 34, 6 * o)); c.k(6.6, hip=(-.05, .02 * o, -.400), pel=(Y(-26, -34), 34, 3 * o)); c.k(9, hip=(-.060 if R else -.100, .0, -.290), pel=(Y(-46, -8), 22, -3 * o)); c.k(12, hip=(.08, .0, -.090), pel=(Y(-60, 12), 6, -7 * o)); c.k(15.5, hip=(.09, .0, -.110), pel=(Y(-56, 8), 8, -5 * o)); c.k(20.5, hip=(.03, -.01, -.270), pel=(Y(-42, -18), 24, 0))
    c.k(4.4, chest=(Y(24, -86), 66, 12 * o), head=(-6, -8, 4 * o)); c.k(6.8, chest=(Y(8, -60), 62, 8 * o)); c.k(9, chest=(Y(-48, 24), 34, -10 * o, 'hit'), head=(-2, -10, -4 * o)); c.k(12, chest=(Y(-80, 54), 12, -16 * o), head=(-2, -18, -6 * o)); c.k(15.5, chest=(Y(-74, 46), 14, -12 * o), head=(-2, -10, -5 * o)); c.k(20.5, chest=(Y(-50, 6), 46, -3 * o), head=(-7, 6, 0))
    c.settle(25, 1.3, -7 * o)
    c.step('L', 1.5, 6, x=.40, y=.17, yaw=0, ref=9, lift=.03, land='flat', peel=8, heel=0); c.hold('L', 9.5, heel=6, yaw=8 if R else -18).hold('L', 13.5, heel=26 if R else 36).hold('L', 20, heel=0, yaw=-4); c.step('L', 23.5, 29.5, lift=.035, land='ball', peel=16)
    c.hold('R', 4, heel=30); c.step('R', 5, 9.2, x=-.24, y=-.21, yaw=-22 if R else -44, ref=9, lift=.018, heel=44, peel=44); c.hold('R', 13, heel=58, yaw=-10 if R else -44).hold('R', 17.5, heel=46); c.step('R', 18, 24.5, lift=.05, peel=46)
    c.k(4.4, **{e: (-.8, 1, -.1), t: 40, u: (-12, -8)}); c.k(9, **{e: (-.1, 1, -.5), t: (-50, 'hit'), u: (14, 12)}); c.k(16, **{t: -50, e: (-.2, 1, -.4), u: (6, 18)}); c.k(22, **{h: cs(.44, .44, -.10), e: STANCE[e], t: STANCE[t], u: STANCE[u]})
    c.strike(side, [(0, (.16, .50 * o, .66)), (4.6, (-.22, .52 * o, .46)), (7.0, (.42, .36 * o, .50)), (9, (x, .0, z), 'lin'), (10.4, (x - .05, -.04 * o, z + .30)), (13, (x - .26, -.02 * o, z + .52)), (17, (x - .42, .16 * o, z + .30)), (22, (x - .60, .36 * o, z - .60))], [(1.8, 0), (4.2, 1), (15.5, 1), (22, 0)])
    other(c, q, (4.4, cs(.50, .34, -.06)), (9.5, cs(.06, .56, -.30)), (14.5, cs(-.04, .56, -.30)), (22, cs(.40, .46, -.24)))
    tear(c, side, 9); c.k(8, jaw=0); c.k(10, jaw=11); c.k(17, jaw=6); c.k(23, jaw=0)
    c.ring(9, 'chest', (0, -2.4, 0), 9, .26)
    contact(c, 9, 'fist' + side, (x, 0, z), 9)
    return c


def low(name, side, dist=1.42):
    """From the crouch it is at home in: a long rake just above the floor that turns up into the belt."""
    B = {**STANCE, **K.DUCK}; c = Clip(name, 22, 'low', start=False, end=False, marks=[5], active=(5, 8), dist=dist, react='hit_mid', stun=11, cx=.42, cells=12, base='duck', note='starts and ends in duck')
    x = dist - .165; z = .84; L = side == 'L'; o = 1 if L else -1; h, e, t, u = 'h' + side, 'e' + side, 't' + side, 'u' + side; q = 'R' if L else 'L'
    Y = lambda left, right: left if L else right; off = lambda ch, *d: tuple(a + b for a, b in zip(B[ch], d))
    c.k(0, **B); c.k(22, **B); c.place('L', 0); c.place('R', 0, heel=38)
    c.k(2, hip=off('hip', -.07, .0, -.035), pel=(Y(-18, -52), 34, 3 * o)); c.k(4.6, hip=off('hip', Y(-.010, -.110), 0, .01), pel=(Y(-48, -10), 32, -2 * o)); c.k(7.5, hip=off('hip', Y(-.01, -.05), 0, .0), pel=(Y(-52, -4), 33, -3 * o)); c.k(12, hip=off('hip', .02, 0, -.03), pel=off('pel', 0, 2, 0)); c.k(17, hip=off('hip', -.012, 0, -.015))
    c.k(2.5, chest=(Y(6, -66), 62, 6 * o)); c.k(5, chest=(Y(-56, 30), 56, -6 * o, 'hit')); c.k(7.6, chest=(Y(-72, 46), 58, -10 * o)); c.k(12, chest=(Y(-46, 0), 66, -3 * o)); c.k(17, chest=off('chest', 2, 2, 0))
    c.k(2, head=(-8, 10, 0)); c.k(5, head=(-3, 8, -5 * o)); c.k(8, head=(-3, 12, -6 * o)); c.k(14, head=off('head', 0, 2, 0))
    c.k(2.4, **{e: (-.8, 1, .2), t: 0, u: (-10, 0)}); c.k(5, **{e: (-.2, 1, .1), t: (34, 'hit'), u: (15, 0)}); c.k(8, **{t: 40, e: (-.1, 1, .1)}); c.k(14, **{e: B[e], u: B[u], t: B[t]}); c.k(17, **{h: B[h]})
    c.strike(side, [(0, (.30, .45 * o, .32)), (2.4, (.10, .74 * o, .34)), (3.9, (.76, .52 * o, .40)), (5, (x, 0, z)), (6.2, (x - .04, -.20 * o, z + .10)), (8.4, (x - .28, -.42 * o, z + .12)), (13, (x - .56, .10 * o, z - .34))], [(1.0, 0), (2.4, 1), (8.4, 1), (13.4, 0)])
    other(c, q, (2.5, cs(.50, .34, -.10)), (5.5, cs(.16, .56, -.18)), (9, cs(.10, .58, -.18))); c.k(16, **{'h' + q: B['h' + q], 'e' + q: B['e' + q]})
    c.step('L', .6, 4.6, x=.42, ref=5, lift=.03, land='heel', peel=8); c.step('L', 11.5, 16.5, lift=.024, land='ball', peel=10)
    c.hold('R', 1, heel=44); c.step('R', 1.2, 5.2, x=-.26, yaw=-30 if not L else -46, ref=5, lift=.02, heel=48, peel=48); c.hold('R', 9.7, heel=34); c.step('R', 9.8, 15.5, heel=38, lift=.05, peel=30)
    tear(c, side, 5); c.k(22, **{'g' + side: B['g' + side], 'b' + side: B['b' + side]})
    contact(c, 5, 'fist' + side, (x, 0, z), 7)
    return c


def rift_claw(dist=1.46):
    """All fours, then a flat leap with the back as low as a table. The right claw rakes up through the target on 11 and STAYS up there,
    hooked beside the horn; the left one hangs open behind the shoulder. For a moment it stands as tall as it ever does and waits: that is
    when the player decides. Without the second press it sinks back into its bend; with it, rift_second comes down."""
    c = Clip('sig_rift_claw', 42, 'sig_onyx', marks=[11], active=(11, 19), dist=dist, react='hit_heavy', stun=20, cx=.42, cells=12, note='ONYX; the engine fires the root at 7')
    x = dist - .24; z = 1.30; c.info['skid'] = [('L', 7, 30), ('R', 7, 30)]
    c.k(5.5, hip=(-.14, -.02, -.450), pel=(-40, 46, 0), chest=(-46, 84, -4), head=(-8, 14, 0)); c.k(7, hip=(-.12, -.02, -.440), pel=(-38, 46, 0), chest=(-52, 82, -6), head=(-8, 12, 0))
    c.k(9.2, hip=(-.08, .0, -.330), pel=(-24, 48, 0), chest=(-44, 76, -10), head=(-4, 6, 0)); c.k(11, hip=(-.145, .0, -.270), pel=(-8, 30, 3), chest=(26, 46, 10), head=(-2, 4, 5), m='hit')
    c.k(13.4, hip=(.010, .0, -.185), pel=(-6, 10, 4), chest=(30, 14, 10), head=(0, 6, 2)); c.k(17, hip=(.030, .0, -.165), pel=(-6, 6, 4), chest=(33, 8, 11), head=(-2, 6, 4)); c.k(21, hip=(.020, .0, -.180), pel=(-9, 9, 3), chest=(27, 14, 9), head=(-3, 8, 3))
    c.k(27.5, hip=(-.020, .0, -.290), pel=(-26, 26, 0), chest=(-12, 52, 3), head=(-7, 6, 1))
    c.k(5, eR=(-1, .8, .3), eL=(-.4, 1, .1), tR=0, tL=40, uR=(-14, 0)); c.k(9, tR=-30); c.k(11, eR=(.1, 1, -.6), tR=(-50, 'hit'), uR=(16, 6)); c.k(13.6, eR=(-.2, 1, .1), eL=(-.8, 1, -.1), tR=20, tL=30, uR=(6, 24), uL=(-14, 8)); c.k(20, eR=(-.3, 1, .1), eL=(-.8, 1, -.1), uR=(4, 24), uL=(-14, 8), tR=26, tL=30)
    c.strike('R', [(0, (.2, -.45, .66)), (6, (-.42, -.52, .42)), (8.4, (-.10, -.60, .34)), (9.8, (.62, -.34, .62)), (11, (x, -.02, z), 'lin'), (12, (x - .08, .0, z + .42)), (13.4, (x - .34, -.12, z + .70)), (15.5, (x - .50, -.20, z + .74)), (20.5, (x - .52, -.24, z + .68)), (26, (x - .56, -.36, z - .10)), (29, (x - .60, -.38, z - .50))],
             [(3.5, 0), (5.6, 1), (22, 1), (29.5, 0)])
    c.strike('L', [(0, (.55, .10, .66)), (5.6, (.52, .20, .17)), (7.4, (.52, .20, .17)), (9, (.46, .50, .50)), (11, (.16, .66, .94)), (13.8, (-.16, .74, 1.34)), (17, (-.20, .74, 1.46)), (21, (-.16, .74, 1.38)), (27, (.16, .62, .82))],
             [(2, 0), (5, 1), (21, 1), (27.5, 0)])
    c.k(6, gR=.10, gL=.10); c.k(9.8, gR=.02, bR=(-24, 0)); c.k(11, gR=.30, bR=(-8, 0)); c.k(13.4, gR=.46, bR=(14, 0)); c.k(20, gR=.40, bR=(16, 0))
    c.k(13.8, gL=.02, bL=(-26, 0)); c.k(20, gL=.04, bL=(-22, 0)); c.k(30, gR=STANCE['gR'], gL=STANCE['gL'], bR=STANCE['bR'], bL=STANCE['bL'], tR=STANCE['tR'], tL=STANCE['tL'], eR=STANCE['eR'], eL=STANCE['eL'], uR=STANCE['uR'], uL=STANCE['uL'])
    c.k(6, jaw=0); c.k(10, jaw=12); c.k(20, jaw=10); c.k(28, jaw=0)
    c.k(34, hip=(-.075, -.02, -.262), pel=(-33, 27, 0), chest=(-24, 54, 3), head=(-8, 6, -3)); c.k(34, hR=STANCE['hR'], hL=STANCE['hL'])
    c.step('L', .5, 5, x=.20, y=.18, yaw=-8, ref=0, lift=.02, land='flat', peel=12, heel=20); c.hold('L', 7, heel=30); c.fk('L', 9, .24, .17, SOLE + .11, -6, 10); c.fk('L', 11, .46, .17, SOLE, -4, -14, m='hit'); c.fk('L', 13, .46, .17, SOLE, -4, 0); c.fk('L', 18, .44, .17, SOLE, -4, 0); c.fk('L', 24, .40, .17, SOLE, -4, 0); c.hold('L', 27); c.step('L', 27.2, 32.5, lift=.03, land='ball', peel=16)
    c.hold('R', 5, heel=48, yaw=-40).hold('R', 7, heel=64, yaw=-30); c.fk('R', 9.4, -.62, -.24, SOLE + .16, -24, 78); c.fk('R', 12, -.40, -.24, SOLE, -26, 54, m='hit'); c.fk('R', 18, -.36, -.24, SOLE, -34, 44); c.fk('R', 24, -.34, -.24, SOLE, -42, 36); c.hold('R', 32.5); c.step('R', 32.7, 37, lift=.02, peel=34)
    c.ring(13.4, 'chest', (0, -2.0, 1.4), 8, .24)
    contact(c, 11, 'fistR', (x, -.02, z), 11)
    c.events += [(7, 'launch', 1.0), (11, 'claw', 1.0), (11, 'step_L', .6)]
    return c


def rift_second(dist=1.46):
    """The second claw. Begins where the first one stands (frame 12 of the leap): the trunk winds up over the rear boot, the LEFT claw goes
    behind and over the hump, and at 9 it comes down through the target with the whole weight hung on it, into the floor. The right one is
    torn back past the hip. It stays down there with the claw in the concrete, then gets up only as far as it ever does."""
    c = Clip('sig_rift_second', 34, marks=[9], active=(9, 14), start=False, dist=dist, react='hit_launch', stun=20, cx=.42, cells=12, note='ONYX; from frame 12 of sig_rift_claw')
    x = dist - .24; z = 1.30; c.info['skid'] = [('L', 0, 24), ('R', 0, 24)]
    c.k(0, **{k: v for k, v in STANCE.items() if k not in ('hip', 'pel', 'chest', 'head')}, hip=(-.09, .0, -.230), pel=(-7, 20, 4), chest=(28, 30, 10), head=(-1, 5, 4))
    c.k(4.6, hip=(-.105, .0, -.150), pel=(4, -4, 4), chest=(46, -6, 10), head=(4, 12, 2)); c.k(6.4, hip=(-.040, .0, -.170), pel=(-8, 4, 0), chest=(30, 6, 4), head=(2, 10, 0))
    c.k(9, hip=(.110, .0, -.330), pel=(-34, 30, -4), chest=(-34, 48, -8), head=(-2, 8, -2), m='hit'); c.k(11.4, hip=(.120, .0, -.440), pel=(-42, 44, -4), chest=(-52, 78, -8), head=(-4, 18, 0)); c.k(13.4, hip=(.110, .0, -.465), pel=(-43, 47, -3), chest=(-55, 86, -6), head=(-5, 20, 0))
    c.k(18, hip=(.095, .0, -.450), pel=(-42, 46, -2), chest=(-52, 84, -4), head=(-6, 4, 2)); c.k(23.5, hip=(.030, .0, -.350), pel=(-36, 36, 0), chest=(-36, 68, 2), head=(-8, 5, 2)); c.k(28, hip=(-.075, -.02, -.255), pel=(-33, 27, 0), chest=(-26, 53, 3), head=(-8, 6, -3))
    c.strike('L', [(0, (.20, .62, 1.10)), (2.6, (-.06, .62, 1.72)), (5, (.02, .34, 2.12)), (7, (.62, .16, 2.02)), (9, (x, .02, z), 'lin'), (10.4, (x - .03, -.04, z - .56)), (12, (x - .16, -.06, .22)), (13.4, (x - .24, -.06, .150)), (18, (x - .26, -.05, .145)), (22.5, (x - .46, .12, .40))],
             [(0, .6), (1.6, 1), (18, 1), (24, 0)])
    c.strike('R', [(0, (x - .10, .0, z + .40)), (2.4, (x - .44, -.22, z + .66)), (5, (x - .50, -.34, z + .52)), (7, (.30, -.56, 1.30)), (9, (-.10, -.66, .88)), (12, (-.30, -.62, .62)), (18, (-.26, -.60, .56)), (23, (.04, -.50, .52))], [(0, 1), (17.5, 1), (24.5, 0)])
    c.k(0, eL=(-.8, 1, -.1), eR=(-.1, 1, -.2), gL=.04, gR=.40, bL=(-22, 0), bR=(6, 0), tL=30, tR=-10, uL=(-8, 6), uR=(10, 16)); c.k(5, eL=(-.4, 1, .3), eR=(-.6, 1, .1), gL=.02, bL=(-28, 0), uL=(-4, 26), uR=(-4, 12), tL=20, tR=20); c.k(9, eL=(.0, 1, .0), tL=(50, 'hit'), gL=.26, bL=(-6, 0), uL=(18, 2), eR=(-1, .8, .1), uR=(-16, 4), gR=.12); c.k(11.5, gL=.46, bL=(14, 0)); c.k(18, gL=.46, bL=(-6, 0), uL=(14, -4), eL=(-.1, 1, .2), eR=(-1, .8, .1), uR=(-14, 4), tL=50)
    c.k(27, **{k: STANCE[k] for k in ('gL', 'gR', 'bL', 'bR', 'tL', 'tR', 'eL', 'eR', 'uL', 'uR', 'hL', 'hR')})
    c.k(0, jaw=6); c.k(7, jaw=14); c.k(18, jaw=8); c.k(26, jaw=0)
    c.fk('L', 0, .46, .17, SOLE, -4, 0); c.hold('L', 5.4, heel=0); c.step('L', 5.6, 8.6, x=.56, y=.17, yaw=-4, ref=0, lift=.05, land='heel', peel=14, heel=0); c.hold('L', 22); c.step('L', 22.2, 27.5, lift=.03, land='ball', peel=16)
    c.fk('R', 0, -.40, -.24, SOLE, -28, 52); c.hold('R', 4.6, heel=14, yaw=-44); c.hold('R', 9, heel=50, yaw=-26); c.hold('R', 18, heel=54, yaw=-28); c.hold('R', 26, heel=36, yaw=-42); c.step('R', 26.2, 30.5, lift=.02, peel=36)
    c.ring(13.4, 'chest', (0, 2.4, 0), 9, .26)
    contact(c, 9, 'fistL', (x, .02, z), 10)
    c.events += [(9, 'claw', 1.0), (12, 'slam', .8), (8.6, 'step_L', .6)]
    return c


def one_leg(name, side, move=0):
    """One leg left. It does not balance: the trunk hangs over the knee, one claw almost on the floor, the other drags behind.
    Hopping it throws the hump forward and falls after it."""
    n = 26 if move else 96; v = {0: 0, 1: .054 * .83, -1: -.051 * .83}[move]; L = side == 'L'; o = 1 if L else -1; q = 'R' if L else 'L'
    c = Clip(name, n, (lambda f: v * f), loop=True, start=False, end=False, cells=6, note='loop; the other leg is gone' + (f', root {v:+.3f} m per frame' if move else ''))
    yaw = -26 if L else -12; near, far = 'h' + side, 'h' + q
    b = dict(hip=(-.055, .035 * o, -.235), pel=(yaw, 32, 3 * o), chest=(yaw + 6, 60, -4 * o), head=(-7, 4, 5 * o))
    c.k(0, **{**STANCE, **b, near: cs(.42, .46, -.24), far: cs(.58, .24, -.36), 'gL': .16, 'gR': .16, 'e' + side: (-.6, 1, .0), 'e' + q: (-.4, 1, .1)}); c.k(0, **{'kf' + q: 1})
    if not move:
        for f in range(0, n, 4):
            p = 2 * math.pi * f / n; w = math.sin(p) + .5 * math.sin(3 * p + .6); u_ = math.sin(2 * p + .4)
            c.k(f, hip=(-.055 + .014 * u_, (.035 + .012 * w) * o, -.235 - .012 * abs(u_)), pel=(yaw, 32 + 2 * u_, (3 + 2.4 * w) * o), chest=(yaw + 6 + 3 * u_, 60 + 3 * w, (-4 - 3.8 * w) * o), head=(-7, 4 - 2 * u_, (5 + 2 * w) * o), **{near: cs(.42 + .05 * u_, .46 + .02 * w, -.24), far: cs(.58 + .03 * u_, .24, -.36 - .02 * w)})
        c.fk(side, 0, .02, .050 * o, SOLE, -8 if L else -26, 0)
    else:
        for h in (0, 13):
            c.k(h, hip=(-.055, .035 * o, -.235), pel=(yaw, 32, 3 * o), chest=(yaw + 6, 62, -4 * o)); c.k(h + 3, hip=(-.07, .035 * o, -.340), pel=(yaw, 38, 3 * o), chest=(yaw + 6, 76, -4 * o), **{near: cs(.24, .54, -.24), far: cs(.42, .38, -.34)})
            c.k(h + 7, hip=(-.035, .035 * o, -.175), pel=(yaw, 26, 3 * o), chest=(yaw + 6, 50, -4 * o)); c.k(h + 9.5, hip=(-.04, .035 * o, -.150), chest=(yaw + 6, 48, -4 * o), **{near: cs(.54, .40, -.14), far: cs(.64, .26, -.24)})
            x0 = .02 + .15 * (1 if move > 0 else -1); y = .050 * o; w = -8 if L else -26
            for f, X, Z, pit, m in ((0, x0, SOLE, 4, 'hit'), (6, x0 - v * 6, SOLE, 34, 'go'), (8.5, ease(x0 - v * 6, x0, .35), SOLE + .070, 40, ''), (11, ease(x0 - v * 6, x0, .8), SOLE + .055, 14, '')):
                g = h + f; c.foot[side].append((g, (X + v * g, y, Z, w, pit, 0), m))
            c.events.append((h, 'step_' + side, .9))
        c.foot[side].sort(key=lambda k: k[0])
    c.legkey(q, 0, .10, .04, -.40, 70); c.foot[q] = [(0, (0, -.1 * o, .4, 0, 40, 0), '')]
    return c


for s_ in 'LR':
    K.CLIPS['jab_' + s_] = lambda s=s_: jab('jab_' + s, s)
    K.CLIPS['jab_hook_' + s_] = lambda s=s_: jab('jab_hook_' + s, s, 'hook')
    K.CLIPS['jab_over_' + s_] = lambda s=s_: jab('jab_over_' + s, s, 'over')
    K.CLIPS['low_' + s_] = lambda s=s_: low('low_' + s, s)
K.CLIPS['upper'] = lambda: upper('upper', 'R')
K.CLIPS['upper_L'] = lambda: upper('upper_L', 'L')
def shift(c, f0, dx, w, dz=0.):
    """Hips back at the moment of contact, so that the limb that strikes is long."""
    k = lambda f: math.exp(-((f - f0) / w) ** 2)
    c.ch['hip'] = [(f, (v[0] + dx * k(f), v[1], v[2] + dz * k(f)), m) for f, v, m in c.ch['hip']]
    return c


def arms(c, side='LR', keep=()):
    """Low, spread claws instead of a guard for the arms of a kick; they swing against the leg and fall back to the knee."""
    n = c.n
    for s in side:
        for ch in ('h', 'e', 'g', 'u'):
            c.ch[ch + s] = [q for q in c.ch[ch + s] if q[0] in (0, n)]
    return c


def kick(name, f0, dx, w, keys, dz=0., curl=0.):
    fn = K.CLIPS[name]

    def make():
        c = arms(shift(fn(), f0, dx, w, dz)); k = lambda f: math.exp(-((f - f0) / w) ** 2)
        c.ch['chest'] = [(f, (v[0], v[1] + curl * k(f), *v[2:]), m) for f, v, m in c.ch['chest']]
        for f, L, R in keys:
            c.k(f, hL=cs(*L), hR=cs(*R), eL=(-.6, 1, -.1), eR=(-.6, 1, -.1))
        c.k(3, gL=.10, gR=.10); c.k(f0, gL=.06, gR=.06); c.k(f0 + 10, gL=.22, gR=.22)
        return c
    K.CLIPS[name] = make


for s_ in 'LR':
    def leap(fn=K.CLIPS['airjab_' + s_], s=s_):
        c = shift(fn(), 11, -.05 if s == 'L' else -.105, 3); q = 'R' if s == 'L' else 'L'
        for x in 'LR':
            c.ch['g' + x] = [k for k in c.ch['g' + x] if k[0] in (0, c.n)]
        c.k(6, **{'g' + q: .10}); c.k(18, **{'g' + q: .20}); tear(c, s, 11); return c
    K.CLIPS['airjab_' + s_] = leap
BACK, HIDE = (-.04, .58, -.26), (.02, .58, -.22)
PATCH(K, 'sweep', (".hold('L', 13, yaw=86, heel=30, m='lin').hold('L', 17, yaw=114, heel=30).hold('L', 20, yaw=182, heel=34, m='lin').hold('L', 24, yaw=290, heel=30)", ".hold('L', 13, yaw=86, heel=0, m='lin').hold('L', 17, yaw=114, heel=0).hold('L', 20, yaw=182, heel=0, m='lin').hold('L', 24, yaw=290, heel=0)"),
      ("arc(19, 98, .84, .17, -10, -78, 'lin', .52 + lg * .7); arc(21.5, 176, .74, .16, 10, -50, '', .42 + lg * .4)", "arc(19, 98, .94, .27, -10, -78, 'lin', .52 + lg * .7); arc(21.5, 176, .88, .28, 10, -50, '', .42 + lg * .4)"))
PATCH(K, '_backfist', ("(7 * g) if 9 < f < 19 else 0, m or ''", "(ROLL * g) if 9 < f < 19 else 0, m or ''"), ("(3 * g) if 6 < f < 18 else 0", "(ROLL * .6 * g) if 6 < f < 18 else 0"), ("(14, -246, -252, 8)", "(14, -238, -240, 24)"), ("(14, 232, 246, 8)", "(14, 222, 232, 24)"),
      ("[(3.5, -10, 10, 17), (7, -96, -66, 17), (10.5, -186, -168, 11)", "[(3.5, -10, 10, 50), (7, -96, -66, 48), (10.5, -186, -168, 36)"), ("(17.4, -284, -304, 10), (22, -326, -340, 20), (26.5, -384, -394, 21)", "(17.4, -284, -304, 34), (22, -326, -340, 46), (26.5, -384, -394, 50)"),
      ("[(3.5, -66, -92, 17), (7, 38, 6, 17), (10.5, 142, 116, 11)", "[(3.5, -66, -92, 50), (7, 38, 6, 48), (10.5, 142, 116, 36)"), ("(17.4, 262, 298, 10), (22, 292, 318, 18), (26.5, 316, 322, 20)", "(17.4, 262, 298, 34), (22, 292, 318, 46), (26.5, 316, 322, 50)"), ("pel=(p, 7,", "pel=(p, 22,"),
      ("cs(.42, .14, -.06)", "cs(.46, .38, -.16)"), ("cs(.36, .10, -.02)", "cs(.40, .42, -.12)"), ("cs(.30, .40, -.16)", "cs(.16, .58, -.14)"), ("cs(.44, .16, -.14)", "cs(.44, .44, -.22)"), ("cs(.40, .0, -.10)", "cs(.46, .22, -.20)"), ("cs(.38, .10, -.02)", "cs(.40, .20, -.08)"), ("cs(.34, .34, -.18)", "cs(.38, .46, -.22)"),
      ("x=.44, y=.06, yaw=-34, ref=4, lift=.04, land='ball', peel=10, heel=16", "x=.32, y=.06, yaw=-52, ref=4, lift=.04, land='flat', peel=10, heel=0"), (".hold('L', 26, yaw=end - 30, heel=16)", ".hold('L', 26, yaw=end - 30, heel=0)"), ("SOLE, 58, 6, ref=11", "SOLE, 58, 0, ref=11"), (".hold('L', 6.8, yaw=40, heel=38)", ".hold('L', 6.4, yaw=14, heel=34)"), ("c.fk('R', 12.8, .98, -.02", "c.fk('R', 12.8, .70, -.02"), ("c.fk('R', 10.4, .66, .48", "c.fk('R', 10.4, .48, .46"), ("c.fk('R', 20.4, .66, -.50", "c.fk('R', 20.4, .46, -.50"),
      ("c.fk('R', 6.8, .54, -.12", "c.fk('R', 6.8, .30, -.12"), ("c.fk('L', 13.2, 1.0, .0", "c.fk('L', 13.2, .78, .0"), (".84 - .12 * k_", ".58 - .12 * k_"), (".36 - .16 * k_", ".52 - .16 * k_"),
      ("c.hold('L', 7, yaw=-96, heel=20).hold('L', 14, yaw=-222, heel=22).hold('L', 18, yaw=-262, heel=22)", "c.hold('L', 7, yaw=-101, heel=0).hold('L', 14, yaw=-222, heel=0).hold('L', 18, yaw=-262, heel=0)"),
      ("c.hold('R', 9, yaw=110, heel=18).hold('R', 14, yaw=204, heel=22).hold('R', 18, yaw=236, heel=24)", "c.hold('R', 9, yaw=110, heel=0).hold('R', 14, yaw=204, heel=0).hold('R', 18, yaw=236, heel=0)"))
K.ROLL = -46
for s_ in 'LR':
    kick_ = K.CLIPS['backfist_' + s_]

    def spin(fn=kick_, s=s_):
        c = shift(fn(), 14, -.37, 5); q = 'R' if s == 'L' else 'L'; c.ch['g' + s] = [k for k in c.ch['g' + s] if k[0] in (0, c.n)]; c.ch['g' + q] = [k for k in c.ch['g' + q] if k[0] in (0, c.n)]
        c.k(5, **{'g' + q: .10}); c.k(24, **{'g' + q: .16}); tear(c, s, 14); return c
    K.CLIPS['backfist_' + s_] = spin
kick('boot_R', 12, -.045, 4, [(3.5, (.50, .40, -.16), (.34, .50, -.30)), (8, (.50, .44, .02), (.16, .58, -.16)), (12.5, (.34, .56, .02), BACK), (17, (.34, .56, .0), BACK), (23, (.50, .40, -.18), (.36, .46, -.24))], curl=14)
kick('boot_L', 12, -.040, 4, [(3.5, (.10, .56, -.36), (-.06, .58, -.34)), (8, (.30, .56, .02), (.24, .56, .04)), (13, HIDE, (.36, .52, -.02)), (19, (.24, .54, -.06), (.36, .50, -.06)), (24, (.46, .42, -.18), (.42, .44, -.24))], curl=12)
kick('roundhouse', 17, -.080, 3.4, [(4.2, (.50, .34, -.10), (.24, .54, -.22)), (8.5, (.50, .30, .0), (.04, .60, -.14)), (12.5, (.54, .34, .04), (.18, .60, -.02)), (17, (.34, .54, .04), BACK), (21.5, (.24, .58, .02), (.0, .60, -.20)), (26, (.36, .52, -.08), (.34, .50, -.16)), (32, (.50, .42, -.18), (.44, .44, -.26))])
kick('sweep', 13, -.075, 3.4, [(4, (.44, .40, -.24), (.22, .52, -.36)), (9, (.44, .44, -.05), (-.06, .56, -.55)), (13, (.20, .60, .02), (-.12, .58, -.55)), (17, (.10, .62, .04), (-.10, .56, -.55)), (20.5, (.24, .56, -.10), (.20, .52, -.44)), (24, (.36, .48, -.20), (.34, .46, -.32)), (29, (.50, .42, -.20), (.42, .46, -.30))])
K.CLIPS['sig_rift_claw'] = rift_claw
K.CLIPS['sig_rift_second'] = rift_second; sigs.OWNER['sig_rift_second'] = 'onyx'      # the player's second press
for s_ in 'LR':
    K.CLIPS['one_leg_' + s_] = lambda s=s_: one_leg('one_leg_' + s, s)
    K.CLIPS[f'one_leg_{s_}_f'] = lambda s=s_: one_leg(f'one_leg_{s}_f', s, 1)
    K.CLIPS[f'one_leg_{s_}_b'] = lambda s=s_: one_leg(f'one_leg_{s}_b', s, -1)
OWN = {n for n in K.CLIPS if n.startswith(('jab_', 'low_', 'upper', 'one_leg', 'sig_rift', 'boot', 'roundhouse', 'sweep', 'backfist', 'airjab'))}
