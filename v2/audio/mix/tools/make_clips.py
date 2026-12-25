#!/usr/bin/env python3
"""make_clips.py: the few clips that the final mix makes itself, from ../../library, into mix/clips/mix (flac, 48 kHz mono).
ONYX failing: hot metal that jumps, a short escape of steam and a dull knock. Replaces onyx/fault_1 to _4, whose steam came from
recordings whose Freesound page is gone (405754, 405755). What each clip is made of: mix/clips/sources.json"""
import json, os, numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt
me = os.path.dirname(os.path.abspath(__file__)); L = me + '/../../library/'; out = me + '/../clips/mix'; SR = 48000; os.makedirs(out, exist_ok=True); src = {}
def fall(x, sec): return x * np.exp(-np.arange(len(x)) / (sec * SR))
def cut(f, a, n):
    x, sr = sf.read(L + f + '.flac', dtype='float64', always_2d=True); assert sr == SR; x = x.mean(1)[int(a * SR):int((a + n) * SR)]; x = x / np.abs(x).max(); k = min(480, len(x) // 4); x[:48] *= np.linspace(0, 1, 48); x[-k:] *= np.linspace(1, 0, k); return x
hp = lambda x, f: sosfilt(butter(2, f, 'hp', fs=SR, output='sos'), x); lp = lambda x, f: sosfilt(butter(2, f, fs=SR, output='sos'), x)
rng = np.random.default_rng(4)
for i, (heat, steam, at, knock, kn) in enumerate([(0.3, 'steam/burst_04', 0, 'impact/metal_boom_01', .6), (1.4, 'steam/burst_06', 0, 'impact/metal_bang_01', .5), (3.0, 'steam/burst_08', 0, 'impact/crane_bang_01', .6), (3.6, 'steam/silo_release_03', 0, 'impact/metal_bang_04', .5), (4.7, 'steam/burst_04', .35, 'impact/crane_bang_01', .4)], 1):
    y = np.zeros(int(1.1 * SR)); parts = [('fire/hot_steel_on_wood_01', cut('fire/hot_steel_on_wood_01', heat, .5), .8, 0), (steam, fall(hp(cut(steam, at, .45), 700), .13), .5, .05), (knock, lp(cut(knock, 0, kn), 2600), .75, 0)]
    # the hot metal gives two or three uneven jumps, not one
    for d in np.cumsum(rng.uniform(.11, .24, 2)): parts.append(('fire/hot_steel_on_wood_01', cut('fire/hot_steel_on_wood_01', heat + .5 + d, .12), rng.uniform(.2, .45), d))
    for f, x, g, d in parts: a = int(d * SR); x = x[:len(y) - a]; y[a:a + len(x)] += g * x
    y[-2400:] *= np.linspace(1, 0, 2400); sf.write(f'{out}/onyx_fault_{i}.flac', y / np.abs(y).max() * .5, SR, subtype='PCM_16'); src[f'mix/onyx_fault_{i}'] = sorted({p[0] for p in parts})
# Single lines that ring or squeal: the crash recordings hold sliding squeals near 2 kHz that came back in every fight, the grating of the
# Ironworks rang like a pot, bronze and thin sheets like cookware (both found by a listener, then measured). A line that stands out of its
# surroundings after the first 60 ms is taken down, by `depth` dB at most; the blow itself stays. replaces: old clip -> new clip, applied by mix.mjs
from scipy.signal import stft, istft
from scipy.ndimage import median_filter
CL = me + '/../../design/impacts/content/clips/'; made = json.load(open(me + '/../../design/impacts/sources.json'))['clips']; swap = {}
TAME = [(f'impacts/ko_0{i}', 24) for i in (1, 2, 3)] + [(f'impacts/shear/big_0{i}', 24) for i in range(1, 7)] + [(f'impacts/rising_0{i}', 24) for i in range(1, 6)] + [(f'floors/ironworks/{k}_0{i}', 9) for k, n in (('slam', 5), ('fall', 4)) for i in range(1, n + 1)] + [(f'robots/{r}/heavy_0{i}', 8) for r in ('viper', 'anubis') for i in range(1, 7)]
# Found in the recorded fight (squeal at 0:19 to 0:21, "piercing"): RONIN's blade leaves its rail with lines up to 50 % of its energy at 1.9 and 7.6 kHz. The same search over all
# clips found bolts, fragments and shorn brackets that are nearly one pure tone, and FROST's plates.
TAME += [(f'robots/ronin/{k}_0{i}', 20) for k, n in (('charge', 3), ('release', 3), ('wave', 3), ('hit', 4)) for i in range(1, n + 1)] + [(f'impacts/bolts_0{i}', 16) for i in range(1, 8)] + [(f'impacts/fragments_0{i}', 16) for i in range(1, 10)] + [(f'impacts/shear/small_0{i}', 20) for i in range(1, 10)] + [(f'impacts/guardbreak_0{i}', 16) for i in range(1, 6)] + [(f'robots/frost/{k}_0{i}', 11) for k, n in (('light', 7), ('heavy', 6), ('hit', 4)) for i in range(1, n + 1)] + [(f'robots/viper/light_0{i}', 10) for i in range(1, 8)] + [(f'robots/{r}/loose_0{i}', 10) for r in ('ronin', 'viper', 'anubis') for i in range(1, 10)]
TAME = [t for t in TAME if os.path.exists(f'{CL}{t[0]}.flac')]
for id, depth in TAME:
    x, sr = sf.read(f'{CL}{id}.flac', dtype='float64', always_2d=True); o = np.zeros_like(x)
    for c in range(x.shape[1]):
        f, t, Z = stft(x[:, c], sr, nperseg=2048, noverlap=1536); a = np.abs(Z); base = median_filter(a, (41, 1)); g = np.clip(1.25 * base / (a + 1e-12), 10 ** (-depth / 20), 1); on = np.clip((t - .04) / .05, 1 if '/ronin/' in id else 0, 1)[None] * ((f > 900) & (f < (9500 if '/ronin/' in id else 7000)))[:, None]; Z *= 1 + on * (g - 1); o[:, c] = istft(Z, sr, nperseg=2048, noverlap=1536)[1][:len(x)]
    n = 'mix/tamed/' + id.replace('/', '_'); os.makedirs(out + '/tamed', exist_ok=True); sf.write(f'{out}/{n[4:]}.flac', o * min(1, .9 / np.abs(o).max()), sr, subtype='PCM_24'); src[n] = made[id]; swap[id] = n
json.dump(swap, open(me + '/../clips/replaces.json', 'w'), indent=1)
json.dump(src, open(me + '/../clips/sources.json', 'w'), indent=1); print(len(src), 'clips')
