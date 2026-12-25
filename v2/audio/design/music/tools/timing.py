#!/usr/bin/env python3
"""Reads the music bus of a runtime fight back into its layers and shows when each one came in, against the beat.
usage: timing.py MIX_DIR RUNTIME_OUT [arena ...]"""
import sys, numpy as np, soundfile as sf
from scipy.signal import fftconvolve
from pieces import PIECES
mix, rt = sys.argv[1:3]; SR = 48000
for n in sys.argv[3:]:
    m = sf.read(f'{rt}/{n}.music.wav')[0].mean(1); beat = 60 / PIECES[n][1]; S = [sf.read(f'{mix}/{n}.{k}.wav')[0].mean(1) for k in ('base', 'fight', 'final')]; w = S[0][:int(3 * SR)]
    c = fftconvolve(m[:8 * SR], w[::-1], 'full')[len(w) - 1:]; off = int(np.abs(c[:5 * SR]).argmax()); W = 2400; T = min(len(m) - off, len(S[0])) // W; g = np.zeros((T, 3))
    for i in range(T):
        a = max(0, i - 1) * W; b = min((i + 2) * W, T * W); A = np.stack([s[a:b] for s in S], 1); g[i] = np.linalg.lstsq(np.concatenate([A, np.eye(3) * 1e-3]), np.concatenate([m[off + a:off + b], np.zeros(3)]), rcond=None)[0]
    ref = np.median(np.abs(g[:, 0])[:40]) + 1e-9; out = []
    for k, name in ((1, 'fight'), (2, 'final')):
        h = np.convolve(g[:, k] / ref, np.ones(3) / 3, 'same'); on = np.nonzero((h[:-6] > .5) & (np.lib.stride_tricks.sliding_window_view(h, 7).min(1) > .35)[:len(h) - 6])[0]
        if len(on): t = on[0] * W / SR; out.append(f'{name} at {off / SR + t:.2f} s = beat {t / beat:.2f}')
    print(f'{n}: music starts {off / SR:.3f} s, ' + ', '.join(out), flush=True)
