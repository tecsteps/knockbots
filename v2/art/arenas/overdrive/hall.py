#!/usr/bin/env python3
"""The Overdrive hall: geometry and rig, written as GLB + life.json without Blender.
    hall.py OUT_DIR [tex=DIR]
Fixtures are nodes in life.json; the light show (engine/src/show) finds them by name:
  bar_<k>            lifting truss       axis.y = lowest height, amp = highest
  head_<k>, yoke_<k> moving head         pivot = centre of the lens unit; parent = its bar
  cone_<k>           loudspeaker cones   amp = travel in metres, axis = direction
  strobe_<k>         strobe panel (channel)   laser_<k>: scanner, axis = main direction
  dj_*               the machine behind the desk
  crowd_<k>          area with machines  pivot = centre, axis = half size, amp = distance, phase = share that watches the fight
"""
import json, os, sys
import numpy as np
from geo import *
out = sys.argv[1]; opt = dict(a.split('=', 1) for a in sys.argv[2:]); tex = opt.get('tex'); os.makedirs(out, exist_ok=True)
S = Scene(); R = np.random.default_rng(5)
def maps(n, *k): return {q: f'{tex}/{n}_{q}.png' for q in (k or ('base', 'normal', 'orm')) if tex and os.path.exists(f'{tex}/{n}_{q}.png')}
def M(n, c, r, m=0., tn=None, **k): x = maps(tn or n); return S.material(n, (1, 1, 1) if 'base' in x else c, 1. if 'orm' in x else r, 1. if 'orm' in x else m, maps=x, **k)
M('floor', (.085, .085, .09), .30, extras=dict(kb_planar=1, kb_detail_layer=4, kb_detail_scale=9, kb_detail_strength=.40))
M('concrete', (.10, .10, .103), .82, extras=dict(kb_detail_layer=4, kb_detail_scale=2.4, kb_detail_strength=.35))
M('steel', (.085, .088, .095), .42, .85, extras=dict(kb_detail_layer=2, kb_detail_scale=1.5, kb_detail_strength=.35))
M('truss', (.42, .43, .45), .38, .95)
M('black', (.022, .022, .024), .62, 0., extras=dict(kb_detail_layer=7, kb_detail_scale=3, kb_detail_strength=.5))
M('cone', (.085, .085, .09), .42, 0.)
M('copper', (.62, .60, .56), .3, 1.)
# the crowd stands lower than the slab: its mirror image would only hide the wall of light behind it
M('mob', (1, 1, 1), .46, .35, extras=dict(kb_no_mirror=1, kb_detail_layer=2, kb_detail_scale=1.6, kb_detail_strength=.25))
M('cable', (.030, .030, .034), .55, extras=dict(kb_no_mirror=1)); M('case', (.15, .16, .17), .48, .6, extras=dict(kb_no_mirror=1)); S.material('poster', (1, 1, 1), .78, 0., maps=maps('poster', 'base'))
S.material('eye', (.02, .02, .02), .3, 0, (1., .90, .74), 9., maps=maps('eye', 'emissive'), extras=dict(kb_no_shadow=1))
S.material('lamp', (.6, .6, .6), .3, 0, (1., 1., 1.), 30., extras=dict(kb_no_shadow=1))
S.material('led', (.012, .012, .014), .35, 0, (1., 1., 1.), 1., extras=dict(kb_led=1, kb_no_shadow=1))
S.material('ring', (.02, .02, .022), .3, 0, (1., 1., 1.), 1., extras=dict(kb_led=3, kb_no_shadow=1))
S.material('tube', (.02, .02, .022), .25, 0, (1., 1., 1.), 1., extras=dict(kb_led=2, kb_no_shadow=1))
channels = [dict(name='steady', script='steady')]
def channel(n): channels.append(dict(name=n, script='steady', level=0)); return len(channels) - 1

# ------------------------------------------------------------------ building
FZ, PIT = -3.6, -1.15                     # rear edge of the fight slab, floor of the crowd
S.add('floor', quad((-9, 0, 12), (9, 0, 12), (9, 0, FZ), (-9, 0, FZ)).uv(lambda P, N, U: np.stack([(P[:, 0] + 9) / 18, (P[:, 2] + 3.6) / 15.6], 1)))
for sx in (-1, 1): S.add('concrete', quad(*[(sx * 9 + a, 0, z) for a, z in ((0, 12), (9, 12), (9, FZ), (0, FZ))][::1]) if sx > 0 else quad((-18, 0, 12), (-9, 0, 12), (-9, 0, FZ), (-18, 0, FZ)))
S.add('steel', box(36, .05, .16, .015).move(0, -.022, FZ - .06)); S.add('concrete', quad((-18, PIT, FZ), (18, PIT, FZ), (18, -.04, FZ), (-18, -.04, FZ)).turn(rot((0, 1, 0), 180)).move(0, 0, 2 * FZ))
S.add('concrete', quad((-18, PIT, FZ), (18, PIT, FZ), (18, PIT, -24), (-18, PIT, -24)))
for sx in (-1, 1):
    a = [(sx * 18, PIT, 12), (sx * 18, PIT, -24), (sx * 18, 12.5, -24), (sx * 18, 12.5, 12)]; S.add('concrete', quad(*(a if sx < 0 else a[::-1])).uv(lambda P, N, U: np.stack([P[:, 2], -P[:, 1]], 1)))
S.add('concrete', quad((-18, PIT, -24), (18, PIT, -24), (18, 12.5, -24), (-18, 12.5, -24))); S.add('concrete', quad((18, PIT, 12), (-18, PIT, 12), (-18, 12.5, 12), (18, 12.5, 12)))
S.add('steel', quad((-18, 12.5, -24), (18, 12.5, -24), (18, 12.5, 12), (-18, 12.5, 12)))
for z in np.arange(-22, 12, 4.25):        # roof girders and purlins
    S.add('steel', beam((-18, 10.4, z), (18, 10.4, z), .24, .30)); S.add('steel', beam((-18, 11.9, z), (18, 11.9, z), .22, .24))
    for i in range(12): S.add('steel', beam((-18 + 3 * i, 10.4 if i % 2 else 11.9, z), (-15 + 3 * i, 11.9 if i % 2 else 10.4, z), .12, .12))
