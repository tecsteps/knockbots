"""How stretched a limb is and how far the trunk hangs, per frame, in degrees.
    python3 limbs.py onyx.glb poses.npz [clip:f,f,..] ...      without frames: the contact frame and two on each side"""
import json
import os
import sys
import numpy as np
C = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0.]])


def main():
    side = {b['name']: C @ np.array(b['head']) for b in json.load(open(os.path.splitext(sys.argv[1])[0] + '.json'))['bones']}
    D = np.load(sys.argv[2]); names = list(D['names'])
    for it in sys.argv[3:] or [k[2:] for k in D.files if k.startswith('c_') and D['k_' + k[2:]][0] > 0]:
        n, _, fr = it.partition(':'); M = D['c_' + n]; k = int(D['k_' + n][0]); fr = [int(x) for x in fr.split(',')] if fr else range(max(0, k - 2), min(len(M), k + 3))
        at = lambda b, f: M[f][names.index(b)][:3, :3] @ side[b] + M[f][names.index(b)][:3, 3]
        for f in fr:
            a = lambda x, y, z: float(np.degrees(np.arccos(np.clip((at(x, f) - at(y, f)) @ (at(z, f) - at(y, f)) / np.linalg.norm(at(x, f) - at(y, f)) / np.linalg.norm(at(z, f) - at(y, f)), -1, 1))))
            v = at('neck', f) - at('hips', f); h = at('head', f)
            print(f"{n:16}{f:4}{'*' if f == k else ' '} elbow L {a('upperarm_L', 'forearm_L', 'hand_L'):4.0f} R {a('upperarm_R', 'forearm_R', 'hand_R'):4.0f}   knee L {a('thigh_L', 'shin_L', 'foot_L'):4.0f} R {a('thigh_R', 'shin_R', 'foot_R'):4.0f}   lean {np.degrees(np.arctan2(v[0], v[2])):4.0f}   head x {h[0]:.2f} z {h[2]:.2f}  hand L {at('hand_L', f).round(2)} R {at('hand_R', f).round(2)}")


if __name__ == '__main__':
    main()
