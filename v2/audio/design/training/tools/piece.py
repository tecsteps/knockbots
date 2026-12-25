"""Zu Diensten (At your service), the piece of the training room. F major, 112 beats a minute, easy swing.

The joke is in the notes. The small tune asks politely, waits, and a tuba far too big for it answers with F sharp: wrong. It climbs to
G and that is right. The second time the band has moved the chord under the same F sharp, so now it was right all along. Later the
others make the mistake with him, on purpose. Bars count from 0; the loop has 64 bars, eight sections of eight."""
import numpy as np
from band import *
BPM, BARS, SEG, SWING = 112, 80, 4, .61
STEMS = ('bass', 'kit', 'chords', 'tune', 'thrash')
OFF = ('....o.........h.', '....o.......h...', '....h...........', '......o.....h...', '................', '....o..g........')
OFF2 = ('....o.......o...', '....o.g.....h...', '..h.o.......o...', '....h.........o.', '............o...')
R = dict(room=-9); H = dict(room=-11, hall=-19); D = dict(room=-15)
A = 'F F F Gm Bb+F D7 Gm7+C7 F'; B = 'Bb Bbm6 F D7 Gm7 C7 F+B7 C7'; C = 'Dm Dm Gm6 A7 Dm Bb Gm6 C7'; SONG = 'F Dm Gm7 C7 F/A D7 Gm7+C7 F'
T1 = '_:.5 C5:.5 A4:.5 F4:.5 G4:1 A4:1 | C5:.8 _:3.2 | _:.5 C5:.5 A4:.5 F4:.5 G4:1 A4:1 | D5!:.8 _:3.2 | _:.5 D5:.5 C5:.5 A4:.5 Bb4:1 C5:1 | A4:.8 _:3.2 | _:.5 Bb4:.5 A4:.5 G4:.5 E4:1 G4:1 | F4:.7 _:3.3'
def band(b):
    """Everybody's chair. The third word is the layer."""
    S = lambda n, st, i=None, **k: b.seat(n, i, stem=st, **k)
    p = dict(
        ub=S('ub', 'bass', 'ubass', gain=-3.5, loose=9, lag=5, art='sneakybass_pluck', rel=.13, dyn=20, eq=[('hp', 40), ('peak', 110, -2, 1), ('peak', 900, 1, .8), ('lp', 2600)], comp=dict(thr=-24, ratio=2.2), send=D), gh=S('gh', 'bass', 'ubass', gain=-19, loose=6, art='sneakybass_ghost', eq=[('hp', 60)], send=D),
        sn=S('sn', 'kit', 'b_snare', gain=-22, pan=-.08, lag=8, loose=8, art='snare_hit', eq=[('hp', 180), ('lp', 7500), ('peak', 3500, -3, .8)], send=dict(room=-7)), bp=S('bp', 'kit', 'body', gain=-28, pan=-.12, lag=4, loose=9, eq=[('lp', 1800)], send=R), st=S('st', 'kit', 'b_stir', gain=-31, pan=.05, loose=12, eq=[('hp', 300)], send=R), hh=S('hh', 'kit', 'b_hat', gain=-22, pan=.28, loose=5, art='hh_foot', send=R), kk=S('kk', 'kit', 'b_kick', gain=-9, loose=5, art='cajon_kick', eq=[('lp', 4000), ('hp', 45)], send=D), wb=S('wb', 'kit', 'woodblock', gain=-17, pan=.35, loose=6, art='wood_click', send=R),
        wc=S('wc', 'kit', 'w_click', gain=-23, pan=-.35, loose=6, send=R), wl=S('wl', 'kit', 'w_lock', gain=-17, pan=.45, loose=8, send=R), ww=S('ww', 'kit', 'w_wind', gain=-24, pan=-.3, send=R), wv=S('wv', 'kit', 'w_vent', gain=-24, pan=.5, send=R), cy=S('cy', 'kit', 'b_splash', gain=-20, pan=-.25, send=H),
        gj=S('gj', 'chords', 'ganjo', gain=-18, pan=-.35, loose=11, eq=[('hp', 120), ('lp', 3200), ('peak', 2200, -3, .8)], send=R), vp=S('vp', 'chords', 'vla_pizz', gain=-7.5, pan=.25, loose=8, send=H), ut=S('ut', 'tune', 'upright', gain=-3.5, pan=-.1, loose=11, rel=.45, dyn=20, spread=.25, eq=[('hp', 90), ('peak', 2500, 2, .8)], send=dict(room=-12, hall=-15)), up=S('up', 'chords', 'upright', gain=-8, pan=-.15, loose=9, rel=.2, spread=.3, eq=[('hp', 90)], send=H), ss=S('ss', 'chords', 'strumstick', gain=-16, pan=.4, loose=11, eq=[('lp', 3400), ('peak', 2200, -3, .8)], send=R),
        bl=S('bl', 'tune', 'bassoon', gain=-3, pan=.1, loose=8, dyn=16, sus=True, rel=.09, send=H), tl=S('tl', 'tune', 'tuba', gain=-3.5, pan=.02, loose=10, lag=6, dyn=14, sus=True, rel=.1, eq=[('hp', 38), ('peak', 700, 2, .8)], send=dict(room=-10)), bol=S('bol', 'tune', 'tbn', gain=-5, pan=-.2, loose=9, dyn=16, sus=True, rel=.08, eq=[('hp', 90), ('lp', 5000)], send=H),
        bn=S('bn', 'tune', 'bassoon_stac', gain=-1.5, pan=.1, loose=8, dyn=18, send=H), pz=S('pz', 'tune', 'vlnsolo_pizz', gain=-6, pan=-.15, loose=7, send=H), tu=S('tu', 'tune', 'tuba_stac', gain=-1.5, pan=.02, loose=10, lag=8, dyn=18, eq=[('hp', 38), ('peak', 700, 2, .8)], send=dict(room=-10)), wt=S('wt', 'tune', 'wartuba', gain=-4.5, pan=.02, loose=8, lag=12, art='s', soft=.6, dyn=14, eq=[('hp', 38), ('lp', 2900)], send=dict(room=-9)),
        cl=S('cl', 'tune', 'clarinet_stac', gain=-5, pan=.3, loose=8, dyn=18, send=H), fl=S('fl', 'tune', 'flute_stac', gain=-8, pan=.2, loose=8, send=H), tb=S('tb', 'tune', 'tbn_short', gain=-3, pan=-.2, loose=9, dyn=18, eq=[('hp', 90), ('lp', 5000)], send=H), gl=S('gl', 'tune', 'glock', gain=-23, pan=.3, loose=6, send=H), hm=S('hm', 'tune', 'tpt_harmon', gain=-7, pan=-.3, loose=9, sus=True, rel=.05, send=H),
        zk=S('zk', 'thrash', 'b_kick', gain=-6, loose=4, art='marching_kick', eq=[('lp', 5000), ('hp', 45)], send=D), zs=S('zs', 'thrash', 'b_snare', gain=-18, pan=.1, loose=7, lag=5, art='snare_edge', eq=[('lp', 6500)], send=R), zh=S('zh', 'thrash', 'b_hat', gain=-20, pan=-.3, loose=6, art='hh_tight', send=R), zb=S('zb', 'thrash', 'tbn_short', gain=-5, pan=-.35, loose=8, dyn=18, eq=[('hp', 100), ('lp', 5500)], send=H), zx=S('zx', 'thrash', 'xylo', gain=-19, pan=.35, loose=6, send=H), zr=S('zr', 'thrash', 'guiro', gain=-19, pan=.5, send=R), zc=S('zc', 'thrash', 'body', gain=-20, pan=-.1, loose=9, art='handclap', eq=[('lp', 3000)], send=R), zt=S('zt', 'thrash', 'tuba_stac', gain=-6, loose=8, lag=6, eq=[('hp', 38)], send=D), zw=S('zw', 'thrash', 'ratchet', gain=-20, pan=.4, send=R))
    p['bn'].long, p['tu'].long, p['tb'].long = p['bl'], p['tl'], p['bol']; b.leads = []; return p
