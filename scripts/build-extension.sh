#!/usr/bin/env bash
# Build the GDExtension and copy it to where Godot looks for it.
#   scripts/build-extension.sh [debug|release] [rust target triple]
set -euo pipefail
cd "$(dirname "$0")/.."
profile=${1:-debug}
host=$(rustc -vV | sed -n 's/^host: //p')
target=${2:-$host}

args=(-p tt-client)
[[ $profile == release ]] && args+=(--release)
[[ $target != "$host" ]] && args+=(--target "$target")
cargo build "${args[@]}"

out=${CARGO_TARGET_DIR:-target}
[[ $target != "$host" ]] && out+=/$target
out+=/$profile
case $target in x86_64*) arch=x86_64 ;; aarch64*) arch=arm64 ;; *) echo "unsupported target $target" >&2; exit 1 ;; esac
case $target in
  *linux*) dir=linux src=libtt_client.so dst=libtt_client.$profile.$arch.so ;;
  *windows*) dir=windows src=tt_client.dll dst=tt_client.$profile.$arch.dll ;;
  *apple*) dir=macos src=libtt_client.dylib dst=libtt_client.$profile.dylib ;;
  *) echo "unsupported target $target" >&2; exit 1 ;;
esac
mkdir -p "godot/bin/$dir"
# Replace by rename: Godot may have the old file mapped.
cp "$out/$src" "godot/bin/$dir/$dst.new"
mv -f "godot/bin/$dir/$dst.new" "godot/bin/$dir/$dst"
echo "godot/bin/$dir/$dst"
