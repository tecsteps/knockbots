#!/bin/bash
# Builds and runs victory_test.cc against the cooked packs.
set -e; cd "$(dirname "$0")/../.."; mkdir -p build/test; TP=third_party; M=$TP/meshoptimizer/src
clang++ -std=c++20 -O1 -w -Isrc -isystem$TP -isystem$M -DGLM_ENABLE_EXPERIMENTAL src/anim/victory_test.cc src/anim/clips.cpp $M/vertexcodec.cpp $M/vertexfilter.cpp $M/allocator.cpp -o build/test/victory
build/test/victory assets/fighters/clips/victory.txt
