#!/bin/bash
# After cdxgen 13.9.0 (-t docker): cbomkit-theia PR #261 + fix on controls/regression set, Resumable.
# (cdxgen's `cbom` command is not run: released cdxgen 13.9.0 has no TLS-group reader yet.)
cd "$(dirname "$0")" || exit 1
. .venv/bin/activate
{
  for img in nginx-cnf pqcr-syn/nginx-trixie:test pqcr-syn/nginx-ubi9 pqcr-syn/nginx-ubuntu2204 nginx:latest registry.access.redhat.com/ubi9/httpd; do
    python -m cbom.run_tools --tools theia-fix --only "$img"
  done
  echo "cbom fix2 run complete"
} 2>&1 | tee -a results/cbom-fix2.log
echo; echo "Done. You can close this window."
