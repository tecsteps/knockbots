# Engine: build, run, test

```
./build.sh              cooker, texture transcoder, release engine   (-O3)
./build.sh dev          engine with assertions, builds in seconds
tools/assets.sh DIR     placeholder arena and fighter: Blender bake + cook (append "all quick" for a draft)
tools/content.py        cook everything in ../assets and write the manifest
node tools/serve.mjs    http://127.0.0.1:8123/fight/volt/ronin/testbay
node test/run.mjs       full test run, pictures in build/shots
node test/shot.mjs a.png volt/ronin/testbay shot=140 view=shadow
node test/burst.mjs     GPU cost per tier under continuous load (contended)
node test/life.mjs DIR volt/titan/neon_heights step=1 count=20     the living arena over time
node test/lifecost.mjs  what ambient life costs
node test/wgsl.mjs      compile all shaders in Chrome and print messages
```

Needs `~/emsdk` (Emscripten 6.0.10), clang, Python 3, Node 22 with Playwright installed globally, Chrome, and Blender 5.2 for bakes.
Keys: arrows or WASD, J jab, K kick, L throw, I special, Space guard, P pause, ` statistics.

Architecture: [DESIGN.md](DESIGN.md). Third-party sources: [third_party/README.md](third_party/README.md).
