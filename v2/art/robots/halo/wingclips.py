"""Adds HALO's own moving parts to her solved clips: six blades a side, ring, ring brace, calf flaps.

    KB_ANIM_WORK=W KB_BODY=halo python3 wingclips.py ANIM_DIR halo.glb halo.json CLIPS.glb OUT.glb

ANIM_DIR is a copy of art/anim whose rigs/halo.json was dumped from this halo.glb (see README).
Every clip has a wish for the wings (WISH). A search over fold and splay then finds, frame by frame, the path
nearest to that wish on which no blade goes into the floor, an arm, a leg or the head. The ring gets the same for its brace.
Prints what is left over, measured on the final keys."""
import json
import math
import os
import struct
import sys
import numpy as np

ANIM, MODEL, SIDE, SRC, OUT = [os.path.abspath(a) for a in sys.argv[1:6]]
os.chdir(ANIM)
sys.path[:0] = [ANIM, ANIM + '/tools']
os.environ['KB_ANIM_DIR'] = ANIM
import own                                                                          # noqa: F401  her stance and clips
import clips
import pack
import solver as S

SPLAY, REST, OPEN, FOLD = 24., np.array((79., 64., 50., 37., 25., 14.)), np.array((158., 136., 114., 92., 70., 48.)), np.array((17., 14.5, 12., 9.5, 7., 4.5))
C = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0.]])                          # glTF to stage axes
BONES = {b['name']: b for b in json.load(open(SIDE))['bones']}
P = lambda n, k='head': C @ np.array(BONES[n][k])
R = S.RIG
KS, SS = np.linspace(-1, 1, 13), np.array((12., 24., 37., 50., 63., 76., 90.))
splay_of = lambda k: SPLAY + 26 * max(k, 0) - 12 * max(-k, 0)
STATES = np.array([(k, s, 0.) for k in KS for s in SS])
LYING = np.array([(k, s, t) for k in np.linspace(-1, .8, 10) for s in (0., 14., 28., 44., 60., 76., 90., 104.) for t in (-75., -50., -25., 0., 25., 50.)])


def rot(axis, a):
    """Rotation matrices about one axis; a in radians, any shape."""
    x, y, z = np.asarray(axis, float) / np.linalg.norm(axis)
    K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    a = np.asarray(a, float)[..., None, None]
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * (K @ K)


# ------------------------------------------------------------------ rest geometry
ring_c = P('x_ring'); ring_n = P('x_ring', 'tail') - ring_c; ring_n /= np.linalg.norm(ring_n); brace = P('x_brace_ring'); RR = .262
u_ = np.cross(ring_n, (0, 1, 0)); u_ /= np.linalg.norm(u_); w_ = np.cross(ring_n, u_)
t_ = np.linspace(0, 2 * np.pi, 48, endpoint=False)
RING = ring_c + (RR + .012) * (np.cos(t_)[:, None] * u_ + np.sin(t_)[:, None] * w_)


def normal(q):
    sp = math.radians(SPLAY)
    return np.array((math.sin(sp), q * math.cos(sp), 0))


def feathers(q):
    """Per blade: pivot, direction, length, in rest space."""
    s = 'L' if q > 0 else 'R'
    o = []
    for i in range(6):
        h, t = P(f'x_feather_{i + 1:02d}_{s}'), P(f'x_feather_{i + 1:02d}_{s}', 'tail')
        o.append((h, (t - h) / np.linalg.norm(t - h), np.linalg.norm(t - h)))
    return o, P('x_wing_' + s)


def angles(k, lag=0.):
    k = np.asarray(k, float)[..., None]; kk = np.clip(k + lag * (np.arange(6) / 5 - .5), -1, 1)
    return np.where(kk > 0, REST + (OPEN - REST) * kk, REST + (REST - FOLD) * kk)


