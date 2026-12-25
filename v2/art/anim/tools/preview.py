"""Fast contact sheets from solved clips (authoring aid, C++ rasteriser).
   python3 tools/preview.py jab_L jab_R ... [--frames 0,2,5] [--cols 6] [--view back|front|top]"""
import math
import os
import struct
import subprocess
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import solver as S

W = S.WORK
FONT = '/System/Library/Fonts/Supplemental/Arial Bold.ttf'


def binaries():
    m = W + f'/mesh_{S.BODY}.bin'
    if not os.path.exists(m) or os.path.getmtime(m) < os.path.getmtime(W + f'/mesh_{S.BODY}.npz'):
        d = np.load(W + f'/mesh_{S.BODY}.npz')
        with open(m, 'wb') as f:
            f.write(struct.pack('ii', len(d['P']), len(S.RIG.names)))
            for k, t in (('P', 'f4'), ('N', 'f4'), ('W', 'f4'), ('B', 'i4'), ('C', 'f4')):
                f.write(d[k].astype(t).tobytes())
    src = os.path.join(S.HERE, 'tools/preview.cpp'); exe = W + '/preview'
    if not os.path.exists(exe) or os.path.getmtime(exe) < os.path.getmtime(src):
        subprocess.run(['clang++', '-O3', '-ffast-math', '-std=c++20', '-w', '-o', exe, src], check=True)
    return m, exe


def skin(G, X, root=(0, 0, 0), face=1):
    """Skin matrices (n, 12) of one frame placed in the world."""
    r = S.RIG; G, X = (q[0] for q in S.driven(r, G[None], X[None]))
    A = G @ S.T(r.R); t = X - S.mv(A, r.h)
    F = np.diag([face, 1, 1])
    A, t = F @ A, t @ F + np.array(root)
    return np.concatenate([A, t[..., None]], -1).reshape(len(r.names), 12).astype('f4')


def gamecam(x1, x2, height=0.0, ratio=16 / 9):
    d = abs(x1 - x2); scale = min(3.95, 14 * ratio / (d + 2.26), 3.92 - 1.04 * height)
    look = 1.23 + .44 * height; tilt = max((.49 - look) / 7, .15)
    return ((x1 + x2) / 2, -7.0, look + tilt * 7), -math.atan(tilt)


def othercam(view):
    return {'front': ((7, -2.5, 1.9), None), 'top': None}.get(view)


def project(eye, pitch, p):
    r = np.asarray(p, float) - np.array(eye); cp, sp = math.cos(pitch), math.sin(pitch)
    fw = r[..., 1] * cp + r[..., 2] * sp; up = r[..., 2] * cp - r[..., 1] * sp
    return np.stack([r[..., 0] / fw, up / fw], -1)


def render(cells, w, h):
    """cells: [(eye, pitch, centre xyz, px per metre, [(M, tint)])]"""
    m, exe = binaries()
    job, out = W + f'/job{os.getpid()}.bin', W + f'/out{os.getpid()}.rgb'
    with open(job, 'wb') as f:
        f.write(struct.pack('iii', len(cells), w, h))
        for eye, pitch, c, ppm, bodies in cells:
            q = project(eye, pitch, np.array(c)); dist = abs(c[1] - eye[1])
            f.write(struct.pack('i', len(bodies)))
            f.write(struct.pack('12f', *eye, -pitch, 1, q[0], q[1], ppm * dist * 1.0, 0, 0, 0, 0))
            for M, tint in bodies:
                f.write(struct.pack('4f', *tint, 0)); f.write(M.tobytes())
    subprocess.run([exe, m, job, out], check=True)
    a = np.fromfile(out, 'u1').reshape(len(cells), h, w, 3)
    os.remove(job); os.remove(out)
    return a


def yawed(M, deg):
    """Turn the whole scene for other viewpoints."""
    R = S.rz(np.array(deg)); A = M.reshape(-1, 3, 4)
    return np.einsum('ij,njk->nik', R, A).reshape(-1, 12).astype('f4')


def lost(M, name):
    """Collapse the legs the robot has lost, as the game does with detached modules."""
    import measure
    for q in measure.missing(name):
        for i, n in enumerate(S.RIG.names):
            if n.endswith('_' + q) and n.startswith(('thigh', 'shin', 'foot', 'toe', 'kneecap', 'kneecap')) or n.startswith((f'act_knee_{q}', f'act_ankle_{q}')):
                M[i] = 0; M[i, 11] = -5
    return M


