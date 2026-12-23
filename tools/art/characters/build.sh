#!/bin/bash
# Rebuilds every person, animal, wing and weapon from nothing, writes the manifest, then checks the result.
# build.sh [name,name] limits the build; BLENDER overrides the binary.
set -euo pipefail
cd "$(dirname "$0")"
BLENDER="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
OUT="$(cd ../../.. && pwd)/game/assets/models"
ALL=scout,tracker,freya,courier,ranger,mira,ivar,runa,soren,aksel,orm,edda,tor,sentinel,warden,wings,wings_crystal,wings_owl,wings_raven,wings_moth,wings_aurora,launcher,longbow_rifle,short_bow,arrow,crossbow,bolt,frost_staff,axe,shield,bell_mace,short_sword,lamp_staff,lantern,chest,reindeer,reindeer_cow,fox,wolf,hare,raven,eagle
NAMES="${1:-$ALL}"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
if [ "$NAMES" = "$ALL" ]; then
	rm -f "$OUT"/characters/*.glb "$OUT"/wildlife/*.glb
fi
export BLENDER OUT TMP PYTHONDONTWRITEBYTECODE=1
echo "$NAMES" | tr ',' '\n' | xargs -P "${JOBS:-6}" -I{} bash -c \
	'"$BLENDER" -b --python-exit-code 1 -P build.py -- --out "$OUT" --info "$TMP" --only {} > "$TMP/{}.log" 2>&1 || { cat "$TMP/{}.log"; exit 255; }; grep "^built" "$TMP/{}.log"'
# Round the normals for figure.gdshader. The system Python has no numpy; Blender's has.
# A person who has face shapes was rounded before they were put on, and must not be rounded again.
"$BLENDER" -b --python-exit-code 1 -P ../soften.py -- $(grep -La targetNames "$OUT"/characters/*.glb "$OUT"/wildlife/*.glb) | grep -c "^softened"
# Blink and mouth for those with a face of their own; whoever has them already is left alone.
"$BLENDER" -b --python-exit-code 1 -P faces.py -- "$OUT"/characters/*.glb > "$TMP/faces.log" 2>&1 || { cat "$TMP/faces.log"; exit 1; }
grep "^shapes\|^mouth" "$TMP/faces.log" || true
python3 manifest.py "$TMP"
python3 check.py
