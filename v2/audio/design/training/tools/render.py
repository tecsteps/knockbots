#!/usr/bin/env python3
"""Renders the piece. Every four bars of every layer are rendered on their own with their full ring-out, and nothing after the players'
own chain is louder-dependent (no bus compressor, no limiter over the mix). So layers and sections can start, stop and follow each other
in any order and always add up to the same sound.   usage: render.py OUT_DIR [--mixonly]"""
import json, os, sys, copy, time, soundfile as sf
from piece import *
import engine
out = sys.argv[1]; os.makedirs(out, exist_ok=True); TARGET = -16.3; CEIL = dict(bass=-7, kit=-9, chords=-10, tune=-5.5, thrash=-6.5, wrong=-5, cue=-5); PRE = .04; RING = 1.5; ORDER2 = (8, 9, 3, 1, 5, 6, 2); QUIET2 = (0, 1, 2, 3, 4, 6, 7, 9, 10, 11, 12, 13, 14, 15)
def dry(t, notes, song):
    k, t.notes = t.notes, notes; x = t.render(); t.notes = k; return x
def chain(t, x, g):
    x = eq(x, t.eq) if t.eq else x
    if t.comp: x = comp(x, **t.comp)
    return pan(x, t.pan) * np.float32(g)
def gains(b):
    """One fixed level per player, measured over the whole piece."""
    G = {}
    for t in b.tracks:
        if t.notes: G[t.name] = float(db(t.gain - 20 - level(chain(t, dry(t, t.notes, b), 1.))))
    return G
def bounce(b, bars, G, stems):
    """-> {(stem, segment): audio from PRE before the first beat to RING after the last}"""
    spb = b.spb; L = bars * 4 * spb; res = {}; n = max(1, int(round(b.bars / bars))); short = copy.copy(b); N = int((b.pre + L + b.tail) * SR); short.n = N
    for t in b.tracks:
        if not t.notes: continue
        t.song = short
        for i in range(n):
            ns = [(q - i * bars * 4, *r) for q, *r in t.notes if i * bars * 4 <= q < (i + 1) * bars * 4]
            if not ns: continue
            x = chain(t, dry(t, ns, short), G[t.name]); wet = 0
            for room, lv in dict(t.send).items(): wet = wet + conv(eq(x * db(lv).astype('f4'), [('hp', 160)]), IR(tuple(b.rooms[room].items())))
            res[(t.stem, i)] = res.get((t.stem, i), 0) + x + wet
        t.song = b
    a, z = int((b.pre - PRE) * SR), int((b.pre + L + RING) * SR); fade = np.ones(z - a, 'f4'); f = int(.7 * SR); fade[-f:] = np.cos(np.linspace(0, np.pi / 2, f)) ** 2; fade[:480] = np.linspace(0, 1, 480)
    empty = np.zeros((z - a, 2), 'f4'); return {(s, i): (np.pad(res[(s, i)], ((0, max(0, z - len(res[(s, i)]))), (0, 0)))[a:z] * fade[:, None] if (s, i) in res else empty) for s in stems for i in range(n)}
def lay(parts, L, n):
    y = np.zeros((int(L * n * SR) + 3 * SR, 2), 'f4')
    for i, x in parts: a = int(round(i * L * SR)); y[a:a + len(x)] += x
    return y
t0 = time.time(); b, p = piece(); G = gains(b); print('levels', round(time.time() - t0), 's', flush=True); main = bounce(b, SEG, G, STEMS); L = SEG * 4 * b.spb; n = BARS // SEG
full = {s: lay([(i, main[(s, i)]) for i in range(n)], L, n) for s in STEMS}; calm = sum(full[s] for s in STEMS if s != 'thrash'); WANT = (-3, 5, 4.5, 2, .5, -.5, -3.5, -7, -11, -18); bands = tone(calm, .6, 4., WANT); g = db(TARGET - lufs(eq(calm, bands))).astype('f4')
master_ = lambda x: eq(x, [('hp', 30, 0, .7), *bands]) * g
def keep(name, x, stem): x = master_(x); x = x * limit(x, CEIL[stem])[:, None]; sf.write(f'{out}/{name}.wav', x, SR, 'FLOAT'); return x
seg = {k: keep(f'{k[0]}_{k[1]:02d}', v, k[0]) for k, v in main.items()}
b2, p2 = piece(); alts = other_jokes(b2, p2)
for t in b2.tracks: t.notes = [x for x in t.notes if t.stem == 'tune' and int(x[0] // (SEG * 4)) in alts]
alt = {k[1]: keep(f'alt_{k[1]:02d}', v, 'tune') for k, v in bounce(b2, SEG, G, ('tune',)).items() if k[1] in alts}
rb, rp = repair(); Gr = gains(rb); [Gr.update({k: G[k]}) for k in Gr if k in G]; rep = {k: keep(f'repair_{k[0]}', v, k[0]) for k, v in bounce(rb, 4, Gr, ('bass', 'kit', 'chords', 'tune', 'wrong')).items()}
info = dict(bpm=BPM, bars=BARS, beat=b.spb, length=L, pre=PRE, cues={})
for clip, kind, beats, cb in cues():
    for t in cb.tracks: t.stem = 'cue'
    Gc = gains(cb); own = {t.name: float(db(t.gain - 20 - level(chain(t, dry(t, t.notes, cb), 1.)))) for t in cb.tracks if t.notes}; Gc = {k: G.get(k, own[k]) for k in own}; x = bounce(cb, beats / 4, Gc, ('cue',))[('cue', 0)]; keep(clip, x, 'cue'); info['cues'].setdefault(kind, []).append([clip, beats])
# the second time round: another order of sections, other jokes
order2 = [2 * s + k for s in ORDER2 for k in (0, 1)]; info['orders'] = [list(range(16)), order2]
second = sum(lay([(j, alt[i] if s == 'tune' and i in alt else seg[(s, i)] * (0 if s == 'kit' and i in QUIET2 else 1)) for j, i in enumerate(order2)], L, n) for s in STEMS[:4]) ; sf.write(f'{out}/_second.wav', second[:int((len(order2) * L + 1) * SR)], SR, 'PCM_16')
mix = lambda ss: sum(lay([(i, seg[(s, i)]) for i in range(n)], L, n) for s in ss)
c, h = mix(STEMS[:4]), mix(STEMS); info.update(calm=round(float(lufs(c)), 2), thrash=round(float(lufs(h)), 2), peak_calm=round(float(20 * np.log10(np.abs(c).max())), 2), peak_thrash=round(float(20 * np.log10(np.abs(h).max())), 2), stems={s: round(float(lufs(mix([s]))), 1) for s in STEMS}, balance=balance(c).tolist(), balance_thrash=balance(h).tolist(), tone=[(x[1], round(float(x[2]), 1)) for x in bands])
info['alt'] = list(alts); info['quiet'] = list(QUIET2); json.dump(info, open(f'{out}/info.json', 'w'), indent=1); print(json.dumps({k: v for k, v in info.items() if k != 'cues'}), round(time.time() - t0), 's')
sf.write(f'{out}/_calm.wav', c[:int((BARS * 4 * b.spb + 1) * SR)], SR, 'PCM_16'); sf.write(f'{out}/_thrash.wav', h[:int((BARS * 4 * b.spb + 1) * SR)], SR, 'PCM_16')
