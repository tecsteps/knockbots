#!/usr/bin/env -S uv run --script
# /// script
# requires-python = "==3.12.*"
# dependencies = ["mlx-audio==0.6.13", "mlx==0.33.0", "transformers==5.27.1", "numpy==2.5.5", "scipy==1.18.1", "soundfile==0.14.0", "praat-parselmouth==0.4.7"]
# ///
"""Volt's voice: text + emotion + voice in, finished WAV out.

  build.py say  --voice boiler --emotion dare "One more time. I dare you."  -o out.wav   new line, best of 4 takes
  build.py breath --voice boiler --inhale 2.4 --hold .9 --exhale 3 -o out.wav             the big breath
  build.py casting [voice ...]          the test lines of casting.json into casting/<voice>/
  build.py casting --finish             sound design only, from the stored takes in takes/ (no speech model needed)
  build.py design --voice boiler --seeds 1-4   new reference takes from the words in voices.json (scratch, not used until pinned)
  build.py pin --voice boiler --take FILE.npy --text "..."   make one of them the voice

Text marks: | is a silent beat (|| twice as long), never spoken. // divides parts that are acted on their own (also in --direct and --seeds). Emotions are in voices.json; --direct adds words.
Each WAV gets a .json with the subtitle, word times, phrase times and a 50 per second mouth level for lens and chest light.
KB_VOICE_HOME holds the model (2.5 GB, default ~/.cache/knockbots-voice)."""
import argparse, json, os, sys, glob, re, hashlib
import numpy as np, soundfile as sf
from scipy.signal import resample_poly
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import body as B
from body import SR, rec, put, fade, band, db, rms
os.environ.setdefault('HF_HOME', os.environ.get('KB_VOICE_HOME') or os.path.expanduser('~/.cache/knockbots-voice'))
CFG = json.load(open(HERE + '/voices.json'))
REPO, REV = 'mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-5bit', '6e936cfb98d95b707bd1f85351874a377230fe83'
ASR, ASR_REV = 'mlx-community/whisper-large-v3-turbo', 'a4aaeec0636e6fef84abdcbe3544cb2bf7e9f6fb'

