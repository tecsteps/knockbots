#!/usr/bin/env python3
"""Turn the takes of loops.txt into bank/loops: 48 kHz, and the distance of the player's hits from the grid measured, so that a take can be
laid on the beat without touching its feel. usage: python3 -I bank_loops.py SAMPLES_DIR BANK_DIR"""
import json, os, sys, numpy as np, soundfile as sf, soxr
from scipy import signal
SR = 48000; J = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../sources.json')))['loops']['files']; regs, ch, pos = [], [], 0
for f in J:
    x, sr = sf.read(f'{sys.argv[1]}/loops/{f["local"]}', dtype='float32', always_2d=True); x = soxr.resample(x - x.mean(0), sr, SR, 'HQ'); x = signal.sosfilt(signal.butter(2, 28, 'hp', fs=SR, output='sos'), x, axis=0).astype('f4'); m = x.mean(1); st = 60 / f['bpm'] / 4
    e = np.abs(signal.sosfilt(signal.butter(2, 1200, 'hp', fs=SR, output='sos'), m)); e = np.convolve(e, np.ones(48) / 48, 'same'); s = e[:len(e) // 240 * 240].reshape(-1, 240).max(1); d = np.maximum(0, s - np.r_[s[:1], s[:-1]]); pk, _ = signal.find_peaks(d, height=np.sort(d)[-max(4, len(d) // 60)] * .5, distance=12); dev = []
    for p in pk: a = max(0, p * 240 - 960); w = e[a:p * 240 + 960]; t = (a + int(np.argmax(w > w.max() * .3))) / SR; q = t / st; dev.append((q - round(q)) * st)
    off = float(np.clip(np.median(dev), -.03, .03)); k = signal.sosfilt([*signal.butter(2, 60, 'hp', fs=SR, output='sos')], m); w = int(.4 * SR); c = np.cumsum(k.astype('f8') ** 2); loud = 10 * np.log10(np.percentile((c[w:] - c[:-w])[::480] / w, 90) + 1e-12)
    def hits(lo, hi, need):      # (beat, strength in dB under the strongest) of strokes with energy between lo and hi
        y = np.abs(signal.sosfilt(signal.butter(2, (lo, hi), 'bandpass', fs=SR, output='sos'), m)); y = y[:len(y) // 240 * 240].reshape(-1, 240).max(1); r = np.maximum(0, y - np.minimum.reduce([np.roll(y, j) for j in (1, 2, 3, 4)])); p, _ = signal.find_peaks(r, height=r.max() * 10 ** (need / 20), distance=16); out = []
        for i in p: a = max(0, i * 240 - 1200); w = np.abs(m[a:i * 240 + 240]); t = a + int(np.argmax(w > w.max() * .35)); out.append((round((t / SR - off) / st / 4, 4), round(float(20 * np.log10(r[i] / r.max())), 1)))
        return out
    if x.shape[1] == 1: x = np.repeat(x, 2, 1)
    regs.append(dict(art=f['name'], note=None, vel=4., rr=1, at=pos, n=len(x), loud=loud, attack=.001, bpm=f['bpm'], off=off, kicks=hits(35, 90, -9), snares=[(t, v) for t, v in hits(170, 260, -8) if abs(t % 2 - 1) < .06], beats=len(x) / SR / st / 4, path=f['id'])); ch.append(x); pos += len(x); print(f'{f["name"]:10s} {len(regs[-1]["kicks"])}k {len(regs[-1]["snares"])}s {f["bpm"]:5.0f} bpm {regs[-1]["beats"]:6.2f} beats, hits {off * 1000:5.1f} ms after the grid, spread {np.std(dev) * 1000:4.1f} ms, loud {loud:.1f}')
np.save(f'{sys.argv[2]}/loops.npy', np.concatenate(ch).astype('f4')); json.dump(regs, open(f'{sys.argv[2]}/loops.json', 'w'))
x, sr = sf.read(f'{sys.argv[1]}/loops/382221.wav', dtype='float32', always_2d=True); x = np.repeat(soxr.resample(x, sr, SR, 'HQ'), 2, 1) if x.shape[1] == 1 else soxr.resample(x, sr, SR, 'HQ'); regs, ch, pos = [], [], 0      # single ringing chords without a third (root, start, length)
for i, (root, a, n) in enumerate(((52, 5.62, 4.9), (50, 16.86, .88), (57, 10.74, 1.44), (47, 15.08, 1.4), (52, 3.16, .98), (52, 2.54, .38), (52, 4.17, .38), (47, 20.30, .96), (50, 23.0, .62))):
    y = x[int((a - .004) * SR):int((a + n) * SR)].copy(); e = np.abs(y).max(1); y = y[max(0, int(np.argmax(e > e.max() * .1)) - 96):]; z = min(len(y) // 5, 9600); y[-z:] *= np.linspace(1, 0, z)[:, None]; y[:48] *= np.linspace(0, 1, 48)[:, None]; w = int(.35 * SR); regs.append(dict(art='long' if n > 1.3 else 'short', note=root, root=root - .07, vel=4., rr=i + 1, at=pos, n=len(y), loud=float(10 * np.log10(np.mean(y[:w] ** 2) + 1e-12)), attack=.001, path='382221')); ch.append(y); pos += len(y)
np.save(f'{sys.argv[2]}/strum.npy', np.concatenate(ch).astype('f4')); json.dump(regs, open(f'{sys.argv[2]}/strum.json', 'w')); print('strum', len(regs))
