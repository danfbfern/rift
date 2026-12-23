#!/bin/bash
# Keep the signed app intact until it has a confirmed grant.
set -euo pipefail
cd "$(dirname "$0")"
before=$(./probe.sh --check)
echo "$before"
if ! grep -q 'accessibility=true$' <<<"$before"; then
    echo "No baseline grant. Leaving this build intact." >&2
    exit 2
fi
rev=$(sed -n 's/^probe=\([0-9]*\) .*/\1/p' <<<"$before")
[[ "$rev" =~ ^[1-9][0-9]*$ ]] || exit 1
after=$(./probe.sh "$((rev + 1))")
echo "$after"
hash() { sed -n 's/^CDHash=//p'; }
old=$(hash <<<"$before")
new=$(hash <<<"$after")
[[ -n "$old" && -n "$new" && "$old" != "$new" ]] || { echo "Inconclusive hash comparison"; exit 1; }
if grep -q 'accessibility=true$' <<<"$after"; then
    echo "Grant retained on this rebuild."
else
    echo "Grant absent after rebuild."
    exit 3
fi
