# Wave 1, C0: sealed predictions scored against handshakes (corrected)

Scored by `analysis/score_predictions.py` from the sealed files only (`predictions-batch1..3.jsonl`). The copy of a prediction embedded in a result record is ignored: 176 of 864 records carry one that differs from the sealed file, so it is not evidence of what was predicted. This replaces the "12/16 correct" in `C0-SUMMARY.md`.

Truth per TLS endpoint with status ok: hybrid if P1 selected X25519MLKEM768; classical if P1 selected another group, or P1 failed and P3 completed (P-256-only).

| Unit | n | Predictions correct | "Always classical" correct | Kappa | McNemar exact p |
|---|---|---|---|---|---|
| TLS endpoint | 20 | 16 | 16 | 0.375 | 1.0 |
| Image (first TLS endpoint) | 15 | 13 | 12 | 0.583 | 1.0 |

At default settings the inventory-based prediction does no better than the baseline: so few servers speak TLS by default, and almost all of those are classical, that the base rate decides. This test cannot separate a good predictor from a trivial one, and the paper says so. A prediction test with power needs a condition where hybrid and classical are both common (C2), with predictions sealed before measuring: see the holdout plan in the Loop 3 research plan.
