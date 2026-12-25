#!/bin/zsh
# Everything from the library to the review folder: make.sh SCRATCH_DIR [clips] [check] [pack] [render] [bench]   (no step named = all)
# PY = python with numpy, scipy, soundfile, matplotlib. The arenas' recorded rooms come from ../../world when that track has
# them and serve the review only; dist holds impacts alone.
set -e; export PYTHONDONTWRITEBYTECODE=1; H=${0:A:h}; I=$H/..; A=$H/../../..; W=$A/design/world/content; mkdir -p $1; S=${1:A}; shift; PY=${PY:-python3};
steps=(${@:-clips check pack render bench}); steps=(${(s: :)steps}); do_() { (( ${steps[(Ie)$1]} )) }
if do_ clips; then rm -rf $I/content/clips.new; $PY $H/build.py $I/content/clips.new; rm -rf $I/content/clips; mv $I/content/clips.new $I/content/clips; mv $I/content/clips/sources.json $S/sources.raw.json; $PY $H/credits.py $S/sources.raw.json $I/sources.json; fi
if do_ check; then $PY $H/check.py $I/content/clips > $S/check.txt || { tail -30 $S/check.txt; exit 1 }; tail -1 $S/check.txt; fi
if do_ pack; then
  $PY $H/defs.py; node $A/runtime/tools/pack.mjs $I/content $S/pack | tee $S/pack.txt; rm -rf $I/dist; mkdir -p $I/dist; cp -R $S/pack/content.json $S/pack/packs $I/dist/
  rm -rf $S/room; mkdir -p $S/room/ir; cp -R $I/content $S/room/content; rm -rf $S/room/content/clips; [[ -d $W/clips/world/ir ]] && { mkdir -p $S/room/ir/world; cp -R $W/clips/world/ir $S/room/ir/world/ir; $PY $H/rooms.py $S/room/content $W; }
  node $A/runtime/tools/pack.mjs $S/room/content $S/roompack --clips $I/content/clips --clips $S/room/ir > /dev/null
fi
if do_ render; then rm -rf $S/rend; node $H/render.mjs --content $S/roompack --out $S/rend --v1; $PY $H/sheets.py $S/rend $I/review > $S/metrics.txt; $PY $H/heard.py $S/rend > $S/heard.txt || true; tail -20 $S/heard.txt; fi
if do_ bench; then for f in brawl:volt,titan:ironworks brawl:ronin,frost:sunset_shrine moves:halo,brass:earthrise; do p=(${(s.:.)f}); node $A/test/bench.mjs --content $S/roompack --fight fights/$p[1].json --fighters $p[2] --arena $p[3] --out $S/bench-${p[3]} > $S/bench-${p[3]}.txt || true; tail -1 $S/bench-${p[3]}.txt; done; fi
