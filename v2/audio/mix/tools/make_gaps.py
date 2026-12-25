#!/usr/bin/env python3
"""make_gaps.py: clips for what was seen but not heard in the arenas (../gaps.mjs), into mix/clips/mix/gaps (+ gaps.json: made from). Recordings only."""
import json, os, sys
me = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, me + '/../../design/machines/build'); A = me + '/../../'
import numpy as np, soundfile as sf
from scipy.signal import resample_poly
from dsp import *
OUT = me + '/../clips/mix/gaps'; os.makedirs(OUT, exist_ok=True); made = {}
def lib(k): x, sr = sf.read(f'{A}library/{k}.flac', always_2d=True); x = resample_poly(x, SR, sr, axis=0) if sr != SR else x; return x.mean(1)
def slower(x, semi): k = 2 ** (semi / 12); return np.interp(np.arange(int(len(x) / k)) * k, np.arange(len(x)), x)
def cut(x, a, d, i, o): x = x[int(a * SR):int((a + d) * SR)].copy(); n, m = min(int(i * SR), len(x)), min(int(o * SR), len(x)); x[:n] *= np.linspace(0, 1, n) ** 1.5; x[-m:] *= np.linspace(1, 0, m) ** 1.5; return x
def save(name, x, src): x = x / np.abs(x).max() * g(-3); sf.write(f'{OUT}/{name}.flac', x[:, None], SR, subtype='PCM_16'); made[f'mix/gaps/{name}'] = src
rk = 'rain/steady_01'; R = lib(rk)
for i in range(4): k = f'foot/gravel_step_0{i % 3 + 1}'; s = lib(k); s = np.concatenate([s, s[::-1]]); s = cut(np.resize(slower(s, 4), int(.5 * SR)), 0, .42, .16, .24); w = cut(R, .3 + i * .7, .42, .17, .23); save(f'broom_{i + 1}', lp(hp(s / np.abs(s).max() * .5 + w / np.abs(w).max(), 900), 6500), [k, rk])      # twigs over stone: grit and many fine points
for i, (k, st) in enumerate((('bell/hand_nepal_01', 5), ('bell/hand_nepal_01', 8), ('bell/hand_nepal_01', 3))): x = slower(lib(k), st); save(f'chime_{i + 1}', hp(cut(x, 0, min(2.2, len(x) / SR), .001, 1.2), 500), [k])
for i, k in enumerate(('scrape/disk_on_concrete_01', 'scrape/on_stone_03')): x = slower(lib(k), -4); save(f'rake_{i + 1}', lp(cut(x, 0, min(1.1, len(x) / SR), .12, .4), 3500), [k])
for i, k in enumerate(('chain/rattle_01', 'chain/rattle_02')): save(f'hoist_{i + 1}', lp(cut(slower(lib(k), -5), .1, 1.3, .06, .8), 4000), [k])
json.dump(made, open(me + '/../clips/gaps.json', 'w'), indent=1); print(len(made), 'clips')
