# Loop 1 (2026-12-10): predict-then-measure on 33 server images

- Pre-registration: `corpus/LOOP1-PREREGISTRATION.md`, frozen at commit bad79f6 (pushed 15:34Z).
- `loop1.log`: predictions complete 16:22:09Z, before the C2 measurement (complete 16:34:10Z).
- `predictions-v2-c2.jsonl`, `predictions-defaults-c2.json`: the frozen predictions.
- `corpus.jsonl`: all handshake records (C2 records carry the locked v1 prediction).
- `loop1.md` (from `analysis/loop1.py`): per-endpoint outcomes and predictor scores.
- `influxdb-launcher-1895-1905.go.txt`: InfluxDB 2's hard-coded CurvePreferences (P-521, P-384, P-256).
