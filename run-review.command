#!/bin/bash
# Reviewer follow-ups, part 3: CipherIQ cbom-generator built on Ubuntu 24.04 (the Debian trixie build segfaults at start).
cd "$(dirname "$0")" || exit 1
. .venv/bin/activate
caffeinate -dimsu -w $$ &
{
  echo "=== start cbomgen-noble $(date)"
  python -m cbom.run_tools --corpus results/corpus-with-controls.jsonl --tools cbomgen --only pqcr-syn/nginx-trixie: --timeout 900
  if python -c "import json,sys; d=json.load(open('results/cbom/pqcr-syn_nginx-trixie_test.cbomgen.json')); sys.exit(0 if d.get('components') else 1)" 2>/dev/null; then
    echo "smoke ok"
    python -m cbom.run_tools --corpus results/corpus-with-controls.jsonl --tools cbomgen --timeout 900
  else
    echo "SMOKE FAILED"; tail -40 results/cbom/pqcr-syn_nginx-trixie_test.cbomgen.log
  fi
  echo "=== done $(date)"
} 2>&1 | tee -a results/review.log
echo; echo "Done. You can close this window."
