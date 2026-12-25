#!/usr/bin/env python3
"""Path traced light for the hall, without Blender: numba, all cores, minutes.      bake.py OUT_DIR [spp=96] [tex=DIR] [scale=1]
Four light groups are traced at once, each in white at one steady level; the light show gives them colour and level while the game runs:
  back   picture wall and lamps beside it     top   lamps on the trusses     left, right   tubes and washes on the pillars
Writes overdrive.glb (with lightmap uv), overdrive_lm<k>.exr (only the faint light that never goes out), overdrive_share.png (the groups, square
root coded, layers below each other), overdrive_sh.bin and overdrive_share.bin (probes), overdrive_refl0.exr (what metal mirrors), arena.json, life.json."""
import json, os, sys, time
import numba as nb, numpy as np
from PIL import Image
opt = dict(a.split('=', 1) for a in sys.argv[2:]); out = sys.argv[1]; SPP = int(opt.get('spp', 96)); K = float(opt.get('scale', 1)); sys.argv = sys.argv[:1] + [out] + [a for a in sys.argv[2:] if a.startswith(('tex=', 'wet='))]
import hall, draft_light as D
from exr import write
from geo import Part, join
S = hall.S; T0 = time.time(); log = lambda *a: print(f'{time.time() - T0:6.1f} s', *a, flush=True); SIZE = 1024
ALB = dict(floor=.13, concrete=.17, steel=.09, truss=.35, black=.022, cone=.03, copper=.5, lamp=.3, led=.02, ring=.02, tube=.05, mob=.1, eye=.1, cable=.03, case=.12, poster=.2)
# ---------------------------------------------------------------- triangles
def soup(keep):
    P, A = [], []
    for (mod, lm, mat), ps in S.parts.items():
        if not keep(mod): continue
        q = join([p for p, _ in ps]); life = np.concatenate([l for _, l in ps]); pos = q.P.copy()
        if mod == 'move_bars' or mod == 'move_heads':
            for i, n in enumerate(S.nodes):          # trusses at two fifths of their way, as the show starts
                r = n if n['name'].startswith('bar_') else next((m for m in S.nodes if m['name'] == n.get('parent')), None)
                if r is not None and r['name'].startswith('bar_'): pos[life[:, 0] == i + 1, 1] += r['axis'][1] + (r['amp'] - r['axis'][1]) * .4
        P.append(pos[q.I]); A.append(np.full(len(q.I), ALB[mat]))
    return np.concatenate(P).astype('f4'), np.concatenate(A).astype('f4')
TRI, ALBEDO = soup(lambda m: not m.startswith('live@'))
def build(tri, leaf=4):
    c = tri.mean(1); order = np.arange(len(tri)); lo, hi = tri.min(1), tri.max(1); box, link = [], []
    def node(a, b):
        i = len(link); box.append(np.concatenate([lo[order[a:b]].min(0), hi[order[a:b]].max(0)])); link.append([0, 0])
        if b - a <= leaf: link[i] = [a, b - a]; return i
        q = c[order[a:b]]; ax = np.ptp(q, 0).argmax(); m = (b - a) // 2; order[a:b] = order[a:b][np.argpartition(q[:, ax], m)]; node(a, a + m); r = node(a + m, b); link[i] = [r, -1]; return i
    sys.setrecursionlimit(10000); node(0, len(tri)); return np.array(box, 'f4'), np.array(link, 'i4'), order
