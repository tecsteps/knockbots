#!/bin/zsh
# Cooks FROST for the engine:  cook.sh EXPORT_DIR WORK_DIR OUT_DIR      (python3 with Pillow; kbcook and clipcook from v2/engine/build)
set -e; H=${0:a:h}; N=$H/../../../engine; B=$N/build; E=${1:a}; mkdir -p $2 $3; W=${2:a}; O=${3:a}
python3 $H/slim.py $E/frost.glb $W/frost.glb
rm -f $O/frost*(N)
[[ $W/lodcut -nt $H/lodcut.cpp ]] || c++ -O2 -std=c++20 -w -I $N/src -I $N/third_party/meshoptimizer/src $H/lodcut.cpp $N/third_party/meshoptimizer/src/*.cpp -o $W/lodcut
$B/kbcook model $W/frost.glb $O/frost.kbm --quality ${Q:-26} --mode ${MODE:-xuastc6} --tex 2048 --force | tail -1
$W/lodcut $O/frost.kbm $W/lod.kbm | tail -4 && mv $W/lod.kbm $O/frost.kbm
[[ -f $E/frost_clips.glb ]] && $B/clipcook $O/frost.kba $E/frost_clips.glb $E/frost_clips.json --robots 64 | tail -1
du -sk $O; ls -la $O
