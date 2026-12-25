"""SPAR, the practice robot: skeleton, palette, geometry. No scene state.

Blender axes: +X front, +Y the robot's left, Z up, metres. Every bone points
straight up, so in glTF all joints rest with an identity rotation: rotation.z is
pitch (minus = nod forward), .y yaw, .x roll for every bone alike.
build() returns a Spar; items carry mesh part, bone and left/right twin."""
from contextlib import contextmanager
import math
import os
import random
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from forms import *
import kit.materials as MT
from kit.rig import MIRROR

UP = (.14, .47, -.872)                       # rest direction of the left arm


def _arm(k):
    return (UP[0] * k, .258 + UP[1] * k, .690 + UP[2] * k)


BONES = [('root', None, (0, 0, 0)), ('hips', 'root', (0, 0, .36)), ('spine', 'hips', (0, 0, .465)), ('chest', 'spine', (0, 0, .505)),
         ('neck', 'chest', (0, 0, .842)), ('head', 'neck', (0, 0, .892)), ('antenna', 'head', (-.012, 0, 1.243)),
         ('arm_L', 'chest', _arm(0)), ('fore_L', 'arm_L', _arm(.135)), ('hand_L', 'fore_L', _arm(.260)),
         ('thigh_L', 'hips', (0, .112, .300)), ('shin_L', 'thigh_L', (0, .116, .200)), ('foot_L', 'shin_L', (0, .120, .098))]
BONES = [b for n, p, h in BONES for b in ([(n, p, h)] if not n.endswith('_L') else
         [(n, p, h), (n[:-1] + 'R', p[:-1] + 'R' if p.endswith('_L') else p, (h[0], -h[1], h[2]))])]
HEAD = {n: Vector(h) for n, _, h in BONES}
PARTS = ('head', 'antenna', 'arm_L', 'arm_R', 'leg_L', 'leg_R', 'chest_plate', 'back_plate', 'bolt', 'spring')

hx = MT.hexc
# where years of fists have landed: centre (Blender axes), radius, strength
HITS = (((.232, .000, .622), .085, 1.0), ((.226, -.055, .665), .060, .55), ((.226, .070, .585), .070, .50), ((.10, -.20, .600), .070, .35), ((.150, -.115, .400), .080, .45), ((.10, .05, 1.245), .080, .5))


def gym(colour, rough, wear, **k):
    """Enamel of a club-owned machine: dents, chips where it is hit, glove marks, a little of the attackers' yellow."""
    return {**MT.paint(hx(colour), rough, wear=wear, grime=.5, primer=hx('#c2ad84'), scratch=.8), 'kind': 'gym', **k}


PALETTE = dict(
    blue=gym('#2f86b0', .31, .56), old=gym('#8fb8a4', .42, .55), red=gym('#a5281f', .38, .50), target=gym('#b3281d', .44, .56), cream=gym('#e3d7b6', .46, .55),
    stencil=gym('#e8dfc6', .5, .50, under=hx('#2f86b0'), primer=hx('#2a789e')),
    leather=dict(kind='leather', color=hx('#96241b'), rough=.46, worn=hx('#c4694a')), strap=dict(kind='leather', color=hx('#5d3218'), rough=.52, worn=hx('#a87345')),
    thread=MT.solid(hx('#e4d8b8'), .8, grime=.6), tape=MT.solid(hx('#d8ccae'), .80, grime=1.1, grain=.6, weave=.35), pad=MT.solid(hx('#dccfae'), .62, grime=.8, grain=.4),
    rubber=MT.solid((.022, .022, .024), .62, grain=.5, edge=.35), sole=MT.solid(hx('#d2c6a6'), .66, grime=1.0, grain=.4),
    frame='gunmetal', steel='machined_steel', dark='black_oxide', cast='cast_aluminium', bolt=MT.metal((.42, .41, .40), .32, edge=.5), brass='brass', copper='copper',
    chrome='hard_chrome', cable='braid', wire_r=MT.solid(hx('#a3271c'), .45), wire_y=MT.solid(hx('#d8c9a0'), .45), black='soot', burnt='soot', torn=MT.metal((.50, .49, .47), .36, edge=.6),
    hot=MT.glow((1.0, .20, .03), 2.4), light=MT.glow((1.0, .52, .14), 2.4), eye_L=MT.solid((.8, .8, .75), .1), eye_R=MT.solid((.8, .8, .75), .1), face=MT.solid((.02, .02, .02), .1))


def _leather(n, s):
    """Old gym leather: pebble grain, creases, dry worn high spots, dark seams."""
    pos, edge, cave, ao = n.surface()
    broad, mid = n.noise(pos, 7.0, 3), n.noise(pos, 52.0, 5, .62)
    q = n.node('TexVoronoi', feature='DISTANCE_TO_EDGE')
    n.put(q.inputs['Vector'], n.mix(.012, pos, n.noise(pos, 60.0, 2, color=True)))
    n.put(q.inputs['Scale'], 210.0)
    peb = n.step(q.outputs[0], .0, .22)
    crease = n.step(n.math('ABSOLUTE', n.math('SUBTRACT', n.noise(n.stretch(pos, (.4, .3, .8), (1, 1, 1.8)), 16.0, 4, .6, .6), .5)), .0, .035)
    occ = n.step(ao, .92, .30)
    cavity = n.sat(n.add(n.mul(occ, .8), n.mul(cave, .5)))
    worn = n.mul(n.step(n.add(n.add(n.mul(edge, .55), n.mul(n.math('SUBTRACT', mid, .5), .9)), n.mul(n.math('SUBTRACT', broad, .5), .9)), .16, .62), .55)
    c = n.mix(n.step(broad, .3, .7), tuple(x * .62 for x in s['color']), s['color'])
    c = n.mix(n.mul(n.inv(peb), .40), c, tuple(x * .35 for x in s['color']))
    c = n.mix(worn, c, s['worn'])
    c = n.mix(n.mul(n.inv(crease), .34), c, tuple(x * .3 for x in s['color']))
    c = n.mix(n.mul(cavity, .75), c, (.022, .014, .010))
    r = n.add(s['rough'] - .08, n.mul(n.noise(pos, 15.0, 4), .20))
    r = n.sat(n.lerp(n.mul(worn, .8), r, .66))
    r = n.sat(n.lerp(n.mul(cavity, .7), r, .8))
    h = n.add(n.mul(peb, .55), n.mul(crease, .9))
    n.finish(c, r, 0.0, n.bump(h, .0007, .75), n.sat(n.mul(edge, .7)), cavity, 0.0)


