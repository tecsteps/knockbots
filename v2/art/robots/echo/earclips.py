"""Adds ECHO's own moving parts to her solved clips: ears, eyelids, heel springs, latch levers.

    KB_ANIM_WORK=W KB_BODY=echo python3 earclips.py ANIM_DIR echo.glb echo.json CLIPS.glb OUT.glb

ANIM_DIR is a copy of art/anim whose rigs/echo.json was dumped from this echo.glb (see README).
Ears   three numbers a side: turn of the foot (0 as built, 45 = dish to the front), back at the fork, back at the hinge.
       Every clip has a wish (MOOD); on top comes half of the lag of a sprung rod, the engine adds the rest. Then a search
       finds the path nearest to it on which no blade goes into the floor, an arm, a leg, the back or the other ear.
Lids   0 open, 40 closed. Heel spring: pressed on the floor, swings back up to 20 degrees when the heel is up. Latch: open while the boot is up."""
import json
import math
import os
import struct
import sys
import numpy as np

ANIM, MODEL, SIDE, SRC, OUT = [os.path.abspath(a) for a in sys.argv[1:6]]
os.chdir(ANIM)
sys.path[:0] = [ANIM, ANIM + '/tools']
os.environ['KB_ANIM_DIR'] = ANIM
import own                                                                          # noqa: F401,E402  her stance and clips
import clips                                                                        # noqa: E402
import pack                                                                         # noqa: E402
import solver as S                                                                  # noqa: E402
import through                                                                      # noqa: E402

C = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0.]])                                   # glTF to stage axes
BONES = {b['name']: b for b in json.load(open(SIDE))['bones']}
P = lambda n, k='head': C @ np.array(BONES[n][k])
R = S.RIG


def rot(axis, a):
    x, y, z = np.asarray(axis, float) / np.linalg.norm(axis)
    K_ = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    a = np.asarray(a, float)[..., None, None]
    return np.eye(3) + np.sin(a) * K_ + (1 - np.cos(a)) * (K_ @ K_)


# ------------------------------------------------------------------ what she feels
def ramp(f, *keys):
    k = sorted(keys)
    return S.curve([(q[0], tuple(np.atleast_1d(np.array(q[1:], float))), '') for q in k], np.asarray(f, float))


EASY, PERK, FLAT, SAD = (10, 6, 10), (34, -8, -4), (45, 74, 14), (20, 46, 52)          # turn, fork, hinge
DROOP = (0, 16, 44)


