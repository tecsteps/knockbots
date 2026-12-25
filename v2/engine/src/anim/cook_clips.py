#!/usr/bin/env python3
"""Cook clip GLBs into assets/fighters/clips/*.kba (run from anywhere).

    src/anim/cook_clips.py [--shared CLIPS.glb]
    src/anim/cook_clips.py --sigs ROBOT...      only the signature clips of these robots

Robot sets:  ../art/robots/<name>/export/<name>_clips.glb + .json -> assets/fighters/clips/<name>.kba
Shared set:  only with --shared CLIPS.glb (Volt's clips, ../art/anim/export/fight_clips.glb) -> assets/fighters/clips/shared.kba
A clip in a robot's set replaces the shared clip of the same name. --sigs puts the clips of ../art/anim/export/sig/<name>_sig.glb (art/anim/export_sigs.py) into that robot's set and leaves
all others there byte for byte. The shared pack lists the robots that have a set, so
the game never asks for a missing file. Without --shared only that list is written: the clips in the pack stay byte for
byte. The export has moved on since the pack was cooked (new falls), it needs art/anim/runtime/director.patch as well.
One clip has been taken over from it: `thrown`, which now lies flat (clipedit shared.kba shared.kba +thrown=NEW.kba).
Clips that no code plays (UNUSED) are taken out of every pack after cooking, they only cost download.
"""
import glob
import json
import os
import struct
import subprocess
import sys

os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'))
ROSTER = ['volt', 'ronin', 'halo', 'titan', 'viper', 'echo', 'frost', 'anubis', 'brass', 'onyx']
TP, TOOL = 'third_party', 'build/clipcook'
shared = sys.argv[sys.argv.index('--shared') + 1] if '--shared' in sys.argv else None
UNUSED = 'hit_snap hit_turn_in hit_turn_out jump_apex jump_fall jump_rise jump_start ko_air ko_floor_over ko_trip taunt thrown_shoulder thrown_vault win_a_hold win_b_hold'.split()
os.makedirs('build', exist_ok=True)
os.makedirs('assets/fighters/clips', exist_ok=True)
for tool in ('clipcook', 'clipedit'):
    src = [f'src/anim/{tool}.cc', 'src/anim/format.h', 'tools/cook/json.h']
    if not os.path.exists(f'build/{tool}') or any(os.path.getmtime(s) > os.path.getmtime(f'build/{tool}') for s in src):
        mo = [f'{TP}/meshoptimizer/src/{n}.cpp' for n in ('vertexcodec', 'vertexfilter', 'allocator', 'quantization')]
        subprocess.run(['clang++', '-std=c++20', '-O2', '-w', '-Isrc', f'-isystem{TP}', f'-I{TP}/cgltf', f'-I{TP}/meshoptimizer/src', '-Itools/cook', src[0], *mo, '-o', f'build/{tool}'], check=True)


def cook(glb, name, *extra):
    side = glb[:-4] + '.json'
    subprocess.run([TOOL, f'assets/fighters/clips/{name}.kba', glb, *([side] if os.path.exists(side) else []), *extra], check=True)
    pack = f'assets/fighters/clips/{name}.kba'
    subprocess.run(['build/clipedit', pack, pack, *('-' + c for c in UNUSED)], check=True)


if '--sigs' in sys.argv:
    for n in sys.argv[sys.argv.index('--sigs') + 1:]:
        glb, pack, new = f'../art/anim/export/sig/{n}_sig.glb', f'assets/fighters/clips/{n}.kba', f'build/sig_{n}.kba'
        subprocess.run([TOOL, new, glb, glb[:-4] + '.json', '--robots', str(1 << ROSTER.index(n))], check=True)
        subprocess.run(['build/clipedit', pack, pack, *(f'+{c}={new}' for c in json.load(open(glb[:-4] + '.json'))['clips'])], check=True)
    sys.exit()
bits = 0
for i, n in enumerate(ROSTER):
    p = f'../art/robots/{n}/export/{n}_clips.glb'
    if n != 'volt' and os.path.exists(p):
        cook(p, n, '--robots', str(1 << i))
    if n != 'volt' and os.path.exists(f'assets/fighters/clips/{n}.kba'):
        bits |= 1 << i
if shared:
    cook(shared, 'shared', '--robots', str(bits))
else:
    with open('assets/fighters/clips/shared.kba', 'r+b') as f:
        f.seek(32)
        f.write(struct.pack('<I', bits))      # Header::robots, src/anim/format.h
print('own sets:', *(n for i, n in enumerate(ROSTER) if bits >> i & 1))
