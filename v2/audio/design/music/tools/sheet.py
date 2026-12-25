#!/usr/bin/env python3
"""Spectrogram sheet: every file as one row with log-frequency spectrogram and loudness curve. usage: sheet.py OUT.png [--bars SECONDS_PER_BAR] label=file ..."""
import sys, os, warnings; warnings.filterwarnings('ignore')
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, numpy as np, subprocess, soundfile as sf, pyloudnorm, io
from scipy import signal
a = sys.argv[1:]; bar = 0
if '--bars' in a: i = a.index('--bars'); bar = float(a[i + 1]); del a[i:i + 2]
out, *rows = a; fig, ax = plt.subplots(len(rows), 1, figsize=(17, 2.9 * len(rows)), squeeze=False)
for r, q in zip(rows, ax[:, 0]):
    lab, _, f = r.partition('='); raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '2', '-ar', '48000', '-f', 'f32le', '-'], capture_output=True).stdout; x = np.frombuffer(raw, 'f4').reshape(-1, 2); m = x.mean(1); sec = len(m) / 48000
    F, T, S = signal.spectrogram(m, 48000, nperseg=4096, noverlap=4096 - max(256, int(len(m) / 1700)), mode='psd'); g = np.geomspace(30, 18000, 300); D = 10 * np.log10(np.stack([np.interp(g, F, S[:, j]) for j in range(S.shape[1])], 1) * g[:, None] + 1e-14); q.pcolormesh(T, g, D, vmin=D.max() - 65, vmax=D.max() - 3, cmap='magma', shading='auto', rasterized=True); q.set_yscale('log'); q.set_ylim(30, 18000); q.set_yticks([50, 100, 200, 500, 1000, 2000, 5000, 10000], ['50', '100', '200', '500', '1k', '2k', '5k', '10k'])
    M = pyloudnorm.Meter(48000); w, h = 3 * 48000, 24000; t = np.arange(0, len(m) - w, h); L = [M.integrated_loudness(x[i:i + w]) for i in t] if len(t) else []
    b = q.twinx(); b.plot((t + w / 2) / 48000, L, color='#7fe0ff', lw=1.4); b.set_ylim(-45, 0); b.set_ylabel('LUFS, 3 s')
    I = M.integrated_loudness(x) if sec > .5 else -99; tp = 20 * np.log10(np.abs(signal.resample_poly(x, 4, 1, axis=0)).max() + 1e-9); q.set_title(f'{lab}   {sec:.1f} s   {I:.1f} LUFS   {tp:.1f} dBTP   crest {20 * np.log10(np.abs(x).max() / np.sqrt((x ** 2).mean())):.1f} dB', loc='left', fontsize=10); q.set_xlim(0, sec)
    if bar: [q.axvline(k * bar * 4, color='w', lw=.4, alpha=.5) for k in range(1, int(sec / bar / 4))]
plt.tight_layout(); plt.savefig(out, dpi=75)
