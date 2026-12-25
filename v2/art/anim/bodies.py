"""Stand-in bodies for the nine robots that are not modelled yet: the REAL Volt (skeleton,
armour hulls, preview mesh) stretched per bone to the art bible's proportions. As soon as a
robot is finished, `python3 tools/dump_glb.py ROBOT.glb NAME` replaces its stand-in.
   python3 bodies.py            writes rigs/NAME.json, rigs/NAME_hull.npz, WORK/mesh_NAME.npz"""
import json
import os
import sys
import numpy as np

VOLT = dict(height=1.96, shoulders=.54, leg=.90, head=.24, arm=.585, hips=.118)
#             height shoulder  leg   head  arm   hips  thickness of the limbs
BIBLE = dict(ronin=(1.98, .48, .98, .23, .600, .118, 1.0), halo=(2.06, .42, 1.06, .22, .610, .106, .86), titan=(1.94, .68, .80, .22, .640, .155, 1.22), viper=(1.90, .42, .96, .23, .600, .108, .86),
             echo=(1.92, .42, 1.04, .22, .570, .112, .92), frost=(1.98, .54, .92, .23, .595, .128, 1.08), anubis=(2.04, .47, 1.02, .25, .620, .112, .94), brass=(1.94, .60, .82, .26, .600, .140, 1.16), onyx=(2.02, .58, .94, .24, .640, .128, 1.10))
BODIES = ('volt', *BIBLE)
# muscles and dampers of the machine: spring rate, how much its armour rings, how deep it sinks, how late it settles
MASS = dict(volt=1.0, ronin=.92, halo=.72, titan=1.45, viper=.76, echo=.74, frost=1.10, anubis=.90, brass=1.32, onyx=1.14)
TINT = dict(volt=(1, 1, 1), ronin=(.95, .35, .30), halo=(1, 1, 1.05), titan=(.62, .70, .42), viper=(.35, .85, .62), echo=(.98, .42, .72),
            frost=(.55, .78, 1.0), anubis=(.62, .55, .38), brass=(1, .62, .32), onyx=(.50, .30, .32))


def stretch(name, work):
    here = os.path.dirname(os.path.abspath(__file__)); d = json.load(open(here + '/rigs/volt.json')); N, par = d['names'], d['parent']; I = {n: i for i, n in enumerate(N)}
    h, sh, leg, head, arm, hw, bulk = BIBLE[name]; V = VOLT
    ks, ka, kh, kw = sh / V['shoulders'], arm / V['arm'], head / V['head'], hw / V['hips']; kt = (h - leg - head) / (V['height'] - V['leg'] - V['head'])
    R = np.array(d['rest']); r, p = R[:, :3, :3], R[:, :3, 3]; hipj, ank = p[I['thigh_L'], 2], p[I['foot_L'], 2]; kl = (hipj * leg / V['leg'] - ank) / (hipj - ank)
    # thinner frames are narrower in the chest too, but shoulders never sink into it
    ks = 1 + (ks - 1) * .85; S3 = np.ones((len(N), 3)); q = np.zeros_like(p)
    for i, n in enumerate(N):                                  # per bone: scale of its geometry and of its children's offsets, in its own axes (x across, y along, z depth)
        b = n[:-2] if n[-2:] in ('_L', '_R') else n
        if b.startswith(('spine', 'hips', 'neck')): S3[i] = (ks if b == 'spine_03' else (kw if b == 'hips' else (ks + kw) / 2), kt, 1 + (bulk - 1) * .7)
        elif b in ('head', 'jaw'): S3[i] = (kh,) * 3
        elif b == 'clavicle': S3[i] = (1, ks, 1)
        elif b.startswith(('upperarm', 'forearm')): S3[i] = (bulk, ka, bulk)
        elif b.startswith(('thigh', 'shin')): S3[i] = (bulk, kl, bulk)
        elif b.startswith(('pauldron', 'kneecap')): S3[i] = (bulk,) * 3
        elif b.startswith(('foot', 'toe')): S3[i] = (1 + (bulk - 1) * .6, 1, 1)
        else: S3[i] = (1 + (bulk - 1) * .5,) * 3
        k = par[i]
        if k < 0: continue
        o = r[k].T @ (p[i] - p[k]) * S3[k]; q[i] = q[k] + r[k] @ o
        if n == 'hips': q[i] = p[i] * (1, 1, leg / V['leg'])
        if n.startswith('act_') and k == I['spine_03']: pass
    dz = q[I['foot_L'], 2] - ank; q[1:, 2] -= dz                                            # soles on the floor
    out = dict(d); M = R.copy(); M[:, :3, 3] = q; out['rest'] = M.tolist(); t = np.array(d['tail'])
    mv = lambda i, x: q[i] + ((x - p[i]) @ r[i] * S3[i]) @ r[i].T
    out['tail'] = [mv(i, t[i]).tolist() for i in range(len(N))]; out['length'] = [float(np.linalg.norm(np.array(a) - b)) for a, b in zip(out['tail'], q)]
    out['props'] = {**d['props'], 'head': d['props']['head'] * kh}; out['body'] = name; out['source'] = 'volt.json stretched by bodies.py'
    json.dump(out, open(here + f'/rigs/{name}.json', 'w'))
    with np.load(here + '/rigs/volt_hull.npz') as H:
        np.savez(here + f'/rigs/{name}_hull.npz', **{b: np.maximum(mv(I[b], H[b]), (-9, -9, 0)) for b in H.files})
    global DEFORM
    def DEFORM(P, B, W):                                       # any skinned points of the source robot, two bones each
        o = np.zeros_like(P)
        for k in range(2):
            A = np.einsum('nji,nj->ni', r[B[:, k]], P - p[B[:, k]]) * S3[B[:, k]]; o += (np.einsum('nij,nj->ni', r[B[:, k]], A) + q[B[:, k]]) * W[:, k:k + 1]
        return o
    src = work + '/mesh_volt.npz'
    if os.path.exists(src):
        with np.load(src) as m:
            out_ = DEFORM(m['P'].reshape(-1, 3).astype(float), m['B'].reshape(-1, 2), m['W'].reshape(-1, 2))
            C = m['C'] @ np.array([.2126, .7152, .0722]); yellow = (m['C'][..., 0] > 2.2 * m['C'][..., 2]) if m['C'].ndim == 2 else None
            col = m['C'].copy()
            if yellow is not None: col[yellow] = (C[yellow][:, None] * 1.35) * np.array(TINT[name]) ** 1.6
            np.savez(work + f'/mesh_{name}.npz', P=out_.reshape(m['P'].shape).astype('f4'), N=m['N'], B=m['B'], W=m['W'], C=col.astype('f4'), own=m['own'])
    print(name, 'top', round(float(np.array(out['tail'])[I['head'], 2]), 3), 'shoulders', round(2 * q[I['upperarm_L'], 1], 3), 'hip joint', round(q[I['thigh_L'], 2], 3))


if __name__ == '__main__':
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import solver
    for n in sys.argv[1:] or BIBLE:
        stretch(n, solver.WORK)
