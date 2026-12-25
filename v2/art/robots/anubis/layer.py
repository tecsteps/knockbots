"""Adds ANUBIS's own moving parts to his solved clips: the ears, the collar, the loincloth and the two halves of the cape.

    KB_BODY=anubis KB_ANIM_WORK=W python3 layer.py ANIM_COPY anubis.glb CLIPS.glb OUT.glb

ears    turn to where the head will look before the head goes there (LEAD frames early), lie back when he is struck and before a blow,
        and hear things nobody else hears (HEARD)
collar  lies on the shoulders; SPREAD opens it leaf by leaf from the front to the back; a hard stop makes it jump on its hinges
cloth   a small rope solver with his own thighs, shins, trunk and the floor as bodies. Heavy plates: swing() limits them.
        In the engine they are Kind::Soft: these tracks lead, physics adds a small lag."""
import json
import math
import os
import struct
import sys
import numpy as np

import own                                                                          # noqa: F401  his stance and clips; puts ANIM_COPY on the path
import clips
import pack
import solver as S

C = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0.]])                                 # glTF to stage axes
R = S.RIG
LEAVES = 6
LEAD = 6
DOWN = ('ko', 'tripped', 'thrown', 'hit_launch', 'no_legs')
# clip -> [(frame, left ear, right ear)]: degrees outwards about the long axis
HEARD = {'idle': [(0, 0, 0), (60, 0, 0), (64, 0, 22), (76, 0, 22), (82, 0, 0), (128, 0, 0), (132, 38, 6), (158, 38, 10), (166, 0, 0), (180, 0, 0)],
         'intro': [(0, 0, 0), (40, 0, 0), (44, 30, 0), (50, 30, 26), (56, 0, 0), (70, 0, 0)],
         'win_a_hold': [(0, 0, 0), (52, 0, 0), (56, 0, 30), (74, 0, 30), (82, 0, 0), (120, 0, 0)],
         'win_b_hold': [(0, 8, 8), (30, 8, 8), (34, 34, 8), (48, 34, 8), (54, 8, 8), (120, 8, 8)],
         'select': [(0, 0, 0), (34, 0, 0), (38, 34, -8), (64, 30, -8), (76, 0, 0), (140, 0, 0), (143, 0, 26), (154, 0, 0), (180, 0, 0)]}
# clip -> [(frame, degrees)]: how far the collar stands open
SPREAD = {'intro': [(0, 0), (27, 0), (36, 40), (50, 40), (62, 0), (70, 0)], 'win_b': [(0, 0), (36, 0), (60, 44), (150, 44)], 'win_b_hold': [(0, 44), (120, 44)],
          'sig_gravity_well': [(0, 0), (2, 0), (9, 42), (14, 42), (17.5, -2), (21, 5), (25, 0), (39, 0)], 'sig_gravity_push': [(0, 0), (2, 0), (9, 42), (24, 42), (31, 0), (39, 0)], 'sig_gravity_hold': [(0, 42), (24, 42)], 'taunt': [(0, 0), (34, 0), (42, 14), (54, 14), (64, 0), (72, 0)],
          'win_a': [(0, 0), (150, 0)], 'throw_vault': [(0, 0), (4, 20), (14, 20), (24, 0)], 'ko': [(0, 0), (22, 0), (34, -3), (60, -3)]}
sm = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))


def keys(k, t):
    """Eased pieces without overshoot."""
    x, y = np.array(k, float).T; o = np.interp(t, x, y)
    for i in range(len(x) - 1):
        q = (t >= x[i]) & (t <= x[i + 1]); o[q] = y[i] + (y[i + 1] - y[i]) * sm((t[q] - x[i]) / max(x[i + 1] - x[i], 1e-6))
    return o


def gate(t, a, b, c, d):
    return sm((t - a) / max(b - a, 1e-6)) * sm((d - t) / max(d - c, 1e-6))


def rise(t, f, amp, hz, decay):
    u = np.maximum(t - f, 0); return amp * np.sin(2 * np.pi * hz * u / 60) * np.exp(-u * decay) * (t >= f)


