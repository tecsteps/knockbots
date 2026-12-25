"""Measures clips on the skinned mesh: ground penetration, foot sliding,
contact position, IK, start and end pose. Works on solved clips and on the re-read GLB.
   python3 tools/measure.py [clip ...]"""
import math
import os
import sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import solver as S

R = S.RIG
_m = {}


def mesh():
    if not _m:
        d = np.load(S.WORK + f'/mesh_{S.BODY}.npz'); P, B, W = d['P'].reshape(-1, 3), d['B'].reshape(-1, 2), d['W'].reshape(-1, 2)
        k = np.unique(np.concatenate([np.round(P * 2e3), B], 1), axis=0, return_index=True)[1]
        P, B, W = P[k], B[k], W[k]; own = d['own'].ravel()[k]      # not own: spring parts such as the antenna, the runtime bends them
        W = W / W.sum(1, keepdims=True)
        rod = np.array([n.startswith('act_') for n in R.names])
        leg = {s: np.array([n in (f'thigh_{s}', f'shin_{s}', f'foot_{s}', f'toe_{s}') or (n.startswith(('thigh_', 'shin_', 'kneecap')) and n.endswith(s)) for n in R.names]) for s in 'LR'}
        _m.update(P=P, B=B, W=W, rod=rod[B[:, 0]] | ~own, leg={s: leg[s][B[:, 0]] for s in 'LR'}, group=np.array(R.names)[B[:, 0]])
    return _m


def heights(G, X, keep):
    m = mesh(); P, B, W = m['P'][keep], m['B'][keep], m['W'][keep]
    A = G @ S.T(R.R); t = X - S.mv(A, R.h); z = np.zeros((len(G), len(P)))
    for f in range(len(G)):
        a = np.concatenate([A[f][:, 2], t[f][:, 2:3]], 1)
        q = np.concatenate([P, np.ones((len(P), 1))], 1)
        z[f] = np.einsum('ij,ij->i', a[B[:, 0]], q) * W[:, 0] + np.einsum('ij,ij->i', a[B[:, 1]], q) * W[:, 1]
    return z


def missing(name):
    return {'one_leg_L': 'R', 'one_leg_R': 'L', 'no_legs': 'LR'}.get(name.removesuffix('_f').removesuffix('_b') if name[:3] in ('one', 'no_') else name, '')


def planted(c, s):
    """Frames (inclusive intervals) in which the clip promises a planted foot."""
    if 'sim' in c.info and not getattr(c, '_in', 0):          # physics decides there; report.slip measures every frame anyway
        c._in = 1; o = [(max(a, c.info['sim'][1]), b) for a, b in planted(c, s) if b - max(a, c.info['sim'][1]) >= 1]; c._in = 0
        return o
    if getattr(c, 'parts', None):
        return [(a + o, min(b + o, e - 1)) for p, o, e in c.parts for a, b in planted(p, s) if min(b + o, e - 1) - a - o >= 1]
    K = sorted(c.foot[s], key=lambda k: k[0]); o = []
    for a, b in zip(K, K[1:]):
        if abs(a[1][2] - S.SOLE) < 1e-6 and all(abs(a[1][i] - b[1][i]) < 1e-6 for i in range(3)):
            if o and o[-1][1] >= a[0] - 1e-6: o[-1][1] = b[0]
            else: o.append([a[0], b[0]])
    # while the leg is posed in pelvis space, or fades out of it, the foot key does not hold the boot
    kf = sorted(c.ch['kf' + s], key=lambda k: k[0]) if hasattr(c, 'ch') else []; val = lambda k: float(np.ravel(k[1])[0]); busy = [(p[0], q[0]) for p, q in zip(kf, kf[1:]) if val(p) > 1e-3 or val(q) > 1e-3]
    r = []
    for a, b in o:
        a, b = math.ceil(a), math.floor(b)
        for i, j in busy:
            if i < b and j > a:
                a, b = (max(a, math.ceil(j)), b) if i <= a else (a, min(b, math.floor(i)))
        for q, i, j in c.info.get('skid', []):
            if q == s and i < b and j > a:
                a = max(a, math.ceil(j))
        if b - a >= 1: r.append((a, b))
    return r


