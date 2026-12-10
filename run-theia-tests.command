#!/bin/bash
# Run cbomkit-theia's full test suite and vet on the rebased PR #261 branch, in Go 1.26 (Docker).
cd "$(dirname "$0")" || exit 1
docker run --rm golang:1.26 bash -c '
  git clone -q --depth 1 -b test/rebase-261 https://github.com/Srimukh99/cbomkit-theia.git /src && cd /src &&
  git log -1 --format="%H %s" &&
  go build ./... && go vet ./... && go test ./... ; echo "exit=$?"
' 2>&1 | tee results/theia-tests.log
echo "theia tests complete" | tee -a results/theia-tests.log
echo; echo "Done. You can close this window."
