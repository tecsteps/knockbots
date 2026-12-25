#!/usr/bin/env python3
"""make_music.py BANK WORK : the tune of the home page -> ../dist/music.json, music.bin
Played by the band of `select` (../../design/music/tools/pieces.py) at 108 BPM in E minor, 68 bars; its two extra layers are written here:
  base   the band of five: guitar, vibraphone, baritone saxophone, bass, drums. Nothing happens on the page
  play   somebody plays with him: hand claps, tambourine, anvil, short brass that answers, the saxophone under the tune
  angry  a loop of its own, 16 bars on one chord, takes the place of the other two: low saxophone and distorted guitars, toms, brass that climbs and never lands
BANK: the instruments made by ../../design/music/tools/build.sh. The page plays everything in pieces of four bars, so all changes fall on a bar line."""
import json, os, subprocess, sys
os.environ['KB_BANK'] = os.path.abspath(sys.argv[1]); me = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, me + '/../../design/music/tools'); sys.dont_write_bytecode = True
from pieces import *; import soundfile as sf
W = sys.argv[2]; os.makedirs(W, exist_ok=True); BPM, BARS, PART = 108, 68, 4
def play(s):
    t = desk(s); ST = 'play'; pa, ma = th('select'); pb = prog('Am7 D7 Gmaj7 Cmaj7 Am7 D7 Em B7')
    cl = t('claps', ST, -11, human=11); bars(cl, 0, 68, ['....X.......X...', '....X.......X..x', '....X.......X...', '....X..x....X.x.'])
    bars(t('tamb', ST, -17), 0, 68, ['g.o.x.o.g.o.x.o.', 'g.o.x.o.g.ogx.o.']); bars(t('anvil', ST, -21), 0, 68, ['..........x.....', '......o.........', '..........x...o.', '...o..........o.'])       # a smith who has found the off-beat
    br = t('bari', ST, -7); sax = [(0, 40, .4), (1.5, 43, .3), (2, 45, .4), (2.75, 46, .25), (3, 47, .5), (5.5, 47, .3), (6, 45, .3), (6.5, 43, .3), (7, 40, .6)]
    for b in (4, 6, 8, 10, 16, 18, 20, 22, 32, 36, 60, 64, 66): r = low({4: 4, 6: 0, 10: 0, 18: 0, 22: 0}.get(b, 4), 40) - 40; [br.note(b * 4 + q, m + r, d, .74 + br.rng.normal(0, .05)) for q, m, d in sax if q >= 5 or b in (32, 36, 60, 64, 66)]     # answers in the gaps
    HITS = {24: (57, 60, 64), 25: (57, 60, 66), 26: (59, 62, 67), 27: (59, 64, 67), 28: (57, 60, 64), 29: (57, 60, 66), 30: (59, 64, 67), 31: (59, 63, 69)}
    for base in (24, 48): [t(x, ST, g).note((base + i) * 4 + q, m, .28, .8) for i in range(8) for x, g, ms in (('tpt_stac', -13, HITS[24 + i][1:]), ('tbn_stac', -12, HITS[24 + i][:1])) for q in ((1.5, 3.5) if i % 2 == 0 else (1.5, 2.25, 3)) for m in ms]
    for b in (7, 11, 19, 23, 43, 47, 35, 39, 63, 67): [t(x, ST, g).note(b * 4 + q, m, .25, .84) for x, g, ms in (('tpt_stac', -11, (66, 71)), ('tbn_stac', -10, (59, 63))) for q in (2.5, 3, 3.5) for m in ms]
