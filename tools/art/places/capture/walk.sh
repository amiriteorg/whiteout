#!/bin/bash
# Walks the shipped places with the game's own motor. walk.sh [name,name]; the exit code is the verdict.
cd "$(dirname "$0")/../../../.." || exit 1
LOG="$(mktemp)"
tools/godot.sh --headless --fixed-fps 60 --path game --script "$PWD/tools/art/places/capture/walk.gd" -- "${1:-}" > "$LOG" 2>&1
CODE=$?
grep -E "^  (ok|FAIL)|^PASSED|^FAILED|SCRIPT ERROR|Parse Error|cannot read|has no" "$LOG"
exit $CODE
