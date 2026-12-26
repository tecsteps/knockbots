"""Adds RONIN's own moving parts to his solved clips: the hat on its ball joint, the forearm blade, the thumb.

    KB_ANIM_WORK=W KB_BODY=ronin python3 layer.py ANIM_DIR ronin.glb ronin.json CLIPS.glb OUT.glb [clip ...]

ANIM_DIR is a copy of art/anim whose rigs/ronin.json was dumped from this ronin.glb (see README).
Blade: BLADE holds the angle over time, 0 = folded along the forearm, 172 = drawn.
Hat: WISH is what he does with it on purpose, a small spring adds its weight, and a search over tilt finds the path
nearest to that wish on which the brim does not go into the floor, a shoulder or an arm.
Prints what is left over, measured on the final keys."""
import json
import math
import os
import struct
import sys
import numpy as np

a_ = sys.argv[1:]
if not a_[2].endswith('.json'):                                                    # called by art/anim/choice.sh: without the sidecar
    a_.insert(2, a_[1][:-4] + '.json')
ANIM, MODEL, SIDE, SRC, OUT = [os.path.abspath(a) for a in a_[:5]]
ONLY = a_[5:]
os.chdir(ANIM)
sys.path[:0] = [ANIM, ANIM + '/tools']
os.environ['KB_ANIM_DIR'] = ANIM
import own                                                                          # noqa: F401  his stance and clips
import clips
import pack
import solver as S

C = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0.]])                          # glTF to stage axes
BONES = {b['name']: b for b in json.load(open(SIDE))['bones']}
P = lambda n, k='head': C @ np.array(BONES[n][k])
R = S.RIG
HAT, FANG = 'x_brace_hat', 'x_fang_blade_R'
DRAWN = 172.
# (frame, degrees)
TREMBLE = [k for p in own.PATS for k in ((p - 1, 0), (p, 6), (p + 1, 0), (p + 2, 2), (p + 3, 0))]      # the thumb pats the rail: the blade in it answers
BLADE = {'idle': sorted([(0, 0), *TREMBLE, (own.LOOSEN[0], 0), (own.LOOSEN[1], 15), (own.LOOSEN[2], 15), (own.LOOSEN[3], 0), (264, 0)]),
         'sig_turned': [(0, DRAWN), (7, DRAWN), (11.5, 0), (14, 0)],            # art/anim/sigs_a.py: the blow lies on the drawn blade, then it snaps home
         'sig_crimson_arc': [(0, 0), (11, 0), (13.4, DRAWN), (31, DRAWN), (37, 0), (46, 0)], 'taunt': [(0, 0), (14, 0), (16, 18), (42.5, 18), (44, 0), (72, 0)],
         'win_a': [(0, 0), (12, 0), (19, DRAWN), (60, DRAWN), (68, 0), (150, 0)]}
# degrees the brim goes up (+) or down (-)
WISH = {'idle': [(0, 0), (84, 0), (91, 6), (116, 6), (124, 0), (164, 0), (172, -4), (194, -4), (201, 2), (214, 0), (218, 0), (225, 6), (252, 6), (263, 0)], 'select': [(0, -2), (52, -2), (62, 9), (96, 9), (108, -2), (180, -2)], 'taunt': [(0, 0), (18, 0), (26, 8), (42, 8), (50, 0), (72, 0)],
        'win_b': [(0, 0), (58, 0), (66, -10), (150, -10)], 'win_b_hold': [(0, -10), (120, -10)], 'block': [(0, -6), (72, -6)], 'block_in': [(0, -9), (10, -6)], 'block_low': [(0, -6), (72, -6)],
        'ko': [(0, 0), (3, 16), (9, 12), (12, 2), (60, 0)]}


def rot(axis, a):
    x, y, z = np.asarray(axis, float) / np.linalg.norm(axis)
    K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    a = np.asarray(a, float)[..., None, None]
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * (K @ K)


