"""The added clips of three signature moves with a decision: Volt's finale, Ronin's turned blow, Halo's encore.
Solved like every other clip, on the robot's own skeleton, and put into the finished packs by sigs_a.sh.
    KB_BODY=volt|ronin|halo python3 sigs_a.py OUT.glb          volt; the two others go through their own.py first
Every number of the rules is read from engine/src/gen/rules.h."""
import os
import re
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, 'tools'), os.path.join(HERE, '../kit')]
import numpy as np
import solver as S
import clips as K
from solver import Clip, SOLE, FEET, STANCE

RULES = open(os.environ.get('KB_RULES') or os.path.join(HERE, '../../engine/src/gen/rules.h')).read()
_rows = re.findall(r'\{(\d+), (\d+), (\d+), \d+, \d+, [\d.-]+f, [\d.-]+f\}', RULES)
MOVE = lambda i: tuple(int(v) for v in _rows[i])                       # startup, active, duration of an action
NUM = lambda n: int(re.search(rf'\b{n} = (\d+)', RULES).group(1))
UPPER, DIVE = MOVE(15), MOVE(10)
cs = lambda a, b, c: (a, b, c, 1)                                      # chest space, y outwards
TIMING, MINE = {}, {}


def clip(body, *timing):
    def add(fn):
        if S.BODY == body:
            MINE[fn.__name__] = K.CLIPS[fn.__name__] = fn
            if timing:
                TIMING[fn.__name__] = timing
        return fn
    return add


# ------------------------------------------------------------------- VOLT: the finale
def _way(v0, n, at0):
    """Root of the finale: the rules give him v0 and take a sixth of it away every tick."""
    x, v, o = at0, v0, []
    for _ in range(n + 1):
        o.append(x); v *= .84; x += v
    return np.array(o) - at0


