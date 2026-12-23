#!/bin/bash
# Rebuilds every world asset from nothing, writes the manifest and runs the checks.
#   tools/art/build.sh              full rebuild
#   tools/art/build.sh --check      also prove determinism: build twice and compare hashes
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; ROOT="$(cd "$HERE/../.." && pwd)"
BLENDER="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
once() {
  # only files this pipeline owns are removed; other owners also write to game/assets
  python3 "$HERE/manifest_clean.py"
  local log; log="$(mktemp)"
  if ! "$BLENDER" -b --factory-startup --python-exit-code 1 -P "$HERE/build_all.py" > "$log" 2>&1; then
    grep -A20 Traceback "$log"; tail -5 "$log"; echo "Blender build failed"; exit 1
  fi
  grep -E "^terrain|^ice|^outer|^scatter|^drifts|^floes|^viaduct" "$log"; rm -f "$log"
  python3 "$HERE/manifest.py"
}
once
if [ "${1:-}" = "--check" ]; then
  A="$(shasum -a 256 "$ROOT/game/assets/MANIFEST.json")"; once; B="$(shasum -a 256 "$ROOT/game/assets/MANIFEST.json")"
  [ "$A" = "$B" ] && echo "deterministic: two builds gave identical manifests" || { echo "NOT deterministic"; exit 1; }
fi
python3 "$HERE/check_assets.py"
