#!/bin/bash
# Cooks the exported sets with the engine's own cooker and builds scene (tools/scene.cc) and the engine's
# animation test against them. Reads v2/engine, writes only to WORKDIR.
#   tools/engine.sh WORKDIR [test]
set -euo pipefail
H="$(cd "$(dirname "$0")/.." && pwd)"; mkdir -p "$1"; W="$(cd "$1" && pwd)"; E="$H/../../engine"; TP=third_party; O=" ${*:2} "
rm -rf "$W/rt"; mkdir -p "$W/rt/src"; cp -R "$E/src/anim" "$W/rt/src/anim"
A="$W/rt/src/anim"; cd "$E"
MO="$TP/meshoptimizer/src/vertexcodec.cpp $TP/meshoptimizer/src/vertexfilter.cpp $TP/meshoptimizer/src/allocator.cpp"
clang++ -std=c++20 -O2 -w -I"$W/rt/src" -Isrc -isystem$TP -I$TP/cgltf -I$TP/meshoptimizer/src -Itools/cook "$A/clipcook.cc" $MO $TP/meshoptimizer/src/quantization.cpp -o "$W/clipcook"
"$W/clipcook" "$W/shared.kba" "$H/export/fight_clips.glb" "$H/export/fight_clips.json"
for b in ronin halo titan viper echo frost anubis brass onyx; do p="$H/export/robots/$b/${b}_clips"; [ -f "$p.glb" ] && "$W/clipcook" "$W/$b.kba" "$p.glb" "$p.json" > /dev/null; done
clang++ -std=c++20 -O2 -w -c ../../fight.cpp -o "$W/fight.o"
L="-std=c++20 -O2 -w -I$W/rt/src -Isrc -isystem$TP -isystem$TP/meshoptimizer/src -DGLM_ENABLE_EXPERIMENTAL"; R="$A/director.cpp $A/rig.cpp $A/clips.cpp src/fight/match.cpp $MO $W/fight.o"
clang++ $L "$H/tools/scene.cc" $R -o "$W/scene"; python3 "$H/tools/scenes.py" "$W"
case "$O" in *" test "*) clang++ $L "$A/anim_test.cc" $R -o "$W/anim_test"; "$W/anim_test" "$W/shared.kba" assets/fighters/mannequin.kbm -v > "$W/anim_test.txt" 2>&1 || true; grep -E "^(ok|FAIL)|failed|passed" "$W/anim_test.txt";; esac
