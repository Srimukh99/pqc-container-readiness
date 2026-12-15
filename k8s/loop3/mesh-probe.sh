#!/bin/bash
# Istio sidecar (STRICT mTLS) probed directly: the backend pod's sidecar answers TLS on the app port. A client
# outside the mesh has no workload certificate, so the server sidecar rejects it after the ServerHello; the
# ServerHello's key_share (read with -trace) still shows which group the sidecar chose for each offer.
# Usage: mesh-probe.sh OUT_DIR
OUT=$1; K="kubectl --context docker-desktop"
IP=$($K -n pqc-mesh get pod -l app=backend-http -o jsonpath='{.items[0].status.podIP}')
{ echo "== backend pod $IP; init/sidecar containers:"; $K -n pqc-mesh get pod -l app=backend-http -o jsonpath='{range .items[0].spec.initContainers[*]}{.name}{" "}{.image}{"\n"}{end}'
for g in "X25519MLKEM768:X25519" "X25519:secp256r1" "X25519MLKEM768"; do
  echo "### offer $g"
  $K -n pqc-k8s exec probe -- sh -c "echo Q | timeout 10 openssl s_client -tls1_3 -groups $g -alpn istio-peer-exchange,istio -trace -connect $IP:80 2>&1" | grep -E "ServerHello|HelloRetryRequest|key_share|NamedGroup|group|alert|Cipher is" | head -12
done; } > "$OUT/mesh-direct.txt" 2>&1
