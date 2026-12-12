#!/bin/bash
# Loop-3 job runner. Runs ONLY scripts that live in ./bin, queued as files in ./jobs.
# A job file holds one line: <script name in bin> [args...]. Output goes to ./logs/<job>.log.
# Stop it any time with Ctrl-C or by closing this window. Keeps the Mac awake while it runs.
cd "$(dirname "$0")" || exit 1
mkdir -p jobs done logs bin
echo "loop3 runner started $(date -u +%FT%TZ) in $(pwd)"
caffeinate -dimsu -w $$ &
while true; do
  for j in jobs/*.job; do
    [ -e "$j" ] || continue
    name=$(basename "$j" .job)
    read -r script args < "$j"
    case "$script" in */*|..*|"") echo "refused $j"; mv "$j" "done/$name.refused"; continue;; esac
    if [ ! -x "bin/$script" ]; then echo "refused $j (not in bin)"; mv "$j" "done/$name.refused"; continue; fi
    mv "$j" "done/$name.running"
    echo "$(date -u +%T) start $name: $script $args"
    ( cd bin && eval "./$script $args" ) > "logs/$name.log" 2>&1
    rc=$?
    mv "done/$name.running" "done/$name.rc$rc"
    echo "$(date -u +%T) end   $name rc=$rc"
  done
  date -u +%FT%TZ > runner.heartbeat
  sleep 10
done
