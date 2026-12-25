#!/usr/bin/env python3
"""Three theme sketches for the blind comparison. usage: sketches.py OUT_DIR"""
import sys, soundfile as sf
from band import *
R = dict(room=-9); H = dict(room=-11, hall=-19)
def kit(b, room=R):
    return dict(sn=b.seat('b_snare', gain=-7, pan=-.08, lag=6, loose=4, send=room), st=b.seat('b_stir', gain=-16, pan=.05, loose=9, send=room), hh=b.seat('b_hat', gain=-14, pan=.28, loose=5, send=room), kk=b.seat('b_kick', gain=-6, loose=4, eq=[('lp', 5000)], send=dict(room=-14)))
def a():
    """The band is too polite to say that the note was wrong: F sharp over F, and later they move the chord under it."""
    b = Band('sk_a', 112, 25, swing=.61); k = kit(b)
    bn = b.seat('bassoon_stac', gain=-1, pan=.12, loose=8, send=H); pz = b.seat('vlnsolo_pizz', gain=-7, pan=-.15, loose=7, send=H); tu = b.seat('wartuba', gain=0, pan=.02, loose=9, lag=14, eq=[('hp', 38)], send=dict(room=-10)); ub = b.seat('ubass', gain=-3, loose=5, lag=4, art='sneakybass_pluck', eq=[('hp', 38)], send=dict(room=-15)); gj = b.seat('ganjo', gain=-11, pan=-.35, loose=6, send=R); wb = b.seat('woodblock', gain=-13, pan=.4, send=R); gl = b.seat('glock', gain=-12, pan=.3, send=H); vp = b.seat('vla_pizz', gain=-10, pan=.25, send=H); cl = b.seat('clarinet_stac', gain=-7, pan=.3, loose=8, send=H)
    T = '_:.5 C5:.5 A4:.5 F4:.5 G4:1 A4:1 | C5:.8 _:3.2 | _:.5 C5:.5 A4:.5 F4:.5 G4:1 A4:1 | D5!:.8 _:3.2 | _:.5 D5:.5 C5:.5 A4:.5 Bb4:1 C5:1 | A4:.8 _:3.2 | _:.5 Bb4:.5 A4:.5 G4:.5 E4:1 G4:1 | F4:.7 _:3.3'
    for s, on in ((0, 0), (16, 1)):
        bn.tune(s, T, .72, -12); pz.tune(s, T, .5 + .1 * on, 0)
        for q, n, v in ((1, 'F#2', .85), (3, 'G2', .8), (5, 'F#2', .78), (7, 'F2', .7)): tu.hit((s + q) * 4 + 2, midi(n), .8, v, 's')
        for q, n in ((5, 'F#2'), (5.25, 'F#2')): tu.hit((s + q) * 4 + 2.5, midi(n), .4, .6, 'ss')
        for i, (x, y) in enumerate((('F2', 'C2'), ('F2', None), ('F2', 'C2'), ('G2', 'D2'), ('Bb2', 'A2'), ('D2', 'D2'), ('G2', 'C2'), ('F2', None))):
            ub.hit((s + i) * 4, midi(x), .9, .66); y and ub.hit((s + i) * 4 + 2, midi(y), .9, .58)
        gj.chords(s, 'F F F Gm Bb+F D7 Gm7+C7 F', '....x...|....x.o.'.replace('|', ''), 57, 74, 3, .8)
        k['hh'].pat(s, '....o.......o...' * 8, 'hh_foot'); k['sn'].pat(s, '....o..g....o...' * 7 + '....o...x.o.x...', 'snare_hit'); k['kk'].pat(s, 'o.......h.......' * 8, 'cajon_kick'); wb.pat(s, '................|............o.x.|................|................' * 2, vel=.8)
        [k['st'].hit((s + i) * 4, None, 4, .5, 'stir_dl2') for i in range(8)]
        if on: gl.tune(s, T, .5, 12); cl.tune(s, '_:4 | _:3 E4:.5 F4:.5 | _:4 | _:3 F#4:.5 G4:.5 | _:4 | _:3 C5:.5 Bb4:.5 | _:4 | _:4', .6)
    B = 'F2:1 D2:.5 F2:.5 Bb2:1.4 _:.6 | G2:.5 F2:.5 Db2:1 _:2 | F2:1 C2:.5 F2:.5 A2:1.4 _:.6 | F#2:.5 A2:.5 D2:1 _:2 | G2:1 D2:.5 G2:.5 Bb2:1 A2:1 | G2:.5 E2:.5 C2:1 _:2 | F2:.5 G2:.5 A2:.5 Bb2:.5 B2:.8 _:1.2 | C3!:.8 _:3.2'
    tu.tune(8, B, .74, art='s'); vp.chords(8, 'Bb Bbm6 F D7 Gm7 C7 F C7', '..o...o...o...o.', 58, 74, 3, .85); pz.tune(8, '_:4 | _:2.5 G5:.5 F5:.5 Db5:.5 | _:4 | _:2.5 A5:.5 F#5:.5 D5:.5 | _:4 | _:2.5 G5:.5 E5:.5 C5:.5 | _:4 | _:4', .6)
    k['sn'].pat(8, 'g..go.g.g..go..g' * 7, 'snare_hit'); k['hh'].pat(8, '....o.......o...' * 7, 'hh_foot'); wb.pat(15, '......o...x.....'); tu.hit(96, midi('F1'), .8, .7, 's'); bn.hit(96, midi('F3'), .5, .6); return b
