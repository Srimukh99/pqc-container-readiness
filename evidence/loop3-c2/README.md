# Loop 3, condition C2-tls (TLS switched on): raw results

Each line is one endpoint record from the harness (`harness/run_image.py`), with the probe outputs, the selected group and the raw `openssl s_client` log. Run lists are frozen in `corpus/loop3/LOOP3-FREEZE-C2.md` (wave 1) and `corpus/loop3/LOOP3-FREEZE-C2-W25.md` (waves 2-5 servers, proxies).

| Files | Run list | Probes |
|---|---|---|
| `results-c2-w1..w3.jsonl` | `c2-wave1.csv` (95 images) | P1-P6 |
| `results-c2-w25-w*.jsonl` | `c2-w25.csv` (26) | P1-P6 |
| `results-c2-px-w1.jsonl` | `c2-proxies.csv` (12) | P1-P6 |
| `results-c2-t12b-w*.jsonl` | `c2-wave1.csv` (95) | T12 (TLS 1.2 acceptance), after the parser fix in 394a0a4 |

The first T12 pass (before 394a0a4) recorded TLS 1.2 ServerHellos as "no TLS"; it is invalid and not included. `SHA256SUMS` covers every file here.
