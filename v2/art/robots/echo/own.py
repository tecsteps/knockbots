"""ECHO's own clips on top of the shared set, then the shared exporter. Nothing in art/anim is changed; her
stance and her versions of single clips are patched in memory.

    KB_BODY=echo KB_ANIM_WORK=WORK python3 own.py ANIM_COPY OUT.glb [clip ...]

ANIM_COPY is a copy of v2/art/anim with rigs/echo.json dumped from echo.glb. One idea runs through all clips:
two springs that would rather be in the air. She hops in threes, forgets a boot up there, keeps her hands low
because she never needs them, and looks everywhere before she looks at you."""
import inspect
import math
import os
import sys
import numpy as np

anim = os.path.abspath(os.environ.get('KB_ANIM_DIR') or sys.argv[1])          # earclips.py, poses.py and viewer.py import this file
sys.path[:0] = [anim, anim + '/../kit', anim + '/tools']
import styles                                                                     # noqa: E402
styles.STYLES['echo'].update(hip=(-.005, -.010, -.070), pel=(-38, 5, 0), chest=(-33, 10, 0), head=(-9, 2, 3), hL=(.36, .27, -.335), hR=(.24, .33, -.385),
                             eL=(-.55, .9, -.7), eR=(-.70, .9, -.6), tL=10., tR=14., gL=.86, gR=.86, uL=(2, 0), uR=(-2, 0),
                             feet=dict(L=(.215, .105, -10), R=(-.215, -.130, -46)), heel=dict(L=10, R=26))
import solver as S                                                                # noqa: E402
import clips as K                                                                 # noqa: E402
import sigs                                                                       # noqa: E402
from solver import STANCE, FEET, HEELUP, SOLE                                     # noqa: E402

S._STAMP['x'] = [*S._stamp(None), repr(styles.STYLES['echo'])]                      # her stance belongs to the cache key
add, TAU = K._add, 2 * math.pi
sm = lambda x: float(S.smooth(x))
cs = lambda a, b, c: (a, b, c, 1)                                                   # hand in chest space, y outwards
SRC = {}


def patch(mod, name, *pairs):
    """A shared clip with a few numbers changed; fails loudly when the shared text has moved on."""
    t = SRC.setdefault((mod, name), inspect.getsource(getattr(mod, name)))
    for a, b in pairs:
        assert a in t, (name, a)
        t = t.replace(a, b)
    SRC[mod, name] = t
    exec(compile(t, mod.__file__, 'exec'), mod.__dict__)


patch(K, '_upper', ("c.k(9, hip=(.27, .02, -.075)", "c.k(9, hip=(.325, .02, -.055)"), ("pel=(22, -2, 8), chest=(24, 0, 14, 'hit')", "pel=(34, 0, 8), chest=(60, 6, -6, 'hit')"), ("pel=(44, -10, 12), chest=(74, -18, 22)", "pel=(48, -10, 12), chest=(82, -18, 22)"))          # shorter arms: she carries the fist closer

# front kicks: the hip stays far enough behind that the leg arrives stretched, pelvis thrust under it, trunk falling back
patch(K, 'boot_R', ("c.k(12, hip=(hx, .07, -.040), pel=(38, -30, -12), chest=(14, -22, -8)", "c.k(12, hip=(hx + BX, .07, BZ), pel=(44, -46, -12), chest=(18, -42, -9)"),
      ("c.k(14, hip=(hx + .035, .07, -.030), pel=(46, -34, -13), chest=(22, -31, -10)", "c.k(14, hip=(hx + BX + .008, .07, BZ - .004), pel=(50, -50, -13), chest=(24, -48, -11)"),
      ("c.k(17.5, hip=(hx - .02, .06, -.055), pel=(34, -22, -9), chest=(12, -18, -7)", "c.k(17.5, hip=(hx + BX - .02, .06, BZ - .01), pel=(36, -32, -9), chest=(14, -28, -8)"),
      ("c.k(9, hip=(hx * .74, .06, -.090), pel=(-4, -12, -6), chest=(-24, 14, -5)", "c.k(9, hip=(hx * .70, .06, -.085), pel=(-4, -20, -6), chest=(-24, 6, -5)"),
      ("c.k(20.5, hip=(hx * .84,", "c.k(20.5, hip=((hx + BX) * .90,"))
patch(K, 'boot_L', ("c.k(12, hip=(.52, -.01, .160), pel=(-62, -26, 14), chest=(-48, -26, 10)", "c.k(12, hip=(.52 + LX, -.01, .160 + LZ), pel=(-66, -44, 14), chest=(-52, -44, 10)"),
      ("c.k(14, hip=(.545, -.01, .165), pel=(-64, -28, 14), chest=(-50, -29, 10)", "c.k(14, hip=(.527 + LX, -.01, .160 + LZ), pel=(-68, -47, 14), chest=(-54, -49, 10)"),
      ("c.k(18, hip=(.44, -.01, .030)", "c.k(18, hip=(.40, -.01, .030)"))
# her heavy boots need more room when one leg passes the other
patch(K, 'sweep', ("arc(19, 98, .84, .17, -10, -78, 'lin', .52 + lg * .7); arc(21.5, 176, .74, .16, 10, -50, '', .42 + lg * .4)", "arc(19, 98, .92, .24, -10, -74, 'lin', .52 + lg * .7); arc(21.5, 168, .84, .30, 10, -40, '', .42 + lg * .4)"))
# the turn after the vault: the right boot goes round the standing left one first, then the left follows; the shared order crosses the shins
patch(sigs, 'throw_lift_vault',
      ("b.hold('L', 13, yaw=200, heel=30); b.fk('L', 15, .36, -.22, .13, 270, 26); b.fk('L', 17.4, FEET['L'][0], FEET['L'][1], SOLE, 350, 8, m='hit')", "b.hold('L', 13, yaw=200, heel=30); b.hold('L', 17.4, yaw=262, heel=34); b.fk('L', 19.4, .46, .03, .10, 316, 30); b.fk('L', 21.5, FEET['L'][0], FEET['L'][1], SOLE, 350, 8, m='hit')"),
      ("b.hold('R', 17.2, yaw=262, heel=44); b.fk('R', 19.2, .22, .04, .10, 280, 36); b.fk('R', 21.5, FEET['R'][0]", "b.fk('R', 14.8, .22, .17, .13, 236, 36); b.fk('R', 17.4, FEET['R'][0]"),
      ("(17.4, 'step_L', .8), (21.5, 'step_R', .6)", "(17.4, 'step_R', .8), (21.5, 'step_L', .6)"))
K.BX, K.BZ, K.LX, K.LZ = -.130, -.090, -.115, -.07


# ------------------------------------------------------------------ the hop
def arc(f, hops):
    """Height of the soles: hops = [(take-off, landing, height)], a clean parabola each."""
    for a, b, h in hops:
        if a < f < b:
            u = (f - a) / (b - a)
            return 4 * h * u * (1 - u)
    return 0.