def mood(n, c, m):
    """(frames, 2, 3) for left and right; lids (frames, 2)."""
    f = np.arange(m + 1.); one = lambda *k: ramp(f, *k)
    pair = lambda l, r=None: np.stack([l, l if r is None else r], 1)
    still = lambda v: np.repeat(np.array(v, float)[None], m + 1, 0)
    L, Rr = still((8, 6, 8)), still((8, 10, 22)); lid = np.zeros((m + 1, 2)); act = c.contacts[0]['frame'] if c.contacts else (c.info.get('marks') or [None])[0]
    blink = lambda *at: np.stack([sum(40 * np.exp(-((f - a) / 2.0) ** 4) for a in at)] * 2, 1)
    if n == 'idle':
        back = [(128, 8, 26, 30), (138, 8, 6, 8), (188, 8, 6, 8), (198, 8, 26, 30), (206, 6, 30, 34), (214, 6, 48, 52), (222, 20, 54, 62)]      # step by step: the silence
        L = one((0, 8, 6, 8), (56, 8, 6, 8), (70, 34, -6, -4), (88, 36, -4, 0), (95, 10, 12, 20), (104, 10, 12, 20), (109, 40, -12, -8), (118, 40, -12, -8), *back, (240, 20, 54, 62), (244, 42, -14, -12), (258, 40, -12, -8), (272, 8, 14, 20), (288, 8, 6, 8))
        Rr = one((0, 8, 10, 22), (60, 8, 10, 22), (74, 0, 22, 44), (90, 0, 20, 40), (96, 38, -6, 0), (104, 38, -6, 0), (110, 40, -12, -8), (118, 40, -12, -8), *[(f, a, u + 4, v + 8) for f, a, u, v in back[:-2]], (212, 14, 34, 44), (218, 45, -8, -4), (226, 30, -8, 0), (232, 45, -10, -4), (240, 45, -8, -4), (244, 42, -14, -12), (258, 40, -12, -8), (272, 8, 18, 30), (288, 8, 10, 22)); lid = blink(33, 92, 108, 170, 247) + one((0, 0), (200, 0), (212, 15), (240, 15), (243, 0), (m, 0))
    elif n in ('walk_f', 'walk_b'):
        q = 4 * math.pi * f / m; a = 14 if n == 'walk_f' else -4
        L = np.stack([f * 0 + 10, a + 9 * np.sin(q - 1.0), 14 + 14 * np.sin(q - 1.9)], 1); Rr = np.stack([f * 0 + 6, a + 5 + 9 * np.sin(q - 1.2), 20 + 15 * np.sin(q - 2.1)], 1)
    elif n.startswith(('block', 'guard')):
        L = Rr = still(FLAT); lid += 14
        if n == 'block_in': L = Rr = one((0, 8, 8, 12), (m, *FLAT))
    elif n in ('duck', 'duck_in', 'low_L', 'low_R', 'sweep'):
        L = Rr = still((30, 48, 22))
        if n in ('duck_in', 'sweep'): L = Rr = one((0, 8, 8, 14), (m * .4, 30, 48, 22), *([(m * .7, 30, 48, 22), (m, 8, 8, 14)] if n == 'sweep' else [(m, 30, 48, 22)]))
    elif n.startswith(('jump', 'dive', 'airjab')):
        L = Rr = still((16, 40, 26) if n in ('jump_rise', 'jump_start') else (16, 10, 6) if n == 'jump_apex' else (16, -14, -18) if n == 'jump_fall' else (30, 58, 18))
    elif n.startswith('land'):
        L = Rr = one((0, 16, -14, -18), (3, 14, 26, 34), (m, 8, 8, 14))
    elif n.startswith('ko'):
        a = min(26, m * .5); L = one((0, 8, 6, 8), (a, 20, 10, 24), (m - 8, 20, 16, 34), (m, 20, 16, 34)); Rr = one((0, 8, 10, 22), (a, 0, 30, 40), (m, 0, 30, 40))
        lid = np.stack([one((0, 40), (3, 40), (8, 6), (m * .6, 12), (m - 6, 26), (m, 28))[:, 0]] * 2, 1)
    elif n in ('hit_high', 'hit_mid', 'hit_heavy', 'hit_low'):      # whipped off, wide awake again at once
        L, Rr = one((0, 8, 6, 8), (m * .12, 20, 52, 40), (m * .34, 16, -22, -24), (m * .55, 30, 30, 34), (m * .8, 34, -6, -4), (m, 8, 6, 8)), one((0, 8, 10, 22), (m * .16, 10, 58, 48), (m * .40, 12, -18, -26), (m * .62, 30, 34, 42), (m * .86, 34, -4, 0), (m, 8, 10, 22)); lid = np.stack([one((0, 40), (3, 40), (6, 0), (m, 0))[:, 0]] * 2, 1)
    elif n.startswith(('hit', 'thrown', 'tripped', 'guard_break')):
        L, Rr = one((0, 8, 6, 8), (m * .3, 16, 30, 40), (m * .75, 10, 20, 30), (m, 8, 6, 8)), one((0, 8, 10, 22), (m * .35, 6, 34, 46), (m * .8, 8, 20, 34), (m, 8, 10, 22)); lid = np.stack([one((0, 40), (3, 40), (7, 4), (m * .6, 8), (m, 0))[:, 0]] * 2, 1)
    elif n == 'win_a':
        L = Rr = one((0, 8, 8, 14), (20, 30, 34, 26), (33, 34, -8, -4), (46, 24, 24, 30), (57, 34, -8, -4), (70, 24, 26, 30), (84, 20, 14, 18), (100, 26, 10, 14), (112, 42, -10, -8), (150, 42, -8, -6)); lid = blink(98)
    elif n == 'win_a_hold':
        L = one((0, 42, -8, -6), (m, 42, -8, -6)); Rr = one((0, 42, -8, -6), (46, 42, -8, -6), (54, 30, 4, 26), (84, 30, 4, 26), (96, 42, -8, -6), (m, 42, -8, -6)); lid = blink(44)
    elif n in ('win_b', 'win_b_hold'):
        q = 2 * math.pi * (f - (72 if n == 'win_b' else 0)) / 24; k = (np.clip((f - 64) / 8, 0, 1) if n == 'win_b' else np.ones(m + 1))
        L = np.stack([8 + 20 * k, 8 + k * (6 + 9 * np.sin(q)), 14 + k * 14 * np.sin(q - .9)], 1); Rr = np.stack([8 + 20 * k, 8 + k * (6 - 9 * np.sin(q)), 14 - k * 14 * np.sin(q - .9)], 1); lid[:, 0] = 40 * (np.exp(-((f - 124) / 5.) ** 4) if n == 'win_b' else np.exp(-((f - 68) / 5.) ** 4))
    elif n == 'intro':
        L, Rr = one((0, 30, 62, 20), (20, 30, 40, 26), (27, 14, -14, -20), (33, 10, 30, 40), (41, 40, -10, -6), (48, 14, 20, 26), (60, 8, 0, 0), (70, 8, 6, 8)), one((0, 30, 62, 20), (20, 30, 40, 26), (27, 14, -14, -20), (34, 10, 34, 46), (41, 40, -10, -6), (48, 14, 22, 30), (60, 8, 4, 12), (70, 8, 10, 22)); lid = blink(37, 40)
    elif n == 'select':
        L = one((0, 8, 6, 8), (24, 36, -8, -6), (42, 36, -8, -6), (54, 8, 14, 20), (80, 40, -6, -4), (96, 14, 6, 8), (124, 0, 26, 44), (140, 0, 26, 44), (149, 40, -12, -8), (160, 8, 20, 26), (180, 8, 6, 8)); Rr = one((0, 8, 10, 22), (50, 36, -8, -6), (70, 36, -8, -6), (80, 8, 16, 34), (110, 8, 10, 22), (122, 40, -8, -6), (142, 40, -10, -8), (160, 8, 22, 34), (180, 8, 10, 22)); lid = blink(48, 118, 146)
    elif act and not n.startswith('throw_lift'):
        a = float(act); L, Rr = one((0, 8, 6, 8), (a * .55, 24, -2, 2), (a, 36, 44, 24), (min(a + 6, m - 2), 32, 40, 20), (m, 8, 6, 8)), one((0, 8, 10, 22), (a * .55, 24, 0, 8), (a, 36, 48, 28), (min(a + 6, m - 2), 32, 42, 26), (m, 8, 10, 22)); lid = np.stack([one((0, 0), (a * .5, 21), (a, 27), (min(a + 6, m - 2), 18), (min(a + 11, m - 1), 0), (m, 0))[:, 0]] * 2, 1)          # narrowed with effort, wide open when it is done
        if n == 'sig_rebound':
            L, Rr = one((0, 8, 6, 8), (6, 24, 20, 12), (12, 34, 40, 22), (20, 30, 50, 24), (28, 20, 20, 24), (31, 42, -14, -10), (36, 42, -12, -8), (m, 8, 6, 8)), one((0, 8, 10, 22), (6, 24, 22, 14), (12, 34, 44, 26), (20, 30, 52, 26), (28, 20, 24, 28), (31.5, 42, -14, -10), (36.4, 42, -12, -8), (m, 8, 10, 22))
            lid = np.stack([one((0, 0), (6, 24), (12, 28), (20, 22), (27, 26), (30.5, 0), (m, 0))[:, 0]] * 2, 1)
    if n in ('ko', 'ko_floor', 'ko_floor_over', 'ko_trip', 'ko_air') and m < 30: pass
    return pair(L, Rr), np.clip(lid, 0, 40)


