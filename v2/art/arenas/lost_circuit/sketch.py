"""Lost Circuit, block-out for the rough preview (no Blender). Engine axes, metres."""
import math, sys, time
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
A = lambda *p: np.array(p, float)
HY = -7.0; r = np.random.default_rng(4); FACES = []      # (points, colour, glow, near)
def add(V, F, c, glow=0, near=1.0):
    V = np.asarray(V, float)
    for f in F: FACES.append((V[list(f)], np.array(c, float), glow, near))
def noise(p, s=1.0, k=0): x, y, z = p[..., 0] * s, p[..., 1] * s, p[..., 2] * s; return (np.sin(x * 1.7 + z * .9 + k) + np.sin(y * 2.1 - x * .8 + 2 * k) + np.sin(z * 1.9 + y * .7 + 3 * k) + .5 * np.sin(x * 4.1 + y * 3.3 + k) + .5 * np.sin(z * 4.7 - x * 3.1)) / 4
def lump(c, R, col, seg=20, rings=11, rough=.10, n=2.0, col2=None, up=.35, M=None, k=0):
    """Rounded stone: a superellipsoid with noise; what looks up is green."""
    R = A(*R) if np.ndim(R) else A(R, R, R); u = np.linspace(0, 2 * math.pi, seg, endpoint=False); v = np.linspace(-math.pi / 2, math.pi / 2, rings); U, W = np.meshgrid(u, v); s = lambda a: np.sign(a) * np.abs(a) ** (2 / n)
    P = np.stack([s(np.cos(W)) * s(np.cos(U)), s(np.sin(W)), s(np.cos(W)) * s(np.sin(U))], -1) * R; P = P * (1 + rough * noise(P / R.mean(), 2.2, k + c[0]))[..., None]
    if M is not None: P = P @ np.asarray(M).T
    P = P + A(*c)
    for i in range(rings - 1):
        for j in range(seg):
            q = [P[i, j], P[i, (j + 1) % seg], P[i + 1, (j + 1) % seg], P[i + 1, j]]; N = np.cross(q[2] - q[0], q[3] - q[1]); N = N / (np.linalg.norm(N) + 1e-9); N = -N if N @ (np.mean(q, 0) - A(*c)) < 0 else N
            g = np.clip((N[1] - up) * 3 + .5 * noise(np.mean(q, 0)[None], .9, 5)[0], 0, 1) if col2 is not None else 0; FACES.append((np.array(q), np.array(col) * (1 - g) + np.array(col2 if col2 is not None else col) * g, 0, 1.0))
def limb(a, b, ra, rb, col, col2=None, k=9, seg=14, rough=.06, n=2.6):
    a, b = A(*a), A(*b); d = b - a; L = np.linalg.norm(d); d = d / L; x = np.cross(d, A(0, 0, 1)); x = x / (np.linalg.norm(x) + 1e-9); y = np.cross(d, x); lump((a + b) / 2, ((ra + rb) / 2, L / 2 + .3 * (ra + rb) / 2, (ra + rb) / 2), col, seg, k + 2, rough, n, col2, M=np.stack([x, d, y], 1))
def box(c, s, col, ry=0, glow=0):
    x, y, z = A(*s) / 2; V = np.array([[a, b, e] for a in (-x, x) for b in (-y, y) for e in (-z, z)]); R = np.array([[math.cos(ry), 0, math.sin(ry)], [0, 1, 0], [-math.sin(ry), 0, math.cos(ry)]]); add(V @ R.T + A(*c), [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], col, glow)
