"""The Sleeper: thirty metres of robot on his side, head in his hand. World axes of the arena; body(h) gives {name: (vertices, quads)}.
One line from the crown of his head over neck, shoulder, hip and knee. Names that begin with b_ are old bronze (joints, bezels, bars), the rest is stone cut from blocks."""
import math
import numpy as np
from sculpt import *

Z = -44.0; HY = -7.0
ROLL = 25.0      # his head leans into the hand
HEAD = (-4.9, .15, Z + 1.3); M = turn(4, 6, ROLL).T      # rows: right, up, forward of his head
SH1, SH0 = (1.3, -.75, Z + .1), (-.6, -4.2, Z + .5)                        # upper and lower shoulder
EL0, WR0 = (-4.3, -5.95, Z + 2.4), (-6.95, -2.85, Z + 1.9)                 # the arm that carries his head
EL1, WR1 = (5.2, -2.0, Z + 2.6), (9.0, -2.35, Z + 2.2)                      # the free arm lies along his side
HIP1, KN1, AN1 = (10.4, -2.9, Z), (16.4, .45, Z + 1.0), (19.2, -5.0, Z + 1.2)
HIP0, KN0, AN0 = (10.4, -4.7, Z + .6), (17.2, -5.3, Z + 2.4), (23.4, -5.7, Z + 1.8)
EX, EY, EZ, ER = .93, .32, 1.86, .47      # his eyes, in his head
hd = lambda x, y, z: tuple(np.array(HEAD) + np.array([x, y, z]) @ M)       # place in his head -> world
unit = lambda a, b: np.subtract(b, a) / np.linalg.norm(np.subtract(b, a))
on = lambda a, b, t: tuple(np.array(a) + (np.array(b) - np.array(a)) * t)


def groove(d, line, w=.11, deep=.12): return d + deep * np.exp(-(line / w) ** 2)      # pressed in, so that it never tears


def weather(P, d, joint=1.8, k=0.0, wear=1.0, cut=.09):
    joint = joint * .62; cut = cut * .62      # a man could lift one of his stones
    """Blocks and their joints, corners broken off, sheets that came down, cracks: a thousand rainy seasons."""
    near = np.abs(d) < .8; o = d.copy(); p = P[near]; q = d[near]
    b, w = cells(p + .2 * np.stack([noise(p, .7, 1, k + a) for a in range(3)], 1), 1 / joint / 1.25); q = q + cut * np.exp(-(b / .07) ** 2) + (w - .5) * .05 * wear
    q = q + wear * (.045 * noise(p, .5, 2, k) + .02 * noise(p, 2.6, 2, k + 1)); hole = step(.34, .50, noise(p, .36, 2, k + 2)); q = q + hole * (.07 + .06 * np.abs(noise(p, 1.4, 2, k + 3))) * wear
    n = np.abs(noise(p, .26, 3, k + 4)); q = q + .10 * wear * np.exp(-(n / .035) ** 2) * step(-.1, .3, noise(p, .2, 1, k + 5)); o[near] = q; return o


def shell(P, a, b, ra, rb, k=0, bulge=.12, lip=.11):
    """A sleeve of stone round a limb: fuller in the middle, a thick lip at both ends, flat cut."""
    a, b = A(*a), A(*b); L = float(np.linalg.norm(b - a)); u = (b - a) / L; q = P - a; y = q @ u; t = np.clip(y / L, 0, 1); x = np.sqrt(np.maximum((q * q).sum(-1) - y * y, 0)); R = ra + (rb - ra) * t + bulge * np.sin(math.pi * t) + lip * (np.exp(-((y - .22) / .2) ** 2) + np.exp(-((y - L + .22) / .2) ** 2))
    s = x - R; e = np.abs(y - L / 2) - L / 2; d = smax(s, e, .12); d = groove(d, np.where(np.abs(y - .55) < np.abs(y - L + .55), y - .55, y - L + .55), .09, .10 * (e < -.1)); return d


