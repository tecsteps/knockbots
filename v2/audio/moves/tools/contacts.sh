#!/bin/sh
# Writes runtime/falls.js: plays every fall and get-up of all ten robots with the engine's own clips and bodies (native, no browser, 5 s) and notes what meets the floor.
set -e
here=$(cd "$(dirname "$0")" && pwd); tmp=$(mktemp -d); cd "$here/../../../engine"; T=third_party
clang++ -std=c++20 -O2 -w -c rules/fight2.cpp -o "$tmp/fight.o"
clang++ -std=c++20 -O2 -w -Isrc -isystem$T -isystem$T/meshoptimizer/src -DGLM_ENABLE_EXPERIMENTAL "$here/contacts.cc" src/anim/director.cpp src/anim/rig.cpp src/anim/clips.cpp src/fight/match.cpp \
  $T/meshoptimizer/src/vertexcodec.cpp $T/meshoptimizer/src/indexcodec.cpp $T/meshoptimizer/src/vertexfilter.cpp $T/meshoptimizer/src/allocator.cpp "$tmp/fight.o" -o "$tmp/contacts"
"$tmp/contacts" > "$tmp/falls.json"; node "$here/contacts.mjs" "$tmp/falls.json" "${1:-$here/../../runtime/falls.js}"; rm -r "$tmp"
