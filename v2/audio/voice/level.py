"""python level.py            writes `fit` (dB) into clips/manifest.json and clips/crew.json: what brings every spoken line of the practice room, the settings, the choice page and the fights
to one loudness where words live (300 Hz to 4 kHz, while he speaks). runtime/bus.js applies it. Run it after record.py ship and crew/ship.py, before runtime/pack.mjs.
The home screen keeps its levels by LUFS (runtime/pack.mjs)."""
import json, os, re, subprocess, numpy as np
from scipy.signal import butter, sosfilt
D = os.path.dirname(os.path.abspath(__file__)) + '/clips/'; BAND = butter(4, [300, 4000], 'bandpass', fs=48000, output='sos'); GOAL = -20.5
def level(f):
    x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-f', 'f32le', '-ac', '1', '-ar', '48000', '-'], capture_output=True, check=True).stdout, 'f4'); p = (sosfilt(BAND, x)[:len(x) // 960 * 960].reshape(-1, 960) ** 2).mean(1); return 10 * np.log10(p[p > p.max() / 100].mean())
for f, mine in (('manifest.json', lambda c: c['load'] in ('fight', 'practice', 'keys', 'pick') and c['kind'] == 'line'), ('crew.json', lambda c: True)):
    s = open(D + f).read(); d = json.loads(s); n = []
    for c in d['clips']:
        c.pop('fit', None)
        if mine(c): c['fit'] = round(float(np.clip(GOAL - level(D + c['file']), -4, 10)), 1); n.append(c['fit'])
    if f == 'manifest.json': clips = d.pop('clips'); t = json.dumps(d, ensure_ascii=False)[:-1] + ', "clips": [\n' + ',\n'.join(json.dumps(c, ensure_ascii=False, separators=(',', ':')) for c in clips) + '\n]}\n'
    else: t = json.dumps(d, ensure_ascii=False, separators=(',', ':') if '": ' not in s[:400] else None)
    open(D + '.new', 'w').write(t); os.replace(D + '.new', D + f); print(f, len(n), 'lines, fit', min(n), 'to', max(n), 'median', np.median(n))
