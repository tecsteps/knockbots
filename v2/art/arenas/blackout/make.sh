#!/bin/bash
# From scripts to the finished arena in v2/assets/arenas/blackout. Needs python3 (numpy) and Blender.
#   make.sh WORK_DIR [draft]      afterwards: v2/engine/tools/content.py blackout
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"; v2="$here/../../.."; work="$1"; shift; mkdir -p "$work"
export PYTHONDONTWRITEBYTECODE=1
"$v2/tools/blender.sh" "$here/build.py" "$work" "$@"
out="${OUT:-$v2/assets/arenas/blackout}"; mkdir -p "$out"
python3 "$here/life.py" "$work" "$out"
cp "$work/arena.json" "$work/blackout_sh.bin" "$out/"
for f in $(python3 -c "import json;print(*[r.get('file') for r in json.load(open('$work/arena.json')).get('reflections',[])])"); do cp "$work/$f" "$out/"; done
