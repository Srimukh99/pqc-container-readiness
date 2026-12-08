#!/usr/bin/env bash
# Reproduce the before/after comparison for cbomkit-theia PR #260.
# Needs Go 1.26 and git. BEFORE = bf314b9 (parent on main), AFTER = 078b2af (#260 merge).
set -euo pipefail
W=${W:-$(mktemp -d)}; HERE=$(cd "$(dirname "$0")" && pwd)
git clone -q https://github.com/cbomkit/cbomkit-theia "$W/repo"
for c in bf314b9 078b2af; do
  git -C "$W/repo" worktree add -q "$W/src-$c" "$c"
  (cd "$W/src-$c" && go build -o "$W/theia-$c" .)
done
cp -r "$W/src-078b2af/testdata/pqc_key/dir" "$W/corpus_pqc"
for c in bf314b9 078b2af; do
  "$W/theia-$c" dir "$W/corpus_pqc" > "$W/out-pqc-$c.json"
  "$W/theia-$c" dir "$HERE/negative-corpus" > "$W/out-neg-$c.json"
  for d in certificate mldsa_certificate openssl private_key secrets slhdsa_certificate unknown_key_size; do
    p="$W/src-bf314b9/testdata/$d"; [ -d "$p/dir" ] && p="$p/dir"
    "$W/theia-$c" dir "$p" > "$W/ctl-$d-$c.json"
  done
done
for d in certificate mldsa_certificate openssl private_key secrets slhdsa_certificate unknown_key_size; do
  diff -q <(python3 "$HERE/norm.py" "$W/ctl-$d-bf314b9.json") <(python3 "$HERE/norm.py" "$W/ctl-$d-078b2af.json") >/dev/null \
    && echo "$d: identical" || echo "$d: DIFFERENT"
done
echo "outputs in $W"
