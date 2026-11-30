#!/usr/bin/env bash
# Run after make build. Exercise the built CLI in a temporary store.
set -euo pipefail

repo=$(cd "$(dirname "$0")/.." && pwd)
sc="$repo/bin/sc"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export SC_HOME="$work/store"

file="$work/sample.conf"
printf 'setting=original\n' > "$file"
chmod 640 "$file"
cp "$file" "$work/expected"

"$sc" init
baseline=$("$sc" snapshot -q "$file")
printf 'setting=updated\n' > "$file"
"$sc" snapshot "$file"
"$sc" diff "$baseline" > "$work/diff"
grep -Fxq '+setting=updated' "$work/diff"
"$sc" cat "$baseline" > "$work/saved"
cmp "$work/expected" "$work/saved"

"$sc" restore "$baseline" </dev/null
cmp "$work/expected" "$file"
test "$(stat -c %a "$file")" = 640
"$sc" log "$file" > "$work/history"
grep -qw 'restore' "$work/history"
echo 'PASS temporary-store snapshot, diff, saved content, restore, mode and history'