def _finale(name, side):
    """The rush has landed and the right arm is spent. The whole coil that is left goes into the other side: he steps
    in behind the blow, drops under it, and the hip fires the glove straight up through the chin. The fist goes on
    to the ceiling and there he stays, chest to the camera, one glove up: the photographers. Then he pulls it down to
    the ear, looks whether you saw it, and only then remembers the fight."""
    n = UPPER[2] + NUM('kVoltPose'); c = Clip(name, n, lambda f: 0, start=False, marks=[9], active=(UPPER[0], UPPER[0] + UPPER[1]), dist=1.23, react='hit_launch', stun=21, cx=.40, cells=12, cz=1.10, note='VOLT; out of the contact of sig_circuit_breaker, twelve ticks of pose')
    c.rx = _way(.10, n, 0); x = 1.23 - .23; z = 1.64; L = side == 'L'; q = 'R' if L else 'L'
    h, e, t, u, g = ('h' + side, 'e' + side, 't' + side, 'u' + side, 'g' + side); h2, e2, t2, u2 = 'h' + q, 'e' + q, 't' + q, 'u' + q
    c.k(0, gL=1, gR=1, loose=1, head=(1, 18, 5), kL=0, kR=0, jaw=0)
    if L:
        # spent right arm, chest still thrown past the line; the left glove hangs loaded behind the hip
        c.k(0, hip=(.10, .0, -.215), pel=(14, 21, 3), chest=(44, 30, 9), hR=cs(.60, .10, .02), eR=(-.1, .7, -1), tR=88, uR=(14, 3), hL=cs(.04, .46, -.34), eL=(-1, .6, .0), tL=20, uL=(-10, -2))
        c.k(3.6, hip=(.03, .06, -.375), pel=(16, 19, 8)); c.k(4.4, chest=(52, 36, 18), head=(2, 4, 3))
        c.k(6.6, hip=(.10, .04, -.325), pel=(-24, 15, 3), chest=(26, 32, 13))
        c.k(9, hip=(.12, .0, -.070), pel=(-66, -2, -6), chest=(-72, 0, -13, 'hit'), head=(-4, -4, -4))
        c.k(12, hip=(.17, -.01, .035), pel=(-84, -9, -9), chest=(-108, -14, -18), head=(-10, -18, -6))
        c.k(16, hip=(.13, -.01, .012), pel=(-76, -5, -5), chest=(-88, -8, -11), head=(-34, -14, -4))
        up = dict(hip=(.08, -.02, -.030), pel=(-66, -2, -3), chest=(-68, -6, -8), head=(-58, -6, -2)); ear = dict(hip=(.05, -.02, -.055), pel=(-62, 1, -2), chest=(-58, 2, -5), head=(-52, 4, -4))
    else:
        # one arm is left, the right one: it comes back to the hip first
        c.k(0, hip=(.10, .0, -.215), pel=(14, 21, 3), chest=(44, 30, 9), hR=cs(.60, .10, .02), eR=(-.1, .7, -1), tR=88, uR=(14, 3), hL=cs(.04, .46, -.34), eL=(-1, .6, .0), tL=20, uL=(-10, -2))
        c.k(4.2, hip=(.02, -.05, -.375), pel=(-62, 18, -8)); c.k(4.7, chest=(-92, 34, -17), head=(-8, 2, -2))
        c.k(6.8, hip=(.09, -.02, -.325), pel=(-26, 14, -2), chest=(-72, 30, -13))
        c.k(9, hip=(.24, .02, -.075), pel=(22, -2, 8), chest=(24, 0, 14, 'hit'), head=(-2, -2, 5))
        c.k(12, hip=(.26, .03, .030), pel=(38, -9, 11), chest=(62, -16, 19), head=(-4, -18, 8))
        c.k(17, hip=(.16, .0, .0), pel=(-8, -4, 5), chest=(6, -8, 10), head=(-28, -12, 5))
        up = dict(hip=(.08, -.02, -.030), pel=(-46, -2, 3), chest=(-40, -6, 8), head=(-56, -6, 2)); ear = dict(hip=(.05, -.02, -.055), pel=(-48, 1, 2), chest=(-44, 2, 5), head=(-54, 4, 4))
    c.k(21, **up); c.k(26, **{k: K._add(v, d) for (k, v), d in zip(up.items(), ((-.008, .0, -.012), (1, 1, 0), (2, 2.5, 0), (2, 3, 0)))})
    c.k(31, **ear); c.k(36.5, **{k: K._add(v, d) for (k, v), d in zip(ear.items(), ((-.01, .0, -.01), (1, 1, 0), (2, 3, 0), (4, 2, 0)))})
    c.k(41.5, hip=(-.025, -.015, -.185), pel=(-40, 9, 0), chest=(-38, 20, 0), head=(-14, 6, 0))
    # the glove: from behind the hip up through the chin, to the ceiling, down to the ear
    c.k(4.6, **{h: cs(.10, .34, -.50), e: (-1, .5, -.2), t: 50, u: (-8, -8)}); o = 1 if L else -1
    c.k(9, **{e: (.05, .75, -1), t: (-60, 'hit'), u: (10, 14)}); c.k(13.5, **{h: cs(.24, .28, .58), e: (.1, 1, -.5), t: -50, u: (6, 22)}); c.k(21, **{h: cs(.12, .34, .62), e: (.2, 1, -.3), t: -24, u: (2, 22)}); c.k(26, **{h: cs(.115, .345, .605)})
    c.k(31, **{h: cs(.18 if L else .06, .47 if L else .54, .20), e: (-.1, 1, -.7), t: -10, u: (0, 8)}); c.k(36, **{h: cs(.19 if L else .07, .46 if L else .53, .17)}); c.k(42, **{h: cs(.34, .30, -.30), e: (-.35, .8, -1), t: 28, u: (4, 0)})
    c.strike(side, [(0, (.1, .4 * o, .95)), (4.6, (.10, .40 * o, .64)), (6.8, (.50, .24 * o, .90)), (9, (x, .0, z), 'lin'), (10.6, (x - .06, .05 * o, z + .22)), (13.5, (x - .20, .13 * o, z + .52)), (17, (x - .5, .2 * o, z + .5))], [(2.6, 0), (4.8, 1), (9, 1), (10.6, 1), (14, 0)])
    # the other arm drops to the hip and stays there: showmanship
    if L:
        c.k(4, **{h2: cs(.46, .20, -.06), t2: 60}); c.k(8.5, **{h2: cs(.30, .34, -.26), e2: (-.5, .9, -.7), t2: 30, u2: (0, 2)})
    c.k(14.5, **{h2: cs(.06, .47, -.36), e2: (-1, .8, -.2), t2: 20, u2: (-4, 2)}); c.k(21, **{h2: cs(.095, .42, -.375), e2: (-1, .8, -.2), u2: (4, 0)}); c.k(35, **{h2: cs(.10, .42, -.37), e2: (-1, .8, -.25)}); c.k(41.5, **{h2: cs(.24, .34, -.38), e2: (-.5, .8, -.9)})
    # feet: the boot of the blow stays, the other one steps through; at the end two steps back into the stance
    for s in 'LR':
        c.foot[s] = []
    if L:
        c.fk('L', 0, .53, .13, SOLE, -6, 0); c.step('L', 1.0, 6.2, x=.33, y=.14, yaw=-12, ref=9, lift=.045, heel=0, land='flat', peel=22); c.hold('L', 9.5, heel=26, yaw=-30); c.hold('L', 13, heel=42, yaw=-42); c.hold('L', 20, heel=4, yaw=-34); c.hold('L', 35.5)
        c.fk('R', 0, -.32, -.17, SOLE, -6, 60); c.step('R', 2.6, 8.2, x=-.23, y=-.19, yaw=-44, ref=9, lift=.03, heel=34, peel=56); c.hold('R', 12.5, heel=26, yaw=-58); c.hold('R', 20, heel=0, yaw=-66); c.hold('R', 38)
        c.step('L', 35.5, 40.5, lift=.035, land='ball', peel=16); c.step('R', 38.5, 43.5, lift=.03, land='ball', peel=16)
    else:
        c.fk('L', 0, .53, .13, SOLE, -6, 0); c.step('L', 1.4, 6.6, x=.34, y=.13, yaw=2, ref=9, lift=.04, heel=0, land='flat', peel=20); c.hold('L', 9.5, heel=14, yaw=12); c.hold('L', 13.5, heel=30); c.hold('L', 20, heel=0, yaw=-6)
        c.fk('R', 0, -.32, -.17, SOLE, -6, 60); c.step('R', 3, 8.6, x=-.24, y=-.17, yaw=-14, ref=9, lift=.03, heel=50, peel=50); c.hold('R', 13, heel=70, yaw=2); c.step('R', 14.5, 21, x=-.30, y=-.20, yaw=-56, lift=.05, peel=58, heel=8)
        c.hold('L', 36); c.step('L', 36.5, 42, lift=.03, land='ball', peel=14)
    c.ring(9, 'chest', (0, -2.4, 0), 9, .26).ring(41.5, 'chest', (0, 1.6, 0), 7, .3)
    K.contact(c, 9, 'fist' + side, (x, 0, z), 9)
    c.events += [(9, 'whoosh', 1.0), (15, 'fist_up', 1.0), (30, 'vent', .8)]
    return c


