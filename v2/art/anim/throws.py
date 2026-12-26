"""Throws made for one robot, each with the way the thrown one goes: throw_lift_halo and thrown_halo, and so on.

The engine turns both robots round at tick 12 of a throw by mirroring them. Here the whole throw is written once, in one
pair of axes, and solved twice, once for each face; the halves are joined at 12. So nothing stops or jumps there.
Axes of a key: those of the robot at the grab (x towards the other one). Keys after the turn may be written on `b` in the
axes of the robot who has turned round. Thrown one: his trunk is keyed, arms and legs hang from it (falls.carried_victim).
"""
import math
import numpy as np
import clips as K
import falls
import solver as S
from solver import Clip, STANCE, SOLE, FEET

cs = lambda x, y, z: (x, y, z, 1)                                               # a hand in the axes of the chest, y outwards

SWAP = {'L': 'R', 'R': 'L'}


def merge(own, other, turn):
    """The keys of `other`, written for the other face, added to those of `own`."""
    c = Clip(own.name, own.n, ry=own.ry, start=False, end=False); c.has = dict(own.has); c.info = dict(own.info); c.gain = dict(own.gain)
    put = lambda a, b: sorted(a + b, key=lambda k: k[0])
    for ch in c.ch:
        o = []
        name = ch if ch in ('hip', 'pel', 'chest', 'head', 'lie', 'loose', 'jaw') else ch[:-1] + SWAP[ch[-1]]
        for f, v, m in other.ch[name]:
            (k, w), = K.flipped({name: v}, turn).items(); o.append((f, tuple(w), m))
        c.ch[ch] = put(own.ch[ch], o)
    for s in 'LR':
        q = SWAP[s]
        c.foot[s] = put(own.foot[s], [(f, (-v[0], v[1], v[2], 180 - v[3] + turn, v[4], -v[5]), m) for f, v, m in other.foot[q]])
        c.leg[s] = put(own.leg[s], list(other.leg[q])); c.kpole[s] = put(own.kpole[s], list(other.kpole[q]))
        c.w[s] = put(own.w[s], [(f, (-v[0], *v[1:]), m) for f, v, m in other.w[q]])
    return c


def both(a, b, turn, flip=12, prep=None):
    """Solved in both faces and joined. a: keys in the axes of the grab, b: in those after the turn."""
    x, y = merge(a, b, turn), merge(b, a, turn)
    p, q = (prep(x), prep(y)) if prep else (S.solve(x), S.solve(y))
    o = dict(p)
    for k in ('G', 'X', 'root', 'Q', 'hips'):
        o[k] = np.concatenate([p[k][:flip], q[k][flip:]])
    for k in ('info', 'ch'):
        o[k] = {z: np.concatenate([p[k][z][:flip], q[k][z][flip:]]) for z in p[k] if z in q[k]}
    o['foot'] = {s: [np.concatenate([u[:flip], v[flip:]]) for u, v in zip(p['foot'][s], q['foot'][s])] for s in 'LR'}
    o['drop'] = max(p['drop'], q['drop'])
    return x, y, o


def pieces(x, y, n, flip=12):
    """What measure.planted reads: each half with its own frames."""
    y.t = x.t
    return [(x, 0, flip), (Late(y, flip), flip, n)]


class Late:
    """The second half of a clip that was solved as a whole, counted from the turn."""
    def __init__(self, c, cut):
        self.n, self.info, self.name = c.n - cut, c.info, c.name; sh = lambda k: [(q[0] - cut, *q[1:]) for q in k]
        self.foot = {s: sh(c.foot[s]) for s in 'LR'}; self.ch = {k: sh(v) for k, v in c.ch.items()}; self.w = {s: sh(c.w[s]) for s in 'LR'}; self.events = []


