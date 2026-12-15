#!/bin/bash
# Loop 3 M10 on Docker Desktop's local Kubernetes. Usage: run.sh CERT_DIR OUT_DIR
# Images pinned by digest below; Services are ClusterIP; the cluster is deleted by teardown.sh afterwards.
set -u
C=$1; OUT=$2; K="kubectl --context docker-desktop"; mkdir -p "$OUT"
NGINX_IMAGE=nginx:1.29@sha256:1881968aff6f7cdcc4b888c00a11f4ce241ad7ec957e0cb4a9e19e93a3ff87ea
PROBE_IMAGE=alpine:3.22
INGRESS_NGINX_IMAGE=registry.k8s.io/ingress-nginx/controller:v1.15.1
TRAEFIK_IMAGE=traefik:v3.7
ISTIO=istio/istioctl:1.31.0
sub() { sed -e "s|INGRESS_NGINX_IMAGE|$INGRESS_NGINX_IMAGE|g; s|TRAEFIK_IMAGE|$TRAEFIK_IMAGE|g; s|PROBE_IMAGE|$PROBE_IMAGE|g; s|NGINX_IMAGE|$NGINX_IMAGE|g" "$1"; }   # longest placeholder first
D=$(cd "$(dirname "$0")" && pwd)
{
echo "== versions"; $K version 2>&1 | tail -2; docker run --rm $ISTIO version --remote=false 2>&1 | tail -1
$K apply -f <(sub $D/base.yaml)
for ns in pqc-k8s pqc-ingress pqc-mesh istio-system; do $K create ns $ns 2>/dev/null; $K -n $ns create secret tls lab-tls --cert=$C/s.crt --key=$C/s.key 2>/dev/null; done
$K apply -f <(sub $D/controllers.yaml)
docker run --rm $ISTIO manifest generate --set profile=default --set values.gateways.istio-ingressgateway.type=ClusterIP > "$OUT/istio-manifest.yaml" 2>"$OUT/istioctl.err"
grep -c "type: LoadBalancer" "$OUT/istio-manifest.yaml"
$K apply -f "$OUT/istio-manifest.yaml" >/dev/null 2>&1; sleep 20; $K apply -f "$OUT/istio-manifest.yaml" >/dev/null
$K -n istio-system rollout status deploy/istiod --timeout=300s; $K -n istio-system rollout status deploy/istio-ingressgateway --timeout=300s
$K apply -f <(sub $D/ingress.yaml); $K apply -f <(sub $D/mesh.yaml)
for d in backend-tls backend-p256 backend-http; do $K -n pqc-k8s rollout status deploy/$d --timeout=300s; done
for d in ingress-nginx traefik; do $K -n pqc-ingress rollout status deploy/$d --timeout=300s; done
$K -n pqc-mesh rollout status deploy/backend-http --timeout=300s
$K -n pqc-k8s wait --for=condition=Ready pod/probe --timeout=300s; $K -n pqc-mesh wait --for=condition=Ready pod/mesh-client --timeout=300s
sleep 30
echo "== services (all must be ClusterIP)"; $K get svc -A --no-headers | awk '{print $1, $2, $3}'
echo "== image digests"; $K get pods -A -o jsonpath='{range .items[*]}{range .status.containerStatuses[*]}{.image}{" "}{.imageID}{"\n"}{end}{end}' | sort -u
} > "$OUT/setup.log" 2>&1
probe() { # scenario host sni
  for g in "X25519MLKEM768:X25519" "X25519:secp256r1" "X25519MLKEM768"; do
    r=$($K -n pqc-k8s exec probe -- sh -c "echo Q | timeout 10 openssl s_client -tls1_3 -groups $g -connect $2:443 -servername $3 2>&1")
    grp=$(echo "$r" | sed -n 's/.*Negotiated TLS1.3 group: \([A-Za-z0-9_-]*\).*/\1/p' | head -1)
    ok=$(echo "$r" | grep -c "CONNECTION ESTABLISHED")
    echo "{\"scenario\":\"$1\",\"target\":\"$2\",\"sni\":\"$3\",\"offer\":\"$g\",\"completed\":$ok,\"group\":\"$grp\"}"
  done
}
{
probe app-tls backend-tls.pqc-k8s.svc.cluster.local backend
probe app-tls-p256 backend-p256.pqc-k8s.svc.cluster.local backend
probe ingress-nginx-to-http ingress-nginx.pqc-ingress.svc.cluster.local nginx-http.lab
probe ingress-nginx-to-p256-app ingress-nginx.pqc-ingress.svc.cluster.local nginx-p256.lab
probe traefik-to-http traefik.pqc-ingress.svc.cluster.local traefik-http.lab
probe istio-gateway-to-http istio-ingressgateway.istio-system.svc.cluster.local istio.lab
} > "$OUT/results.jsonl" 2>"$OUT/probe.err"
# sidecar mTLS: capture the mesh client's own sidecar handshake to the backend's sidecar
$K -n pqc-mesh exec mesh-client -c client -- sh -c 'timeout 25 tshark -i eth0 -f "tcp" -Y "tls.handshake.type == 1 || tls.handshake.type == 2" -T fields -e tls.handshake.type -e tls.handshake.extensions_supported_group -e tls.handshake.extensions_key_share_group 2>/dev/null & sleep 8; for i in 1 2 3; do curl -s -o /dev/null -w "%{http_code}\n" http://backend-http.pqc-mesh.svc.cluster.local/; sleep 2; done; wait' > "$OUT/mesh-mtls.txt" 2>&1
$K -n istio-system get deploy istiod -o jsonpath='{.spec.template.spec.containers[0].image}' >> "$OUT/setup.log"
echo done > "$OUT/DONE"
