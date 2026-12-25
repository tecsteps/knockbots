"""The body of the robot. Everything a voice passes on its way out of Volt, as physics and real recordings:
larynx (motor and air recordings that follow the pitch), servo that steers the pitch, small loudspeaker, metal chest,
loose plates, relays, vents. Numbers per voice are in voices.json. No vocoder, no ring modulation."""
import json, os, numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, sosfiltfilt, fftconvolve, resample_poly, lfilter
SR = 48000
LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'library')
db = lambda x: 10 ** (x / 20)
rms = lambda x: float(np.sqrt(np.mean(x * x) + 1e-20))
_cache = {}

def rec(name, a=0., b=None):
    """a recording from the CC0 library, mono 48 kHz"""
    if name not in _cache:
        x, sr = sf.read(os.path.join(LIB, name + '.flac')); x = x if x.ndim == 1 else x.mean(1)
        if sr != SR: g = np.gcd(sr, SR); x = resample_poly(x, SR // g, sr // g)
        _cache[name] = x
    x = _cache[name]; return x[int(a * SR):int(b * SR) if b else None].copy()

def band(x, lo=None, hi=None, order=2, zero=False):
    f = sosfiltfilt if zero else sosfilt
    if lo: x = f(butter(order, lo, 'high', fs=SR, output='sos'), x)
    if hi and hi < SR / 2: x = f(butter(order, hi, 'low', fs=SR, output='sos'), x)
    return x

def peak(x, f, gain, q):
    A = 10 ** (gain / 40); w = 2 * np.pi * f / SR; al = np.sin(w) / (2 * q); c = np.cos(w)
    b = np.array([1 + al * A, -2 * c, 1 - al * A]); a = np.array([1 + al / A, -2 * c, 1 - al / A]); return lfilter(b / a[0], a / a[0], x)

def fade(x, i=.004, o=.02):
    x = x.copy(); n, m = min(len(x), int(i * SR)), min(len(x), int(o * SR))
    if n: x[:n] *= np.sin(np.linspace(0, np.pi / 2, n)) ** 2
    if m: x[-m:] *= np.cos(np.linspace(0, np.pi / 2, m)) ** 2
    return x

def put(y, x, t, g=1.):
    i = int(t * SR); 
    if i < 0: x = x[-i:]; i = 0
    n = min(len(x), len(y) - i)
    if n > 0: y[i:i + n] += g * x[:n]

def env(x, att=.004, rel=.05):
    """level follower in dB-like behaviour, vectorised at 2 ms"""
    h = SR // 500; n = len(x) // h + 1; e = np.sqrt(np.array([np.mean(x[i * h:(i + 1) * h] ** 2) if (i + 1) * h <= len(x) else 0 for i in range(n)]) + 1e-12)
    a, r = np.exp(-.002 / att), np.exp(-.002 / rel); o = np.zeros(n); s = 0
    for i, v in enumerate(e): s = v + (a if v > s else r) * (s - v); o[i] = s
    return np.interp(np.arange(len(x)) / h, np.arange(n) + .5, o)

# ---------- 1. pitch: a servo steers it. Praat PSOLA; formants move with the size of the body
def body_voice(x, p):
    """x 48 kHz. size: scale of the throat (1.15 = 15 % longer, formants lower). f0: median in Hz. range: factor in semitones.
    servo: 0 keeps the human contour, 1 = a position servo with overshoot, without any human jitter."""
    import parselmouth as pm
    from parselmouth.praat import call
    s = pm.Sound(x, SR); lo, hi = p.get('track', [60, 400])
    P = s.to_pitch_ac(.005, lo, hi, very_accurate=False); f = P.selected_array['frequency']; med = np.median(f[f > 0]) if (f > 0).any() else 100.
    k = 1 / p['size']
    if abs(k - 1) > .005:
        s = call(s, 'Change gender', lo, hi, k, 0, 1, 1); x = s.values[0]
    s = pm.Sound(x, SR); P = s.to_pitch_ac(.005, lo, hi); t = P.xs(); f = P.selected_array['frequency'].copy(); v = f > 0
    if v.sum() < 8: return x, t, f
    st = 12 * np.log2(np.where(v, f, med) / med); st = np.interp(t, t[v], st[v])
    # octave slips of the tracker
    m = np.array([np.median(st[max(0, i - 12):i + 13]) for i in range(len(st))]); st = np.where(np.abs(st - m) > 7, m, st)
    goal = st * p['range']; d = p['servo']
    if d > 0:
        w = 2 * np.pi * p.get('servo_hz', 6.5); z = p.get('servo_damp', .55); y = np.zeros_like(goal); q, u = goal[0], 0.; dt = t[1] - t[0]
        for i, g in enumerate(goal):
            for _ in range(5): u += (w * w * (g - q) - 2 * z * w * u) * dt / 5; q += u * dt / 5
            y[i] = q
        lag = int(round(2 * z / w / dt)); y = np.concatenate([y[lag:], np.full(lag, y[-1])]); goal = d * y + (1 - d) * goal
    target = p['f0'] * 2 ** (goal / 12) if p.get('f0') else med * 2 ** (goal / 12)
    man = call(s, 'To Manipulation', .005, lo, hi); tier = call('Create PitchTier', 'p', 0, s.duration)
    for ti, fi, vi in zip(t[::2], target[::2], v[::2]):
        if vi: call(tier, 'Add point', float(ti), float(fi))
    call([man, tier], 'Replace pitch tier'); y = call(man, 'Get resynthesis (overlap-add)').values[0]
    y = np.pad(y, (0, max(0, len(x) - len(y))))[:len(x)]
    return y, t, np.where(v, target, 0)

# ---------- 2. larynx: real machines take the place of the vocal cords, the mouth shape stays
def spectra(x, win=1536, hop=240):
    w = np.hanning(win + 1)[:-1]; n = len(x) // hop + 1; X = np.pad(x, (win // 2, win)); return np.fft.rfft(np.stack([X[i * hop:i * hop + win] for i in range(n)]) * w, axis=1)
def unspectra(S, n, win=1536, hop=240):
    w = np.hanning(win + 1)[:-1]; y = np.zeros(len(S) * hop + 2 * win); g = np.zeros_like(y); F = np.fft.irfft(S, axis=1) * w
    for i in range(len(S)): y[i * hop:i * hop + win] += F[i]; g[i * hop:i * hop + win] += w * w
    return (y / np.maximum(g, .1))[win // 2:win // 2 + n]
def shape(S, lift):
    """smooth spectral envelope (iterated cepstrum, so it rides on the harmonics)"""
    A = np.log(np.abs(S) + 1e-7); B = A.copy(); N = 2 * (S.shape[1] - 1)
    for _ in range(8):
        c = np.fft.irfft(B, axis=1); q = np.arange(N); q = np.minimum(q, N - q); c *= np.clip((lift * 1.15 - q) / (lift * .3), 0, 1); E = np.fft.rfft(c, axis=1).real; B = np.maximum(A, E)
    return E
def flat(S, width=None):
    """slow envelope of a machine or air recording. It must not move from frame to frame: that would add a 200 Hz buzz"""
    from scipy.ndimage import gaussian_filter1d
    A = np.log(np.abs(S) + 1e-7); A = np.tile(A.mean(0), (len(A), 1)) if width is None else gaussian_filter1d(A, width, axis=0); return gaussian_filter1d(A, 5, axis=1)
def follow(src, f_src, t, f, n):
    """play a motor recording so that its own rotation follows the pitch f(t): varispeed, like a throttle"""
    v = f > 0; g = np.interp(np.arange(n) / SR, t[v], f[v]) if v.any() else np.full(n, 100.); pos = np.cumsum(g / f_src)
    L = len(src) - 4800; ph = pos % L; y = np.interp(ph, np.arange(len(src)), src); w = np.clip((ph - (L - 4800)) / 4800, 0, 1); y2 = np.interp(np.maximum(ph - L, 0) + 0, np.arange(len(src)), src)
    # crossfade over the loop point with material from one loop earlier
    alt = np.interp(np.clip(ph - (L - 4800), 0, 4800), np.arange(len(src)), src); return y * np.sqrt(1 - w) + alt * np.sqrt(w) * (w > 0) if (pos[-1] > L - 4800) else y
def larynx(x, t, f, p):
    from scipy.ndimage import gaussian_filter1d
    n = len(x); motor = follow(rec(p['motor'], .1), p['motor_hz'], t, f, n); hiss = rec(p['air'], *p.get('air_at', [0, None])); hiss = np.tile(hiss, n // len(hiss) + 1)[:n]
    X, M, H = spectra(x), spectra(motor), spectra(hiss); E = shape(X, 190); m = M / np.exp(gaussian_filter1d(shape(M, 60), 8, axis=0)); h = H / np.exp(flat(H)); E = gaussian_filter1d(E, 1., axis=0)
    T = np.arange(len(X)) * 240 / SR; v = np.interp(T, t, (f > 0).astype(float)); fr = np.fft.rfftfreq(1536, 1 / SR)
    # voiced: motor below, more and more air above 3.5 kHz; unvoiced: air
    hi = np.clip((fr - 2500) / 4000, 0, 1)[None] * .75; V = np.clip(v, 0, 1)[:, None]
    if p.get('siren'):                                      # an air siren: a slotted disc cuts the air stream at the pitch of the voice
        g = np.interp(np.arange(n) / SR, t[f > 0], f[f > 0]) if (f > 0).any() else np.full(n, 100.); c = (.5 + .5 * np.cos(2 * np.pi * np.cumsum(g) / SR)) ** p.get('slot', 3); C = spectra(hiss * c); m = np.sqrt(1 - p['siren'] ** 2) * m + p['siren'] * C / np.exp(flat(H)) * 1.9
    S = np.exp(E) * (m * np.sqrt(V * (1 - hi)) + h * np.sqrt(1 - V * (1 - hi)) * p.get('air_level', 1.)); y = unspectra(S, n)
    e1, e2 = env(x, .003, .02), env(y, .003, .02); y = y * np.clip(e1 / (e2 + 1e-4), 0, 4); return y

# ---------- 3. small loudspeaker: moving mass on a spring, force and spring change with travel, cone breaks up
def speaker(x, p):
    f0, q = p['fs'], p['q']; w = 2 * np.pi * f0 / SR; al = np.sin(w) / (2 * q); c = np.cos(w); a = np.array([1 + al, -2 * c, 1 - al]); lp = np.array([(1 - c) / 2, 1 - c, (1 - c) / 2]) / a[0]; hp = np.array([(1 + c) / 2, -(1 + c), (1 + c) / 2]) / a[0]; a = a / a[0]
    u = x / (np.max(np.abs(x)) + 1e-9) * p['drive']; i = u
    for _ in range(4):
        d = np.clip(lfilter(lp, a, i), -2, 2); i = u * (1 - .28 * d - .55 * d * d) - .5 * d ** 3      # force factor drops, suspension stiffens
    y = lfilter(hp, a, i)
    for f, g, qq in p['cone']: y = peak(y, f, g, qq)
    if p.get('buzz'):                                                                                # voice coil rubs at the end of its travel
        r = np.maximum(np.abs(d) - .55, 0) * np.sign(d); y += p['buzz'] * band(np.diff(r, prepend=0) * 40, 900, 7000)
    return y * rms(x) / rms(y)

# ---------- 4. chest: air cavity of the box and the plates around it, as an impulse response
def chest_ir(p):
    r = np.random.default_rng(7); L = p['box']; n = int(.5 * SR); t = np.arange(n) / SR; y = np.zeros(n); c = 343.
    for i in range(5):
        for j in range(5):
            for k in range(5):
                if i + j + k == 0: continue
                f = c / 2 * np.sqrt((i / L[0]) ** 2 + (j / L[1]) ** 2 + (k / L[2]) ** 2)
                if f < 3200: y += r.choice([-1, 1]) * r.uniform(.4, 1) * (300 / f) ** .5 * np.exp(-6.91 * t / (p['t60'] * (400 / max(f, 400)) ** .6)) * np.sin(2 * np.pi * f * t)
    y += p.get('port', 1.2) * np.exp(-6.91 * t / (p['t60'] * 1.3)) * np.sin(2 * np.pi * p['port_hz'] * t)
    # plates: mode ratios measured on the library's steel recordings, damped by bolts and rubber
    for f, a, t6 in p['plates']: y += a * np.exp(-6.91 * t / t6) * np.sin(2 * np.pi * f * t + r.uniform(0, 6.28))
    y = np.concatenate([np.zeros(int(.0011 * SR)), y]); y *= np.minimum(1, np.arange(len(y)) / 24 / 2); return y / np.sqrt(np.sum(y * y))
def plates_ir(modes, damp=1.):
    r = np.random.default_rng(3); t = np.arange(int(.35 * SR)) / SR; y = sum(a * np.exp(-6.91 * t / (d * damp)) * np.sin(2 * np.pi * f * t + r.uniform(0, 6.28)) for f, a, d in modes); return y / np.sqrt(np.sum(y * y))
LOOSE = [(640, .5, .09), (1130, .8, .11), (1710, 1, .10), (2390, .9, .08), (3270, .7, .06), (4480, .5, .05), (5900, .3, .04)]
def chest(x, p, rattle=0.):
    w = fftconvolve(x, chest_ir(p))[:len(x)]; w = band(w, 90, 6500); w *= rms(x) / rms(w); y = x + p['mix'] * w
    if rattle > 0:                                                                                   # a loose plate lifts off and lands again when the bass is strong
        b = band(x, 70, 420); b = b / (np.percentile(np.abs(b), 99.7) + 1e-9); gap = np.maximum(b - .38, 0); hit = np.maximum(np.diff(gap, prepend=0), 0)
        z = fftconvolve(hit, plates_ir(LOOSE))[:len(x)]; y += rattle * z * rms(x) / rms(z)
    return y

# ---------- 5. master
def lufs(x):
    y = lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, .73248077421585], x); y = lfilter([1, -2, 1], [1, -1.99004745483398, .99007225036621], y)
    n, h = int(.4 * SR), int(.1 * SR); y = np.pad(y, (0, max(0, n - len(y)))); b = np.array([np.mean(y[i:i + n] ** 2) for i in range(0, len(y) - n + 1, h)]) + 1e-12; L = -.691 + 10 * np.log10(b); g = L > -70
    if not g.any(): return -70.
    r = -.691 + 10 * np.log10(b[g].mean()) - 10; g &= L > r; return float(-.691 + 10 * np.log10(b[g].mean()))
def press(x, thr=-20, ratio=2.5, att=.005, rel=.12):
    e = 20 * np.log10(env(x, att, rel) + 1e-9); return x * db(-np.maximum(e - thr, 0) * (1 - 1 / ratio))
def limit(x, top=db(-2.)):
    g = np.minimum(1, top / (np.abs(x) + 1e-9)); n = int(.004 * SR)
    from scipy.ndimage import minimum_filter1d, uniform_filter1d
    return x * uniform_filter1d(minimum_filter1d(g, 2 * n + 1), n)
def master(x, target=-18., pres=2.5):
    x = band(x, 65); x = peak(x, 3000, pres, .8); x = peak(x, 320, -1.5, .9); x *= db(-18 - lufs(x)); x = press(x)
    for _ in range(3): x = limit(x * db(target - lufs(x)))
    return x
