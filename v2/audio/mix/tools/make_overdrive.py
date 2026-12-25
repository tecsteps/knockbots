#!/usr/bin/env python3
"""make_overdrive.py: the clips of the arena Overdrive, a techno hall with a crowd of machines, into mix/clips/mix/overdrive (+ overdrive.json: made from).
The track itself plays in the engine. These are the sounds of the room around it: the crowd far behind the light, truss motors, moving heads that turn, lamps that click, fog jets.
Recordings only. A crowd of machines: people cheering, a little lower, with sheet metal and servos in between."""
import json, os, sys
me = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, me + '/../../design/machines/build'); A = me + '/../../'
import numpy as np, soundfile as sf
from scipy.signal import resample_poly
from dsp import *
OUT = me + '/../clips/mix/overdrive'; os.makedirs(OUT, exist_ok=True); made = {}; WM = json.load(open(A + 'design/world/clips-made-from.json')); IMP = json.load(open(A + 'design/impacts/sources.json'))['clips']; rnd = np.random.default_rng(5)
def srcs(k): return sorted({y for x in WM[k] for y in ([] if x == 'ir:' + k[3:] else srcs('ir/' + x[3:]) if x.startswith('ir:') else [x])})
def load(p):
    x, sr = sf.read(p, always_2d=True); return resample_poly(x, SR, sr, axis=0) if sr != SR else x
def lib(k): return load(f'{A}library/{k}.flac').mean(1)
def save(name, x, src, peak=-3):
    x = x if x.ndim == 2 else x[:, None]; x = x / np.abs(x).max() * g(peak); sf.write(f'{OUT}/{name}.flac', x, SR, subtype='PCM_16'); made[f'mix/overdrive/{name}'] = sorted(set(src))
def slower(x, semi): k = 2 ** (semi / 12); return np.interp(np.arange(int(len(x) / k)) * k, np.arange(len(x)), x)
def fade(x, a, b): x = x.copy(); n, m = int(a * SR), int(b * SR); x[:n] *= np.linspace(0, 1, n) ** 2; x[-m:] *= np.linspace(1, 0, m) ** 2; return x
def norm(x, db): return x / (np.sqrt(np.mean(x ** 2)) + 1e-9) * g(db)
def put(o, x, at, k=1):
    i = int(at * SR); n = min(len(x), len(o) - i)
    if n > 0: o[i:i + n] += x[:n] * k
def ring(x, n):      # n seconds without an audible join: the end is faded over the start
    n, m = int(n * SR), int(1.2 * SR); x = np.concatenate([x] * int(np.ceil((n + m) / len(x) + 1)))[:n + m]; w = np.linspace(0, 1, m); y = x[:n].copy(); y[:m] = x[:m] * np.sqrt(w) + x[n:n + m] * np.sqrt(1 - w); return y
def pieces(l, n):    # recordings one after the other, joined with long fades
    o = np.zeros(int((n + 3) * SR)); at = 0; i = 0
    while at < n: x = fade(l[i % len(l)], 1.5, 1.5); put(o, x, at); at += len(x) / SR - 1.5; i += 1
    return ring(o[int(1.5 * SR):], n)
TIN = [f'debris/{k}' for k in ('light_rattle_01', 'toolbox_01', 'machine_rattle_01') if os.path.exists(f'{A}library/debris/{k}.flac')]; LENS = [f'servo/lens_focus_{i:02d}' for i in (2, 4, 5, 6, 7, 8)]

far = ['crowd/stadium_istanbul_01', 'crowd/stadium_sunderland_01']      # a brighter bed with nearer voices and a larger room (response a third slower) lost two blind comparisons of two against this one
x = norm(lp(hp(pieces([slower(lib(k), -4) for k in far], 22), 120), 1900), -20) + norm(lp(ring(lib('fan/ventilation_02'), 22), 900), -30); save('hall', x, far + ['fan/ventilation_02'], -6)
for i, (k, a, n) in enumerate([('cheer_01', 1.2, 3.4), ('cheer_03', .8, 3.4), ('cheer_05', .5, 3.0)]):
    c = lp(hp(slower(lib('crowd/' + k)[int(a * SR):int((a + n) * SR)], -2), 160), 4200); o = norm(fade(c, .25, 1.4), -20); use = ['crowd/' + k]
    for j in range(9): t = TIN[j % len(TIN)] if j % 2 and TIN else LENS[j % len(LENS)]; use.append(t); s = lib(t)[:int(.5 * SR)]; put(o, norm(lp(fade(slower(s, -rnd.integers(0, 5)), .004, .15), 5200), -36 if j % 2 else -43), rnd.uniform(.1, len(o) / SR - .9))
    save(f'cheer_{i + 1}', o, use)
for i, k in enumerate(('crane_start_stop_01', 'gantry_move_05', 'gantry_move_06')):      # a truss on its chain motors
    c = slower(lib('motor/' + k), -2); o = norm(fade(lp(hp(c, 60), 3400), .03, .12), -20); ch = lib('chain/rattle_01')[:len(o)]; put(o, norm(fade(hp(ch, 500), .1, .3), -31), .05); save(f'truss_{i + 1}', o, ['motor/' + k, 'chain/rattle_01'])
V = lib('servo/window_lift_01')
for i, (x, a, d, st, k) in enumerate([(V, .2, .5, 1, 'window_lift_01'), (V, .2, .5, 4, 'window_lift_01'), (V, 2.5, .55, 2, 'window_lift_01'), (V, .5, .6, 3, 'window_lift_01'), (V, 1.3, .45, 5, 'window_lift_01'), (V, 1.3, .45, 2, 'window_lift_01')]):      # a row of moving heads turns: one motor three times, not quite together
    s = fade(slower(x[int(a * SR):int((a + d) * SR)], st), .06, .14); o = np.zeros(int(len(s) * 1.15) + int(.12 * SR))
    for j in range(3): put(o, slower(s, (0, -1.2, .8)[j]), j * .045, (1, .6, .5)[j])
    save(f'head_{i + 1}', fade(lp(hp(o, 120), 4500), .01, .05), ['servo/' + k])
for i in range(1, 5): save(f'lamp_{i}', fade(lp(lib(f'mechanism/lock_{(1, 5, 6, 9)[i - 1]:02d}'), 6500), .001, .05), [f'mechanism/lock_{(1, 5, 6, 9)[i - 1]:02d}'])
for i, k in enumerate(('air_burst_02', 'suction_vent_01', 'loader_relief_01')):      # fog jets
    p = ('pneumatic/' if i < 2 else 'hydraulic/') + k; save(f'fog_{i + 1}', fade(lp(hp(lib(p), 300), 7500), .01, .3), [p])
save('lamps', lib('electric/lamps_power_up_01'), ['electric/lamps_power_up_01'])
save('ir', load(f'{A}design/world/content/clips/world/ir/ironworks.flac'), srcs('ir/ironworks'))
F = A + 'design/impacts/content/clips/floors/neon_heights'
for k in sorted(f[:-5] for f in os.listdir(F)): save('floor_' + k, load(f'{F}/{k}.flac'), IMP[f'floors/neon_heights/{k}'], -1)
json.dump(made, open(me + '/../clips/overdrive.json', 'w'), indent=1); print(len(made), 'clips')
