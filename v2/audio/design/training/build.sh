#!/bin/bash
# Builds everything from the recordings to the preview.   usage: build.sh WORK_DIR [first step: fetch|bank|render|encode|preview]
# Needs python3 with numpy scipy soundfile soxr numba pyloudnorm (PY=...), ffmpeg with libopus, node; the preview also needs Chrome and playwright.
set -e; me=$(cd "$(dirname "$0")" && pwd); mkdir -p "$1/bank"; w=$(cd "$1" && pwd); PY=${PY:-python3}; T=$me/tools; export PYTHONDONTWRITEBYTECODE=1 KB_BANK=$w/bank NUMBA_CACHE_DIR=$w/numba
all="fetch bank render encode preview"; case " $all " in *" ${2:-fetch} "*) ;; *) echo "steps: $all"; exit 1;; esac; on=
for s in $all; do [ "$s" = "${2:-fetch}" ] && on=1; [ -z "$on" ] && continue; echo "== $s"
  case $s in
    fetch) "$PY" "$T/fetch.py" "$w/samples"; "$PY" "$T/sources_lib.py";;
    bank) "$PY" "$T/bank.py" "$w/samples" "$w/bank"; "$PY" "$T/bank_lib.py" "$w/bank";;
    render) "$PY" "$T/render.py" "$w/render";;
    encode) "$PY" "$T/export.py" "$w/render" "$w/pack"; node "$T/encode.mjs" "$w/pack"; node "$me/player/test.mjs";;
    preview) node "$T/scene.mjs" "$me/player/scene.json" "$w/preview.wav" 124; ffmpeg -v error -y -i "$w/preview.wav" -af alimiter=limit=0.89:level=false -c:a libmp3lame -b:a 192k "$me/preview.mp3";;
  esac
done