def gestures(n):
    c, s = clips.solved(n); m = len(s['Q']) - 1; t = np.arange(m + 1.); loop = c.loop; ev = [e for e in getattr(c, 'events', []) if e[0] <= m]
    hit = c.contacts[0]['frame'] if getattr(c, 'contacts', None) else (c.info.get('marks') or [None])[0]
    y = s['ch']['head'][:, 0]; y = y if len(y) == m + 1 else np.zeros(m + 1)
    ahead = np.r_[y[LEAD:], np.repeat(y[-1:], LEAD)] if not loop else np.r_[y[:-1], y][LEAD:LEAD + m + 1]
    turn = 34 * np.tanh((ahead - y) / 26) if not n.startswith(DOWN) else 0 * t                    # both cups swing the way he is going to look
    ends = 1. if loop else (sm(t / 4) if c.has['start'] else 1) * (sm((m - t) / 5) if c.has['end'] else 1)
    turn = turn * ends
    ear = {'L': turn.copy(), 'R': -turn}
    if n in HEARD:
        for i, q in enumerate('LR'):
            ear[q] = ear[q] + keys([(k[0], k[1 + i]) for k in HEARD[n]], t)
    back = np.zeros(m + 1)
    if hit is not None and not n.startswith('ko'): back = 17 * gate(t, 0, hit * .7, hit + 3, max(hit + 9, m - 4))
    if n.startswith(('hit_', 'guard_break', 'trip', 'thrown', 'land_hard')): back = 34 * gate(t, -2, 0, 7, max(12, min(m - 2, 26)))
    if n in ('block', 'block_low'): back = np.full(m + 1, 14.)
    if n.startswith('block') and n.endswith('_in'): back = 14 * sm(t / m)
    if n.startswith('block') and ('hit' in n): back = 14 + 12 * gate(t, -2, 0, 5, 14)
    if n.startswith('ko'): back = 40 * gate(t, -2, 0, 8, 20) + 26 * sm((t - 40) / 14)             # the current goes: they sink back
    twitch = {q: rise(t, ev[0][0], 5 * ev[0][2], 7, .16) if ev and not loop else 0 * t for q in 'LR'}
    col = keys(SPREAD.get(n, [(0, 0), (m, 0)]), t); leaf = []
    jump = np.zeros(m + 1)
    if not loop:
        for f, e, v in ev:
            if e.startswith('step_') and v >= .3 or e in ('stamp', 'slam', 'land', 'body'): jump = jump + np.abs(rise(t, f, 11 * min(1, v), 4.5, .14))
        if hit is not None and not n.startswith('sig_gravity'): jump = jump + np.abs(rise(t, hit, 9, 5, .15))
        if n.startswith(('hit_', 'guard_break', 'land')) or 'hit' in n: jump = jump + np.abs(rise(t, 0, 17, 4.5, .13))
    for i in range(LEAVES):
        d = i * (1.5 if n not in ('win_b', 'win_b_hold') else 3.4); w = np.interp(t - d, t, col) if not loop else col
        leaf.append(w * (1 - .10 * abs(i - 2)) + np.interp(t - .5 * i, t, jump) * ends)
    return m, c, s, ear, back, twitch, leaf


