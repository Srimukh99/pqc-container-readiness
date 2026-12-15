# Rerun on the frozen harness (v3) against the first run

Raw rerun files: `v3/` (SHA256SUMS). Harness: `freeze/loop3-harness-v3` (c3520bc); regression controls 6/6 passed first (`v3/results-v3-controls.jsonl`). Classes from `analysis.c2_summary.classify_v2` (completed handshakes only, timeouts inconclusive, support vs preference).

| Set | First run | Rerun | Differences |
|---|---|---|---|
| Wave-1 C2 servers | 93 TLS: 52 hybrid, 30 X25519, 11 P-256 only | **95 TLS: 54 hybrid, 30 X25519, 11 P-256 only** | 2 (below) |
| Waves 2-5 C2 servers | 26: 3 hybrid, 8 X25519, 14 P-256 only, 1 inconclusive | identical | none |
| Proxies | 12: 4 hybrid, 8 X25519 | identical | none |
| Blind holdout (59) | 26 hybrid, 23 X25519, 10 P-256 only; predictor 50/59, baseline 33/59, library rule 47/59 | identical, same scores (kappa 0.702, McNemar p = 0.006; vs library p = 0.25) | none |

**The two differences** are `grafana/grafana:latest` and `registry1.dso.mil/ironbank/opensource/grafana/grafana:latest` (same digests in both runs). The first run recorded them as **no listener**: the old discovery stopped looking before Grafana's slow start finished. Discovery v2 (wait for a stable set of listening sockets) found Grafana on port 3000 in the rerun, and both negotiate X25519MLKEM768. This is the discovery fix recovering two real servers, not a change in the servers. It also corrects an earlier note in `CLAIMS.md` that called these two "Grafana images without TLS 1.3"; they were never measured as such.

**Two independent readings in the rerun:** packet capture vs OpenSSL log agree on all 698 completed TLS 1.3 handshakes, 0 disagree (`analysis.cross_check`).

Wave-1 C2 headline from here on (rerun, frozen harness): **95 servers: 54 hybrid, 30 classical X25519, 11 P-256 only.**

## Second client (Go crypto/tls) on the C2 servers

Raw files: `g1/` (SHA256SUMS). Code: 2e19991 (Go probe offering X25519MLKEM768 then X25519, TLS 1.3 only). 192 images, 255 endpoints; 55 endpoints had no second-client reading (STARTTLS protocols the Go probe does not speak). Scored by `analysis.g1_compare` against the OpenSSL P1 probe, counting P1 only when its handshake completed (`g1/G1-COMPARE.json`):

| Category | Endpoints |
|---|---|
| Both completed, **same group** | **116** |
| Both completed, different group | **0** |
| Neither completed (port without TLS, or no shared group, e.g. P-256-only servers) | 77 |
| Go client failed, P1 completed | 7 |

**The 7 are all MySQL/MariaDB on port 3306 and are a bug in the Go probe, not the servers.** Its MySQL SSLRequest carried too few capability flags, so the server never switched to TLS ("first record does not look like a TLS handshake"). The fix is 6b97719: it sends OpenSSL's exact SSLRequest bytes, and it was checked against the stand-in listener. A rerun of the 18 MySQL/MariaDB/Percona rows with the fixed probe is queued.

## C0 discovery re-check (harness v4)

Raw files: `v4-disc/` (SHA256SUMS). Harness: `freeze/loop3-harness-v4` (3cb3e5e). Re-checked: the 713 C0 images that stayed up but showed no listener or no TLS on the old discovery (`corpus/loop3/rerun/c0-discovery-*.csv`). 104 images whose download failed in the main pass (Docker Hub and Registry1 network errors) were retried in a separate pass (`v4-disc-retry.csv`), and every retry downloaded. No image is left unmeasured. Scored by `analysis.disc_compare` (`v4-disc/DISC-COMPARE.json`).

| First run → v4 | Images |
|---|---|
| unchanged | 545 (no TLS 392, no listener 153) |
| no TLS or no listener → **timeout** (now inconclusive, never "no TLS") | 64 |
| no listener → open port without TLS | 77 |
| → **TLS found** | 8 |
| → exited at start on this run | 18 |
| no TLS → no listener | 1 |

**The 8 newly found TLS servers** (discovery v2 waits for a stable set of listening sockets): hybrid: `hashicorp/consul:latest` (8503), Iron Bank Traefik (80, 8080), Iron Bank pingdelegator (6443); classical X25519: `consul:1.15.4` (8503), Iron Bank OWASP ZAP (8080, 41815); P-256 only: Iron Bank Twistlock console (8083, 8084); inconclusive: `hashicorp/vault:latest` and Iron Bank OpenBao on 8201, a cluster port that completes no handshake with an anonymous client.

**C0 headline, per image, with the re-checked images' v4 status** (others keep the first run):

| | TLS 1.3 up | open port, no TLS | no listener | timeout | exited | TLS without 1.3 | error (first run, not re-checked) |
|---|---|---|---|---|---|---|---|
| Wave 1 (805) | 23 | 188 | 45 | 22 | 502 | 2 | 23 |
| Waves 2-5 (1,808) | 12 | 281 | 109 | 42 | 1,283 | 3 | 78 |

## Second client, MySQL/MariaDB: root cause corrected

The note above blamed the Go probe's SSLRequest bytes. That was wrong. The v2 rerun with OpenSSL's exact bytes (6b97719) still failed on all 12 MySQL/MariaDB 3306 endpoints (`g1/results-g1v2-mysql.jsonl`, `G1V2-MYSQL-COMPARE.json`). The real cause was in the harness: the Go client's pre-TLS step was chosen from the corpus row's STARTTLS override only, so a MySQL port with no override got none and sent a ClientHello straight into MySQL's greeting. OpenSSL's probe used the port map and was unaffected. Fixed in d0c1073 (the Go client now uses the same resolved protocol as OpenSSL, with a unit test). A rerun of the 35 MySQL, MariaDB, Percona and PostgreSQL rows is queued. No OpenSSL result changes: this affects only the second client.

**Rerun with the fix (d0c1073), 35 MySQL, MariaDB, Percona and PostgreSQL rows** (`g1/results-g1v3-db.jsonl`, `G1V3-DB-COMPARE.json`): 18 endpoints completed with the same group as OpenSSL P1, 0 with a different group, 23 completed neither, 0 Go-client failures. **Second client, all C2 servers combined** (first pass for the other products, this rerun for the database rows): **129 same group, 0 different, 90 neither completed, 0 unexplained failures.**