# ==================== the actor: a voice designed from words, pinned by the codes of one approved take
class Actor:
    def __init__(s):
        from huggingface_hub import snapshot_download
        from mlx_audio.tts.utils import load_model
        s.m = load_model(snapshot_download(REPO, revision=REV))
    def say(s, text, instruct, seed, ref=None, temp=.9, top_p=1., rep=1.05):
        import mlx.core as mx
        m = s.m; T = m.talker; c = m.config.talker_config; mx.random.seed(seed)
        x, _, pad = m._prepare_generation_inputs(text=(ref['text'] + ' ' if ref else '') + text, language='english', instruct=instruct)
        given = np.asarray(ref['codes']).astype(np.int32) if ref else np.zeros((0, c.num_code_groups), np.int32)
        if ref:                                             # the reference is already spoken; the model goes on in the same voice
            R = mx.array(given)[None]; e = T.get_input_embeddings()(R[:, :, 0])
            for i in range(R.shape[2] - 1): e = e + T.code_predictor.codec_embedding[i](R[:, :, i + 1])
            x = mx.concatenate([x, e.astype(x.dtype) + pad], axis=1)
        cache, cc, out, ids, eos = T.make_cache(), T.code_predictor.make_cache(), [], [], c.codec_eos_token_id
        no = [i for i in range(c.vocab_size - 1024, c.vocab_size) if i != eos]; most = int(40 + len(text) * 2.6)
        for step in range(most):
            lg, h = T(x, cache=cache); t = m._sample_token(lg, temperature=temp, top_k=50, top_p=top_p, repetition_penalty=rep, generated_tokens=ids or None, suppress_tokens=no + ([eos] if step < 3 else [])); ct = [t]
            for q in cc: q.keys = None; q.values = None; q.offset = 0
            for i in range(c.num_code_groups - 1):
                y = mx.concatenate([h[:, -1:, :], T.get_input_embeddings()(t)], axis=1) if i == 0 else T.code_predictor.codec_embedding[i - 1](ct[-1])
                l, cc, _ = T.code_predictor(y, cache=cc, generation_step=i); ct.append(m._sample_token(l, temperature=temp, top_k=50, top_p=top_p))
            x = pad + m._codec_embeds_for_tokens(ct); mx.eval(x, t)
            if int(t[0, 0]) == eos: break
            ids.append(int(t[0, 0])); out.append(mx.concatenate(ct, axis=1))
        codes = np.array(mx.concatenate(out, axis=0)).astype(np.int32); a, _ = m.speech_tokenizer.decode(mx.array(np.concatenate([given, codes]))[None])
        a = np.array(a[0]).astype(np.float32)[len(given) * 1920:]; mx.clear_cache(); return a, codes.astype(np.int16), step < most - 1

    def many(s, text, instruct, seed, n, ref, temp=.9, top_p=1., rep=1.05):
        """n takes of the same words at once: a batch costs little more than one take. Returns [(audio 24 kHz, codes, ended)]"""
        import mlx.core as mx
        m = s.m; T = m.talker; c = m.config.talker_config; mx.random.seed(seed); G = c.num_code_groups; E = T.code_predictor.codec_embedding
        x, _, pad = m._prepare_generation_inputs(text=ref['text'] + ' ' + text, language='english', instruct=instruct); given = np.asarray(ref['codes']).astype(np.int32)
        R = mx.array(given)[None]; e = T.get_input_embeddings()(R[:, :, 0])
        for i in range(G - 1): e = e + E[i](R[:, :, i + 1])
        x = mx.repeat(mx.concatenate([x, e.astype(x.dtype) + pad], axis=1), n, axis=0); cache, cc, out, eos = T.make_cache(), T.code_predictor.make_cache(), [], c.codec_eos_token_id; ids = [[] for _ in range(n)]; end = [None] * n
        no = [i for i in range(c.vocab_size - 1024, c.vocab_size) if i != eos]; most = int(40 + len(text) * 2.2)
        for step in range(most):                               # short GPU jobs: the screen stays smooth, and macOS does not stop them
            lg, h = T(x, cache=cache); mx.eval(lg, h); t = m._sample_token_batch(lg, temperature=temp, top_k=50, top_p=top_p, repetition_penalty=rep, generated_tokens_per_seq=ids, suppress_tokens=no + ([eos] if step < 3 else [])); ct = [t]
            for q in cc: q.keys = None; q.values = None; q.offset = 0
            for i in range(G - 1):
                y = mx.concatenate([h[:, -1:, :], T.get_input_embeddings()(t)], axis=1) if i == 0 else E[i - 1](ct[-1])
                l, cc, _ = T.code_predictor(y, cache=cc, generation_step=i); ct.append(m._sample_token_batch(l, temperature=temp, top_k=50, top_p=top_p))
                if i % 5 == 4: mx.eval(ct[-1])
            x = pad + m._codec_embeds_for_tokens(ct); mx.eval(x, t); row = np.array(t)[:, 0]
            for k in range(n):
                if end[k] is None and row[k] == eos: end[k] = step
                ids[k].append(int(row[k]))
            if all(v is not None for v in end): break
            out.append(mx.concatenate(ct, axis=1))
        O = np.array(mx.stack(out, axis=1)).astype(np.int32); res = []
        for k in range(n):
            q = O[k, :end[k]] if end[k] is not None else O[k]; a, _ = m.speech_tokenizer.decode(mx.array(np.concatenate([given[-40:], q]))[None]); res.append((np.array(a[0]).astype(np.float32)[40 * 1920:], q.astype(np.int16), end[k] is not None)); mx.clear_cache()
        return res

