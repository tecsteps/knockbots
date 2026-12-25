"""Offline editing tools for the world sounds: numpy arrays (samples, 2) at 48 kHz.

Every function starts from a recording. The only generated signals here are fades,
filters and the random order in which recorded pieces are laid out.
"""
import hashlib, json, os
import numpy as np, soundfile as sf, pyloudnorm
from scipy import signal
SR = 48000
HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(HERE, '../../library')
USED = {}                                   # clip -> recordings that went into it
_log = None


def sec(x): return len(x) / SR
def amp(db): return 10 ** (db / 20)
def rng(key): return np.random.default_rng(int(hashlib.sha256(str(key).encode()).hexdigest()[:8], 16))


def start(name):
    """From here to save() every recording that is loaded or taken from a Shared belongs to clip `name`."""
    global _log; _log = USED[name] = []


class Shared:
    """Prepared material that several clips use: made once, but credited to every clip that takes it."""
    def __init__(self, make): self.make = make; self.x = None
    def __call__(self):
        global _log; keep = _log
        if self.x is None: _log = self.src = []; self.x = self.make(); _log = keep
        if _log is not None: _log += [p for p in self.src if p not in _log]
        return self.x


def load(p, a=0.0, b=None, mono=False):
    """'ambience/x_01' from the library, 'src/x' from sources/ of this folder. a, b in seconds."""
    f = os.path.join(HERE, 'sources', p[4:]) if p.startswith('src/') else os.path.join(LIB, p)
    x, sr = sf.read(f + '.flac', always_2d=True, dtype='float64')
    if sr != SR: x = signal.resample_poly(x, SR, sr)
    x = x[int(a * SR):None if b is None else int(b * SR)]
    if _log is not None and p not in _log: _log.append(p)
    if x.shape[1] == 1: x = np.repeat(x, 2, 1)
    return np.repeat(x.mean(1, keepdims=True), 2, 1) if mono else x[:, :2].copy()


def _sos(x, *a, **k): return signal.sosfilt(signal.butter(*a, fs=SR, output='sos', **k), x, axis=0)
def hp(x, f, n=2): return _sos(x, n, f, 'highpass')
def lp(x, f, n=2): return _sos(x, n, min(f, 23000), 'lowpass')
def bp(x, a, b, n=2): return lp(hp(x, a, n), b, n)


def bell(x, f, db, q=1.0):
    """Peaking equaliser."""
    A, w = 10 ** (db / 40), 2 * np.pi * f / SR; al = np.sin(w) / (2 * q)
    b = np.array([1 + al * A, -2 * np.cos(w), 1 - al * A]); a = np.array([1 + al / A, -2 * np.cos(w), 1 - al / A])
    return signal.lfilter(b / a[0], a / a[0], x, axis=0)


def shelf(x, f, db, high=True):
    """First-order shelf from a complementary split."""
    low = signal.sosfilt(signal.butter(1, f, fs=SR, output='sos'), x, axis=0); high_ = x - low
    return low + high_ * amp(db) if high else low * amp(db) + high_


def speed(x, st):
    """Tape speed: pitch and time together, in semitones."""
    if not st: return x
    n = int(len(x) / 2 ** (st / 12)); up = np.linspace(0, len(x) - 1, n)
    if st > 0: x = lp(x, 0.45 * SR / 2 ** (st / 12), 8)
    i = np.clip(up.astype(int), 1, len(x) - 3); t = (up - i)[:, None]; a, b, c, d = x[i - 1], x[i], x[i + 1], x[i + 2]
    return b + 0.5 * t * (c - a + t * (2 * a - 5 * b + 4 * c - d + t * (3 * (b - c) + d - a)))


def fade(x, i=0.005, o=0.02):
    x = x.copy(); n, m = min(len(x), int(i * SR)), min(len(x), int(o * SR))
    if n: x[:n] *= (np.sin(np.linspace(0, np.pi / 2, n)) ** 2)[:, None]
    if m: x[-m:] *= (np.cos(np.linspace(0, np.pi / 2, m)) ** 2)[:, None]
    return x


