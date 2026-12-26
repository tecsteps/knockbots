"""HALO's third coat: relief, inlay and wear cut into the finished maps, without Blender. After ../repaint.py halo, once.

    python3 coat.py            changes export/textures and the pictures in export/halo.glb; refuses to run twice (textures/coat.txt)
    python3 coat.py OUT [ATLAS.pkl]   only writes the maps into OUT, for trying things out

What she lacked beside VOLT: at fight distance every shell was one white area and every feather a white paddle.
feathers    a gold shaft and slanted barbs, each barb a thin tile that lies on the next one. The third left one is cracked and has never been repaired
shells      one inlaid gold thread along the rim, one cut across every large shell, sunk screws beside the cuts, slots in the calves
machinery   the dark tubes in the arms and legs become bellows with bright ribs, the ring gets a degree scale: now one sees it turn
wear        with a cause: dust from the floor up, scuffed toes, soot and heat colours round the calf thrusters, grease below the joints
All relief is one height map in metres; colour, gloss, shade and the normal map follow from it."""
import json
import os
import sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE + '/../titan')
from atlas import Atlas, noise, step  # noqa: E402
B = {b['name']: (np.array(b['head']), np.array(b['tail'])) for b in json.load(open(HERE + '/export/halo.json'))['bones']}
GOLD = np.array([.86, .57, .235])
line = lambda d, w: np.exp(-(d / w) ** 2)                                           # a thread of half width w at distance d
unit = lambda v: v / np.linalg.norm(v)


def mix(a, b, t):
    a, b, t = np.asarray(a), np.asarray(b), np.asarray(t)
    if t.ndim and 3 in (a.shape[-1:] + b.shape[-1:]) and t.shape[-1:] != (3,): t = t[..., None]
    return a + (b - a) * t


def grid(q):
    """Metres per texel along u and v, 0 over a border."""
    out = []
    for ax in (1, 0):
        a, b = np.roll(q.pos, -1, ax), np.roll(q.pos, 1, ax); fa, fb = (np.roll(q.part, s, ax) == q.part for s in (-1, 1))
        d = np.where((fa & fb)[..., None], (a - b) / 2, np.where(fa[..., None], a - q.pos, np.where(fb[..., None], q.pos - b, 0))); out.append((np.linalg.norm(d, axis=-1), fa, fb))
    return out


def relief(q, h):
    """Tangent space slopes of a height map (glTF: green points to the top of the picture)."""
    s = []
    for (m, fa, fb), ax, g in zip(grid(q), (1, 0), (-1, 1)):
        d = np.where(fa & fb, (np.roll(h, -1, ax) - np.roll(h, 1, ax)) / 2, np.where(fa, np.roll(h, -1, ax) - h, np.where(fb, h - np.roll(h, 1, ax), 0))); s.append(g * np.clip(d / np.maximum(m, 2e-4), -1.1, 1.1))
    return np.stack(s, -1)