def victim(name, other, style, path, note, tone=None, hands=None, lie=()):
    """path: [(frame, X, Y, Z, pel, chest, head)] in the world: hips (Z: height of the hip joint over the floor), angles in his
    own axes at the grab (yaw 0 = he looks at the thrower, 180 = he looks the other way). Frame 24 is the impact, as in `thrown`."""
    x_, y = K.victim_root(np.arange(45.), K.THROW_D, style); H = S.RIG.hipz; t = np.arange(25.)
    a, b = Clip(name, 44, ry=y, start=False, end=False), Clip(name, 44, ry=y, start=False, end=False)
    way = S.curve([(p[0], p[1:4], p[7] if len(p) > 7 else '') for p in path], t)
    for f in range(25):
        a.k(f, hip=(-(way[f, 0] - x_[f]), way[f, 1], way[f, 2] - H - y[f]))
    for p in path:
        a.k(p[0], pel=p[4], chest=p[5], head=p[6])
    a.k(0, hL=(.4, .39, -.07), hR=(.34, -.39, -.09), eL=(-.4, 1, -.3), eR=(-.4, 1, -.3), gL=.6, gR=.6, loose=.5, jaw=8, kfL=0, kfR=0)
    for f, d in (hands or {}).items():
        a.k(f, **d)
    for f, *v in lie:                                       # turned about his own long axis
        a.k(f, lie=tuple(v))
    a.k(8, jaw=4); a.k(22, jaw=2); a.k(24, jaw=9, loose=0, gL=.5, gR=.5)
    for s in 'LR':
        a.place(s, 0); a.k(1.5, **{'kf' + s: 0}); a.k(4, **{'kf' + s: 1}); a.legkey(s, 0, .1, .03, -.66, 20); a.legkey(s, 24, .5, .09, -.52, 4)
    d = K.solved('thrown')[0].parts[2][0]
    x, y2, o = both(a, b, 0)
    e = S.solve(d); s = {**o}
    for k in ('G', 'X', 'root', 'Q', 'hips'):
        s[k] = np.concatenate([o[k][:24], e[k]])
    for k in ('info', 'ch'):
        s[k] = {z: np.concatenate([o[k][z][:24], e[k][z]]) for z in o[k] if z in e[k]}
    s['foot'] = {q: [np.concatenate([u[:24], v]) for u, v in zip(o['foot'][q], e['foot'][q])] for q in 'LR'}
    c = Clip(name, 44, ry=y, start=False, end=False, cells=12, note=note + '; frame 24 is the impact', cut=12, style=style, base='idle', body=True, cz=1.55, zoom=.62)
    c.events = [(24 + f, n, v) for f, n, v in d.events] + [(24, 'body', 1.0)]
    late = Late(y2, 12); late.n = 12
    c.parts = [(x, 0, 12), (late, 12, 24), (d, 24, 44)]
    c.info['partner'] = lambda f: K._pairview(other, f); c.info['faces'] = lambda f: -1 if f < 12 else 1
    c.info['worldx'] = lambda f: float(K.victim_root(f, K.THROW_D, style)[0])
    s = falls.carried_victim(c, s, 12, 24, c.info['worldx'], tone=tone)
    return c, falls.on_floor(c, s, 24, 41)


def thrower(name, other, style, note, a, b, release, events=(), floor=(24, 41), hold=K.HOLD, victims=True):
    for p in (a, b):
        p.info['hold'] = hold
    x, y, s = both(a, b, -360)
    c = Clip(name, 41, start=False, end=False, hold=hold, cells=12, note=note, cut=12, style=style, dist=K.THROW_D, cx=-.1, cz=1.55, zoom=.62, body=True)
    c.events = list(events) + a.events + b.events + [(release, 'release', 1.0), (24, 'slam', 1.0)]
    c.parts = [(x, 0, 12), (Late(y, 12), 12, 41)]
    c.info['partner'] = lambda f: K._pairview(other, f); c.info['other'] = other
    c.info['faces'] = lambda f: 1 if f < 12 else -1; c.info['worldx'] = lambda f: 0.0
    return c, falls.on_floor(c, s, *floor)


def lying(c, s, a, b, ramp=2.5):
    """She lies, rolls or sits: the trunk goes down (or up) to the floor, frame by frame; the hands stay above it."""
    import measure as M
    m = M.mesh(); keep = np.array([g.startswith(('spine', 'hips', 'neck', 'head', 'pauldron', 'thigh')) for g in m['group']]) & ~m['rod']
    z = M.heights(s['G'], s['X'], keep).min(1); t = np.arange(len(z)); w = np.clip(np.minimum((t - a) / ramp + 1, (b - t) / ramp + 1), 0, 1); d = -z * w
    d = np.convolve(np.pad(d, 1, 'edge'), [.2, .6, .2], 'same')[1:-1]; h = s['hips'].copy(); h[:, 2] += d
    return falls.arms_clear(c, falls.finish(c, s, s['Q'].copy(), h), max(0, a - 2), min(c.n, b + 2))


