#!/bin/bash
# Everything from the recordings to the files the game loads. usage: build.sh WORK_DIR   (about 3 GB of samples, one to two hours on a busy machine)
# WORK_DIR/venv needs: numpy scipy soundfile soxr numba pyloudnorm matplotlib
set -e; W=$(cd "$1" && pwd); T=$(cd "$(dirname "$0")" && pwd); PY="$W/venv/bin/python"; export KB_BANK="$W/bank"; cd "$W"
python3 -I "$T/fetch.py" samples; "$PY" "$T/bank.py" samples bank; "$PY" "$T/bank_lib.py" bank
python3 -I "$T/fetch_loops.py" samples; "$PY" -I "$T/bank_loops.py" samples bank      # takes of real players
"$PY" "$T/render.py" mix; "$PY" "$T/render.py" end --endings
rm -rf masters; "$PY" "$T/export.py" mix end masters; rm -rf "$T/../content"; mkdir -p "$T/../content"; mv masters/music masters/clips.json "$T/../content/"
node "$T/encode.mjs" masters/clips enc; "$PY" "$T/check.py" mix; "$PY" "$T/levels.py" mix neon_heights sunset_shrine ironworks earthrise lost_circuit menu select