class Coat:
    def __init__(self, q):
        self.q, n = q, q.pos.shape[:2]; self.h = np.zeros(n, 'f4'); self.gold = np.zeros(n, 'f4'); self.dark = np.zeros(n, 'f4'); self.bright = np.zeros(n, 'f4')
        self.shade = np.ones(n + (3,), 'f4'); self.rough = np.zeros(n, 'f4')

    def on(self, i): return self.q.part == i

    def groove(self, at, d, w=.0011, deep=.0011, gold=False):
        """d: distance to the middle of the cut in metres."""
        k = line(d, w); self.h[at] -= deep * k; self.dark[at] = np.maximum(self.dark[at], .92 * line(d, w * .95))
        if gold: self.gold[at] = np.maximum(self.gold[at], step(1 - np.abs(d - w * 2.7) / (w * 1.5), .0, .6)); self.h[at] += .0005 * step(1 - np.abs(d - w * 2.7) / (w * 1.6), 0, .8)

    def thread(self, at, d, w=.0011):
        k = step(1 - np.abs(d) / (w * 1.7), .0, .55); self.gold[at] = np.maximum(self.gold[at], k); self.h[at] += .0005 * k; self.dark[at] = np.maximum(self.dark[at], .45 * line(np.abs(d) - w * 1.9, w * .5))

    def screw(self, at, c, r=.0042):
        p = self.q.pos[at]; o = p - c; d = np.linalg.norm(o, axis=-1); near = d < r * 2.4
        if not near.any(): return
        n = unit(self.q.nrm[at][near].mean(0)); a = unit(np.cross(n, (.31, .72, .62))); s = np.abs(o[near] @ a); d = d[near]; ix = tuple(v[near] for v in at)
        self.gold[ix] = np.maximum(self.gold[ix], step(1 - d / r, 0, .22)); self.h[ix] += -.0012 * line(d - r * 1.18, r * .22) + .0009 * step(1 - d / r, 0, .5) - .0011 * line(s, r * .17) * (d < r * .72)
        self.dark[ix] = np.maximum(self.dark[ix], np.maximum(.85 * line(d - r * 1.2, r * .2), .9 * line(s, r * .17) * (d < r * .7)))


def cracks(p, seed, size):
    """Distance to the nearest wall between the cells of a scattered set of points."""
    from scipy.spatial import cKDTree
    r = np.random.default_rng(seed); lo, hi = p.min(0) - size, p.max(0) + size; n = max(8, int(np.prod(np.maximum(hi - lo, size)) / size ** 3)); c = r.uniform(lo, hi, (min(n, 6000), 3)); d, i = cKDTree(c).query(p, k=2); a, b = c[i[:, 0]], c[i[:, 1]]
    return ((d[:, 1] ** 2 - d[:, 0] ** 2) / (2 * np.linalg.norm(b - a, axis=1)))


def feather(C, i, P):
    q = C.q; at = np.nonzero(C.on(i)); bone = P['bone']; side = -1 if bone.endswith('_L') else 1
    head, tail = B[bone[:-1] + 'L']; m = np.array([1, 1, -side]); head, tail = head * m, tail * m; L = np.linalg.norm(tail - head); d = (tail - head) / L
    n = q.nrm[at].mean(0); n = unit(n - d * (n @ d)); a = unit(np.cross(n, d)); p = q.pos[at] - head; s = p @ d / L; c = p @ a; bent = bone.endswith('03_L')
    if bent: s = np.linalg.norm(p, axis=1) / L * 1.0
    # the shaft runs in the middle of the porcelain
    k = np.clip((s * 60).astype(int), 0, 60); lo, hi = np.full(61, 9.), np.full(61, -9.); np.minimum.at(lo, k, c); np.maximum.at(hi, k, c); ok = hi > lo; x = np.arange(61)
    mid = np.interp(s * 60, x[ok] + .5, ((lo + hi) / 2)[ok]); half = np.interp(s * 60, x[ok] + .5, ((hi - lo) / 2)[ok]); half = np.maximum(half, .004); t = c - mid; u = np.abs(t) / half
    w = .0030 * (1.12 - s); C.thread(at, t, w)
    # barbs: they leave the shaft towards the tip and bend back to it at the rim
    step_ = .036 * (.62 + .38 * L / .92); b = (s * L - .95 * np.abs(t) - .006 * np.sin(u * 3)) / step_ + (t > 0) * .5 + .17 * i; j = np.floor(b); f = b - j
    r = lambda z: (np.sin(j * 127.1 + z * 311.7 + (t > 0) * 74.7 + i * 19.3) * 43758.5453) % 1.
    free = step(np.abs(t), w * 1.6, w * 3.0); edge = np.minimum(f, 1 - f) * step_ * .72
    C.h[at] += free * (.0016 * f - .0004); C.dark[at] = np.maximum(C.dark[at], free * .80 * line(edge, .0010 + .0004 * u))
    split = (r(2) > .80) & (u > .45); C.dark[at] = np.maximum(C.dark[at], split * free * .55 * line((f - .5) * step_ * .72, .0007) * step(u, .45, .7))
    under = .74 + .26 * step(f, .02, .52); tone = under * (.93 + .12 * r(1)); cool = mix(np.array([.90, .96, 1.05]), np.array([1.05, 1.0, .93]), np.clip(.15 + .9 * s + .25 * (r(3) - .5), 0, 1))
    root = .80 + .20 * step(s, .30, .62); C.shade[at] *= mix(np.ones(3), (tone * root)[:, None] * cool, np.maximum(free, .25)); C.rough[at] += free * (.05 * r(4) + .09 * line(f - .05, .18))
    if bent:                                                          # the only thing on her that is bent, and nobody has ever repaired it: open cracks, and the gold of the shaft has sprung off there
        e = cracks(q.pos[at], 11, .052); g = step(.17 - np.abs(s - .66) + .05 * (noise(q.pos[at], 40, 5) - .5), 0, .05); v = line(e, .0011) * g; C.gold[at] *= 1 - g; C.h[at] -= .0010 * v; C.dark[at] = np.maximum(C.dark[at], .92 * v)