def pan(x, p):
    """Constant power, -1..1, of the mono sum."""
    m = x.mean(1); a = (p + 1) * np.pi / 4
    return np.stack([m * np.cos(a), m * np.sin(a)], 1) * np.sqrt(2)


def width(x, w, below=120):
    """Side level; the bass stays in the middle."""
    m, s = x.mean(1, keepdims=True), (x[:, :1] - x[:, 1:]) / 2; s = hp(s, below, 1) * w
    return np.concatenate([m + s, m - s], 1)


def lufs(x):
    y = x if len(x) > 0.45 * SR else np.concatenate([x, np.zeros((int(0.45 * SR) - len(x), x.shape[1]))])
    return pyloudnorm.Meter(SR, block_size=0.4).integrated_loudness(y)
def peak(x): return 20 * np.log10(np.abs(signal.resample_poly(x, 4, 1, axis=0)).max() + 1e-9)
def loud(x, target): return x * amp(target - lufs(x))
def norm(x, db=-3): return x * amp(db - peak(x))


def calm(x, over=6, most=12, floor=60):
    """Lowers steady tones that stand more than `over` dB out of their surroundings (a third of an octave), by at most `most` dB:
    a motor may hum, but a single whistle under a whole fight tires the ear."""
    f, P = signal.welch(x.mean(1), SR, nperseg=16384); L = 10 * np.log10(P + 1e-20); g = np.zeros(len(f))
    for i in np.nonzero((f > floor) & (f < 12000))[0]:
        a, b = np.searchsorted(f, [f[i] * .89, f[i] * 1.12]); g[i] = -min(most, max(0, L[i] - np.median(L[a:max(b, a + 5)]) - over))
    g = np.minimum(g, np.minimum(np.roll(g, 1), np.roll(g, -1))); h = signal.firwin2(8191, f / f[-1], amp(g))
    return np.stack([signal.fftconvolve(x[:, c], h, 'same') for c in (0, 1)], 1)


def tonal(x, over=9, attack=0.08):
    """Keeps the ringing partials of a struck bell and drops the place around it: a mask from the recording's own spectrum
    after the strike. The first `attack` seconds stay complete, above the lowest partial."""
    N, hop = 8192, 1024; pad = np.concatenate([np.zeros((N, 2)), x, np.zeros((N, 2))]); f, t, X = signal.stft(pad.T, SR, 'hann', N, N - hop); P = (np.abs(X[:, :, (t > .35 + N / SR) & (t < 2 + N / SR)]) ** 2).mean((0, 2)); m = np.zeros(len(f))
    for i in range(8, len(f) - 8):
        w = P[max(0, i - 30):i + 31]; m[i] = P[i] > np.median(w) * 10 ** (over / 10)
    m = np.convolve(m, [.5, 1, 1, 1, .5], 'same').clip(0, 1); _, y = signal.istft(X * m[None, :, None], SR, 'hann', N, N - hop); y = y.T[N:N + len(x)]; first = f[np.argmax(P * m)]
    n = int(attack * SR); w = np.ones(len(x)); w[n:] = np.exp(-(np.arange(len(x) - n)) / (.05 * SR)); return y + (hp(x, first * .8, 4) - y) * w[:, None]


def stretch(x, dur, key='s', piece=None, fadet=1.2):
    """A longer steady bed from one steady recording: overlapping passages in changing order,
    never the same start twice in a row. Correlation-free, so equal-power fades."""
    r, L = rng(key), len(x); piece = int((piece or min(6.0, 0.6 * sec(x))) * SR); f = int(fadet * SR); n = int(dur * SR)
    out = np.zeros((n + piece, x.shape[1])); at, last = 0, -L; w = np.ones(piece); t = np.linspace(0, np.pi / 2, f); w[:f] = np.sin(t); w[-f:] = np.cos(t)
    while at < n:
        for _ in range(30):
            s = int(r.integers(0, max(1, L - piece)))
            if abs(s - last) > 0.15 * L: break
        last = s; out[at:at + piece] += x[s:s + piece] * w[:len(x[s:s + piece]), None]; at += piece - f
    return out[f:n + f] if len(out) >= n + f else out[:n]


