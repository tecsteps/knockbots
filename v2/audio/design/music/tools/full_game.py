#!/usr/bin/env python3
"""Joins the packed folders of several sound areas into one, to test the music under everything a fight sounds like.
usage: full_game.py OUT_DIR PACKED_DIR ...     (order: world first, it supplies the mix and the arenas)"""
import json, os, struct, sys
out, dirs = sys.argv[1], sys.argv[2:]; os.makedirs(out + '/packs', exist_ok=True); C = None; packs = {}
for d in dirs:
    j = json.load(open(d + '/content.json'))
    for n, p in j['packs'].items():
        b = open(f"{d}/{p['opus']['file']}", 'rb').read(); assert b[:4] == b'KBA1'; h = struct.unpack('<I', b[4:8])[0]; ix = json.loads(b[8:8 + h]); body = b[8 + h:]; I, parts, at = packs.setdefault(n, ({}, [], [0]))
        for k, (o, l) in ix.items(): I[k] = [at[0], l]; parts.append(body[o:o + l]); at[0] += l
    if C is None: C = j; continue
    for k, v in j['events'].items(): C['events'][k] = C['events'].get(k, []) + [x for x in v if x not in C['events'].get(k, [])]
    C['sounds'].update(j['sounds']); C['clips'].update(j['clips'])
    for part in ('robots', 'arenas'):
        for k, v in j[part].items():
            a = C[part].get(k)
            if a is None or part == 'robots' and not a.get('slots'): C[part][k] = {**v, 'slots': {**(a or {}).get('slots', {}), **v.get('slots', {})}}
            else: a.setdefault('slots', {}).update({q: w for q, w in v.get('slots', {}).items()}); a['loops'] = (a.get('loops') or []) + [x for x in v.get('loops') or [] if x not in (a.get('loops') or [])]
C['packs'] = {}
for n, (I, parts, _) in packs.items():
    h = json.dumps(I).encode(); f = f'packs/{n}.all.kba'; b = b'KBA1' + struct.pack('<I', len(h)) + h + b''.join(parts); open(f'{out}/{f}', 'wb').write(b); C['packs'][n] = dict(opus=dict(file=f, bytes=len(b)))
json.dump(C, open(out + '/content.json', 'w')); print('ok', len(C['sounds']), 'sounds', len(C['clips']), 'clips')
