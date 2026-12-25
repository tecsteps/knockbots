"""Draws the expression atlases from faces.json: textures/spar_eyes.png (4 x 4 cells
of 256 px, one eye, outer side right; the right eye uses it mirrored) and
textures/spar_mouth.png (4 x 4 cells of 256 x 144). numpy only.

    python3 v2/art/robots/sparring/faces.py OUT      (also called by make.py)"""
import json
import math
import os
import sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = json.load(open(os.path.join(HERE, 'faces.json')))
CREAM, INK, LID, LID2 = (.98, .94, .82), (.045, .035, .035), (.14, .45, .62), (.075, .27, .39)
MAROON, TONGUE, GUARD = (.24, .045, .045), (.86, .33, .28), (.97, .93, .82)
ASPECT = 144 / 256
SS = 3
SCALE = 1.22                                   # mouth numbers are meant for a panel this much larger


def params(name):
    e = DATA['expressions'][name]
    eye = {**DATA['eye'], **e['eye']}
    return eye, {**eye, **e['eye_R']} if 'eye_R' in e else eye, {**DATA['mouth'], **e['mouth']}


def _mix(a, b, k):
    return a * (1 - k[..., None]) + np.asarray(b) * k[..., None]


def _dist(x, y, pts):
    """Distance to a polyline."""
    d = np.full(x.shape, 9.)
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        ux, uy = bx - ax, by - ay
        t = np.clip(((x - ax) * ux + (y - ay) * uy) / max(ux * ux + uy * uy, 1e-12), 0, 1)
        d = np.minimum(d, np.hypot(x - ax - ux * t, y - ay - uy * t))
    return d