# --------------------------------------------------------------------- geometry
class Ear:
    def __init__(self, s):
        q = 1 if s == 'L' else -1; e1, e2, e3 = (f'x_ear_{i:02d}_{s}' for i in (1, 2, 3)); self.s, self.q = s, q
        self.p1, self.p2, self.p3, self.tip = P(e1), P(e2), P(e3), P(e3, 'tail'); self.d = S.unit(self.tip - self.p1); n = np.array([.62, .78 * q, 0]); self.n = S.unit(n - self.d * (n @ self.d)); self.y = np.cross(self.d, self.n) * q
        w = lambda a, b, ws: np.concatenate([a + (b - a) * t + self.y * o * v + self.n * k for t, v in ws for o in (-1, 0, 1) for k in (-.012, .008)])
        w = lambda a, b, ws: np.array([a + (b - a) * t + self.y * o * v + self.n * k for t, v in ws for o in (-1, 0, 1) for k in (-.014, .008)])
        self.lo, self.up = w(self.p2, self.p3, ((.3, .039), (.65, .050), (.95, .056))), w(self.p3, self.tip, ((.05, .056), (.3, .055), (.55, .046), (.8, .028), (1., .008)))

    def mats(self, v):
        """v (..., 3) degrees -> rotations of the three bones about their heads, head space."""
        v = np.radians(np.asarray(v, float)); A = rot(self.d, -self.q * v[..., 0]); ax = np.cross(self.d, self.n)
        return A, A @ rot(ax, -v[..., 1]), A @ rot(ax, -v[..., 1]) @ rot(ax, -v[..., 2])

    def points(self, v):
        A, B, D = self.mats(v); t = lambda M, x, p: np.einsum('...ij,kj->...ki', M, x - p)
        lo = t(B, self.lo, self.p2) + self.p2; h = np.einsum('...ij,j->...i', B, self.p3 - self.p2) + self.p2
        return np.concatenate([lo, t(D, self.up, self.p3) + h[..., None, :]], -2)


