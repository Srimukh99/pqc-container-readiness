#!/bin/bash
# Re-score with (1) cbomkit-theia PR #261 + groups-only fix, on the openssl.cnf controls and a regression
# sample, and (2) current cdxgen (@cdxgen/cdxgen 13.9.0) on every measured image. Resumable.
cd "$(dirname "$0")" || exit 1
if ! docker info >/dev/null 2>&1; then echo "Docker Desktop is not running."; read -r -p "Press Enter"; exit 1; fi
. .venv/bin/activate
{
  for img in nginx-cnf pqcr-syn/nginx-trixie:test pqcr-syn/nginx-ubi9 pqcr-syn/nginx-ubuntu2204 nginx:latest registry.access.redhat.com/ubi9/httpd; do
    python -m cbom.run_tools --tools theia-fix --only "$img"
  done
  python -m cbom.run_tools --tools cdxgen139-docker --timeout 300
  echo "cbom fix run complete"
} 2>&1 | tee -a results/cbom-fix.log
echo; echo "Done. You can close this window."