def _gym(n, s):
    pos, edge, cave, ao = n.surface()
    broad, mid = n.noise(pos, 5.0, 3), n.noise(pos, 44.0, 5, .62)
    rim = n.math('POWER', n.attr('kb_edge', 'Fac'), 1.6)
    hit = None
    for c, r, k in HITS:
        q = n.node('VectorMath', operation='DISTANCE')
        n.put(q.inputs[0], pos)
        q.inputs[1].default_value = c
        m = n.mul(n.step(q.outputs['Value'], r, r * .15), k)
        hit = m if hit is None else n.math('MAXIMUM', hit, m)
    order = n.add(n.math('MAXIMUM', n.mul(edge, .66), n.mul(rim, .52)), n.add(n.mul(n.math('SUBTRACT', mid, .5), 1.15), n.mul(n.math('SUBTRACT', broad, .5), .75)))
    order = n.add(order, n.mul(n.step(mid, .64, .72), n.mul(n.step(broad, .50, .66), .42)))
    order = n.add(order, n.mul(hit, .30))
    t = .78 - .52 * s['wear']
    chip = n.step(order, t, t + .03)
    prime = n.math('SUBTRACT', n.step(order, t - .075, t - .045), chip, clamp=True)
    scr = n.mul(n.scratches(pos, s['scratch']), n.inv(chip))
    occ = n.step(ao, .90, .25)
    cavity = n.sat(n.add(n.mul(occ, .85), n.mul(cave, .65)))
    dirt = n.sat(n.mul(n.mul(cavity, n.step(mid, .30, .62)), s['grime'] * 1.5))
    base = n.mix(n.step(broad, .3, .7), tuple(c * .80 for c in s['color']), s['color'])
    lum = sum(c * w for c, w in zip(s['color'], (.21, .72, .07)))
    base = n.mix(n.mul(n.step(n.noise(pos, 15.0, 4), .5, .75), .20), base, tuple(c * .62 + lum * .55 for c in s['color']))
    # rubbed-on marks: rubber black, and paint of the fighters who trained here
    zone = n.sat(n.add(n.mul(hit, .85), n.mul(n.step(n.noise(pos, 6.0, 2), .56, .70), .45)))
    streak = n.step(n.noise(n.stretch(pos, (.5, .2, .9), (13, 46, 60)), 1.0, 4, .6), .56, .64)
    streak2 = n.step(n.noise(n.stretch(pos, (.9, .4, .1), (52, 15, 60)), 1.0, 4, .6), .60, .66)
    c = n.mix(n.mul(n.mul(streak, zone), .55), base, (.030, .028, .027))
    c = n.mix(n.mul(n.mul(streak2, n.step(hit, .15, .7)), .75), c, (.66, .34, .015))
    c = n.mix(n.mul(scr, .55), c, tuple(min(1, x * .7 + .16) for x in s['color']))
    c = n.mix(prime, c, s['primer'])
    c = n.mix(chip, c, n.mix(n.step(mid, .35, .7), tuple(x * .55 for x in s['under']), s['under']))
    c = n.mix(n.mul(dirt, .85), c, (.026, .021, .016))
    r = n.add(s['rough'] - .07, n.mul(n.noise(pos, 13.0, 5, .65, .8), .18))
    r = n.add(r, n.mul(hit, .13))
    r = n.lerp(n.mul(streak, zone), r, .62)
    r = n.lerp(scr, r, .5)
    r = n.lerp(prime, r, .7)
    r = n.lerp(chip, r, n.add(.27, n.mul(mid, .22)))
    r = n.sat(n.lerp(dirt, r, .80))
    m = n.sat(n.mul(chip if s['under'] == (.55, .53, .50) else 0.0, n.inv(dirt)))
    h = n.add(n.mul(n.inv(chip), .16), n.mul(n.inv(scr), .035))
    nrm = n.bump(n.noise(pos, 13.0, 1, .4), .008, .30)                        # sheet that was beaten flat again
    v = n.node('TexVoronoi', feature='SMOOTH_F1')                             # round dings, one in three cells
    n.put(v.inputs['Vector'], pos)
    n.put(v.inputs['Scale'], 11.0)
    q = n.node('SeparateColor')
    n.put(q.inputs[0], v.outputs['Color'])
    nrm = n.bump(n.math('MAXIMUM', n.step(v.outputs['Distance'], .06, .30), n.inv(n.step(q.outputs[0], .52, .60))), .0030, .55, nrm)
    nrm = n.bump(h, .0012, 1.0, nrm)
    nrm = n.bump(n.noise(pos, 420.0, 1), .00006, .5, nrm)
    n.finish(c, r, m, nrm, n.sat(order), cavity, n.inv(chip))


MT._BUILD['leather'] = _leather
MT._BUILD['gym'] = _gym
hi = lambda: Q.grooves                       # paint marks, thread and engraving exist only in the bake source


class Soft:
    """Skin weights along an axis: list of (bone, t), t = 0 at a, 1 at b."""
    def __init__(self, stops, a, b):
        self.stops, self.a, self.b = stops, Vector(a), Vector(b)

    def mirrored(self):
        f = lambda v: Vector((v.x, -v.y, v.z))
        return Soft([(sw(b), t) for b, t in self.stops], f(self.a), f(self.b))

    def weights(self, V):
        d = np.array(self.b - self.a)
        t = np.clip((V - np.array(self.a)) @ d / (d @ d), 0, 1)
        x = np.array([q for _, q in self.stops])
        W = np.zeros((len(V), len(x)))
        for i in range(len(x) - 1):
            k = np.clip((t - x[i]) / max(x[i + 1] - x[i], 1e-9), 0, 1)
            k = k * k * (3 - 2 * k)
            on_ = (t >= x[i]) & ((t < x[i + 1]) | (i == len(x) - 2))
            W[on_, i], W[on_, i + 1] = 1 - k[on_], k[on_]
        W[t < x[0]] = np.eye(len(x))[0]
        return [b for b, _ in self.stops], np.round(W * 32) / 32


def sw(n):
    return n[:-1] + ('R' if n[-1] == 'L' else 'L') if n[-2:] in ('_L', '_R') else n


class Spar:
    def __init__(self):
        self.items = []                      # [geo, material, bone, part, side, twin]

    def add(self, g, mat, bone, part, xf=None, mirror=None):
        """mirror None: by the part or bone name. Mirrored twins share texture."""
        for q, m, b in Group().add(g, mat, None, xf).items:
            b = bone
            mir = mirror if mirror is not None else (part[-2:] == '_L' or (isinstance(b, str) and b[-2:] == '_L'))
            i = len(self.items)
            self.items.append((q, m, b, part, 'L' if mir else 'C', i + 1 if mir else i))
            if mir:
                self.items.append((q.xf(MIRROR), m, b.mirrored() if isinstance(b, Soft) else sw(b), sw(part), 'R', i))
        return self


# ------------------------------------------------------------- small hardware
def screw(d=.020, mat='bolt', slot=True, turn=20.0):
    """Pan head with a slot, on a washer: honest hardware-shop screw."""
    if P._tiny(d):
        return Group()
    r = d / 2
    g = Group()
    if hi():
        g.add(lathe([(0, -r * .2), (r * 1.4, -r * .2), (r * 1.4, r * .15, r * .05), (r * .6, r * .15)], 24), 'steel')
    n = 36 if hi() else 9
    a = np.arange(n) * TAU / n
    rows = [(r, 0), (r, r * .34), (r * .86, r * .52), (r * .55, r * .62), (r * .2, r * .65)] if hi() else [(r * 1.15, 0), (r * 1.05, r * .34), (r * .7, r * .6)]
    V_, F = [], []
    m = M(rot=(0, 0, turn))
    for q, z in rows:
        x, y = q * np.cos(a), q * np.sin(a)
        zz = np.where(np.abs(y) < r * .13, z - (r * .28 if hi() and slot and z > r * .3 else 0), z)
        V_.append(np.c_[x, y, zz])
    V_.append([[0, 0, r * (.37 if hi() and slot else .65)]])
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(rows) - 1) for j in range(n)]
    F += [((len(rows) - 1) * n + j, (len(rows) - 1) * n + (j + 1) % n, len(rows) * n) for j in range(n)]
    return g.add(Geo(np.concatenate(V_), F), mat, xf=m)


