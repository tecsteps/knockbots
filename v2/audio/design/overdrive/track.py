#!/usr/bin/env python3
"""The Overdrive track: 132 bpm, F sharp minor, made from oscillators, noise and CC0 machine recordings of ../../library.
    track.py OUT_DIR [section ...]      writes OUT_DIR/<section>.wav (48 kHz, stereo, with a ringing tail) and OUT_DIR/track.json
Every section is rendered on its own and starts exactly on its first beat; the tail overlaps the next one.
The light show (engine/src/show) knows the same section names and beats: one clock for both."""
import functools, json, os, sys, zlib
import numpy as np, subprocess
from scipy import signal
from scipy.io import wavfile
import dsp
from dsp import SR, eq, comp, sat, conv, delay, ir, pan, width, db

BPM = 132.; BEAT = 60 / BPM; BAR = 4 * BEAT; S16 = BEAT / 4; TAIL = 3.2
LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../library')
# name: (bars, what plays). The order of play is ORDER; `last` and `ko` are called by the fight.
SECTIONS = {
    'in':     (4, dict(kick=1, rumble=1, hat=.0, perc=.5, hum=1, fade=1)),
    'groove': (4, dict(kick=1, rumble=1, hat=.8, open=.7, perc=.8, seq=.45, seqcut=(300, 900), hum=.7)),
    'build':  (4, dict(kick=1, rumble=.6, hat=.8, open=.7, perc=.6, seq=.8, seqcut=(700, 3800), roll=1, riser=1, gap=4, hp=(30, 260))),
    'drop':   (8, dict(hyd=1, kick=1.06, rumble=1.1, hat=1, open=1, ride=.6, clap=.8, perc=1, stab=1, seq=.7, seqcut=(900, 2200), crash=1)),
    'peak':   (8, dict(hyd=1, hook=17, kick=1.06, rumble=1.1, hat=1, open=1, ride=1, clap=1, perc=1, stab=1, seq=1, seqcut=(2200, 5200), siren=.6, crash=1)),
    'break':  (8, dict(kick=0, pad=1, hum=1, seq=.35, seqcut=(500, 260), perc=.25, clank=1)),
    'build2': (8, dict(kick=1, kickfrom=16, rumble=.4, pad=.8, hat=.6, hatfrom=16, seq=.9, seqcut=(260, 5200), roll=1, riser=.6, gap=2, dry=1, hp=(30, 320), perc=.5, motif=.35)),
    'drop2':  (8, dict(kick=1.06, rumble=1.1, hat=.7, hatfrom=8, open=1, openfrom=16, ride=.5, clap=.8, clapfrom=16, perc=1.2, motif=1, seq=.9, seqcut=(700, 2600), line=1, seqfrom=16, stab=.8, stabfrom=16, crash=.7)),
    'peak2':  (8, dict(hyd=1, hook=1, kick=1.06, rumble=1.1, hat=1, open=1, ride=.9, clap=1, perc=1, motif=.8, stab=.7, seq=1, seqcut=(1800, 6000), line=2, siren=.35, crash=1)),
    'strip':  (8, dict(kick=1, rumble=1.1, hat=.9, open=.6, perc=1.1, seq=.3, seqcut=(400, 700), hum=.6, clap=.5)),
    'last':   (4, dict(hyd=1, hook=1, kick=1.1, rumble=1.1, hat=1, open=1, ride=1, clap=1, perc=1, seq=1, seqcut=(2600, 6400), siren=1.1, roll8=1, stab=.8)),
    'ko':     (4, dict(kick=0, ko=1)),
    'after':  (8, dict(kick=0, pad=.75, hum=1, clank=.8, seq=.22, seqcut=(420, 300))),
}
ORDER = ['in', 'groove', 'build', 'drop', 'peak', 'break', 'build2', 'drop2', 'peak2', 'strip']; LOOP = 2
USED = {}

