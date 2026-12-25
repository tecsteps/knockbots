"""Exported clip sets and engine scenes as poses. Everything the review shows comes from
here, that is from the GLB files in export/ and not from the solver."""
import functools
import json
import os
import struct
import sys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import numpy as np
import pack
import solver as S

HERE = S.HERE
_lib = {}


class Lib:
    def __init__(self, body='volt'):
        self.body, self.rig = body, S.Rig(os.path.join(HERE, 'rigs', body + '.json'))
        self.path = os.path.join(HERE, 'export/fight_clips' if body == 'volt' else f'export/robots/{body}/{body}_clips')

    @functools.cached_property
    def C(self):
        return pack.clips(self.path + '.glb', self.rig)

    @functools.cached_property
    def side(self):
        return json.load(open(self.path + '.json'))['clips']

    def pose(self, name, f):
        Q, H, _ = self.C[name]; f = min(max(int(round(f)), 0), len(Q) - 1)
        return Q[f], H[f]

    def add(self, base, name, f, w=1.0):
        """An additive layer over a base pose: base * layer, bone by bone."""
        Q, H = base; q, h = self.pose(name, f); q = q * np.sign(q[:, :1] + 1e-9)
        q = np.concatenate([1 + (q[:, :1] - 1) * w, q[:, 1:] * w], 1); q /= np.linalg.norm(q, axis=1, keepdims=True)
        return S.m2q(S.q2m(Q) @ S.q2m(q)), H + (h - self.rig.h[self.rig.i['hips']]) * w

    def root(self, name, f):
        r = self.side[name].get('root')
        if not r:
            return np.zeros(3)
        f = min(int(f), len(r['x']) - 1)
        return np.array([r['x'][f], 0, r['y'][f]])

    def points(self, pose, lost=''):
        """Joints, knuckles and head outline, root at the origin, facing +x."""
        r = self.rig; G, X = S.fk(r, pose[0][None], pose[1][None]); G, X = G[0], X[0]; k = r.p['head'] / .24
        skip = lambda n: n == 'root' or n.startswith(('act_', 'mch_')) or any(n.endswith('_' + q) and n.startswith(('thigh', 'shin', 'foot', 'toe', 'knee')) for q in lost)
        P = [X[i] for i, n in enumerate(r.names) if not skip(n)]; h = r.i['head']; H = G[h] @ r.R[h].T
        P += [X[h] + H @ np.array(v) * k for v in ((0, 0, .21), (.12, 0, .06), (-.12, 0, .06))]
        P += [X[r.i['hand_' + q]] + G[r.i['hand_' + q]][:, 1] * S.FIST for q in 'LR']
        P += [X[r.i['foot_' + q]] + (G[r.i['foot_' + q]] @ r.R[r.i['foot_' + q]].T) @ np.array([-.075, 0, -.09]) for q in 'LR' if q not in lost]
        return np.array(P)


def lib(body='volt'):
    if body not in _lib:
        _lib[body] = Lib(body)
    return _lib[body]


# ---------------------------------------------------------------- engine scenes
C_ = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0.]])         # engine axes to stage axes


def scenes(path):
    """{name: [tick: (freeze, event, [side dict, side dict])]}, see scene.cc."""
    import scenes as SC
    b = open(path, 'rb').read(); o = 0; out = {}
    while o < len(b):
        assert b[o:o + 4] == b'SCEN'; name = b[o + 4:o + 36].split(b'\0')[0].decode(); T, = struct.unpack_from('<i', b, o + 36); o += 40; L, K = [], []
        for i in range(2):
            nb, nl = struct.unpack_from('<ii', b, o); names = b[o + 8:o + 8 + nl].decode().split('\n')[:nb]; o += 8 + nl
            r = lib(SC.SCENES[name].get('bodies', ('volt', 'volt'))[i]).rig; K.append((nb, r, [names.index(n) for n in r.names if n in names], [r.i[n] for n in r.names if n in names]))
        for _ in range(T):
            fr, ev = struct.unpack_from('<ff', b, o); o += 8; sides = []
            for nb, r, at, mine in K:
                v = struct.unpack_from('<12f', b, o); o += 48; M = np.frombuffer(b, '<f4', nb * 12, o).reshape(nb, 4, 3).astype(float); o += nb * 48
                f = v[5]; R = np.transpose(M[:, :3], (0, 2, 1)).copy(); X = M[:, 3] - [v[3], v[4], 0]
                R[:, 0] *= f; X[:, 0] *= f                                    # undo the mirror: the robot's own space
                G, P = r.R.copy(), r.h.copy(); G[mine] = (C_ @ R)[at]; P[mine] = (X @ C_.T)[at]
                rel = np.stack([np.eye(3) if p < 0 else (G[p] @ r.rel[i]).T @ G[i] for i, p in enumerate(r.parent)]); Q = S.m2q(rel)
                sides.append(dict(act=int(v[0]), frame=v[1], duration=v[2], x=v[3], y=v[4], face=int(f), t=v[6], contact=v[7] > 0, gap=v[8], lock=(v[9] > 0, v[10] > 0), hp=v[11], pose=(Q, P[r.i['hips']])))
            L.append((fr, ev, sides))
        out[name] = L
    return out
