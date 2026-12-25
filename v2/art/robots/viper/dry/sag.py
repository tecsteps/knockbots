"""Clips as seen -> clips for the engine: the tail is keyed against its own sag.

    python dry/sag.py export/viper_clips.glb export/viper_clips_engine.glb

The contract makes x_tail_* spring bones. engine/src/physics/secondary.cpp pulls each link's tip down by g / w^2 = 22 mm
(w = 2 pi 2.6, g = 6) in the frame of the link before it: about 60 degrees over eight links. The keys are turned up by that much,
so that the tail rests as drawn. It does not cure the whipping in quick moves: the eight springs in a row amplify each other.
Keying against the full spring equation was tried and measured (dry/tailsim.py): no better in motion, so it is not here.
"""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from mathutils import Vector
import dry as D
import moves as M

W0, GRAVITY = 2 * math.pi * 2.6, 6.0                             # secondary.cpp, x_tail
MOST = math.radians(37)                                                           # inside the joint's stop of .7 rad
TAIL = [f'x_tail_{i:02d}' for i in range(1, 9)]


def frames(arm):
    W, P = {}, arm.pose.bones
    for n, b in P.items():
        W[n] = (W[b.parent.name] @ b.off if b.parent else b.off) @ b.matrix_basis
    return [W[n].copy() for n in TAIL], (W[P[TAIL[0]].parent.name]).copy()


def add(C, name):
    c = C.get(name)
    if name.endswith('_add') or TAIL[0] not in c:
        return c
    c = {k: list(v) if k != '@hips' else v for k, v in c.items()}
    m, P = len(c['@hips']), C.arm.pose.bones
    F, B = [], []
    for f in range(m):
        C.pose(c, f)
        t, base = frames(C.arm)
        F.append(t), B.append(base)
    for i, n in enumerate(TAIL):
        head = np.array([t[i].translation for t in F])
        d = np.array([(t[i].to_3x3() @ Vector((0, 1, 0))).normalized() for t in F])
        L = np.linalg.norm(np.array([t[i + 1].translation for t in F]) - head, axis=1)[:, None] if i < 7 else np.full((m, 1), max(.05, (F[0][7].translation - F[0][6].translation).length))
        w = Vector((0, 0, GRAVITY / W0 ** 2))
        for f in range(m):
            a = Vector(d[f])
            s = w.dot(a)
            k = -s + math.sqrt(max(0, s * s + L[f, 0] ** 2 - w.length_squared))     # |k a + u| = L
            g = (a * max(k, .02) + w).normalized()
            q = a.rotation_difference(g)
            if q.angle > MOST:
                q = type(q)(q.axis, MOST)
            G = q.to_matrix() @ F[f][i].to_3x3()
            up = B[f] if i == 0 else F[f][i - 1]
            c[n][f] = ((up @ P[n].off).to_3x3().inverted() @ G).to_quaternion()
    return c


if __name__ == '__main__':
    M.add = add
    M.write(M.Clips(sys.argv[1], D.Arm(D.skeleton())), sys.argv[2])