def new(name, n=41):
    return Clip(name, n, start=False, end=False), Clip(name, n, start=False, end=False)


def clamped(a, grip=.55):
    """Frame 0 of every throw: where the clip `throw` has closed its hands on both shoulders."""
    a.k(0, **STANCE)
    a.k(0, hip=(.24, .0, -.225), pel=(-14, 17, 0), chest=(-6, 35, 0), head=(-3, 6, 0), eL=(-.1, 1, -.5), eR=(-.1, 1, -.5), tL=30, tR=30, uL=(12, 2), uR=(12, 2), loose=0, gL=grip, gR=grip)
    a.fk('L', 0, .50, .12, SOLE, -10, 0); a.fk('R', 0, -.20, -.16, SOLE, -36, 40)


def held(a, name, point, frames, off=None):
    """Both gloves on the body of the thrown one: point(f, o) in the rest space of his chest, o = 1 on the thrower's left."""
    Z = S.RIG.h[S.RIG.i['spine_03']][2]
    for s, o in (('L', 1), ('R', -1)):
        p = [(f, K._on(name, f, 'spine_03', np.array(point(f, o)) + (0, 0, Z))) for f in frames]
        a.w[s] = [(f, tuple(q), '') for f, q in p]


# ------------------------------------------------------------------------------------------------ HALO
@K.clip
def thrown_halo():
    """Hangs upright from two hands, legs trailing behind the turn; pushed off at the chest he tips over backwards."""
    H = S.RIG.hipz
    return victim('thrown_halo', 'throw_lift_halo', 'vault', [
        (0, 1.27, .00, H - .15, (-34, 6, 0), (-20, 12, 0), (-4, 6, 0)),
        (3, 1.16, .00, H - .13, (-14, 2, 0), (-10, 6, 0), (-2, 16, 0)),
        (5, 1.05, -.02, H + .02, (0, -4, 0), (4, 0, 0), (4, 20, 0)),
        (8, .72, -.20, H + .42, (28, 6, 2), (34, 8, 2), (26, 20, 0)),
        (11, .10, -.36, H + .58, (74, 24, 4), (80, 20, 3), (66, 24, 0)),
        (14, -.58, -.26, H + .60, (128, 22, 3), (134, 16, 2), (120, 20, 0)),
        (16, -.92, -.10, H + .56, (160, 2, 0), (164, -4, 0), (156, 8, 0)),
        (18, -1.22, -.03, H + .42, (176, -28, 0), (178, -36, 0), (176, -10, 0)),
        (21, -1.62, .00, H + .02, (184, -66, 0), (184, -70, 0), (184, -34, 0)),
        (24, -1.89, .00, H - .76, (188, -92, 0), (189, -86, 0), (188, -58, 0), 'lin')],
        'carried up by HALO, turned in the air and dropped')


