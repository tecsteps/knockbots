"""Signal processing for the music renderer: filters, dynamics, reverb, delay, amplifier, synthesiser."""
import numpy as np, numba as nb
from scipy import signal
from scipy.ndimage import minimum_filter1d
SR = 48000
db = lambda x: 10 ** (np.asarray(x) / 20)
def biquad(kind, f, g=0., q=.707):
    f = min(f, 22000); A = 10 ** (g / 40); w = 2 * np.pi * f / SR; c, s = np.cos(w), np.sin(w); al = s / (2 * q)
    if kind == 'peak': b = [1 + al * A, -2 * c, 1 - al * A]; a = [1 + al / A, -2 * c, 1 - al / A]
    elif kind in ('ls', 'hs'):
        k = 2 * np.sqrt(A) * al; t = 1 if kind == 'ls' else -1
        b = [A * ((A + 1) - t * (A - 1) * c + k), t * 2 * A * ((A - 1) - t * (A + 1) * c), A * ((A + 1) - t * (A - 1) * c - k)]; a = [(A + 1) + t * (A - 1) * c + k, -t * 2 * ((A - 1) + t * (A + 1) * c), (A + 1) + t * (A - 1) * c - k]
    elif kind == 'hp': b = [(1 + c) / 2, -(1 + c), (1 + c) / 2]; a = [1 + al, -2 * c, 1 - al]
    elif kind == 'lp': b = [(1 - c) / 2, 1 - c, (1 - c) / 2]; a = [1 + al, -2 * c, 1 - al]
    return np.array([b + a]) / a[0]
def eq(x, bands): return signal.sosfilt(np.concatenate([biquad(*b) for b in bands]), x, axis=0).astype('f4') if bands else x

@nb.njit(cache=True, fastmath=True)
def _env(level, at, rt):
    out = np.empty_like(level); e = 0.
    for i in range(len(level)):
        v = level[i]; c = at if v > e else rt; e += (v - e) * c; out[i] = e
    return out
def comp(x, thr=-18, ratio=3, attack=.01, release=.12, makeup=0, mix=1, key=None, knee=6):
    k = np.abs(x if key is None else key).max(1).astype('f8'); lv = 20 * np.log10(k + 1e-7); o = lv - thr
    gr = np.where(o < -knee / 2, 0, np.where(o > knee / 2, o, (o + knee / 2) ** 2 / (2 * knee))) * (1 - 1 / ratio)
    g = db(-_env(gr, 1 - np.exp(-1 / (attack * SR)), 1 - np.exp(-1 / (release * SR))) + makeup); return (x * (mix * g + 1 - mix)[:, None]).astype('f4')
def sat(x, drive=6, mix=1, bias=0.):
    d = db(drive); u = signal.resample_poly(x, 2, 1, axis=0); y = (np.tanh(u * d + bias) - np.tanh(bias)) / d ** .8; y = signal.resample_poly(y, 1, 2, axis=0)[:len(x)]; return (mix * y + (1 - mix) * x).astype('f4')
def amp(x, drive=24, tone=0, tight=110):
    """Guitar amplifier: treble-heavy input, two clipping stages at 4x rate, closed loudspeaker cabinet with its presence peak and steep roll-off."""
    y = eq(x, [('hp', tight, 0, .7), ('peak', 1600, 7, .5), ('ls', 250, -4)]); u = signal.resample_poly(y, 4, 1, axis=0); u = np.tanh(u * db(drive) + .15) - np.tanh(.15); u = signal.sosfilt(signal.butter(1, [70, 9000], 'bandpass', fs=SR * 4, output='sos'), u, axis=0); u = np.tanh(u * 1.7 + .05) - np.tanh(.05)
    y = signal.resample_poly(u, 1, 4, axis=0)[:len(x)]
    return eq(y, [('hp', 75, 0, .9), ('peak', 115, 3, 1.2), ('peak', 420, -6, .8), ('peak', 1100, -1.5, 1), ('peak', 2700, 5 + tone, 1.1), ('peak', 4300, 4 + tone, 1.8), ('lp', 6300, 0, .95), ('lp', 7000, 0, .8), ('lp', 11000, 0, .7)]) * .3