class Ear:                                                  # words and their times; also throws out takes with wrong words
    def __init__(s):
        from mlx_audio.stt.utils import load_model
        p = glob.glob(os.path.expanduser(f'~/.cache/huggingface/hub/models--{ASR.replace("/", "--")}/snapshots/{ASR_REV}'))
        if not p:
            from huggingface_hub import snapshot_download
            p = [snapshot_download(ASR, revision=ASR_REV)]
        s.m = load_model(p[0])
    def hear(s, x):
        import mlx.core as mx
        r = s.m.generate(mx.array(resample_poly(x, 2, 3).astype('f4')), word_timestamps=True, language='en', temperature=0.)
        return [[w['word'].strip(), round(float(w['start']), 3), round(float(w['end']), 3)] for g in r.segments for w in g.get('words', [])]

norm = lambda t: re.sub(r"[^a-z' ]", '', re.sub(r'[|.\-]', ' ', t.lower())).split()
def errors(want, got):
    a, b = norm(want), norm(' '.join(got)); d = np.arange(len(b) + 1)
    for i, w in enumerate(a, 1):
        p = d.copy(); d[0] = i
        for j, v in enumerate(b, 1): d[j] = min(p[j] + 1, d[j - 1] + 1, p[j - 1] + (w != v))
    return int(d[-1])

# ==================== sound design
def clean(x, words, v):
    """human breaths out: between the words only what belongs to a word may stay"""
    e = 20 * np.log10(B.env(x, .003, .03) + 1e-9); top = np.percentile(e, 95); g = np.ones(len(x)); T = np.arange(len(x)) / SR
    import parselmouth as pm
    P = pm.Sound(x, SR).to_pitch_ac(.005, 60, 500); voiced = np.interp(T, P.xs(), (P.selected_array['frequency'] > 0).astype(float)) > .5
    loud = voiced & (e > top - 32); loud = np.convolve(loud.astype(float), np.ones(4800) / 4800, 'same') > .25      # speech core
    i = np.flatnonzero(np.diff(np.concatenate([[0], loud, [0]]))); out = []
    for a, b in i.reshape(-1, 2): out.append([a / SR, b / SR])
    ph = []
    for a, b in out:
        if ph and a - ph[-1][1] < .22: ph[-1][1] = b
        else: ph.append([a, b])
    keep = np.zeros(len(x))
    hf = 20 * np.log10(B.env(band(x, 2500), .002, .012) + 1e-9); ht = np.percentile(hf, 97)
    for k, (a, b) in enumerate(ph):                         # stretch over the consonants before and after the voice, stop at the breath
        nx = ph[k + 1][0] if k + 1 < len(ph) else len(x) / SR; i = int(min(b, len(x) / SR - .01) * SR); quiet = 0; end = b
        w = [q for q in words if q[1] < b and q[2] > a]; hiss = bool(w) and re.sub(r'[^a-z]', '', w[-1][0].lower())[-1:] in ('s', 'x', 'z', 'e', 'h', 'f', 't', 'd', 'k', 'n')
        while hiss and i < min(len(x), int((min(nx - .06, b + .42)) * SR)) and quiet < .035:
            if hf[i] > ht - 24: end = i / SR; quiet = 0
            else: quiet += .002
            i += SR // 500
        ph[k] = [max(ph[k - 1][1] if k else 0, a - .10 if hf[max(0, int((a - .05) * SR))] > ht - 34 else a - .05), min(len(x) / SR, max(end + .05, b + .10))]
    for a, b in ph: keep[int(a * SR):int(b * SR)] = 1
    n = int(.03 * SR); keep = np.convolve(np.pad(keep, n), np.hanning(2 * n + 1) / np.hanning(2 * n + 1).sum(), 'same')[n:-n]; return x * keep, ph

def timing(x, ph, words, beats, v):
    """pauses are played by the machine, so they are set, not found: keeps the actor's rhythm but limits dead air"""
    out, w2, p2, t = [], [], [], 0.; cap = v.get('pause_max', .65); lead = v.get('lead', .16); parts = [np.zeros(int(lead * SR))]; t = lead
    for k, (a, b) in enumerate(ph):
        if k:
            gap = min(max(a - ph[k - 1][1], .03), cap) + beats.get(k, 0.); parts.append(np.zeros(int(gap * SR))); t += int(gap * SR) / SR
        s = fade(x[int(a * SR):int(b * SR)], .003, .01); parts.append(s); p2.append([round(t, 3), round(t + len(s) / SR, 3)])
        for w, c, d in words:
            if a - .05 <= (c + d) / 2 < b + .05: w2.append([w, round(t + max(0, c - a), 3), round(t + min(b, d) - a, 3)])
        t += len(s) / SR
    parts.append(np.zeros(int(v.get('tail', .5) * SR))); return np.concatenate(parts), p2, w2