@K.clip
def throw_lift_halo():
    """Both hands under his arms, one beat of the wings, up with him and half a turn in the air; then she lets him drop,
    sinks on open wings and lands on her toes. She does not look."""
    a, b = new('throw_lift_halo'); clamped(a, .5)
    a.k(2.5, hip=(.30, .0, -.370), pel=(-10, 26, 0), chest=(-6, 34, 0), head=(-3, -6, 0), uL=(12, 0), uR=(12, 0))
    a.k(5, hip=(.28, .01, -.100), pel=(-12, 20, 0), chest=(-8, 24, 0), head=(-6, -4, 0), eL=(-.2, 1, -.6), eR=(-.2, 1, -.6), uL=(12, 6), uR=(12, 6))
    a.k(8, hip=(.14, .10, .370), pel=(-38, 26, -3), chest=(-36, 22, -2), head=(-30, 2, 0), uL=(14, 8), uR=(14, 8))
    a.k(11, hip=(.02, .20, .560), pel=(-84, 32, -5), chest=(-84, 24, -4), head=(-84, 6, 0))
    a.k(14, hip=(-.02, .16, .600), pel=(-138, 30, -3), chest=(-140, 26, -2), head=(-146, 12, 0))
    b.k(16, hip=(.04, .06, .600), pel=(-14, 24, 0), chest=(-10, 28, 0), head=(-6, 22, 0), uL=(20, 2), uR=(20, 2), eL=(-.1, 1, -.6), eR=(-.1, 1, -.6), gL=.3, gR=.3)
    b.k(18, hip=(-.02, .02, .600), pel=(-14, 14, 0), chest=(-8, 24, 0), head=(-20, 0, 0), hL=cs(.50, .34, -.10), hR=cs(.50, .34, -.10), uL=(16, 2), uR=(16, 2), gL=.05, gR=.05)
    b.k(22, hip=(-.10, .0, .470), pel=(-26, 2, 0), chest=(-26, 4, 0), head=(-60, -12, 0), hL=cs(.24, .56, -.10), hR=cs(.22, .58, -.12), eL=(-.4, 1, -.5), eR=(-.4, 1, -.5))
    b.k(26, hip=(-.13, .0, .240), pel=(-34, 0, 0), chest=(-36, 0, 0), head=(-76, -14, 0), hL=cs(.14, .62, -.16), hR=cs(.12, .64, -.18), uL=(4, 6), uR=(4, 6))
    b.k(30, hip=(-.10, .0, -.020), pel=(-36, 4, 0), chest=(-38, 4, 0), head=(-78, -10, 0), hL=cs(.18, .56, -.30), hR=cs(.10, .58, -.32), eL=(-.4, 1, -.6), eR=(-.5, 1, -.6))
    b.k(33, hip=(-.05, -.01, -.215), pel=(-38, 11, 0), chest=(-36, 18, 0), head=(-66, -2, 0), loose=.6)
    b.k(36.5, hip=(-.02, -.015, -.140), pel=(-36, 6, 0), chest=(-32, 13, 0), head=(-30, 4, 0)); b.k(41, **STANCE)
    held(a, 'thrown_halo', lambda f, o: (.115 - .115 * float(S.smooth(f / 3)), .185 * o + .035 * o * float(S.smooth(f / 3)), .18 - .20 * float(S.smooth(f / 3))), range(0, 17))
    for s, q in (('L', 'R'), ('R', 'L')):
        a.k(0, **{'k' + s: 1}); a.k(15.6, **{'k' + s: 1}); a.k(17.4, **{'k' + s: 0})
        a.k(3, **{'kf' + s: 0}); a.k(6, **{'kf' + s: 1}); b.k(27.5, **{'kf' + s: 1}); b.k(30.5, **{'kf' + s: 0})
    a.hold('L', 4, heel=30); a.hold('L', 6, heel=60); a.hold('R', 4, heel=64); a.hold('R', 6, heel=70)
    for s, k in (('L', ((0, .2, .04, -.6, 20), (6, -.02, .04, -.74, 50), (11, -.18, .05, -.70, 62), (15, -.12, .05, -.72, 58))), ('R', ((0, -.2, .04, -.6, 30), (6, -.10, .04, -.70, 58), (11, -.26, .05, -.56, 70), (15, -.10, .05, -.60, 62)))):
        for q in k:
            a.legkey(s, *q)
    for s, k in (('R', ((19, .02, .04, -.70, 44), (24, .10, .05, -.62, 40), (30, .16, .05, -.68, 40))), ('L', ((19, .10, .05, -.62, 40), (24, -.02, .05, -.72, 50), (30, .24, .08, -.70, 36)))):
        for q in k:
            b.legkey(s, *q)
    b.fk('L', 28, FEET['L'][0], FEET['L'][1], .10, FEET['L'][2], 34); b.fk('L', 30.6, FEET['L'][0], FEET['L'][1], SOLE, FEET['L'][2], 34, m='hit'); b.hold('L', 33.5, heel=6); b.hold('L', 41, heel=S.HEELUP['L'])
    b.fk('R', 28, FEET['R'][0], FEET['R'][1], .08, FEET['R'][2], 40); b.fk('R', 29.6, FEET['R'][0], FEET['R'][1], SOLE, FEET['R'][2], 40, m='hit'); b.hold('R', 33.5, heel=22); b.hold('R', 41, heel=S.HEELUP['R'])
    b.events += [(29.6, 'step_R', .4), (30.6, 'step_L', .5)]; a.events += [(4, 'wings', 1.0)]
    return thrower('throw_lift_halo', 'thrown_halo', 'vault', 'HALO; frame 0 is the hit frame, one beat at 4, release at 16, slam at 24, on her toes at 30', a, b, 16)


