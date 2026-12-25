"""Everything Volt says without words: breaths, coughs, hums, the whistle. Recorded air and motors, played by his valves; the notes come from lines.json.
make(id, take) -> 48 kHz sound before his chest: (tone, recordings, settings)"""
import numpy as np
from scipy.ndimage import gaussian_filter1d
import body as B, volt as V, build as X
from body import SR, rec, put, fade, band, db, rms
NOTE = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
def hz(n): return 440 * 2 ** ((NOTE[n[0]] + ('#' in n) - ('b' in n[1:]) + 12 * (int(n[-1]) + 1) - 69) / 12)
def grid(L): return np.arange(0, L + .02, .005)
def pts(T, *p): return np.interp(T, [q[0] for q in p], [q[1] for q in p])
def wander(n, hzv, d, r): q = gaussian_filter1d(r.standard_normal(int(n / SR * 200) + 9), 200 / hzv / 4); q /= q.std() + 1e-9; return db(d * np.interp(np.arange(n) / SR * 200, np.arange(len(q)), q))
def lay(z, name, t, g, a=0., b=None, lo=60, hi=None, i=.003, o=.05, rate=1.):
    """a recording at time t; g is the level of its loudest 20 ms"""
    s = rec(name, a, b)
    if rate != 1: s = np.interp(np.arange(0, len(s) - 1, rate), np.arange(len(s)), s)
    s = band(fade(s, i, o), lo, hi); put(z, s, t, g / (np.max(B.env(s, .003, .02)) + 1e-9))
def air(name, a, L, r=None):
    """a steady stretch of recorded air of any length"""
    x = rec(name, a); q = int(.1 * SR); n = int(L * SR); o = np.zeros(n + len(x)); i = 0
    while i < n: put(o, fade(x, .1, .1), i / SR); i += len(x) - q
    return o[:n] / rms(o[:n])
def throat(x, F, open_=.25, real=.5):
    """air through the open mouth. F: [(time, [(hz, dB), ...])], moving from one shape to the next"""
    S = V.frames(x, 1536, 240); m = np.fft.rfftfreq(1536, 1 / SR)[None]; T = np.arange(len(S)) * 240 / SR; A = np.full(S.shape, open_ * .4); tt = [f[0] for f in F]
    for k in range(len(F[0][1])): f = np.interp(T, tt, [q[1][k][0] for q in F])[:, None] / 1.1; g = db(np.interp(T, tt, [q[1][k][1] for q in F]))[:, None]; A = A + g / np.sqrt(1 + ((m - f) / (70 + .13 * f)) ** 2)
    y = V.back(S / np.exp(B.flat(S)) * A, len(x), 1536, 240); return y / rms(y) + real * x / rms(x)
AH, OO, EE = [(700, 0), (1150, -3), (2600, -8), (3600, -10)], [(310, 0), (760, -8), (2300, -20), (3400, -24)], [(420, -4), (1900, -4), (2900, -4), (4200, -6)]

# ---------- the tune
def tune(doc, bars, bpm, up=0., first=None):
    """[(start, length, hz)] of the wanted bars, rests left out"""
    t, out = 0., []; b = 60 / bpm
    for i in bars:
        for n, d in doc['tunes'][0]['bars'][i]:
            if n != 'r': out.append((t * b, d * b, hz(n) * 2 ** (up / 12)))
            t += d
    return out[:first] if first else out
