#!/usr/bin/env python3
"""Review only: rooms.py CONTENT WORLD_CONTENT puts the reverb of the arenas into a copy of the impact content."""
import glob, json, os, sys
for f in glob.glob(sys.argv[2] + '/arenas/*.json'):
    o = os.path.join(sys.argv[1], 'arenas', os.path.basename(f)); a, w = json.load(open(o)), json.load(open(f))
    if 'reverb' in w: a['reverb'] = w['reverb']
    if 'floor' in w: a['floor'] = w['floor']
    json.dump(a, open(o, 'w'))
f = sys.argv[1] + '/clips.json'; c = json.load(open(f)); c['world/ir/*'] = {'kbps': 64, 'level': False, 'trim': False}; json.dump(c, open(f, 'w'))
