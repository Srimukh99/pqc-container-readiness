# Verification log

Fill each item from a primary source before it is used in the paper (spec §8).

| Item | Expected | Verified value | Source | Date |
|---|---|---|---|---|
| IANA codepoint X25519MLKEM768 | 0x11EC (4588) | 4588 (0x11EC) ✅ | RFC 10024 (Aug 2026, Standards Track) https://www.rfc-editor.org/rfc/rfc10024.html | 2026-12-08 |
| IANA codepoint SecP256r1MLKEM768 | 0x11EB (4587) | 4587 (0x11EB) ✅ | RFC 10024 | 2026-12-08 |
| IANA codepoint SecP384r1MLKEM1024 | 0x11ED (4589) | 4589 (0x11ED) ✅ | RFC 10024 | 2026-12-08 |
| OpenSSL 3.5 `*` key-share syntax in `-groups` | `*` marks a key share | | SSL_CTX_set1_curves.pod (openssl-3.5) | |
| Probe toolchain versions | OpenSSL 3.5.x, OpenSSH ≥10, ssh-audit 3.9.0 | OpenSSL 3.5.10, OpenSSH 10.0, ssh-audit 3.9.0, tshark 4.4.19, ML-KEM yes | verify.sh (evidence/smoke-2026-12-08) | 2026-12-08 |

| Hybrid TLS standard | RFC 10024 | RFC 10024, "Post-Quantum Traditional (PQ/T) Hybrid Key Agreement Mechanisms for TLS 1.3", Aug 2026. X25519MLKEM768 puts ML-KEM first. ✅ | rfc-editor.org | 2026-12-08 |
| PQ SSH standard | RFC 10042 | RFC 10042 "PQ SSH", Aug 2026 (from draft-ietf-sshm-mlkem-hybrid-kex) ✅ | https://www.rfc-editor.org/rfc/rfc10042.html | 2026-12-08 |
| CVE-2026-2673 | DEFAULT-modified list skips HRR | ✅ Low severity, OpenSSL 3.5 and 3.6. Trigger: the server list uses `DEFAULT` plus additions or removals, which flattens the tuples so no HRR is sent. The client must send classical-only key shares. The built-in list and explicit lists are not affected. FIPS module not affected. Fixed in 3.5.6 and 3.6.2. Distro backports exist (e.g. Ubuntu 25.10 3.5.3-1ubuntu3.3; RHEL9 3.5.5-3.el9_8), so judge by package version, not upstream version. | OpenSSL advisory 13 Mar 2026; Snyk/Ubuntu/RHEL trackers | 2026-12-08 |

## Smoke-run findings

(Record any row of SMOKE_TABLE that does not match. The table itself is never edited.)

- 2026-12-08, MacBook Air (Apple Silicon), linux/arm64: **all 8 pre-registered predictions held**, and all 11 integration tests passed (98.95 s). libssl versions: bookworm 3.0.22-1~deb12u2, trixie 3.5.10-1~deb13u1, Alpine 3.21 3.3.7-r2, Alpine 3.23 3.5.10-r0. Evidence: `evidence/smoke-2026-12-08/`.
- Not yet captured: the per-profile records (P2 HRR for Go 1.24, the s_client group cross-check). The integration tests assert but do not save records. Run `run_image` with `--out` on the smoke images next.
- `digests.txt` shows "unknown" for most base images, because BuildKit does not leave build-arg bases as local tags. Fix in W2 by pulling each base explicitly before recording digests (review I4).

## Open review items (week-1 review, 8 Dec 2026)

- **Pin base images and the apt snapshot (review I4).** After the first `synthetic/build.sh` run, copy the digests from `synthetic/digests.txt` into every `FROM image@sha256:...` line, and pin `snapshot.debian.org` in the probe Dockerfile. Do this before any data is used in the paper (W2, at the pre-registration tag).
- **Keep pcaps (review M5).** Not yet kept. The s_client output is stored in each record (`client_log`). Mount a results directory for pcaps before the corpus run.
- **Cross-check groups on the first real run (review I1).** Compare the group in the capture with the s_client `client_log` (OpenSSL 3.5 `-brief` prints the negotiated group) and record any mismatch here.

## 2026-12-08 Java hybrid TLS (corrects spec assumption "JDK 27 only")
- JEP 527 (hybrid key exchange for TLS 1.3, X25519MLKEM768 first in default named groups) targets JDK 27.
- Oracle's JDK 25.0.5 release notes list "Post-Quantum Hybrid Key Exchange for TLS 1.3" (JDK-8314323), enabled by default and most preferred (https://www.oracle.com/java/technologies/javase/25-0-5-relnotes.html, retrieved 2026-12-08).
- Matches the corpus run: eclipse-temurin:25 (25.0.5.1) observed PQ; eclipse-temurin:21 (21.0.13.1) classical.
- Locked v1 predictor said classical for Temurin 25 (wrong fact). predict_v2 adds the 25.0.5 rule and is labelled post-hoc.

## 2026-12-09 CBOM tool run
- cdxgen actually run: 13.2.0 (ghcr.io/cyclonedx/cdxgen:latest at run time). v13.8.0 tag not pullable. Must be stated in the paper.
- Positive controls added after the main run (S0-control): openssl.cnf-only Groups, classical and hybrid; handshakes confirm both.
