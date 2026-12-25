#!/bin/bash
# Renders the review sheets from export/ (needs tools/engine.sh WORKDIR/eng for the engine scenes). No Blender.
#   v2/art/anim/review.sh WORKDIR [sheet number ...]
set -euo pipefail
cd "$(dirname "$0")"; W="${1:?work directory}"; shift; export KB_ANIM_WORK="$W" KB_SCENES="$W/eng/scenes.bin"; mkdir -p review
python3 tools/review.py cells "$W/cells" "$@"
python3 tools/review.py sheets "$W/cells" review "$@"
