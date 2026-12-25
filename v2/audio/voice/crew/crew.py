"""The other robots in a fight. An actor's take (generated speech) gives words, rhythm and melody; what sounds is each robot's own machine:
the voice is steered to his own speed (servo), a recording of his drive takes the place of the vocal cords, recorded air makes the consonants, then his own body, his own noises before, under and after the words.
Nothing here is Volt's chain: no slotted disc, no valves, none of his plates. All numbers are in crew.json."""
import json, os, sys, numpy as np, soundfile as sf
from scipy.ndimage import gaussian_filter1d
from scipy.signal import fftconvolve, resample_poly, lfilter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + '/..')
import body as B, volt as V
from body import SR, rec, put, fade, band, db, rms

def psola(x, t, f0, v):
    import parselmouth as pm; from parselmouth.praat import call
    s = pm.Sound(x, SR); man = call(s, 'To Manipulation', .005, 60, 500); tier = call('Create PitchTier', 'p', 0, s.duration)
    for a, b, c in zip(t[::2], f0[::2], v[::2]):
        if c: call(tier, 'Add point', float(a), float(b))
    call([man, tier], 'Replace pitch tier'); a = call(man, 'Get resynthesis (overlap-add)').values[0]; return np.pad(a, (0, max(0, len(x) - len(a))))[:len(x)]
def larynx(x, t, f, d, al, seed=1):
    """the recording speaks with the shape of the mouth. Vowels follow slowly: a hoarse throat flutters from pulse to pulse, and nothing of that may reach the machine; consonants follow at 4 ms"""
    n = len(x); v = np.clip(gaussian_filter1d((f > 0).astype(float), 1.5), 0, 1); m = B.follow(rec(d['name'], *d.get('at', [.15, None])), d.get('hz') or speed(d['name']), t, f, n); hs = under(al['name'], al.get('at', [0, None]), n, seed)
    X, M, A = V.frames(x, 1536, 240), V.frames(m, 1536, 240), V.frames(hs, 1536, 240); T = np.arange(len(X)) * 240 / SR; vt = np.interp(T, t, v)[:, None]; E = B.shape(X, d.get('lift', 150)); E = gaussian_filter1d(E, d.get('smooth', 3.5), axis=0) * vt + gaussian_filter1d(E, .7, axis=0) * (1 - vt)
    keep = d.get('keep', .25); em = gaussian_filter1d(B.shape(M, 60), 10, axis=0); em = em - keep * (em - em.mean(1, keepdims=True)); fr = np.fft.rfftfreq(1536, 1 / SR); hi = np.clip((fr - d.get('air_from', 3500)) / 4500, 0, 1)[None] * d.get('breathy', .5); S = np.exp(E) * (M / np.exp(em) * np.sqrt(vt * (1 - hi)) + A / np.exp(B.flat(A)) * np.sqrt(vt * hi) * .6); y = V.back(S, n, 1536, 240)
    Y, Q = V.frames(x, 336, 84), V.frames(hs, 336, 84); w = np.interp(np.arange(len(Y)) * 84 / SR, t, v)[:, None]; c = V.back(np.exp(gaussian_filter1d(np.log(np.abs(Y) + 1e-7), 1.1, axis=1) + .3) * Q / np.exp(B.flat(Q)) * np.sqrt(1 - w), n, 336, 84); vs = np.interp(np.arange(n) / SR, t, v)
    g = lambda z, a, r: np.clip(B.env(x, a, r) / (B.env(z, a, r) + 1e-4), 0, 4); slow = gaussian_filter1d(g(y, .02, .07), 480); return y * slow * vs ** .5 + c * g(c, .0015, .012) * (1 - vs) * db(al.get('cons', 0))
