#!/bin/bash
# cbomkit-theia PR #261 incl. the groups-only fix, on the openssl.cnf controls and a regression sample.
cd "$(dirname "$0")" || exit 1
. .venv/bin/activate
{
  for img in nginx-cnf pqcr-syn/nginx-trixie:test pqcr-syn/nginx-ubi9 pqcr-syn/nginx-ubuntu2204 nginx:latest registry.access.redhat.com/ubi9/httpd; do
    python -m cbom.run_tools --tools theia-fix --only "$img"
  done
  echo "theia fix run complete"
} 2>&1 | tee -a results/theia-fix.log
echo; echo "Done. You can close this window."
