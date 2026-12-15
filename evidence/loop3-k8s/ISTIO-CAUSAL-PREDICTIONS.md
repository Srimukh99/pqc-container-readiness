# M10b: Istio meshConfig.tlsDefaults.ecdhCurves (predictions, sealed before the run)

Setting changed: `meshConfig.tlsDefaults.ecdhCurves = [X25519MLKEM768, X25519]` (mesh-wide), applied with istioctl
1.31.0's manifest, then reverted. Same images, backend, probes. Order: A default, B set, A2 default again.

| Target | A default (measured in M10) | B predicted | A2 predicted |
|---|---|---|---|
| Ingress gateway, hybrid-first offer | X25519 | **X25519MLKEM768** | X25519 |
| Ingress gateway, hybrid-only offer | no handshake | **X25519MLKEM768** | no handshake |
| Sidecar STRICT mTLS, hybrid-first offer | X25519 after HelloRetryRequest | **X25519 (unchanged)**: documented to cover non-mesh TLS only | X25519 |

Basis for B: Red Hat OpenShift Service Mesh 3.3 documentation, ch. 11 (the setting applies to gateways and other
non-mesh TLS, not to mesh-internal mTLS).