def width(x, w):
    m, s = (x[:, 0] + x[:, 1]) / 2, (x[:, 0] - x[:, 1]) / 2 * w; return np.stack([m + s, m - s], 1).astype('f4')
def pan(x, p):
    if not p: return x
    a = (p + 1) * np.pi / 4; return (x * np.array([np.cos(a), np.sin(a)]) * np.sqrt(2)).astype('f4')
def ir(rt=2.2, pre=.02, dark=1., size=1., early=.5, seed=1):
    """Room response: early reflections and a diffuse stereo tail whose decay depends on frequency."""
    r = np.random.default_rng(seed); n = int((rt * 1.3 + .1) * SR); t = np.arange(n) / SR; out = np.zeros((n, 2)); edges = [0, 90, 180, 355, 710, 1400, 2800, 5600, 11200, 24000]; k = np.array([.8, 1.05, 1.1, 1.05, 1, .88, .66, .44, .26]) ** dark; lvl = np.array([.35, .7, .9, 1, 1, .9, .7, .48, .22])
    for c in range(2):
        N = np.fft.rfft(r.standard_normal(n)); f = np.fft.rfftfreq(n, 1 / SR)
        for i in range(9): out[:, c] += np.fft.irfft(N * ((f >= edges[i]) & (f < edges[i + 1])), n) * lvl[i] * 10 ** (-3 * t / (rt * k[i]))
    out *= (1 - np.exp(-t / (.012 * size)))[:, None]; out /= np.sqrt((out ** 2).sum() / 2)
    er = np.zeros((n, 2))
    for i in range(16): d = (.006 + .075 * (i / 16) ** 1.2 * r.uniform(.8, 1.2)) * size; p = r.uniform(-1, 1); er[int(d * SR)] += np.array([1 - p, 1 + p]) / 2 * .8 ** i * r.choice([-1, 1])
    er = signal.sosfilt(biquad('lp', 6500), er, axis=0); er /= np.sqrt((er ** 2).sum() / 2); h = out * np.sqrt(1 - early ** 2) + er * early
    return np.concatenate([np.zeros((int(pre * SR), 2)), h]).astype('f4') * .5 ** .5
def conv(x, h): return np.stack([signal.oaconvolve(x[:, c], h[:, c])[:len(x)] for c in (0, 1)], 1).astype('f4')
def delay(x, time, fb=.35, lp=3200, hp=250, cross=True, n=7):
    y = np.zeros_like(x); d = int(time * SR); s = eq(x, [('hp', hp), ('lp', lp)]); s = np.repeat(s.mean(1, keepdims=True), 2, 1) if cross else s
    for i in range(1, n + 1):
        if d * i >= len(x): break
        y[d * i:] += s[:-d * i] * (fb ** (i - 1)) * (np.array([1, .25]) if i % 2 else np.array([.25, 1]) if cross else 1); s = eq(s, [('lp', lp)])
    return y
@nb.njit(cache=True, fastmath=True)
def _sinc_table():
    P, T = 512, 16; t = np.zeros((P + 1, T), np.float32)
    for p in range(P + 1):
        s = 0.
        for k in range(T):
            x = k - 7 - p / P; w = .5 + .5 * np.cos(np.pi * x / 8.2) if abs(x) < 8.2 else 0.; t[p, k] = (1. if abs(x) < 1e-9 else np.sin(np.pi * x) / (np.pi * x)) * w; s += t[p, k]
        for k in range(T): t[p, k] /= s
    return t
