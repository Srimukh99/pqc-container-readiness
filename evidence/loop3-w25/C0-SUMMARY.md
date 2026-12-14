# Waves 2-5, C0 (default settings): summary

All 1,808 images in `corpus/loop3/c4-wave2-5.csv` measured; predictions were sealed in six batches before each was measured (`predictions-batch1..6.jsonl`). Raw records: `results/` (1,844 endpoint records, `results/SHA256SUMS`). Numbers below come from `analysis.c2_summary.classify` and `analysis.score_predictions` over those files.

**Per image (best endpoint):** exited at start 1,270; open port without TLS 276; no listener 172; error 78; TLS without TLS 1.3 3; **TLS 1.3 up 9**. No SSH server answered.

**The 9 TLS images:**

| Image | Result |
|---|---|
| portainer/portainer-ce:latest, portainer/portainer-ee:latest | hybrid (X25519MLKEM768) |
| portainer/portainer:latest (older line) | classical, X25519 |
| Iron Bank cisco/nso, microfocus/fortify-2fa, opensensorhub/socom-osh-node | classical, X25519 |
| Iron Bank neuvector/manager | classical, P-256 only |
| newrelic/k8s-metadata-injection, zabbix/zabbix-proxy-sqlite3 | handshake refused for every offer (TLS alert 40 on P1 and P3); most likely a client certificate or PSK is required. Not classified |

**Sealed predictions vs handshakes (7 classifiable endpoints):** 7/7 correct; always-classical 5/7; kappa 1.0; McNemar exact p = 0.5. Too few TLS endpoints at default settings for a powered test, as in wave 1; the powered test is the C2 holdout (`evidence/loop3-holdout/SCORE.md`).

**Reading:** at default settings, waves 2-5 (the long tail of Docker Hub and most of Iron Bank) almost never serve TLS at all: 9 of 1,808 images (0.5%), and 2 of those negotiate the hybrid. Most images need configuration or companion services before they start (1,270 exited).