# ------------------------------------------------------------------------------------------------ ECHO
@K.clip
def thrown_echo():
    """Pulled off his feet, lies on two soles like a barrel in a circus, is shot off them and comes down on his back after half a roll."""
    H = S.RIG.hipz
    return victim('thrown_echo', 'throw_lift_echo', 'vault', [
        (0, 1.27, .00, H - .15, (-34, 6, 0), (-20, 12, 0), (-4, 6, 0)),
        (2.5, 1.22, .00, H - .12, (-16, 18, 0), (-10, 30, 0), (-2, 16, 0)),
        (5.5, 1.14, .00, H - .01, (-4, 50, 0), (-2, 62, 0), (0, 34, 0)),
        (8.5, .62, .00, H + .20, (0, 86, 0), (0, 92, 0), (0, 62, 0)),
        (11, .34, .00, H + .09, (0, 94, 0), (0, 94, 0), (0, 60, 0)),
        (13, -.02, .00, H + .41, (2, 82, 0), (2, 80, 0), (2, 46, 0)),
        (15, -.46, .00, H + .70, (3, 80, 0), (3, 80, 0), (3, 56, 0)),
        (17.5, -.95, .00, H + .86, (4, 84, 0), (4, 88, 0), (4, 74, 0)),
        (21, -1.55, .00, H + .22, (6, 100, 0), (7, 98, 0), (6, 96, 0)),
        (24, -1.89, .00, H - .76, (8, 92, 0), (9, 86, 0), (8, 58, 0), 'lin')],
        'juggled by ECHO on both feet and shot away', lie=[(0, 0, 0, 0), (13, 0, 0, 0), (17, -58, -66, -60), (21, -146, -154, -156), (24, -178, -178, -176)])


