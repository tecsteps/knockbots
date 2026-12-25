#!/bin/bash
# make.sh [trace]   textures, geometry, light, cook. "trace" also traces the light again (about 16 minutes at 32 samples); without it the
# traced light in out/ is kept and only geometry data, materials and numbers change.
set -e; cd "$(dirname "$0")"; E=../../../engine
[ -d out/tex ] || python3 tex.py out/tex
if [ "$1" = trace ] || [ ! -f out/overdrive_share.png ]; then python3 bake.py out tex=out/tex spp=32; else python3 bake.py out tex=out/tex reuse=1; fi
"$E"/build/kbcook model out/overdrive.glb "$E"/assets/arenas/overdrive.kbm --fast; "$E"/build/kbcook env out/arena.json "$E"/assets/arenas/overdrive.kbe --fast
