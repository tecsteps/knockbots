#!/bin/zsh
# Solves single clips of one robot (his own.py, his moving parts) and puts them into his pack, all other clips stay as they are:
#   art/anim/choice.sh ROBOT WORK_DIR CLIP...        e.g. choice.sh onyx /tmp/w sig_rift_claw sig_rift_second
# For the clips behind the decisions of the signature moves. Needs numpy, no Blender. WORK_DIR can be kept: then only what changed is solved again.
# cook_clips.py cooks a whole pack from the export of the robot: run this again after it, until clips.sh has written the new clips into the export.
set -e; H=${0:a:h}; B=$1; mkdir -p $2/$B/solve; W=${2:a}/$B; shift 2; R=$H/../robots/$B; E=$R/export; G=$H/../../engine
rsync -a --exclude export --exclude review --exclude victory --exclude runtime $H/ $W/anim/; ln -sfn $H/../kit $W/kit
export KB_BODY=$B KB_ANIM_WORK=$W/solve FROST_JSON=$E/frost.json PYTHONDONTWRITEBYTECODE=1
if [ $B = frost ]; then sed -i '' "s/startswith('x_') for i in joints/startswith('x_') and not N[i]['name'].startswith('x_crest') for i in joints/" $W/anim/tools/dump_glb.py; fi      # as in frost/clips.sh
cp $W/rigs/* $W/anim/rigs/ 2>/dev/null || { (cd $W/anim && python3 tools/dump_glb.py $E/$B.glb $B); mkdir -p $W/rigs; cp $W/anim/rigs/$B* $W/rigs/; }
cd $R; python3 own.py $W/anim $W/raw.glb "$@"
python3 -c "import sys; g = '$W/raw.glb'; sys.path.insert(0, '.'); sys.argv = ['own.py', '$W/anim']; import own, report; report.main(g, '$W')"
P=$(ls gears.py layer.py bellows.py 2>/dev/null | head -1); python3 $P $W/anim $E/$B.glb $W/raw.glb $W/$B.glb
cd $G; mkdir -p build; T=third_party; M=(); for m in vertexcodec vertexfilter allocator quantization; do M+=($T/meshoptimizer/src/$m.cpp); done
for t in clipcook clipedit; do [ -x build/$t ] && [ build/$t -nt src/anim/$t.cc ] || clang++ -std=c++20 -O2 -w -Isrc -isystem$T -I$T/cgltf -I$T/meshoptimizer/src -Itools/cook src/anim/$t.cc $M -o build/$t; done
build/clipcook $W/$B.kba $W/$B.glb $W/raw.json
K=assets/fighters/clips/$B.kba; build/clipedit $K $K $(for c in "$@"; do echo +$c=$W/$B.kba; done)
