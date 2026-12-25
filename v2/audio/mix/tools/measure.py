#!/usr/bin/env python3
"""Measures rendered fights (render.mjs OUT --stems --dry): measure.py OUT [fight ...] [--json FILE]
Levels are LUFS (EBU R128). "Room" figures compare third-octave bands of the stems, 125 Hz to 8 kHz.
Speakers: laptop = 2nd order high-pass 180 Hz and a 12 kHz roll-off, stereo; phone = 4th order high-pass 450 Hz, 10 kHz, mono."""
import json, os, subprocess, sys, re, warnings
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, stft
warnings.filterwarnings('ignore'); SR = 48000; a = [x for x in sys.argv[1:] if x != '--full']; js = None
if '--json' in a: i = a.index('--json'); js = a[i + 1]; del a[i:i + 2]
out = a[0]; fights = a[1:] or sorted(f[:-9] for f in os.listdir(out) if f.endswith('.log.json') and not f.endswith('.dry.log.json'))
db = lambda p: 10 * np.log10(np.maximum(p, 1e-12))
def r128(path, af=''):
    t = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-af', af + 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr; s = t[t.rindex('Summary:'):]
    g = lambda r: float(m.group(1)) if (m := re.search(r, s)) else None
    return dict(lufs=g(r'I:\s+(-?[\d.]+)'), range=g(r'LRA:\s+(-?[\d.]+)'), peak=g(r'Peak:\s+(-?[\d.]+)'))
BANDS = [125 * 2 ** (k / 3) for k in range(19)]
def third(x):                                                              # power per third octave and 21 ms step
    f, t, Z = stft(x.mean(1), SR, nperseg=2048, noverlap=1024, boundary=None); P = np.abs(Z) ** 2
    return np.array([P[(f >= b / 2 ** (1 / 6)) & (f < b * 2 ** (1 / 6))].sum(0) for b in BANDS])
K = None
def kw(x):                                                                 # K weighting as two simple filters is not needed for differences: A-like high-pass 100 Hz
    return sosfilt(butter(1, 100, 'hp', fs=SR, output='sos'), x, axis=0)
def level(x, at, n): s = x[int(at * SR):int((at + n) * SR)]; return float(db(np.mean(s ** 2))) if len(s) else -120
SPK = {'laptop': [butter(2, 180, 'hp', fs=SR, output='sos'), butter(2, 12000, fs=SR, output='sos')], 'phone': [butter(4, 450, 'hp', fs=SR, output='sos'), butter(2, 10000, fs=SR, output='sos')]}
def speaker(x, kind):
    if kind == 'phone': x = np.repeat(x.mean(1, keepdims=True), 2, 1)
    for s in SPK[kind]: x = sosfilt(s, x, axis=0)
    return x
