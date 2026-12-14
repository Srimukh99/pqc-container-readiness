#!/usr/bin/env bash
# Build the probe toolchain image and the synthetic distro-layer images, recording base digests.
set -uo pipefail
cd "$(dirname "$0")/.."
PLATFORM=${PLATFORM:-linux/arm64}
SHA=$(git rev-parse --short HEAD 2>/dev/null || echo dev)

docker build --platform "$PLATFORM" -t "pqcr-probe:$SHA" -t pqcr-probe:latest harness/probe-image || exit 1

BASES="debian:bookworm-slim debian:trixie-slim ubuntu:22.04 ubuntu:24.04 ubuntu:26.04 alpine:3.21 alpine:3.23
registry.access.redhat.com/ubi9/ubi:latest registry.access.redhat.com/ubi10/ubi:latest amazonlinux:2023
fedora:latest quay.io/centos/centos:stream10 golang:1.24 gcr.io/distroless/static-debian12"
for img in $BASES; do docker pull -q --platform "$PLATFORM" "$img" >/dev/null || echo "pull failed: $img"; done

FAILED=""
b() { local name=$1; shift; docker build --platform "$PLATFORM" -t "pqcr-syn/$name:test" "$@" || FAILED="$FAILED $name"; }
# Pre-registered smoke set (tests/integration/test_docker.py SMOKE_TABLE)
b nginx-bookworm   --build-arg BASE=debian:bookworm-slim synthetic/nginx-debian
b nginx-trixie     --build-arg BASE=debian:trixie-slim   synthetic/nginx-debian
b nginx-trixie-classical-override --build-arg BASE=debian:trixie-slim \
                   --build-arg 'CURVE_LINE=ssl_ecdh_curve X25519:prime256v1;' synthetic/nginx-debian
b nginx-alpine321  --build-arg BASE=alpine:3.21 synthetic/nginx-alpine
b nginx-alpine323  --build-arg BASE=alpine:3.23 synthetic/nginx-alpine
b sshd-bookworm    --build-arg BASE=debian:bookworm-slim synthetic/sshd-debian
b sshd-trixie      --build-arg BASE=debian:trixie-slim   synthetic/sshd-debian
b go124-tls        synthetic/go124-tls
# Loop 3 regression controls: P-256-only server, and a late listener on a port outside the sweep (discovery v2)
b nginx-trixie-p256only --build-arg BASE=debian:trixie-slim \
                   --build-arg 'CURVE_LINE=ssl_ecdh_curve prime256v1;' synthetic/nginx-debian
# Distro layer (predictions come from the static model, frozen at pre-registration)
b nginx-ubuntu2204 --build-arg BASE=ubuntu:22.04 synthetic/nginx-debian
b nginx-ubuntu2404 --build-arg BASE=ubuntu:24.04 synthetic/nginx-debian
b nginx-ubuntu2604 --build-arg BASE=ubuntu:26.04 synthetic/nginx-debian
b sshd-ubuntu2204  --build-arg BASE=ubuntu:22.04 synthetic/sshd-debian
b sshd-ubuntu2404  --build-arg BASE=ubuntu:24.04 synthetic/sshd-debian
b nginx-ubi9       --build-arg BASE=registry.access.redhat.com/ubi9/ubi:latest  synthetic/nginx-rpm
b nginx-ubi10      --build-arg BASE=registry.access.redhat.com/ubi10/ubi:latest synthetic/nginx-rpm
b nginx-al2023     --build-arg BASE=amazonlinux:2023 synthetic/nginx-rpm
b nginx-fedora     --build-arg BASE=fedora:latest synthetic/nginx-rpm
b sshd-centos10    --build-arg BASE=quay.io/centos/centos:stream10 synthetic/sshd-rpm
b sshd-al2023      --build-arg BASE=amazonlinux:2023 synthetic/sshd-rpm

{
  echo "# Base image digests ($(date -u +%Y-%m-%dT%H:%M:%SZ), $PLATFORM)"
  for img in $BASES; do
    echo "$img $(docker image inspect --format '{{index .RepoDigests 0}} {{.Id}}' "$img" 2>/dev/null || echo unknown)"
  done
  echo "probe: $(docker run --rm pqcr-probe:latest | tr '\n' ' ')"
  echo "build failures:${FAILED:- none}"
} > synthetic/digests.txt
cat synthetic/digests.txt