BOX, LINK, ORD = build(TRI); TRI, ALBEDO = TRI[ORD], ALBEDO[ORD]; V0, E1, E2 = TRI[:, 0].copy(), TRI[:, 1] - TRI[:, 0], TRI[:, 2] - TRI[:, 0]; NRM = np.cross(E1, E2); NRM /= np.linalg.norm(NRM, axis=1, keepdims=True) + 1e-12; NRM = NRM.astype('f4'); log(len(TRI), 'triangles', len(LINK), 'nodes')
FM = dict(fastmath=True, cache=True)
@nb.njit(**FM)
def trace(ox, oy, oz, dx, dy, dz, tmax, any_, V0, E1, E2, BOX, LINK):
    ix, iy, iz = 1 / (dx if abs(dx) > 1e-9 else 1e-9), 1 / (dy if abs(dy) > 1e-9 else 1e-9), 1 / (dz if abs(dz) > 1e-9 else 1e-9); st = np.empty(64, np.int32); n = 1; st[0] = 0; best = -1
    while n:
        n -= 1; i = st[n]; b = BOX[i]
        a, c = (b[0] - ox) * ix, (b[3] - ox) * ix; t0, t1 = min(a, c), max(a, c); a, c = (b[1] - oy) * iy, (b[4] - oy) * iy; t0, t1 = max(t0, min(a, c)), min(t1, max(a, c)); a, c = (b[2] - oz) * iz, (b[5] - oz) * iz; t0, t1 = max(t0, min(a, c)), min(t1, max(a, c))
        if t1 < max(t0, 0) or t0 > tmax: continue
        if LINK[i, 1] < 0: st[n] = i + 1; st[n + 1] = LINK[i, 0]; n += 2; continue
        for k in range(LINK[i, 0], LINK[i, 0] + LINK[i, 1]):
            e, f, v = E1[k], E2[k], V0[k]; px, py, pz = dy * f[2] - dz * f[1], dz * f[0] - dx * f[2], dx * f[1] - dy * f[0]; det = e[0] * px + e[1] * py + e[2] * pz
            if abs(det) < 1e-12: continue
            q = 1 / det; sx, sy, sz = ox - v[0], oy - v[1], oz - v[2]; u = (sx * px + sy * py + sz * pz) * q
            if u < 0 or u > 1: continue
            rx, ry, rz = sy * e[2] - sz * e[1], sz * e[0] - sx * e[2], sx * e[1] - sy * e[0]; w = (dx * rx + dy * ry + dz * rz) * q
            if w < 0 or u + w > 1: continue
            t = (f[0] * rx + f[1] * ry + f[2] * rz) * q
            if 1e-4 < t < tmax:
                tmax = t; best = k
                if any_: return best, t
    return best, tmax
# ------------------------------------------------------------------- lamps: middle, half edges, normal, group, strength
L = []
def lamp(g, c, u, v, n, e): L.append([*c, *u, *v, *n, g, e])
x0, x1, y0, y1, z = hall.WALL
for i in range(4):
    for j in range(2): lamp(0, (x0 + (i + .5) * 3, y0 + (j + .5) * (y1 - y0) / 2, z + .05), (1.5, 0, 0), (0, (y1 - y0) / 4, 0), (0, 0, 1), .5)
for s in hall.strobes:
    p, d, (w, h) = np.array(s['pos'], 'f8'), np.array(s['dir'], 'f8'), s['size']; r = np.cross((0, 1, 0), d); r /= np.linalg.norm(r); u = np.cross(d, r)
    if s['node']: b = next(n for n in S.nodes if n['name'] == s['node']); p[1] += b['axis'][1] + (b['amp'] - b['axis'][1]) * .4
    lamp(1 if s['node'] else 0, p + d * .03, r * w / 2, u * h / 2, d, 12)
for x, z in hall.PILLARS:
    g = 2 if x < 0 else 3
    for q in (-1, 1): lamp(g, (x + q * .28, 3.0, z + .60), (.05, 0, 0), (0, 2.8, 0), (0, 0, 1), 14)
    lamp(g, (x - np.sign(x) * .55, 6.6, z), (0, 0, .35), (0, .25, 0), (-np.sign(x) * .8, -.6, 0), 16)       # washes high on the pillars, towards the middle
