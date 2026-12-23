#!/usr/bin/env bash
# Host for friends in WHITEOUT first, or use --room[=CODE] for a browser-only party.
set -euo pipefail
cd "$(dirname "$0")/.."
fail() { printf '%s\n' "$*" >&2; exit 1; }
owns_port() { lsof -nP -a -p "$1" -iTCP:"$2" -sTCP:LISTEN >/dev/null 2>&1; }
wait_for_port() {
  for ((n=0; n<150; n++)); do
    kill -0 "$1" 2>/dev/null || fail "Could not start the server on port $2."
    if owns_port "$1" "$2"; then return; fi
    sleep 0.2
  done
  fail "No answer on port $2."
}
room_pid=""
web_pid=""
stamp=""
stop() {
  if [[ -n "$stamp" ]]; then rm -f "$stamp"; fi
  for pid in "$web_pid" "$room_pid"; do
    if [[ -n "$pid" ]]; then kill -TERM "$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true; fi
  done
}
trap stop EXIT
trap 'exit 0' INT TERM HUP

[[ $# -le 1 ]] || fail "Usage: tools/play_together.sh [--room[=CODE]]"
for tool in node brotli python3; do
  command -v "$tool" >/dev/null || fail "Sharing needs $tool. Check that it is installed and on your PATH."
done
case "${1:-}" in
  "")
    marker="$HOME/Library/Application Support/Godot/app_userdata/WHITEOUT/lan-room"
    hint='Open WHITEOUT and choose "Host for friends" first, or use tools/play_together.sh --room.'
    [[ -f "$marker" ]] && read -r owner code address < "$marker" || fail "$hint"
    [[ "$owner" =~ ^[0-9]+$ && "$code" =~ ^[A-Z2-9]{8}$ ]] && owns_port "$owner" 9080 || fail "$hint"
    ;;
  --room|--room=*)
    if [[ "$1" == --room ]]; then
      code=$(node -p "require('node:crypto').randomBytes(4).toString('hex').toUpperCase()")
    else
      code=$(printf '%s' "${1#--room=}" | tr '[:lower:]' '[:upper:]')
    fi
    [[ "$code" =~ ^[A-Z0-9]{1,12}$ ]] || fail "Use 1 to 12 letters or digits for the room."
    address=$(ipconfig getifaddr en0 || ipconfig getifaddr "$(route -n get default | awk '/interface:/ {print $2}')" || true)
    ;;
  *) fail "Usage: tools/play_together.sh [--room[=CODE]]" ;;
esac
[[ "$address" =~ ^(10\.|192\.168\.|172\.(1[6-9]|2[0-9]|3[01])\.|100\.(6[4-9]|[7-9][0-9]|1[01][0-9]|12[0-7])\.) && "$address" =~ ^[0-9.]+$ ]] || fail "Join a private Wi-Fi network first."
if lsof -nP -iTCP:8080 -sTCP:LISTEN >/dev/null 2>&1; then fail "Port 8080 is already in use."; fi

# Reuse an up-to-date release. Never serve a partial export or an unaudited package.
pck=build/web/index.pck
if [[ ! -s "$pck" || ! -s "$pck.br" || ! -s "$pck.gz" || ! -s build/web/index.html || ! -s build/web/index.js || ! -s build/web/index.wasm ]] ||
   [[ -n "$(find game -name .godot -prune -o -type f ! -name build.json -newer "$pck" -print -quit)" || ! -s build/web/build.json ]]; then
  tools/build.sh web
fi
python3 -I tools/audit_package.py "$pck"
gzip -dc "$pck.gz" | cmp -s - "$pck" || fail "The compressed web package is stale. Run tools/build.sh web."
brotli -dc "$pck.br" | cmp -s - "$pck" || fail "The compressed web package is stale. Run tools/build.sh web."

if [[ $# == 1 ]]; then
  stamp=game/public_content/build.json  # the room runs from the same files as the web game, and has to say so
  cp build/web/build.json "$stamp"
  tools/godot.sh --headless --path game -- --server --lobby --room="$code" &
  room_pid=$!
  wait_for_port "$room_pid" 9080
else
  if [[ -s build/macos/build.json ]]; then
    cmp -s build/macos/build.json build/web/build.json || fail "The app and the web game are different versions. Quit WHITEOUT, run tools/build.sh macos, and start again."
  fi
  owns_port "$owner" 9080 && [[ "$(cat "$marker")" == "$owner $code $address" ]] || fail "$hint"
fi
node server/web.mjs --bind="$address" --origin="http://$address:8080" --guest=1 &
web_pid=$!
wait_for_port "$web_pid" 8080
link="http://$address:8080/?room=$code"
curl --noproxy '*' -fsS --max-time 4 -o /dev/null "$link" || fail "The web server isn't answering on Wi-Fi. Check Local Network access for $(command -v node)."
printf '\nOpen this link on the same Wi-Fi:\n%s\n\n' "$link"
if command -v qrencode >/dev/null; then
  qrencode -t ANSIUTF8 "$link" || true
elif command -v swift >/dev/null; then
  swift tools/invite.swift "$link" || true
fi
printf 'Press Ctrl-C to stop sharing.\n'
wait "$web_pid"