def b_():
    """A tuba with a tune made for something small. Every first line loses a beat; the next line politely gives it back."""
    b = Band('sk_b', 104, 25, swing=.52); k = kit(b)
    tu = b.seat('wartuba', gain=1, loose=9, lag=10, eq=[('hp', 38)], send=dict(room=-9)); gl = b.seat('glock', gain=-7, pan=.25, loose=6, send=H); ss = b.seat('strumstick', gain=-7, pan=-.35, loose=6, send=R); ub = b.seat('ubass', gain=-6, art='sneakybass_finger', send=dict(room=-15)); cv = b.seat('claves', gain=-15, pan=.4, send=R); fl = b.seat('flute_stac', gain=-6, pan=.2, loose=8, send=H); hm = b.seat('horn_mute', gain=-9, pan=-.2, loose=8, sus=True, rel=.05, send=H); wc = b.seat('w_click', gain=-13, pan=-.3, send=R)
    P1 = 'E3:.5 E3:.25 F3:.25 G3:.5 E3:.5 C3:1 G2:1 | A2:.5 A2:.25 B2:.25 C3:.5 A2:.5 D3:1.5 _:.5 | E3:.5 E3:.25 F3:.25 G3:.5 E3:.5 A3:1 F3:1 | D3:.5 G2:.5 B2:.5 D3:.5 C3:1'          # 15 beats
    P2 = 'E3:.5 E3:.25 F3:.25 G3:.5 E3:.5 C3:1 G2:1 | A2:.5 A2:.25 B2:.25 C3:.5 A2:.5 D3:1.5 _:.5 | G3:.5 F3:.25 E3:.25 D3:.5 E3:.5 F3:1 A3:1 | G2:.5 A2:.5 B2:1 _:1 C3!:1 _:1'         # 17 beats
    for s, lead in ((0, 0), (16, 1)):
        for off, P in ((0, P1), (15, P2)):
            o = s + off / 4; (tu.tune(o, P, .74, -12, art='ss') if not lead else (tu.tune(o, P, .74, -12, art='ss'), fl.tune(o, P, .6, 24)))
            for i, (r, f, ch) in enumerate((('C5', 'G5', 'C'), ('A4', 'F5', 'F'), ('C5', 'A4', 'C'), ('G4', 'G4', 'G7'))):
                n = 4 if off or i < 3 else 3; gl.hit(o * 4 + i * 4, midi(r), .9, .55); n > 3 and gl.hit(o * 4 + i * 4 + 2, midi(f), .9, .48); [ss.t.note(o * 4 + i * 4 + q, m, .2, .5 + .1 * (q % 2 == 1), dt=.013 * j + ss.r.normal(0, .005)) for q in (.5, 1, 1.5, 2.5, 3, 3.5)[:6 if n > 3 else 4] for j, m in enumerate(voicing(chord(ch)[2], 55, 71, 3))]; cv.hit(o * 4 + i * 4 + 1, None, .2, .6); n > 3 and cv.hit(o * 4 + i * 4 + 3, None, .2, .6)
        wc.hit((s + 7) * 4 + 3.0, None, .3, .8); wc.hit((s + 7) * 4 + 1.5, None, .3, .6)
        k['kk'].pat(s, 'o.......o.......' * 7, 'cajon_kick'); k['sn'].pat(s, '....o.g.....o..g' * 7, 'snare_hit')
    M = 'A3:.5 A3:.5 _:1 A3:.5 C4:.5 _:1 | B3:.5 G3:.5 _:3 | A3:.5 A3:.5 _:1 C4:.5 E4:.5 _:1 | D4:1 _:3'
    for i in (0, 4): hm.tune(8 + i, M, .7); ub.tune(8 + i, 'A2:1 _:1 E2:1 _:1 | G2:1 _:1 D2:1 _:1 | A2:1 _:1 F2:1 _:1 | G2:1 _:1 G2:.5 F2:.5 E2:.5 D2:.5', .65); ss.chords(8 + i, 'Am G F G7', '..o.o.o...o.o.o.', 55, 71, 3, .8); k['sn'].pat(8 + i, 'g..go..gg..go.g.' * 4, 'snare_hit'); tu.tune(8 + i, '_:4 | _:2 G2:.5 G1:.5 _:1 | _:4 | _:2 G1:.5 A1:.5 B1:.5 _:.5', .7, art='ss')
    tu.hit(96, midi('C2'), .7, .7, 'ss'); gl.hit(96, midi('C6'), 1, .5); return b
