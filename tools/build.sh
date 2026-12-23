#!/usr/bin/env bash
# tools/build.sh web|macos|ios: release export into build/. The web package then has to pass the audit for case truth.
# The native apps can host a game, so the case travels inside them, and only them.
set -euo pipefail
cd "$(dirname "$0")/.."
target=${1:?usage: tools/build.sh web|macos|ios}
game=${GAME:-game}
out=build/$target; mkdir -p "$out"; touch build/.gdignore
tools/godot.sh --headless --path "$game" --import >/dev/null 2>&1
# Two installs play together only if they were built from the same game folder: the movement code is in both.
stamp="$game/public_content/build.json"
trap 'rm -rf "$game/hosting" "$stamp"' EXIT
printf '{"game":"%s"}\n' "$(git rev-parse --short=10 HEAD:game)$(git diff --quiet HEAD -- game || echo -dirty)" > "$stamp"
hosting() {
	mkdir -p "$game/hosting"
	cp server_content/cases/*.json "$game/hosting/"
}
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
	hosting
	rm -rf "$out/Whiteout.zip" "$out/Whiteout.app"
	tools/godot.sh --headless --path "$game" --export-release macOS "$PWD/$out/Whiteout.zip" 2>&1 | grep -E 'ERROR' && exit 1
	(cd "$out" && unzip -q -o Whiteout.zip -d . && rm Whiteout.zip)
	app=$(find "$out" -maxdepth 1 -name '*.app' | head -1)
	[ "$app" = "$out/Whiteout.app" ] || mv "$app" "$out/Whiteout.app"
	codesign --verify --deep --strict "$out/Whiteout.app"
	du -sh "$out/Whiteout.app"
	;;
ios)
	hosting
	rm -rf "$out"; mkdir -p "$out"
	tools/godot.sh --headless --path "$game" --export-release iOS "$PWD/$out/Whiteout.ipa" 2>&1 | grep -E 'ERROR' && exit 1
	# The whole name does not fit under an icon. The project keeps its own name: the folder people's saves are in is called after it.
	/usr/libexec/PlistBuddy -c "Set :CFBundleDisplayName WhiteOut" "$out/Whiteout/Whiteout-Info.plist"
	xcodebuild -project "$out/Whiteout.xcodeproj" -scheme Whiteout -configuration Release -destination generic/platform=iOS \
		-derivedDataPath "$out/derived" CODE_SIGN_STYLE=Automatic DEVELOPMENT_TEAM="${TEAM:-XKA8CGC2AB}" CODE_SIGN_IDENTITY="Apple Development" \
		PROVISIONING_PROFILE_SPECIFIER= build > "$out/xcodebuild.log" 2>&1 || { grep -E "error:" "$out/xcodebuild.log" | sort -u | head; exit 1; }
	du -sh "$out/derived/Build/Products/Release-iphoneos/Whiteout.app"
	;;
*) echo "unknown target $target"; exit 2 ;;
esac
cp "$stamp" "$out/build.json"
