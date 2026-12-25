#!/bin/bash
# Run Blender headless with at most two concurrent processes on this computer.
#
#   v2/tools/blender.sh script.py [args...]          script gets args via kit.args()
#   v2/tools/blender.sh scene.blend script.py [...]  open a .blend first
#   v2/tools/blender.sh --status                     who holds the slots
#
# The slot is a kernel flock held by the Blender process itself (this wrapper
# execs into Blender with the lock file open). The kernel drops it when that pid
# dies, however it dies, so a stale lock cannot exist. The pid text in the slot
# file is information only.
#
# Env: KB_LOCK_DIR, KB_BLENDER_SLOTS (default 2), KB_BLENDER_WAIT seconds
# (default 0 = wait forever), KB_BLENDER (binary).
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export KB_ART="$(cd "$here/.." && pwd)/art"
export KB_LOCK_DIR="${KB_LOCK_DIR:-${TMPDIR:-/tmp}/knockbots-blender-locks}"
export KB_BLENDER="${KB_BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
mkdir -p "$KB_LOCK_DIR"
exec /usr/bin/env python3 "$here/blender_slot.py" "$@"
