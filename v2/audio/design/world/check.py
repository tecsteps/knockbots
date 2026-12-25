#!/usr/bin/env python3
"""Every clip in content/clips must be made from recordings that are CC0 or public domain, unchanged, and whose own page says so.
check.py          offline: hashes, recorded licence, and licences-seen.json (what the page of each source said, with date)
check.py --live   asks archive.org, Wikimedia Commons and GitHub again and updates licences-seen.json. Freesound does not allow
                  automated clients, so its pages are never fetched here; their entries were read during a review.
Standard library only."""
import datetime, hashlib, json, os, re, sys, time, urllib.parse, urllib.request
H = os.path.dirname(os.path.abspath(__file__)); read = lambda f: json.load(open(os.path.join(H, f))); L = read('../../library/library.json'); mine = read('sources.json'); made = read('clips-made-from.json'); SEEN = os.path.join(H, 'licences-seen.json'); seen = read(SEEN) if os.path.exists(SEEN) else {}
lib = {f['path'][:-5]: f for f in L['files']}; bad = []; used = set(); root = os.path.join(H, 'content/clips/world')
clips = {os.path.relpath(os.path.join(r, f), root)[:-5] for r, _, fs in os.walk(root) for f in fs}
FREE = {'CC0-1.0', 'PDM-1.0', 'Public-Domain', 'https://creativecommons.org/publicdomain/mark/1.0', 'https://creativecommons.org/publicdomain/zero/1.0'}
free = lambda t: str(t).replace('http://', 'https://').rstrip('/') in FREE; sha = lambda f: hashlib.sha256(open(f, 'rb').read()).hexdigest()


def ask(url):
    """The licence the page of a source states today, or None where a program may not ask."""
    get = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'licence-check/1.0'}), timeout=60).read().decode('utf8', 'replace')
    if 'archive.org' in url: return json.loads(get(url.replace('/details/', '/metadata/')))['metadata'].get('licenseurl', 'none')
    if 'commons.wikimedia' in url:
        n = re.search(r'"LicenseShortName":\{"value":"([^"]+)', get('https://commons.wikimedia.org/w/api.php?action=query&format=json&prop=imageinfo&iiprop=extmetadata&titles=' + url.split('/wiki/')[1])); return {'CC0': 'https://creativecommons.org/publicdomain/zero/1.0', 'Public domain': 'Public-Domain'}.get(n and n[1], n and n[1])
    if 'github.com' in url:
        o, r, _, c = url.split('github.com/')[1].split('/')[:4]
        for f in ('LICENSE', 'LICENSE.txt', 'LICENSE.md'):
            try: t = get(f'https://raw.githubusercontent.com/{o}/{r}/{c}/{f}'); return 'https://creativecommons.org/publicdomain/zero/1.0' if 'CC0 1.0 Universal' in t else t[:60]
            except urllib.error.HTTPError: pass
        return 'no licence file'


bad += [f'{c}: no record of its recordings' for c in sorted(clips - set(made))] + [f'{c}: listed but missing' for c in sorted(set(made) - clips)]
todo = lambda k: [p for x in made.get(k, []) for p in ([] if x == 'ir:' + k[3:] else todo('ir/' + x[3:]) if x.startswith('ir:') else [x])]
for c in sorted(clips): used |= set(todo(c))
urls = {}
for p in sorted(used):
    if p.startswith('src/'): m = mine.get(p[4:]); f = f'{H}/sources/{p[4:]}.flac'; lic, url = m and m['license'], m and m['url']
    else: m = lib.get(p); f = f'{H}/../../library/{p}.flac'; s = m and L['sources'][m['source']]; lic, url = s and s['license'], s and s['url']
    if not m or not free(lic): bad.append(f'{p}: licence {lic}'); continue
    if sha(f) != m['sha256']: bad.append(f'{p}: file changed')
    urls.setdefault(url, []).append(p)
if '--live' in sys.argv:
    for u in sorted(urls):
        try: t = ask(u)
        except Exception as e: t = f'not reached: {e}'
        if t: seen[u] = {'licence': t, 'on': datetime.date.today().isoformat(), 'by': 'check.py --live'}; time.sleep(1)
    json.dump(dict(sorted(seen.items())), open(SEEN, 'w'), indent=1)
for u, ps in sorted(urls.items()):
    if u not in seen: bad.append(f'{", ".join(ps)}: nobody has looked at the page {u}')
    elif not free(seen[u]['licence']): bad.append(f'{", ".join(ps)}: its page says {seen[u]["licence"]} ({u})')
print(*bad, sep='\n'); print(f'FAILED: {len(bad)}' if bad else f'ok: {len(clips)} clips from {len(used)} recordings of {len(urls)} sources, all CC0 or public domain on their own page, hashes match'); sys.exit(bool(bad))
