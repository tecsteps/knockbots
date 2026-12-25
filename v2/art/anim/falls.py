"""Falls that nobody keys by hand. Frames a..b of a solved clip are replaced by a rigid
body simulation (tools/fall.cc) that starts in the keyed pose, is pushed, falls under the
engine's gravity and lands with the real armour hulls on the floor. The keyed clip stays
in as the wish of the muscles; `tone` says per frame how strongly they follow it."""
import os
import subprocess
import sys
import tempfile
import math
import numpy as np
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tools'))
import solver as S

BODIES = [('hips',), ('spine_01', 'spine_02'), ('spine_03', 'clavicle_L', 'clavicle_R', 'pauldron_L', 'pauldron_R', 'neck'), ('head',), ('upperarm_L',), ('upperarm_R',),
          ('forearm_L', 'hand_L'), ('forearm_R', 'hand_R'), ('thigh_L',), ('thigh_R',), ('shin_L',), ('shin_R',), ('foot_L', 'toe_L'), ('foot_R', 'toe_R')]
MASS = [15, 6, 30, 5, 4.5, 4.5, 6, 6, 7.5, 7.5, 5.5, 5.5, 3, 3]
#        a  b  bone of the joint, muscle, damping, cone (deg) or hinge
JOINTS = [(0, 1, 'spine_01', 5, .30, 22), (1, 2, 'spine_03', 5, .30, 24), (2, 3, 'neck', .9, .16, 48),
          (2, 4, 'upperarm_L', .9, .07, 95), (2, 5, 'upperarm_R', .9, .07, 95), (4, 6, 'forearm_L', .5, .06, 0), (5, 7, 'forearm_R', .5, .06, 0),
          (0, 8, 'thigh_L', 3.0, .10, 72), (0, 9, 'thigh_R', 3.0, .10, 72), (8, 10, 'shin_L', 1.8, .08, 0), (9, 11, 'shin_R', 1.8, .08, 0), (10, 12, 'foot_L', .7, .40, 38), (11, 13, 'foot_R', .7, .40, 38)]
G_TICK = .0085
_bin = []


def _exe():
    if not _bin:
        src = os.path.join(S.HERE, 'tools', 'fall.cc'); o = os.path.join(S.WORK, 'fall')
        if not os.path.exists(o) or os.path.getmtime(o) < os.path.getmtime(src):
            subprocess.run(['clang++', '-O3', '-std=c++20', '-o', o, src], check=True)
        _bin.append(o)
    return _bin[0]


def _w(axis, deg):
    return S.m2q(S.rot(np.array([axis], float), np.array([deg], float)))[0]