def bounce(hops, n, deep=.045, per=None):
    """Height of the hips against the stance: sinks before the take-off, rises with the hop, is caught by the springs and
    rings out once. A dense curve; per = loop length."""
    t = np.arange(n + 1.0); y = np.zeros(n + 1)
    H = [(a + q, b + q, h) for a, b, h in hops for q in ((-n, 0, n) if per else (0,))]
    for a, b, h in H:
        k = (h / .05) ** .5
        y += np.array([arc(x, [(a, b, h)]) for x in t])
        y -= deep * k * np.exp(-((t - (a - 4.2)) / 2.8) ** 2) * (t < a + 3) * .8
        u = np.maximum(t - b, 0)
        y -= deep * k * 1.35 * np.exp(-u / 5.2) * np.sin(u / 2.6) * (t >= b)
    return y


def hopping(c, hops, b, step=2, lag=3.0, per=None, arms=1.0, deep=.045, wave=1.0, until=None):
    """Keys the trunk from the bounce: chest answers late, hands later, as if hung on rubber."""
    n = c.n; y = bounce(hops, n, deep, per); v = np.gradient(y)
    at = lambda a, f: float(np.interp((f % n) if per else f, np.arange(n + 1.), a))
    for f in range(0, (n if per else n + 1) if until is None else until, step):
        z = at(y, f); w = at(v, f - lag); w2 = at(v, f - lag * 1.8)
        c.k(f, hip=add(b['hip'], (0, 0, z)), pel=add(b['pel'], (0, -60 * z * wave, 0)), chest=add(b['chest'], (0, 140 * w * wave, 0)),
            hL=add(b['hL'], (0, .5 * abs(w) * arms, -3.2 * w * arms)), hR=add(b['hR'], (0, -.5 * abs(w2) * arms if len(b['hR']) == 3 else .5 * abs(w2) * arms, -3.2 * w2 * arms)),
            uL=add(b['uL'], (0, 60 * w * arms)), uR=add(b['uR'], (0, 60 * w2 * arms)))
    return y


def leghop(c, s, hops, x=None, y=None, yaw=None, heel=None, step=2, tuck=24, end=None, start=0, per=None):
    """Both boots leave and meet the floor with the hop."""
    q = FEET[s]; x = q[0] if x is None else x; y = q[1] if y is None else y; yaw = q[2] if yaw is None else yaw; heel = HEELUP[s] if heel is None else heel
    n = c.n if end is None else end
    for f in range(start, n + (0 if per else 1), step):
        h = arc(f, hops); e = max([0] + [math.exp(-((f - a) / 2.2) ** 2) for a, _, _ in hops])
        c.fk(s, f, x, y, SOLE + h * (1.0 if s == 'L' else .92), yaw, heel + tuck * max(sm(h / .035), e))


HOP3 = [(8, 20, .085), (26, 38, .092), (44, 60, .155)]
MORE = [(123, 131, .012), (150, 161, .070), (165, 177, .095), (246, 256, .060), (268, 276, .012)]
ALONE, QUIET = (lambda f: sm((f - 56) / 14) * (1 - sm((f - 114) / 9))), (lambda f: sm((f - 188) / 20) * (1 - sm((f - 242) / 5)))


def idle():
    """Hop, hop, hop. After the third one the left boot stays up there. She looks left, looks up, looks around; then she notices, looks
    down at it, and puts it away quickly. Two more hops, louder. Nobody joins in: she stops, sinks a little, taps with her toe, puts a
    hand to her ear and listens whether anybody is still there. Startles, hops, and begins again."""
    n = 288; b = STANCE
    c = S.Clip('idle', n, loop=True, cells=12, note='loop: three hops, lands on the right boot at 60, left boot forgotten until 118; two hops, silence from 188, hand to the ear 204 to 240, startles at 243')
    for ch in c.ch:
        c.ch[ch] = []
    c.k(0, **b)
    hopping(c, HOP3 + MORE, b, per=True, deep=.052)

    def lean(one, **d):
        for ch, v in d.items():
            c.ch[ch] = [(f, tuple(p + one(f) * q * (1 + .10 * math.sin((f - 70) / 5.0)) for p, q in zip(v0, (*v, 0))) + v0[len(v) + 1:], m) for f, v0, m in c.ch[ch]]
    lean(ALONE, hip=(-.085, -.045, .028), pel=(6, -2, 5), chest=(4, -3, -6), hL=(-.03, .09, .10), hR=(.02, -.09, .07))      # both arms out: she balances
    lean(QUIET, hip=(-.020, -.030, -.034), pel=(8, 4, 4), chest=(16, 9, 5), hL=(-.05, -.02, -.03))
    c.ch['hR'] = [q for q in c.ch['hR'] if not 200 < q[0] < 246]; c.ch['uR'] = [q for q in c.ch['uR'] if not 200 < q[0] < 246]
    c.k(211, hR=cs(-.10, .30, .285), uR=(0, 12)); c.k(222, hR=cs(-.118, .298, .304)); c.k(234, hR=cs(-.105, .30, .300)); c.k(240, hR=cs(-.11, .30, .300), uR=(0, 12)); c.k(204, eR=(-.70, .9, -.6), gR=.86, tR=14.); c.k(211, eR=(-1.3, 1.5, -.55), gR=.15, tR=60.); c.k(240, eR=(-1.3, 1.5, -.55), gR=.15, tR=60.); c.k(248, eR=(-.70, .9, -.6), gR=.86, tR=14.)
    a, p, r = b['head']
    for f, *v in ((0, 0, 0, 0), (12, 2, 0, 0), (20, 26, -3, 4), (38, 26, -3, 4), (46, -4, 0, 0), (60, -6, 2, 0), (72, 30, -12, 9), (86, 32, -12, 10), (93, -34, -6, -8), (103, -34, -6, -8), (108, 6, 24, 4), (116, 6, 27, 4), (124, 0, -5, 0), (148, 0, 0, 0), (164, -8, -4, -6), (180, 0, 0, 0),
                   (194, 2, 6, 2), (208, -14, 3, 15), (222, -16, 1, 18), (228, -4, 3, 13), (238, -4, 4, 14), (243, 6, -12, -3), (254, 2, -2, 0), (266, 0, 0, 0)):
        c.k(f, head=(a + v[0], p + v[1], r + v[2]))
    hops = HOP3 + MORE; leghop(c, 'R', hops, per=True)
    q = FEET['L']; c.foot['L'] = []; two = [h for h in MORE if h[0] > 140]
    for f in [*range(0, 56, 2), *range(142, n, 2)]:
        h = arc(f, hops); e = max(math.exp(-((f - g[0]) / 2.2) ** 2) for g in HOP3 + two)
        c.fk('L', f, q[0], q[1], SOLE + h, q[2], HEELUP['L'] + 24 * max(sm(h / .035), e))
    for f in (199, 207, 215):                                                        # the toe stays, the heel taps: is this thing on?
        for d, u in ((-3, 0), (-1, 24), (1, 26), (3, 0)):
            g = 2 * round((f + d) / 2); c.fk('L', g, q[0], q[1], SOLE, q[2], HEELUP['L'] + u)
    for f, x, yy, z, pit in ((58, .20, .105, .135, 26), (66, .17, .110, .195, 30), (78, .185, .112, .170, 22), (90, .170, .112, .200, 28), (102, .185, .112, .172, 22), (109, .178, .112, .180, 24), (115, .20, .108, .130, 16)):
        c.fk('L', f, x, yy, SOLE + z, q[2] + 6, pit)
    c.fk('L', 121, q[0], q[1], SOLE, q[2], HEELUP['L'], m='hit')
    for f in (126, 134):
        c.fk('L', f, q[0], q[1], SOLE, q[2], HEELUP['L'])
    c.events += [(20, 'step_R', .3), (38, 'step_R', .3), (60, 'step_R', .5), (121, 'step_L', .5), (161, 'step_R', .3), (177, 'step_R', .4), (256, 'step_R', .3)]
    return c


