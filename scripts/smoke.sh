#!/usr/bin/env bash
# Load the extension in headless Godot, play a few moves against the embedded server, try rooms and seats,
# and let two copies of the game find each other on the network.
set -euo pipefail
cd "$(dirname "$0")/.."
godot=${GODOT:-godot}
"$godot" --headless --path godot --import >/dev/null 2>&1 || true
log=$(mktemp)
trap 'rm -f "$log"' EXIT
play() { # script, profile, last words
  timeout 60 "$godot" --headless --path godot -s "tests/$1" -- "--profile=$2" 2>&1 | tee "$log"
  grep -q "$3" "$log" && ! grep -q "SCRIPT ERROR\|panicked\|Failed loading resource" "$log"
}
play smoke.gd SMOKE "SMOKE OK"
play net_api.gd NETAPI "NET API OK"
timeout 60 "$godot" --headless --path godot -s tests/lan_api.gd -- --profile=LANGUEST --prepare
timeout 60 "$godot" --headless --path godot -s tests/lan_api.gd -- --profile=LANHOST --host &
play lan_api.gd LANGUEST "GUEST OK"
wait $!
