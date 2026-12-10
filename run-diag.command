#!/bin/bash
cd "$(dirname "$0")" || exit 1
bash diag/mysql.sh 2>&1 | tee results/diag-mysql.log
echo; echo "Done. You can close this window."