def disc(c, R, col, nrm=(0, 0, 1), glow=0, k=22, squash=1.0): n = A(*nrm) / np.linalg.norm(nrm); x = np.cross(A(0, 1, 0) if abs(n[1]) < .9 else A(1, 0, 0), n); x /= np.linalg.norm(x); y = np.cross(n, x); add([A(*c) + x * R * math.cos(t) + y * R * squash * math.sin(t) for t in np.linspace(0, 2 * math.pi, k, endpoint=False)], [tuple(range(k))], col, glow)
def tree(p, h, w, col=(.045, .115, .025), trunk=True, k=5):
    p = A(*p)
    if trunk: limb(p, p + A(.06 * h, h * .75, 0), w * .07, w * .05, (.16, .12, .08))
    for i in range(k): a = 2.4 * i; q = p + A(math.cos(a) * w * .30, h * (.72 + .09 * (i % 3)), math.sin(a) * w * .22); lump(q, (w * .34, w * .20, w * .30), A(*col) * (1 + .25 * math.sin(i * 2.1)), 11, 7, .28, 2, tuple(A(*col) * 2.2), .3, k=i)
STONE, MOSS, WET, TEAL = (.21, .20, .165), (.075, .15, .03), (.10, .10, .08), (.15, 1.5, 1.2)

def sleeper(pose):
    """Thirty metres of old stone robot on his side, head in his hand, like a guest at a Roman table."""
    z = -44; H = A(-2.2, -.2, z + 1.2)
    lump((9, HY + .5, z - 3), (17, 2.2, 6), (.20, .19, .15), 30, 9, .14, 2.4, MOSS)      # his bed: a sunken plinth
    limb((3.4, -3.4, z), (11.5, -3.7, z), 3.3, 2.7, STONE, MOSS, 9, 18); lump((4.2, -2.4, z), (3.4, 3.3, 2.9), STONE, 22, 11, .05, 3.0, MOSS)      # chest and shoulder
    lump((12.8, -3.6, z), (2.7, 2.6, 2.5), WET, 18, 9, .05, 2.8, MOSS); limb((13, -3.2, z + .8), (18.4, 1.6, z + .4), 1.9, 1.5, STONE, MOSS); limb((18.4, 1.6, z + .4), (21.6, -5, z + .8), 1.45, 1.2, STONE, MOSS)      # knee up
    limb((13, -5.2, z + 1.6), (24, -5.7, z + 2), 1.7, 1.3, STONE, MOSS); lump((22.6, -5.6, z + 1.6), (1.9, .9, 1.4), STONE, 14, 7, .05, 3, MOSS)
    lump((25.8, -4.3, z + 2.6), (.95, 2.1, 1.5), STONE, 14, 9, .04, 3, MOSS)
    for i in range(4): lump((25.3 + .1 * i, -2.3 + .15 * math.sin(i + pose), z + 3.6 - .75 * i), (.42, .6, .36), STONE, 9, 6, .03, 3, MOSS)      # toes
    limb((.4, -4.6, z + .6), (-3.6, -6.3, z + 2.4), 1.35, 1.15, STONE, MOSS); limb((-3.6, -6.3, z + 2.4), (-3.4, -2.4, z + 2.0), 1.15, .95, STONE, MOSS)      # the arm that props him up
    lump(H, (2.55, 2.65, 2.3), STONE, 24, 13, .03, 3.4, MOSS, .55); lump(H + A(0, .95, 1.75), (2.35, .42, .75), STONE, 16, 7, .05, 3.2, MOSS, .4); lump(H + A(0, -1.75, 1.25), (1.9, .8, 1.35), WET, 16, 8, .04, 3.2)      # head, brow, jaw
    for q in (-1, 1): lump(H + A(q * 2.6, .1, .1), (.45, .9, .9), WET, 12, 7, .03, 3, MOSS); limb(H + A(q * 2.7, .8, 0), H + A(q * 3.1, 2.6, -.2), .13, .08, WET)
    lump(H + A(0, -.35, 2.35), (.42, .75, .35), STONE, 10, 7, .04, 3)      # nose
    for i in range(7): box(H + A(-1.2 + .4 * i, -1.55, 2.52), (.22, .5, .16), (.42, .34, .14))      # a mouth of contact pins
    for q, open_ in ((-1, .16 if pose in (0, 2) else 0), (1, 1.0 if pose == 0 else .75 if pose == 2 else 0)):
        e = H + A(q * 1.08, .22, 2.33); disc(e, .60, (.05, .05, .05)); disc(e + A(0, 0, .05), .47, TEAL if open_ else (.05, .07, .06), glow=1 if open_ else 0)
        if open_: disc(e + A(.14, -.05, .08), .17, (.01, .03, .03))
        h = 1.2 * (1 - open_); box(e + A(0, .60 - h / 2, .14), (1.32, max(h, .10), .14), (.26, .25, .20))      # shutter
    for i, a in enumerate(np.linspace(-1.5, 1.5, 9)): limb(H + A(a, -2.2, 1.7), H + A(a * .9, -3.0 - .7 * math.cos(a) - .3 * math.sin(3 * i), 1.8), .16, .05, MOSS, None, 5, 7)      # beard of roots
    tree(H + A(.5, 2.35, -.4), 1.5, 2.2, k=4); tree((8.5, -1.4, z - .8), 6.0, 5.6); tree((14.5, -1.6, z - 2), 3.6, 3.4)
    for i in range(4): limb((-4.5 + .1 * i, -2.3, z + 2.9 - .5 * i), (-4.65 + .05 * i, -.4, z + 2.4 - .5 * i), .30, .24, STONE)      # the hand under his cheek
    S = A(5.6, -1.2, z + 2.0)      # the free arm
    if pose == 0: E_, W_ = S + A(3.0, -1.0, 1.4), S + A(5.4, -1.7, 1.6)
    if pose == 1: E_, W_ = S + A(-1.2, -2.6, 2.6), H + A(1.5, -2.0, 4.0)
    if pose == 2: E_, W_ = S + A(-1.0, -2.2, 2.8), A(2.7, -.9, z + 5.2)
    limb(S, E_, 1.15, .95, STONE, MOSS); limb(E_, W_, .95, .72, STONE, MOSS); lump(W_, (.95, .85, .75), WET, 12, 8, .03, 3)
    if pose == 0:
        for i in range(4): limb(W_ + A(.7, .1, .5 - .36 * i), W_ + A(1.7, -.2 + (.35 if i == 1 else 0), .5 - .36 * i), .2, .16, STONE)
    if pose == 1: limb(W_ + A(-.2, .5, 0), H + A(.12, -.75, 2.85), .24, .19, STONE)      # finger at the nose
    if pose == 2:
        limb(W_ + A(-.35, .5, 0), W_ + A(-.45, 2.2, 0), .30, .24, STONE)
        for i in range(4): limb(W_ + A(-.6, .45 - .36 * i, .6), W_ + A(.55, .45 - .36 * i, .75), .21, .18, STONE)

