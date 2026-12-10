#!/bin/bash
# Loop 2 (2026-12-10): blind test on Docker Hub top-100 server images (corpus/c3.csv), table frozen at 2466f52.
# Waits for loop 1 to finish; writes predictions; then WAITS for results/loop2-go (created only after the prediction
# hashes are pushed to GitHub); then measures.
cd "$(dirname "$0")" || exit 1
. .venv/bin/activate
caffeinate -dimsu -w $$ &
{
  echo "=== loop2 queued $(date -u +%FT%TZ)"
  until grep -q "loop1 complete" results/loop1.log 2>/dev/null; do sleep 60; done
  echo "=== loop2 start $(date -u +%FT%TZ)"
  python -m harness.restatic --corpus corpus/c3.csv --out results/predictions-v2-c3.jsonl
  python -m cbom.run_tools --corpus corpus/c3.csv --out results/cbom-c3 --keep --timeout 300 \
      --tools cdxgen139-docker,theia-rebased,cbomgen
  python -m cbom.defaults_resolver --corpus corpus/c3.csv --cbom results/cbom-c3 --out results/predictions-defaults-c3.json
  shasum -a 256 results/predictions-v2-c3.jsonl results/predictions-defaults-c3.json | tee results/loop2-prediction-hashes.txt
  echo "=== predictions complete $(date -u +%FT%TZ); waiting for results/loop2-go"
  until [ -f results/loop2-go ]; do sleep 30; done
  echo "=== measuring $(date -u +%FT%TZ)"
  python -m harness.run_corpus --corpus corpus/c3.csv --out results/corpus.jsonl
  echo "=== loop2 complete $(date -u +%FT%TZ)"
} 2>&1 | tee -a results/loop2.log
echo; echo "Done. You can close this window."
