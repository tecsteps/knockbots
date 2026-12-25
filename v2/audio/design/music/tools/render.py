#!/usr/bin/env python3
"""Render pieces as loops. usage: render.py OUT_DIR [piece ...] [--mixonly]
Writes OUT/<piece>.<stem>.wav (exactly one loop, tails wrapped round), OUT/<piece>.wav (all stems) and OUT/<piece>.json."""
import json, os, sys, time
import soundfile as sf
from engine import *
from pieces import PIECES, WANTS
def render(name, out):
    fn, bpm, bars = PIECES[name]; s = Song(name, bpm, bars, seed=5, tail=6., **getattr(fn, 'song', {})); raw = f'{out}/{name}.raw.npz'
    if '--master' in sys.argv and os.path.exists(raw): st = dict(np.load(raw)); s.report = {}
    else:
        fn(s); st = s.render()
        if '--keep' in sys.argv: np.savez(raw, **st)
    p, n = int(s.pre * SR), int(round(s.length * SR)); loops = {}
    for k, x in st.items():      # what rings past the end sounds at the start, what is played just before the first beat sounds at the end
        y = x[p:p + n].copy(); t = x[p + n:]; y[:len(t)] += t; y[-p:] += x[:p]; loops[k] = y
    if 'fight' in loops:         # the calm layer also plays alone: never more than 7.3 LU under calm and fight together
        g = float(np.clip(lufs(loops['base'] + loops['fight']) - 7.3 - lufs(loops['base']), 0, 3)); loops['base'] = (loops['base'] * db(g)).astype('f4'); st['base'] = (st['base'] * db(g)).astype('f4')
    if 'final' in loops:         # the last layer has to be felt, by weight rather than by loudness: together the three are 1.4 dB louder than the two, and it is never pushed by more than 2.5 dB
        two = loops['base'] + loops['fight']; l2 = lufs(two); g = min((abs(lufs(two + loops['final'] * db(q)) - l2 - 1.4), q) for q in np.arange(-4, 2.6, .5))[1]; loops['final'] = (loops['final'] * db(g)).astype('f4'); st['final'] = (st['final'] * db(g)).astype('f4'); print(name, 'final layer', g, 'dB', flush=True)
    k4 = bars // 4; S4 = n / k4; mix = sum(loops.values()); v = np.array([lufs(mix[int(i * S4):int((i + 1) * S4)]) for i in range(k4)]); md = np.median(v); d = np.clip(v, md - 4, md + 2)
    j = d[-1] - d[1]; d[-1] -= max(0, j - 1) / 2; d[1] += max(0, j - 1) / 2; pos = (np.arange(-1, k4 + 1) + .5) * S4; cv = db(np.interp(np.arange(n), pos, np.r_[(d - v)[0], d - v, (d - v)[1]]))[:, None].astype('f4')      # verses at most 4 dB under and 2 dB over the middle, and no drop where the loop starts again
    loops = {k: y * cv for k, y in loops.items()}; q = min(n, len(cv)); st = {k: np.concatenate([x[:p] * cv[0], x[p:p + n] * cv, x[p + n:] * cv[-1]]) for k, x in st.items()}
    W = 4 * SR; m, info = master({k: np.concatenate([y[-W:], y, y[:W]]) for k, y in loops.items()}, getattr(fn, 'target', -17.), want=WANTS[name]); bands, gg = master.last; c = int(16 * s.spb * SR) + 4800; [np.save(f'{out}/{name}.{k}.cold.npy', (eq(x[p:p + c], [('hp', 28, 0, .7), *bands]) * gg[W:W + c]).astype('f4')) for k, x in st.items()]; a4 = int(round(n / bars * 4)); c4 = min(a4 + 4800, n - a4)
    for k, x in st.items():      # the introduction is heard once: the loop goes from its last bar to bar 4, which needs the ring-out of the end in front of it
        y = x[p + a4:p + a4 + c4].copy(); t = x[p + n:][:c4]; y[:len(t)] += t; np.save(f'{out}/{name}.{k}.again.npy', (eq(y, [('hp', 28, 0, .7), *bands]) * gg[W + a4:W + a4 + c4]).astype('f4'))
    m = {k: v[W:W + n] for k, v in m.items()}
    for k, v in m.items(): sf.write(f'{out}/{name}.{k}.wav', v, SR, 'PCM_24')
    mix = sum(m.values()); sf.write(f'{out}/{name}.wav', mix, SR, 'PCM_24'); info.update(seconds=round(s.length, 3), bpm=bpm, bars=bars, stems={k: round(float(lufs(v)), 1) for k, v in m.items()}, tracks={k: round(float(v), 1) for k, v in s.report.items()}, peak=round(float(20 * np.log10(np.abs(mix).max())), 2)); json.dump(info, open(f'{out}/{name}.json', 'w'), indent=1); return info
def render_ending(piece, kind, out):
    from endings import ending
    s = ending(piece, kind); x = sum(s.render().values())[int(s.pre * SR):]; m, info = master({'a': x}, dict(win=-16.5, lose=-20.5, draw=-19.5)[kind], want=WANTS[piece]); y = m['a']; q = int(1.2 * SR); y[-q:] *= np.linspace(1, 0, q)[:, None] ** 1.5; sf.write(f'{out}/{piece}_{kind}.wav', y, SR, 'PCM_24'); return info
if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    if '--endings' in sys.argv:
        from endings import E
        for p in [a for a in sys.argv[2:] if a in E] or E:
            for k in ('win', 'lose', 'draw'): i = render_ending(p, k, out); print(p, k, {q: i[q] for q in ('lufs', 'limit', 'limited')}, i['balance'], flush=True)
        sys.exit()
    for p in [a for a in sys.argv[2:] if a in PIECES] or PIECES: t = time.time(); i = render(p, out); print(p, {k: i[k] for k in ('lufs', 'glue', 'limit', 'limited', 'stems', 'seconds')}, i['balance'], f'{time.time() - t:.0f} s', flush=True)
