"""Sampler, players and mixing desk. A Song holds tracks; a track plays recorded notes from the bank."""
import json, os, zlib
import numpy as np, pyloudnorm, warnings
from dsp import *
from dsp import _env
warnings.filterwarnings('ignore'); BANK = os.environ.get('KB_BANK', os.path.expanduser('~/.cache/knockbots/music-bank'))
STEPV = {'g': .28, 'h': .4, 'o': .55, 'x': .72, 'X': .88, 'A': 1.}
NAMES = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
def midi(s): i = 1 + (s[1] in '#b'); return NAMES[s[0]] + (s[1] == '#') - (s[1] == 'b') + 12 * (int(s[i:]) + 1)
QUAL = {'': (0, 4, 7), 'm': (0, 3, 7), '7': (0, 4, 7, 10), 'm7': (0, 3, 7, 10), 'maj7': (0, 4, 7, 11), 'sus4': (0, 5, 7), 'sus2': (0, 2, 7), 'add9': (0, 4, 7, 14), 'madd9': (0, 3, 7, 14), '5': (0, 7), '7sus4': (0, 5, 7, 10), 'dim': (0, 3, 6), 'm7b5': (0, 3, 6, 10), 'maj9': (0, 4, 7, 11, 14), 'm9': (0, 3, 7, 10, 14), '6': (0, 4, 7, 9), 'm6': (0, 3, 7, 9), 'dim7': (0, 3, 6, 9), 'aug': (0, 4, 8), '7b9': (0, 4, 7, 10, 13), 'maj7#11': (0, 4, 7, 11, 18), '9sus4': (0, 5, 7, 10, 14)}
def chord(s):
    """'Dm7/A' -> (root pitch class, bass pitch class, pitch classes)"""
    s, _, b = s.partition('/'); i = 1 + (len(s) > 1 and s[1] in '#b'); r = midi(s[:i] + '0') % 12; return r, (midi(b + '0') % 12 if b else r), [(r + q) % 12 for q in QUAL[s[i:]]]
def melody(text, start=0.):
    """'A4:1 D5:1.5 _:.5 | ...' -> [(beat, midi, beats, accent)]; '_' rest, '!' accent, '~' tie to the next"""
    out, t = [], start
    for w in text.replace('|', ' ').split():
        n, d = w.split(':'); acc = n.endswith('!'); d = eval(d)
        if n[0] != '_': out.append((t, midi(n.rstrip('!')), d, .08 if acc else 0.))
        t += d
    return out
def voicing(pcs, lo, hi, n, prev=None):
    """Voice n notes of a chord between lo and hi, moving as little as possible from the previous voicing."""
    import itertools
    pool = [m for m in range(lo, hi + 1) if m % 12 in pcs]; best, cost = None, 1e9
    for c in itertools.combinations(pool, min(n, len(pool))):
        have = {m % 12 for m in c}; k = 6 * len(set(pcs[:4]) - have) + sum(2 for a, b in zip(c, c[1:]) if b - a < 3) + sum((b - a - 9) * .7 for a, b in zip(c, c[1:]) if b - a > 9) + (sum(abs(a - b) for a, b in zip(c, prev)) if prev and len(prev) == len(c) else abs(np.mean(c) - (lo + hi) / 2) * 1.2)
        if k < cost: best, cost = list(c), k
    return best
class Inst:
    cache = {}
    def __new__(cls, name):
        if name not in cls.cache: o = super().__new__(cls); o.load(name); cls.cache[name] = o
        return cls.cache[name]
    def load(self, name):
        self.name = name; self.regs = json.load(open(f'{BANK}/{name}.json')); self.data = np.load(f'{BANK}/{name}.npy', mmap_mode='r'); self.last = {}; self.arts = {}
        for r in self.regs: self.arts.setdefault(r['art'], []).append(r)
        for a, l in self.arts.items():
            for v in {r['vel'] for r in l}:
                g = [r for r in l if r['vel'] == v]; m = np.median([r['loud'] for r in g])
                for r in g: r['norm'] = -20 - (.75 * r['loud'] + .25 * m)
    def pick(self, art, note, vel, rng, span=3.2):
        regs = self.arts[art] if art in self.arts else self.regs if not art else [r for a, l in self.arts.items() if a.startswith(art) for r in l]
        if not regs: raise KeyError(f'{self.name}: no articulation {art}: {list(self.arts)}')
        if note is not None: d = min(abs(r['root'] - note) for r in regs); regs = [r for r in regs if abs(r['root'] - note) <= max(d + .8, min(span, d + 2.2))]
        vs = sorted({r['vel'] for r in regs}); v = vs[int(np.clip(vel ** 1.25 * len(vs) + rng.uniform(-.12, .12) * (1 if len(vs) < 9 else 12), 0, len(vs) - 1))]; c = [r for r in regs if r['vel'] == v]
        near = min((abs(r['root'] - note) for r in c), default=0) if note is not None else 0
        key = (art, note); prev = self.last.get(key); two = [r for r in c if r['at'] != prev] or c
        if note is not None: two = sorted(two, key=lambda r: abs(r['root'] - note) + rng.uniform(0, .9)); r = two[0]
        else: r = two[rng.integers(len(two))]
        self.last[key] = r['at']; return r
