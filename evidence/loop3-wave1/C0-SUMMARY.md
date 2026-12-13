# Loop 3, wave 1: default settings (C0), summary (2026-12-13)

All 805 pinned images are measured, giving 864 endpoint records. 15 images first failed to download (Docker Hub's pull limit, or the 30-minute pull limit for two GPU images); they were re-run, and their failed attempts are archived on the Mac in `pullerrors-wave1-c0.jsonl`. Raw records: `results/`.

## How images behave as shipped

| Outcome at default settings | Records |
|---|---|
| Exited at start (needs a password, config or cluster) | 497 |
| Listening without TLS | 243 |
| Nothing listening | 76 |
| Error (pull, chart artifact, platform) | 23 |
| TLS 1.3 handshake (21 TLS, 2 SSH) | 23 |
| TLS without 1.3 | 2 |

So 21 TLS 1.3 endpoints, from 805 images, serve TLS out of the box.

## The 21 TLS endpoints

- **Hybrid post-quantum by default (4):** Traefik on two images (Go crypto/tls, which also accepts SecP384r1MLKEM1024) and Elasticsearch on ports 9200 and 9300 (Java).
- **Classical only (15):** MySQL on two images, Redis Stack (3 ports), EMQX (2 ports), Hitch, Bitnami httpd, Jenkins and phpMyAdmin, Couchbase (2 ports), and on Iron Bank Postfix and Fortify OAST.
- **No key exchange selected (2):** Iron Bank NiFi.
- **CNSA 2.0:** Couchbase accepted pure ML-KEM-1024 while choosing a classical group for the hybrid offer. Traefik accepted the SecP384r1MLKEM1024 hybrid. Both need a closer look before any claim.

## Against the sealed predictions (static analyzer v2)

On the first 19 endpoints, 12 of the 16 the analyzer called were right (75%), and 3 were no-calls. The 2 endpoints from the re-run (Bitnami Jenkins and phpMyAdmin, both classical) are scored in the final tables.

All 4 misses have one cause: the analyzer read the image's system OpenSSL, but the server negotiates through its own runtime's TLS stack. That is EMQX on Erlang/OTP ssl (predicted hybrid, measured classical) and Elasticsearch on the bundled JDK (predicted classical, measured hybrid). This is the paper's "the application layer decides" finding at scale, and it is exactly what a library-only inventory or CBOM misses.

Several Iron Bank images (Fortify OAST, NiFi) ship OpenSSL 3.5 with a crypto policy that lists only NIST curves and FFDHE: no X25519 and no hybrid.
