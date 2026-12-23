#!/bin/bash
# Rebuilds every creature from nothing, writes the manifest, then checks the result.
# build.sh [name,name] limits the build; BLENDER overrides the binary. The ordinary wildlife lives next door:
# tools/art/characters/build.sh reindeer,reindeer_cow,fox,hare. `build.sh all` rebuilds and checks both.
set -euo pipefail
cd "$(dirname "$0")"
BLENDER="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
OUT="$(cd ../../.. && pwd)/game/assets/models"
ALL="$(sed -n 's/^CREATURES = "\(.*\)".split()/\1/p' beasts/registry.py | tr ' ' ',')"
NAMES="${1:-$ALL}"
WILD=""
if [ "$NAMES" = all ]; then NAMES="$ALL"; WILD=1; fi
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
mkdir -p "$OUT/creatures"
export BLENDER OUT TMP PYTHONDONTWRITEBYTECODE=1
echo "$NAMES" | tr ',' '\n' | xargs -P "${JOBS:-6}" -I{} bash -c \
	'"$BLENDER" -b --python-exit-code 1 -P build.py -- --out "$OUT" --info "$TMP" --only {} > "$TMP/{}.log" 2>&1 || { cat "$TMP/{}.log"; exit 255; }; grep "^built" "$TMP/{}.log"'
"$BLENDER" -b --python-exit-code 1 -P ../soften.py -- "$OUT"/creatures/*.glb | grep -c "^softened"  # figure.gdshader needs rounded normals
python3 manifest.py "$TMP"
if [ -n "$WILD" ]; then ../characters/build.sh reindeer,reindeer_cow,fox,hare; fi
python3 check.py
