#!/bin/bash
# Remove everything run.sh created (the cluster itself is switched off in Docker Desktop separately).
K="kubectl --context docker-desktop"
$K delete ns pqc-k8s pqc-ingress pqc-mesh istio-system --wait=false
$K delete ingressclass nginx traefik; $K delete clusterrole pqc-ingress; $K delete clusterrolebinding pqc-ingress
$K get clusterrole,clusterrolebinding,mutatingwebhookconfiguration,validatingwebhookconfiguration -o name | grep -i istio | xargs -r $K delete
