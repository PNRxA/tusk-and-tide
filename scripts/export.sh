#!/usr/bin/env bash
# Export the game into dist/. Needs the Godot export templates for your Godot version.
#   scripts/export.sh [linux|windows|macos]
set -euo pipefail
cd "$(dirname "$0")/.."
platform=${1:-linux}
godot=${GODOT:-godot}
out=$PWD/dist/$platform
case $platform in
  linux) preset=Linux file=tusk-and-tide.x86_64 ;;
  windows) preset=Windows file=TuskAndTide.exe ;;
  macos) preset=macOS file=tusk-and-tide-macos.zip ;;
  *) echo "usage: $0 [linux|windows|macos]" >&2; exit 1 ;;
esac
compgen -G "godot/bin/$platform/*release*" >/dev/null || { echo "no release extension for $platform: run scripts/build-extension.sh release first" >&2; exit 1; }
rm -rf "$out"
mkdir -p "$out"
"$godot" --headless --path godot --import
"$godot" --headless --path godot --export-release "$preset" "$out/$file"
# Godot reports some export problems without a failing exit code.
[[ -s $out/$file ]] || { echo "export failed" >&2; exit 1; }
ls -lh "$out"
