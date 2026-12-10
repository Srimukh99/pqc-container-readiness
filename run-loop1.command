#!/bin/bash
# Loop 1 (2026-12-10): predict-then-measure on 33 server images under C2 (certificate only, no groups),
# then an amd64 replication of every measured non-synthetic image. Code frozen at the commit that added this file.
cd "$(dirname "$0")" || exit 1
. .venv/bin/activate
caffeinate -dimsu -w $$ &
{
  echo "=== loop1 start $(date -u +%FT%TZ) code=$(cat .loop1-commit 2>/dev/null)"
  echo "--- step 1: post-hoc v2 predictions (static only)"
  python -m harness.restatic --corpus corpus/c2.csv --out results/predictions-v2-c2.jsonl
  echo "--- step 2: CBOMs (inventory for the defaults table, patched theia, cbom-generator)"
  python -m cbom.run_tools --corpus corpus/c2.csv --out results/cbom-c2 --keep --timeout 300 \
      --tools cdxgen139-docker,theia-rebased,cbomgen
  echo "--- step 3: defaults-table predictions, written before any C2 handshake"
  python -m cbom.defaults_resolver --corpus corpus/c2.csv --cbom results/cbom-c2 --out results/predictions-defaults-c2.json
  echo "=== predictions complete $(date -u +%FT%TZ)"
  echo "--- step 4: measure (locked v1 prediction recorded per endpoint by the harness)"
  python -m harness.run_corpus --corpus corpus/c2.csv --out results/corpus.jsonl
  echo "=== c2 measurement complete $(date -u +%FT%TZ)"
  echo "--- step 5: amd64 replication"
  python -m harness.run_corpus --corpus corpus/amd64.csv --out results/corpus-amd64.jsonl --platform linux/amd64 --prune
  echo "=== loop1 complete $(date -u +%FT%TZ)"
} 2>&1 | tee -a results/loop1.log
echo; echo "Done. You can close this window."
