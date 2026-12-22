#!/usr/bin/env bash
# run_play.sh OUT [play.gd options]: stages play captures, then makes contact sheets of whatever was shot.
cd "$(dirname "$0")/../.."
out=$1; shift; mkdir -p "$out"; rm -f "$out"/play_*.png "$out"/sheet_*.png
perl -e 'alarm 150; exec @ARGV' .toolchain/Godot.app/Contents/MacOS/Godot --path "${GAME:-game}" --resolution "${SIZE:-1280x720}" -s "$PWD/tools/capture/play.gd" -- --solo --out="$out" "$@" 2>&1 | grep -v '^$' | tee "$out/log.txt" | grep -E 'ERROR|FAIL|WARN|fps|nowhere' 
shots=($(ls -tr "$out"/play_*.png)); n=0
for ((i = 0; i < ${#shots[@]}; i += 4)); do
	a=("${shots[@]:i:4}"); while [ ${#a[@]} -lt 4 ]; do a+=("${a[0]}"); done
	tools/capture/sheet.sh "$out/sheet_$n.png" "${a[@]}"; n=$((n + 1))
done
