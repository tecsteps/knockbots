#!/usr/bin/env python3
"""What the first fight downloads, by file sizes, for every pair of robots in every arena.

    tools/firstfight.py [--all] [--raw] [--assets DIR]        ends with an error when one of them is over the limit of docs/CONTRACT.md (40 MB)

Counted: everything a browser with an empty cache needs before "FIGHT", opened by the address of the fight: page, engine, both robots with clips, arena,
sound, the music and voices of the first seconds. As it goes over the
line: ui/tool/pack.mjs stores models, light and clips compressed, and every web server compresses scripts, styles, JSON and wasm; --raw counts all files as they
lie on the disk. Later: the full-size maps of the robots (tools/sharp.py), only on machines that want them.
"""
import functools
import glob
import gzip
import json
import os
import re
import sys

V2 = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
A = sys.argv[sys.argv.index('--assets') + 1] if '--assets' in sys.argv else f'{V2}/engine/assets'
LIMIT = 40e6


@functools.cache
def size(f):
    if '--raw' in sys.argv or not re.search(r'\.(kbm|kbe|kba|bin|txt|js|css|html|json|wasm)$', f) or '/packs/' in f:
        return os.path.getsize(f)
    return len(gzip.compress(open(f, 'rb').read(), 6))


some = lambda *patterns: sum(size(f) for p in patterns for f in glob.glob(p, recursive=True) if os.path.isfile(f))
robots = [r for r in 'volt ronin halo titan viper echo frost anubis brass onyx'.split() if os.path.exists(f'{A}/fighters/{r}.kbm')]
arenas = sorted(os.path.basename(f)[:-4] for f in glob.glob(f'{A}/arenas/*.kbe') if 'testbay' not in f)
late = {f: n for l in json.load(open(f'{A}/manifest.json')).get('late', {}).values() for _, f, n in l}
mix = json.load(open(f'{V2}/audio/mix/dist/content.json'))
audio = json.load(open(f'{V2}/audio/mix/dist/sizes.json'))
pack = lambda n: mix['packs'][n]['opus']['bytes'] if n in mix['packs'] else 0

page = some(f'{V2}/ui/app/*.*', *(f'{V2}/ui/app/{d}/**' for d in ('alive', 'dojo', 'ring', 'fonts')), f'{V2}/ui/app/lib/build/three.*.js', f'{V2}/ai/*.js', f'{V2}/audio/runtime/*.js', f'{V2}/audio/mix/dist/content.json', f'{V2}/audio/voice/clips/*.json')
engine = some(f'{V2}/engine/web/*.js', f'{V2}/engine/web/gen/*.*', f'{A}/detail.ktx2', f'{A}/fighters/clips/shared.kba', f'{A}/fighters/clips/victory.txt') + pack('core') + pack('ui')
crew = json.load(open(f'{V2}/audio/voice/clips/crew.json')); spoken = {l['id'] for l in crew['lines'] if l['group'] == 'fight'}      # a fight never loads the lines of the choice page and the practice room
voices = max((some(*(f"{V2}/audio/voice/clips/{c['file']}" for c in crew['clips'] if c['id'] in spoken and c['id'].startswith(r + '_'))) for r in robots), default=0)      # at most the lines of both


def robot(r):
    files = [f for f in glob.glob(f'{A}/fighters/{r}.kbm') + glob.glob(f'{A}/fighters/{r}_*.ktx2')]
    rel = lambda f: 'fighters/' + os.path.basename(f)
    first = sum(size(f) for f in files if rel(f) not in late)
    return first + some(f'{A}/fighters/clips/{r}.kba', f'{A}/fighters/clips/*_{r}.*') + pack(f'robot-{r}'), sum(size(f) for f in files if rel(f) in late)


def arena(a):
    return some(f'{A}/arenas/{a}.*', *(f'{A}/arenas/{a}_[a-z]*.ktx2',)) + some(f'{A}/arenas/{a}_music/**') // (8 if os.path.isdir(f'{A}/arenas/{a}_music') else 1) + pack(f'arena-{a}') + audio['musicBeforeItStarts'].get(a, 0) * 1024


R, S = {r: robot(r) for r in robots}, {a: arena(a) for a in arenas}
mb = lambda n: f'{n / 1e6:.1f}'
print(f'page {mb(page)}, engine and common sound {mb(engine)} MB')
print('robot    first later MB\n' + '\n'.join(f'{r:8} {mb(a):>5} {mb(b):>5}' for r, (a, b) in R.items()))
print('arena\n' + '\n'.join(f'{a:14} {mb(n):>5}' for a, n in S.items()))
table = {(a, b, s): page + engine + R[a][0] + (R[b][0] if a != b else 0) + S[s] for i, a in enumerate(robots) for b in robots[i:] for s in arenas}
heaviest = max(S, key=S.get)
print(f'\nevery pair in the heaviest arena ({heaviest}), MB before the fight\n' + ' ' * 8 + ''.join(f'{b[:6]:>7}' for b in robots))
for i, a in enumerate(robots):
    print(f'{a:8}' + ''.join(f'{mb(table[a, b, heaviest]):>7}' if j >= i else ' ' * 7 for j, b in enumerate(robots)))
if '--all' in sys.argv:
    for k, n in sorted(table.items(), key=lambda x: -x[1]):
        print(mb(n), *k)
top, least = max(table, key=table.get), min(table, key=table.get)
over = [k for k, n in table.items() if n > LIMIT]
print(f'\n{len(table)} fights: heaviest {mb(table[top])} MB ({" ".join(top)}), lightest {mb(table[least])} MB ({" ".join(least)}), {len(over)} over {LIMIT / 1e6:.0f} MB')
sys.exit(bool(over))
