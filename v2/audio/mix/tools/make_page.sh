#!/bin/bash
# Everything on the listening page and the showcase, from the shipped sounds: make_page.sh WORK_DIR   (about 20 minutes on a busy machine)
# Needs Google Chrome, ffmpeg, node with a global Playwright, and a Python with numpy scipy soundfile (PY=...).
set -e; W=$(mkdir -p "$1" && cd "$1" && pwd); T=$(cd "$(dirname "$0")" && pwd); A="$T/../.."; PY=${PY:-python3}; D="$T/../dist"
"$PY" "$T/make_clips.py"; node "$T/build.mjs"; "$PY" "$T/licences.py" --write; node --test "$T/shipped.test.mjs"
node "$T/render.mjs" "$W/fights" --v1 --stems --dry; "$PY" -I "$T/measure.py" "$W/fights" --json "$W/measured.json"
node "$A/design/machines/tools/render.mjs" --content "$D" --out "$W/items/robots" --scenes demo,strikes,faults,power
node "$A/design/impacts/tools/render.mjs" --content "$D" --out "$W/items/hits" --v1
node "$A/design/world/render.mjs" "$D" "$W/items/world" arenas round ui v1
mkdir -p "$W/items/music_v1"; node "$A/design/music/tools/render_v1.mjs" "$W/items/music_v1" 60; cp "$W/items/music_v1/v1_menu.wav" "$W/items/music_v1/v1_select.wav"
"$PY" "$T/showcase.py" "$W/fights"; "$PY" "$T/make_page.py" "$W/fights" "$W/items"
