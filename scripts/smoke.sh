#!/usr/bin/env bash
# Load the extension in headless Godot and play a few moves against the embedded server.
set -euo pipefail
cd "$(dirname "$0")/.."
godot=${GODOT:-godot}
"$godot" --headless --path godot --import >/dev/null 2>&1 || true
log=$(mktemp)
trap 'rm -f "$log"' EXIT
timeout 60 "$godot" --headless --path godot -s tests/smoke.gd -- --profile=SMOKE 2>&1 | tee "$log"
grep -q "SMOKE OK" "$log" && ! grep -q "SCRIPT ERROR\|panicked\|Failed loading resource" "$log"