def keys(k, n):
    """Eased pieces without overshoot."""
    f = np.arange(n + 1.); x, y = np.array(k, float).T; o = np.full(n + 1, y[-1])
    for i in range(len(x) - 1):
        q = (f >= x[i]) & (f <= x[i + 1]); u = np.clip((f[q] - x[i]) / max(x[i + 1] - x[i], 1e-6), 0, 1); o[q] = y[i] + (y[i + 1] - y[i]) * u * u * (3 - 2 * u)
    return o


# ------------------------------------------------------------------ hat in rest space
pv = P(HAT); up = P(HAT, 'tail') - pv; up /= np.linalg.norm(up)                    # ball joint and axis of the hat
fwd = np.array([1., 0, 0]) - up * up[0]; fwd /= np.linalg.norm(fwd); lat = np.cross(up, fwd)
t_ = np.linspace(0, 2 * np.pi, 40, endpoint=False); RB = .277
RIM = pv + RB * (np.cos(t_)[:, None] * fwd + np.sin(t_)[:, None] * lat)
HORN = np.array([pv + fwd * x + lat * y * s + up * z for x, y, z in ((.142, .0, .06), (.130, .12, .24), (.148, .10, .332)) for s in (1, -1)] + [pv + up * .165])
PTS = np.concatenate([RIM, HORN])
TOP = lambda r: np.interp(r, [0, .05, .118, .196, .277], [.150, .128, .078, .034, .006])
UND = lambda r: np.interp(r, [0, .05, .10, .15, .20, .277], [.100, .095, .072, .044, .019, -.006])
GRID = np.array([(a, b) for a in np.arange(-90, 61, 10.) for b in np.arange(-60, 61, 10.) if (a * (.72 if a < 0 else 1)) ** 2 + b * b <= 80 ** 2])            # degrees: pitch (+ brim up in front), roll


def tilt(g):
    """Rotation about the ball joint from (pitch, roll) in degrees."""
    g = np.radians(np.atleast_2d(g)); v = -lat * g[:, :1] + fwd * g[:, 1:]; a = np.linalg.norm(v, axis=1); ax = np.where(a[:, None] > 1e-9, v / np.maximum(a, 1e-9)[:, None], lat)
    o = np.zeros((len(g), 3, 3)); x, y, z = ax.T
    K = np.zeros_like(o); K[:, 0, 1], K[:, 0, 2], K[:, 1, 0], K[:, 1, 2], K[:, 2, 0], K[:, 2, 1] = -z, y, z, -x, -y, x
    return np.eye(3) + np.sin(a)[:, None, None] * K + (1 - np.cos(a))[:, None, None] * (K @ K)


TILT = tilt(GRID)


def body():
    d = np.load(S.WORK + '/mesh_ronin.npz'); p, b = d['P'].reshape(-1, 3), d['B'].reshape(-1, 2)[:, 0]; rng = np.random.default_rng(3); o = {}
    for i, n in enumerate(R.names):
        if n.startswith(('pauldron', 'upperarm', 'forearm', 'hand', 'middle_02', 'thigh', 'shin', 'spine_03')):
            v = np.unique(np.round(p[b == i], 3), axis=0)
            if n == 'spine_03':
                v = v[v[:, 2] > 1.50]
            if len(v):
                o[i] = v[rng.permutation(len(v))[:260]]
    return o


BODY = body()


def meet(T, pts):
    """Depth of body points in the sheet of the hat, in metres. T (N, 3, 3), pts (M, 3) in rest space of the head -> (N, M)."""
    q = np.einsum('nji,mj->nmi', T, pts - pv); r = np.linalg.norm(q - (q @ up)[..., None] * up, axis=-1); z = q @ up
    lo, hi = UND(r) - .004, TOP(r) + .004
    return np.where((r < RB) & (z > lo) & (z < hi), np.minimum(np.minimum(z - lo, hi - z), RB - r), 0)


def path(cost, move, loop):
    F, N = cost.shape; start = int(cost.mean(0).argmin()) if loop else None; a = cost[0].copy()
    if loop:
        a[:] = 1e9; a[start] = cost[0, start]
    B = np.zeros((F, N), int)
    for f in range(1, F):
        t = a[:, None] + move; B[f] = t.argmin(0); a = t.min(0) + cost[f]
    o = [start if loop else int(a.argmin())]
    for f in range(F - 1, 0, -1):
        o.append(int(B[f, o[-1]]))
    return np.array(o[::-1])