def simulate(s, a, b, tone, v0=None, spin=(0, 0, 0), kicks=(), guide=None, mu=.55, rest=.12, sub=40, rate=1.0, carried=0, stiff=1.0):
    """s: solved clip. tone: {frame: strength or {bone: strength}}. v0: start velocity per frame
    (None: from the keys). spin: extra turn in degrees per frame about the stage axes. kicks:
    [(frame, bone, velocity change of that part, rest point or None)]. guide: (x, y, strength).
    rate: engine ticks per clip frame. stiff: friction of the joint dampers (a fifth of it once the trunk is let go). carried: frames for which the trunk follows the keys (held by
    the thrower) and only head and limbs are free. Returns orientation D (n, 14, 3, 3) and joints X0 (n, 14, 3)."""
    r = S.RIG; I = r.i; n = b - a + 1
    hull = [np.concatenate([S.HULL[k] for k in bs if k in S.HULL]) for bs in BODIES]; head = [r.h[I[bs[0]]] for bs in BODIES]
    com = [(h.min(0) + h.max(0)) / 2 * .6 + h.mean(0) * .4 for h in hull]; com[0][1] = com[1][1] = com[2][1] = com[3][1] = 0
    D = np.stack([s['G'][:, I[bs[0]]] @ r.R[I[bs[0]]].T for bs in BODIES], 1)
    P = np.stack([s['X'][:, I[bs[0]]] + S.mv(D[:, k], com[k] - head[k]) for k, bs in enumerate(BODIES)], 1)
    fmt = lambda x: ' '.join(f'{q:.9g}' for q in np.ravel(x)); L = []
    caps = [(10, 11, 'shin_L', 'shin_R', .20), (8, 9, 'thigh_L', 'thigh_R', .19), (6, 8, 'forearm_L', 'thigh_L', .22), (7, 9, 'forearm_R', 'thigh_R', .22), (12, 13, 'foot_L', 'foot_R', .20),
            (6, 2, 'forearm_L', 'spine_03', .30), (7, 2, 'forearm_R', 'spine_03', .30), (6, 3, 'forearm_L', 'head', .26), (7, 3, 'forearm_R', 'head', .26)]
    if S.BODY == 'brass':                                      # the boiler is wide and has a cylinder on the right arm
        caps = [(p, q, a, b, d + {('forearm_L', 'spine_03'): .13, ('forearm_R', 'spine_03'): .16}.get((a, b), 0)) for p, q, a, b, d in caps]
    w0 = np.radians(np.array(spin, float)); c0 = np.sum(P[a] * np.array(MASS)[:, None], 0) / sum(MASS)
    L.append(f'{len(BODIES)} {len(JOINTS)} {len(caps)} {n} {len(kicks)} {G_TICK * rate * rate} {mu} {rest} {sub}')
    for k in range(len(BODIES)):
        e = np.ptp(hull[k], axis=0); m = MASS[k]; it = m / 12 * np.array([e[1] ** 2 + e[2] ** 2, e[0] ** 2 + e[2] ** 2, e[0] ** 2 + e[1] ** 2]) * .8
        v = P[a + 1, k] - P[a, k] if v0 is None else np.array(v0, float) + np.cross(w0, P[a, k] - c0)
        d = S.m2q((D[a + 1, k] @ D[a, k].T)[None])[0]; d = d * np.sign(d[0] or 1); w = 2 * d[1:] if v0 is None else w0
        L.append(f'{m} {fmt(1 / it)} {fmt(P[a, k])} {fmt(S.m2q(D[a, k][None])[0])} {fmt(v)} {fmt(w)} {len(hull[k])} {fmt(hull[k] - com[k])}')
    rel = []
    for i, (p, q, bone, k, damp, cone) in enumerate(JOINTS):
        j = r.h[I[bone]]; R0 = S.T(D[:, p]) @ D[:, q]; rel.append(S.m2q(R0)); c = np.array([1, 0, 0, 0.])
        pa = I[BODIES[p][0]] if p != 2 else I['spine_03']; qb = I[bone]
        if cone:
            sg = 1 if bone[-1] == 'L' else -1
            if bone.startswith('thigh'):
                c = S.m2q((S.rx(8 * sg) @ S.ry(-42))[None])[0]
            elif bone.startswith('upperarm'):
                c = S.m2q((S.rz(-20 * sg) @ S.rx(35 * sg) @ S.ry(-40))[None])[0]
            elif bone == 'neck':
                c = S.m2q(S.ry(0)[None])[0]
            ax, bx, ya, yb, lo, hi = np.zeros(3), np.zeros(3), np.zeros(3), np.zeros(3), 0, math.radians(cone)
        else:
            ax, bx, ya, yb = r.R[pa][:, 0], r.R[qb][:, 0], r.R[pa][:, 1], r.R[qb][:, 1]
            x = S.mv(s['G'][:, pa], np.tile([1., 0, 0], (len(D), 1))); y0, y1 = s['G'][:, pa][:, :, 1], s['G'][:, qb][:, :, 1]
            an = np.arctan2(np.sum(np.cross(y0, y1) * x, 1), np.sum(y0 * y1, 1)); sg = np.sign(np.sum(an)) or 1
            lim = (6, 138) if bone.startswith('shin') else (8, 128); lo, hi = sorted((math.radians(lim[0]) * sg, math.radians(lim[1]) * sg))
        L.append(f'{p} {q} {0 if cone else 1} {fmt(j - com[p])} {fmt(j - com[q])} {fmt(ax)} {fmt(bx)} {fmt(ya)} {fmt(yb)} {lo} {hi} {k} {damp * stiff} {fmt(c)}')
    end = {'spine_03': 'neck'}
    for p, q, x, y, rad in caps:
        t = lambda b: (r.h[I[b]], r.h[I[{'forearm': 'hand', 'thigh': 'shin', 'shin': 'foot', 'foot': 'toe'}[b[:-2]] + b[-2:]]] if b[:-2] in ('forearm', 'thigh', 'shin', 'foot') else r.tail[I[b]])
        (x0, x1), (y0, y1) = t(x), t(y); L.append(f'{p} {q} {fmt(x0 - com[p])} {fmt(x1 - com[p])} {fmt(y0 - com[q])} {fmt(y1 - com[q])} {rad}')
    fr = sorted(tone); names = [j[2] for j in JOINTS]
    val = lambda f, b: (lambda t: t if np.isscalar(t) else t.get(b, t.get(b[:-2], t.get('', 0))))(tone[f])
    st = np.stack([np.interp(np.arange(a, b + 1), fr, [val(f, m) for f in fr]) for m in names], 1)
    for f in range(n):
        g = guide(a + f) if guide else (0, 0, 0)
        L.append(' '.join(f'{st[f, i]:.6g} {fmt(rel[i][a + f])}' for i in range(len(JOINTS))) + ' ' + fmt(g))
    idx = {k: i for i, bs in enumerate(BODIES) for k in bs}
    for t, bone, dv, at in kicks:
        k = idx[bone]; at = com[k] if at is None else np.asarray(at, float)
        L.append(f'{t - a} {k} {fmt(np.array(dv, float) * MASS[k])} {fmt(at - com[k])}')
    L.append(str(carried) + ' ' + ' '.join(f'{fmt(P[a + f, k])} {fmt(S.m2q(D[a + f, k][None])[0])}' for f in range(carried + 1 if carried else 0) for k in range(3)))
    with tempfile.TemporaryDirectory(dir=S.WORK) as d:
        open(d + '/i', 'w').write('\n'.join(L)); subprocess.run([_exe(), d + '/i', d + '/o'], check=True); o = np.loadtxt(d + '/o').reshape(n, len(BODIES), 7)
    Do = S.q2m(o[..., 3:])
    return Do, np.stack([o[:, k, :3] + S.mv(Do[:, k], head[k] - com[k]) for k in range(len(BODIES))], 1)