R = {}
for n in fights:
    p = lambda s='': f'{out}/{n}{s}.wav'; J = json.load(open(f'{out}/{n}.log.json')); ev = [e for e in J['log'] if e['type'] == 'event']; vo = [e for e in J['log'] if e['type'] == 'voice']
    mix, _ = sf.read(p(), dtype='float32'); r = R[n] = {'seconds': round(len(mix) / SR, 1), 'mix': r128(p())}
    ko = next((e['t'] for e in ev if e['event'].startswith(('ko', 'timeup'))), len(mix) / SR); start = next((e['t'] for e in ev if e['event'] == 'round.fight'), 0)
    r['peakToLoudness'] = round(r['mix']['peak'] - r['mix']['lufs'], 1)
    st = {b: sf.read(p('.' + b), dtype='float32')[0] for b in ('machines', 'impacts', 'ambience', 'music') if os.path.exists(p('.' + b))}
    if st:
        r['stems'] = {b: r128(p('.' + b))['lufs'] for b in st}
        T = {b: third(x) for b, x in st.items()}; tt = np.arange(T['music'].shape[1]) * 1024 / SR + 1024 / SR; live = (tt > start) & (tt < ko)
        others = lambda b: sum(T[o] for o in T if o != b) + 1e-14
        lead = {b: db(T[b] + 1e-14) - db(others(b)) for b in T}
        near = np.zeros(len(tt), bool)
        hits = [e for e in ev if e.get('contact')]
        for h in hits: near |= (tt > h['t'] - 0.02) & (tt < h['t'] + 0.35)
        quiet = live & ~near
        r['contacts'] = len(hits)
        # at a contact: impacts against everything else, best three bands and all bands above 1 kHz
        c = [int((h['t'] + 0.02) * SR / 1024) for h in hits]; L = np.array([np.sort(lead['impacts'][:, max(0, i - 1):i + 3].max(1))[-3:].mean() for i in c]); H = np.array([db(T['impacts'][9:, max(0, i - 1):i + 3].sum()) - db(others('impacts')[9:, max(0, i - 1):i + 3].sum()) for i in c])
        r['impactOverRestDb'] = {'median': round(float(np.median(L)), 1), 'weakest tenth': round(float(np.percentile(L, 10)), 1), 'above 1 kHz median': round(float(np.median(H)), 1), 'above 1 kHz weakest tenth': round(float(np.percentile(H, 10)), 1)}
        # between contacts: share of time in which a bus leads all others by 3 dB in at least one band
        r['leadsSomewherePercent'] = {b: round(100 * float((lead[b][:, quiet].max(0) > 3).mean())) for b in T}
        r['betweenHitsDb'] = {b: round(float(db(T[b][:, quiet].sum(0).mean())), 1) for b in T}
        # how far the music goes down around contacts, and how it moves in 0.4 s steps between them
        m = db(T['music'].sum(0) + 1e-14); r['musicStepBackDb'] = round(float(np.median([np.median(m[max(0, i - 25):max(1, i - 3)]) - np.median(m[i + 2:i + 9]) for i in c])), 1)
    lv = [level(mix, h['t'], 0.1) for h in ev if h.get('contact')]; kv = level(mix, ko, 0.4)
    r['contactLevelDb'] = {'median': round(float(np.median(lv)), 1), 'softest': round(min(lv), 1), 'loudest': round(max(lv), 1), 'knock-out 0.4 s': round(kv, 1)}
    x400 = np.array([level(mix, t, 0.4) for t in np.arange(start, ko, 0.2)]); r['dynamicsDb'] = {'p10': round(float(np.percentile(x400, 10)), 1), 'p50': round(float(np.percentile(x400, 50)), 1), 'p95': round(float(np.percentile(x400, 95)), 1)}
    low = sosfilt(butter(4, 180, fs=SR, output='sos'), mix, axis=0); r['below180HzPercent'] = round(100 * float((low ** 2).sum() / (mix ** 2).sum()))
    r['speakers'] = {}
    for k in SPK:
        y = speaker(mix, k); f = f'{out}/{n}.{k}.wav'; sf.write(f, y, SR, subtype='FLOAT'); q = r128(f)
        d = {'lufs': q['lufs'], 'lossLu': round(r['mix']['lufs'] - q['lufs'], 1)}
        if st: s = {b: speaker(z, k) for b, z in st.items()}; rest = sum(s[b] for b in s if b != 'impacts'); d['hitOverRestDb'] = round(float(np.median([level(s['impacts'], h['t'], 0.08) - level(rest, h['t'], 0.08) for h in hits])), 1); d['stemsLufs'] = {}; [d['stemsLufs'].__setitem__(b, round(float(db(np.mean(kw(z[int(start * SR):int(ko * SR)]) ** 2))), 1)) for b, z in s.items()]
        r['speakers'][k] = d
    if os.path.exists(p('.impacts-dry')):
        y, _ = sf.read(p('.impacts-dry'), dtype='float32'); y = np.abs(y).max(1); D = [e for e in json.load(open(f'{out}/{n}.dry.log.json')) if e['type'] == 'event' and e.get('contact')]; on = []
        for e in D:
            i = int(round(e['picture'] * SR)); b = y[max(0, i - 480):i].max(initial=0); s = y[i:i + 2880]; top = s.max()
            if top > b * 1.6: on.append(float(np.argmax(s > max(b * 1.6, top * 0.1)) / 48))
        r['onsetMs'] = {'measured': len(on), 'of': len(D), 'median': round(float(np.median(on)), 1), 'max': round(max(on), 1), 'laterThanItsFrame(33.3)': sum(o > 33.3 for o in on)}
        r['contactsWithoutSound'] = sum(not any(v['event'] == h['event'] and v['tick'] == h['tick'] for v in vo) for h in hits) if st else None
    i = J['info']; r['voices'] = {'played': i['played'], 'peakOneShots': i['peakVoices'], 'loops': i['peakLoops'], 'stolen': i['stolen'], 'refused': i['refused'], 'missing': i['missing']}
    r['cost'] = {'renderPercentOfOneCore': round(100 * i['wallMs'] / 1000 / i['seconds'], 1), 'scriptMsPerPicture': round(i['jsMs'] / (i['seconds'] * 60), 3), 'decodedMB': i['memoryMB'], 'downloadedKB': i['downloadedKB']}
    r['silentEvents'] = sorted({e['event'] for e in ev} - {v['event'] for v in vo})
    if os.path.exists(p('.v1')): r['v1'] = r128(p('.v1'))
    r = R[n] = json.loads(json.dumps(r, default=float)); print(n, json.dumps(r)) if '--full' not in sys.argv else print(json.dumps({n: r}, indent=1))
if js: json.dump(R, open(js, 'w'), indent=1)
