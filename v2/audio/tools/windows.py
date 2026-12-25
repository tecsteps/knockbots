#!/usr/bin/env python3
"""Propose excerpts of long field recordings: stretches without speech or music and without level jumps.

usage: windows.py WORKDIR SECONDS COUNT ID...     prints: id  a-b  level spread  speech  classes
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, soundfile as sf
from scipy import signal
import measure as M
import survey as V

w, n, count, ids = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4:]
y = V.Yam(w + '/yamnet')
for i in ids:
    x, _ = sf.read(f'{w}/dec/{i}.wav', dtype='float32', always_2d=True)
    m = x.mean(1)
    sec = len(m) // M.SR
    sc = []
    for s in range(sec):
        z = signal.resample_poly(m[s * M.SR:(s + 1) * M.SR], 1, 3).astype(np.float32)[:15600]
        z = z / (max(1e-6, np.abs(z).max()) * 1.5)
        y.i.set_tensor(y.a, z.reshape(y.i.get_input_details()[0]['shape'])); y.i.invoke()
        sc.append(y.i.get_tensor(y.b).reshape(-1))
    sc = np.array(sc); lv = M.frames_db(m[:sec * M.SR], M.SR // 4).reshape(sec, 4)
    sp = np.maximum(sc[:, 0:4].max(1), .4 * sc[:, y.names.index('Music')])
    L = min(n, sec)
    cost = [(sp[s:s + L].max() * 25 + lv[s:s + L].std() + max(0, lv[s:s + L].max() - np.median(lv[s:s + L]) - 8), s) for s in range(1 if sec > L + 1 else 0, max(1, sec - L))]
    used = []
    for c, s in sorted(cost):
        if all(abs(s - u) >= L for u in used):
            used.append(s)
            t = sc[s:s + L].mean(0)
            print(f"{i} {s}-{s + L} spread {lv[s:s + L].std():.1f} dB level {np.median(lv[s:s + L]):.0f} speech {sp[s:s + L].max():.2f}", {y.names[k]: round(float(t[k]), 2) for k in t.argsort()[::-1][:3]}, flush=True)
            if len(used) == count: break
