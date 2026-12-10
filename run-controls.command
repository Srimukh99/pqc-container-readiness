#!/bin/bash
# Positive controls: groups set only in openssl.cnf. Build, handshake, then CBOM tools.
cd "$(dirname "$0")" || exit 1
. .venv/bin/activate
{
  docker build -t pqcr-syn/nginx-cnf-classical:test --build-arg GROUPS="X25519:secp256r1" synthetic/nginx-cnf-groups
  docker build -t pqcr-syn/nginx-cnf-hybrid:test --build-arg GROUPS="X25519MLKEM768:X25519" synthetic/nginx-cnf-groups
  python -m harness.run_corpus --corpus corpus/controls.csv
  python -m cbom.run_tools --only nginx-cnf
  echo "controls complete"
} 2>&1 | tee -a results/controls.log
echo; echo "Done. You can close this window."
