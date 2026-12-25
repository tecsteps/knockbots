"""Playing together: swing, drifting time and small habits of each player on top of the sampler in engine.py."""
import zlib
from engine import *
class Band(Song):
    """swing: where the off-beat eighth falls (.5 straight, .667 triplets). The whole band breathes a little (drift)."""
    def __init__(self, name, bpm, bars, swing=.5, drift=.005, tail=4., seed=7, **k):
        super().__init__(name, bpm, bars, seed=seed, tail=tail, **k); self.swing8, self.drift = swing, drift; self.stemgain = {}; self.swing = 0
    def at(self, beat):
        f, b = beat % 1, beat // 1; s = self.swing8; f = f * 2 * s if f <= .5 else s + (f - .5) * 2 * (1 - s)
        return self.pre + (b + f) * self.spb + (self.drift * (np.sin(np.pi * beat / 16 + 1.1) * .6 + np.sin(beat * .47) * .4) if self.drift > 0 else -self.drift * np.sin(np.pi * beat / 8) * (.6 + .4 * np.cos(np.pi * beat / 4)))      # negative: a breath of four bars that is over at every section line
    def seat(self, name, inst=None, **k): return Seat(self, name, inst or name, **k)
class Seat:
    """One player. Timing wanders slowly (each error leans on the last one) instead of jumping note by note."""
    def __init__(self, band, name, inst, loose=6., lag=0., long=None, **k):
        self.b, self.loose, self.lag, self.long = band, loose, lag, long; self.t = band.track(name, inst, human=1.8, **k); self.r = np.random.default_rng(zlib.crc32(name.encode()) + band.seed * 31); self.e = 0.; self.v = 0.
    def hit(self, beat, note=None, beats=.5, vel=.7, art=None, **k):
        self.e = .72 * self.e + self.r.normal(0, self.loose * .7); self.v = .6 * self.v + self.r.normal(0, .03)
        self.t.note(beat, note, beats, float(np.clip(vel + self.v, .06, 1.02)), art, **{**k, 'dt': (self.e + self.lag) / 1000 + k.get('dt', 0)}); return self
    def tune(self, bar, text, vel=.7, tr=0, gate=.9, arch=.08, art=None, **k):
        """Phrases (separated by rests) swell towards their highest note and relax; repeated notes are never equal."""
        ns = melody(text, bar * 4); groups, g = [], []
        for n in ns:
            if g and n[0] - (g[-1][0] + g[-1][2]) > .3: groups.append(g); g = []
            g.append(n)
        groups.append(g)
        for g in groups:
            if not g: continue
            top = max(range(len(g)), key=lambda i: g[i][1])
            for i, (t, m, d, a) in enumerate(g):
                u = i / max(1, top) if i <= top else 1 - (i - top) / max(1, len(g) - top); rep = -.05 if i and g[i - 1][1] == m else 0
                v = vel + arch * (u - .5) * 2 + a * 1.4 + rep; held = self.long and art is None and (d >= .95 or i == len(g) - 1 and d >= .7)      # a held note is a held note, not a long short one
                (self.long if held else self).hit(t, m + tr, d * (.72 if held else gate) * self.r.uniform(.92, 1.06), v - .04 * bool(held), art, **({**k, 'arc': (1., .9, .6)} if held else k))
        return self
    def pat(self, bar, p, art=None, note=None, vel=1., beats=.25, res=4, **k):
        """one character per 1/res beat: g h o x X A louder; '|' and ' ' are ignored"""
        for i, c in enumerate(p.replace(' ', '').replace('|', '')):
            if c in STEPV: self.hit(bar * 4 + i / res, note, beats, STEPV[c] * vel, art, **k)
        return self
    def chords(self, bar, names, p, lo=55, hi=72, n=3, vel=1., beats=.3, res=4, strum=.012, up=True, **k):
        """names: one chord per bar, 'Gm7+C7' two; p: strum pattern of one bar, small letters up-strokes softer"""
        pv = getattr(self, 'pv', None); p = p.replace(' ', '') if isinstance(p, str) else p
        for j, nm in enumerate(names.split()):
            cs = nm.split('+')
            q_ = p if isinstance(p, str) else p[self.r.integers(len(p))]
            for i, c in enumerate(q_):
                if c not in STEPV: continue
                _, _, pcs = chord(cs[int(i / len(q_) * len(cs))]); v = voicing(pcs, lo, hi, n, pv); pv = v; down = i % (2 * res // 2) == 0 or not up
                self.e = .7 * self.e + self.r.normal(0, self.loose * .7)
                for q, m in enumerate(v if down else v[::-1]): self.t.note((bar + j) * 4 + i / res, m, beats, float(np.clip(STEPV[c] * vel + self.r.normal(0, .04) - (.05 if q and not down else 0), .06, 1)), None, dt=(self.e + self.lag) / 1000 + q * strum * self.r.uniform(.8, 1.3), **k)
        self.pv = pv; return self
