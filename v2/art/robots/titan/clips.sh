#!/bin/zsh
# Solves TITAN's clip set without Blender:  clips.sh EXPORT_DIR WORK_DIR
# Copies v2/art/anim into WORK_DIR, puts this robot's skeleton in, solves (own.py), adds his moving parts (gears.py).
set -e; H=${0:a:h}; E=${1:a}; mkdir -p $2/solve; W=${2:a}
rsync -a --exclude export --exclude review --exclude victory --exclude runtime $H/../../anim/ $W/anim/; ln -sfn $H/../../kit $W/kit
export KB_BODY=titan KB_ANIM_WORK=$W/solve
python3 $H/refine.py --rest $E/titan.glb $W/titan.glb      # clips are made with the body as it was before it grew
(cd $W/anim && python3 tools/dump_glb.py $W/titan.glb titan)
cd $H; python3 own.py $W/anim $W/titan_clips.glb
python3 gears.py $W/anim $E/titan.glb $W/titan_clips.glb $E/titan_clips.glb
cp $W/titan_clips.json $W/titan_clips_report.* $E/