DRUMS = {'kick', 'kick_big', 'snare', 'snare_deep', 'hat', 'crash', 'ride', 'china', 'tom_hi', 'tom_mid', 'tom_lo', 'tom_sub', 'bassdrum1', 'bassdrum2', 'giant', 'timpani', 'framedrum', 'snare_orch', 'snare_rope', 'conga', 'darbuka', 'djembe', 'logdrum', 'slitdrum', 'shaker', 'tamb', 'claps', 'v_kick', 'v_snare', 'v_hat', 'v_ride', 'v_crash', 'v_ltom', 'v_htom', 'v_bongo', 'v_shaker', 'woodblock', 'anvil', 'brake', 'lib_clank', 'lib_boom', 'lib_steam', 'loops'}
def level(x):
    """Loud moments of a track: 90th percentile of its K-weighted 100 ms loudness, silence left out"""
    k = signal.sosfilt(np.concatenate([biquad('hp', 60), biquad('hs', 1800, 4)]), x, axis=0); w = SR // 10; n = len(k) // w; p = (k[:n * w] ** 2).mean(1).reshape(n, w).mean(1); p = p[p > p.max() * 1e-3]; return 10 * np.log10(np.percentile(p, 90) + 1e-12) if len(p) else -99.
class Track:
    def __init__(self, song, name, inst, stem='base', gain=0., pan=0., width=1., eq=(), comp=None, send=(), human=6., late=0., rel=None, art='', sus=False, bus=None, fx=None, duck=None, dyn=None, mono=False, legato=False, xf=False, soft=1., vib=0., fadein=0., glide=.18, ens=0, octave=0, spread=0.):
        self.__dict__.update({k: v for k, v in locals().items() if k != 'self'}); self.dyn = dyn or (22. if inst in DRUMS else 15.); self.notes = []; self.rng = np.random.default_rng(zlib.crc32(name.encode()) + song.seed)
    def note(self, beat, note, beats, vel=.7, art=None, **k): self.notes.append((beat, note, beats, vel, self.art if art is None else art, k)); return self
    def mel(self, notes, vel=.75, tr=0, shape=True, gate=1., **k):
        ns = [n if isinstance(n, tuple) else n for n in notes]; top = max(n[1] for n in ns); low = min(n[1] for n in ns)
        for i, (t, m, d, a) in enumerate(ns):
            v = vel + a + (.10 * (m - low) / max(1, top - low) - .05 if shape else 0) + (.03 if t % 1 == 0 else 0); leg = self.legato and i and abs(ns[i - 1][0] + ns[i - 1][2] - t) < .01
            end = i == len(ns) - 1 or ns[i + 1][0] - t - d > .2; sec = d * self.song.spb; arc = None if not (self.sus and shape) or sec < .5 else (.78, 1., .55) if end else (.84, 1., .86) if sec > .8 else (.92, 1., .92)
            self.note(t, m + tr, d * gate, v, prev=ns[i - 1][1] + tr if leg else None, **{**({'arc': arc} if arc else {}), **k})
        return self
    def steps(self, bar, pat, art=None, note=None, vel=1., res=4, beats=.25, **k):
        """Drum pattern, one character per 1/res beat: g h o x X A rising loudness"""
        for i, c in enumerate(pat.replace(' ', '').replace('|', '')):
            if c in STEPV: self.note(bar * self.song.beats + i / res, note, beats, STEPV[c] * vel * (1 + self.rng.normal(0, .07 if c in 'gho' else .035)), art, **k)
        return self
    def render(self):
        S = self.song; buf = np.zeros((S.n, 2), 'f4'); r = self.rng
        if self.inst == 'synth':
            for t, m, d, v, a, k in self.notes:
                x = synth(m, d * S.spb * .98, rng=r, **{**(self.art or {}), **(a or {})}) * db(-9 + self.dyn * (min(v, 1) - 1)); i = int((S.at(t)) * SR); x = x[:S.n - i]; buf[i:i + len(x)] += x
            return buf
        I = Inst(self.inst)
        if self.inst == 'voice': return self.sing(I, buf)
        if self.inst == 'loops':         # a player's take, note = (beat, None, beats, level, name, src=beat in the take). Tempo by tape speed, so strokes stay whole and a slower take is a bigger drum
            for t, m, d, v, a, k in self.notes:
                g = I.arts[a][0]; q = g['bpm'] / 60; ratio = S.bpm / g['bpm']; p0 = max(0., k.get('src', 0) / q + g['off'] - .012 * ratio); i = int((S.at(t) + self.late / 1000 - .012 - max(0, .012 - (k.get('src', 0) / q + g['off']) / ratio) * 0) * SR); n = min(int((d * S.spb + .05) * SR), S.n - max(i, 0)); a0 = int(p0 * SR); ln = g['n'] - a0
                if n < 100 or ln < 100: continue
                if i < 0: a0 += int(-i * ratio); ln = g['n'] - a0; n += i; i = 0
                x = np.zeros((n, 2), 'f4'); got = resample(np.asarray(I.data[g['at'] + a0:g['at'] + a0 + ln]), 0, ln, np.full(n, ratio, 'f8'), TABLE, x); e = np.ones(n, 'f4'); z = min(got, 2400); e[got - z:got] *= np.linspace(1, 0, z) ** .7; e[got:] = 0
                if got == n: e[-z:] = np.minimum(e[-z:], np.linspace(1, 0, z) ** .7)
                e[:240] *= np.linspace(0, 1, 240); buf[i:i + n] += x * e[:, None] * db(-20 - g['loud'] + self.dyn * (min(v, 1.05) - 1) + k.get('g', 0))
            return buf
        for t, m, d, v, a, k in sorted(self.notes, key=lambda n: n[0]):
            v = float(np.clip(v + r.normal(0, .025), .05, 1.05)); sec = d * S.spb; sec0 = sec; copies = [(0, 0, 0)] + [(r.uniform(.006, .02), r.uniform(-7, 7), (-1) ** j * .6) for j in range(self.ens)]
            sec = sec0; arc = k.get('arc'); xf = self.xf and sec > .4
            for dl, ct, pn, lay in [(*c, l) for c in copies for l in ((0, 1) if xf else (None,))]:
                if lay is None or lay == 0: slow = r.normal(0, self.human / 1000)
                if 'inst' in k: I = Inst(k['inst'])
                elif I.name != self.inst: I = Inst(self.inst)
                g = I.pick(a, m, v * self.soft if lay is None else .04 if lay == 0 else 1., r); ratio = 2 ** ((m - g['root'] + ct / 100 + k.get('cents', 0) / 100) / 12) if m is not None else 2 ** (k.get('tune', 0) / 12); at = S.at(t) + self.late / 1000 + slow + dl + k.get('dt', 0); prev = k.get('prev'); off = 0; fi = k.get('fadein', self.fadein)
                if lay == 1: sec = sec0
                if self.sus:
                    sec = sec0; lead = min(g['attack'] / ratio * .55, .085); at -= lead
                    if prev is not None: off = int(min(g['attack'] * .8, .12) * SR); at += lead * .6; fi = max(fi, .05)
                    sec += lead
                rel = self.rel if self.rel is not None else (.16 if self.sus else 9); ln = g['n'] - off; full = ln / ratio / SR; total = min(sec + rel * 2.2, full) if not (self.sus and sec + rel > full * .92) else sec + rel * 2.2; i = int(at * SR); n = int(total * SR)
                if i < 0: off += int(-i * ratio); n += i; i = 0
                n = min(n, S.n - i)
                if n < 32: continue
                src, a0, sn = I.data, g['at'] + off, ln
                if self.sus and sec + rel > full * .92:      # longer than the recording: cross-fade its steady part onto itself
                    x = np.array(I.data[a0:a0 + ln]); xf = int(min(.45 * SR, ln * .2)); s0 = int(ln * .3); body = x[:int(ln * .82)]; seg = x[s0:int(ln * .82)]; w = np.sin(np.linspace(0, np.pi / 2, xf))[:, None]
                    while len(body) < (n * ratio + 64): h = seg.copy(); body = np.concatenate([body[:-xf], body[-xf:] * w[::-1] + h[:xf] * w, h[xf:]])
                    src, a0, sn = body.astype('f4'), 0, len(body)
                rt = np.full(n, ratio, 'f8')
                if prev is not None and k.get('glide', self.glide) and m != prev: gl = int(.055 * SR); rt[:gl] *= 2 ** (np.clip(prev - m, -4, 4) * k.get('glide', self.glide) * np.linspace(1, 0, gl) ** 1.5 / 12)
                if self.vib and sec0 > .45: tt = np.arange(n) / SR; vb = np.clip((tt - .22) / .5, 0, 1) * np.sin(2 * np.pi * np.cumsum(np.full(n, r.uniform(4.9, 5.5)) * (1 + .06 * np.sin(2 * np.pi * .7 * tt))) / SR); rt *= 2 ** (self.vib * vb / 1200)
                if 'bend' in k: b, bt = k['bend']; q = min(n, int(bt * SR)); rt[:q] *= 2 ** (b * np.linspace(1, 0, q) / 12)
                if 'fall' in k: q = int(min(.18, sec * .4) * SR); z = max(0, int(sec * SR) - q); rt[z:] *= 2 ** (-k['fall'] * np.minimum(1, np.arange(n - z) / q) / 12)
                x = np.zeros((n, 2), 'f4'); got = resample(np.asarray(src[a0:a0 + sn]), 0, sn, rt, TABLE, x); e = np.ones(n, 'f4'); q = int(sec * SR)
                if q < n: e[q:] = np.exp(-np.arange(n - q) / (rel * SR / 2.6))
                if got < n: z = min(got, 480); e[got - z:got] *= np.linspace(1, 0, z)
                e[-min(n, 96):] *= np.linspace(1, 0, min(n, 96))
                if fi: z = min(n, int(fi * SR)); e[:z] *= np.sin(np.linspace(0, np.pi / 2, z)) ** 2
                if arc or xf:
                    u = np.interp(np.arange(n), [0, .38 * q, q], arc or (.85, 1, .85)).astype('f4'); e *= db((13 if xf else 10) * (u - 1)).astype('f4')
                    if xf: c = np.clip((v * u - .3) * 1.7, 0, 1) ** .8; e *= c if lay else np.sqrt(1 - c * c)
                sw = k.get('swell')
                if sw: z = max(1, min(n, q)); e[:z] *= db(np.interp(np.linspace(0, 1, z), np.linspace(0, 1, len(sw)), sw)); e[z:] *= db(sw[-1])
                gn = db(g['norm'] + self.dyn * (min(v, 1.05) - 1) + k.get('g', 0) - (4.5 if self.ens == 1 else 6 if self.ens else 0)); p = np.clip(k.get('pan', 0) + (self.spread and (m - 60) / 30 * self.spread) + pn, -1, 1); an = (p + 1) * np.pi / 4; buf[i:i + n] += x * e[:, None] * gn * np.array([np.cos(an), np.sin(an)], 'f4') * 1.414
        return buf
    def sing(self, I, buf):
        """Legato singer: the first note of a phrase is a held vowel, every further one starts with the recorded slide from the note
        before it (all intervals were sung), then passes into a held vowel. `ens` adds singers, each a semitone or two away in the
        recording and a few cents and milliseconds off in time."""
        S = self.song; r = self.rng; held = {round(g['note']): g for g in I.arts['sus']}; slide = {(round(g['note']), g['art']): g for g in I.regs if g['art'] != 'sus'}; lo, hi = min(held), max(held); oc = 12 * round((held[lo]['root'] - lo) / 12)
        lines = {}
        for n in sorted(self.notes, key=lambda n: (n[5].get('line', 0), n[0])): lines.setdefault(n[5].get('line', 0), []).append(n)
        for ns in lines.values():
            for c in range(1 + self.ens):
                sh = self.octave + ((0, 1, -1, 2, -2)[c % 5] if c else 0); pn = 0 if not c else (-1) ** c * (.35 + .25 * (c // 2)); cents = r.uniform(-9, 9) if c else 0; slow = r.uniform(-.012, .02) if c else 0; prev = None; amp0 = 0 if not c else -2.
                for i, (t, m, d, v, a, k) in enumerate(ns):
                    key = int(np.clip(round(m) - oc - sh, lo, hi)); ratio = lambda g: 2 ** ((m - g['root'] + cents / 100) / 12); last = prev is not None and abs(prev[0] - t) < .02; nxt = i + 1 < len(ns) and abs(ns[i + 1][0] - t - d) < .02 and ns[i + 1][1] != m; j = r.normal(0, self.human / 1000)
                    g = slide.get((key, f'from{prev[1] - key}')) if last and prev[1] != key else None; at = S.at(t) + j + slow + self.late / 1000 - (.15 / ratio(g) if g else .03); end = (S.at(t + d) + slow - .06 if nxt else S.at(t + d) - .04) - at; n = int((end + (.12 if nxt else .3)) * SR); i0 = int(at * SR); n = min(n, S.n - i0)
                    if n < 2000: prev = (t + d, key); continue
                    x = np.zeros((n, 2), 'f4'); h = held[key]
                    vb = lambda g, o: ratio(g) * 2 ** (self.vib * np.clip((np.arange(n) / SR + o - .45) / .6, 0, 1) * np.sin(2 * np.pi * np.cumsum(np.full(n, r.uniform(4.8, 5.4)) * (1 + .08 * np.sin(np.arange(n) / SR * 5))) / SR) / 1200)
                    def lay(g, start, o, fi, fo=None):
                        q = np.zeros((n - start, 2), 'f4'); got = resample(np.asarray(I.data[g['at'] + o:g['at'] + g['n']]), 0, g['n'] - o, vb(g, start / SR)[start:], TABLE, q); w = np.ones(n - start); z = min(len(w), max(1, int(fi * SR))); w[:z] = np.sin(np.linspace(0, np.pi / 2, z))
                        if fo: b, z = fo; b, e = min(b, len(w)), min(b + z, len(w)); w[b:e] *= np.cos(np.linspace(0, np.pi / 2, max(1, z)))[:e - b]; w[e:] = 0
                        if got < len(q): z = min(got, 4800); w[got - z:got] *= np.linspace(1, 0, z); w[got:] = 0
                        x[start:] += (q * w[:, None]).astype('f4') * db(-20 - g['loud']); return got
                    if g is not None: cut_ = int(.62 / ratio(g) * SR); X = int(.22 * SR); lay(g, 0, int(.03 * SR), .05, (cut_, X)); (cut_ < n and lay(h, cut_, int(r.uniform(.7, 1.1) * SR), .22))
                    else: lay(h, 0, 0, .07 if last else .015)
                    full = (h['n'] - .9 * SR) / ratio(h)
                    if n > full + 9600: b = int(full - .5 * SR); lay(h, b, int(1.2 * SR), .45)       # breath-long notes: a second take of the held vowel
                    u = np.linspace(0, 1, n); e = db(np.interp(u, [0, .45, 1], (-3.5, 0, -1.5) if nxt else (-3, 0, -7)) if d * S.spb > .7 else np.zeros(n)); z = min(n, int((.09 if nxt else .28) * SR)); e[-z:] *= np.cos(np.linspace(0, np.pi / 2, z)) ** 2
                    if 'swell' in k: e *= db(np.interp(u, np.linspace(0, 1, len(k['swell'])), k['swell']))
                    x = eq(x, [('hs', 1800, float((v - .8) * 14))]); p = np.clip(pn + k.get('pan', 0), -1, 1); an = (p + 1) * np.pi / 4; buf[i0:i0 + n] += (x * e[:, None] * db(self.dyn * (min(v, 1.05) - 1) + amp0 + k.get('g', 0)) * np.array([np.cos(an), np.sin(an)]) * 1.414).astype('f4'); prev = (t + d, key)
        return buf
class Song:
    ROOMS = dict(room=dict(rt=.55, pre=.004, dark=1.1, size=.5, early=.7), plate=dict(rt=1.7, pre=.022, dark=.75, size=.4, early=.15), hall=dict(rt=2.6, pre=.028, dark=1.1, size=1.3, early=.4), huge=dict(rt=4.6, pre=.045, dark=1.2, size=1.8, early=.25))
    def __init__(self, name, bpm, bars, beats=4, seed=7, swing=0., tail=4., rooms=None, echo=.75):
        self.name, self.bpm, self.bars, self.beats, self.seed, self.swing = name, bpm, bars, beats, seed, swing; self.drift = 0.; self.arc = None; self.arc0 = 0; self.spb = 60 / bpm; self.pre = .25; self.tail = tail
        self.stemgain = dict(base=2.5) if bars > 8 else {}; self.length = bars * beats * self.spb; self.n = int((self.pre + self.length + tail) * SR); self.tracks, self.buses = [], {}; self.rooms = {**self.ROOMS, **(rooms or {})}; self.echo = echo; self.leads = []; self.under = dict(base=2., fight=3.5, final=3.)
    def at(self, beat):
        q = beat * 4; f = q % 2
        if self.swing and .99 < f < 1.01: beat += self.swing / 4
        return self.pre + beat * self.spb + self.drift * (np.sin(np.pi * beat / 16 + 1.1) * .6 + np.sin(beat * .47) * .4)
    def track(self, name, inst, **k): t = Track(self, name, inst, **k); self.tracks.append(t); return t
    def bus(self, name, **k): self.buses[name] = k
    def render(self, only=None, log=False):
        """-> {stem: audio}, before mastering"""
        dry = {}; stems = {}; wet = {}; raws = {}; src = {t.duck[0] for t in self.tracks if t.duck}
        for t in self.tracks:
            if not t.notes or (only and t.name not in only and t.name not in src): continue
            x = t.render()
            if t.mono: x = np.repeat(x.mean(1, keepdims=True), 2, 1)
            if t.fx: x = t.fx(x)
            if t.eq: x = eq(x, t.eq)
            if t.comp: x = comp(x, **t.comp)
            if t.width != 1: x = width(x, t.width)
            x = pan(x, t.pan); x = x * db(t.gain + self.stemgain.get(t.stem, 0) - 20 - level(x)).astype('f4'); raws[t.name] = x
        self.report = {}
        env = 0
        for n in self.leads:
            if n in raws: k = np.abs(raws[n]).max(1).astype('f8'); env = np.maximum(env, _env(np.minimum(1, k / (np.percentile(k[k > 1e-4], 80) + 1e-9)), 1 - np.exp(-1 / (.03 * SR)), 1 - np.exp(-1 / (.35 * SR))))
        if self.leads and np.ndim(env):         # accompaniment steps back while a tune plays
            for t in self.tracks:
                if t.name in raws and t.name not in self.leads and not t.bus and not t.name.startswith(('bass', 'sub', 'cb.')) and '.att' not in t.name: raws[t.name] = (raws[t.name] * db(-self.under[t.stem] * np.minimum(1, env * 1.5))[:, None]).astype('f4')
        for t in self.tracks:
            if t.name not in raws or (only and t.name not in only): continue
            x = raws[t.name]
            if t.duck: k = np.abs(raws[t.duck[0]]).max(1).astype('f8'); k /= k.max(); e = _duck(k, 1 - np.exp(-1 / (t.duck[2] * SR))); x = x * db(-t.duck[1] * np.minimum(1, e * 1.6))[:, None].astype('f4')
            self.report[t.name] = level(x)
            b = (t.stem, t.bus); dry[b] = dry.get(b, 0) + x
            for room, lv in dict(t.send).items(): wet[(t.stem, room)] = wet.get((t.stem, room), 0) + x * db(lv).astype('f4')
        for (stem, b), x in dry.items():
            c = self.buses.get(b, {})
            if 'comp' in c: x = comp(x, **c['comp'])
            if 'par' in c: x = x + comp(x, thr=-34, ratio=8, attack=.003, release=.09, makeup=c['par'])     # parallel compression for weight
            if 'sat' in c: x = sat(x, **c['sat'])
            if 'eq' in c: x = eq(x, c['eq'])
            stems[stem] = stems.get(stem, 0) + x * db(c.get('gain', 0)).astype('f4')
            for room, lv in c.get('send', {}).items(): wet[(stem, room)] = wet.get((stem, room), 0) + x * db(lv).astype('f4')
        for (stem, room), x in wet.items():
            if room == 'echo': y = delay(x, self.echo * self.spb); y = y + conv(y, IR(tuple(self.rooms['plate'].items()))) * .35
            else: y = conv(eq(x, [('hp', 160 if room != 'huge' else 200)]), IR(tuple(self.rooms[room].items())))
            stems[stem] = stems.get(stem, 0) + y
        if self.arc:                            # the ensemble breathes: one level curve in dB over the bars, straight lines between the points
            b = (np.arange(self.n) / SR - self.pre) / self.spb / self.beats + self.arc0; g = db(np.interp(b, *zip(*self.arc)))[:, None].astype('f4'); stems = {k: v * g for k, v in stems.items()}
        return stems
@nb.njit(cache=True)
def _duck(k, rt):
    o = np.empty_like(k); e = 0.
    for i in range(len(k)): e = k[i] if k[i] > e else e + (k[i] - e) * rt; o[i] = e
    return o
_ir = {}
def IR(k):
    if k not in _ir: _ir[k] = ir(**dict(k))
    return _ir[k]
def lufs(x): return pyloudnorm.Meter(SR).integrated_loudness(x) if len(x) > .5 * SR else -99.
OCT = [31.5, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000]
def balance(x):
    """Octave band levels in dB relative to the 500 Hz to 1 kHz mean"""
    f, p = signal.welch(x.mean(1), SR, nperseg=16384); v = np.array([10 * np.log10(p[(f >= c / 1.414) & (f < c * 1.414)].sum() + 1e-15) for c in OCT]); return np.round(v - v[4:6].mean(), 1)

WANT = np.array([-3, 5.5, 5, 2.5, .5, -.5, -3, -6, -11, -19.])      # octave balance the mixes are steered to
def tone(x, amount=.6, limit_=5., want=None):
    """Broad correction towards WANT, as shelves and bells one octave wide"""
    d = np.clip((np.array(WANT if want is None else want) - balance(x)) * amount, -limit_, limit_ * np.array([1, 1, 1, 1, 1, 1, 1, .8, .7, .7])); d[0] = min(d[0], 0); d -= np.mean(d[4:6]); return [('ls', 45, float(d[0] / 2), .7)] + [('peak', f, float(g), 1.1) for f, g in zip(OCT[1:9], d[1:9]) if abs(g) > .4] + [('hs', 12000, float(d[9]), .7)]
def master(stems, target=-15., bands=None, glue=1.5, ceiling=-2.6, want=None):
    """One tone curve and one gain curve for all stems, so that the stems still add up to the mastered mix."""
    mix = sum(stems.values()); bands = tone(mix, .7, 5., want) if bands is None else bands; st = {k: eq(v, [('hp', 28, 0, .7), *bands]) for k, v in stems.items()}; mix = sum(st.values()); g = db(target - lufs(mix)); mix = mix * g
    m = eq(mix, [('hp', 110)]); k = np.abs(m).max(1).astype('f8'); o = np.maximum(0, 20 * np.log10(k + 1e-7) + 12) * (1 - 1 / glue); c = db(-_env(o, 1 - np.exp(-1 / (.03 * SR)), 1 - np.exp(-1 / (.3 * SR)))); mix = mix * c[:, None]; g2 = db(target - lufs(mix)); mix = mix * g2; l = limit(mix.astype('f4'), ceiling)
    if len(st) > 1:                                          # every layer alone, and calm + fight, stay under the same ceiling
        for q in [*st.values(), st['base'] + st['fight']]: l = np.minimum(l, limit((q * g * c[:, None] * g2).astype('f4'), ceiling))
    mix = mix * l[:, None]; gg = (g * c * g2 * l)[:, None].astype('f4')
    master.last = (bands, gg); return {k: (v * gg).astype('f4') for k, v in st.items()}, dict(lufs=round(float(lufs(mix)), 2), glue=round(float(20 * np.log10(np.percentile(c, 2))), 1), limit=round(float(20 * np.log10(l.min())), 1), limited=round(float(np.mean(l < .89) * 100), 1), tone=[(b[1], round(b[2], 1)) for b in bands], balance=balance(mix).tolist(), balance_before=balance(sum(stems.values())).tolist())