def torso(P):
    F = frame((1, -.17, 0), (.17, 1, 0)); c = rbox(P, (2.2, -2.6, Z - .2), (2.75, 2.55, 2.0), .95, F); c = smin(c, rbox(P, (1.6, -2.45, Z + .75), (2.0, 2.05, 1.45), .75, F), .45)
    c = smin(c, rbox(P, (.0, -2.5, Z + .1), (1.0, 1.95, 1.7), .7, F), .4)      # collar
    q = (P - A(1.75, -2.6, Z)) @ F.T; f = np.maximum(np.abs(q[:, 0]) - 1.45, np.abs(q[:, 1]) - 1.45); c = np.where(q[:, 2] > 0, groove(c, f, .10, .16), c); r = np.sqrt(q[:, 0] ** 2 + q[:, 1] ** 2)
    c = np.where((q[:, 2] > 0) & (r < .95), c + .32 * step(.92, .78, r), c); a = np.arctan2(q[:, 1], q[:, 0]); c = np.where((q[:, 2] > 0) & (r > 1.0) & (r < 1.4), c + .07 * step(.6, .9, np.cos(a * 12)), c)      # round window in his breast, cut like a clock
    return weather(P, c, 2.1, 0, .9)


def hips(P):
    F = frame((1, -.05, 0), (.05, 1, 0)); c = rbox(P, (9.75, -3.85, Z - .1), (1.35, 2.25, 1.75), .7, F); c = smin(c, ell(P, HIP1, (1.65, 1.6, 1.65)), .4); q = P - A(9.75, -3.85, Z); c = np.where(q[:, 2] > 0, groove(c, np.abs(q[:, 0]) - .75, .1, .13), c); return weather(P, c, 1.8, 2, .8)


def limbs(P):
    d = shell(P, on(HIP1, KN1, .16), on(HIP1, KN1, .82), 1.62, 1.22); d = np.minimum(d, shell(P, on(KN1, AN1, .17), on(KN1, AN1, .84), 1.10, .86, bulge=.2))
    d = np.minimum(d, shell(P, on(HIP0, KN0, .16), on(HIP0, KN0, .84), 1.55, 1.22)); d = np.minimum(d, shell(P, on(KN0, AN0, .17), on(KN0, AN0, .86), 1.12, .86, bulge=.18))
    k1 = smin(rbox(P, tuple(np.array(KN1) + [.25, .62, 0]), (.95, .52, .95), .35, turn(0, 0, -18).T), rbox(P, tuple(np.array(KN1) + [.25, .30, 0]), (1.1, .3, .8), .25, turn(0, 0, -18).T), .15); d = np.minimum(d, k1)      # knee caps
    f1 = smin(rbox(P, (20.55, -5.65, Z + 1.5), (1.9, .52, .98), .35, frame((1, -.05, .10), (0, 1, 0))), rbox(P, (19.6, -5.2, Z + 1.35), (.95, .55, .85), .35), .4); f0 = smin(rbox(P, (24.6, -4.75, Z + 2.2), (.6, 1.6, 1.05), .35, turn(0, 0, -10).T), rbox(P, (24.1, -5.7, Z + 2.0), (.85, .85, .95), .35), .35)
    for x in (-.33, .33): f0 = groove(f0, (P[:, 2] - Z - 2.2 - x) + 99 * (P[:, 1] < -4.9), .08, .14); f1 = groove(f1, (P[:, 2] - Z - 1.6 - x) + 99 * (P[:, 0] < 21), .08, .14)
    d = np.minimum(d, np.minimum(f0, f1)); d = np.minimum(d, shell(P, on(SH0, EL0, .20), on(SH0, EL0, .80), 1.22, 1.05)); d = np.minimum(d, shell(P, on(EL0, WR0, .20), on(EL0, WR0, .90), 1.06, .74, bulge=.16)); return weather(P, d, 1.9, 3, .75)


def hand0(P):      # palm at his jaw, four fingers up the cheek, the thumb under the chin
    w = np.array(WR0) + [.10, .62, .1]; h = rbox(P, tuple(w), (.55, .78, .95), .26, turn(0, 10, -20).T)
    for i in range(4):
        p0 = w + [-.02, .72, .72 - .47 * i]; p1 = p0 + [-.12, .85 - .06 * abs(i - 1), .02]; p2 = p1 + [.13, .72, -.02]; p3 = p2 + [.26, .5, -.02]
        for a, b, r in ((p0, p1, .27), (p1, p2, .255), (p2, p3, .235)): h = np.minimum(h, shell(P, on(a, b, .06), on(a, b, .94), r, r * .94, bulge=.02, lip=.02))
    return weather(P, h, 1.3, 6, .35, .03)


def bed(P): c = rbox(P, (8.5, HY - .1, Z - .6), (18.5, .95, 4.3), .3); c = np.minimum(c, rbox(P, (12.0, HY + .1, Z - 2.0), (13.5, 1.5, 2.6), .3)); return weather(P, c + .22 * noise(P, .16, 2, 9), 2.6, 7, 1.6, .16)


