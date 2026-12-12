#!/bin/bash
# Pin loop-3 wave images to digests WITHOUT pulling them (metadata requests only).
# Safety: reads public registries and Iron Bank (user's own login) only; touches no live system.
# Docker Hub: anonymous HEAD requests (do not count against the pull rate limit).
# Iron Bank: real tags from the public hardening_manifest.yaml on repo1.dso.mil, digest via `docker buildx imagetools inspect`.
cd "$(dirname "$0")" || exit 1
IN=${1:-wave1-targets.tsv}; OUT=${2:-wave1-digests.tsv}; LOG=${OUT%.tsv}.log
ACC='application/vnd.oci.image.index.v1+json, application/vnd.docker.distribution.manifest.list.v2+json, application/vnd.docker.distribution.manifest.v2+json, application/vnd.oci.image.manifest.v1+json'
[ "$IN" != wave1-targets.tsv ] && echo "retry run: $IN -> $OUT"
echo "=== start $(date -u +%FT%TZ)" | tee "$LOG"
printf 'image\tstatus\tref\tdigest\n' > "$OUT"
pick_tag() { # newest numeric-looking tag from stdin, else first line
  local all; all=$(cat)
  local num; num=$(printf '%s\n' "$all" | grep -E '^v?[0-9]+(\.[0-9]+){0,3}$' | sed 's/^v//' | sort -t. -k1,1n -k2,2n -k3,3n -k4,4n | tail -1)
  if [ -n "$num" ]; then printf '%s\n' "$all" | grep -E "^v?${num}\$" | head -1; else printf '%s\n' "$all" | head -1; fi
}
imagetools() { # ref -> digest or empty
  docker buildx imagetools inspect "$1" 2>/dev/null | awk '/^Digest:/{print $2; exit}'
}
n=0
tail -n +2 "$IN" | while IFS=$'\t' read -r image kind path branch; do
  n=$((n+1)); status=error; ref="$image"; digest=""
  case "$kind" in
  hub)
    r="${image#docker.io/}"; name="${r%%:*}"; tag="${r#*:}"; [ "$tag" = "$r" ] && tag=latest
    case "$name" in */*) ;; *) name="library/$name";; esac
    tok=$(curl -s --max-time 20 "https://auth.docker.io/token?service=registry.docker.io&scope=repository:${name}:pull" | sed -n 's/.*"token":"\([^"]*\)".*/\1/p')
    hdr=$(curl -sI --max-time 20 -H "Authorization: Bearer $tok" -H "Accept: $ACC" "https://registry-1.docker.io/v2/${name}/manifests/${tag}")
    code=$(printf '%s' "$hdr" | awk 'NR==1{print $2}')
    if [ "$code" = "404" ]; then
      tag=$(curl -s --max-time 20 -H "Authorization: Bearer $tok" "https://registry-1.docker.io/v2/${name}/tags/list" | tr ',' '\n' | sed -n 's/.*"\([^"]*\)".*/\1/p' | grep -v -e '^name$' -e '^tags$' -e "^${name}\$" -e '[-.]\(rc\|beta\|alpha\|dev\)' | pick_tag)
      [ -n "$tag" ] && hdr=$(curl -sI --max-time 20 -H "Authorization: Bearer $tok" -H "Accept: $ACC" "https://registry-1.docker.io/v2/${name}/manifests/${tag}")
      code=$(printf '%s' "$hdr" | awk 'NR==1{print $2}')
    fi
    digest=$(printf '%s' "$hdr" | tr -d '\r' | awk -F': ' 'tolower($1)=="docker-content-digest"{print $2}')
    case "$code" in 200) status=ok;; 404) status=notfound;; 401|403) status=denied;; 429) status=ratelimited;; *) status="http$code";; esac
    ref="${image%%:*}:${tag}"
    ;;
  registry1)
    enc=$(printf '%s' "$path" | sed 's#/#%2F#g')
    hm=$(curl -sfL --max-time 30 "https://repo1.dso.mil/api/v4/projects/${enc}/repository/files/hardening_manifest.yaml/raw?ref=${branch}")
    [ -z "$hm" ] && hm=$(curl -sfL --max-time 30 "https://repo1.dso.mil/${path}/-/raw/${branch}/hardening_manifest.yaml")
    case "$hm" in *"<html"*|*"<!DOCTYPE"*) hm="";; esac
    [ -z "$hm" ] && hmcode=$(curl -s -o /dev/null -w '%{http_code}' --max-time 20 "https://repo1.dso.mil/api/v4/projects/${enc}/repository/files/hardening_manifest.yaml/raw?ref=${branch}")
    rname=$(printf '%s\n' "$hm" | sed -n 's/^name:[[:space:]]*"\{0,1\}\([^"]*\)"\{0,1\}[[:space:]]*$/\1/p' | head -1)
    tags=$(printf '%s\n' "$hm" | awk '/^tags:/{f=1;next} f&&/^[^[:space:]-]/{f=0} f&&/^[[:space:]]*-/{gsub(/^[[:space:]]*-[[:space:]]*/,"");gsub(/["'"'"']/,"");print}')
    base="${image%%:*}"
    if [ -n "$rname" ]; then case "$rname" in ironbank/*) base="registry1.dso.mil/${rname}";; *) base="registry1.dso.mil/ironbank/${rname}";; esac; fi
    if printf '%s\n' "$tags" | grep -qx latest; then tag=latest; else tag=$(printf '%s\n' "$tags" | grep -v '^$' | head -1); fi
    [ -z "$tag" ] && tag=latest
    ref="${base}:${tag}"; digest=$(imagetools "$ref")
    if [ -z "$digest" ] && [ "$tag" != latest ]; then ref="${base}:latest"; digest=$(imagetools "$ref"); fi
    if [ -n "$digest" ]; then status=ok; elif [ -z "$hm" ]; then status="nomanifest-${hmcode}"; else status=notfound; fi
    ;;
  other)
    digest=$(imagetools "$image"); [ -n "$digest" ] && status=ok || status=notfound
    ;;
  esac
  printf '%s\t%s\t%s\t%s\n' "$image" "$status" "$ref" "$digest" >> "$OUT"
  [ $((n % 25)) -eq 0 ] && echo "$n done $(date -u +%T)" | tee -a "$LOG"
done
echo "=== done $(date -u +%FT%TZ)" | tee -a "$LOG"
cut -f2 "$OUT" | tail -n +2 | sort | uniq -c | tee -a "$LOG"