def smooth(x, loop, sig=1.1):
    r = 4; g = np.exp(-.5 * (np.arange(-r, r + 1) / sig) ** 2); g /= g.sum(); p = np.pad(x[:-1] if loop else x, r, mode='wrap' if loop else 'edge'); y = np.convolve(p, g, 'valid')
    return np.append(y, y[0]) if loop else np.r_[x[0], y[1:-1], x[-1]] if len(x) > 2 else x


MOVE = ((GRID[:, None] - GRID[None]) ** 2).sum(-1) / 16 ** 2 + 400 * (np.sqrt(((GRID[:, None] - GRID[None]) ** 2).sum(-1)) > 24)
report = {}


SWING = {n: 1.0 for n in ('hit_high', 'hit_snap', 'hit_mid', 'hit_low', 'hit_turn_out', 'hit_turn_in', 'hit_heavy')}; LAG = {n: 20 for n in SWING}      # a blow leaves the hat behind


def spring(A, loop, wish, name=''):
    """The hat is heavy and its joint is damped: it lags behind the head by a few degrees."""
    n = len(A); e = np.zeros((n, 2)); s = np.zeros(2); v = np.zeros(2)
    w = np.zeros((n, 3)); D = np.einsum('fji,fjk->fik', A[:-1], A[1:]); w[1:] = np.stack([D[:, 2, 1] - D[:, 1, 2], D[:, 0, 2] - D[:, 2, 0], D[:, 1, 0] - D[:, 0, 1]], 1) / 2       # turn per frame, head space
    if loop:
        w[0] = w[-1]
    for k in range(3 if loop else 1):
        for f in range(n):
            for _ in range(4):
                a = np.degrees(np.array([w[f] @ lat, -(w[f] @ fwd)])) * SWING.get(name, .55); v += (a - s * .10 - v * .42) / 4; s += v / 4
            e[f] = np.clip(s, -LAG.get(name, 9), LAG.get(name, 9))
    return e


def solve(n):
    c, s = clips.solved(n); G, X = s['G'], s['X']; m = c.n; loop = bool(c.loop)
    A = G @ S.T(R.R); t = X - S.mv(A, R.h); h = R.i['head']; Ah, th = A[:, h], t[:, h]
    w = np.zeros((m + 1, 2)); w[:, 0] = keys(WISH.get(n, [(0, 0), (m, 0)]), m); e = spring(Ah, loop, w, n); f = np.arange(m + 1)
    if not loop:                                                                       # starts and ends where the neighbours are
        a = c.has['start']; b = c.has['end']; e *= (np.clip(f / 4, 0, 1) if a else 1)[:, None] if a else 1; e *= np.clip((m - f) / 6, 0, 1)[:, None] if b else 1
    w += e
    Ai = np.swapaxes(Ah, 1, 2); low = np.einsum('gij,pj->gpi', TILT, PTS - pv) + pv; cost = np.zeros((m + 1, len(GRID))); near = []
    for k in range(m + 1):
        q = [(v @ A[k, i].T + t[k, i] - th[k]) @ Ai[k].T for i, v in BODY.items()]; q = np.concatenate(q); q = q[np.linalg.norm(q - pv, axis=1) < .34]; near.append(q)
        cost[k] = ((GRID - w[k]) ** 2).sum(1) / 9 ** 2
        z = np.einsum('gpi,i->gp', low, Ah[k, 2]) + th[k, 2]; cost[k] += 9000 * np.clip(.006 - z.min(1), 0, None)
        if len(q):
            cost[k] += 900 * meet(TILT, q).max(1)
    need = np.array([meet(tilt(w[k]), near[k]).max(initial=0) > .003 or ((np.einsum('pj,ij->pi', PTS - pv, tilt(w[k])[0]) + pv) @ Ah[k, 2] + th[k, 2]).min() < .004 for k in range(m + 1)])
    o = w.copy()
    if need.any():
        i = path(cost, MOVE, loop); md = 'wrap' if loop else 'edge'; d = np.pad(need, 5, mode=md); d = np.array([d[j:j + 11].any() for j in range(m + 1)], float); a = np.convolve(np.pad(d, 3, mode=md), np.ones(7) / 7, 'valid')[:, None]
        o = w * (1 - a) + GRID[i] * a; o = np.stack([smooth(o[:, k], loop) for k in (0, 1)], 1)
    for _ in range(14):                                                                # what the smoothing left in the floor: one frame at a time, the worst first
        T = tilt(o); z = np.array([(((PTS - pv) @ T[k].T + pv) @ Ah[k, 2]).min() + th[k, 2] for k in range(m + 1)]); k = int(z.argmin())
        if z[k] > .001:
            break
        d = GRID[(cost[k] + ((GRID - o[k]) ** 2).sum(1) / 6 ** 2).argmin()] - o[k]; o = o + d * np.exp(-((np.arange(m + 1) - k) / 2.2) ** 2)[:, None]
    T = tilt(o); z = min((((PTS - pv) @ T[k].T + pv) @ Ah[k, 2] + th[k, 2]).min() for k in range(m + 1)); d = [meet(T[k:k + 1], near[k]).max(initial=0) for k in range(m + 1)]
    report[n] = dict(low_mm=round(float(z) * 1000), body_mm=round(float(max(d)) * 1000, 1), at=int(np.argmax(d)), tilt=[round(float(np.abs(o[:, 0]).max())), round(float(np.abs(o[:, 1]).max()))])
    return m, c, T, keys(BLADE.get(n, [(0, 0), (m, 0)]), m)


