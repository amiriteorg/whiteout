#!/bin/bash
# Contact sheets of every new clip from the shipped GLBs: docs/captures/adventure/enemies-*.jpg, each under 400 kB. sheets.sh [name ..]
set -euo pipefail
cd "$(dirname "$0")"
OUT="$(cd ../../../.. && pwd)/docs/captures/adventure"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
mkdir -p "$OUT"
sheet() {
	local n="$1"; shift
	python3 shots.py "$TMP/$n.png" "$@"
	for q in 84 76 68 58 48; do
		magick "$TMP/$n.png" -resize '1800x>' -quality $q "$OUT/enemies-$n.jpg"
		[ "$(stat -f %z "$OUT/enemies-$n.jpg")" -lt 400000 ] && break
	done
	ls -l "$OUT/enemies-$n.jpg" | awk '{print $5, $9}'
}
for w in ${*:-sentinel warden shards drifter first night}; do
	case "$w" in
	sentinel)
		sheet sentinel-moves views:sentinel:search:1.9 sentinel:stalk+chase:side:8 sentinel:stalk:front:8 sentinel:search+listen:front:8 sentinel:wake+stagger:fq:8 sentinel:knockdown+get_up:side:8 sentinel:sidestep_l+sidestep_r:front:8
		sheet sentinel-attacks sentinel:cut_a+cut_b+lunge:side:10 sentinel:cut_a+cut_b+lunge:fq:10 ;;
	warden)
		sheet warden-moves views:warden:search:2.4 warden:stalk+chase:side:8 warden:stalk:front:8 warden:search+listen:front:8 warden:wake+stagger:fq:8 warden:knockdown+get_up:side:8 warden:sidestep_l+sidestep_r:front:8
		sheet warden-attacks warden:fan+ground_slam+horn:side:10 warden:fan+ground_slam+horn:fq:10 ;;
	drifter) sheet drifter views:drifter:hover drifter:hover+drift:side:8 drifter:circle_l+circle_r:side:8 drifter:hover+circle_l:front:8 drifter:dive+grab+stagger:side:8 drifter:dive:front:8 drifter:scatter+gather:fq:8 ;;
	first)
		sheet first-moves views:first:listen views:first:stand first:listen+turn:fq:8 first:stand_up:fq:16 first:walk:side:8 first:walk+stand:front:8 first:kneel+still+shatter:fq:10 first:kneel+shatter:side:10
		sheet first-attacks first:sweep+ring+call+cast+stagger:side:8 first:sweep+ring+call+cast+stagger:fq:8
		sheet first-far far:first:loom:200:dusk:50 far:first:loom:200:night:50 views:first:loom views:shards_first views:shards_first@apart views:shards_first@inside ;;
	night)
		sheet night sentinel:stalk+chase:fq:5:night warden:chase+fan:fq:5:night drifter:hover+drift:fq:5:night first:turn+walk:fq:5:night --dist 25 ;;
	shards) sheet shards views:shards_still views:shards_still@apart views:shards_still@inside views:shards_warden views:shards_warden@apart views:shards_warden@inside ;;
	esac
done