# ------------------------------------------------------------------ cloth
class Rope:
    """A chain of plates: PBD over the joints, two substeps per frame."""

    def __init__(self, names, rest, par, sag, keep, bodies, planes=(), air=.88):      # planes: (bone, side +1 front or -1 back, metres): never through the trunk to the other side
        self.n, self.par0, self.keep, self.sag, self.air = names, par[names[0]], keep, sag, air
        self.h = np.array([rest[n][:3, 3] for n in names]); self.R = np.array([rest[n][:3, :3] for n in names])
        d = np.linalg.norm(self.h[1] - self.h[0]) if len(names) > 1 else .1
        tip = self.h[-1] + (self.h[-1] - self.h[-2]); self.p = np.concatenate([self.h, tip[None]]); self.len = np.linalg.norm(np.diff(self.p, axis=0), axis=1)
        self.dir = unit(np.diff(self.p, axis=0)); self.body = []; self.planes = [(R.i[b], s, d) for b, s, d in planes]
        for a, b, r in bodies:
            A, B = R.h[R.i[a]], R.h[R.i[b]]; k = [min(r, .97 * seg(q, A, B)[1]) for q in self.p[1:]]; self.body.append((R.i[a], R.i[b], np.array(k)))

    def run(self, A, X, loop, lim):
        """lim: how far a link may leave the vertical, degrees, while he stands; the plates are heavy, they swing and never fly."""
        """A (N, bones, 3, 3) turn against rest, X heads. Returns world turn against rest of every link (N, links, 3, 3)."""
        N = len(A); i0 = R.i[self.par0]; L = len(self.n); out = np.zeros((N, L, 3, 3)); at = lambda k, j: X[k, i0] + A[k, i0] @ (self.p[j] - R.h[i0])
        p = np.array([at(0, j) for j in range(L + 1)]); q = p.copy(); order = list(range(N)) if not loop else [k % (N - 1) for k in range(3 * (N - 1))] + [N - 1]
        pre = order[0]
        warm = [0] * 40 + order                                                    # hangs quietly before the clip begins
        lap = X[-1, R.i['root']] - X[0, R.i['root']] if loop else np.zeros(3)         # a walk goes on: at the seam the cloth is carried back with him
        for c, k in enumerate(warm):
            if c and k < pre and c >= 40:
                p = p - lap; q = q - lap; pre = -1
            for u in (.5, 1.):
                pre = max(pre, 0) if pre >= 0 else k
                a0 = X[pre, i0] * (1 - u) + X[k, i0] * u + S.mix(A[pre, i0][None], A[k, i0][None], np.array([u]))[0] @ (self.p[0] - R.h[i0])
                Rk = S.mix(A[pre, i0][None], A[k, i0][None], np.array([u]))[0]
                up_ = Rk[2, 2] > .55; soft = 1 if up_ else .22                                  # lying or bowed double the plates drape over him instead of keeping their shape
                v = (p - q) * self.air * (1 if up_ else .86); q = p.copy(); p = p + v + np.array([0, 0, -.00136]) * self.sag; p[0] = a0
                for _ in range(3):
                    prev = None
                    for j in range(L):
                        want = Rk @ self.dir[j] if j == 0 else unit(prev * .5 + Rk @ self.dir[j] * .5)
                        d = p[j + 1] - p[j]; e = unit(d); g = unit(e + (want - e) * self.keep[j] * soft)
                        if lim and up_:                                    # about the vertical, not about the trunk
                            z = self.dir[j]; z = unit(np.array([z[0], z[1], min(z[2], -.2)])); hz = Rk @ np.array([z[0], z[1], 0.]); hz[2] = 0
                            w_ = unit(hz + np.array([0, 0, z[2]])); co = float(np.clip(g @ w_, -1, 1)); mx = math.radians(lim)
                            if co < math.cos(mx):
                                s_ = unit(g - w_ * co); g = w_ * math.cos(mx) + s_ * math.sin(mx)
                        p[j + 1] = p[j] + g * self.len[j]; prev = g
                    for a, b, r in self.body:
                        P0 = X[pre, a] * (1 - u) + X[k, a] * u; P1 = X[pre, b] * (1 - u) + X[k, b] * u
                        for j in range(L):
                            c_, dist = seg(p[j + 1], P0, P1)
                            if dist < r[j]:
                                p[j + 1] = c_ + (p[j + 1] - c_) / max(dist, 1e-6) * r[j]
                    for b, s, d in (self.planes if up_ else ()):                      # only while he stands: on the floor the hips are turned against the shoulders
                        nx = A[k, b][:, 0]; g = ((p[1:] - X[k, b]) @ nx) * s - d; p[1:] += np.where(g < 0, -g, 0)[:, None] * nx * s
                    p[1:, 2] = np.maximum(p[1:, 2], .016)
            pre = k
            if c >= len(warm) - N:
                M = A[k, i0]
                for j in range(L):
                    e = unit(p[j + 1] - p[j]); f = M @ self.dir[j]; M = between(f, e) @ M; out[k, j] = M
        if loop:                                                                     # the seam
            out[-1] = out[0]
        return out