def foley(y, ph, words, v, e, seed):
    """relays, vents and motor strain: all real recordings, sent through the same chest"""
    r = np.random.default_rng(seed); f = v['foley']; z = np.zeros(len(y)); lv = np.median([rms(y[int(a * SR):int(b * SR)]) for a, b in ph])
    def lay(name, t, g, lo=None, hi=None, a=0., b=None, i=.002, o=.03, rate=1.):
        s = rec(name, a, b)
        if rate != 1: s = np.interp(np.arange(0, len(s) - 1, rate), np.arange(len(s)), s)
        s = band(fade(s, i, o), lo, hi); m = np.max(B.env(s, .003, .02)) + 1e-9; put(z, s, t, g * lv / m)
    for k, (a, b) in enumerate(ph):                         # a relay closes before he speaks; later only now and then. Air leaves only when the mood gives a reason
        if k == 0 or r.random() < f.get('again', .3): lay(f['relay'][int(r.integers(len(f['relay'])))], a - r.uniform(.075, .13), db(f['relay_db'] - (3 if k else 0) - r.uniform(0, 3)), 200, f.get('relay_hi', 9000), rate=f.get('relay_rate', 1.) * r.uniform(.94, 1.07), b=.09, o=.04)
        gap = (ph[k + 1][0] if k + 1 < len(ph) else len(y) / SR) - b
        if f.get('vent') and e.get('vent') is not None and k == e.get('vent_at', len(ph) - 1) % len(ph): lay(f['vent'][int(r.integers(len(f['vent'])))], b + r.uniform(.10, .2), db(f['vent_db'] + e['vent']), 250, f.get('vent_hi', 8000), b=f.get('vent_s', .4), i=.03, o=.3)
    for w, a, b in words:
        if f.get('word_db') is not None and (not ph or all(abs(a - p[0]) > .09 for p in ph)): lay(f['word'][int(r.integers(len(f['word'])))], a - .015, db(f['word_db']), 400, f.get('relay_hi', 9000), b=.07, rate=r.uniform(.95, 1.08))
    s = e.get('strain', 0) * f.get('strain', 1)
    if s > 0:                                               # the drive works harder when he pushes: speed and level follow the loudness of the voice
        L = B.env(y, .06, .18); L = L / (L.max() + 1e-9); t = np.arange(0, len(y), 240) / SR; h = f.get('strain_hz', 62) * (1 + .55 * L[::240]); m = B.follow(rec(f.get('strain_rec', 'motor/contact_mic_razor_01'), .1), f.get('strain_base', 89.), t, h, len(y)); m = band(m, 120, 2600)
        z += m * (.25 + L) * L ** .5 * s * lv / rms(m)
    return z

