#!/usr/bin/env -S uv run --script
# /// script
# requires-python = "==3.12.*"
# dependencies = ["mlx-audio==0.6.13", "mlx==0.33.0", "transformers==5.27.1", "numpy==2.5.5", "scipy==1.18.1", "soundfile==0.14.0", "praat-parselmouth==0.4.7"]
# ///
"""Records everything in lines.json with Volt's voice. Every step goes on where it stopped; ids after the command limit it to these lines.

  record.py act    [--seed 1] [id ...]   the actor's takes, four per part, from script.txt (speech model, slow) -> KB_VOICE_HOME/takes
  record.py hear   [id ...]              words and times of all takes (second model)
  record.py finish [--all] [id ...]      choose, cut to the script, give it his body -> KB_VOICE_HOME/final/<id>.<take>.wav
  record.py check  [id ...]              what is heard in the finished files, also through a phone speaker
  record.py ship   [id ...]              Opus in WebM and manifest.json -> clips/; with ids only these are made, all others stay as they are

Choices made by ear are in takes/volt/choice.json: for every part [seed, number] of its takes, best first. ship keeps the chosen takes in takes/volt/, so that finish and ship work without any speech model."""
import argparse, json, os, re, shutil, subprocess, sys
import numpy as np, soundfile as sf
import build as X, body as B, volt as V, sounds as SND
from body import SR, put
from scipy.signal import resample_poly
HERE = X.HERE; HOME = os.environ['HF_HOME']; C = json.load(open(HERE + '/volt.json')); DOC = json.load(open(HERE + '/lines.json')); LINES = {l['id']: l for l in DOC['lines']}; TK = f'{HOME}/takes/volt'; KEEP = f'{HERE}/takes/volt'
load = lambda p, d: json.load(open(p)) if os.path.exists(p) else d

