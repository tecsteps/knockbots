#!/usr/bin/env python3
"""Cut, clean and measure the selected recordings and write v2/audio/library.

usage: build_library.py WORKDIR [LIBRARY_DIR]
Reads selection.txt beside this script, WORKDIR/survey.json and WORKDIR/dec/*.wav (from survey.py).

selection.txt, one line per recording:
  category/name | source id | mode | options
The source id may be ~REGEX: every GitHub sample whose path matches.
A name that ends in "/" is completed with the file name of the source.
modes
  hits  every separate event becomes its own file, cut at the onset
  hit   the main event alone: cut at its onset, everything after it is kept
  take  one excerpt with its silent ends trimmed
  bed   a steady stretch for loops and beds, no trimming, 30 ms fades
options
  a-b     use seconds a to b of the source        n=6     keep at most 6 events or takes
  hp=60   high-pass in Hz (default 18)            dn=8    spectral noise reduction, at most 8 dB
  max=2   longest file in seconds                 min=1   drop shorter events
  mono    fold to one channel
  tags:a,b   extra tags                           note:text to the end of the line
"""
import hashlib, json, math, os, re, shutil, subprocess, sys, time, zlib
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np, soundfile as sf
from scipy import signal
import measure as M

SR = 48000
CC0 = 'https://creativecommons.org/publicdomain/zero/1.0/'
PDM = 'https://creativecommons.org/publicdomain/mark/1.0/'
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()


def parse(path):
    for n, l in enumerate(open(path), 1):
        l = l.split('#')[0].strip()
        if not l:
            continue
        p = [x.strip() for x in re.split(r'\s+\|\s*', l)]
        o = dict(line=n, name=p[0], id=p[1], mode=p[2], a=0., b=None, n=99, hp=18., dn=0., min=.04, max=None, mono=False, tags=[], note='')
        rest = p[3] if len(p) > 3 else ''
        if 'note:' in rest:
            rest, o['note'] = [x.strip() for x in rest.split('note:', 1)]
        for t in rest.split():
            m = re.fullmatch(r'([\d.]+)-([\d.]+)', t)
            if m: o['a'], o['b'] = float(m[1]), float(m[2])
            elif t == 'mono': o['mono'] = True
            elif t.startswith('tags:'): o['tags'] = t[5:].split(',')
            else:
                k, v = t.split('='); o[k] = int(v) if k == 'n' else float(v)
        yield o


def expand(sel, S):
    for o in sel:
        if not o['id'].startswith('~'):
            yield o; continue
        hit = sorted((v['key'], k) for k, v in S.items() if k.startswith('gh') and re.search(o['id'][1:], v['key']))
        if not hit:
            yield o
        for key, k in hit:
            stem = re.sub(r'[^a-z0-9]+', '_', os.path.basename(key).rsplit('.', 1)[0].replace('#', 's').lower()).strip('_')
            yield dict(o, id=k, name=o['name'] + stem if o['name'].endswith('/') else o['name'])


