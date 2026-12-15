# Loop 3 M10: where TLS terminates in Kubernetes decides what clients get

**Question.** Does the same container show different post-quantum behaviour depending on where TLS terminates?

**Setup.**
- **Cluster:** Docker Desktop's local Kubernetes (v1.36.1, kind mode, one node) on the lab Mac.
- **Exposure:** every Service is ClusterIP, so nothing is published on the Mac (`setup.log`, "services").
- **Manifests:** the controllers' manifests were written for this lab (`k8s/loop3/`), not downloaded.
- **Image pinning:** digests are listed in `setup.log`. The backend is the same nginx:1.29 digest as the C2 and M4
  runs.
- **Client:** an in-cluster Alpine 3.22 pod (OpenSSL 3.5) makes three offers to each target: hybrid first
  (`X25519MLKEM768:X25519`), classical (`X25519:secp256r1`) and hybrid alone (`X25519MLKEM768`).
- **What counts:** a group counts only when the handshake completed (`measure.sh`). Raw lines are in `raw.txt`.

| Where TLS terminates | Hybrid first | Classical | Hybrid alone |
|---|---|---|---|
| The application (nginx, library default) | X25519MLKEM768 | X25519 | X25519MLKEM768 |
| The application, restricted to P-256 (`ssl_ecdh_curve prime256v1`) | fails | P-256 | fails |
| ingress-nginx v1.15.1, plain-HTTP backend | X25519MLKEM768 | X25519 | X25519MLKEM768 |
| ingress-nginx v1.15.1, in front of the **P-256-only** application | **X25519MLKEM768** | X25519 | X25519MLKEM768 |
| Traefik v3.7, plain-HTTP backend | X25519MLKEM768 | X25519 | X25519MLKEM768 |
| Istio 1.31 ingress gateway (Envoy), plain-HTTP backend | **X25519** | X25519 | fails |
| Istio 1.31 sidecar, STRICT mTLS (the backend pod's own sidecar) | **X25519** (after a HelloRetryRequest) | X25519 | fails |

**How the sidecar row was read** (`mesh-direct.txt`). We connected straight to the backend pod's sidecar from
outside the mesh. That client has no workload certificate, so the sidecar ends the connection with "certificate
required", but only after its ServerHello, and `-trace` shows the group in that ServerHello. Offered the hybrid
first, the sidecar answered with a HelloRetryRequest asking for X25519. Offered the hybrid alone, it never completed
a handshake.

An in-pod packet capture of sidecar-to-sidecar traffic captured nothing (`mesh-setup.txt`, earlier
`mesh-mtls.txt`), so that reading was not used. Istio 1.31 injects its proxy as a native sidecar, an init container
(`istio-proxy`).

## What it shows

1. **The terminating layer's groups are what a client gets, not the application's.**
   - The P-256-only application, behind ingress-nginx, is reached with X25519MLKEM768: the front layer hides the
     application's weakness from clients.
   - The hybrid-capable application, behind Istio's gateway or inside an Istio mesh, is reached with classical
     X25519: the front layer hides its strength.
2. **The two most common ingress controllers prefer the hybrid by default, and the service mesh does not.**
   - ingress-nginx and Traefik choose X25519MLKEM768 by default.
   - Istio 1.31's Envoy, at the gateway and in sidecar mTLS, stays classical by default.
   - Red Hat's documentation for its Istio-based service mesh shows that the hybrid is turned on by a mesh-wide
     `meshConfig.tlsDefaults.ecdhCurves` setting. That setting covers gateways and other non-mesh TLS, not
     mesh-internal mTLS ([Red Hat OpenShift Service Mesh 3.3, ch. 11](https://docs.redhat.com/en/documentation/red_hat_openshift_service_mesh/3.3/html/installing/ossm-pqc-install)).
     We did not test that setting here.
3. **For an inventory, this is one more layer.** In a cluster, the container's own groups decide only for clients
   that reach it directly. A CBOM of the application image cannot say what clients of the service get.

**Limits.**
- One node, one backend product, one release of each front layer, default settings only.
- ingress-nginx v1.15.1 is the project's final release. It was retired in March 2026 but is still widely deployed.
