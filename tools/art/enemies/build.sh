#!/bin/bash
# Rebuilds every enemy from nothing, writes the manifest, then checks the result.
# build.sh [name,name] limits the build; BLENDER overrides the binary. sentinel and warden are people and are written, listed and first
# checked by tools/art/characters/build.sh; their hunting clips live here, in foes/standing.py.
set -euo pipefail
cd "$(dirname "$0")"
BLENDER="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
OUT="$(cd ../../.. && pwd)/game/assets/models"
OWN="$(sed -n 's/^ENEMIES = "\(.*\)".split()/\1/p' foes/registry.py | tr ' ' ',')"
NAMES=",${1:-sentinel,warden,$OWN},"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
mkdir -p "$OUT/enemies"
export BLENDER OUT TMP PYTHONDONTWRITEBYTECODE=1
PEOPLE="$(echo "$NAMES" | tr ',' '\n' | grep -E '^(sentinel|warden)$' | paste -sd, - || true)"
REST="$(echo "$NAMES" | tr ',' '\n' | grep -v '^$' | grep -vE '^(sentinel|warden)$' || true)"
if [ -n "$PEOPLE" ]; then ../characters/build.sh "$PEOPLE"; fi
case "$PEOPLE" in *sentinel*)  # its skeleton and clips come from the line above, its body from here
	"$BLENDER" --background --factory-startup --python-exit-code 1 --python ../listener/build.py -- "$OUT/characters/sentinel.glb" "$TMP/sentinel.glb" | grep "^STILL"
	mv "$TMP/sentinel.glb" "$OUT/characters/sentinel.glb" ;;
esac
if [ -n "$REST" ]; then
	echo "$REST" | xargs -P "${JOBS:-5}" -I{} bash -c \
		'"$BLENDER" -b --python-exit-code 1 -P build.py -- --out "$OUT" --info "$TMP" --only {} > "$TMP/{}.log" 2>&1 || { cat "$TMP/{}.log"; exit 255; }; grep "^built" "$TMP/{}.log"'
	python3 manifest.py "$TMP"
fi
python3 check.py