def hurt():
    """Idle under 35 % health, same clock. The springs give little: two small hops and one that hardly comes off, the landing goes too deep;
    one hand holds the ribs, the other hangs. Boots go where those of idle go."""
    c = idle(); n = c.n; c.name = 'hurt_idle'; b = dict(STANCE, hip=(-.040, -.012, -.150), pel=(-40, 13, 3), chest=(-30, 32, 6), head=(-9, 26, 7), hL=cs(.17, .13, -.36), hR=cs(.20, .31, -.53))
    y = bounce([(a, q, h * (.42 if h < .1 else .30)) for a, q, h in HOP3 + MORE], n, .075, True); v = np.gradient(y); at = lambda a, f: float(a[f % n]); eL, eR = (-.5, 1, -.35), (-.7, .9, -.4)
    for ch in ('hip', 'pel', 'chest', 'head', 'hL', 'hR', 'eL', 'eR', 'uL', 'uR', 'gL', 'gR', 'tL', 'tR'):
        c.ch[ch] = []
    for f in range(0, n, 2):
        z, w = at(y, f), at(v, f - 3); s = math.sin(TAU * f / 48); one, quiet = ALONE(f), QUIET(f); tremble = one * math.sin(TAU * (f - 60) / 14); sag = .055 * sum(math.exp(-((f - a) / 4.5) ** 2) for a in (65, 181, 260))
        c.k(f, hip=add(b['hip'], (-.06 * one + .006 * tremble, -.04 * one + .010 * tremble, z - sag - .035 * quiet + .006 * s)), pel=add(b['pel'], (0, 120 * sag, 4 * one + 3 * tremble)), chest=add(b['chest'], (0, 110 * w + 210 * sag + 2.5 * s + 6 * quiet, -5 * one - 4.5 * tremble)),
            head=add(b['head'], (10 * one, 150 * sag + 4 * s + 6 * quiet, 7 * quiet + 3 * tremble)), hL=add(b['hL'], (0, 0, -.8 * w + .008 * s)), hR=add(b['hR'], (0, 1.2 * abs(w) + .16 * one, -2.6 * w + .10 * one)))
    c.k(0, eL=eL, eR=eR, uL=(4, -4), uR=(-2, -6), gL=.45, gR=.5, tL=20., tR=20.)
    return c


def walk(name, d):
    """She does not walk, she skips: one boot on the floor for eight frames, five frames of air, the other boot."""
    n = 26; v = .054 if d > 0 else -.051
    c = S.Clip(name, n, lambda f: v * f, loop=True, start=False, end=False, cells=12, track=True, note='loop, root ' + f'{v:+.3f} m per frame; in the air at 9 to 13 and 22 to 26', speed=abs(v))
    w = {'L': .100, 'R': -.118}; T = 8.5; a0 = (.255 if d > 0 else -.215)
    plant = lambda t: a0 - v * t
    for s, ph in (('L', 0), ('R', 13)):
        yaw = -4 if s == 'L' else -18; out = .022 if s == 'L' else -.022

        def key(f, x, z, pit, m=''):
            g = f % n
            c.foot[s].append((g, (x + v * g, w[s] + out * min(1, (z - SOLE) / .12), z, yaw, pit, 0), m))
        if d > 0:
            key(ph, a0, SOLE, 8, 'hit'); key(ph + 2.5, plant(2.5), SOLE, 4); key(ph + 6, plant(6), SOLE, 16); key(ph + T, plant(T), SOLE, 46, 'go')
            key(ph + 13, S.np.interp(.24, (0, 1), (plant(T), a0)), SOLE + .165, 74); key(ph + 18.5, float(np.interp(.74, (0, 1), (plant(T), a0))), SOLE + .175, 34); key(ph + 23.5, a0 + .03, SOLE + .065, 6)
        else:
            key(ph, a0, SOLE, 34, 'hit'); key(ph + 3, plant(3), SOLE, 16); key(ph + 6, plant(6), SOLE, 12); key(ph + T, plant(T), SOLE, 24, 'go')
            key(ph + 13, float(np.interp(.25, (0, 1), (plant(T), a0))), SOLE + .115, 40); key(ph + 18.5, float(np.interp(.75, (0, 1), (plant(T), a0))), SOLE + .125, 40); key(ph + 23.5, a0 - .02, SOLE + .050, 36)
        c.foot[s].sort(key=lambda k: k[0])
        c.events += [(ph % n, f'step_{s}', .6)]
    B = STANCE
    for f in range(0, n, 2):
        p = TAU * f / n; q = 2 * p                                                   # lowest 3.5 frames after touch-down, highest in mid-air
        up = -math.cos(q - 1.65); la = -math.cos(q - 2.9); lb = -math.cos(q - 3.4)
        c.k(f, hip=((.02 if d > 0 else -.02), .020 * math.sin(p - .3), -.085 + .048 * up), pel=(-31 - 15 * d * math.cos(p), (9 if d > 0 else -1) - 2.5 * up, 5 * math.sin(p - .2)),
            chest=(-31 + 13 * d * math.cos(p - .45), (17 if d > 0 else 3) - 3.5 * la, -5 * math.sin(p - .7)), head=(-8 + 2 * math.cos(p - .6), (3 if d > 0 else 2) + 2.2 * la, 4 * math.sin(p - .4)),
            hL=add(B['hL'], (.085 * d * math.cos(p - 1.0), .02, .012 - .040 * la)), hR=add(B['hR'], (-.085 * d * math.cos(p - 1.1), -.02, .012 - .040 * lb)),
            uL=(3 + 5 * d * math.cos(p - .7), 1 - 6 * la), uR=(1 - 5 * d * math.cos(p - .8), 1 - 6 * lb))
    for ch in ('eL', 'eR', 'tL', 'tR', 'bL', 'bR', 'gL', 'gR', 'kL', 'kR', 'kfL', 'kfR', 'nL', 'nR', 'jaw', 'loose'):
        c.k(0, **{ch: STANCE[ch]})
    return c


# ------------------------------------------------------------------ struck
def flung(c, *hops, x=None):
    """A blow takes her off both boots: she rides it backwards in hops. hops: (take-off, landing, height), clip frames."""
    for s in 'LR':
        q = FEET[s]; o = .8 if s == 'L' else 0; at = lambda f: min(f, c.n)
        for i, (a, b, h) in enumerate(hops):
            end = c.n if i == len(hops) - 1 else b; dx = (x or (0,) * len(hops))[i]
            c.hold(s, a + o, heel=HEELUP[s] + 26); c.fk(s, (a + b) / 2 + o, q[0] + dx, q[1] * 1.15, SOLE + h, q[2], HEELUP[s] + 40, ref=end if i else b); c.fk(s, b + o, q[0] + dx, q[1], SOLE, q[2], HEELUP[s] + 10, ref=end, m='hit'); c.hold(s, at(b + o + 2.5), heel=HEELUP[s] + 2)
        c.hold(s, c.n, heel=HEELUP[s])
    c.events += [(b, 'step_' + 'RL'[i % 2], .5 + 4 * h) for i, (a, b, h) in enumerate(hops)]