def blades(q, k, s, lag=0., tilt=0., own=0.):
    """Frames of the six blades in spine space: origin (.., 6, 3), axes (.., 6, 3, 3) = along, across, normal."""
    F, root = feathers(q); A = rot((0, 1, 0), np.radians(np.asarray(tilt, float))) @ rot((0, 0, 1), -q * np.radians(np.asarray(s, float) - SPLAY)); n = normal(q); a = angles(k, lag) + own; o, ax = [], []
    for i, (h, d, L) in enumerate(F):
        B = A @ rot(n, q * np.radians(a[..., i] - REST[i])); o.append((A @ (h - root)) + root)
        ax.append(np.stack([B @ d, B @ np.cross(n, d), B @ n], -2))
    return np.stack(o, -2), np.stack(ax, -3)


LEN = np.array([f[2] for f in feathers(1)[0]])


def body():
    """Vertices of the armour that a blade could meet, by bone; the trunk is left out, the wing grows from it."""
    d = np.load(S.WORK + '/mesh_halo.npz'); p, b, own = d['P'].reshape(-1, 3), d['B'].reshape(-1, 2)[:, 0], d['own'].ravel(); rng = np.random.default_rng(3); o = {}
    for i, n in enumerate(R.names):
        if n.startswith(('pauldron', 'upperarm', 'forearm', 'hand', 'middle_02', 'thigh', 'shin', 'foot', 'toe', 'head', 'hips')):
            v = np.unique(np.round(p[(b == i) & own], 3), axis=0)
            if len(v):
                o[i] = v[rng.permutation(len(v))[:200 if n[0] in 'puft' or n == 'head' else 120]]
    return o


BODY = body()


def inside(q, k, s, pts, lag=0., tilt=0., own=0.):
    """Depth (m) by which points stand in a blade slab; k, s of shape (N,), pts (N or 1, M, 3)."""
    o, ax = blades(q, k, s, lag, tilt, own); d = pts[..., None, :, :] - o[..., :, None, :]; L = LEN[:, None]
    x = np.einsum('...mj,...j->...m', d, ax[..., 0, :]); y = np.einsum('...mj,...j->...m', d, ax[..., 1, :]); z = np.einsum('...mj,...j->...m', d, ax[..., 2, :])
    u = x / L; w = .058 * np.sqrt(np.clip(1 - ((u - .52) / .50) ** 2, 0, 1)); hit = (np.abs(y) < w) & (u > .06) & (u < 1)
    return np.where(hit, np.clip(.011 - np.abs(z), 0, None), 0).sum((-1, -2))


def lows(q, k, s, M, lag=0., tilt=0., own=0.):
    """Lowest point of each blade above the floor."""
    o, ax = blades(q, k, s, lag, tilt, own); low = 9.
    for u, w in ((.35, .055), (.6, .058), (.8, .045), (.93, .025), (1., 0)):
        for g in (-1, 1):
            p = o + ax[..., 0, :] * (LEN * u)[:, None] + ax[..., 1, :] * w * g; low = np.minimum(low, np.einsum('...j,...j->...', p, np.broadcast_to(M[..., None, 2, :3], p.shape)) + M[..., None, 2, 3])
    return low


def floor(q, k, s, M, lag=0., tilt=0., own=0.):
    """Sum over blades of the depth below 8 mm above the floor. M: skin matrix of spine_03 (3, 4)."""
    o, ax = blades(q, k, s, lag, tilt, own); z = 0; low = 9.
    for u, w in ((.35, .055), (.6, .058), (.8, .045), (.93, .025), (1., 0)):
        for g in (-1, 1):
            p = o + ax[..., 0, :] * (LEN * u)[:, None] + ax[..., 1, :] * w * g; h = np.einsum('...j,...j->...', p, np.broadcast_to(M[..., None, 2, :3], p.shape)) + M[..., None, 2, 3]
            z = z + np.clip(.008 - h, 0, None).sum(-1); low = np.minimum(low, h.min(-1))
    return z, low