def angry(s):
    s.drift = .004; t = desk(s); ST = 'base'; pr = prog('Em Em Em F Em Em G F# Em Em Em F Em G Bb B7'); K = ('X.....X...X.....', 'X.....X...X..X..')
    groove(t, ST, 0, 16, K, ('....A.......A...', '....A.......A..x'), ('..g....g..g.....', '.......g.g....g.'), ('x.x.x.x.x.x.x.x.',), seed=61, g=(0, 0, 0, -5, 0)); bars(t('v_ltom', ST, -7), 0, 16, ['X..x..X...x.X.x.', 'X..x..X..xX.x.x.']); bars(t('tom_sub', ST, -9), 0, 16, ['X.......o.......']); bars(t('anvil', ST, -20), 0, 16, ['....x...........', '....x.......x...'])
    bs = t('bass', ST, -4, late=2.); bass(bs, pr, 'R.r.R.r.r.R.r.r.', 28, .84, gate=.8); br = t('bari', ST, -5); rf = [(0, 40, .3), (.5, 40, .3), (1.5, 43, .3), (2, 40, .3), (2.5, 46, .5), (3.25, 45, .5)]; [br.note(b * 4 + q, low(pr[b][3], 36) + m - 40, d, .86 + br.rng.normal(0, .05)) for b in range(16) for q, m, d in rf]
    for x in (t('amp_l', ST, -11), t('amp_r', ST, -11)): power(x, pr, 'X..o..X.o.X.o.o.', 38, .8)
    up = [52, 53, 55, 57, 58, 59, 61, 63]; [t(x, ST, g).note(b * 4 + q, m + o, .25, .6 + .03 * (b % 8)) for x, g, o in (('tbn_stac', -11, 0), ('tpt_stac', -14, 12)) for b in range(16) for m in (up[b % 8], up[b % 8] + 6) for q in ((3, 3.5) if b % 2 else (3.5,))]; roll(t('v_snare', ST, -10), 15 * 4, 3.8, .2, .9, 4)
def wrap(s, st):
    p, n = int(s.pre * SR), int(round(s.length * SR)); o = {}
    for k, x in st.items(): y = x[p:p + n].copy(); r = x[p + n:][:n]; y[:len(r)] += r; y[-p:] += x[:p]; o[k] = y
    return o
s = Song('select', BPM, BARS, seed=5, tail=6.); select(s); s.under['play'] = 2.; play(s); band = wrap(s, s.render())
w = 4 * SR; pad_ = lambda d: {k: np.concatenate([y[-w:], y, y[:w]]) for k, y in d.items()}; cut_ = lambda d: {k: y[w:-w] for k, y in d.items()}
band['play'] *= db(lufs(band['base']) - 2.5 - lufs(band['play'])); m = pad_(band); a, info = master({'base': m['base']}, -17., want=WANTS['select']); bands, gg = master.last                         # the band alone is what is heard most; the layer gets the same tone and level curve and its own ceiling
b = eq(m['play'], [('hp', 60, 0, .7)]).astype('f4') * gg; both = a['base'] + b; l = limit(both.astype('f4'), -1.5)[:, None]; band = cut_({'base': a['base'], 'play': b * l}); print({k: (round(float(lufs(v)), 1)) for k, v in band.items()}, 'both', round(float(lufs(band['base'] + band['play'])), 1), info['balance'])
s = Song('select', BPM, 16, seed=9, tail=6.); angry(s); x, info = master(pad_(wrap(s, s.render())), -16., want=WANTS['ironworks']); band['angry'] = cut_(x)['base']; print('angry', info['lufs'], info['balance'])
for k, v in band.items(): sf.write(f'{W}/{k}.wav', v, SR, 'PCM_24')
sf.write(f'{W}/both.wav', band['base'] + band['play'], SR, 'PCM_24')
# pieces of four bars with a little more on both sides, all in one file
LAP = .03; seg = PART * 4 * 60 / BPM; index, blob = {}, b''
for k, v in band.items():
    index[k] = []; v = v if k != 'play' else v
    for i in range(int(round(len(v) / SR / seg))):
        j = np.arange(int(round((i * seg - LAP) * SR)), int(round(((i + 1) * seg + LAP) * SR))) % len(v); f = f'{W}/seg.wav'; sf.write(f, v[j], SR, 'PCM_24')
        o = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-c:a', 'libopus', '-b:a', '88k' if k != 'play' else '64k', '-map_metadata', '-1', '-fflags', '+bitexact', '-f', 'webm', '-'], capture_output=True, check=True).stdout; index[k].append([len(blob), len(o)]); blob += o
open(me + '/../dist/music.bin', 'wb').write(blob); json.dump(dict(bpm=BPM, beats=4, bars=PART, lap=LAP, riff=3, parts=index), open(me + '/../dist/music.json', 'w')); print({k: len(v) for k, v in index.items()}, len(blob) // 1024, 'KB')
