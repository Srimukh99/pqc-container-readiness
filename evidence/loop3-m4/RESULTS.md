# Loop 3 M4: causal test, results

**Run.** 2026-12-15, 04:58-05:21 UTC, code 74818c2. The M8 eBPF observer (bpftrace, Tetragon, eCapture) watched every run.
- Raw records: `results/results-m4-causal.jsonl` (SHA256SUMS).
- Predictions: sealed before the run in `PREDICTIONS.md`.

| Image | Run | Setting | P1 (completed) | P3 | P6 | Server call seen by eBPF | Prediction |
|---|---|---|---|---|---|---|---|
| postgres:18 | A default | ssl_groups default | X25519 | X25519 | none | app: X25519:prime256v1 | met |
| | B | ssl_groups=X25519MLKEM768:X25519:prime256v1 | **X25519MLKEM768** | X25519 | X25519MLKEM768 | app: X25519MLKEM768:X25519:prime256v1 | met |
| | A2 restore | default | X25519 | X25519 | none | app: X25519:prime256v1 | met |
| postgres:18-alpine | A / B / A2 | as above | X25519 / **X25519MLKEM768** / X25519 | X25519 | none / X25519MLKEM768 / none | as above | met |
| postgres:17, postgres:16 | A default | ssl_ecdh_curve default | none (P-256 only) | P-256 | none | legacy call, prime256v1 | met |
| | B | ssl_ecdh_curve=X25519MLKEM768 | server does not start | | | | met: `FATAL: ECDH: unrecognized curve name: X25519MLKEM768` |
| | C | ssl_ecdh_curve=X25519 | server does not start | | | | **not met**: predicted X25519; the server stops with `FATAL: ECDH: could not create key` |
| | A2 restore | default | none (P-256 only) | P-256 | none | legacy call, prime256v1 | met |
| nginx:1.29 | A default | no ssl_ecdh_curve | X25519MLKEM768 | X25519 | X25519MLKEM768 | none (library default) | met |
| | B | ssl_ecdh_curve prime256v1 | none (P-256 only) | P-256 | none | app: prime256v1 | met |
| | A2 restore | default | X25519MLKEM768 | X25519 | X25519MLKEM768 | none | met |

## What it shows

**One setting moves the result both ways.** Everything else was held fixed, and reverting the setting restored the original result:
- PostgreSQL 18 went from classical to hybrid and back, on both Debian and Alpine.
- nginx went from hybrid to P-256 only and back.

The eBPF trace shows the server passing exactly the configured list each time.

**PostgreSQL 13-17 cannot be configured into post-quantum key exchange at all, nor into X25519.** Their `ssl_ecdh_curve` setting takes one curve name and builds an EC key from it with `EC_KEY_new_by_curve_name`.
- A hybrid name is unknown: `unrecognized curve name`.
- X25519 is not a curve that call can build: `could not create key`.

A follow-up run (`results/m4-pglogs.txt`) confirms both messages, and shows that `secp384r1` starts normally. On these releases the only choices are NIST curves, so upgrading to 18 is the only route to the hybrid.

**The one missed prediction (run C) is reported as missed.** It was wrong in the direction of a stronger finding.
