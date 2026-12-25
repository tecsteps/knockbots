"""cut.py: what make_touch.py and make_fx.py share: cutting blows out of the library, writing clips, packing them into one file for the page."""
import json, os, subprocess, sys, glob
me = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, me + '/../../design/world'); sys.dont_write_bytecode = True
import numpy as np, soundfile as sf
import dsp
from dsp import *
OUT = me + '/../clips'; DIST = me + '/../dist'
def unit(x): return x / np.abs(x).max()
def hit(p, st=0, b=1.4, where='impact/'): return unit(strike(speed(load(where + p, 0, b), st)))
def damped(x, rt): return x * np.exp(-np.arange(len(x)) / SR * 6.9 / rt)[:, None]
def wobble(x, hz, depth, fall):      # a spring that swings while it sounds
    t = np.arange(len(x)) / SR; p = np.cumsum(2 ** (depth * np.sin(2 * np.pi * hz * t) * np.exp(-t * fall) / 12)); i = np.minimum(p, len(x) - 2); k = i.astype(int); f = (i - k)[:, None]; return x[k] * (1 - f) + x[k + 1] * f
def part(made, name, takes, long, top=-3, low=45, soft=False):
    for i, make in enumerate(takes, 1):
        start(name); x = make()[:int(long * SR)]; x = fade(hp(x, low), .01 if soft else .0003, min(.25, len(x) / SR * .5)).mean(1); a = np.abs(x); k = 0 if soft else max(0, int(np.argmax(a > .2 * a.max())) - 20); x = x[k:]; x = x / np.abs(x).max() * amp(top); sf.write(f'{OUT}/{name}_{i}.flac', x, SR, subtype='PCM_16'); made[f'{name}_{i}'] = sorted(set(dsp._log)); X = np.abs(np.fft.rfft(x)) ** 2; f = np.fft.rfftfreq(len(x), 1 / SR); print(f'{name}_{i:<3d} {len(x) / SR:4.2f} s  loudest {f[X.argmax()]:5.0f} Hz')
def loop(made, name, make, long, top=-12, low=60, xf=.4):
    """A sound that goes on: its end runs into its beginning."""
    start(name); x = hp(make(), low)[:int((long + xf) * SR)].mean(1); n = int(xf * SR); t = np.linspace(0, 1, n); y = x[:-n].copy(); y[:n] = y[:n] * np.sqrt(t) + x[-n:] * np.sqrt(1 - t); y = y / np.abs(y).max() * amp(top); sf.write(f'{OUT}/{name}_1.flac', y, SR, subtype='PCM_16'); made[f'{name}_1'] = sorted(set(dsp._log)); print(f'{name}   {len(y) / SR:.2f} s, loop')
def pack(made, name, rate):
    index, blob = {}, b''
    for n in made:
        b = subprocess.run(['ffmpeg', '-v', 'error', '-i', f'{OUT}/{n}.flac', '-c:a', 'libopus', '-b:a', rate, '-map_metadata', '-1', '-fflags', '+bitexact', '-f', 'webm', '-'], capture_output=True, check=True).stdout; index[n] = [len(blob), len(b), round(sf.info(f'{OUT}/{n}.flac').duration, 4)]; blob += b
    open(f'{DIST}/{name}.bin', 'wb').write(blob); json.dump(index, open(f'{DIST}/{name}.json', 'w')); json.dump(made, open(f'{OUT}/{name}.sources.json', 'w'), indent=1); print(name, len(index), 'clips', len(blob) // 1024, 'KB')
os.makedirs(OUT, exist_ok=True); os.makedirs(DIST, exist_ok=True)
L = lambda *a: mix(list(a))