def finish(raw, words, vname, emo, text, seed=None):
    """24 kHz take in, finished 48 kHz voice out"""
    v = CFG['voices'][vname]; e = {**CFG['emotions'][emo], **v.get('emotions', {}).get(emo, {})}
    seed = seed if seed is not None else int(hashlib.sha256((vname + text).encode()).hexdigest()[:6], 16); x = resample_poly(raw.astype(float), 2, 1); x = band(x / np.max(np.abs(x)) * .5, 50); x, ph = clean(x, words, v)
    b = {}
    if '|' in text:                                         # written beats go to the pause after the same number of words
        n = 0; marks = []
        for tok in re.findall(r'\|+|[^\s|]+', text):
            if tok[0] == '|': marks.append((n, .35 * len(tok)))
            else: n += 1
        for n, d in marks:
            for k in range(1, len(ph)):
                if sum((w[1] + w[2]) / 2 < ph[k][0] for w in words) == n: b[k] = d
    x, ph, words = timing(x, ph, words, b, v)
    p = {**v['voice'], 'range': v['voice']['range'] * e.get('range', 1), 'servo': v['voice']['servo'] * e.get('servo', 1)}
    if p.get('f0'): p['f0'] *= 2 ** (e.get('st', 0) / 12)
    y, t, f = B.body_voice(x, p)
    if v.get('larynx'):
        q = v['larynx']; m = B.larynx(y, t, f, q); y = np.sqrt(1 - q['mix'] ** 2) * y + q['mix'] * m * rms(y) / rms(m)
    y = B.press(y / rms(y) * .08, -26, 2.2); fo = foley(y, ph, words, v, e, seed)
    s = dict(v['speaker']); s['drive'] *= e.get('drive', 1); s['buzz'] = s.get('buzz', 0) * e.get('buzz', 1); d = B.speaker(y, s)
    c = dict(v['chest']); y = B.chest(d + fo * .7, c, c.get('rattle', 0) * e.get('rattle', 1)) + .5 * fo; y = B.master(y, e.get('lufs', -18.), v.get('presence', 2.5)); y = fade(y, .003, .12)
    return y, words, ph