def bot(p, h, body, wide=1.0, ry=0.0, arm=None, head='box', look=0.0, flag=False, cam=False, hat=False, duck=0.0):
    """A visitor in his real size: 1.1 to 2.1 m."""
    p = A(*p); s = h / 1.7; c, sn = math.cos(ry), math.sin(ry); T = lambda x, y, z: p + A(c * x + sn * z, y * (1 - duck * .4), -sn * x + c * z) * s; D = (.08, .08, .08)
    for q in (-1, 1): limb(T(q * .12 * wide, .08, 0), T(q * .11 * wide, .78, duck * .2), .07 * s, .08 * s, D, None, 5, 8); lump(T(q * .12 * wide, .05, .06), (.08 * s, .05 * s, .14 * s), D, 8, 5, 0)
    lump(T(0, 1.05, 0), (.24 * wide * s, .33 * s, .17 * s), body, 12, 9, 0, 3.2); H = T(0, 1.55, .02)
    lump(H, ((.15 if head == 'box' else .17) * s, .14 * s, .14 * s), tuple(A(*body) * .8 + .1), 12, 8, 0, 4 if head == 'box' else 2); f = A(c * math.sin(look) + sn * math.cos(look), 0, -sn * math.sin(look) + c * math.cos(look)); disc(H + f * .165 * s, .075 * s, (.1, 1.2, 1.5), f, 1)
    if hat: lump(H + A(0, .15 * s, 0), (.30 * s, .035 * s, .30 * s), (.55, .42, .2), 14, 5, 0); lump(H + A(0, .2 * s, 0), (.15 * s, .10 * s, .15 * s), (.55, .42, .2), 12, 6, 0)
    a = arm or [(-.36, .75, .05), (.36, .75, .05)]
    for q, w in zip((-1, 1), a): e = T((q * .27 * wide + w[0]) / 2 + q * .08, (1.28 + w[1]) / 2 - .05, w[2] * .4); limb(T(q * .27 * wide, 1.28, 0), e, .055 * s, .05 * s, D, None, 4, 7); limb(e, T(*w), .05 * s, .045 * s, body, None, 4, 7)
    if flag: q = T(*a[1]); limb(q - A(0, .3, 0), q + A(0.01, 1.1, 0), .018, .018, D, None, 4, 5); add([q + A(0, 1.1, 0), q + A(.55, 1.0, .08), q + A(.5, .72, 0), q + A(0, .75, 0)], [(0, 1, 2, 3)], (.85, .30, .05), .25)
    if cam: box(T(0, 1.42, .38), (.20 * s, .15 * s, .12 * s), (.05, .05, .05), ry)