# ------------------------------------------------------------------ skirt: every panel rests on the thigh below it
OUTW = dict(x_tasset_F=(1, 0, 0), x_tasset_B=(-1, 0, 0), x_tasset_L=(.12, .99, 0), x_tasset_R=(.12, -.99, 0))
_d = np.load(S.WORK + '/mesh_ronin.npz')
_p, _b = _d['P'].reshape(-1, 3), _d['B'].reshape(-1, 2)[:, 0]
LEG = {i: np.unique(np.round(_p[_b == i], 3), axis=0) for i, n in enumerate(R.names) if n.startswith(('thigh_', 'kneecap_'))}


def skirt(b, A, t):
    """Degrees the panel swings out so that no point of the legs stands in front of it."""
    o, z = P(b), P(b, 'tail') - P(b); L = np.linalg.norm(z); z /= L; x = np.array(OUTW[b], float); x -= z * (x @ z); x /= np.linalg.norm(x); y = np.cross(z, x); w = .112 if b[-1] in 'LR' else .085; h = R.i['hips']; out = []
    for k in range(len(A)):
        need = 0.
        for i, v in LEG.items():
            q = ((v @ A[k, i].T + t[k, i] - t[k, h]) @ A[k, h]) - o; a, d = q @ x, q @ z; r = np.hypot(a, d); m = (np.abs(q @ y) < w) & (r < L + .012) & (r > .11) & (d > -.05) & (a > -.20)
            if m.any():
                need = max(need, float((np.arctan2(a[m], d[m]) + np.arcsin(np.minimum(1, .010 / r[m]))).max()))
        out.append(min(np.degrees(need), 100.))
    return np.array(out), np.cross(z, x)


# ------------------------------------------------------------------ the scarf: a chain that hangs, trails and never stands up
CHAIN = [f'x_scarf_{k:02d}' for k in range(1, 9)]
JO = np.array([P(b) for b in CHAIN] + [P(CHAIN[-1], 'tail')])
SEG = np.linalg.norm(np.diff(JO, axis=0), axis=1)
STEEP = math.radians(20)                                                             # no part of it rises steeper than this above the horizon
_idle = []


def shells():
    import fit
    return {n: e for n, e in fit.HULLS.items() if n in ('spine_01', 'spine_02', 'spine_03', 'hips', 'thigh_L', 'thigh_R')}