def script():
    """id -> dict(emotion, parts). A part is acted in one go: words, pauses after a number of words, direction"""
    S = {}
    for r in open(HERE + '/script.txt'):
        if not r.strip() or r[0] == '#': continue
        q = [x.strip() for x in r.strip().split(' | ')]; id, emo, text = q[:3]; extra = q[3] if len(q) > 3 else None; bits = re.split(r'\s*//(?:([\d.]+)//)?\s*', text); parts = []; how = extra.split(' // ') if extra else [LINES[id]['delivery']]
        for k in range(0, len(bits), 2):
            seg = re.split(r'\s*\|([\d.]+~?)\|\s*', bits[k]); w = [s for s in seg[::2]]; pa = [(float(p.strip('~')), p[-1] == '~') for p in seg[1::2]]
            parts.append(dict(say=' '.join(w), n=[len(X.norm(s)) for s in w], pauses=pa, before=float(bits[k - 1] or .4) if k else 0, how=how[min(k // 2, len(how) - 1)]))
        S[id] = dict(emotion=emo, parts=parts)
    return S
def direction(s, p): return ' '.join([C['design'], C['emotions'][s['emotion']]['act'], p['how']])
def path(id, k, seed): return f'{TK}/{id}.{k}.{seed}.npz'
def takes(id, k): return sorted((int(f.split('.')[2]) for f in os.listdir(TK) if f.startswith(f'{id}.{k}.')), key=int) if os.path.isdir(TK) else []

def act(ids, seed, n):
    os.makedirs(TK, exist_ok=True); S = script(); A = None; ref = X.reference('valves')
    for id in ids or S:
        for k, p in enumerate(S[id]['parts']):
            if os.path.exists(path(id, k, seed)): continue
            A = A or X.Actor(); r = A.many(p['say'], direction(S[id], p), seed, n, ref); np.savez_compressed(path(id, k, seed), say=p['say'], ok=[q[2] for q in r], **{f'a{i}': (np.clip(q[0], -1, 1) * 32000).astype(np.int16) for i, q in enumerate(r)}, **{f'c{i}': q[1] for i, q in enumerate(r)}); print(id, k, p['say'], [round(len(q[0]) / 24000, 1) for q in r], flush=True)
def kept(id, k, seed, i): return f'{KEEP}/{id}.{k}.{seed}.{i}.flac'
def audio(id, k, seed, i): return np.load(path(id, k, seed))[f'a{i}'].astype(float) / 32000 if os.path.exists(path(id, k, seed)) else sf.read(kept(id, k, seed, i), dtype='int16')[0] / 32000.
def hear(ids):
    S = script(); W = load(TK + '/words.json', {}); E = None
    for id in ids or S:
        for k, p in enumerate(S[id]['parts']):
            for seed in takes(id, k):
                q = np.load(path(id, k, seed))
                for i in range(len(q['ok'])):
                    key = f'{id}.{k}.{seed}.{i}'
                    if key in W and W[key]['say'] == p['say']: continue
                    E = E or X.Ear(); w = E.hear(q[f'a{i}'].astype(np.float32) / 32000); W[key] = dict(say=p['say'], words=w, wrong=X.errors(p['say'], [a[0] for a in w]) + (0 if q['ok'][i] else 3)); print(key, W[key]['wrong'], ' '.join(a[0] for a in w), flush=True)
        json.dump(W, open(TK + '/words.json', 'w'))
# ==================== choosing and finishing
def candidates(id, k): return [(sd, i) for sd in takes(id, k) for i in range(len(np.load(path(id, k, sd))['ok']))]
def lay(id, k, take, S, W, most=None):
    s = S[id]; p = s['parts'][k]; l = LINES[id]; w = W['.'.join(map(str, (id, k, *take)))]['words']; x = resample_poly(audio(id, k, *take), 2, 1); beats = l.get('beats') if len(s['parts']) == 1 else None
    if C['lines'].get(id, {}).get('dry') and w:               # the actor drew breath loudly before he began: only his first consonant stays
        t, f = V.pitch(x); on = np.convolve(f > 0, np.ones(5), 'valid') == 5; x = x.copy(); c = t[np.argmax(on)] - (.05 if re.match('[^a-z]*[aeioulmnrwydgbj]', p['say'].lower()) else .24); x[:max(0, int(c * SR))] = 0; w = [[w[0][0], max(w[0][1], min(c, w[0][2] - .05)), w[0][2]]] + w[1:]
    beats = beats if beats and len(beats) == len(p['n']) else None; said = len(X.norm(p['say'])); nw = len(w)
    n = p['n'] if len(p['n']) < 2 or nw == said else [max(1, round(q * nw / said)) for q in p['n']]; most = most or l['max'] - .02; best = None
    for soft in (1., .7, .45, .2):                          # soft pauses give way first, his words last
        y, ph, wo, sp, ok = V.lay_out(x, w, [(c, beats[j] if beats else None, 0 if not j else p['pauses'][j - 1][0] * (soft if p['pauses'][j - 1][1] else 1)) for j, c in enumerate(n)], most, C['lines'].get(id, {}).get('inner', C.get('inner', .24))); best = (y, ph, wo, sp, ok)
        if sp < 1.06: break
    y, ph, wo, sp, ok = best
    if beats and not ok and len(n) == max(said, len(beats)):                 # one word per stomp: every word has to be over before the next foot comes down
        import parselmouth as pm; from parselmouth.praat import call
        z = np.zeros(int((most + .05) * SR)); q = []
        for j, (a, b) in enumerate(ph):
            room = (beats[j + 1] if j + 1 < len(beats) else most) - beats[j] - .03; s = np.pad(y[int(a * SR):int(b * SR)], 480); d = len(s) / SR; f = max(.55, min(1, room / d)); s = call(pm.Sound(s, SR), 'Lengthen (overlap-add)', 60, 400, f).values[0] if abs(f - 1) > .01 else s; s = B.fade(s[:int(room * SR)], .002, .03); put(z, s, beats[j]); q.append([beats[j], round(beats[j] + len(s) / SR, 3)])
        return z, q, [[w[0], *p] for w, p in zip(wo, q)], sp, True
    if l['kind'] == 'sound' and ph[-1][1] > l['max'] and len(s['parts']) == 1: e = l['max'] - .01; y = B.fade(y[:int(e * SR)], .001, .06); ph = [[a, min(b, e)] for a, b in ph if a < e - .05]      # a noise has no last word, it may simply stop
    return y, ph, wo, sp, ok
def hit(q, room):
    """one syllable on one stomp: over before the next foot comes down, its vowel untouched, only shorter"""
    import parselmouth as pm; from parselmouth.praat import call
    y, ph, wo, sp, ok = q; y = y[int(ph[0][0] * SR):int(ph[-1][1] * SR)]; d = len(y) / SR; f = max(.6, min(1., room / d))
    if f < .98: y = call(pm.Sound(y, SR), 'Lengthen (overlap-add)', 60, 400, f).values[0]
    y = B.fade(y[:int(room * SR)], .002, .10); d = round(len(y) / SR, 3); return y, [[0., d]], [[wo[0][0] if wo else '', 0., d]], sp, ok
def cost(id, k, take, S, W):
    """what a machine can judge: the words, the time they need, a voice that moves"""
    q = W['.'.join(map(str, (id, k, *take)))]; y, ph, wo, sp, ok = lay(id, k, take, S, W); t, f = V.pitch(y); v = f > 0; mv = np.std(12 * np.log2(f[v] / np.median(f[v]))) if v.sum() > 10 else 0; sound = LINES[id]['kind'] == 'sound'; return round((0 if sound else 2 * q['wrong']) + 6 * max(0, sp - 1.12) + (0 if ok else 2) - .12 * min(mv, 4), 3)
def ranking(id, k, S, W): return [t for _, t in sorted((cost(id, k, t, S, W), t) for t in candidates(id, k))]
def finish(ids, n_all=False):
    """n_all: every take that is worth hearing, as <id>.<n>.wav in KB_VOICE_HOME/audition, best guess first"""
    S = script(); W = {**load(KEEP + '/words.json', {}), **load(TK + '/words.json', {})}; pick = load(KEEP + '/choice.json', {}); O = f'{HOME}/{"audition" if n_all else "final"}'; os.makedirs(O, exist_ok=True); os.makedirs(KEEP, exist_ok=True)
    for id in ids or LINES:
        l = LINES[id]; many = l.get('takes', 1)
        if id not in S:
            for t in range(1, many + 1): y, z, e = SND.make(id, t, DOC, C); write(f'{O}/{id}.{t}', *sound(y, z, e, l), id, None, l)
            continue
        if id not in pick and any(not takes(id, k) for k in range(len(S[id]['parts']))): print('no takes yet:', id); continue
        R = [[tuple(q) for q in pick[id][k]] if id in pick and not n_all else ranking(id, k, S, W) for k in range(len(S[id]['parts']))]
        for t in range(4 if n_all else many): write(f'{O}/{id}.{t + 1}', *line(id, [r[min(t, len(r) - 1)] for r in R], S, W), id, [r[min(t, len(r) - 1)] for r in R], l)
def sound(y, z, e, l):
    v = max(len(y), len(z)); pad = lambda q: np.pad(q, (0, v + int(e.get('ring', .1) * SR) - len(q)))
    if e.get('loop'): return V.house(np.tile(y, 3), np.tile(z, 3), C, e)[len(z):2 * len(z)], [[0, round(v / SR, 3)]], [], 0.
    y, z = pad(y), pad(z); big = V.plant(len(y), [[0., v / SR]], y + z, {**C['plant'], **e.get('motors', {})}, l['takes'] if 'takes' in l else 1, e.get('ring', .1)) if e.get('plant') is not None else None
    return V.house(y, z, C, {**dict(chest=1.), **e}, big), [[0, round(v / SR, 3)]], [], 0.
def line(id, tk, S, W):
    s = S[id]; l = LINES[id]; e = {**C['emotions'][s['emotion']], **C['lines'].get(id, {})}; pre = None; room = l['max'] - .02; room = room / 1.42 if e.get('rundown') else room
    if id == 'wait_2': pre = SND.hum(SND.tune(DOC, [0], 132, -36), 1.9, C, 5); room -= 2.45; gap = .55
    if id == 'tap_1': z = SND.throat(SND.air('pneumatic/air_brake_02', 1.1, .62), [(0, SND.AH), (.6, SND.OO)], .3, .4); u = np.arange(len(z)) / SR; pre = (np.zeros(len(z)), z * .06 * np.clip(u / .05, 0, 1) * np.exp(-3.2 * u) * np.clip((.6 - u) / .1, 0, 1)); room -= .9; gap = .3
    Y, P, Wd, t, R = [], [], [], 0., [lay(id, k, tk[k], S, W, room if len(tk) == 1 else None) for k in range(len(tk))]; B_ = l.get('beats', [])
    if len(B_) == len(R) > 1: R = [hit(q, (B_[k + 1] if k + 1 < len(B_) else room) - B_[k] - .02) for k, q in enumerate(R)]
    if len(R) > 1:                                          # parts acted on their own share the time
        used = sum(r[1][-1][1] + s['parts'][k]['before'] for k, r in enumerate(R)); R = R if used <= room else [lay(id, k, tk[k], S, W, r[1][-1][1] * (room - sum(p['before'] for p in s['parts'])) / sum(q[1][-1][1] for q in R)) for k, r in enumerate(R)]
    for k, (y, ph, wo, sp, ok) in enumerate(R):
        t = l['beats'][k] if len(l.get('beats', [])) == len(R) > 1 else t + s['parts'][k]['before']; m = np.percentile(np.abs(y[np.abs(y) > 1e-4]), 99); Y.append((t, y / m * .4 * B.db((e.get('parts') or [0] * 9)[k]))); P += [[a + t, b + t] for a, b in ph]; Wd += [[w, a + t, b + t] for w, a, b in wo]; t += ph[-1][1]
    x = np.zeros(int((t + .02) * SR))
    for a, y in Y: put(x, y, a)
    if id == 'fin_6':                                       # "new gla-- old glass": the word breaks off in its vowel, and the correction is there at once
        a, b = next(w for w in Wd if w[0].lower().startswith('gla'))[1:]; c = a + .86 * (b - a); q = P[1][0] if len(P) == 2 else next(p[0] for p in P if p[0] > b); d = q - c - .07; x = np.concatenate([B.fade(x[:int(c * SR)], .001, .012), np.zeros(int(.07 * SR)), x[int(q * SR):]]); P = [[s, c if e > c and s < q else e] if s < q else [s - d, e - d] for s, e in P]; Wd = [[w, s, min(e, c)] if s < q else [w, s - d, e - d] for w, s, e in Wd]
    if id == 'spin_1':                                      # "a less--": the letter hits him in the middle of the word
        a, b = Wd[-1][1:]; c = a + .80 * (b - a); from scipy.signal import resample; sp = c / 1.5; import parselmouth as pm; from parselmouth.praat import call; x = call(pm.Sound(x[:int(c * SR)], SR), 'Lengthen (overlap-add)', 60, 400, 1 / sp).values[0][:int(1.5 * SR)]; P = [[a / sp, min(b / sp, 1.5)] for a, b in P if a / sp < 1.45]; Wd = [[w, a / sp, min(b / sp, 1.5)] for w, a, b in Wd]; e = {**e, 'tail': .02}
    if l['cue'].get('offset', 1) < .06 and 'lead' not in e: e = {**e, 'lead': .004, 'relay': 0}      # answers a blow: nothing may come before the voice
    sigh = None
    if e.get('sigh') and len(P) > 1:                         # held air leaves him before he goes on
        g0, g1 = P[0][1] + .10, P[1][0]; n = int((g1 - g0 + .06) * SR); u = np.arange(n) / SR; sigh = (g0, SND.throat(SND.air('pneumatic/air_brake_02', 1., n / SR), [(0, SND.AH), (.5, SND.AH), (1., SND.OO)], .3, .3) * np.clip(u / .09, 0, 1) ** 1.3 * np.exp(-2.6 * u) * np.clip((n / SR - u) / .15, 0, 1) * B.db(e.get('sigh_db', 0)))
    if e.get('gasp'):                                        # a blow: the pressure that was in the pipe leaves through the big vent, under the syllable
        nm = f'pneumatic/exhaust_vent_0{[2, 3, 4, 6, 7, 9][(tk[0][1] + sum(map(ord, id))) % 6]}'; z = B.band(SND.air(nm, 0., .34), 60, 2600, 1); u = np.arange(len(z)) / SR; sigh = (0., z / (np.sqrt(np.mean(z[:4800] ** 2)) + 1e-9) * e['gasp'] * np.clip(u / .012, 0, 1) * np.exp(-u / .09) * np.clip((.33 - u) / .06, 0, 1))
    y, ph, wo, lead = V.speak(x, P, Wd, C, e, int(sum(map(ord, id))) + tk[0][1], sigh)
    if e.get('rundown'): y, ph, wo = rundown(y, ph, wo, *e['rundown'])
    if pre is not None: q = V.house(np.pad(pre[0], (0, 9600)), np.pad(pre[1], (0, 9600)), C, dict(lufs=-22.5 if id == 'wait_2' else -24)); d = len(pre[0]) / SR + gap - lead; z = np.zeros(int(d * SR) + len(y)); put(z, q, 0); put(z, y, d); y = z; ph = [[0, len(pre[0]) / SR]] + [[a + d, b + d] for a, b in ph]; wo = [[w, a + d, b + d] for w, a, b in wo]; lead = 0
    return y, ph, wo, lead
def rundown(y, ph, wo, start, slow):
    """somebody has switched him off: from `start` (share of the voice) on everything turns slower, down to `slow`, like a record without a motor. Pitch, words and noises fall together"""
    a, b = ph[0][0], ph[-1][1]; s = a + start * (b - a); u = np.arange(len(y)) / SR; sp = np.interp(u, [s, b], [1., slow]); t = np.cumsum(1 / sp) / SR; at = lambda q: float(np.interp(q, u, t)); n = int(t[-1] * SR); pos = np.interp(np.arange(n) / SR, t, np.arange(len(y)))
    z = np.interp(pos, np.arange(len(y)), y); T = np.arange(n) / SR; e = at(b); z = z * np.interp(T, [at(s), e, e + .25], [1., .5, 0.]); return z[:int((e + .3) * SR)], [[at(p), at(q)] for p, q in ph], [[w, at(p), at(q)] for w, p, q in wo]
def write(p, y, ph, wo, lead, id, take, l):
    r = lambda q: round(float(q), 3); voice = ph[-1][1] - lead; h = SR // 50; e = np.array([B.rms(y[i:i + h]) for i in range(0, len(y), h)]); lv = np.clip((20 * np.log10(e + 1e-9) + 46) / 34, 0, 1); beats = [r(a - lead) for a, b in ph] if take else l.get('beats', [0.])
    sf.write(p + '.wav', y.astype('f4'), SR, subtype='PCM_16'); json.dump(dict(id=id, take=take, lead=r(lead), voice=r(voice), seconds=r(len(y) / SR), beats=beats, phrases=[[r(a), r(b)] for a, b in ph], words=[[w, r(a), r(b)] for w, a, b in wo], lufs=round(V.loud(y), 1), tp=round(V.tp(y), 1), level=''.join(str(int(round(9 * a))) for a in lv)), open(p + '.json', 'w'))
    note = '' if voice <= l['max'] + .02 else '  TOO LONG'; print(f"{os.path.basename(p):18s} {take} voice {voice:.2f}/{l['max']} beats {beats} {round(V.loud(y), 1)} LUFS{note}", flush=True)
def check(ids):
    """second listening test: the finished files, full and as from a phone (350 Hz to 5 kHz)"""
    E = X.Ear(); O = HOME + '/final'; K = load(O + '/heard.json', {}); S = script()
    for id in ids or S:
        if LINES[id]['kind'] != 'line' or not os.path.exists(f'{O}/{id}.1.wav'): continue
        stamp = round(os.path.getmtime(f'{O}/{id}.1.wav'))
        if id in K and K[id][4] == stamp: continue
        x, _ = sf.read(f'{O}/{id}.1.wav'); say = ' '.join(p['say'] for p in S[id]['parts']); a, b = (' '.join(w[0] for w in E.hear(resample_poly(q, 1, 2))) for q in (np.pad(x, 9600), np.pad(B.band(x, 350, 5000, 4), 9600))); K[id] = [X.errors(say, a.split()), X.errors(say, b.split()), a, b, stamp]; json.dump(K, open(O + '/heard.json', 'w'), indent=0)
        if K[id][0] + K[id][1]: print(id, K[id][:2], '|', say, '|', a, '|', b, flush=True)
    print(len(K), 'lines heard,', sum(1 for k in K.values() if k[0] == 0), 'right in full,', sum(1 for k in K.values() if k[1] == 0), 'right through a phone')
FIRST = ['grunt_:3', 'fin_punch.1', 'hello_', 'count_3', 'who_1', 'insp_1', 'head_2', 'chest_1', 'belly_1', 'shoulder_1', 'arm_1', 'leg_1', 'fing_2', 'dust_1', 'circ_1', 'circ_2', 'combo_1', 'knock_1', 'dbrk_fx', 'dbrk_1', 'dance_hum', 'flex_1', 'miss_fx', 'miss_2', 'wait_2', 'wait_5', 'wait_6', 'wait_8', 'round_1', 'fist_1', 'adm_2', 'polish_3', 'shad_2', 'count_4', 'count_5', 'hop_fx', 'wary_1', 'menu_moves', 'wait_4', 'owl_2', 'menu_online', 'wary_3', 'tri_1', 'tap_1', 'knuck_1', 'inhale_fx.1', 'exhale_fx.1', 'flee_1', 'menu_settings', 'menu_solo_2']
def keep():
    """the takes that were chosen go into the repository, so that everything after the actor can be done again anywhere"""
    S = script(); pick = load(KEEP + '/choice.json', {}); W = {**load(KEEP + '/words.json', {}), **load(TK + '/words.json', {})}; N = {}; P = {}
    for id in S:
        if id not in pick: print('not recorded yet:', id); continue
        P[id] = [q[:LINES[id].get('takes', 1)] for q in pick[id]]
        for k, q in enumerate(P[id]):
            for t in q: N['.'.join(map(str, (id, k, *t)))] = W['.'.join(map(str, (id, k, *t)))]; os.path.exists(kept(id, k, *t)) or sf.write(kept(id, k, *t), np.load(path(id, k, t[0]))[f'a{t[1]}'], 24000, subtype='PCM_16')
    for f in os.listdir(KEEP):
        if f.endswith('.flac') and f[:-5] not in N: os.remove(f'{KEEP}/{f}')
    J = lambda f, d: open(f'{KEEP}/{f}', 'w').write('{\n' + ',\n'.join(f' {json.dumps(k)}: {json.dumps(v)}' for k, v in d.items()) + '\n}\n'); J('choice.json', P); J('words.json', N); print(len(N), 'takes kept')
def ship(ids=(), limit=510_000):
    """clips/<id>.<take>.webm and clips/manifest.json. What can happen in the first half minute is marked load: first, together below 600 KB"""
    O = HOME + '/final'; D = HERE + '/clips'; os.makedirs(D, exist_ok=True); M, bad = [], []; old = {(m['id'], m['take']): m for m in load(D + '/manifest.json', dict(clips=[]))['clips']} if ids else {}
    for id, l in LINES.items():
        for t in range(1, l.get('takes', 1) + 1):
            if ids and id not in ids and (id, t) not in old: continue
            if (id, t) in old and id not in ids: M.append({**old[id, t], 'load': old[id, t]['load'].replace('first', 'later')}); continue
            m = json.load(open(f'{O}/{id}.{t}.json')); f = f'{O}/ship.webm'; g = 0.
            for _ in range(5):                              # Opus moves the peaks a little: measured after decoding
                subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{O}/{id}.{t}.wav', '-af', f'volume={g}dB', '-map_metadata', '-1', '-fflags', '+bitexact', '-ac', '1', '-c:a', 'libopus', '-b:a', '48k', '-vbr', 'on', '-application', 'audio', f], check=True); x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-f', 'f32le', '-ar', '48000', '-'], capture_output=True, check=True).stdout, np.float32).astype(float); tp = V.tp(x)
                if tp <= -1.55: break
                g -= tp + 1.7
            f = shutil.copy(f, f'{D}/.new'); os.replace(f, f := f'{D}/{id}.{t}.webm')       # in one step: the game may be running from this folder
            sub = re.sub(r'\s+', ' ', l['sub'] if 'sub' in l else re.sub(r'\[[^]]*\]', '', l['text'])).strip()
            M.append(dict(id=id, take=t, file=f'{id}.{t}.webm', bytes=os.path.getsize(f), load=l['group'] if l['group'] in ('fight', 'practice', 'keys', 'pick') else 'later', kind=l['kind'], lead=m['lead'], length=m['voice'], seconds=round(len(x) / SR, 3), beats=m['beats'], lufs=round(V.loud(x), 1), peak=round(tp, 1), sub=sub, words=m['words'], level=m['level'], **(dict(loop=True) if id == 'strain_fx' else {})))
            if m['voice'] > l['max'] + .025: bad.append((id, t, m['voice'], l['max']))
    used = 0
    for w in FIRST:
        for m in M:
            if f"{m['id']}.{m['take']}".startswith(w.split(':')[0]) and m['take'] <= int((w + ':99').split(':')[1]) and m['load'] == 'later' and used + m['bytes'] <= limit: m['load'] = 'first'; used += m['bytes']
    keep = {m['file'] for m in M} | {'manifest.json', 'script.json', 'credits.json'}
    if os.path.exists(D + '/crew.json'): keep |= {'crew.json'} | {c['file'] for c in json.load(open(D + '/crew.json'))['clips']}      # the other robots: crew/ship.py
    for f in os.listdir(D):
        if f not in keep: os.remove(f'{D}/{f}')
    head = dict(format=1, speaker='volt', codec='opus in webm, mono, 48 kHz', note='lead = seconds before the first sound of the voice; start the file at event + offset - lead. length = voice without lead and tail. beats = start of every part, counted from the first sound of the voice. level = one digit (0 to 9) per 20 ms of the file, for lens and chest light. words = [word, start, end] in the file.', level_hz=50, first_bytes=used, bytes=sum(m['bytes'] for m in M))
    open(D + '/manifest.json', 'w').write(json.dumps(head, ensure_ascii=False)[:-1] + ', "clips": [\n' + ',\n'.join(json.dumps(m, ensure_ascii=False, separators=(',', ':')) for m in M) + '\n]}\n'); print(len(M), 'files', head['bytes'], 'bytes, first', used, 'peak', max(m['peak'] for m in M), 'too long:', bad)

if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument('cmd', choices=['act', 'hear', 'finish', 'check', 'ship']); ap.add_argument('ids', nargs='*'); ap.add_argument('--seed', type=int, default=1); ap.add_argument('-n', type=int, default=4); ap.add_argument('--all', action='store_true'); a = ap.parse_intermixed_args()
    if a.cmd == 'act': act(a.ids, a.seed, a.n)
    elif a.cmd == 'hear': hear(a.ids)
    elif a.cmd == 'finish': finish(a.ids, a.all)
    elif a.cmd == 'check': check(a.ids)
    elif a.cmd == 'ship': keep(); ship(a.ids)