def n_(sec): return int(round(sec * SR))
def rng(tag): return np.random.default_rng(zlib.crc32(tag.encode()))
@functools.lru_cache(None)
def sample(name, start=0., length=None, semi=0, lo=None, hi=None):
    f = f'{LIB}/{name}.flac'; USED[name] = 1
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, 'f4').astype('f8')
    if semi: x = np.interp(np.arange(0, len(x) - 1, 2 ** (semi / 12)), np.arange(len(x)), x)
    k = int(np.argmax(np.abs(x) > .25 * np.abs(x).max())); x = x[max(0, k - 48) + n_(start):]
    if length: x = x[:n_(length)]
    if lo: x = signal.sosfilt(signal.butter(2, lo, 'highpass', fs=SR, output='sos'), x)
    if hi: x = signal.sosfilt(signal.butter(2, hi, 'lowpass', fs=SR, output='sos'), x)
    f_ = min(len(x), n_(.02)); x = x.copy(); x[-f_:] *= np.linspace(1, 0, f_); x /= np.abs(x).max() + 1e-9; x.flags.writeable = False; return x
def env(n, a, d, curve=1.): t = np.arange(n) / SR; return np.minimum(1, t / max(a, 1e-5)) * np.exp(-(t / d) ** curve)
def noise(n, tag, lo, hi): return signal.sosfilt(signal.butter(3, [lo, min(hi, 22000)], 'bandpass', fs=SR, output='sos'), rng(tag).standard_normal(n))
def put(buf, x, t, g=1., p=0.):
    i = n_(t); x = x if x.ndim == 2 else np.stack([x, x], 1)
    if p: x = pan(x, p)
    m = min(len(x), len(buf) - i)
    if m > 0 and i >= 0: buf[i:i + m] += x[:m] * g

# ------------------------------------------------------------------ instruments
ROOT = 46.249           # F#1
def kick():
    n = n_(.42); t = np.arange(n) / SR
    f = ROOT + 150 * np.exp(-t / .021) + 420 * np.exp(-t / .0045); ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) * np.minimum(1, t / .0006) * np.exp(-(t / .21) ** 1.7)
    x += .20 * noise(n, 'click', 1800, 9000) * np.exp(-t / .0032)
    x = np.tanh(x * 2.3) * .92; th = sample('impact/pile_driver_03', length=.16, lo=700, hi=5200); x[:len(th)] += .16 * th; return np.tanh(x * 1.15)
def hat(tag, d, lo=7200):
    n = n_(d * 6); t = np.arange(n) / SR; sq = sum(np.sign(np.sin(2 * np.pi * f * 1.34 * t + i)) for i, f in enumerate((263, 400, 421, 474, 587, 845))) / 6
    x = signal.sosfilt(signal.butter(4, lo, 'highpass', fs=SR, output='sos'), sq * .8 + rng(tag).standard_normal(n) * .5); return x * env(n, .0004, d) * .8
def ride():
    n = n_(.7); t = np.arange(n) / SR; m = sum(np.sin(2 * np.pi * f * t + 1.9 * np.sin(2 * np.pi * f * 1.483 * t)) * np.exp(-t / d) for f, d in ((3130, .30), (4270, .22), (5410, .26), (6890, .18), (8120, .14)))
    return (signal.sosfilt(signal.butter(2, 3000, 'highpass', fs=SR, output='sos'), m) * .16 + noise(n, 'ride', 6000, 15000) * env(n, .0005, .09) * .12)
def clap():
    n = n_(.34); x = np.zeros(n); b = noise(n, 'clap', 620, 3800)
    for d, g in ((0, .6), (.011, .7), (.021, .8), (.031, 1)): k = n_(d); x[k:] += b[:n - k] * np.exp(-np.arange(n - k) / SR / (.006 if d < .03 else .060)) * g
    s = sample('impact/steel_on_steel_04', length=.2, lo=600, hi=8000); x[:len(s)] += s * .30; w = sample('impact/brake_drum_03', length=.22, semi=-3, lo=250, hi=3000); x[:len(w)] += w * .5; return x * .55