def gear(r, w, teeth, mat='brass', holes=5):
    """Spur gear about Z with a hub and lightening holes."""
    n = teeth * (8 if hi() else 4)
    ph = np.array([0, .16, .34, .5]) if not hi() else np.array([0, .06, .18, .24, .42, .5, .75, .99])
    a = np.concatenate([(k + ph * (1 if hi() else 1.0)) * TAU / teeth for k in range(teeth)])
    rr = np.tile([.88, 1.04, 1.04, .88] if not hi() else [.88, .90, 1.02, 1.04, 1.04, 1.02, .90, .88], teeth) * r
    n = len(a)
    ring_ = lambda q, z: np.c_[q * np.cos(a), q * np.sin(a), np.full(n, z)]
    rows = [ring_(np.full(n, r * .30), -w / 2), ring_(rr, -w / 2), ring_(rr, w / 2), ring_(np.full(n, r * .76), w / 2), ring_(np.full(n, r * .74), w * .22), ring_(np.full(n, r * .36), w * .22), ring_(np.full(n, r * .34), w * .75), ring_(np.full(n, r * .16), w * .75)]
    if not hi():
        rows = [rows[k] for k in (1, 2, 3, 6)]
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(rows) - 1) for j in range(n)]
    g = Group([(Geo(np.concatenate(rows), F), mat, None)])
    g.add(lathe([(0, -w), (r * .16, -w), (r * .16, w * .95, r * .02), (0, w * .95)], 14), 'steel')
    if hi():
        for k in range(holes):
            q = TAU * k / holes
            g.add(lathe([(0, w * .225), (r * .10, w * .228), (r * .12, w * .222)], 20, rounded=False), 'black', xf=M((r * .55 * math.cos(q), r * .55 * math.sin(q), 0)))
    return g


def wires(pts, r=.0045, n=3, seed=1, mats=('wire_r', 'cable', 'wire_y')):
    rnd = random.Random(seed)
    g = Group()
    for i in range(n):
        o = [Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * r * 2.2 for _ in pts]
        c = curve([Vector(p) + q for p, q in zip(pts, o)], None if hi() else 3, .010)
        g.add(sweep(c, ngon(10 if hi() else 5, r)), mats[i % len(mats)])
    return g


def frayed(p, d, r=.0042, l=.05, seed=1, mat='wire_r'):
    """Torn wire hanging from p with copper strands."""
    rnd = random.Random(seed)
    d = Vector(d).normalized()
    p = Vector(p)
    j = lambda k: Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, .3))) * l * k
    c = curve([p - d * .02, p + d * l * .35, p + d * l * .7 + j(.18), p + d * l * .85 + j(.35)], 3 if not hi() else 8)
    g = Group([(sweep(c, ngon(5 if not hi() else 10, r)), mat, None)])
    e, t = Vector(c[-1]), (Vector(c[-1]) - Vector(c[-3])).normalized()
    for k in range(3):
        u = (t + Vector((rnd.uniform(-.5, .5), rnd.uniform(-.5, .5), rnd.uniform(-.5, .5)))).normalized()
        g.add(sweep([e - t * .004, e + u * r * 1.6, e + u * r * 4.2], ngon(4, r * .34)), 'copper')
    return g


def torn(r, h, seed=3, n=None):
    """Torn sleeve end about Z, closed: ragged metal lip, burnt floor, broken
    shaft with a hot fracture face."""
    rnd = random.Random(seed)
    n = n or (40 if hi() else 18)
    a = np.arange(n) * TAU / n
    k = sum(rnd.uniform(.4, 1) * np.sin(f * a + rnd.uniform(0, TAU)) / f ** .5 for f in (2, 3, 5, 7))
    k = (k - k.min()) / np.ptp(k)
    rows = [(r, -h * .8), (r, 0), (r * (1.0 + .16 * k), h * (.15 + .75 * k)), (r * (.95 + .16 * k), h * (.13 + .73 * k)), (r * .88, -h * .1), (r * .86, -h * .35)]
    V_ = np.concatenate([np.c_[np.broadcast_to(q, n) * np.cos(a), np.broadcast_to(q, n) * np.sin(a), np.broadcast_to(z, n)] for q, z in rows])
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(rows) - 1) for j in range(n)]
    g = Group([(Geo(V_, F), 'torn', None)])
    g.add(lathe([(r * .87, -h * .34), (0, -h * .34)], n, rounded=False), 'burnt')
    m = 12 if hi() else 7
    q = np.arange(m) * TAU / m
    jag = np.array([rnd.uniform(.25, 1) for _ in range(m)])
    s = r * .34
    V_ = np.concatenate([np.c_[s * np.cos(q), s * np.sin(q), np.full(m, -h * .34)], np.c_[s * np.cos(q), s * np.sin(q), h * (.1 + .35 * jag)], [[0, 0, h * .12]]])
    g.add(Geo(V_[:2 * m], [(j, (j + 1) % m, m + (j + 1) % m, m + j) for j in range(m)]), 'steel')
    g.add(Geo(V_[m:], [(j, (j + 1) % m, m) for j in range(m)], smooth=False), 'hot')
    return g


# --------------------------------------------------------------------- shells
def body_shell():
    return Shell(egg(.232, .272, .262, .555, 2.35, .17), 2.12)


def head_shell():
    return Shell(egg(.184, .216, .180, 1.070, 2.42, .12), 2.35)


U_BOWL, U_LO, U_HI = .438, .492, .795        # rim heights (z) are set in body(): the plates sit between


def front(S, u, v, tilt=.6, h=0.0):
    """Mount frame between surface normal and straight ahead, local Y up."""
    n = Vector(S.normal(u, v)) * (1 - tilt) + Vector((1, 0, 0)) * tilt
    return look(S.point(u, v, h), n, Vector((0, 1, 0)))


@contextmanager
def fine(span, turn=None):
    """Denser (or coarser) game mesh for one part, for example where a dent will be."""
    a, b = Q.span, Q.turn
    if not hi():
        Q.span, Q.turn = span, turn or b
    try:
        yield
    finally:
        Q.span, Q.turn = a, b