for sx in (-1, 1): lamp(2 if sx < 0 else 3, (sx * 10.0, 6.2, -3.1), (.3, 0, 0), (0, .2, .2), (-sx * .75, -.6, .3), 22)
LAMP = np.array(L, 'f8'); LAMP[:, 9:12] /= np.linalg.norm(LAMP[:, 9:12], axis=1, keepdims=True); AREA = 4 * np.linalg.norm(np.cross(LAMP[:, 3:6], LAMP[:, 6:9]), axis=1); PICK = [np.nonzero(LAMP[:, 12] == g)[0] for g in range(4)]; CDF = np.zeros((4, len(L))); 
for g in range(4): w = np.where(LAMP[:, 12] == g, AREA * LAMP[:, 13], 0); CDF[g] = np.cumsum(w) / w.sum()
POWER = np.array([(AREA * LAMP[:, 13])[LAMP[:, 12] == g].sum() for g in range(4)])
@nb.njit(**FM)
def direct(px, py, pz, nx, ny, nz, o, w, LAMP, CDF, POWER, V0, E1, E2, BOX, LINK):      # adds irradiance / pi of every group from one point of one of its lamps
    for g in range(4):
        r = np.random.random(); k = np.searchsorted(CDF[g], r); q = LAMP[min(k, len(LAMP) - 1)]; a, b = np.random.random() * 2 - 1, np.random.random() * 2 - 1
        dx, dy, dz = q[0] + a * q[3] + b * q[6] - px, q[1] + a * q[4] + b * q[7] - py, q[2] + a * q[5] + b * q[8] - pz; d2 = dx * dx + dy * dy + dz * dz + 1e-6; d = np.sqrt(d2); dx /= d; dy /= d; dz /= d
        c0, c1 = nx * dx + ny * dy + nz * dz, -(q[9] * dx + q[10] * dy + q[11] * dz)
        if c0 <= 0 or c1 <= 0: continue
        if trace(px, py, pz, dx, dy, dz, d - .08, True, V0, E1, E2, BOX, LINK)[0] < 0: o[g] += w * min(c0 * c1 * POWER[g] / (np.pi * d2), 60.)
@nb.njit(**FM)
def cosine(nx, ny, nz):
    while True:
        x, y, z = np.random.random() * 2 - 1, np.random.random() * 2 - 1, np.random.random() * 2 - 1; r = x * x + y * y + z * z
        if .001 < r < 1: break
    r = 1 / np.sqrt(r); x, y, z = x * r + nx * 1.0001, y * r + ny * 1.0001, z * r + nz * 1.0001; r = 1 / np.sqrt(x * x + y * y + z * z); return x * r, y * r, z * r
@nb.njit(**FM)
def follow(px, py, pz, dx, dy, dz, o, w, LAMP, CDF, POWER, V0, E1, E2, BOX, LINK, NRM, ALB):   # radiance arriving along -d from surfaces (lamps are sampled directly); returns length of the first ray
    first = 1e9
    for b in range(3):
        k, t = trace(px, py, pz, dx, dy, dz, 1e9, False, V0, E1, E2, BOX, LINK)
        if b == 0: first = t
        if k < 0: break
        n = NRM[k]; s = -1. if n[0] * dx + n[1] * dy + n[2] * dz > 0 else 1.; nx, ny, nz = n[0] * s, n[1] * s, n[2] * s; px += dx * t + nx * 2e-3; py += dy * t + ny * 2e-3; pz += dz * t + nz * 2e-3; w *= ALB[k]
        direct(px, py, pz, nx, ny, nz, o, w, LAMP, CDF, POWER, V0, E1, E2, BOX, LINK); dx, dy, dz = cosine(nx, ny, nz)
    return first
@nb.njit(parallel=True, **FM)
def texels(P, N, spp, LAMP, CDF, POWER, V0, E1, E2, BOX, LINK, NRM, ALB):
    out = np.zeros((len(P), 5))
    for i in nb.prange(len(P)):
        o = np.zeros(4); open_ = 0.; px, py, pz = P[i, 0] + N[i, 0] * 4e-3, P[i, 1] + N[i, 1] * 4e-3, P[i, 2] + N[i, 2] * 4e-3
        for s in range(spp):
            direct(px, py, pz, N[i, 0], N[i, 1], N[i, 2], o, 1., LAMP, CDF, POWER, V0, E1, E2, BOX, LINK)
            if s % 2 == 0: dx, dy, dz = cosine(N[i, 0], N[i, 1], N[i, 2]); t = follow(px, py, pz, dx, dy, dz, o, 2., LAMP, CDF, POWER, V0, E1, E2, BOX, LINK, NRM, ALB); open_ += min(t / 3., 1.) * 2
        for g in range(4): out[i, g] = o[g] / spp
        out[i, 4] = open_ / spp
    return out