@K.clip
def throw_lift_echo():
    """A foot juggler: she sits down under him, takes him on both soles, balances him for a moment and shoots him off. The push
    turns her round on her shoulders; she lands on her seat, legs apart, laughs at him and hops up."""
    a, b = new('throw_lift_echo'); clamped(a, .6)
    a.k(2.5, hip=(.30, .0, -.330), pel=(-8, 2, 0), chest=(-4, 14, 0), head=(-2, 2, 0))
    a.k(5, hip=(.40, .0, -.600), pel=(-4, -44, 0), chest=(-2, -30, 0), head=(-1, 0, 0), uL=(14, 4), uR=(14, 4))
    a.k(8, hip=(.28, .0, -.770), pel=(0, -92, 0), chest=(0, -80, 0), head=(0, -48, 0), loose=0)
    a.k(11, hip=(.24, .0, -.760), pel=(0, -108, 0), chest=(0, -86, 0), head=(0, -56, 0))
    a.k(13.5, hip=(.12, .0, -.540), pel=(-6, -138, 0), chest=(-3, -100, 0), head=(0, -72, 0))
    a.k(16, hip=(.10, .0, -.440), pel=(-62, -166, 0), chest=(-52, -122, 0), head=(-40, -86, 0))
    a.k(18.5, hip=(.16, .0, -.520), pel=(-136, -146, 0), chest=(-128, -110, 0), head=(-118, -76, 0))
    a.k(21, hip=(.34, .0, -.740), pel=(-180, -84, 0), chest=(-180, -56, 0), head=(-180, -30, 0))
    a.k(23.5, hip=(.40, .0, -.790), pel=(-184, -18, 0), chest=(-186, 12, 0), head=(-184, 6, 0))
    for s in 'LR':
        a.k(8, **{'h' + s: cs(.34, .52, .10), 'e' + s: (-.2, 1, -.2)}); a.k(11, **{'h' + s: cs(-.02, .62, .02), 'e' + s: (.3, 1, .1), 'g' + s: .1}); a.k(18.5, **{'h' + s: cs(-.02, .62, -.06), 'e' + s: (.3, 1, .1), 'g' + s: .1})
        a.k(0, **{'k' + s: 1}); a.k(5, **{'k' + s: 1}); a.k(7.6, **{'k' + s: 0})
        a.k(2.6 if s == 'L' else 1.4, **{'kf' + s: 0}); a.k(5.6 if s == 'L' else 4.4, **{'kf' + s: 1})
    held(a, 'thrown_echo', lambda f, o: (.115, .185 * o, .18), range(0, 10))
    a.hold('L', 5, heel=10); a.hold('R', 1.4, heel=56); a.hold('R', 3, heel=66)
    for s, k in (('L', ((0, .2, .04, -.6, 20), (3, .30, .04, -.62, 0), (5.6, .50, .06, -.30, -14), (8.3, .62, .07, -.14, -6), (11, .46, .08, -.02, 0), (13.5, .60, .07, -.53, 20), (16, .74, .08, -.14, 34), (18.5, .60, .16, -.34, 30), (21, .66, .26, -.34, 10), (24, .68, .30, -.30, -14))),
                 ('R', ((0, -.2, .04, -.6, 30), (2.6, .22, .04, -.46, 10), (4.6, .46, .06, -.32, -14), (8.3, .62, .07, -.14, -6), (11, .46, .08, -.02, 0), (13.5, .60, .07, -.53, 20), (16, .66, .10, -.26, 34), (18.5, .72, .16, -.22, 30), (21, .60, .26, -.42, 10), (24, .66, .30, -.32, -14)))):
        for q in k:
            a.legkey(s, *q)
    # on her seat: a jolt, then she laughs with the whole trunk, slaps the floor and holds her belly
    b.k(23.5, hL=cs(.10, .52, -.40), hR=cs(.08, .54, -.42), eL=(-.6, 1, -.1), eR=(-.6, 1, -.1), gL=.1, gR=.1)
    for f, p, h in ((25, 26, 20), (27, -14, -30), (28.6, 8, -8), (30.2, -12, -30), (31.8, 8, -8)):
        b.k(f, hip=(-.40, .0, -.785 + .012 * (p > 0)), pel=(2, -16 + p * .2, 0), chest=(4, p, 0), head=(2, h, 5 if p > 0 else -5), jaw=18 if p < 0 else 8)
    b.k(27, hL=cs(.26, .06, -.30), hR=cs(.34, .44, -.10), eL=(-.3, 1, -.4), eR=(-.3, 1, -.3), gL=.4); b.k(29, hR=cs(.36, .34, -.44)); b.k(30.7, hR=cs(.34, .44, -.12)); b.k(32.4, hR=cs(.36, .34, -.44), hL=cs(.26, .06, -.30))
    b.k(35.5, hip=(-.20, .0, -.440), pel=(-20, 30, 0), chest=(-16, 44, 0), head=(-6, 12, 0), jaw=0, hL=cs(.36, .30, -.30), hR=cs(.20, .42, -.34), gL=.6, gR=.6)
    b.k(38.4, hip=(-.02, -.01, -.120), pel=(-34, 4, 0), chest=(-30, 8, 0), head=(-8, 2, 0)); b.k(41, **STANCE)
    for s in 'LR':
        b.k(31.6, **{'kf' + s: 1}); b.k(34.2, **{'kf' + s: 0}); b.legkey(s, 32, .60, .26, -.40, 0)
        b.fk(s, 33, FEET[s][0], FEET[s][1], SOLE + .03, FEET[s][2], 0); b.fk(s, 34.2, FEET[s][0], FEET[s][1], SOLE, FEET[s][2], 0); b.hold(s, 41, heel=S.HEELUP[s])
    b.events += [(22.5, 'seat', .7), (34.2, 'step_L', .5), (34.2, 'step_R', .5)]
    c, s = thrower('throw_lift_echo', 'thrown_echo', 'vault', 'ECHO; frame 0 is the hit frame, on her back at 8, kick at 13, slam at 24, laughs 25 to 33', a, b, 14, floor=(5, 41))
    return c, falls.on_floor(c, lying(c, s, 8, 32), 5, 41)


