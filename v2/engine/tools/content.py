#!/usr/bin/env python3
"""Cook finished art into runtime assets and write assets/manifest.json.

    tools/content.py [NAME ...] [--fast]

Sources (see ../docs/CONTRACT.md):
    ../art/robots/<name>/runtime or export/runtime -> assets/fighters/<name>.kbm   (cooked there by the robot's own slim step, copied here)
    ../assets/arenas/<name>/<name>.glb        -> assets/arenas/<name>.kbm
    ../assets/arenas/<name>/arena.json        -> assets/arenas/<name>.kbe   (tools/bake/arena.py writes it)
Only sources newer than their output are cooked. Fighters without art use the placeholder.
"""
import glob
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
names = [a for a in sys.argv[1:] if not a.startswith('--')]
opt = ['--fast'] if '--fast' in sys.argv else []
subprocess.run(['./build.sh', 'cook'], check=True, stdout=subprocess.DEVNULL)


def newest(folder):
    return max((os.path.getmtime(f) for f in glob.glob(folder + '/**', recursive=True) if os.path.isfile(f)), default=0)


def cook(kind, src, out):
    if os.path.exists(out) and os.path.getmtime(out) > max(newest(os.path.dirname(src)), os.path.getmtime('build/kbcook')):
        return
    os.makedirs(os.path.dirname(out), exist_ok=True)
    print(kind, out, flush=True)
    subprocess.run(['build/kbcook', kind, src, out, *opt], check=True, stdout=subprocess.DEVNULL)


for kind, folder in (('robots', 'fighters'), ('arenas', 'arenas')):
    for d in sorted(glob.glob(f'../assets/{kind}/*/')):
        n = os.path.basename(d[:-1])
        if names and n not in names:
            continue
        if os.path.exists(f'{d}{n}.glb'):
            cook('model', f'{d}{n}.glb', f'assets/{folder}/{n}.kbm')
        if kind == 'arenas' and os.path.exists(f'{d}arena.json'):
            cook('env', f'{d}arena.json', f'assets/arenas/{n}.kbe')

for d in sorted(glob.glob('../art/robots/*/runtime/') + glob.glob('../art/robots/*/export/runtime/')):
    for p in glob.glob(d + '*.kbm') + glob.glob(d + '*.ktx2'):
        out = 'assets/fighters/' + os.path.basename(p)
        if not os.path.exists(out) or os.path.getmtime(p) > os.path.getmtime(out):
            shutil.copy2(p, out)

base = lambda p: os.path.splitext(os.path.basename(p))[0]
fighters = {base(p): f'fighters/{base(p)}.kbm' for p in sorted(glob.glob('assets/fighters/*.kbm'))}
fighters['placeholder'] = fighters.pop('mannequin', next(iter(fighters.values()), None))
arenas = {base(p): f'arenas/{base(p)}.kbe' for p in sorted(glob.glob('assets/arenas/*.kbe'))}
old = json.load(open('assets/manifest.json')) if os.path.exists('assets/manifest.json') else {}
with open('assets/manifest.json', 'w') as f:
    json.dump({**old, 'fighters': fighters, 'arenas': arenas}, f, indent=1)      # other keys (shows) stay
print(len(fighters) - 1, 'fighters,', len(arenas), 'arenas')
from sharp import ROBOTS      # noqa: E402  the ten robots: small maps for the start, full-size ones for later
robots = [r for r in ROBOTS if r in fighters and (not names or r in names)]
if robots:
    subprocess.run([sys.executable, 'tools/sharp.py', *robots], check=True)
