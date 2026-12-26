"""Onyx does not speak. It burns: sounds made of fire, forged plate and claws on concrete. onyx.py <folder> [line ...] writes <line>.wav"""
import os, sys, numpy as np, soundfile as sf
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + '/..')
import body as B, volt as V
from body import SR, rec, put, fade, band, db, rms
def bed(name, s, lo=30, hi=9000, turn=1., at=.2):
    x = rec(name); x = x[int(min(at, .15 * len(x) / SR) * SR):]; i = np.arange(int(s * SR)) * turn; F = min(9600, len(x) // 4); L = len(x) - F; p = i % L; w = np.clip((p - L + F) / F, 0, 1); k = np.arange(len(x)); y = np.interp(p, k, x) * np.sqrt(1 - w) + np.interp(np.maximum(p - L + F, 0), k, x) * np.sqrt(w); y = band(y, lo, hi); return y / rms(y) * .1
def curve(s, *p): t = np.arange(int(s * SR)) / SR; return np.interp(t, [a for a, _ in p], [b for _, b in p])
def hit(name, s=1.2, turn=1., lo=40, hi=9000): o = V.onset(name); x = rec(name, o, o + s * turn); x = np.interp(np.arange(int(len(x) / turn)) * turn, np.arange(len(x)), x); x = band(fade(x, .001, .4), lo, hi); return x / np.abs(x).max() * .6
def grains(names, s, rate, seed, lo, hi):
    """single crackles of a short recording at chance times: nothing repeats like an engine"""
    r = np.random.default_rng(seed); y = np.zeros(int(s * SR) + SR); X = [rec(n) for n in names]
    for t in np.cumsum(r.exponential(1 / rate, int(s * rate * 1.3))):
        if t < s: x = X[int(r.integers(len(X)))]; d = r.uniform(.008, .05); o = r.uniform(0, max(.01, len(x) / SR - d)); g = fade(x[int(o * SR):int((o + d) * SR)], .004, d * .6); k = r.uniform(.5, 1.5); g = np.interp(np.arange(int(len(g) / k)) * k, np.arange(len(g)), g); put(y, g / (rms(g) + 1e-6) * .1 * db(r.uniform(-16, 3)), t)
    return band(y[:int(s * SR)], lo, hi)
def wind(s, seed, lo, hi):
    """the draught of the bellows: the furnace at two speeds that never meet, its level wandering"""
    from scipy.ndimage import gaussian_filter1d; r = np.random.default_rng(seed); w = np.repeat(gaussian_filter1d(r.standard_normal(int(s * 100) + 2), 14), 480)[:int(s * SR)]; w = w / np.abs(w).max()
    return bed('fire/furnace_roar_01', s, lo, hi, .62, r.uniform(0, 1.5)) * (1 + .35 * w) + bed('fire/furnace_roar_01', s, lo, hi, .87, r.uniform(1, 2.5)) * (.7 - .3 * w)
def fire(s, load, seed=1):
    """the fire of a forge: load 0 is glowing coal, 1 the open door"""
    l = curve(s, *load); return wind(s, seed, 30, 4500) * l ** 1.5 + wind(s, seed + 40, 25, 160) * l + grains(['fire/coal_01', 'fire/hot_steel_on_wood_01'], s, 9, seed, 900, 9000) * (.10 + .2 * l) * (l > 0)
def start(): # sees you: the roar stops, then nothing
    y = fire(3.1, [(0, .35), (.5, .6), (1.15, 1.1), (1.24, 1.15), (1.27, 0), (3.1, 0)], 2); return y
def hurt(): y = fire(1.5, [(0, .5), (.06, 1.25), (.5, .9), (1.5, .1)], 3); put(y, hit('impact/barrel_hit_03', 1.2, .6, 35, 2500) * .9, .02); put(y, hit('anvil/hammer_on_metal_03', .5, .35, 35, 1800) * .7, .03); return y
def part(): y = fire(2.0, [(0, .6), (.1, 1.2), (.9, .4), (2., .1)], 6); put(y, hit('anvil/hot_steel_02', 1.2, .5) * .5, .02); m = band(rec('scrape/metal_strokes_01', .05, 1.2), 80, 3000); put(y, fade(m / np.abs(m).max(), .05, .5) * .35, .3); return y
def low(): # almost beaten: only a thin gas flame, very even
    y = bed('steam/torch_flow_01', 2.4, 500, 6000, .8) * curve(2.4, (0, 0), (.15, .5), (2.1, .5), (2.4, 0)); put(y, hit('fire/torch_ignition_02', .35) * .25, .0); return y
def claws(): # won: claws on concrete, nearer every time
    y = np.zeros(int(3.3 * SR)); r = np.random.default_rng(4)
    for i, t in enumerate((.02, .72, 1.42, 2.1)): g = .3 + .23 * i; put(y, hit(f'foot/concrete_heavy_0{i + 1}', .5, .7, 40, 1500 + 1500 * i) * g, t); s = band(rec('scrape/on_stone_0%d' % (i % 4 + 1), .1, .55), 300, 2500 + 1500 * i); put(y, fade(s / np.abs(s).max(), .06, .2) * g * .28, t + .03)
    f = fire(3.3, [(0, .1), (2.2, .25), (2.7, .8), (3.1, .4), (3.3, .1)], 4); return y + f * .8
def rest(): # the door goes half shut, and the fire behind it breathes on
    s = 3.2; t = np.arange(int(s * SR)) / SR; y = fire(s, [(0, .75), (.35, .7), (.5, .3), (1.4, .42), (2.2, .24), (3.2, .3)], 5); m = band(rec('scrape/on_stone_03', .1, .6), 80, 900); put(y, fade(m / np.abs(m).max(), .05, .15) * .22, .02); put(y, hit('impact/barrel_hit_06', 1., .45, 30, 900) * .7, .45); return y
def lost(): # it sinks into itself; what is left is coal
    y = fire(3.4, [(0, .7), (.9, .35), (1.8, .06), (3.4, .02)], 9); put(y, hit('impact/barrel_hit_03', 1., .5, 30, 1500) * .6, .25); put(y, hit('anvil/hammer_on_metal_04', 1., .35, 35, 1600) * .3, .8); return y
def tap(t, y, g, k=0): put(y, hit('glass/clink_01', .2, .38 + .02 * k, 150, 4000) * .3 * g, t); put(y, hit(f'foot/concrete_heavy_0{k % 4 + 1}', .25, .9, 90, 5000) * .6 * g, t) # one claw, on something hard
def drag(name, s, lo, hi, a=.1): x = rec(name); a = min(a, max(0, len(x) / SR - s)); x = band(x[int(a * SR):int((a + s) * SR)], lo, hi); return fade(x / np.abs(x).max(), .1 * s, .35 * s)
def sniff(s, seed): x = rec('pneumatic/suction_vent_01'); r = np.random.default_rng(seed); o = r.uniform(.05, max(.06, len(x) / SR - s - .05)); x = band(x[int(o * SR):int((o + s) * SR)], 180, 3500); return fade(x / rms(x) * .1, .6 * s, .12 * s) # air drawn in: it grows and stops short
def beg(): # the bellows drag air in, stop, one claw taps on glass three times
    y = fire(2.3, [(0, .1), (.55, .5), (.75, .12), (2.3, .08)], 11); put(y, sniff(.7, 3) * 1.3, .02); [tap(t, y, g, k) for k, (t, g) in enumerate(((1.02, .75), (1.36, .85), (1.70, 1.)))]; return y
def mine(): # the furnace door opens: a short roar that ends in a low, satisfied rumble
    y = fire(2.4, [(0, .1), (.22, .2), (.36, 1.25), (.9, .8), (1.4, .35), (2.4, .12)], 12); put(y, drag('scrape/on_stone_03', .5, 90, 1200) * .3, .0); put(y, hit('impact/barrel_hit_06', .9, .5, 30, 1000) * .6, .2); put(y, bed('fire/furnace_roar_01', 1.3, 28, 170, .5) * curve(1.3, (0, 0), (.3, 1.), (.9, .8), (1.3, 0)) * 1.2, 1.05); return y
def foe(): # the roar stops at once, one second of nothing, then the bellows
    y = fire(2.4, [(0, .5), (.4, 1.15), (.52, 1.2), (.55, 0), (2.4, 0)], 13); put(y, sniff(.75, 5) * 1.5, 1.58); return y
def bye(): # claws dragged over concrete, further and further away, a last snap of fire
    y = np.zeros(int(2.4 * SR))
    for i, t in enumerate((.02, .58, 1.12)): put(y, drag('scrape/on_stone_0%d' % (i + 1), .42, 250, 5000 - 1500 * i) * (.34 - .1 * i), t); put(y, hit(f'foot/concrete_heavy_0{i + 1}', .35, .7, 45, 3000 - 800 * i) * (.5 - .14 * i), t)
    put(y, hit('fire/torch_ignition_02', .4, 1., 200, 5000) * .3, 1.78); return y + fire(2.4, [(0, .25), (1.6, .06), (1.8, .3), (2.4, 0)], 14) * .7
def breathe(): return fire(2.4, [(0, .05), (.45, .75), (1.0, .1), (1.25, .08), (1.72, .9), (1.8, .95), (1.84, 0), (2.4, 0)], 15) # two slow breaths of the furnace, the second one cut off
def smell(): # two sniffs, a small gas flame
    y = np.zeros(int(2.5 * SR)); put(y, sniff(.32, 7) * 1.4, .02); put(y, sniff(.42, 8) * 1.7, .5); put(y, hit('fire/torch_ignition_02', .3) * .22, 1.12); put(y, bed('steam/torch_flow_01', 1.25, 250, 2600, .8) * curve(1.25, (0, 0), (.12, .28), (.7, .2), (1.25, 0)), 1.2); return y + fire(2.5, [(0, .12), (1.1, .12), (1.25, .7), (1.7, .4), (2.5, 0)], 16)
def purr(): # a low purr of fire: the bellows flutter
    s = 2.6; t = np.arange(int(s * SR)) / SR; y = bed('fire/furnace_roar_01', s, 35, 700, .6) * (.55 + .45 * np.sin(2 * np.pi * (19 * t + .5 * np.sin(2 * np.pi * .8 * t)))) * curve(s, (0, 0), (.35, 1.1), (1.2, .7), (1.7, 1.), (s, 0)); e = curve(s, (0, 0), (.35, 1.), (1.7, .9), (s - .05, 0), (s, 0)); return (y * .9 + bed('fire/furnace_roar_01', s, 250, 2200, .9) * (.5 + .5 * np.sin(2 * np.pi * 19 * t)) * .45 * e + grains(['fire/coal_01'], s, 9, 21, 500, 6000) * .3 * e)
def wait(): # claws, tapping. Waiting
    y = fire(2.5, [(0, .1), (2.5, .1)], 17)
    for b in (0., 1.2):
        for k in range(4): put(y, hit(f'foot/concrete_heavy_0{k + 1}', .3, .8 + .04 * k, 60, 4500) * (.4 + .1 * k), .04 + b + .16 * k); put(y, hit('anvil/hammer_on_metal_04', .3, .7 + .03 * k, 200, 4500) * .22, .04 + b + .16 * k)
    return y
def cough(): # the fire coughs
    y = fire(1.9, [(0, .1), (.05, 1.2), (.17, .15), (.33, .1), (.37, 1.05), (.5, .12), (.72, .1), (.76, 1.3), (1.0, .35), (1.9, .05)], 18); [(put(y, hit(f'steam/burst_0{k + 1}', .28, .45, 60, 1500) * g * .7, t), put(y, hit('impact/barrel_hit_06', .5, .5, 35, 1400) * g * .6, t)) for k, (t, g) in enumerate(((.03, .55), (.35, .5), (.74, .75)))]; return y
def slow(): # one claw across a plate, very slow
    s = 2.8; y = fire(s, [(0, .1), (s, .1)], 19); x = drag('scrape/metal_strokes_01', 1.9, 500, 8000, .05); i = np.arange(int(2.3 * SR)) * len(x) / (2.3 * SR); put(y, np.interp(i, np.arange(len(x)), x) * curve(2.3, (0, .4), (1.6, 1.), (2.3, .3)) * .42, .1); put(y, hit('foot/concrete_heavy_03', .2, 1.3, 400, 5000) * .25, .08); return y
def slam(): # the furnace door slams. Once
    y = fire(2.0, [(0, .5), (.32, .95), (.36, .3), (.6, .16), (2., .05)], 20); put(y, hit('impact/barrel_hit_03', 1.3, .5, 32, 2600) * .95, .33); put(y, hit('anvil/hammer_on_metal_03', .7, .4, 40, 2200) * .55, .335); return y
ALL = dict(start_1=(start, -19), hurt_1=(hurt, -16.5), part_1=(part, -17.5), low_1=(low, -25), won_1=(claws, -18), won_2=(rest, -21), won_3=(start, -19), lost_1=(lost, -21),
    pick_beg=(beg, -20), pick_mine=(mine, -18.5), pick_foe=(foe, -19), pick_bye=(bye, -19), pick_pass=(breathe, -20.5), # the choice page
    dojo_in_1=(smell, -21), dojo_head_1=(purr, -20), dojo_mend_1=(wait, -19.5), dojo_hat_1=(cough, -18), dojo_bored_1=(slow, -21), dojo_done_1=(slam, -17.5)) # the practice room
if __name__ == '__main__':
    os.makedirs(sys.argv[1], exist_ok=True)
    for id, (f, l) in ALL.items():
        if sys.argv[2:] and id not in sys.argv[2:]: continue
        y = V.polish(fade(f(), .004, .15), l, dict(low=30, ratio=2, eq=[])); y = B.limit(y, db(-2.4)); y *= db(min(0, -1.9 - V.tp(y))); sf.write(f'{sys.argv[1]}/{id}.wav', y.astype('f4'), SR, subtype='PCM_16'); print(id, round(len(y) / SR, 2), round(V.loud(y), 1))
