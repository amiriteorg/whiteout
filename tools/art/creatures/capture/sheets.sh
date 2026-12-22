#!/bin/bash
# Renders the contact sheets in docs/captures/creatures: side, three-quarter and back of everything, then the gaits as frames.
# sheets.sh [name ...]   Needs Godot (.toolchain) and ImageMagick.
set -euo pipefail
cd "$(dirname "$0")"
OUT="$(cd ../../../.. && pwd)/docs/captures/creatures"
mkdir -p "$OUT"
sheet() {	# name, columns, width of a tile, shots
	if [ -n "$WANT" ] && [[ " $WANT " != *" $1 "* ]]; then return; fi
	local t; t="$(mktemp -d)"
	python3 shots.py "$t" "$4" > "$t/log"
	if grep -qi "error\|warn" "$t/log"; then cat "$t/log"; exit 1; fi
	local f=()
	while IFS= read -r l; do if [ -f "$l" ]; then f+=("$l"); fi; done < "$t/log"
	local c=() i
	for ((i = 0; i < ${#f[@]}; i += $2)); do c+=("(" "${f[@]:i:$2}" -resize "$3x" +append ")"); done
	magick "${c[@]}" -append "$t/sheet.png"
	magick "$t/sheet.png" -sampling-factor 4:2:0 -define jpeg:extent=380kb "$OUT/$1.jpg"
	rm -rf "$t"
	echo "$OUT/$1.jpg"
}
WANT="$*"
sheet mounts 2 1000 "views:elk:idle,views:owl:perch,ride:elk:run:.2,ride:owl:soar"
sheet hunters 1 1500 "views:ribbon_fox:idle,views:lynx:crouch,views:spirit_wolf:idle"
sheet giants 1 1500 "views:guardian:stand,views:branchwalker:stand,views:serpent:swim,gait:serpent:breach:side:5"
sheet lights 1 1500 "views:manta:glide:.2,views:wisp:drift:0:dusk,views:moth"
sheet wildlife 2 1050 "views:musk_ox:idle,views:ptarmigan:idle,views:reindeer:idle,views:reindeer_cow:idle,views:fox:idle,views:hare:idle"
sheet gaits_mystical 1 1600 "gait:elk:walk:side,gait:elk:run:side,gait:owl:fly:fq,gait:ribbon_fox:run:side,gait:lynx:prowl:side,gait:spirit_wolf:run:side,gait:guardian:walk:side,gait:branchwalker:walk:side"
sheet gaits_wildlife 1 1600 "gait:musk_ox:walk:side,gait:musk_ox:run:side,gait:reindeer:walk:side,gait:reindeer_cow:run:side,gait:fox:walk:side,gait:fox:run:side,gait:hare:run:side,gait:ptarmigan:takeoff:fq"
