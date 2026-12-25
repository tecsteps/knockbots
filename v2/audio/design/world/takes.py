#!/usr/bin/env python3
"""Are the takes of a sound really different, do they start at once and end in silence? usage: takes.py [group/name ...]
Per family: the highest normalised cross-correlation of any two takes (1 = the same recording again; over 0.6 fails; 0.75 for the clock and the detents, which are one mechanism on purpose), per clip the time from 10 % to
6 dB under the peak of the first 150 ms, and the level of the last 2 ms and the biggest step in the last 20 ms against the peak (over -50 dB fails)."""
import glob, os, re, sys
import numpy as np, soundfile as sf
from scipy import signal
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'content/clips/world'); fam = {}; bad = 0
for f in sorted(glob.glob(ROOT + '/*/*.flac')):
    n = os.path.relpath(f, ROOT)[:-5]
    if n.startswith('ir/') or (sys.argv[1:] and not any(n.startswith(a) for a in sys.argv[1:])): continue
    fam.setdefault(re.sub(r'_\d+$', '', n), []).append((n, sf.read(f, always_2d=True)[0].mean(1)))
for k, v in fam.items():
    line, worst = [], (0, '')
    for n, x in v:
        p = np.abs(x).max(); e = np.sqrt(np.convolve(x ** 2, np.ones(24) / 24, 'same')); i = int(np.argmax(e > e.max() * .1)); j = i + int(np.argmax(e[i:i + 7200])); q = i + int(np.argmax(e[i:i + 7200] > e[j] * .5)); att = (q - i) / 48
        end, step = 20 * np.log10(np.abs(x[-96:]).max() / p + 1e-9), 20 * np.log10(np.abs(np.diff(x[-960:], append=0)).max() / p + 1e-9); one = len(v) > 1 or not re.search(r'/(hall|works|furnace|city|rain|vent|sign|hull|air|garden|crickets|water|day|fall|circuit)$', n)
        if one and max(end, step) > -50: bad += 1; line.append(f'!{n[-2:]} END {end:.0f}/{step:.0f}')
        line.append(f'{att:.0f}')
    for a in range(len(v)):
        for b in range(a):
            x, y = v[a][1], v[b][1]; c = np.abs(signal.correlate(x, y, 'full', 'fft')).max() / (np.linalg.norm(x) * np.linalg.norm(y) + 1e-12)
            if c > worst[0]: worst = (c, f'{v[b][0][-1]}/{v[a][0][-1]}')
    top = .75 if k in ('round/tick', 'ui/detent', 'ui/pawl') else .6; bad += worst[0] > top; print(f'{k:22s} {len(v):2d} takes  {"SAME " if worst[0] > top else ""}{worst[0]:.2f} {worst[1]:4s}  attack ms: {" ".join(line)}')
print('faults:', bad); sys.exit(bad > 0)