def saw(f, n, ph=0.):
    t = np.arange(n) / SR; k = np.arange(1, int(16000 / f) + 1); out = np.zeros(n)
    for i in k: out += np.sin(2 * np.pi * f * i * t + ph * i) / i
    return out * .55
def ladder(x, cut, res):
    """Four-pole low pass with resonance; cut: array in Hz."""
    return _ladder(x.astype('f8'), np.clip(cut, 30, 15000).astype('f8'), float(res))
import numba as nb
@nb.njit(cache=True, fastmath=True)
def _ladder(x, cut, res):
    y = np.empty_like(x); a = b = c = d = 0.
    for i in range(len(x)):
        g = 1 - np.exp(-2 * np.pi * cut[i] / 96000); v = 0.
        for _ in range(2):
            u = np.tanh(x[i] - res * d); a += g * (u - a); b += g * (a - b); c += g * (b - c); d += g * (c - d); v += d
        y[i] = v * .5
    return y
def stab(semis, cut=1500, d=.20):
    n = n_(.9); t = np.arange(n) / SR; x = np.zeros(n)
    for s in semis:
        f = ROOT * 4 * 2 ** (s / 12)
        for k, det in enumerate((-.09, 0, .11)): x += saw(f * 2 ** (det / 12), n, k * 1.7)
    x = x / len(semis) / 2; return ladder(x * 1.6, 180 + cut * np.exp(-t / d), 1.9) * env(n, .002, .30) * .9

HAT = [hat(f'h{i}', .020 + .004 * (i % 3)) for i in range(4)]; OPENS = [hat('o', .062, 6000), hat('o2', .050, 6800), hat('o3', .070, 5400)]; RIDE = ride(); CLAP = clap(); KICK = kick()
LINES = [None, [0, 0, None, 7, None, None, 12, 0, None, 3, None, 0, 15, None, 10, None], [0, None, 12, 0, None, 15, None, 0, 19, None, 0, None, 12, 10, None, 3]]        # the answer after the break: other accents, octave jumps
SEQ = [0, None, 0, 12, None, 0, 10, None, 0, None, 3, 0, None, 12, None, 7]         # the hypnotic line; it turns against the bar every second time
PERC = [('impact/tank_machine_04', 3, -4), ('impact/steel_on_steel_02', 7, 0), ('impact/hung_metal_05', 10, 3), ('impact/brake_drum_03', 14, -2)]

def spread(x, sec):      # the same sound a moment later, opposite in the two ears: wide, and gone in mono
    k = n_(sec); y = np.zeros_like(x); y[k:] = x[:-k]; y[:, 1] *= -1; return eq(y, [('hp', 500)])
