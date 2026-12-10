# Case-study mechanisms, verified 2026-12-10 (diag/review.sh; log: review-diag.log)

## RHEL-family crypto policy (Section 5.1)
| Image | crypto-policies | DEFAULT `Groups` (opensslcnf back-end, via symlink) | DEFAULT sshd `KexAlgorithms` |
|---|---|---|---|
| UBI 10.3 (httpd-24, nginx-ubi10) | 20260811-1.git4dcd294.el10 | `*?X25519MLKEM768:?x25519_mlkem768:?SecP256r1MLKEM768:?p256_mlkem768:?SecP384r1MLKEM1024:?p384_mlkem1024/*?X25519:?secp256r1:...` (hybrid first) | `mlkem768x25519-sha256,mlkem768nistp256-sha256,mlkem1024nistp384-sha384,curve25519-sha256,...` |
| UBI 9.9 (httpd-24, nginx-ubi9) | 20260714-1.git65b74f7.el9 | `*X25519:secp256r1:X448:secp521r1:secp384r1:ffdhe...` (no hybrid) | `curve25519-sha256,...` (no ML-KEM) |
| Amazon Linux 2023 (nginx, sshd) | 20260224-1.gitea0f072.amzn2023.0.6 | same as UBI 9 | same as UBI 9 |
All: `/etc/pki/tls/openssl.cnf` line 85 `.include = /etc/crypto-policies/back-ends/opensslcnf.config`, a symlink to
`/usr/share/crypto-policies/DEFAULT/opensslcnf.txt`. Handshakes match the policy in every case.

## MySQL (Section 5.2)
- mysql:lts = MySQL 9.7.4, mysql:latest = MySQL 26.10.0; both Oracle Linux 9.9, OpenSSL 3.5.9, link system libssl.so.3.
- **9.7.4**: `include/dh_ecdh_config.h` (tag mysql-9.7.4, lines 296-319, copy in this folder): `set_ecdh()` calls
  `SSL_CTX_set1_groups(ctx, {prime256v1, secp384r1, secp521r1})` - no X25519, no hybrid. No `tls_kex` variable exists.
  Probes: X25519MLKEM768, X25519 -> alert 40; secp256r1, secp384r1 -> complete. Unchanged with
  `OPENSSL_CONF` pointing at a config whose Groups = X25519MLKEM768:X25519:secp256r1.
- **26.10.0**: `set_ecdh()` (dh_ecdh_config.h, MySQL 26.10 source docs) applies, when `tls_kex` is empty (it is),
  `?X25519MLKEM768:?secp384r1MLKEM1024:?secp256r1MLKEM768:?MLKEM512:?MLKEM768/?X25519:?secp384r1:?secp256r1:?secp521r1`
  with `SSL_CTX_set1_groups_list`, replacing the system policy's list. Probes: hybrid, X25519, P-256, P-384 all complete;
  hybrid preferred.
- Both cases: the application calls the OpenSSL group API itself, so the system policy does not decide.

## Pre-registration timing (Section 3)
GitHub activity log for Srimukh99/pqc-container-readiness (server-side push events, `gh api .../activity`):
`2026-12-08T15:41:16Z push 85ea2dc -> c3df680` (predictor + 89-image corpus). First image started 2026-12-08T15:55:02Z.
`harness/static.py` is identical in c3df680 and in both harness commits that ran the scan (bf18a1f, 4c9e077).
What was locked is the predictor code and corpus; each prediction is computed by that code from the image filesystem
and stored with the handshake record. Abstention rule (in that code): no OpenSSL banner/library found for TLS, no OpenSSH
server binary for SSH.