def head(P):
    """An old king and an old machine: helmet, one heavy brow, broad cheeks, a mouth of bars."""
    L = (P - A(*HEAD)) @ M.T; x, y, z = L.T; X = np.abs(x); S = np.stack([X, y, z], 1)      # both halves alike; the weather makes them differ
    d = smin(ell(L, (0, .45, -.2), (2.08, 2.25, 2.12)), rbox(L, (0, -.10, -.05), (1.98, 1.75, 1.88), .72), .35)
    d = smin(d, rbox(L, (0, -1.35, .30), (1.60, 1.05, 1.52), .50), .22); d = smin(d, rbox(L, (0, -1.95, 1.05), (1.05, .50, .92), .28), .18)      # jaw, chin
    d = smin(d, rbox(S, (.92, 1.12, 1.62), (1.05, .24, .56), .16, turn(0, 12, -6).T), .08)      # brow
    d = smax(d, -disc(S, (EX, EY, 2.05), (.12, .0, 1), .66, .50, .08), .06)      # sockets
    d = smin(d, rbox(L, (0, .10, 1.98), (.22, .92, .34), .13, turn(-9, 0, 0).T), .10); d = smin(d, rbox(L, (0, -.55, 2.12), (.42, .24, .36), .14), .10)      # nose
    for s in (-1, 1): d = d + .16 * np.exp(-(((x - s * .19) / .10) ** 2 + ((z - 2.22) / .14) ** 2)) * step(-.55, -.72, y)      # nostrils
    d = smax(d, -rbox(L, (0, -1.32, 2.0), (1.12, .30, .52), .08), .05)      # slot of the mouth
    front = z > .2; d = np.where(front, groove(d, np.maximum(X - 1.30, np.abs(y + 1.35) - .62), .09, .11), d); d = groove(d, y - 1.55 + .10 * z, .10, .12); d = np.where(y > 1.5, groove(d, X - .42, .09, .10), d); d = groove(d, z + .45 + 9 * (X < 1.2), .09, .10)
    ear = np.minimum(disc(S, (2.0, .10, -.35), (1, 0, 0), .88, .26, .10), disc(S, (2.18, .10, -.35), (1, 0, 0), .60, .26, .08)); d = smin(d, ear, .05); d = np.maximum(d, -ell(L, (1.35, 2.25, .9), (.72, .55, .75)) - .02)      # a corner of his helmet is missing
    return weather(P, d, 2.0, 5, .5, .05)


def arm1(P): s = tuple(np.array(SH1) + [.55, .0, .75]); d = smax(ell(P, s, (1.45, 1.35, 1.45)), -(P - A(*s)) @ A(-.55, .2, -.8) * -1 - .75, .2); d = np.minimum(d, shell(P, on(s, EL1, .30), on(s, EL1, .80), 1.0, .92)); return weather(P, d, 1.7, 11, .6)
def arm2(P): return weather(P, shell(P, on(EL1, WR1, .20), on(EL1, WR1, .92), .92, .66, bulge=.12), 1.7, 13, .6)
FING = [((1.42, -.16, .72 - .47 * i), (2.12, -.42 + .05 * abs(i - 1), .74 - .48 * i), (2.62 - .06 * abs(i - 1), -.92, .75 - .48 * i), (2.80 - .08 * abs(i - 1), -1.45, .75 - .48 * i)) for i in range(4)]
def palm(P):
    w = np.array(WR1); d = rbox(P, tuple(w + [.78, -.05, .05]), (.68, .34, .95), .22, turn(0, 0, -8).T)
    for a, b, r in (((.45, -.10, .95), (.95, -.25, 1.38), .32), ((.98, -.28, 1.40), (1.55, -.62, 1.52), .29)): d = np.minimum(d, shell(P, tuple(w + a), tuple(w + b), r, r * .9, bulge=.02, lip=.02))
    return weather(P, d, 1.2, 15, .3, .03)
def finger(i):
    q = [np.array(WR1) + p for p in FING[i]]
    return lambda P: weather(P, np.minimum(np.minimum(shell(P, on(q[0], q[1], .05), on(q[0], q[1], .95), .285, .28, bulge=.02, lip=.02), shell(P, on(q[1], q[2], .06), on(q[1], q[2], .95), .27, .255, bulge=.02, lip=.02)), shell(P, on(q[2], q[3], .06), q[3], .245, .20, bulge=.02, lip=.01)), 1.0, 17 + i, .22, .02)


