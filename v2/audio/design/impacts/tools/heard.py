#!/usr/bin/env python3
"""heard.py REND_DIR: the same separation test on finished hits and slams as the game plays them (contact, weight, armour, loose
parts, room, limiter together), and the level of the ten armours. Clips alone can pass while the mix hides them."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from armour import P
SR = 48000; D = sys.argv[1]; out = []


def spec(x):
    from scipy import signal
    e = np.geomspace(60, 14000, 19); o = []
    for a, b in ((0, 3000), (3000, 12000), (12000, 36000)): f, p = signal.welch(x[a:b], SR, nperseg=min(2048, b - a), nfft=4096); o.append([10 * np.log10(p[(f >= u) & (f < v)].sum() + 1e-9) for u, v in zip(e, e[1:])])
    o = np.array(o); return (o - o[0].mean()).ravel()
def load(n): x = np.fromfile(f'{D}/{n}__v2.f32', '<f4').reshape(-1, 2).mean(1); return np.pad(x[4800:], (0, SR))
def test(name, keys, prefix, need=80):
    v = {k: [load(f'{prefix}_{k}_{i}') for i in (1, 2, 3)] for k in keys}; X = np.array([spec(x) for k in keys for x in v[k]]); y = np.array([k for k in keys for _ in v[k]]); wrong = []
    for i in range(len(X)):
        d = np.abs(X - X[i]).mean(1); own = np.arange(len(X)) != i; p = min(keys, key=lambda k: d[(y == k) & own].mean())
        if p != y[i]: wrong.append(f'{y[i]}>{p}')
    r = 100 * (1 - len(wrong) / len(X)); print(f'finished {name}: {r:.0f} % nearest to their own (chance {100 / len(keys):.0f} %)', ' '.join(wrong))
    for k in keys:
        l = []
        for x in v[k]: c = np.concatenate([[0], np.cumsum(x ** 2)]); l.append(10 * np.log10((c[2400:] - c[:-2400]).max() / 2400))
        print(f'  {k:14s} loudest 50 ms {np.mean(l):6.1f} dBFS ({min(l):.1f} to {max(l):.1f})')
    return r >= need
a = test('hits', list(P), 'hit'); b = test('slams', ['neon_heights', 'sunset_shrine', 'ironworks', 'earthrise', 'lost_circuit'], 'floor'); sys.exit(not (a and b))