BACK = dict(eL=(-.5, .9, -.7), eR=(-.6, .9, -.6))


def hit_high():
    """A blow to the jaw: the head goes, the waist springs let the trunk whip after it, both boots leave the floor. She lands,
    sinks, comes up too far, and hops into place as if it had been a ride."""
    c = K._react('hit_high', 'hit_by_jab', 11); B = STANCE
    c.k(0, hip=(-.040, -.012, -.105), pel=(-33, 1, -3), chest=(-14, 0, 9), head=(26, -18, 20), hL=cs(.40, .28, -.18), hR=cs(.30, .34, -.20), jaw=8, eL=(-.3, 1, -.5), eR=(-.4, 1, -.5))
    c.k(2.6, head=(50, -46, 32)); c.k(3.8, chest=(6, -40, 16), hip=(-.13, -.02, -.015)); c.k(5, pel=(-22, -16, -6)); c.k(6, hL=cs(.36, .56, .14), hR=cs(.26, .62, .16), uL=(6, 12), uR=(6, 12), gL=.2, gR=.2, eL=(-.2, 1, -.3), eR=(-.2, 1, -.3))
    c.k(7.4, head=(36, -30, 20), chest=(-4, -26, 8)); c.k(11.4, hip=(-.13, -.02, -.215), pel=(-35, 14, 1), chest=(-26, 34, 2)); c.k(13, head=(-4, 40, -4), hL=cs(.42, .30, -.50), hR=cs(.32, .34, -.52), uL=(0, -8), uR=(0, -8), jaw=0)
    c.k(17.4, hip=(-.06, -.012, -.010), pel=(-39, -2, 0), chest=(-34, -9, -3)); c.k(19.4, head=(-10, -16, -4), hL=cs(.34, .46, -.12), hR=cs(.24, .50, -.14), uL=(4, 6), uR=(4, 6)); c.k(23.4, hip=(-.02, -.01, -.125), pel=(-38, 9, 0), chest=(-33, 23, 0)); c.k(25, head=(-9, 12, 3), hL=cs(.36, .30, -.42), hR=cs(.25, .34, -.46), gL=.86, gR=.86, **BACK)
    flung(c, (1.4, 10, .085), (14.6, 21.5, .050)); c.k(27, loose=1); c.ring(1, 'head', (4, -6, 6), 7, .16); return c


def hit_mid():
    """A blow to the body folds her round it like a dropped ball: knees up, both arms forward; she bounces off the floor twice."""
    c = K._react('hit_mid', 'hit_by_low', 11)
    c.k(0, hip=(-.070, -.012, -.115), pel=(-41, 24, 0), chest=(-31, 42, 2), head=(-7, 10, 0), hL=cs(.52, .22, -.20), hR=cs(.42, .26, -.22), jaw=8)
    c.k(3, hip=(-.20, -.02, -.020), pel=(-43, 42, 0)); c.k(4, chest=(-28, 70, 3)); c.k(5, head=(-5, 26, 6), hL=cs(.60, .26, -.02), hR=cs(.54, .30, -.04), eL=(-.1, 1, -.5), eR=(-.1, 1, -.5), uL=(16, 2), uR=(16, 2), gL=.2, gR=.2, jaw=10)
    c.k(10.8, hip=(-.15, -.02, -.235), pel=(-41, 30, 0), chest=(-34, 62, 0), head=(-8, 48, -3)); c.k(13, hL=cs(.36, .24, -.52), hR=cs(.30, .28, -.54), jaw=0, uL=(2, -8), uR=(2, -8))
    c.k(17, hip=(-.05, -.012, -.005), pel=(-39, -3, 0), chest=(-34, -6, 0), head=(-10, -12, 5)); c.k(18.6, hL=cs(.36, .46, -.10), hR=cs(.26, .50, -.12), uL=(4, 6), uR=(4, 6)); c.k(23, hip=(-.02, -.01, -.130), pel=(-38, 10, 0), chest=(-33, 25, 0), head=(-9, 10, 3)); c.k(25, hL=cs(.36, .30, -.43), hR=cs(.25, .34, -.46), gL=.86, gR=.86, **BACK)
    flung(c, (1.2, 9.6, .10), (14, 21, .050)); c.k(27, loose=1); c.ring(10, 'chest', (0, 5, 0), 7, .16); return c


def hit_low():
    """The lead boot is kicked away. No matter, she has another one: two hops on the right leg, arms out, and the left comes back."""
    c = K._react('hit_low', 'hit_by_low', 11); q, r = FEET['L'], FEET['R']
    c.k(0, hip=(-.03, -.03, -.115), pel=(-42, 8, 12), chest=(-32, 20, 2), head=(-6, 20, -2), hL=cs(.40, .34, -.18), hR=cs(.28, .42, -.14), jaw=5)
    c.k(4, hip=(-.12, -.10, -.070), pel=(-34, 0, 17), chest=(-28, 12, -16), head=(-4, 24, -10), hL=cs(.26, .66, .10), hR=cs(.16, .68, -.12), eL=(-.2, 1, -.3), eR=(-.2, 1, -.3), uL=(0, 14), uR=(0, 6), gL=.2, gR=.2)
    c.k(9.5, hip=(-.15, -.10, -.200), pel=(-35, 10, 10), chest=(-30, 30, -4)); c.k(11, head=(-8, 34, 4), hL=cs(.30, .62, -.24), hR=cs(.18, .62, .06), jaw=0); c.k(14.5, hip=(-.12, -.08, -.045), chest=(-32, 0, -9)); c.k(19.5, hip=(-.08, -.05, -.150), pel=(-37, 9, 4), chest=(-33, 24, -2), head=(-9, 14, 0), hL=cs(.34, .46, -.30), hR=cs(.22, .48, -.28)); c.k(25, hip=(-.02, -.01, -.085), hL=cs(.36, .30, -.38), hR=cs(.25, .34, -.42), gL=.86, gR=.86, **BACK)
    c.fk('L', 0, q[0] - .05, q[1] + .06, SOLE + .04, 6, -8, 8); c.fk('L', 3.6, q[0] + .02, q[1] + .20, SOLE + .24, 24, -6, 14); c.fk('L', 10, q[0] - .02, q[1] + .12, SOLE + .17, 14, 26, 6); c.fk('L', 16, q[0], q[1] + .04, SOLE + .18, 0, 34, ref=30); c.fk('L', 21.5, q[0], q[1], SOLE, q[2], HEELUP['L'] + 6, ref=30, m='hit'); c.hold('L', 30, heel=HEELUP['L'])
    c.hold('R', 1.2, heel=44); c.fk('R', 5, r[0] + .10, r[1] * .7, SOLE + .065, r[2], 56, ref=9); c.fk('R', 9, r[0] + .12, r[1] * .6, SOLE, r[2], 28, ref=9, m='hit'); c.hold('R', 12, heel=24); c.fk('R', 15.4, r[0] + .06, r[1] * .8, SOLE + .055, r[2], 52, ref=30); c.fk('R', 19.4, r[0], r[1], SOLE, r[2], HEELUP['R'] + 10, ref=30, m='hit'); c.hold('R', 30, heel=HEELUP['R'])
    c.events += [(9, 'step_R', .8), (19.4, 'step_R', .5), (21.5, 'step_L', .5)]; c.k(27, loose=1); return c


