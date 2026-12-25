#!/usr/bin/env python3
"""merge.py OUT CONTENT...: joins the content folders of several tracks into one (definitions only; give the clips to pack.mjs with --clips).
An event keeps the sounds of every track: a name one track defines finely ("attack.signature") also gets what the others play on the
coarser name ("attack"), because the runtime uses only the most specific entry. The first folder with a mix.json value wins."""
import glob, json, os, sys
out, roots = sys.argv[1], sys.argv[2:]; load = lambda f: json.load(open(f)) if os.path.exists(f) else {}
def deep(a, b):
    for k, v in b.items():
        if isinstance(v, dict) and isinstance(a.get(k), dict): deep(a[k], v)
        elif k == 'loops' and a.get(k): a[k] = a[k] + v
        elif a.get(k) is None: a[k] = v
    return a
def play(ev, name):
    while name:
        if name in ev: return ev[name]
        name = name.rpartition('.')[0]
    return []
events = [load(r + '/events.json') for r in roots]; names = sorted({n for e in events for n in e}); ev = {n: list(dict.fromkeys(s for e in events for s in play(e, n))) for n in names}
def dump(name, o): f = os.path.join(out, name); os.makedirs(os.path.dirname(f), exist_ok=True); json.dump(o, open(f, 'w'), indent=1)
dump('events.json', ev); sounds = {}
for name in ('mix.json', 'clips.json'):
    o = {}; [deep(o, load(f'{r}/{name}')) for r in roots]; dump(name, o)
for r in roots:
    for f in glob.glob(r + '/sounds/**/*.json', recursive=True):
        for k, v in load(f).items(): assert sounds.setdefault(k, v) == v, f'{k} is defined twice'
dump('sounds/all.json', sounds)
for d in ('robots', 'arenas', 'music'):
    for n in {os.path.basename(f) for r in roots for f in glob.glob(f'{r}/{d}/*.json')}:
        o = {}; [deep(o, load(f'{r}/{d}/{n}')) for r in roots]; dump(f'{d}/{n}', o)
print(len(ev), 'events,', len(sounds), 'sounds')
