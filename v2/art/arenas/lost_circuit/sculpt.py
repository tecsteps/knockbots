"""A sculptor's tools without a sculpting program: distance fields on a grid, carved, weathered, and turned into triangles.   needs numpy, numba"""
import math
import numpy as np
try: from numba import njit, prange
except ImportError:      # inside Blender: only a few points are asked for there
    prange = range
    def njit(f=None, **k): return f if f else (lambda q: q)

A = lambda *p: np.array(p, 'f4')
_r = np.random.default_rng(12); _N = _r.random((64, 64, 64), 'f4')


@njit(parallel=True, fastmath=True, cache=True)
def _noise(V, P):
    n = V.shape[0]; o = np.empty(len(P), np.float32)
    for q in prange(len(P)):
        x, y, z = P[q, 0], P[q, 1], P[q, 2]; i, j, k = math.floor(x), math.floor(y), math.floor(z); a, b, c = x - i, y - j, z - k; a = a * a * (3 - 2 * a); b = b * b * (3 - 2 * b); c = c * c * (3 - 2 * c); s = 0.
        for d in range(2):
            for e in range(2):
                for f in range(2): s += V[(i + d) % n, (j + e) % n, (k + f) % n] * (a if d else 1 - a) * (b if e else 1 - b) * (c if f else 1 - c)
        o[q] = s * 2 - 1
    return o


def noise(P, f=1.0, o=1, k=0.0):
    """Value noise in octaves, about -1..1; f = structures per metre."""
    s, a, t = 0, 1.0, 0
    for i in range(o): s = s + a * _noise(_N, (P * f * 2.03 ** i + 7.7 * k + 3.1 * i).astype('f4')); t += a; a *= .5
    return s / t


@njit(parallel=True, fastmath=True, cache=True)
def _cells(P):
    o = np.empty((len(P), 2), np.float32)      # distance to the border between two stones of a crazy pattern, and which stone
    for q in prange(len(P)):
        x, y, z = P[q, 0], P[q, 1], P[q, 2]; i, j, k = math.floor(x), math.floor(y), math.floor(z); a = b = 9.; w = 0.
        for d in range(-1, 2):
            for e in range(-1, 2):
                for f in range(-1, 2):
                    I, J, K = i + d, j + e, k + f; h = math.sin(I * 127.1 + J * 311.7 + K * 74.7) * 43758.55; h -= math.floor(h); g = math.sin(I * 269.5 + J * 183.3 + K * 246.1) * 43758.55; g -= math.floor(g); l = math.sin(I * 113.5 + J * 271.9 + K * 124.6) * 43758.55; l -= math.floor(l)
                    t = math.sqrt((I + h - x) ** 2 + (J + g - y) ** 2 + (K + l - z) ** 2)
                    if t < a: b = a; a = t; w = h
                    elif t < b: b = t
        o[q, 0] = b - a; o[q, 1] = w
    return o


def cells(P, f=1.0): c = _cells((P * f).astype('f4')); return c[:, 0] / f, c[:, 1]
def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)
def smax(a, b, k): return -smin(-a, -b, k)
def step(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def frame(right, up):      # 3 x 3, rows = own axes
    r = A(*right); r = r / np.linalg.norm(r); u = A(*up); u = u - r * (u @ r); u = u / np.linalg.norm(u); return np.stack([r, u, np.cross(r, u)])
def turn(rx=0, ry=0, rz=0):
    a, b, c = map(math.radians, (rx, ry, rz)); X = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]]); Y = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]]); Z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]]); return (Z @ Y @ X).astype('f4')


def ell(P, c, r): q = (P - A(*c)) / A(*r); l = np.sqrt((q * q).sum(-1)); return (l - 1) * min(r)
def rbox(P, c, h, r=.3, M=None):      # rounded block; M rows = own axes
    q = P - A(*c); q = q if M is None else q @ np.asarray(M, 'f4').T; q = np.abs(q) - (A(*h) - r); return np.sqrt((np.maximum(q, 0) ** 2).sum(-1)) + np.minimum(q.max(-1), 0) - r
def rod(P, a, b, ra, rb=None, flat=1.0, side=(0, 0, 1)):
    """Limb from a to b with two thicknesses; flat < 1 squeezes it along `side`."""
    a, b = A(*a), A(*b); rb = ra if rb is None else rb; d = b - a; t = np.clip((P - a) @ d / (d @ d), 0, 1); q = P - a - t[:, None] * d; s = A(*side); w = q @ s; q = q + (w * (1 / flat - 1))[:, None] * s; return np.sqrt((q * q).sum(-1)) - (ra + (rb - ra) * t)
def disc(P, c, n, r, h, e=.05): n = A(*n); n = n / np.linalg.norm(n); q = P - A(*c); y = q @ n; x = np.sqrt(np.maximum((q * q).sum(-1) - y * y, 0)); return np.minimum(np.maximum(x - r + e, np.abs(y) - h + e), 0) + np.sqrt(np.maximum(x - r + e, 0) ** 2 + np.maximum(np.abs(y) - h + e, 0) ** 2) - e
def ring(P, c, n, R, r): n = A(*n); n = n / np.linalg.norm(n); q = P - A(*c); y = q @ n; x = np.sqrt(np.maximum((q * q).sum(-1) - y * y, 0)) - R; return np.sqrt(x * x + y * y) - r


