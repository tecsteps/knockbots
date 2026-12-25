#!/usr/bin/env python3
"""make_generated.py [family ...]: cuts the takes of library/generated (made with OpenAI Sound, see generated.json there) into clips: mix/clips/mix/gen (flac, 48 kHz mono).
What uses them: mix/generated.mjs. What each clip is made of: mix/clips/generated.json. Nothing here is needed to build the mix without them."""
import json, os, sys, zlib
me = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, me + '/../../design/impacts/tools'); sys.path.insert(0, me)
import numpy as np, soundfile as sf
import kit
from kit import *
import make_hits as old
GEN = me + '/../../library/generated/'; OUT = me + '/../clips/mix/gen'; os.makedirs(OUT, exist_ok=True); M = {}; LONGEST = dict(fist=.3, hard=.42, sole=.42, mass=.6, guard=.3, parry=.5, tear=1.9, ko=2.5, fall=.9); TAKES = {}; READ = set()
def take(name, a, b, least=.1):
    """All separate events of a take between two times, each cut 0.5 ms before its strike."""
    READ.add('generated/' + name); k = (name, a, b)
    if k in TAKES: return TAKES[k]
    x, _ = sf.read(f'{GEN}{name}.flac', dtype='float64', always_2d=True); x = x.mean(1)[int(a * SR):int(b * SR)]; h = 240; n = len(x) // h; e = np.sqrt((x[:n * h].reshape(n, h) ** 2).mean(1)); on = e > np.percentile(e, 99.5) * .025; out = []; i = 0
    while i < n:
        if not on[i]: i += 1; continue
        j = last = i
        while j < n and j - last < 70: last = j if on[j] else last; j += 1
        y = x[max(0, i * h - SR // 20):min(len(x), (last + 1) * h)]; w = np.abs(hp(y, 60)); s = max(0, int(np.argmax(w > .12 * w.max())) - 24); y = y[s:]
        if len(y) > least * SR: out.append(fade(y, .0005, min(.08, len(y) / SR / 4)) / np.abs(y).max())
        i = j
    TAKES[k] = out; return out
def clip(name, n):
    def add(f): M[name] = (n, f); return f
    return add
at = lambda l, n: l[n % len(l)]
JAB = lambda: take('steel_strikes', 0, 54.9); SLAM = lambda: take('steel_strikes', 57.5, 114.9); CRASH = lambda: take('steel_strikes', 118, 175); LOW = lambda: take('steel_low', 0, 58); HULL = lambda: take('steel_low', 118.1, 176); KICK = lambda: take('kick_fall_block', 0, 58.5, .3); FALL = lambda: take('kick_fall_block', 58.5, 118, .45); BLOCK = lambda: take('kick_fall_block', 121, 176.5, .3); PARRY = lambda: take('parry_tear_final', 0, 55, .15); TEAR = lambda: take('parry_tear_final', 55, 125, .5); FINAL = lambda: take('parry_tear_final', 125, 175, .8)

@clip('fist', 12)        # a light blow: the crack of the plate, and right under it the push of the arm, bent up to where a laptop still plays it
def _(n, r): return hp(mix((shelf(damp(at(JAB(), n), .16, .3), 5000, -5), 0), (damp(lp(at(SLAM(), n + 3), 1800), .1, .4), -3, r.uniform(0, 3)), (old.body(at(LOW(), n), r.uniform(95, 125), .2, r, 9, 620), -1)), 60)
@clip('hard', 10)
def _(n, r): return hp(mix((shelf(damp(at(SLAM(), n), .3, .4), 6000, -3), 0), (damp(hp(at(CRASH(), n), 300), .25, .4), -7, r.uniform(2, 9)), (old.body(at(HULL(), n), r.uniform(80, 100), .3, r, 9, 560), 0)), 50)
@clip('sole', 8)
def _(n, r): return hp(mix((old.body(at(KICK(), n), r.uniform(75, 95), .35, r, 8, 700), 1), (damp(lp(at(SLAM(), n + 6), 1600), .16, .4), -1, r.uniform(0, 3)), (damp(lp(at(BLOCK(), n), 1400), .12, .4), -2)), 45)
@clip('mass', 9)
def _(n, r): return mix((old.body(at(HULL(), n), r.uniform(62, 84), r.uniform(.5, .8), r, 10, 520), 0), (lp(at(HULL(), n + 4), 420), -5, r.uniform(4, 22)))
MADE = {}
for f_ in ('sources', 'hit', 'bot'): MADE.update(json.load(open(f'{me}/../clips/{f_}.json')))
def OLD(name): READ.update(MADE[name]); return sf.read(f'{me}/../clips/{name}.flac', dtype='float64', always_2d=True)[0].mean(1)      # a recording of the mix, with its sources
@clip('guard', 8)        # the recorded clank stays in front; behind it a thick plate that is allowed to ring for a fifth of a second. The generated block alone is a wooden box.
def _(n, r): o = OLD(f'mix/hit/guard_{n % 8 + 1}'); return hp(mix((o / np.abs(o).max(), 0), (damp(hp(at(SLAM(), n + 1), 180), .16, .35), 0), (damp(lp(at(LOW(), n), 400), .14, .4), -6)), 90)
@clip('parry', 8)
def _(n, r): return hp(mix((damp(lp(tame(shelf(at(PARRY(), n), 4000, -10), 32), 8000), .3, .35), -2), (damp(at(JAB(), n), .12, .3), -3), (damp(lp(at(SLAM(), n + 2), 1800), .2, .4), 1), (old.body(at(LOW(), n), 150, .16, r, 5, 700), -2)), 90)
@clip('tear', 6)
def _(n, r): return hp(at(TEAR(), n), 45)
@clip('ko', 3)          # the end of real metal, on the floor of the old recorded one: its lowest octaves are kept
def _(n, r): o = lp(lp(OLD(f'mix/tamed/impacts_ko_0{n + 1}'), 170), 170); return hp(mix((at(FINAL(), n), 0), (old.body(at(HULL(), n), 62, .8, r, 9, 480), 1), (o / np.abs(o).max(), 5)), 28)
@clip('fall', 6)
def _(n, r): return hp(at(FALL(), n), 40)

# ---- The robots' own bodies: what the struck machine sounds like, how it sets a foot down, how it drives. The takes were asked for by material (docs/CHARACTERS.md, "Machine").
SPAN = {  # robot: part -> (take, from, to, clips, longest s, shortest s)
    'titan': dict(hit=('titan_echo', 0, 23, 8, .75, .3), step=('titan_echo', 23.2, 43, 7, .55, .3), effort=('titan_echo', 43.2, 63.2, 4, .9, .4), winch=('titan_echo', 63.4, 83, 6, .7, .3)),
    'echo': dict(hit=('titan_echo', 83.5, 109, 10, .4, .06), step=('titan_echo', 109.5, 129.5, 8, .25, .03), spring=('titan_echo', 129.8, 151, 7, .7, .3)),
    'volt': dict(hit=('volt_brass', 0, 23.3, 10, .5, .3), step=('volt_brass', 63.4, 87.2, 9, .35, .12), effort=('volt_brass', 23.3, 43.4, 6, .7, .4)),
    'brass': dict(hit=('volt_brass', 87.4, 111.2, 10, .65, .3), step=('volt_brass', 111.4, 133.2, 10, .45, .2), effort=('volt_brass', 133.4, 155, 9, .45, .2)),
    'frost': dict(hit=('ronin_frost_anubis_onyx', 39.5, 61.4, 6, .7, .3), effort=('ronin_frost_anubis_onyx', 61.5, 83.4, 6, .2, .08)), 'anubis': dict(hit=('ronin_frost_anubis_onyx', 83.5, 103.4, 5, .42, .2), effort=('ronin_frost_anubis_onyx', 103.5, 123.4, 5, .5, .2)),
    'onyx': dict(hit=('ronin_frost_anubis_onyx', 123.5, 147.4, 6, .7, .3), effort=('ronin_frost_anubis_onyx', 147.5, 177, 4, .9, .4)) }
for r_, parts in SPAN.items():
    for part, (t, a, b, n_, long_, least) in parts.items(): M[f'{r_}_{part}'] = (n_, lambda n, r, t=t, a=a, b=b, least=least: hp(at(take(t, a, b, least), n), 45)); LONGEST[f'{r_}_{part}'] = long_

if __name__ == '__main__':
    only = sys.argv[1:]; js = me + '/../clips/generated.json'; made = json.load(open(js)) if only and os.path.exists(js) else {}
    for name, (count, f) in M.items():
        if only and name not in only: continue
        for i in range(count):
            READ.clear(); TAKES_ = len(TAKES); x = f(i, np.random.default_rng(zlib.crc32(f'gen{name}{i}'.encode()))); assert np.isfinite(x).all(), name; x = x[:int(LONGEST.get(name, 2) * SR)]; x = fade(x, 0, min(.25, len(x) / SR * .45)); sf.write(f'{OUT}/{name}_{i + 1}.flac', x / np.abs(x).max() * .7, SR, subtype='PCM_16'); made[f'mix/gen/{name}_{i + 1}'] = sorted(READ)
        P_ = np.abs(np.fft.rfft(x, 1 << 17)) ** 2; q = np.fft.rfftfreq(1 << 17, 1 / SR); s = lambda a, b: round(100 * P_[(q >= a) & (q < b)].sum() / P_.sum()); print(f'{name:8s} {count} x  {len(x) / SR:.2f} s   <100 {s(20, 100)}  -200 {s(100, 200)}  -700 {s(200, 700)}  -2.5k {s(700, 2500)}  up {s(2500, 2e4)}')
    json.dump(made, open(js, 'w'), indent=1); print({k: len(v) for k, v in TAKES.items()})