def chain(A, t, loop, start, air):
    """Positions of the nine joints per frame, world space. Gravity, air, his back, his thighs and the floor."""
    i3 = R.i['spine_03']; N = len(A); H = shells(); reps = 3 if loop else 1; o = np.zeros((N * reps, 9, 3))
    step = A[-1, i3] @ JO[0] + t[-1, i3] - A[0, i3] @ JO[0] - t[0, i3] if loop else 0
    body = lambda f: (A[f], t[f])
    p = JO @ A[0, i3].T + t[0, i3]; q = p.copy(); sub = 4

    def tick(p, q, A0, t0, A1, t1):
        for s in range(sub):
            u = (s + 1) / sub; a_ = A0 + (A1 - A0) * u; t_ = t0 + (t1 - t0) * u; v = (p - q) * .925; l = np.linalg.norm(v, axis=1, keepdims=True); v *= np.minimum(1, .020 / np.maximum(l, 1e-9)); q = p.copy(); p = p + v; p[:, 2] -= .0105 / sub ** 2
            root = a_[i3] @ JO[0] + t_[i3]; first = a_[i3] @ (JO[1] - JO[0])
            for it in range(6):
                p[0] = root; p[1] = p[1] + (root + first - p[1]) * .5
                for k in range(8):
                    d = p[k + 1] - p[k]; l = np.linalg.norm(d); c = d * (1 - SEG[k] / max(l, 1e-6)); p[k + 1] -= c * (1 if k == 0 else .5); p[k] += c * (0 if k == 0 else .5)
                for k in range(7):                                                     # cloth of this weight does not fold double
                    d = p[k + 2] - p[k]; l = np.linalg.norm(d); m = .80 * (SEG[k] + SEG[k + 1])
                    if l < m:
                        c = d / max(l, 1e-6) * (m - l) * .5; p[k + 2] += c
                for n, e in H.items():
                    i = R.i[n]; x = (p[1:] - t_[i]) @ a_[i]; g = x @ e[:, :3].T + e[:, 3] - .016; k = g.argmax(1); g = g[np.arange(8), k]; m = (g < 0) & (g > -.09)
                    if m.any():
                        p[1:][m] -= (e[k[m], :3] * g[m, None]) @ a_[i].T
                p[1:, 2] = np.maximum(p[1:, 2], .010)
        for k in range(8):                                                             # from the root outwards: length and steepness are exact at the end
            d = p[k + 1] - p[k]; h = np.hypot(d[0], d[1]); e = min(math.atan2(d[2], h), STEEP); c = d[:2] / h if h > 1e-6 else np.array([-1., 0]); p[k + 1] = p[k] + SEG[k] * np.array([c[0] * math.cos(e), c[1] * math.cos(e), math.sin(e)])
        return p, q
    for _ in range(70 if start or loop or not air else 8):
        p, q = tick(p, q, A[0], t[0], A[0], t[0])
    o[0] = p
    for f in range(1, N * reps):
        r, k = divmod(f, N); s = np.zeros(3) if not loop else step
        a0, a1 = (f - 1) % N, k; r0, r1 = (f - 1) // N, r
        p, q = tick(p, q, A[a0], t[a0] + s * r0, A[a1], t[a1] + s * r1); o[f] = p - s * r1
    return o[-N:] if loop else o


