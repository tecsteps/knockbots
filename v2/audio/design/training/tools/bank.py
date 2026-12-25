#!/usr/bin/env python3
"""Turn fetched samples into a playable bank: resampled to 48 kHz, trimmed to the onset,
tuned (measured fundamental against the note name), loudness measured, microphones of one
drum take summed to stereo. No generated sound.

usage: python3 -I bank.py SAMPLES_DIR BANK_DIR [instrument ...]
"""
import json, os, re, sys, collections
from concurrent.futures import ProcessPoolExecutor
import numpy as np, soundfile as sf, soxr
from scipy import signal
SR = 48000; HERE = os.path.dirname(os.path.abspath(__file__))
SEMI = dict(c=0, d=2, e=4, f=5, g=7, a=9, b=11)
DYN = dict(ppp=.5, pp=1, p=2, mp=3, mf=4, f=5, ff=6, fff=7, soft=2, med=4, medium=4, loud=6)
MICS = dict(top=(1, 0), cl=(.9, 0), kick=(1, 0), ohl=(.8, -1), ohr=(.8, 1), oh=(.8, 0))
MICS['in'] = (1, 0); MICS.update(snaremic=(1, 0), kickmic=(1, 0), room=(.9, 0), mid=(.7, 0), close=(1, 0))
VD = {'v_kick', 'v_snare', 'v_hat', 'v_ride', 'v_crash', 'v_ltom', 'v_htom', 'v_bongo', 'v_shaker'}
DRUM = VD | {'kick', 'snare', 'snare_deep', 'hat', 'crash', 'ride', 'tom_hi', 'tom_mid', 'tom_lo', 'tom_sub', 'china', 'kick_big'}
PERC = DRUM | {'bassdrum1', 'bassdrum2', 'timpani', 'timpani_roll', 'tom1', 'tom2', 'framedrum', 'darbuka', 'conga', 'shaker', 'claps', 'tamb', 'woodblock', 'slitdrum', 'anvil', 'brake', 'clash', 'suscym', 'gong', 'triangle', 'fingercym', 'snare_orch', 'snare_rope', 'giant', 'logdrum', 'djembe', 'zither_gliss', 'cajon', 'claves', 'cowbell', 'guiro', 'ratchet', 'slapstick', 'flexatone', 'body', 'b_snare', 'b_stir', 'b_hat', 'b_kick', 'b_splash'}
PLUCK = {'gretsch', 'gretsch_ham', 'gretsch_stac', 'gretsch_rel', 'gtr_amp', 'piano', 'harp', 'zither', 'zither_vib', 'kalimba', 'kalimba_t', 'mbira', 'marimba', 'balafon', 'vibes', 'glock', 'tubular', 'chimes', 'guitar', 'bass', 'bass_round', 'bass_flat', 'bass_stac', 'vln_pizz', 'vla_pizz', 'vc_pizz', 'cb_pizz', 'strumstick', 'xylo', 'upright', 'vlnsolo_pizz', 'ubass', 'ganjo'}
STAC = {'vln_spic', 'vla_spic', 'vc_spic', 'cb_spic', 'horn_stac', 'tpt_stac', 'tbn_stac', 'tuba_stac', 'flute_stac', 'recorder_t_stac', 'bari_stac', 'cello_stac', 'bassoon_stac', 'clarinet_stac', 'oboe_stac', 'tbn_short', 'wartuba'}
def parse(inst, path):
    b = re.sub(r'\.\w+$', '', path.split('/')[-1]); r = dict(vel=None, rr=1, note=None, art='')
    toks = re.split(r'[_\s]+', b); keep = []
    if inst == 'voice': m = re.fullmatch(r'vowel_a_([a-g]b?\d)(?:_from([a-g]b?\d))?', b); n = lambda q: SEMI[q[0]] - (q[1] == 'b') + 12 * (int(q[-1]) + 1); r.update(note=n(m[1]), art='sus' if not m[2] else f'from{n(m[2]) - n(m[1])}', vel=4.); return r
    if inst == 'cello_stac': b = re.sub(r'([a-z])(\d)$', r'\1_\2', b); toks = re.split(r'_', b); toks = [*toks[:-1], 'rr' + toks[-1]]
    if inst == 'gtr_amp': toks[-1] = 'rr' + toks[-1]; r['vel'] = 3. if 'soft' in toks else 5.; toks = [t for t in toks if t != 'soft']
    for t in toks:
        m = re.fullmatch(r'([a-gA-G])(#|b)?(-?\d)', t)
        if m and inst not in PERC and r['note'] is None: r['note'] = SEMI[m[1].lower()] + {'#': 1, 'b': -1, None: 0}[m[2]] + 12 * (int(m[3]) + 1); continue
        m = re.fullmatch(r'vl?(\d+)', t)
        if m: r['vel'] = float(m[1]); continue
        m = re.fullmatch(r'rr(\d+)', t)
        if m: r['rr'] = int(m[1]); continue
        m = re.fullmatch(r'(ppp|pp|p|mp|mf|f|ff|fff|soft|med|medium|loud)(\d*)', t)
        if m: r['vel'] = float(DYN[m[1]]); r['rr'] = int(m[2] or 1); continue
        if re.fullmatch(r'(Main|Mid|Sum|main|sum|Close|Far|Overhead|snaremic|kickmic|oh|room|mid|looped|twang|staccato|hammer|release|vowel|a|s\d|0?\d|k\d+(alt)?|\d+|cnd|d|g|var\d|r\d+)', t): continue
        keep.append(t)
    r['art'] = '_'.join(keep).lower(); r['vel'] = r['vel'] or 4.
    return r