# ------------------------------------------------------------------ wishes: frame (or share of the clip): fold
def wish(n, c, s):
    m = c.n; t = clips and s.get('info', c.info).get('active'); A = lambda *k: ([k_[0] for k_ in k], [k_[1] for k_ in k])
    f = np.arange(m + 1); wave = lambda a, b, r=1, ph=0.: a + b * np.sin(2 * np.pi * r * f / m + ph)
    act = c.contacts[0]['frame'] if c.contacts else None
    # ground blows: wings stay behind the shoulder plane, tight against the turning back; the opening follows the blow
    if n == 'idle': K = A((0, -.10), (12, -.22), (40, .34), (60, .30), (92, .32), (108, .14), (122, -.04), (134, -.16), (146, -.10), (166, -.22), (196, -.22), (204, -.02), (212, -.16), (246, -.10), (284, .62), (300, .60), (311, -.34), (322, -.10), (346, .06), (384, .06), (402, -.10), (m, -.10))
    elif n.startswith('walk'): return wave(-.45, .05, 2), .12 * np.sin(4 * np.pi * f / m)
    elif n == 'duck_in': K = A((0, -.10), (m, -.6))
    elif n == 'duck': return wave(-.6, .03), None
    elif n == 'block': return wave(-.9, .02), None
    elif n == 'block_low': return wave(-.9, .02), None
    elif n.startswith('block'): K = A((0, -.9), (2, -.66), (m, -.9))
    elif n in ('jump', 'jump_f', 'jump_b'): K = A((0, -.10), (3, -.85), (8, .95), (12, .55), (18, .85), (30, 1), (m, .8))
    elif n == 'jump_start': K = A((0, -.10), (m * .4, -.8), (m, .5))
    elif n == 'jump_rise': return wave(.6, .2), None
    elif n == 'jump_apex': return wave(.85, .08), None
    elif n == 'jump_fall': return wave(.92, .06), None
    elif n.startswith('land'): K = A((0, .9), (m * .35, .1), (m, -.10))
    elif n == 'sig_ascension': K = A((0, -.10), (3.5, .95), (6, 1), (12, -.75), (18, -1), (23, -.9), (29, .9), (35, 1), (39.5, .1), (m, -.10))       # one full stroke lifts her, then a closed line, then a parachute
    elif n == 'sig_encore': K = A((0, -.6), (5, -.75), (9, -.95), (14, -.85), (23, .35), (m, .5))                                 # shut while she goes over and strikes, then they open slowly to land: a white fan that snaps open counts as a flash
    elif n == 'sig_encore_land': K = A((0, .25), (5, .40), (15, -.70), (19, -.6), (m, -.10))
    elif n.startswith('dive'): K = A((0, .6), (5, .95), (11, -.55), (18, -.7), (24, .4), (m, .9))                                                 # opens to turn over, sweeps back for the fall
    elif n.startswith('airjab'): K = A((0, .6), (act or 6, .1), (m, .9))
    elif n.startswith('low_'): K = A((0, -.6), (act or 5, -.5), (m, -.6))
    elif n == 'guard_break': K = A((0, -.9), (5, .8), (m * .6, .2), (m, -.10))
    elif n == 'hit_launch': K = A((0, -.10), (5, .8), (m, .6))
    elif n.startswith('hit_'): K = A((0, -.10), (3, .32), (9, -.45), (m * .75, -.05), (m, -.10))
    elif n == 'ko': K = A((0, -.10), (m * .14, -.9), (m * .27, -.8), (m * .44, .95), (m * .62, .85), (m, .5))           # folds the wings first and sinks with them shut; when she sits, the floor pushes the long blades up and out, and they sink to it like a fan
    elif n in ('ko', 'ko_trip', 'ko_air', 'ko_floor', 'ko_floor_over'): K = A((0, .5), (m, .5)) if 'floor' in n else A((0, -.10 if n in ('ko', 'ko_trip') else -.5), (m * .14, -.9), (m * .30, -.1), (m * .42, .5), (m, .5))     # folds the wings first; as she falls they give way and lie as a fan on the floor beside her
    elif n in ('tripped',): K = A((0, -.10), (4, .4), (12, -.7), (m - 8, -.4), (m, -.10))
    elif n == 'throw_lift_halo': K = A((0, -.10), (2.5, .85), (7, -.85), (11, .55), (15, .85), (18, .30), (22, 1), (29, 1), (34, .2), (m, -.10))      # up, one strong beat that lifts both, then spread; she sinks on them
    elif n.startswith('thrown'): K = A((0, -.10), (6, -.7), (16, .2), (26, -.6), (m, -.5))
    elif n.startswith('throw'): K = A((0, -.10), (7, -.7), (m - 6, -.3), (m, -.10))
    elif n == 'win_a': K = A((0, -.10), (30, -.35), (42, -.9), (58, .35), (74, .55), (100, 1), (m, 1))
    elif n == 'win_b': K = A((0, -.10), (40, .1), (62, .15), (100, -1), (m, -1))
    elif n == 'win_a_hold': return wave(1, .0), None
    elif n == 'win_b_hold': return wave(-1, .0), None
    elif n == 'intro': K = A((0, 1), (40, .95), (52, .7), (64, -.2), (m, -.10))
    elif n == 'select': return wave(.45, .22, 1, -1.2), .2 * np.sin(2 * np.pi * f / m)
    elif n.startswith('one_leg'): return wave(.45, .15, 1), None
    elif n.startswith('no_legs'): return wave(.35, .12, 1), None
    elif n.startswith('round') or n == 'sweep' or n.startswith('backfist'): K = A((0, -.10), (act * .5, -.8), (act, -.6), (act + 9, -.5), (m * .85, -.05), (m, -.10))
    elif act: K = A((0, -.10), (act * .55, -.75), (act, -.55), (min(act + 6, m * .6), -.5), (m * .85, -.05), (m, -.10))
    else: K = A((0, -.10), (m, -.10))
    x, y = np.array(K[0], float), np.array(K[1], float); o = np.zeros(m + 1)
    for i in range(len(x) - 1):                                          # eased pieces, no overshoot
        q = (f >= x[i]) & (f <= x[i + 1]); u = np.clip((f[q] - x[i]) / max(x[i + 1] - x[i], 1e-6), 0, 1); o[q] = y[i] + (y[i + 1] - y[i]) * (u * u * (3 - 2 * u))
    d = np.gradient(o)
    return o, np.clip(-6 * d, -.45, .45)                                  # the long blades trail the short ones