class Hand:
    """What the players do again and again, never twice the same way."""
    def __init__(s, p, seed): s.p = p; s.r = np.random.default_rng(seed)
    def pick(s, l): return l[s.r.integers(len(l))]
    def brushes(s, bar, n, busy=1, stir=.6, last=None):
        p = s.p
        for i in range(n):
            if i == n - 1 and last is not None: p['sn'].pat(bar + i, last); continue
            p['sn'].pat(bar + i, s.pick(('....o.......h...', '....o..g....o...', '....h.......o..g', '....o.g.....h...') if busy == 1 else ('g..go..g.g..o.g.', '..g.o..g..g.o..g', 'g...o.gg....h.g.', '..ggh..g.g..o...'))); p['hh'].pat(bar + i, '....o.......o...' if s.r.random() < .8 else '....o.......o.g.', vel=.9); p['kk'].pat(bar + i, s.pick(('o.......h.......', 'o.......g..g....', 'o...............', 'h......go.......')))
            if s.r.random() < stir: p['st'].hit((bar + i) * 4 + s.pick((0, 0, 1, 2)), None, s.pick((2, 3, 4)), s.r.uniform(.35, .6), s.pick(('stir_dl1', 'stir_dl2', 'stir_dl3', 'stir_dl2_skin', 'stir_dl1_skin')))
    def shop(s, bar, n):
        for i in range(n): s.p['wc'].pat(bar + i, s.pick(('..........g.....', '................', 'g.....g.........', '......g.......g.', '................')))
    def pats(s, bar, n, last=None):
        """Somebody pats the time on belly and boots; nobody brought a drum."""
        for i in range(n):
            for x, a, v in (last if i == n - 1 and last is not None else s.pick((((0, 'heel_l', .5), (1, 'bellyside_l', .55), (3, 'bellyside_r', .6)), ((0, 'heel_r', .45), (1, 'bellyside_r', .6), (2.5, 'bellyside_l', .35), (3, 'bellyside_r', .55)), ((1, 'bellyside_l', .55), (2, 'heel_l', .4), (3, 'bellyside_l', .5), (3.5, 'bellyside_r', .3)), ((0, 'halfstomp_l', .4), (1, 'bellyside_l', .6), (3, 'fingerclap', .4)), ((1, 'bellyside_r', .5), (2.5, 'heel_r', .35))))): s.p['bp'].hit((bar + i) * 4 + x, None, .4, v, a)
    def bass(s, bar, text, vel=.62, ghosts=.3):
        for q, m, d, a in melody(text, bar * 4):      # fingers near the bridge or over the board, some notes let ring, some choked, now and then a slide up into the note
            r = s.r; k = dict(bend=(-r.uniform(.6, 1.6), r.uniform(.05, .1))) if r.random() < .09 and q % 4 else {}
            s.p['ub'].hit(q, m, d * r.choice((.55, .75, .9, 1.)), vel + (.05 if q % 4 == 0 else -.05 if q % 1 else 0) + r.normal(0, .06), 'sneakybass_finger' if r.random() < .35 else None, **k)
        for i in range(sum(1 for _ in text.split('|'))):
            if s.r.random() < ghosts: s.p['gh'].hit((bar + i) * 4 + s.pick((1.5, 3.5, 2.5)), midi(s.pick(('F1', 'G1', 'C2'))), .2, .4)
    def thrash(s, bar, names, stab=.5, holes=(), light=False):
        """Blows are raining: more drive, brass elbows, the shed rattles. It comes in waves of four bars and leaves the tuba its word (holes).
        light: only stamping feet, for the section that lives from its emptiness."""
        p = s.p; L = names.split(); lo = lambda c, a: next(m for m in range(a, a + 12) if m % 12 == c)
        for i, nm in enumerate(L):
            q = bar + i; cs = nm.split('+'); up_ = i % 4 / 3
            if light:
                p['zc'].pat(q, s.pick(('o.......h...o...', 'o...h...o.......', 'o.......o..h....')), 'stomp', vel=1.05); p['zk'].pat(q, 'h.......h.......'); p['zx'].hit(q * 4 + 3, lo(chord(cs[0])[2][2], 74), .3, .5) if i % 2 else None
                if i % 4 == 3: p['zr'].hit(q * 4 + 2, None, .5, .6, 'guiro_short3')
                continue
            if i in holes: p['zk'].pat(q, 'o.......g.......'); p['zs'].pat(q, '..g.o..g........'); continue
            p['zk'].pat(q, s.pick(('o...o..go...o...', 'o...h...o..go...', 'o...o...o...o..g', 'o..go...o...h...')), vel=.9 + .12 * up_); p['zs'].pat(q, s.pick(('..g.x..g..g.x.g.', '....x.g...g.x..g', 'g...x..g.gg.x...', '....x.......xggo')), vel=.8 + .15 * up_); [p['zc'].hit(q * 4 + x, None, .3, v, pan=float(s.r.uniform(-.4, .4)), dt=float(s.r.normal(0, .008))) for x, v in ((1, .5 + .1 * up_), (3, .55 + .1 * up_))]
            if i % 4 in (1, 2) or s.r.random() < .3: p['zh'].pat(q, s.pick(('o...x...o...x.g.', '..g.x.....g.x...', 'o.g.x.g.o...x...')), vel=.85)
            if i % 4 == 3: p['zc'].pat(q, '............x.o.'); p['zr'].hit(q * 4 + 3, None, .5, .6, s.pick(('guiro_short', 'guiro_short2', 'guiro_short3', 'guiro_short4')))
            for h in (0, 1): c = chord(cs[-1 if h else 0]); p['zt'].hit(q * 4 + h * 2, lo(c[1] if not h else (c[2][2] if len(cs) == 1 else c[1]), 34), .5, .5 + .1 * (not h) + .08 * up_)
            if s.r.random() < stab:
                for (x, v) in s.pick((((1.5, .55), (3.5, .7)), ((2.5, .65),), ((3.5, .7),), ((1.5, .7), (2, .45)))):
                    c = chord(cs[int(x >= 2 and len(cs) > 1)]); vo = voicing(c[2], 53, 65, 2, getattr(s, 'vz', None)); s.vz = vo
                    for j, m in enumerate(vo): p['zb'].hit(q * 4 + x, m, .3, v, pan=(-.3, .3)[j], dt=float(s.r.normal(0, .009)))
            if i % 8 == 2:
                pcs = chord(cs[-1])[2]; pool = [m for m in range(77, 93) if m % 12 in pcs]; k = s.r.integers(0, len(pool) - 3); run = pool[k:k + 4]; run = run if s.r.random() < .5 else run[::-1]
                for j, m in enumerate(run): p['zx'].hit(q * 4 + 2.5 + j * .25, m, .3, .42 + .09 * j)
