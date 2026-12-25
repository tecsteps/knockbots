#!/bin/bash
# The living Neon Heights: bake without parked cars, plus light shares per sign, plus everything that moves.
#   live/make.sh WORK_DIR [bake options]      WORK_DIR/tex = textures as make.sh or an earlier run left them (after shrink.py)
# Result: live/out, laid out like out/: copy it to v2/assets/arenas/neon_heights and run v2/engine/tools/content.py neon_heights
#   LIFE_ONLY=1 live/make.sh WORK_DIR         only the last step again: lanes, signs, scripts (seconds, no Blender)
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"; bl="$here/../../../../tools/blender.sh"; work="$1"; shift; mkdir -p "$work/living"
[ -n "${LIFE_ONLY:-}" ] || "$bl" "$here/bake.py" "$work/tex" "$work/living" bake ${*:-spp=256 size=2048 probespp=512 reflspp=256}
python3 "$here/../pack.py" "$work/living" "$here/out"
python3 "$here/live.py" "$here/out" "$work/tex" "$work/living"
cd "$here/out"; mv neon_heights_live.glb neon_heights.glb; mv arena_live.json arena.json; rm -f neon_heights_share*.exr