def breath(vname, inhale=None, hold=None, exhale=None, seed=1):
    """one huge breath. Air recordings are the lungs; the mouth opens (formants of a big body), pressure rises, a valve holds it, then it all goes out:
    burst, broad rush, a valve lip that starts to flap as the pressure drops, last weak puffs."""
    from scipy.ndimage import gaussian_filter1d
    v = CFG['voices'][vname]; b = v['breath']; D = b.get('time', [2.4, .9, 3.2]); inhale, hold, exhale = inhale or D[0], hold or D[1], exhale or D[2]
    r = np.random.default_rng(seed); lead = .12; n = int((lead + inhale + hold + exhale + .6) * SR); z = np.zeros(n); k = 1 / v['voice']['size']
    def mouth(x, F0, F1, w0=.8, lo=.22, real=.35):          # time-varying vowel: F0 -> F1 list of (hz, gain dB); part of the recording stays as it is
        S = B.spectra(x); m = np.abs(np.fft.rfftfreq(1536, 1 / SR)); u = np.linspace(0, 1, len(S))[:, None] ** w0; A = np.full(S.shape, lo * .4)
        for (f0, g0), (f1, g1) in zip(F0, F1): f = (f0 + (f1 - f0) * u) * k; g = db(g0 + (g1 - g0) * u); bw = 70 + .13 * f; A = A + g / np.sqrt(1 + ((m[None] - f) / bw) ** 2)
        y = B.unspectra(S / np.exp(B.flat(S)) * A, len(x)); return y / rms(y) + real * x / rms(x)
    def wander(L, hz, depth_db): q = gaussian_filter1d(r.standard_normal(int(L * 200) + 8), 200 / hz / 4); q /= q.std() + 1e-9; return db(depth_db * np.interp(np.arange(int(L * SR)) / SR * 200, np.arange(len(q)), q))
    def loop(name, a, c, L):
        x = rec(name, a, c); q = int(.12 * SR); o = np.zeros(int(L * SR) + len(x)); i = 0
        while i < L * SR: put(o, fade(x, .12, .12), i / SR); i += len(x) - q
        return o[:int(L * SR)]
    def lay(name, t, g, a=0., c=None, lo=60, hi=None, i=.003, o=.05, rate=1.):
        s = rec(name, a, c); s = np.interp(np.arange(0, len(s) - 1, rate), np.arange(len(s)), s); s = band(fade(s, i, o), lo, hi); put(z, s, t, g / (np.max(B.env(s, .003, .02)) + 1e-9))
    A, U = [(700, -3), (1150, -3), (2600, -4), (3600, -4), (6200, 0)], [(310, 0), (760, -10), (2300, -20), (3400, -24)]
    # in: one long pull, or several gulps when the lungs are small
    u = np.linspace(0, 1, int(inhale * SR)); G = b.get('gulps', [[0, 1]]); gate = np.zeros(len(u))
    for g0, g1 in G: q = np.clip((u - g0) / (g1 - g0), 0, 1); gate = np.maximum(gate, np.minimum(q / .12, 1) * np.minimum((1 - q) / .05, 1) * (.4 + .6 * q))
    flow = gate * (.3 + .7 * u ** .8); a = mouth(loop(b['in_air'], *b['in_at'], inhale), U, [(620, 2), (1500, -2), (3000, -7), (4300, -10)], 1.2) * flow * wander(inhale, 7, 1.2); put(z, a, lead, .11 * b['in'] / rms(a))
    T = np.arange(0, inhale, .01); load = np.interp(T, np.arange(len(u)) / SR, gate); hz = b['pump_to'] * (.72 + .3 * T / inhale + .16 * gaussian_filter1d(load, 9)) * (1 + .018 * gaussian_filter1d(r.standard_normal(len(T)), 3) * 3)
    pump = B.follow(rec(b['pump'], .1), b['pump_hz'], T, hz, len(u)); pump = band(pump, 80, b.get('pump_hi', 1500)) * (.12 * np.minimum(u / .08, 1) + gate * (.4 + .6 * u)) * np.minimum((1 - u) / .02, 1) * wander(inhale, 11, 1.5); put(z, pump, lead, .05 * b['motor'] / rms(pump))
    for name, a0, c0, at, g, rate in b['creaks']: lay(name, lead + at * inhale, .10 * g, a0, c0, 120, 5000, .02, .12, rate)
    t = lead + inhale; lay(b['valve'], t - .03, .16, 0, .25)
    for q in b.get('ticks', []): lay(b['tick'], t + q * hold, .05, 0, .1, 300)
    if b.get('groan'): nm, a0, c0, g, rate = b['groan']; lay(nm, t + .15 * hold, .05 * g, a0, c0, 90, 3000, .08, .15, rate)
    # out
    t += hold; rel, rg = b['release'], b.get('release_gain', 1.); lay(rel, t - .05, .2 * rg, 0, .3); N = int(exhale * SR); u = np.linspace(0, 1, N); s = u * exhale
    broad = mouth(loop(b['out_air'], *b['out_at'], exhale), A, b.get('out_to', [(420, -2), (900, -6), (2400, -8), (3700, -5), (7000, -4)]), .7, real=.6); sharp = loop(b.get('burst_air', 'steam/burst_01'), .05, .6, exhale); sharp = sharp / rms(sharp)
    p = np.exp(-b.get('leak', 1.9) * u); st = b.get('soft', .02); f_broad = np.minimum(s / st, 1) * p * np.clip((.86 - u) / .3, 0, 1) ** .6; f_sharp = np.minimum(s / .008, 1) * np.exp(-s / .22) * b.get('burst', .8)
    rate = np.maximum(4, b.get('flap', 11) * (1 - .55 * u)) * np.interp(np.arange(N) / SR * 200, np.arange(int(exhale * 200) + 8), 1 + .9 * gaussian_filter1d(r.standard_normal(int(exhale * 200) + 8), 14) * 4 * .25); ph = 2 * np.pi * np.cumsum(rate) / SR
    lip = np.clip(np.sin(ph) * .5 + .5, 0, 1) ** 1.6; dep = b.get('flutter', .3) * np.clip((u - .3) * 2.5, 0, 1); f_broad = f_broad * (1 - dep + dep * lip * 1.7) * wander(exhale, 6, 1.6)
    o = broad * f_broad + sharp * f_sharp
    for q, g, w in b.get('puffs', [[.84, .22, .16], [.93, .13, .12]]): i = np.exp(-.5 * ((s - q * exhale) / (w / 2.4)) ** 2); o += broad * i * g
    if b.get('under'): q = loop(b['under'], *b.get('under_at', [.6, 2.6]), exhale); o += q / rms(q) * db(b.get('under_db', -13)) * np.minimum(s / .05, 1) * np.clip((1 - u) / .5, 0, 1) * wander(exhale, 5, 2)
    put(z, o, t, .15 / rms(o))
    if b.get('end'): nm, g, rate = b['end']; lay(nm, t + exhale * .98, .09 * g, 0, .5, 100, 8000, .004, .1, rate)
    s = dict(v['speaker']); c = v['chest']; d = B.speaker(z, {**s, 'drive': s['drive'] * .6}); d = .4 * d + .6 * z; y = band(B.chest(d, {**c, 'mix': c['mix'] * 1.3}, c.get('rattle', 0) * .5), 65)
    y = B.limit(y * db(-21 - B.lufs(y)), db(-3)); y = fade(y, .003, .3)
    return y, [], [[lead, round(lead + inhale, 3)], [round(t, 3), round(t + exhale, 3)]], dict(inhale=[lead, inhale], hold=[round(lead + inhale, 3), hold], exhale=[round(t, 3), exhale])