def frames_for(c, k=12):
    n = c.n; ct = [x for x in c.info.get('marks', [])]
    f = np.unique(np.round(np.linspace(0, n if not c.loop else n * (k - 1) / k, k)).astype(int))
    f = list(f)
    for m in ct:
        if m not in f:
            j = min((q for q in range(1, len(f) - 1) if f[q] not in ct), key=lambda q: abs(f[q] - m)); f[j] = m
    return sorted(set(f))


def sheet(items, cols=6, w=330, h=400, ppm=165, out=None, view=None, frames=None, cx=None, cz=.98, target=True, zoom=1):
    """items: [(clip, solved, partner or None)] partner: (solved, clip, offset fn)"""
    font = ImageFont.truetype(FONT, 17); big = ImageFont.truetype(FONT, 20)
    rows = []
    for c, s, part in items:
        fr = frames or c.info.get('show') or frames_for(c, c.info.get('cells', cols * 2 if c.n > 16 else cols))
        cells = []
        dist = c.info.get('dist')
        for f in fr:
            f = min(f, c.n); root = s['root'][f]
            fc = c.info['faces'](f) if 'faces' in c.info else 1; wx = c.info['worldx'](f) if 'worldx' in c.info else 0
            M = skin(s['G'][f], s['X'][f], (wx, 0, 0), fc)
            M = lost(M, c.name)
            bodies = [(M, (1, 1, 1))]
            tx = None
            if part and target:
                pc, ps, fn = part
                PM, tx = (fn if callable(fn) else part)(f)
                if PM is not None:
                    bodies.append((PM, (.42, .55, .95)))
            x2 = tx if tx is not None else root[0] + (dist or 1.8)
            eye, pit = gamecam(root[0], x2, root[2]) if 'cut' not in c.info else gamecam(0, x2, float(__import__('clips').victim_root(f)[1]))
            x = (cx if cx is not None else c.info.get('cx', .0)) + (root[0] if c.info.get('track', True) else 0)
            if 'cut' in c.info:
                x = -.35
            z = c.info.get('cz', cz)
            if view:
                a = {'back': 180, 'front': -90, 'side': 90, 'q': -45, 'qb': 45}[view]
                bodies = [(yawed(M, a), t) for M, t in bodies]
                cc = S.rz(np.array(a)) @ np.array([x, 0, z]); cells.append(((cc[0], -7, 2.2), -.15, tuple(cc), ppm * zoom, bodies))
            else:
                cells.append((eye, pit, (x, 0, z), ppm * zoom * c.info.get('zoom', 1), bodies))
        a = render(cells, w, h)
        ims = []
        for q, f in zip(a, fr):
            im = Image.fromarray(q); d = ImageDraw.Draw(im)
            hot = f in c.info.get('marks', [])
            act = c.info.get('active') and c.info['active'][0] <= f <= c.info['active'][1]
            d.rectangle((0, 0, w, 24), fill=(170, 40, 20) if hot else (110, 70, 20) if act else (28, 30, 36))
            d.text((6, 3), f'f{f}' + (' CONTACT' if hot else ''), font=font, fill='white')
            ims.append(im)
        nr = math.ceil(len(ims) / cols)
        R = Image.new('RGB', (cols * w, nr * h + 28), (12, 13, 16)); d = ImageDraw.Draw(R)
        d.text((8, 3), f"{c.name}   {c.n} frames   " + c.info.get('note', ''), font=big, fill=(255, 210, 90))
        for i, im in enumerate(ims):
            R.paste(im, ((i % cols) * w, 28 + (i // cols) * h))
        rows.append(R)
    H = sum(r.height for r in rows); I_ = Image.new('RGB', (cols * w, H)); y = 0
    for r in rows:
        I_.paste(r, (0, y)); y += r.height
    out = out or W + '/sheet.jpg'
    I_.save(out, quality=88)
    return out


if __name__ == '__main__':
    import clips
    a = sys.argv[1:]; o = {}
    names = []
    while a:
        q = a.pop(0)
        if q.startswith('--'):
            o[q[2:]] = a.pop(0)
        else:
            names.append(q)
    fr = [int(x) for x in o['frames'].split(',')] if 'frames' in o else None
    items = [clips.pair(n) for n in names]
    for c, s, p in items:
        print(c.name, clips.quick(c, s))
    print(sheet(items, cols=int(o.get('cols', 6)), frames=fr, view=o.get('view'), out=o.get('out'), ppm=float(o.get('ppm', 165)),
                w=int(o.get('w', 330)), h=int(o.get('h', 400)), cx=float(o['cx']) if 'cx' in o else None))
