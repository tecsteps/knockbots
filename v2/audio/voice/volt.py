"""Volt's own voice, the finished version of "All machine". The actor's take gives words, rhythm and melody; nothing of his throat is heard:
  air motor   a slotted disc cuts a recorded air stream at the pitch of the voice; it runs up before a phrase and coasts out after it
  valves      every closed consonant is a recorded valve at that very moment, every hiss is recorded air, shaped at 2 ms
  body        long throat, box and plates of the chest, idle air while he speaks
The pauses are set to the hundredth from the script, never taken from the take."""
import numpy as np, re
from scipy.ndimage import gaussian_filter1d, maximum_filter1d, minimum_filter1d, median_filter
from scipy.signal import resample_poly, fftconvolve
import body as B
from body import SR, rec, put, fade, band, db, rms
H = SR // 500                                               # 2 ms, the time step of everything below

def level(x, att=.002, rel=.012): return 20 * np.log10(B.env(x, att, rel) + 1e-9)
def pitch(x, lo=55, hi=420):
    import parselmouth as pm
    P = pm.Sound(np.pad(x, 2400), SR).to_pitch_ac(.005, lo, hi, very_accurate=False); return P.xs() - .05, P.selected_array['frequency'].copy()

# ---------- 1. what belongs to the words
def cut(x, words):
    """pieces of sound that belong to words: [start, end]. The takes are silent between the words; what sounds there without a word is a human breath"""
    e = level(x, .003, .02)[::H]; top = np.percentile(e, 97); on = maximum_filter1d((e > top - 44).astype(int), 13) > 0; i = np.flatnonzero(np.diff(np.concatenate([[0], on, [0]]))).reshape(-1, 2) / 500; t, f = pitch(x); out = []; spoken = (f > 0).sum() * .005 / max(.05, sum(b - a for a, b in i))
    for a, b in i:
        w = [q for q in words if q[2] > a - .03 and q[1] < b + .03]; v = (f[(t > a) & (t < b)] > 0).sum() * .005; loud = e[int(a * 500):int(b * 500) + 1].max()
        if not w and v < .05 or loud < top - 34 and v < .03 and b - a > .12: continue
        on = t[(t > a) & (t < b) & (f > 0)]
        if spoken > .2:                                     # a voiced take: a long hiss that no vowel follows is a breath, and no consonant is longer than a fifth of a second
            if v < .03 and b - a > .15: continue
            first = next((q for q in w if q[2] > a + .08), w[-1])[0].lower().strip('\'"') if w else 'a'; most = .2 if re.match(r's|f|ch', first) else .14 if re.match(r'[thpkcq]|wh', first) else .04
            if len(on) and on[0] - a > most + .03: a = on[0] - most
            if len(on) and b - on[-1] > .30: b = on[-1] + .24
        out.append([a, min(b, len(x) / SR)])
    return out