def cut(C, at, f, lip=1, screws=5, about=None, gold=True):
    """A cut along f = 0 (a function of the position, in metres), with sunk screws on one side of it."""
    p = C.q.pos[at]; e = 1e-4; F = f(p); g = np.sqrt(sum(((f(p + np.eye(3)[k] * e) - F) / e) ** 2 for k in range(3))); n = C.q.nrm[at]; G = np.stack([(f(p + np.eye(3)[k] * e) - F) / e for k in range(3)], -1); G = G - n * (G * n).sum(-1, keepdims=True); g = np.maximum(np.linalg.norm(G, axis=-1), .25)
    d = F / g * lip; C.groove(at, d, gold=gold); near = np.abs(d + .0115) < .0012
    if not screws or near.sum() < 40: return
    P, inner = p[near], C.q.rim[at][near] > .010; P = P[inner]
    if len(P) < 20: return
    c = P[[np.linalg.norm(P - P.mean(0), axis=1).argmax()]]           # evenly along the cut: always the point furthest from those that are there
    while len(c) < screws:
        D = np.linalg.norm(P[:, None] - c[None], axis=-1).min(1)
        if D.max() < .024: break
        c = np.vstack([c, P[D.argmax()]])
    for x in c: C.screw(at, x)


def shells(C, t):
    q = C.q; quiet = ('wound', 'cap_', 'decal')
    limb = {'thigh_L': [lambda p: p[:, 1] - .865 - .55 * (p[:, 0] - .02)], 'shin_L': [lambda p: p[:, 1] - .455 + .50 * (p[:, 0] - .03), lambda p: p[:, 1] - .235 - .4 * p[:, 0]], 'forearm_L': [], 'upperarm_L': []}
    axis = lambda b: (B[b][0], unit(B[b][1] - B[b][0]))
    for i, P in enumerate(q.P):
        if P['texels'] < 6000 or any(k in P['mesh'] for k in quiet): continue
        b, at = P['bone'], np.nonzero(C.on(i))
        if 'feather' in b:
            if P['cov'] > .9: feather(C, i, P)
            continue
        if b == 'x_ring': continue
        if P['cov'] > .9 and P['rgb'][1] > .38:
            m = q.rim[at]; C.thread(at, np.where(m < .099, m, 9) - (.0105 if P['texels'] > 30000 else .0075), .0010)
            if P['texels'] < 14000: continue
            if b in ('thigh_L', 'shin_L'):
                for f in limb[b]: cut(C, at, f)
            elif b in ('forearm_L', 'upperarm_L'):
                o, a = axis(b); L = .30; w = (q.pos[at] - o) @ a; lo, hi = w.min(), w.max()
                if hi - lo > .07: z = lo + (hi - lo) * (.40 if b == 'forearm_L' else .56); cut(C, at, lambda p: (p - o) @ a - z - .10 * (p[:, 0]), screws=6)
            elif b == 'head' and P['hi'][1] > 1.95: cut(C, at, lambda p: p[:, 0] + .055 + .55 * (p[:, 1] - 1.92) + 1.8 * (p[:, 1] - 1.92) ** 2, screws=4)
            elif b == 'head': cut(C, at, lambda p: p[:, 1] - 1.775 - .9 * (p[:, 0] - .10), screws=3)
            elif b == 'spine_03' and P['lo'][0] > .04: cut(C, at, (lambda p: p[:, 1] - 1.555 - .35 * np.abs(p[:, 2]) - 3.2 * p[:, 2] ** 2) if P['hi'][1] > 1.6 else (lambda p: p[:, 1] - 1.415 - .30 * np.abs(p[:, 2])), screws=5)
            elif b == 'pauldron_R': cut(C, at, (lambda p: np.abs(p[:, 0]) - .040 - .25 * (1.65 - p[:, 1])) if P['texels'] > 60000 else (lambda p: p[:, 1] - 1.600 + .3 * np.abs(p[:, 0])), screws=6)
            elif b == 'hips': cut(C, at, lambda p: p[:, 1] - 1.055 - .5 * np.abs(p[:, 2]), screws=4)
            elif b == 'x_wing_R': C.thread(at, np.hypot(q.pos[at][:, 1] - 1.555, q.pos[at][:, 0] + .182) - .030, .0012)
            if b == 'shin_L' and P['texels'] > 1e5:                   # inlet slots of the calf thruster
                p = q.pos[at]; x = p[:, 1] - .345 + .35 * (p[:, 0] - .02); k = np.round(x / .0135); inb = (np.abs(k) <= 2) & (np.abs(p[:, 0] - .022 - .004 * k) < .021); d = np.abs(x - k * .0135)
                e = np.maximum(d - .0028, np.abs(p[:, 0] - .022 - .004 * k) - .019); o = step(-e, -.0008, .0010) * inb; C.h[at] -= .0035 * o; C.dark[at] = np.maximum(C.dark[at], .97 * o)
                C.gold[at] = np.maximum(C.gold[at], inb * line(e - .0016, .0011) * (1 - o))
        elif b.startswith('act_') and P['texels'] > 500:                 # the rams: polished rods, dark barrels with two brass collars. What moves shall be seen moving
            if b.endswith('_b'): C.bright[at] = 1.6
            else:
                p = q.pos[at]; a = np.linalg.svd(p[::37] - p.mean(0), full_matrices=False)[2][0]; w = p @ a; lo, hi = w.min(), w.max(); u = (w - lo) / max(hi - lo, 1e-4)
                C.gold[at] = np.maximum(C.gold[at], np.maximum(step(.055 - np.abs(u - .10), 0, .01), step(.055 - np.abs(u - .88), 0, .01))); C.dark[at] = np.maximum(C.dark[at], .8 * np.maximum(line(u - .19, .015), line(u - .79, .015)))
        elif P['cov'] < .1 and P['texels'] > 60000 and b in ('upperarm_L', 'forearm_L', 'thigh_L', 'shin_L') and P['rgb'][1] < .2:
            o, a = axis(b); w = (q.pos[at] - o) @ a / .0150; f = w - np.floor(w); r = step(np.abs(f - .5), .40, .12); C.h[at] += .0030 * np.sin(np.pi * f) ** .8; C.dark[at] = np.maximum(C.dark[at], .75 * step(np.abs(f - .5), .36, .49)); C.bright[at] = np.maximum(C.bright[at], .9 * r)


