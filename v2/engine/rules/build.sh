#!/bin/zsh
# The rules of version 2: fight2.cpp -> web/gen/fight2.wasm, and out of the same source everything others read:
# src/gen/rules.h, web/gen/cases.json, ui/app/rules.js, audio/runtime/rules.js. Needs Homebrew llvm@22 and lld@22.
#   zsh rules/build.sh          builds all, compares 400 random fights of the wasm with the native program
#   zsh rules/build.sh check    writes nothing, says whether the files on disk are those of fight2.cpp
# After it: engine/build.sh (the picture engine reads rules.h). Version 1 keeps /fight.wasm; this file never touches it.
set -e; cd "$(dirname "$0")"; L=/opt/homebrew/opt/llvm@22/bin; [ -x $L/clang++ ] || L=/opt/homebrew/opt/llvm/bin
T=$(mktemp -d); trap 'rm -rf $T' EXIT; X=$(ls $L/wasm-ld /opt/homebrew/opt/lld*/bin/wasm-ld 2>/dev/null | head -1)
$L/clang++ -std=c++20 -w --target=wasm32 -O3 -nostdlib -ffreestanding -fno-exceptions -fno-rtti -c fight2.cpp -o $T/f.o
$X $T/f.o -o $T/fight2.wasm --no-entry --export=reset --export=step --export=state --export=rating --export=wavefront --export=soft --strip-all
clang++ -std=c++20 -O3 -w -ffp-contract=off hash.cpp -o $T/hash; A=$($T/hash 400); B=$(node hash.mjs $T/fight2.wasm 400); [ "$A" = "$B" ] || { echo "wasm and native program differ: $A $B"; exit 1; }
clang++ -std=c++20 -O2 -w -ffp-contract=off tables.cpp -o $T/tables; $T/tables h > $T/rules.h; $T/tables js > $T/rules.js; $T/tables cases > $T/cases.json
bad=0; put() { if [ "$1" = check ]; then cmp -s $2 $3 && return; echo "OLD: $3"; bad=1; else mkdir -p ${3:h}; cmp -s $2 $3 || cp $2 $3; fi }
put "$1" $T/fight2.wasm ../web/gen/fight2.wasm; put "$1" $T/rules.h ../src/gen/rules.h; put "$1" $T/cases.json ../web/gen/cases.json; put "$1" $T/rules.js ../../ui/app/rules.js; put "$1" $T/rules.js ../../audio/runtime/rules.js
[ $bad = 0 ] && echo "same: $A  $(shasum ../web/gen/fight2.wasm | cut -c1-40)"; exit $bad