@clip('volt', UPPER[0], UPPER[1], UPPER[2] + NUM('kVoltPose'))
def sig_finale(): return _finale('sig_finale', 'L')


@clip('volt', UPPER[0], UPPER[1], UPPER[2] + NUM('kVoltPose'))
def sig_finale_R(): return _finale('sig_finale_R', 'R')


# ------------------------------------------------------------------- RONIN: the blow that meets the sword
TURN = 14                                        # ticks from the touch until he is back in the held breath; four more are the draw of sig_crimson_arc


@clip('ronin')
def sig_turned():
    """Frame 0 is the touch: the blade stands upright in front of the hat and the blow lies on it. He does not push; he
    turns the forearm out and lets it slide past. One beat with the point low, so that you can see how much time he has.
    Then the blade snaps home and the hand is at the hip again, lower than before."""
    c = Clip('sig_turned', TURN, start=False, end=False, dist=1.32, cx=.35, cells=8, note='RONIN; frame 0 is the touch, frame 14 is frame 10 of sig_crimson_arc')
    rail = getattr(sys.modules.get('own'), 'RAILK', None) or getattr(__import__('sigs'), 'RAILK', dict(hL=STANCE['hL'], eL=STANCE['eL']))
    c.k(0, loose=1, gR=1, kL=0, kR=0, jaw=0); c.k(0, **rail)
    c.k(0, hip=(-.060, -.02, -.290), pel=(-58, 7, 0), chest=(-34, 7, -2), head=(-8, 10, 0), hR=(.22, -.13, -.07), eR=(.0, -.2, -1), tR=0, uR=(4, 2))
    c.k(1.4, hR=(.22, -.17, -.05), chest=(-34, 7, -2), hip=(-.066, -.02, -.288))
    c.k(4, hip=(-.090, -.03, -.275), pel=(-58, 6, 2), chest=(-26, 3, 4), head=(-9, 8, 0), hR=(.25, -.37, .02), eR=(.0, -.4, -1), tR=20, uR=(4, 8))
    c.k(6.6, hip=(-.096, -.03, -.280), pel=(-60, 7, 2), chest=(-34, 6, 4), head=(-9, 9, 0), hR=(.25, -.45, -.14), eR=(-.3, -.7, -.8), tR=36, uR=(-2, 4))
    c.k(10.5, hip=(-.080, -.02, -.335), pel=(-73, 13, 0), chest=(-98, 24, 4), head=(-10, 12, 0), hR=cs(.33, .02, -.30), eR=(-.1, .9, -.6), tR=62, uR=(2, 0))
    c.k(TURN, hip=(-.075, -.02, -.352), pel=(-76, 15, 0), chest=(-119, 32, 5), head=(-10, 13, 0), hR=cs(.25, -.20, -.37), eR=(.1, .9, -.4), tR=70, uR=(3, 1)); c.k(TURN, **rail)
    c.foot['L'], c.foot['R'] = [], []
    c.fk('L', 0, .24, .10, SOLE, -16, 0); c.hold('L', TURN)
    c.fk('R', 0, FEET['R'][0], FEET['R'][1], SOLE, -62, 20); c.hold('R', 4, heel=6, yaw=-66); c.hold('R', 7, heel=6); c.hold('R', TURN, heel=22, yaw=-58)
    c.events += [(0, 'blade', 1.0), (9, 'sheathe', .8), (11, 'grip', .6)]
    return c