def split(x, words, counts):
    """where the script has its marks: the quietest moment between word n and word n+1"""
    e = gaussian_filter1d(level(x, .004, .03)[::H], 6); r = []
    for n in counts:
        if not 0 < n < len(words): continue
        a, b = (words[n - 1][1] + words[n - 1][2]) / 2, (words[n][1] + words[n][2]) / 2; i, j = int(a * 500), max(int(a * 500) + 2, int(b * 500)); q = e[i:j]; low = np.flatnonzero(q < q.min() + 3); r.append((i + low[len(low) // 2]) / 500)
    return r

def lay_out(x, words, script, most=None, inner=.30, squeeze=1.25):
    """script: [(words in this part, start time or None, pause before it)]. Returns sound without any lead, parts, words, and how much it had to be hurried"""
    import parselmouth as pm
    from parselmouth.praat import call
    n = np.cumsum([s[0] for s in script])[:-1]; at = [0.] + split(x, words, n) + [len(x) / SR]; pc = cut(x, words); P = []
    for k in range(len(at) - 1):
        q = [[max(a, at[k]), min(b, at[k + 1])] for a, b in pc if min(b, at[k + 1]) - max(a, at[k]) > .025]; P.append(q or [[at[k], at[k + 1]]])
    seg = [(k, j, *s) for k, q in enumerate(P) for j, s in enumerate(q)]; own = [max(seg, key=lambda s: min(d, s[3]) - max(c, s[2]))[:2] for _, c, d in words]       # every word belongs to the piece it shares most time with
    def build(P, gap, sp):
        out, t, ph, wo = [], 0., [], []
        for k, q in enumerate(P):
            start = script[k][1]; t = start if start is not None and start >= t - .02 else t + (script[k][2] if k else 0); t0 = t
            for j, (a, b) in enumerate(q):
                if j: t += min(a - q[j - 1][1], gap) / sp
                s = x[int(a * SR):int(b * SR)]
                if sp > 1.02 and b - a > .09: s = call(pm.Sound(s, SR), 'Lengthen (overlap-add)', 60, 400, 1 / sp).values[0]
                s = fade(s, .002, .006); out.append((t, s)); L = len(s) / SR
                for (w, c, d), o in zip(words, own):
                    if o == (k, j): c = min(max(c, a), b - .02); wo.append([w, round(t + (c - a) * L / (b - a), 3), round(t + (max(c + .02, min(b, d)) - a) * L / (b - a), 3)])
                t += L
            ph.append([round(t0, 3), round(t, 3)])
        y = np.zeros(int((max(o[0] + len(o[1]) / SR for o in out) + .01) * SR))
        for u, s in out: put(y, s, u)
        return y, ph, wo
    sp, gap = 1., inner; y, ph, wo = build(P, gap, 1.)
    fits = lambda ph: (not most or ph[-1][1] <= most + .005) and all(script[k][1] is None or ph[k - 1][1] <= script[k][1] - .015 for k in range(1, len(ph)))
    while not fits(ph) and sp < squeeze + .3:
        if gap > .07: gap = max(.06, gap - .06)
        else: sp += .03
        y, ph, wo = build(P, gap, sp)
    return y, ph, wo, sp, fits(ph)

# ---------- 2. throat and pitch: a speed governor steers the motor
def throat(x, ph, p, bu=()):
    import parselmouth as pm
    from parselmouth.praat import call
    lo, hi = p.get('track', [60, 400]); s = pm.Sound(x, SR); k = 1 / p['size']; y = call(s, 'Change gender', lo, hi, k, 0, 1, 1).values[0]; y = np.pad(y, (0, max(0, len(x) - len(y))))[:len(x)]; t, f = pitch(x, lo, hi); v = f > 0
    if v.sum() < 6: return y, t, f, v
    med = 2 ** np.median(np.log2(f[v])); st = np.interp(t, t[v], 12 * np.log2(f[v] / med)); m = median_filter(st, 31); st = np.where(np.abs(st - m) > 7, m, st); goal = np.clip(st * p['range'], -11, 14)
    if p.get('notch'):                                      # the governor knows positions, not feelings: it holds one speed for a syllable and then goes to the next
        k = p['notch']; q = goal[0]; hold = np.zeros(len(goal))
        for i, g in enumerate(gaussian_filter1d(goal, 5)): q = g if abs(g - q) > k else q; hold[i] = q
        goal = .3 * goal + .7 * hold
    w, z, dt = 2 * np.pi * p['servo_hz'], p['servo_damp'], .005; q, u, o = goal[0], 0., np.zeros(len(goal))
    for i, g in enumerate(goal):
        for _ in range(5): u += (w * w * (g - q) - 2 * z * w * u) * dt / 5; q += u * dt / 5
        o[i] = q
    lag = int(round(2 * z / w / dt)); o = np.concatenate([o[lag:], np.full(lag, o[-1])])
    if p.get('bend'): e = B.env(y, .04, .16); e = np.clip(e / (np.percentile(e, 96) + 1e-9), 0, 1.2); o -= p['bend'] * np.interp(t - .03, np.arange(len(e)) / SR, e)      # the harder it has to push, the more it sags
    for a, b in ph:                                         # the motor needs a moment to get going and to run out
        i = (t >= a - .1) & (t <= b + .4); o[i] += -p.get('run_up', 3) * np.exp(-np.maximum(t[i] - a, 0) / .035) - p.get('run_out', 2.5) * np.clip((t[i] - b + .13) / .13, 0, 2) ** 2
    for a, _, _ in bu: i = (t >= a) & (t < a + .2); o[i] -= p.get('load', .9) * np.exp(-(t[i] - a) / .03)      # a valve opens, the pressure drops, the motor bends for a moment
    f0 = p['f0'] * 2 ** ((o + p.get('st', 0) + p.get('follow', .5) * np.clip(12 * np.log2(med / p.get('mid', 105)), -7, 10)) / 12); return y, t, f0, v

# ---------- 3. air motor and valves
def frames(x, win, hop): w = np.hanning(win + 1)[:-1]; n = len(x) // hop + 1; X = np.pad(x, (win // 2, win)); return np.fft.rfft(np.stack([X[i * hop:i * hop + win] for i in range(n)]) * w, axis=1)
def back(S, n, win, hop):
    w = np.hanning(win + 1)[:-1]; y = np.zeros(len(S) * hop + 2 * win); g = np.zeros_like(y); F = np.fft.irfft(S, axis=1) * w
    for i in range(len(S)): y[i * hop:i * hop + win] += F[i]; g[i * hop:i * hop + win] += w * w
    return (y / np.maximum(g, .1))[win // 2:win // 2 + n]
def levers(E, k):
    """the mouth is moved by levers: it goes from place to place and rests there, k frames of 5 ms at a time"""
    if k < 2: return E
    i = np.arange(len(E)); c = (i // k) * k + k // 2; u = np.clip((i - c + k / 2) / (k * .5), 0, 1)[:, None]; u = u * u * (3 - 2 * u); a, b = E[np.clip(c - k, 0, len(E) - 1)], E[np.clip(c, 0, len(E) - 1)]; return a + (b - a) * u
_wheel = {}
def wheel(name, hz):
    """a motor recording read by its own rotation: samples against revolutions, measured on its strongest line, so that it can be locked to the voice without beating"""
    if name not in _wheel:
        x = rec(name, .1); S = np.abs(np.fft.rfft(x * np.hanning(len(x)))); F = np.fft.rfftfreq(len(x), 1 / SR); f = F[np.argmax(S * (F > 200) * (F < 1300))]; k = round(f / hz); u = np.arange(len(x)) / SR; z = x * np.exp(-2j * np.pi * f * u); z = band(z.real, None, 9, 2, True) + 1j * band(z.imag, None, 9, 2, True); _wheel[name] = (x, (u * f + np.unwrap(np.angle(z)) / 2 / np.pi) / k)
    return _wheel[name]
def turn(name, hz, g):
    """g: pitch for every sample. The recording turns exactly once per period"""
    x, rev = wheel(name, hz); rev = np.maximum.accumulate(rev); a, b = np.ceil(rev[2400]), np.floor(rev[-2400]); N = b - a; th = np.cumsum(g) / SR; q = 6.; y = np.zeros(len(g)); i = np.arange(len(x))
    ph = th % (N - q); y = np.interp(np.interp(a + q + ph, rev, i), i, x); w = np.clip((ph - (N - 2 * q)) / q, 0, 1); y2 = np.interp(np.interp(a + ph - (N - 2 * q), rev, i), i, x); return y * np.sqrt(1 - w) + y2 * np.sqrt(w)
def machine(x, t, f0, v, p, seed=1):
    """x: words with the long throat. Two clocks: 32 ms for the tone of the motor, 7 ms for everything the valves do"""
    n = len(x); r = np.random.default_rng(seed); T = np.arange(n) / SR; g = np.interp(T, t, f0) * (1 + .006 * gaussian_filter1d(r.standard_normal(n // 240 + 2), 4).repeat(240)[:n] * 2.8); nm = (p.get('airs') or [[p['air'], *p['air_at']]]); nm = nm[int(r.integers(len(nm)))]; hs = rec(*nm); o = int(r.integers(len(hs))); hs = np.tile(np.roll(hs, o), n // len(hs) + 2)[:n]; ho = np.exp(B.flat(frames(hs, 1536, 240)))
    motor = turn(p['motor'], p['motor_hz'], g); c = np.cos(2 * np.pi * np.cumsum(g) / SR) * .5 + .5; slot = c ** p['slot'] ; slot2 = c ** p.get('slot_loud', 5)
    e = B.env(x, .01, .08); lo = np.clip(e / (np.percentile(e, 98) + 1e-9), 0, 1); disc = slot * (1 - lo) + slot2 * lo      # more pressure, sharper edges
    if p.get('uneven'): sl = np.array(p.get('slots', [1, -.55, .35, -.9])); nr = np.floor(np.cumsum(g) / SR + .5).astype(int) % len(sl); disc = disc * (1 + p['uneven'] * sl[nr] * (.35 + .65 * lo))      # no two slots of the disc are alike, and under load it shows
    X, M, C, A = frames(x, 1536, 240), frames(motor, 1536, 240), frames(hs * disc, 1536, 240), frames(hs, 1536, 240); E = gaussian_filter1d(B.shape(X, p.get('lift', 190)), p.get('smooth', .8), axis=0); E = levers(E, p.get('detent', 0)); fr = np.fft.rfftfreq(1536, 1 / SR); V = np.interp(np.arange(len(X)) * 240 / SR, t, gaussian_filter1d(v.astype(float), 1.2))[:, None]
    m = M / np.exp(gaussian_filter1d(B.shape(M, 60), 8, axis=0) * p.get('level', 1.)); m = m * np.exp(-(1 - p.get('level', 1.)) * np.mean(B.shape(M, 60)[:, 12:60])); q = p['siren']; m = np.sqrt(1 - q * q) * m + q * C / ho * 1.9
    if p.get('tone'):                                       # the disc does not only cut the hiss, it chops the whole stream: that is the note
        w = band(np.diff(disc * (1 + .25 * hs / (rms(hs) + 1e-9) * .3), prepend=0), 40); D = frames(w, 1536, 240); D = D / np.exp(gaussian_filter1d(B.shape(D, 60), 8, axis=0)); a = p['tone']; lq = np.interp(np.arange(len(M)) * 240, np.arange(n), lo)[:, None]; m = np.sqrt(1 - a * a) * m * p.get('gear', 1.) * (1 + p.get('hold', .5) * (1 - lq)) + a * D      # also a quiet vowel is made by the motor
    hi = np.clip((fr - p.get('air_from', 2600)) / p.get('air_span', 4500), 0, 1)[None] * p.get('breathy', .7); hi = np.minimum(hi, .985)
    tone = back(np.exp(E) * (m * np.sqrt(V * (1 - hi)) + A / ho * np.sqrt(V * hi)), n, 1536, 240)
    Y = frames(x, 336, 84); hf = np.exp(B.flat(frames(hs, 336, 84))); Ex = gaussian_filter1d(np.log(np.abs(Y) + 1e-7), 1.1, axis=1) + .3; V2 = np.interp(np.arange(len(Y)) * 84 / SR, t, gaussian_filter1d(v.astype(float), 1.))[:, None]; hiss = back(np.exp(Ex) * frames(hs, 336, 84) / hf * np.sqrt(1 - V2), n, 336, 84)
    y = np.zeros(n); vs = np.interp(T, t, gaussian_filter1d(v.astype(float), 1.5))         # inside a vowel only the slow swell counts: the pulses of a human throat would rasp
    for a, b, k in (None, 900, 0.), (900, 3000, 0.), (3000, None, p.get('valves', 1.5)):      # what opens and closes suddenly must do so here too
        xs, ys = band(x, a, b, 2, True), band(tone + hiss, a, b, 2, True); gain = lambda at, re: np.clip(B.env(xs, at, re) / (B.env(ys, at, re) + 1e-5), 0, 3.5); y += ys * gaussian_filter1d(gain(.0012, .012) * (1 - vs) + gain(.006, .055) * vs, 24) * db(k)
    if p.get('soft') is not None:                           # what is loud and sharp is a small nozzle; his are as wide as a fist
        h = band(y, 3600, None, 1); e = B.env(h, .0008, .015); lim = db(p['soft']) * np.percentile(B.env(y, .01, .05), 92); cut_ = 1 - np.minimum(1, lim / (e + 1e-9)) ** .8; y = y - h * cut_ * (1 - .7 * vs) - p.get('dull', .25) * band(y, 6000, None, 1)
    if p.get('ease'):                                       # a valve for F, S and TH opens like a tap, not like a switch; only T, K and P strike
        on = np.concatenate([[0], ((vs < .4) & (B.env(y, .002, .012) > .05 * np.percentile(np.abs(y), 98))).astype(int), [0]]); w = np.ones(n); hi_ = band(y, 1200, None, 1)
        for a, b in np.flatnonzero(np.diff(on)).reshape(-1, 2):
            if b - a > .07 * SR: q = int(p['ease'] * r.uniform(.7, 1.3) * SR); q = min(q, (b - a) // 2); w[a:a + q] = .22 + .78 * np.sin(np.linspace(0, np.pi / 2, q)) ** 2; w[a:b] *= 1 + .10 * np.interp(np.arange(b - a), np.linspace(0, b - a, 9), r.standard_normal(9)); w[max(0, a - 96):a] = .22
        y = y - hi_ * (1 - w)
    if p.get('open'):                                       # the actor's recording ends at 11 kHz; air does not
        y += band(band(hs, 9000, None, 4), None, 17000, 1) / (rms(band(hs, 9000, None, 4)) + 1e-9) * B.env(band(y, 5000, 9000, 2), .002, .02) * p['open']
    if p.get('root'): y += p['root'] * B.env(band(y, 60, 900), .01, .05) * np.sin(2 * np.pi * np.cumsum(g) / SR) * np.interp(T, t, gaussian_filter1d(v.astype(float), 3))      # the slow stroke of the disc itself: his weight
    return y
def bursts(x, v_at=None, thr=11):
    """moments at which a closed mouth opens: [time, level, centre frequency]"""
    h = band(x, 1500, 10000, 2, True); e = level(h, .0008, .010)[::H]; low = level(x, .003, .02)[::H]; top = np.percentile(e, 98); out = []
    for i in range(6, len(e) - 8):
        d = e[i + 2] - e[i - 3:i].mean()
        if d > thr and e[i:i + 4].max() > top - 26 and d == max(e[j + 2] - e[j - 3:j].mean() for j in range(max(3, i - 5), min(len(e) - 3, i + 6))) and (not out or i / 500 - out[-1][0] > .045):
            s = h[i * H:i * H + 960]; S = np.abs(np.fft.rfft(s * np.hanning(len(s)))) ** 2; out.append([i / 500 + .001, float(e[i:i + 5].max()), float((S * np.fft.rfftfreq(len(s), 1 / SR)).sum() / S.sum())])
    return out
def onset(name):
    x = rec(name); e = level(x, .0005, .004); i = int(np.argmax(e > e.max() - 9)); return max(0, i - 48) / SR

def quiet_vowels(x, t, f0, v, base):
    """in a whisper the pressure is low, but the motor still turns: everything that is no hiss gets a slow note"""
    X = np.abs(frames(x, 1536, 240)) ** 2; fr = np.fft.rfftfreq(1536, 1 / SR); c = (X * fr).sum(1) / (X.sum(1) + 1e-12); l = 10 * np.log10(X.sum(1) + 1e-12); T = np.arange(len(X)) * 240 / SR; w = gaussian_filter1d(((c < 2300) & (l > np.percentile(l, 97) - 26)).astype(float), 1.5) > .5; w = np.interp(t, T, w.astype(float)) > .5
    if v.sum() < 6: f0 = np.full(len(t), base)
    return f0 * .3 + .7 * base * 2 ** (gaussian_filter1d(np.interp(t, T, l) - np.percentile(l, 90), 8) * .12 / 12), v | w
def drive(x, y, t, f0, v, ph, p, words, seed):
    """the vowels as in the draft that was chosen: razor motor and air disc on the shape of the mouth, a remainder of the actor under it, and the drive that works harder when he pushes. The consonants stay with the valves of machine()"""
    import parselmouth as pm
    from parselmouth.praat import call
    n = len(x); s = pm.Sound(x, SR); man = call(s, 'To Manipulation', .005, 60, 400); tier = call('Create PitchTier', 'p', 0, s.duration)
    for a, b, c in zip(t[::2], f0[::2], v[::2]):
        if c: call(tier, 'Add point', float(a), float(b))
    call([man, tier], 'Replace pitch tier'); a = call(man, 'Get resynthesis (overlap-add)').values[0]; a = np.pad(a, (0, max(0, n - len(a))))[:n]; q = dict(motor=p['motor'], motor_hz=p['motor_hz'], air=p['air'], air_at=p['air_at'], siren=p['siren'], slot=p['slot'], air_level=1.)
    m = B.larynx(a, t, np.where(v, f0, 0), q); w = np.sqrt(1 - p['mix'] ** 2) * a + p['mix'] * m * rms(a) / rms(m); T = np.arange(n) / SR; V = np.interp(T, t, gaussian_filter1d(v.astype(float), 2.)); lo = band(w, None, p['cross'], 2, True); hi = w - lo; o = band(y, None, p['cross'], 2, True); k = rms((lo + hi)[V > .5]) / (rms(y[V > .5]) + 1e-9) if (V > .5).any() else 1.
    out = (lo / k) * V + o * (1 - V) + (y - o) * (1 - V * p['high']) + hi / k * V * p['high']
    out = out * (1 - p['own'] * V) + y * p['own'] * V * 1.15                           # the clean note of the drill motor beside it: weight without gravel
    if p.get('half'):                                       # a second, much bigger rotor on the same shaft turns once for every two pulses of the voice: it speaks the same vowel an octave lower
        f = np.where(v, f0 / p.get('gear_down', 2), 0); q = dict(motor=p['half_motor'], motor_hz=p['half_hz'], air=p['air'], air_at=p['air_at'], siren=p.get('half_siren', .35), slot=1.5, air_level=.3); m = B.larynx(a, t, f, q); m = band(m, 38, p.get('half_hi', 2400), 2, True); L = B.env(out, .07, .22); L = L / (np.percentile(L, 98) + 1e-9); lv = rms(out[V > .5]) if (V > .5).any() else rms(out)
        m = m / (rms(m[V > .5]) + 1e-9 if (V > .5).any() else 1.) * lv * V * (.45 + .55 * L) * p['half']; out = out * np.sqrt(1 - .5 * p['half'] ** 2 * V) + m
    if p.get('strain'):
        L = B.env(out, .06, .18); L = L / (L.max() + 1e-9); u = np.arange(0, n, 240) / SR; h = 62 * (1 + .55 * L[::240]); g = band(B.follow(rec(p['motor'], .1), p['motor_hz'], u, h, n), 60, 2600); on = np.zeros(n)
        for a, b in ph: on[int(max(0, a - .03) * SR):int((b + .03) * SR)] = 1
        out = out + g / rms(g) * (.25 + L) * L ** .5 * p['strain'] * np.median([rms(out[int(a * SR):int(b * SR)]) for a, b in ph]) * gaussian_filter1d(on, 480) * (.2 + .8 * V)     # it steps back for the valves
    return out
_hull = {}
def hull(y, w, p):
    """the big plates of his trunk: every voiced syllable makes them swell, and they ring on longer than the word. w: where the voice is on"""
    if 'ir' not in _hull:
        t = np.arange(int(1.2 * SR)) / SR; r = np.random.default_rng(11); ir = sum(a * np.exp(-6.91 * t / d) * np.sin(2 * np.pi * f * (1 + .004 * np.exp(-t / .05)) * t + r.uniform(0, 6.28)) for f0, a, d in p['modes'] for f in (f0, f0 * 1.013)); _hull['ir'] = ir / np.sqrt(np.sum(ir * ir))
    x = band(y * w, 45, 420, 2); q = fftconvolve(x, _hull['ir'])[:len(y)]; return q / (rms(q) + 1e-9) * rms(y) * p['mix']
def plant(n, ph, y, p, seed, settle, spend=None):
    """the big motor in his chest. It is always the same size, however quietly he speaks: it takes the load just before a word, sags a little under it, idles in the pauses and settles after the last word"""
    T = np.arange(n) / SR; a0, b0 = ph[0][0], ph[-1][1]; e = B.env(y, .05, .20); e = np.clip(e / (np.percentile(e[e > e.max() * .05], 90) + 1e-9), 0, 1.2) if e.max() > 0 else e; e = np.interp(T + .05, T, e); u = np.arange(0, n, 240) / SR; E = np.interp(u, T, e); r = np.random.default_rng(seed + 5)
    turn_ = 1 + p.get('sag', -.07) * E + .02 * gaussian_filter1d(r.standard_normal(len(u)), 14) * 6 - .30 * np.clip((u - b0 - .05) / settle, 0, 1) ** 1.4 - r.uniform(.02, .24) * np.clip((a0 - .02 - u) / r.uniform(.06, .14), 0, 1); z = np.zeros(n)
    for name, hz, to, lo, hi, g in p['motors']:
        m = band(B.follow(rec(name, *p.get('at', {}).get(name, [.1, None])), hz, u, to * turn_, n), lo, hi); m = m / (np.sqrt(gaussian_filter1d(m ** 2, 4800)) + .15 * rms(m)); z += m / rms(m) * g      # the recording's own swells out: the load is ours
    if spend is not None: e = e * (1 - p.get('spend', .5) * spend)      # a valve that opens takes the air away from the motor: it drops for the length of the consonant
    w0 = min(a0, r.uniform(.02, .06)); open_ = np.clip((T - a0 + w0) / r.uniform(.06, .12), 0, 1) * np.clip((b0 + settle - T) / settle, 0, 1) ** 1.6; return z / rms(z) * open_ * (p.get('idle', .42) + (1 - p.get('idle', .42)) * e)
def coast(y, t, f0, v, ph, p, seed):
    """mass: the rotor starts a moment before the word and runs on a moment after it"""
    n = len(y); z = np.zeros(n); T = np.arange(n) / SR
    if v.sum() < 6: return z
    for k, (a, b) in enumerate(ph):
        i = v & (t > b - .25) & (t < b + .03); j = v & (t > a - .03) & (t < a + .25)
        if i.any() and (k + 1 == len(ph) or ph[k + 1][0] - b > .15):
            te, fe = t[i][-1], f0[i][-1]; lv = rms(y[int(max(0, te - .09) * SR):int(te * SR) + 1]); g = fe * (.90 + .10 * np.exp(-np.maximum(T - te, 0) / .09)); u = T - te; w = np.clip((u + .04) / .05, 0, 1) * np.exp(-np.maximum(u, 0) / p.get('coast', .05)); q = band(turn(p['motor'], p['motor_hz'], g), 90, p.get('coast_hi', 520)); z += q / rms(q) * lv * p.get('coast_level', .26) * (1 if k + 1 == len(ph) else .4) * w * (u < .5)
        if j.any() and (k == 0 or a - ph[k - 1][1] > .15):
            te, fe = t[j][0], f0[j][0]; lv = rms(y[int(te * SR):int((te + .09) * SR)]); u = te - T; w = np.exp(-np.maximum(u, 0) / .022) * np.clip((T - te + .05) / -.04 + 1.25, 0, 1) * (u < .12) * (u > -.05); q = band(turn(p['motor'], p['motor_hz'], fe * (1 - .3 * np.clip(u / .08, 0, 1))), 90, 1300); z += q / rms(q) * lv * .12 * w
    return z
def speak(x, ph, words, v, e, seed=1, sigh=None):
    """laid-out take in, finished voice out. The first sound of the voice is at `lead`"""
    p = {**v['throat']}; p['range'] *= e.get('range', 1); p['st'] = e.get('st', 0); lead = v['lead'] if e.get('lead') is None else e['lead']; tail = e.get('tail', v['tail']); r = np.random.default_rng(seed); n0 = int(lead * SR); L = len(x)
    x = x / np.percentile(np.abs(x[np.abs(x) > 1e-4]), 99) * .4; pad = 4800; x = np.pad(x, pad); ph1 = [[a + .1, b + .1] for a, b in ph]; bu = bursts(x); y, t, f0, voiced = throat(band(x, 50), ph1, p, bu); m = {**v['machine'], **e.get('machine', {})}
    if e.get('low'): f0, voiced = quiet_vowels(y, t, f0, voiced, e['low'])
    w = y; y = machine(y, t, f0, voiced, m, seed)
    if v.get('drive') and voiced.sum() > 5: y = drive(w, y, t, f0, voiced, ph1, {**v['drive'], **e.get('motor', {})}, words, seed)
    y = y + coast(y, t, f0, voiced, ph1, m, seed)
    ring = hull(y, np.interp(np.arange(len(y)) / SR, t, gaussian_filter1d(voiced.astype(float), 2.)), v['hull']) if v.get('hull') and voiced.sum() > 5 else None
    lv = np.median([rms(y[int(a * SR):int(b * SR)]) for a, b in ph1]); F = v['valve']; z = np.zeros(len(y) + int((lead + tail) * SR)); put(z, y, lead - .1); ring is None or put(z, ring, lead - .1); fo = np.zeros(len(z)); names = F['click']
    for k, (a, l, c) in enumerate(bu):                      # t, k, p, d, ch: a small valve opens
        nm = names[int(r.integers(len(names)))]; s = rec(nm, onset(nm), onset(nm) + .05); s = fade(s, .0003, .03); s = band(s, max(700, c * .45), min(12000, c * 2.4)); s /= np.max(np.abs(s)) + 1e-9; put(fo, s, a - .1 + lead - .001, db(l + F['click_db'] + r.uniform(-1.5, 1.5)) * rms(y) / rms(x) * 3)
    a0, b0 = lead + ph[0][0], lead + ph[-1][1]              # the air is on while he speaks: a quiet stream that opens before the first word and closes after the last
    if sigh is not None: put(fo, sigh[1], lead + sigh[0], lv * 1.4)      # air that he lets go between two parts
    if F.get('idle_db') is not None:
        q = np.random.default_rng(seed + 77); s = rec(F['idle'], *F['idle_at']); s = np.tile(np.roll(s, int(q.integers(len(s)))), len(z) // len(s) + 1)[:len(z)]; T = np.arange(len(z)) / SR; g = np.clip((T - a0 + min(lead, q.uniform(-.04, .05))) / q.uniform(.08, .20), 0, 1) * np.clip((b0 + .10 - T) / .10, 0, 1) ** 1.5
        for k in range(1, len(ph)):
            c, d = lead + ph[k - 1][1], lead + ph[k][0]
            if d - c > .35: g *= 1 - np.clip((T - c - .05) / .08, 0, 1) * np.clip((d + .10 - T) / .14, 0, 1)
        fo += band(s, 200, 7000) / rms(s) * lv * db(F['idle_db'] + e.get('air', 0)) * g
    for k, (a, b) in enumerate(ph):                         # a coupling closes before he starts, and the rest of the air leaves after a sentence. Not every time: he is not a tram
        gap = a - ph[k - 1][1] if k else lead - .01; go = r.random() < F['open_chance'] * (1 if not k else .5) if e.get('relay') is None else e['relay'] * (gap > .05)
        if go and gap > (.35 if k else .06): nm = F['open'][int(r.integers(len(F['open'])))]; q = band(fade(rec(nm, onset(nm), onset(nm) + .09), .001, .05), 200, F.get('open_hi', 8000)); put(fo, q / np.max(np.abs(q)), a + lead - (min(r.uniform(.05, .09), gap) if not k else .035), lv * 3 * db(F['open_db'] + e.get('relay_db', 0) - (5 if k else 0) + r.uniform(-3, 1)))
    gaps = [ph[k + 1][0] - ph[k][1] for k in range(len(ph) - 1)]; k = len(ph) - 1; ve = e.get('vent', 0); roll = r.random()
    if ve is not None and roll < F.get('vent_chance', .7) and ph[-1][1] - ph[0][0] > F.get('vent_from', 1.5) and ph[k][1] - ph[k][0] > .3:         # it starts inside the last sound and falls away like pressure does; a longer sentence leaves more
        room = gaps[k] - .1 if k < len(gaps) else tail; d = min(F['vent_s'] * r.uniform(.7, 1.25), room / 1.9); nm = F['vent'][int(r.integers(len(F['vent'])))]; q = rec(nm, onset(nm) + .02, onset(nm) + .02 + d * 1.9); u = np.arange(len(q)) / SR; w = np.clip(u / d, 0, 1); q = band(q, 220, F['vent_hi']) * (1 - w) + band(q, 180, F['vent_hi'] * .3) * w; q = q / rms(q[:4800]) * np.minimum(u / .12, 1) ** 1.5 * np.exp(-u / d * 2.)
        put(fo, fade(q, .001, .05), lead + ph[k][1] - .02, lv * db(F['vent_db'] + ve + (0 if k < len(gaps) else -3) + min(2., 2 * (ph[k][1] - ph[k][0] - .8)) + r.uniform(-2, 1)))
    big = None
    if v.get('plant') and e.get('plant', 0) is not None: T = np.arange(len(z)) / SR; q = sum(np.clip((T - a - lead + .02) / .02, 0, 1) * np.clip((b + lead + .02 - T) / .02, 0, 1) for a, b in ph) * (1 - np.interp(T, t + lead - .1, gaussian_filter1d(voiced.astype(float), 2.))); big = plant(len(z), [[a + lead, b + lead] for a, b in ph], z, v['plant'], seed, min(v['plant']['settle'], tail * .92), np.clip(q, 0, 1) if voiced.sum() > 5 else None)
    y = house(z, fo, v, e, big); return fade(y, .001, min(.12, tail * .8)), [[round(a + lead, 3), round(b + lead, 3)] for a, b in ph], [[w, round(a + lead, 3), round(b + lead, 3)] for w, a, b in words], lead
def aside(y, fc=1000):
    """he is not in the room: somewhere behind the wall, his head in a cupboard"""
    y = band(band(y, None, fc, 2), None, fc * 2.2, 1); o = y * .8
    for ms, g in (19, .5), (31, .42), (47, .34), (68, .25), (93, .16): k = int(ms * 48); o[k:] += g * band(y[:-k], 120, fc)
    return o * db(-3)
def house(z, fo, v, e, big=None):
    """through his chest and out. big: the plant of plant(), already at its real size; it does not follow the loudness of his voice"""
    c = v['chest']; y = B.chest(z + fo * .5, {**c, 'mix': c['mix'] * e.get('chest', 1)}, c.get('rattle', 0) * e.get('rattle', 1)) + .7 * fo; y = polish(y, e.get('lufs', -18.), v['tone'])
    if v.get('ess') is not None and e.get('ess', 1):         # S and T come out of a pipe as wide as a fist: never sharper than this against his vowels
        h = band(y, 3500, None, 2, True); q = B.env(h, .002, .02); w = B.env(band(y, 100, 1500), .02, .08); lim = db(v['ess']) * np.percentile(w[w > w.max() * .03], 85); y = y - h * (1 - np.minimum(1, lim / (q + 1e-9)) ** .85)
    if big is not None and v.get('plant'): p = v['plant']; b = B.chest(big, {**c, 'mix': p.get('chest', 1.)}); y = y[:len(b)] + b / (rms(big[np.abs(big) > 1e-6]) + 1e-9) * db(p['db'] + e.get('plant', 0))
    if v.get('floor'):                                      # his mouth is 1.7 m above the floor and he is as wide as a door: the floor and his own front answer, softly
        w = band(y, 90, v['floor'].get('hi', 3500), 1); o = y.copy()
        for ms, g in v['floor']['from']: k = int(ms * 48); o[k:] += g * w[:-k]
        y = o
    if e.get('aside'): y = aside(y, e['aside'])
    y = B.limit(y, db(-2.4)); return y * db(min(0, -1.9 - tp(y)))
VOWEL = {'m': [(250, 6, 60), (1050, -20, 160), (2200, -26, 220)], 'u': [(310, 4, 70), (760, -4, 110), (2300, -20, 200)], 'o': [(430, 4, 80), (820, -1, 110), (2500, -18, 220)], 'a': [(680, 2, 100), (1150, 0, 120), (2600, -10, 220), (3500, -14, 260)], 'e': [(480, 3, 90), (1750, -6, 160), (2500, -10, 220)], 'i': [(280, 3, 70), (2150, -10, 160), (2900, -12, 240)], 'r': [(400, 4, 90), (1100, -3, 140), (1500, -4, 160)]}
def sing(T, f0, amp, vowels, v, breath=.05, seed=1, m=None):
    """a mouth without an actor: pitch and level over time, vowels [(time, name)] -> the same air motor. T in steps of 5 ms"""
    r = np.random.default_rng(seed); n = int(T[-1] * SR); u = np.arange(n) / SR; g = np.interp(u, T, f0); ph = np.cumsum(g) / SR % 1; x = np.exp(-ph * 9) - (1 - np.exp(-9)) / 9 + breath * r.standard_normal(n); X = frames(x, 1536, 240); fr = np.fft.rfftfreq(1536, 1 / SR)[None]; k = 1 / v['throat']['size']; Hs = []
    for name in dict.fromkeys(q[1] for q in vowels): Hs.append((name, sum(db(a) / np.sqrt(1 + ((fr * 1. - f * k) / w) ** 2) for f, a, w in VOWEL[name]) + db(-44)))
    Hs = dict(Hs); tt = np.array([q[0] for q in vowels]); F = np.arange(len(X)) * 240 / SR; i = np.clip(np.searchsorted(tt, F, 'right') - 1, 0, len(tt) - 1); j = np.clip(i + 1, 0, len(tt) - 1); w = np.clip((F - tt[i]) / np.maximum(tt[j] - tt[i], 1e-3), 0, 1); L = [np.log(Hs[q[1]][0]) for q in vowels]
    G = np.exp(np.stack([L[a] * (1 - c) + L[b] * c for a, b, c in zip(i, j, w)])); x = back(X * G, n, 1536, 240); x = x / (np.max(np.abs(x)) + 1e-9) * .5; x *= np.interp(u, T, amp); return machine(x, T, f0, np.ones(len(T), bool), {**v['machine'], 'detent': 0, **(m or {})}, seed)

# ---------- 4. the last yard
def tp(x): return 20 * np.log10(np.max(np.abs(resample_poly(x, 4, 1))) + 1e-9)
def loud(x):
    """LUFS for speech; for sounds shorter than a syllable the loudest 0.4 s would be mostly silence, so the active part counts"""
    e = B.env(x, .005, .03); i = np.flatnonzero(e > e.max() * .1); q = x[i[0]:i[-1] + 1] if len(i) else x; L = len(q) / SR
    if L >= .8: return B.lufs(x)
    q = np.tile(q, int(np.ceil(1.2 / max(L, .05)))); return B.lufs(q) - 3 * min(1., (.8 - L) / .6)
def polish(x, target, tone):
    x = band(x, tone.get('low', 70))
    for f, g, q in tone['eq']: x = B.peak(x, f, g, q)
    x = x * db(-18 - loud(x)); x = B.press(x, tone.get('thr', -20), tone.get('ratio', 2.2), .004, .10)
    for _ in range(4): x = B.limit(x * db(target - loud(x)), db(-2.6))
    return x * db(min(0, -1.9 - tp(x)))
