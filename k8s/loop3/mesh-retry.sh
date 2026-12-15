#!/bin/bash
# Re-create the mesh pods so the sidecar injector sees them, then capture the sidecar-to-sidecar mTLS handshake.
# Usage: mesh-retry.sh OUT_DIR PROBE_IMAGE
OUT=$1; P=$2; K="kubectl --context docker-desktop"; mkdir -p "$OUT"
{
$K label ns pqc-mesh istio-injection=enabled --overwrite
$K get mutatingwebhookconfiguration -o name
$K -n pqc-mesh rollout restart deploy/backend-http; $K -n pqc-mesh rollout status deploy/backend-http --timeout=300s
$K -n pqc-mesh delete pod mesh-client --wait=true
cat <<YAML | $K apply -f -
apiVersion: v1
kind: Pod
metadata: {name: mesh-client, namespace: pqc-mesh, labels: {app: mesh-client}}
spec:
  containers:
  - name: client
    image: $P
    command: ["sh", "-c", "apk add --no-cache curl tshark >/dev/null && sleep 86400"]
    securityContext: {capabilities: {add: [NET_RAW, NET_ADMIN]}}
YAML
$K -n pqc-mesh wait --for=condition=Ready pod/mesh-client --timeout=300s; sleep 20
echo "== mesh pods"; $K -n pqc-mesh get pods -o jsonpath='{range .items[*]}{.metadata.name}{" "}{range .spec.containers[*]}{.name}{","}{end}{"\n"}{end}'
echo "== proxy image"; $K -n pqc-mesh get pod mesh-client -o jsonpath='{range .status.containerStatuses[*]}{.image}{" "}{.imageID}{"\n"}{end}'
} > "$OUT/mesh-setup.txt" 2>&1
$K -n pqc-mesh exec mesh-client -c client -- sh -c '(timeout 25 tshark -p -i eth0 -f "tcp" -Y "tls.handshake.type == 1 || tls.handshake.type == 2" -T fields -e ip.src -e ip.dst -e tcp.dstport -e tls.handshake.type -e tls.handshake.extensions_supported_group -e tls.handshake.extensions_key_share_group &); sleep 8; for i in 1 2 3; do curl -s -o /dev/null -w "%{http_code}\n" http://backend-http.pqc-mesh.svc.cluster.local/; sleep 2; done; sleep 15' > "$OUT/mesh-mtls.txt" 2>&1
echo done > "$OUT/MESH-DONE"