def c():
    """Workbench: tools keep the time, a picked three-string and a clarinet talk, a blue note is corrected each time."""
    b = Band('sk_c', 92, 19, swing=.5); at0 = b.at; b.at = lambda q: at0(q + (.045 if abs(q * 4 % 2 - 1) < .01 else 0)); k = kit(b)
    ss = b.seat('strumstick', gain=-4, pan=-.25, loose=6, send=R); ub = b.seat('ubass', gain=-3, lag=5, art='sneakybass_pluck', send=dict(room=-15)); cl = b.seat('clarinet_stac', gain=-3, pan=.15, loose=8, send=H); xy = b.seat('xylo', gain=-11, pan=.25, send=H); tu = b.seat('wartuba', gain=-2, lag=12, send=dict(room=-10)); tb = b.seat('tpt_mute', gain=-8, pan=.35, loose=8, sus=True, rel=.05, send=H); w = {n: b.seat(n, gain=g, pan=p, loose=5, send=R) for n, g, p in (('w_click', -10, .3), ('w_lock', -10, -.35), ('w_vent', -17, .5), ('w_box', -11, -.1), ('w_clank', -15, .4), ('w_spring', -13, .1))}
    M = 'D5:.5 F#5:.25 A5:.65 _:.6 B5:.25 A5:.25 F#5:.5 _:1 | E5:.5 F5:.25 F#5!:.5 _:.25 D5:.4 _:2.1 | D5:.5 F#5:.25 A5:.65 _:.6 C6:.25 B5:.25 A5:.5 _:1 | G5:.25 F#5:.25 E5:.5 D5:.5 _:2.5'
    for s in range(0, 16, 4):
        if s != 8: cl.tune(s, M, .7, -12); xy.tune(s, M, .45 if s < 12 else .6, 0)
        ss.chords(s, 'D D G A7' if s != 8 else 'G D Em A7', 'o..g..o.g.o..g..', 57, 74, 3, .85, res=4); ub.tune(s, ('D2:.75 D2:.5 _:.75 A1:.5 C2:.5 C#2:.5 _:.5 | D2:.75 D2:.5 _:.75 F2:.5 F#2:.5 _:1 | G1:.75 G1:.5 _:.75 G2:.5 F#2:.5 F2:.5 _:.5 | A1:.75 E2:.5 _:.25 D2:.5 _:2' if s != 8 else 'G1:.75 G1:.5 _:.75 B1:1 _:1 | D2:.75 D2:.5 _:.75 C2:1 _:1 | E2:.75 E2:.5 _:.75 B1:1 _:1 | A1:.75 A1:.5 _:.75 C#2:.5 E2:.5 _:1'), .66)
        w['w_click'].pat(s, 'g.ogg.o.g.ogg.o.' * 4); w['w_lock'].pat(s, '....x.......x..g' * 3 + '....x...........'); w['w_box'].pat(s, 'x.....h...x.....' * 3 + 'x..x............'); w['w_vent'].pat(s, '..............o.' + '................' * 3)
        k['sn'].pat(s, '....o..g....o..g' * 4, 'snare_hit'); tu.tune(s, '_:4 | _:2.5 D2:.5 D1:.5 _:.5 | _:4 | _:2 A1:.5 C#2:.5 D2:.5 _:.5', .74, art='s'); w['w_spring'].hit((s + 3) * 4 + 3.5, None, .5, .6)
    tb.tune(8, 'B4:.5 D5:.25 B4:.5 _:.75 G4:.5 _:1.5 | A4:.5 F#4:.25 D4:.5 _:2.75 | B4:.5 D5:.25 E5:.5 _:.75 G5:.5 _:1.5 | G5:.25 F5:.25 E5:.25 C#5:.5 _:2.75', .7)
    tu.hit(64, midi('D2'), .6, .7, 's'); cl.hit(64, midi('D5'), .4, .6); w['w_box'].hit(64, None, .5, .8); return b
if __name__ == '__main__':
    for n, f in (('a', a), ('b', b_), ('c', c)):
        if sys.argv[2:] and n not in sys.argv[2:]: continue
        s = f(); x = s.render()['base']; m, i = master({'x': x}, -16., bands=[]); y = m['x'][int(.2 * SR):]; q = int(1.5 * SR); y[-q:] *= np.linspace(1, 0, q)[:, None]; sf.write(f'{sys.argv[1]}/{n}.wav', y, SR); print(n, round(len(y) / SR, 1), i['lufs'], i['balance'], {k: round(float(v), 1) for k, v in s.report.items()}, flush=True)