@nb.njit(parallel=True, **FM)
def probes(P, spp, LAMP, CDF, POWER, V0, E1, E2, BOX, LINK, NRM, ALB):      # L0 = mean radiance, L1 = first moment, per group
    out = np.zeros((len(P), 5, 4))
    for i in nb.prange(len(P)):
        for s in range(spp):
            z = np.random.random() * 2 - 1; a = np.random.random() * 2 * np.pi; r = np.sqrt(1 - z * z); d = (r * np.cos(a), z, r * np.sin(a)); o = np.zeros(4); t = follow(P[i, 0], P[i, 1], P[i, 2], d[0], d[1], d[2], o, 1., LAMP, CDF, POWER, V0, E1, E2, BOX, LINK, NRM, ALB); e = min(t / 3., 1.)
            for g in range(5):
                v = o[g] if g < 4 else e; out[i, g, 0] += v / spp
                for c in range(3): out[i, g, 1 + c] += v * d[c] / spp
            for g in range(4):          # lamps
                q = LAMP[min(np.searchsorted(CDF[g], np.random.random()), len(LAMP) - 1)]; a, b = np.random.random() * 2 - 1, np.random.random() * 2 - 1; dx, dy, dz = q[0] + a * q[3] + b * q[6] - P[i, 0], q[1] + a * q[4] + b * q[7] - P[i, 1], q[2] + a * q[5] + b * q[8] - P[i, 2]; d2 = dx * dx + dy * dy + dz * dz + .3; r = np.sqrt(d2); dx /= r; dy /= r; dz /= r; c1 = -(q[9] * dx + q[10] * dy + q[11] * dz)
                if c1 > 0 and trace(P[i, 0], P[i, 1], P[i, 2], dx, dy, dz, r - .1, True, V0, E1, E2, BOX, LINK)[0] < 0:
                    v = c1 * POWER[g] / (4 * np.pi * d2) / spp; out[i, g, 0] += v; out[i, g, 1] += v * dx; out[i, g, 2] += v * dy; out[i, g, 3] += v * dz
    return out
@nb.njit(parallel=True, **FM)
def picture(D_, eye, spp, level, LAMP, CDF, POWER, V0, E1, E2, BOX, LINK, NRM, ALB):
    out = np.zeros(len(D_))
    for i in nb.prange(len(D_)):
        d = D_[i]; o = np.zeros(4)
        for s in range(spp): follow(eye[0], eye[1], eye[2], d[0], d[1], d[2], o, 1. / spp, LAMP, CDF, POWER, V0, E1, E2, BOX, LINK, NRM, ALB)
        t = trace(eye[0], eye[1], eye[2], d[0], d[1], d[2], 1e9, False, V0, E1, E2, BOX, LINK)[1]; v = 0.
        for g in range(4): v += o[g] * level[g]
        for k in range(len(LAMP)):
            q = LAMP[k]; den = d[0] * q[9] + d[1] * q[10] + d[2] * q[11]
            if den >= -1e-4: continue
            s_ = ((q[0] - eye[0]) * q[9] + (q[1] - eye[1]) * q[10] + (q[2] - eye[2]) * q[11]) / den
            if s_ <= 0 or s_ > t + .3: continue
            hx, hy, hz = eye[0] + d[0] * s_ - q[0], eye[1] + d[1] * s_ - q[1], eye[2] + d[2] * s_ - q[2]; uu, vv = q[3] ** 2 + q[4] ** 2 + q[5] ** 2, q[6] ** 2 + q[7] ** 2 + q[8] ** 2; a, b = (hx * q[3] + hy * q[4] + hz * q[5]) / uu, (hx * q[6] + hy * q[7] + hz * q[8]) / vv
            if abs(a) < 1 and abs(b) < 1: v += q[13] * level[int(q[12])] * (.05 if k < 8 else 1.)      # the picture wall is mostly black
        out[i] = v
    return out
