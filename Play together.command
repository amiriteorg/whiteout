#!/bin/bash
# Double-click on the Mac that hosts: opens the game, waits until you host, then shows friends without the app a link and a QR code.
cd "$(dirname "$0")" || exit 1
# Terminal can start with just the system path. Include user tools and both Homebrew locations.
export PATH="$PATH:$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin"
app=build/macos/Whiteout.app
if [ ! -d "$app" ] || [ ! -s build/macos/build.json ] || [ -n "$(find game -name .godot -prune -o -type f ! -name build.json -newer build/macos/build.json -print -quit)" ]; then echo "Building the game first. This takes a minute or two."; tools/build.sh macos || exit 1; fi
open "$app" || exit 1
printf '\nIn the game, tap "Host for friends".\nFriends with the app only need the room code. For friends without it, a link appears here.\n'
marker="$HOME/Library/Application Support/Godot/app_userdata/WHITEOUT/lan-room"
until [ -f "$marker" ] && lsof -nP -a -p "$(cut -d' ' -f1 "$marker")" -iTCP:9080 -sTCP:LISTEN >/dev/null 2>&1; do sleep 1; done
exec tools/play_together.sh