def trunk(r):
    S = body_shell()
    z = lambda q, v=0.0: S.u_at(q, v)
    b0, lo, hi_ = z(.440), z(.490), z(.783)
    # -- trunks: red steel bowl with a deck, side stripe and padded waistband
    r.add(cap_of(S, .0, b0, 0), 'red', 'hips', 'body')
    e = np.array([S.point(z(.424), 0.)[0], S.point(z(.424), .25)[1]])
    deck = lathe([(1.0, -.004), (1.0, .010), (.88, .010), (.86, .004), (.36, .004), (.35, .012), (.0, .012)] if hi() else [(1.0, .010), (.87, .007), (.0, .007)], 72 if hi() else 40, rounded=False)
    r.add(deck.xf(M((0, 0, .428)) @ Matrix.Diagonal((e[0] * .985, e[1] * .985, 1, 1))), 'frame', 'hips', 'body')
    if hi():
        r.add(plate(S, rect(z(.315, .25), b0, .228, .272, .002), .0006, .0002, .0002, back=None), 'cream', 'hips', 'body', mirror=True)
        r.add(piping(S, rect(.02, b0 - .012, .492, .4999, .001), .0012, 0, closed=False), 'dark', 'hips', 'body', mirror=False)
    band = hoop(S, z(.462), .027, .021, .001, sq=2.9)
    r.add(band, 'rubber', Soft([('hips', 0), ('spine', .5), ('chest', 1)], (0, 0, .438), (0, 0, .490)), 'body')
    if hi():
        for q in (.446, .478):
            r.add(hoop(S, z(q), .0016, .0014, .0195), 'rubber', Soft([('hips', 0), ('spine', .5), ('chest', 1)], (0, 0, .438), (0, 0, .490)), 'body')
    r.add(P.bellows((0, 0, .436), (0, 0, .512), ('hips', 'chest'), (.185, .215), 4 if hi() else 2, .10), 'rubber', Soft([('hips', 0), ('chest', 1)], (0, 0, .44), (0, 0, .508)), 'body')
    # leg sockets
    for _ in (1,):
        F = M((0, .112, .309), (180, 0, 0))
        r.add(lathe([(.030, -.03), (.068, -.03), (.068, .010, .006), (.060, .018, .004), (.048, .018, .004), (.046, .0), (.0, .0)]), 'dark', 'hips', 'body', F, mirror=True)
    # -- upper frame: side strips with the shoulder sockets, collar, hoops, posts
    r.add(plate(S, rect(lo, hi_, .2115, .2885, .010), .0085, .001, .0025, groove=(.008, .0018, .0012), back='full'), 'blue', 'chest', 'body', mirror=True)
    F = look(S.point(z(.690, .25), .25), (0, 1, 0), (1, 0, 0))
    r.add(lathe([(.0, .004), (.050, .004), (.052, .012), (.053, .017, .003), (.060, .017, .004), (.065, .006, .004), (.065, -.014), (.05, -.02)]), 'blue', 'chest', 'body', F, mirror=True)
    r.add(P.around(screw(.0125), 6, .0575, 30), None, 'chest', 'body', F @ M((0, 0, .017)), mirror=True)
    r.add(cap_of(S, hi_ + .004, z(.812), .004), 'blue', 'chest', 'body')
    c = S.point(z(.812), 0.)[0]
    r.add(lathe([(.10, -.026), (.104, .002, .004), (.090, .012, .005), (.074, .016, .004), (.074, .028, .004), (.062, .030, .003), (.058, .018), (0, .018)] if hi() else [(.10, -.026), (.104, .0045), (.090, .012), (.074, .016), (.074, .030), (.060, .030), (.058, .018), (0, .018)], None if hi() else 28, rounded=hi()), 'cast', 'chest', 'body', M((0, 0, .804)))
    r.add(P.around(screw(.012), 8, .094), None, 'chest', 'body', M((0, 0, .8145)))
    for q, rr in ((.515, .0075), (.640, .0065), (.772, .0075)):
        u = z(q)
        n = 64 if hi() else 30
        v = np.arange(n) / n
        r.add(sweep(S.point(np.full(n, u), v, -.020), ngon(10 if hi() else 4, rr), closed=True), 'frame', 'chest', 'body')
    for v in (.13, .37):
        q = S.point(np.linspace(lo + .01, hi_ - .01, 9), np.full(9, v), -.020)
        r.add(sweep(q[::1 if hi() else 2], ngon(10 if hi() else 5, .0075)), 'frame', 'chest', 'body', mirror=True)
    r.add(cap_of(S, lo, hi_, -.034, .20, .30), 'frame', 'chest', 'body', mirror=True)
    # -- what beats inside: mainspring on a column, gears, motor, bottle, looms, pilot light
    r.add(lathe([(0, -.30), (.040, -.30), (.040, -.285, .004), (.020, -.27, .01), (.020, .07, .01), (.034, .085, .004), (.034, .12), (0, .12)]), 'steel', 'chest', 'body', M((0, 0, .730)))
    r.add(coil((0, 0, .505), (0, 0, .665), .062, 5, .013, ('chest', 'chest')), None, 'chest', 'body')
    r.add(lathe([(.02, 0), (.080, 0, .004), (.080, .010, .004), (.02, .010)]), 'dark', 'chest', 'body', M((0, 0, .664)))
    X = look((.105, 0, .700), (1, 0, .12), (0, 1, 0))
    r.add(bracket([(-.10, -.045, .02), (.10, -.045, .02), (.085, .040, .02), (-.085, .040, .02)], .006, .0012), 'cast', 'chest', 'body', X @ M((0, 0, -.022)))
    r.add(gear(.058, .012, 18), None, 'chest', 'body', X @ M((-.030, .004, .0)))
    r.add(gear(.034, .012, 11, 'steel'), None, 'chest', 'body', X @ M((.062, .006, .0), (0, 0, 9)))
    r.add(gear(.026, .010, 9), None, 'chest', 'body', X @ M((.020, -.066, .006), (0, 0, 12)))
    r.add(P.drive(.042, .085, 6, 'cast', 'steel', None, 6), None, 'chest', 'body', look((-.02, -.115, .615), (.25, -1, 0), (0, 0, 1)))
    r.add(lathe([(0, -.075), (.022, -.075, .02), (.036, -.055, .02), (.036, .045, .02), (.016, .066, .01), (.012, .085), (.017, .086, .003), (.017, .097, .003), (0, .097)]), 'copper', 'chest', 'body', look((-.075, .085, .610), (0, .1, 1)))
    # pilot light: a warm bulb in a wire cage, the last thing to go out
    L = look((.128, .058, .570), (1, .25, .1), (0, 1, 0))
    r.add(lathe([(0, -.03), (.024, -.03), (.024, -.004, .003), (.017, 0, .002), (0, 0)]), 'brass', 'chest', 'body', L)
    r.add(lathe([(.013, -.002), (.017, .012, .01), (.012, .028, .01), (0, .033)], 12), 'light', 'chest', 'body', L)
    for k in range(3):
        q = fillet([(-.023, -.006), (-.023, .036, .018), (.023, .036, .018), (.023, -.006)], seg=4 if hi() else 2)
        r.add(sweep(np.c_[q[:, 0], np.zeros(len(q)), q[:, 1]], ngon(5, .0016), up=(0, 1, 0)), 'steel', 'chest', 'body', L @ M(rot=(0, 0, 60 * k)))
    for i, w in enumerate((((.09, .05, .555), (.05, .13, .60), (.03, .14, .70), (.03, .05, .79)), ((.02, -.13, .64), (.09, -.13, .70), (.06, -.06, .78), (.02, -.03, .80)), ((-.08, .06, .54), (-.15, -.02, .56), (-.13, -.08, .68), (-.03, -.05, .79)))):
        r.add(wires(w, .0048, 3, i), None, 'chest', 'body')
    # -- neck: open coil with a loom inside, skinned chest > neck > head
    N = Soft([('chest', 0), ('neck', .45), ('head', 1)], (0, 0, .824), (0, 0, .896))
    r.add(coil((0, 0, .818), (0, 0, .904), .053, 4.4, .0125, ('chest', 'head')), None, N, 'body')
    r.add(lathe([(.027, 0), (.027, .09)], segs(.027, 9, 20), rounded=False), 'rubber', N, 'body', M((0, 0, .815)))
    # -- decoration of the fixed parts
    if hi():
        r.add(tape(S, z(.375, .87), .872, .034, .105, 24, .0006, seed=4), 'tape', 'hips', 'body')
        r.add(tape(S, z(.372, .87), .878, .034, .098, -52, .0016, seed=5), 'tape', 'hips', 'body')
    # -- wounds of the body, hidden while the part is on
    F = look((0, .245, .690), UP, (1, 0, 0))
    g = torn(.043, .030, 5)
    for k, a in enumerate((20, 150, 260)):
        g.add(frayed((.022 * math.cos(a), .022 * math.sin(a), -.004), (.3 * math.cos(a), .3 * math.sin(a), 1), .0040, .075, k + 3, ('wire_r', 'cable', 'wire_y')[k]))
    r.add(g, None, 'chest', 'wound_arm_L', F)
    F = M((0, .112, .300), (180, 0, 0))
    g = torn(.044, .030, 8)
    for k, a in enumerate((60, 200, 300)):
        g.add(frayed((.022 * math.cos(a), .022 * math.sin(a), -.004), (.2 * math.cos(a), .2 * math.sin(a), 1), .0040, .055, k + 13, ('wire_y', 'cable', 'wire_r')[k]))
    r.add(g, None, 'hips', 'wound_leg_L', F)
    g = torn(.030, .022, 11)
    for k, a in enumerate((0, 1.6, 3.1, 4.6)):
        g.add(frayed((.014 * math.cos(a), .014 * math.sin(a), 0), (.9 * math.cos(a), .9 * math.sin(a), 1), .0040, .085, k + 23, ('wire_r', 'cable', 'wire_y', 'wire_r')[k]))
    r.add(g, None, 'head', 'wound_head', M((0, 0, .905)))
    return S


