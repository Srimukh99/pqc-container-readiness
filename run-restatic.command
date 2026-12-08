#!/bin/bash
# Post-hoc second-pass static predictions (v2). Static only; no containers are started.
cd "$(dirname "$0")" || exit 1
. .venv/bin/activate
python -m harness.restatic --prune 2>&1 | tee -a results/restatic.log
echo; echo "Done. You can close this window."
