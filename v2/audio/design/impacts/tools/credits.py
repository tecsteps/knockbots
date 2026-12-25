#!/usr/bin/env python3
"""credits.py RAW OUT: for every shipped clip its library recordings, and for each recording source page, author, licence and hash."""
import json, os, sys
L = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../library/library.json'))); F = {f['path'][:-5]: f for f in L['files']}; raw = json.load(open(sys.argv[1]))
X = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../sources/sources.json')))
used = sorted({n for v in raw.values() for n in v}); rec = {}
for n in used:
    if n in X: rec[n] = {k: X[n][k] for k in ('title', 'author', 'url', 'license', 'sha256')}; continue
    f = F[n]; s = L['sources'][f['source']]; rec[n] = {k: s.get(k) for k in ('title', 'author', 'url', 'license')}; rec[n]['sha256'] = f['sha256']
bad = [n for n, r in rec.items() if r['license'] != 'CC0-1.0']; assert not bad, bad
json.dump({'note': 'Evidence for each licence: v2/audio/library/licences; for names starting with x/: ../sources/sources.json. CC0 only.', 'recordings': rec, 'clips': raw}, open(sys.argv[2], 'w'), indent=0, ensure_ascii=False); print(len(raw), 'clips from', len(used), 'recordings,', sorted({r['license'] for r in rec.values()}))
