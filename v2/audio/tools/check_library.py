#!/usr/bin/env python3
"""Check v2/audio/library. Standard library only. Exit code 1 and a list of problems if anything is wrong.

usage: check_library.py [LIBRARY_DIR]

Fails when a file is not listed or missing, when a sha256 differs, when a source lacks its URL, author,
date, hash or licence, when the stored licence evidence does not itself say CC0 or public domain, when a
file is not 48 kHz FLAC, or when the library is larger than 150 MB.
"""
import hashlib, json, os, re, struct, sys

LIMIT = 150_000_000
lib = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'library')
bad = []
say = lambda *a: bad.append(' '.join(map(str, a)))
OPEN = re.compile(r'^https?://creativecommons\.org/publicdomain/(zero|mark)/1\.0/?(deed\.\w+)?$')
LICENSES = {'CC0-1.0', 'PDM-1.0', 'Public-Domain'}
cache = {}


def evidence(e):
    """The value the evidence file holds for this source, or None."""
    p = os.path.normpath(os.path.join(lib, e['file']))
    if not p.startswith(os.path.normpath(lib) + os.sep) or not os.path.isfile(p):
        return None
    if p not in cache:
        t = open(p, encoding='utf-8').read()
        cache[p] = json.loads(t) if p.endswith('.json') else t
    d = cache[p]
    if isinstance(d, str):
        return d
    d = d.get(e['key'])
    for k in e['field'].split('.'):
        if d is None:
            return None
        d = d[int(k)] if isinstance(d, list) else d.get(k)
    return d


try:
    L = json.load(open(os.path.join(lib, 'library.json'), encoding='utf-8'))
except Exception as e:
    print('library.json cannot be read:', e); sys.exit(1)

for i, s in L['sources'].items():
    for k in ('title', 'author', 'url', 'download', 'license', 'license_url', 'retrieved', 'sha256', 'evidence'):
        if not s.get(k):
            say('source', i, 'has no', k)
    if s.get('license') not in LICENSES:
        say('source', i, 'licence not allowed:', s.get('license'))
    if not re.fullmatch(r'[0-9a-f]{64}', s.get('sha256', '')):
        say('source', i, 'sha256 malformed')
    if not re.fullmatch(r'\d{4}-\d\d-\d\d', s.get('retrieved', '')):
        say('source', i, 'date malformed')
    e = s.get('evidence') or {}
    v = evidence(e) if e.get('file') and e.get('key') and e.get('field') else None
    if v is None:
        say('source', i, 'licence evidence missing:', e.get('file'), e.get('key'))
    elif e['file'].endswith('.txt'):
        if 'CC0 1.0 Universal' not in v:
            say('source', i, 'licence text is not CC0')
    elif e['file'].endswith('commons-files.json'):
        if not re.match(r'(CC0|Public domain)$', v, re.I):
            say('source', i, 'evidence says', v)
    elif not OPEN.match(v):
        say('source', i, 'evidence says', v)
    if v is not None and not e['file'].endswith('.txt') and v != e.get('value'):
        say('source', i, 'evidence differs from library.json')

seen, total, used = set(), 0, set()
for f in L['files']:
    p = f['path']
    if p in seen:
        say('listed twice:', p)
    seen.add(p); used.add(f.get('source'))
    if f.get('source') not in L['sources']:
        say(p, 'names an unknown source', f.get('source'))
    full = os.path.join(lib, p)
    if not os.path.isfile(full):
        say('missing:', p); continue
    b = open(full, 'rb').read()
    total += len(b)
    if hashlib.sha256(b).hexdigest() != f.get('sha256'):
        say('hash differs:', p)
    if b[:4] != b'fLaC' or len(b) < 42:
        say('not FLAC:', p); continue
    v = struct.unpack('>Q', b[18:26])[0]
    if v >> 44 != 48000:
        say(p, 'is not 48 kHz')
    if abs((v & ((1 << 36) - 1)) / 48000 - f['measured']['seconds']) > .01:
        say(p, 'length differs from library.json')
for i in L['sources']:
    if i not in used:
        say('source', i, 'is used by no file')
# library/generated is no part of the free library: made with OpenAI Sound, with its own list. It may be missing.
GEN = os.path.join(lib, 'generated')
if os.path.isdir(GEN):
    G = json.load(open(os.path.join(GEN, 'generated.json'), encoding='utf-8'))['takes']
    for n, t in G.items():
        p = os.path.join(GEN, n + '.flac')
        if not os.path.isfile(p) or hashlib.sha256(open(p, 'rb').read()).hexdigest() != t['sha256']:
            say('generated take missing or changed:', n)
    for n in os.listdir(GEN):
        if n not in ('generated.json', '.DS_Store') and n[:-5] not in G:
            say('generated take not listed:', n)
for d, _, names in os.walk(lib):
    if d == GEN:
        continue
    for n in names:
        r = os.path.relpath(os.path.join(d, n), lib)
        if r != 'library.json' and not r.startswith('licences' + os.sep) and r not in seen and n != '.DS_Store':
            say('not listed:', r)
total = sum(os.path.getsize(os.path.join(d, n)) for d, _, names in os.walk(lib) if d != GEN for n in names)
if total > LIMIT:
    say(f'{total / 1e6:.1f} MB is over the limit of {LIMIT / 1e6:.0f} MB')
if bad:
    print('\n'.join(bad[:60])); print(len(bad), 'problems'); sys.exit(1)
print(f"ok: {len(L['files'])} files, {len(L['sources'])} sources, {total / 1e6:.1f} MB, licence evidence and hashes match")