TABLE = _sinc_table()
@nb.njit(cache=True, fastmath=True)
def resample(data, a, n, ratio, tab, out):
    p = 0.; N = len(out)
    for i in range(N):
        j = int(p); f = int((p - j) * 512 + .5)
        if j + 9 >= n: return i
        for c in range(2):
            s = np.float32(0)
            for k in range(16):
                q = j + k - 7
                if q >= 0: s += data[a + q, c] * tab[f, k]
            out[i, c] = s
        p += ratio[i]
    return N
@nb.njit(cache=True, fastmath=True)
def _saw(freq, phase, cut, res, drive):
    """Band-limited detuned saws into a four-pole ladder filter."""
    n = freq.shape[1]; v = freq.shape[0]; out = np.zeros(n); s = np.zeros(4); y = 0.
    for i in range(n):
        x = 0.
        for k in range(v):
            dt = freq[k, i] / SR; phase[k] += dt
            if phase[k] >= 1: phase[k] -= 1
            t = phase[k]; o = 2 * t - 1
            if t < dt: u = t / dt; o -= u + u - u * u - 1
            elif t > 1 - dt: u = (t - 1) / dt; o -= u * u + u + u + 1
            x += o
        g = 1 - np.exp(-2 * np.pi * cut[i] / SR); y = np.tanh(drive * x / v ** .5 - res * s[3])
        s[0] += g * (y - s[0]); s[1] += g * (s[0] - s[1]); s[2] += g * (s[1] - s[2]); s[3] += g * (s[2] - s[3]); out[i] = s[3]
    return out
def synth(midi, sec, cut=(300, 1800, .18), res=.6, detune=7, voices=3, sub=.6, a=.004, r=.08, rng=None, drive=1.):
    n = int((sec + r * 5) * SR); t = np.arange(n) / SR; f = 440 * 2 ** ((midi - 69) / 12); o = np.linspace(-1, 1, voices) * detune if voices > 1 else np.zeros(1); chans = []
    for c in range(2):
        fr = np.stack([f * 2 ** ((d + 1.5 * np.sin(2 * np.pi * (.3 + .1 * i) * t + i + c)) / 1200) * np.ones(n) for i, d in enumerate(o * (1 if c else -1))]); ct = cut[0] + (cut[1] - cut[0]) * np.exp(-t / cut[2]); chans.append(_saw(fr, rng.random(voices), ct, res, drive))
    x = np.stack(chans, 1) + sub * np.sin(2 * np.pi * f * t)[:, None]; e = np.minimum(1, t / a) * np.where(t < sec, 1, np.exp(-(t - sec) / r)); return (x * e[:, None] * .4).astype('f4')
def limit(x, ceiling=-1.2, look=.004, release=.12):
    """Gain curve of a look-ahead true-peak limiter."""
    p = np.abs(signal.resample_poly(x, 4, 1, axis=0)).max(1)[:len(x) * 4].reshape(-1, 4).max(1); g = np.minimum(1, db(ceiling) / np.maximum(p, 1e-9)); w = int(look * SR) | 1; g = minimum_filter1d(g, 2 * w + 1); g = 1 - _env(1 - g, 1., 1 - np.exp(-1 / (release * SR))); h = np.hanning(w + 2)[1:-1]; return np.minimum(1, signal.fftconvolve(np.pad(g, w, mode='edge'), h / h.sum(), 'same')[w:-w]).astype('f4')

def cab(x, bright=0.):
    """Speaker and microphone: the closed low resonance, the hollow middle and the steep end of a twelve inch cone"""
    return eq(x, [('hp', 75), ('peak', 115, 3, 1.2), ('peak', 420, -3, .9), ('peak', 950, -4.5, .8), ('peak', 1700, -3, 1.), ('peak', 2700, 1.5 + bright, 1.4), ('lp', 4600), ('lp', 5600)])
def tremolo(x, rate, depth=.35):
    """Amplifier tremolo, slightly different phase left and right"""
    t = np.arange(len(x)) / SR; a = np.stack([1 - depth * (.5 + .5 * np.sin(2 * np.pi * rate * t + p)) for p in (0, .5)], 1); return (x * a).astype('f4')