def other_jokes(b, p):
    """The same tune for the next time round: whoever waits for a joke gets another one. Returns the segments (four bars) that differ."""
    def cut(names, a, z):
        for t in b.tracks:
            if t.name in names: t.notes = [x for x in t.notes if not a <= x[0] < z]
    ALL = ('wt', 'tu', 'tl', 'tb', 'bol', 'cl', 'fl', 'gl', 'pz')
    cut(ALL, 5.7, 7.9); p['pz'].hit(6, midi('F#5'), .4, .5); p['tu'].hit(7.5, midi('F1'), .4, .5)                                       # the big one stays away, somebody small deputises
    cut(ALL, 29.7, 31.9); p['wt'].hit(30, midi('F#2'), .5, .6); p['tu'].hit(31, midi('F2'), .5, .55)                                    # wrong first, then put right
    cut(ALL, 101.7, 102.6); p['cl'].hit(102, midi('F#4'), .3, .5); p['cl'].hit(102.5, midi('G4'), .3, .45); p['wt'].hit(103, midi('C2'), .5, .55)
    cut(ALL, 229.7, 231.4); p['fl'].hit(230, midi('F#5'), .4, .5)                                                                       # everybody has learnt it, except the flute
    cut(ALL, 253.7, 255.9); p['tl'].hit(254, midi('F1'), 1.3, .55, bend=(1., .35))                                                     # and the last note needs a moment to arrive
    cut(('cl', 'bn', 'bl', 'tu', 'tl'), 31.9, 63.9); p['pz'].hit(62, midi('F5'), .4, .4)                                                 # the violin is left alone with it
    cut(('pz', 'gl'), 63.9, 95.9)                                                                                                       # nobody contradicts the tuba
    cut(('tu', 'tl', 'gl'), 111.9, 127.9)
    cut(('cl', 'pz'), 191.9, 223.9)                                                                                                     # the duet without comments
    return (0, 1, 2, 3, 4, 5, 6, 7, 12, 13, 14, 15)
