#!/usr/bin/env bash
# The version is written in several places: check that they agree, and with the tag of a release if one is given.
#   scripts/version.sh [v1.2.0]
set -euo pipefail
cd "$(dirname "$0")/.."
version=$(sed -n '/^\[workspace.package\]/,/^\[/s/^version = "\(.*\)"/\1/p' Cargo.toml) # also the one shown in the game
[[ $version =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "Cargo.toml: no version such as 1.2.0" >&2; exit 1; }
bad=0
same() { # where, what it says
  [[ $2 == "$version" ]] || { echo "$1 says ${2:-nothing}, Cargo.toml says $version" >&2; bad=1; }
}
same godot/project.godot "$(sed -n 's/^config\/version="\(.*\)"/\1/p' godot/project.godot)"
# Left out or empty there, the project's version is used. Windows wants four numbers.
while IFS= read -r v; do same godot/export_presets.cfg "$v"; done < <(
  sed -nE 's/^application\/(file_version|product_version|short_version|version)="(.+)"/\2/p' godot/export_presets.cfg | sed -E 's/^([0-9]+\.[0-9]+\.[0-9]+)\.0$/\1/')
if [[ -n ${1:-} ]]; then same "the tag" "${1#v}"; [[ $1 == v* ]] || { echo "the tag should be v$version" >&2; bad=1; }; fi
[[ $bad == 0 ]] && echo "version $version"
exit $bad
