#!/bin/bash
# Run cbomkit-theia (stock + PR) and cdxgen over the measured images. Needs Docker Desktop. Resumable.
cd "$(dirname "$0")" || exit 1
if ! docker info >/dev/null 2>&1; then echo "Docker Desktop is not running."; read -r -p "Press Enter"; exit 1; fi
. .venv/bin/activate
python -m cbom.run_tools 2>&1 | tee -a results/cbom-run.log
echo; echo "Done. You can close this window."
