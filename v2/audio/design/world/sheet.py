#!/usr/bin/env python3
"""Spectrogram sheets: one row per file, same axes and the same dB range, each row matched in loudness for the picture only.
usage: sheet.py OUT.png "label=file.wav" ...      or as a module: sheet(out, [(label, file)], title)"""
import sys
import numpy as np, soundfile as sf
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy import signal
from dsp import SR, lufs, peak


def facts(x):
    m = x.mean(1); S = np.abs(np.fft.rfft(m)) ** 2; f = np.fft.rfftfreq(len(m), 1 / SR); s = S.sum() + 1e-20
    side = ((x[:, 0] - x[:, -1]) ** 2).mean() / (((x[:, 0] + x[:, -1]) ** 2).mean() + 1e-20)
    p, r = peak(x), 10 * np.log10((x ** 2).mean() + 1e-12)
    return dict(lufs=round(float(lufs(x)), 1), true_peak=round(float(p), 1), crest=round(float(p - r), 1), centroid_hz=round(float((S * f).sum() / s)),
                share_pct=[round(float(100 * S[(f >= a) & (f < b)].sum() / s)) for a, b in ((20, 80), (80, 300), (300, 2000), (2000, 8000), (8000, 24000))],
                side_db=round(float(10 * np.log10(side + 1e-9)), 1))


def sheet(out, rows, title='', seconds=None):
    data = []
    for label, f in rows:
        x, sr = sf.read(f, always_2d=True)
        if sr != SR: x = signal.resample_poly(x, SR, sr)
        data.append((label, x if seconds is None else x[:int(seconds * SR)]))
    dur = max(len(x) for _, x in data) / SR; res = []
    fig, ax = plt.subplots(len(data), 1, figsize=(15, 2.5 * len(data) + .6), squeeze=False, layout='constrained')
    for (label, x), a in zip(data, ax[:, 0]):
        k = facts(x); res.append(k); m = x.mean(1); n = 4096 if dur > 8 else 1024
        if len(m) < n: m = np.pad(m, (0, n - len(m)))
        f, t, S = signal.spectrogram(m, SR, 'hann', n, max(0, n - max(64, int(dur * SR / 1500))), mode='psd'); D = 10 * np.log10(S + 1e-14); top = np.percentile(D, 99.8)
        g = np.geomspace(40, 20000, 260); L = D[np.clip(np.searchsorted(f, g), 0, len(f) - 1)]; y = lambda h: np.log(h / 40) / np.log(500)
        a.imshow(L, origin='lower', aspect='auto', extent=(0, len(m) / SR, 0, 1), vmin=top - 75, vmax=top, cmap='magma', interpolation='nearest'); a.set_xlim(0, dur); a.set_ylim(0, 1); a.set_yticks([y(100), y(1000), y(10000)], ['100', '1k', '10k']); a.set_facecolor('black')
        a.set_title(f"{label}     {k['lufs']} LUFS, true peak {k['true_peak']} dB, crest {k['crest']} dB, centroid {k['centroid_hz']} Hz, energy <80/<300/<2k/<8k/air {'/'.join(map(str, k['share_pct']))} %, side {k['side_db']} dB", fontsize=8.5, loc='left')
    if title: fig.suptitle(title, fontsize=11)
    fig.savefig(out, dpi=85); plt.close(fig); return res


if __name__ == '__main__': print(*sheet(sys.argv[1], [a.split('=', 1) for a in sys.argv[2:]]), sep='\n')
