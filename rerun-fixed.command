#!/bin/bash
# After run-corpus.command finishes: drop records hit by the run-args bug and re-measure them.
cd "$(dirname "$0")" || exit 1
. .venv/bin/activate
{ python -m harness.purge && python -m harness.run_corpus --prune; } 2>&1 | tee -a results/corpus-run.log
echo; echo "Done. You can close this window."
