# Verification log

Fill each item from a primary source before it is used in the paper (spec §8).

| Item | Expected | Verified value | Source | Date |
|---|---|---|---|---|
| IANA codepoint X25519MLKEM768 | 0x11EC (4588) | | iana.org TLS Supported Groups | |
| IANA codepoint SecP256r1MLKEM768 | 0x11EB (4587) | | iana.org | |
| IANA codepoint SecP384r1MLKEM1024 | 0x11ED (4589) | | iana.org | |
| OpenSSL 3.5 `*` key-share syntax in `-groups` | `*` marks a key share | | SSL_CTX_set1_curves.pod (openssl-3.5) | |
| Probe toolchain versions | OpenSSL 3.5.x, OpenSSH ≥10, ssh-audit 3.9.0 | OpenSSL 3.5.10, OpenSSH 10.0, ssh-audit 3.9.0, tshark 4.4.19, ML-KEM yes | verify.sh (evidence/smoke-2026-12-08) | 2026-12-08 |

## Smoke-run findings

(Record any row of SMOKE_TABLE that does not match. The table itself is never edited.)

- 2026-12-08, MacBook Air (Apple Silicon), linux/arm64: **all 8 pre-registered predictions held**, and all 11 integration tests passed (98.95 s). libssl versions: bookworm 3.0.22-1~deb12u2, trixie 3.5.10-1~deb13u1, Alpine 3.21 3.3.7-r2, Alpine 3.23 3.5.10-r0. Evidence: `evidence/smoke-2026-12-08/`.
- Not yet captured: the per-profile records (P2 HRR for Go 1.24, the s_client group cross-check). The integration tests assert but do not save records. Run `run_image` with `--out` on the smoke images next.
- `digests.txt` shows "unknown" for most base images, because BuildKit does not leave build-arg bases as local tags. Fix in W2 by pulling each base explicitly before recording digests (review I4).

## Open review items (week-1 review, 8 Dec 2026)

- **Pin base images and the apt snapshot (review I4).** After the first `synthetic/build.sh` run, copy the digests from `synthetic/digests.txt` into every `FROM image@sha256:...` line, and pin `snapshot.debian.org` in the probe Dockerfile. Do this before any data is used in the paper (W2, at the pre-registration tag).
- **Keep pcaps (review M5).** Not yet kept. The s_client output is stored in each record (`client_log`). Mount a results directory for pcaps before the corpus run.
- **Cross-check groups on the first real run (review I1).** Compare the group in the capture with the s_client `client_log` (OpenSSL 3.5 `-brief` prints the negotiated group) and record any mismatch here.
