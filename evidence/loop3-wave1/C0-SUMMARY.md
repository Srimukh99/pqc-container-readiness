# Loop 3, wave 1: default settings (C0), interim summary (2026-12-13)

790 of 805 pinned images are measured, giving 845 endpoint records. The 15 images still missing failed to download (Docker Hub's pull limit, or the 30-minute pull limit for two GPU images) and are queued to re-run. Raw records: `results/`.

## How images behave as shipped

| Outcome at default settings | Records |
|---|---|
| Exited at start (needs a password, config or cluster) | 491 |
| Listening without TLS | 233 |
| Nothing listening | 76 |
| Error (pull, chart artifact, platform) | 22 |
| TLS 1.3 handshake (19 TLS, 2 SSH) | 21 |
| TLS without 1.3 | 2 |

So 19 TLS 1.3 endpoints, from about 790 images, serve TLS out of the box.

## The 19 TLS endpoints

- **Hybrid post-quantum by default (4):** Traefik on two images (Go crypto/tls, which also accepts SecP384r1MLKEM1024) and Elasticsearch on ports 9200 and 9300 (Java).
- **Classical only (13):** MySQL on two images, Redis Stack (3 ports), EMQX (2 ports), Hitch, httpd (Bitnami), Couchbase (2 ports), and on Iron Bank Postfix and Fortify OAST.
- **No key exchange selected (2):** Iron Bank NiFi.
- **CNSA 2.0:** Couchbase accepted pure ML-KEM-1024 while choosing a classical group for the hybrid offer. Traefik accepted the SecP384r1MLKEM1024 hybrid. Both need a closer look before any claim.

## Against the sealed predictions (static analyzer v2)

12 of the 16 endpoints the analyzer called were right (75%); 3 were no-calls.

All 4 misses have one cause: the analyzer read the image's system OpenSSL, but the server negotiates through its own runtime's TLS stack. That is EMQX on Erlang/OTP ssl (predicted hybrid, measured classical) and Elasticsearch on the bundled JDK (predicted classical, measured hybrid). This is the paper's "the application layer decides" finding at scale, and it is exactly what a library-only inventory or CBOM misses.

Several Iron Bank images (Fortify OAST, NiFi) ship OpenSSL 3.5 with a crypto policy that lists only NIST curves and FFDHE: no X25519 and no hybrid.
