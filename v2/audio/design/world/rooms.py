"""Impulse responses of the five places. Each one is the decay of one real place after one real impulse, and no two arenas share a place:
Neon Heights a firework bang between a dozen tower blocks, Sunset Shrine the shot of a farmer's gas gun between trees and hedges under the open sky,
Ironworks a hand clap in a long concrete tunnel, with the low octaves of a steel door slammed in a large hall, Earthrise a heavy hangar door, Lost Circuit a hand clap in an empty stone room.

The impulse itself is left out: the game supplies its own direct sound. Every octave band is set to a level, so that the spectrum of the bang does not
colour the hits, and may be faded faster than the place did (a ruin is open on one side). Nothing is generated: reflections, their order
and their irregular decay are those of the recording.
"""
import numpy as np
from scipy import signal
from dsp import SR, amp, fade, load, rng

BANDS = [63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000]


def bands(x):
    out, rest = [], x
    for f in BANDS[:-1]:                                    # complementary split: the bands add up to the input
        low = signal.sosfiltfilt(signal.butter(3, f * 2 ** 0.5, fs=SR, output='sos'), rest, axis=0)
        out.append(low); rest = rest - low
    return out + [rest]


def decay(b):
    """RT60 of one band from its steepest honest part: 60 dB over the slope between -2 and -20 dB."""
    w = SR // 100; n = len(b) // w; e = 10 * np.log10((b[:n * w] ** 2).reshape(n, w, 2).mean((1, 2)) + 1e-16); e = np.convolve(np.pad(e, 3, 'edge'), np.ones(7) / 7, 'valid')
    k = int(e[:max(4, n // 3)].argmax()); i = k + 1
    while i < n - 1 and e[i] > max(e[k] - 20, np.percentile(e, 5) + 5): i += 1
    if i - k < 5: return .3
    s = np.polyfit(np.arange(k, i) * w / SR, e[k:i], 1)[0]; return float(np.clip(-60 / min(s, -1e-3), .15, 15))


def excess(x):
    """How far single modes stand out of the response smoothed over a third of an octave: (Hz, dB)."""
    f, P = signal.welch(x.mean(1), SR, nperseg=16384, noverlap=12288); c = np.concatenate([[0], np.cumsum(P)]); i = np.arange(len(f))
    a, b = np.searchsorted(f, f * .89), np.minimum(np.searchsorted(f, f * 1.12) + 1, len(f)); return f, 10 * np.log10((P + 1e-20) / ((c[b] - c[a]) / np.maximum(1, b - a) + 1e-20))


def no_whistle(x, over=3, most=15):
    """Modes of the recorded rooms would whistle on every hit. One minimum-phase filter turns them down to `over` dB."""
    for _ in range(2):
        f, d = excess(x); n = 2 * (len(f) - 1); g = np.where((f > 90) & (f < 12000), -np.clip(d - over, 0, most), 0) * np.log(10) / 20
        c = np.fft.irfft(g, n); c[1:n // 2] *= 2; c[n // 2 + 1:] = 0; h = np.fft.irfft(np.exp(np.fft.rfft(c)), n)      # real cepstrum folded: minimum phase
        x = np.stack([signal.fftconvolve(x[:, k], h)[:len(x)] for k in (0, 1)], 1)
    return x


def floor(b, w=SR // 50):
    """Where a band has sunk into the noise of its recording it goes on fading at the rate it had, instead of turning into a hiss."""
    n = len(b) // w; e = 10 * np.log10((b[:n * w] ** 2).reshape(n, w, 2).mean((1, 2)) + 1e-16); e = np.convolve(np.pad(e, 4, 'edge'), np.ones(9) / 9, 'valid')
    noise = np.median(e[-max(4, n // 6):]); k = int(e[:max(4, n // 3)].argmax()); below = np.nonzero(e[k:] < noise + 7)[0]; j = k + (int(below[0]) if len(below) else n - k)
    rt = decay(b); t = np.maximum(0, np.arange(len(b)) / SR - j * w / SR); return b * (10 ** (-3 * t / rt))[:, None]


def two_ears(x):
    """A mono decay for two ears: half octave by half octave one of the ears hears it 9 to 25 ms later, in turns. Nothing sweeps when both are added."""
    rest, out, e, r = x[:, :1], np.zeros_like(x), 0, rng('ears')
    for f in list(120 * 2 ** (np.arange(14) / 2)) + [None]:
        low = rest if f is None or f > 18000 else signal.sosfiltfilt(signal.butter(3, f, fs=SR, output='sos'), rest, axis=0); rest = rest - low; d = int(r.uniform(.009, .025) * SR); late = np.concatenate([np.zeros((d, 1)), low[:-d]])
        if f == 120: late = low
        out += np.concatenate([late, low] if e % 2 else [low, late], 1); e += 1
    return out


def room(key=None, path=None, at=0, skip=.05, rt=None, level=None, seconds=2, delay=0, mono=False, second=None, lows=None):
    """`at`: where the bang is, `skip`: how much of it is left out, `rt` and `level`: per octave from 63 Hz. `second`: another bang of the same place for the
    right ear; `mono`: the recording has one channel, see two_ears(). `lows`: (path, at) for
    the octaves below 250 Hz, where a hand clap has no energy."""
    n = int(seconds * SR); t = np.arange(n) / SR
    def take(p, a):
        x = load(p, max(0, a - .05), a + seconds + .8); m = np.abs(x).max(1); k = int(np.argmax(m[:int(.4 * SR)])); k = int(np.argmax(m > m[k] * .3)); x = x[k + int(skip * SR):]; return np.concatenate([x, np.zeros((max(0, n - len(x)), 2))])[:n]
    x = take(path, at)
    if second is not None: x = np.stack([x.mean(1), take(path, second).mean(1)], 1)
    elif mono: x = two_ears(x)
    B = bands(x)
    if lows: L = bands(take(*lows)); B[:3] = L[:3]
    out = np.zeros((n, 2))
    for b, y in enumerate(B):
        y = floor(y); y = y * (10 ** (-3 * t * max(0., 1 / rt[b] - 1 / decay(y))))[:, None]; out += y * amp(level[b]) / np.sqrt((y ** 2).sum(0).mean())
    out = no_whistle(out); out = fade(out, .0008, .35 * seconds); d = int(delay * SR); out = np.concatenate([np.zeros((d, 2)), out]); return out / np.sqrt((out ** 2).sum(0).mean())


#                          63   125  250  500  1k   2k   4k   8k   16k
ROOMS = {
    'neon_heights':  dict(path='src/estate_echo', at=1.50, skip=.075, delay=.018, rt=[1.2, 1.6, 2.0, 2.2, 2.2, 1.9, 1.5, .8, .4], level=[-20, -12, -5, -1, 0, -2, -7, -14, -24], seconds=2.4),
    'sunset_shrine': dict(path='src/field_bang', at=1.026, skip=.05, delay=.012, rt=[.5, .7, .9, 1.1, 1.3, 1.3, 1.0, .6, .3], level=[-22, -13, -6, -2, 0, -1, -4, -10, -18], seconds=1.5),
    'ironworks':     dict(path='space/tunnel_clap_01', at=.05, skip=.03, delay=.012, lows=('impact/metal_bang_03', .05), rt=[1.2, 1.7, 2.2, 2.6, 2.6, 2.2, 1.5, .9, .5], level=[-22, -14, -7, -1, 0, -3, -7, -13, -20], seconds=2.8),
    'earthrise':     dict(path='impact/metal_bang_04', at=.022, skip=.03, delay=.006, mono=True, rt=[1.0, 1.1, 1.3, 1.4, 1.3, 1.2, 1.0, .7, .4], level=[-14, -9, -7, -3, 0, -2, -5, -10, -18], seconds=1.55),
    'lost_circuit':  dict(path='src/castle_claps', at=62.88, second=37.79, skip=.012, delay=.006, lows=('src/cave_stones', 49.058), rt=[.8, 1.0, 1.3, 1.6, 1.7, 1.6, 1.2, .7, .4], level=[-20, -12, -5, -1, 0, -1, -4, -9, -17], seconds=2.1),
}
for _r in ROOMS.values(): _r['sources'] = [_r['path']] + ([_r['lows'][0]] if _r.get('lows') else [])
