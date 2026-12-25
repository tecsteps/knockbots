#!/usr/bin/env python3
"""How far single events stand out of the beds: for each event of stem_<arena>_events.wav the best third-octave band,
its loudest 100 ms against the median of the bed in that band. usage: audible.py RENDER_DIR"""
import collections, json, os, sys
import numpy as np, soundfile as sf
from scipy import signal
D = sys.argv[1]; C = 50 * 2 ** (np.arange(23) / 3)
def bands(x):
    f, t, S = signal.stft(x.mean(1), 48000, 'hann', 4800, 2400); P = np.abs(S) ** 2
    return t, np.stack([P[(f >= c * .89) & (f < c * 1.12)].sum(0) for c in C]) + 1e-14
for a in ('neon_heights', 'sunset_shrine', 'ironworks', 'earthrise', 'lost_circuit'):
    t, B = bands(sf.read(f'{D}/stem_{a}_beds.wav')[0]); _, E = bands(sf.read(f'{D}/stem_{a}_events.wav')[0]); hot = np.median(B[:, t > 60], 1); res = collections.defaultdict(list)
    for at, sound, *_ in json.load(open(f'{D}/stem_{a}_events.events.json'))['log']:
        w = (t >= at - .05) & (t < at + 3); r = 10 * np.log10(E[:, w].max(1) / hot); k = int(r.argmax()); res[sound].append((r[k], C[k]))
    print(a); [print(f'   {s:16s} {len(v):3d} x  {np.median([q[0] for q in v]):5.1f} dB over the bed (from {min(q[0] for q in v):5.1f} to {max(q[0] for q in v):5.1f}), mostly at {np.median([q[1] for q in v]):5.0f} Hz') for s, v in sorted(res.items())]
