#!/bin/zsh
# Solves ANUBIS's clip set without Blender:  clips.sh EXPORT_DIR WORK_DIR
# Copies v2/art/anim into WORK_DIR, puts this robot's skeleton in, solves (own.py with fit.py), adds ears, collar and cloth (layer.py).
set -e; H=${0:a:h}; E=${1:a}; mkdir -p $2/solve; W=${2:a}
rsync -a --exclude export --exclude review --exclude victory --exclude runtime $H/../../anim/ $W/anim/; ln -sfn $H/../../kit $W/kit
export KB_BODY=anubis KB_ANIM_WORK=$W/solve PYTHONDONTWRITEBYTECODE=1; PY=${PY:-python3}
(cd $W/anim && $PY tools/dump_glb.py $E/anubis.glb anubis)
cd $H; $PY own.py $W/anim $W/anubis_clips.glb
$PY layer.py $W/anim $E/anubis.glb $W/anubis_clips.glb $E/anubis_clips.glb
cp $W/anubis_clips.json $W/anubis_clips_report.* $E/
