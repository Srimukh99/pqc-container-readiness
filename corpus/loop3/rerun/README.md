# Loop 3 targeted rerun with the frozen, corrected harness

**Harness frozen:** branch `freeze/loop3-harness-v3` (re-frozen after classification v2: a group counts only for a completed handshake; a timeout is inconclusive; support (P6) is kept apart from preference (P1); a silent close counts as a refusal only when the classical probe completed on the same port). `freeze/loop3-harness-v2` is superseded. Changes since the original runs: discovery v2 (listening sockets read from the target's network namespace; wait for a stable port set; loopback-only listeners noted), handshake-completion check, TLS 1.2 ServerHello parsing fix, opt-in probes T12 and P7. Regression controls (`corpus/loop3/controls-loop3.csv`) run first in every rerun and must all pass (`evidence/loop3-controls/`).

**What is rerun, and why**
| List | Images | Why |
|---|---|---|
| `corpus/loop3/c2-wave1.csv`, `c2-w25.csv`, `c2-proxies.csv` | 95 + 26 + 12 | the C2 headline numbers, with the frozen harness and controls |
| `corpus/loop3/holdout/c2-holdout.csv` | 59 | the blind-test headline (predictions stay as sealed in 1d85340) |
| `rerun/c0-discovery-wave1.csv` | 265 | C0 images that stayed up but showed no listener or no TLS on the old discovery |
| `rerun/c0-discovery-w25.csv` | 448 | the same for waves 2-5 |

Not rerun: images that exited at start (discovery cannot change them) and C0 images already measured as TLS. The first-run results stay in the record; reruns are reported side by side, and every difference is listed.

**Second TLS client (G1).** `g1-second-client.csv` (all 192 C2 and holdout servers) is run with profiles P1, P3 and G1 (Go 1.25 crypto/tls, no OpenSSL, offering X25519MLKEM768 then X25519, like P1) at commit 1a67289, so OpenSSL's and Go's answers come from the same server start. The Go probe matched OpenSSL on all six controls before this run (`results-goprobe-controls.jsonl`).

**Harness v4 (freeze/loop3-harness-v4).** The negative controls showed that a server which accepts TCP and never answers was labelled "no TLS": the probe's `timeout` exit code was not recorded. v4 records it (exit 124 = timed out) and labels such endpoints `timeout` (inconclusive). The C0 discovery re-check (`c0-discovery-*.csv`, which re-measures exactly the "open port, no TLS" images) was stopped on v3 and restarted on v4. The C2 and holdout reruns stay on v3: every one of those servers completes TLS handshakes, so a hang cannot occur there.

**Second-client MySQL fix.** The first G1 pass (Go probe at 2e19991) failed on every MySQL/MariaDB port with "first record does not look like a TLS handshake" while OpenSSL's MySQL STARTTLS succeeded on the same servers: the Go probe's SSLRequest packet carried too few capability flags. Commit with this note sends the exact SSLRequest bytes OpenSSL sends. After the G1 pass finishes, the probe is rebuilt and only the MySQL/MariaDB endpoints are rerun; both passes are kept and reported.
