#!/usr/bin/env python3
"""Build and run the native tests of src/anim and src/physics. Options go to the test: -v prints details."""
import os
import subprocess
import sys

os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'))
TP = 'third_party'
os.makedirs('build/test', exist_ok=True)
flags = ['-std=c++20', '-O2', '-g', '-Wall', '-Wextra', '-Wno-unused-parameter', '-Wno-missing-field-initializers', '-Isrc', f'-isystem{TP}', f'-isystem{TP}/meshoptimizer/src', '-DGLM_ENABLE_EXPERIMENTAL']
if '--asan' in sys.argv:
    flags += ['-fsanitize=address,undefined', '-fno-sanitize=float-divide-by-zero']
mo = [f'{TP}/meshoptimizer/src/{n}.cpp' for n in ('vertexcodec', 'indexcodec', 'vertexfilter', 'allocator')]
# The rules of version 2 (87 words) and, for `sig`, the same rules with the 36 cases of the contract.
for src, obj in (('rules/fight2.cpp', 'fight'), ('rules/cases.cc', 'cases')):
    subprocess.run(['clang++', '-std=c++20', '-O2', '-w', '-c', src, '-o', f'build/test/{obj}.o'], check=True)
want = [a for a in sys.argv[1:] if not a.startswith('-')]
v = ['-v'] if '-v' in sys.argv else []
bad = 0
for name, src, args in (('anim', ['src/anim/anim_test.cc'], ['assets/fighters/clips/shared.kba', 'assets/fighters/mannequin.kbm']),
                        ('turn', ['src/anim/turn_test.cc'], ['assets/fighters/clips/shared.kba', 'assets/fighters/mannequin.kbm']),
                        ('gaze', ['src/anim/gaze_test.cc'], ['assets/fighters']),
                        ('arms', ['src/anim/arms_test.cc'], ['assets/fighters']),
                        ('floor', ['src/anim/floor_test.cc'], ['assets/fighters']),
                        ('carry', ['src/anim/carry_test.cc'], ['assets/fighters']),
                        ('over', ['src/anim/over_test.cc'], ['assets/fighters']),
                        ('miss', ['src/anim/miss_test.cc'], ['assets/fighters']),
                        ('weight', ['src/anim/weight_test.cc'], ['assets/fighters']),
                        ('still', ['src/anim/still_test.cc'], ['assets/fighters']),
                        ('launch', ['src/anim/launch_test.cc'], ['assets/fighters']),
                        ('sig', ['src/anim/sig_test.cc'], ['assets/fighters']),
                        ('physics', ['src/physics/test/physics_test.cc', 'src/physics/bodies.cpp', 'src/physics/pieces.cpp', 'src/physics/secondary.cpp'], ['assets/fighters/clips/shared.kba', 'assets/fighters/mannequin.kbm'])):
    if (want and name not in want) or not os.path.exists(src[0]):
        continue
    subprocess.run(['clang++', *flags, *src, 'src/anim/director.cpp', 'src/anim/rig.cpp', 'src/anim/clips.cpp', 'src/fight/match.cpp', *mo, 'build/test/cases.o' if name == 'sig' else 'build/test/fight.o', '-o', f'build/test/{name}'], check=True)
    print(f'--- {name}', flush=True)
    bad += subprocess.run([f'build/test/{name}', *args, *v]).returncode != 0
sys.exit(bad)