def swing(n, first):
    """Largest swing off the vertical, degrees. A walk moves the cape by a hand's width; only leaps and spins throw it further."""
    if n.startswith(DOWN) or 'throw' in n or n.startswith(('air', 'getup', 'rise')):
        return None
    big = n.startswith(('jump', 'roundhouse', 'sweep', 'dive', 'dash', 'boot', 'hit_', 'land'))
    return (55 if big else 26) if 'loin' in first else (48 if big else 24)


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def seg(p, a, b):
    d = b - a; u = np.clip((p - a) @ d / max(d @ d, 1e-9), 0, 1); c = a + d * u; return c, float(np.linalg.norm(p - c))


def between(a, b):
    v = np.cross(a, b); c = float(a @ b)
    if c < -.9999:
        return np.eye(3)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K / (1 + c)


# ------------------------------------------------------------------ nothing goes through the floor
def corners(glb):
    """Corner points of every own part, rest position, stage axes."""
    import sheet
    from scipy.spatial import ConvexHull
    J, parts = sheet.load(glb); V = {}
    for P, N, ji, w, t, c, nm in parts:
        if 'wound' in nm or 'cap_' in nm or 'decal' in nm: continue
        b = ji[np.arange(len(ji)), w.argmax(1)]
        for k in np.unique(b):
            if J[k].startswith('x_'): V.setdefault(J[k], []).append(P[b == k])
    o = {}
    for k, v in V.items():
        v = np.unique(np.round(np.concatenate(v), 4), axis=0)
        try: v = v[ConvexHull(v, qhull_options='QJ').vertices]
        except Exception: pass
        o[k] = v if len(v) < 90 else v[np.linspace(0, len(v) - 1, 90).astype(int)]
    return o


def _ax(a, d):
    a = unit(np.array(a, float)); return S.rot(np.repeat(a[None], len(d), 0), np.array(d, float))


def lifted(at, V, M, axes, loop, floor=.003):
    """Smallest extra turn that keeps the points V (from the joint) above the floor. at (N, 3), M (N, 3, 3), axes: per frame -> [(axis, degrees)].
    Returns the extra turns, world, (N, 3, 3)."""
    N = len(at); D = np.repeat(np.eye(3)[None], N, 0); last = None
    for k in (list(range(N)) * 2 if loop else range(N)):
        low = at[k, 2] + (V @ M[k].T)[:, 2].min()
        if low >= floor and (last is None or np.abs(last).max() < 1):
            D[k] = np.eye(3); last = None; continue
        (a1, d1), (a2, d2) = axes(k); g = np.stack(np.meshgrid(d1, d2, indexing='ij'), -1).reshape(-1, 2)
        T_ = _ax(a1, g[:, 0]) @ _ax(a2, g[:, 1]); z = at[k, 2] + np.einsum('cj,nj->cn', (T_ @ M[k])[:, 2], V).min(1)
        # what no turn can reach (the joint itself lies low) is not asked for
        need = np.maximum(min(floor, z.max()) - z, 0); l = np.zeros(2) if last is None else last
        i = int(((need / .004) ** 2 + (g ** 2).sum(1) / 45 ** 2 + ((g - l) ** 2).sum(1) / 30 ** 2).argmin()); D[k] = T_[i]; last = g[i]
    return D