def ripple(n, m, q):
    """Degrees that each single blade adds to the common fan, (m + 1, 6). The wing is no board: the blades leave one after the other, the bent third one on the left comes late, sticks out and has to be shaken in."""
    f = np.arange(m + 1.)[:, None]; i = np.arange(6.)[None]; o = np.zeros((m + 1, 6)); bent = np.array([0, 0, 1., 0, 0, 0])[None] * (q > 0); up = lambda x, a, b: (lambda u: u * u * (3 - 2 * u))(np.clip((x - a) / (b - a), 0, 1))
    beat = lambda t0, amp, hz, d: np.where(f > t0, amp * np.exp(-np.maximum(f - t0, 0) / d) * np.sin(2 * np.pi * hz * np.maximum(f - t0, 0) / 30), 0)
    if n == 'idle':
        w = f - 5.5 * i; o += 13 * up(w, 246, 262) * (1 - up(w, 266, 286))                                      # the wave runs through the open fan
        o += bent * (-16 * up(f, 262, 274) * (1 - up(f, 316, 320)) + beat(318, 11, 5.5, 4.0))                      # stays behind when the others close
        o += beat(127, 3.0, 5, 5) * (.6 + .1 * i) + beat(204, 4.0, 5, 4) * (1 - .1 * i) + bent * (beat(60, 2.6, 4, 9) + beat(127, 4, 6, 5)); o += 1.4 * np.sin(2 * np.pi * f / 72 + .9 * i) - 1.4 * np.sin(.9 * i)
    elif n.startswith('walk'): o += 2.6 * np.sin(4 * np.pi * f / m - .75 * i) + bent * 2.2 * np.sin(8 * np.pi * f / m)
    elif n.startswith('hit_') and n != 'hit_launch': a = dict(hit_heavy=1.5, hit_low=.7).get(n, 1.); o += a * (beat(1 + .5 * i, 9., 5.5, 5.5) * (1 - 2 * (np.arange(6) % 2))[None] * (.55 + .12 * i) + bent * beat(3, 9, 7, 5)) * (1 - up(f, m - 8, m))
    elif n == 'ko': o += bent * 24 * up(f, m * .16, m * .30)
    elif n == 'select': o += 5 * np.sin(2 * np.pi * f / m - .7 * i) + bent * 3 * np.sin(8 * np.pi * f / m); 
    if m and n in ('idle', 'select') or n.startswith('walk'): o[-1] = o[0]
    return o