def scarf(n, c, A, t):
    """Local turns of the eight bones, as rotations of the rest pose, and the steepest upward angle in degrees."""
    loop = bool(c.loop); i3 = R.i['spine_03']; X = chain(A, t, loop, c.has['start'], c.info.get('air')); Ai = np.swapaxes(A[:, i3], 1, 2); Y = np.einsum('nij,nkj->nki', Ai, X - X[:, :1])
    if n == 'idle' and not _idle:
        _idle.append(Y[0].copy())
    if loop:
        m = len(Y); w = np.clip((np.arange(m) - (m - 13)) / 12, 0, 1); w = w * w * (3 - 2 * w); Y = Y + (Y[0] - Y[-1])[None] * w[:, None, None]
    elif _idle:
        f = np.arange(len(Y)); w = np.maximum((1 - np.clip(f / 5, 0, 1)) * c.has['start'], np.clip((f - len(Y) + 13) / 12, 0, 1) * c.has['end']); w = w * w * (3 - 2 * w); Y = Y + (_idle[0] - Y) * w[:, None, None]
    d = np.diff(Y, axis=1); d /= np.linalg.norm(d, axis=-1, keepdims=True); r = np.diff(JO, axis=0); r /= np.linalg.norm(r, axis=1, keepdims=True); W = np.zeros((len(Y), 8, 3, 3)); G_ = np.repeat(np.eye(3)[None], len(Y), 0)
    for k in range(8):
        a = S.mv(G_, r[k]); v = np.cross(a, d[:, k]); co = (a * d[:, k]).sum(1); K_ = np.zeros((len(Y), 3, 3)); K_[:, 0, 1], K_[:, 0, 2], K_[:, 1, 0], K_[:, 1, 2], K_[:, 2, 0], K_[:, 2, 1] = -v[:, 2], v[:, 1], v[:, 2], -v[:, 0], -v[:, 1], v[:, 0]
        G_ = (np.eye(3) + K_ + K_ @ K_ / np.maximum(1 + co, 1e-3)[:, None, None]) @ G_; W[:, k] = G_
    up_ = np.degrees(np.arcsin(np.clip(np.einsum('nij,nkj->nki', A[:, i3], d)[..., 2], -1, 1))).max(1)
    return W, up_