# ------------------------------------------------------------------------------------------------ ANUBIS
def add(a, b):
    return tuple(p + q for p, q in zip(a, b))


@K.clip
def thrown_anubis():
    """Nothing holds him: he floats up, tips over on his back, drifts once round over the open palm, and all his weight comes back at once."""
    H = S.RIG.hipz
    return victim('thrown_anubis', 'throw_lift_anubis', 'vault', [
        (0, 1.27, .00, H - .15, (-34, 6, 0), (-20, 12, 0), (-4, 6, 0)),
        (3, 1.27, .00, H - .06, (-20, -4, 0), (-10, -6, 0), (0, -10, 0)),
        (6, 1.16, .00, H + .56, (6, -36, 0), (10, -34, 0), (12, -26, 0)),
        (9, .70, .00, H + 1.20, (46, -76, 0), (48, -68, 0), (48, -50, 0)),
        (12, .02, .00, H + 1.38, (92, -92, 0), (92, -82, 0), (92, -60, 0)),
        (15, -.68, .00, H + 1.40, (138, -94, 0), (138, -84, 0), (138, -60, 0)),
        (17.6, -1.26, .00, H + 1.31, (170, -92, 0), (170, -82, 0), (170, -56, 0)),
        (19.4, -1.52, .00, H + 1.02, (180, -88, 0), (180, -78, 0), (180, -44, 0)),
        (21.8, -1.74, .00, H + .16, (186, -90, 0), (186, -82, 0), (186, -48, 0)),
        (24, -1.89, .00, H - .76, (188, -92, 0), (189, -86, 0), (188, -58, 0), 'lin')],
        'weighed and dropped by ANUBIS, who never touches him', tone={2: .22, 6: {'': .05, 'thigh': .10, 'shin': .06}, 17: {'': .05, 'thigh': .16, 'shin': .10}, 21: .10, 24: .10, 26: .03, 29: .06, 33: .5, 36: .8})


REACH = dict(hip=(.03, -.012, -.105), pel=(-20, 4, 0), chest=(-8, 6, 0), head=(-4, 2, 0), hL=cs(.10, .34, -.44), eL=(-.8, .8, -.4), eR=(-.2, .9, -.7), tL=(20,), tR=(20,), bR=(-58, 0), bL=(0, 0), gL=(.2,), gR=(.02,), uL=(0, 0), uR=(14, 2))


def judge(dist=1.36):
    """His attempt: one step, one open palm held against the other one. Nobody there: he closes the hand and takes it back."""
    c = Clip('throw', 37, 'throw', marks=[7], active=(7, 11), dist=dist, react=None, cx=.42, cells=12, note='ANUBIS: one open palm, no grip; a hit switches to throw_lift_anubis')
    c.k(3, hip=(-.05, -.012, -.120), pel=(-40, 2, 0), chest=(-34, 2, 0), head=(-8, 4, 0), hR=cs(.26, .28, -.20), bR=(-30, 0), gR=.05, loose=.2)
    c.k(7, m='hit', **REACH); c.k(11, **REACH)
    c.k(16, hip=(.02, -.012, -.100), gR=.9, bR=(-20, 0)); c.k(21, hR=cs(.40, .22, -.16), chest=(-24, 2, 0), pel=(-30, 2, 0), head=(-8, 5, 0))
    c.settle(27, .4, 0)
    c.strike('R', [(0, (.3, -.25, 1.1)), (7, (.84, -.14, 1.40), 'lin'), (12, (.84, -.14, 1.40)), (18, (.70, -.18, 1.32))], [(2, 0), (5, .8), (7, 1), (12, 1), (18, 0)])
    c.step('L', 1, 6, x=.36, y=.14, ref=7, lift=.04, land='heel', peel=10); c.hold('L', 37)
    c.hold('R', 3, heel=24); c.step('R', 3.5, 8.5, x=-.34, y=-.19, ref=8, lift=.03); c.hold('R', 37)
    return c