for x in (-12, -6, 0, 6, 12): S.add('steel', beam((x, 12.2, -24), (x, 12.2, 12), .14, .2))
for x, r in ((-9.5, .42), (10.6, .30)): S.add('steel', rod((x, 9.4, -24), (x, 9.4, 12), r, 16))
PILLARS = [(sx * 13.2, z) for z in (-5.2, -10.4, -15.6) for sx in (-1, 1)]
for x, z in PILLARS:
    S.add('concrete', box(1.0, 13.6, 1.0, .06).move(x, 5.6, z))
    for q in (-1, 1): S.add('tube', quad((-.05, 0, 0), (.05, 0, 0), (.05, 5.6, 0), (-.05, 5.6, 0), [(0, 1), (.018, 1), (.018, 0), (0, 0)]).move(x + q * .28, .2, z + .56)); S.add('black', box(.16, 5.7, .06, .01).move(x + q * .28, 3.0, z + .525))
# dressing of walls and pillars. Nothing here is flat and large in a lightmapped material: the traced light keeps its charts (bake.py reuse=1), and these parts read the probes
CELL = dict(a=(0, 0, .25, .5), b=(.25, 0, .5, .5), c=(.5, 0, .75, .5), d=(.75, 0, 1, .5), e=(0, .5, .25, 1), f=(.25, .5, .5, 1), g=(.5, .5, .75, 1), hazard=(.75, .5, 1, .625), sign=(.75, .625, 1, .75), rust=(.75, .75, 1, 1))
def sheet(k, w, h, at, yaw, tilt=0., peel=0.):       # paper on a wall: its front looks along +z before the turn; peel: how far the lower corner stands off
    u0, v0, u1, v1 = CELL[k]; n = 4 if peel else 1; g = np.linspace(0, 1, n + 1); X, Y = np.meshgrid(g, g); X, Y = X.ravel(), Y.ravel(); z = peel * np.maximum(X + (1 - Y) - 1.15, 0) ** 2; P = np.stack([(X - .5) * w, (Y - .5) * h, z], 1); i = np.arange((n + 1) ** 2).reshape(n + 1, n + 1); q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    p = Part(P, np.tile([0., 0, 1], (len(P), 1)), np.stack([u0 + X * (u1 - u0), v1 - Y * (v1 - v0)], 1), np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])); S.add('poster', p.turn(rot((0, 0, 1), tilt)).turn(rot((0, 1, 0), yaw)).move(*at))
Q = np.random.default_rng(77)
for x, z in PILLARS:
    sx = np.sign(x)
    for a in (-1, 1):
        for b in (-1, 1): S.add('case', join([box(.09, 2.3, .012).move(x + a * .465, PIT + 1.15, z + b * .512), box(.012, 2.3, .09).move(x + a * .512, PIT + 1.15, z + b * .465)]))      # guards on the corners
    sheet('hazard', 1.02, .5, (x, .02, z + .507), 0); sheet('hazard', 1.02, .5, (x - sx * .507, .02, z), -sx * 90)
    sheet('abcdefg'[Q.integers(7)], .74, 1.05, (x - sx * .508, 1.55, z + .04), -sx * 90, Q.uniform(-3, 3), .3); sheet('abcdefg'[Q.integers(7)], .56, .80, (x - sx * .508, 2.62, z - .1), -sx * 90, Q.uniform(-4, 4))
    for k in range(4): S.add('cable', hose([(x - sx * (.53 + .02 * (k % 2)), 9.6, z - .40 + .05 * k), (x - sx * .54, 6.0, z - .40 + .05 * k), (x - sx * .54, 3.4, z - .38 + .05 * k), (x - sx * .54, .9, z - .40 + .05 * k), (x - sx * (.60 + .06 * k), PIT + .3, z - .3 + .12 * k), (x - sx * (1.0 + .2 * k), PIT + .03, z + .1 + .2 * k)], .017 + .006 * (k % 3), 5, 3))
    for y in (1.1, 2.1, 3.3, 4.6, 6.2, 8.0): S.add('case', box(.05, .05, .30).move(x - sx * .545, y, z - .32))
    S.add('case', join([box(.16, .46, .34).move(x - sx * .57, 3.95, z + .12), box(.05, .30, .22).move(x - sx * .66, 3.95, z + .12)])); S.add('case', join([box(1.14, .10, 1.14).move(x, y, z) for y in (.36, 6.05, 6.35)]))
for sx in (-1, 1):
    for z in np.arange(-22.6, 1, 4.25):                         # lattice posts under the roof girders
        S.add('truss', truss((sx * 17.72, PIT, z), (sx * 17.72, 10.2, z), .36, .024, 2.0, 3)); S.add('truss', join([box(.55, .05, .55, .01).move(sx * 17.70, PIT + .03, z), box(.46, .04, .46, .01).move(sx * 17.72, 10.2, z)]))
    for y, r in ((2.86, .055), (2.70, .035), (7.55, .16), (8.05, .07)):      # pipes along the wall, with clamps
        S.add('steel', rod((sx * 17.80, y, -23.8), (sx * 17.80, y, 4), r, 10)); S.add('truss', join([cyl(r * 1.25, .06, 10).turn(toward((0, 0, 1))).move(sx * 17.80, y, z) for z in np.arange(-22, 4, 2.1)]))
    for z in np.arange(-21.5, 2, 4.25): S.add('case', join([box(.36, .62, .5).move(sx * 17.78, 1.75, z - 1.2), box(.30, .3, .8).move(sx * 17.80, 5.6, z)])); S.add('cable', hose([(sx * 17.72, 2.0, z - 1.2), (sx * 17.74, 2.4, z - 1.15), (sx * 17.76, 2.7, z - 1.0)], .02, 5, 2))
    for i, z in enumerate(np.arange(-22.2, 1.5, 1.42)):         # paper upon paper under the gallery and above it
        if Q.random() < .85: sheet('abcdefg'[Q.integers(7)], 1.02, 1.45, (sx * 17.985, .62 + Q.uniform(-.12, .12), z), -sx * 90, Q.uniform(-3, 3), .5 * (Q.random() < .4))
        if Q.random() < .5: sheet('abcdefg'[Q.integers(7)], .84, 1.19, (sx * 17.975, 5.05 + Q.uniform(-.15, .15), z + .4), -sx * 90, Q.uniform(-4, 4), .4 * (Q.random() < .3))
    sheet('sign', 3.4, 1.7, (sx * 17.96, 9.1, -8.5), -sx * 90); sheet('rust', 2.2, 2.6, (sx * 17.99, 6.6, -14), -sx * 90)
    for i, z in enumerate((-6.9, -12.4, -17.6)): k = 'efg'[i]; sheet(k, 1.5, 2.1, (sx * 14.36, 2.95 + .1, z), -sx * 90); S.add('truss', rod((sx * 14.36, 4.12, z - .8), (sx * 14.36, 4.12, z + .8), .022, 8))      # banners on the rail
    for i in range(9):                                          # cables that hang from the gallery
        a = -21.8 + 2.05 * i; b = a + Q.uniform(1.2, 2.3); d = Q.uniform(.25, .75); S.add('cable', hose([(sx * 14.34, 3.22, a), (sx * 14.32, 3.22 - d * .8, a + (b - a) * .25), (sx * 14.31, 3.22 - d, (a + b) / 2), (sx * 14.32, 3.22 - d * .8, a + (b - a) * .75), (sx * 14.34, 3.22, b)], Q.uniform(.014, .028), 5, 3))
