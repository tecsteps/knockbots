"""Editing bench for impact sounds: cut, resize, damp, equalise and mix recordings.

Everything starts from a file of ../../library or of ../sources ("x/...", see extra.py). The only calculated resonances are plates
(`plate`), and they are always struck by a recording, never by an oscillator.
"""
import json, os
from fractions import Fraction
from functools import lru_cache
import numpy as np, soundfile as sf
from scipy import signal
from scipy.ndimage import minimum_filter1d

SR = 48000
HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.abspath(os.path.join(HERE, '../../../library'))
INDEX = {f['path'][:-5]: f for f in json.load(open(os.path.join(LIB, 'library.json')))['files']}
USED = set()                                       # library files touched since the last reset


OWN = os.path.abspath(os.path.join(HERE, '../sources'))
SOURCES = json.load(open(os.path.join(LIB, 'library.json')))['sources']
EXTRA = json.load(open(os.path.join(OWN, 'sources.json')))
# Freesound authors can change or delete a page, so the dump the metadata comes from is not enough: the page itself must say CC0.
PAGES = json.load(open(os.path.join(OWN, 'pages.json')))['pages']


def record(name): return EXTRA[name] if name[:2] == 'x/' else SOURCES[INDEX[name]['source']]
def allowed(name): r = record(name); return r['license'] == 'CC0-1.0' and ('freesound.org' not in r['url'] or PAGES.get(r['url']) == 'CC0-1.0')


@lru_cache(96)
def _read(name):
    """Only recordings that are CC0 in their metadata and on their own page; the Public Domain Mark is not enough."""
    assert allowed(name), f'{name}: licence not confirmed, {record(name)["url"]}'
    x, sr = sf.read(os.path.join(OWN, name[2:] + '.flac') if name[:2] == 'x/' else os.path.join(LIB, name + '.flac'), dtype='float64', always_2d=True)
    assert sr == SR, name
    return x.mean(1)


def src(name, start=None, dur=None):
    """A recording as an array. Without `start` it begins 0.5 ms before the strike."""
    USED.add(name)
    x = _read(name)
    if start is None:
        start = 0.0 if name[:2] == 'x/' else max(0.0, (INDEX[name]['measured'].get('contact_s') or 0) - .0005)
    a = int(start * SR)
    b = len(x) if dur is None else min(len(x), a + int(dur * SR))
    y = x[a:b].copy()
    if dur is not None and b < len(x):
        y = fade(y, 0, min(.03, dur / 3))
    return y / (np.abs(y).max() + 1e-12)


def strike(name, t=0.0, dur=.6):
    """One blow near second t of a long recording, cut 0.5 ms before it."""
    USED.add(name); x = _read(name); a = max(0, int((t - .03) * SR)); w = np.abs(hp(x[a:a + int(.16 * SR)], 120))
    k = a + int(np.argmax(w > .2 * w.max())); y = x[max(0, k - 24):k + int(dur * SR)].copy(); return fade(y, .0003, min(.06, dur / 3)) / (np.abs(y).max() + 1e-12)


def piece(name, r, dur, lo=0.0, hi=None):
    """`dur` seconds from a random place between lo and hi of a steady recording: no two takes share a tail."""
    n = len(_read(name)) / SR; hi = min(hi or n, n); s = r.uniform(lo, max(lo, hi - dur)); return src(name, s, dur)


def fade(x, a=0.0, b=0.0, curve=1.0):
    x = x.copy(); i, o = int(a * SR), min(int(b * SR), len(x))
    if i: x[:i] *= np.linspace(0, 1, i) ** curve
    if o: x[-o:] *= np.linspace(1, 0, o) ** curve
    return x


SHIFT = [0.0]                                      # semitones for a whole take, set by build.py when a take came out too close to an earlier one


def size(x, semi):
    """Resample. Lower = the same object built larger: all modes fall and ring longer together."""
    semi = semi + SHIFT[0]
    if abs(semi) < .01: return x
    r = Fraction(2 ** (-semi / 12)).limit_denominator(160)
    return signal.resample_poly(x, r.numerator, r.denominator)


def hp(x, f, n=2): return signal.sosfilt(signal.butter(n, f, 'high', fs=SR, output='sos'), x)
def lp(x, f, n=2): return signal.sosfilt(signal.butter(n, min(f, SR * .49), 'low', fs=SR, output='sos'), x)