# ------------------------------------------------------------ bronze
def bellows(P, a, b, r, n, dent=.13): a, b = A(*a), A(*b); L = float(np.linalg.norm(b - a)); u = (b - a) / L; q = P - a; y = q @ u; x = np.sqrt(np.maximum((q * q).sum(-1) - y * y, 0)); return np.maximum((x - r - dent * np.cos(y / L * n * 2 * math.pi)) * .75, np.abs(y - L / 2) - L / 2)
def pin(P, c, side, r, w): return np.minimum(np.minimum(ell(P, c, (r, r, r)), disc(P, c, side, r * .72, w, .06)), disc(P, c, side, r * .40, w + .12, .05))
def b_body(P):
    d = bellows(P, (4.4, -3.35, Z - .1), (8.9, -3.95, Z - .1), 1.62, 6); d = np.minimum(d, bellows(P, (-3.6, -1.5, Z + .7), (-.6, -2.25, Z + .2), 1.02, 5, .10))
    for c, s, r, w in ((KN1, (0, 0, 1), 1.02, 1.12), (KN0, (0, 0, 1), 1.02, 1.12), (AN1, (0, 0, 1), .74, .86), (AN0, (0, 0, 1), .74, .86), (EL0, (0, .0, 1), .92, 1.05), (WR0, (0, 0, 1), .56, .66), (HIP1, (0, 0, 1), 1.25, 1.75), (SH0, (0, 0, 1), 1.35, 1.4)): d = np.minimum(d, pin(P, c, s, r, w))
    w = np.array(WR0) + [.10, .62, .1]
    for i in range(4): p0 = w + [-.02, .72, .72 - .47 * i]; p1 = p0 + [-.12, .85 - .06 * abs(i - 1), .02]; p2 = p1 + [.13, .72, -.02]; d = np.minimum(d, np.minimum(ell(P, p0, (.2, .2, .2)), np.minimum(ell(P, p1, (.19, .19, .19)), ell(P, p2, (.18, .18, .18)))))
    return d + .02 * noise(P, 1.6, 3, 21)
def b_arm1(P): s = tuple(np.array(SH1) + [.55, .0, .75]); return np.minimum(rod(P, s, EL1, .82, .74), pin(P, EL1, (0, .15, 1), .86, .98)) + .02 * noise(P, 1.6, 3, 22)
def b_arm2(P): return np.minimum(rod(P, EL1, WR1, .62, .44), pin(P, WR1, (0, .15, 1), .50, .60)) + .02 * noise(P, 1.6, 3, 23)
def b_finger(i): q = [np.array(WR1) + p for p in FING[i]]; return lambda P: np.minimum(np.minimum(ell(P, q[0], (.2, .2, .2)), ell(P, q[1], (.19, .19, .19))), ell(P, q[2], (.18, .18, .18)))
def b_head(P):      # bezels, the bars of his mouth, a cap over each ear
    L = (P - A(*HEAD)) @ M.T; x, y, z = L.T; S = np.stack([np.abs(x), y, z], 1); d = np.minimum(ring(S, (EX, EY, EZ + .12), (.12, 0, 1), .55, .105), ring(S, (EX, EY, EZ - .02), (.12, 0, 1), .58, .12)); d = np.minimum(d, disc(S, (EX, EY, EZ - .30), (.12, 0, 1), .62, .10, .03))
    for i in range(3): d = np.minimum(d, rbox(L, (0, -1.11 - .20 * i, 1.80), (1.06, .066, .12), .05, turn(22, 0, 0).T))      # his voice comes out between slats
    return np.minimum(d, disc(S, (2.42, .10, -.35), (1, 0, 0), .34, .12, .05)) + .012 * noise(P, 2.6, 2, 24)


def lid(s):      # the upper half of a shell of bronze; it turns about the axis through both its corners
    c = A(EX * s, EY, EZ - .06); n = A(.12 * s, 0, 1); n = n / np.linalg.norm(n)
    def f(P): L = (P - A(*HEAD)) @ M.T - c; r = np.sqrt((L * L).sum(-1)); return np.maximum(np.maximum(np.abs(r - .555) - .045, -(L @ n) - .5), -L[:, 1] + .01) + .008 * noise(P, 2.6, 2, 25)
    return f


