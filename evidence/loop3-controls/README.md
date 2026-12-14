# Loop 3 regression controls: corrected harness (discovery v2)

Run with harness commit cb54d35 (discovery v2 and controls from accf030 onward), list `corpus/loop3/controls-loop3.csv` as it stood at that commit (the late-listener row then used the tag `pqcr-syn/go124-tls:test` with `-e LISTEN_ADDR=:7777 -e START_DELAY=15s`; commit 25d6af9 later gave it its own tag so the runner's image+condition de-duplication can never skip it). Builds: `synthetic/` (nginx on Debian trixie/bookworm, Go 1.24).

| Control | Expected | Port | P1 (hybrid offered first) | P3 (classical only) | Pass |
|---|---|---|---|---|---|
| nginx-trixie (OpenSSL 3.5 defaults) | hybrid | 443 | X25519MLKEM768 | X25519 | yes |
| nginx-bookworm (OpenSSL 3.0) | classical X25519 | 443 | X25519 | X25519 | yes |
| nginx-trixie-classical-override (`ssl_ecdh_curve X25519:prime256v1`) | X25519 | 443 | X25519 | X25519 | yes |
| nginx-trixie-p256only (`ssl_ecdh_curve prime256v1`) | P-256 only | 443 | refused | P-256 | yes |
| go124-tls (Go 1.24 defaults) | hybrid | 443 | X25519MLKEM768 | X25519 | yes |
| go124-tls late listener (starts after 15 s on port 7777, outside the fixed sweep) | hybrid, found by discovery v2 | 7777 | X25519MLKEM768 | X25519 | yes |

The last row is the discovery-v2 regression test: the old discovery swept a fixed port list and stopped two seconds after the first listener, so it could not have found this server. These controls run at the start of every rerun from here on.