def piece():
    b = Band('training', BPM, BARS, swing=SWING, drift=-.014, tail=3., seed=11); p = band(b); h = Hand(p, 3); t = lambda n, v: midi(n)
    def tubas(s, marks, who='wt', vel=.8, tr=0): [p[who].hit((s + q) * 4 + x, midi(n) + tr, d, vel + dv) for q, x, n, d, dv in marks]
    ANSWER = [(1, 2, 'F#2', .9, .05), (3, 2, 'G2', .8, 0), (5, 2, 'F#2', .7, 0), (5, 3, 'F#2', .35, -.12), (7, 2, 'F2', .8, -.05)]
    # 0  the tune, bassoon, very little around it. First answer: enormous. Second: short and right. Third: he is not sure any more
    p['bn'].tune(0, T1, .7, -12); tubas(0, [(1, 2, 'F#2', .9, .08), (7, 2, 'F2', .4, -.2)]); tubas(0, [(3, 2, 'G2', .4, -.05)], 'tu'); p['tu'].hit(23, midi('F#2'), .3, .42); p['pz'].tune(0, '_:4 | _:4 | _:4 | _:3 Bb4:.5 A4:.5 | _:4 | _:4 | _:4 | _:3 A5:.4 _:.6', .5)
    h.bass(0, 'F2:1 _:1 C2:1 _:1 | F2:1 _:3 | F2:1 _:1 C2:1 _:1 | G2:1 _:2 D2:.5 C2:.5 | Bb1:1 _:1 A1:1 _:1 | D2:1 _:3 | G2:1 _:1 C2:1 _:1 | F2:1 _:3')
    p['gj'].chords(0, 'F F F Gm', OFF, 57, 72, 3, .8).chords(4, 'Bb+F D7 Gm7+C7 F', OFF, 57, 72, 3, .8); p['wb'].pat(7, '............o.x.')
    # 1  plucked violin takes it, the clarinet has opinions; where the big note belongs there is nothing, then something very small
    p['pz'].tune(8, T1, .74, 0); p['cl'].tune(8, '_:4 | _:3 E4:.5 F4:.5 | _:4 | _:2 G4:.5 Bb4:.5 _:1 | _:4 | _:3 C5:.25 D5:.25 C5:.5 | _:4 | _:1 A4:.5 F4:.5 _:2', .62); p['bn'].hit(11 * 4 + 3, midi('G2'), .4, .6); p['tu'].hit(13 * 4 + 2, midi('F#2'), .4, .55); p['tu'].hit(15 * 4 + 2, midi('F1'), .5, .6)
    h.bass(8, 'F2:1 _:1 A1:1 C2:1 | F2:1 _:1 _:1 E2:.5 Eb2:.5 | D2:1 _:1 C2:1 A1:1 | G1:1 _:1 _:1 A1:1 | Bb1:1 D2:1 C2:1 A1:1 | D2:1 _:1 _:1 F#2:1 | G2:1 _:1 C2:1 E2:1 | F2:1 _:1 _:.5 C2:.5 F1:1')
    p['ss'].chords(8, A, ('..o...g...o.....', '..o.......o.g...', '..h...o.........', '..........o...g.'), 60, 76, 3, .85); p['vp'].chords(8, A, ('....h...........', '............h...', '................'), 57, 70, 2, .7); h.brushes(10, 6, 1, .15, '....o...x.g.o.x.'); p['wl'].hit(8 * 4 + 23, None, .4, .5)
    # 2  the tuba is allowed to have the tune
    p['tu'].tune(16, 'F2:1 D2:.5 F2:.5 Bb2:1.2 _:.8 | G2:.5 F2:.5 Db2:.8 _:2.2 | F2:1 C2:.5 F2:.5 A2:1.2 _:.8 | F#2:.5 A2:.5 D2:.8 _:2.2 | _:4 | _:3 C2:.6 _:.4 | F2:.5 G2:.5 A2:.5 Bb2:.5 B2!:1 _:1 | C3:1.1 _:2.9', .7, arch=.14); p['bn'].tune(16, '_:4 | _:4 | _:4 | _:4 | G3:1 D3:.5 G3:.5 Bb3:1 A3:.8 _:.2 | G3:.5 E3:.5 C3:.8 _:2.2 | _:4 | _:4', .62, arch=.14); p['pz'].tune(16, '_:4 | _:2.5 G5:.5 F5:.5 Db5:.5 | _:4 | _:2.5 A5:.5 F#5:.5 D5:.5 | _:4 | _:2.5 G5:.5 E5:.5 C5:.5 | _:4 | _:4', .6); p['gl'].hit(17 * 4 + 3, midi('F6'), 1, .4)
    h.bass(16, 'Bb1:1 _:1 F2:1 _:1 | Bb1:1 _:3 | F2:1 _:1 C2:1 _:1 | D2:1 _:3 | G1:1 _:1 D2:1 _:1 | C2:1 _:3 | A1:1 _:1 B1:1 _:1 | C2:1 _:3', .5, .3)
    p['vp'].chords(16, B[:B.rfind(' ')], ('..o...o...h...o.', '..o...o.......o.', '..h...o...o.....', '......o...h...o.'), 60, 75, 3, .8); h.pats(16, 7); p['hh'].pat(16, '....o.......o...' * 7); p['wb'].pat(23, '........o...x...')
    # 3  trombone, half a beat late every time; the big wrong note is now a very small one
    late = '_:1 C5:.5 A4:.5 F4:.5 G4:.5 A4:1 | _:.5 C5:1 _:2.5 | _:1 C5:.5 A4:.5 F4:.5 G4:.5 A4:1 | _:.5 D5!:1 _:2.5 | _:1 D5:.5 C5:.5 A4:.5 Bb4:.5 C5:1 | _:.5 A4:.8 _:2.7 | _:1 Bb4:.5 A4:.5 G4:.5 E4:.5 G4:1 | F4:.6 _:3.4'
    p['tb'].tune(24, late, .68, -12, arch=.14); p['gl'].hit(25 * 4 + 2, midi('F#6'), 1, .65); p['pz'].hit(27 * 4 + 2, midi('G5'), .5, .55); tubas(24, [(7, 2, 'F1', .6, -.1), (7, 2.5, 'F1', .5, -.25)], 'tu')
    h.bass(24, 'F2:1 _:1 C2:1 _:1 | F2:1 _:1 _:1 C2:1 | F2:1 _:1 A1:1 _:1 | G1:1 _:1 _:1 D2:1 | Bb1:1 _:1 F2:1 _:1 | D2:1 _:1 _:1 D2:1 | G1:1 _:1 C2:1 _:1 | F2:1 _:3'); p['up'].chords(24, A, ('....o..g....o...', '....o.......h.g.', '..g.o.......o...', '....h...........'), 60, 76, 3, .78); h.brushes(27, 4, 1, .15); p['wv'].hit(24 * 4 + 7, None, .5, .45); p['cy'].hit(31 * 4 + 2, None, 2, .3)
    # 4  after hours: minor, the tune upside down on an old piano, the shed works on its own
    p['up'].tune(32, '_:.5 D5:.5 F5:.5 A5:.5 G5:1 F5:1 | D5:.8 _:3.2 | _:.5 D5:.5 G5:.5 Bb5:.5 A5:1 G5:1 | E5:.8 _:3.2 | _:.5 A5:.5 F5:.5 D5:.5 E5:1 F5:1 | D5:.8 _:3.2 | _:.5 Bb5:.5 G5:.5 E5:.5 F5:1 G5:1 | E5:.8 _:3.2', .52, arch=.14); p['bn'].tune(32, '_:4 | _:2 A2:1 _:1 | _:4 | _:2.5 C#3:.5 _:1 | _:4 | _:2 F3:.5 D3:.5 _:1 | _:4 | _:2 Bb2:.5 C3:1 _:.5', .6)
    h.bass(32, 'D2:1 _:3 | D2:1 _:2 A1:1 | G1:1 _:3 | A1:1 _:2 E2:1 | D2:1 _:3 | Bb1:1 _:2 F2:1 | G1:1 _:3 | C2:1 _:1 C2:.5 D2:.5 E2:.5 _:.5', .54, .1); [p['vp'].hit((32 + i) * 4 + 3, midi(n), .4, .45) for i, n in ((2, 'Bb4'), (4, 'A4'), (6, 'Bb4'))]
    for i, x in enumerate(('g.......g.......', 'g.......g.g.....', '................', 'g.......g.......', 'g.......g.......', '................', 'g.......g...g...', '................')): p['wc'].pat(32 + i, x, vel=1.1)
    [p['st'].hit(q * 4, None, 4, .4, 'stir_dl1') for q in (34, 38)]
    # 5  for once he means it: a slow tune over the same bars, and the sour F sharp is its tenderest note
    song = 'A4:1.5 C5:.5 F5:1.5 E5:.5 | D5:1 C5:.5 A4:.5 F4:2 | Bb4:1.5 D5:.5 G5:1.5 F5:.5 | E5:1 D5:.5 Bb4:.5 G4:2 | A4:1 C5:1 A5:1.5 G5:.5 | F#5!:1.5 E5:.5 D5:2 | Bb5:1 A5:.5 G5:.5 E5:1 G5:1 | F5:2.2 _:1.8'
    p['ut'].tune(40, song, .55, gate=1.05, arch=.16); LH = 'F3 C4 A3 C4 | D3 A3 F3 A3 | G3 D4 Bb3 D4 | C3 G3 E3 Bb3 | A3 F4 C4 F4 | D3 A3 F#3 C4 | G3 D4 C3 Bb3 | F3 C4 A3 _'
    for i, n in enumerate(LH.replace('|', ' ').split()): n != '_' and p['ut'].hit(160 + i, midi(n), 1.15, .36 + .05 * (i % 4 == 0))
    p['bl'].tune(40, '_:4 | _:2 A3:1.6 _:.4 | _:4 | _:2 E3:1.6 _:.4 | _:4 | _:2 F#3:1.6 _:.4 | _:4 | _:4', .36, arc=(.8, 1., .6)); p['tl'].hit(47 * 4 + 2, midi('F1'), 1., .4); p['wb'].hit(47 * 4 + 3.5, None, .2, .45); p['pz'].tune(40, '_:4 | _:4 | _:4 | _:2 G5:.5 Bb5:.5 _:1 | _:4 | _:2 A5:.5 C6:.5 _:1 | _:4 | _:4', .45)
    h.bass(40, 'F1:2 _:1 C2:1 | D2:2 _:2 | G1:2 _:1 D2:1 | C2:2 _:2 | A1:2 _:1 C2:1 | D2:2 _:1 F#2:1 | G1:1 _:1 C2:1 _:1 | F1:1.5 _:2.5', .52, 0); p['ss'].chords(40, SONG, ('......g.....g...', '..........g...g.', '................', '....g.........g.'), 60, 76, 3, .7); [p['st'].hit(q * 4, None, 4, .4, a) for q, a in ((43, 'stir_dl2'),)]; p['bp'].hit(43 * 4 + 3, None, .3, .4, 'heel_l')
    # 6  tuba and bassoon arm in arm
    duet = 'D3:1 Bb2:.5 D3:.5 F3:1.2 _:.8 | E3:.5 D3:.5 Bb2:.8 _:2.2 | A2:1 F2:.5 A2:.5 C3:1.2 _:.8 | A2:.5 C3:.5 F#2:.8 _:2.2 | Bb2:1 G2:.5 Bb2:.5 D3:1 C3:.8 _:.2 | Bb2:.5 G2:.5 E2:.8 _:2.2 | A2:.5 Bb2:.5 C3:.5 D3:.5 D#3!:1 _:1 | E3:.7 _:3.3'
    p['tu'].tune(48, 'F2:1 D2:.5 F2:.5 Bb2:1.2 _:.8 | G2:.5 F2:.5 Db2:.8 _:2.2 | F2:1 C2:.5 F2:.5 A2:1.2 _:.8 | F#2:.5 A2:.5 D2:.8 _:2.2 | G2:1 D2:.5 G2:.5 Bb2:1 A2:.8 _:.2 | G2:.5 E2:.5 C2:.8 _:2.2 | F2:.5 G2:.5 A2:.5 Bb2:.5 B2!:1 _:1 | C3:.7 _:3.3', .6, arch=.14); p['bn'].tune(48, duet, .76, 12, arch=.14); p['cl'].tune(48, '_:4 | _:2 Db5:.25 F5:.25 G5:.4 _:1.1 | _:4 | _:4 | _:4 | _:2 Bb4:.25 C5:.25 E5:.4 _:1.1 | _:4 | _:2 G5:.25 F5:.25 E5:.25 D5:.25 C5:.5 _:.5', .56); p['pz'].tune(48, '_:4 | _:4 | _:4 | _:2 A4:.25 C5:.25 F#5:.4 _:1.1', .6)
    h.bass(48, 'Bb1:1 _:1 F2:1 _:1 | Bb1:1 _:1 Db2:1 _:1 | F2:1 _:1 C2:1 E2:1 | D2:1 _:1 A1:1 _:1 | G1:1 _:1 D2:1 _:1 | C2:1 _:1 G1:1 _:1 | A1:1 _:1 B1:1 _:1 | C2:1 _:3', .56, .3); p['ss'].chords(48, B, ('..o.g.o...o...g.', '..o...o...g...o.', '..g.o.....o.....'), 60, 76, 3, .7); p['vp'].chords(48, B, ('..........h...h.', '......h.......h.', '................'), 57, 70, 2, .7); h.brushes(50, 6, 1, .1, '....o...g.g.o.x.')
    # 7  everybody, and everybody makes the mistake with him: once loud, once in a whisper
    p['bn'].tune(56, T1, .66, -12); p['pz'].tune(56, T1, .62, 0); p['cl'].tune(60, '|'.join(T1.split('|')[4:]), .5, 0); tubas(56, [(1, 2, 'F#2', .9, .05), (7, 2, 'F1', .6, -.15)])
    for n, m, v in (('tb', 'F#3', .62), ('cl', 'F#4', .62), ('fl', 'F#5', .55), ('gl', 'F#6', .4)): p[n].hit(57 * 4 + 2, midi(m), .6, v)
    p['cl'].hit(59 * 4 + 2, midi('G4'), .5, .5); p['tb'].hit(59 * 4 + 2, midi('Bb3'), .4, .45); p['pz'].hit(61 * 4 + 2, midi('F#5'), .4, .45); p['pz'].hit(61 * 4 + 3, midi('F#4'), .4, .35)
    h.bass(56, 'F2:1 _:1 C2:1 _:1 | F2:1 _:1 F#2:1 _:1 | F2:1 _:1 A1:1 _:1 | G1:1 _:1 G2:1 D2:1 | Bb1:1 _:1 A1:1 _:1 | D2:1 _:3 | G2:1 D2:1 C2:1 E2:1 | F2:1 _:3', .62); p['gj'].chords(56, A, ('..o.....o.....h.', '..o.......o.....', '....o.......h...'), 57, 72, 3, .8); h.pats(56, 7); h.brushes(60, 3, 1, 0); p['wb'].pat(63, '........o.....x.'); p['cy'].hit(57 * 4 + 2, None, 2, .3)
    # 8, 9  only on the second time round: half a minute in which nobody jokes. The opening falls by the same steps, but slowly and through other keys
    far = 'D5:1.5 Bb4:.5 F4:1 G4:1 | Bb4:2.6 _:1.4 | C5:.5 D5:.5 Eb5:1.5 D5:.5 C5:1 | A4:2.4 _:1.6 | D5:1.5 C5:.5 Bb4:1 D5:1 | F#5:2 A5:1 F#5:1 | G5:1.5 F5:.5 D5:1 Bb4:1 | C5:2.6 _:1.4 | G5:1.5 F5:.5 Eb5:1 G5:1 | Bb5:1.5 G5:.5 E5:2 | F5:1.5 D5:.5 Bb4:1 D5:1 | F5:1 D5:1 B4:2 | Eb5:1.5 D5:.5 C5:1 G4:1 | A4:1 C5:1 Eb5:2 | D5:2.5 _:1.5 | Bb4:.5 C5:.5 D5:.5 E5:.5 G5:1.4 _:.6'
    p['ut'].tune(64, far, .52, gate=1.05, arch=.18); LH = 'Bb2 F3 D3 F3 | G2 D3 Bb3 _ | Eb3 Bb3 G3 Bb3 | F2 C3 Eb3 _ | D3 Bb3 F3 Bb3 | D3 A3 C4 _ | G2 D3 Bb3 D3 | C3 G3 Bb3 _ | Eb3 Bb3 G3 Bb3 | E3 C4 G3 _ | F3 Bb3 D3 Bb3 | G2 F3 B3 _ | C3 G3 Eb3 G3 | F2 C3 A3 _ | Bb2 F3 D3 F3 | C3 G3 E3 _'
    for i, n in enumerate(LH.replace('|', ' ').split()): n != '_' and p['ut'].hit(256 + i, midi(n), 1.2, .34 + .05 * (i % 4 == 0))
    p['bl'].tune(64, '_:4 | _:2 G3:1.7 _:.3 | _:4 | _:2 A3:1.7 _:.3 | _:4 | _:2 C4:1.7 _:.3 | _:4 | _:2 Bb3:1.7 _:.3 | _:4 | _:4 | _:4 | _:2 D4:1.7 _:.3 | _:4 | _:2 C4:1.7 _:.3 | _:2 Bb3:1.7 _:.3 | _:4', .36, arc=(.8, 1., .6))
    p['pz'].tune(72, 'Eb5:1 _:1 Bb4:1 _:1 | C5:1 _:3 | D5:1 _:1 F4:1 _:1 | D5:1 _:3 | C5:1 _:1 Eb4:1 _:1 | C5:1 _:3 | F4:1 _:1 D4:1 _:1 | _:4', .42)
    h.bass(64, 'Bb1:2 _:2 | G1:2 _:2 | Eb2:2 _:2 | F2:2 _:2 | D2:2 _:2 | D2:2 _:2 | G1:2 _:2 | C2:2 _:2 | Eb2:2 _:1 Bb1:1 | E2:2 _:2 | F2:2 _:1 D2:1 | G1:2 _:2 | C2:2 _:1 G1:1 | F1:2 _:2 | Bb1:2 _:1 F2:1 | C2:2 _:2', .5, 0); p['ss'].chords(72, 'Eb C7 Bb G7 Cm7 F7 Bb C7', ('......g.....g...', '..........g...g.', '....g.........g.'), 60, 76, 3, .65); p['st'].hit(71 * 4, None, 4, .4, 'stir_dl2')
    for s, names in enumerate((A, A, B[:B.rfind(' ')], A, C, SONG, B, A, 'Bb Gm Eb F7 Bb/D D7 Gm C7', 'Eb C7 Bb G7 Cm7 F7 Bb C7')): h.thrash(s * 8, names, stab=(0, .55, 0, .25, 0, 0, 0, .3, 0, 0)[s], holes=(1, 3, 7) if s in (0, 7) else (7,) if s in (1, 3) else (6, 7), light=s in (3, 4, 5, 8, 9))
    return b, p
