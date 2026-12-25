#!/usr/bin/env python3
"""Workshop sounds from ../../../library as playable percussion (sources: library/library.json). usage: bank_lib.py BANK_DIR"""
import json, os, sys, numpy as np, soundfile as sf
from bank import loud
L = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../library'); J = {f['path']: f for f in json.load(open(L + '/library.json'))['files']}
n2 = lambda p, a, b: [f'{p}_{i:02d}' for i in range(a, b + 1)]
SETS = dict(w_click=n2('ratchet/wrench_click', 1, 13), w_drill=n2('ratchet/drill_click', 1, 6), w_lock=n2('mechanism/lock', 1, 12), w_shut=n2('mechanism/shutter', 2, 6), w_spring=n2('spring/scissor_spring', 1, 5), w_hose=n2('pneumatic/hose_coupler', 1, 5), w_vent=n2('pneumatic/exhaust_vent', 1, 9), w_pawl=n2('ratchet/hoist_pawl', 1, 2),
    w_box=n2('mechanism/toolcase', 1, 2) + ['mechanism/drawer_01', 'mechanism/drill_mode_lever_01'], w_clank=n2('impact/clank', 1, 8), w_run=n2('airtool/nut_runner_medium', 1, 2) + ['airtool/nut_runner_high_02', 'airtool/nut_runner_ramp_03'], w_wind=['gear/generator_crank_01', 'gear/cog_wheel_01', 'ratchet/percussion_slow_02'])
if __name__ == '__main__':
    for n, fs in SETS.items():
        regs, ch, pos = [], [], 0
        for i, f in enumerate(fs):
            x, sr = sf.read(f'{L}/{f}.flac', dtype='float32', always_2d=True); assert sr == 48000; a = max(0, int((J[f + '.flac']['measured'].get('contact_s') or 0) * sr) - 96)
            if n in ('w_run', 'w_wind'): a = 0
            x = np.repeat(x[a:a + int((2.6 if n not in ('w_click', 'w_lock', 'w_drill') else .5) * sr)].mean(1, keepdims=True), 2, 1); x[:48] *= np.linspace(0, 1, 48)[:, None]; k = min(len(x) // 3, 9600); x[-k:] *= np.linspace(1, 0, k)[:, None] ** 2
            regs.append(dict(art='', note=None, vel=4., rr=i + 1, at=pos, n=len(x), loud=float(loud(x, True)), attack=.001, path='library/' + f)); ch.append(x); pos += len(x)
        np.save(f'{sys.argv[1]}/{n}.npy', np.concatenate(ch).astype('f4')); json.dump(regs, open(f'{sys.argv[1]}/{n}.json', 'w')); print(n, len(regs))