EARS = dict(L=Ear('L'), R=Ear('R'))
BODY = [('pauldron_', 'forearm_', .062, 0), ('forearm_', 'hand_', .060, 0), ('hand_', 'middle_02_', .055, 0), ('thigh_', 'shin_', .100, 0), ('shin_', 'foot_', .095, 0), ('foot_', 'toe_', .085, 0)]
OFF = [(b * 1., ) for b in np.arange(-130, 91, 10)]
TURNS = (0., 22., 45.)
STATE = np.array([(t, a) for t in TURNS for a in np.arange(-130., 91., 10.)])
MOVE = (np.abs(STATE[:, None, 1] - STATE[None, :, 1]) / 16) ** 2 + (np.abs(STATE[:, None, 0] - STATE[None, :, 0]) / 30) ** 2 + 400 * (np.abs(STATE[:, None, 1] - STATE[None, :, 1]) > 31)


def path(cost, loop):
    m, k = cost.shape; best = None
    for start in ([None] if not loop else np.argsort(cost[0])[:3]):
        a = cost[0].copy() if start is None else np.where(np.arange(k) == start, cost[0], 1e9); B = np.zeros((m, k), int)
        for f in range(1, m):
            q = a[:, None] + MOVE; B[f] = q.argmin(0); a = q.min(0) + cost[f]
        e = int(a.argmin()) if start is None else int(start); v = a[e]; i = [e]
        for f in range(m - 1, 0, -1):
            i.append(B[f][i[-1]])
        if best is None or v < best[0]:
            best = v, np.array(i[::-1])
    return best[1]


def smooth(x, loop, sig=1.2):
    r = 5; g = np.exp(-.5 * (np.arange(-r, r + 1) / sig) ** 2); g /= g.sum(); p = np.pad(x[:-1] if loop else x, r, mode='wrap' if loop else 'edge'); y = np.convolve(p, g, 'valid')
    return np.append(y, y[0]) if loop else y


def capsule(a, b, p):
    d = b - a; t = np.clip(((p - a[:, None]) @ d[..., None])[..., 0] / np.maximum((d * d).sum(-1), 1e-9)[:, None], 0, 1)
    return np.linalg.norm(p - a[:, None] - t[..., None] * d[:, None], axis=-1)


HEELS = {s: np.array([[-.1265, y, .0065] for y in (.095, .173)]) * (1, 1 if s == 'L' else -1, 1) for s in 'LR'}
report, swings = {}, {}
SOLID, PICK = through.solids(MODEL)


def under(root):
    """Indices of a bone and everything that hangs on it."""
    i, out = R.i[root], []
    for b in range(len(R.names)):
        p = b
        while p >= 0 and p != i:
            p = R.parent[p]
        if p == i:
            out.append(b)
    return out


