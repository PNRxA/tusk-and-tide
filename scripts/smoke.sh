#!/usr/bin/env bash
# Load the extension in headless Godot, play a few moves against the embedded server, try rooms and seats,
# play online with a code through a Lilypad server on this computer, and let two copies of the game find each other on the network.
set -euo pipefail
cd "$(dirname "$0")/.."
godot=${GODOT:-godot}
"$godot" --headless --path godot --import >/dev/null 2>&1 || true
log=$(mktemp)
trap 'rm -f "$log"' EXIT
play() { # script, profile, last words
  timeout 60 "$godot" --headless --path godot -s "tests/$1" -- "--profile=$2" 2>&1 | tee "$log"
  grep -q "$3" "$log" && ! grep -q " FAILED\|SCRIPT ERROR\|panicked\|Failed loading resource" "$log"
}
# Never the server that may be built into the extension: this comes before it, and nobody listens there.
export LILYPAD_SERVER=127.0.0.1:1
play smoke.gd SMOKE "SMOKE OK"
play net_api.gd NETAPI "NET API OK"

pad=${LILYPAD_TEST_SERVER:-}
if [[ -z $pad ]]; then
  cargo build -p tt-server --example lilypad
  pad=${CARGO_TARGET_DIR:-target}/debug/examples/lilypad
fi
"$pad" >"$log.pad" &
pad_pid=$!
trap 'rm -f "$log" "$log.pad"; kill $pad_pid 2>/dev/null || true' EXIT
for _ in $(seq 100); do [[ -s $log.pad ]] && break; sleep 0.1; done
[[ -s $log.pad ]] || { echo "the Lilypad server did not start" >&2; exit 1; }
LILYPAD_SERVER= play online_api.gd ONLINE "ONLINE OK"
LILYPAD_SERVER=$(cat "$log.pad") play online_api.gd ONLINE "ONLINE OK"
gone=0
PAD_PID=$pad_pid LILYPAD_SERVER=$(cat "$log.pad") timeout 60 "$godot" --headless --path godot -s tests/quit.gd -- --profile=QUIT || gone=$?
kill -CONT $pad_pid
[[ $gone == 0 ]] || { echo "quitting during online play FAILED: $gone" >&2; exit 1; }

timeout 60 "$godot" --headless --path godot -s tests/lan_api.gd -- --profile=LANGUEST --prepare
timeout 60 "$godot" --headless --path godot -s tests/lan_api.gd -- --profile=LANHOST --host &
play lan_api.gd LANGUEST "GUEST OK"
wait $!
