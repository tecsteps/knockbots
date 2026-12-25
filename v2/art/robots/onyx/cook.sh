#!/bin/zsh
# Cooks ONYX for the engine:  cook.sh EXPORT_DIR WORK_DIR OUT_DIR      (python3 with Pillow; kbcook and clipcook from v2/engine/build)
set -e; H=${0:a:h}; B=$H/../../../engine/build; E=${1:a}; mkdir -p $2 $3; W=${2:a}; O=${3:a}
python3 $H/slim.py $E/onyx.glb $W/onyx.glb
rm -f $O/onyx*(N)
$B/kbcook model $W/onyx.glb $O/onyx.kbm --quality ${Q:-26} --mode xuastc6 --tex 2048 --force | tail -1
$B/clipcook $O/onyx.kba $E/onyx_clips.glb $E/onyx_clips.json --robots 512 | tail -1
du -sk $O; ls -la $O
