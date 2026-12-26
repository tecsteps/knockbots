"""How ONYX takes a blow. No flinch and no boxer's stagger: the head stays on whoever hit it, the trunk is pressed down and back over
the claws, and the claws go into the floor and leave furrows while the blow pushes it. Then it is up again, as far as it ever gets up.
Frame 0 (the one the hit stop holds), lengths, the way of the root and the steps are the shared ones. own.py loads this file."""
import math
import clips as K
import solver as S
from solver import STANCE, FEET, SOLE

cs = lambda a, b, c: (a, b, c, 1)
sm = lambda x: float(S.smooth(x))
TIP = .186                                                                        # wrist height at which the claw tips stand on the floor
OPEN = {k: STANCE[k] for k in ('eL', 'eR', 'tL', 'tR', 'bL', 'bR', 'gL', 'gR', 'uL', 'uR')}


def wash(c, *ch):
    for k in ch:
        c.ch[k] = [q for q in c.ch[k] if q[0] <= 0]


def furrow(c, s, f0, f1, x, y, dig=.62):
    """The claw drops into the floor at f0, is dragged with the body until f1, and is torn out."""
    n = c.n; R = lambda f: c.R(f)
    c.strike(s, [(0, (R(0) + x, y, .55)), (f0, (R(f0) + x + .05, y, TIP), 'hit'), ((f0 + f1) / 2, (R((f0 + f1) / 2) + x, y, TIP - .012)), (f1, (R(f1) + x - .05, y * 1.04, TIP)), (min(n, f1 + 6), (R(min(n, f1 + 6)) + x - .06, y * 1.15, .42))],
             [(max(0, f0 - 4), 0), (f0, 1), (f1, 1), (min(n, f1 + 6), 0)])
    g, b, e, t = 'g' + s, 'b' + s, 'e' + s, 't' + s
    c.k(max(1, f0 - 2), **{g: .04, b: (-22, 0), e: (-.5, 1, .15), t: 34}); c.k(f0 + 1, **{g: .34, b: (-14, 0)}); c.k(f1, **{g: dig, b: (6, 0), e: (-.5, 1, .15), t: 34}); c.k(min(n - .5, f1 + 7), **{q: STANCE[q] for q in (g, b, e, t)})
    c.events += [(f0, 'claw', .7), ((f0 + f1) / 2, 'claw', .45)]


def pressed(name, *, to, chest, head=(-7, 8, 0), low=-.36, f=7, up=17, arms='LR', reach=(.50, .36), at=None, jaw=12, yaw=0, thrown=0):
    """Trunk and head of a shared reaction rewritten: down and back over the claws. Feet, root and events of the steps stay."""
    base = K.CLIPS[name]

    def make():
        c = base(); c = c[0] if isinstance(c, tuple) else c; n = c.n
        z = {q: list(c.ch[q]) for q in ('hip', 'pel', 'chest', 'head')}
        wash(c, 'hip', 'pel', 'chest', 'head', 'hL', 'hR', 'jaw', 'gL', 'gR', 'eL', 'eR', 'uL', 'uR', 'tL', 'tR', 'bL', 'bR')
        a0, p0, r0 = z['head'][0][1][:3]
        c.k(0, head=(a0 * .3 - 5, p0 * .3 + 6, r0 * .5), jaw=jaw, gL=.10, gR=.10, uL=(16, 6), uR=(16, 6), hL=cs(.52, .40, -.10), hR=cs(.46, .42, -.14), eL=STANCE['eL'], eR=STANCE['eR'], tL=STANCE['tL'], tR=STANCE['tR'], bL=(-10, 0), bR=(-10, 0))
        c.k(2.6, hip=(to * .55, -.02, (low - .20) / 2), chest=(chest[0] + yaw, chest[1] * .62, chest[2]), head=(head[0] + yaw * .2, head[1] - 9, head[2] + 7))
        if thrown:      # a heavy blow first drives the trunk back over the heels; then the weight comes down on the claws
            c.k(5, hip=(to - thrown, -.02, -.24), pel=(-33, 4, 0), chest=(chest[0], 4, chest[2]), head=(head[0], head[1] - 2, head[2] + 5)); c.k(9, hip=(to - thrown, -.02, (low - .24) / 2), pel=(-33, 14, 0), chest=(chest[0], 30, chest[2]))
        c.k(f, hip=(to, -.02, low), pel=(-33 + yaw * .4, 34, chest[2] * .3), chest=chest, head=head, hL=cs(.58, .34, -.14), hR=cs(.52, .38, -.20), uL=(20, 2), uR=(20, 2), jaw=jaw * .8)
        c.k((f + up) / 2, hip=(to * .8, -.02, low - .025), chest=(chest[0], chest[1] + 5, chest[2] * .5), head=(head[0], head[1] - 4, -9), jaw=jaw * .5)
        c.k(up, hip=(to * .4 - .04, -.02, low + .07), pel=(-34, 29, 0), chest=(-26, 55, 1), head=(-8, 4, -7), jaw=4)
        c.k(up + 6, hL=STANCE['hL'], hR=STANCE['hR'], uL=STANCE['uL'], uR=STANCE['uR'], jaw=0)
        c.settle(up + 6.5, .7, -4)
        f0, f1 = at or (f + 1.5, up - .5)
        if 'L' in arms: furrow(c, 'L', f0, f1, reach[0] + .10, .30)
        if 'R' in arms: furrow(c, 'R', f0 + 1.4, f1 + .8, reach[1], -.38)
        return c
    return make