def tour(pose):
    """The guide knows everything about the statue. One of the guests knows better."""
    y, z = -2.05, -19.5
    for i in range(6): box((-4.4 + i * 1.28, y - .22 - .04 * (i % 2), z + .1 * math.sin(i * 2)), (1.24, .4, 3.4 + .3 * math.sin(i * 3)), A(.23, .23, .19) * (1 + .15 * math.sin(i * 1.7)), .02 * math.sin(i))
    for i in range(5): limb((-4.6 + 1.6 * i, HY - .5, z + .6), (-4.6 + 1.6 * i, y - .3, z + .6), .28, .24, WET, MOSS)
    away = pose == 1
    bot((1.0, y, z + .2), 1.72, (.80, .74, .60), .95, math.pi + .25 if away else -.95, [(-.42, .95, .2), (.42, 1.45, .25)], hat=True, flag=True)      # the guide
    d = .9 if pose == 2 else 0
    bot((-3.45, y, z + .3), 2.05, (.15, .33, .48), .8, 1.5, [(-.2, 1.35, .32), (.2, 1.35, .32)], cam=not away, duck=d)      # tall, always behind a camera
    bot((-2.55, y, z - .7), 1.35, (.60, .16, .10), 1.6, 1.3, head='round', duck=d)      # wide, leans in
    bot((-1.6, y, z + .7), 1.62, (.33, .42, .16), 1.0, 1.35, [(-.2, 1.0, .3), (.15, 1.62, .12)], head='round', duck=d)      # scratches the head
    if not away: bot((-.45, y, z - .2), 1.08, (.90, .62, .10), 1.2, 2.6, [(-.45, 1.75, .1), (.35, 1.85, .4)], head='round')      # the small one has seen it
    else: bot((-.45, y, z - .2), 1.08, (.90, .62, .10), 1.2, .6, [(-.5, .95, .1), (.5, .95, .1)], head='round')
    box((-12.2, y - .1, z - 1), (4.0, .4, 2.6), (.22, .22, .18)); box((-12.4, y + .28, z - 1.3), (2.0, .42, .7), (.28, .27, .22)); lump((-12.0, y + .62, z - 1.3), (.62, .19, .22), (.42, .30, .52), 12, 7, 0, 3); lump((-12.85, y + .64, z - 1.3), .19, (.42, .30, .52), 10, 7, 0, 3); lump((-12.85, y + .80, z - 1.22), (.26, .04, .26), (.55, .42, .2), 12, 5, 0)      # left: a visitor asleep on a bench
    box((9.6, y - .15, z + 1.2), (3.8, .4, 2.8), (.22, .22, .18)); bot((9.9, y - .30, z + 1.3), 1.6, (.46, .38, .27), 1.0, -2.2, [(-.2, .55, .5), (.25, .5, .55)], hat=True, duck=.7); box((9.1, y + .08, z + .7), (1.0, .12, .7), (.10, .22, .17), .5)      # right: the scholar with the brush, back to everything

