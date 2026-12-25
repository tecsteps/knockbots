"""What the Sleeper does with his free arm. A gesture = where the tip of his index finger goes and how the hand lies there; the solver finds shoulder, elbow and wrist.
To swap a gesture, change its line in POSES: life.py builds the joints and the timetable from it.   python3 poses.py nose OUT.jpg   shows one."""
import math
import numpy as np
import sleeper as S

SH = np.array(S.SH1) + [.55, 0, .75]; EL, WR = np.array(S.EL1), np.array(S.WR1); TIP = WR + S.FING[0][3]
unit = lambda v: np.asarray(v, float) / np.linalg.norm(v)
def rot(axis, a): x, y, z = unit(axis); K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]]); return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K
def between(a, b): a, b = unit(a), unit(b); c = np.cross(a, b); s = np.linalg.norm(c); return np.eye(3) if s < 1e-6 else rot(c, math.atan2(s, a @ b))
def axis_angle(R):
    a = math.acos(np.clip((np.trace(R) - 1) / 2, -1, 1)); v = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
    if a < 1e-6: return np.array([0, 0, 1.0]), 0.0
    if np.linalg.norm(v) < 1e-4: w, V = np.linalg.eigh((R + R.T) / 2); return V[:, 2], a
    return unit(v), a


# target of the finger tip; direction from wrist to knuckles; where the fingers hook to; where the elbow points; curl of index, middle, ring, little finger (degrees, + = closed)
POSES = dict(
    nose=dict(tip=S.hd(.25, -.60, 2.38), hand=np.array([-.45, .85, -.2]) @ S.M, hook=np.array([-.8, .5, -.3]) @ S.M, pole=(.6, -.7, .4), curl=(-25, 75, 85, 92)),      # directions as seen from his head
    belly=dict(tip=(3.4, -3.3, S.Z + 3.0), hand=(-.55, -.62, -.10), hook=(-.35, .0, -.95), pole=(.8, .1, .6), curl=(0, 0, 0, 0)),
    shrug=dict(tip=(6.6, 1.0, S.Z + 5.2), hand=(.42, .62, .62), hook=(.65, .45, .35), pole=(.5, -.6, .6), curl=(-22, -18, -12, -8)),
    thumb=dict(tip=(4.0, 1.0, S.Z + 4.9), hand=(-.55, .10, .82), hook=(-.80, -.10, -.5), pole=(.7, -.6, .4), curl=(70, 76, 80, 84)),
    near=dict(tip=(-1.2, 1.4, S.Z + 4.4), hand=(-.55, .25, .80), hook=(-.80, 0, -.55), pole=(.7, -.5, .5), curl=(70, 76, 80, 84)))      # a thumb beside his chin, for a picture that shows little more than his head


def solve(p):
    """[(joint, pivot, axis, angle)] and the reach that is missing, in metres."""
    H0 = np.stack([(1, 0, 0), (0, 1, 0), (0, 0, 1)], 1).astype(float); h = unit(p['hand']); k = np.asarray(p['hook'], float); k = unit(k - h * (k @ h)); H = np.stack([h, -k, np.cross(h, -k)], 1)
    c = math.radians(p['curl'][0]); piv = WR + S.FING[0][0]; tip = piv + rot((0, 0, 1), -c) @ (TIP - piv); w = np.asarray(p['tip'], float) - H @ (tip - WR); a, b = np.linalg.norm(EL - SH), np.linalg.norm(WR - EL); d = w - SH; L = np.linalg.norm(d); miss = max(0, L - .995 * (a + b)); L = min(max(L, abs(a - b) + .05), .995 * (a + b)); u = unit(d)
    q = np.asarray(p['pole'], float); q = unit(q - u * (q @ u)); x = (a * a - b * b + L * L) / (2 * L); e = SH + u * x + q * math.sqrt(max(a * a - x * x, 0)); w = SH + u * L
    R1 = between(EL - SH, e - SH); R2 = between(WR - EL, R1.T @ (w - e)); R3 = (R1 @ R2).T @ H; out = [('arm1', SH, *axis_angle(R1)), ('arm2', EL, *axis_angle(R2)), ('palm', WR, *axis_angle(R3))]
    return out + [(f'f{i}', WR + S.FING[i][0], np.array([0, 0, 1.0]), -math.radians(p['curl'][i])) for i in range(4)], miss


def placed(p):      # matrix (3 x 4) of every moving piece in this gesture
    J, miss = solve(p); T = {}
    for n, piv, ax, a in J: R = rot(ax, a); t = piv - R @ piv; par = {'arm1': None, 'arm2': 'arm1', 'palm': 'arm2'}.get(n, 'palm'); A = np.eye(4); A[:3, :3], A[:3, 3] = R, t; T[n] = T[par] @ A if par else A
    return T, miss


if __name__ == '__main__':
    import sys
    from sculpt import look
    T, miss = placed(POSES[sys.argv[1]]); print(sys.argv[1], 'reach missing', round(miss, 2)); P = []
    for k, (V, F) in S.body(.16).items():
        n = k.replace('b_', ''); n = 'f' + n[4:] if n.startswith('fing') else n; A = T.get(n); V = V if A is None else (V @ A[:3, :3].T + A[:3, 3]).astype('f4'); P.append((V, F, (.15, .12, .075) if k.startswith('b_') else (.24, .22, .17)))
    for c, r, u, f in S.eyes(): a = np.linspace(0, 2 * math.pi, 25)[:-1]; P.append((np.concatenate([[c], c + S.ER * (np.cos(a)[:, None] * r + np.sin(a)[:, None] * u)]).astype('f4'), np.array([(0, 1 + i, 1 + (i + 1) % 24) for i in range(24)]), (.02, .10, .09)))
    look(P, sys.argv[2], W=800, H=450, at=(1.5, -.8, -44), fov=17)
