#!/usr/bin/env python3
"""Decode every downloaded source to 48 kHz float, measure it, and note which AudioSet
classes the YAMNet model hears in it. The model output is a hint for finding mislabelled
files (speech, music); it is never used as evidence of quality.

usage: survey.py WORKDIR [only-prefix]      (WORKDIR holds fsd/ github/ ia/ commons/ yamnet/)
writes WORKDIR/dec/<id>.wav, WORKDIR/survey.json

Whole pipeline, from an empty WORKDIR (Python 3.12 with numpy scipy soundfile matplotlib pyloudnorm ai-edge-litert; ffmpeg):
  unpack FSD50K.metadata.zip of zenodo.org/records/4060432 into WORKDIR/fsd/meta/FSD50K.metadata
  fetch the YAMNet model (mediapipe-models/audio_classifier/yamnet/float32/1) and its class map into WORKDIR/yamnet
  fsd50k_fetch.py WORKDIR/fsd index, then ... mirror fsd50k_picks.txt
  github_fetch.py WORKDIR/github github_picks.txt
  archive_fetch.py WORKDIR/ia archive_picks.txt
  commons_fetch.py WORKDIR/commons commons_picks.txt
  survey.py WORKDIR
  build_library.py WORKDIR
  check_library.py
"""
import csv, hashlib, json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, soundfile as sf
from scipy import signal
import measure as M


def sources(w):
    p = os.path.join(w, 'fsd')
    picks = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fsd50k_picks.txt')
    meta = {}
    for part in ('dev', 'eval'):
        for k, v in json.load(open(f'{p}/meta/FSD50K.metadata/{part}_clips_info_FSD50K.json')).items():
            meta[k] = dict(v, part=part)
    for l in open(picks):
        if l[0] == '#' or ':' not in l:
            continue
        cat, ids = l.split(':', 1)
        for i in ids.split():
            f = f'{p}/wav/{i}.wav'
            if os.path.exists(f) and i in meta:
                yield dict(id='fs' + i, file=f, category=cat.strip(), title=meta[i]['title'], author=meta[i]['uploader'],
                           license=meta[i]['license'], text=' '.join(meta[i]['tags']) + ' | ' + meta[i]['description'][:400])
    for name, pre in (('github', 'gh'), ('ia', 'ia'), ('commons', 'wc')):
        mf = f'{w}/{name}/manifest.json'
        if not os.path.exists(mf):
            continue
        for e in json.load(open(mf)):
            f = e['file'] if os.path.isabs(e['file']) else (e['file'] if os.path.exists(e['file']) else os.path.join(w, name, e['file']))
            key = e.get('item', '') + '/' + e.get('name', '') if pre == 'ia' else e.get('path') or e.get('title')
            i = pre + hashlib.sha1((e.get('repo', '') + key).encode()).hexdigest()[:10]
            yield dict(id=i, file=os.path.abspath(f), category=e['category'], title=str(e.get('title') or e.get('path')),
                       author=str(e.get('author') or e.get('repo')), license=e.get('licenseurl') or e.get('license') or 'CC0-1.0',
                       text=str(e.get('description', ''))[:400], key=key)


class Yam:
    def __init__(self, d):
        from ai_edge_litert.interpreter import Interpreter
        self.i = Interpreter(d + '/yamnet.tflite', num_threads=2); self.i.allocate_tensors()
        self.names = [r[2] for r in list(csv.reader(open(d + '/classes.csv')))[1:]]
        self.a, self.b = self.i.get_input_details()[0]['index'], self.i.get_output_details()[0]['index']

    def __call__(self, m):
        y = signal.resample_poly(m, 1, 3).astype(np.float32)
        y /= max(1e-6, np.abs(y).max()) * 1.5
        n = 15600
        if len(y) < n:
            y = np.pad(y, (0, n - len(y)))
        step = max(n, (len(y) - n) // 24 + 1)
        out = []
        for s in range(0, len(y) - n + 1, step):
            self.i.set_tensor(self.a, y[s:s + n].reshape(self.i.get_input_details()[0]['shape']))
            self.i.invoke(); out.append(self.i.get_tensor(self.b).reshape(-1))
        o = np.array(out)
        q = o.dtype == np.uint8
        o = o / 255. if q else o
        top = o.mean(0).argsort()[::-1][:5]
        r = {self.names[k]: round(float(o[:, k].mean()), 2) for k in top if o[:, k].mean() > .05}
        r['_speech_max'] = round(float(o[:, 0].max()), 2)
        r['_music_max'] = round(float(o[:, self.names.index('Music')].max()), 2)
        return r


def floor(fr):
    """Level of the quietest real signal; digital silence does not count as a noise floor."""
    fr = fr[fr > -105]
    return float(np.percentile(fr, 5)) if len(fr) else -120.


def decode(src, dst):
    subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', '-y', '-i', src, '-vn', '-ac', '2', '-t', '420', '-af',
                    'aresample=48000:filter_size=128:phase_shift=10:cutoff=0.97', '-c:a', 'pcm_f32le', dst], check=True)


def main(w, only=''):
    os.makedirs(w + '/dec', exist_ok=True)
    sv = f'{w}/survey.json'
    S = json.load(open(sv)) if os.path.exists(sv) else {}
    y = Yam(w + '/yamnet')
    k = 0
    for e in sources(w):
        if e['id'] in S and 'lufs' in S[e['id']] or not e['id'].startswith(only):
            continue
        d = f"{w}/dec/{e['id']}.wav"
        try:
            if not os.path.exists(d):
                decode(e['file'], d)
            x, _ = sf.read(d, dtype='float32', always_2d=True)
            info = sf.info(e['file']) if e['file'].endswith(('.wav', '.flac', '.aif', '.aiff')) else None
            if x.shape[1] == 1:
                x = x[:, 0]
            elif np.abs(x[:, 0] - x[:, 1]).max() < 2e-5:
                x = x[:, 0]
                sf.write(d, x, 48000, subtype='FLOAT')
            m = x if x.ndim == 1 else x.mean(1)
            fr = M.frames_db(m)
            r = M.measure(x, floor(fr))
            r['dc'] = round(float(m.mean()), 5)
            r['clip_runs'], r['clip_longest'] = M.clip_runs(x[:, 0] if x.ndim > 1 else x)
            r['yamnet'] = y(m)
            r['source_format'] = f'{info.samplerate} Hz {info.subtype}' if info else os.path.splitext(e['file'])[1]
            S[e['id']] = dict(e, **r)
        except Exception as ex:
            S[e['id']] = dict(e, error=str(ex)[:200])
            print('error', e['id'], ex, flush=True)
        k += 1
        if k % 25 == 0:
            json.dump(S, open(sv, 'w'), ensure_ascii=False, default=float); print(k, flush=True)
    json.dump(S, open(sv, 'w'), ensure_ascii=False, default=float)
    print('done', len(S))


if __name__ == '__main__':
    main(*sys.argv[1:])
