"""What the tail does in the engine: tailsim.py SEEN.glb ENGINE.glb [clips]. Needs dry/tailsim, built with
clang++ -std=c++20 -O2 -DGLM_ENABLE_EXPERIMENTAL -I ENGINE/src -isystem ENGINE/third_party dry/tailsim.cc ENGINE/src/physics/secondary.cpp (+ rig.cpp, clips.cpp ...) -o BIN; path in KB_TAILSIM."""
import math
import os
import subprocess
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from mathutils import Matrix
import dry as D
import moves as M
BIN = os.environ.get('KB_TAILSIM', 'tailsim')
TAIL = [f'x_tail_{i:02d}' for i in range(1, 9)]
Y = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))                # stage (Z up) -> engine (Y up)


def world(arm):
    W = {}
    for n, b in arm.pose.bones.items():
        W[n] = (W[b.parent.name] @ b.off if b.parent else b.off) @ b.matrix_basis
    return {n: Y @ w for n, w in W.items()}


def tail_of(W):
    return np.array([[*W[n].translation, *(W[n].to_3x3().col[1])] for n in TAIL])


def run(seen, eng, name, laps=1):
    """(drawn, simulated): frames x 8 x (head, direction)"""
    arm = eng.arm
    P = arm.pose.bones
    names = [n for n in P.keys() if not n.startswith('x_') or n in TAIL]
    for b in P:
        b.matrix_basis = Matrix.Identity(4)
    R, idx = world(arm), {n: i for i, n in enumerate(names)}
    c, e = seen.get(name), eng.get(name)
    m = len(e['@hips'])
    out = [f'{len(names)} {m * laps} {1 / 30}']
    for n in names:
        p = P[n].parent
        L = R[p.name].inverted() @ R[n] if p else R[n]
        q, t = L.to_quaternion(), L.translation
        out.append(f'{n} {idx[p.name] if p else -1} {t.x} {t.y} {t.z} {q.w} {q.x} {q.y} {q.z}')
    rows, drawn = [], []
    for f in range(m):
        eng.pose(e, f)
        W = world(arm)
        rows.append(' '.join(f'{W[n][r][k]:.6f}' for n in names for k in range(4) for r in range(4)))
        seen.pose(c, f)
        drawn.append(tail_of(world(arm)))
    r = subprocess.run([BIN], input='\n'.join(out + rows * laps), capture_output=True, text=True)
    sim = np.array([[float(x) for x in l.split()] for l in r.stdout.splitlines()]).reshape(m * laps, 8, 6)
    return np.array(drawn), sim[-m:]


if __name__ == '__main__':
    arm = D.Arm(D.skeleton())
    A, B = M.Clips(sys.argv[1], arm), M.Clips(sys.argv[2], arm)
    for n in sys.argv[3:] or [a for a in sorted(B.anim) if not a.endswith('_add')]:
        d, s = run(A, B, n, 3 if n in M.LOOPS else 1)
        el = lambda v: np.degrees(np.arcsin(np.clip(v[:, 4] / np.linalg.norm(v[:, 3:], axis=1), -1, 1))).round().astype(int).tolist()
        k = s[:, :, 3:] / np.linalg.norm(s[:, :, 3:], axis=2, keepdims=True)
        bend = np.degrees(np.arccos(np.clip((k[:, 1:] * k[:, :-1]).sum(2), -1, 1)))
        f = len(d) // 2
        w = d[:, :, 3:] / np.linalg.norm(d[:, :, 3:], axis=2, keepdims=True)
        off = np.degrees(np.arccos(np.clip((w * k).sum(2), -1, 1)))
        print(f'{n:20s} drawn {el(d[f])} engine {el(s[f])} | off the drawing mean {off.mean():.0f} worst {off.max():.0f}, sharpest bend {bend.max():.0f} at frame {bend.max(1).argmax()}, lowest head {1000 * s[:, :, 1].min():.0f} mm')
