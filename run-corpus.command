#!/bin/bash
# Double-click in Finder (or run in Terminal): build images, re-run the smoke test, then scan the whole corpus.
# Safe to stop and re-run: finished images are skipped.
cd "$(dirname "$0")" || exit 1
if ! docker info >/dev/null 2>&1; then echo "Docker Desktop is not running. Start it, then run this again."; read -r -p "Press Enter to close"; exit 1; fi
[ -d .venv ] || python3 -m venv .venv
. .venv/bin/activate && pip install -q pytest
mkdir -p results
{
  bash synthetic/build.sh
  pytest -m integration -v
  python -m harness.run_corpus --prune
} 2>&1 | tee -a results/corpus-run.log
echo; echo "Done. Results in results/corpus.jsonl. You can close this window."
