#!/usr/bin/env python3
"""Turns the raw renders into labelled WAVs, spectrogram sheets (v2 | v1 | recording) and a table of measurements.
usage: sheets.py RAW_DIR OUT_DIR          (RAW_DIR from render.mjs; scenes.json next to it)"""
import json, os, subprocess, sys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../tools')]
import numpy as np, soundfile as sf
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy import signal
from kit import SR, src
from measure import lufs, true_peak
RAW, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
scenes = json.loads(subprocess.run(['node', '--input-type=module', '-e', f"import {{ scenes }} from '{os.path.dirname(os.path.abspath(__file__))}/scenes.mjs'; console.log(JSON.stringify(scenes))"], capture_output=True, text=True, check=True).stdout)
db = lambda v: 20 * np.log10(max(v, 1e-9))


def strike(m, t, stop):
    """Numbers of one blow: 50 ms level, crest, attack, 20 dB decay, centroid, share under 200 Hz."""
    x = m[int(t * SR):int(stop * SR)]; c = np.concatenate([[0], np.cumsum(x ** 2)]); e = np.sqrt((c[2400:] - c[:-2400]) / 2400); k = int(e.argmax()); p = np.abs(x).max(); on = int(np.argmax(np.abs(x) > p * .1))
    s = np.sqrt((c[480:] - c[:-480]) / 480); h = int(s.argmax()); q = np.where(s[h:] < s[h] / 10)[0]; f = np.abs(np.fft.rfft(x[on:on + 16384] * np.hanning(2 * len(x[on:on + 16384]))[-len(x[on:on + 16384]):], 16384)) ** 2; w = np.fft.rfftfreq(16384, 1 / SR)
    return dict(t=round(t, 2), onset_ms=round(on / SR * 1000, 1), rms50_db=round(db(e[k]), 1), crest_db=round(db(p) - db(e[k]), 1), attack_ms=round((np.abs(x).argmax() - on) / SR * 1000, 1), decay20_ms=round(int(q[0]) / SR * 1000) if len(q) else None, centroid_hz=int((f * w).sum() / f.sum()), low_pct=int(100 * f[w < 200].sum() / f.sum()))


def spec(ax, x, title):
    m = x.mean(1); n = 2048; h = max(96, len(m) // 900); fr = np.lib.stride_tricks.sliding_window_view(np.pad(m, (n // 2, n // 2)), n)[::h] * np.hanning(n); s = 20 * np.log10(np.abs(np.fft.rfft(fr)).T + 1e-6); g = np.geomspace(35, 20000, 220); s = s[np.searchsorted(np.fft.rfftfreq(n, 1 / SR), g).clip(0, n // 2)]
    ax[0].plot(np.arange(0, len(m), 16) / SR, m[::16], lw=.4, color='#1f4e79'); ax[0].set_xlim(0, len(m) / SR); ax[0].set_ylim(-1, 1); ax[0].set_title(title, fontsize=9); ax[0].set_yticks([])
    ax[1].imshow(s, origin='lower', aspect='auto', cmap='magma', vmin=s.max() - 75, vmax=s.max(), extent=[0, len(m) / SR, 0, 220]); ax[1].set_yticks([np.searchsorted(g, v) for v in (50, 200, 1000, 5000, 15000)], ['50', '200', '1k', '5k', '15k'], fontsize=7)


table = {}; f = os.path.join(OUT, 'metrics.json')
for s in scenes:
    if s.get('test') or not os.path.exists(f"{RAW}/{s['name']}__v2.f32"): continue
    x = {}
    for v in ('v2', 'v1'):
        p = f"{RAW}/{s['name']}__{v}.f32"
        if os.path.exists(p): x[v] = np.fromfile(p, '<f4').reshape(-1, 2)
    if s.get('real'):
        y = [np.zeros((4800, 2))]
        for r in s['real']:
            z = src(r)[:int(2 * SR)]; z[-960:] *= np.linspace(1, 0, 960); y += [np.repeat(z[:, None] * .7, 2, 1), np.zeros((14400, 2))]
        x['real'] = np.concatenate(y)
    fig, ax = plt.subplots(2, len(x), figsize=(5.2 * len(x), 4.6), squeeze=False, gridspec_kw=dict(height_ratios=[1, 3], hspace=.1, wspace=.12))
    for i, (k, y) in enumerate(x.items()):
        name = f"{s['name']}__{ {'v2': 'v2', 'v1': 'v1', 'real': 'recording'}[k]}"; sf.write(f'{OUT}/{name}.wav', y.astype('f4') if k != 'real' else y[:, :1], SR, subtype='PCM_16')
        spec(ax[:, i], y, name + ('' if k != 'real' else ': ' + ', '.join(r.split('/')[1] for r in s['real']))[:60])
    fig.savefig(f"{OUT}/{s['name']}.png", dpi=80, bbox_inches='tight'); plt.close(fig)
    row = {}
    for k in ('v2', 'v1'):
        if k in x:
            ts = sorted({e['t'] for e in (s['ev'] if k == 'v2' else s['v1'])}); ts = [t for i, t in enumerate(ts) if not i or t - ts[i - 1] > .3]; m = x[k].mean(1)
            row[k] = dict(lufs=lufs(x[k]), true_peak_db=round(true_peak(x[k]), 2), blows=[strike(m, t, min(ts[i + 1] if i + 1 < len(ts) else len(m) / SR, t + 1.2)) for i, t in enumerate(ts)])
    table[s['name']] = row
json.dump(table, open(f, 'w'), indent=1)
for n, r in table.items():
    for k, v in r.items(): print(f"{n:26s} {k} {v['lufs']} LUFS {v['true_peak_db']} dBTP | " + ' '.join(f"[{b['rms50_db']} cr{b['crest_db']} on{b['onset_ms']} at{b['attack_ms']} d{b['decay20_ms']} c{b['centroid_hz']} L{b['low_pct']}%]" for b in v['blows']))