# ==================== files
def store(path, y, text, vname, emo, words, ph, extra=None):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True); sf.write(path, y.astype(np.float32), SR, subtype='PCM_16'); h = SR // 50; m = np.array([rms(y[i:i + h]) for i in range(0, len(y), h)]); m = np.clip((20 * np.log10(m + 1e-9) + 48) / 36, 0, 1)
    json.dump(dict(text=re.sub(r'\s*\|+\s*', ' ', text).strip(), voice=vname, emotion=emo, seconds=round(len(y) / SR, 3), first_sound=ph[0][0] if ph else 0, phrases=ph, words=words, **(extra or {}), level_hz=50, level=[round(float(a), 2) for a in m]), open(os.path.splitext(path)[0] + '.json', 'w'))
def reference(vname, emo='calm'):
    d = np.load(f'{HERE}/refs/{vname}.npz'); return dict(text=str(d['text']), codes=d['codes'])
def direction(vname, emo, direct=''):
    v = CFG['voices'][vname]; return ' '.join(s for s in [v['design'], CFG['emotions'][emo]['act'], v.get('emotions', {}).get(emo, {}).get('act', ''), direct] if s)
def takes(actor, vname, emo, text, seeds, direct='', pin=True):
    """takes are kept in KB_VOICE_HOME/takes, so only new words, directions or seeds cost time. actor is a function that loads the model when needed"""
    spoken = re.sub(r'\s*\|+\s*', ' ', text).strip(); out = []; ref = reference(vname) if pin else None; how = direction(vname, emo, direct)
    for s in seeds:
        key = hashlib.sha256(repr((REV, how, spoken, s, ref and (ref['text'], ref['codes'].tobytes()))).encode()).hexdigest()[:20]; p = f"{os.environ['HF_HOME']}/takes/{vname}-{key}.npz"
        if os.path.exists(p): q = np.load(p); a, c, ok = q['a'], q['c'], bool(q['ok'])
        else: a, c, ok = actor().say(spoken, how, s, ref); os.makedirs(os.path.dirname(p), exist_ok=True); np.savez(p, a=a, c=c, ok=ok)
        out.append((s, a, c, ok)); print(f'  take {s}: {len(a) / 24000:.1f} s' + ('' if ok else ' (did not end)'), flush=True)
    return out
def once(make):
    box = []
    def get():
        if not box: box.append(make())
        return box[0]
    get.drop = box.clear; return get
def choose(ear, tk, text):
    best = None
    for s, a, c, ok in tk:
        w = ear.hear(a); er = errors(text, [q[0] for q in w]) + (0 if ok else 3); n = max(1, len(norm(text))); rate = len(a) / 24000 / n; cost = er + .3 * abs(np.log(rate / .42)); print(f'  take {s}: {er} wrong, "{" ".join(q[0] for q in w)}"', flush=True)
        if best is None or cost < best[0]: best = (cost, s, a, c, w)
    return best[1:]
