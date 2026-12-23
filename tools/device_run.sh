#!/usr/bin/env bash
# tools/device_run.sh SECONDS OUT UDID...: installs the built iOS app, lets the bot play, and brings back numbers and pictures.
# ARGS="--host --touch" replaces what the app is started with.
set -euo pipefail
cd "$(dirname "$0")/.."
seconds=$1 out=$2; shift 2
app=build/ios/derived/Build/Products/Release-iphoneos/Whiteout.app
id=org.amirite.whiteout
for d in "$@"; do (
	mkdir -p "$out/$d"
	# Somebody may be playing. Installing or launching would throw them out of their game.
	if [ -z "${FORCE:-}" ] && xcrun devicectl device info processes --device "$d" 2>/dev/null | grep -q Whiteout.app; then
		echo "$d: the game is open there; close it, or set FORCE=1"; exit 1
	fi
	xcrun devicectl device install app --device "$d" "$app" >"$out/$d/install.log" 2>&1 || { tail -5 "$out/$d/install.log"; exit 1; }
	# The first -- ends devicectl's own options, the second one Godot's.
	# shellcheck disable=SC2086
	timeout "$seconds" xcrun devicectl device process launch --console --terminate-existing --device "$d" $id -- -- ${ARGS:---solo --bot} --keep-perf >"$out/$d/console.log" 2>&1 || true
	xcrun devicectl device copy from --device "$d" --domain-type appDataContainer --domain-identifier $id --source Documents --destination "$out/$d/" >"$out/$d/copy.log" 2>&1 || tail -5 "$out/$d/copy.log"
) & done
wait
