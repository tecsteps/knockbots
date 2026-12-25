#!/usr/bin/env python3
"""Body shapes of every cooked robot (assets/fighters/<name>.kbm) -> assets/fighters/clips/shell_<name>.bin. After every model cook."""
import os
import subprocess

os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'))
ROSTER = ['volt', 'ronin', 'halo', 'titan', 'viper', 'echo', 'frost', 'anubis', 'brass', 'onyx']
TP, TOOL = 'third_party', 'build/shellcook'
os.makedirs('build', exist_ok=True)
mo = [f'{TP}/meshoptimizer/src/{n}.cpp' for n in ('vertexcodec', 'indexcodec', 'vertexfilter', 'allocator')]
subprocess.run(['clang++', '-std=c++20', '-O2', '-w', '-Isrc', f'-isystem{TP}', f'-I{TP}/meshoptimizer/src', '-DGLM_ENABLE_EXPERIMENTAL', 'src/anim/shellcook.cc', 'src/anim/rig.cpp', 'src/anim/clips.cpp', *mo, '-o', TOOL], check=True)
for n in ROSTER:
    if os.path.exists(p := f'assets/fighters/{n}.kbm'):
        subprocess.run([TOOL, f'assets/fighters/clips/shell_{n}.bin', p], check=True)
