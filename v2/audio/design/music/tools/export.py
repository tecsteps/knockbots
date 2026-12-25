#!/usr/bin/env python3
"""Cut rendered loops into segments of four bars and write clips and definitions.
usage: export.py MIX_DIR ENDING_DIR CONTENT_DIR
Neighbouring segments overlap by 20 ms and cross-fade, so their sum is the uncut loop. _start is the introduction,
heard once; _again is segment 01 with the ring-out of the loop's end in front, and the loop goes on with segment 02."""
import json, os, sys, glob
import numpy as np, soundfile as sf
from pieces import PIECES
from endings import E
mix, end, out = sys.argv[1:4]; SR = 48000; X = 960; SEG = 4
GAIN = dict(neon_heights=1, sunset_shrine=1, ironworks=1, earthrise=1, lost_circuit=1, menu=1, select=0)       # files are at -17 LUFS, so that the limiter hardly works; the game adds the last decibel
def save(p, x): f = f'{out}/clips/{p}.flac'; os.makedirs(os.path.dirname(f), exist_ok=True); r = np.random.default_rng(1); sf.write(f, np.clip(x + (r.random(x.shape) - r.random(x.shape)) / 32768, -1, 1), SR, subtype='PCM_16')
os.makedirs(f'{out}/music', exist_ok=True)
for f in glob.glob(f'{out}/clips/music/**/*.flac', recursive=True): os.remove(f)
for name, (_, bpm, bars) in PIECES.items():
    beat = 60 / bpm; L = SEG * 4 * beat; n = bars // SEG; stems = {}; N = int(round(bars * 4 * beat * SR)); up = np.linspace(0, 1, X)[:, None]
    for k in [os.path.basename(f).split('.')[1] for f in sorted(glob.glob(f'{mix}/{name}.*.wav'))]:
        x = sf.read(f'{mix}/{name}.{k}.wav')[0]; assert len(x) == N, (name, len(x), N); ids = [None]; y = np.concatenate([x, np.load(f'{mix}/{name}.{k}.again.npy')[:X + 8]])
        for i in range(1, n):
            a = int(round(i * L * SR)); z = y[a:int(round((i + 1) * L * SR)) + X].copy(); z[:X] *= up; z[-X:] *= up[::-1]; ids.append(f'music/{name}/{k}_{i:02d}'); save(ids[-1], z)
        c = np.load(f'{mix}/{name}.{k}.cold.npy')[:int(round(L * SR)) + X].copy(); c[-X:] *= up[::-1]; c[:48] *= up[::20]; save(f'music/{name}/{k}_start', c); c = np.load(f'{mix}/{name}.{k}.again.npy')[:int(round(L * SR)) + X].copy(); c[:X] *= up; c[-X:] *= up[::-1]; save(f'music/{name}/{k}_again', c); ids = [f'music/{name}/{k}_start', *ids[1:], f'music/{name}/{k}_again']
        stems[k] = ids
    d = dict(note=f'{bpm} bpm, {bars} bars; the first {SEG} are an introduction, the other {bars - SEG} repeat every {(bars - SEG) * 4 * beat:.1f} s', gain=GAIN[name], length=round(L, 6), loopFrom=2, stems=stems, beat=round(beat, 7))
    if 'fight' in stems: d['by'] = dict(fight=dict(param='fight', curve=[[0, -60], [1, 0]]), final=dict(param='intensity', curve=[[.55, -60], [.62, 0]])); d['switch'] = dict(fight=1, final=4); d['result'] = {k: f'{name}_{k}' for k in ('win', 'lose', 'draw')}
    json.dump(d, open(f'{out}/music/{name}.json', 'w'), indent=1)
    for kind in ('win', 'lose', 'draw') if name in E else ():
        x = sf.read(f'{end}/{name}_{kind}.wav')[0]; save(f'music/{name}/{kind}', x); json.dump(dict(note=f'{kind}: two bars and a chord that rings out; the calm layer fades in under its end, from the middle of the fifth bar', gain=GAIN[name], length=round(L, 6), loopFrom=3, stems=dict(base=[f'music/{name}/{kind}', *stems['base']]), beat=round(beat, 7), direct=True, first=round(18 * beat, 6), rise=round(8 * beat, 6)), open(f'{out}/music/{name}_{kind}.json', 'w'), indent=1)
json.dump({'music/*': dict(level=False, trim=False, channels=2, kbps=62)}, open(f'{out}/clips.json', 'w'), indent=1)
print('ok', len(glob.glob(f'{out}/clips/music/**/*.flac', recursive=True)), 'clips')
