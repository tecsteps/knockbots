#!/usr/bin/env python3
"""Contact sheet: waveform and spectrogram of many files on one picture, to check a selection by eye.

usage: sheet.py OUT.png FILE...        (up to about 24 files read well)
"""
import os, sys
import numpy as np, soundfile as sf
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt

out, files = sys.argv[1], sys.argv[2:]
cols = 6
rows = -(-len(files) // cols)
fig, ax = plt.subplots(rows * 2, cols, figsize=(cols * 3.1, rows * 2.7), squeeze=False,
                       gridspec_kw=dict(height_ratios=[1, 2.4] * rows, hspace=.12, wspace=.12))
for a in ax.flat:
    a.axis('off')
for k, f in enumerate(files):
    x, sr = sf.read(f, always_2d=True); x = x.mean(1)
    a, b = ax[k // cols * 2, k % cols], ax[k // cols * 2 + 1, k % cols]
    n = max(1, len(x) // 700)
    y = x[:len(x) // n * n].reshape(-1, n)
    a.fill_between(np.arange(len(y)), y.min(1), y.max(1), color='#1f4e79', lw=0); a.set_ylim(-1, 1)
    a.set_title(f"{os.path.basename(os.path.dirname(f))}/{os.path.basename(f)[:-5]}  {len(x) / sr:.1f}s"[-44:], fontsize=7, pad=2)
    nf = 1024
    h = max(64, len(x) // 500)
    x = np.pad(x, (0, max(0, nf * 2 - len(x))))
    fr = np.lib.stride_tricks.sliding_window_view(x, nf)[::h] * np.hanning(nf)
    s = 20 * np.log10(np.abs(np.fft.rfft(fr)).T + 1e-7)
    fq = np.fft.rfftfreq(nf, 1 / sr)
    g = np.geomspace(60, 22000, 160)
    s = s[np.searchsorted(fq, g).clip(0, len(fq) - 1)]
    b.imshow(s, origin='lower', aspect='auto', cmap='magma', vmin=s.max() - 80, vmax=s.max())
    b.axis('on'); b.set_xticks([])
    b.set_yticks([np.searchsorted(g, v) for v in (100, 1000, 10000)], ['100', '1k', '10k'], fontsize=6)
fig.savefig(out, dpi=75, bbox_inches='tight')