@K.clip
def throw_lift_anubis():
    """He does not touch him. The palm turns up and the other one has no weight; it goes round over his head while he turns
    beneath it, upright; there it waits for the verdict; the hand falls, and so does he."""
    a, b = new('throw_lift_anubis'); a.k(0, **STANCE); a.k(0, loose=0, **REACH)
    a.k(3, hip=(.02, -.01, -.150), pel=(-24, 3, 0), chest=(-14, 5, 0), head=(-6, 4, 0), bR=(-30, 0), tR=100, eR=(-.2, .8, -1), uR=(8, 0))
    a.k(6, hip=(.01, -.0, -.090), pel=(-42, 0, 0), chest=(-34, -4, 0), head=(-24, -14, 0), bR=(-46, 0), tR=130, eR=(-.1, 1, -.7), uR=(8, 10))
    a.k(9, hip=(.0, .0, -.070), pel=(-72, -1, 0), chest=(-68, -8, 0), head=(-62, -28, 0), bR=(-62, 0), tR=140, uR=(4, 18))
    a.k(12, hip=(.0, .0, -.070), pel=(-106, -1, 0), chest=(-108, -8, 0), head=(-112, -30, 0), bR=(-66, 0), tR=140, uR=(2, 20))
    a.k(15, hip=(.0, .0, -.066), pel=(-138, 0, 0), chest=(-146, -7, 0), head=(-156, -26, 0), bR=(-64, 0), tR=136, uR=(4, 20))
    a.k(17.4, hip=(.0, .0, -.062), pel=(-152, 0, 0), chest=(-162, -6, 0), head=(-172, -22, 0), bR=(-50, 0), tR=60, uR=(6, 18))
    a.k(20, hip=(-.01, .0, -.100), pel=(-160, 2, 0), chest=(-176, 2, 0), head=(-178, 0, 0), bR=(-40, 0), tR=0, uR=(10, 4))
    a.k(24, hip=(-.03, .0, -.165), pel=(-164, 4, 0), chest=(-184, 9, 0), head=(-180, 16, 0), bR=(-34, 0), tR=0, uR=(10, -4), m='hit')
    a.k(30, hip=(-.02, .0, -.150), pel=(-162, 3, 0), chest=(-180, 6, 0), head=(-178, 14, 0), bR=(-30, 0), tR=10, gR=.1, uR=(8, -2))
    a.w['R'] = [(f, p, '') for f, p in ((0, (.84, -.14, 1.40)), (3, (.76, -.16, 1.26)), (6, (.70, -.20, 1.62)), (9, (.40, -.22, 1.96)), (12, (.04, -.20, 2.04)), (15, (-.34, -.12, 2.02)), (17.4, (-.50, -.06, 1.96)), (20, (-.68, -.02, 1.58)), (22, (-.70, .0, 1.10)), (24, (-.70, .02, .80)), (30, (-.68, .02, .84)))]
    a.k(0, kR=1); a.k(27, kR=1); a.k(33, kR=0)
    for f in (3, 24, 30):
        a.k(f, hL=cs(.06, .32, -.46), eL=(-.8, .8, -.4), gL=.2)
    a.k(12, hL=cs(.0, .36, -.45), eL=(-.8, .8, -.4), gL=.2)
    b.k(36, hip=add(STANCE['hip'], (0, 0, -.02))); b.k(41, **STANCE)
    a.fk('L', 0, .36, .14, SOLE, -10, 0); a.hold('L', 4.4, yaw=-30, heel=10); a.fk('L', 6.6, .40, -.04, SOLE + .05, -76, 10); a.fk('L', 8.8, .35, -.205, SOLE, -128, 6); a.hold('L', 41, yaw=-130, heel=S.HEELUP['R'])
    a.fk('R', 0, -.35, -.19, SOLE, -50, S.HEELUP['R']); a.hold('R', 9.2, yaw=-84, heel=16); a.fk('R', 11.4, -.42, -.02, SOLE + .05, -128, 14); a.fk('R', 13.6, -.36, .15, SOLE, -168, 4); a.hold('R', 41, yaw=-170, heel=S.HEELUP['L'])
    b.events += [(8.8, 'step_R', .4), (13.6, 'step_L', .4)]
    return thrower('throw_lift_anubis', 'thrown_anubis', 'vault', 'ANUBIS; frame 0 is the hit frame, palm up at 3, over him at 12, verdict at 17, slam at 24', a, b, 17)


if S.BODY == 'anubis':
    K.CLIPS['throw'] = judge
