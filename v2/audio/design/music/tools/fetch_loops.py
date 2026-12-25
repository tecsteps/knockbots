#!/usr/bin/env python3
"""Fetch the takes named in loops.txt: single members of FSL10K.zip on zenodo.org by HTTP range, checked against size and CRC32 of the
archive. The licence of every take is read from metadata.json inside the same archive; anything but CC0 is refused. Writes the takes to
WORKDIR/loops, the evidence to ../licences/fsl10k-clips.json and url, author, licence, date and sha256 to sources.json.
usage: python3 -I fetch_loops.py WORKDIR"""
import datetime, hashlib, io, json, os, sys, time, urllib.request, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); UA = {'User-Agent': 'Mozilla/5.0 (compatible; sample-fetch/1.0)'}; REC = 'https://zenodo.org/records/3967852'; URL = 'https://zenodo.org/api/records/3967852/files/FSL10K.zip/content'
class Remote(io.RawIOBase):
    def __init__(s): r = urllib.request.urlopen(urllib.request.Request(URL, headers={**UA, 'Range': 'bytes=0-0'}), timeout=60); s.n = int(r.headers['Content-Range'].split('/')[1]); s.p = 0
    def seekable(s): return True
    def readable(s): return True
    def tell(s): return s.p
    def seek(s, o, w=0): s.p = (0, s.p, s.n)[w] + o; return s.p
    def readinto(s, b):
        a, z = s.p, min(s.n, s.p + len(b))
        if a >= z: return 0
        for k in range(6):
            try: d = urllib.request.urlopen(urllib.request.Request(URL, headers={**UA, 'Range': f'bytes={a}-{z - 1}'}), timeout=120).read(); break
            except Exception as e: print('retry', e, flush=True); time.sleep(10 * (k + 1))
        else: raise SystemExit('failed')
        b[:len(d)] = d; s.p += len(d); return len(d)
out = os.path.join(sys.argv[1], 'loops'); os.makedirs(out, exist_ok=True); sj = os.path.join(HERE, '..', 'sources.json'); J = json.load(open(sj)); known = {f['id']: f for f in J.get('loops', {}).get('files', [])}
rows = [[q.strip() for q in l.split('|')] for l in open(os.path.join(HERE, 'loops.txt')) if l[0] != '#' and l.strip()]; z = zipfile.ZipFile(io.BufferedReader(Remote(), 1 << 20)); zi = {i.filename.split('/')[-1].split('_')[0]: i for i in z.infolist() if i.filename.startswith('audio/wav/') and i.filename.endswith('.wav')}
meta = json.loads(z.read(next(i for i in z.infolist() if i.filename.endswith('metadata.json')))); files, ev = [], {}
for id, name, bpm, what in rows:
    m = meta[id]; f = os.path.join(out, id + '.wav')
    if m['license'] != 'http://creativecommons.org/publicdomain/zero/1.0/': raise SystemExit(f'{id}: {m["license"]}')
    if not os.path.exists(f): open(f, 'wb').write(z.read(zi[id])); print(id, m['name'], flush=True); time.sleep(.3)
    b = open(f, 'rb').read(); h = hashlib.sha256(b).hexdigest(); assert len(b) == zi[id].file_size and zipfile.crc32(b) == zi[id].CRC, id + ' differs from the archive'; assert id not in known or known[id]['sha256'] == h
    ev[id] = {k: m[k] for k in ('id', 'name', 'username', 'license', 'description', 'tags', 'pack_name')}
    files.append(dict(id=id, name=name, bpm=float(bpm), title=m['name'], author=m['username'], url=f'https://freesound.org/s/{id}/', licence='CC0-1.0', evidence='licences/fsl10k-clips.json', download=f'{URL} member {zi[id].filename}', crc32=f'{zi[id].CRC:08x}', date=known[id]['date'] if id in known else datetime.date.today().isoformat(), sha256=h, local=f'{id}.wav'))
json.dump(ev, open(os.path.join(HERE, '..', 'licences/fsl10k-clips.json'), 'w'), indent=1); J['loops'] = dict(note=f'Takes of real players, from the Freesound Loop Dataset ({REC}). The collection is CC BY 4.0; each take used here is CC0 in the licence field of its metadata.json. Ramires et al., Freesound Loop Dataset, 2020.', files=files); json.dump(J, open(sj, 'w'), indent=0); print('ok', len(files), 'takes')