def hit_heavy():
    """Boot or signature in the chest: shot off like a stone over water. Three hops backwards, each one shorter, arms like windmills;
    the last landing goes deep into the springs, and they throw her up again."""
    c = K._react('hit_heavy', 'hit_by_boot', 19)
    c.k(0, hip=(-.08, -.01, -.110), pel=(-35, 6, 0), chest=(-28, 4, 3), head=(-6, 26, 4), hL=cs(.60, .28, -.10), hR=cs(.50, .32, -.12), eL=(-.1, 1, -.7), eR=(-.2, 1, -.7), jaw=9, uL=(12, 2), uR=(12, 2))
    c.k(2.2, chest=(-20, -30, 6), head=(-4, 42, 5), hL=cs(.68, .28, .10), hR=cs(.62, .32, .08), gL=.15, gR=.15); c.k(3.4, hip=(-.24, -.02, .010)); c.k(4.4, pel=(-28, -30, -3))
    c.k(5.6, chest=(-12, -52, 8), head=(2, -28, 10)); c.k(6.6, hL=cs(.36, .60, .34), hR=cs(.50, .54, .10), eL=(-.1, 1, .0), eR=(-.1, 1, -.2), uL=(6, 16), uR=(6, 12)); c.k(8.6, hip=(-.24, -.02, -.135), pel=(-31, -10, -1), chest=(-18, -22, 3)); c.k(9.4, head=(6, -44, 8), hL=cs(.02, .72, .24), hR=cs(.30, .62, .36))
    c.k(12, hip=(-.21, -.02, -.020), chest=(-26, -6, -5), pel=(-33, -6, 2), head=(0, 0, -4), hL=cs(.10, .66, -.22), hR=cs(.00, .74, .22)); c.k(15, hip=(-.17, -.02, -.150), hL=cs(.44, .52, -.16), hR=cs(.06, .66, -.24)); c.k(16.5, chest=(-32, 16, 2), pel=(-37, 6, 0), head=(-8, 22, 4), hL=cs(.38, .56, .14), hR=cs(.42, .50, -.18))
    c.k(20.6, hip=(-.08, -.014, -.265), pel=(-40, 18, 0), chest=(-36, 42, 0)); c.k(21.8, head=(-10, 36, 0), hL=cs(.36, .34, -.52), hR=cs(.26, .38, -.54), jaw=0, uL=(0, -8), uR=(0, -8)); c.k(25.4, hip=(-.02, -.01, -.030), pel=(-38, 1, 0), chest=(-33, 0, 0), head=(-9, -4, 3), hL=cs(.36, .38, -.20), hR=cs(.25, .42, -.24), gL=.86, gR=.86, uL=(3, 3), uR=(3, 3), **BACK)
    flung(c, (.8, 7.6, .11), (9.6, 14, .055), (15.6, 19.2, .035)); c.k(27, loose=1); c.ring(1, 'head', (0, -6, 4), 8, .18); return c


TUCK = dict(L=(.30, .05, -.36, 40), R=(.24, .05, -.40, 56))


def intro():
    """Comes in with a somersault, lands too far on the other side, arms like windmills, looks round, hops back
    onto the spot as if nothing had happened."""
    c = S.Clip('intro', 70, start=False, cells=12, note='somersault in from 1.5 m behind, touches down 0.4 m too far at 25, hops back 40 to 51; ends in idle frame 0', cz=1.15)
    B = STANCE; T = -360
    x = lambda f: -1.55 + 1.93 * min(1, f / 25)
    z = lambda f: .10 + .75 * 4 * (f / 25) * (1 - f / 25) + .28 * (1 - f / 25)
    for f in range(0, 25, 3):
        u = f / 25; p = T * (1 - sm(u * 1.02)) if f else T
        t = math.sin(math.pi * min(1, u * 1.05)) ** .6
        c.k(f, hip=(x(f), -.01, z(f)), pel=(-36, p + 10 * t, 0), chest=(-34, p + 34 * t, 0), head=(-8, p + 34 * t, 0), hL=cs(.34 - .06 * t, .26 - .06 * t, -.20 - .20 * t), hR=cs(.34 - .06 * t, .28 - .06 * t, -.22 - .20 * t))
        for s in 'LR':
            q = TUCK[s]; e = 1 - t; c.legkey(s, f, q[0] - .12 * e, q[1], q[2] - .36 * e, q[3] - 24 * e)
    c.k(0, eL=(-.4, .9, -.5), eR=(-.4, .9, -.5), gL=.6, gR=.6)
    c.k(25, hip=(.40, -.01, -.06), pel=(-36, 6, 0), chest=(-34, 16, 0), head=(-8, 4, 0), hL=cs(.36, .40, .02), hR=cs(.32, .44, .02))
    c.k(28.5, hip=(.44, -.01, -.30), pel=(-37, 18, 0), chest=(-34, 40, 0), head=(-8, 14, 0), hL=cs(.44, .44, -.10), hR=cs(.40, .48, -.12))
    c.k(33, hip=(.53, -.01, -.06), pel=(-38, 12, 3), chest=(-36, 26, 4), head=(-8, 18, 0), hL=cs(.10, .56, .30), hR=cs(.42, .52, .16), eL=(-.2, .9, -.3), eR=(-.2, .9, -.3), gL=.1, gR=.1)
    c.k(37, hip=(.49, -.01, -.03), pel=(-38, 2, -2), chest=(-35, 4, -4), head=(-8, 6, 0), hL=cs(.40, .54, .20), hR=cs(.08, .56, .28))
    c.k(41, hip=(.43, -.01, -.13), pel=(-38, 4, 0), chest=(-34, 14, 0), head=(26, -2, 8), hL=cs(.34, .44, -.12), hR=cs(.24, .46, -.10))
    c.k(46, hip=(.20, -.01, .055), pel=(-38, -2, 0), chest=(-34, 4, 0), head=(20, 0, 6), hL=cs(.32, .42, .02), hR=cs(.24, .44, .0), gL=.5, gR=.5)
    c.k(52.5, hip=(.0, -.01, -.155), pel=(-38, 9, 0), chest=(-33, 21, 0), head=(-6, 2, 0), hL=cs(.36, .34, -.42), hR=cs(.26, .38, -.46), eL=B['eL'], eR=B['eR'])
    c.k(58.5, hip=add(B['hip'], (0, 0, .024)), pel=(-38, 3, 0), chest=(-33, 6, 0), head=(-9, 0, 0), gL=B['gL'], gR=B['gR']); c.k(64, hip=add(B['hip'], (0, 0, -.010)), chest=(-33, 11.5, 0))
    for s in 'LR':
        q = FEET[s]; c.foot[s] = []; o = .015 if s == 'L' else -.01
        c.fk(s, 0, -1.5, q[1], SOLE + .5, q[2], 40); c.fk(s, 21, q[0] + .37, q[1], SOLE + .12, q[2], 20); c.fk(s, 25, q[0] + .40, q[1], SOLE, q[2], 14, m='hit'); c.hold(s, 30, heel=8); c.hold(s, 33.5, heel=44 if s == 'L' else 52); c.hold(s, 38, heel=12); c.hold(s, 41.5, heel=34)
        c.fk(s, 46, q[0] + .20, q[1], SOLE + .125 + o, q[2], 44); c.fk(s, 51, q[0], q[1], SOLE, q[2], HEELUP[s] + 6, m='hit'); c.hold(s, 56, heel=HEELUP[s]); c.hold(s, 70)
        c.k(0, **{'kf' + s: 1}); c.k(17, **{'kf' + s: 1}); c.k(24, **{'kf' + s: 0}); c.k(70, **{'kf' + s: 0})
    c.events += [(25, 'step_L', 1.0), (25, 'step_R', 1.0), (51, 'step_L', .5), (51, 'step_R', .5)]
    return c