def section(name):
    bars, k = SECTIONS[name]; g = lambda q, d=0.: k.get(q, d); L = bars * BAR; N = n_(L + TAIL); z = lambda: np.zeros((N, 2)); beats = bars * 4; stop = beats - g('gap')
    bus = {q: z() for q in ('kick', 'low', 'top', 'perc', 'syn', 'pad', 'fx')}; duck = np.ones(N)
    when = [b for b in range(beats) if g('kick') and b >= g('kickfrom') and b < stop]
    for b in when:
        put(bus['kick'], KICK, b * BEAT, g('kick')); i = n_(b * BEAT); m = min(n_(BEAT * 1.02), N - i); t = np.arange(m) / SR
        duck[i:i + m] = np.minimum(duck[i:i + m], .10 + .90 * np.clip((t - .045) / .20, 0, 1) ** 1.3)
    if g('hp'):          # the build takes the ground away
        a, b_ = g('hp')
        q = np.clip(np.arange(N) / n_(stop * BEAT), 0, 1); hi = signal.sosfilt(signal.butter(2, b_, 'highpass', fs=SR, output='sos'), bus['kick'], axis=0); bus['kick'] = bus['kick'] * (1 - q ** 2)[:, None] + hi * (q ** 2)[:, None]
    # rumble: the kick in a dark room, pressed, with a hole for the next kick
    if when and g('rumble'):
        r = conv(bus['kick'].astype('f4') * .5, ir(1.5, .012, 2.2, 1.6, .25, 4)); r = signal.sosfilt(signal.butter(4, [32, 118], 'bandpass', fs=SR, output='sos'), r, axis=0); r = r / (np.abs(r).max() + 1e-9)
        for b in range(int(stop) * 4):
            if b % 4 and b >= g('kickfrom') * 4: n = n_(S16 * .95); t = np.arange(n) / SR; put(bus['low'], np.sin(2 * np.pi * ROOT * t) * np.minimum(1, t / .006) * np.clip((n / SR - t) / .02, 0, 1), b * S16, .30 if b % 4 == 2 else .22)
        low = np.tanh((bus['low'] + r * .75) * 1.9) * .62; body = signal.sosfilt(signal.butter(2, [88, 230], 'bandpass', fs=SR, output='sos'), np.tanh(bus['low'] * 7), axis=0); bus['low'] = (low + body * .30) * duck[:, None] * g('rumble'); bus['low'][n_(stop * BEAT + .04):] *= np.exp(-np.arange(N - n_(stop * BEAT + .04)) / SR / .05)[:, None]
    R = rng(name)
    for b in range(int(stop) * 4):
        t = b * S16; sw = .008 if b % 2 else 0; on = b >= g('hatfrom') * 4
        if g('hat') and on: put(bus['top'], HAT[R.integers(4)], t + sw, g('hat') * [.30, .20, .10, .24][b % 4] * R.uniform(.8, 1.1), .25 if b % 2 else -.2)
        if g('open') and b % 4 == 2 and b >= g('openfrom') * 4: put(bus['top'], OPENS[(b // 4) % 3], t, .31 * g('open') * R.uniform(.85, 1.05), (-.12, .16, .05)[(b // 4) % 3])
        if g('ride') and b % 4 == 2 or g('ride') >= .9 and b % 8 == 7: put(bus['top'], RIDE, t, .50 * g('ride') * (1 if b % 4 == 2 else .5), .3)
        if g('clap') and b % 8 == 4 and b >= g('clapfrom') * 4: put(bus['perc'], CLAP, t, .62 * g('clap'))
        if g('perc'):
            for i, (f, at, semi) in enumerate(PERC):
                if (b * 5 + (b // 64) * 3) % 16 == at and R.random() < .85: put(bus['perc'], sample(f, length=.35, semi=semi, lo=350), t + sw, g('perc') * R.uniform(.10, .19), (-.7, .6, .35, -.4)[i])
        if g('stab') and b >= g('stabfrom') * 4:
            bar = b // 16; p = b % 16
            if p in ((3, 6, 11), (3, 6, 11), (2, 6, 9), (3, 6, 9, 12))[bar % 4] and not (g('hook') and b >= (g('hook') - 1) * 4 and bar % 2): put(bus['syn'], stab((0, 3, 7, 10) if bar % 8 < 6 else (-2, 3, 5, 10), 900 + 2000 * (.5 - .5 * np.cos(b / 128 * 2 * np.pi * 1.5))), t, .33 * g('stab') * (1 if p != 6 else .7))
    if g('hyd'):            # presses and valves between the beats, another figure in every bar
        press, valve = sample('impact/hung_metal_03', length=.30, semi=-7, lo=120, hi=5000), sample('pneumatic/exhaust_vent_05', length=.16, lo=700, hi=9000)
        for bar in range(int(stop) // 4):
            for p in ((7, 14), (3, 10), (7, 13, 15), (5, 10, 14))[bar % 4]: put(bus['perc'], np.tanh(press * 3) * .5, (bar * 16 + p) * S16, .34 * g('hyd'), .3 if p % 2 else -.3)
            for p in (6, 14) if bar % 2 else (2, 11): put(bus['perc'], valve, (bar * 16 + p) * S16, .22 * g('hyd'), -.4 if p % 4 else .4)
    if g('hook'):           # the call of the arena: two notes, struck on a steel pipe and answered an octave higher
        for b in range(int(stop) * 4):
            p = b % 32
            if b < (g('hook') - 1) * 4 or p not in (0, 3, 6, 11, 16, 19, 22, 24, 27): continue
            semi = {0: 0, 3: 0, 6: 3, 11: 0, 16: 0, 19: 0, 22: 10, 24: 12, 27: 3}[p]; low = b // 32 % 2; n = n_(.5); t = np.arange(n) / SR; f = ROOT * (3.9999 if low else 8) * 2 ** (semi / 12); x = (np.sin(2 * np.pi * f * t + 2.6 * np.exp(-t / .09) * np.sin(2 * np.pi * f * 2.76 * t)) * np.exp(-t / .16) + .5 * np.sin(2 * np.pi * f * .5 * t + 3 * np.exp(-t / .05) * np.sin(2 * np.pi * f * t)) * np.exp(-t / .12)) * np.minimum(1, t / .001); x = np.tanh(x * (5.5 if low else 2.4)) * (.42 if low else .46)      # every second call comes from below, torn by its own amplifier
            put(bus['syn'], x, b * S16, .46, .25 if p % 2 else -.15); h = sample('impact/steel_on_steel_02', length=.18, semi=semi - 5, lo=500, hi=6000); put(bus['syn'], h, b * S16, .12)
    if g('motif'):          # the bell and the gate of the break come back as rhythm
        for b in range(int(stop) * 4):
            p = b % 32
            if p in (0, 6, 12, 22, 27): put(bus['syn'], sample('impact/hung_metal_03', length=.42 if p else .8, semi=(-7, -7, -4, -9, -7)[(0, 6, 12, 22, 27).index(p)], lo=160, hi=5200), b * S16, .40 * g('motif'), (-.55, .55, .2, -.3, .7)[(0, 6, 12, 22, 27).index(p)])
            if p in (10, 26): put(bus['syn'], sample('impact/gate_close_02', length=.30, semi=-5, lo=120, hi=3800), b * S16, .42 * g('motif'), -.4)
    if g('seq'):
        n = N; x = np.zeros(n); e = np.zeros(n); start = 0
        for b in range(int(stop) * 4):
            s = (LINES[g('line')] if g('line') else SEQ)[(b + (b // 32) * (0 if g('line') else 1)) % 16]
            if s is None or b < g('seqfrom') * 4: continue
            m = n_(S16 * (1.7 if b % 8 == 3 else .85)); i = n_(b * S16); t = np.arange(m) / SR; f = ROOT * 2 * 2 ** (s / 12); w = np.clip((m / SR - t) / .012, 0, 1) * np.minimum(1, t / .002)
            x[i:i + m] += saw(f, m) * w + .35 * np.sign(np.sin(np.pi * f * t)) * w; e[i:i + m] = np.maximum(e[i:i + m], np.exp(-t / .075) * (1.3 if b % 16 in (3, 10) else .8))
        a, b_ = g('seqcut'); q = np.clip(np.arange(n) / n_(stop * BEAT), 0, 1); cut = a * (b_ / a) ** q; y = ladder(x * .8, cut * (.55 + 1.5 * e), 2.9); y = np.tanh(y * 2.2) * .30 * g('seq'); y = np.stack([y, y], 1).astype('f4')
        bus['syn'] += y + delay(y, S16 * 3, .42, 3600, 420) * .45
    if g('roll'):
        n = n_(.11); hit = noise(n, 'roll', 420, 7000) * env(n, .0006, .035) + .6 * np.sin(2 * np.pi * 196 * np.arange(n) / SR) * env(n, .0005, .03)
        ROLL0 = stop * .5; b = ROLL0; METAL = [sample(f, length=.11, semi=e, lo=300, hi=5200) for f in ('impact/steel_on_steel_04', 'impact/hung_metal_05', 'impact/tank_machine_04') for e in (0, 3, -4)]
        while b < stop - .01:
            q = max(0, (b - ROLL0) / (stop - ROLL0)); i = int(round(b * 8)); h = METAL[(i * 5 + i // 3) % len(METAL)]; put(bus['fx'], h, b * BEAT, (.13 + .30 * q) * R.uniform(.6, 1.15), .5 * (-1) ** i); b += .75 if q < .5 else .5 if q < .72 else .25 if stop - b > 2 else .125 if stop - b <= .5 else .25
    if g('roll8'):
        n = n_(.07); hit = noise(n, 'r8', 900, 8000) * env(n, .0006, .022)
        for b in range(beats * 4): put(bus['fx'], hit, b * S16, .11 + .10 * (b % 4 == 3) + .10 * ((b // 4) % 4 == 3))
    if g('riser'):
        n = n_(stop * BEAT); q = np.arange(n) / n; x = noise(n, 'riser', 300, 15000); f = 200 * 2 ** (q * 4.2); w = 2 * np.pi * np.cumsum(ROOT * 4 * 2 ** (q * 2 + .06 * np.sin(q * 90))) / SR; x = ladder(x, f * 8, 1.6) * q ** 2.2 * .16 + np.sin(w + 2.2 * q * np.sin(w * 1.5)) * q ** 3 * .24; put(bus['fx'], x, 0, .75 * g('riser'))
        if g('gap'):       # the brake lets go: a pitched hydraulic release falls into the silence
            n = n_(BEAT * 1.6); t = np.arange(n) / SR; q = t / t[-1]; w = 2 * np.pi * np.cumsum(ROOT * 16 * 2 ** (-3 * q ** .6)) / SR; x = (np.sin(w + 3 * np.exp(-t / .2) * np.sin(w * 1.41)) * .30 + noise(n, 'valve', 1200, 6000) * .10) * np.exp(-t / .22) * np.minimum(1, t / .003); put(bus['fx'], x, stop * BEAT, .8)
        if not g('dry'): put(bus['fx'], sample('pneumatic/exhaust_vent_03', length=1.4, lo=300), stop * BEAT, .34)                                  # the machine breathes out in the dark
        rev = sample('percussion/suscymb1_hit_fff1_01', length=1.7, lo=700)[::-1]; put(bus['fx'], rev if not g('dry') else rev * 0, beats * BEAT - len(rev) / SR, .30)
    if g('crash'):
        put(bus['fx'], sample('percussion/suscymb1_hit_fff1_01', length=1.6, lo=900, hi=7000), 0, .13 * g('crash')); put(bus['fx'], sample('impact/metal_boom_01', length=2.6, hi=2600), 0, .42 * g('crash')); put(bus['fx'], sample('impact/sheet_change_02', length=1.5, hi=3200), 0, .24 * g('crash'))
    if g('siren'):
        n = N; t = np.arange(n) / SR; lfo = signal.sawtooth(2 * np.pi * t / (BEAT * 2), .5); f = ROOT * 8 * 2 ** ((lfo * 1.0) / 12); x = saw(200, 8) * 0; ph = 2 * np.pi * np.cumsum(f) / SR; x = np.sin(ph + 2.2 * np.sin(ph * 1.5)); gate = np.interp((t / S16) % 1, [0, .04, .55, .7, 1], [0, 1, 1, 0, 0]) * np.array([1, 0, 0, 1, 0, 0, 1, 0])[(t / S16).astype(int) % 8]
        y = signal.sosfilt(signal.butter(2, [700, 4200], 'bandpass', fs=SR, output='sos'), x * gate) * .12 * g('siren') * (t < L); y = np.stack([y, y], 1).astype('f4'); bus['syn'] += y + delay(y, S16 * 3, .5, 4200, 700) * .6
    if g('pad'):
        t = np.arange(N) / SR; x = z()
        for i, s in enumerate((0, 7, 12, 15, 22)):
            for c in (0, 1): f = ROOT * 2 * 2 ** (s / 12) * (1 + (.0023 if c else -.0021) * (i % 2 * 2 - 1)); x[:, c] += saw(f, N, i * 2.1 + c) / (1.4 + i * .3)
        cut = 240 + 620 * (.5 - .5 * np.cos(2 * np.pi * t / L)) + 120 * np.sin(2 * np.pi * t / 5.3); x = np.stack([ladder(x[:, c] * .5, cut * (1 + .1 * c), .8) for c in (0, 1)], 1); e = np.minimum(1, t / 1.2) * np.clip((L + 1.2 - t) / 1.6, 0, 1); bus['pad'] += x * e[:, None] * .34 * g('pad') * (duck * .7 + .3)[:, None]
    if g('hum'):
        h = sample('hum/' + HUM, lo=40, hi=1400); r = np.tile(h, int(np.ceil(N / len(h))) + 1)[:N]; e = np.minimum(1, np.arange(N) / SR / .05) * np.clip((L + .8 - np.arange(N) / SR) / 1.2, 0, 1); bus['pad'] += np.stack([r, np.roll(r, 7000)], 1) * e[:, None] * .055 * g('hum') * (duck * .8 + .2)[:, None]
    if g('clank'):
        for b, f, s, p in ((2, 'impact/hung_metal_03', -7, .5), (9.5, 'impact/gate_close_02', -5, -.6), (15, 'impact/tank_machine_07', -9, .1), (18.5, 'anvil/orchestral_02', -12, .7), (25, 'impact/crane_bang_01', -4, -.4)):
            if b < beats: put(bus['fx'], sample(f, length=2.5, semi=s, lo=90), b * BEAT, .26 * g('clank'), p)
    if g('ko'):
        put(bus['fx'], eq(np.stack([sample('impact/sheet_change_02', length=2.5, semi=-5)] * 2, 1).astype('f4'), [('peak', 2900, -9, 5), ('hs', 3800, -4)]), 0, .55); put(bus['fx'], eq(np.stack([sample('impact/metal_boom_01', length=4, semi=-7)] * 2, 1).astype('f4'), [('peak', 2900, -8, 5)]), 0, .62); put(bus['fx'], sample('impact/concrete_slam_01', length=2, semi=-3), .01, .6)
        n = n_(3.6); t = np.arange(n) / SR; put(bus['kick'], np.tanh(1.6 * np.sin(2 * np.pi * np.cumsum(ROOT * (.62 + .9 * np.exp(-t / .5))) / SR)) * np.exp(-t / .62) * np.minimum(1, t / .002), 0, .8)
        n = n_(1.3); t = np.arange(n) / SR; q = t / 1.3; put(bus['syn'], ladder(saw(ROOT * 4, n) * 1.2, 2600 * (1 - q) ** 2 + 90, 2.2) * (1 - q) ** 1.5 * np.interp(np.cumsum(np.interp(q, [0, 1], [9, 1.2])) / SR % 1, [0, .5, .52, 1], [1, 1, .15, .15]), .02, .22)   # the sequence runs down like a stopped machine
        put(bus['fx'], sample('pneumatic/exhaust_vent_05', length=2.4, lo=200), 1.4, .16)
        t = np.arange(N) / SR; x = np.stack([ladder(sum(saw(ROOT * 2 * 2 ** (s / 12) * (1 + .002 * c), N, s + c) for s in (0, 7, 15)) * .2, np.full(N, 420.), .8) for c in (-1, 1)], 1); bus['pad'] += x * (np.clip((t - 3.2) / 3.6, 0, 1) * np.clip((L + 1.2 - t) / 1.6, 0, 1))[:, None] * .34
    hall = ir(2.6, .018, 1.35, 1.8, .45, 9); room = ir(.9, .006, 1.1, .9, .6, 2)
    f = lambda q: bus[q].astype('f4')
    syn = eq(f('syn'), [('hp', 130), ('peak', 420, -2, 1)]); syn = width(syn, 1.5) + spread(syn, .011) * .35; syn = (syn + conv(syn, hall) * .42) * (duck * .55 + .45)[:, None]
    perc = width(f('perc'), 1.3); perc = perc + conv(perc, room) * .35 + conv(eq(perc, [('hp', 500)]), hall) * .16
    top = eq(f('top'), [('hp', 380), ('hs', 9500, -1.5)]); top = top + spread(top, .013) * .30 + conv(top, room) * .16
    fx = f('fx'); fx = fx + conv(eq(fx, [('hp', 180)]), hall) * (.75 if g('ko') or g('clank') else .28)
    pad = f('pad')
    if when and name not in ('build2',):          # the empty hall of the break stays behind the beat
        a = conv(np.stack([np.tile(sample(q, length=2.4, semi=e, lo=260, hi=2600), 1) for q, e in (('impact/hung_metal_03', -12), ('impact/crane_bang_01', -9))][:1] * 2, 1).astype('f4'), ir(4., .03, 1.2, 2., .5, 12)[:n_(2.4)]); bed = np.zeros((N, 2), 'f4')
        for b in range(0, beats, 8): put(bed, a, (b + 3) * BEAT, 1.)
        pad = pad + bed / (np.abs(bed).max() + 1e-9) * .05 * (duck * .8 + .2)[:, None]
    pad = pad.astype('f4'); pad = pad + conv(pad, hall) * .5
    low = eq(f('kick') * .86 + f('low') * .80, [('hp', 28), ('peak', 58, 1.5, 1)]); low = np.repeat(low.mean(1, keepdims=True), 2, 1)
    mix = low * .83 + syn * 1.16 + perc * .95 + top * .62 + fx * .9 + pad
    if g('fade'): mix *= np.minimum(1, .55 + .45 * np.arange(N) / n_(L))[:, None].astype('f4')
    mix = comp(mix, -13, 1.9, .018, .14, 1.5); mix = eq(mix, [('peak', 260, -1.5, .8), ('hs', 7000, 1.2)]); u = signal.resample_poly(mix, 2, 1, axis=0); u = np.tanh(u * 1.25) / np.tanh(1.25) * .84; mix = signal.resample_poly(u, 1, 2, axis=0)[:N]
    fo = n_(.25); mix[-fo:] *= np.linspace(1, 0, fo)[:, None]; mix[:24] *= np.linspace(0, 1, 24)[:, None]; return mix.astype('f4')
HUM = sorted(os.listdir(f'{LIB}/hum'))[0][:-5]; STEAM = sorted(os.listdir(f'{LIB}/steam'))[0][:-5]

if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True); names = sys.argv[2:] or list(SECTIONS)
    for q in names:
        x = section(q); wavfile.write(f'{out}/{q}.wav', SR, (np.clip(x, -1, 1) * 32767).astype('i2')); print(q, SECTIONS[q][0], 'bars', round(len(x) / SR, 2), 's rms', round(20 * np.log10(np.sqrt((x[:n_(SECTIONS[q][0] * BAR)] ** 2).mean()) + 1e-9), 1), 'dB peak', round(float(np.abs(x).max()), 2), flush=True)
    json.dump(dict(bpm=BPM, order=ORDER, loop=LOOP, sections={q: v[0] * 4 for q, v in SECTIONS.items()}, samples=sorted(USED)), open(f'{out}/track.json', 'w'), indent=1)
