#!/bin/bash
# Cook a finished bake with a private copy of the engine and take pictures with it.
#   cook.sh OUT_DIR ENGINE_COPY [--fast]        ENGINE_COPY = copy of v2/engine (repo layout: <copy>/v2/engine, <copy>/fight.wasm)
# Release cook (what ships): the engine default codec, xuastc6, at quality 60
set -euo pipefail
out="$1"; eng="$2/v2/engine"; shift 2
opt=(--mode xuastc6 --quality 60); [ "${1:-}" = "--fast" ] && opt=(--fast)
cd "$eng"
a=assets/arenas
rm -f "$a"/neon_heights.kbe; [ -n "${ENV_ONLY:-}" ] || rm -f "$a"/neon_heights*
[ -n "${ENV_ONLY:-}" ] || build/kbcook model "$out/neon_heights.glb" $a/neon_heights.kbm "${opt[@]}" | tail -1
[ -f "$out/arena.json" ] && build/kbcook env "$out/arena.json" $a/neon_heights.kbe "${opt[@]}" --force | tail -1
python3 - <<'PY'
import json
m = json.load(open('assets/manifest.json'))
m['arenas']['neon_heights'] = 'arenas/neon_heights.kbe'
json.dump(m, open('assets/manifest.json', 'w'), indent=1)
PY
