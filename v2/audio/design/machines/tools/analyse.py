#!/usr/bin/env python3
"""Measures the review renders: python analyse.py [../review] [--json out.json]

Table 1: loudness, true peak, crest, centroid, band shares per robot and scene.
Table 2: can the robots be told apart? For 1 s windows of all scenes, two descriptions that do NOT change when a
sound is only pitch-shifted: (a) the spectrum on a log-frequency axis, compared at the best shift within +-12
semitones; (b) the modulation spectrum of the level (rhythm: 1 to 60 Hz) and its crest. A window is assigned to
the robot of its nearest neighbour from OTHER scenes. Chance is 10 %.
"""
import json, os, sys
import numpy as np, soundfile as sf, pyloudnorm
from scipy import signal
here = os.path.dirname(os.path.abspath(__file__)); a = [x for x in sys.argv[1:] if not x.startswith('--')]
root = os.path.abspath(a[0] if a else os.path.join(here, '../review')); SR = 48000; M = pyloudnorm.Meter(SR)
R = ['volt', 'ronin', 'halo', 'titan', 'viper', 'echo', 'frost', 'anubis', 'brass', 'onyx']; S = ['idle', 'joints', 'steps', 'jump', 'strikes', 'faults', 'power']
B = 24; G = np.arange(np.log2(40), np.log2(18000), 1 / B)             # quarter-tone grid


def meas(x):
    x = np.pad(x, (0, max(0, SR // 2 - len(x))))
    f, P = signal.welch(x, SR, nperseg=8192); P = P + 1e-20; tot = P[f > 20].sum(); pk = np.abs(signal.resample_poly(x, 4, 1)).max()
    band = lambda lo, hi: round(100 * P[(f >= lo) & (f < hi)].sum() / tot, 1)
    return dict(lufs=round(float(M.integrated_loudness(x)), 1), true_peak=round(20 * np.log10(pk + 1e-9), 1), crest=round(20 * np.log10(pk / np.sqrt((x ** 2).mean() + 1e-20)), 1), centroid=int((f * P).sum() / P.sum()), low_250=band(20, 250), mid_2k=band(250, 2000), high=band(2000, 24000))


def feat(x):
    f, P = signal.welch(x, SR, nperseg=4096); s = 10 * np.log10(np.interp(2 ** G, f, P) + 1e-13); s = signal.savgol_filter(s, 9, 2)
    e = np.sqrt((x[:len(x) // 240 * 240].reshape(-1, 240) ** 2).mean(1)) + 1e-7; l = 20 * np.log10(e); w = np.abs(np.fft.rfft((l - l.mean()) * np.hanning(len(l)), 512)); q = np.fft.rfftfreq(512, 240 / SR)
    edges = np.geomspace(1, 60, 13); m = np.array([np.log10(w[(q >= lo) & (q < hi)].mean() + 1e-3) if ((q >= lo) & (q < hi)).any() else np.nan for lo, hi in zip(edges, edges[1:])]); m = np.where(np.isnan(m), np.nanmean(m), m)
    z = s - s.mean(); crest = 20 * np.log10(np.abs(x).max() / np.sqrt((x ** 2).mean() + 1e-20)); return z, np.append(m * 3, crest / 6)


def distances(w):
    """All pairs at once. One robot is shifted against the other within +-12 semitones; the best shift counts."""
    Z = np.array([u[0] for u in w]); Q = np.array([u[1] for u in w]); L = Z.shape[1]; best = np.full((len(w), len(w)), 1e9)
    for k in range(0, B + 1, 2):
        p, q = Z[:, k:], Z[:, :L - k]; p, q = p - p.mean(1, keepdims=True), q - q.mean(1, keepdims=True); d = (p ** 2).mean(1)[:, None] + (q ** 2).mean(1)[None] - 2 * p @ q.T / (L - k); best = np.minimum(best, np.minimum(d, d.T))
    r = (Q ** 2).sum(1); D = np.sqrt(np.maximum(best, 0)) / 6 + np.sqrt(np.maximum(r[:, None] + r[None] - 2 * Q @ Q.T, 0) / Q.shape[1]); np.fill_diagonal(D, 1e9); return D


out, wins = {}, []
for r in R:
    for s in S:
        for v in ('v2', 'v1', 'raw'):
            p = f'{root}/{r}/{s}_{v}.wav'
            if not os.path.exists(p): continue
            x, _ = sf.read(p); out[f'{r}/{s}_{v}'] = m = meas(x); m['seconds'] = round(len(x) / SR, 2)
            if v == 'v2':
                for i in range(0, len(x) - SR + 1, SR // 2):
                    w = x[i:i + SR]
                    if 20 * np.log10(np.sqrt((w ** 2).mean()) + 1e-9) > -62: wins.append((r, s, feat(w)))
if '--quiet' not in sys.argv:
    for s in S:
        print(f'\n{s:8s}' + ''.join(f'{k:>10s}' for k in ('LUFS', 'TP', 'crest', 'centr.', '<250 %', '-2k %', '>2k %')))
        for r in R:
            m = out.get(f'{r}/{s}_v2'); m and print(f'{r:8s}' + ''.join(f'{m[k]:10}' for k in ('lufs', 'true_peak', 'crest', 'centroid', 'low_250', 'mid_2k', 'high')))
n = len(wins); D = distances([w[2] for w in wins])
C = np.zeros((10, 10), int); names = np.array([w[0] for w in wins]); sc = np.array([w[1] for w in wins])
for i in range(n):
    d = np.where(sc == sc[i], 1e9, D[i]); C[R.index(names[i]), R.index(names[int(d.argmin())])] += 1
print('\nassigned to (rows: truth), pitch-invariant features, never the same scene\n' + ' ' * 8 + ''.join(f'{r[:6]:>7s}' for r in R))
for r, row in zip(R, C): print(f'{r:8s}' + ''.join(f'{v:7d}' for v in row) + f'   {100 * row[R.index(r)] / row.sum():.0f} %')
acc = 100 * np.trace(C) / C.sum(); print(f'overall {acc:.0f} % of {n} windows (chance 10 %)')
P = np.array([[np.median(D[np.ix_(names == p, names == q)][D[np.ix_(names == p, names == q)] < 1e8]) for q in R] for p in R])
worst = sorted((P[i, j] / np.sqrt(P[i, i] * P[j, j]), R[i], R[j]) for i in range(10) for j in range(i))[:5]
print('closest pairs, distance between / within (1.0 = same):', ', '.join(f'{b}-{c} {v:.2f}' for v, b, c in worst))
if '--json' in sys.argv: json.dump(dict(measures=out, accuracy=acc, confusion=C.tolist(), closest=worst), open(sys.argv[sys.argv.index('--json') + 1], 'w'), indent=1)
