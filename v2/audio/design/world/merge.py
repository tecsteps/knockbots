#!/usr/bin/env python3
"""Joins the designers' content folders into one, for whole-fight checks: merge.py OUT world impacts machines [music]
Lists of one event are joined in that order, slots of one arena or robot are united, and everything else of an arena comes
from world. The first folder that has mix.json supplies it. Two sounds or clips with one name are an error."""
import json, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); out, parts = sys.argv[1], [p if '/' in p else os.path.join(HERE, '..', p, 'content') for p in sys.argv[2:]]
read = lambda f: json.load(open(f)) if os.path.exists(f) else {}
if os.path.exists(out): shutil.rmtree(out)
os.makedirs(out); events, clips, seen = {}, {}, {}
for p in parts:
    for k, v in read(f'{p}/events.json').items(): events[k] = events.get(k, []) + [x for x in ([v] if isinstance(v, str) else v) if x not in events.get(k, [])]
    clips.update(read(f'{p}/clips.json'))
    for d in ('sounds', 'music'):
        for f in sorted(os.listdir(f'{p}/{d}')) if os.path.isdir(f'{p}/{d}') else []:
            j = read(f'{p}/{d}/{f}')
            if d == 'sounds':
                for k in j:
                    if k in seen: sys.exit(f'{k} is in {seen[k]} and {p}')
                    seen[k] = p
            os.makedirs(f'{out}/{d}', exist_ok=True); json.dump(j, open(f'{out}/{d}/{os.path.basename(os.path.dirname(os.path.abspath(p)))}_{f}' if d == 'sounds' else f'{out}/{d}/{f}', 'w'))
    for root, _, fs in os.walk(f'{p}/clips'):
        for f in fs:
            t = f'{out}/clips/' + os.path.relpath(f'{root}/{f}', f'{p}/clips'); os.makedirs(os.path.dirname(t), exist_ok=True)
            if os.path.lexists(t): sys.exit('clip twice: ' + t)
            os.symlink(os.path.abspath(f'{root}/{f}'), t)
for d in ('arenas', 'robots'):
    J = {}
    for p in parts:
        for f in os.listdir(f'{p}/{d}') if os.path.isdir(f'{p}/{d}') else []:
            j = read(f'{p}/{d}/{f}'); o = J.setdefault(f, {})
            if d == 'robots' and p == parts[0]: continue                   # the world's robot is a stand-in
            o['slots'] = {**o.get('slots', {}), **{k: v for k, v in j.get('slots', {}).items() if v is not None or k not in o.get('slots', {})}}
            for k, v in j.items(): o.setdefault(k, v)
    os.makedirs(f'{out}/{d}'); [json.dump(j, open(f'{out}/{d}/{f}', 'w'), indent=1) for f, j in J.items() if j]
json.dump(events, open(f'{out}/events.json', 'w'), indent=1); json.dump(clips, open(f'{out}/clips.json', 'w'), indent=1)
json.dump(next(m for m in (read(f'{p}/mix.json') for p in parts) if m), open(f'{out}/mix.json', 'w'), indent=1); print(len(seen), 'sounds,', len(events), 'events')