def repair():
    """Four bars that can begin with any player alone. tune: in order. wrong: the same pieces in the wrong order, by the wrong people"""
    b = Band('repair', BPM, 4, swing=SWING, drift=0., tail=3., seed=23); p = band(b); h = Hand(p, 5); CH = 'F F Gm7+C7 F'
    p['ub'].tune(0, 'F2:1 _:1 C2:1 _:1 | F2:1 _:1 _:.5 C2:.5 D2:.5 E2:.5 | G2:1 _:1 C2:1 _:1 | F2:1 _:1 F1:1 _:1', .62); p['wl'].pat(0, 'o.......h.......|o.......h...o...|o.......h.......|o.......o.......'); p['wc'].pat(0, '....o.......o.g.|....o.......o...|....o.g.....o...|....o.....g.x...', vel=1.); p['sn'].pat(0, '....g..g....g...|....g.......g..g|....g..g....g...|....g.......h...'); p['gj'].chords(0, CH, '....o.......o...', 57, 72, 3, .8); p['ss'].chords(0, CH, '..........h...h.', 60, 76, 3, .6)
    p['bn'].tune(0, '_:.5 C5:.5 A4:.5 F4:.5 G4:1 A4:1 | C5:.8 _:3.2 | _:.5 Bb4:.5 A4:.5 G4:.5 E4:1 G4:1 | F4:.7 _:3.3', .68, -12); p['pz'].tune(0, '_:.5 C5:.5 A4:.5 F4:.5 G4:1 A4:1 | C5:.8 _:3.2 | _:.5 Bb4:.5 A4:.5 G4:.5 E4:1 G4:1 | F4:.7 _:3.3', .5); p['tu'].hit(6, midi('F2'), .5, .6); p['tu'].hit(14, midi('F1'), .5, .6)
    w = 'A4:1 G4:1 _:.5 F4:.5 C5:.5 A4:.5 | _:1 F#4!:.8 _:2.2 | G4:1 E4:1 _:.5 A4:.5 Bb4:.5 G4:.5 | _:1 F#4!:.8 _:2.2'      # last cell first
    for n in ('hm', 'fl', 'tb'): p[n].t.stem = 'wrong'
    x = b.seat('wx', 'tuba_stac', stem='wrong', gain=-2, loose=12, lag=10, dyn=18, eq=[('hp', 38), ('peak', 700, 2, .8)], send=dict(room=-10)); y = b.seat('wy', 'glock', stem='wrong', gain=-12, pan=.3, send=H); x.tune(0, w, .7, -24); [y.hit(q, midi(n), .8, .5) for q, n in ((5, 'F2'), (13, 'F2')) for n in ('F6',)]; return b, p
