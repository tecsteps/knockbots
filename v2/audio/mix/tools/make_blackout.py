#!/usr/bin/env python3
"""make_blackout.py: the clips of the arena Blackout, a dark flooded hall whose only light is on the robots, into mix/clips/mix/blackout (+ blackout.json: made from).
It is quiet on purpose: rain that leaks through a submarine bunker, single drops far apart, a hull that moves somewhere, no mains hum (the power is off). Copies of clips that another
arena uses get their own name, because a clip shared by two arenas would move into the pack of every fight. Also the time-up signal of all arenas: a steam whistle, a fifth lower."""
import json, os, sys
me = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, me + '/../../design/machines/build'); A = me + '/../../'
import numpy as np, soundfile as sf
from scipy.signal import resample_poly
from dsp import *
OUT = me + '/../clips/mix/blackout'; os.makedirs(OUT, exist_ok=True); made = {}; WM = json.load(open(A + 'design/world/clips-made-from.json')); IMP = json.load(open(A + 'design/impacts/sources.json'))['clips']
def srcs(k): return sorted({y for x in WM[k] for y in ([] if x == 'ir:' + k[3:] else srcs('ir/' + x[3:]) if x.startswith('ir:') else [x])})
def load(p):
    x, sr = sf.read(p, always_2d=True); return resample_poly(x, SR, sr, axis=0) if sr != SR else x
def save(name, x, src, peak=-3): x = x / np.abs(x).max() * g(peak); sf.write(f'{OUT}/{name}.flac', x, SR, subtype='PCM_16'); made[f'mix/blackout/{name}'] = sorted(set(src))
def slower(x, semi): k = 2 ** (semi / 12); t = np.arange(int(len(x) / k)) * k; return np.stack([np.interp(t, np.arange(len(x)), c) for c in x.T], 1)      # lower and longer
def filt(x, f): return np.stack([f(c) for c in x.T], 1)
W = lambda k: load(f'{A}design/world/content/clips/world/{k}.flac')

x = load(A + 'design/world/sources/sub_base_rain.flac'); x = x[SR // 2:-SR // 2]; save('hall', filt(slower(x[:46 * SR], -3), lambda c: lp(c, 5200)), ['src/sub_base_rain'])
for i in range(1, 8): save(f'drop_{i}', filt(slower(W(f'jungle/drop_{i}'), -3 - i % 3), lambda c: lp(c, 6000)), srcs(f'jungle/drop_{i}'))
for i in range(1, 5): save(f'strain_{i}', slower(W(f'earth/strain_{i}'), -5), srcs(f'earth/strain_{i}'))
for i in range(1, 7): save(f'knock_{i}', filt(slower(W(f'earth/knock_{i}'), -5), lambda c: lp(c, 1600)), srcs(f'earth/knock_{i}'))
save('ir', slower(W('ir/ironworks'), -2), srcs('ir/ironworks'))
wet = load(A + 'library/water/waterfall_01.flac').mean(1)
for i in range(5):      # water thrown up: wide and fast for a fallen machine, small and dull for a sole
    c = wet[int((.3 + i * 1.05) * SR):][:SR]; t = np.arange(len(c)) / SR
    save(f'splash_{i + 1}', (hp(c, 250) * np.minimum(t / .03, 1) * np.exp(-t / .22))[:, None], ['water/waterfall_01']); s = c[:int(.32 * SR)]; t = t[:len(s)]; save(f'wade_{i + 1}', (lp(hp(s, 300), 3800) * np.minimum(t / .035, 1) * np.exp(-t / .07))[:, None], ['water/waterfall_01'])
for k in sorted(f[:-5] for f in os.listdir(A + 'design/impacts/content/clips/floors/neon_heights')): save('floor_' + k, load(f'{A}design/impacts/content/clips/floors/neon_heights/{k}.flac'), IMP[f'floors/neon_heights/{k}'], -1)
lamp = load(A + 'library/electric/lamps_power_up_01.flac').mean(1); save('lamps', lamp[:, None], ['electric/lamps_power_up_01'])
for i in range(1, 5): save(f'door_{i}', filt(slower(W(f'earth/hull_hit_{i}'), -4), lambda c: c), srcs(f'earth/hull_hit_{i}'))

# The recording holds two short toots of a real whistle. The second one is held: its steady middle goes on under new steam, a fifth lower, with the recorded start and end.
w = load(A + 'library/steam/whistle_01.flac').mean(1); cut = lambda a, b: w[int(a * SR):int(b * SR)]; mid = extend(cut(4.41, 4.53) - np.mean(cut(4.41, 4.53)), .75, seed=3); k = int(.02 * SR); r = np.linspace(0, 1, k) ** .5
x = np.concatenate([cut(4.385, 4.43), mid * (np.sqrt(np.mean(cut(4.43, 4.5) ** 2)) / np.sqrt(np.mean(mid ** 2))), cut(4.49, 4.56)]); x = x if len(x) else w; hiss = hp(load(A + 'library/steam/hiss_01.flac').mean(1)[SR:SR + len(x)], 1500); x = x + hiss * np.sqrt(np.mean(x ** 2)) / np.sqrt(np.mean(hiss ** 2)) * g(-14)
x = slower(x[:, None], -6); x[:200] *= np.linspace(0, 1, 200)[:, None]; x[-3000:] *= np.linspace(1, 0, 3000)[:, None]; save('../time_up', x, ['steam/whistle_01', 'steam/hiss_01']); made['mix/time_up'] = made.pop('mix/blackout/../time_up')
json.dump(made, open(me + '/../clips/blackout.json', 'w'), indent=1); print(len(made), 'clips')
