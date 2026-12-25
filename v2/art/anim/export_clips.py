"""Solves the clips of one robot and writes them as GLB, straight from the solver (numpy, no Blender).
   KB_BODY=volt python3 export_clips.py OUT.glb
The shared set (volt, export/fight_clips.glb) and every robot's own set hold ALL common clips:
own stance, own idle and win pose, own weight, own hands on the target. Each set adds the
robot's signature; the shared set also has all three throw styles."""
import json
import os
import struct
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..'), os.path.join(HERE, 'tools')]
import numpy as np
import clips
import sigs
import solver as S

sys.path.insert(0, os.path.join(HERE, '../kit'))
import moves

STYLE = {'_shoulder': ('ronin', 'viper', 'frost', 'onyx'), '_vault': ()}      # hoist for volt, titan, brass; halo, echo and anubis throw in a way of their own (throws.py)
C = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0.]])                # glTF to stage axes


def names(body):
    """A victim can be thrown in any style, so every set has all thrown_* clips; the thrower needs his own."""
    own = lambda n: sigs.OWNER.get(n) == body if n.startswith('sig_') else body == 'volt' if n in ('thrown_halo', 'thrown_echo', 'thrown_anubis') else n == 'throw_lift_' + body if n in ('throw_lift_halo', 'throw_lift_echo', 'throw_lift_anubis') else \
        body == 'volt' or not n.startswith('throw_lift') or \
        n.removeprefix('throw_lift') == next((k for k, v in STYLE.items() if body in v), None if body in ('halo', 'echo', 'anubis') else '')
    return [n for n in clips.CLIPS if own(n)]


def timing(n):
    t = (5, 4, 21) if n.startswith('jab_') else moves.clip_timing(n)
    return dict(kb_startup=t[0], kb_active=t[1], kb_duration=t[2]) if t else {}


def driven(n):
    return n.startswith(('act_', 'kneecap', 'mch_')) or '_twist_' in n or n == 'root'


def main(out):
    r = S.RIG; N = r.names; bins, acc, views, times, size = [], [], [], {}, [0]
    W = [np.linalg.inv(np.block([[C, np.zeros((3, 1))], [np.zeros((1, 3)), 1]])) @ np.block([[r.R[i], r.h[i][:, None]], [np.zeros((1, 3)), 1]]) for i in range(len(N))]       # glTF world rest

    def put(x, typ, mm=False):
        x = np.ascontiguousarray(x, '<f4'); views.append(dict(buffer=0, byteOffset=size[0], byteLength=x.nbytes)); bins.append(x.tobytes()); size[0] += x.nbytes
        acc.append(dict(bufferView=len(views) - 1, componentType=5126, count=len(x), type=typ, **(dict(min=[float(x.min())], max=[float(x.max())]) if mm else {}))); return len(acc) - 1

    xyzw = lambda M: S.m2q(M[None])[0][[1, 2, 3, 0]]
    nodes = []
    for i, n in enumerate(N):
        L = W[i] if r.parent[i] < 0 else np.linalg.inv(W[r.parent[i]]) @ W[i]; k = [c for c in range(len(N)) if r.parent[c] == i]
        nodes.append(dict(name=n, rotation=[float(v) for v in xyzw(L[:3, :3])], translation=[float(v) for v in L[:3, 3]], **(dict(children=k) if k else {})))
    own = json.load(open(os.path.join(S.HERE, 'rigs', S.BODY + '.json'))).get('own', []) if S.BODY == 'brass' else []          # his gauges, flywheel, lids and chimneys move with the clips
    for q in own:
        nodes[N.index(q['parent'])].setdefault('children', []).append(len(nodes)); nodes.append(dict(name=q['name'], rotation=q['rotation'], translation=q['translation']))
    base = len(nodes); nodes.append(dict(name='rig', children=[N.index('root')]))
    skin = dict(name='rig', joints=list(range(len(N))), inverseBindMatrices=put(np.stack([np.linalg.inv(w).T.ravel() for w in W]), 'MAT4'))
    rest = [S.q2m(np.array(q['rotation'])[None][:, [3, 0, 1, 2]])[0] for q in nodes[:len(N)]]; hp = np.linalg.inv(W[r.parent[N.index('hips')]]); an, frames = [], 0
    for n in sorted(names(S.BODY)):
        c, s = clips.solved(n); Q, H = s['Q'], s['hips']; m = len(Q); frames += m; ch, sm = [], []
        if m not in times:
            times[m] = put(np.arange(m) / 60, 'SCALAR', True)
        for i, b in enumerate(N):
            if driven(b):
                continue
            q = S.m2q(rest[i][None] @ S.q2m(Q[:, i]))
            for k in range(1, m):
                if (q[k] * q[k - 1]).sum() < 0:
                    q[k] *= -1
            sm.append(dict(input=times[m], output=put(q[:, [1, 2, 3, 0]], 'VEC4'), interpolation='LINEAR')); ch.append(dict(sampler=len(sm) - 1, target=dict(node=i, path='rotation')))
        if own:
            import brass; g = brass.gears(c, s)
            for i, q in enumerate(own):
                if q['name'] not in g:
                    continue
                M = S.q2m(np.array(q['rotation'])[None][:, [3, 0, 1, 2]]) @ np.repeat(np.eye(3)[None], m, 0)
                for k in (q['name'], q['name'] + '.x'):
                    if k in g:
                        M = M @ S.rot(np.repeat(np.array(g[k][0], float)[None], m, 0), g[k][1])
                x = S.m2q(M)
                for k in range(1, m):
                    if (x[k] * x[k - 1]).sum() < 0:
                        x[k] *= -1
                sm.append(dict(input=times[m], output=put(x[:, [1, 2, 3, 0]], 'VEC4'), interpolation='LINEAR')); ch.append(dict(sampler=len(sm) - 1, target=dict(node=len(N) + i, path='rotation')))
        p = np.concatenate([H @ C, np.ones((m, 1))], 1) @ hp.T; sm.append(dict(input=times[m], output=put(p[:, :3], 'VEC3'), interpolation='LINEAR')); ch.append(dict(sampler=len(sm) - 1, target=dict(node=N.index('hips'), path='translation')))
        t = timing(n); an.append(dict(name=n, channels=ch, samplers=sm, **(dict(extras=t) if t else {})))
    data = b''.join(bins); j = dict(asset=dict(version='2.0', generator='knockbots art/anim'), scene=0, scenes=[dict(name='Scene', nodes=[base])], nodes=nodes, skins=[skin], animations=an, accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(data))])
    js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4); os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(data)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(data), b'BIN\0') + data)
    print(S.BODY, len(an), 'clips', frames, 'frames', len(data) + len(js) + 28, 'bytes')


if __name__ == '__main__':
    main(sys.argv[1])
    import report
    report.main(sys.argv[1], os.path.dirname(os.path.abspath(sys.argv[1])))