def plates(r, S):
    z = lambda q, v=0.0: S.u_at(q, v)
    lo, hi_ = z(.490), z(.783)
    # -- chest and belly plate with the target
    o = rect(lo, hi_, -.208, .208, .014)
    with fine(.046):
        r.add(plate(S, o, .009, .001, .0034, groove=(.012, .0022, .0014), back='full'), 'blue', 'chest', 'chest_plate')
    c = (z(.622), 0.0)
    for q0, q1, m, h in ((0, .124, 'cream', .0110), (.077, .101, 'target', .0116), (0, .042, 'target', .0116)):
        if hi():
            r.add(ring(S, *c, q0, q1, h), m, 'chest', 'chest_plate')
    ends = [(lo + .055, .178), (hi_ - .05, .150)]
    for u, v in ends:
        for s in (1, -1):
            if (u, s) != (ends[1][0], -1):   # one is the big bolt that flies off
                r.add(screw(.021, turn=35 * s + u * 90), None, 'chest', 'chest_plate', S.frame(u, v * s, .010))
    # old repair: riveted patch in another colour, and tape that holds the paint down
    if True:
        q = outline(S, z(.545), .115, [(-.036, -.022, .008), (.036, -.022, .008), (.036, .022, .008), (-.036, .022, .008)], -11)
        r.add(plate(S, q, .0024, .010, .0010, back=None), 'old', 'chest', 'chest_plate')
        for x, y in ((-.028, -.015), (0, -.015), (.028, -.015), (-.028, .015), (0, .015), (.028, .015)):
            a, b = lay(S, z(.545), .115, (x, y), -11)[0]
            r.add(P.bolt(.0085, 'rivet'), None, 'chest', 'chest_plate', S.frame(a, b, .0124))
    if hi():
        r.add(tape(S, z(.548), -.158, .034, .100, 22, .0104, seed=2), 'tape', 'chest', 'chest_plate')
    # -- back plate with number 00 (reads the same mirrored), handle and vent
    r.add(plate(S, rect(lo, hi_, .292, .708, .014), .009, .001, .0034, groove=(.012, .0022, .0014), back='full'), 'blue', 'chest', 'back_plate')
    if hi():
        for x in (-.040, .040):
            for s in (1, -1):
                a = np.linspace(-80, 80, 15) if s > 0 else np.linspace(100, 260, 15)
                sup = lambda q, w, h: (w * math.copysign(abs(math.cos(q)) ** .62, math.cos(q)), h * math.copysign(abs(math.sin(q)) ** .62, math.sin(q)))
                p = [(*sup(math.radians(k), .031, .047), .001) for k in a] + [(*sup(math.radians(k), .013, .029), .001) for k in a[::-1]]
                r.add(thin(S, outline(S, z(.640, .5), .5, [(q[0] + x, q[1], q[2]) for q in p]), .0101), 'stencil', 'chest', 'back_plate')
    r.add(P.handle(.125, .034, .0085, 'steel'), None, 'chest', 'back_plate', S.frame(z(.738, .5), .5, .0095) @ M(rot=(0, 0, 90)))
    r.add(lathe([(.0088, -.036), (.0125, -.036, .003), (.0130, 0, .02), (.0125, .036, .003), (.0088, .036)]), 'strap', 'chest', 'back_plate', S.frame(z(.738, .5), .5, .0435) @ M(rot=(0, 0, 90)) @ M(rot=(0, 90, 0)))
    r.add(P.vent(.12, .046, 4, .012, 'dark', 'cast'), None, 'chest', 'back_plate', S.frame(z(.538, .5), .5, .0085) @ M(rot=(0, 0, 90)))
    for u, v in ((lo + .055, .322), (hi_ - .05, .350)):
        for s in (1, -1):
            r.add(screw(.021, turn=50 * s + u * 70), None, 'chest', 'back_plate', S.frame(u, .5 + (v - .5) * s, .010))
    # inside of both plates: ribs, so that a fallen plate has a real back
    for v0, part in ((0.0, 'chest_plate'), (.5, 'back_plate')):
        for q in (.565, .705):
            v = np.linspace(v0 - .155, v0 + .155, 12 if hi() else 7)
            r.add(sweep(S.point(np.full(len(v), z(q)), v, -.004), [(-.004, -.008), (.004, -.008), (.004, .006), (-.004, .006)]), 'frame', 'chest', part)
    # -- wounds: torn flanges on the frame and sprung springs, one per opening
    for v0, part, sd in ((0.0, 'wound_chest_plate', 1), (.5, 'wound_back_plate', 9)):
        rnd = random.Random(sd)
        for u, v in ((lo + .02, -.17), (lo + .02, .16), (hi_ - .03, -.13), (hi_ - .03, .14), (z(.64), -.195), (z(.63), .196)):
            up = 1 if u < .6 else -1
            k = [(-.016, -.012 * up), (.016, -.012 * up), (.013 + rnd.uniform(-.006, .004), .016 * up), (.002, .008 * up), (-.010, .019 * up)]
            T_ = plate(S, [(*q, .001) for q in lay(S, u, v0 + v, k)], .003, .004, .0008, back='full')
            c0 = Vector(S.point(u, v0 + v, .005))
            ax = Vector(S._at(S.V, u, v0 + v)).normalized()
            r.add(T_.xf(Matrix.Translation(c0) @ Matrix.Rotation(rnd.uniform(.25, .7) * -up, 4, ax) @ Matrix.Translation(-c0)), 'blue' if hi() and False else 'torn', 'chest', part)
        s = 1 if v0 == 0 else -1
        c = [Vector((.10 * s, -.05, .60)), Vector((.17 * s, -.06, .60)), Vector((.235 * s, -.05, .575)), Vector((.27 * s, -.03, .52))]
        C = curve(c, 24 if hi() else 12)
        T = np.gradient(C, axis=0)
        T /= np.linalg.norm(T, axis=1, keepdims=True)
        t = np.linspace(0, 1, 9 * (18 if hi() else 6) + 1)
        q = np.c_[[np.interp(t, np.linspace(0, 1, len(C)), C[:, k]) for k in range(3)]].T
        tt = np.c_[[np.interp(t, np.linspace(0, 1, len(C)), T[:, k]) for k in range(3)]].T
        x = np.cross(tt, [0, 1, 0])
        x /= np.linalg.norm(x, axis=1, keepdims=True)
        y = np.cross(tt, x)
        a = (t * 9 * TAU)[:, None]
        r.add(sweep(q + (x * np.cos(a) + y * np.sin(a)) * .017, ngon(6 if hi() else 3, .0028)), 'steel', 'chest', part)
        for k, (p, d) in enumerate((((.14 * s, .08, .72), (.6 * s, .2, -.6)), ((.15 * s, -.10, .70), (.7 * s, -.3, -.4)), ((.12 * s, .02, .74), (.8 * s, 0, -.2)))):
            r.add(frayed(p, d, .0045, .10, sd + k, ('wire_r', 'cable', 'wire_y')[k]), None, 'chest', part)
    # -- the two loose bits: the big bolt of the chest plate and the spring that holds the waist together
    F = S.frame(ends[1][0], -ends[1][1], .010)
    w = .030
    r.add(rings([(0, 0), (.021, 0), (.021, .003), (hexr(w / 2), .003), (hexr(w / 2), .0145), (hexr(w / 2 - .0015), .016), (0, .016)], 24 if hi() else 12), 'bolt', 'chest', 'bolt', F)
    r.add(lathe([(0, .001), (.0085, .001), (.0085, -.045), (.0065, -.05), (0, -.05)], 10, rounded=False), 'bolt', 'chest', 'bolt', F)
    a, b = Vector(S.point(z(.402, .79), .79, .012)), Vector(S.point(z(.540, .79), .79, .014))
    d = (b - a).normalized()
    out = Vector(S.normal(z(.46, .79), .79))
    a, b = a + out * .018, b + out * .014
    q = coil(a + d * .012, b - d * .012, .0115, 9, .0034, ('chest', 'chest'), closed=False)
    r.add(q, 'steel', Soft([('hips', 0), ('chest', 1)], a, b), 'spring')
    for e, k in ((a, 1), (b, -1)):
        n = Vector(S.normal(*S.find(e)))
        h = curve([e + d * .014 * k + n * .0115, e + d * .004 * k, e - n * .012, e - n * .026], 3 if not hi() else 7)
        r.add(sweep(h, ngon(5 if not hi() else 8, .0017)), 'steel', 'hips' if k > 0 else 'chest', 'spring')
        r.add(lathe([(0, -.004), (.013, -.004), (.013, .004, .001), (.007, .006, .001), (.007, .012, .001), (0, .012)], 12), 'dark', 'hips' if k > 0 else 'chest', 'body', look(e - n * .022, n))


