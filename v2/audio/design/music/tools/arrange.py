"""Arranging helpers: chord progressions, voice-led pads, ostinatos, bass lines, drum bars."""
import numpy as np
from engine import *
def prog(text, start=0., beats=4):
    """'Dm Bb F,C Dm' -> [(beat, beats, root, bass, pitch classes)]; a comma splits a bar"""
    out = []
    for i, b in enumerate(text.replace('|', ' ').split()):
        cl = b.split(','); L = beats / len(cl)
        for j, c in enumerate(cl): r, bs, pcs = chord(c); out.append((start + i * beats + j * L, L, r, bs, pcs))
    return out
def shift(pr, beats): return [(t + beats, *r) for t, *r in pr]
def low(pc, base): return base + (pc - base) % 12
def pad(parts, pr, vel=.5, swell=None, tie=True):
    """parts: [(track, low, high, voices)]. Every section is voiced with the smallest movement; common tones are held."""
    for tr, lo, hi, n in parts:
        prev, open_ = None, {}
        for t, L, r, b, pcs in pr:
            v = voicing(pcs, lo, hi, n, prev); prev = v; new = {}
            for m in v:
                if tie and m in open_ and abs(open_[m][0] + open_[m][1] - t) < .01 and open_[m][1] < 12: new[m] = [open_[m][0], open_[m][1] + L]
                else: new[m] = [t, L]
            for m, (a, d) in open_.items():
                if m not in new or new[m][0] != a: tr.note(a, m, d, vel, **({'swell': swell} if swell else {}))
            open_ = new
        for m, (a, d) in open_.items(): tr.note(a, m, d, vel, **({'swell': swell} if swell else {}))
def bassnotes(tr, pr, vel=.7, lo=28, L=None):
    for t, d, r, b, pcs in pr: tr.note(t, low(b, lo), L or d, vel)
def ost(tr, pr, pat, lo, hi, n=4, res=4, vel=.6, gate=.9, root=False, dyn=None):
    """pat: tokens per 1/res beat: digit = chord voice, + octave up, ! accent, . rest, - hold. Repeats over the progression."""
    toks = pat.replace('|', ' ').split(); prev = None
    for t, L, r, b, pcs in pr:
        v = voicing(pcs, lo, hi, n, prev); prev = v
        if root: v = [low(r, lo)] + [m for m in v if m > low(r, lo)][:n - 1]
        k0 = int(round((t - pr[0][0]) * res)); N = int(round(L * res)); i = 0
        while i < N:
            w = toks[(k0 + i) % len(toks)]; h = 1
            while i + h < N and toks[(k0 + i + h) % len(toks)] == '-': h += 1
            if w[0].isdigit():
                q = (t - pr[0][0] + i / res) / max(1e-9, pr[-1][0] + pr[-1][1] - pr[0][0]); d = np.interp(q, np.linspace(0, 1, len(dyn)), dyn) if dyn else 0
                wave = .05 * np.sin(2 * np.pi * (t + i / res) / 16 - 1.2); tr.note(t + i / res, v[int(w[0]) % len(v)] + 12 * w.count('+') - 12 * w.count('_'), h / res * gate * tr.rng.uniform(.82, 1.05), vel + (.14 * tr.rng.uniform(.5, 1.2) if '!' in w else 0) + d + wave + tr.rng.normal(0, .045))
            i += h
def bass(tr, pr, pat, lo=28, vel=.75, gate=.92, res=4, **k):
    """pat: one character per 1/res beat: R accented root, r root, 5 fifth, o octave, 7 flat seventh, l step into the next root, - hold, . rest"""
    pat = pat.replace(' ', '').replace('|', '')
    for c, (t, L, r, b, pcs) in enumerate(pr):
        k0 = int(round((t - pr[0][0]) * res)); N = int(round(L * res)); i = 0; m = low(b, lo); nx = low(pr[(c + 1) % len(pr)][3], lo)
        while i < N:
            w = pat[(k0 + i) % len(pat)]; h = 1
            while i + h < N and pat[(k0 + i + h) % len(pat)] == '-': h += 1
            fifth = m + 7 if (b + 7) % 12 in pcs or b == r else m + min(((q - b) % 12 for q in pcs if (q - b) % 12 > 2), default=7)
            n = {'R': m, 'r': m, '5': fifth, 'o': m + 12, '7': m + 10, 'l': nx - 1 if nx > m else nx + 2 if nx < m else m + 7}.get(w)
            if n is not None: tr.note(t + i / res, n, h / res * gate, vel + (.12 if w == 'R' else 0 if i % 4 == 0 else -.06), **k)
            i += h
