#!/bin/bash
# Read each image's crypto policy files without running it: docker create + docker cp. Output: one block per image.
# Usage: crypto-policy-read.sh IMAGES.txt OUT.txt   (images by digest; pulled if missing, removed afterwards if pulled here)
IN=$1; OUT=$2; : > "$OUT"
while read -r img; do
  [ -z "$img" ] && continue
  had=1; docker image inspect "$img" >/dev/null 2>&1 || { had=0; docker pull -q --platform linux/amd64 "$img" >/dev/null 2>&1; }
  cid=$(docker create --platform linux/amd64 "$img" 2>/dev/null) || { echo "=== $img CREATE_FAILED" >> "$OUT"; continue; }
  { echo "=== $img"
    for f in /etc/crypto-policies/config /etc/crypto-policies/state/current /etc/system-fips /etc/crypto-policies/back-ends/opensslcnf.config /etc/pki/tls/openssl.cnf /etc/ssl/openssl.cnf; do
      if docker cp -L "$cid:$f" - 2>/dev/null | tar -xO 2>/dev/null > /tmp/cpr.$$; then
        echo "--- $f"; grep -iE "^[^#]*(groups|curves|\.include|fips|ssl_conf|system_default|^[A-Z:-]+$)" /tmp/cpr.$$ | head -12
      fi
    done; } >> "$OUT"
  docker rm -f "$cid" >/dev/null 2>&1
  [ $had = 0 ] && docker rmi -f "$img" >/dev/null 2>&1
done < "$IN"
