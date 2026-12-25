#!/usr/bin/env python3
"""Render the theme candidates of themes.py in one plain arrangement per piece, for blind comparison. usage: sketch.py OUT_DIR [piece ...]"""
import sys, os
import soundfile as sf
from arrange import *
from desk import desk
from themes import THEMES
def sketch(piece, i, out):
    d = THEMES[piece]; c, m = d['c'][i]; pr = prog(c); ns = melody(m); s = Song(f'{piece}_{i}', d['bpm'], 8, seed=3); s.drift = .006; t = desk(s); S = 'fight'
    if piece == 'neon_heights':
        pad([(t('synpad', S, -10), 52, 69, 4)], pr, .7); bass(t('sub', S, -3), pr, 'R.r.r.r.R.r.r.rl', 28, .8); bass(t('bass', S, -7), pr, 'R-r-r-r-R-r-r-rl', 28, .74); pick(t('gretsch', S, 0), ns, .8); ost(t('gretsch_echo', S, -14), pr, '0! . . 1 . . 2 . . 1 . . 3 . . .', 59, 76, 4, vel=.5); groove(t, S, 0, 8, ('X.....x...X.....', 'X..x......X..x..', 'X.....x...X...x.'), ('........A.......',), ('..g....g.g..g..g', '.......g..g..g.g'), ('x.o.x.oox.o.x.o.', 'x.oox.o.x.o.xoO.')); hold(t('choir', S, -13), pr, 3, 45, 59, .6)
    elif piece == 'ironworks':
        if i < 2: hold_ = [t('choir', S, 0).note(q, n, L, .85, line=0) for q, n, L, a in ns]; [power(g, pr, 'X-oxo.X-ooX-oxoo', 38, .85) for g in quad(t, S, -9)]; bass(t('bass', S, -5), pr, 'R-rrr.R-rrR-rrrr', 28, .8)
        else: pick(t('gtr_amp', S, -2), ns, .85); [[g.note(q, n - 12 + o, L * .9, .85) for q, n, L, a in ns for o in (0, 7)] for g in quad(t, S, -7)]; t('bass', S, -5).mel(ns, .8, tr=-36, gate=.85)
        groove(t, S, 0, 8, ('X..x..X...X.x...', 'X..x..X..xX.....', 'X..x..X...X.x.xx'), ('....A.......A...',), ('..g....g.g....g.', '.g.....g..g..g..'), ('x.x.x.x.x.x.x.O.', 'x.x.x.x.x.x.x.x.')); bars(t('anvil', S, -16), 0, 8, '....x.......X...'); bars(t('bd', S, -6), 0, 8, 'X.......X.......')
    elif piece == 'menu':
        hold(t('choir', S, -10), pr, 4, 43, 60, .65); ost(t('cello_stac', S, -8), pr, '0! . 0 0 1 . 0 . 0! . 0 0 2 . 1 .', 38, 57, 3, vel=.68); x = t('piano', S, -2); x.mel(ns, .8); x.mel(ns, .6, tr=-12); pick(t('gretsch', S, -3), ns, .75, tune=0 if max(n[1] for n in ns) < 78 else -12); bass(t('bass', S, -5), pr, 'R-..r-..R-.rr-..', 28, .76); groove(t, S, 0, 8, ('X..x....X.x.....', 'X..x....X.....x.', 'X..x....X.x...x.'), ('....A.......A...', '....A.......A..x'), ('.g.....g.g....g.', '..g....g.g..g...'), ('x.o.x.o.x.o.x.oo', 'x.oox.o.x.o.xoO.'))
    st, info = master(s.render(), -16); x = sum(st.values()); os.makedirs(out, exist_ok=True); sf.write(f'{out}/{piece}_{i}.wav', x[:int((s.length + 1.5) * SR)], SR, 'PCM_16'); print(piece, i, info['lufs'], info['balance'], {k: round(float(v), 1) for k, v in s.report.items()}, flush=True)
if __name__ == '__main__':
    for p in sys.argv[2:] or ('neon_heights', 'ironworks', 'menu'):
        for i in range(3): sketch(p, i, sys.argv[1])
