#!/usr/bin/env python3
"""extra.py FSD_DIR: recordings the shared library has no counterpart for (ceramic, plastic, mud, twigs, water on cement, ...).

FSD_DIR is the work folder of ../../../tools/fsd50k_fetch.py (index.json, wav/, and meta/FSD50K.metadata from
zenodo.org/records/4060432); fetch the clips named below with its `mirror` command, which accepts a file only when size and
CRC32 equal the original archive. Every clip must carry the CC0 URL in the data set's own per-clip licence field, and its page must be listed as CC0 in
../sources/pages.json; kit.py refuses it otherwise.
Writes ../sources/<name>.flac (mono, 48 kHz, 24 bit, 18 Hz high-pass, peak -1 dBFS) and ../sources/sources.json."""
import hashlib, json, os, sys
import numpy as np, soundfile as sf
from scipy import signal
PICK = """cups_1 214186|cups_2 214187|cups_3 214188|cups_4 214189|cups_5 214190|cups_6 214191|cups_7 214192|cups_8 214193|earthen_plate 51161|saucers 391496
vase_1 430702|tile_shatter 147867|clay_pot 380669
plastic_slam_1 369092|plastic_slam_2 369103|plastic_slam_3 369106|plastic_slam_4 369107|plastic_tap_2 217390|plastic_bin 427390|screen_door_spring 119482
jungle_mud_steps 30934|squelch 148972|wet_grass_steps 48248|dirt_steps 422854|branches_1 354095|branches_2 354099|branch_crack_1 144945|branch_crack_2 164472|undergrowth 264470
splash_cement 199452|slap_water_1 166971|slap_water_2 166972|slap_water_3 166976|slap_water_4 166977|slap_water_5 166985|splash_water 166967
hammer_stone 389692|pebbles 245674|stone_drop 369981|shed_door 334683|car_hood 86233|can_bottom_1 348608|can_bottom_2 348609|cookie_sheet 33913
radiator_tap 104370|radiator_spoons 77168|oven_door 426389|anvil_smith_1 321889|hammer_blows_2 408763|short_circuit 171378"""
if __name__ == '__main__':
    W = sys.argv[1]; O = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../sources'); os.makedirs(O, exist_ok=True); D = {}
    for part in ('dev', 'eval'):
        for k, v in json.load(open(f'{W}/meta/FSD50K.metadata/{part}_clips_info_FSD50K.json')).items(): D[k] = dict(v, part=part)
    out = {}
    for p in PICK.replace('\n', '|').split('|'):
        name, k = p.split(); v = D[k]; assert v['license'] == 'http://creativecommons.org/publicdomain/zero/1.0/', (k, v['license'])
        raw = open(f'{W}/wav/{k}.wav', 'rb').read(); x, sr = sf.read(f'{W}/wav/{k}.wav', always_2d=True); x = x.mean(1)
        if sr != 48000: g = np.gcd(48000, sr); x = signal.resample_poly(x, 48000 // g, sr // g)
        x = signal.sosfiltfilt(signal.butter(2, 18, 'high', fs=48000, output='sos'), x - x.mean()); x = x[:20 * 48000]; x *= 10 ** (-1 / 20) / np.abs(x).max()
        sf.write(f'{O}/{name}.flac', x, 48000, subtype='PCM_24' if len(x) < 6 * 48000 else 'PCM_16')
        out['x/' + name] = dict(title=v['title'], author=v['uploader'], url=f'https://freesound.org/s/{k}/', download=f"https://huggingface.co/datasets/Fhrozen/FSD50k/resolve/main/clips/{v['part']}/{k}.wav",
            license='CC0-1.0', evidence=dict(file=f"FSD50K.metadata/{v['part']}_clips_info_FSD50K.json (zenodo.org/records/4060432)", key=k, field='license', value=v['license']), retrieved='2026-12-23', original_sha256=hashlib.sha256(raw).hexdigest(), sha256=hashlib.sha256(open(f'{O}/{name}.flac', 'rb').read()).hexdigest())
    json.dump(out, open(f'{O}/sources.json', 'w'), indent=1, ensure_ascii=False); print(len(out), 'recordings', sum(os.path.getsize(f'{O}/{f}') for f in os.listdir(O)) >> 10, 'KB')
