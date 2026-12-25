#!/usr/bin/env python3
"""Is the release of an attack heard on the contact frame? Measured in real fight.wasm fights:

  node ../../../test/bench.mjs --content <machines>/dist --fight fights/moves.json --stems --fighters a,b --out DIR
  python contact.py DIR/moves [DIR2/moves ...]

Start: when the voice of the latch starts, against the picture of the "swing" event (the first frame on which a hit can count).
Level: loudest millisecond of the machines stem in the 45 ms from there, against the loudest one of the wind-up before it.
The level only counts for attacks that miss: on a hit the mix lowers all machines during hit stop, and the impact takes over.
Attacks with a footstep or landing close by are left out of the level.
"""
import json, sys
import numpy as np, soundfile as sf
rows = []
for base in sys.argv[1:]:
    log = json.load(open(base + '.log.json')); names = log['report']['fight']['fighters']; ev = [e for e in log['log'] if e['type'] == 'event']; vo = [e for e in log['log'] if e['type'] == 'voice']; x, sr = sf.read(base + '.machines.wav'); x = x.mean(1)
    for e in ev:
        if not e['event'].startswith('swing.'): continue
        at = e['picture']; near = lambda kinds, w: any(o['event'].split('.')[0] in kinds and abs(o['picture'] - at) < w for o in ev)
        v = [o['t'] - at for o in vo if o['event'] == e['event'] and o['clip'].split('/')[1].split('_')[0] in ('latch', 'slam') and o['clip'].split('/')[0] == names[e['side']] and abs(o['t'] - at) < .1]
        p = lambda a, b: 20 * np.log10(np.sqrt((x[int((at + a) * sr):][:int((b - a) * 1000) * 48].reshape(-1, 48) ** 2).mean(1)).max() + 1e-9); hit = near(('hit', 'block', 'guarded', 'ko', 'parry', 'clash'), .05)
        rows.append((names[e['side']], e['event'][6:], 1000 * v[0] if v else None, None if hit or near(('step', 'land', 'jump'), .13) and not v else p(0, .045) - p(-.3, -.002), hit))
for r in rows: print(f'{r[0]:8s}{r[1]:12s} latch ' + (f'{r[2]:+5.1f} ms from the first active frame' if r[2] is not None else 'NOT PLAYED') + (', hit' if r[4] else f', miss: {r[3]:+4.1f} dB over the loudest of the wind-up' if r[3] is not None else ''))
d = [r[2] for r in rows if r[2] is not None]; m = [r[3] for r in rows if r[3] is not None]
print(f'{len(rows)} attacks, {len(d)} with a latch, start {min(d):+.1f} to {max(d):+.1f} ms from the first active frame; {len(m)} misses, latch {min(m, default=0):+.1f} to {max(m, default=0):+.1f} dB over the wind-up (median {np.median(m) if m else 0:+.1f})')