@njit(cache=True)
def _nets(D, lo, h):
    nx, ny, nz = D.shape; idx = -np.ones((nx, ny, nz), np.int64); V = []; F = []
    for i in range(nx - 1):
        for j in range(ny - 1):
            for k in range(nz - 1):
                s = 0
                for a in range(2):
                    for b in range(2):
                        for c in range(2): s += D[i + a, j + b, k + c] < 0
                if s == 0 or s == 8: continue
                x = y = z = 0.; m = 0
                for a in range(2):
                    for b in range(2):
                        p, q = D[i, j + a, k + b], D[i + 1, j + a, k + b]
                        if (p < 0) != (q < 0): x += p / (p - q); y += a; z += b; m += 1
                        p, q = D[i + a, j, k + b], D[i + a, j + 1, k + b]
                        if (p < 0) != (q < 0): x += a; y += p / (p - q); z += b; m += 1
                        p, q = D[i + a, j + b, k], D[i + a, j + b, k + 1]
                        if (p < 0) != (q < 0): x += a; y += b; z += p / (p - q); m += 1
                idx[i, j, k] = len(V); V.append((lo[0] + h * (i + x / m), lo[1] + h * (j + y / m), lo[2] + h * (k + z / m)))
    for i in range(1, nx - 1):
        for j in range(1, ny - 1):
            for k in range(1, nz - 1):
                s = D[i, j, k] < 0
                if s != (D[i + 1, j, k] < 0): a, b, c, d = idx[i, j - 1, k - 1], idx[i, j, k - 1], idx[i, j, k], idx[i, j - 1, k]; F.append((a, b, c, d) if s else (d, c, b, a))
                if s != (D[i, j + 1, k] < 0): a, b, c, d = idx[i - 1, j, k - 1], idx[i - 1, j, k], idx[i, j, k], idx[i, j, k - 1]; F.append((a, b, c, d) if s else (d, c, b, a))
                if s != (D[i, j, k + 1] < 0): a, b, c, d = idx[i - 1, j - 1, k], idx[i, j - 1, k], idx[i, j, k], idx[i - 1, j, k]; F.append((a, b, c, d) if s else (d, c, b, a))
    return V, F


def mesh(f, lo, hi, h):
    """Triangulates f(P) = 0 inside a box: vertices, quads (outside of the body to the front)."""
    lo, hi = np.array(lo, float), np.array(hi, float); n = np.ceil((hi - lo) / h).astype(int) + 1; X = np.stack(np.meshgrid(*[lo[a] + h * np.arange(n[a]) for a in range(3)], indexing='ij'), -1).astype('f4'); D = np.empty(tuple(n), 'f4')
    for i in range(0, n[0], 24): q = X[i:i + 24]; D[i:i + 24] = f(q.reshape(-1, 3)).reshape(q.shape[:3])
    V, F = _nets(D, lo, h); return np.array(V, 'f4').reshape(-1, 3), np.array(F, 'i4').reshape(-1, 4)


# ------------------------------------------------------------- quick look
@njit(cache=True)
def _raster(X, Y, Z, F, W, H, zb, fb):
    for t in range(len(F)):
        a, b, c = F[t]
        if Z[a] < .1 or Z[b] < .1 or Z[c] < .1: continue
        x0, x1 = max(int(min(X[a], X[b], X[c])), 0), min(int(max(X[a], X[b], X[c])) + 1, W - 1); y0, y1 = max(int(min(Y[a], Y[b], Y[c])), 0), min(int(max(Y[a], Y[b], Y[c])) + 1, H - 1); d = (X[b] - X[a]) * (Y[c] - Y[a]) - (X[c] - X[a]) * (Y[b] - Y[a])
        if d == 0: continue
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                u = ((X[b] - x) * (Y[c] - y) - (X[c] - x) * (Y[b] - y)) / d; v = ((X[c] - x) * (Y[a] - y) - (X[a] - x) * (Y[c] - y)) / d; w = 1 - u - v
                if u < 0 or v < 0 or w < 0: continue
                z = 1 / (u / Z[a] + v / Z[b] + w / Z[c])
                if z < zb[y, x]: zb[y, x] = z; fb[y, x] = t


def project(V, eye, look, fov, W, H):
    e = np.array(eye, float); f = np.array(look, float) - e; f /= np.linalg.norm(f); r = np.cross(f, [0, 1, 0]); r /= np.linalg.norm(r); u = np.cross(r, f); k = H / 2 / math.tan(math.radians(fov / 2)); v = V - e; z = v @ f; zz = np.where(np.abs(z) < 1e-6, 1e-6, z); return W / 2 + v @ r / zz * k, H / 2 - v @ u / zz * k, z


