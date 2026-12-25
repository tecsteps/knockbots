#!/bin/bash
# Rebuild the placeholder content: test bay arena and mannequin fighter.
#   tools/assets.sh WORK_DIR [arena|fighter|cook] [quick]
# Blender runs go through v2/tools/blender.sh (at most two at a time).
set -euo pipefail
cd "$(dirname "$0")/.."
work="$1"; what="${2:-all}"; quick="${3:-}"
mkdir -p "$work" assets/arenas assets/fighters
./build.sh cook >/dev/null
opt=(--quality 70); [ -n "$quick" ] && opt=(--fast)
if [ "$what" = all ] || [ "$what" = arena ]; then ../tools/blender.sh scenes/testbay.py "$work/testbay" $quick; fi
if [ "$what" = all ] || [ "$what" = fighter ]; then ../tools/blender.sh ../art/kit/examples/mannequin.py "$work/mannequin" export 2048; fi
[ -f assets/detail.ktx2 ] || build/kbcook detail assets/detail.ktx2
if [ -f "$work/testbay/arena.json" ] && [ "$what" != fighter ]; then
  rm -f assets/arenas/testbay*; build/kbcook env "$work/testbay/arena.json" assets/arenas/testbay.kbe "${opt[@]}"; build/kbcook model "$work/testbay/testbay.glb" assets/arenas/testbay.kbm "${opt[@]}"
fi
if [ -f "$work/mannequin/mannequin.glb" ] && [ "$what" != arena ]; then
  rm -f assets/fighters/mannequin*; build/kbcook model "$work/mannequin/mannequin.glb" assets/fighters/mannequin.kbm "${opt[@]}"
fi
du -sh assets/*