def duo(x, dur, key):
    """Stereo from a mono recording of a texture: two independent layouts, left and right."""
    return np.concatenate([stretch(x, dur, key + 'L')[:, :1], stretch(x, dur, key + 'R')[:, :1]], 1)


def ride(x, amount=0.7, win=0.8, limit=9):
    """Evens out slow level changes, so that a bed neither swells nor drops when it repeats."""
    e = np.sqrt(signal.fftconvolve((x ** 2).mean(1), np.hanning(int(win * SR)) / np.hanning(int(win * SR)).sum(), 'same').clip(1e-12))
    g = (np.median(e) / e) ** amount
    return x * np.clip(g, amp(-limit), amp(limit))[:, None]


def tame(x, over=10, rel=0.08):
    """Turns down short events that stick out more than `over` dB from the texture."""
    m = np.abs(x).max(1); h = 240; n = len(m) // h; e = m[:n * h].reshape(n, h).max(1); med = np.median(e) + 1e-9
    g = np.minimum(1, amp(over) * med / (e + 1e-9)); g = np.minimum(np.minimum(np.roll(g, 1), g), np.roll(g, -1))
    a = np.exp(-h / SR / rel)
    for i in range(1, n): g[i] = min(g[i], 1 - (1 - g[i - 1]) * a)
    return x * np.interp(np.arange(len(x)), np.arange(n) * h + h / 2, g)[:, None]


def splice(x, parts, xf=.9):
    """Passages [(a, b)] of one recording joined with equal-power fades."""
    f = int(xf * SR); t = np.linspace(0, np.pi / 2, f)[:, None]; out = x[int(parts[0][0] * SR):int(parts[0][1] * SR)].copy()
    for a, b in parts[1:]: y = x[int(a * SR):int(b * SR)].copy(); y[:f] = y[:f] * np.sin(t) + out[-f:] * np.cos(t); out = np.concatenate([out[:-f], y])
    return out


def settle(x, over=7, rel=.18, edges=(250, 700, 1500, 3200, 6500)):
    """tame() in six bands: calls, croaks and knocks that would give a loop away sink into the texture they stand in."""
    out, rest = 0, x
    for f in edges: low = signal.sosfiltfilt(signal.butter(2, f, fs=SR, output='sos'), rest, axis=0); out = out + tame(low, over, rel); rest = rest - low
    return out + tame(rest, over, rel)