ARG = (LAMP, CDF, POWER, V0, E1, E2, BOX, LINK, NRM, ALBEDO)
# ------------------------------------------------------- lightmap charts: every flat face of the large parts gets its own rectangle
MAPPED = {'floor': (0, 40.), 'concrete': (1, 15.), 'steel': (1, 13.), 'black': (1, 17.)}
new = {}; charts = []
for (mod, lm, mat), ps in S.parts.items():
    if mod != 'static' or mat not in MAPPED: new[(mod, lm, mat)] = ps; continue
    for p, l in ps:
        tri_n = p.N[p.I]; flat = np.abs(tri_n).max(2).min(1) > .999; plane = np.where(flat, (np.round(tri_n[:, 0], 0) @ (1, 10, 100)) * 1e3 + np.round((p.P[p.I[:, 0]] * tri_n[:, 0]).sum(1), 2), 1e9); rest = np.ones(len(p.I), bool)
        for v in np.unique(plane[flat]):
            f = plane == v; i, inv = np.unique(p.I[f], return_inverse=True); size = np.sort(np.ptp(p.P[i], 0))
            if size[1] < .34 or size[2] < .6: continue
            rest &= ~f; q = Part(p.P[i], p.N[i], p.U[i], inv.reshape(-1, 3)); layer, k = MAPPED[mat]; ny = q.N[0, 1]
            if mat == 'concrete' and q.P[:, 1].max() < .1 and abs(ny) > .9: layer, k = 0, 15.
            if q.P[:, 1].min() > 9 or q.P[:, 2].min() > 8 or (size[0] < .01 and q.P[:, 2].mean() < -23): k = 6.
            new.setdefault((mod, layer, mat), []).append((q, l[i])); charts.append((layer, k * K, q, np.arange(len(i))))
        if rest.any(): i, inv = np.unique(p.I[rest], return_inverse=True); new.setdefault((mod, -1, mat), []).append((Part(p.P[i], p.N[i], p.U[i], inv.reshape(-1, 3)), l[i]))
S.parts = new; UV = {}; rects = [[], []]
for q, (layer, k, p, i) in enumerate(charts):
    ax = int(np.abs(p.N[i[0]]).argmax()); u, v = [(2, 1), (0, 2), (0, 1)][ax]; a = p.P[i][:, [u, v]]; lo, hi = a.min(0), a.max(0); wh = np.maximum(np.ceil((hi - lo) * k), 1).astype(int) + 1; rects[layer].append([q, wh[0], wh[1], lo, hi, (u, v)])
def pack(r, size):          # shelves, highest first
    r.sort(key=lambda q: -q[2]); x = y = h = 0; at = {}
    for q in r:
        w, g = q[1] + 3, q[2] + 3
        if x + w > size: x, y, h = 0, y + h, 0
        if y + g > size: return None
        at[q[0]] = (x + 1, y + 1); x += w; h = max(h, g)
    return at
P_, N_, W_ = [], [], []
for layer in range(2):
    at = pack(rects[layer], SIZE)
    if at is None: sys.exit(f'layer {layer} does not fit: {sum((r[1] + 3) * (r[2] + 3) for r in rects[layer]) / SIZE ** 2:.2f} of the map')
    log('layer', layer, len(rects[layer]), 'charts', f'{sum((r[1] + 3) * (r[2] + 3) for r in rects[layer]) / SIZE ** 2:.2f} of the map')
    for q, w, h, lo, hi, (u, v) in rects[layer]:
        _, k, p, i = charts[q]; x, y = at[q]; c = getattr(p, 'L', None)
        if c is None: c = p.L = np.zeros((len(p.P), 2))
        ext = np.maximum(hi - lo, 1e-6); c[i] = ((p.P[i][:, [u, v]] - lo) / ext * (w - 1, h - 1) + (x + .5, y + .5)) / SIZE      # corners lie on the middle of the outer texels
        s, t = np.meshgrid(np.arange(-1, w + 1), np.arange(-1, h + 1)); a = np.clip(np.stack([s.ravel() / max(w - 1, 1), t.ravel() / max(h - 1, 1)], 1), .002, .998) * ext + lo; X = np.zeros((len(a), 3)); X[:, u], X[:, v] = a[:, 0], a[:, 1]; ax = 3 - u - v; X[:, ax] = p.P[i[0], ax]
        P_.append(X); N_.append(np.repeat(np.round(p.N[i[0]])[None], len(a), 0)); W_.append(np.stack([np.full(len(a), layer), (y + t).ravel(), (x + s).ravel()], 1))