# galleries with rails
for sx in (-1, 1):
    S.add('steel', box(3.6, .22, 19).move(sx * 16.2, 3.3, -13.2)); S.add('steel', beam((sx * 14.4, 3.2, -3.7), (sx * 14.4, 3.2, -22.7), .12, .34))
    for h in (3.95, 4.45): S.add('steel', rod((sx * 14.42, h, -3.7), (sx * 14.42, h, -22.7), .026, 6))
    for z in np.arange(-22.5, -3.6, 1.6): S.add('steel', rod((sx * 14.42, 3.4, z), (sx * 14.42, 4.47, z), .022, 6))
# ------------------------------------------------------------------ stage, desk, wall of light
S.add('black', box(23.4, 1.6, 7.2, .03).move(0, PIT + .8, -20.0)); S.add('steel', box(23.5, .07, .12, .01).move(0, PIT + 1.6, -16.4))
for x in np.arange(-11.2, 11.3, 1.4): S.add('steel', box(.05, 1.5, .05).move(x, PIT + .78, -16.37))
SY = PIT + 1.6
S.add('black', box(3.6, 1.05, .9, .04).move(0, SY + .525, -17.0)); S.add('tube', quad((-1.7, 0, 0), (1.7, 0, 0), (1.7, .07, 0), (-1.7, .07, 0), [(.0, .0), (0, 1), (.018, 1), (.018, 0)]).move(0, SY + .93, -16.54))
for x in (-1.25, -.42, .42, 1.25): S.add('steel', box(.62, .10, .55, .02).move(x, SY + 1.10, -17.0)); S.add('steel', cyl(.17, .03, 20, .008).move(x, SY + 1.15, -17.05))
WALL = (-6.0, 6.0, .75, 7.6, -21.4)
x0, x1, y0, y1, z = WALL; S.add('led', quad((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), [(0, 1), (1, 1), (1, 0), (0, 0)])); S.add('black', box(x1 - x0 + .3, y1 - y0 + .3, .3, .02).move(0, (y0 + y1) / 2, z - .17))
strobes = []
def strobe(x, y, z, w, h, yaw=0., pitch=0., node=''):
    k = len(strobes); c = channel(f'strobe_{k}'); T = rot((0, 1, 0), yaw) @ rot((1, 0, 0), pitch); S.add('black', join([box(w + .10, h + .10, .14, .02).move(0, 0, -.08)]).turn(T).move(x, y, z), node=node)
    S.add('lamp', quad((-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)).turn(T).move(x, y, z + .001), node=node, channel=c); S.node(f'strobe_{k}', node, (x, y, z), axis=(T @ V(0, 0, 1)).round(4).tolist(), amp=w, phase=h); strobes.append(dict(pos=[x, y, z], dir=(T @ V(0, 0, 1)).round(4).tolist(), size=[w, h], node=node)); return k