def replace(c, s, a, b, sim, fade_in=2, fade_out=5):
    """Put the simulated frames a..b into the solved clip: whole between a + fade_in and
    b - fade_out, blended bone by bone at the ends."""
    r = S.RIG; I = r.i; Do, Xo = sim; G = s['G'][a:b + 1].copy(); n = b - a + 1; idx = {k: i for i, bs in enumerate(BODIES) for k in bs}
    loc = lambda bone: S.q2m(s['Q'][a:b + 1, I[bone]])
    for bone in r.order:
        nm = r.names[bone]; p = r.parent[bone]
        if nm == 'root':
            continue
        if nm in idx and nm.split('_')[0] not in ('clavicle', 'pauldron', 'neck', 'hand', 'toe'):
            G[:, bone] = Do[:, idx[nm]] @ r.R[bone]
        elif nm == 'neck':
            G[:, bone] = S.mix(Do[:, 2], Do[:, 3], .5) @ r.R[bone]
        elif nm.startswith('pauldron'):
            q = nm[-1]; now = S.mv(Do[:, idx['upperarm_' + q]], r.h[I['forearm_' + q]] - r.h[I['upperarm_' + q]])
            G[:, bone] = S.swing(r, q, Do[:, 2], now, S.FOLLOW) @ r.R[bone]
        elif nm.startswith(('clavicle', 'toe')):
            G[:, bone] = G[:, p] @ r.rel[bone]
        else:
            G[:, bone] = G[:, p] @ r.rel[bone] @ loc(nm)
    c.info['sim'] = (a, b)                                    # a foot is only promised as planted when the last trace of the simulation is gone
    Q = s['Q'].copy(); hips = s['hips'].copy(); f = np.arange(n); one = np.ones(n)
    w = np.minimum(S.smooth(f / fade_in) if fade_in else one, S.smooth((n - 1 - f) / fade_out) if fade_out else one)
    for bone in range(len(r.names)):
        p = r.parent[bone]
        if p < 0 or r.names[bone].startswith(('act_', 'kneecap')) or '_twist_' in r.names[bone]:
            continue
        L = S.T(r.rel[bone]) @ S.T(G[:, p]) @ G[:, bone]; Q[a:b + 1, bone] = S.m2q(S.mix(S.q2m(Q[a:b + 1, bone]), L, w))
    hips[a:b + 1] += (Xo[:, 0] - s['root'][a:b + 1] - hips[a:b + 1]) * w[:, None]
    return arms_clear(c, finish(c, s, Q, hips), a, b)