UV = {k: np.concatenate([p.L for p, _ in ps]) for k, ps in S.parts.items() if k[1] >= 0}
P_, N_, W_ = np.concatenate(P_), np.concatenate(N_), np.concatenate(W_).astype(int)
hall_z = hall.FZ
if __name__ == '__main__':
    ref = ('back', 'top', 'left', 'right')
    if opt.get('reuse'): sc = json.load(open(f'{out}/life.json'))['shares']['scale']      # only geometry data, materials, numbers changed: keep the traced light
    else:
        log(len(P_), 'texels'); val = texels(P_, N_, SPP, *ARG); log('traced')
        g = D.g; sh = probes(g, SPP * 8, *ARG); log('probes')
        ref = {'back': .66, 'top': 1.23, 'left': 1., 'right': 1.}; near = (np.abs(g[:, 0]) < 4) & (g[:, 1] > .3) & (g[:, 1] < 2.6) & (np.abs(g[:, 2]) < 1.6); norm_ = np.array([ref[n] / sh[near, k, 0].mean() for k, n in enumerate(ref)]); log('level of the groups', norm_.round(3))
        maps = np.zeros((2, SIZE, SIZE, 5)); maps[W_[:, 0], W_[:, 1], W_[:, 2]] = val; maps[..., :4] *= norm_
        # noise: average over close neighbours of the same chart, by similar light (cross bilateral on the sum of the groups)
        own = np.zeros((2, SIZE, SIZE), 'i4'); n0 = 0
        ids = np.concatenate([np.full((r[1] + 2) * (r[2] + 2), r[0] + 1) for lay in range(2) for r in rects[lay]]); own[W_[:, 0], W_[:, 1], W_[:, 2]] = ids
        acc, wgt = maps.copy(), np.ones(maps.shape[:3])[..., None]
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                if dx or dy:
                    m = np.roll(maps, (dy, dx), (1, 2)); same = np.roll(own, (dy, dx), (1, 2)) == own; a, b = maps.sum(-1), m.sum(-1); w = same * np.exp(-((a - b) / (.12 * (a + b) + .01)) ** 2 - (dx * dx + dy * dy) / 5.); acc += m * w[..., None]; wgt = wgt + w[..., None]
        maps = acc / wgt; sc = float(np.percentile(maps[..., :4][own > 0], 99.9)); share = np.concatenate([maps[0, ..., :4], maps[1, ..., :4]], 0); Image.fromarray((np.sqrt(np.clip(share / sc, 0, 1)) * 255 + .5).astype('u1'), 'RGBA').save(f'{out}/overdrive_share.png')
        faint = np.array((.0125, .0135, .0155)); 
        for k in range(2): write(f'{out}/overdrive_lm{k}.exr', (maps[k, ..., 4:] * faint).astype('f4'))
        base = sh[:, 4, :, None] * faint; base[:, 0] = np.maximum(base[:, 0], .3 * faint); base.astype('<f4').tofile(f'{out}/overdrive_sh.bin'); np.concatenate([(sh[:, k] * norm_[k]).ravel() for k in range(4)]).astype('<f4').tofile(f'{out}/overdrive_share.bin')
        H, W = 384, 768; v, u = np.mgrid[0:H, 0:W]; az = ((u + .5) / W - .5) * 2 * np.pi; el = np.pi / 2 - (v + .5) / H * np.pi; dirs = np.stack([np.sin(az) * np.cos(el), np.sin(el), -np.cos(az) * np.cos(el)], -1).reshape(-1, 3)
        pic = picture(dirs, np.array((0, 1.4, 1.)), max(8, SPP // 3), norm_ * np.array((.45, .30, .35, .35)), *ARG).reshape(H, W); a, b, c = D.rect((-4.4, 7.2, 6.2), (0, .9, 0), 1., .8, [1, 1, 1]), None, None
        pic = np.repeat(np.minimum(pic, 14)[..., None], 3, -1) * (.97, 1., 1.03); write(f'{out}/overdrive_refl0.exr', pic.astype('f4')); Image.fromarray((np.clip(pic / 1.5, 0, 1) ** (1 / 2.2) * 255).astype('u1')).save(f'{out}/look_refl.png')
        Image.fromarray((np.clip(maps[..., :3].reshape(2 * SIZE, SIZE, 3) / 3, 0, 1) ** (1 / 2.2) * 255).astype('u1')).save(f'{out}/look_lm.png'); log('reflection')
    S.write(f'{out}/overdrive.glb', UV); life = hall.life(); life['groups'] = [dict(name=n, color=[1, 1, 1], scale=1, slot=[k, k]) for k, n in enumerate(ref)]; life['shares'] = dict(map='overdrive_share.png', scale=round(sc, 4), probes='overdrive_share.bin'); json.dump(life, open(f'{out}/life.json', 'w'), indent=1)
    j = D.arena(); j['lightmaps'] = ['overdrive_lm0.exr', 'overdrive_lm1.exr']; json.dump(j, open(f'{out}/arena.json', 'w'), indent=1); log('done, share scale', round(sc, 3))