def clearance(n, c, G, X):
    """The shared clips are drawn for Volt's narrow thighs. Here arms swing out from the shoulder, and legs that are in the air from
    the hip, by the smallest angle that keeps them out of her own body. Attacking arms near their contact and boots on the floor stay."""
    m = len(G) - 1; loop = bool(c.loop); deg = np.arange(0, 49, 4.); out = {}
    hot = np.ones((2, m + 1))
    for k in c.contacts:
        e = str(k.get('effector', '')); f = np.arange(m + 1); w = np.clip((np.abs(f - k['frame']) - 2) / 4, 0, 1)
        for i, q in enumerate('LR'):
            if e.startswith('fist') and e.endswith(q) or n.startswith('throw'):
                hot[i] = np.minimum(hot[i], w)
    jobs = [(f'upperarm_{q}', 'spine_03', through.ARM(q), ['thigh_L', 'thigh_R', 'chest', 'pelvis'], hot['LR'.index(q)]) for q in 'LR']
    jobs += [(f'thigh_{q}', 'hips', [f'foot_{q}', f'shin_{q}'], [f'shin_{o}', f'thigh_{o}'], None) for q, o in ('LR', 'RL')]
    for root, frame, limb, solid, w in jobs:
        if root in ('win',) or n in ('win_a', 'win_a_hold') and root.startswith('upperarm'):
            continue
        q = 1 if root[-1] == 'L' else -1; i = R.i[root]; A = G @ S.T(R.R); t = X - S.mv(A, R.h); x0 = X[:, i]; side = q
        if w is None:
            z = np.min([X[:, R.i[f'{b}_{root[-1]}'], 2] - S.SOLE for b in ('foot', 'toe')], 0); w = np.clip((z - .06) / .08, 0, 1)
            for k in c.contacts:
                if str(k.get('effector', '')).startswith(('sole', 'instep')) and str(k['effector']).endswith(root[-1]):
                    w = np.minimum(w, np.clip((np.abs(np.arange(m + 1) - k['frame']) - 2) / 4, 0, 1))
            if n.startswith(('walk', 'idle', 'no_legs', 'one_leg', 'intro', 'win_a', 'select')):
                continue
        if not w.any():
            continue
        best = None
        for way, q in [((1., 0, 0), side)] + ([((0, 1., 0), 1), ((0, 1., 0), -1)] if root[0] == 't' else []):           # out to the side; a leg that lies across the other may also go forward or back
          ax = A[:, R.i[frame]] @ np.array(way); D = np.zeros((m + 1, len(deg)))
          for j, a in enumerate(deg):
            for f in range(m + 1):
                if w[f] == 0 or (j and D[f, j - 1] <= .004):
                    continue
                Q = rot(ax[f], math.radians(a) * q)
                for b in limb:
                    if b not in PICK or b not in R.i:
                        continue
                    p = (PICK[b] @ A[f, R.i[b]].T + t[f, R.i[b]] - x0[f]) @ Q.T + x0[f]
                    for k in solid:
                        o = SOLID[k]; h = R.i[o.bone]; D[f, j] = max(D[f, j], np.sort(o.depth((p - t[f, h]) @ A[f, h]))[-4])
          rest = float(np.minimum.reduce(D, 1).max()) if not (D <= .004).any(1).all() else 0.
          if best is None or rest < best[0] - .008:
              best = rest, ax, q, D
          if rest < .012:
              break
        rest, ax, q, D = best
        need = np.array([deg[int(np.argmax(D[f] <= .004))] if (D[f] <= .004).any() else deg[int(D[f].argmin())] for f in range(m + 1)]) * w
        if need.max() < 2:
            continue
        pad = np.pad(need[:-1] if loop else need, 4, mode='wrap' if loop else 'edge'); wide = np.array([pad[k:k + 5].max() for k in range(2, 2 + m + (0 if loop else 1))]); wide = np.append(wide, wide[0]) if loop else wide
        a = smooth(wide, loop, 1.6) * np.minimum(1, w * 1.2)
        if not loop:
            a = a * np.minimum(1, (np.arange(m + 1) + .5) / (1.5 if n.startswith('hit') else 3)) * (np.minimum(1, (m - np.arange(m + 1)) / 4) if not n.startswith('ko') else 1)
        a = np.radians(a) * q; Q = np.stack([rot(ax[f], a[f]) for f in range(m + 1)]); kids = under(root)
        G, X = G.copy(), X.copy(); own_ = np.einsum('fji,fj->fi', A[:, i], ax)
        for b in kids:
            G[:, b] = Q @ G[:, b]; X[:, b] = x0 + np.einsum('fij,fj->fi', Q, X[:, b] - x0)
        out[root] = (own_, a)                                                       # axis in the bone's rest axes, angle
    swings[n] = out
    return G, X


def dying(n, G, X):
    """She lies there and one boot goes on kicking, three times, weaker each time: hip lifts the leg, the knee folds and lets go."""
    m = len(G) - 1; f = np.arange(m + 1.); out = swings[n]; q = 'R' if 'thigh_R' not in out else 'L'; at = {'ko_air': (50, 61, 73), 'ko': (27, 35.5, 50), 'ko_trip': (27, 35.5, 50)}.get(n, (28, 38.5, 50))
    hip, knee = np.zeros(m + 1), np.zeros(m + 1)
    for a, k in zip(at, (1., .7, .5)):
        hip += k * np.interp(f, (a, a + 2.6, a + 5.6, a + 9.5), (0, 1, 1.06, 0)); knee += k * np.interp(f, (a + .5, a + 3, a + 5.0, a + 6), (0, 1, 0, 0))
    hip, knee = np.radians(27 * smooth(hip, False, .8)), np.radians(40 * smooth(knee, False, .6)); G, X = G.copy(), X.copy(); I = R.i
    for b, ang, sg in (('thigh_' + q, hip, 1), ('shin_' + q, knee, 1)):
        A = G @ S.T(R.R); i = I[b]; x0 = X[:, i].copy()
        if b[0] == 't':                                                              # about the level axis across the leg: straight up from the floor
            d = X[:, I['foot_' + q]] - x0; ax = np.cross(d, (0, 0, 1.)); ax /= np.linalg.norm(ax, axis=1, keepdims=True)
        else:
            ax = A[:, i] @ np.array([0, 1., 0])
        Q = np.stack([rot(ax[k], ang[k]) for k in range(m + 1)]); own_ = np.einsum('fji,fj->fi', A[:, i], ax)
        for k in under(b):
            G[:, k] = Q @ G[:, k]; X[:, k] = x0 + np.einsum('fij,fj->fi', Q, X[:, k] - x0)
        out[b] = (own_, ang)
    print(n, 'boot', q, 'height cm', np.round(X[::4, I['foot_' + q], 2] * 100).astype(int), flush=True)
    return G, X