def spread(n, m, w):
    """Angle of the wing plane to the spine: follows the fold; on a falling body the plane turns flat to the back, so the blades come to lie on the floor beside her."""
    o = np.array([splay_of(v) for v in w])
    if n.startswith(('ko', 'thrown')):
        a = 0 if n in ('ko_floor', 'ko_floor_over') else m * .12
        u = np.clip((np.arange(m + 1) - a) / (.22 * m), 0, 1); u = u * u * (3 - 2 * u); o = o * (1 - u) + 88 * u
    return o


def path(cost, move, loop):
    """Cheapest path through states; cost (F, N), move (N, N)."""
    F, N = cost.shape; best = None
    for start in ([None] if not loop else [int(cost.mean(0).argmin())]):
        a = cost[0].copy()
        if start is not None:
            a[:] = 1e9; a[start] = cost[0, start]
        B = np.zeros((F, N), int)
        for f in range(1, F):
            t = a[:, None] + move; B[f] = t.argmin(0); a = t.min(0) + cost[f]
        if start is not None:
            e = start
        else:
            e = int(a.argmin())
        o = [e]
        for f in range(F - 1, 0, -1):
            o.append(int(B[f, o[-1]]))
        best = np.array(o[::-1])
    return best


def smooth(x, loop, sig=.9):
    r = 4; g = np.exp(-.5 * (np.arange(-r, r + 1) / sig) ** 2); g /= g.sum(); p = np.pad(x[:-1] if loop else x, r, mode='wrap' if loop else 'edge'); y = np.convolve(p, g, 'valid')
    return np.append(y, y[0]) if loop else np.r_[x[0], y[1:-1], x[-1]] if len(x) > 2 else x


move = lambda T: (np.abs(T[:, None, 0] - T[None, :, 0]) / .5) ** 2 * 1.2 + (np.abs(T[:, None, 1] - T[None, :, 1]) / 26) ** 2 * 1.2 + (np.abs(T[:, None, 2] - T[None, :, 2]) / 40) ** 2 + 400 * ((np.abs(T[:, None, 0] - T[None, :, 0]) > .42) | (np.abs(T[:, None, 1] - T[None, :, 1]) > 19) | (np.abs(T[:, None, 2] - T[None, :, 2]) > 26))      # nothing jumps within a frame
MOVES = {len(T): move(T) for T in (STATES, LYING)}
BR = np.radians(np.linspace(-56, 64, 31)); report = {}


def stepped(u, k):
    """Share of the turn: even in actions; in the idle in short moves with stops between them, like an instrument that takes bearings."""
    if not k: return u
    x = u * 4 * k; i = np.floor(x); r = np.clip((x - i) / .45, 0, 1); return (i + r * r * (3 - 2 * r)) / (4 * k)


