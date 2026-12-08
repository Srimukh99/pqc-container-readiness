# Verification log

Fill each item from a primary source before it is used in the paper (spec §8).

| Item | Expected | Verified value | Source | Date |
|---|---|---|---|---|
| IANA codepoint X25519MLKEM768 | 0x11EC (4588) | | iana.org TLS Supported Groups | |
| IANA codepoint SecP256r1MLKEM768 | 0x11EB (4587) | | iana.org | |
| IANA codepoint SecP384r1MLKEM1024 | 0x11ED (4589) | | iana.org | |
| OpenSSL 3.5 `*` key-share syntax in `-groups` | `*` marks a key share | | SSL_CTX_set1_curves.pod (openssl-3.5) | |
| Probe toolchain versions | OpenSSL 3.5.x, OpenSSH ≥10, ssh-audit 3.9.0 | (paste `synthetic/digests.txt` probe line) | verify.sh | |

## Smoke-run findings

(Record any row of SMOKE_TABLE that does not match. The table itself is never edited.)