def main():
    MODEL, SRC, OUT = [os.path.abspath(a) for a in sys.argv[2:5]]
    J, blob = pack.read(SRC); K, _ = pack.read(MODEL); names = [x['name'] for x in K['nodes']]; par = {names[c]: x['name'] for x in K['nodes'] for c in x.get('children', [])}; node = {x['name']: x for x in K['nodes']}
    q2 = lambda q: S.q2m(np.array(q, float)[None][:, [3, 0, 1, 2]])[0]

    def loc(n):
        M = np.eye(4); M[:3, :3] = q2(node[n].get('rotation', [0, 0, 0, 1])); M[:3, 3] = node[n].get('translation', [0, 0, 0]); return M

    def world(n):
        return world(par[n]) @ loc(n) if n in par else loc(n)
    C4 = np.eye(4); C4[:3, :3] = C
    mine = [b for b in names if b.startswith('x_')]; W = {b: world(b) for b in mine}; rest = {b: C4 @ W[b] for b in mine}
    base = {x['name']: i for i, x in enumerate(J['nodes'])}; bins = [blob]; size = [len(blob)]
    depth = lambda b: 0 if not par[b].startswith('x_') else 1 + depth(par[b])
    for b in sorted(mine, key=depth):
        i = len(J['nodes']); J['nodes'].append({k: v for k, v in node[b].items() if k in ('name', 'rotation', 'translation')}); base[b] = i; J['nodes'][base[par[b]]].setdefault('children', []).append(i)
    CO = corners(MODEL)
    legs = [('thigh_L', 'shin_L', .125), ('thigh_R', 'shin_R', .125), ('shin_L', 'foot_L', .100), ('shin_R', 'foot_R', .100)]
    chain = lambda s: sorted(b for b in mine if b.startswith(s) and (s != 'x_cape' or True))
    ropes = [Rope(chain('x_loin'), rest, par, 1.0, [.52, .36, .26, .20, .16], legs, [('hips', 1, .05)], .74)]
    for q in 'LR':
        ropes.append(Rope([b for b in chain('x_cape') if b.endswith(q)], rest, par, 1.0, [.34, .16, .10, .08, .08], legs + [('hips', 'spine_02', .175), ('spine_02', 'neck', .190), ('upperarm_' + q, 'forearm_' + q, .085), ('forearm_' + q, 'hand_' + q, .07)], [('hips', -1, .13)], .84))

    def put(x):
        x = np.ascontiguousarray(x, '<f4'); J['bufferViews'].append(dict(buffer=0, byteOffset=size[0], byteLength=x.nbytes)); bins.append(x.tobytes()); size[0] += x.nbytes
        J['accessors'].append(dict(bufferView=len(J['bufferViews']) - 1, componentType=5126, count=len(x), type='VEC4')); return len(J['accessors']) - 1

    def track(an, inp, b, q):
        q = np.array(q)
        for f in range(1, len(q)):
            q[f] *= -1 if q[f] @ q[f - 1] < 0 else 1
        an['samplers'].append(dict(input=inp, output=put(q), interpolation='LINEAR')); an['channels'].append(dict(sampler=len(an['samplers']) - 1, target=dict(node=base[b], path='rotation')))
    turn = lambda ax, a: np.concatenate([np.array(ax, float) * np.sin(np.radians(a) / 2)[:, None], np.cos(np.radians(a) / 2)[:, None]], -1)
    # the way back: about the stage's side axis seen from the ear
    for an in J['animations']:
        n = an['name']
        if n.endswith('_add'):
            continue
        m, c, s, ear, back, tw, leaf = gestures(n); inp = next(q['input'] for q in an['samplers'] if J['accessors'][q['input']]['count'] == m + 1)
        G, X = S.driven(R, s['G'], s['X']); A = G @ S.T(R.R)
        for q, sg in (('L', 1), ('R', -1)):
            b = 'x_ear_' + q; ax = W[b][:3, :3].T @ np.array([0, 0, 1.])                 # glTF z = stage -y
            r0 = np.array(node[b].get('rotation', [0, 0, 0, 1]), float)[None]
            Wr = C @ W[b][:3, :3]; e = S.q2m(pack.mul(turn(ax, back * 1.0 + tw[q]), turn((0, 1, 0), ear[q] * sg))[:, [3, 0, 1, 2]]); i = R.i['head']; M = A[:, i] @ Wr @ e @ Wr.T
            at = X[:, i] + np.einsum('nij,j->ni', A[:, i], rest[b][:3, 3] - R.h[i]); fold = np.arange(-90, 91, 7.5)
            D = lifted(at, CO[b] - rest[b][:3, 3], M, lambda k: [(A[k, i][:, 1], fold), (A[k, i][:, 0], np.arange(-45, 46, 15.))], c.loop)
            e = Wr.T @ S.T(A[:, i]) @ D @ M @ Wr
            track(an, inp, b, pack.mul(np.repeat(r0, m + 1, 0), S.m2q(e)[:, [1, 2, 3, 0]]))
            for i in range(LEAVES):
                b = f'x_collar_{i + 1:02d}_{q}'; r0 = np.array(node[b].get('rotation', [0, 0, 0, 1]), float)[None]
                Wr = C @ W[b][:3, :3]; g = R.i['spine_03']; at = X[:, g] + np.einsum('nij,j->ni', A[:, g], rest[b][:3, 3] - R.h[g]); a = leaf[i] * COLLAR
                e = S.q2m(turn((1, 0, 0), a)[:, [3, 0, 1, 2]]); M = A[:, g] @ Wr @ e @ Wr.T
                D = lifted(at, CO[b] - rest[b][:3, 3], M, lambda k: [(A[k, g] @ Wr[:, 0], np.arange(-60, 61, 6.)), ((1, 0, 0), np.zeros(1))], c.loop)
                e = Wr.T @ S.T(A[:, g]) @ D @ M @ Wr
                track(an, inp, b, pack.mul(np.repeat(r0, m + 1, 0), S.m2q(e)[:, [1, 2, 3, 0]]))
        for r in ropes:
            o = r.run(A, X, bool(c.loop), swing(n, r.n[0])); up = A[:, R.i[r.par0]]; i = R.i[r.par0]
            at = X[:, i] + np.einsum('nij,j->ni', A[:, i], r.h[0] - R.h[i]); D = np.repeat(np.eye(3)[None], m + 1, 0)
            for j, b in enumerate(r.n):                                                  # plates have width: a panel that touches down lies flat instead of standing on its edge
                M = D @ o[:, j]; f = M @ r.dir[j]
                H = np.cross(f, np.array([0, 0, 1.])); H = np.where(np.linalg.norm(H, axis=1, keepdims=True) < .05, np.array([[0, 1., 0]]), H)
                D2 = lifted(at, CO[b] - r.h[j], M, lambda k: [(H[k], np.arange(-60, 61, 7.5)), (f[k], np.arange(-90, 91, 15.))], c.loop)
                o[:, j] = D2 @ M; D = D2 @ D
                if j + 1 < len(r.n): at = at + np.einsum('nij,j->ni', o[:, j], r.h[j + 1] - r.h[j])
            for j, b in enumerate(r.n):
                P = up if j == 0 else o[:, j - 1]                                       # turn of link against rest, seen from its parent
                rel = np.einsum('nji,njk->nik', P, o[:, j]); Q = C.T @ rel @ C; r0 = W[b][:3, :3]
                Lq = np.einsum('ji,njk,kl->nil', r0, Q, r0); q = S.m2q(Lq)[:, [1, 2, 3, 0]]
                track(an, inp, b, pack.mul(np.repeat(np.array(node[b].get('rotation', [0, 0, 0, 1]), float)[None], m + 1, 0), q))
    data = b''.join(bins); J.pop('skins', None); J['buffers'] = [dict(byteLength=len(data))]
    js = json.dumps(J, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    with open(OUT, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(data)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(data), b'BIN\0') + data)
    print(OUT, len(J['animations']), 'clips', len(data) + len(js), 'bytes')


COLLAR = 1.                                                                       # sign with which a leaf rises off the shoulder about its local X
if __name__ == '__main__':
    main()
