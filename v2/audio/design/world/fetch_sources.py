#!/usr/bin/env python3
"""Fetch field recordings of radio aporee, and single files of NASA items, from archive.org.

The licence is read from each item's own metadata; anything that is not marked
public domain or CC0 is refused. Long uncompressed originals are cut to their
first 30 MB with a Range request (the wav header then promises more than is there;
ffmpeg reads what exists). Whole files are checked against the sha1 of the item.

usage: archive_fetch.py WORKDIR PICKS_FILE
"""
import hashlib, json, os, sys, time, urllib.parse, urllib.request

UA = {'User-Agent': 'Mozilla/5.0 (compatible; audio-library-builder/1.0)'}
LIMIT = 30 << 20
OK = ('creativecommons.org/publicdomain/mark/1.0', 'creativecommons.org/publicdomain/zero/1.0')


def url(u, rng=None):
    for a in range(5):
        try:
            h = dict(UA)
            if rng:
                h['Range'] = f'bytes=0-{rng - 1}'
            return urllib.request.urlopen(urllib.request.Request(u, headers=h), timeout=120).read()
        except Exception as e:
            print('retry', u, e, flush=True); time.sleep(8 * (a + 1))


def main(work, picks):
    man = []
    for l in open(picks):
        if l[0] == '#' or ':' not in l:
            continue
        cat, ids = l.split(':')
        for i in ids.split():
            item, _, fname = i.partition('/')         # "ITEM/FILE" names one file of a larger item
            if not fname:
                item = 'aporee_' + i
            d = os.path.join(work, (item + '__' + fname) if fname else item); os.makedirs(d, exist_ok=True)
            mf = os.path.join(d, 'metadata.json')
            if not os.path.exists(mf):
                b = url('https://archive.org/metadata/' + item)
                if not b:
                    print('no metadata', item); continue
                open(mf, 'wb').write(b)
            j = json.load(open(mf)); m = j.get('metadata', {})
            if not any(o in m.get('licenseurl', '') for o in OK):
                print('REFUSED', item, m.get('licenseurl')); continue
            fs = [f for f in j['files'] if f.get('source') == 'original' and fname in ('', f['name'])
                  and f['name'].lower().endswith(('.wav', '.flac', '.aif', '.aiff', '.mp3', '.ogg'))]
            if not fs:
                print('no audio', item); continue
            f = max(fs, key=lambda x: int(x.get('size', 0)))
            u = f'https://archive.org/download/{item}/' + urllib.parse.quote(f['name'])
            out = os.path.join(d, 'audio' + os.path.splitext(f['name'])[1].lower())
            part = int(f['size']) > LIMIT
            if not os.path.exists(out):
                b = url(u, LIMIT if part else None)
                if not b:
                    print('failed', item); continue
                if not part and hashlib.sha1(b).hexdigest() != f.get('sha1'):
                    print('sha1 mismatch', item); continue
                open(out, 'wb').write(b)
            man.append(dict(file=out, item=item, name=f['name'], url=u, page='https://archive.org/details/' + item, category=cat,
                            title=m.get('title'), author=m.get('creator'), licenseurl=m['licenseurl'],
                            description=str(m.get('description', ''))[:600], original_sha1=f.get('sha1'),
                            excerpt_bytes=LIMIT if part else None, recorded=m.get('date')))
            print('ok', item, f['name'], f['size'], flush=True)
            json.dump(man, open(os.path.join(work, 'manifest.json'), 'w'), indent=1, ensure_ascii=False)
            time.sleep(1)


main(sys.argv[1], sys.argv[2])
