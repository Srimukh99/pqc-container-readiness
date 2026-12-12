#!/bin/bash
# Resolve Iron Bank images to their newest tagged artifact via the Registry1 (Harbor) API, read-only.
# Uses the user's own `docker login registry1.dso.mil` credential from the macOS credential helper;
# the secret stays in this process and is never printed or written anywhere.
# Usage: resolve-ironbank.command <targets.tsv> <out.tsv>
cd "$(dirname "$0")" || exit 1
IN=$1; OUT=$2
helper=$(sed -n 's/.*"credsStore"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p' ~/.docker/config.json | head -1)
[ -z "$helper" ] && helper=osxkeychain
cred=$(printf 'registry1.dso.mil' | "docker-credential-$helper" get 2>/dev/null)
[ -z "$cred" ] && cred=$(printf 'https://registry1.dso.mil' | "docker-credential-$helper" get 2>/dev/null)
USERN=$(printf '%s' "$cred" | plutil -extract Username raw -o - - 2>/dev/null)
SECRET=$(printf '%s' "$cred" | plutil -extract Secret raw -o - - 2>/dev/null)
if [ -z "$USERN" ] || [ -z "$SECRET" ]; then echo "no registry1 credential found via docker-credential-$helper"; exit 2; fi
echo "=== start $(date -u +%FT%TZ) user=$USERN"
printf 'image\tstatus\tref\tdigest\n' > "$OUT"
n=0
tail -n +2 "$IN" | while IFS=$'\t' read -r image kind path branch; do
  n=$((n+1)); [ "$kind" = registry1 ] || continue
  repo="${image#registry1.dso.mil/ironbank/}"; repo="${repo%%:*}"
  enc=$(printf '%s' "$repo" | sed 's#/#%252F#g')
  body=$(curl -s --max-time 30 -u "$USERN:$SECRET" \
    "https://registry1.dso.mil/api/v2.0/projects/ironbank/repositories/${enc}/artifacts?page_size=10&sort=-push_time&with_tag=true&with_scan_overview=false")
  status=notfound; ref=""; digest=""
  i=0
  while [ $i -lt 10 ]; do   # newest IMAGE artifact; skip cosign signatures/attestations/SBOMs (sha256-*.sig|.att|.sbom)
    d=$(printf '%s' "$body" | plutil -extract "$i.digest" raw -o - - 2>/dev/null) || break
    typ=$(printf '%s' "$body" | plutil -extract "$i.type" raw -o - - 2>/dev/null)
    t=""; j=0
    while [ $j -lt 8 ]; do
      tj=$(printf '%s' "$body" | plutil -extract "$i.tags.$j.name" raw -o - - 2>/dev/null) || break
      case "$tj" in sha256-*|*.sig|*.att|*.sbom) ;; latest) t=latest; break;; *) [ -z "$t" ] && t=$tj;; esac
      j=$((j+1))
    done
    if [ -n "$d" ] && [ -n "$t" ] && [ "$typ" = IMAGE ]; then digest=$d; ref="registry1.dso.mil/ironbank/${repo}:${t}"; status=ok; break; fi
    i=$((i+1))
  done
  if [ "$status" != ok ]; then
    case "$body" in *UNAUTHORIZED*|*"401"*) status=denied;; *NOT_FOUND*|"[]") status=notfound;; "") status=noresponse;; *) status=noartifact;; esac
  fi
  printf '%s\t%s\t%s\t%s\n' "$image" "$status" "$ref" "$digest" >> "$OUT"
  [ $((n % 25)) -eq 0 ] && echo "$n done $(date -u +%T)"
  sleep 0.3
done
echo "=== done $(date -u +%FT%TZ)"
tail -n +2 "$OUT" | cut -f2 | sort | uniq -c