def main():
    J, blob = pack.read(SRC); K, _ = pack.read(MODEL); names = [x['name'] for x in K['nodes']]; par = {names[c]: x['name'] for x in K['nodes'] for c in x.get('children', [])}; node = {x['name']: x for x in K['nodes']}
    q2 = lambda q: S.q2m(np.array(q, float)[None][:, [3, 0, 1, 2]])[0]

    def world(n):
        o = q2(node[n].get('rotation', [0, 0, 0, 1])); return world(par[n]) @ o if n in par else o
    mine = [b for b in BONES if b.startswith('x_')]; base = {x['name']: i for i, x in enumerate(J['nodes'])}; bins = [blob]; size = [len(blob)]
    for b in mine:
        i = len(J['nodes']); J['nodes'].append({k: v for k, v in node[b].items() if k in ('name', 'rotation', 'translation')}); base[b] = i
    for b in mine:
        J['nodes'][base[par[b]]].setdefault('children', []).append(base[b])
    if ONLY:
        J['animations'] = [a for a in J['animations'] if a['name'] in ONLY]
    F = P('forearm_R', 'tail') - P('forearm_R'); F /= np.linalg.norm(F); back = -(np.array([1., 0, 0]) - F * F[0]); back /= np.linalg.norm(back); ax = np.cross(-F, back)        # from "along the arm to the elbow" over the back of the arm

    def put(x):
        x = np.ascontiguousarray(x, '<f4'); J['bufferViews'].append(dict(buffer=0, byteOffset=size[0], byteLength=x.nbytes)); bins.append(x.tobytes()); size[0] += x.nbytes
        J['accessors'].append(dict(bufferView=len(J['bufferViews']) - 1, componentType=5126, count=len(x), type='VEC4')); return len(J['accessors']) - 1

    def steady(q):
        for f in range(1, len(q)):
            q[f] *= -1 if q[f] @ q[f - 1] < 0 else 1
        return q
    for an in sorted(J['animations'], key=lambda a: a['name'] != 'idle'):
        n = an['name']
        if n.endswith('_add'):
            continue
        m, c, T, deg = solve(n); t = next(s['input'] for s in an['samplers'] if J['accessors'][s['input']]['count'] == m + 1)
        for b, M_ in ((HAT, T), (FANG, rot(ax, np.radians(deg)))):
            W = C @ world(b); q = pack.mul(np.array(node[b].get('rotation', [0, 0, 0, 1]))[None], S.m2q(W.T @ M_ @ W)[:, [1, 2, 3, 0]])
            an['samplers'].append(dict(input=t, output=put(steady(q)), interpolation='LINEAR')); an['channels'].append(dict(sampler=len(an['samplers']) - 1, target=dict(node=base[b], path='rotation')))
        c_, s_ = clips.solved(n); A_ = s_['G'] @ S.T(R.R); tk = t; t_ = s_['X'] - S.mv(A_, R.h); lp = bool(c.loop); md = 'wrap' if lp else 'edge'; rep = []
        for b in OUTW:
            g, axy = skirt(b, A_, t_); g = np.pad(g[:-1] if lp else g, 3, mode=md); g = np.array([g[k:k + 5].max() for k in range(len(g) - 4)]); g = np.convolve(g, np.ones(3) / 3, 'valid'); g = np.append(g, g[0]) if lp else g; rep.append(round(float(g.max())))
            W = C @ world(b); q = pack.mul(np.array(node[b].get('rotation', [0, 0, 0, 1]))[None], S.m2q(W.T @ rot(axy, np.radians(g)) @ W)[:, [1, 2, 3, 0]])
            an['samplers'].append(dict(input=t, output=put(steady(q)), interpolation='LINEAR')); an['channels'].append(dict(sampler=len(an['samplers']) - 1, target=dict(node=base[b], path='rotation')))
        report[n]['skirt'] = rep
        W8, up_ = scarf(n, c, A_, t_); report[n]['scarf_up'] = [round(float(up_.max())), int(up_.argmax())]
        for k, b in enumerate(CHAIN):
            L = W8[:, k] if k == 0 else np.swapaxes(W8[:, k - 1], 1, 2) @ W8[:, k]; W = C @ world(b); q = pack.mul(np.array(node[b].get('rotation', [0, 0, 0, 1]))[None], S.m2q(W.T @ L @ W)[:, [1, 2, 3, 0]])
            an['samplers'].append(dict(input=t, output=put(steady(q)), interpolation='LINEAR')); an['channels'].append(dict(sampler=len(an['samplers']) - 1, target=dict(node=base[b], path='rotation')))
        # the thumb: lifts off the leather, falls back on the beat
        pats = [e[0] for e in c.events if e[1] == 'pat']
        if pats:
            f = np.arange(m + 1.); u = np.zeros(m + 1)
            for p in pats:
                u = np.maximum(u, np.interp(f, [p - 4.5, p - 2.2, p - 1.2, p], [0, 1, 1, 0]))
            for b, k in (('thumb_01_L', .34), ('thumb_02_L', .42)):
                for ch in an['channels']:
                    if ch['target']['node'] == base[b] and ch['target']['path'] == 'rotation':
                        a = pack.accessor(J, b''.join(bins), an['samplers'][ch['sampler']]['output']).astype(float); a = np.repeat(a, m + 1, 0) if len(a) == 1 else a; g = np.array(node[b].get('rotation', [0, 0, 0, 1]))
                        r = np.where((a @ g)[:, None] < 0, -g, g); q = a * (1 - k * u)[:, None] + r * (k * u)[:, None]; q /= np.linalg.norm(q, axis=1, keepdims=True)
                        an['samplers'].append(dict(input=t, output=put(steady(q)), interpolation='LINEAR')); ch['sampler'] = len(an['samplers']) - 1
        r = report[n]
        print(f"{n:22} hat low {r['low_mm']:5} mm  in body {r['body_mm']:5} mm @{r['at']:3}  tilt {r['tilt']}  blade {deg.max():.0f}  skirt {rep}  scarf up {r['scarf_up']}", flush=True)
    data = b''.join(bins); J.pop('skins', None); J['buffers'] = [dict(byteLength=len(data))]
    js = json.dumps(J, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    with open(OUT, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(data)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(data), b'BIN\0') + data)
    json.dump(report, open(OUT[:-4] + '_layer.json', 'w'), indent=1); print(OUT, len(data) + len(js), 'bytes')


if __name__ == '__main__':
    main()