# ------------------------------------------------------------------ loudspeakers
def front(w, h, drivers, b=.025, n=20):       # the board with a hole for every driver, at z = 0
    from scipy.spatial import Delaunay
    x, y = w / 2 - b, h / 2 - b; P = [(sx * x, h / 2 + sy * y) for sx in (-1, 1) for sy in (-1, 1)] + [(dx + r * 1.03 * np.cos(a), dy + r * 1.03 * np.sin(a)) for dx, dy, r in drivers for a in np.linspace(0, 2 * np.pi, n, False)]
    P = np.array(P); I = Delaunay(P).simplices; C = P[I].mean(1); I = I[np.all([np.hypot(C[:, 0] - dx, C[:, 1] - dy) > r * .95 for dx, dy, r in drivers], 0)]
    a, b_, c = P[I[:, 0]], P[I[:, 1]], P[I[:, 2]]; ccw = (b_[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b_[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0]); I[ccw < 0] = I[ccw < 0][:, ::-1]; I = I[abs(ccw) > 1e-9]
    P3 = np.column_stack([P, np.zeros(len(P))]); return Part(P3, np.tile([0., 0, 1], (len(P), 1)), P * [1, -1], I)
def speaker(w, h, d, drivers, node, near=False):       # front at z = 0
    p = [box(w, h, d, .025, skip='zZ').move(0, h / 2, -d / 2), front(w, h, drivers)]; S_ = [('black', join(p), '')]; face = lambda m, prof, k, x, y, nd: S_.append((m, lathe(prof, k).turn(toward((0, 0, 1))).move(x, y, .001), nd))
    for x, y, r in drivers:                    # profiles run inwards: that way they face the hall
        deep = -.65 * r; face('steel', [(r * 1.12, 0), (r * 1.12, .03), (r * 1.0, .035), (r * .985, -.03)], 20, x, y, '')
        if r > .25: face('ring', [(r * 1.19, .036), (r * 1.12, .036)], 28, x, y, '')
        face('cone', [(r * .97, -.28), (r * .97, .012), (r * .90, .045), (r * .83, .018), (r * .30, deep)], 24, x, y, node)      # with a skirt, so that no gap opens when it comes out
        face('copper', [(r * .31, deep + .01), (r * .16, deep + .16 * r), (0, deep + .20 * r)], 14, x, y, node)
        if near: at = lambda q: .018 + (.83 - q) / .53 * (deep - .018) + .012; face('ring', [(r * .81, at(.81)), (r * .70, at(.70))], 28, x, y, node)      # a ring on the cone itself: its travel can be seen
    return S_
def place(parts, x, y, z, yaw=0.):
    T = rot((0, 1, 0), yaw)
    for m, p, n in parts: S.add(m, p.copy().turn(T).move(x, y, z), node=n)
CONES = []
for k, (axis, amp) in enumerate(((V(0, 0, 1), .13), (V(0, 0, 1), .10), (rot((0, 1, 0), 38) @ V(0, 0, 1), .24), (rot((0, 1, 0), -38) @ V(0, 0, 1), .24))): CONES.append(S.node(f'cone_{k}', axis=axis.round(4).tolist(), amp=amp))
sub = [(-.40, .42, .27), (.40, .42, .27)]; mid = [(0, .62, .36)]; top = [(-.33, .28, .17), (.33, .28, .17), (0, .62, .10)]
for sx in (-1, 1):
    for i in range(4):
        x = sx * (6.95 + 1.42 * i)
        for j in range(6):
            kind = sub if (i + j) % 2 == 0 or j == 0 else mid if j % 3 else top; h = .86 if kind is sub else 1.24 if kind is mid else .86; S_ = speaker(1.36, 1.02, 1.0, [(a, b * 1.02 / h, r) for a, b, r in kind], CONES[(i + j) % 2]); place(S_, x, SY + .02 + j * 1.05, -19.4 - .05 * R.random())
    for j in range(4): place(speaker(1.5, 1.1, 1.1, [(-.38, .55, .31), (.38, .55, .31)] if j < 2 else [(0, .55, .44)], CONES[2 if sx < 0 else 3], True), sx * 10.6, PIT + .02 + j * 1.13, -6.4 if j < 5 else 0, 38 * (1 if sx < 0 else -1))
for sx in (-1, 1):
    for y in (1.0, 3.1, 5.2): strobe(sx * 6.18, y + .4, -21.1, .22, 1.7)
for x in (-4.5, -1.5, 1.5, 4.5): strobe(x, 7.95, -21.0, 1.5, .26)
for x in (-9.2, 9.2): strobe(x, 6.95, -19.6, 2.6, .4)
# ------------------------------------------------------------------ lifting trusses with moving heads
def head_parts():
    b = [('black', lathe([(0, .19), (.13, .19), (.17, .14), (.17, -.12), (.14, -.20), (.125, -.20), (.12, -.17), (0, -.17)][::-1], 14))]
    return b + [('copper', lathe([(.122, -.172), (.0, -.172)][::-1], 14)), ('steel', join([box(.05, .26, .02).turn(rot((0, 1, 0), a)).move(.172 * np.sin(np.radians(a)), .02, .172 * np.cos(np.radians(a))) for a in range(0, 360, 60)]))]
def yoke_parts(): return [('black', join([box(.05, .34, .12).move(-.215, .10, 0), box(.05, .34, .12).move(.215, .10, 0), box(.48, .10, .20).move(0, .30, 0), cyl(.09, .06, 8).move(0, .35, 0), box(.36, .12, .30).move(0, .46, 0)]))]
heads = 0
def head(x, y, z, parent='', up=False):
    global heads; k = heads; heads += 1; yk = S.node(f'yoke_{k}', parent, (x, y, z)); hd = S.node(f'head_{k}', parent, (x, y, z), amp=1 if up else 0); T = rot((1, 0, 0), 180) if up else np.eye(3)
    for m, p in yoke_parts(): S.add(m, p.turn(T).move(x, y, z), node=yk, module='move_heads')
    for m, p in head_parts(): S.add(m, p.move(x, y, z), node=hd, module='move_heads')
BARS = [(-5.6, 4.7, 8.6, 9.2), (-9.4, 4.6, 8.2, 9.6), (-13.0, 4.5, 7.8, 10.2), (-16.4, 4.6, 7.6, 10.0)]
for b, (z, lo, hi, half) in enumerate(BARS):
    n = S.node(f'bar_{b}', axis=[0, lo, 0], amp=hi, pivot=(0, 0, z)); p = [truss((-half, 0, z), (half, 0, z), .34, .025, .55)]
    S.add('truss', join(p), node=n, module='move_bars')
    for x in (-half * .82, -half * .27, half * .27, half * .82): S.add('steel', rod((x, .17, z), (x, 9, z), .009, 4), node=n, module='move_bars'); S.add('black', box(.24, .3, .24, .02).move(x, .32, z), node=n, module='move_bars')
    for i in range(8): head((i - 3.5) * half * .25, -.62, z, n)
    for i in range(3 if b % 2 else 4): strobe((i - (1 if b % 2 else 1.5)) * half * .5, -.02, z + .20, 1.1, .17, 0, 22, n)
for i in range(8): head((i - 3.5) * 1.55 + (.4 if i > 3 else -.4), SY + .62, -16.75, '', True)      # row on the edge of the stage, points up
for sx in (-1, 1):
    S.add('truss', truss((sx * 10.2, 0, -3.1), (sx * 10.2, 6.4, -3.1), .3)); 
    for j in range(2): head(sx * 9.85, 2.2 + 2.6 * j, -3.0, '', True)
for k, (p, d) in enumerate((((0, 8.05, -20.6), (0, -.12, 1)), ((-6.2, 1.5, -17.4), (.18, .22, 1)), ((6.2, 1.5, -17.4), (-.18, .22, 1)), ((-12.6, 3.1, -7.6), (1, -.03, -.22)), ((12.6, 3.1, -7.6), (-1, -.03, -.22)))):
    S.node(f'laser_{k}', pivot=p, axis=d); S.add('black', box(.34, .22, .4, .02).move(*p)); 
# ------------------------------------------------------------------ the machine behind the desk: four arms, a lamp for a face
DZ = -18.0; Y = SY
t0 = S.node('dj_torso', pivot=(0, Y + 1.1, DZ)); hd = S.node('dj_head', 'dj_torso', (0, Y + 2.35, DZ + .05))
S.add('steel', join([cyl(.34, 1.0, 16, .04).move(0, Y, DZ), box(1.25, .62, .62, .12).move(0, Y + 1.85, DZ), box(.8, .5, .5, .1).move(0, Y + 1.38, DZ), cyl(.10, .3, 10).move(0, Y + 2.1, DZ + .02)]), node=t0)
S.add('copper', join([lathe([(.17, 0), (.17, .04), (.12, .05), (0, .05)], 16).turn(toward((0, 0, 1))).move(x, Y + 1.86, DZ + .30) for x in (-.32, .32)]), node=t0)
S.add('black', join([lathe([(0, -.24), (.18, -.24), (.31, -.10), (.33, .10), (.28, .18), (.26, .18), (.24, .12), (0, .10)], 18).turn(toward((0, 0, 1))).move(0, Y + 2.55, DZ + .10), lathe([(.21, -.06), (.23, 0), (.21, .06), (.10, .08)], 14).turn(toward((1, 0, 0))).move(.36, Y + 2.55, DZ), lathe([(.21, -.06), (.23, 0), (.21, .06), (.10, .08)], 14).turn(toward((-1, 0, 0))).move(-.36, Y + 2.55, DZ), rod((-.4, Y + 2.62, DZ), (0, Y + 2.98, DZ), .03), rod((.4, Y + 2.62, DZ), (0, Y + 2.98, DZ), .03)]), node=hd)
S.add('lamp', lathe([(.235, .115), (.12, .16), (0, .17)][::1], 18).turn(toward((0, 0, 1))).move(0, Y + 2.55, DZ + .10), node=hd, channel=channel('dj_eye'))
for n, sx, y, up in (('a', -1, 1.98, 0), ('b', 1, 1.98, 0), ('c', -1, 1.55, 0), ('d', 1, 1.55, 0)):
    p = V(sx * .72, Y + y, DZ + .05); q = V(sx * (1.15 if y > 1.7 else .95), Y + 1.45, DZ + .35); w = V(sx * (1.0 if y > 1.7 else .42), Y + 1.28, DZ + .95); a = S.node(f'dj_{n}1', 'dj_torso', p, phase=sx); f = S.node(f'dj_{n}2', f'dj_{n}1', q, phase=sx)
    S.add('steel', join([lathe([(0, -.12), (.12, -.1), (.15, 0), (.12, .1), (0, .12)], 12).move(*p), rod(p, q, .065, 10)]), node=a); S.add('steel', join([lathe([(0, -.09), (.1, 0), (0, .09)], 10).move(*q), rod(q, w, .05, 10), box(.16, .06, .2, .02).move(*w)]), node=f)
# ------------------------------------------------------------------ the crowd: rigid kinds, drawn as instances; origin on the floor, front +z
def tinted(p, c): return p, c
MOBS = {}
def mob(name, height, body, eyes, arm=None, shoulder=None, w=1., tints=None, radius=None):      # w below 0: only for the first rows
    k = f'live@{name}'
    for p in body: S.add('mob', p, k, sway=4)
    for p in eyes: S.add('eye', p, k, channel=1, sway=4)
    if arm:
        for sx in (-1, 1):
            for p in arm: q = p.copy(); q.P[:, 0] *= sx; q.N[:, 0] *= sx; q.I = q.I[:, ::-1] if sx < 0 else q.I; S.add('mob', q.move(sx * shoulder[0], 0, 0), k + '_arm', sway=4)
    MOBS[name] = dict(height=height, weight=w, shoulder=shoulder, arm=bool(arm), tints=tints or TINTS, radius=radius or height)
TINTS = [[.30, .31, .33], [.16, .17, .18], [.50, .50, .48], [.10, .10, .11], [.36, .30, .22], [.22, .25, .29], [.62, .60, .55], [.28, .14, .10]]
PAINT = [[.95, .62, .10], [.80, .20, .10], [.86, .84, .76], [.16, .42, .52], [.42, .46, .24], [.95, .40, .10], [.26, .28, .32], [.55, .62, .66], [.62, .30, .42]]      # the first rows are near enough to have a colour
Z = (0, 0, 1)
def lens(p): r = np.hypot(p.P[:, 0], p.P[:, 2]).max(); p.U = np.stack([.25 + .25 * p.P[:, 0] / r, .5 + .5 * p.P[:, 2] / r], 1); return p      # round lamps show the left half of the eye picture
def pane(w, h, d): p = box(w, h, d); p.U = np.stack([.75 + .5 * p.P[:, 0] / w, .5 - p.P[:, 1] / h], 1); return p                               # bars and windows the right half
def eye(r, x, y, z, n=10): return lens(lathe([(r, 0), (r * .7, r * .3), (0, r * .4)], n)).turn(toward(Z)).move(x, y, z)
def leg(x, h, r=.05): return [rod((x, .06, 0), (x, h, 0), r, 6), box(.16, .08, .28, .015).move(x, .04, .04)]
# 1 tin: a barrel on two short legs, one eye
mob('tin', 1.15, [lathe([(0, .30), (.24, .30), (.27, .34), (.27, .60), (.285, .61), (.285, .64), (.27, .65), (.27, .92), (.22, 1.04), (.10, 1.10), (0, 1.11)], 14), rod((.12, 1.05, 0), (.17, 1.32, -.03), .008, 4)] + leg(-.13, .32) + leg(.13, .32) + [lathe([(.13, -.03), (.13, .03), (.10, .04)], 12).turn(toward(Z)).move(0, .82, .255)], [eye(.06, 0, .82, .275)], [rod((0, 0, 0), (.05, .26, .02), .035, 6), rod((.05, .26, .02), (.02, .50, .10), .03, 6), box(.10, .12, .08, .02).move(.02, .55, .11)], (.31, .78), 3)
# 2 box: square worker with a visor
mob('box', 1.55, [box(.52, .58, .34, .05).move(0, 1.02, 0), box(.34, .22, .26, .03).move(0, .64, 0), cyl(.06, .1, 8).move(0, 1.3, 0), box(.30, .24, .28, .04).move(0, 1.49, .01), box(.20, .30, .08, .02).move(0, 1.05, -.2), box(.12, .10, .3).move(-.16, 1.62, 0).scale(.4, .5, .4).move(-.1, .85, 0)] + leg(-.13, .56, .065) + leg(.13, .56, .065), [pane(.22, .05, .02).move(0, 1.51, .155)], [box(.13, .16, .16, .03), rod((0, 0, 0), (.05, .30, .02), .05, 6), rod((.05, .30, .02), (0, .60, .08), .045, 6), box(.12, .14, .12, .02).move(0, .66, .09)], (.34, 1.24), 3)
# 3 lamp: tall and thin, a work lamp for a head
mob('lamp', 1.95, [rod((0, .5, 0), (0, 1.62, 0), .045, 8), box(.36, .30, .20, .04).move(0, 1.28, 0), cyl(.16, .10, 12).move(0, .48, 0), lathe([(0, -.16), (.07, -.16), (.10, -.08), (.19, .05), (.18, .07), (.15, .04)], 14).turn(toward((0, -.15, 1))).move(0, 1.76, .03)] + leg(-.10, .5, .035) + leg(.10, .5, .035), [lens(lathe([(.085, .045), (.05, .058), (0, .06)], 14)).turn(toward((0, -.15, 1))).move(0, 1.76, .03)], [rod((0, 0, 0), (.08, .38, 0), .028, 6), rod((.08, .38, 0), (.0, .78, .06), .024, 6), box(.05, .16, .05, .01).move(-.02, .85, .06), box(.05, .16, .05, .01).move(.05, .85, .06)], (.21, 1.38), 2)
# 4 loader: a heavy one, everybody makes room
mob('loader', 2.45, [box(1.05, .80, .72, .10).move(0, 1.62, 0), box(.70, .34, .54, .06).move(0, 1.08, 0), box(.46, .34, .40, .06).move(0, 2.18, .10), box(.70, .56, .26, .05).move(0, 1.70, -.44), rod((-.24, 1.9, -.5), (-.24, 2.5, -.5), .05, 8), rod((.24, 1.9, -.5), (.24, 2.5, -.5), .05, 8), box(.34, .95, .42, .06).move(-.30, .48, 0), box(.34, .95, .42, .06).move(.30, .48, 0), box(.42, .14, .62, .03).move(-.30, .07, .06), box(.42, .14, .62, .03).move(.30, .07, .06)], [eye(.06, -.10, 2.20, .30, 8), eye(.06, .10, 2.20, .30, 8)], [box(.30, .34, .40, .06), box(.20, .56, .24, .04).move(.06, .32, .03), box(.26, .56, .28, .05).move(.04, .82, .10), box(.30, .22, .30, .04).move(.04, 1.18, .12)], (.70, 1.80), .55, [[.24, .26, .30], [.20, .21, .23], [.40, .40, .39], [.12, .12, .13]])
# 5 tele: an old monitor on a body, its picture is its face
mob('tele', 1.5, [box(.40, .46, .28, .05).move(0, .86, 0), box(.50, .42, .40, .04).move(0, 1.32, -.02), box(.42, .34, .04, .015).move(0, 1.33, .19), rod((-.05, 1.52, 0), (-.20, 1.78, 0), .007, 4), rod((.05, 1.52, 0), (.17, 1.80, 0), .007, 4)] + leg(-.11, .64, .05) + leg(.11, .64, .05), [pane(.32, .035, .012).move(0, 1.28, .213), pane(.05, .09, .012).move(-.09, 1.39, .213), pane(.05, .09, .012).move(.09, 1.39, .213)], [rod((0, 0, 0), (.06, .28, .02), .04, 6), rod((.06, .28, .02), (0, .56, .10), .034, 6), box(.10, .12, .10, .02).move(0, .61, .11)], (.27, 1.0), 2)
# 6 crawler: low, on tracks, with a mast
mob('crawl', .85, [box(.16, .24, .62, .06).move(-.24, .13, 0), box(.16, .24, .62, .06).move(.24, .13, 0), box(.40, .22, .46, .04).move(0, .33, 0), rod((0, .42, -.05), (0, .78, -.05), .03, 6), box(.26, .15, .16, .03).move(0, .84, -.02)], [eye(.04, -.06, .85, .062, 8), eye(.04, .06, .85, .062, 8)], w=1.2)
# ---- the first rows: the same people, built for a close look. Round edges, cables, screens; six silhouettes
def lathed(prof, d, *at, n=14): return lathe(prof, n).turn(toward(d)).move(*at)
def driver(r, x, y, z): return [lathed([(r * 1.10, 0), (r * 1.10, .025), (r, .03), (r * .93, .0)], Z, x, y, z, n=14), lathed([(r * .93, .0), (r * .82, .022), (r * .74, .004), (r * .34, -.03), (r * .30, -.012), (0, .004)], Z, x, y, z, n=14)]
def screws(w, h, z, y=0.): return [box(.024, .024, .012, skip='z').move(sx * w, y + sy * h, z) for sx in (-1, 1) for sy in (-1, 1)]
def bent(a, b, c, r): return [rod(a, b, r, 6), lathe([(0, -r * 1.7), (r * 1.6, -r * .8), (r * 1.6, r * .8), (0, r * 1.7)], 6).move(*b), rod(b, c, r * .86, 6)]
def hand(x, y, z, s=1.): return [box(.11 * s, .10 * s, .08 * s, .022).move(x, y, z)] + [box(.026 * s, .11 * s, .032 * s).move(x + (k - 1) * .038 * s, y + .095 * s, z + .012) for k in range(3)] + [box(.028 * s, .075 * s, .03 * s).turn(rot(Z, -38)).move(x - .075 * s, y + .03 * s, z + .015)]
def boots(d, h, r=.055): return [q for s in (-1, 1) for q in (box(r * 1.8, h - .10, r * 1.8).move(s * d, (h + .10) / 2, 0), box(.17, .11, .30).move(s * d, .06, .045))]      # plain: the edge of the slab hides them in every fight
# drum: an oil drum with hoops, a porthole and a dome
mob('drum', 1.62, [lathe([(0, .42), (.29, .42), (.32, .45), (.32, .60), (.340, .615), (.340, .645), (.32, .66), (.32, .86), (.340, .875), (.340, .905), (.32, .92), (.32, 1.14), (.30, 1.20), (.22, 1.255), (.16, 1.27), (.15, 1.31), (0, 1.31)], 20), lathe([(.13, 1.30), (.21, 1.31), (.225, 1.36), (.215, 1.46), (.17, 1.555), (.09, 1.605), (0, 1.62)], 18), lathed([(.115, -.02), (.115, .035), (.095, .05), (.085, .03)], Z, 0, 1.43, .185), lathed([(.15, -.03), (.15, .02), (.125, .035), (.11, .012), (0, .010)], Z, -.02, .77, .315)] + [hose([(sx * .10, 1.30, -.12), (sx * .27, 1.36, -.20), (sx * .36, 1.18, -.16), (sx * .335, .98, -.06)], .022, 4, 3) for sx in (-1, 1)] + [rbox(.20, .15, .07, .02, 1).move(.0, 1.05, .315), rod((.13, 1.56, -.02), (.19, 1.90, -.05), .007, 6), lathe([(0, -.018), (.018, 0), (0, .018)], 8).move(.19, 1.90, -.05)] + boots(.15, .46), [eye(.082, 0, 1.43, .215, 20), pane(.13, .035, .012).move(0, 1.055, .355)], bent((0, 0, 0), (.07, .27, .02), (.03, .54, .10), .040) + hand(.03, .60, .11), (.35, 1.05), -1., PAINT)
# crt: a television with a round tube, bent aerials and a tape deck in the chest
mob('crt', 1.78, [rbox(.60, .50, .44, .09, 1).move(0, 1.50, -.02), rbox(.42, .36, .06, .03, 1).move(-.05, 1.50, .205), rbox(.46, .52, .30, .08, 1).move(0, .92, 0), rbox(.30, .16, .24, .05, 1).move(0, .62, 0), lathe([(.075, 0), (.092, .018), (.075, .036), (.092, .054), (.075, .072), (.092, .090), (.075, .108)], 10).move(0, 1.165, 0), rbox(.34, .20, .05, .02, 1).move(0, 1.0, .145), rbox(.28, .30, .10, .04, 1).move(0, .94, -.19)] + [lathed([(.026, 0), (.026, .02), (0, .026)], Z, .225, y, .20, n=8) for y in (1.62, 1.54)] + [lathed([(.04, 0), (.04, .012), (.012, .016), (0, .016)], Z, x, 1.0, .17, n=14) for x in (-.085, .085)] + screws(.20, .22, .150, .92) + [hose([(0, 1.74, -.05), (-.12, 1.90, -.06), (-.26, 2.02, -.04)], .008, 6), hose([(.02, 1.74, -.05), (.09, 1.93, -.06), (.22, 2.00, -.09)], .008, 6)] + [hose([(sx * .20, 1.32, -.2), (sx * .30, 1.20, -.24), (sx * .26, 1.02, -.20)], .018, 4, 3) for sx in (-1, 1)] + boots(.13, .58), [pane(.055, .10, .014).move(-.13, 1.555, .236), pane(.055, .10, .014).move(.03, 1.555, .236), pane(.20, .034, .014).move(-.05, 1.42, .236)] + [pane(.024, .03 + .05 * h, .010).move(-.10 + .04 * k, .845 + .025 * h, .152) for k, h in enumerate((1, 2, 1.4, .6, 1.7, .8))], bent((0, 0, 0), (.06, .29, .02), (.0, .57, .10), .042) + hand(.0, .64, .11), (.30, 1.10), -1.1, PAINT)
# spot: tall and thin, a stage lamp with barn doors on a spring
mob('spot', 2.0, [rbox(.40, .34, .24, .07, 1).move(0, 1.26, 0), rbox(.26, .16, .20, .05, 1).move(0, 1.0, 0), rod((0, .66, 0), (0, 1.0, 0), .05, 12), rbox(.24, .12, .20, .04, 1).move(0, .64, 0), hose([(.055 * np.cos(a), 1.42 + .013 * a, .055 * np.sin(a)) for a in np.arange(0, 12.7, 1.05)], .014, 4, 1), lathed([(0, -.26), (.10, -.26), (.13, -.20), (.13, -.10), (.165, -.06), (.165, .08), (.185, .085), (.185, .11), (.155, .11), (.145, .06)], (0, -.12, 1), 0, 1.74, .02, n=18)] + [lathed([(.138, z), (.150, z + .008), (.138, z + .016)], (0, -.12, 1), 0, 1.74, .02, n=20) for z in (-.19, -.16, -.13)] + [box(.30, .012, .15, .004).turn(rot((1, 0, 0), s * 28)).move(0, 1.74 + s * .20, .20) for s in (-1, 1)] + [box(.012, .26, .13, .004).turn(rot((0, 1, 0), -s * 28)).move(s * .20, 1.74, .19) for s in (-1, 1)] + driver(.085, 0, 1.27, .115) + [hose([(.05, 1.70, -.22), (.16, 1.60, -.30), (.20, 1.44, -.22), (.14, 1.30, -.13)], .016, 4, 3), hose([(-.05, 1.70, -.22), (-.13, 1.56, -.28), (-.12, 1.34, -.13)], .013, 4, 3)] + boots(.10, .64, .038), [lens(lathe([(.143, .062), (.10, .085), (0, .095)], 22)).turn(toward((0, -.12, 1))).move(0, 1.74, .02)], bent((0, 0, 0), (.08, .36, 0), (.0, .72, .06), .030) + hand(.0, .79, .07, .9), (.24, 1.36), -.8, PAINT)
# boom: the chest is a music box, the head wears earphones
mob('boom', 1.58, [rbox(.84, .50, .32, .09, 1).move(0, 1.0, 0), rbox(.26, .20, .04, .015, 1).move(0, 1.08, .155), rbox(.40, .18, .24, .05, 1).move(0, .68, 0), rbox(.30, .25, .27, .09, 1).move(0, 1.44, .02), rod((0, 1.24, 0), (0, 1.34, 0), .065, 12), hose([(-.19, 1.44, .02), (-.17, 1.58, .02), (0, 1.64, .02), (.17, 1.58, .02), (.19, 1.44, .02)], .020, 4, 3), hose([(-.30, 1.24, -.05), (-.28, 1.36, -.09), (0, 1.385, -.12), (.28, 1.36, -.09), (.30, 1.24, -.05)], .022, 4, 3)] + [lathed([(0, -.05), (.085, -.05), (.10, -.02), (.10, .03), (.07, .05), (0, .05)], (sx, 0, 0), sx * .185, 1.43, .02, n=18) for sx in (-1, 1)] + driver(.145, -.26, .97, .155) + driver(.145, .26, .97, .155) + screws(.37, .20, .158, 1.0) + [rbox(.030, .022, .03, .008, 1).move(-.09 + .036 * k, .925, .165) for k in range(6)] + boots(.16, .60, .06), [pane(.20, .055, .012).move(0, 1.46, .158), pane(.19, .05, .010).move(0, 1.115, .178)], bent((0, 0, 0), (.06, .27, .03), (.02, .53, .12), .050) + hand(.02, .60, .13, 1.15), (.47, 1.14), -1., PAINT)
# dish: a round belly and a radar dish that listens to the wall
mob('dish', 1.70, [lathe([(0, .50), (.16, .52), (.29, .62), (.35, .78), (.35, .90), (.28, 1.06), (.16, 1.15), (.10, 1.17), (0, 1.17)], 20), lathe([(.345, .80), (.372, .805), (.372, .875), (.345, .88)], 20), hose([(0, 1.14, -.02), (0, 1.25, -.05), (0, 1.36, -.06)], .04, 8, 3), lathed([(0, -.075), (.12, -.045), (.22, .015), (.275, .075), (.29, .08), (.285, .055), (.225, -.012), (.12, -.07), (0, -.10)][::-1], (0, .12, 1), 0, 1.50, .02, n=20), rbox(.14, .12, .12, .03, 1).move(0, 1.42, -.08), lathed([(.10, 0), (.10, .03), (.08, .04), (.07, .02)], Z, 0, .90, .335)] + [rod((np.cos(a) * .24, 1.50 + np.sin(a) * .24, .08), (0, 1.52, .24), .008, 6) for a in (np.pi / 2, np.pi * 7 / 6, np.pi * 11 / 6)] + [hose([(sx * .05, 1.36, -.12), (sx * .20, 1.30, -.24), (sx * .26, 1.10, -.22), (sx * .24, .96, -.24)], .018, 4, 3) for sx in (-1, 1)] + boots(.15, .54), [eye(.052, 0, 1.52, .225, 16), eye(.066, 0, .90, .350, 16)], bent((0, 0, 0), (.08, .25, .02), (.03, .50, .10), .038) + hand(.03, .57, .11), (.33, 1.0), -.8, PAINT)
# rigger: a stagehand, helmet with a slit, shoulder pads, a coil of cable on the back
mob('rigger', 1.76, [rbox(.50, .50, .34, .12, 1).move(0, 1.10, 0), rbox(.36, .18, .28, .06, 1).move(0, .79, 0), rbox(.42, .05, .32, .02, 1).move(0, .875, 0), lathe([(.13, 1.40), (.17, 1.41), (.185, 1.47), (.18, 1.58), (.145, 1.68), (.08, 1.735), (0, 1.75)], 18), lathed([(.188, -.045), (.205, -.04), (.205, .04), (.188, .045)], (0, 1, 0), 0, 1.55, 0, n=18), rod((0, 1.32, 0), (0, 1.42, 0), .08, 12), rbox(.10, .07, .16, .02, 1).move(0, 1.71, .06)] + [lathe([(0, .10), (.10, .08), (.155, .0), (.165, -.10), (.15, -.12)][::-1], 18).turn(rot(Z, -sx * 24)).move(sx * .30, 1.33, 0) for sx in (-1, 1)] + [lathed([(.15 + .028 * np.cos(t), .028 * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 7)], Z, 0, 1.12, -.205 - .045 * k, n=14) for k in range(2)] + [rbox(.13, .16, .05, .02, 1).move(-.12, 1.16, .17), rbox(.12, .09, .045, .015, 1).move(.12, 1.19, .17), hose([(.13, 1.12, .19), (.17, 1.0, .20), (.12, .90, .17)], .012, 6)] + screws(.19, .19, .163, 1.10) + boots(.14, .72, .065), [pane(.24, .042, .02).move(0, 1.55, .196), pane(.07, .03, .012).move(-.12, 1.20, .198)], bent((0, 0, 0), (.06, .30, .02), (.01, .59, .09), .050) + hand(.01, .66, .10, 1.1), (.36, 1.30), -1.1, PAINT)
for k, (c, h, d, watch) in enumerate((((0, PIT, -9.9), (12.4, 0, 5.7), .86, .72), ((-16.0, 3.42, -13.4), (1.2, 0, 8.6), 1.5, 1.), ((16.0, 3.42, -13.4), (1.2, 0, 8.6), 1.5, 1.))): S.node(f'crowd_{k}', pivot=c, axis=h, amp=d, phase=watch)
kinds = []
for n, m in MOBS.items():
    kinds.append(dict(name=n, module=f'live@{n}', length=m['height'], radius=m['radius'], weight=m['weight'], speed=(m['shoulder'] or (0, 0))[1], lights=0, tints=[[round(c * (.42 if m['weight'] < 0 else .33), 3) for c in t] for t in m['tints']]))
    if m['arm']: kinds.append(dict(name=n + '_arm', module=f'live@{n}_arm', length=m['height'], radius=m['radius'], weight=0, speed=m['shoulder'][1], lights=1))
for (mod, lm, mat), ps in S.parts.items():        # metres to tiles
    for p, _ in ps: p.U = p.U / dict(concrete=2.4, mob=.8).get(mat, 1.)
def life(): return dict(note='written by hall.py', seed=5, wind=[0, 0, 0], rain=0, windows=dict(period=75, lit=1), street=dict(color=[0, 0, 0], below=-1e9), sky=0, prewarm=0, nodes=S.nodes, channels=channels, kinds=kinds, groups=[])
if __name__ == '__main__':
    S.write(f'{out}/overdrive.glb'); json.dump(life(), open(f'{out}/life.json', 'w'), indent=1)
    t = S.triangles(); print(sum(t.values()), 'triangles', {k: v for k, v in sorted(t.items(), key=lambda q: -q[1])}, len(S.nodes), 'nodes', len(channels), 'channels', len(S.parts), 'parts')