def f0(x, lo=25, hi=4500):
    n = min(len(x), int(.5 * SR)); s = x[int(.12 * SR):int(.12 * SR) + n]
    if len(s) < 2400: s = x[:9600]
    s = s - s.mean(); N = 2 ** int(np.ceil(np.log2(len(s) * 2))); a = np.fft.irfft(np.abs(np.fft.rfft(s, N)) ** 2)[:len(s)]
    e = np.cumsum(s[::-1] ** 2)[::-1]; e0 = np.cumsum(s ** 2); L = len(s); tau = np.arange(1, L // 2)
    d = e0[L - 1 - tau] + e[tau] - 2 * a[tau]; c = d * tau / np.maximum(np.cumsum(d), 1e-12); a0, a1 = int(SR / hi), min(int(SR / lo), len(c) - 2)
    k = np.arange(a0, a1); w = c[a0:a1]; m = np.where((w < .15) & (w <= c[a0 - 1:a1 - 1]) & (w <= c[a0 + 1:a1 + 1]))[0]; i = k[m[0]] if len(m) else k[np.argmin(w)]
    y0, y1, y2 = c[i - 1], c[i], c[i + 1]; q = (y0 - y2) / (2 * (y0 - 2 * y1 + y2) + 1e-12); return SR / (i + 1 + q), y1
def fine(x, f):
    s = x[int(.08 * SR):int(1.6 * SR)]
    if len(s) < 4800: s = x[:9600]
    N = 2 ** 18; S = np.abs(np.fft.rfft(s * np.hanning(len(s)), N)); cents = np.arange(-70, 71, 2); best = np.zeros(len(cents))
    for h in range(1, 5):
        if f * h > 9000: break
        idx = f * h * 2 ** (cents / 1200) * N / SR; v = np.interp(idx, np.arange(len(S)), S); best += v / (v.max() + 1e-12) * [1, .7, .5, .3][h - 1]
    i = int(np.argmax(best)); return float(cents[i]) if 0 < i < len(cents) - 1 else 0.
KW = [signal.butter(2, 60, 'hp', fs=SR, output='sos'), signal.butter(1, 1500, 'hp', fs=SR, output='sos')]
def loud(x, perc):
    m = x if x.ndim == 1 else x.mean(1); k = signal.sosfilt(KW[0], m); k = k + .6 * signal.sosfilt(KW[1], k); w = int((.08 if perc else .35) * SR); p = np.convolve(k ** 2, np.ones(w) / w, 'valid') if len(k) > w else np.array([np.mean(k ** 2)])
    p = p[:int(2.5 * SR)]; return 10 * np.log10(p.max() + 1e-12)
def work(a):
    inst, files, src, out = a; perc = inst in PERC; groups = collections.OrderedDict()
    for f in files:
        r = parse(inst, f['path']); mic = None
        if inst in DRUM:
            p = f['path'].split('/'); mic = next(q for q in reversed(p[:-1]) if q in MICS)
        groups.setdefault((r['art'], r['note'], r['vel'], r['rr'], f['path'] if mic is None else ''), []).append((r, mic, f))
    regs, chunks, pos = [], [], 0
    for g in groups.values():
        r = g[0][0]; mix = None
        for _, mic, f in g:
            x, sr = sf.read(os.path.join(src, f['local']), dtype='float32', always_2d=True)
            if sr != SR: x = soxr.resample(x, sr, SR, 'HQ')
            x = x[:, :2]
            if mic:
                gn, pan = MICS[mic]; x = x if x.shape[1] == 2 else np.repeat(x, 2, 1) * (np.array([1, .12]) if pan < 0 else np.array([.12, 1]) if pan > 0 else np.array([.7, .7])); x = x * gn
                if mix is None: mix = x
                else: n = max(len(mix), len(x)); m = np.zeros((n, 2), 'f4'); m[:len(mix)] += mix; m[:len(x)] += x; mix = m
            else: mix = x
        x = mix - mix.mean(0); x = signal.sosfilt(signal.butter(2, 22, 'hp', fs=SR, output='sos'), x, axis=0).astype('f4')
        m = np.abs(x).max(1); pk = m.max(); ms = m[:len(m) // 48 * 48].reshape(-1, 48).max(1); on = int(np.argmax(ms > pk * (.012 if perc or inst in PLUCK or inst in STAC else .03))) * 48; on = max(0, on - 72)
        x = x[on:on + int((9 if inst not in ('piano', 'gong', 'tubular') else 12) * SR)]; e = np.sqrt(np.convolve((x ** 2).mean(1), np.ones(480) / 480, 'same')); q = np.where(e > e.max() * 10 ** (-66 / 20))[0][-1] + 1; x = x[:q]; fo = min(len(x) // 4, 2400); x[-fo:] *= np.linspace(1, 0, fo)[:, None] ** 2
        x[:48] *= np.linspace(0, 1, 48)[:, None]; w = 960; en = np.sqrt(np.convolve((x[:int(1.2 * SR)] ** 2).mean(1), np.ones(w) / w, 'same')); att = int(np.argmax(en > .6 * en.max())) / SR
        d = dict(art=r['art'], note=r['note'], vel=r['vel'], rr=r['rr'], at=pos, n=len(x), loud=round(float(loud(x, perc or inst in STAC or inst in PLUCK)), 2), peak=float(np.abs(x).max()), attack=round(att, 4), path=g[0][2]['path'])
        if r['note'] is not None: d['f0'], d['conf'] = map(float, f0(x.mean(1)))
        if x.shape[1] == 1: x = np.repeat(x, 2, 1); d['mono'] = 1
        regs.append(d); chunks.append(x); pos += len(x)
    noted = [d for d in regs if d['note'] is not None]; msg = ''
    if noted:
        diff = [69 + 12 * np.log2(d['f0'] / 440) - d['note'] for d in noted if d['conf'] < .3] or [0]; oc = 12 * int(np.round(np.median(diff) / 12)); dev = []
        off = [0]
        for d, x in zip(regs, chunks):
            nom = d['note'] + oc; c = fine(x.mean(1), 440 * 2 ** ((nom - 69) / 12)); d['root'] = nom + c / 100; dev.append(c); m = 69 + 12 * np.log2(d['f0'] / 440)
            if d['conf'] < .2 and abs(m - nom) > .8 and abs((m - nom) % 12) not in (0,) and min((m - nom) % 12, 12 - (m - nom) % 12) > .8: off.append(1); d['suspect'] = round(m - nom, 2)
        msg = f'octave {oc:+d}, notes {min(d["note"] for d in noted) + oc}..{max(d["note"] for d in noted) + oc}, cents mean {np.mean(dev):.0f} max {np.max(np.abs(dev)):.0f}, suspect {[(d["path"].split("/")[-1], d["suspect"]) for d in regs if "suspect" in d][:4]}'
    np.save(os.path.join(out, inst + '.npy'), np.concatenate(chunks).astype('f4')); json.dump(regs, open(os.path.join(out, inst + '.json'), 'w'))
    arts = collections.Counter(d['art'] for d in regs); return f'{inst:14s} {len(regs):4d} regions, vel {sorted({d["vel"] for d in regs})}, rr {max(d["rr"] for d in regs)}, attack {np.median([d["attack"] for d in regs]):.3f} s, {msg} arts {dict(arts.most_common(12))}'
if __name__ == '__main__':
    src, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True); by = collections.OrderedDict()
    for f in json.load(open(os.path.join(HERE, '..', 'sources.json')))['files']: by.setdefault(f['instrument'], []).append(f)
    todo = [(k, v, src, out) for k, v in by.items() if not sys.argv[3:] or k in sys.argv[3:]]
    with ProcessPoolExecutor(3) as ex:
        for m in ex.map(work, todo): print(m, flush=True)
