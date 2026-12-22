#!/bin/bash
# Usage: capture.sh <out dir> [godot user args...]   e.g. capture.sh docs/captures/world shots=opening
# Copies the assets into a throwaway Godot project (never touches game/) and renders with the Compatibility renderer.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; ROOT="$(cd "$HERE/../../.." && pwd)"
GODOT="${GODOT:-$ROOT/.toolchain/Godot.app/Contents/MacOS/Godot}"
OUT="$(mkdir -p "$1" && cd "$1" && pwd)"; shift
P="${CAPTURE_PROJECT:-$(mktemp -d)}"
mkdir -p "$P/assets/models"
cp "$HERE/project.godot" "$HERE/capture.gd" "$P/"; cp "$HERE/${SHOTS:-shots.json}" "$P/shots.json"
rsync -a --include='*.glb' --exclude='*' "$ROOT/game/assets/models/" "$P/assets/models/"
rsync -a --exclude='*.import' --exclude='*.uid' "$ROOT/game/assets/materials/" "$P/assets/materials/"
cp "$ROOT/game/public_content/world_metadata/valley_layout.json" "$P/"
"$GODOT" --headless --path "$P" --import >"$P/import.log" 2>&1 || { cat "$P/import.log"; exit 1; }
grep -E "ERROR|SHADER" "$P/import.log" || true
"$GODOT" --path "$P" --rendering-method gl_compatibility --resolution 1280x720 --script res://capture.gd -- "out=$OUT" "$@" 2>&1 | grep -E "^SHOT|SCRIPT ERROR|SHADER ERROR|res://" || true
