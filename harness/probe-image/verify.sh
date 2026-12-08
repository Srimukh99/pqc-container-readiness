#!/usr/bin/env bash
# Print the probe toolchain versions as KEY=VALUE lines.
set -u
echo "OPENSSL_VERSION=$(openssl version | awk '{print $2}')"
echo "OPENSSH_VERSION=$(ssh -V 2>&1 | sed -E 's/^OpenSSH_([0-9]+\.[0-9]+)[^0-9].*/\1/')"
echo "SSH_AUDIT_VERSION=$(python3 -c 'import importlib.metadata as m; print(m.version("ssh-audit"))')"
echo "TSHARK_VERSION=$(tshark --version 2>/dev/null | head -1 | awk '{print $3}')"
if openssl list -kem-algorithms 2>/dev/null | grep -qi 'ML-KEM'; then echo "MLKEM_KEM=yes"; else echo "MLKEM_KEM=no"; fi
