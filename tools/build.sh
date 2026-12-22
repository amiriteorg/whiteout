#!/usr/bin/env bash
# tools/build.sh web|macos: release export into build/, then the checks a public package has to pass.
set -euo pipefail
cd "$(dirname "$0")/.."
target=${1:?usage: tools/build.sh web|macos}
game=${GAME:-game}
out=build/$target; mkdir -p "$out"; touch build/.gdignore
tools/godot.sh --headless --path "$game" --import >/dev/null 2>&1
case $target in
web)
	rm -f "$out"/index.*
	tools/godot.sh --headless --path "$game" --export-release Web "$PWD/$out/index.html" 2>&1 | grep -E 'ERROR|WARNING: .*export' && exit 1
	python3 -I tools/audit_package.py "$out/index.pck"
	for f in "$out"/index.{html,js,wasm,pck}; do gzip -9 -k -f "$f"; brotli -q 11 -k -f "$f"; done
	python3 -I - "$out" <<'PY'
import os, sys
d = sys.argv[1]; rows = []
for n in ("index.html", "index.js", "index.wasm", "index.pck"):
    p = os.path.join(d, n); rows.append([n] + [os.path.getsize(p + e) for e in ("", ".gz", ".br")])
rows.append(["total"] + [sum(r[i] for r in rows) for i in (1, 2, 3)])
print(f"{'':12}{'raw':>10}{'gzip':>10}{'brotli':>10}  MB")
for r in rows: print(f"{r[0]:12}" + "".join(f"{v/1e6:10.2f}" for v in r[1:]))
PY
	;;
macos)
	rm -rf "$out/Whiteout.zip" "$out/Whiteout.app"
	tools/godot.sh --headless --path "$game" --export-release macOS "$PWD/$out/Whiteout.zip" 2>&1 | grep -E 'ERROR' && exit 1
	(cd "$out" && unzip -q -o Whiteout.zip && rm Whiteout.zip && mkdir -p Whiteout.app/Contents/MacOS/server_content/cases)
	cp server_content/cases/silent_relay.json "$out/Whiteout.app/Contents/MacOS/server_content/cases/"
	codesign --force --deep -s - "$out/Whiteout.app"
	du -sh "$out/Whiteout.app"
	;;
*) echo "unknown target $target"; exit 2 ;;
esac