def bell(x, f, db, q=1.0):
    a = 10 ** (db / 40); w = 2 * np.pi * f / SR; al = np.sin(w) / (2 * q); c = np.cos(w)
    return signal.lfilter(np.array([1 + al * a, -2 * c, 1 - al * a]) / (1 + al / a), [1, -2 * c / (1 + al / a), (1 - al / a) / (1 + al / a)], x)


def shelf(x, f, db, high=True):
    a = 10 ** (db / 40); w = 2 * np.pi * f / SR; c = np.cos(w); al = np.sin(w) / 2 * np.sqrt(2); s = 2 * np.sqrt(a) * al; k = 1 if high else -1
    b = [a * ((a + 1) + k * (a - 1) * c + s), -2 * k * a * ((a - 1) + k * (a + 1) * c), a * ((a + 1) + k * (a - 1) * c - s)]
    d = [(a + 1) - k * (a - 1) * c + s, 2 * k * ((a - 1) - k * (a + 1) * c), (a + 1) - k * (a - 1) * c - s]
    return signal.lfilter(np.array(b) / d[0], np.array(d) / d[0], x)


EDGES = (160, 420, 1100, 2800, 7000)


def split(x):
    """Six bands that add up to x exactly."""
    out, rest = [], x
    for f in EDGES:
        low = signal.sosfiltfilt(signal.butter(2, f, 'low', fs=SR, output='sos'), rest, padlen=min(200, len(rest) - 1))
        out.append(low); rest = rest - low
    return out + [rest]


def damp(x, t60=.4, slope=.5, floor=0.0):
    """Extra damping as on a bolted plate: a band at frequency f loses 60 dB in t60 * (500 / f) ** slope seconds."""
    t = np.arange(len(x)) / SR; y = np.zeros(len(x))
    for b, f in zip(split(x), (90, 260, 680, 1750, 4400, 11000)):
        y += b * np.maximum(10 ** (-3 * t / (t60 * (500 / f) ** slope)), floor)
    return y


def punch(x, db, ms=8.0):
    """Raise (or lower) the first milliseconds only."""
    g = 1 + (10 ** (db / 20) - 1) * np.exp(-np.arange(len(x)) / SR / (ms / 1000))
    return x * g


def drive(x, db):
    """Soft saturation as in an overloaded preamp, four times oversampled. Level is kept."""
    p = np.abs(x).max() + 1e-12; g = 10 ** (db / 20)
    y = signal.resample_poly(x / p * g, 4, 1); y = np.tanh(y) / np.tanh(g)
    return signal.resample_poly(y, 1, 4)[:len(x)] * p


