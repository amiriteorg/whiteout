#!/bin/bash
# Rebuilds the places and relics from nothing, renders the icons, writes the manifest, then checks the result.
#   build.sh [name,name]     only these;  "" --check: build everything twice and compare
# BLENDER overrides the binary, JOBS the number of Blender processes (2: the machine is shared).
set -euo pipefail
cd "$(dirname "$0")"
export BLENDER="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}" PYTHONDONTWRITEBYTECODE=1
ROOT="$(cd ../../.. && pwd)"
export OUT="$ROOT/game/assets/models"
mkdir -p "$OUT/places" "$OUT/relics"
NOTES="$(mktemp -d)"
export NOTES
NAMES="${1:-$(python3 -c 'import spec; print(",".join(spec.everything()))')}"
batch() {
	local log; log="$(mktemp "$NOTES/log.XXXX")"
	"$BLENDER" -b --factory-startup --python-exit-code 1 -P build.py -- --out "$OUT" --info "$NOTES" --only "$1" > "$log" 2>&1 || { tail -30 "$log"; return 1; }
	grep "^built" "$log"
}
once() {
	local pids=() list
	while read -r list; do batch "$list" & pids+=($!); done < <(echo "$NAMES" | tr ',' '\n' | awk -v n="${JOBS:-2}" '{a[NR%n]=a[NR%n] (a[NR%n]?",":"") $0} END {for (i in a) print a[i]}')
	for p in "${pids[@]}"; do wait "$p"; done
}
sum() { find "$OUT/places" "$OUT/relics" -name '*.glb' 2>/dev/null | sort | xargs cat | shasum -a 256; }
once
if [ "${2:-}" = "--check" ]; then
	A="$(sum)"; once > /dev/null; B="$(sum)"
	[ "$A" = "$B" ] && echo "deterministic: two builds gave identical files" || { echo "NOT deterministic"; exit 1; }
fi
python3 capture/icons.py "$NAMES"
python3 manifest.py "$NOTES"
python3 check.py
