#!/bin/bash
# From scripts to the finished arena in v2/assets/arenas/sunset_shrine. Needs python3 (numpy, scipy, Pillow) and Blender.
#   make.sh WORK_DIR [draft]      afterwards: v2/engine/tools/content.py sunset_shrine.   OUT=dir writes elsewhere, TEXTURES=no keeps the pictures
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"; v2="$(cd "$here/../../.." && pwd)"; work="$1"; shift; mkdir -p "$work/textures"
export PYTHONDONTWRITEBYTECODE=1
[ "${TEXTURES:-yes}" = no ] || python3 "$here/maps.py" "$work/textures" "$@"
"$v2/tools/blender.sh" "$here/build.py" "$work" "$@"
out="${OUT:-$v2/assets/arenas/sunset_shrine}"; mkdir -p "$out"
python3 "$here/life.py" "$work" "$out"
python3 - "$work" "$out" <<'P'
import json, os, shutil, sys
w, o = sys.argv[1:]; d = json.load(open(f'{w}/arena.json')); f = [d.get('probes', {}).get('file')] + [r.get('file') for r in d.get('reflections', [])] + d.get('lightmaps', []) + d.get('keymasks', [])
for n in ['arena.json'] + [x for x in f if x]: shutil.copy(f'{w}/{n}', o)
P