K.CLIPS['hit_high'] = pressed('hit_high', to=-.10, chest=(-34, 60, 9), low=-.315, f=5, up=14, arms='R', at=(6.5, 13), jaw=10, yaw=9)
K.CLIPS['hit_mid'] = pressed('hit_mid', to=-.15, chest=(-26, 70, 3), head=(-7, 14, 0), low=-.345, f=5.5, up=15.5, arms='L', at=(7, 14.5), jaw=12)
K.CLIPS['hit_heavy'] = pressed('hit_heavy', to=-.20, chest=(-24, 78, 5), head=(-7, 4, 6), low=-.400, f=13.5, up=21, at=(13, 20.5), thrown=.10, jaw=14, reach=(.52, .34))
K.CLIPS['guard_break'] = pressed('guard_break', to=-.13, chest=(-30, 64, -6), head=(-7, 6, 4), low=-.34, f=8, up=21, at=(9.5, 20), jaw=10)


_getup = K._getup


def getup(c, t0):
    """Off its back it does not climb to its feet like a man: a claw behind it, a heave, it hangs over all fours with both claws in
    the floor and the head already on you, and only then comes up, as far as it ever does."""
    _getup(c, t0)
    k = lambda f, **kw: c.k(t0 + f, **kw); n = t0 + 14
    for q in ('hip', 'pel', 'chest', 'head', 'hL', 'hR', 'gL', 'gR', 'eL', 'eR', 'jaw'):
        c.ch[q] = [v for v in c.ch[q] if v[0] < t0 + 6.9 or v[0] >= n]
    c.w['R'] = [q for q in c.w['R'] if q[0] < t0 + 7]; c.ch['kR'] = [q for q in c.ch['kR'] if q[0] < t0 + 7]; c.k(t0 + 8, kR=0)
    k(7, hip=(.02, -.06, -.520), pel=(-42, 10, 20), chest=(-48, 44, 14), head=(-12, 14, 8), jaw=6, eL=(-.4, 1, .1), eR=(-.7, .8, .0), hL=cs(.54, .32, -.12), hR=cs(.34, .50, -.20), gL=.12, gR=.12)
    k(9.6, hip=(-.03, -.03, -.420), pel=(-40, 40, 8), chest=(-36, 76, 5), head=(-10, 4, 9), jaw=12, eL=(-.4, 1, .1), eR=(-.5, 1, .1), hL=cs(.57, .33, -.12), hR=cs(.52, .37, -.18), gL=.30, gR=.30)
    k(12, hip=(-.065, -.02, -.330), pel=(-35, 34, 2), chest=(-27, 64, 2), head=(-8, 2, -6), jaw=6, hL=cs(.55, .37, -.14), hR=cs(.49, .41, -.22), gL=.2, gR=.2)
    c.events += [(t0 + 9, 'claw', .7)]


K._getup = getup
