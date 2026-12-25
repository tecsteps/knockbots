#!/bin/zsh
# Solves ONYX's clip set without Blender:  clips.sh EXPORT_DIR WORK_DIR
# Copies v2/art/anim into WORK_DIR, puts this robot's skeleton in, solves (own.py), adds its bellows lids (bellows.py).
set -e; H=${0:a:h}; E=${1:a}; mkdir -p $2/solve; W=${2:a}
rsync -a --exclude export --exclude review --exclude victory --exclude runtime $H/../../anim/ $W/anim/; ln -sfn $H/../../kit $W/kit
export KB_BODY=onyx KB_ANIM_WORK=$W/solve
(cd $W/anim && python3 tools/dump_glb.py $E/onyx.glb onyx)
cd $H; python3 own.py $W/anim $W/onyx_clips.glb
python3 bellows.py $W/anim $E/onyx.glb $W/onyx_clips.glb $E/onyx_clips.glb
cp $W/onyx_clips.json $W/onyx_clips_report.* $E/