def arms_clear(c, s, a, b):
    """The hands keep their keyed bend, the simulated hull had them straight: turn the arm about
    the shoulder until glove and forearm stay above the floor."""
    r = S.RIG; I = r.i; Q = s['Q'].copy(); n = len(Q)
    for q in 'LR':
        sh = s['X'][:, I['upperarm_' + q]]; ang = np.zeros(n); ax = np.zeros((n, 3)); ax[:, 1] = 1
        for f in range(a, b + 1):
            p = np.concatenate([s['X'][f, I[k]] + (h - r.h[I[k]]) @ (s['G'][f, I[k]] @ r.R[I[k]].T).T for k, h in S.HULL.items() if k in (f'forearm_{q}', f'hand_{q}') or k.endswith('_' + q) and k.startswith(('index', 'middle', 'ring', 'pinky', 'thumb'))]); k = p[:, 2].argmin()
            if p[k, 2] < 0:
                d = p[k] - sh[f]; h = np.hypot(d[0], d[1]); l = np.linalg.norm(d); ax[f] = (d[1], -d[0], 0) / max(h, 1e-6)
                ang[f] = math.degrees(math.asin(np.clip((d[2] - p[k, 2]) / l, -1, 1)) - math.asin(np.clip(d[2] / l, -1, 1)))
        if not ang.any():
            continue
        w = np.maximum(ang, np.convolve(np.pad(ang, 2), [.15, .5, 1, .5, .15], 'same')[2:-2] * .8); v = np.convolve(np.pad(w, 1, 'edge'), [.2, .6, .2], 'same')[1:-1]; w = np.maximum(ang, v)
        k = ang.argmax(); ax = np.where((ang > 0)[:, None], ax, ax[k]); u = I['upperarm_' + q]; p = r.parent[u]
        G = S.rot(ax, w) @ s['G'][:, u]; Q[:, u] = S.m2q(S.T(r.rel[u]) @ S.T(s['G'][:, p]) @ G)
    return finish(c, s, Q, s['hips'].copy())


def finish(c, s, Q, hips):
    """Rebuild world poses and everything measured from them after Q or hips changed."""
    r = S.RIG
    for k in range(1, len(Q)):
        Q[k] *= np.where(np.sum(Q[k] * Q[k - 1], -1, keepdims=True) < 0, -1, 1)
    G, X = S.fk(r, Q, hips); s = dict(s); s.update(Q=Q, hips=hips, G=G, X=X + s['root'][:, None]); s['info'] = dict(s['info']); ft = dict(s['foot'])
    for q in 'LR':
        s['info']['knuckle' + q] = s['X'][:, r.i['hand_' + q]] + G[:, r.i['hand_' + q]][:, :, 1] * S.FISTS[q] * c.info.get('hold', 1.0)
        F = [np.array(x) for x in ft[q]]; F[0] = s['X'][:, r.i['toe_' + q]]; F[1] = G[:, r.i['foot_' + q]] @ r.R[r.i['foot_' + q]].T; F[2] = G[:, r.i['toe_' + q]] @ r.R[r.i['toe_' + q]].T; F[3] = s['X'][:, r.i['foot_' + q]]; ft[q] = F
    s['foot'] = ft
    return s


def lowest(s):
    """Lowest armour point per frame (m above the floor) and the bone it belongs to."""
    r = S.RIG; z = np.full(len(s['G']), 9.0); who = np.zeros(len(z), int)
    for b, h in S.HULL.items():
        if b.startswith('act_') or b not in r.i:
            continue
        i = r.i[b]; M = s['G'][:, i] @ r.R[i].T; y = (s['X'][:, i, 2][:, None] + np.einsum('nj,kj->nk', M[:, 2], h - r.h[i])).min(1); who = np.where(y < z, i, who); z = np.minimum(z, y)
    return z, who


