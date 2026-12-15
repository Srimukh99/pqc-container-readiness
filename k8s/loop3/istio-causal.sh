#!/bin/bash
# Loop 3 M10b: does Istio's mesh-wide meshConfig.tlsDefaults.ecdhCurves turn the hybrid on? Same cluster, images,
# backend and probes; only that one Istio setting changes: A default -> B ecdhCurves=[X25519MLKEM768, X25519] -> A2
# default again. Measured each time at the ingress gateway and at the backend's sidecar (STRICT mTLS).
# Usage: istio-causal.sh CERT_DIR OUT_DIR
set -u
C=$1; OUT=$2; K="kubectl --context docker-desktop"; mkdir -p "$OUT"; D=$(cd "$(dirname "$0")" && pwd)
NGINX_IMAGE=nginx:1.29@sha256:1881968aff6f7cdcc4b888c00a11f4ce241ad7ec957e0cb4a9e19e93a3ff87ea
PROBE_IMAGE=alpine:3.22; ISTIO=istio/istioctl:1.31.0
sub() { sed -e "s|INGRESS_NGINX_IMAGE|x|g; s|TRAEFIK_IMAGE|x|g; s|PROBE_IMAGE|$PROBE_IMAGE|g; s|NGINX_IMAGE|$NGINX_IMAGE|g" "$1"; }
gen() { docker run --rm $ISTIO manifest generate --set profile=default --set values.gateways.istio-ingressgateway.type=ClusterIP "$@"; }
{
gen > "$OUT/istio-A.yaml"
gen --set 'meshConfig.tlsDefaults.ecdhCurves[0]=X25519MLKEM768' --set 'meshConfig.tlsDefaults.ecdhCurves[1]=X25519' > "$OUT/istio-B.yaml"
diff "$OUT/istio-A.yaml" "$OUT/istio-B.yaml"
$K create ns pqc-k8s; $K create ns istio-system; $K create ns pqc-mesh
for ns in pqc-k8s istio-system pqc-mesh; do $K -n $ns create secret tls lab-tls --cert=$C/s.crt --key=$C/s.key; done
$K -n pqc-k8s run probe --image=$PROBE_IMAGE --restart=Never --command -- sh -c "apk add --no-cache openssl >/dev/null && sleep 86400"
$K apply -f "$OUT/istio-A.yaml" >/dev/null 2>&1; sleep 20; $K apply -f "$OUT/istio-A.yaml" >/dev/null
$K -n istio-system rollout status deploy/istiod --timeout=300s; $K -n istio-system rollout status deploy/istio-ingressgateway --timeout=300s
$K apply -f <(sub $D/mesh.yaml); $K -n pqc-mesh rollout status deploy/backend-http --timeout=300s
$K -n pqc-k8s wait --for=condition=Ready pod/probe --timeout=300s; sleep 20
} > "$OUT/setup.log" 2>&1
measure() { # run-label
  IP=$($K -n pqc-mesh get pod -l app=backend-http -o jsonpath='{.items[0].status.podIP}')
  for g in "X25519MLKEM768:X25519" "X25519:secp256r1" "X25519MLKEM768"; do
    for t in gateway sidecar; do
      if [ $t = gateway ]; then a="-connect istio-ingressgateway.istio-system.svc.cluster.local:443 -servername istio.lab"
      else a="-alpn istio-peer-exchange,istio -connect $IP:80"; fi
      r=$($K -n pqc-k8s exec probe -- sh -c "echo Q | timeout 10 openssl s_client -tls1_3 -groups $g -trace $a 2>&1")
      sh=$(echo "$r" | awk '/ServerHello, Length/{f=1} f && /NamedGroup/{print; exit}' | sed 's/.*NamedGroup: \([^ ]*\) (\([0-9]*\)).*/\1/')
      hrr=$(echo "$r" | grep -c "HelloRetryRequest")
      echo "{\"run\":\"$1\",\"target\":\"$t\",\"offer\":\"$g\",\"serverhello_group\":\"$sh\",\"hello_retry\":$hrr}"
      { echo "### $1 $t $g"; echo "$r" | grep -E "ServerHello|HelloRetry|NamedGroup|Cipher is|alert" | head -10; } >> "$OUT/raw.txt"
    done
  done
}
restart() { $K -n istio-system rollout restart deploy/istiod deploy/istio-ingressgateway; $K -n istio-system rollout status deploy/istiod --timeout=300s
  $K -n istio-system rollout status deploy/istio-ingressgateway --timeout=300s; $K -n pqc-mesh rollout restart deploy/backend-http
  $K -n pqc-mesh rollout status deploy/backend-http --timeout=300s; sleep 20; }
: > "$OUT/raw.txt"
measure A-default > "$OUT/results.jsonl"
{ $K apply -f "$OUT/istio-B.yaml" >/dev/null; restart; $K -n istio-system get cm istio -o jsonpath='{.data.mesh}' | grep -A3 tlsDefaults; } >> "$OUT/setup.log" 2>&1
measure B-ecdhCurves >> "$OUT/results.jsonl"
{ $K apply -f "$OUT/istio-A.yaml" >/dev/null; restart; $K -n istio-system get cm istio -o jsonpath='{.data.mesh}' | grep -c tlsDefaults; } >> "$OUT/setup.log" 2>&1
measure A2-default >> "$OUT/results.jsonl"
echo done > "$OUT/DONE"