def chop(tr, pr, pat, lo, hi, n=3, vel=.6, res=4, gate=.85, strum=.02, **k):
    """Rhythmic chords; same loudness letters as drums"""
    pat = pat.replace(' ', '').replace('|', ''); prev = None
    for t, L, r, b, pcs in pr:
        v = voicing(pcs, lo, hi, n, prev); prev = v; k0 = int(round((t - pr[0][0]) * res)); N = int(round(L * res)); i = 0
        while i < N:
            w = pat[(k0 + i) % len(pat)]; h = 1
            while i + h < N and pat[(k0 + i + h) % len(pat)] == '-': h += 1
            if w in STEPV:
                for j, m in enumerate(v): tr.note(t + i / res, m, h / res * gate, vel * STEPV[w] / .72, dt=j * strum, **k)
            i += h
def power(tr, pr, pat, lo=38, vel=.8, res=4, gate=.9, oct=True):
    """Guitar power chords: root, fifth, octave; small letters are short muted strokes"""
    pat = pat.replace(' ', '').replace('|', '')
    for t, L, r, b, pcs in pr:
        m = low(b, lo); k0 = int(round((t - pr[0][0]) * res)); N = int(round(L * res)); i = 0
        while i < N:
            w = pat[(k0 + i) % len(pat)]; h = 1
            while i + h < N and pat[(k0 + i + h) % len(pat)] == '-': h += 1
            if w in STEPV:
                mute = w in 'gho'; j_ = tr.rng.normal(0, .05) - (.07 if i % 2 else 0); mt = tr.rng.uniform(.085, .17); late = tr.rng.normal(0, .004)
                for j, q in enumerate((0, 7) if mute else (0, 7, 12)): tr.note(t + i / res, m + q, mt / tr.song.spb if mute else h / res * gate * tr.rng.uniform(.88, 1.), vel * STEPV[w] / .8 + j_, dt=j * tr.rng.uniform(.003, .008) + late)
            i += h
def bars(tr, first, count, pats, art=None, vel=1., fill=None, res=4, **k):
    """pats: list of one-bar patterns, cycled; fill: {bar offset: pattern}"""
    pats = [pats] if isinstance(pats, str) else pats
    for i in range(count): tr.steps(first + i, (fill or {}).get(i, pats[i % len(pats)]), art, vel=vel, res=res, **k)
def roll(tr, beat, beats, a=.3, b=.9, res=8, art=None, note=None):
    n = int(beats * res)
    for i in range(n): tr.note(beat + i / res, note, 1 / res, a + (b - a) * (i / n) ** 1.4 + (.06 if i % 2 == 0 else 0), art)
def quad(t, stem, gain): return [t(f'gtr_{n}', stem, gain - 3 * (len(n) > 1)) for n in ('l', 'r', 'l2', 'r2')]
def lead(t, stem, name, gain, ns, vel, tr=0, bite=-11):
    """Brass line with a tongued attack: every note of the sustained take starts with a short recorded one"""
    b = t(name, stem, gain); r = b.rng; out = []        # strong beats lead, offbeats lean back, no two notes alike; short notes are tongued shorter
    for i, (q, m, d, x) in enumerate(ns): w = .06 if q % 2 < .01 else .02 if q % 1 < .01 else -.09; w += .07 if i and m > ns[i - 1][1] + 2 else 0; out.append((q, m, d * (r.uniform(.62, .88) if d < .8 and r.random() < .7 else 1.), x + w + r.normal(0, .05)))
    b.mel(out, vel, tr=tr); a = t(name + '_stac', stem, gain + bite, tag='att'); [a.note(q, m + tr, min(d, .4), vel + x + r.normal(0, .06)) for q, m, d, x in out if d < 1.6]
def vary(ns, bars, beat=24):
    """The same tune with another ending"""
    return [n for n in ns if n[0] < beat] + melody(bars, beat)
