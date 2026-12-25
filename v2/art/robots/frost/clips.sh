#!/bin/zsh
# Solves FROST's clip set without Blender:  clips.sh EXPORT_DIR WORK_DIR
# Copies v2/art/anim into WORK_DIR, puts this robot's skeleton in, solves (own.py), adds his moving parts (gears.py).
set -e; H=${0:a:h}; E=${1:a}; mkdir -p $2/solve; W=${2:a}
rsync -a --exclude export --exclude review --exclude victory --exclude runtime $H/../../anim/ $W/anim/; ln -sfn $H/../../kit $W/kit
export KB_BODY=frost KB_ANIM_WORK=$W/solve
# the ice on his head is as hard as the rest of him: only the tag, the valve wheel and the eyelid may touch the floor unseen.
# Changed in the copy: the crest joins the hull and the measured mesh of the head, so falls lie on it instead of through it
python3 - $W/anim/tools/dump_glb.py <<'P'
import sys
p = sys.argv[1]; t = open(p).read(); a = "extra = np.array([N[i]['name'].startswith('x_') for i in joints])"
assert a in t, 'dump_glb.py has moved on'
open(p, 'w').write(t.replace(a, "extra = np.array([N[i]['name'].startswith('x_') and not N[i]['name'].startswith('x_crest') for i in joints])"))
P
(cd $W/anim && python3 tools/dump_glb.py $E/frost.glb frost)
cd $H; FROST_JSON=$E/frost.json python3 own.py $W/anim $W/frost_clips.glb
FROST_JSON=$E/frost.json python3 gears.py $W/anim $E/frost.glb $W/frost_clips.glb $E/frost_clips.glb
cp $W/frost_clips.json $W/frost_clips_report.* $E/
