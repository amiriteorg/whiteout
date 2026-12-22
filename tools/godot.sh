#!/usr/bin/env bash
# The pinned engine. Usage: tools/godot.sh [godot args]
exec "$(dirname "$0")/../.toolchain/Godot.app/Contents/MacOS/Godot" "$@"