def transpose(ns, s, dt=0.): return [(t + dt, m + s, d, a) for t, m, d, a in ns]
def at(ns, beat): return [(t + beat, m, d, a) for t, m, d, a in ns]
def harmony(ns, pr, below=True, lo=48, gap=3):
    """Second voice: the nearest chord tone at least `gap` semitones under (or over) the melody"""
    out = []
    for t, m, d, a in ns:
        pcs = next((c[4] for c in pr if c[0] - .01 <= t < c[0] + c[1] - .01), pr[-1][4]); s = -1 if below else 1; q = m + s * gap
        while q % 12 not in pcs and abs(q - m) < 12: q += s
        out.append((t, q, d, a))
    return out

def cut(song, a, b, stems=('fight', 'final'), keep=('suscym', 'clash', 'gong', 'crash')):
    """A held breath: nothing starts between beats a and b, and what sounds ends at a"""
    for t in song.tracks:
        if t.inst == 'loops' and t.stem in stems and t.name.split('.')[0] not in keep: t.notes = [n for q, m, d, v, r, k in t.notes for n in ([(q, m, d, v, r, k)] if q + d <= a or q >= b else [(q, m, a - q, v, r, k)] * (q < a) + [(b, m, q + d - b, v, r, {**k, 'src': k.get('src', 0) + b - q})] * (q + d > b))]
        elif t.stem in stems and t.name.split('.')[0] not in keep: t.notes = [(q, m, min(d, max(.1, a - q)) if q < a and (t.sus or t.inst in ('synth', 'bass', 'bass_flat', 'guitar')) else d, v, r, k) for q, m, d, v, r, k in t.notes if not a - .02 <= q < b - .02]

# ------------------------------------------------------------------------------------------------- round 2: players
def pick(tr, ns, vel=.75, tune=0, accents=None, bend=.35, ghost=True):
    """A guitarist: pulled-on notes where the hand would do it, tongue-short notes damped, long ones scooped now and then, fingers heard at the end"""
    r = tr.rng; low_ = min(n[1] for n in ns); top = max(n[1] for n in ns); fam = 'gretsch' if tr.inst == 'gretsch' else None
    for i, (t, m, d, a) in enumerate(ns):
        q = m + tune; sec = d * tr.song.spb; prev = ns[i - 1] if i and abs(ns[i - 1][0] + ns[i - 1][2] - t) < .01 else None; v = vel + a + .1 * (m - low_) / max(1, top - low_) - .05 + (.05 if t % 2 < .01 else 0 if t % 1 < .01 else -.05) + r.normal(0, .045); k = {}
        if fam and prev and 0 < m - prev[1] <= 3 and prev[2] * tr.song.spb < .5 and r.random() < .7: k['inst'] = 'gretsch_ham'; v -= .06
        elif fam and sec < .2 and r.random() < .75: k['inst'] = 'gretsch_stac'
        elif sec > .7 and r.random() < bend: k['bend'] = (-1. if r.random() < .6 else -2., r.uniform(.07, .13))
        tr.note(t, q, d * (r.uniform(.7, .9) if sec < .3 else r.uniform(.93, 1.02)), v, **k)
        if fam and .25 < sec < 1.6: tr.note(t + d * .98, q, .3, .6, inst='gretsch_rel', g=-13)       # the finger leaving the string; after a long note it would be louder than what is left of the note
    return tr
