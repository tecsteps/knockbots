#!/usr/bin/env python3
"""Checks encoded/ the way the game plays it: decodes the webm segments, lays them on the clock, compares with the uncut
render, looks for clicks at every join and at the loop point. usage: check.py MIX_DIR  (exit 1 on a fault)"""
import json, os, subprocess, sys, numpy as np, soundfile as sf
from pieces import PIECES
from endings import E
from scipy.signal import resample_poly
me = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../encoded'); J = json.load(open(me + '/music.json')); SR = 48000; bad = 0
dec = lambda id: np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f"{me}/{J['clips'][id]['file']['opus']}", '-f', 'f32le', '-ac', '2', '-ar', '48000', '-'], capture_output=True, check=True).stdout, 'f4').reshape(-1, 2)
def bend(y, i, w): d = np.abs(np.diff(y[i - w:i + w].mean(1), 2)); return d.max()
for n in PIECES:
    m = J['music'][n]; L = m['length'] * SR; mix = 0; src = 0
    for k, ids in m['stems'].items():
        order = [*ids[1:], ids[2], ids[3]]; y = np.zeros((int(L * len(order)) + 3 * SR, 2)); base = 1; p = f'{sys.argv[1]}/{n}.{k}.wav'
        for i, id in enumerate(order): x = dec(id); a = int(round(i * L)); y[a:a + len(x)] += x
        x = sf.read(p)[0]; ag = np.load(p[:-4] + '.again.npy'); a2 = int(round(2 * L)); x = np.concatenate([x[int(round(L)):], ag[:int(round(L))], x[a2:]])[:int(L * (len(order) - 1))]; z = y[:len(x)]; res = 10 * np.log10(np.mean((z[4800:] - x[4800:]) ** 2) / np.mean(x ** 2)); mix = mix + z; src = src + x
        if res > -12: bad += 1; print('FAULT', n, k, 'differs from the render', round(res, 1), 'dB')
    tp = lambda x: 20 * np.log10(max(np.abs(resample_poly(x[i:i + 960000], 4, 1)).max() for i in range(0, len(x), 960000)) + 1e-9); peak = tp(mix)       # as the player hears it: decoded, all layers together
    if peak > -1: bad += 1; print('FAULT', n, 'true peak after decoding', round(peak, 2), 'dBTP')
    worst = 0
    for i in range(1, int(len(mix) / L)): j = int(round(i * L)) + 480; near = [bend(mix, j + q * 1200, 600) for q in (-6, -5, -4, 4, 5, 6)]; near2 = [bend(src, j + q * 1200, 600) for q in (0,)]; worst = max(worst, bend(mix, j, 600) / max(max(near), near2[0]))
    if worst > 2: bad += 1; print('FAULT', n, 'click at a join', round(worst, 2))
    print(f'{n:14s} codec residual {res:6.1f} dB (last stem), true peak {peak:.1f} dBTP, sharpest join {worst:.2f} x its surroundings, repeats every {L * (len(m["stems"]["base"]) - m["loopFrom"]) / SR:.1f} s', flush=True)
for n in E:
    for k in ('win', 'lose', 'draw'):
        x = dec(f'music/{n}/{k}'); p = 20 * np.log10(np.abs(resample_poly(x, 4, 1)).max()); e = np.array([10 * np.log10(np.mean(x[i:i + 4800] ** 2) + 1e-10) for i in range(0, len(x) - 4800, 4800)]); chord = int(8 * 60 / PIECES[n][1] * 10); q_ = np.array([np.median(e[max(0, i - 2):i + 3]) for i in range(len(e))]); r = e[chord:]; top = r[:6].max(); t20 = next((i for i, v in enumerate(r) if i > 3 and v < top - 20), len(r)) / 10; drop = max(q_[i] - q_[i + 3] for i in range(chord + 6, chord + int(t20 * 10) - 2)) if t20 > 1.2 else 99
        if p > -1 or t20 < 2 or drop > 9: bad += 1; print('FAULT', end=' ')
        print(f'{n} {k}: {p:.1f} dBTP, last chord 20 dB down after {t20:.1f} s, steepest fall {drop:.1f} dB in 0.3 s')
sys.exit(bool(bad))
