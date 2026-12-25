#!/usr/bin/env python3
"""How much room the music leaves at contacts: level of the music and of the impacts between 1 and 6 kHz in the first 120 ms after
every contact, from the stems that bench.mjs --stems writes. usage: room.py OUT_DIR arena ..."""
import json, sys, numpy as np, soundfile as sf
from scipy import signal
for n in sys.argv[2:]:
    J = json.load(open(f'{sys.argv[1]}/{n}.log.json')); ev = [e for e in J['log'] if e['type'] == 'event' and e.get('contact')]; f = signal.butter(4, (1000, 6000), 'bandpass', fs=48000, output='sos')
    m, i = [signal.sosfilt(f, sf.read(f'{sys.argv[1]}/{n}.{b}.wav')[0].mean(1)) for b in ('music', 'impacts')]; db = lambda x: 10 * np.log10(np.mean(x ** 2) + 1e-12); rows = []
    for e in ev:
        a = int(e['t'] * 48000)
        if a > 24000 and a + 5760 < len(m): rows.append((db(i[a:a + 5760]) - db(m[a:a + 5760]), db(m[a + 480:a + 5760]) - db(m[a - 9600:a])))
    r = np.array(rows); print(f'{n:14s} {len(r)} contacts, impacts over music at 1 to 6 kHz: median {np.median(r[:, 0]):.1f} dB, weakest tenth {np.percentile(r[:, 0], 10):.1f} dB; music steps back by {-np.median(r[:, 1]):.1f} dB', flush=True)
