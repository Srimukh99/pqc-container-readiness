#!/bin/bash
# 1) End-to-end check of rebased PR #261 on the control images (CycloneDX 1.7 and 1.6).
# 2) Recovery pass for excluded images. Resumable.
cd "$(dirname "$0")" || exit 1
. .venv/bin/activate
mkdir -p results/cbom-rebased
{
  docker build --no-cache -q -t pqcr-theia-rebased "https://github.com/Srimukh99/cbomkit-theia.git#feat/opensslconf-tls-groups"
  for img in pqcr-syn/nginx-cnf-classical:test pqcr-syn/nginx-cnf-hybrid:test pqcr-syn/nginx-trixie:test pqcr-syn/nginx-ubuntu2204:test; do
    safe=$(echo "$img" | tr '/:' '__')
    for v in 1.7 1.6; do
      docker run --rm -v /var/run/docker.sock:/var/run/docker.sock pqcr-theia-rebased image "$img" --spec-version "$v" \
        > "results/cbom-rebased/$safe.v$v.json" 2> "results/cbom-rebased/$safe.v$v.log"
      echo "[rebased] $img $v rc=$? bytes=$(wc -c < "results/cbom-rebased/$safe.v$v.json")"
    done
  done
  echo "e2e complete"
  python -m harness.run_corpus --corpus corpus/recovery.csv --prune
  echo "recovery complete"
} 2>&1 | tee -a results/night.log
echo; echo "Done. You can close this window."
