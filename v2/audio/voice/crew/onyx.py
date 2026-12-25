"""Onyx does not speak. It burns: six sounds made of fire, forged plate and claws on concrete. onyx.py <folder> writes <line>.wav"""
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
ALL = dict(start_1=(start, -19), hurt_1=(hurt, -16.5), part_1=(part, -17.5), low_1=(low, -25), won_1=(claws, -18), won_2=(rest, -21), won_3=(start, -19), lost_1=(lost, -21))
if __name__ == '__main__':
    os.makedirs(sys.argv[1], exist_ok=True)
    for id, (f, l) in ALL.items():
        y = V.polish(fade(f(), .004, .15), l, dict(low=30, ratio=2, eq=[])); y = B.limit(y, db(-2.4)); y *= db(min(0, -1.9 - V.tp(y))); sf.write(f'{sys.argv[1]}/{id}.wav', y.astype('f4'), SR, subtype='PCM_16'); print(id, round(len(y) / SR, 2), round(V.loud(y), 1))
