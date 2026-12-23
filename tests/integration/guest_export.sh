#!/usr/bin/env bash
# Export a separate Mac release with a driver for the host's UI. Leave all shipping packages alone.
set -euo pipefail
cd "$(dirname "$0")/../.."
out=${1:?pass an empty temporary directory}
mkdir "$out/game"
cp -R game/{assets,public_content,scripts,scenes,icon.*,project.godot,export_presets.cfg} "$out/game/"
mkdir "$out/game/hosting"
cp server_content/cases/*.json "$out/game/hosting/"
cp tests/integration/guest_host.gd "$out/game/driver.gd"
sed -i '' 's|res://scripts/core/main.gd|res://driver.gd|' "$out/game/scenes/main.tscn"
tools/godot.sh --headless --path "$out/game" --import
tools/godot.sh --headless --path "$out/game" --export-release macOS "$out/Whiteout.zip"
unzip -qo "$out/Whiteout.zip" -d "$out"
codesign --verify --deep --strict "$out/Whiteout.app"
