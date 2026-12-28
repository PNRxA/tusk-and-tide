#!/usr/bin/env bash
# What a release says about itself, for the Release workflow: $NOTES if it is set, else release-notes/<tag>.md, else nothing.
#   scripts/notes.sh v1.5.1
set -euo pipefail
cd "$(dirname "$0")/.."
file="release-notes/${1:?a tag such as v1.5.1}.md"
if [[ ${NOTES:-} == *[![:space:]]* ]]; then
  printf '%s\n' "$NOTES"
elif [[ -f $file ]]; then
  cat "$file"
fi