# ------------------------------------------------------------------- HALO: the encore
@clip('halo', *DIVE)
def sig_encore():
    """The perfect line once more, the other way round. She folds, goes over her own shoulder in the air, all blades
    laid back, and out of the tuck one heel comes over the top and down on him. The rest of the leg is the way to
    the floor. The rules begin at frame 5."""
    c = K._airbase('sig_encore', DIVE[2], cells=12, marks=[13], active=(13, 21), dist=1.38, react='hit_heavy', stun=16, cx=.45, note='HALO; frames 0 to 5 are not played, the root belongs to the engine')
    x, z = 1.38 - .20, 1.24; T = 360
    c.k(0, gL=.1, gR=.1)
    c.k(0, hip=(.10, .0, .04), pel=(-12, -4, 0), chest=(-10, -10, 0), head=(-4, -10, 0), hR=cs(.16, .16, .56), hL=cs(.10, .32, -.40), eR=(.2, 1, -.3), eL=(-.6, .9, -.2))
    c.k(5, hip=(.10, .0, .07), pel=(-12, 6, 0), chest=(-10, 18, 0), head=(-4, 18, 0))
    c.k(7, hip=(.06, .0, .16), pel=(-10, 78, 0), chest=(-10, 112, 0), head=(-4, 40, 0))
    c.k(9, hip=(.06, .0, .22), pel=(-8, 182, 0), chest=(-8, 216, 0), head=(-4, 34, 0), m='lin')
    c.k(11, hip=(.12, .0, .14), pel=(-14, 278, 0), chest=(-12, 296, 0), head=(-4, 24, 0), m='lin')
    c.k(13, hip=(.23, .0, .05), pel=(-30, T - 34, 4), chest=(-26, T - 14, 3), head=(-4, 18, 0), m='hit')
    c.k(16, hip=(.25, .0, .05), pel=(-30, T - 18, 4), chest=(-32, T + 10, 3), head=(-4, 24, 0))
    c.k(21, hip=(.24, .0, .0), pel=(-34, T + 4, 0), chest=(-32, T + 28, 0), head=(-5, 24, 0))
    c.k(30, hip=(.0, -.01, .0), pel=(-36, T + 6, 0), chest=(-30, T + 20, 0), head=(-7, 16, 0))
    c.k(0, kfL=1, kfR=1); c.k(10, kfR=1); c.k(11.6, kfR=0); c.k(16.5, kfR=0); c.k(20, kfR=1); c.k(30, kfL=1, kfR=1)
    c.foot['R'] = []; p = -78; A = lambda f, dx, dz, dp, **k: c.fk('R', f, *K.sole_at((x + dx, 0, z + dz), 4, p + dp), 4, p + dp, **k)
    A(0, 0, 0, 0); A(11, -.46, .66, -28); A(12, -.16, .42, -14); A(13, 0, 0, 0, m='hit'); A(14.5, .0, -.10, 4)
    c.legkey('R', 0, -.06, .02, -.84, 70); c.legkey('R', 5, .16, .02, -.56, 60); c.legkey('R', 7, .30, .03, -.30, 60); c.legkey('R', 9, .32, .03, -.26, 60); c.legkey('R', 11, .56, .02, -.16, 20); c.legkey('R', 17, .30, .02, -.60, 24); c.legkey('R', 21, -.13, .02, -.85, 40); c.legkey('R', 30, -.22, .03, -.74, 44)
    c.legkey('L', 0, .10, .02, -.80, 60); c.legkey('L', 5, .20, .02, -.52, 60); c.legkey('L', 7, .31, .03, -.29, 62); c.legkey('L', 9, .30, .03, -.28, 66); c.legkey('L', 11, .22, .04, -.36, 80); c.legkey('L', 13, .12, .05, -.36, 104); c.legkey('L', 17, .16, .05, -.60, 60); c.legkey('L', 21, .29, .04, -.86, 6); c.legkey('L', 30, .30, .04, -.78, 8)
    c.kpole['R'] = [(0, (1, .2, .1), ''), (11, (.8, .1, .9), ''), (16, (.6, .1, .9), ''), (30, (1, .2, .1), '')]
    for s, k in (('L', 1), ('R', 0)):                                      # hands to the shins, then thrown wide
        c.k(5.5, **{'h' + s: cs(.34, .26, -.16), 'e' + s: (-.4, 1, -.5), 'u' + s: (6, 4)}); c.k(7.5, **{'h' + s: cs(.42, .20, -.40), 'e' + s: (-.3, 1, -.3)}); c.k(9.5, **{'h' + s: cs(.40, .24, -.38)})
        c.k(12.5, **{'h' + s: cs(-.02 + .1 * k, .60, .04), 'e' + s: (-.6, 1, .0), 'u' + s: (-8, 8)}); c.k(17, **{'h' + s: cs(-.10 + .1 * k, .58, .02), 'u' + s: (-8, 8)}); c.k(22, **{'h' + s: cs(.12, .58, .04), 'e' + s: (-.4, 1, -.4), 'u' + s: (0, 6)}); c.k(30, **{'h' + s: cs(.18, .56, .02)})
    c.ring(13, 'chest', (0, 2.0, 0), 9, .28)
    K.contact(c, 13, 'soleR', (x, 0, z), 14)
    c.events += [(6, 'turn', 1.0), (13, 'heel', 1.0)]
    return c


