#!/bin/bash
# Rebuilds the clip sets: solve, write the GLB, sidecar and report. No Blender.
#   v2/art/anim/build.sh WORKDIR [robot ...]      default: all ten
# Shared set: export/fight_clips.glb. Own sets: export/robots/<name>/<name>_clips.glb
# WORKDIR/mesh_<name>.npz are the measuring meshes: tools/dump_glb.py volt.glb volt, then bodies.py
set -euo pipefail
cd "$(dirname "$0")"; W="$(cd "${1:?work directory}" && pwd)"; shift; export KB_ANIM_WORK="$W"
out() { if [ "$1" = volt ]; then echo export/fight_clips.glb; else echo "export/robots/$1/$1_clips.glb"; fi; }
P=(); for b in ${*:-volt ronin halo titan viper echo frost anubis brass onyx}; do KB_BODY=$b python3 export_clips.py "$(out $b)" > "$W/build_$b.txt" 2>&1 & P+=($!); done
X=0; for p in "${P[@]}"; do wait $p || X=1; done; exit $X