def on_floor(c, s, a, b, ramp=2):
    """Lying and kneeling frames: raise the body until no armour point is below the floor (never lowers it)."""
    import measure as M                                       # every armour vertex, not the reduced hull of the simulation
    z = lowest(s)[0]; k = slice(max(0, a - ramp), b + ramp + 1); z[k] = np.minimum(z[k], M.heights(s['G'][k], s['X'][k], ~M.mesh()['rod']).min(1)) if os.path.exists(S.WORK + f'/mesh_{S.BODY}.npz') else z[k]
    up = np.maximum(0, -z); w = np.zeros(len(z)); w[a:b + 1] = 1
    for k in range(ramp):
        w[max(0, a - k - 1)] = max(w[max(0, a - k - 1)], 1 - (k + 1) / (ramp + 1)); j = min(len(z) - 1, b + k + 1); w[j] = max(w[j], 1 - (k + 1) / (ramp + 1))
    up = up * w; sm = np.convolve(np.pad(up, 2, 'edge'), [.1, .2, .4, .2, .1], 'same')[2:-2]
    h = s['hips'].copy(); h[:, 2] += np.maximum(up, sm * w); return finish(c, s, s['Q'].copy(), h)



def mirrored(G, X):
    """The same picture drawn with the other face: x reflected, left and right exchanged."""
    r = S.RIG; M, Y = np.diag([-1., 1, 1]), np.diag([1., -1, 1]); sw = [r.i.get(n[:-1] + {'L': 'R', 'R': 'L'}[n[-1]], k) if n[-2:] in ('_L', '_R') else k for k, n in enumerate(r.names)]
    D = np.einsum('nbij,bjk->nbik', G, np.swapaxes(r.R, 1, 2)); D = M @ D[:, sw] @ Y
    # the bone's own joint: reflect the origin of its partner
    return np.einsum('nbij,bjk->nbik', D, r.R), X[:, sw] * np.array([-1, 1, 1])


def carried_victim(c, s, flip, slam, worldx, a=2, b=36, tone=None):
    """A thrown body: trunk on the keyed path up to the slam, everything else hangs from it;
    free from the slam on. Works in the world, across the engine's face flip."""
    G, X = s['G'].copy(), s['X'].copy(); mg, mx = mirrored(G[:flip], X[:flip]); G[:flip], X[:flip] = mg, mx; X[:, :, 0] += np.array([worldx(f) for f in range(len(X))])[:, None]
    w = dict(s); w['G'], w['X'] = G, X
    Do, Xo = simulate(w, a, b, tone or {a: .25, a + 4: {'': .05, 'thigh': .16, 'shin': .10}, 9: {'': .06, 'thigh': .50, 'shin': .30}, slam - 9: {'': .06, 'thigh': .45, 'shin': .25}, slam - 4: .08, slam: .10, slam + 2: .03, slam + 5: .06, slam + 9: .5, b: .8}, carried=slam - a, stiff=10)
    Xo[:, :, 0] -= np.array([worldx(f) for f in range(a, b + 1)])[:, None]
    k = flip - a; sw = [0, 1, 2, 3, 5, 4, 7, 6, 9, 8, 11, 10, 13, 12]; M, Y = np.diag([-1., 1, 1]), np.diag([1., -1, 1])
    Do[:k] = M @ Do[:k][:, sw] @ Y; Xo[:k] = Xo[:k][:, sw] * np.array([-1, 1, 1])
    return replace(c, s, a, b, (Do, Xo), 3, 7)


def aimed(s, a, b, at, where, v0, rounds=7, gain=.75, **kw):
    """simulate(), with the start velocity corrected until the pelvis rests at `where` (x, y in
    stage space) on frame `at`: he falls to the spot he later gets up from, nothing slides."""
    v = np.array(v0, float); best = None; kw.setdefault('stiff', 3.0)
    for _ in range(rounds):
        o = simulate(s, a, b, v0=v, **kw); e = np.array(where) - o[1][at - a, 0, :2]; d = float(np.hypot(*e))
        if best is None or d < best[0]:
            best = d, o, v.copy()
        if d < .02:
            break
        v[:2] += e * gain / (at - a)
    if os.environ.get('KB_DEBUG'):
        print('aimed: off by', round(best[0], 3), 'start', best[2].round(3))
    return best[1]