def head(r):
    H = head_shell()
    z = lambda q, v=0.0: H.u_at(q, v)
    A = lambda g, m, **k: r.add(g, m, 'head', 'head', **k)
    with fine(.09, 27):
        A(cap_of(H, 0, 1), 'blue')
    # neck socket, broken plug inside the coil
    A(lathe([(.040, -.012), (.040, -.002, .002), (.066, -.002, .004), (.070, .012, .004), (.070, .03)]), 'cast', xf=M((0, 0, .900)))
    g = torn(.036, .020, 21)
    for k, a in enumerate((.5, 2.4, 4.2)):
        g.add(frayed((.014 * math.cos(a), .014 * math.sin(a), 0), (.3 * math.cos(a), .3 * math.sin(a), 1), .0036, .040, k + 31, ('wire_r', 'cable', 'wire_y')[k]))
    A(g, None, xf=M((0, 0, .896), (180, 0, 0)))
    # -- headguard: brow roll, ears, cheeks, back with lacing, straps over the crown
    P_ = []
    brow = [(.630, -.245, .02), (.606, -.10, .05), (.618, 0, .05), (.606, .10, .05), (.630, .245, .02), (.750, .245, .03), (.768, .0, .05), (.750, -.245, .03)]
    P_.append((brow, .034, False))
    ear = [(.330, .172, .03), (.325, .322, .03), (.610, .335, .02), (.765, .335, .03), (.765, .252, .012), (.632, .252, .012), (.620, .178, .025)]
    P_.append((ear, .031, True))
    P_.append(([(.115, .128, .03), (.095, .240, .03), (.318, .242, .02), (.322, .168, .02)], .029, True))
    P_.append(([(.300, .342, .03), (.300, .494, .010), (.775, .494, .010), (.775, .342, .03)], .029, True))
    for o, t, mir in P_:
        ho = ()
        if o is ear:
            ho = (disc(H, .480, .250, .034, 14),)
        with fine(.052 if o is brow else Q.span):
            A(pad(H, o, t, .001, holes=ho), 'leather', mirror=mir)
        if hi():
            A(piping(H, [q[:2] for q in o], .0030, .003, .0012), 'thread', mirror=mir)
            for k in (.030, ):
                try:
                    A(stitches(H, [q[:2] for q in o], k, t + .0014, .0105, .0011), 'thread', mirror=mir)
                    A(piping(H, [q[:2] for q in o], .0011, t + .0006, k), 'black', mirror=mir)
                except Exception as ex:
                    print('stitch', ex)
    for v0 in (0, .5):                       # crown straps front and back meet at the antenna boss
        A(plate(H, [(.775, v0 - .036, .004), (.775, v0 + .036, .004), (.965, v0 + .11, .004), (.965, v0 - .11, .004)], .0052, .001, .0018, back=None), 'strap')
        if hi():
            for s in (1, -1):
                A(stitches(H, [(.785, v0 + s * .029), (.955, v0 + s * .085)], 0, .0068, .0095, .0010, False), 'thread')
    # lacing on the back of the guard
    n = 5
    for k in range(n):
        for s in (1, -1):
            u0, u1 = .36 + k * .085, .36 + (k + 1) * .085 if k < n - 1 else .36 + k * .085 + .04
            q = [H.point(u0, .5 - s * .030, .029), H.point((u0 + u1) / 2, .5, .037), H.point(u1, .5 + s * .030, .029)]
            A(sweep(curve(q, 3 if not hi() else 8), ngon(5 if not hi() else 8, .0034)), 'pad')
    for s in (1, -1):                        # loose ends of the bow
        q = [H.point(.36, .5, .036), H.point(.33, .5 + s * .035, .050), H.point(.27, .5 + s * .055, .040), H.point(.20, .5 + s * .045, .052)]
        A(sweep(curve(q, 4 if not hi() else 8), ngon(5 if not hi() else 8, .0034)), 'pad')
    # chin strap with buckle
    A(plate(H, rect(.052, .120, -.150, .150, .004), .0050, .004, .0016, back=None), 'strap')
    F = H.frame(.086, .055, .009)
    A(bracket([(-.017, -.013, .004), (.017, -.013, .004), (.017, .013, .004), (-.017, .013, .004)], .004, .0010, [[(-.012, -.008, .002), (.012, -.008, .002), (.012, .008, .002), (-.012, .008, .002)]]), 'steel', xf=F @ M((0, 0, .002)))
    # ears: small round speakers in the holes of the guard
    F = H.frame(.480, .250, .0)
    A(lathe([(0, .0), (.036, 0), (.036, .022, .003), (.029, .030, .004), (.024, .030, .003), (.022, .024), (.0, .026)]), 'cast', xf=F, mirror=True)
    if hi():
        for k in range(3):
            A(P.around(Group([(lathe([(0, .0262), (.0022, .0262), (.0022, .024)], 10, rounded=False), 'black', None)]), (1, 6, 12)[k], (.0, .008, .016)[k]), None, xf=F, mirror=True)
    # -- lamp eyes: deep bezels that look ahead, dome glass is its own mesh
    E = front(H, .482, .0745 / 1.0 * .92, .62)
    R_ = .0560
    A(lathe([(.0, -.004), (R_ * .98, -.004), (R_ * .99, .010), (R_ * 1.02, .017, .002), (R_ * 1.12, .019, .004), (R_ * 1.19, .010, .004), (R_ * 1.22, -.035)], 44 if hi() else 26), 'dark', xf=E, mirror=True)
    A(lathe([(R_ * 1.195, -.03), (R_ * 1.27, -.03), (R_ * 1.27, .000, .004), (R_ * 1.195, .003, .002)], 44 if hi() else 26), 'rubber', xf=E, mirror=True)
    if hi():
        A(P.around(P.bolt(.006, 'button', washer=False), 6, R_ * 1.105, 30), None, xf=E @ M((0, 0, .0175)), mirror=True)
    for s, m in ((1, 'eye_L'), (-1, 'eye_R')):
        G = E if s > 0 else MIRROR @ E @ MIRROR
        q = [(R_ * 1.0, .008), (R_ * .90, .0145), (R_ * .72, .0205), (R_ * .48, .0255), (R_ * .24, .0282), (0, .0290)]
        g = lathe(q, 32 if hi() else 26, rounded=False)
        uv = .5 + g.v[:, :2] / (2 * R_)
        g = g.xf(G)
        g.uv = uv if s > 0 else np.c_[uv[:, 0], 1 - uv[:, 1]]
        r.add(g, m, 'head', m, mirror=False)
    # -- mouth: a third lamp, small and flat, with its own glass
    w, h, u0 = .152, .152 * 144 / 256, .335
    n = 40 if hi() else 24

    def pill(kx, ky):
        a = np.arange(n) * TAU / n
        f = lambda q: np.sign(q) * np.abs(q) ** .72
        return np.c_[w / 2 * .97 * kx * f(np.cos(a)), .0345 * ky * f(np.sin(a))]
    p = lay(H, u0, 0, pill(1.05, 1.11))
    A(sweep(H.point(p[:, 0], p[:, 1], .0022), [(.0058 * c, .0070 * s) for c, s in ngon(12 if hi() else 6, 1)], closed=True), 'rubber')
    V_, UV, ks = [], [], (1.0, .72, .36)
    for k in ks:
        q = pill(k, k)
        p = lay(H, u0, 0, q)
        V_.append(H.point(p[:, 0], p[:, 1], .0018 + .0055 * (1 - k * k)))
        UV.append(.5 + q / (w, h))
    g = Geo(np.concatenate(V_ + [[H.point(u0, 0., .0073)]]), [(a * n + j, a * n + (j + 1) % n, (a + 1) * n + (j + 1) % n, (a + 1) * n + j) for a in range(len(ks) - 1) for j in range(n)] + [((len(ks) - 1) * n + j, (len(ks) - 1) * n + (j + 1) % n, len(ks) * n) for j in range(n)])
    g.uv = np.concatenate(UV + [[[.5, .5]]])
    r.add(g, 'face', 'head', 'face')
    # tape cross on the brow roll, old scars
    if hi():
        A(tape(H, .715, -.135, .030, .088, 38, .0345, seed=7), 'tape')
        A(tape(H, .715, -.132, .030, .082, -44, .0357, seed=8), 'tape')
    # -- antenna boss on the crown
    b = HEAD['antenna']
    A(lathe([(.036, -.014), (.036, -.004, .003), (.024, .001, .003), (.020, .007, .003), (.010, .007), (.008, -.004), (0, -.004)]), 'cast', xf=M((b.x, 0, b.z)))
    a = lambda g, m, **k: r.add(g, m, 'antenna', 'antenna', **k)
    a(coil((b.x, 0, b.z - .002), (b.x, 0, b.z + .066), .0085, 8, .0036, ('antenna', 'antenna')), 'steel', )
    a(lathe([(0, -.006), (.0062, -.006), (.0062, .062), (0, .062)], 8, rounded=False), 'dark', xf=M((b.x, 0, b.z)))
    B = Shell([(.004, .004, 0), (.017, .017, .003), (.0275, .0275, .016), (.036, .036, .038), (.037, .037, .056), (.029, .029, .075), (.014, .014, .085), (.003, .003, .087)], 2.0, M((b.x, 0, b.z + .060)))
    a(cap_of(B, 0, 1), 'leather')
    a(lathe([(.012, -.004), (.013, .002, .002), (.009, .007, .002), (0, .007)], 12), 'brass', xf=M((b.x, 0, b.z + .060)))
    a(lathe([(.010, 0), (.007, .005, .002), (0, .006)], 10), 'brass', xf=M((b.x, 0, b.z + .1455)))
    if hi():
        for k in range(8):
            q = np.linspace(.04, .96, 40)
            a(sweep(B.point(q, np.full(40, k / 8), .0001), ngon(6, .0012)), 'black')
            a(stitches(B, [(.10, k / 8 + .018), (.90, k / 8 + .018)], 0, .0004, .008, .0008, False), 'thread')
    a(torn(.0085, .012, 41, 9), None, xf=M((b.x, 0, b.z - .004), (180, 0, 0)))
    g = torn(.013, .014, 43, 11)
    g.add(frayed((.004, 0, 0), (.6, .3, 1), .0028, .05, 45, 'wire_r')).add(frayed((-.004, 0, 0), (-.7, -.2, 1), .0028, .04, 46, 'cable'))
    r.add(g, None, 'head', 'wound_antenna', M((b.x, 0, b.z + .004)))