_hz = {}
def speed(name):
    """the note a recording runs at, by autocorrelation of its steady part"""
    if name not in _hz:
        x = band(rec(name, .15), 30, 1500); x = x[:SR * 3]; n = 2 * len(x); S = np.abs(np.fft.rfft(x, n)) ** 2; a = np.fft.irfft(S)[:SR // 25]; lo = SR // 700; i = lo + int(np.argmax(a[lo:] / a[0] * (1 - np.arange(lo, len(a)) / len(a) * .15))); _hz[name] = SR / i
    return _hz[name]
def under(name, at, n, seed, turn=None):
    """a steady noise as long as needed; turn: its speed over time"""
    s = rec(name, *at); s = s / (np.sqrt(gaussian_filter1d(s ** 2, 4800)) + .2 * rms(s)); r = np.random.default_rng(seed); s = np.roll(s, int(r.integers(len(s)))) if len(s) > 3 * SR else s
    pos = np.cumsum(np.ones(n) if turn is None else turn); L = len(s) - 4800; ph = pos % L; w = np.clip((ph - (L - 4800)) / 4800, 0, 1); i = np.arange(len(s)); return np.interp(ph, i, s) * np.sqrt(1 - w) + np.interp(np.maximum(ph - L + 4800, 0), i, s) * np.sqrt(w)
def spring_ir(p):
    """a coil spring: high notes arrive later than low ones, and it comes back several times"""
    n = int(p['s'] * SR); N = 2 ** 17; f = np.fft.rfftfreq(N, 1 / SR); S = np.zeros(len(f), complex)
    for k in range(1, p.get('trips', 6)): d = k * p['trip']; ph = 2 * np.pi * (f * d + d * p['bend'] * f * (f / p['edge']) ** 2 / 3); S += p['back'] ** k * np.exp(-1j * ph) / (1 + (f / p['edge']) ** 8) * (f > 90)
    y = np.fft.irfft(S)[:n]; return y / np.sqrt(np.sum(y * y))
def modes_ir(m, s, seed=5):
    r = np.random.default_rng(seed); t = np.arange(int(s * SR)) / SR; y = sum(db(a) * np.exp(-6.91 * t / d) * np.sin(2 * np.pi * f * t + r.uniform(0, 6.28)) for f, a, d in m); return y / np.sqrt(np.sum(y * y))
def room_ir(p):
    r = np.random.default_rng(9); n = int(p['s'] * SR); t = np.arange(n) / SR; y = r.standard_normal(n) * np.exp(-6.91 * t / p['s']) * np.clip(t / p.get('in', .02), 0, 1); y = band(y, p.get('lo', 80), p.get('hi', 2500), 1); return np.concatenate([np.zeros(int(p.get('late', .02) * SR)), y / np.sqrt(np.sum(y * y))])

def lay(x, words, pauses=None, most=.45):
    """only what belongs to the words, silence between; long gaps of the take become the pauses of the script"""
    a, b = max(0, words[0][1] - .12), words[-1][2] + .25; e = B.env(x, .003, .02); top = np.percentile(e, 98); on = e > top * .012; i = np.flatnonzero(on[int(a * SR):int(b * SR)]); a, b = a + i[0] / SR, a + i[-1] / SR
    cuts = [(p[2], q[1]) for p, q in zip(words, words[1:]) if q[1] - p[2] > .16]; ph = []; y = np.zeros(int((b - a + 6) * SR)); t = 0.; s = a; W = [list(w) for w in words]; k = 0
    for c in cuts + [(b, None)]:
        end = c[0] + (.10 if c[1] else 0); end = min(end, (c[1] or b) - .03) if c[1] else b; q = fade(x[int(s * SR):int(end * SR)], .003, .03); put(y, q, t)
        for w in W:
            if s - .03 <= w[1] < end + .02 and len(w) == 3: w += [w[1] - s + t, min(w[2], end) - s + t]
        ph.append([t, t + end - s]); t += end - s
        if c[1]: g = (pauses[k] if pauses and k < len(pauses) else min(c[1] - c[0], most)); k += 1; s = c[1] - .06; t += max(.02, g - .16)
    return y[:int((t + .02) * SR)], ph, [[w[0], max(0., w[3]), w[4]] for w in W if len(w) == 5]

def speak(x, ph, words, c, l, seed=1):
    """c: the robot's numbers, l: what this line needs differently"""
    p = {**c['throat'], **l.get('throat', {})}; lead = l.get('lead', c['lead']); tail = l.get('tail', c['tail']); x = x / np.percentile(np.abs(x[np.abs(x) > 1e-4]), 99) * .4; x = np.pad(x, 4800); ph = [[a + .1, b + .1] for a, b in ph]
    y, t, f0, v = V.throat(band(x, 50), ph, p); f = np.where(v, f0, 0); T = np.arange(len(y)) / SR; vv = np.interp(T, t, gaussian_filter1d(v.astype(float), 2.)); own = psola(y, t, f0, v) if v.sum() > 6 else y; w = (own * p.get('own', .3) + band(own, 1400, None, 2, True) * p.get('diction', 0)) * (1 if v.sum() > 6 else 1.4); lv = rms(own[np.abs(own) > .01 * np.max(np.abs(own))]); al = {**c['air'], **l.get('air', {})}
    if v.sum() > 6:
        for d in c['drives']:                               # his drive, or two of them on one shaft
            m = larynx(own, t, f * d.get('gear', 1), d, al, seed); m = band(m, d.get('lo'), d.get('hi'), 2, True); w += m / rms(m) * rms(own) * db(d['db'] + l.get('drive', 0)) * (vv if d.get('voiced') else 1)
    if c.get('dull'): h = band(w, 4500, None, 1); w = w - c['dull'] * h
    if c.get('mouth'):                                      # a fixed grille: what every word has to go through
        for a, g, q in c['mouth']: w = B.peak(w, a, g, q)
    if c.get('wobble'): r = c['wobble']; w = w * (1 + r[1] * np.sin(2 * np.pi * r[0] * T + 1.3 * np.sin(2 * np.pi * .7 * T)))
    n = len(w) + int((lead + tail) * SR); z = np.zeros(n); put(z, w, lead - .1); ph = [[a - .1 + lead, b - .1 + lead] for a, b in ph]; T = np.arange(n) / SR; vz = np.zeros(n); put(vz, vv, lead - .1); lv = rms(np.concatenate([z[int(a * SR):int(b * SR)] for a, b in ph])); e = B.env(z, .04, .18); e = np.clip(e / (np.percentile(e[e > .05 * e.max()], 90) + 1e-9), 0, 1.2)
    if c.get('spring'): w = fftconvolve(z, spring_ir(c['spring']))[:n]; z = z + w / rms(w) * rms(z) * db(c['spring']['db'])
    if c.get('ring'): q = c['ring']; w = fftconvolve(band(z * (vz if q.get('voiced', 1) else 1), q.get('lo', 60), q.get('hi', 4000)), modes_ir(q['modes'], q['s']))[:n]; z = z + w / rms(w) * rms(z) * db(q['db'])
    if c.get('chest'): z = B.chest(z, c['chest'], c['chest'].get('rattle', 0))
    a0, b0 = ph[0][0], ph[-1][1]; r = np.random.default_rng(seed); off = set(l.get('without', []))
    for k, q in enumerate(c['noises'] + l.get('noises', [])):
        if q.get('id') in off or r.random() > q.get('chance', 1): continue
        nm = q['name'] if isinstance(q['name'], str) else q['name'][int(r.integers(len(q['name'])))]; g = lv * db(q['db'])
        if q['when'] == 'under':                            # runs while he speaks, takes the load of every word, settles after it
            s = under(nm, q.get('at', [.1, None]), n, seed + k, q.get('turn', 1) * (1 + q.get('sag', 0) * e - q.get('stop', .2) * np.clip((T - b0) / q.get('settle', .3), 0, 1) ** 1.3 + .015 * np.repeat(gaussian_filter1d(r.standard_normal(n // 480 + 1), 12) * 6, 480)[:n])); s = band(s, q.get('lo'), q.get('hi')); w = np.clip((T - a0 + q.get('early', .1)) / .09, 0, 1) * np.clip((b0 + q.get('settle', .3) - T) / q.get('settle', .3), 0, 1) ** 1.5; put(z, s / rms(s) * g * w * (q.get('idle', .5) + (1 - q.get('idle', .5)) * e), 0); continue
        o = V.onset(nm) if q.get('strike', 1) else q.get('from', 0); s = rec(nm, o, o + q['s'] * r.uniform(.7, 1.3)); tn = q.get('turn', 1) * (1 + q.get('vary', .12) * r.uniform(-1, 1)); g *= db(r.uniform(-3, 1.5)); q = {**q, 'late': q.get('late', 0) + r.uniform(0, .04)} if 'late' in q else q
        if tn != 1: s = np.interp(np.arange(int(len(s) / tn)) * tn, np.arange(len(s)), s)
        s = band(fade(s, .001 if q.get('strike', 1) else min(.08, q['s'] / 3), q['s'] * q.get('out', .5)), q.get('lo'), q.get('hi')); s = s / (np.sqrt(np.mean(np.sort(s ** 2)[-max(1, int(.25 * len(s))):])) + 1e-9); d = len(s) / SR
        if q['when'] == 'before' and lead >= .08: put(z, s * g, max(0, a0 - min(q.get('ahead', d * .8), a0)))
        if q['when'] == 'after': put(z, s * g, b0 + q.get('late', -.05))
        if q['when'] == 'between': [put(z, s * g, b + q.get('late', 0)) for (a, b), (c_, _) in zip(ph, ph[1:]) if c_ - b > q.get('gap', .25)]
        if q['when'] == 'word':                             # small parts that move with the words
            for w in words:
                if r.random() < q.get('each', .6): put(z, s * g * db(r.uniform(-3, 1)), max(0, w[1] + lead - .02))
    if c.get('room'): w = fftconvolve(z, room_ir(c['room']))[:n]; z = z + w / rms(w) * rms(z) * db(c['room']['db'])
    y = V.polish(z, l.get('lufs', c['lufs']), c['tone']); y = B.limit(y, db(-2.4)); y *= db(min(0, -1.9 - V.tp(y))); return fade(y, .002, min(.15, tail * .6)), ph, [[w[0], w[1] + lead, w[2] + lead] for w in words], lead
