#!/usr/bin/env python3
"""Fills review/ from the renders of render.mjs: for every subject our version, v1's equivalent and a raw recording of the
real thing, all matched to one loudness, plus a sheet with the three spectrograms. usage: review.py RENDER_DIR"""
import json, os, sys
import numpy as np, soundfile as sf
from scipy import signal
import dsp
from dsp import SR, HERE, amp, fade, loud, lufs, peak
from sheet import sheet
R = sys.argv[1]; OUT = os.path.join(HERE, 'review'); os.makedirs(OUT, exist_ok=True)
ARENAS = {   # raw reference: one unedited passage of a real place
    'neon_heights':  ('ambience/roof_city_night_01', 'roof of a city hotel at night, field recording'),
    'sunset_shrine': ('src/shrine_meiji', 'garden of the Meiji shrine, field recording'),
    'ironworks':     ('src/forge_hammers', 'drop hammers of a working forge from outside, field recording'),
    'earthrise':     ('src/station_contact_mic', 'machinery heard through the structure of a station, contact microphone, field recording'),
    'lost_circuit':  ('src/jungle_day', 'daylight jungle in Misiones, field recording'),
}
ROUND = ('blast/howitzer_03', 'howitzer shot, raw recording, one of the layers of the knock-out')
UI = ('mechanism/toolcase_01', 'tool case latches, raw recording')
for f in os.listdir(OUT):
    if f.endswith(('.wav', '.png')): os.remove(os.path.join(OUT, f))


def wav(name, x, level):
    x = loud(x, level); top = peak(x)
    if top > -1: x = x * amp(-1 - top)
    f = os.path.join(OUT, name + '.wav'); sf.write(f, x, SR, subtype='PCM_16'); return f
def render(name): return sf.read(os.path.join(R, name + '.wav'), always_2d=True)[0]


def spread(x): y = dsp.hp(x, 150); n = len(y) // 2400; e = 10 * np.log10((y[:n * 2400] ** 2).reshape(n, 2400, -1).mean((1, 2)) + 1e-14); return round(float(np.percentile(e, 95) - np.median(e)), 1)      # how far work and calls stand out


facts = {}
def subject(key, ours, v1, raw, title, level, shared=None):              # shared: one name for the v1 and raw files of several subjects
    k = shared or key; rows = [('ours: ' + ours[0], wav(f'{key}__1_ours', ours[1], level)), ('v1: ' + v1[0], wav(f'{k}__2_v1', v1[1], level)), ('raw reference: ' + raw[0], wav(f'{k}__3_real', raw[1], level))]
    facts[key] = dict(zip(('ours', 'v1', 'real'), sheet(os.path.join(OUT, key + '.png'), rows, title))); print(key, flush=True)
    return rows


for a, (p, what) in ARENAS.items():
    ours = render('arena_' + a)
    subject('arena_' + a, ('45 s, fight intensity rises from 0 at 5 s to 1 at 45 s', ours[5 * SR:50 * SR]), ("same arena in audio.js, music off", render('v1_arena_' + a)[:24 * SR]), (what, dsp.load(p, 0, 24)), a + ', ambience alone, matched to -23 LUFS', -23)
    facts['arena_' + a]['level_in_game_lufs'] = round(float(lufs(ours)), 1)
    facts['arena_' + a].update({f'p95_minus_median_50ms_above_150hz_{k}': spread(v) for k, v in (('ours', ours[5 * SR:]), ('real', dsp.load(p, 0, 45)))})
for a in ARENAS:
    ours = render('round_' + a)
    subject('round_' + a, ('lights 0.5 s, start 4.2 s, clock 8/10/12 s, knock-out 15 s, result 17.1 s', ours), ('ready, fight, ko, win of audio.js', render('v1_round')), (ROUND[1], dsp.load(ROUND[0])), a + ', start and end of a round in the arena, matched to -22 LUFS', -22, 'round')
    facts['round_' + a].update(level_in_game_lufs=round(float(lufs(ours)), 1), knock_out_true_peak=round(float(peak(ours[int(14.9 * SR):int(17 * SR)])), 1))
ui = render('ui_all'); subject('ui', ('all menu sounds in the order of ui.cues.json', ui), ("audio.js has one menu sound, 'pick'", render('v1_ui')), (UI[1], dsp.load(UI[0])), 'menu, matched to -24 LUFS', -24)
facts['ui']['level_in_game_lufs'] = round(float(lufs(ui)), 1)
M = sys.argv[2:]                                               # optional: ARENA=fight.wav of merge.py + bench.mjs, all tracks together
for m in M:
    a, f = m.split('=', 1); x = sf.read(f, always_2d=True)[0]; ko = next(e['t'] for e in json.load(open(f[:-4] + '.log.json'))['log'] if e.get('event') == 'ko'); wav(f'fight_all_tracks_{a}__knock_out', x[int((ko - 6) * SR):int((ko + 5) * SR)], -18)
rooms = [(f'{a}: clamp and contactor, then barrier, through its reverb', os.path.join(R, f'room_{a}.wav')) for a in ARENAS]; sheet(os.path.join(OUT, 'rooms.png'), rooms, 'the same two sounds in the five rooms')
for a in ARENAS: wav(f'room_{a}', render('room_' + a), -24)
os.replace(os.path.join(R, 'ui_all.cues.json'), os.path.join(OUT, 'ui.cues.json')) if os.path.exists(os.path.join(R, 'ui_all.cues.json')) else None
json.dump(facts, open(os.path.join(OUT, 'measurements.json'), 'w'), indent=1)