def solve(n):
    c, s = clips.solved(n); G, X = s['G'], s['X']; m = c.n; loop = bool(c.loop)
    A = G @ S.T(R.R); t = X - S.mv(A, R.h); M = np.concatenate([A, t[..., None]], -1)      # skin matrices
    sp = R.i['spine_03']; w, lag = wish(n, c, s); ys = spread(n, m, w); lag = np.zeros(m + 1) if lag is None else lag; out = {}
    miss = __import__('measure').missing(n); ground = not c.info.get('air') and not n.startswith(('jump', 'dive', 'airjab')) and n not in ('hit_launch',)
    Ai, ti = np.swapaxes(A[:, sp], 1, 2), t[:, sp]
    pts = []
    for i, v in BODY.items():                                            # body in the space of the back
        nm = R.names[i]
        if any(nm.endswith('_' + z) and nm.startswith(('thigh', 'shin', 'foot', 'toe')) for z in miss):
            continue
        pts.append(np.einsum('fij,nj->fni', Ai @ A[:, i], v) + np.einsum('fij,fj->fi', Ai, t[:, i] - ti)[:, None])
    pts = np.concatenate(pts, 1); left = {}; T = LYING if n.startswith(('ko', 'thrown', 'tripped', 'throw_lift')) else STATES
    for q in (1, -1):
        cost = np.zeros((m + 1, len(T)))
        for f in range(m + 1):
            near = pts[f][(pts[f][:, 0] < .05) & (q * pts[f][:, 1] > -.10)]
            cost[f] = ((T[:, 0] - w[f]) / .30) ** 2 + ((T[:, 1] - ys[f]) / 24) ** 2 + (T[:, 2] / 45) ** 2
            if ground:
                cost[f] += 2500 * floor(q, T[:, 0], T[:, 1], np.broadcast_to(M[f, sp], (len(T), 3, 4)), 0., T[:, 2])[0]
            if len(near):
                cost[f] += (200 if len(T) == len(LYING) else 60) * inside(q, T[:, 0], T[:, 1], near[None], 0., T[:, 2]) / .011
        i = path(cost, MOVES[len(T)], loop)
        # stay on the wish where it is free, on the found path where it is not
        need = np.abs(T[i, 0] - w) > .13; need |= np.abs(T[i, 1] - ys) > 13; need |= T[i, 2] != 0
        md = 'wrap' if loop else 'edge'; d = np.pad(need, 4, mode=md); d = np.array([d[j:j + 9].any() for j in range(m + 1)], float)          # the whole neighbourhood follows the path, the change-over lies outside
        a = np.convolve(np.pad(d, 3, mode=md), np.ones(7) / 7, 'valid')
        k = smooth(w * (1 - a) + T[i, 0] * a, loop); y = smooth(ys * (1 - a) + T[i, 1] * a, loop); ti_ = smooth(T[i, 2] * a, loop); lg = lag * (1 - a); lg[[0, -1]] = lg[0] if loop else 0
        # last: a blade that still touches the floor turns on its own pivot until it is free
        own = ripple(n, m, q); D = np.arange(-120., 121., 4.); V = [None] * (m + 1)
        if ground:
            for f in range(m + 1):
                h = lows(q, np.full(len(D), k[f]), np.full(len(D), y[f]), np.broadcast_to(M[f, sp], (len(D), 3, 4)), lg[f], np.full(len(D), ti_[f]), D[:, None] + own[f][None])       # (D, 6)
                V[f] = np.where(h > .006, 0, 1 + 40 * (.006 - h))
            for b_ in range(6):
                if max(v[len(D) // 2, b_] for v in V) > 0:
                    cst = np.stack([v[:, b_] * 30 for v in V]) + (D / 40) ** 2; own[:, b_] += smooth(D[path(cst, (np.abs(D[:, None] - D[None]) / 22) ** 2 + 400 * (np.abs(D[:, None] - D[None]) > 26), loop)], loop, .7)
        lo = min(float(floor(q, k[f:f + 1], y[f:f + 1], M[f:f + 1, sp], lg[f], ti_[f:f + 1], own[f:f + 1])[1][0]) for f in range(m + 1)) if ground else 9
        hit = [float(inside(q, k[f:f + 1], y[f:f + 1], pts[f][None], lg[f], ti_[f:f + 1], own[f:f + 1])[0]) for f in range(m + 1)]
        out['LR'[q < 0]] = (k, y, lg, ti_, own); left['LR'[q < 0]] = dict(low_mm=round(lo * 1000), hit_frames=int(np.sum(np.array(hit) > .02)), worst=round(max(hit), 3), at=int(np.argmax(hit)))
    # ring: fold the brace forward where the floor or the body needs the room
    cost = np.zeros((m + 1, len(BR))); Rb = rot((0, 1, 0), BR); rp = (RING - brace) @ np.swapaxes(Rb, -1, -2) + brace; cc = (ring_c - brace) @ np.swapaxes(Rb, -1, -2) + brace; nn = ring_n @ np.swapaxes(Rb, -1, -2)
    ringmeet = lambda a, b, p: np.clip(.021 - np.hypot(np.abs((p - a) @ b), np.linalg.norm((p - a) - ((p - a) @ b)[:, None] * b, axis=1) - RR), 0, None)
    top = np.array([.0] * (m + 1))
    for f in range(m + 1):
        near = pts[f][pts[f][:, 2] > 1.45]
        for j in range(len(BR)):
            z = rp[j] @ M[f, sp, 2, :3] + M[f, sp, 2, 3]
            cost[f, j] = (BR[j] / .5) ** 2 + (900 * np.clip(.026 - z, 0, None).max() if ground else 0) + 300 * ringmeet(cc[j], nn[j], near).max(initial=0)
    i = path(cost, (np.abs(BR[:, None] - BR[None]) / .3) ** 2, loop); b = smooth(BR[i], loop, 1.6); out['brace'] = b; z = []; h = []
    for f in range(m + 1):
        Q = rot((0, 1, 0), b[f]); z.append((((RING - brace) @ Q.T + brace) @ M[f, sp, 2, :3] + M[f, sp, 2, 3]).min() - .012); h.append(ringmeet((ring_c - brace) @ Q.T + brace, ring_n @ Q.T, pts[f][pts[f][:, 2] > 1.45]).max(initial=0))
    rb = 0.; rf = 0
    for f in range(0, m + 1, 2):                                         # ring against the blades
        Q = rot((0, 1, 0), b[f]); P_ = (RING + (ring_c - RING) * (.012 / (RR + .012)) - brace) @ Q.T + brace
        for z_, q in (('L', 1), ('R', -1)):
            k, y, lg, tl, own = out[z_]; v = float(inside(q, k[f:f + 1], y[f:f + 1], P_[None], lg[f], tl[f:f + 1], own[f:f + 1])[0])
            if v > rb: rb, rf = v, f
    left['ring'] = dict(low_mm=round(min(z) * 1000) if ground else None, hit_mm=round(max(h) * 1000), at=int(np.argmax(h)), brace_deg=[round(math.degrees(b.min())), round(math.degrees(b.max()))], blades=round(rb, 3), blades_at=rf)
    out['turn'] = 2 * np.pi / 3 * (max(1, round(m / 72)) if m >= 18 else 0) * stepped(np.arange(m + 1) / m, max(1, round(m / 72)) if n in ('idle', 'select') else 0)      # three equal segments: every clip ends on the picture it began with
    # calf flaps: air out of the leg when it drives
    act = c.contacts[0]['frame'] if c.contacts else None; f = np.arange(m + 1); fl = np.zeros(m + 1)
    if n.startswith(('jump', 'dive', 'airjab')) or n in ('hit_launch', 'sig_encore'): fl[:] = .32
    if act and n.startswith(('boot', 'round', 'sweep', 'sig', 'upper')): fl = .40 * np.clip(1 - np.abs(f - act) / (.8 * act + 2), 0, 1) ** .7
    if n == 'idle': fl = .30 * np.interp(f, (0, 8, 24, 100, 122, 130, 144, m), (0, .3, 1, .9, .6, .3, 0, 0)) * (1 + .12 * np.sin(f * .9)) + .10 * np.interp(f, (268, 276, 300, 312), (0, 1, 1, 0))          # they breathe while she hangs on them
    if n.startswith('hit_') and n != 'hit_launch': fl = np.interp(f, (0, 3, 10, 18), (0, .34, .22, 0))
    if n == 'select': fl = .22 + .06 * np.sin(2 * np.pi * f / m * 3)
    out['flap'] = fl; report[n] = left
    return m, out


def quat(axis, a):
    a = np.asarray(a, float); axis = np.asarray(axis) / np.linalg.norm(axis); return np.concatenate([axis * np.sin(a / 2)[..., None], np.cos(a / 2)[..., None]], -1)


def main():
    J, blob = pack.read(SRC); K, _ = pack.read(MODEL); names = [x['name'] for x in K['nodes']]; par = {names[c]: x['name'] for x in K['nodes'] for c in x.get('children', [])}; node = {x['name']: x for x in K['nodes']}
    q2 = lambda q: S.q2m(np.array(q, float)[None][:, [3, 0, 1, 2]])[0]

    def world(n):
        o = q2(node[n].get('rotation', [0, 0, 0, 1])); return world(par[n]) @ o if n in par else o
    mine = [b for b in BONES if b.startswith('x_')]; base = {x['name']: i for i, x in enumerate(J['nodes'])}; bins = [blob]; size = [len(blob)]
    for b in mine:
        i = len(J['nodes']); J['nodes'].append({k: v for k, v in node[b].items() if k in ('name', 'rotation', 'translation')}); base[b] = i; J['nodes'][base[par[b]]].setdefault('children', []).append(i)
    axis = {}
    for b in mine:
        q = -1 if b.endswith('_R') else 1; W = C @ world(b); g = (0, 0, 1) if '_wing_' in b else normal(q) if '_feather_' in b else ring_n if b == 'x_ring' else (0, 1, 0); axis[b] = W.T @ np.array(g, float)

    def put(x):
        x = np.ascontiguousarray(x, '<f4'); J['bufferViews'].append(dict(buffer=0, byteOffset=size[0], byteLength=x.nbytes)); bins.append(x.tobytes()); size[0] += x.nbytes
        J['accessors'].append(dict(bufferView=len(J['bufferViews']) - 1, componentType=5126, count=len(x), type='VEC4')); return len(J['accessors']) - 1
    for an in J['animations']:
        n = an['name']
        if n.endswith('_add'):
            continue
        m, o = solve(n); t = next(s['input'] for s in an['samplers'] if J['accessors'][s['input']]['count'] == m + 1); ang = {'x_ring': o['turn'], 'x_brace_ring': o['brace'], 'x_flap_L': o['flap'], 'x_flap_R': o['flap']}
        full = {}
        for s, q in (('L', 1), ('R', -1)):
            k, y, lg, tl, own = o[s]; Wb = C @ world('x_wing_' + s); full['x_wing_' + s] = S.m2q(Wb.T @ rot((0, 1, 0), np.radians(tl)) @ rot((0, 0, 1), -q * np.radians(y - SPLAY)) @ Wb)[:, [1, 2, 3, 0]]; ang['x_wing_' + s] = None; a = np.stack([angles(k[f], lg[f]) for f in range(m + 1)]) + own
            for i in range(6):
                ang[f'x_feather_{i + 1:02d}_{s}'] = q * np.radians(a[:, i] - REST[i])
        for b, a in ang.items():
            q = pack.mul(np.array(node[b].get('rotation', [0, 0, 0, 1]))[None], full[b] if a is None else quat(axis[b], a))
            for f in range(1, len(q)):
                q[f] *= -1 if q[f] @ q[f - 1] < 0 else 1
            an['samplers'].append(dict(input=t, output=put(q), interpolation='LINEAR')); an['channels'].append(dict(sampler=len(an['samplers']) - 1, target=dict(node=base[b], path='rotation')))
        r = report[n]; bad = max(-min(r['L']['low_mm'], r['R']['low_mm'], r['ring']['low_mm'] or 0), 0)
        print(f"{n:18} wings low {r['L']['low_mm']:5} {r['R']['low_mm']:5}  in body {r['L']['hit_frames']:3} {r['R']['hit_frames']:3} (worst {r['L']['worst']} f{r['L']['at']}, {r['R']['worst']} f{r['R']['at']})  ring low {r['ring']['low_mm']} hit {r['ring']['hit_mm']} f{r['ring']['at']} brace {r['ring']['brace_deg']} blades {r['ring']['blades']} f{r['ring']['blades_at']}" + ('   <<' if bad > 4 else ''), flush=True)
    # skin: the added joints too, so that viewers see one skeleton
    data = b''.join(bins); J.pop('skins', None); J['buffers'] = [dict(byteLength=len(data))]
    js = json.dumps(J, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    with open(OUT, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(data)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(data), b'BIN\0') + data)
    json.dump(report, open(OUT[:-4] + '_wings.json', 'w'), indent=1); print(OUT, len(data) + len(js), 'bytes')


main()