WIN_A = dict(STANCE, hip=(.0, -.01, -.012), pel=(-30, 2, 3), chest=(-24, 6, -2), head=(2, 12, 12), hL=cs(.27, .115, -.29), hR=cs(.27, .135, -.31), eL=(-.4, 1, -.55), eR=(-.4, 1, -.55), tL=(50,), tR=(50,), gL=(.30,), gR=(.30,), uL=(6, 2), uR=(6, 2))
FA = dict(L=(.075, .095, -6), R=(-.085, -.105, -34))


def win_a():
    """Jumps, claps over her head, jumps, claps. Then it gets quiet. She stops with her hands still together, tilts
    the head and looks at the one on the floor, both ears up."""
    c = S.Clip('win_a', 150, end=False, cells=12, note='claps at 33, 57 and 72, quiet from 84; holds the last frame', cz=1.3)
    b = dict(STANCE, hip=(.0, -.01, -.030), pel=(-46, 0, 0), chest=(-48, 0, 0), head=(-30, -6, 0), hL=cs(.20, .42, -.20), hR=cs(.20, .42, -.20), uL=(2, 4), uR=(2, 4))
    J = [(23, 43, .20), (52, 72 - 6, .16)]; y = bounce(J, 150, .060)
    c.k(10, hip=(.0, -.01, -.075), pel=(-42, 4, 0), chest=(-42, 8, 0), head=(-20, 4, 0))
    for f in range(14, 80, 2):
        z = float(y[f]); c.k(f, hip=add(b['hip'], (0, 0, z)), pel=add(b['pel'], (0, -30 * z, 0)), chest=add(b['chest'], (0, -34 * z + 220 * float(np.gradient(y)[f - 3]), 0)))
    c.k(24, head=(-34, -10, 0)); c.k(44, head=(-52, -4, 8)); c.k(58, head=(-52, -10, -6)); c.k(72, head=(-46, 0, 0))
    up = lambda o, h=.52: dict(hL=cs(.20, o, h), hR=cs(.20, o, h), eL=(-.1, 1, -.1), eR=(-.1, 1, -.1), tL=70, tR=70, uL=(2, 20), uR=(2, 20), gL=.0, gR=.0)
    low_ = dict(hL=cs(.12, .52, -.26), hR=cs(.12, .52, -.26), uL=(0, 0), uR=(0, 0))
    c.k(19, **low_); c.k(28, **up(.34, .40)); c.k(33, 'hit', **up(.055)); c.k(36, **up(.12, .50)); c.k(46, **low_); c.k(52, **up(.36, .36)); c.k(57, 'hit', **up(.055)); c.k(60, **up(.13, .49))
    c.k(66, hL=cs(.34, .30, .0), hR=cs(.34, .30, .0), uL=(6, 4), uR=(6, 4), eL=(-.3, 1, -.5), eR=(-.3, 1, -.5)); c.k(72, 'hit', hL=cs(.36, .055, -.12), hR=cs(.36, .055, -.12))
    c.k(77, hL=cs(.36, .10, -.12), hR=cs(.36, .10, -.12)); c.k(82, hL=cs(.36, .062, -.13), hR=cs(.36, .062, -.13))
    c.k(84, hip=(.0, -.01, -.030), pel=(-42, 1, 0), chest=(-42, 3, 0)); c.k(92, head=(-38, -2, 0)); c.k(104, head=(0, 11, 2)); c.k(116, head=WIN_A['head'])
    c.k(100, pel=(-38, 1, 0), chest=(-38, 2, 0), hip=(.0, -.01, -.022)); c.k(118, **{k: v for k, v in WIN_A.items() if k not in ('head',)}); c.k(150, **WIN_A)
    for s in 'LR':
        q = FA[s]; c.step(s, 6 if s == 'R' else 13, 13 if s == 'R' else 20, x=q[0], y=q[1], yaw=q[2] - 14, ref=0, lift=.04, heel=10, land='ball', peel=30)
        for a, d, h in J:
            c.hold(s, a, heel=52); X = q[0]; c.fk(s, (a + d) / 2, X, q[1] * 1.1, SOLE + h, q[2] - 14, 66 if s == 'L' else 58); c.fk(s, d, X, q[1], SOLE, q[2] - 14, 26, m='hit'); c.hold(s, d + 4, heel=10)
        c.hold(s, 150, heel=6)
    c.events += [(33, 'clap', 1.0), (43, 'step_L', .7), (57, 'clap', 1.0), (66, 'step_R', .7), (72, 'clap', .5)]
    return c


WIN_B = dict(STANCE, hip=(-.02, .0, -.030), pel=(150, 20, 0), chest=(140, 26, -4), head=(68, -4, -10), hL=cs(.10, .37, -.47), hR=cs(.10, .37, -.47), eL=(-.5, 1, .1), eR=(-.5, 1, .1), tL=(30,), tR=(30,), gL=(.5,), gR=(.5,), uL=(-4, 4), uR=(-4, 4))
FB = dict(R=(.05, .03, 158))
HEEL = (-.38, .062, -.47, 98)


