#!/usr/bin/env python3
"""Fetch files from Wikimedia Commons. The licence is read per file from the API;
only CC0 and public domain are accepted.

usage: commons_fetch.py WORKDIR PICKS_FILE
"""
import hashlib, json, os, re, subprocess, sys, time, urllib.parse, urllib.request

UA = {'User-Agent': 'Mozilla/5.0 (compatible; audio-library-builder/1.0)'}


def url(u):
    for a in range(6):
        try:
            return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=120).read()
        except Exception as e:
            print('retry', u[:90], e, flush=True); time.sleep(8 * (a + 1))


man = []
work = sys.argv[1]
os.makedirs(work, exist_ok=True)
for l in open(sys.argv[2]):
    if l[0] == '#' or '|' not in l:
        continue
    cat, title = [x.strip() for x in l.split('|')[:2]]
    q = urllib.parse.urlencode(dict(action='query', titles='File:' + title, prop='imageinfo', format='json',
                                    iiprop='url|sha1|size|timestamp|extmetadata'))
    b = url('https://commons.wikimedia.org/w/api.php?' + q)
    page = next(iter(json.loads(b)['query']['pages'].values())) if b else {}
    if 'imageinfo' not in page:
        print('missing', title); continue
    i = page['imageinfo'][0]; e = i['extmetadata']
    g = lambda k: re.sub(r'<[^>]+>|\s+', ' ', e.get(k, {}).get('value', '')).strip()
    lic = g('LicenseShortName'); tag = g('License')
    if not re.match(r'(cc0|cc-zero|public domain|pd)', (lic + ' ').lower()) and not tag.lower().startswith(('cc0', 'pd')):
        print('REFUSED', title, lic, tag); continue
    d = os.path.join(work, i['sha1'][:12]); os.makedirs(d, exist_ok=True)
    out = os.path.join(d, 'audio' + os.path.splitext(title)[1].lower())
    if not os.path.exists(out):
        data = url(i['url'])
        if not data or hashlib.sha1(data).hexdigest() != i['sha1']:
            print('sha1 mismatch', title); continue
        open(out, 'wb').write(data)
    json.dump(page, open(os.path.join(d, 'metadata.json'), 'w'), ensure_ascii=False)
    man.append(dict(file=out, title=title, url=i['url'], page=i['descriptionurl'], category=cat, author=g('Artist'),
                    license=lic, licenseurl=g('LicenseUrl'), credit=g('Credit')[:300], description=g('ImageDescription')[:500]))
    print('ok', title, lic, i['size'], '|', g('Artist')[:60], '|', g('ImageDescription')[:120], flush=True)
    time.sleep(3)
json.dump(man, open(os.path.join(work, 'manifest.json'), 'w'), indent=1, ensure_ascii=False)
