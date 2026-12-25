#!/usr/bin/env python3
"""Machine hits from ../../library as playable percussion for Ironworks and their sources in sources.json. usage: bank_lib.py BANK_DIR"""
import json, os, sys, numpy as np, soundfile as sf
from bank import loud
L = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../library'); LJ = json.load(open(L + '/library.json')); J = {f['path']: f for f in LJ['files']}
SETS = dict(lib_clank=[f'impact/clank_0{i}' for i in range(1, 9)], lib_boom=['impact/metal_boom_01', 'impact/metal_bang_01', 'impact/metal_bang_03', 'impact/huge_hammer_01'], lib_steam=[f'steam/burst_0{i}' for i in (1, 2, 3, 6, 8)])
for n, fs in SETS.items():
    regs, ch, pos = [], [], 0
    for i, f in enumerate(fs):
        x, sr = sf.read(f'{L}/{f}.flac', dtype='float32', always_2d=True); assert sr == 48000; a = max(0, int((J[f + '.flac']['measured'].get('contact_s') or 0) * sr) - 96); x = np.repeat(x[a:a + int(2.6 * sr)].mean(1, keepdims=True), 2, 1); x[:48] *= np.linspace(0, 1, 48)[:, None]; k = min(len(x) // 3, 9600); x[-k:] *= np.linspace(1, 0, k)[:, None] ** 2
        regs.append(dict(art='', note=None, vel=4., rr=i + 1, at=pos, n=len(x), loud=float(loud(x, True)), attack=.001, path='library/' + f)); ch.append(x); pos += len(x)
    np.save(f'{sys.argv[1]}/{n}.npy', np.concatenate(ch).astype('f4')); json.dump(regs, open(f'{sys.argv[1]}/{n}.json', 'w')); print(n, len(regs))
sj = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../sources.json'); j = json.load(open(sj)); use = [f + '.flac' for fs in SETS.values() for f in fs]; ids = sorted({J[f]['source'] for f in use})
j['library'] = dict(note='Recordings taken from the shared library (../../library); the evidence files named here are in that folder.', files=[dict(path='library/' + f, source=J[f]['source'], sha256=J[f]['sha256']) for f in use], sources={i: {k: v for k, v in LJ['sources'][i].items() if k != 'source_measured'} for i in ids}); json.dump(j, open(sj, 'w'), indent=0); print(len(ids), 'library sources recorded')