def level(x, db=-18.0):
    """Loudest 50 ms at `db` dBFS RMS, the same measure the packer uses."""
    n = min(len(x), SR // 20); c = np.concatenate([[0], np.cumsum(x ** 2)])
    return x * 10 ** (db / 20) / np.sqrt((c[n:] - c[:-n]).max() / n + 1e-20)


def mix(*parts):
    """mix((x, dB, ms), ...): every part is brought to equal loudness first, so the dB values are comparable."""
    out = np.zeros(max(len(p[0]) + int((p[2] if len(p) > 2 else 0) * SR / 1000) for p in parts))
    for p in parts:
        a = int((p[2] if len(p) > 2 else 0) * SR / 1000)
        out[a:a + len(p[0])] += level(p[0], -18 + p[1])
    return out


def bend(x, a, b):
    """Speed glides from a to b semitones: friction that speeds up or dies."""
    n = int(len(x) / 2 ** ((a + b) / 24)); p = np.cumsum(2 ** (np.linspace(a, b, n) / 12)); p *= (len(x) - 2) / p[-1]; return np.interp(p, np.arange(len(x)), x)


def low_share(x, f=200, n=14400):
    x = x[:n]; q = np.abs(np.fft.rfft(x * np.hanning(2 * len(x))[len(x):])) ** 2; k = np.fft.rfftfreq(len(x), 1 / SR); return float(q[k < f].sum() / q.sum()), float((q * k).sum() / q.sum())


def d20(x):
    e = np.sqrt(signal.fftconvolve(x ** 2, np.ones(240) / 240, 'same').clip(0)); k = int(e.argmax()); return 1000 * float(np.where(e[k:] > e[k] / 10)[0][-1]) / SR


def aim(x, low, cent, fall):
    """Bring a blow to its machine's numbers: share of energy under 200 Hz, centre of the spectrum, time to fall 20 dB.
    Mass and plate thickness decide these; the recording decides everything else."""
    now = d20(x)
    if now > fall: x = x * 10 ** (-np.arange(len(x)) / SR * max(0, 1000 / fall - 1000 / now) * .9)
    for _ in range(3):
        y = signal.sosfiltfilt(signal.butter(2, 200, 'low', fs=SR, output='sos'), x); h = x - y; n = 14400; a, b = (y[:n] ** 2).sum(), (h[:n] ** 2).sum()
        g = float(np.clip(np.sqrt(low / (1 - low) * b / (a + 1e-12)), .12, 6)); f = np.fft.rfftfreq(2 * len(h), 1 / SR); H = np.fft.rfft(h, 2 * len(h)); lo, hi = -1.1, 1.1
        want = (cent - low * 110) / (1 - low); p = np.abs(np.fft.rfft(h[:n])) ** 2; q = np.fft.rfftfreq(len(h[:n]), 1 / SR)
        for _ in range(14):
            t = (lo + hi) / 2; w = p * (np.maximum(q, 100) / 700) ** (2 * t); lo, hi = (t, hi) if (w * q).sum() / w.sum() < want else (lo, t)
        x = g * y + np.fft.irfft(H * (np.maximum(f, 100) / 700) ** t)[:len(h)]
    return x


def tight(x, ms=7.0):
    """A blow is there at once: what lies more than `ms` before the first half-height peak is cut away."""
    a = np.sqrt(signal.fftconvolve(x ** 2, np.ones(96) / 96, 'same').clip(0)); k = int(np.argmax(a > .58 * a[:int(.3 * SR)].max())) - int(ms * SR / 1000); return fade(x[k:], .001) if k > 0 else x


def calm(x, after=.38, db=-13):
    """Nothing that comes later may snap as loud as the blow: peaks after `after` seconds stay `db` below its first ones."""
    k = int(after * SR); top = np.abs(x[:int(.15 * SR)]).max() * 10 ** (db / 20); g = np.minimum(1, top / (np.abs(x) + 1e-12)); g[:k] = 1; g = minimum_filter1d(g, 193); return x * np.minimum(1, signal.fftconvolve(np.pad(g, 96, mode='edge'), np.hanning(193) / np.hanning(193).sum(), 'valid'))


def dip(x, db=-5, f=4300, q=.7):
    """3 to 7 kHz tires the ear first."""
    return bell(x, f, db, q)


def together(x, db, split_ms=70):
    """Takes of one blow must be equally loud, not only equally high: the packer matches the loudest 50 ms, the ear adds up 400 ms.
    Raises or lowers what follows after `split_ms` until the loudest 400 ms lie `db` under the loudest 50 ms (at most 5 dB either way)."""
    t = np.arange(len(x)) / SR * 1000; w = np.clip((t - split_ms) / 60, 0, 1); lo, hi = -5., 5.
    def gap(y): z = shelf(hp(np.pad(y, (0, SR // 2)), 40), 1600, 4); c = np.concatenate([[0], np.cumsum(z ** 2)]); d = np.concatenate([[0], np.cumsum(np.pad(y, (0, SR // 2)) ** 2)]); return 10 * np.log10((c[19200:] - c[:-19200]).max() / 19200 / ((d[2400:] - d[:-2400]).max() / 2400))
    for _ in range(9):
        g = (lo + hi) / 2; lo, hi = (g, hi) if gap(x * 10 ** (g * w / 20)) < db else (lo, g)
    return x * 10 ** (g * w / 20)


def reverse(x): return x[::-1].copy()


def stretch(x, k, win=.06, seed=0):
    """Granular time change that keeps the pitch: grains of the recording laid at a new spacing."""
    n = int(win * SR); h = n // 2; w = np.hanning(n); r = np.random.default_rng(seed); m = int(len(x) * k); y = np.zeros(m + n); x = np.concatenate([x, np.zeros(n)])
    for o in range(0, m, h):
        i = int(np.clip(o / k + r.integers(-n // 6, n // 6 + 1), 0, len(x) - n)); y[o:o + n] += x[i:i + n] * w
    return y[:m]


STEEL, ALLOY, BRONZE, CERAMIC, IRON = (5000, 7850), (5100, 2700), (3500, 8700), (9000, 3800), (4300, 7200)


def plate(hit, rng, a=.45, b=.35, h=.008, mat=STEEL, loss=.012, n=70, bright=1.0, top=9000):
    """Bending modes of a real plate (metres) struck by a recording at a random point.

    Kirchhoff plate with free-ish edges; each mode's strength follows the place of the blow,
    so another place gives another colour, exactly what makes two real hits differ."""
    c, x0, y0 = mat[0], rng.uniform(.15, .85), rng.uniform(.15, .85); modes = []
    for i in range(1, 26):
        for j in range(1, 26):
            f = .4534 * h * c * ((i / a) ** 2 + (j / b) ** 2) * (1 + rng.normal(0, .015))
            if 45 < f < top: modes.append((f, np.sin(i * np.pi * x0) * np.sin(j * np.pi * y0) / (1 + f / 2500) ** (1.2 - .7 * bright)))
    modes = sorted(modes, key=lambda m: -abs(m[1]) / (1 + m[0] / 3000))[:n]
    x = np.concatenate([hit[:int(.03 * SR)] * np.linspace(1, 0, len(hit[:int(.03 * SR)])) ** .5, np.zeros(int(1.4 * SR))]); y = np.zeros(len(x))
    for f, g in modes:
        r = np.exp(-6.91 / SR / (2.2 / (loss * f) + .02) * rng.uniform(.75, 1.35)); w = 2 * np.pi * f / SR
        y += g * signal.lfilter([(1 - r) ** .5, 0, -(1 - r) ** .5], [1, -2 * r * np.cos(w), r * r], x)
    return y / (np.abs(y).max() + 1e-12)


def tame(x, crest=14.0):
    """Hold single spikes to `crest` dB over the loudest 50 ms, or the game's limiter would do it for the whole mix."""
    n = min(len(x), SR // 20); c = np.concatenate([[0], np.cumsum(x ** 2)]); top = np.sqrt((c[n:] - c[:-n]).max() / n) * 10 ** (crest / 20)
    g = np.minimum(1, top / (np.abs(x) + 1e-12)); g = minimum_filter1d(g, 97); g = signal.fftconvolve(np.pad(g, 48, mode='edge'), np.hanning(97) / np.hanning(97).sum(), 'valid')
    return x * np.minimum(g, 1)


def finish(x, low=28, tail=-54, peak=-1.0, out=.03, longest=1.7, crest=14.0):
    """Rumble out, spikes tamed, end where the sound has fallen by `tail` dB or at `longest` seconds, safe peak."""
    x = tame(hp(x, low), crest); e = np.sqrt(signal.fftconvolve(x ** 2, np.ones(480) / 480, 'same').clip(0)); k = np.where(e > e.max() * 10 ** (tail / 20))[0]
    x = x[:min(len(x), k[-1] + 480)] if len(k) else x
    f = np.argmax(np.abs(x) > np.abs(x).max() * .01); x = x[max(0, f - 48):]; n = int(longest * SR)
    x = fade(x[:n], .0003, .45 * longest, 1.5) if len(x) > n else fade(x, .0003, min(out, len(x) / SR / 3), 1.5)
    return x * 10 ** (peak / 20) / np.abs(x).max()


def alike(a, b, n=.25):
    """Likeness of the first 250 ms at the best shift."""
    n = int(n * SR); a, b = a[:n], b[:n]; return float(np.abs(signal.fftconvolve(a, b[::-1])).max() / np.sqrt((a ** 2).sum() * (b ** 2).sum() + 1e-12))


def again(a, b):
    """Highest likeness of any 60 ms piece of a with any place of b, above 200 Hz: below that 60 ms hold a few waves only and any two thuds match.
    a, b: (filtered sound, level under which a piece is too quiet to be recognised: 30 dB below the loudest 60 ms of the unfiltered take)."""
    w = 2880; (a, la), (b, lb) = a, b; top = 0
    if len(b) < w: return 0.
    N = int(2 ** np.ceil(np.log2(len(b) + w))); B = np.fft.rfft(b, N); e = np.concatenate([[0], np.cumsum(b ** 2)]); m = e[w:] - e[:-w]; ok = m > w * lb ** 2
    if not ok.any(): return 0.
    for i in range(0, len(a) - w, 1920):
        p = a[i:i + w]; q = (p ** 2).sum()
        if q > w * la ** 2: c = np.abs(np.fft.irfft(B * np.conj(np.fft.rfft(p, N)), N)[:len(m)]); top = max(top, (c[ok] / np.sqrt(m[ok] * q)).max())
    return float(top)

def quiet(x): e = np.concatenate([[0], np.cumsum(x ** 2)]); return signal.sosfiltfilt(signal.butter(3, 200, 'high', fs=SR, output='sos'), x), np.sqrt((e[2880:] - e[:-2880]).max() / 2880 if len(x) > 2880 else (x ** 2).mean()) * 10 ** (-30 / 20)