def _down(im, n):
    h, w, c = im.shape
    return im.reshape(h // n, n, w // n, n, c).mean((1, 3))


def eye(e, size=256):
    n = size * SS
    y, x = np.mgrid[0:n, 0:n]
    x, y = (x + .5) / n * 2 - 1, 1 - (y + .5) / n * 2
    r, px = np.hypot(x, y), 2 / n * 1.2
    k = lambda d: np.clip(.5 - d / px, 0, 1)                      # inside where d < 0
    im = np.empty((n, n, 3))
    im[:] = CREAM
    im *= (1 - .16 * r ** 3 - .10 * np.clip(y, 0, 1))[..., None]
    lid = np.empty((n, n, 3))
    lid[:] = LID
    lid = _mix(lid, LID2, np.clip(.55 - .45 * y - .25 * x * 0, 0, 1) * .8)
    s = e['style']
    if s == 'spiral':
        a = np.linspace(.0, 5.4 * math.pi, 150)
        im = _mix(im, INK, k(_dist(x, y, list(zip(.80 * a / a[-1] * np.cos(a), .80 * a / a[-1] * np.sin(a)))) - .062))
    elif s in ('open',):
        p, cx, cy = e['p'], e['x'], e['y']
        d = np.hypot(x - cx, y - cy)
        im = _mix(im, (.33, .20, .10), k(d - p - .055) * .85)
        im = _mix(im, INK, k(d - p))
        im = _mix(im, (.20, .13, .10), np.clip((d - p * .55) / (p * .4), 0, 1) * k(d - p) * np.clip(-(y - cy) / p, 0, 1) * .9)
        im = _mix(im, (1, 1, 1), k(np.hypot(x - cx, y - cy - p * .40) - p * .27))
        im = _mix(im, (1, 1, 1), k(np.hypot(x - cx - p * .28, y - cy + p * .42) - p * .11) * .8)
    if s in ('open', 'spiral'):
        top = y - (e['t'] + e['ts'] * x + e['tc'] * x * x)
        low = (e['b'] + e['bs'] * x + .12 * x * x) - y
        im *= (1 - .45 * np.clip(1 + top / .22, 0, 1))[..., None]          # shade under the lid
        for q in (top, low):
            im = _mix(im, INK, k(-q - .055))
            im = np.where((k(-q) > 0)[..., None], _mix(im, lid, k(-q)), im)
    elif s != 'off':
        im = lid.copy()
        if s == 'happy':
            a = np.linspace(-1, 1, 30)
            L = [list(zip(.62 * a, .30 - .52 * a * a))]
        elif s == 'closed':
            a = np.linspace(-1, 1, 30)
            L = [list(zip(.66 * a, -.22 + .26 * a * a))]
        elif s == 'squeeze':
            L = [[(.52, .44), (-.36, .0), (.52, -.44)]]
        else:
            L = [[(-.46, .46), (.46, -.46)], [(.46, .46), (-.46, -.46)]]
        for q in L:
            im = _mix(im, INK, k(_dist(x, y, q) - .095))
    else:
        im[:] = (.05, .05, .055)
        im = _mix(im, (.13, .13, .14), k(np.abs(np.hypot(x, y) - .5) - .03))
    im = _mix(im, INK, np.clip((r - .93) / .05, 0, 1))
    return _down(np.clip(im, 0, 1), SS)


def lips(m):
    q = np.linspace(-1, 1, 61)
    arch = np.sqrt(np.maximum(0, 1 - q ** 2)) ** .8
    x = m['x'] + m['w'] * q
    y = m['y'] + m['c'] * (q * q - .35) + m['tilt'] * q + m['wave'] * np.sin(3 * math.pi * q)
    return x, y + m['o'] * m['up'] * arch, y - m['o'] * (1 - m['up']) * arch


def mouth(m, size=256, off=False):
    m = {**m, **{k: m[k] * SCALE for k in ('w', 'c', 'o', 'wave', 'x', 'y')}}
    w, h = size * SS, int(size * ASPECT) * SS
    y, x = np.mgrid[0:h, 0:w]
    x, y = (x + .5) / w * 2 - 1, (1 - (y + .5) / h * 2) * ASPECT
    px = 2 / w * 1.2
    k = lambda d: np.clip(.5 - d / px, 0, 1)
    X, U, L = lips(m)
    u, l = np.interp(x, X, U), np.interp(x, X, L)
    inside = (np.abs(x - m['x']) < m['w']) & (y < u) & (y > l)
    im, al = np.empty((h, w, 3)), np.zeros((h, w))
    im[:] = INK
    if m['o'] > 0:
        f = np.empty((h, w, 3))
        f[:] = MAROON
        if m['tongue']:
            f = _mix(f, TONGUE, k(np.hypot((x - m['x']) / (m['w'] * .62), (y - np.min(L)) / (m['o'] * .52)) * .2 - .2))
        if m['teeth']:
            t = m['teeth']
            full = t >= 1
            g = (k(-(y - l) + .03) * k(-(u - y) + .03)) if full else k(u - y - m['o'] * .34)
            f = _mix(f, GUARD, g)
            f = _mix(f, (.55, .47, .40), k(np.abs(((x - m['x']) / (m['w'] * .30) + .5) % 1 - .5) * m['w'] * .30 - .008) * g * .8)
            if full:
                f = _mix(f, (.45, .36, .32), k(np.abs(y - (u + l) / 2) - .008) * g)
        im[inside], al[inside] = f[inside], 1
    s = k(np.minimum(_dist(x, y, list(zip(X, U))[::2]), _dist(x, y, list(zip(X, L))[::2])) - .045)
    im, al = _mix(im, INK, s), np.maximum(al, s)
    if m['tongue'] > 1:                                           # tongue hangs out at one side
        cx, cy, l = m['x'] + m['w'] * .38, float(np.interp(m['x'] + m['w'] * .38, X, L)), (m['tongue'] - 1) * .42
        d = np.hypot((x - cx), np.where(y > cy - l * .5, np.maximum(0, y - cy), y - cy + l * .5)) - .105
        for c, g in ((INK, .026), (TONGUE, 0)):
            q = k(d - g) * (y < cy + .01)
            im, al = _mix(im, c, q), np.maximum(al, q)
        q = k(np.hypot(x - cx, np.maximum(0, np.abs(y - cy + l * .3) - l * .3)) - .010) * (y < cy)
        im = _mix(im, (.62, .18, .16), q)
    if m['c'] > .05 and m['tongue'] <= 1:                         # small ticks at the corners of a smile
        for e, sg in ((0, -1), (-1, 1)):
            p = np.array([X[e], U[e]])
            q = k(_dist(x, y, [tuple(p + (-.030 * sg, .035)), tuple(p + (.028 * sg, -.012))]) - .034)
            im, al = _mix(im, INK, q), np.maximum(al, q)
    q = (np.abs(x) / .97) ** 2.8 + (np.abs(y) / .454) ** 2.8                # lit glass, darker to the rim
    bg = np.empty((h, w, 3))
    bg[:] = (.06, .06, .065) if off else CREAM
    bg *= (1 - .30 * np.clip(q, 0, 1.2) ** 1.6)[..., None]
    return _down(np.clip(_mix(bg, im, al), 0, 1), SS)


def png(path, im):
    import struct
    import zlib
    a = (np.clip(im, 0, 1) * 255 + .5).astype(np.uint8)
    h, w, c = a.shape
    raw = b''.join(b'\0' + a[i].tobytes() for i in range(h))
    ch = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, {3: 2, 4: 6}[c], 0, 0, 0)) + ch(b'IDAT', zlib.compress(raw, 9)) + ch(b'IEND', b''))


def atlas(folder, size=256):
    os.makedirs(folder, exist_ok=True)
    nx, ny = DATA['grid']
    h = int(size * ASPECT)
    E, M = np.zeros((ny * size, nx * size, 3)), np.zeros((ny * h, nx * size, 3))
    for i, n in enumerate(DATA['order']):
        a, b, m = params(n)
        c, r = i % nx, i // nx
        E[r * size:(r + 1) * size, c * size:(c + 1) * size] = eye(a, size)
        M[r * h:(r + 1) * h, c * size:(c + 1) * size] = mouth(m, size, n == 'off')
    png(os.path.join(folder, 'spar_eyes.png'), E)
    png(os.path.join(folder, 'spar_mouth.png'), M)


if __name__ == '__main__':
    atlas(sys.argv[1])