def hum(notes, L, v, seed=1, ticks=0., squeeze=0.):
    """the valve stays shut and the motor sings behind it: it steps to every note, leans on the first of a bar, and falls back to idling in the rests"""
    T = grid(L); r = np.random.default_rng(seed); idle = 12 * np.log2(52 / 110); st, am, last, end = np.full(len(T), idle), np.zeros(len(T)), None, -1.
    for k, (t, d, f) in enumerate(notes):
        i = (T >= t - .012) & (T < t + d); u = np.maximum(T[i] - t, 0); p = 12 * np.log2(f / 110); new = last is None or t - end > .02; q = u / d
        st[i] = p + ((-1.2 if new else np.clip(last - p, -2.5, 2.5)) * np.exp(-u / .010)) + .05 * np.sin(2 * np.pi * 4.6 * u) * np.clip((u - .22) / .2, 0, 1) - .25 * np.clip((q - .85) / .15, 0, 1) * (d > .3); a = np.clip((T[i] - t + .012) / .03, 0, 1) * np.clip((d * .90 - u) / .05, 0, 1) * (.55 + .45 * np.exp(-u / .22)); am[i] = np.maximum(am[i], a * (1.15 if k % 5 == 2 else 1. if k % 5 == 0 else .82)); last, end = p, t + d
    on = am > .02; st = np.where(on, st, idle); f0 = 110 * 2 ** (gaussian_filter1d(st, .8) / 12); y = V.sing(T, f0, np.maximum(am, .02), [(q, 'm' if j % 2 == 0 else 'u') for j, q in enumerate(np.linspace(0, L, max(2, int(L / .5) + 1)))], v, .02, seed, {'breathy': .15, 'siren': .1, 'tone': .15, 'gear': 1.5, 'level': .8, 'valves': 0, 'open': 0}); y = band(band(y, None, 700, 2), None, 1600, 2); fo = np.zeros(len(y)); g = np.interp(np.arange(len(y)) / SR, T, f0); A = np.interp(np.arange(len(y)) / SR, T, gaussian_filter1d(am, 1.5)); lv = rms(y)
    ph = 2 * np.pi * np.cumsum(g) / SR; h = air('pneumatic/air_brake_02', 1., len(y) / SR + .05)[:len(y)]; pipe = blown(h, ph, [1., .62, .30, .20, .10, .06, .03], 14, .5) * A; low = band(V.turn('hydraulic/pump_start_02', 49.6, g), 50, 1200); run = band(V.turn('airtool/drill_run_01', 125.75, g), 70, 1500)
    y = pipe / rms(pipe) * .8 + low / rms(low) * (.22 + .6 * A) + run / rms(run) * (.08 + .34 * A) + y / rms(y) * .22 + band(h, 300, 2800) / rms(band(h, 300, 2800)) * (.05 + .20 * A * (1 + .8 * np.clip(-np.gradient(A) * SR * .03, 0, 1))); y -= band(y, 600, 1100, 1) * .32; y = y / rms(y) * lv
    if ticks:
        for j in range(int(L / ticks)): lay(fo, ['mechanism/lock_09', 'mechanism/shutter_02', 'ratchet/wrench_click_02'][j % 3], (j + .5) * ticks + r.uniform(-.006, .006), .016 * r.uniform(.6, 1) * (j % 8 != 5), 0, .04, 700, 4500)
    return y, fo
def motor(L, base, level):
    """the same air motor idles behind everything he does"""
    T = grid(L); n = int(L * SR); m = band(B.follow(rec('airtool/drill_run_01', .1), 63., T, base * (1 + .01 * np.sin(T * 5.1) + .006 * np.sin(T * 13.7)), n), 90, 900); u = np.arange(n) / SR; return m / rms(m) * level * np.clip(u / .1, 0, 1) * np.clip((L - u) / .15, 0, 1)