def win_b():
    """Turns round with a hop, bends forward and waves the heel spring at the loser, looking back over the shoulder."""
    c = S.Clip('win_b', 150, end=False, cells=12, note='turns with a hop 18 to 38, heel up from 58, waves to the end; holds the last frame', cz=1.06)
    J = [(18, 38, .13)]; y = bounce(J, 150, .055)
    for f in range(4, 54, 2):
        u = sm((f - 17) / 22); z = float(y[f])
        c.k(f, hip=(-.005 * (1 - u), -.01 * (1 - u), -.070 + .035 * u + z), pel=(-38 + 188 * u, 5 - 4 * u, 0), chest=(-33 + 180 * sm((f - 15) / 23), 10 - 6 * u, 0))
        c.k(f, head=(-9 + 166 * sm((f - 13) / 22), 2, 0))
    c.k(12, hL=cs(.30, .30, -.38), hR=cs(.10, .50, -.30)); c.k(28, hL=cs(.10, .56, -.10), hR=cs(.26, .46, -.12), gL=.4, gR=.4); c.k(42, hL=cs(.20, .42, -.36), hR=cs(.20, .42, -.36), eL=WIN_B['eL'], eR=WIN_B['eR'])
    over = {k: v for k, v in WIN_B.items() if k not in ('head',)}
    c.k(62, **over); c.k(58, head=(100, 0, -4)); c.k(68, head=WIN_B['head'])
    for f in range(72, 150, 6):
        w = math.sin(TAU * (f - 72) / 24); c.k(f, pel=add(WIN_B['pel'], (5 * w, 0, 3 * w)), chest=add(WIN_B['chest'], (-3 * w, 0, -2 * w)), hip=add(WIN_B['hip'], (0, .012 * w, .008 * abs(w))))
    for f, *v in ((112, 0, 0, 0), (118, 62, 14, 6), (128, 62, 14, 6), (136, 0, 0, 0), (150, 0, 0, 0)):
        c.k(f, head=add(WIN_B['head'], v))
    c.k(150, **WIN_B)
    c.hold('R', 18, heel=54); c.fk('R', 24, -.12, -.13, SOLE + .09, 20, 50); c.fk('R', 28, -.10, -.02, SOLE + .12, 60, 60); c.fk('R', 33, .02, .10, SOLE + .08, 118, 50); c.fk('R', 38, *FB['R'][:2], SOLE, FB['R'][2], 24, m='hit'); c.hold('R', 44, heel=10); c.hold('R', 150, heel=4)
    c.hold('L', 18, heel=54); c.fk('L', 24, .16, .10, SOLE + .09, 26, 50); c.fk('L', 28, .14, .02, SOLE + .13, 70, 60); c.fk('L', 33, .06, -.11, SOLE + .08, 128, 50); c.fk('L', 38, -.02, -.17, SOLE, 168, 24, m='hit'); c.hold('L', 46, heel=20); c.hold('L', 52, heel=50); c.fk('L', 60, .10, -.16, SOLE + .30, 168, 80); c.fk('L', 150, .10, -.16, SOLE + .4, 168, 90)
    c.k(0, kfL=0); c.k(52, kfL=0); c.k(62, kfL=1); c.k(150, kfL=1)
    c.legkey('L', 0, *HEEL); c.legkey('L', 66, *HEEL)
    for f in range(72, 150, 6):
        w = math.sin(TAU * (f - 72) / 24); c.legkey('L', f, HEEL[0] - .02 * abs(w), HEEL[1] + .070 * w, HEEL[2] + .02 * abs(w), HEEL[3])
    c.legkey('L', 150, *HEEL)
    c.events += [(38, 'step_L', .8), (38, 'step_R', .8), (72, 'taunt', 1.0)]
    return c


def hold(name, b, src):
    """Behind a win: (a) quiet, one small look, (b) the heel keeps waving."""
    n = 120; c = S.Clip(name, n, loop=True, start=False, end=False, cells=12, note='loop after ' + name[:5], cz=1.12)
    c.k(0, **b); a = name[4] == 'a'; s_, _ = K.solved(src)
    for f in range(0, n, 6):
        w = math.sin(TAU * f / (40 if a else 24)); c.k(f, hip=add(b['hip'], (0, 0 if a else .012 * w, (.004 * w) if a else .008 * abs(w))), chest=add(b['chest'], (0, .8 * w, 0) if a else (-3 * w, 0, -2 * w)))
        if not a:
            c.k(f, pel=add(b['pel'], (5 * w, 0, 3 * w))); c.legkey('L', f, HEEL[0] - .02 * abs(w), HEEL[1] + .070 * w, HEEL[2] + .02 * abs(w), HEEL[3])
    for f, *v in ((0, 0, 0, 0), (40, 0, 0, 0), (50, -3, 3, -22), (84, -3, 3, -22), (96, 0, 0, 0)) if a else ((0, 0, 0, 0), (50, 0, 0, 0), (58, 62, 14, 6), (78, 62, 14, 6), (90, 0, 0, 0)):
        c.k(f, head=add(b['head'], v))
    for s in 'LR':
        c.foot[s] = [(0, max(s_.foot[s], key=lambda q: q[0])[1], '')]
    return c


def select():
    """On the turntable: hops in threes, turns the head after every sound but you, boxes twice into the air with the
    toe of the forgotten boot, notices you last."""
    n = 180; c = S.Clip('select', n, loop=True, start=False, end=False, cells=12, note='loop, hops at 10, 30, 50; left boot in the air 66 to 150')
    b = dict(STANCE, hip=(-.02, -.01, -.040), pel=(-26, 2, 0), chest=(-20, 5, 0), head=(-8, 0, 0))
    J = [(10, 24, .055), (30, 44, .055), (50, 68, .10), (156, 165, .016)]
    c.k(0, **b); hopping(c, J, b, step=3, per=True)
    one = lambda f: sm((f - 60) / 16) * (1 - sm((f - 144) / 10))
    for ch, d in (('hip', (-.055, -.055, .010)), ('pel', (4, -2, 5)), ('chest', (6, -3, -6)), ('hL', (-.04, .06, .06)), ('hR', (.0, -.06, .06))):
        c.ch[ch] = [(f, tuple(p + one(f) * q * (1 + .12 * math.sin((f - 70) / 6.)) for p, q in zip(v, d)), m) for f, v, m in c.ch[ch]]
    leghop(c, 'R', J, x=-.12, y=-.115, step=3, per=True)
    for f in range(0, 60, 3):
        h = arc(f, J); e = max(math.exp(-((f - g[0]) / 2.2) ** 2) for g in J[:3]); c.fk('L', f, .14, .11, SOLE + h, -6, 10 + 24 * max(sm(h / .035), e))
    for f, x, z, p in ((66, .15, .15, 26), (78, .16, .20, 30), (88, .13, .17, 34), (94, .30, .24, -16), (100, .16, .17, 24), (106, .31, .25, -16), (113, .16, .18, 26), (128, .15, .20, 30), (142, .15, .17, 24), (149, .14, .10, 16)):
        c.fk('L', f, x, .115, SOLE + z, -2, p)
    c.fk('L', 154, .14, .11, SOLE, -6, 10, m='hit'); c.fk('L', 166, .14, .11, SOLE, -6, 10)
    for f, *v in ((0, -8, 0, 0), (16, -8, 0, 0), (24, 34, -4, 6), (42, 34, -4, 6), (52, -50, -4, -6), (68, -50, -2, -6), (80, 20, -16, 10), (92, 10, 4, 4), (110, 8, 6, 4), (122, -66, -2, -14), (140, -66, -2, -16), (148, -10, 24, 0), (156, -8, 22, 0), (168, -8, 0, 0)):
        c.k(f, head=tuple(v))
    return c


