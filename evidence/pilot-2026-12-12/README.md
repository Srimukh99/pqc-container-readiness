# Pilot, 2026-12-11/12 (separate task; not pre-registered)

Recorded from the handoff note of a separate research task. Its raw captures are **not** in this repository, so
these results are leads for the loop 3 corpus, not data for the paper. Every image below is re-measured under the
frozen loop 3 harness before anything is reported.

Setup as reported: eight digest-pinned linux/arm64 images on the user's Mac, isolated Docker networks, no published
ports. TLS 1.3 key exchange under the tested settings only, with no claims about production defaults or certificate
authentication. 64 non-Docker tests passed in the cloud and 11 Docker controls passed on the Mac.

| Image / service | Port(s) | P1 result | Classical-only control |
|---|---|---|---|
| Valkey 8.1.13 (TLS on, no group override) | 6379 | X25519MLKEM768 | X25519 |
| Valkey 9.2.2 (TLS on, no group override) | 6379 | X25519MLKEM768 | X25519 |
| Dovecot | IMAPS 31993 | X25519MLKEM768 | X25519 |
| ASP.NET Kestrel sample | HTTPS 8443 | X25519MLKEM768 | X25519 |
| EMQX 5.8.8 | MQTT/TLS 8883 | X25519 (classical) | — |
| Alertmanager 0.28.1 | 8443 | X25519 (classical) | — |
| Pushgateway 1.11.1 | 8443 | X25519 (classical) | — |
| Maddy 0.7 (one image, five listeners) | implicit TLS 465/993; STARTTLS 25/587 (SMTP), 143 (IMAP) | X25519 (classical) | — |

Unmeasured: Kafka 4.3.2 and HiveMQ CE 2026.5 (downloads did not finish; no handshake). Supplemental version
comparisons are excluded from the eight-image tally.

Leads for loop 3:
- EMQX (Erlang/OTP): consistent with an application or OTP-level group list. Check the survey.
- Alertmanager and Pushgateway (Go): classical, despite Go >= 1.24 defaulting to hybrid. Likely an older Go toolchain or an explicit `CurvePreferences` (e.g. exporter-toolkit). Check the survey and the Go version in the binary.
- Maddy (Go): same question.
- .NET Kestrel hybrid: shows that the .NET runtime on Linux follows OpenSSL 3.5 defaults.