REST = 24                                        # ticks on the floor after the encore (landing() in the rules)


@clip('halo')
def sig_encore_land():
    """Down on one knee and three fingers, dead still, the blades folding front to back. She does not hurry: there was
    nothing left to do. Then she straightens in one line, as if a thread pulled her up."""
    c = Clip('sig_encore_land', REST, start=False, cells=8, note='HALO; the floor after the encore, open for all of it')
    c.k(0, **STANCE); c.k(0, hip=(.02, -.01, -.110), pel=(-34, 8, 0), chest=(-30, 20, 0), head=(-6, 22, 0), m='go', **{k: v for k, v in K.FALL.items()})
    c.k(3.4, hip=(.05, -.012, -.535), pel=(-38, 36, 0), chest=(-30, 68, 8), head=(-8, 20, 0), hL=(-.26, .40, -.10), hR=(.20, -.20, -.52), eL=(-.8, 1, .3), eR=(-.4, -1, .2), m='hit')
    c.k(5.2, hip=(.05, -.012, -.525), pel=(-38, 35, 0), chest=(-31, 66, 8), head=(-8, 16, 0), hR=(.20, -.20, -.52), hL=(-.30, .40, -.06))
    c.k(11.5, hip=(.05, -.012, -.530), pel=(-38, 34, 0), chest=(-31, 63, 8), head=(-10, 2, 0), hR=(.20, -.20, -.52), hL=(-.22, .38, -.20), eL=(-.8, 1, .1))
    c.k(17, hip=(.0, -.012, -.230), pel=(-38, 6, 0), chest=(-36, 12, 0), head=(-9, 2, 0), hL=cs(.26, .40, -.34), hR=cs(.18, .40, -.42), eL=(-.4, 1, -.6), eR=(-.5, 1, -.5))
    c.k(20.5, hip=(.0, -.01, -.070), pel=(-34, 1, 0), chest=(-30, 2, 0), head=(-8, 3, 0))
    c.foot['L'], c.foot['R'] = [], []
    c.place('L', 0, heel=20); c.hold('L', 2, heel=0); c.hold('L', 16, heel=0); c.hold('L', REST)
    c.place('R', 0, heel=46); c.hold('R', 2.6, heel=62); c.hold('R', 12, heel=62); c.hold('R', 19, heel=34); c.hold('R', REST)
    c.events += [(0, 'step_L', 1.0), (.6, 'step_R', .8), (4, 'fold', .6)]
    return c


def hook():
    """The exporter gets the timing of the new clips from the rules; also used by the own.py of the robots."""
    import export_clips as X
    old = X.timing
    X.timing = lambda n, *a: dict(kb_startup=TIMING[n][0], kb_active=TIMING[n][1], kb_duration=TIMING[n][2]) if n in TIMING else {} if n in MINE else old(n, *a)
    return X


def main(out):
    X = hook(); X.names = lambda body: list(MINE); X.main(out)
    import report
    report.main(out, os.path.dirname(os.path.abspath(out)))


if __name__ == '__main__':
    if S.BODY != 'volt':                                                   # with his stance and his hands
        sys.path.insert(0, os.path.join(os.environ.get('KB_ROBOTS') or os.path.join(HERE, '../robots'), S.BODY)); import own      # noqa: E401, F401
        MINE = sys.modules['sigs_a'].MINE; TIMING = sys.modules['sigs_a'].TIMING
    main(sys.argv[1])
