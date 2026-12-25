"""Objective measurements for one recording (numpy, scipy, pyloudnorm).

All levels are dBFS of the array given. Nothing here judges how a sound sounds.
"""
import numpy as np
import pyloudnorm
from scipy import signal

SR = 48000
METER = pyloudnorm.Meter(SR, block_size=0.4)


def db(x, floor=-120.0):
    return float(20 * np.log10(max(float(x), 10 ** (floor / 20))))


def env(m, win=48, hop=12):
    """Short RMS envelope: 1 ms window, 0.25 ms hop."""
    c = np.concatenate([[0.0], np.cumsum(m.astype(np.float64) ** 2)])
    i = np.arange(0, max(1, len(m) - win), hop)
    return np.sqrt(np.maximum(c[np.minimum(i + win, len(m))] - c[i], 0) / win)


def frames_db(m, win=2400):
    n = max(1, len(m) // win)
    x = m[:n * win].reshape(n, -1) if len(m) >= win else m[None, :]
    return 20 * np.log10(np.sqrt((x.astype(np.float64) ** 2).mean(1)) + 1e-9)


def lufs(x):
    y = x if len(x) >= int(.42 * SR) else np.concatenate([x, np.zeros((int(.42 * SR) - len(x),) + x.shape[1:])])
    v = METER.integrated_loudness(y)
    return round(float(v), 1) if np.isfinite(v) else None


def true_peak(x):
    return max(db(np.abs(signal.resample_poly(c, 4, 1)).max()) for c in (x.T if x.ndim > 1 else [x]))


def clip_runs(m):
    """Flat-topped runs (3 or more equal samples at the extreme value): count, longest."""
    p = np.abs(m).max()
    if p < .2:
        return 0, 0
    hot = (np.abs(m) >= p * .9995).astype(np.int8)
    d = np.diff(np.concatenate([[0], hot, [0]]))
    r = np.where(d == -1)[0] - np.where(d == 1)[0]
    r = r[r >= 3]
    return int(len(r)), int(r.max()) if len(r) else 0


def ltas(m, n=8192):
    f, _, s = signal.stft(m, SR, nperseg=min(n, len(m)), noverlap=min(n, len(m)) // 2, boundary=None)
    return f, np.abs(s) ** 2


def edge(f, l):
    """Frequency above which the spectrum is empty, if it ends in a cliff (old 22 or 32 kHz files, codecs)."""
    d = f[1]
    a, g, c = int(2000 / d), int(500 / d), int(2500 / d)
    best = (0, None)
    for i in range(int(7000 / d), int(19500 / d), int(100 / d)):
        drop = np.median(l[i - a:i]) - np.percentile(l[i + g:i + g + c], 85)
        if drop > max(25, best[0]):
            best = (drop, int(f[i]))
    return best[1]


def onsets(m, rise=9.0, gap=.09):
    """Times of clear level jumps: 5 ms RMS at least `rise` dB over the 60 ms before it."""
    e = 20 * np.log10(env(m, 240, 240) + 1e-7)
    out, top = [], e.max()
    for i in range(1, len(e)):
        prev = e[max(0, i - 12):i]
        if e[i] > top - 30 and e[i] - np.median(prev) > rise and e[i] - prev[-1] > rise / 2:
            t = i * 240 / SR
            if not out or t - out[-1] > gap:
                out.append(round(t, 3))
    if not out or out[0] > .05:
        out = ([0.0] if e[0] > top - 20 else []) + out
    return out


def modes(m, start, n=8):
    """Strongest ringing partials after the attack, with the T60 of each band."""
    a = int(start * SR) + int(.03 * SR)
    seg = m[a:a + int(.6 * SR)]
    if len(seg) < 4096:
        return []
    w = np.hanning(len(seg))
    nf = 1 << 16
    s = 20 * np.log10(np.abs(np.fft.rfft(seg * w, nf)) + 1e-9)
    f = np.fft.rfftfreq(nf, 1 / SR)
    k = (f > 40) & (f < 12000)
    base = signal.medfilt(s[::8], 201).repeat(8)[:len(s)]
    base = np.pad(base, (0, len(s) - len(base)), mode='edge')
    pk, _ = signal.find_peaks(np.where(k, s, -200), distance=24, prominence=12)
    pk = [p for p in pk if s[p] - base[p] > 14]
    pk = sorted(pk, key=lambda p: -s[p])[:n]
    out = []
    ref = max((s[p] for p in pk), default=0)
    for p in sorted(pk):
        fc = f[p]
        bw = max(25., fc * .03)
        sos = signal.butter(2, [max(20, fc - bw), min(SR / 2 - 100, fc + bw)], 'band', fs=SR, output='sos')
        e = 20 * np.log10(env(signal.sosfilt(sos, m[int(start * SR):int(start * SR) + SR * 4]), 480, 240) + 1e-9)
        i = int(e.argmax())
        j = np.where(e[i:] < e[i] - 25)[0]
        t60 = None
        if len(j) and j[0] > 4:
            sl = np.polyfit(np.arange(j[0]) * 240 / SR, e[i:i + j[0]], 1)[0]
            t60 = round(float(-60 / sl), 2) if sl < -1 else None
        out.append(dict(hz=round(float(fc), 1), db=round(float(s[p] - ref), 1), t60=t60))
    return out


def tones(f, p, n=6):
    """Steady spectral lines of a running machine: frequencies standing 8 dB over their surroundings."""
    s = 10 * np.log10(p + 1e-14)
    base = signal.medfilt(s, 61)
    pk, _ = signal.find_peaks(s - base, height=8, distance=3)
    pk = [i for i in pk if 25 < f[i] < 10000]
    pk = sorted(pk, key=lambda i: -s[i])[:n]
    return [dict(hz=round(float(f[i]), 1), over_db=round(float(s[i] - base[i]), 1)) for i in sorted(pk)]


def steady(fr, win_s, need):
    """Longest stretch whose 50 ms frames stay within +-need dB of their median."""
    best = (0, 0)
    n = len(fr)
    i = 0
    while i < n:
        lo = hi = fr[i]
        j = i
        while j < n and max(hi, fr[j]) - min(lo, fr[j]) <= 2 * need:
            lo, hi = min(lo, fr[j]), max(hi, fr[j]); j += 1
        if j - i > best[1] - best[0]:
            best = (i, j)
        i += max(1, (j - i) // 4)
    return [round(best[0] * win_s, 2), round(best[1] * win_s, 2)]


def measure(x, floor_db=None):
    """x: float array (n,) or (n, 2) at 48 kHz."""
    m = x.mean(1) if x.ndim > 1 else x
    r = dict(seconds=round(len(x) / SR, 3), channels=1 if x.ndim == 1 else x.shape[1])
    pk = np.abs(x).max()
    rms = np.sqrt((x.astype(np.float64) ** 2).mean())
    r['lufs'] = lufs(x)
    r['true_peak_db'] = round(true_peak(x), 2)
    r['crest_db'] = round(db(pk) - db(rms), 1)
    fr = frames_db(m)
    r['level_p10_p90_db'] = [round(float(v), 1) for v in np.percentile(fr, [10, 90])]
    e = env(m)
    i = int(e.argmax())
    top = e[i]
    on = np.where(e[:i + 1] < .1 * top)[0]
    hi = np.where(e[(on[-1] if len(on) else 0):i + 1] >= .9 * top)[0]
    r['peak_at_s'] = round(i * 12 / SR, 3)
    r['attack_ms'] = round(float(hi[0]) * .25, 2) if len(on) and len(hi) else None
    es = env(m, 480, 480)
    k = int(es.argmax())
    es_db = 20 * np.log10(es + 1e-9)
    for d in (20, 40):
        q = np.where(es_db[k:] < es_db[k] - d)[0]
        r[f'decay{d}_ms'] = int(q[0] * 10) if len(q) else None
    f, s = ltas(m)
    p = s.mean(1)
    r['centroid_hz'] = int((f * p).sum() / (p.sum() + 1e-20))
    c = np.cumsum(p) / (p.sum() + 1e-20)
    r['band90_hz'] = [int(f[np.searchsorted(c, .05)]), int(f[min(len(f) - 1, np.searchsorted(c, .95))])]
    loud = s[:, np.argsort(s.sum(0))[-max(1, s.shape[1] // 10):]].mean(1)
    l = 10 * np.log10(loud + 1e-16)
    l = np.convolve(np.pad(l, 4, mode='edge'), np.ones(9) / 9, 'valid')
    above = np.where(l > l.max() - 85)[0]
    r['bandwidth_hz'] = int(f[above[-1]]) if len(above) else 0
    r['codec_edge_hz'] = edge(f, l)
    b = (f > 100) & (f < 12000)
    r['flatness'] = round(float(np.exp(np.log(p[b] + 1e-16).mean()) / (p[b].mean() + 1e-16)), 4)
    band = lambda a, b_: float(p[(f >= a) & (f < b_)].sum())
    tot = p.sum() + 1e-20
    r['energy_pct'] = {n: round(100 * band(a, b_) / tot, 1) for n, a, b_ in
                       (('sub_20_80', 20, 80), ('low_80_300', 80, 300), ('mid_300_2k', 300, 2000),
                        ('high_2k_8k', 2000, 8000), ('air_8k', 8000, 24000))}
    if floor_db is not None:
        r['noise_floor_db'] = round(floor_db, 1)
        r['snr_db'] = round(float(np.percentile(fr, 99)) - floor_db, 1)
    r['onsets_s'] = onsets(m)
    r['modes'] = modes(m, r['peak_at_s'])
    r['tones'] = tones(f, p)
    r['steady_s'] = steady(fr, .05, 2.0)
    if x.ndim > 1:
        a, b2 = x[:, 0], x[:, 1]
        d = np.sqrt((a.astype(np.float64) ** 2).sum() * (b2.astype(np.float64) ** 2).sum()) + 1e-20
        r['stereo_correlation'] = round(float((a * b2).sum() / d), 2)
    return r
