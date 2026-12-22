#!/usr/bin/env bash
# Installs the pinned Godot editor and export templates into .toolchain/ (macOS arm64). Nothing system-wide.
set -euo pipefail
cd "$(dirname "$0")/.."
source tools/toolchain.env
base="https://github.com/godotengine/godot-builds/releases/download/${GODOT_VERSION}"
editor="Godot_v${GODOT_VERSION}_macos.arm64.zip"
tpz="Godot_v${GODOT_VERSION}_export_templates.tpz"
mkdir -p .toolchain/dl && cd .toolchain/dl
for f in "$editor" "$tpz"; do [ -f "$f" ] || curl -fSL --retry 3 -O "$base/$f"; done
shasum -a 512 -c - <<SUMS
${GODOT_EDITOR_SHA512}  ${editor}
${GODOT_TEMPLATES_SHA512}  ${tpz}
SUMS
cd ..
rm -rf Godot.app && unzip -q "dl/$editor" -d .
touch ._sc_   # self-contained mode: editor settings and templates live in .toolchain/editor_data
dest="editor_data/export_templates/${GODOT_TEMPLATE_DIR}"
mkdir -p "$dest"
unzip -q -o -j "dl/$tpz" templates/version.txt templates/web_nothreads_release.zip templates/web_nothreads_debug.zip \
  templates/linux_release.x86_64 templates/linux_release.arm64 templates/ios.zip templates/macos.zip -d "$dest"
[ "$(cat "$dest/version.txt")" = "$GODOT_TEMPLATE_DIR" ] || { echo "template version mismatch" >&2; exit 1; }
Godot.app/Contents/MacOS/Godot --version