def groove(t, stem, a, n, kick=(), snare=(), ghost=(), hat=(), ride=(), g=(0, 0, 0, 0, 0), feel=.05, hatart='hh_closed', seed=1, kv=1., sv=1.):
    """A drummer for n bars from bar a. Every limb has its own list of bars; the order never repeats bar by bar, the fourth bar leans
    into the next one, loudness breathes over four bars and hard backbeats move between centre, edge and rim."""
    r = np.random.default_rng(seed * 97 + a); arc = lambda b: 1 + feel * np.sin(2 * np.pi * (b % 4) / 4 - 1.2) + r.normal(0, .02)
    def order(p):
        p = [p] if isinstance(p, str) else list(p); out = []
        for i in range(n):
            if i % 4 == 3 and len(p) > 1: out.append(p[-1]); continue
            c = [q for q in (p[:-1] if len(p) > 1 else p) if not out or q != out[-1]] or p; out.append(c[r.integers(len(c))])
        return out
    if kick: k = t('v_kick', stem, -3 + g[0]); [k.steps(a + i, p, vel=arc(i) * kv) for i, p in enumerate(order(kick))]
    if snare:
        s = t('v_snare', stem, -5 + g[1])
        for i, p in enumerate(order(snare)):
            for j, c in enumerate(p):
                if c in STEPV: v = STEPV[c] * arc(i) * sv * (1 + r.normal(0, .06)); s.note((a + i) * 4 + j / 4, None, .25, v, 'snare_rimshot' if v > .93 and r.random() < .35 else 'snare_center' if r.random() < .75 else 'snare_offcenter', dt=r.normal(0, .003))
    if ghost: gh = t('v_ghost', stem, -14.5 + g[2]); [gh.steps(a + i, p, vel=arc(i) * 1.1) for i, p in enumerate(order(ghost))]
    if hat:
        h = t('v_hat', stem, -12.5 + g[3])
        for i, p in enumerate(order(hat)):
            for j, c in enumerate(p):
                if c in STEPV: h.note((a + i) * 4 + j / 4, None, .25, STEPV[c] * arc(i + .5) * (1 + r.normal(0, .08)), hatart)
                elif c == 'O': h.note((a + i) * 4 + j / 4, None, .5, .7, 'hh_half', dt=0)
                elif c == 'P': h.note((a + i) * 4 + j / 4, None, .25, .6, 'hh_pedal')
    if ride: q = t('v_ride', stem, -12 + g[4]); [q.steps(a + i, p, vel=arc(i)) for i, p in enumerate(order(ride))]
FILLS = [[('s', 2, .55), ('s', 2.25, .4), ('h', 2.5, .8), ('h', 2.75, .55), ('l', 3, .85), ('l', 3.25, .6), ('l', 3.5, .9), ('s', 3.75, .75)], [('s', 3, .7), ('s', 3.25, .45), ('s', 3.5, .85), ('l', 3.75, .9)], [('h', 1.5, .7), ('h', 2, .8), ('l', 2.5, .75), ('l', 3, .85), ('s', 3.25, .5), ('s', 3.5, .9)], [('s', 2.5, .5), ('s', 2.67, .4), ('s', 2.83, .55), ('h', 3, .85), ('h', 3.33, .7), ('l', 3.67, .9)], [('l', 2, .6), ('l', 2.75, .8), ('l', 3.5, .95)]]
def drumfill(t, bar, kind=0, v=.9, stem='fight', g=0):
    for w, q, a in FILLS[kind % len(FILLS)]: (t('v_snare', stem) if w == 's' else t('v_htom' if w == 'h' else 'v_ltom', stem, -7 + g)).note((bar - 1) * 4 + q, None, .3, a * v)
def hold(tr, pr, voices, lo, hi, vel=.6, swell=None):
    """Sung or bowed chords, one line per voice, so that every singer moves by the smallest step"""
    prev = None; line = [[] for _ in range(voices)]
    for t, L, r, b, pcs in pr:
        v = voicing(pcs, lo, hi, voices, prev); prev = v
        for i, m in enumerate(v):
            q = line[i]
            if q and q[-1][1] == m and abs(q[-1][0] + q[-1][2] - t) < .01 and q[-1][2] + L <= 8: q[-1][2] += L
            else: q.append([t, m, L])
    for i, q in enumerate(line):
        for t, m, L in q: tr.note(t, m, L, vel, line=i, pan=(i - (voices - 1) / 2) * .35, **({'swell': swell} if swell else {}))