def arm(r):
    a, f, h = (HEAD[k] for k in ('arm_L', 'fore_L', 'hand_L'))
    d = Vector(UP).normalized()
    F = look(a, d, (1, 0, 0))
    A = lambda g, m, b='arm_L', **k: r.add(g, m, b, 'arm_L', **k)
    # shoulder ball, torn shaft behind it
    A(lathe([(0, -.044), (.026, -.036, .01), (.043, -.012, .01), (.044, .010, .01), (.034, .030, .006), (0, .034)]), 'steel', xf=F)
    A(torn(.024, .018, 51, 12), None, xf=F @ M((0, 0, -.036), (180, 0, 0)))
    A(lathe([(.028, .022), (.044, .024, .004), (.044, .036, .004), (.036, .040, .003), (0, .040)]), 'steel', xf=F)
    # corrugated arm, bends over the elbow
    P0, P1 = a + d * .036, f + d * .030
    W = Soft([('arm_L', 0), ('arm_L', .52), ('fore_L', 1.0)], P0, P1)
    r.add(P.bellows(P0, P1, ('arm_L', 'fore_L'), (.035, .035), 7, .20), None, W, 'arm_L')
    # forearm can with a painted band
    G = look(f + d * .028, d, (1, 0, 0))
    A(lathe([(0, 0), (.037, 0), (.041, .004, .003), (.041, .012, .003), (.047, .016, .004), (.052, .070, .004), (.046, .076, .003), (.046, .082, .003), (.030, .084), (0, .084)]), 'blue', 'fore_L', xf=G)
    if hi():
        A(lathe([(.0495, .038), (.0502, .0382), (.0514, .053), (.051, .0532)], 64, rounded=False), 'cream', 'fore_L', xf=G)
    A(P.around(screw(.011), 2, .0500, 90).xf(Matrix.Identity(4)) if False else Group(), None, 'fore_L')
    for s in (0, 180):
        q = G @ M(rot=(0, 0, s)) @ M((.0475, 0, .028), (0, 90, 0))
        A(screw(.012), None, 'fore_L', xf=q)
    # wrist, then the focus mitt: palm faces forward and asks for it
    W2 = Soft([('fore_L', 0), ('hand_L', 1)], f + d * .108, h + d * .014)
    r.add(P.bellows(f + d * .106, h + d * .018, ('fore_L', 'hand_L'), (.031, .031), 2, .18), None, W2, 'arm_L')
    c = h + d * .092 + Vector((.010, 0, 0))
    up = -d
    x = Vector((1, .10, 0)).normalized()
    m = look(c, x, up.cross(x))              # local Z = palm, local Y up the arm
    B = Shell([(.004, .004, -.034), (.060, .062, -.033), (.084, .088, -.022), (.094, .098, -.002), (.090, .094, .018), (.076, .080, .029), (.060, .063, .0265), (.034, .036, .021), (.004, .004, .019)], 2.45, m)
    A(cap_of(B, 0, 1), 'leather', 'hand_L')
    A(lathe([(0, -.010), (.034, -.010, .004), (.040, .006, .004), (.036, .020, .004), (0, .020)]), 'strap', 'hand_L', xf=look(h + d * .006, d, (1, 0, 0)))
    if hi():
        pr = [(k, float(np.interp(k, [0, .035, .0615, .078], [.019, .021, .0265, .029]))) for k in np.linspace(0, .058, 16)]
        A(lathe([(q, y + .0006 + .0016 * max(0, 1 - q / .008)) for q, y in pr[::-1]], 96, rounded=False), 'pad', 'hand_L', xf=m)
        A(lathe([(q, y + .0013 + .0016 * max(0, 1 - q / .008)) for q, y in pr[::-1] if q < .026], 96, rounded=False), 'target', 'hand_L', xf=m)
        v = np.arange(120) / 120
        A(sweep(B.point(np.full(120, .575), v, .0004), ngon(8, .0032), closed=True), 'black', 'hand_L')
        A(stitches(B, [(.655, k) for k in np.arange(48) / 48], 0, .0003, .0105, .0012), 'thread', 'hand_L')
        A(stitches(B, [(.50, k) for k in np.arange(48) / 48], 0, .0003, .0105, .0012), 'thread', 'hand_L')
    # strap over the back of the mitt with a buckle
    s = Loft.from_fn(lambda u, v: np.c_[(v - .5) * .150, (u - .5) * .040, -.0345 - .012 * np.cos((v - .5) * math.pi) + .030 * np.abs(v - .5) ** 3 * 8], 1)
    A(plate(s, rect(.0, 1., .04, .96, .004), .0045, .0, .0014, back='full'), 'strap', 'hand_L', xf=m)
    A(bracket([(-.014, -.024, .004), (.014, -.024, .004), (.014, .024, .004), (-.014, .024, .004)], .0045, .001, [[(-.009, -.019, .002), (.009, -.019, .002), (.009, .019, .002), (-.009, .019, .002)]]), 'steel', 'hand_L', xf=m @ M((.028, 0, -.052), (180, 0, 0)))


