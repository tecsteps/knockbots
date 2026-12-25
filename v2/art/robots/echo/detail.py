"""Numpy copy of the engine's tiling micro surface (engine/tools/cook/detail.cpp), layer 2
(handled paint: hairline scratches in all directions, soft roughness patches), so review renders
show what mesh.wgsl adds on top of the atlas."""
import numpy as np

S = 512


def _h(x):
    x = np.atleast_1d(x).astype(np.uint32)
    x ^= x >> np.uint32(16)
    x *= np.uint32(0x7feb352d)
    x ^= x >> np.uint32(15)
    x *= np.uint32(0x846ca68b)
    return x ^ (x >> np.uint32(16))


def _rnd(x, y, s):
    x, y = np.asarray(x, np.int64), np.asarray(y, np.int64)
    m = 0xffffffff
    r = _h(((x * 73856093) & m) ^ ((y * 19349663) & m) ^ ((s * 83492791) & m)) / 4294967295.0
    return r.reshape(np.broadcast_shapes(x.shape, y.shape))


def _noise(x, y, p, s):
    ix, iy = np.floor(x).astype(int), np.floor(y).astype(int)
    f = lambda t: t * t * t * (t * (t * 6 - 15) + 10)
    fx, fy = f(x - ix), f(y - iy)
    v = lambda i, j: _rnd((ix + i) % p, (iy + j) % p, s)
    return (v(0, 0) * (1 - fx) + v(1, 0) * fx) * (1 - fy) + (v(0, 1) * (1 - fx) + v(1, 1) * fx) * fy


def _fbm(u, v, p, o, s):
    a, r, n = .5, 0, 0
    for i in range(o):
        r, n = r + a * _noise(u * p, v * p, p, s + i), n + a
        a, p = a * .5, p * 2
    return r / n


def _strokes(H, R, n, seed, length, ang, spread, width, depth, rough):
    """The cooker's strokes(): thin curved lines with toroidal wrap."""
    k = np.arange(n)
    q = [_rnd(k, i, seed) for i in range(8)]
    j, i = np.mgrid[-2:3, -2:3]
    for z in range(n):
        x0, y0, a = q[1][z] * S, q[2][z] * S, ang + (q[3][z] - .5) * spread
        l, w, d, bend = length * S * (.25 + q[4][z]), width * (.5 + q[5][z]), depth * (.3 + .7 * q[6][z]), (q[7][z] - .5) * .25
        t = np.arange(0, l, .5)
        aa, e = a + bend * t / l, np.sin(t / l * np.pi)
        cx, cy = x0 + np.cos(aa) * t, y0 + np.sin(aa) * t
        X, Y = np.floor(cx)[:, None, None] + i, np.floor(cy)[:, None, None] + j
        c = np.exp(-((X + .5 - cx[:, None, None]) ** 2 + (Y + .5 - cy[:, None, None]) ** 2) / (w * w)) * e[:, None, None]
        p = (Y.astype(int) % S, X.astype(int) % S)
        np.minimum.at(H, p, -d * c)
        np.maximum.at(R, p, .5 + rough * c)


def layer2():
    """(512, 512, 4): normal xy, roughness offset, albedo factor, all around .5; top row first."""
    y, x = np.mgrid[0:S, 0:S]
    u, v = (x + .5) / S, (y + .5) / S
    R = .5 + (_fbm(u, v, 9, 5, 5) - .5) * .34 + (_fbm(u, v, 3, 4, 8) - .5) * .3
    H = (_fbm(u, v, 24, 2, 31) - .5) * .10
    _strokes(H, R, 260, 11, .16, 0, 6.28, .55, .55, .16)
    _strokes(H, R, 26, 13, .30, .7, .6, .8, .9, .22)
    k = .8 * 1.6
    dx, dy = (np.roll(H, 1, 1) - np.roll(H, -1, 1)) * k, (np.roll(H, 1, 0) - np.roll(H, -1, 0)) * k
    z = 1 / np.sqrt(dx * dx + dy * dy + 1)
    return np.clip(np.stack([dx * z * .5 + .5, -dy * z * .5 + .5, R, np.full((S, S), .5)], -1), 0, 1)
