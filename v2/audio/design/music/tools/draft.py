#!/usr/bin/env python3
"""Quick listen to a few bars of a piece, mastered like the whole. usage: draft.py OUT.wav PIECE FIRST_BAR BARS [stem,stem]"""
import sys, json, time
import soundfile as sf
from engine import *
from pieces import PIECES, WANTS
out, name, a, n = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); keep = sys.argv[5].split(',') if len(sys.argv) > 5 else None; t0 = time.time()
fn, bpm, bars = PIECES[name]; s = Song(name, bpm, bars, seed=5, tail=3.); fn(s); s.arc0 = a; s.length = n * 4 * s.spb; s.n = int((s.pre + s.length + s.tail) * SR); lo, hi = a * 4 - .3, (a + n) * 4 - .3
for t in s.tracks:
    if t.inst == 'loops': t.notes = [(max(q, a * 4), m, min(q + d, (a + n) * 4) - max(q, a * 4), v, r, {**k, 'src': k.get('src', 0) + max(0, a * 4 - q)}) for q, m, d, v, r, k in t.notes if q < (a + n) * 4 - .01 and q + d > a * 4 + .01]
for t in s.tracks: t.notes = [(q - a * 4, m, d, *r) for q, m, d, *r in t.notes if (q < hi and q + min(d, 4) > lo and q >= lo - 4)]; t.notes = [(max(q, -.1), m, d + min(q, 0), *r) for q, m, d, *r in t.notes if (q > -.3 or t.sus or t.inst == 'voice') and d + min(q, 0) > .1]
s.tracks = [t for t in s.tracks if not keep or t.stem in keep or t.name in {u.duck[0] for u in s.tracks if u.duck}]
st = s.render(); st = {k: v for k, v in st.items() if not keep or k in keep}; m, i = master(st, -15.5, want=WANTS[name]); x = sum(m.values())[int(s.pre * SR):]; q = SR; x[-q:] *= np.linspace(1, 0, q)[:, None]; sf.write(out, x, SR, 'PCM_16')
print(name, a, n, {k: i[k] for k in ('lufs', 'limit', 'balance_before', 'balance')}, {k: round(float(v), 1) for k, v in s.report.items()}, f'{time.time() - t0:.0f} s', flush=True)
