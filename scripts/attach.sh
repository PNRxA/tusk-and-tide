#!/usr/bin/env bash
# Adds files to the published release $TAG of $GH_REPO, and a line for each to its SHA256SUMS. For release.yml:
#   scripts/attach.sh FILE...
# An archive that is there already stays as it is, whoever has downloaded it: only what is missing is added. So it can be repeated after
# any accident. The checksums go first, and at no time can a failed upload leave the release without them.
set -euo pipefail
fail() { echo "::error::$1"; exit 1; }
[[ $# -gt 0 && -f $1 ]] || fail "There is nothing to attach."

# The Mac may be hours late. By then the version may have been taken back and released anew.
commit=$(gh api "repos/$GH_REPO/commits/tags/$TAG" --jq .sha) || fail "There is no tag $TAG."
[[ $commit == "$GITHUB_SHA" ]] || fail "The tag $TAG is at another commit by now. Nothing was attached."

assets() { gh api "repos/$GH_REPO/releases/tags/$TAG" --jq '.assets[] | select(.state == "uploaded") | "\(.id) \(.name)"'; }
there=$(assets) || fail "Could not look up the release $TAG."
id_of() { awk -v name="$1" '$2 == name { print $1 }' <<< "$2"; }

put_in_place() { # the id of SHA256SUMS.new
  for try in 1 2 3 4 5; do
    if gh api --method PATCH "repos/$GH_REPO/releases/assets/$1" -f name=SHA256SUMS --silent; then return; fi
    [[ $try == 5 ]] || sleep "${PAUSE:-3}"
  done
  fail "The checksums are called SHA256SUMS.new for now. Run this again."
}
# Replacing them was cut off halfway the last time.
new=$(id_of SHA256SUMS.new "$there")
if [[ -z $(id_of SHA256SUMS "$there") && -n $new ]]; then
  put_in_place "$new"
  there=$(assets) || fail "Could not look up the release $TAG."
fi

work=$(mktemp -d)
trap 'rm -r "$work"' EXIT
touch "$work/old"
old=$(id_of SHA256SUMS "$there")
[[ -z $old ]] || gh release download "$TAG" --pattern SHA256SUMS --output - > "$work/old"

while read -r _ name; do
  [[ -n $name && $name != SHA256SUMS* ]] || continue
  line=$(awk -v name="$name" '$2 == name' "$work/old")
  if [[ -z $line ]]; then
    gh release download "$TAG" --pattern "$name" --dir "$work"
    line=$(cd "$work" && sha256sum -- "$name")
  fi
  echo "$line"
done <<< "$there" > "$work/sums"
missing=()
for file in "$@"; do
  name=$(basename "$file")
  if [[ -n $(id_of "$name" "$there") ]]; then echo "$name is there already"; continue; fi
  (cd "$(dirname "$file")" && sha256sum -- "$name") >> "$work/sums"
  missing+=("$file")
done
sort -k 2 "$work/sums" > "$work/SHA256SUMS.new"
cat "$work/SHA256SUMS.new"

if [[ -z $old ]] || ! cmp -s "$work/old" "$work/SHA256SUMS.new"; then
  gh release upload "$TAG" --clobber "$work/SHA256SUMS.new"
  new=$(id_of SHA256SUMS.new "$(assets)")
  [[ -n $new ]] || fail "The checksums have not arrived."
  [[ -z $old ]] || gh api --method DELETE "repos/$GH_REPO/releases/assets/$old"
  put_in_place "$new"
fi
# In case an upload broke off, its remains are replaced.
[[ ${#missing[@]} == 0 ]] || gh release upload "$TAG" --clobber "${missing[@]}"
