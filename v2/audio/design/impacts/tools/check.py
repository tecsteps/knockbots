#!/usr/bin/env python3
"""check.py CLIPS_DIR [REND_DIR]: limits every clip must keep. Fails (exit 1) when one is broken.
separation  the nearest other family by spectrum in three windows (0-62, 62-250, 250-750 ms) must be the own one, leave one out,
            for floors, stage edges and armours. This measures difference, not whether a listener can name the surface.
target      share under 200 Hz, spectral centre and 20 dB decay of each machine's armour against WANT in armour.py; heavier plate = more low end
late spike  no isolated snap late in a clip that is as loud as the blow itself
windows     the same stretch of recording must not come back in another take, at any place"""
import glob, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, soundfile as sf
from scipy import signal
import armour
from kit import SR, again, alike, low_share, d20, quiet
I = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); D = sys.argv[1]; fam, bad, out = {}, [], {}
ARENAS = ['neon_heights', 'sunset_shrine', 'ironworks', 'earthrise', 'lost_circuit']; NEED = 80
db = lambda v: 20 * np.log10(v + 1e-9)


def spec(x):
    x = np.pad(x[:SR], (0, max(0, SR - len(x)))); e = np.geomspace(60, 14000, 19); o = []
    for a, b in ((0, 3000), (3000, 12000), (12000, 36000)):
        f, p = signal.welch(x[a:b], SR, nperseg=min(2048, b - a), nfft=4096); o.append([10 * np.log10(p[(f >= u) & (f < v)].sum() + 1e-9) for u, v in zip(e, e[1:])])
    o = np.array(o); return (o - o[0].mean()).ravel()
def separation(name, fams, need=NEED):
    X = np.array([spec(x) for v in fams.values() for x in v]); y = np.array([k for k, v in fams.items() for _ in v]); ks = list(fams); wrong = []
    for i in range(len(X)):
        d = np.abs(X - X[i]).mean(1); own = np.arange(len(X)) != i; p = min(ks, key=lambda k: d[(y == k) & own].mean())
        if p != y[i]: wrong.append(f'{y[i]}>{p}')
    r = 100 * (1 - len(wrong) / len(X)); out[f'separation {name}'] = round(r); print(f'separation {name:14s} {r:3.0f} % (chance {100 / len(ks):.0f} %)', ' '.join(wrong))
    if r < need: bad.append(f'separation {name} {r:.0f} % < {need} %')
def spike(x):
    """Loudest 3 ms rise after 0.4 s against the loudest one of the first 0.15 s, in dB."""
    e = np.sqrt(signal.fftconvolve(x ** 2, np.ones(144) / 144, 'same') + 1e-12); med = signal.medfilt(e[::48], 41); s = e[::48]; late = [db(s[i]) for i in range(400, len(s)) if s[i] > 5 * med[i]]; return (max(late) if late else -99) - db(s[:150].max())


for f in sorted(glob.glob(D + '/**/*.flac', recursive=True)):
    x, sr = sf.read(f); k = os.path.relpath(f, D)[:-8]; fam.setdefault(k, []).append(x); p = np.abs(x).max(); n = k + f[-8:-5]
    if sr != SR or x.ndim > 1: bad.append(f'{n}: format')
    if not .8 < p < .9: bad.append(f'{n}: peak {p:.2f}')
    if abs(x.mean()) > .002: bad.append(f'{n}: DC {x.mean():.4f}')
    if np.abs(x[-20:]).max() > .003: bad.append(f'{n}: does not end in silence')
    if ((np.diff(x) == 0) & (np.abs(x[1:]) > p * .98)).sum() > 3: bad.append(f'{n}: flat tops')
    if any(s in k for s in ('/hit', '/heavy', '/light', 'contact', '/slam', '/fall', '/part', '/wall', 'backhand', 'skull', 'stamp')):
        s = spike(x); a = np.sqrt(signal.fftconvolve(x ** 2, np.ones(96) / 96, 'same') + 1e-12); on = np.argmax(a > .5 * a[:int(.3 * SR)].max()) / 48
        if s > -9: bad.append(f'{n}: late snap only {-s:.0f} dB under the blow')
        if on > 12: bad.append(f'{n}: blow arrives {on:.0f} ms late')
for kind in ('heavy', 'light'): separation(kind, {r: fam[f'robots/{r}/{kind}'] for r in armour.P})
separation('signature hit', {r: fam[f'robots/{r}/hit'] for r in armour.P})
for kind in ('slam', 'fall', 'part', 'wall'): separation(kind, {a: fam[f'floors/{a}/{kind}'] for a in ARENAS})
lows = {}
for r, w in armour.WANT.items():
    for j, kind in enumerate(('heavy', 'light')):
        v = np.array([(*low_share(x), d20(x)) for x in fam[f'robots/{r}/{kind}']]); m = np.median(v, 0); t = w[j]; lows[r, kind] = m[0]; out[f'target {r} {kind}'] = dict(low=round(m[0], 2), centre=round(m[1]), decay=round(m[2]), want=t)
        print(f'target {r:7s} {kind} low {m[0]:.2f}/{t[0]:.2f}  centre {m[1]:5.0f}/{t[1]:4d}  decay {m[2]:4.0f}/{t[2]:3d} ms')
        if abs(m[0] - t[0]) > .12 or not .7 < m[1] / t[1] < 1.45 or not .5 < m[2] / t[2] < 1.8: bad.append(f'target {r} {kind} missed')
for h, l in (('titan', 'brass'), ('brass', 'frost'), ('volt', 'viper'), ('onyx', 'ronin'), ('frost', 'halo')):
    if lows[h, 'heavy'] <= lows[l, 'heavy']: bad.append(f'{h} has less low end than {l}')
for k, v in fam.items():
    pairs = [(i, j) for i in range(len(v)) for j in range(i)]; c = [alike(v[i], v[j]) for i, j in pairs]; z = [quiet(x) for x in v]; g = [again(z[i], z[j]) for i, j in pairs] or [0]; w = int(np.argmax(g)); out[k] = dict(takes=len(v), alike_max=round(max(c, default=0), 2), again_max=round(max(g), 2))
    if len(v) < 3: bad.append(f'{k}: only {len(v)} takes')
    if len(v) > 2 and max(c) > (.75 if 'weight' in k else .62): bad.append(f'{k}: two takes alike ({max(c):.2f})')          # below 420 Hz any two thuds correlate
    if max(g) > (.92 if 'weight' in k else .7): bad.append(f'{k}: takes {pairs[w][0] + 1} and {pairs[w][1] + 1} share a stretch of recording ({max(g):.2f})')          # weight: a thud without treble that never sounds alone
os.makedirs(I + '/review', exist_ok=True); json.dump(out, open(I + '/review/takes.json', 'w'), indent=0, default=float)
print(f'{sum(len(v) for v in fam.values())} clips:', 'ok' if not bad else f'{len(bad)} PROBLEMS\n' + '\n'.join(bad)); sys.exit(bool(bad))
