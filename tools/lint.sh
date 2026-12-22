#!/usr/bin/env bash
# Compiles every script on its own and fails on any error.
cd "$(dirname "$0")/.."
tools/godot.sh --headless --path game --import >/dev/null 2>&1
out=$(for f in $(find game/scripts tests -name '*.gd'); do tools/godot.sh --headless --path game --check-only -s "$PWD/$f" 2>&1 | grep -A1 -E 'SCRIPT ERROR|Parse Error|Compile Error' ; done)
[ -z "$out" ] && echo "lint: ok" || { echo "$out"; exit 1; }