def one(c, s, G=None, X=None):
    """G, X: poses with the root path applied. Default: the solver's."""
    G = s['G'] if G is None else G; X = s['X'] if X is None else X
    m = mesh(); add = c.info.get('additive'); o = dict(frames=c.n)
    keep = ~m['rod'].copy()
    for q in missing(c.name):
        keep &= ~m['leg'][q]
    if not add:
        z = heights(G, X, keep); lo = z.min(1)
        if c.info.get('air'):                                  # no root in the clip: how far the pose reaches below the engine's root (it touches down that much early)
            o['reaches_below_root_mm'] = round(max(0, -float(lo.min())) * 1000, 1); lo = lo * 0
        f = int(lo.argmin()); g = m['group'][keep]
        o['penetration_mm'] = round(max(0, -float(lo.min())) * 1000, 1); o['penetration_at'] = (f, str(g[z[f].argmin()]))
        o['frames_below_5mm'] = int((lo < -.005).sum())
        o['height'] = [round(float(v), 3) for v in (z.max(1).min(), z.max(1).max())]
        if c.name == 'sweep':
            o['height_f8_17'] = round(float(z[8:18].max()), 3)
    if hasattr(c, 'foot') and not add and 'plants' not in c.info:
        sl = {}; tot = 0
        for q in 'LR':
            if q in missing(c.name): continue
            w = 0; i = R.i['toe_' + q]
            for a, b in planted(c, q):
                kf = s['ch']['kf' + q][a:b + 1, 0] if len(s['ch']['kf' + q]) > b else np.zeros(b - a + 1)
                p = X[a:b + 1, i, :2][kf < 1e-3]
                if len(p) > 1:
                    w = max(w, float(np.linalg.norm(p - p[0], axis=1).max())); tot += len(p)
            sl[q] = round(w * 1000, 1)
        o['slide_mm'], o['planted_frames'] = sl, tot
    i = s['info']
    o['reach_miss_mm'] = {k: round(float(i[k].max()) * 1000, 1) for k in ('missL', 'missR', 'lmissL', 'lmissR') if not (k[0] == 'l' and k[-1] in missing(c.name)) and i[k].max() > .001}
    for a in c.contacts:
        import clips
        e = clips.effector(c, s, a['effector'])[a['frame']] - s['root'][a['frame']] - np.array(a['point'])
        o.setdefault('contact', []).append(dict(frame=a['frame'], effector=a['effector'], error_mm=round(float(np.linalg.norm(e)) * 1000, 1)))
    o['hips_max_x'] = round(float(np.abs(s['hips'][:, 0]).max()), 3)
    return o


if __name__ == '__main__':
    import clips
    for n in sys.argv[1:] or clips.CLIPS:
        c, s = clips.solved(n); o = one(c, s)
        flag = [k for k, t in (('PEN', o.get('penetration_mm', 0) > 8), ('SLIDE', max(o.get('slide_mm', {'': 0}).values(), default=0) > 5), ('MISS', max(o['reach_miss_mm'].values(), default=0) > 10),
                                ('CONTACT', any(a['error_mm'] > 12 for a in o.get('contact', [])))) if t]
        print(f"{n:20s}", 'n', o['frames'], 'pen', o.get('penetration_mm'), o.get('penetration_at'), o.get('frames_below_5mm'), 'slide', o.get('slide_mm'), 'miss', o['reach_miss_mm'], 'ct', [(a['effector'], a['error_mm']) for a in o.get('contact', [])], 'hx', o['hips_max_x'], o.get('height_f8_17', ''), ' '.join(flag))