def leg(r):
    t, s, f = (HEAD[k] for k in ('thigh_L', 'shin_L', 'foot_L'))
    A = lambda g, m, b='thigh_L', **k: r.add(g, m, b, 'leg_L', **k)
    A(lathe([(0, .020), (.030, .020, .006), (.045, .004, .004), (.045, -.012, .004), (.036, -.018, .004), (0, -.018)][::-1]), 'steel', xf=M(t))
    A(torn(.026, .018, 61, 12), None, xf=M(t + Vector((0, 0, .016))))
    P0, P1 = t + Vector((0, 0, -.012)), s + Vector((0, 0, -.018))
    r.add(P.bellows(P0, P1, ('thigh_L', 'shin_L'), (.041, .041), 6, .20), None, Soft([('thigh_L', 0), ('thigh_L', .45), ('shin_L', 1)], P0, P1), 'leg_L')
    # shin can
    A(lathe([(0, -.092), (.040, -.092), (.047, -.088, .004), (.054, -.030, .006), (.050, -.018, .004), (.042, -.014, .003), (0, -.014)]), 'blue', 'shin_L', xf=M(s))
    if hi():
        A(lathe([(.0520, -.056), (.0528, -.0555), (.0541, -.042), (.0536, -.0415)], 64, rounded=False), 'cream', 'shin_L', xf=M(s))
    # -- boxing boot: soft shaft, laces, bumper toe, thick gum sole
    y = f.y
    m = M((0, y, 0), (0, 0, 7))
    T = Loft([sec(.055, .060, .054, 2.3, -.006), sec(.085, .057, .053, 2.2, -.008), sec(.120, .058, .056, 2.1, -.007), sec(.150, .064, .061, 2.1, -.004)], m, None)
    A(sleeve(T, 0, 1, .0055, .0, .0025) if hi() else cap_of(T, 0, 1, .0055), 'leather', 'foot_L')
    A(hoop(T, .965, .010, .0095, .003, None if hi() else 4, r=.05 if hi() else .03), 'pad', 'foot_L')
    B = Shell([(.02, .012, .016, .022), (.095, .058, .018, .022), (.108, .066, .036, .024), (.103, .064, .060, .019), (.082, .057, .080, .004), (.058, .050, .094, -.010), (.02, .02, .100, -.012)], 2.45, m)
    with fine(.10, 30):
        A(cap_of(B, 0, 1), 'leather', 'foot_L')
    toe = [(.16, -.170, .02), (.16, .170, .02), (.44, .155, .03), (.56, 0, .05), (.44, -.155, .03)]
    A(plate(B, toe, .0048, .0006, .0022, back=None), 'blue', 'foot_L')
    if hi():
        A(stitches(B, [(.18, .185), (.45, .172), (.60, 0), (.45, -.172), (.18, -.185)], 0, .0004, .009, .0010, False), 'thread', 'foot_L')
    # tongue and laces up the front
    for k in range(5):
        p, q = ((.066 - .013 * k, .074 + .013 * k) if k < 2 else (.0555, .100 + .0155 * (k - 2)))
        for s_ in (1, -1):
            e = [Vector((p, -.026 * s_, q)), Vector((p + .010, 0, q + .006)), Vector((p, .026 * s_, q + .012))]
            A(sweep(curve(e, 3 if not hi() else 8), ngon(4 if not hi() else 8, .0033)), 'pad', 'foot_L', xf=m)
    # sole
    so = [(.022 + .116 * math.copysign(abs(math.cos(a)) ** .80, math.cos(a)), .073 * math.copysign(abs(math.sin(a)) ** .80, math.sin(a)) * (1 + .06 * math.cos(a)), .004 if hi() else 0) for a in np.arange(40 if hi() else 20) * TAU / (40 if hi() else 20)]
    if hi():
        A(bracket(so, .024, .005), 'sole', 'foot_L', xf=m @ M((0, 0, .0125)))
    else:                                         # same slab with five rings and two flat caps
        n, q = len(so), np.array(so)[:, :2]
        c = q.mean(0)
        V_ = [np.c_[c + (q - c) * (1 - k / np.linalg.norm(q - c, axis=1))[:, None], np.full(n, z)] for k, z in ((.005, .0005), (.0012, .0022), (0, .0055), (0, .0195), (.0012, .0228), (.005, .0245))]
        F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(5) for j in range(n)]
        F += [(6 * n, (j + 1) % n, j) for j in range(n)] + [(5 * n + j, 5 * n + (j + 1) % n, 6 * n + 1) for j in range(n)]
        A(Geo(np.concatenate(V_ + [[(*c, .0005), (*c, .0245)]]), F), 'sole', 'foot_L', xf=m)
    if hi():
        A(sweep([(p[0] * 1.0, p[1] * 1.012, .0145) for p in so], ngon(8, .0016), closed=True), 'red', 'foot_L', xf=m)


def build():
    r = Spar()
    S = trunk(r)
    plates(r, S)
    head(r)
    arm(r)
    leg(r)
    return r