def reduce_noise(x, depth):
    """Spectral gate; the profile is the quietest tenth of the source. Never lowers a bin by more than `depth` dB."""
    out = []
    for c in (x.T if x.ndim > 1 else [x]):
        f, t, Z = signal.stft(c, SR, nperseg=2048, noverlap=1536)
        p = np.abs(Z) ** 2
        q = np.argsort(p.sum(0))[:max(4, p.shape[1] // 10)]
        prof = p[:, q].mean(1, keepdims=True)
        g = np.clip(1 - 2.0 * prof / (p + 1e-20), 10 ** (-depth / 10), 1) ** .5
        g = signal.convolve2d(g, np.ones((5, 3)) / 15, mode='same', boundary='symm')
        _, y = signal.istft(Z * g, SR, nperseg=2048, noverlap=1536)
        out.append(y[:len(c)])
    return np.array(out).T if x.ndim > 1 else out[0]


def fade(x, a, b):
    x = x.copy()
    a, b = min(int(a * SR), len(x) // 2), min(int(b * SR), len(x) // 2)
    w = lambda n: .5 - .5 * np.cos(np.pi * np.arange(n) / max(1, n))
    s = (lambda v: v[:, None]) if x.ndim > 1 else (lambda v: v)
    if a: x[:a] *= s(w(a))
    if b: x[-b:] *= s(w(b)[::-1])
    return x


def events(m, floor):
    """[(start, end, cut)] in samples. A start is the first point 20 dB under the event's own peak."""
    e = 20 * np.log10(M.env(m, 240, 48) + 1e-7)                       # 5 ms window, 1 ms hop
    top = e.max()
    gate = max(floor + 10, top - 26)
    st, i = [], 0
    while i < len(e):
        prev = np.median(e[max(0, i - 60):i]) if i > 5 else floor
        if e[i] > gate and e[i] - prev > 10:
            j = i + int(e[i:i + 60].argmax())                          # the peak of this event
            back = np.where(e[max(0, j - 120):j] < e[j] - 20)[0]
            s = max(0, j - 120) + int(back[-1]) if len(back) else max(0, i - 4)
            if not st or s - st[-1][0] > 140:
                st.append((s, j)); i = j + 60; continue
        i += 1
    out = []
    for k, (s, j) in enumerate(st):
        lim = st[k + 1][0] if k + 1 < len(st) else len(e)
        q = np.where(np.convolve(e[j:lim], np.ones(40) / 40, 'valid') < max(floor + 2.5, e[j] - 66))[0] if lim - j > 40 else []
        end = j + int(q[0]) + 40 if len(q) else lim
        # an event that is cut before it fell by 24 dB is marked
        cut = bool(end == lim and k + 1 < len(st) and e[j] - np.median(e[max(j, lim - 25):lim] if lim > j else [e[j]]) < 24)
        out.append((max(0, s * 48 + 240 - 144), min(len(m), end * 48 + 240), cut))
    return out


def source_clips(path):
    """Seconds at which the source has flat tops (4 or more equal samples at its extreme), read at its own rate."""
    r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a:0', '-show_entries', 'stream=sample_rate,channels', '-of', 'csv=p=0', path],
                       capture_output=True, text=True).stdout.strip().split(',')
    sr, ch = int(r[0]), int(r[1])
    raw = subprocess.run(['ffmpeg', '-v', 'quiet', '-nostdin', '-i', path, '-map', '0:a:0', '-t', '420', '-f', 'f32le', '-'], capture_output=True).stdout
    x = np.frombuffer(raw[:len(raw) // (4 * ch) * 4 * ch], np.float32).reshape(-1, ch)
    out = []
    for c in x.T:
        p = np.abs(c).max()
        if p < .5: continue
        for sign in (1, -1):
            top = (c * sign).max()
            if top < .5: continue
            d = np.diff(np.concatenate([[0], (c * sign >= top - 2e-5).astype(np.int8), [0]]))
            a, b = np.where(d == 1)[0], np.where(d == -1)[0]
            out += list(a[b - a >= 4] / sr)
    return np.array(sorted(out))


def trim(m, floor):
    e = 20 * np.log10(M.env(m, 480, 240) + 1e-7)
    on = np.where(e > max(floor + 6, e.max() - 50))[0]
    if not len(on) or e.max() - floor < 22:                            # no silence to trim against
        return 0, len(m)
    return max(0, on[0] * 240 - 480), min(len(m), on[-1] * 240 + 4800)


def bits(src):
    return 24 if any(k in src.get('source_format', '') for k in ('24', 'FLOAT', '32')) else 16


def store(x, path, depth, seed):
    """16-bit output gets TPDF dither; FLAC."""
    if depth == 16:
        r = np.random.default_rng(seed)
        x = x + (r.random(x.shape) - r.random(x.shape)) / 32768
    sf.write(path, np.clip(x, -1, 1), SR, format='FLAC', subtype=f'PCM_{depth}', compression_level=1.0)


# ---- provenance -----------------------------------------------------------------------------

def provenance(w, lib, used, S):
    """Write the licence evidence of every used source into library/licences, return the source table."""
    d = lib + '/licences'; os.makedirs(d, exist_ok=True)
    fsd = {}
    for part in ('dev', 'eval'):
        for k, v in json.load(open(f'{w}/fsd/meta/FSD50K.metadata/{part}_clips_info_FSD50K.json')).items():
            fsd[k] = (part, v)
    man = {}
    for n in ('github', 'ia', 'commons'):
        for e in json.load(open(f'{w}/{n}/manifest.json')):
            f = e['file'] if os.path.isabs(e['file']) else (os.path.abspath(e['file']) if os.path.exists(e['file']) else f"{w}/{n}/{e['file']}")
            man[os.path.abspath(f)] = (n, e)
    ev = dict(fsd50k={}, archive={}, commons={})
    src = {}
    for i in sorted(used):
        s = S[i]; f = s['file']
        date = time.strftime('%Y-%m-%d', time.gmtime(os.path.getmtime(f)))
        r = dict(retrieved=date, sha256=sha(f), format=s['source_format'], seconds=s['seconds'])
        if i.startswith('fs'):
            k = i[2:]; part, v = fsd[k]
            ev['fsd50k'][k] = dict(v, set=part)
            r.update(title=v['title'], author=v['uploader'], url=f'https://freesound.org/s/{k}/',
                     download=f'https://huggingface.co/datasets/Fhrozen/FSD50k/resolve/main/clips/{part}/{k}.wav',
                     license='CC0-1.0', license_url=CC0,
                     evidence=dict(file='licences/fsd50k-clips.json', key=k, field='license', value=v['license']))
        else:
            n, e = man[os.path.abspath(f)]
            if n == 'github':
                slug = e['repo'].replace('/', '__')
                lf = f'{d}/{slug}-LICENSE.txt'
                if not os.path.exists(lf):
                    shutil.copyfile(f'{w}/github/{slug}/LICENSE.txt', lf)
                r.update(title=e['path'], author=e['repo'].split('/')[0], url=f"https://github.com/{e['repo']}/blob/{e['commit']}/" + e['url'].split(e['commit'] + '/')[1],
                         download=e['url'], license='CC0-1.0', license_url=CC0,
                         evidence=dict(file=f'licences/{slug}-LICENSE.txt', key='CC0 1.0 Universal', field='text', value=f"https://github.com/{e['repo']}/blob/{e['commit']}/{e['license_file']}"))
            elif n == 'ia':
                j = json.load(open(os.path.dirname(f) + '/metadata.json'))
                key = e['item'] + '/' + e['name']
                ev['archive'][key] = dict(metadata=j['metadata'], file=next(x for x in j['files'] if x['name'] == e['name']))
                zero = 'zero' in e['licenseurl']
                r.update(title=e['title'], author=str(e['author']), url=e['page'], download=e['url'], recorded=e.get('recorded'),
                         license='CC0-1.0' if zero else 'PDM-1.0', license_url=CC0 if zero else PDM,
                         evidence=dict(file='licences/archive-items.json', key=key, field='metadata.licenseurl', value=e['licenseurl']))
                if e.get('excerpt_bytes'):
                    r['excerpt_bytes'] = e['excerpt_bytes']
            else:
                j = json.load(open(os.path.dirname(f) + '/metadata.json'))
                ev['commons'][e['title']] = j
                zero = e['license'].upper().startswith('CC0')
                r.update(title=e['title'], author=e['author'], url=e['page'], download=e['url'], description=e['description'],
                         license='CC0-1.0' if zero else 'Public-Domain', license_url=CC0 if zero else e['page'],
                         evidence=dict(file='licences/commons-files.json', key=e['title'], field='imageinfo.0.extmetadata.LicenseShortName.value', value=e['license']))
        src[i] = r
    for n, f in (('fsd50k', 'fsd50k-clips'), ('archive', 'archive-items'), ('commons', 'commons-files')):
        json.dump(ev[n], open(f'{d}/{f}.json', 'w'), indent=1, ensure_ascii=False, sort_keys=True)
    return src


def main(w, lib=None):
    lib = lib or os.path.join(os.path.dirname(HERE), 'library')
    S = json.load(open(w + '/survey.json'))
    sel = list(parse(HERE + '/selection.txt'))
    tmp = lib + '.new'
    shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
    files, used, count, warn, clips = [], set(), {}, [], {}
    for o in expand(sel, S):
        s = S.get(o['id'])
        if not s or 'error' in s:
            warn.append(f"line {o['line']}: {o['id']} not in survey"); continue
        x, _ = sf.read(f"{w}/dec/{o['id']}.wav", dtype='float64')
        if o['mono'] and x.ndim > 1:
            x = x.mean(1)
        x = x[int(o['a'] * SR):int(o['b'] * SR) if o['b'] else None]
        x = x - x.mean(0)
        x = signal.sosfilt(signal.butter(2, o['hp'], 'high', fs=SR, output='sos'), x, axis=0)
        steps = [f"high-pass {o['hp']:g} Hz"]
        if o['dn']:
            x = reduce_noise(x, o['dn']); steps.append(f"spectral noise reduction up to {o['dn']:g} dB")
        m = x if x.ndim == 1 else x.mean(1)
        if o['id'] not in clips:
            clips[o['id']] = source_clips(s['file'])
        flat = lambda a, b: int(((clips[o['id']] >= o['a'] + a / SR) & (clips[o['id']] < o['a'] + b / SR)).sum())
        fl = M.frames_db(m); fl = fl[fl > -105]
        floor = float(np.percentile(fl, 5)) if len(fl) else -120.
        if o['mode'] == 'hits':
            seg = events(m, floor)
            good = []
            for a, b, cut in seg:
                b = min(b, a + int((o['max'] or 8) * SR))
                if (b - a) < o['min'] * SR:
                    continue
                good.append((a, b, cut, flat(a, b) >= 3, M.db(np.abs(m[a:b]).max())))
            keep = [g for g in good if not g[3]] or good
            if len(keep) > o['n']:                                    # prefer complete decays, then level
                keep = sorted(sorted(keep, key=lambda g: (g[2], -g[4]))[:o['n']])
            seg = [(a, b, cut) for a, b, cut, *_ in keep]
        elif o['mode'] == 'hit':
            ev = events(m, floor)
            a, b = trim(m, floor)
            if ev:
                pk = [np.abs(m[p:p + 9600]).max() for p, _, _ in ev]
                a = next(p for (p, _, _), v in zip(ev, pk) if v > .5 * max(pk))
            if o['max']: b = min(b, a + int(o['max'] * SR))
            seg = [(a, b, False)]
        elif o['mode'] == 'take':
            a, b = trim(m, floor)
            if o['max']: b = min(b, a + int(o['max'] * SR))
            seg = [(a, b, False)]
        else:
            n = int((o['max'] or 8) * SR)
            a = 0
            if len(m) > n and not o['b']:                              # the window with the least level change
                fr = M.frames_db(m, 4800); k = n // 4800
                a = min(range(0, len(fr) - k + 1, 5), key=lambda i: fr[i:i + k].std() + .02 * i / len(fr)) * 4800
            seg = [(a, min(len(m), a + n), False)]
        if not seg:
            warn.append(f"line {o['line']}: no events in {o['id']} {o['name']}")
        for a, b, cut in seg:
            y = x[a:b]
            y = fade(y, *{'hits': (.001, min(.06, (b - a) / SR / 5)), 'hit': (.001, .08), 'take': (.005, .08), 'bed': (.03, .03)}[o['mode']])
            pk = np.abs(y).max()
            if pk < 1e-5:
                warn.append(f"line {o['line']}: silent cut"); continue
            peak = dict(bed=-18, take=-6).get(o['mode'], -1.5)                # beds need no headroom; quieter packs smaller
            g = 10 ** (peak / 20) / pk
            tp = M.true_peak(y * g)
            if tp > -1.0: g *= 10 ** ((-1.0 - tp) / 20)
            y = y * g
            count[o['name']] = k = count.get(o['name'], 0) + 1
            rel = f"{o['name']}_{k:02d}.flac"
            while any(f['path'] == rel for f in files[-400:]):
                k += 1; count[o['name']] = k; rel = f"{o['name']}_{k:02d}.flac"
            os.makedirs(os.path.dirname(f'{tmp}/{rel}'), exist_ok=True)
            depth = 24 if bits(s) == 24 and o['name'].split('/')[0] in ('anvil', 'impact') and o['mode'] in ('hits', 'hit') and len(y) < 3 * SR else 16
            store(y, f'{tmp}/{rel}', depth, zlib.crc32(rel.encode()))
            z, _ = sf.read(f'{tmp}/{rel}')
            q = M.measure(z, floor + 20 * math.log10(g))
            if flat(a, b): q['source_flat_tops'] = flat(a, b)
            e = M.env(z if z.ndim == 1 else z.mean(1)); i = int(e.argmax()); lo = np.where(e[:i + 1] < .1 * e[i])[0]
            q['contact_s'] = round((int(lo[-1]) if len(lo) else 0) * 12 / SR, 4)
            fl_ = []
            if cut: fl_.append('decay-cut-by-next-event')
            if flat(a, b) >= 3: fl_.append('clipped-in-source')
            if q['codec_edge_hz'] and s['codec_edge_hz']: fl_.append('band-limited')
            if o['mode'] in ('hits', 'hit') and q['snr_db'] < 25: fl_.append('noisy')
            if q['crest_db'] < 9 and o['mode'] != 'bed': fl_.append('dense')
            used.add(o['id'])
            files.append(dict(id=rel[:-5].replace('/', '.'), path=rel, category=o['name'].split('/')[0], source=o['id'], mode=o['mode'],
                              source_range_s=[round(o['a'] + a / SR, 3), round(o['a'] + b / SR, 3)], tags=o['tags'], flags=fl_,
                              note=o['note'], gain_db=round(20 * math.log10(g), 2), processing=steps + ['fades', f'peak set to {peak:g} dBFS'],
                              bits=depth, bytes=os.path.getsize(f'{tmp}/{rel}'), sha256=sha(f'{tmp}/{rel}'), measured=q))
    src = provenance(w, tmp, used, S)
    for i in src:
        src[i]['source_measured'] = {k: S[i].get(k) for k in ('lufs', 'true_peak_db', 'noise_floor_db', 'snr_db', 'dc', 'codec_edge_hz')}
        src[i]['source_measured']['flat_tops'] = len(clips[i])
    json.dump(dict(format=1, sample_rate=SR, policy='Only CC0 1.0 or public domain, stated on the page or metadata of each file.',
                   credits=['FSD50K by E. Fonseca, X. Favory, J. Pons, F. Font, X. Serra (Zenodo, doi 10.5281/zenodo.4060432) collects and labels the Freesound clips used here. '
                            'The collection is CC BY 4.0; the clips taken from it are the ones whose own licence is CC0.',
                            'VSCO 2 Community Edition and VCSL by Versilian Studios; big-rusty-drums by Karoryfer; radio aporee recordists and NASA by way of archive.org.'],
                   measurements=dict(lufs='BS.1770 integrated; files under 0.4 s are padded with silence', contact_s='last moment 20 dB under the envelope peak: align this with the contact frame',
                                     attack_ms='10 to 90 percent of the 1 ms envelope', decay20_ms='from the peak to -20 dB, 10 ms envelope', snr_db='99th percentile frame against the quietest part of the source; says nothing for steady machines',
                                     codec_edge_hz='the spectrum ends in a cliff here (older low-rate file or lossy codec)', modes='partials that ring after 30 ms; t60 in seconds, null if not measurable',
                                     tones='steady lines 8 dB over their surroundings', onsets_s='clear level jumps', source_flat_tops='runs of 4 or more equal extreme samples in the source within this cut',
                                     gain_db='gain applied; subtract it to restore level relations between takes of one source'),
                   total_bytes=sum(f['bytes'] for f in files), sources=src, files=files),
              open(tmp + '/library.json', 'w'), indent=1, ensure_ascii=False, default=float)
    old = lib + '.old'
    shutil.rmtree(old, ignore_errors=True)
    if os.path.exists(lib): os.rename(lib, old)
    os.rename(tmp, lib); shutil.rmtree(old, ignore_errors=True)
    print(len(files), 'files', len(src), 'sources', round(sum(f['bytes'] for f in files) / 1e6, 1), 'MB')
    print('\n'.join(warn))


if __name__ == '__main__':
    main(*sys.argv[1:])
