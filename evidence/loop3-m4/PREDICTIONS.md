# Loop 3 M4: causal test of the application layer (predictions, sealed before the run)

Same image digest, same library, same lab certificate, same frozen probes (P1 hybrid-first, P3 classical, P6 hybrid-only) and the same server-side eBPF observer as M8. One server setting changes between runs; the runs go in the order listed in `corpus/loop3/m4/causal.csv`, so each image is measured default -> changed -> default again. This is the one place in Loop 3 where a recipe sets key-exchange groups, and it is labelled M4.

| Image | Run | Setting | Predicted P1 group (completed) | Predicted server call (eBPF) |
|---|---|---|---|---|
| postgres:18, 18-alpine | A default | ssl_groups default | X25519 (0x001d) | app list X25519:prime256v1 |
| | B hybrid | ssl_groups=X25519MLKEM768:X25519:prime256v1 | X25519MLKEM768 (0x11ec) | app list X25519MLKEM768:X25519:prime256v1 |
| | A2 restore | default | X25519 | as A |
| postgres:17, 16 | A default | ssl_ecdh_curve default | none (P-256 only; P3 = 0x0017) | legacy call, prime256v1 |
| | B hybrid | ssl_ecdh_curve=X25519MLKEM768 | no TLS server: the single-curve setting cannot name a hybrid group, so the server refuses the value at start | no group call reached |
| | C x25519 | ssl_ecdh_curve=X25519 | X25519 | legacy call, X25519 |
| | A2 restore | default | none (P-256 only) | as A |
| nginx:1.29 | A default | no ssl_ecdh_curve | X25519MLKEM768 | library default only |
| | B p256 | ssl_ecdh_curve prime256v1 | none (P-256 only; P3 = 0x0017) | app list prime256v1 |
| | A2 restore | default | X25519MLKEM768 | as A |

Outcome to report: for each image, whether A and A2 match each other and B (and C) differ as predicted.