def proud(H, ht, cap):
    """Which ear can stand up where she came to lie, and how: (side, wish, height of the tip) on the last frame."""
    best = (-1e9,)
    for q in 'LR':
        for tu in (0., 20., 40.):
            for a in np.arange(-125., 86., 7.):
                for b in (-14., 6.):
                    v = np.array([tu, a, b]); p = EARS[q].points(v) @ H[-1].T + ht[-1]; deep = max(float(np.clip(r_ + .012 - capsule(x[-1:], y[-1:], p[None]), 0, None).max()) for x, y, r_ in cap)
                    s = p[-6:, 2].mean() - 25 * deep - 20 * max(0, .02 - p[:, 2].min()) - .0006 * abs(a)
                    if s > best[0]:
                        best = s, q, v, float(p[-6:, 2].mean())
    return best[1:]


def solve(n):
    c, s = clips.solved(n); G, X = clearance(n, c, s['G'], s['X'])
    if n.startswith('ko'):
        G, X = dying(n, G, X)
    m = len(G) - 1; loop = bool(c.loop); I = R.i
    A = G @ S.T(R.R); t = X - S.mv(A, R.h); H, ht = A[:, I['head']], t[:, I['head']]
    air = c.info.get('air') or n.startswith(('jump', 'dive', 'airjab')) or n == 'hit_launch'; dz = 0.
    W, lid = mood(n, c, m); out = {}; left = {}
    head = X[:, I['head']] + np.einsum('fij,j->fi', H, np.array([0, 0, .40]))
    pad = np.concatenate([head[-7:-1] - (head[-1] - head[0]), head, head[1:7] + (head[-1] - head[0])]) if loop else np.pad(head, ((6, 6), (0, 0)), 'edge')
    g = np.exp(-.5 * (np.arange(-3, 4) / 1.3) ** 2); g /= g.sum(); sm_ = np.stack([np.convolve(np.pad(pad[:, k], 3, 'edge'), g, 'valid') for k in range(3)], -1); acc = np.gradient(np.gradient(sm_, axis=0), axis=0)[6:6 + m + 1]
    if n.startswith('ko'):                                                         # out cold, but one ear comes up again and stays up
        cap = [(X[:, I[a + z]], X[:, I[b + z]], r_) for a, b, r_, _ in BODY for z in 'LR'] + [(X[:, I['spine_01']], X[:, I['neck']], .125)] + [(X[:, I['pauldron_' + z]], X[:, I['pauldron_' + z]] + 1e-3, .10) for z in 'LR']
        q, v, z = proud(H, ht, cap); k = np.interp(np.arange(m + 1), (m - 13, m - 10, m - 8.5, m - 5), (0, .55, .45, 1))[:, None]; j = 'LR'.index(q); W[:, j] = W[:, j] * (1 - k) + v * k; print(n, 'ear', q, 'stands', np.round(v), 'tip cm', round(z * 100), flush=True)
    for q in 'LR':
        E = EARS[q]; w = W[:, 'LR'.index(q)].copy(); ax = np.einsum('fij,j->fi', H, E.n); push = (acc * ax).sum(1); th = om = 0.; lag = np.zeros((m + 1, 2)); th2 = om2 = 0.
        for rep in range(2 if loop else 1):                                        # a sprung rod: the tip stays behind
            for f in range(m + 1):
                for _ in range(4):
                    om += (-.055 * th - .24 * om + push[f] * 230) / 4; th += om / 4; om2 += (-.040 * th2 - .20 * om2 + .050 * om * 4 + push[f] * 260) / 4; th2 += om2 / 4
                lag[f] = 20 * np.tanh(th / 20), 26 * np.tanh(th2 / 26)
        end = np.ones(m + 1) if loop else np.minimum(1, np.minimum(np.arange(m + 1) / 3, (m - np.arange(m + 1)) / 6 if c.has['end'] else 1)); w[:, 1] += .5 * lag[:, 0] * end; w[:, 2] += .5 * lag[:, 1] * end
        cap = []
        for a, b, r_, _ in BODY:
            for z in 'LR':
                if a + z in I and b + z in I:
                    cap.append((X[:, I[a + z]], X[:, I[b + z]], r_))
        cap += [(X[:, I['spine_01']], X[:, I['neck']], .125), (X[:, I['pauldron_L']], X[:, I['pauldron_L']] + 1e-3, .10), (X[:, I['pauldron_R']], X[:, I['pauldron_R']] + 1e-3, .10)]
        cost, low = np.zeros((m + 1, len(STATE))), np.zeros((m + 1, len(STATE)))
        for k, (tu, da) in enumerate(STATE):
            v = np.stack([np.maximum(w[:, 0], tu), w[:, 1] + da, w[:, 2] * (1 - .8 * abs(da) / 130)], 1); p = E.points(v); p = np.einsum('fij,fkj->fki', H, p) + ht[:, None]
            cost[:, k] = (da / 40) ** 2 + (tu / 60) ** 2; low[:, k] = p[..., 2].min(1)
            for a, b, r_ in cap:
                cost[:, k] += 1500 * np.clip(r_ + .012 - capsule(a, b, p), 0, None).max(1)
        margin = np.full(m + 1, .026)
        for rep in range(6):                                                       # smoothing blurs fast tumbles: ask for more room there
            i = path(cost + (0 if air else 4000 * np.clip(margin[:, None] - low, 0, None)), loop)
            st = STATE[i]; da, tu = smooth(st[:, 1], loop, .8), smooth(st[:, 0], loop, .8)
            v = np.stack([np.maximum(w[:, 0], tu), w[:, 1] + da, w[:, 2] * (1 - .8 * np.abs(da) / 130)], 1)
            z = (np.einsum('fij,fkj->fki', H, E.points(v)) + ht[:, None])[..., 2].min(1); bad = np.where(z < .002)[0]
            if air or not len(bad):
                break
            for f in bad:
                margin[max(0, f - 2):f + 3] += .04
        p = np.einsum('fij,fkj->fki', H, E.points(v)) + ht[:, None]; hit = max((float(np.clip(r_ - capsule(a, b, p), 0, None).max()), int(np.clip(r_ - capsule(a, b, p), 0, None).max(1).argmax())) for a, b, r_ in cap)
        if os.environ.get('EARDBG') and p[..., 2].min() < -.004:
            low = p[..., 2].min(1); f = int(low.argmin()); print(n, q, 'f', f, 'low', np.round(low[max(0, f - 3):f + 4] * 1000), 'da', np.round(da[max(0, f - 3):f + 4]), 'best possible', round(float(max(np.einsum('ij,kj->ki', H[f], E.points(np.array([max(w[f, 0], tu_), w[f, 1] + d_, w[f, 2] * (1 - .8 * abs(d_) / 130)])))[:, 2].min() + ht[f, 2] for tu_, d_ in STATE)) * 1000))
        out['ear' + q] = v; left[q] = (round(float(p[..., 2].min()) * 1000), round(hit[0] * 1000), hit[1])
        # the heel spring is pressed while it stands on the floor and swings back from the boot as soon as the heel is up; the latch opens in the air
        fb = I['foot_' + q]; z = np.einsum('fj,kj->fk', A[:, fb, 2], HEELS[q]).min(1) + t[:, fb, 2]
        heel = 20 * np.clip((z - .008) / .06, 0, 1) if not air else np.full(m + 1, 20.); up = np.clip((X[:, I['toe_' + q], 2] - S.SOLE) / .03, 0, 1) if not air else np.ones(m + 1)
        out['heel' + q] = smooth(heel, loop, .8); out['latch' + q] = smooth(30 * up, loop, .9)
    out['lid'] = lid; report[n] = left
    return m, out