def karst(c, R, h, k=0): c = A(*c); lump(c + A(0, h * .42, 0), (R, h * .60, R * .8), (.18, .18, .14), 20, 15, .16, 2.7, (.06, .13, .035), .15, k=k); lump(c + A(R * .5, h * .18, R * .3), (R * .7, h * .33, R * .6), (.18, .18, .14), 14, 10, .16, 2.4, (.06, .13, .035), .1, k=k + 1)
def pyramid(c, w, n, step):
    c = A(*c)      # chip on chip, rows of pins as stairs
    for i in range(n):
        q = w * (1 - i / (n + .6)); box(c + A(0, step * (i + .5), 0), (q, step * .92, q), A(.25, .26, .20) * (1 + .08 * (i % 2))); box(c + A(0, step * (i + .98), 0), (q * 1.03, step * .12, q * 1.03), MOSS)
        for j in range(12): box(c + A(-q * .46 + q * .92 * j / 11, step * (i + .4), q / 2 + .2), (q * .03, step * .7, .5), (.34, .29, .13))
def falls(x, z, w, y0, y1, k=9):
    for i in range(k): a = x + w * (i / k - .5); add([A(a, y1 + .4 * math.sin(i), z), A(a + w / k * 1.05, y1 + .4 * math.sin(i + 1), z), A(a + w / k * 1.15 + .3, y0, z + 1.6), A(a - .2, y0, z + 1.6)], [(0, 1, 2, 3)], A(.74, .80, .78) * (.86 + .14 * math.sin(i * 2.3)), .30)

def valley():
    n = 26; zs = -np.geomspace(9, 900, n)      # the lake, with bands of light
    for i in range(n - 1):
        for x0 in np.arange(-1.3, 1.3, .1): a, b = zs[i], zs[i + 1]; f = lambda x, z: A(x * (abs(z) + 8), HY, z); g = .5 + .5 * math.sin(i * 1.9 + x0 * 3); FACES.append((np.array([f(x0, a), f(x0 + .1, a), f(x0 + .1, b), f(x0, b)]), A(.045, .13, .105) * (1 + .5 * g), .20, 1.0))
    for q in range(46): z = -r.uniform(22, 70); x = r.uniform(-.95, .95) * (abs(z) + 7) * .75; disc((x, HY + .05, z), r.uniform(.4, 1.2), (.08, .19, .035), (0, 1, 0), k=10)
    for x, z, R, h, k in ((44, -100, 20, 31, 1), (66, -95, 18, 36, 2), (-62, -118, 20, 27, 3), (-92, -130, 26, 38, 4), (28, -128, 9, 15, 9)): karst((x, HY, z), R, h, k)
    falls(33, -80, 5.5, HY, 11.5); falls(39.5, -79, 2.2, HY, 7.5, 5); karst((37, HY, -90), 13, 21, 7); karst((25, HY, -88), 6, 11, 8)
    pyramid((-31, HY, -96), 26, 6, 2.5)
    for k, (x, z, R, h) in enumerate(((-150, -330, 34, 46), (-85, -380, 26, 38), (-20, -430, 24, 28), (34, -400, 20, 36), (95, -360, 32, 52), (175, -380, 40, 60), (-230, -420, 40, 60), (70, -620, 50, 50), (-70, -700, 60, 60), (10, -760, 40, 44), (190, -700, 60, 78), (-210, -760, 60, 84))): karst((x, HY, z), R, h, 20 + k)
    for x, z, h, w in ((-17, -40, 9, 8), (-22, -46, 10, 9), (-27, -52, 9, 10), (28, -50, 10, 9), (34, -58, 11, 10), (-13.5, -34, 5, 5), (-40, -66, 11, 12), (42, -66, 10, 12), (-9, -62, 7, 8), (-15, -70, 8, 9)): lump((x, HY, z), (w * .6, 1.2, w * .5), (.16, .15, .11), 12, 6, .2, 2, MOSS); tree((x, HY + .5, z), h, w)