def body(h=.10, parts=None):
    W = np.array(WR1); fb = lambda i: (tuple(W + [.9, -1.9, .30 - .47 * i]), tuple(W + [3.2, .3, 1.14 - .47 * i]))
    box = dict(torso=(torso, (-1.6, -6.2, Z - 3.0), (5.9, .8, Z + 3.0), .95), hips=(hips, (7.6, -6.9, Z - 2.6), (12.8, -.6, Z + 2.6), 1), limbs=(limbs, (-8.6, -7.4, Z - 2.2), (26.2, 2.4, Z + 4.2), 1), hand0=(hand0, (-8.4, -3.6, Z + .2), (-5.6, 1.6, Z + 3.6), .5), bed=(bed, (-11, -8.6, Z - 5.8), (28, -4.7, Z + 4.4), 1.7), head=(head, (-8.6, -3.9, Z - 2.0), (-1.6, 4.0, Z + 4.6), .58),
               arm1=(arm1, (-.8, -3.8, Z - 1.4), (7.0, 1.6, Z + 4.4), .8), arm2=(arm2, (3.8, -4.0, Z + .8), (10.4, -.6, Z + 4.4), .8), palm=(palm, (8.6, -3.8, Z + .8), (11.2, -1.4, Z + 4.2), .5), **{f'fing{i}': (finger(i), *fb(i), .4) for i in range(4)},
               b_body=(b_body, (-8.6, -7.4, Z - 2.4), (26.2, 2.4, Z + 4.2), .95), b_head=(b_head, (-8.6, -3.9, Z - 2.0), (-1.6, 4.0, Z + 4.6), .5), b_lid0=(lid(-1), (-8.6, -3.9, Z), (-1.6, 4.0, Z + 4.6), .36), b_lid1=(lid(1), (-8.6, -3.9, Z), (-1.6, 4.0, Z + 4.6), .36), b_arm1=(b_arm1, (.2, -3.4, Z - .4), (6.6, .6, Z + 4.2), .8), b_arm2=(b_arm2, (4.2, -3.4, Z + 1.2), (10, -1.0, Z + 3.6), .7), **{f'b_fing{i}': (b_finger(i), *fb(i), .5) for i in range(4)})
    return {k: mesh(f, lo, hi, h * s) for k, (f, lo, hi, s) in box.items() if not parts or k in parts}


def eyes(n=20):
    """The lens in front, the iris behind it: one round disc each, UV 0..1 on the picture; frame of each eye for life.py."""
    out = []
    for s in (-1, 1):
        n_ = np.array([.12 * s, 0, 1.0]); n_ /= np.linalg.norm(n_); c = np.array(hd(EX * s, EY, EZ + .02)); f = n_ @ M; r = np.cross([0, 1, 0], n_) @ M; u = np.cross(f, r); out.append((c, r, u, f))
    return out


if __name__ == '__main__':
    import sys, time
    t = time.time()
    if 'save' in sys.argv: B = body(.11); np.savez(sys.argv[1], **{k + a: q for k, v in B.items() for a, q in zip(('|V', '|F'), v)}); print('sleeper', sum(len(v[1]) for v in B.values()), 'quads'); sys.exit()
    B = body(float(sys.argv[2]) if len(sys.argv) > 2 else .16); print({k: len(v[1]) for k, v in B.items()}, sum(len(v[1]) for v in B.values()) * 2, 'triangles', round(time.time() - t, 1), 's'); o = sys.argv[1]
    P = [(V, F, (.15, .12, .075) if k.startswith('b_') else (.24, .22, .17)) for k, (V, F) in B.items()]; g = np.array([(-80, HY, -20), (80, HY, -20), (80, HY, -200), (-80, HY, -200)], 'f4'); P.append((g, np.array([(0, 1, 2, 3)]), (.03, .07, .06)))
    for c, r, u, f in eyes(): a = np.linspace(0, 2 * math.pi, 25)[:-1]; P.append((np.concatenate([[c], c + ER * (np.cos(a)[:, None] * r + np.sin(a)[:, None] * u)]).astype('f4'), np.array([(0, 1 + i, 1 + (i + 1) % 24) for i in range(24)]), (.02, .10, .09)))
    look(P, o + '_fight.jpg'); look(P, o + '_near.jpg', eye=(4, 2.0, -2), at=(6.5, -2.4, -44), fov=33); look(P, o + '_face.jpg', eye=(-3, 1.0, -22), at=(-4.6, -.2, -43), fov=26); print(round(time.time() - t, 1), 's')