def scale(C):
    """The ring: a degree scale all round, three times the same third, so that a clip may end on the picture it began with."""
    q = C.q; o, t = B['x_ring']; n = unit(t - o); u = unit(np.cross(n, (0, 1, 0))); v = np.cross(n, u)
    for i, P in enumerate(q.P):
        if P['bone'] != 'x_ring' or P['texels'] < 1500: continue
        at = np.nonzero(C.on(i)); p = q.pos[at] - o; g = np.degrees(np.arctan2(p @ v, p @ u)) % 120; arc = np.radians(1) * .262
        d5 = np.abs((g + 2.5) % 5 - 2.5) * arc; d30 = np.abs((g + 15) % 30 - 15) * arc; block = step(.0085 - np.minimum(np.abs(g - 45), np.abs(g - 105)) * arc / 1.0, 0, .0008); C.h[at] -= .0010 * np.maximum(line(d5, .0011), line(d30, .0024))
        if P['cov'] > .5: C.dark[at] = np.maximum.reduce([C.dark[at], .9 * line(d5, .0012), .97 * line(d30, .0030), .95 * block])
        else: C.dark[at] = np.maximum(C.dark[at], .8 * np.maximum(line(d5, .0012), line(d30, .0030)))


def paint(q, nm):
    C = Coat(q); shells(C, q); scale(C); p = q.pos; n = q.nrm; bc, orm, wm = q.bc.copy(), q.orm.copy(), q.wm.copy(); white = wm[..., 2] * step(bc[..., 1], .33, .48)
    slope = relief(q, C.h); hollow = np.clip(-C.h / .0014, 0, 1); lum = bc.mean(-1)
    bc *= mix(np.ones(3), C.shade, white)
    # machined steel on the ribs of the bellows, black rubber between them
    ribs = C.bright; grain = noise(p, 420, 9, 2); rod = np.clip(ribs - 1, 0, .5) * 2; ribs = np.minimum(ribs, 1); bc = mix(bc, mix(np.array([.34, .335, .33]), np.array([.62, .62, .63]), rod) * (.72 + .5 * grain[..., None]), ribs * .85); orm[..., 1] = mix(orm[..., 1], .30 + .16 * grain - .14 * rod, ribs * .85); orm[..., 2] = mix(orm[..., 2], .95, ribs * .85)
    dk = C.dark * (1 - C.gold); bc = mix(bc, np.array([.030, .029, .031]), dk * .94); orm[..., 1] = mix(orm[..., 1], .62, dk); orm[..., 1] += C.rough * white; orm[..., 0] *= 1 - .45 * dk
    # old gold: dull where nobody touches it, bright on the raised edges
    g = C.gold; own = step((bc[..., 0] - bc[..., 2]) / np.maximum(bc[..., 0], 1e-3), .30, .55) * step(orm[..., 2], .3, .7) * (bc[..., 0] > .2)
    bc = mix(bc, GOLD * (.86 + .22 * noise(p, 90, 4, 2)[..., None]), g); orm[..., 1] = mix(orm[..., 1], .24, g); orm[..., 2] = mix(orm[..., 2], .96, g); wm[..., 2] *= 1 - g
    patina = own * step(noise(p, 30, 8, 3), .46, .66) * step(q.rim, .001, .006); bc = mix(bc, bc * np.array([.62, .55, .50]), patina * .75); orm[..., 1] = mix(orm[..., 1], .46, patina * .8); orm[..., 1] = mix(orm[..., 1], .17, own * line(q.rim, .0022))
    # wear, always with a cause
    fine, mid = noise(p, 230, 3, 3), noise(p, 38, 2, 3); low = p[..., 1]; foot = np.array([part['bone'].startswith(('foot', 'toe')) for part in q.P] + [False])[q.part]; up = np.clip(n[..., 1], 0, 1)
    dust = np.clip(step(low, .52, .02) * (.08 + .42 * step(mid * .7 + fine * .3, .40, .68)) + .08 * up * step(mid, .5, .7) * (low < .7), 0, .72) * white; bc = mix(bc, np.array([.235, .205, .170]), dust * .62); orm[..., 1] = mix(orm[..., 1], .58, dust * .8)
    scuff = foot * line(q.rim, .0055) * step(fine * .6 + mid * .4, .44, .60) * white; hand = np.array([part['bone'].startswith(('hand', 'index', 'middle', 'pinky', 'ring_', 'thumb')) for part in q.P] + [False])[q.part]; scuff = np.maximum(scuff, .8 * hand * line(q.rim, .0022) * step(fine, .45, .62) * white)
    bc = mix(bc, np.array([.205, .185, .165]), scuff * .85); orm[..., 1] = mix(orm[..., 1], .72, scuff)
    # calf thruster: straw, brown, violet, then soot, by distance from its flap
    fh, ft = B['x_flap_L']; z = np.where(p[..., 2:3] > 0, -1, 1) * p[..., 2:3]; pl = np.concatenate([p[..., :2], z], -1); d = np.linalg.norm((pl - (fh * .35 + ft * .65)) * np.array([1.25, .72, 1.]), axis=-1) + .022 * (mid - .5); leg = np.array([part['bone'].startswith(('shin', 'x_flap', 'foot')) for part in q.P] + [False])[q.part]
    k = leg * white * step(d, .112, .040); heat = mix(mix(np.array([1.0, .93, .74]), np.array([.80, .58, .40]), step(d, .100, .076)), np.array([.42, .40, .52]), step(d, .078, .058)); bc = mix(bc, bc * heat, k); soot = leg * white * step(d, .066, .036) * (.5 + .5 * mid); bc = mix(bc, np.array([.035, .032, .030]), soot * .80); orm[..., 1] = mix(orm[..., 1], .66, soot)
    # grease that crept out of the joints and ran down: only near a dark neighbour, longer below it
    gap = np.clip(line(q.rim, .010) * step(noise(p * np.array([1, .16, 1]), 150, 6, 2), .52, .70), 0, 1) * white * step(np.abs(n[..., 1]), .8, .4); greasy = np.array([part['bone'].startswith(('thigh', 'kneecap', 'shin', 'upperarm', 'forearm')) for part in q.P] + [False])[q.part]
    bc = mix(bc, bc * np.array([.44, .36, .28]), gap * greasy * .55)
    # the old normal map stays, the new slopes come on top
    s = nm[..., :2] * 2 - 1; z = np.sqrt(np.clip(1 - (s ** 2).sum(-1), .05, 1)); s = s / z[..., None] + slope * 1.0; w = 1 / np.sqrt(1 + (s ** 2).sum(-1)); nn = np.concatenate([s * w[..., None], w[..., None]], -1) * .5 + .5
    orm[..., 1] = np.clip(orm[..., 1], .05, 1); orm[..., 2] = np.clip(orm[..., 2], 0, 1)
    return dict(bc=bc.astype('f4'), orm=orm.astype('f4'), wm=wm.astype('f4')), nn.astype('f4')


def main(out=None, pkl=None):
    d = HERE + '/export'; mark = d + '/textures/coat.txt'
    if not out and os.path.exists(mark): sys.exit('coat.py has already run on these pictures')
    if pkl: import pickle; A = pickle.load(open(pkl, 'rb'))
    else: A = Atlas('halo', d)
    src, A.dir = A.dir, os.path.abspath(out + '/..') if out else d
    if out: os.makedirs(out, exist_ok=True)
    A.dir = os.path.dirname(os.path.abspath(out)) if out else d
    for t in 'ab':
        q = A[t]; nm = np.asarray(Image.open(f'{d}/textures/halo_{t}_nm.png').convert('RGB'), 'f4') / 255; maps, nn = paint(q, nm); A.save(t, **maps)
        nn = np.where(q.ok[..., None], nn, nm); Image.fromarray((np.clip(nn, 0, 1) * 255 + .5).astype('u1')).save(f'{A.dir}/textures/halo_{t}_nm.png', compress_level=6)
    if not out:
        from rust import swap
        open(mark, 'w').write('coat.py\n'); swap(f'{d}/halo.glb', f'{d}/textures')


if __name__ == '__main__':
    main(*sys.argv[1:])