def look(parts, out, eye=(0, 2.28, 7), at=None, fov=28.6, W=1600, H=900, sun=(-.52, .70, .49), sky=(.50, .60, .58), haze=150):
    """parts = [(V, quads or triangles, colour or colours per vertex)]: sun with shadows, light of the sky, haze."""
    from PIL import Image
    at = at or (eye[0], eye[1] - math.tan(math.radians(8.53)) * 10, eye[2] - 10); S = np.array(sun) / np.linalg.norm(sun); VV, FF, CC, n = [], [], [], 0
    for V, F, c in parts: F = np.asarray(F); F = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]) if F.shape[1] == 4 else F; VV.append(V); FF.append(F + n); CC.append(np.broadcast_to(np.asarray(c, 'f4'), V.shape)); n += len(V)
    V, F, C = np.concatenate(VV), np.concatenate(FF), np.concatenate(CC); N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); vn = np.zeros_like(V); [np.add.at(vn, F[:, i], N) for i in range(3)]; vn /= np.linalg.norm(vn, axis=1, keepdims=True) + 1e-9
    zb, fb = np.full((H, W), 1e9), np.full((H, W), -1); _raster(*project(V, eye, at, fov, W, H), F, W, H, zb, fb)
    # shadow map
    m = np.median(V[F].mean(1), 0) if len(V) else 0; r = np.cross(S, [0, 1, 0]); r /= np.linalg.norm(r); u = np.cross(r, S); a, b, d = V @ r, V @ u, -(V @ S); q = 2048; lo = np.array([a.min(), b.min()]); s = (q - 2) / max(np.ptp(a), np.ptp(b)); sz, sf = np.full((q, q), 1e9), np.full((q, q), -1); dd = d - d.min() + 10; _ortho(( a - lo[0]) * s, (b - lo[1]) * s, dd, F, q, sz)
    hit = fb >= 0; yy, xx = np.nonzero(hit); t = fb[yy, xx]; X, Y, Z = project(V, eye, at, fov, W, H); T = F[t]; w = np.stack([(X[T[:, 1]] - xx) * (Y[T[:, 2]] - yy) - (X[T[:, 2]] - xx) * (Y[T[:, 1]] - yy), (X[T[:, 2]] - xx) * (Y[T[:, 0]] - yy) - (X[T[:, 0]] - xx) * (Y[T[:, 2]] - yy)], 1) / (((X[T[:, 1]] - X[T[:, 0]]) * (Y[T[:, 2]] - Y[T[:, 0]]) - (X[T[:, 2]] - X[T[:, 0]]) * (Y[T[:, 1]] - Y[T[:, 0]]))[:, None] + 1e-12); w = np.c_[w, 1 - w.sum(1)]; w = w / Z[T]; w /= w.sum(1, keepdims=True)
    p, nn, c = [(Q[T] * w[..., None]).sum(1) for Q in (V, vn, C)]; nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-9; vis = 0
    for ox, oy in ((-.7, -.4), (.6, -.7), (.3, .8), (-.4, .5)): i, j = np.clip(((p @ u - lo[1]) * s + oy).round().astype(int), 0, q - 1), np.clip(((p @ r - lo[0]) * s + ox).round().astype(int), 0, q - 1); vis = vis + (sz[i, j] > -(p @ S) - d.min() + 10 - .22) / 4
    ao = 1.0; e = c * ((np.clip(nn @ S, 0, 1) * vis)[:, None] * np.array([1.0, .88, .66]) * 3.0 + (.28 + .24 * nn[:, 1:2]) * np.array([.62, .84, .86]) + np.clip(-nn[:, 1:2], 0, 1) * np.array([.05, .07, .03])); z = zb[yy, xx]; f = np.exp(-np.maximum(z - 14, 0) / haze)[:, None]; sky = np.array(sky) * .62; im = np.zeros((H, W, 3)) + sky; im[yy, xx] = e * f + sky * (1 - f); im = (1 - np.exp(-im * 1.5)) ** (1 / 2.2); Image.fromarray((im * 255).astype('u1')).save(out, quality=93)


@njit(cache=True)
def _ortho(X, Y, Z, F, q, zb):
    for t in range(len(F)):
        a, b, c = F[t]; d = (X[b] - X[a]) * (Y[c] - Y[a]) - (X[c] - X[a]) * (Y[b] - Y[a])
        if d == 0: continue
        for y in range(max(int(min(Y[a], Y[b], Y[c])), 0), min(int(max(Y[a], Y[b], Y[c])) + 2, q)):
            for x in range(max(int(min(X[a], X[b], X[c])), 0), min(int(max(X[a], X[b], X[c])) + 2, q)):
                u = ((X[b] - x) * (Y[c] - y) - (X[c] - x) * (Y[b] - y)) / d; v = ((X[c] - x) * (Y[a] - y) - (X[a] - x) * (Y[c] - y)) / d; w = 1 - u - v
                if u < -.01 or v < -.01 or w < -.01: continue
                z = u * Z[a] + v * Z[b] + w * Z[c]
                if z < zb[y, x]: zb[y, x] = z