def sig_rebound(dist=1.72):
    """The punchline. The floor throws her up; the right knee snaps to the chest (9), the leg shoots out straight through the chin,
    sole first (12), and keeps going up and over (15) while the left stays folded; over backwards, tucked, both boots down
    at 28. Then the surprise that it worked: up on her springs, both ears up, a look at her own boot, a look at you."""
    c = S.Clip('sig_rebound', 38, 'sig_echo', marks=[12], active=(12, 21), dist=dist, react='hit_launch', stun=20, cx=.42, cells=12, cz=1.25, zoom=.85, end=False, note='ECHO; the engine lifts off at 3, lands at 28')
    x = dist - .24; z = 1.42 - c.H(12); T = -360; o = lambda v: (v[0], v[1] + T, v[2])
    HZ = lambda f, h: h - 1.085 - c.H(f)                                              # hips at height h over the floor
    c.k(2.6, hip=(-.02, -.01, -.360), pel=(-40, 20, 0), chest=(-36, 42, 0), head=(-8, 4, 0))
    c.k(6, hip=(.06, .0, HZ(6, 1.02)), pel=(-28, -6, 0), chest=(-26, -10, 0), head=(-6, -4, 0))
    c.k(9, hip=(.32, .0, HZ(9, 1.06)), pel=(-10, -38, -3), chest=(-10, -40, 0), head=(-3, -20, 0))
    c.k(12, hip=(RB[0], .0, HZ(12, RB[1])), pel=(4, -56, -4), chest=(2, -62, 0), head=(0, -30, 0), m='lin')
    c.k(15, hip=(RB[0] - .04, .0, HZ(15, 1.34)), pel=(0, -132, -3), chest=(-2, -128, 0), head=(-2, -104, 0))
    c.k(18.5, hip=(.33, .0, HZ(18.5, 1.66)), pel=(-6, -214, -2), chest=(-8, -216, 0), head=(-5, -218, 0)); c.k(22.5, hip=(.10, .0, HZ(22.5, 1.50)), pel=(-20, -296, 0), chest=(-18, -288, 0), head=(-6, -304, 0))
    c.k(27.4, hip=(-.02, -.01, -.110), pel=(-36, T + 4, 0), chest=(-30, T + 18, 0), head=(-7, T + 22, 0))
    c.k(29.6, hip=(-.02, -.012, -.300), pel=o((-38, 16, 0)), chest=o((-31, 36, 0)), head=o((-7, 12, 0)))
    B = STANCE
    c.k(32.4, hip=(-.01, -.01, -.020), pel=o((-38, 1, 0)), chest=o((-33, 1, 0)), head=o((8, 26, 10))); c.k(34.4, head=o((8, 26, 10)))          # it worked? looks down at the boot
    c.k(36, hip=(-.005, -.01, -.075), pel=o((-38, 5, 0)), chest=o((-33, 11, 0))); c.k(36.6, head=o((-9, -8, -8)))
    c.k(38, hip=B['hip'], pel=o(B['pel']), chest=o(B['chest']), head=o(B['head']), **{k: v for k, v in B.items() if k not in ('hip', 'pel', 'chest', 'head')})
    c.k(2.6, hL=cs(.10, .40, -.44), hR=cs(.06, .42, -.44), eL=(-.6, .8, -.5), eR=(-.6, .8, -.5)); c.k(7, hL=cs(.22, .46, .30), hR=cs(.18, .48, .30), eL=(-.3, 1, -.2), eR=(-.3, 1, -.2), uL=(4, 12), uR=(4, 12))
    c.k(12, hL=cs(-.06, .66, .16), hR=cs(-.10, .66, .14), gL=.2, gR=.2, uL=(-4, 6), uR=(-4, 6)); c.k(15, hL=cs(.02, .64, .10), hR=cs(-.02, .64, .10)); c.k(20, hL=cs(.30, .34, -.10), hR=cs(.30, .34, -.10)); c.k(26, hL=cs(.24, .50, .04), hR=cs(.18, .52, .04), gL=.5, gR=.5, uL=(4, 2), uR=(3, 2))
    c.k(29.6, hL=cs(.30, .46, -.20), hR=cs(.24, .48, -.20)); c.k(33, hL=cs(.24, .50, -.10), hR=cs(.20, .52, -.08), eL=(-.5, .9, -.5), eR=(-.5, .9, -.5), gL=.15, gR=.15); c.k(35, hL=cs(.26, .46, -.18), hR=cs(.22, .48, -.18), gL=.25, gR=.25)
    P = sigs.sole_at((x, 0, z), 0, RP); c.foot['R'] = c.foot['R'][:1]
    c.hold('R', 2, heel=30); c.fk('R', 3.6, -.22, -.13, SOLE + .05, -40, 66); c.fk('R', 12, *P, 0, RP, m='lin', air=True); c.fk('R', 14, P[0] - .10, P[1], P[2] + .30, 0, RP - 26, air=True)
    c.hold('L', 2, heel=20); c.fk('L', 3.6, .32, .10, SOLE + .05, -10, 60)
    for s in 'LR':
        c.fk(s, 20, .3, 0, 1.2); c.fk(s, 27, FEET[s][0], FEET[s][1], SOLE + .05, FEET[s][2], 24, ref=38); c.fk(s, 28.2, FEET[s][0], FEET[s][1], SOLE, FEET[s][2], 20 if s == 'R' else 6, ref=38, m='hit')
        c.hold(s, 30, heel=HEELUP[s]); c.hold(s, 32.4, heel=HEELUP[s] + 26); c.hold(s, 34.6, heel=HEELUP[s] + 20); c.hold(s, 38, heel=HEELUP[s])
        c.k(23.5, **{'kf' + s: 1}); c.k(27, **{'kf' + s: 0})
    c.k(2, kfL=0, kfR=0); c.k(5, kfL=1, kfR=1); c.k(9.5, kfR=1); c.k(12, kfR=(0, 'hit')); c.k(12.6, kfR=0); c.k(14.2, kfR=1)
    c.legkey('R', 0, -.2, .02, -.74, 60); c.legkey('R', 5, -.24, .02, -.70, 66); c.legkey('R', 7, .10, .02, -.62, 50); c.legkey('R', 9, .24, .02, -.24, 24); c.legkey('R', 11, .54, .01, -.50, -18); c.legkey('R', 12, .62, .0, -.53, -20); c.legkey('R', 14, .67, .0, -.485, -10); c.legkey('R', 16, .67, .01, -.48, 6); c.legkey('R', 20, .30, .04, -.36, 40); c.legkey('R', 25, .10, .03, -.62, 26)
    c.legkey('L', 0, .10, .02, -.74, 50); c.legkey('L', 5, .06, .02, -.76, 60); c.legkey('L', 9, .02, .04, -.62, 70); c.legkey('L', 12, .10, .05, -.40, 80); c.legkey('L', 15, .14, .05, -.40, 78); c.legkey('L', 19, .30, .04, -.40, 50); c.legkey('L', 25, .28, .03, -.62, 10)
    sigs.contact(c, 12, 'soleR', (x, 0, z), 12)
    c.events += [(3, 'launch', 1.0), (28, 'step_L', 1.0), (28, 'step_R', 1.0)]
    return c


RB, RP = (.542, .97), -116
for f_ in (idle, intro, select, win_a, win_b, sig_rebound, hit_high, hit_mid, hit_low, hit_heavy):
    K.CLIPS[f_.__name__] = f_
K.CLIPS['hurt_add'] = lambda: K._additive('hurt_add', (lambda c: (c, S.solve(c)))(hurt()), K.solved('idle'))
K.CLIPS['win_a_hold'] = lambda: hold('win_a_hold', WIN_A, 'win_a')
K.CLIPS['win_b_hold'] = lambda: hold('win_b_hold', WIN_B, 'win_b')
K.CLIPS['walk_f'] = lambda: walk('walk_f', 1)
K.CLIPS['walk_b'] = lambda: walk('walk_b', -1)


if __name__ == '__main__':
    import export_clips as X
    if len(sys.argv) > 3:
        X.names = lambda body, want=tuple(sys.argv[3:]): list(want)
    X.main(sys.argv[2])
    if len(sys.argv) == 3:
        import report
        report.main(sys.argv[2], os.path.dirname(os.path.abspath(sys.argv[2])))