def hush(x, lo=900, hi=9000, over=2.5, win=5.):
    """Calls and rattles sink into the chorus they rise from: between `lo` and `hi` Hz no narrow band may be more than `over` dB louder than its
    own median over `win` seconds. What stays is the part of a recording that has no beginning and no end, so its return cannot be noticed."""
    from scipy.ndimage import median_filter
    f, _, S = signal.stft(x.T, SR, 'hann', 2048, 1536); k = (f >= lo) & (f <= hi); a = np.sqrt((np.abs(S[:, k]) ** 2).mean(0)); n = a.shape[1]; j = np.arange(0, n, 8)
    m = median_filter(np.stack([a[:, i:i + 8].mean(1) for i in j], 1), (3, int(win * SR / 512 / 8) | 1), mode='nearest'); i = np.minimum(np.arange(n) // 8, len(j) - 1)
    S[:, k] *= np.minimum(1, m[:, i] * amp(over) * 1.2 / (a + 1e-12)); return signal.istft(S, SR, 'hann', 2048, 1536)[1].T[:len(x)]


def even(x, win=1.5, most=12):
    """A texture without a story: in every half octave the slow level is held at its median, so that no swell, knock or change of passage can be
    recognised when a bed is heard again. The fine grain of the recording is untouched."""
    from scipy.ndimage import gaussian_filter1d, median_filter
    f, _, S = signal.stft(x.T, SR, 'hann', 4096, 3072); P = (np.abs(S) ** 2).mean(0); e = [0] + list(45 * 2 ** (np.arange(18) / 2)) + [f[-1] + 1]; g = np.ones_like(P); c = []
    for a, b in zip(e, e[1:]):
        k = (f >= a) & (f < b)
        if k.any(): v = 10 * np.log10(P[k].mean(0) + 1e-20); v = gaussian_filter1d(np.minimum(v, median_filter(v, 95, mode='nearest') + 6), win * SR / 1024 / 2.5, mode='nearest'); c.append((np.sqrt(max(a, 20) * b), np.clip(np.median(v) - v, -most, most)))
    G = np.stack([v for _, v in c]); x0 = np.log([q for q, _ in c]); y0 = np.log(np.maximum(f, 20)); i = np.clip(np.searchsorted(x0, y0) - 1, 0, len(x0) - 2); t = np.clip((y0 - x0[i]) / (x0[i + 1] - x0[i]), 0, 1)[:, None]
    return signal.istft(S * amp(G[i] * (1 - t) + G[i + 1] * t), SR, 'hann', 4096, 3072)[1].T[:len(x)]


def spin(x, up, run, down, lo=.35):
    """A motor recording started and stopped: playback speed and level climb in `up` s, hold for `run` s and fall in `down` s."""
    n = int((up + run + down) * SR); t = np.arange(n) / SR; v = np.interp(t, [0, up, up + run, up + run + down], [lo, 1, 1, lo * .8]); s = np.sin(np.pi / 2 * (v - lo * .8) / (1 - lo * .8)); p = np.cumsum(v) % (len(x) - 3)
    i = p.astype(int); f = (p - i)[:, None]; y = x[i] * (1 - f) + x[i + 1] * f; return y * (np.interp(t, [0, up, up + run, up + run + down], [.05, 1, 1, .02]) * (.4 + .6 * s))[:, None]


def dull(x, over=7, most=14):
    """Turns down ringing partials of a hit, minimum phase: the attack stays where it is."""
    from rooms import excess
    n = len(x); y = np.concatenate([x, np.zeros((max(0, 32768 - n), 2))])
    for _ in range(2):
        f, d = excess(y); N = 2 * (len(f) - 1); g = np.where((f > 250) & (f < 14000), -np.clip(d - over, 0, most), 0) * np.log(10) / 20; c = np.fft.irfft(g, N); c[1:N // 2] *= 2; c[N // 2 + 1:] = 0; h = np.fft.irfft(np.exp(np.fft.rfft(c)), N)
        y = np.stack([signal.fftconvolve(y[:, k], h)[:len(y)] for k in (0, 1)], 1)
    return y[:n]


def conv(x, ir, wet=1.0, dry=0.0, tail=None):
    n = len(x) + len(ir) if tail is None else min(len(x) + len(ir), len(x) + int(tail * SR))
    y = np.stack([signal.fftconvolve(x[:, c], ir[:, c]) for c in (0, 1)], 1)[:n]; y = np.concatenate([y, np.zeros((max(0, n - len(y)), 2))])
    y *= wet / np.sqrt((ir ** 2).sum(0).mean()); y[:len(x)] += dry * x
    return y


def far(x, metres, ir=None, wet=1.0):
    """Air and distance: treble loss that grows with the way, more room than direct sound."""
    y = lp(x, max(900, 16000 / (1 + metres / 14)), 1); y = lp(y, max(1500, 20000 / (1 + metres / 30)), 1)
    return y if ir is None else conv(y, ir, wet, max(0.12, 1 - metres / 60))


def mix(parts, dur=None):
    """[(seconds, array, dB)]"""
    n = int(dur * SR) if dur else max(int(t * SR) + len(x) for t, x, _ in parts); out = np.zeros((n, 2))
    for t, x, g in parts:
        i = int(round(t * SR)); m = min(len(x), n - i)
        if m > 0: out[i:i + m] += x[:m] * amp(g)
    return out


def scatter(takes, dur, per_s, key, gain=(-8, 0), pitch=(-2, 2), spread=0.8, wrap=True):
    """Recorded single events at random moments; the end wraps to the start for loops."""
    r = rng(key); n = int(dur * SR); out = np.zeros((n, 2)); last = -1
    for _ in range(max(1, r.poisson(per_s * dur))):
        k = int(r.integers(len(takes)))
        if k == last and len(takes) > 1: k = (k + 1) % len(takes)
        last = k; x = pan(speed(takes[k], r.uniform(*pitch)), r.uniform(-spread, spread)) * amp(r.uniform(*gain)); at = int(r.integers(n)); m = min(len(x), n - at)
        out[at:at + m] += x[:m]
        if wrap and m < len(x): k2 = min(len(x) - m, n); out[:k2] += x[m:m + k2]
    return out


def events(x, floor=9, gap=0.08, length=0.6, lead=0.003):
    """Cuts single events (drips, clicks) out of a recording: onset, own decay, fades."""
    e = np.sqrt(signal.fftconvolve((x ** 2).mean(1), np.ones(96) / 96, 'same').clip(0)) + 1e-9; h = 48; e = e[::h]; med = signal.medfilt(e, 401) + 1e-9
    hot = e > med * amp(floor); out, i = [], 0
    while i < len(e):
        if hot[i]:
            s = max(0, i * h - int(lead * SR)); j = i + 1
            while j < min(len(e), i + int(length * SR / h)) and (e[j] > med[j] * 1.4 or j - i < 20): j += 1
            out.append(fade(x[s:j * h], 0.001, min(0.05, (j - i) * h / SR / 3))); i = j + int(gap * SR / h)
        else: i += 1
    return out


def seam(x, xf=1.5):
    """What the runtime will do with a loop, as a check: end laid over start, played twice."""
    n = int(xf * SR); t = np.linspace(0, np.pi / 2, n)[:, None]; y = x[:len(x) - n].copy(); y[:n] = x[:n] * np.sin(t) + x[-n:] * np.cos(t)
    return np.concatenate([y, y])


def save(name, x, mono=False, bits='PCM_16'):
    f = os.path.join(HERE, 'content/clips/world', name + '.flac'); os.makedirs(os.path.dirname(f), exist_ok=True)
    p = np.abs(x).max()
    if p > 0.97: x = x * 0.97 / p
    if mono: x = x.mean(1, keepdims=True)
    d = rng('dither' + name); x = x + (d.random(x.shape) - d.random(x.shape)) / 32768
    sf.write(f, x, SR, subtype=bits); global _log
    if not _log: raise SystemExit(f'{name}: no recording is credited for it')
    _log = None; return f


def breathe(x, depth, key, above=0, period=(6, 11)):
    """Lulls: what lies above `above` Hz sinks by up to `depth` dB and comes back, every few seconds and never evenly, as a chorus of insects or
    a stream in the wind does. Rides the recording's own level, adds nothing."""
    r = rng(key); n = len(x); t, v, k = [0.], [r.uniform(-.4, 0)], 1
    while t[-1] < sec(x): t.append(t[-1] + r.uniform(*period) / 2); v.append(-r.uniform(.6, 1) if k % 2 else -r.uniform(0, .25)); k += 1
    from scipy.interpolate import PchipInterpolator
    g = amp(depth * PchipInterpolator(t, v)(np.minimum(np.arange(n) / SR, t[-1])))[:, None]
    if not above: return x * g
    low = signal.sosfiltfilt(signal.butter(2, above, fs=SR, output='sos'), x, axis=0); return low + (x - low) * g


def strike(x, lead=.0003, reach=.12, under=14):
    """Starts a recorded blow at its contact: what comes before the first sample within `under` dB of the peak of the first `reach` seconds after the onset is cut off."""
    m = np.abs(hp(x, 60)).max(1); k = int(np.argmax(m > m.max() * .1)); top = m[k:k + int(reach * SR)].max(); i = k + int(np.argmax(m[k:] > top * amp(-under))); return fade(x[max(0, i - int(lead * SR)):], lead, 0)
