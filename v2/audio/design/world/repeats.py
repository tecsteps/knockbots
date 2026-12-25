#!/usr/bin/env python3
"""Does material come back? Compares every 6 s passage of a long render with every other one: third-octave levels in 100 ms steps, each
band against its own median. 1 = the same recording again; one continuous field recording reaches 0.3 to 0.45. usage: repeats.py FILE.wav ...
Render first: SECONDS=150 node render.mjs dist DIR arenas"""
import sys
import numpy as np, soundfile as sf
from scipy import signal
for f in sys.argv[1:]:
    x = sf.read(f, always_2d=True)[0][5 * 48000:].mean(1); F, _, S = signal.stft(x, 48000, nperseg=4800, noverlap=0); P = np.abs(S) ** 2; w = 60
    B = np.stack([10 * np.log10(P[(F >= a * .89) & (F < a * 1.12)].sum(0) + 1e-14) for a in 60 * 2 ** (np.arange(25) / 3)]); B -= signal.medfilt(B, (1, 301))
    W = np.stack([B[:, i:i + w].ravel() for i in range(B.shape[1] - w)]); W -= W.mean(1, keepdims=True); W /= np.linalg.norm(W, axis=1, keepdims=True) + 1e-9; C = W @ W.T
    i, j = np.indices(C.shape); C[abs(i - j) < w] = -1; a, b = np.unravel_index(C.argmax(), C.shape); best = C.max(1)
    print(f'{f:40s} best match {C.max():.2f} ({a / 10 + 5:.0f} s = {b / 10 + 5:.0f} s), median {np.median(best):.2f}, passages over 0.5: {100 * (best > .5).mean():.0f} %')