def perform(actor, ear, vname, emo, text, sd, direct=''):
    """one line, or several separately acted parts divided by // (a yelp // then a dry remark). Returns take, words and the text with beats"""
    P = [q.strip() for q in text.split('//')]; Q = [q.strip() for q in direct.split('//')]; S = [q for q in str(sd).split('//')]; X, W, used, t = [], [], [], 0.
    for i, q in enumerate(P):
        k, x, c, w = choose(ear(), takes(actor, vname, emo, q, seeds(S[min(i, len(S) - 1)]), Q[i] if i < len(Q) else Q[-1]), q); used.append(k)
        if i: X.append(np.zeros(int(.5 * 24000))); t += .5
        lv = np.max(np.abs(x)) + 1e-9; X.append(x / lv * (.6 if len(P) > 1 else .9)); W += [[a, round(b + t, 3), round(e + t, 3)] for a, b, e in w]; t += len(x) / 24000
    return np.concatenate(X), W, used, ' || '.join(P)
def seeds(t): return [int(i) for q in t.split(',') for i in (range(int(q.split('-')[0]), int(q.split('-')[-1]) + 1))]

if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument('cmd', choices=['say', 'breath', 'casting', 'design', 'pin']); ap.add_argument('what', nargs='*')
    ap.add_argument('--voice'); ap.add_argument('--emotion', default='calm'); ap.add_argument('--direct', default=''); ap.add_argument('--seeds'); ap.add_argument('-o', '--out'); ap.add_argument('--finish', action='store_true'); ap.add_argument('--take'); ap.add_argument('--text'); ap.add_argument('--only')
    for q in 'inhale', 'hold', 'exhale': ap.add_argument('--' + q, type=float)
    a = ap.parse_args()
    if a.cmd == 'say':
        text = ' '.join(a.what); x, w, s, text = perform(once(Actor), once(Ear), a.voice, a.emotion, text, a.seeds or '1-4', a.direct); y, w, ph = finish(x, w, a.voice, a.emotion, text); store(a.out, y, text, a.voice, a.emotion, w, ph, dict(seed=s))
    elif a.cmd == 'breath':
        y, w, ph, t = breath(a.voice, a.inhale, a.hold, a.exhale); store(a.out, y, '', a.voice, 'breath', w, ph, t)
    elif a.cmd == 'design':
        A = Actor()
        for s in seeds(a.seeds or '1-4'): x, c, ok = A.say(a.text or CFG['reference_text'], CFG['voices'][a.voice]['design'], s); p = f"{a.out or '.'}/{a.voice}-{s}"; sf.write(p + '.wav', x, 24000); np.save(p + '.npy', c); print(p, ok)
    elif a.cmd == 'pin':
        os.makedirs(HERE + '/refs', exist_ok=True); np.savez_compressed(f'{HERE}/refs/{a.voice}.npz', codes=np.load(a.take).astype(np.int16), text=a.text or CFG['reference_text'])
    else:
        L = json.load(open(HERE + '/casting.json'))['lines']; names = a.what or list(CFG['voices']); only = a.only.split(',') if a.only else None; jobs = [(n, l) for n in names for l in L if not only or l['id'] in only]
        if not a.finish:
            A, E = once(Actor), once(Ear)
            for n, l in jobs:
                if l['emotion'] == 'breath': continue
                o = l.get(n, {}); print(n, l['id'], flush=True); x, w, s, text = perform(A, E, n, l['emotion'], o.get('text', l['text']), a.seeds or o.get('seeds', l.get('seeds', '1-4')), o.get('direct', l.get('direct', '')))
                d = f'{HERE}/takes/{n}'; os.makedirs(d, exist_ok=True); sf.write(f"{d}/{l['id']}.flac", x, 24000); json.dump(dict(seed=s, text=text, words=w), open(f"{d}/{l['id']}.json", 'w'))
        for n, l in jobs:
            p = f"{HERE}/casting/{n}/{l['id']}.wav"
            if l['emotion'] == 'breath': y, w, ph, t = breath(n); store(p, y, '', n, 'breath', w, ph, t); continue
            m = json.load(open(f"{HERE}/takes/{n}/{l['id']}.json")); x, _ = sf.read(f"{HERE}/takes/{n}/{l['id']}.flac"); y, w, ph = finish(x, m['words'], n, l['emotion'], m['text']); store(p, y, m['text'], n, l['emotion'], w, ph, dict(seed=m['seed'])); print(p, round(len(y) / SR, 2), flush=True)
