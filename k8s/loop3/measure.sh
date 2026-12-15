#!/bin/bash
# Loop 3 M10 measurement (re-runnable on a cluster set up by run.sh). Usage: measure.sh OUT_DIR
# A group counts only when the handshake completed: s_client printed a cipher line ("Cipher is" / "New, TLSv1.3")
# and no alert. The group comes from "Negotiated TLS1.3 group" (KEM groups) or "Peer Temp Key" (classical).
OUT=$1; K="kubectl --context docker-desktop"; mkdir -p "$OUT"
probe() { # scenario host sni
  for g in "X25519MLKEM768:X25519" "X25519:secp256r1" "X25519MLKEM768"; do
    r=$($K -n pqc-k8s exec probe -- sh -c "echo Q | timeout 10 openssl s_client -tls1_3 -groups $g -connect $2:443 -servername $3 2>&1")
    echo "### $1 $g" >> "$OUT/raw.txt"; echo "$r" | grep -E "Negotiated|Peer Temp Key|Cipher is|New, |alert|errno|error" >> "$OUT/raw.txt"
    grp=$(echo "$r" | sed -n 's/.*Negotiated TLS1.3 group: \([A-Za-z0-9_-]*\).*/\1/p' | head -1)
    [ -z "$grp" ] && grp=$(echo "$r" | sed -n 's/^Peer Temp Key: \([^,]*\), *\([^,]*\),.*/\1 \2/p; s/^Peer Temp Key: \([A-Za-z0-9]*\), [0-9]* bits.*/\1/p' | head -1)
    ok=0; echo "$r" | grep -qE "Cipher is TLS_|New, TLSv1.3" && ! echo "$r" | grep -q "alert" && ok=1
    echo "{\"scenario\":\"$1\",\"target\":\"$2\",\"sni\":\"$3\",\"offer\":\"$g\",\"completed\":$ok,\"group\":\"$grp\"}"
  done
}
: > "$OUT/raw.txt"
{
probe app-tls backend-tls.pqc-k8s.svc.cluster.local backend
probe app-tls-p256 backend-p256.pqc-k8s.svc.cluster.local backend
probe ingress-nginx-to-http ingress-nginx.pqc-ingress.svc.cluster.local nginx-http.lab
probe ingress-nginx-to-p256-app ingress-nginx.pqc-ingress.svc.cluster.local nginx-p256.lab
probe traefik-to-http traefik.pqc-ingress.svc.cluster.local traefik-http.lab
probe istio-gateway-to-http istio-ingressgateway.istio-system.svc.cluster.local istio.lab
} > "$OUT/results.jsonl"
{ echo "== istio objects"; $K get gateway,virtualservice,peerauthentication -A 2>&1
  echo "== gateway proxy listeners"; $K -n istio-system logs deploy/istio-ingressgateway --tail=15 2>&1
  echo "== mesh pods (sidecar present?)"; $K -n pqc-mesh get pods -o jsonpath='{range .items[*]}{.metadata.name}{" "}{range .spec.containers[*]}{.name}{","}{end}{"\n"}{end}'
} > "$OUT/istio-state.txt" 2>&1
$K -n pqc-mesh exec mesh-client -c client -- sh -c 'tshark -v | head -1; (timeout 25 tshark -i any -f "tcp" -Y "tls.handshake.type == 1 || tls.handshake.type == 2" -T fields -e ip.src -e ip.dst -e tls.handshake.type -e tls.handshake.extensions_supported_group -e tls.handshake.extensions_key_share_group &) ; sleep 8; for i in 1 2 3; do curl -s -o /dev/null -w "%{http_code}\n" http://backend-http.pqc-mesh.svc.cluster.local/; sleep 2; done; sleep 15' > "$OUT/mesh-mtls.txt" 2>&1
echo done > "$OUT/DONE"
