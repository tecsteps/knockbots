#!/usr/bin/env python3
"""Adds the workshop sounds taken from ../../../library to sources.json (run after fetch.py)."""
import json, os
from bank_lib import SETS, J, L
me = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); s = json.load(open(me + '/sources.json')); src = json.load(open(L + '/library.json'))['sources']; out = []
for inst, fs in SETS.items():
    for f in fs:
        e = J[f + '.flac']; q = src[e['source']]; assert q['license'] == 'CC0-1.0' or 'ublic' in q['license'], (f, q['license'])
        out.append(dict(instrument=inst, path=f'../../library/{f}.flac', sha256=e['sha256'], source=e['source'], title=q['title'], author=q['author'], url=q['url'], licence=q['license'], source_sha256=q['sha256'], evidence={**q['evidence'], 'file': '../../library/' + str(q['evidence'].get('file'))}))
s['library'] = out; json.dump(s, open(me + '/sources.json', 'w'), indent=1); print(len(out), 'library sounds,', len({o['source'] for o in out}), 'sources')