def phrase(tr, ns, vel=.75, tr_=0, breath=1., scoop=0., grace=0., tongue=0., alt=None):
    """A wind or bowed player: the line grows towards the top of each phrase and lets go after it, every long note has its own swell,
    last notes are given up early; scoop = chance to slide in from below, grace = chance of a quick upper or lower
    neighbour, tongue = share of notes that start anew instead of being slurred."""
    r = tr.rng; groups = [[]]
    for i, n in enumerate(ns):
        if groups[-1] and (n[0] - groups[-1][-1][0] - groups[-1][-1][2] > .2 or (groups[-1][-1][2] >= 2 and n[0] % 4 < .01 and n[0] - groups[-1][0][0] >= 7)): groups.append([])
        groups[-1].append(n)
    for g in groups:
        k = max(range(len(g)), key=lambda i: (g[i][1] + 2 * min(g[i][2], 2), i))
        for i, (t, m, d, a) in enumerate(g):
            sec = d * tr.song.spb; w = -.13 * (1 - (i + 1) / (k + 1)) if i <= k else -.16 * (i - k) / max(1, len(g) - 1 - k); v = vel + a + w * breath + .06 + (.03 if t % 2 < .01 else 0) + r.normal(0, .035 if sec > .5 else .07); o = {}; last = i == len(g) - 1; j = r.normal(0, .009) + (r.uniform(.005, .025) if i == 0 else 0)
            if sec > .42 and tr.sus: q = r.uniform(-.06, .06); o['arc'] = (.70 + q, 1., .42 + q) if last else [(.62, .97, 1.), (.92, 1., .72), (.74, 1., .84), (.68, .9, 1.)][r.integers(4)] if sec > .8 else (.86 + q, 1., .82 - q)
            if alt and sec > .8 and r.random() < .6: o['inst'] = alt         # another recording of long notes, with its own swell and vibrato
            prev = g[i - 1][1] + tr_ if i and r.random() >= tongue else None; gap = i + 1 < len(g) and tongue and r.random() < tongue
            if sec > .6 and r.random() < scoop: o['bend'] = (-r.uniform(.5, 1.6), r.uniform(.06, .14))
            if i and sec > .5 and r.random() < grace: tr.note(t - .09 / tr.song.spb, m + tr_ + (2 if r.random() < .6 else -2), .1 / tr.song.spb, v - .15, dt=j); prev = None
            tr.note(t, m + tr_, d * (r.uniform(.86, .95) if last or gap else r.uniform(.8, .95) if sec < .4 and r.random() < .5 else 1.), v, prev=prev if tr.legato else None, dt=j, **o)
    return tr

# ------------------------------------------------------------------------------------------------- round 3: takes of real players
def take(t, stem, bar, name, src=0, n=1, gain=0., v=.9, seat='take', kick=None, snare=None, kg=-6., sg=-9., tag=None):
    """n bars of a recorded take from its bar src. kick and snare name sampled drums that are struck exactly where the player struck."""
    g = Inst('loops').arts[name][0]; n = min(n, g['beats'] / 4 - src); x = t(seat, stem, gain, **({'tag': tag} if tag else {})); x.note(bar * 4, None, n * 4, v, name, src=src * 4)
    for inst, hits, gn in ((kick, 'kicks', kg), (snare, 'snares', sg)):
        if inst: y = t(inst, stem, gn, human=1., late=0.); [y.note(bar * 4 + b - src * 4, None, .5, float(np.clip(v + .04 + h / 40, .3, 1.))) for b, h in g[hits] if src * 4 - .1 <= b < (src + n) * 4 - .1]
def drummer(t, stem, a, n, takes, gain=0., seed=1, fill=None, step=4, **k):
    """n bars played by one drummer: stretches of `step` bars from different places of his takes, never the same place twice in a row; fill = (name, bar) closes the section"""
    r = np.random.default_rng(seed); pool = [(nm, s) for nm in takes for s in range(0, max(1, int(round(Inst('loops').arts[nm][0]['beats'] / 4)) - 1), 2)]; last = None; i = 0; end = n - (1 if fill else 0)
    while i < end:
        nm, s = [p for p in pool if p != last][r.integers(len(pool) - (last is not None))]; last = (nm, s); m = min(step, end - i, int(round(Inst('loops').arts[nm][0]['beats'] / 4)) - s); take(t, stem, a + i, nm, s, m, gain, **k); i += m
    if fill: take(t, stem, a + n - 1, fill[0], fill[1], 1, gain, **k)
def strike(tr, pr, at_=((0, 2.4), (2.5, 1.4)), lo=45, vel=.8, art=None):
    """Ringing chords of the recorded guitarist, moved to the nearest root"""
    for t, L, r, b, pcs in pr:
        for q, d in at_:
            if q < L: tr.note(t + q, low(r, lo), min(d, L - q + .2), vel + tr.rng.normal(0, .05) - (.06 if q else 0), art or ('long' if d * tr.song.spb > .8 else 'short'))