CUES = {}
def cue(kind, beats, clip):
    def d(f): CUES[clip] = (kind, beats, f); return f
    return d
@cue('lonely', 4, 'lonely_1')
def l1(p, b): b.seat('lb', 'bassoon', stem='cue', gain=-8, sus=True, rel=.25, send=dict(hall=-8)).hit(0, midi('C3'), 1.6, .3, fall=.35)
@cue('lonely', 4, 'lonely_2')
def l2(p, b): b.seat('lz', 'vlnsolo_pizz', stem='cue', gain=-1, pan=-.15, send=dict(hall=-8)).hit(0, midi('F4'), 1.5, .6); p['wc'].hit(2, None, .2, .7); p['wc'].hit(2.5, None, .2, .5)
@cue('lonely', 4, 'lonely_3')
def l3(p, b): b.seat('lg', 'glock', stem='cue', gain=-9, pan=.2, send=dict(hall=-8)).hit(0, midi('C6'), 3, .5)
@cue('lonely', 4, 'lonely_4')
def l4(p, b): p['tu'].hit(0, midi('F1'), 1, .4)
@cue('oops', 4, 'oops_1')
def o1(p, b): p['pz'].tune(0, 'G4:.5 A4:.5', .6); p['wt'].hit(1.5, midi('F#2'), .9, .8)
@cue('oops', 4, 'oops_2')
def o2(p, b): p['bn'].tune(0, 'A3:.5 G3:.5', .65); p['gl'].hit(1.5, midi('F#6'), 1, .55); p['wt'].hit(2.5, midi('F#2'), .7, .6)
def trumpets(b): return b.seat('ft', 'tpt_mute', stem='cue', gain=-9, pan=-.15, loose=9, sus=True, rel=.06, send=H)
def roll(p, v=.5): p['sn'].pat(0, 'g.g.o...........', vel=v * 2); p['kk'].hit(1.5, None, .4, .7); p['cy'].hit(1.5, None, 1, .35)
@cue('ready', 4, 'ready_1')
def r1(p, b): trumpets(b).tune(0, 'C5:.25 C5:.25 C5:.5 _:.5 F5!:.7 _:1.8', .7); p['gl'].hit(1.5, midi('F6'), 1, .5); p['tu'].hit(1.5, midi('F2'), .5, .6); roll(p); p['wb'].hit(3, None, .2, .6)
@cue('ready', 4, 'ready_2')
def r2(p, b): trumpets(b).tune(0, 'F5:.25 F5:.25 E5:.3 _:.7 F5!:.6 _:1.9', .7); p['pz'].tune(0, '_:1.5 A5:.5 _:2', .6); p['tu'].tune(0, '_:1.5 F2:.5 _:.5 C2:.4 _:.1 F1:.5 _:.5', .66); roll(p)
@cue('ready', 4, 'ready_3')
def r3(p, b): p['cl'].tune(0, 'C5:.25 D5:.25 E5:.5 _:.5 F5!:.5 _:2', .7); p['gl'].tune(0, 'C6:.25 D6:.25 E6:.5 _:.5 F6:.5 _:2', .5); p['tb'].tune(0, '_:1.5 A3:.5 _:2', .7); p['wt'].hit(2.5, midi('F1'), .4, .5); roll(p)
@cue('small', 2, 'small_1')
def s1(p, b): p['wb'].hit(0, None, .2, .6); p['wb'].hit(.5, None, .2, .75); b.seat('tr', 'triangle', stem='cue', gain=-22, send=H).hit(1, None, 1, .5)
@cue('small', 2, 'small_2')
def s2(p, b): p['wc'].hit(0, None, .2, .7); p['wc'].hit(.5, None, .2, .8); p['wb'].hit(1, None, .2, .8)
def cues():
    for clip, (kind, beats, f) in CUES.items(): b = Band(clip, BPM, beats / 4, swing=SWING, drift=0., tail=2.5, seed=31 + len(clip)); p = band(b); f(p, b); yield clip, kind, beats, b
