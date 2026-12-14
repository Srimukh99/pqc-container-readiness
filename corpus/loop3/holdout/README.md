# Loop 3 C2 holdout: a blind prediction test where the outcome is uncertain

**Why.** At default settings (C0) almost no server speaks TLS, and almost all that do are classical, so sealed predictions score exactly what "always classical" scores (16/20 vs 16/20, `evidence/loop3-wave1/PREDICTION-SCORE.md`). Under C2 (TLS switched on) hybrid and classical are both common, but the wave-1 C2 run had no sealed predictions. This holdout gives the inventory-based predictor a fair, blind test.

**Rule (fixed 2026-12-14, before any digest was resolved).** Docker Official Images (plus valkey/valkey) of the server products that have a C2 recipe; for each, the supported release lines (major or major.minor tags) and, where published, the Alpine variant of the newest lines. A tag that does not resolve is reported as unavailable, not replaced. Images whose digest already appears in a frozen C2 run list are dropped. The list is `c2-holdout-targets.tsv` (65 tags).

**Order of work.** (1) resolve digests (metadata only); (2) freeze the run list; (3) static predictions from the pulled image (harness.restatic) for every image, sealed and pushed; (4) only then, C2 measurement with the same recipes as wave 1 (no recipe sets key-exchange groups), probes P1-P6.

**What it adds.** A powered test of whether inventories predict what servers negotiate, and a release-by-release view of when each product's default changed (operator value).

**Scored.** By `analysis/score_predictions.py`, per endpoint and per image, against the always-classical baseline, with Cohen's kappa and McNemar's exact test. Pre-stated hypothesis: the predictor beats the baseline under C2, and its misses come from applications that use their own TLS runtime or their own group setting.

**Frozen 2026-12-14.** All 65 tags resolved; 6 were dropped because their digest is already in a frozen C2 list (httpd:2.4, redis:8, caddy:2, eclipse-mosquitto:2, memcached:1.6, tomcat:11). Run list `c2-holdout.csv`: 59 images over 15 products. Hashes in `FREEZE.sha256`. Predictions are sealed in `evidence/loop3-holdout/` before any C2 run on these images.