def deck():
    W = 2.0
    for i in range(-9, 9):
        for j in range(-3, 5):
            x, z = i * W + 1, j * W + .9
            if z < -6.2: continue
            t = .9 + .2 * r.random(); c = A(.075, .08, .066) * t; add([A(x - .985, 0, z - .985), A(x + .985, 0, z - .985), A(x + .985, 0, z + .985), A(x - .985, 0, z + .985)], [(0, 3, 2, 1)], c, near=0)
            for q in range(3): u = -.7 + .5 * q + .15 * (i % 3); add([A(x + u, .004, z - .9), A(x + u + .05, .004, z - .9), A(x + u + .05, .004, z + .4 * (q - .5)), A(x + u, .004, z + .4 * (q - .5))], [(0, 3, 2, 1)], (.16, .125, .05), near=0)      # inlaid copper
            if r.random() < .5: b = r.uniform(-.9, .9); add([A(x - .985, .006, z + .985), A(x + .985, .006, z + .985), A(x + .6 * b, .006, z + .72)], [(0, 1, 2)], (.045, .085, .02), near=0)
    for i in range(-10, 10): box((i * 1.9 + .3 * math.sin(i * 3), -.22 + .06 * math.sin(i * 5), -6.45), (1.8, .5 + .12 * math.sin(i * 2.2), .7), A(.20, .20, .16) * (1 + .15 * math.sin(i * 1.3))); lump((i * 1.9 + .7, .03, -6.5), (.75, .13, .4), (.11, .18, .05), 9, 5, .25, 2)
    for s in (-1, 1):      # near frame at the far sides: broken pillars of chips, roots, leaves
        for i in range(4): box((s * 13.2 + .1 * i, .7 + 1.35 * i, -8.6), (2.1 - .12 * i, 1.28, 1.9), A(.24, .24, .19) * (1 - .06 * i), .1 * i)
        lump((s * 13.2, 5.9, -8.6), (2.0, .7, 1.7), (.16, .15, .11), 14, 7, .15, 2, MOSS)
        for i in range(12): a = s * (11.0 + .45 * i); limb((a, 6.1, -8.0), (a + .15 * math.sin(i), 6.1 - r.uniform(1.2, 3.6), -7.8), .06, .03, (.10, .18, .05), None, 5, 6)

