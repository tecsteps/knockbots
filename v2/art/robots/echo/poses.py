"""Writes every clip as skin matrices of all bones, wings included, for review.py and for checks.

    KB_ANIM_WORK=W KB_BODY=echo python3 poses.py ANIM_DIR echo.glb echo_clips.glb OUT.npz clip clip ..."""
import os
import sys
import numpy as np

anim, model, packed, out, *want = [os.path.abspath(a) if i < 4 else a for i, a in enumerate(sys.argv[1:])]
os.chdir(anim)
sys.path[:0] = [anim, anim + '/tools']
os.environ['KB_ANIM_DIR'] = anim
import own as _own                                                                  # noqa: F401  her stance and clips
import clips
import pack
import solver as S

C = np.eye(4)
C[:3, :3] = [[1, 0, 0], [0, 0, -1], [0, 1, 0]]
j, _ = pack.read(model)
N = {n['name']: n for n in j['nodes']}
par = {j['nodes'][c]['name']: n['name'] for n in j['nodes'] for c in n.get('children', [])}
oj, ob = pack.read(packed)
on = [n['name'] for n in oj['nodes']]


def loc(n, q=None):
    M = np.eye(4)
    q = np.array(N[n].get('rotation', [0, 0, 0, 1]) if q is None else q, float)
    M[:3, :3] = S.q2m(q[None][:, [3, 0, 1, 2]] / np.linalg.norm(q))[0]
    M[:3, 3] = N[n].get('translation', [0, 0, 0])
    return M


def rest(n):
    return rest(par[n]) @ loc(n) if n in par else loc(n)


xs = [n for n in N if n.startswith('x_')]
order = []
while len(order) < len(xs):
    order += [n for n in xs if n not in order and (par[n] in order or not par[n].startswith('x_'))]
R0 = {n: rest(n) for n in N if n in S.RIG.i or n.startswith('x_')}
on_par = {oj['nodes'][c]['name']: n['name'] for n in oj['nodes'] for c in n.get('children', [])}


def from_file(r, a, hips):
    """The clip as the engine will read it, from the keys in the GLB; the root path of the fight is put back at the hips."""
    tr = {on[ch['target']['node']]: pack.accessor(oj, ob, a['samplers'][ch['sampler']]['output']) for ch in a['channels'] if ch['target']['path'] == 'rotation'}; F = len(hips); W = {}

    def world(n):
        if n not in W:
            M = np.repeat(loc(n)[None], F, 0)
            if n in tr:
                q = np.asarray(tr[n], float); M[:, :3, :3] = S.q2m((q / np.linalg.norm(q, axis=1, keepdims=True))[:, [3, 0, 1, 2]])
            W[n] = world(par[n]) @ M if n in par else C @ M
        return W[n]
    A = np.stack([world(n) @ np.linalg.inv(C @ rest(n)) for n in r.names], 1); G = A[..., :3, :3] @ r.R; X = np.einsum('fbij,bj->fbi', A[..., :3, :3], r.h) + A[..., :3, 3]
    return G, X + (hips - X[:, r.i['hips']])[:, None]


res = {}
for n in want or [a['name'] for a in oj['animations'] if not a['name'].endswith('_add')]:
    c, s = clips.solved(n)
    r = S.RIG
    a = next(a for a in oj['animations'] if a['name'] == n)
    G, X = S.driven(r, *from_file(r, a, s['X'][:, r.i['hips']]))
    A = G @ S.T(r.R)
    t = X - S.mv(A, r.h)
    F = len(A)
    M = np.zeros((F, len(r.names) + len(order), 4, 4))
    M[..., 3, 3] = 1
    M[:, :len(r.names), :3, :3], M[:, :len(r.names), :3, 3] = A, t
    a = next(a for a in oj['animations'] if a['name'] == n)
    tr = {on[ch['target']['node']]: pack.accessor(oj, ob, a['samplers'][ch['sampler']]['output']) for ch in a['channels'] if on[ch['target']['node']].startswith('x_')}
    names = list(r.names) + order
    for f in range(F):
        W = {}
        for k, x in enumerate(order):
            p = par[x]
            P = W[p] if p in W else np.linalg.inv(C) @ M[f, r.i[p]] @ C @ R0[p]
            W[x] = P @ loc(x, tr[x][f] if x in tr else None)
            M[f, len(r.names) + k] = C @ W[x] @ np.linalg.inv(R0[x]) @ np.linalg.inv(C)
    res['c_' + n] = M.astype('f4')
    fc = [c.info['faces'](f) if 'faces' in c.info else 1 for f in range(F)]
    res['f_' + n], res['k_' + n] = np.array(fc), np.array(c.info.get('marks', []) or [0])
    res['d_' + n] = np.array(float(c.info.get('dist') or 0))
np.savez_compressed(out, names=np.array(names), **res)
print(len(want) or len(oj['animations']), 'clips ->', out)