def quat(axis, a):
    a = np.asarray(a, float); axis = np.asarray(axis) / np.linalg.norm(axis); return np.concatenate([axis * np.sin(a / 2)[..., None], np.cos(a / 2)[..., None]], -1)


def accessor(J, blob, i):
    a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0)
    return np.frombuffer(blob, '<f4' if a['componentType'] == 5126 else '<i2', a['count'] * 4, o).reshape(-1, 4) * (1. if a['componentType'] == 5126 else 1 / 32767)


def main():
    J, blob = pack.read(SRC); K, _ = pack.read(MODEL); names = [x['name'] for x in K['nodes']]; par = {names[c]: x['name'] for x in K['nodes'] for c in x.get('children', [])}; node = {x['name']: x for x in K['nodes']}
    q2 = lambda q: S.q2m(np.array(q, float)[None][:, [3, 0, 1, 2]])[0]

    def world(n):
        o = q2(node[n].get('rotation', [0, 0, 0, 1])); return world(par[n]) @ o if n in par else o
    mine = [b for b in BONES if b.startswith('x_')]; base = {x['name']: i for i, x in enumerate(J['nodes'])}; bins = [blob]; size = [len(blob)]
    for b in sorted(mine, key=lambda b: (b[:-2][-2:], b)):
        i = len(J['nodes']); J['nodes'].append({k: v for k, v in node[b].items() if k in ('name', 'rotation', 'translation')}); base[b] = i
    for b in mine:
        J['nodes'][base[par[b]]].setdefault('children', []).append(base[b])

    def put(x):
        x = np.ascontiguousarray(x, '<f4'); J['bufferViews'].append(dict(buffer=0, byteOffset=size[0], byteLength=x.nbytes)); bins.append(x.tobytes()); size[0] += x.nbytes
        J['accessors'].append(dict(bufferView=len(J['bufferViews']) - 1, componentType=5126, count=len(x), type='VEC4')); return len(J['accessors']) - 1
    axis = lambda b, g: (C @ world(b)).T @ np.array(g, float)
    for an in J['animations']:
        n = an['name']
        if n.endswith('_add') or (os.environ.get('EARDBG') and not n.startswith(('ko', 'thr', 'trip'))):
            continue
        m, o = solve(n); t = next(s['input'] for s in an['samplers'] if J['accessors'][s['input']]['count'] == m + 1); full = {}
        for s, q in (('L', 1), ('R', -1)):
            E, v = EARS[s], np.radians(o['ear' + s]); ax = np.cross(E.d, E.n)
            full['x_ear_01_' + s] = (E.d, -q * v[:, 0]); full['x_ear_02_' + s] = (ax, -v[:, 1]); full['x_ear_03_' + s] = (ax, -v[:, 2])
            full['x_shutter_' + s] = ((0, 1, 0), np.radians(o['lid'][:, 'LR'.index(s)])); full['x_heel_' + s] = ((0, 1, 0), np.radians(o['heel' + s])); full['x_damper_' + s] = ((0, 1, 0), -np.radians(o['latch' + s]))
        for b, (ow, a) in swings[n].items():                                        # limbs swung clear of her own body: same turn on the clip's key
            ch = next(k for k in an['channels'] if k['target']['path'] == 'rotation' and J['nodes'][k['target']['node']]['name'] == b); q0 = pack.accessor(J, blob, an['samplers'][ch['sampler']]['output']) if hasattr(pack, 'accessor') else accessor(J, blob, an['samplers'][ch['sampler']]['output'])
            lo = ow @ (C @ world(b)); q = pack.mul(q0, np.concatenate([lo * np.sin(a / 2)[:, None], np.cos(a / 2)[:, None]], 1)); an['samplers'].append(dict(an['samplers'][ch['sampler']], output=put(q))); ch['sampler'] = len(an['samplers']) - 1
        for b, (g, a) in full.items():
            q = pack.mul(np.array(node[b].get('rotation', [0, 0, 0, 1]))[None], quat(axis(b, g), a))
            for f in range(1, len(q)):
                q[f] *= -1 if q[f] @ q[f - 1] < 0 else 1
            an['samplers'].append(dict(input=t, output=put(q), interpolation='LINEAR')); an['channels'].append(dict(sampler=len(an['samplers']) - 1, target=dict(node=base[b], path='rotation')))
        r = report[n]; sw = ' '.join(f'{b} {np.degrees(np.abs(v[1]).max()):.0f}' for b, v in swings[n].items()); print(f"{n:20} ears low mm {r['L'][0]:5} {r['R'][0]:5}  in body mm {r['L'][1]:3} f{r['L'][2]} {r['R'][1]:3} f{r['R'][2]}" + ('   <<' if min(r['L'][0], r['R'][0]) < -4 or max(r['L'][1], r['R'][1]) > 8 else '') + ('  swung ' + sw if sw else ''), flush=True)
    data = b''.join(bins); J.pop('skins', None); J['buffers'] = [dict(byteLength=len(data))]
    js = json.dumps(J, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    with open(OUT, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(data)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(data), b'BIN\0') + data)
    src = SRC[:-4] + '.json'
    if os.path.exists(src):
        open(OUT[:-4] + '.json', 'w').write(open(src).read())
    print(OUT, len(data) + len(js), 'bytes')


main()
