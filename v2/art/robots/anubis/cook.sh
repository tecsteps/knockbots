#!/bin/zsh
# Cooks ANUBIS for the engine:  cook.sh EXPORT_DIR WORK_DIR OUT_DIR      (python3 with Pillow; kbcook and clipcook from v2/engine/build)
set -e; H=${0:a:h}; EN=$H/../../../engine; B=$EN/build; E=${1:a}; mkdir -p $2 $3; W=${2:a}; O=${3:a}; PY=${PY:-python3}
[ -x $W/lodcut ] || c++ -O2 -std=c++20 -I $EN/src -I $EN/third_party/meshoptimizer/src $H/lodcut.cpp $EN/third_party/meshoptimizer/src/*.cpp -o $W/lodcut
$PY $H/slim.py $E/anubis.glb $W/anubis.glb; cp $E/anubis.json $W/
rm -f $O/anubis*(N)
$B/kbcook model $W/anubis.glb $O/anubis.kbm --quality ${Q:-26} --mode xuastc6 --tex 2048 --force | tail -1
$W/lodcut $O/anubis.kbm $W/cut.kbm .013 .0033 .026 .010 .2 1 && mv $W/cut.kbm $O/anubis.kbm
[ -f $E/anubis_clips.glb ] && $B/clipcook $O/anubis.kba $E/anubis_clips.glb $E/anubis_clips.json --robots 128 | tail -1
du -sk $O; ls -la $O
