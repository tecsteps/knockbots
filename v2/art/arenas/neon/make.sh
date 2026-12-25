#!/bin/bash
# One command from scripts to baked arena. Needs python3 (numpy, Pillow) and Blender.
#   make.sh WORK_DIR [bake options, default: spp=320 size=2048 probespp=512 reflspp=256]
# WORK_DIR gets tex/ (generated textures) and out/ (raw bake); the packed result goes to out/ next to this script.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"; bl="$here/../../../tools/blender.sh"
work="$1"; shift; mkdir -p "$work/tex" "$work/out"
opt="${*:-spp=320 size=2048 probespp=512 reflspp=256}"
python3 "$here/maps.py" "$work/tex"
python3 "$here/signs.py" "$work/tex"
"$bl" "$here/ortho.py" "$work/tex" kit facade_a facade_b facade_c facade_d spp=160
python3 "$here/shrink.py" "$work/tex"
"$bl" "$here/build.py" "$work/tex" "$work/out" bake $opt
python3 "$here/pack.py" "$work/out" "$here/out"
python3 "$here/spec.py" "$here/out"
