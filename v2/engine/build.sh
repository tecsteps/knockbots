#!/bin/bash
# Builds everything in v2/engine.
#   build.sh            release engine + transcoder + cooker (cooker only when missing or changed)
#   build.sh dev        fast engine build with assertions and names
#   build.sh cook       only the native asset cooker (build/kbcook)
# Output: build/ (tools, objects) and web/gen (kb.js, kb.wasm, basis.js, basis.wasm).
set -euo pipefail
cd "$(dirname "$0")"
exec /usr/bin/env python3 tools/build.py "$@"