S_ = A(-.52, .70, .49); S_ /= np.linalg.norm(S_); HAZE = A(.33, .45, .42)
def shoot(out, W=1600, H=900, fov=28.6, eye=(0, 2.28, 7), pitch=-8.53, fx=1.52, cols=((.75, .42, .03), (.74, .74, .72)), hud=True):
    e = A(*eye); p = math.radians(pitch); f = A(0, math.sin(p), -math.cos(p)); ri = A(1, 0, 0); u = np.cross(ri, f); k = H / 2 / math.tan(math.radians(fov / 2)); tm = lambda c: tuple(int(v) for v in np.clip((1 - np.exp(-np.maximum(c, 0) * 1.55)), 0, 1) ** (1 / 2.2) * 255)
    im = Image.new('RGB', (W, H)); D = ImageDraw.Draw(im)
    for y in range(H): el = -math.atan((y - H / 2) / k) + p; s = np.clip(el / .30, 0, 1); D.line([(0, y), (W, y)], fill=tm(HAZE * (1 - s) * 1.12 + A(.20, .42, .66) * s))
    P = []
    for V, c, glow, near in FACES:
        v = V - e; z = v @ f
        if near == 0:
            if z.max() < .3: continue
            if z.min() < .3: V = np.array([a if q > .3 else a + f * (.3 - q) for a, q in zip(V, z)]); v = V - e; z = v @ f
        elif z.min() < .3: continue
        X, Y = W / 2 + v @ ri / z * k, H / 2 - v @ u / z * k
        if X.max() < 0 or X.min() > W or Y.max() < 0 or Y.min() > H: continue
        N = np.cross(V[1] - V[0], V[2] - V[0]); N = N / (np.linalg.norm(N) + 1e-9); N = -N if N @ v.mean(0) > 0 else N; d = np.linalg.norm(v.mean(0)); m = V.mean(0)
        lit = max(N @ S_, 0) * A(1.0, .90, .68) * 2.6 * (.62 + .38 * (math.sin(m[0] * .16 + m[2] * .07) > -.35)) + (.17 + .16 * N[1]) * A(.62, .85, .80) + max(-N[1], 0) * A(.05, .10, .06); C = c * lit if not glow else c * (glow if glow >= 1 else .55 + glow)
        t = math.exp(-max(d - 14, 0) / 150); hz = HAZE * (1 + .10 * math.exp(-((X.mean() - 200) / 700) ** 2)); P.append((d if near else 13.0 + z.max() * 1e-3, list(zip(X.tolist(), Y.tolist())), tm(C * t + hz * (1 - t))))
    P.sort(key=lambda q: -q[0])
    for _, q, c in P: D.polygon(q, fill=c)
    im = im.filter(ImageFilter.GaussianBlur(.7)); L = Image.new('RGBA', (W, H)); D = ImageDraw.Draw(L)      # sun shafts, soft
    for x, w in ((180, 60), (420, 110), (760, 70), (1010, 130)): D.polygon([(x - 260, 0), (x - 260 + w, 0), (x + w * 2.2 + 60, 470), (x + 20, 470)], fill=(255, 244, 205, 26))
    im = Image.alpha_composite(im.convert('RGBA'), L.filter(ImageFilter.GaussianBlur(14))).convert('RGB'); D = ImageDraw.Draw(im)
    if fx:
        q = lambda a, b: (W / 2 + ((A(a, b, 0) - e) @ ri) / ((A(a, b, 0) - e) @ f) * k, H / 2 - ((A(a, b, 0) - e) @ u) / ((A(a, b, 0) - e) @ f) * k)
        for x, col in zip((-fx, fx), cols):
            for a0, a1, b0, b1, m in ((-.30, -.08, 0, 1.0, .55), (.08, .30, 0, 1.0, .55), (-.34, .34, .95, 1.72, 1), (-.48, -.30, .8, 1.6, .75), (.30, .48, .8, 1.6, .75), (-.13, .13, 1.74, 2.05, .9)): D.rounded_rectangle([q(x + a0, b1), q(x + a1, b0)], 9, fill=tm(A(*col) * m))
        if hud: D.rectangle([30, 24, 745, 62], fill=(28, 30, 34)); D.rectangle([855, 24, W - 30, 62], fill=(28, 30, 34)); D.rectangle([765, 18, 835, 86], fill=(28, 30, 34))
    im.save(out, quality=92)

if __name__ == '__main__':
    t0 = time.time()
    for pose in map(int, sys.argv[1]):
        FACES.clear(); r = np.random.default_rng(4); valley(); deck(); sleeper(pose); tour(pose); shoot(f'pic/p{pose}.jpg', cols=((.75, .42, .03), ((.74, .74, .72), (.02, .02, .025), (.74, .74, .72))[pose])); print(pose, len(FACES), round(time.time() - t0, 1), 's', flush=True)
    if 'wide' in sys.argv: shoot('pic/wide.jpg', fov=49.4, fx=4.0)