def whistle(notes, L, seed=1, flat=(), crack=None, loud=1.):
    """a jet of recorded air against the edge of a small metal valve: the edge picks its note out of the hiss, the rest stays breath"""
    r = np.random.default_rng(seed); n = int(L * SR); u = np.arange(n) / SR; T = grid(L); st, am, chiff = np.full(len(T), np.nan), np.zeros(len(T)), np.zeros(len(T)); last = end = None
    for k, (t, d, f) in enumerate(notes):
        i = (T >= t) & (T < t + d); q = T[i] - t; p = 12 * np.log2(f / 440); tied = last is not None and t - end < .02; new = k % 5 == 0 or not tied; w = p + (-1.0 * np.exp(-q / .03) if new else (last - p) * np.exp(-q / .016)); long_ = np.clip((q - .16) / .2, 0, 1); w += .05 * np.sin(2 * np.pi * 5.1 * q + k) * long_ - .08 * long_ * (d > .3) - .14 * np.clip((q - d + .08) / .08, 0, 1) * (d > .5) - (.2 if k in flat else 0); st[i] = w
        a = np.clip((q - (.006 if new else 0)) / .045, 0, 1) ** 1.3 * np.clip((d * .95 - q) / .07, 0, 1) * min(1., (1050 / f) ** .8) * (1 + .15 * np.sin(np.pi * q / d)) * db(r.uniform(-1.6, .6)); a *= 1 if new else np.maximum(1 - .45 * np.exp(-q / .02), 0)
        if k == crack: a *= 1 - np.clip(1.08 * np.exp(-((q - d * .5) / .055) ** 4), 0, 1); st[i] -= .4 * np.exp(-((q - d * .5 - .06) / .03) ** 2)
        am[i] = a; chiff[i] += (.5 if new else .25) * np.exp(-q / .03) * np.clip(q / .004, 0, 1); last, end = p, t + d
        if k == crack: chiff[i] += 1.7 * np.exp(-((q - d * .5) / .05) ** 2)
    ok = ~np.isnan(st); st = np.interp(T, T[ok], st[ok]); f = 440 * 2 ** (np.interp(u, T, st) / 12); A = np.interp(u, T, am); ph = 2 * np.pi * np.cumsum(f) / SR; h = air('pneumatic/air_brake_01', .6, L + .1)[:n]; y = np.zeros(n)
    for m, g, bw in (1, 1., 16), (2, .05, 40), (3, .008, 60):
        z = band((h * np.exp(-1j * m * ph)).real, None, bw) + 1j * band((h * np.exp(-1j * m * ph)).imag, None, bw); e = np.abs(z) + 1e-9; z = (e / np.median(e)) ** .22 * np.exp(.35j * np.unwrap(np.angle(z))); y += g * (z * np.exp(1j * m * ph)).real * A ** (1 if m == 1 else 1.7)
    C = np.interp(u, T, chiff); near = band(h, 900, 5200); edge = band(h, 2500, 9500); y = band(y, None, 1900, 1) * .62 + near / rms(near) * (.055 * A + .10 * C) + edge / rms(edge) * (.012 * A + .02 * C); tube = B.plates_ir([(1480, .5, .035), (2950, .8, .03), (4700, .5, .02)]); from_ = np.convolve(y, tube[:2400])[:n]; y = y + .22 * from_ * rms(y) / (rms(from_) + 1e-9); return (y - band(y, 1900, 3600, 1) * .35) * loud

def blown(h, ph, gains, bw=12, calm=.4):
    """recorded air h, of which only what lies on the note and its overtones is let through: a pipe that a motor blows, no oscillator"""
    y = np.zeros(len(h))
    for m, g in enumerate(gains, 1):
        q = h * np.exp(-1j * m * ph); q = band(q.real, None, bw * m ** .5) + 1j * band(q.imag, None, bw * m ** .5); e = np.abs(q) + 1e-9; y += g * ((e / np.median(e)) ** calm * np.exp(1j * (m * ph + .6 * np.unwrap(np.angle(q))))).real
    return y

# ---------- breath
def cut_breath(seed, what):
    v = X.CFG['voices']['valves']; v['breath']['gulps'] = [[0, .78], [.875, 1.0]] if seed % 2 else [[0, .56], [.6, .87], [.91, 1.0]]; y, _, ph, t = X.breath('valves', 2.3, .9, 1.25, seed); a, b = ph[0]; y = y[int(a * SR):int((b + .1) * SR)]; return fade(y / np.max(np.abs(y)) * .5, .02, .06)
