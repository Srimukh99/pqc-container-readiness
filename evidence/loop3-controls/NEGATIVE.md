# Negative controls and the second-client control check

## Negative controls (`corpus/loop3/controls-negative.csv`)
Deliberately broken setups built from the probe image; the harness must label each correctly rather than invent a result.

| Control | Expected | First run (harness 5a8cb07) | After fix (v4, 3cb3e5e) |
|---|---|---|---|
| Plain HTTP on 443 | no TLS | no TLS: pass | no TLS: pass |
| TLS 1.2-only server | no TLS 1.3 | no TLS 1.3: pass | no TLS 1.3: pass |
| Accepts TCP, never answers | timeout (inconclusive) | **no TLS: FAIL** | timeout: pass |
| Container exits | exited | exited: pass | exited: pass |
| Server requires a client certificate | see note | hybrid, completed | hybrid, completed: pass |

**The hang failure** was a real harness gap: the probe ran the TLS client under `timeout` but did not record its exit code, so a client killed for waiting looked like a server that answered without TLS. v4 records the exit code and labels such endpoints `timeout`. No existing record had a timed-out probe, so no published number changes; the C0 discovery re-check, which re-measures exactly the "open port, no TLS" images, was restarted on v4.

**The client-certificate control:** the expectation written before the run ("inconclusive") was wrong and was corrected after the first run. In TLS 1.3 the key exchange completes before the server checks the client's certificate, so the server's group choice (X25519MLKEM768) is a real measurement; the server rejects the session only afterwards, for authentication. The harness measured correctly; the control shows the method stays valid for servers that require client certificates.

## Second TLS client on the known-answer controls (`results-goprobe-controls.jsonl`)
The Go 1.25 crypto/tls client (no OpenSSL) agreed with OpenSSL's P1 on all six controls: hybrid on nginx-trixie, go124-tls and the late listener (port 7777); X25519 on nginx-bookworm and the classical override; refused by the P-256-only server (it offers only X25519MLKEM768 and X25519).
