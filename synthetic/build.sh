#!/usr/bin/env bash
# Build the probe toolchain image and the smoke-corpus images, then record base digests.
set -euo pipefail
cd "$(dirname "$0")/.."
PLATFORM=${PLATFORM:-linux/arm64}
SHA=$(git rev-parse --short HEAD 2>/dev/null || echo dev)

docker build --platform "$PLATFORM" -t "pqcr-probe:$SHA" -t pqcr-probe:latest harness/probe-image

b() { local name=$1; shift; docker build --platform "$PLATFORM" -t "pqcr-syn/$name:test" "$@"; }
b nginx-bookworm   --build-arg BASE=debian:bookworm-slim synthetic/nginx-debian
b nginx-trixie     --build-arg BASE=debian:trixie-slim   synthetic/nginx-debian
b nginx-trixie-classical-override --build-arg BASE=debian:trixie-slim \
                   --build-arg 'CURVE_LINE=ssl_ecdh_curve X25519:prime256v1;' synthetic/nginx-debian
b nginx-alpine321  --build-arg BASE=alpine:3.21 synthetic/nginx-alpine
b nginx-alpine323  --build-arg BASE=alpine:3.23 synthetic/nginx-alpine
b sshd-bookworm    --build-arg BASE=debian:bookworm-slim synthetic/sshd-debian
b sshd-trixie      --build-arg BASE=debian:trixie-slim   synthetic/sshd-debian
b go124-tls        synthetic/go124-tls

{
  echo "# Base image digests used for the smoke corpus ($(date -u +%Y-%m-%dT%H:%M:%SZ), $PLATFORM)"
  for img in debian:bookworm-slim debian:trixie-slim alpine:3.21 alpine:3.23 golang:1.24 gcr.io/distroless/static-debian12; do
    echo "$img $(docker image inspect --format '{{index .RepoDigests 0}}' "$img" 2>/dev/null || echo unknown)"
  done
  for img in nginx-bookworm nginx-trixie nginx-alpine321 nginx-alpine323; do
    echo "pqcr-syn/$img libssl: $(docker run --rm --entrypoint sh "pqcr-syn/$img:test" -c 'dpkg-query -W -f "\${Package} \${Version}\n" "libssl3*" 2>/dev/null || apk info -v 2>/dev/null | grep -E "^libssl"' | tr "\n" " ")"
  done
  echo "probe: $(docker run --rm pqcr-probe:latest | tr '\n' ' ')"
} > synthetic/digests.txt
cat synthetic/digests.txt