def make(id, take, doc, v):
    r = np.random.default_rng(100 * take + len(id)); Z = lambda L: np.zeros(int(L * SR)); e = {}
    if id == 'inhale_fx': return Z(.01), cut_breath(take, 'in'), dict(lufs=-17, chest=.6)
    if id == 'exhale_fx':
        L = 1.4; z = Z(L); s = rec(*[('pneumatic/air_brake_02', .9, 2.25), ('pneumatic/air_brake_01', .32, 1.65)][take - 1])[:int(1.3 * SR)]; u = np.arange(len(s)) / SR; s = throat(s, [(0, AH), (.5, AH), (1.3, EE)], .5, .6) * np.clip(u / .20, 0, 1) ** 1.2 * np.exp(-[.75, .95][take - 1] * u) * np.clip((1.24 - u) / .3, 0, 1) * wander(len(s), 7, 1., r)
        put(z, band(s, None, 6500, 1), 0, .09); lay(z, 'pneumatic/exhaust_vent_09', 0, .035, 0, .3, 60, 2200, .06); lay(z, 'pneumatic/exhaust_vent_03', 1.24, .03, 0, .14, 300, 3000, .02, .08, .8); return Z(L), z, dict(lufs=-18, chest=.6, plant=1, ring=.15)
    if id == 'splutter_fx':                                 # it goes down the wrong pipe: a swallow that stops short, two coughs from the bellows, then a vent that cannot stop flapping
        L = 1.18; T = grid(L); am = np.zeros(len(T)); f = np.full(len(T), 90.); z = Z(L)
        for k, (t, d, a, f0) in enumerate([(.0, .10, .6, 176), (.17, .24, 1., 142), (.50, .22, .85, 124)]):
            q = T - t; i = (q >= 0) & (q < d + .04); am[i] = a * np.clip(q[i] / .012, 0, 1) * np.exp(-(np.maximum(q[i] - d * .45, 0)) / (d * .28)); f[i] = f0 * (1.12 - .42 * q[i] / d) * (1.08 if take == 2 else 1); s = throat(air('pneumatic/air_brake_02', .9 + .3 * k, d + .12), [(0, OO if not k else AH), (d * .5, AH), (d + .12, OO)], .3, .2); u = np.arange(len(s)) / SR; put(z, band(s, 200, 5200, 1) * np.clip(u / .006, 0, 1) * np.exp(-u / (d * .55)) * np.clip((d + .12 - u) / .05, 0, 1), t, .075 * a); lay(z, 'mechanism/shutter_02', t, .03, 0, .05, 200, 2600)
        s = air('pneumatic/air_brake_01', .7, .40); u = np.arange(len(s)) / SR; p = np.cumsum(np.interp(u, [0, .4], [25, 13])) / SR; flap = np.clip(np.sin(2 * np.pi * p), 0, 1) ** 1.5; put(z, band(throat(s, [(0, EE), (.4, OO)], .3, .3), 180, 3600, 1) * flap * np.clip((.4 - u) / .25, 0, 1), .78, .10)
        for j in np.flatnonzero(np.diff(np.floor(p)) > 0): lay(z, 'mechanism/shutter_03', .78 + j / SR, .030 * (1 - .6 * j / len(u)), 0, .05, 150, 2200)
        w = whistle([(0, .16, 760. if take == 1 else 660.)], .2, take + 5); put(z, fade(w * np.linspace(1, .1, len(w)), .04, .1), .98, .008 / rms(w)); y = V.sing(T, f, am, [(0, 'u'), (.12, 'u'), (.17, 'a'), (.38, 'o'), (.5, 'a'), (.7, 'o'), (L, 'u')], v, .4, take, {'uneven': .45, 'breathy': .7}); return y[:len(z)] * .75, z[:len(y)], dict(lufs=-18, plant=2, ring=.2)
    if id == 'wait_6':                                      # bored: a big door mouth lets out one long "haaah", the motor under it only grumbles, one valve closes when it feels like it
        L = 1.5; z = Z(L); u = np.arange(len(z)) / SR; s = throat(air('pneumatic/air_brake_02', 1., L), [(0, OO), (.22, AH), (.75, AH), (1.35, OO), (1.5, OO)], .15, .12); s = band(s, 90, 4200, 1) * np.clip(u / .16, 0, 1) ** 1.3 * np.exp(-1.2 * np.maximum(u - .25, 0)) * np.clip((1.30 - u) / .5, 0, 1) * wander(len(u), 4, .8, r); put(z, s, 0, .10); lay(z, 'mechanism/toolcase_01', 1.36, .035, 0, .14, 80, 1800, .004, .06, .8)
        T = grid(L); y = V.sing(T, pts(T, (0, 84), (.2, 92), (.55, 84), (.75, 87), (1.2, 62), (1.5, 56)), pts(T, (0, 0), (.2, .6), (.5, .7), (1.0, .3), (1.25, 0), (1.6, 0)), [(0, 'u'), (.22, 'a'), (.8, 'a'), (1.2, 'o'), (1.5, 'u')], v, .7, 3, {'breathy': 1.2, 'air_from': 400, 'air_span': 1500}); return y * .5, z, dict(lufs=-21, plant=0, ring=.25)
    if id == 'col_relief':
        L = 1.6; z = Z(L); s = rec('pneumatic/air_brake_04', .05, 1.55); u = np.arange(len(s)) / SR; s = throat(s, [(0, AH), (.7, AH), (1.5, OO)], .35, .5) * np.clip(u / .16, 0, 1) * np.exp(-1.7 * u) * wander(len(s), 5, 1.2, r); put(z, s, 0, .13); q = band(air('pneumatic/air_brake_02', 1., 1.5), 130, 620); u = np.arange(len(q)) / SR; put(z, q / rms(q) * np.clip(u / .12, 0, 1) * np.clip((1.45 - u) / 1.1, 0, 1) ** 1.3, .05, .05)
        for t, n, g in (.03, 'pneumatic/exhaust_vent_02', .045), (.17, 'pneumatic/exhaust_vent_06', .04), (.29, 'pneumatic/exhaust_vent_04', .035), (.52, 'pneumatic/exhaust_vent_07', .025): lay(z, n, t, g, 0, .28, 200, 4200, .02, .12, .8)
        lay(z, 'mechanism/toolcase_02', .62, .05, .02, .3, 80, 2500, .005, .15); T = grid(L); y = V.sing(T, pts(T, (0, 128), (.15, 122), (.9, 78), (1.6, 66)), pts(T, (0, 0), (.1, .7), (.5, .65), (1.1, .25), (1.45, 0), (1.7, 0)), [(0, 'a'), (.6, 'a'), (1.3, 'u'), (1.7, 'u')], v, .6, take, {'breathy': 1.2, 'air_from': 500, 'air_span': 1800}); return y * .42, z, dict(lufs=-19.5, plant=0, ring=.25)
    if id == 'strain_fx':                                   # he must not blink: a thin bearing whine that climbs and climbs, under it a motor that is held back, a drop of air now and then. Just before the end of the climb he almost gives in. 4.8 s, closed
        L = 4.8; n = int(L * SR); N = n + int(.4 * SR); T = grid(N / SR); t = np.arange(N) / SR; up = pts(T, (0, 0), (2.9, .72), (3.05, .50), (3.25, .74), (4.1, .95), (4.8, 0), (5.3, .12)); up = gaussian_filter1d(up, 6)
        def per(ks, seed): q = np.random.default_rng(seed); y = sum(np.sin(2 * np.pi * k * T / L + q.uniform(0, 6.28)) * q.uniform(.6, 1) / k ** .35 for k in ks); return y / np.abs(y).max()
        def turns(f): f = np.interp(t, T, f); c = f[:n].sum() / SR; return f * round(c) / c
        f = 50 - 9 * up + .6 * per((13, 19, 29), 5); p = band(V.turn('hydraulic/pump_start_02', 49.6, turns(f)), 45, 420); y = p / rms(p) * .024 * np.interp(t, T, .7 + .5 * up); h = air('pneumatic/air_brake_01', .6, N / SR + .05)[:N]
        fw = turns(510 * 2 ** (.42 * up + .022 * per((27, 31, 38), 8) * (.2 + up))); w = blown(h, 2 * np.pi * np.cumsum(fw) / SR, [1., .12], 7, .8); y += band(w, None, 1500, 1) / rms(w) * .030 * np.interp(t, T, (.21 + .60 * up) * (1 + .16 * per((29, 34, 41), 9)))
        for a, g in (1.3, .5), (2.93, 1.), (3.9, .7), (4.52, 1.): q = band(h[:int(.3 * SR)], 400, 2400); u = np.arange(len(q)) / SR; put(y, q / rms(q) * np.clip(u / .03, 0, 1) * np.exp(-u / .06), a, .020 * g)
        q = N - n; k = np.linspace(0, 1, q); o = y[:n].copy(); o[:q] = y[:q] * k + y[n:n + q] * (1 - k); return Z(L), o, dict(lufs=-27, loop=True, chest=.5)
    if id == 'fin_yell':                                    # the motor at the end of its throttle: a big breath of a start, then it climbs and never arrives
        L = .545; T = grid(L); y = V.sing(T, pts(T, (0, 92), (.06, 120), (.2, 158), (.6, 200)), pts(T, (0, .2), (.05, .9), (.6, 1)), [(0, 'o'), (.07, 'a'), (.6, 'a')], v, .3, 5, {'uneven': .35, 'siren': .5, 'breathy': .5}); z = Z(L); lay(z, 'pneumatic/exhaust_vent_09', 0, .10, 0, .25, 100, 4000); q = throat(air('pneumatic/air_brake_01', .6, .1), [(0, AH), (.1, AH)], .2, .2); u = np.arange(len(q)) / SR; put(z, q * np.clip(u / .01, 0, 1) * np.clip((.1 - u) / .06, 0, 1), 0, .07); return y[:len(z)], z, dict(lufs=-15.5, plant=4, ring=.01)
    if id == 'fin_punch':                                   # pressure against a closed valve, then it all goes into the arm
        f = [150, 134, 166][take - 1]; L = [.33, .37, .3][take - 1]; T = grid(L); y = V.sing(T, pts(T, (0, f * .8), (.07, f * 1.15), (L, f * .7)), pts(T, (0, .3), (.06, .45), (.085, 1), (.16, .8), (L, 0)), [(0, 'm'), (.06, 'm'), (.1, 'a'), (L, 'o')], v, .3, take, {'uneven': .2, 'siren': .5}); z = Z(L); lay(z, 'pneumatic/exhaust_vent_09', .07, .10, 0, .2); return y[:len(z)], z, dict(lufs=-17, plant=2)
    if id == 'wins_fx':                                     # a stadium, made by one robot: seven vents flutter in waves, small valves clap as fast as they can, a referee's whistle, his own flaps close
        L = 1.9; n = int(L * SR); u = np.arange(n) / SR; T = grid(L); y = np.zeros(n + 960); z = np.zeros(n); wave = lambda k: pts(T, (0, 0), (.10 + .03 * k, .15), (.38 + .02 * k, .9), (.62, .55), (.92 + .02 * k, 1.), (1.18, .6), (1.36, .8), (1.78, 0), (2, 0))
        for k, (fo_, fl) in enumerate([(520, 13), (700, 17), (860, 15), (1050, 21), (1250, 19), (640, 24), (1500, 16)]):
            q = air(['pneumatic/air_brake_02', 'pneumatic/air_brake_01'][k % 2], .7 + .17 * k, L)[:n]; F = [(0, [(fo_ * .7, -4), (fo_ * 1.9, -8)]), (.45, [(fo_, 0), (fo_ * 1.8, -4)]), (1.3, [(fo_, 0), (fo_ * 1.8, -4)]), (1.9, [(fo_ * .6, -4), (fo_ * 1.6, -10)])]; q = throat(q, F, .05, .04)[:n]; p = np.cumsum(fl * (1 + .18 * np.interp(u, T, gaussian_filter1d(r.standard_normal(len(T)), 14) * 7))) / SR + r.uniform(); w = np.interp(u, T, wave(k)); z += band(q, 250, 4200, 1) * (1 - .6 * np.clip(np.sin(2 * np.pi * p), 0, 1)) * w * .0120
        for k, (f, t0, g) in enumerate([(147, 0, .9), (196, .06, .8), (233, .12, .7), (294, .2, .5)]): q = V.sing(T, f * pts(T, (0, .94), (t0 + .35, 1.), (1.2, 1.02), (1.9, .92)), wave(k) * .9, [(0, 'u'), (.2, 'o'), (.4, 'a'), (1.3, 'a'), (1.8, 'o')], v, .6, 20 + k, {'breathy': 1.1, 'air_from': 600, 'air_span': 2000, 'siren': .3}); m = min(len(q), len(y)); y[:m] += q[:m] / rms(q) * g * .013
        t = .16
        while t < 1.66: lay(z, ['mechanism/shutter_02', 'mechanism/lock_09', 'mechanism/shutter_03', 'ratchet/wrench_click_02'][int(r.integers(4))], t, .026 * r.uniform(.25, 1) * float(np.interp(t, T, wave(0))), 0, .04, 350, 3800, .001, .03, r.uniform(.8, 1.3)); t += r.exponential(.026) + .004
        w = whistle([(0, .13, 1480.), (.16, .30, 1700.)], .5, 3); put(z, band(w, None, 4000), .80, .012 / rms(w))
        for t, g in (1.70, .05), (1.78, .04), (1.84, .07): lay(z, ['mechanism/shutter_03', 'mechanism/shutter_02', 'mechanism/lock_08'][int(t * 100) % 3], t, g, 0, .06, 150, 3000, .002, .04)
        return y[:n], z, dict(lufs=-19, plant=0, ring=.2)
    if id == 'night_fx':                                    # a yawn: a heavy door opens slower and slower, stands still and trembles, and everything rattles down again
        L = 2.9; T = grid(L); y = V.sing(T, pts(T, (0, 58), (.7, 61), (1.0, 60), (1.15, 76), (1.35, 70), (2.0, 48), (2.6, 37), (2.9, 35)), pts(T, (0, 0), (.3, .10), (.95, .22), (1.05, .30), (1.2, .95), (1.5, .75), (2.1, .42), (2.7, .08), (2.85, 0), (3, 0)), [(0, 'u'), (.5, 'o'), (1.2, 'a'), (1.75, 'a'), (2.2, 'o'), (2.6, 'u'), (2.9, 'm')], v, .6, take, {'breathy': 1.2, 'air_from': 600, 'air_span': 2000, 'uneven': .25}); z = Z(L); lay(z, 'stress/closet_door_01', .1, .045, 1.6, 2.7, 200, 3600, .25, .3, .62); lay(z, 'hydraulic/loader_relief_02', 1.72, .05, 0, .9, 90, 2200, .05, .4, .8); s = throat(air('pneumatic/air_brake_02', 1.2, 2.5), [(0, OO), (1.1, AH), (1.7, AH), (2.5, OO)], .15, .12); u = np.arange(len(s)) / SR; put(z, s * np.interp(u, [0, 1.1, 1.4, 1.65, 1.8, 2.5], [0, .7, .3, .4, 1, 0]), .05, .10)
        t, d = 1.78, .055
        while t < 2.6: lay(z, ['mechanism/shutter_03', 'mechanism/lock_09'][int(t * 90) % 2], t, .035 * (1 - .6 * (t - 1.78) / .9), 0, .06, 120, 2400); t += d; d *= 1.17
        lay(z, 'mechanism/shutter_04', 2.72, .028, 0, .1, 150, 2600, .004); return y * .4, z, dict(lufs=-20, plant=0, ring=.2)
    if id == 'fin_dark3':                                   # one single screw: it rolls on its head in a circle, wobbles slower and slower, one last tick
        L = 1.2; z = Z(L); one = 'debris/ringing_clicks_05'; t, d, k = 0., .095, 0; T_ = []
        while t < .98: T_.append(t); lay(z, one, max(0, t + r.uniform(-.012, .012)), .022 * r.uniform(.6, 1.3) * (1 - .45 * t) * (1 if k % 2 else .55), 0, .05, 900, 6500, .001, .035, 1.30 if k % 2 else 1.22); t += d; d *= 1.14; k += 1
        s = band(rec('scrape/on_stone_06', .1, 1.0), 700, 3600)[:int(.95 * SR)]; u = np.arange(len(s)) / SR; w = np.interp(u, T_, [(.25, 1.)[j % 2] for j in range(len(T_))]); put(z, s / rms(s) * w * np.clip(u / .03, 0, 1) * np.clip((.95 - u) / .5, 0, 1), 0, .0110); lay(z, one, 1.06, .06, 0, .13, 700, 7000, .001, .09, 1.18); return Z(L), z, dict(lufs=-23, chest=.4)
    if id == 'dance_hum': y, fo = hum(tune(doc, [0, 1, 2], 120, -36), 6.0, v, 3, .5, 1.); return y, fo, dict(lufs=-20.5, chest=.6)
    if id == 'whistle': n = tune(doc, [0, 1], 120, -5); return motor(4., 52, .004), whistle(n, 4., 2, flat=(7,)), dict(lufs=-22, chest=.25)
    if id == 'whistle_2': n = tune(doc, [2, 3], 120, -5); return motor(4., 52, .004), whistle(n, 4., 4, crack=2), dict(lufs=-22, chest=.25)
    if id == 'whistle_near': n = tune(doc, [0], 130, -3, 5); return motor(1.6, 66, .005), whistle([(t * .92, d * .92, f) for t, d, f in n], 1.6, 6), dict(lufs=-20.5, chest=.25)
    if id == 'pow_wake_3':                                  # switched on again: the motor turns over, stalls, catches, and climbs until it is his voice; relays, one long breath of pressure into empty pipes
        L = 1.9; T = grid(L); y = V.sing(T, pts(T, (0, 30), (.34, 56), (.52, 34), (.62, 38), (1.15, 74), (1.55, 104), (1.75, 96), (1.9, 84)), pts(T, (0, 0), (.08, .6), (.34, .7), (.50, .08), (.62, .15), (.9, .75), (1.45, 1), (1.7, .5), (1.88, 0), (2, 0)), [(0, 'm'), (.2, 'u'), (.36, 'o'), (.52, 'm'), (.8, 'u'), (1.1, 'r'), (1.35, 'o'), (1.5, 'a'), (1.72, 'm'), (1.9, 'm')], v, .12, 7, {'uneven': .4, 'siren': .25, 'breathy': .3}); z = Z(L)
        s = band(air('pneumatic/air_brake_02', .8, 1.5), 120, 2400); u = np.arange(len(s)) / SR; put(z, s / rms(s) * np.clip(u / .6, 0, 1) ** 1.5 * np.clip((1.45 - u) / .4, 0, 1), .3, .035)
        for t, g in (.0, .05), (.50, .035), (.60, .05), (1.62, .04): lay(z, 'mechanism/shutter_04' if t else 'mechanism/toolcase_01', t, g, 0, .12, 80, 2600, .003)
        m = min(len(y), len(z)); return y[:m] * .45, z[:m], dict(lufs=-19.5, plant=0, ring=.2)
    if id == 'rage_fx':                                     # every motor pushes and none gets on: the pitch goes down while the power goes up, pressure escapes in jerks, the plates hum
        L = .9; T = grid(L); r2 = gaussian_filter1d(r.standard_normal(len(T)), 1.5) * 1.9; f = pts(T, (0, 60), (.08, 92 if take == 1 else 84), (.55, 66), (.9, 54)) * (1 + .03 * r2); am = pts(T, (0, 0), (.05, .7), (.45, 1), (.78, .95), (.9, 0)) * (.72 + .28 * np.sign(np.sin(2 * np.pi * np.cumsum(pts(T, (0, 23), (.9, 15))) * .005))); am = gaussian_filter1d(am, .9)
        y = V.sing(T, f, am, [(0, 'm'), (.1, 'o'), (.4, 'r'), (.75, 'a'), (.9, 'o')], v, .15, take, {'uneven': .5, 'siren': .35, 'breathy': .35}); n = len(y); u = np.arange(n) / SR; g = np.interp(u, T, f); A = np.interp(u, T, am); m = band(V.turn('hydraulic/pump_start_02', 49.6, g * .5), 40, 1200); d = band(V.turn('airtool/drill_run_01', 125.75, g), 90, 1600); y = y / rms(y) * .6 + (m / rms(m) * 1. + d / rms(d) * .5) * A; z = Z(L)
        for k, t in enumerate((.17, .33, .47, .60, .71)): q = band(air('pneumatic/air_brake_02', 1. + .1 * k, .13), 250, 3200); w = np.arange(len(q)) / SR; put(z, q * np.clip(w / .008, 0, 1) * np.exp(-w / .035), t, .05 + .012 * k); lay(z, 'mechanism/shutter_02', t, .03, 0, .05, 150, 2200)
        return (y / rms(y) * .12)[:len(z)], z[:n], dict(lufs=-15, plant=5, ring=.05)
    raise KeyError(id)
