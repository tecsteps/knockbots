#!/usr/bin/env python3
"""make_generated_music.py WORK_DIR [piece ...]: themes made with OpenAI Sound (library/generated/music_<piece>.flac) into the segments and layers the game's music player needs.
Bars are found by listening for the beat; the loop is closed on the bar line. The take is one finished mix, the player wants three layers: base = what sounds on (harmonic part),
fight = what is struck (the rest; base + fight is exactly the take), final = the struck part again, pressed and brighter, for the last seconds. Layout of segments as in design/music/tools/export.py."""
import json, os, sys, numpy as np, soundfile as sf
from scipy.ndimage import median_filter
from scipy.signal import stft, istft, butter, sosfiltfilt, resample_poly
me = os.path.dirname(os.path.abspath(__file__)); LIB = me + '/../../library/generated/'; SR = 48000; X = 960
#              bpm asked, bars per segment, bars before the loop, bars of the loop
PIECES = json.load(open(me + '/../music/generated.json')) if os.path.exists(me + '/../music/generated.json') else {}
def grid(x, bpm):
    """exact tempo and the time of the first beat: the comb of beats with the most struck energy under it"""
    y = resample_poly(x.mean(1), 1, 4); fs = SR / 4; h = 64; n = 512; F = np.lib.stride_tricks.sliding_window_view(np.pad(y, (n // 2, n // 2)), n)[::h] * np.hanning(n); M = np.log1p(200 * np.abs(np.fft.rfft(F))); o = np.maximum(np.diff(M, axis=0, prepend=M[:1]), 0).sum(1); o = np.convolve(o, np.hanning(9), 'same'); r = fs / h; T = np.arange(len(o)) / r; best = (-1,)
    for b in np.arange(bpm - .3, bpm + .3, .01):
        P = 60 / b; k = np.arange(int(len(o) / r / P) - 1)
        for ph in np.arange(-.06, .12, .004): v = np.interp(ph + k * P, T, o).sum() / len(k); best = max(best, (v, round(b, 2), round(ph, 3)))
    return best, o.mean()
def split(x):
    f, t, Z = stft(x.T, SR, nperseg=4096, noverlap=3072); A = np.abs(Z).mean(0); H = median_filter(A, (1, 23)); P = median_filter(A, (31, 1)); m = H ** 2 / (H ** 2 + (1.4 * P) ** 2 + 1e-12); y = istft(Z * m, SR, nperseg=4096, noverlap=3072)[1].T[:len(x)]; y = np.pad(y, ((0, len(x) - len(y)), (0, 0))); return y, x - y
def press(x):
    e = np.sqrt(np.convolve((x ** 2).mean(1), np.ones(960) / 960, 'same')) + 1e-4; g = (e / e.max()) ** -.45; return sosfiltfilt(butter(1, 180, 'hp', fs=SR, output='sos'), x, 0) * g[:, None]
def lufs(x, f):
    import subprocess; sf.write(f, x, SR, subtype='FLOAT'); e = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', f, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr; return float(e.split('I:')[-1].split()[0])
def seams(x, bar, off, lead, n):
    """how alike the music is after the loop's end and at its start (0..1), for the choice of the loop"""
    a, b = (int((off + k * bar) * SR) for k in (lead, lead + n)); L = int(bar * SR); u, v = x[a - L // 2:a], x[b - L // 2:b]; q = lambda z: np.log1p(50 * np.abs(np.fft.rfft(z.mean(1)))[:20000].reshape(-1, 40).mean(1)); return float(np.corrcoef(q(u), q(v))[0, 1])
if __name__ == '__main__':
    OLD = json.load(open(me + '/../dist/content.json'))['clips']; W = sys.argv[1]; defs = me + '/../music/content'; os.makedirs(W, exist_ok=True)
    for name in sys.argv[2:] or PIECES:
        d = PIECES[name]; x, s = sf.read(LIB + f"music_{d['take']}.flac"); assert s == SR; (_, bpm, off), _ = grid(x, d['bpm']); beat = 60 / bpm; bar = 4 * beat; sg = d['segment']; lead = d['lead']; n = d['loop']; off += d.get('shift', 0) * beat; total = lead + n
        print(name, 'bpm', bpm, 'first beat at', off, 's; loop', lead, '..', total, 'bars, ends at', round(off + total * bar, 2), 'of', round(len(x) / SR, 2), 's; likeness at the seam', round(seams(x, bar, off, lead, n), 3))
        assert off + total * bar <= len(x) / SR and n % sg == 0 == lead % sg
        x = x * 10 ** ((-17.3 - lufs(x, W + '/l.wav')) / 20); a0 = max(0, int(round(off * SR))); x = x[a0:]; x = np.pad(x, ((0, SR), (0, 0))); base, fight = split(x); final = press(fight); final *= 10 ** ((lufs(x, W + '/l.wav') - 11 - lufs(final, W + '/l.wav')) / 20)
        up = np.sqrt(np.linspace(0, 1, X))[:, None]; lin = np.linspace(0, 1, X)[:, None]; L = sg * bar; at = lambda k: int(round(k * L * SR)); N = total // sg; first = lead // sg; tail = int(.6 * SR); stems = {}
        for k, y in dict(base=base, fight=fight, final=final).items():
            y = np.tanh(y * .98); ids = []
            for i in range(N):
                z = y[at(i):at(i + 1) + X].copy(); z[-X:] *= lin[::-1]
                if i: z[:X] *= lin
                else: z[:48] *= lin[::20]
                ids.append((f'{k}_{i:02d}' if i else f'{k}_start', z))
            z = y[at(first):at(first + 1) + X].copy(); z[:X] *= lin; z[-X:] *= lin[::-1]; r = y[at(N):at(N) + tail] * np.linspace(1, 0, tail)[:, None] ** 2; r[:X] *= lin; z[:tail] += r * .6; ids.append((f'{k}_again', z))
            for f, z in ids: p = f'{W}/clips/music/{name}/{f}.flac'; os.makedirs(os.path.dirname(p), exist_ok=True); sf.write(p, np.clip(z, -1, 1), SR, subtype='PCM_16')
            stems[k] = [f'music/{name}/{f}' for f, _ in ids]
        full = np.concatenate([(base + fight)[at(0):at(N)], (base + fight)[at(first):at(first + 3)]]); sf.write(f'{W}/{name}_loop.wav', full, SR); K = dict(gain=1, length=round(L, 6), beat=round(beat, 7))
        D = dict(note=f'made with OpenAI Sound; {bpm} bpm, {total} bars, the first {lead} are heard once', **K, loopFrom=first + 1, stems=stems, by=dict(fight=dict(param='fight', curve=[[0, -60], [1, 0]]), final=dict(param='intensity', curve=[[.55, -60], [.62, 0]])), switch=dict(fight=1, final=4), result={k: f'{name}_{k}' for k in ('win', 'lose', 'draw')})
        os.makedirs(W + '/content/music', exist_ok=True); json.dump(D, open(f'{W}/content/music/{name}.json', 'w'), indent=1)
        # Endings: two bars and a chord that rings out, then the calm layer fades in. Where no new ending exists the recorded one stays and rings out alone first, because it is in another key.
        for i, k in enumerate(('win', 'lose', 'draw')):
            if 'endings' in d:
                a = d['endings'] + i * 16; e = sf.read(LIB + 'music_endings.flac')[0][a * SR:(a + 14) * SR]; e = e * 10 ** ((-16.5 - lufs(e[:7 * SR], W + '/l.wav')) / 20); q = np.convolve(np.abs(e).max(1), np.ones(4800) / 4800, 'same'); e = e[:np.nonzero(q > q.max() * .003)[0][-1]]; e[-9600:] *= np.linspace(1, 0, 9600)[:, None]; e[:48] *= lin[::20]
                p = f'{W}/clips/music/{name}/{k}.flac'; sf.write(p, np.clip(np.tanh(e * .98), -1, 1), SR, subtype='PCM_16'); start = np.ceil(len(e) / SR / beat - 1) * beat
            else: start = np.ceil(OLD[f'music/{name}/{k}']['duration'] / beat) * beat
            json.dump(dict(note='ending, then the calm layer', **K, loopFrom=first + 2, stems=dict(base=[f'music/{name}/{k}', *stems['base']]), direct=True, first=round(float(start), 6), rise=round(8 * beat, 6)), open(f'{W}/content/music/{name}_{k}.json', 'w'), indent=1)
        print('  LUFS all', lufs(base + fight, W + '/l.wav'), 'base', lufs(base, W + '/l.wav'), 'fight', lufs(fight, W + '/l.wav'), 'final', lufs(final, W + '/l.wav'))
