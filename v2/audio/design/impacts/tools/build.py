#!/usr/bin/env python3
"""Renders the impact clips: build.py OUT_DIR [prefix ...]. Same library, same script, same bytes.
Also writes OUT_DIR/sources.json: which library recordings each clip contains."""
import hashlib, json, os, re, sys, time
from concurrent.futures import ProcessPoolExecutor
for k in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS'): os.environ[k] = '1'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, soundfile as sf
import kit
from recipes import C
import armour, floors, signatures                    # each adds its clips to C  # noqa: F401
OUT = sys.argv[1] if len(sys.argv) > 1 else "."
LONGEST = {'onyx/hit': 1.7, 'impacts/ko': 2.6, 'settle': 2.6, 'shear/big': 1.8, '/slam': 1.7, '/fall': 1.1, '/part': 1.0, '/wall': 1.1, 'titan/hit': 1.8, 'titan/release': 1.8, 'weight': .7, '/light': .5, 'contact': .4, 'anubis/heavy': 1.4, 'ironworks/slam': 2.2, 'heavy': 1.0, 'loose': .7, 'fragments': .7, '/charge': .9}


# Loudest 400 ms (weighted as the ear does) against the loudest 50 ms, in dB: the same for every take, or equal peaks would differ in loudness.
EVEN = {'impacts/ko': -2.3, 'shear/big': -1.8, 'titan/heavy': -6.3, 'onyx/heavy': -6.3, 'brass/heavy': -6.0, 'frost/heavy': -6.6, 'neon_heights/slam': -5.0, 'sunset_shrine/slam': -4.3}
BLOW = re.compile(r'/(hit|heavy|light|slam|fall|part|wall|hard|sole|skull|backhand|stamp|frame|shell|guard)$')


def render(name, n, attempt):
    """One take, and the recordings in it. A second attempt draws other numbers and builds everything up to 2.5 semitones larger or smaller."""
    kit.USED.clear(); r = np.random.default_rng(int(hashlib.sha256(f'{name}{n}{attempt or ""}'.encode()).hexdigest()[:12], 16)); kit.SHIFT[0] = float(r.uniform(.6, 2.5) * (-1) ** (attempt + n)) if attempt else 0.0
    x = np.asarray(C[name][1](n, r), float)
    if BLOW.search(name): x = kit.tight(kit.tame(kit.hp(x, 28), 14), 5)
    if name.endswith('/hit'): x = kit.calm(x)
    if (g := next((v for k, v in EVEN.items() if k in name), None)) is not None: x = kit.together(x, g)
    x = kit.finish(x, longest=max([v for k, v in LONGEST.items() if k in name] or [1.6]), crest=16 if 'arcs' in name or 'bolts' in name else 14); assert np.isfinite(x).all(), name
    return x, sorted(kit.USED)


def family(name):
    """All takes of one sound. A take that shares a recognisable stretch with an earlier one is drawn again, up to six times; the best draw stays."""
    old, out = [], []
    for n in range(C[name][0]):
        best = None
        for attempt in range(7):
            x, used = render(name, n, attempt); q = kit.quiet(x); s = max([max(kit.again(q, o[1]), kit.again(o[1], q), kit.alike(x, o[0]) + .08) for o in old] or [0])
            if best is None or s < best[0]: best = (s, x, used, q, attempt)
            if s < .66: break
        s, x, used, q, attempt = best; old.append((x, q)); path = os.path.join(OUT, f'{name}_{n + 1:02d}.flac'); os.makedirs(os.path.dirname(path), exist_ok=True)
        d = np.random.default_rng(1).triangular(-1, 0, 1, len(x)) / 32768; sf.write(path, np.clip(x + d, -1, 1), kit.SR, subtype='PCM_16'); out.append((f'{name}_{n + 1:02d}', used, round(len(x) / kit.SR, 3), attempt, round(s, 2)))
    return out


if __name__ == '__main__':
    want = sys.argv[2:]; jobs = [k for k in C if not want or any(k.startswith(w) for w in want)]; t = time.time()
    with ProcessPoolExecutor(2) as p: done = [c for f in p.map(family, jobs) for c in f]
    f = os.path.join(OUT, 'sources.json'); have = json.load(open(f)) if os.path.exists(f) else {}; have.update({k: s for k, s, *_ in done}); json.dump(dict(sorted(have.items())), open(f, 'w'), indent=0)
    print(f'{len(done)} clips, {sum(c[2] for c in done):.1f} s of audio, {time.time() - t:.0f} s, drawn again: {sum(c[3] > 0 for c in done)}, still alike:', *[f'{c[0]} {c[4]}' for c in done if c[4] >= .7])
