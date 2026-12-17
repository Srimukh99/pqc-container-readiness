# Claims ledger: every number and where it comes from

**This file is the single source of truth.** Every number in the manuscript, README, docs and messages must appear here. Each number is produced by a script from files committed in this repository. `analysis/check_numbers.py` checks the manuscript against this file.

Every C2 number used in the paper, README or messages must appear here, produced by a script from files committed in this repository (raw result files are committed since 1bd8f8e; earlier commits held only their checksums, because `.gitignore` excluded `results/`). Regenerate: `python -m analysis.c2_summary evidence/loop3-c2/results > evidence/loop3-c2/SUMMARY.json`. The unit is the image (its best TLS endpoint), unless a row says endpoint.

**Types.**
- **blind:** predictions were sealed on GitHub before measurement.
- **causal:** the same image, with one setting changed and then reverted; predictions sealed first.
- **validation:** checks of the measurement itself.
- **descriptive:** measured counts.
- **post-hoc:** built after seeing the data.

Rows that start with "..." continue the row above them. Superseded numbers are kept at the end, with their replacement.

## Blind tests (predictions sealed before measurement)

| Claim | Number | Source |
|---|---|---|
| C0 sealed predictions vs always-classical baseline | 16/20 vs 16/20 endpoints; kappa 0.375; McNemar p = 1.0 | `evidence/loop3-wave1/PREDICTION-SCORE.json` |
| C2 holdout, blind (59 official images, predictions sealed 1d85340) | predictor 50/59 vs always-classical 33/59; kappa 0.702; McNemar exact p = 0.006 | `evidence/loop3-holdout/SCORE.json` |
| ... misses | 9, all PostgreSQL (own group setting overrides OpenSSL) | `evidence/loop3-holdout/SCORE.md` |
| ... measured classes | 26 hybrid, 23 X25519, 10 P-256 only | `python -m analysis.c2_summary evidence/loop3-holdout/results/results-*.jsonl` |
| ... vs the naive library-version rule (system OpenSSL >= 3.5 means hybrid) | predictor 50/59 vs rule 47/59; discordant 3 vs 0 (the 3 MySQL images); McNemar p = 0.25 | SCORE.json `vs_library_baseline` |
| ... by product | 14 of 15 products fully correct; the one exception is PostgreSQL (application override) | SCORE.json `vs_library_baseline.by_product` |
| ... caution | The predictor is right about MySQL for the wrong reason: it reads the crypto-policy Groups list, but MySQL measures P-256-only, its own override | SCORE.md |
| Waves 2-5 C0 sealed predictions | 7/7 vs baseline 5/7; McNemar p = 0.5 (underpowered) | `evidence/loop3-w25/PREDICTION-SCORE.json` |
| Server-side eBPF (bpftrace; Tetragon v1.7.0; eCapture v2.12.1), 53-row subset, predictions sealed before the run | 47 observed (6 no arm64 build); mechanism matches sealed prediction 43/47; Tetragon = bpftrace 42/42; eCapture ServerHello = probes 40/40, 0 disagree (7 no capture) | `evidence/loop3-ebpf/README.md`, `SUMMARY.md` |
| ... PostgreSQL mechanism | 13-17: legacy single-curve call with prime256v1 (6/6); 18: server sets X25519:prime256v1 (3/3) | same |
| ... MySQL mechanism | 8.0/8.4/9/Bitnami: server sets prime256v1:secp384r1:secp521r1, overriding the OS crypto policy; current `mysql:latest` sets a hybrid-first list and negotiates X25519MLKEM768 | same |
| ... Chainguard | nginx and PostgreSQL 19 (OpenSSL 4): groups from Chainguard's openssl.cnf, post-quantum first | same |

## Causal tests (one setting changed, then reverted; predictions sealed)

| Claim | Number | Source |
|---|---|---|
| M4 causal test (same image, library, certificate and probes; one setting changed, then reverted; eBPF on every run) | PostgreSQL 18 and 18-alpine: X25519 -> X25519MLKEM768 with ssl_groups=X25519MLKEM768:X25519:prime256v1 -> X25519 on revert; nginx 1.29: hybrid -> P-256 only with ssl_ecdh_curve prime256v1 -> hybrid on revert; 9 of 9 PostgreSQL-18/nginx runs as predicted | `evidence/loop3-m4/RESULTS.md` |
| ... PostgreSQL 16 and 17 | cannot be configured to the hybrid or to X25519: the server refuses to start (FATAL "unrecognized curve name" / "could not create key"); secp384r1 starts. Prediction for X25519 was wrong (predicted it would work) | same, `results/m4-pglogs.txt` |
| Istio 1.31 causal test: meshConfig.tlsDefaults.ecdhCurves=[X25519MLKEM768, X25519], then reverted | ingress gateway: X25519 -> X25519MLKEM768 -> X25519 (hybrid-alone offer: fails -> completes -> fails); sidecar STRICT mTLS: X25519 in all three runs; all sealed predictions met | `evidence/loop3-k8s/README.md` (M10b), `istio-causal/` |

## Validation of the measurement

| Claim | Number | Source |
|---|---|---|
| Classification v2 (completed handshakes only, timeouts inconclusive, support vs preference) applied to all C2 and holdout data | headline numbers unchanged: every counted group came from a completed handshake; no timeouts; no server supports the hybrid without preferring it; one 2019 Grafana image is inconclusive (was unclassified) | SUMMARY.json `image_class_v2`; `harness.record.classify_endpoint` |
| Two independent readings (packet capture vs OpenSSL client log), all loop-3 TLS 1.3 probes | 796 agree, 0 disagree | `evidence/CROSS-CHECK.md`, `analysis/cross_check.py` |
| Known-answer controls (6) and negative controls (5) on the frozen harness | 6/6 and 5/5 pass (v4); one harness gap found and fixed (hang labelled no-TLS); one control expectation corrected and documented | `evidence/loop3-controls/README.md`, `NEGATIVE.md` |
| Second TLS client (Go crypto/tls) on the controls | 6/6 agree with OpenSSL | `evidence/loop3-controls/results/results-goprobe-controls.jsonl` |
| Frozen-harness rerun (v3) of all C2 and holdout servers | wave 1 now 95 TLS: 54 hybrid, 30 X25519, 11 P-256 only (+2 Grafana recovered by discovery v2); waves 2-5, proxies and holdout identical; holdout scores identical | `evidence/loop3-rerun/COMPARISON.md` |
| Two readings in the rerun | 698 agree, 0 disagree | same |
| Second client (Go crypto/tls), all C2 servers (database rows from the d0c1073 rerun) | 129 endpoints completed with the same group as OpenSSL P1, 0 with a different group; 90 neither completed; 0 unexplained failures. (First pass: 7 MySQL/MariaDB failures from a harness bug, fixed in d0c1073; an earlier note blaming the probe bytes was wrong) | `evidence/loop3-rerun/g1/G1-COMPARE.json`, `G1V3-DB-COMPARE.json`, `COMPARISON.md` |
| C0 discovery re-check (v4) of 713 images | 8 newly found TLS servers (3 hybrid, 2 X25519, 1 P-256 only, 2 inconclusive); 64 now timeout (inconclusive); 77 no listener -> open port without TLS; every image measured after a retry pass | `evidence/loop3-rerun/v4-disc/DISC-COMPARE.json`, `COMPARISON.md` |

## Descriptive measurements

| Claim | Number | Source |
|---|---|---|
| Waves 2-5 C2 images (almost all Iron Bank) | 26: hybrid 3, X25519 8, P-256 only 14, unclassified 1 | `waves2_5.image_class` |
| Proxies (Istio Envoy, ingress-nginx, oauth2-proxy) | 12: hybrid 4, X25519 8 | `proxies.image_class` |
| P-256-only images in all C2 lists | 25, of which 21 Iron Bank | `p256_only_images` (all groups) |
| P-256-only images that accept SecP256r1MLKEM768 (P7) | 0 of 25 (all 25 pick P-256). One already-hybrid image (Iron Bank grafana-plugins) also accepts it | SUMMARY.json `p7_check` |
| Wave-1 endpoints accepting CNSA 2.0 key establishment | 29 of 101 accept SecP384r1MLKEM1024 (P5); 13 of those also pure ML-KEM-1024 (P4) | `wave1.endpoint_cnsa` |
| Waves 2-5 / proxies endpoints accepting CNSA 2.0 | 1 of 26 / 0 of 12 | `endpoint_cnsa` |
| Wave-1 C2 images that accept TLS 1.2 | 95 of 95 (the full C2 list). Correction: the 2 images missing from the 93 were not "without TLS 1.3"; the first run's old discovery missed them (no listener); the frozen-harness rerun found both on port 3000, hybrid | `results-c2-t12b-w*.jsonl`: T12 outcome `server_hello` |
| Clients offering X25519MLKEM768 (and a hybrid key share) | 29 of 43; CNSA 2.0 groups 0 of 43 | `evidence/loop3-clients/SUMMARY.json` |
| psql (libpq) offers the hybrid while every PostgreSQL server refuses it | 8 of 8 psql; servers P-256 only (13-17) or X25519 (18) | `evidence/loop3-clients/SUMMARY.md` + holdout SCORE.md |
| Default connections that end post-quantum (holdout products) | Valkey 7.2-9 and Redis on Alpine only | `evidence/loop3-clients/SUMMARY.md` |
| Wave-1 C2 by publisher after the rerun (hybrid / X25519 / P-256 only), used in the manuscript's Figure 2 | Chainguard 7/0/0; other Docker Hub 25/5/1; Bitnami 8/12/2; Iron Bank 14/13/8 (95 servers) | `classify_v2` per image over `evidence/loop3-rerun/v3/results-v3-c2w1-w*.jsonl`, `publisher()` from `analysis/c2_summary.py` |
| C0 headline per image after the re-check | wave 1 (805): TLS 1.3 up 23, no TLS 188, no listener 45, timeout 22, exited 502, no TLS 1.3 2, error 23; waves 2-5 (1,808): TLS 1.3 up 12, no TLS 281, no listener 109, timeout 42, exited 1,283, no TLS 1.3 3, error 78 | same |
| C2 class by publisher (frozen-harness rerun + holdout, 179 images), P-256-only share with Wilson 95% CI | Iron Bank 21/59 (25-48%); Docker Hub 11/90 (7-21%); Bitnami 3/23 (5-32%); Chainguard 0/7 (0-35%) | `evidence/loop3-c2/PUBLISHER-MATCHED.json`, `analysis/publisher_matched.py` |
| ... product-matched (17 products Iron Bank and another publisher both ship) | P-256 only: Iron Bank 8/31 vs others 8/85, Fisher exact p = 0.033; excluding PostgreSQL (P-256 only everywhere up to 17): 7/28 vs 0/73; per product, Iron Bank worse in 6, better in 1, equal in 10 | same (exclusion and per-product counts computed from `matched_products`) |
| Iron Bank crypto policy (files read from the 59 C2 images) | FIPS 39, FIPS:STIG 5, DEFAULT 2, fips=yes openssl.cnf 7, none 6; under a NIST-curves-only Groups line: 20 P-256 only, 4 X25519, 8 hybrid; 20 of the 21 Iron Bank P-256-only images run under that line; the 12 that escape it are Go servers (9) or set their own groups (Kong, 2x OpenLDAP) | `evidence/loop3-policy/README.md`, `IB-POLICY.json` |
| Kubernetes termination point (same nginx:1.29 backend; in-cluster OpenSSL 3.5 client; ClusterIP only) | app TLS: hybrid; app P-256-only: P-256; ingress-nginx v1.15.1 (also in front of the P-256-only app): hybrid; Traefik v3.7: hybrid; Istio 1.31 ingress gateway: X25519 (hybrid-only offer fails); Istio 1.31 sidecar STRICT mTLS: X25519 via HelloRetryRequest (hybrid-only fails) | `evidence/loop3-k8s/README.md`, `results.jsonl`, `mesh-direct.txt` |

## Post-hoc analyses (rules written after seeing the data; not evidence of predictive power)

| Claim | Number | Source |
|---|---|---|
| CBOM key-exchange claim by layer vs 179 C2 images (NOT blind: rules written after measurement) | released tools 0 covered; library only 128/168 correct, 37 false PQ; + config v1 122/170; + app v1 130/161; + config v2 145/171; + config v2 + app 149/162 (92%), 7 false PQ, 6 false classical, 17 unknown | `evidence/loop3-m6/README.md`, `LAYERS.json` |

## Corpus

| Claim | Number | Source |
|---|---|---|
| Loop 3 universe (public catalogues fetched 12 December 2026) | 2,760 products; 2,353 applications after the pre-registered exclusions | `corpus/loop3/candidates.csv` (2,760 rows; 2,353 with decision `include`), `corpus/loop3/RULES.md` |
| Images measured at C0 | 2,613 = wave 1 805 + waves 2-5 1,808 | `corpus/loop3/c4-wave1.csv`, `corpus/loop3/c4-wave2-5.csv` |
| M9 product-disjoint holdout (design; not yet measured) | 33 eligible families; 89 images pinned by digest; 7 unavailable | `corpus/loop3/m9/eligible.csv`, `images.csv`, `unavailable.csv`; `analysis/m9_eligible.py` |
| Wave 1 sealed predictions, batch 1 (commit 29fe739) | 504 images (995 prediction rows) | `evidence/loop3-wave1/predictions-batch1.jsonl` |
| Loop 2 blind test | 23 images chosen by rule from Docker Hub's top 100; predictions pushed in f30bd89 | `evidence/loop2/corpus.jsonl`, `corpus/c3.csv` |
| Test suite | 277 tests pass (`pytest tests`) | run 15 December 2026 |
| Iron Bank images on a FIPS-family crypto policy | 44 = FIPS 39 + FIPS:STIG 5 | row "Iron Bank crypto policy" |

## External figures (from cited sources, opened 14-15 December 2026)

| Figure | Number | Source |
|---|---|---|
| CryptoCensus scan of Docker Hub | 11,962 images; one in fifteen includes a library that supports post-quantum algorithms; none holds a post-quantum key or certificate | Kapelinski and Kreutz, SBSeg 2026 |
| Dubey and Varshney | 32,011 domains | arXiv:2606.16473 |
| Delgado, ePrint 2026/866 | 29 controlled scenarios; 1,000 public targets; 2,000 fresh probes | eprint.iacr.org/2026/866 |
| Mind the Gap | 1 million domains; 11 vantage points; 3 rounds | arXiv:2607.29005 |
| Venue limits (ComMag special issue) | 5,500 words; 6 figures or tables; deadline 15 February 2027 | call for papers |

## M9 blind holdout

All rows are blind results from `python -m analysis.m9_score`, using the sealed predictions, P3 inclusion records, C2 records and observer results in `evidence/loop3-m9/`. See `SCORE.json` for per-family counts and all misses. The inventory cohort is derived from `corpus/loop3/m9/images.csv`.

| Claim | Result |
|---|---|
| Selection | 89 rows, 87 digests, 67 accepted, 20 excluded, 30 families |
| Wire | 36 hybrid, 22 X25519, 7 P-256 only, 2 hybrid supported but not preferred |
| Revised | 48/62 (77.4%, Wilson 95% 65.6% to 86.0%, kappa 0.543), 5 unknown, 9 false hybrid, 5 false classical |
| Library | 45/62 (72.6%), 5 unknown, 15 false hybrid, 2 false classical |
| Paired | 8 vs 5, 13 discordant, minimum 15, underpowered, exact p = 0.581 |
| Constant classical | 29/62 on common subset, 28 vs 9, p = 0.0026 |
| Family sensitivity | +10.6 percentage points, leave-one-out +7.5 to +12.6 |
| Observer coverage | 45 of 49 arm64 |

## Independent reconstruction and post-hoc checks

The primary score and original mechanism score remain as reported above. The following are additional analyses. Reproduce with `python3 analysis/m9_independent_audit.py` using Git history through d38f14e and `python3 evidence/loop3-m9-followup/check.py`. See `evidence/loop3-m9-followup/audit.txt` and `check.txt`.

| Type | Scope | Result |
|---|---|---|
| Validation | Earlier mechanism matches excluding invisible calls | 38/42 with origin assigned, 34/38 after also excluding synthetic controls |
| Descriptive | M9 observer | 45 completed, 8 assigned origin, 37 unobserved, 4 failed listener stages. Repeat P1 matched 48/48 jointly completed image/port pairs |
| Descriptive | M9 mixed and hybrid-only offers | 38/67 completed hybrid alone, 36 selected hybrid in mixed. Hybrid alone completed on 44/82 classified listeners, 40 selected it in mixed and 4 took X25519. No mixed binary outcomes among 14 multi-listener images |
| Validation | Targeted post-hoc Go 1.25.14 follow-up on exceptional listeners | 2 controls, 4 listeners, 16 fresh connections, 8 mixed X25519 and 8 hybrid-only X25519MLKEM768. Selected cases, outside M9 estimation |
| Descriptive | Positive predictions | Layered 28 correct of 37 positives, library 31 of 46. Of 87 distinct digests, 67 passed P3 (49 native and 18 emulated) |
| Post-hoc | Earlier C0 exposure | 29 same digests, 3 completed earlier P1. Excluding these 3 gives 47/60 vs 44/60. Excluding all 29 gives 27/35 vs 22/35 |
| Post-hoc | Family sign flips | 7 better, 4 worse, 19 tied. Exact two-sided p = 0.139 versus library, 0.075 versus constant |

## Exploratory installed library audit after M9

See evidence/loop3-library-identity/report.txt and verify.py. No change to M9 predictions or outcomes.

| Scope | Measurement | Result |
|---|---|---|
| System libraries | 54 of 67 images eligible, 27 architecture and hash groups | 5 mixed groups containing 27 images, minimum 9 forced errors |
| Also regular openssl.cnf | 29 groups | 5 mixed groups containing 26 images, minimum 8 forced errors |
| Conditional wins assuming independent pairs | 8 of 13 | 61.5%, exact 95% interval 31.6% to 86.1% |

## Exploratory paired losses and runtime cases

The frozen M9 common answers yield 7 false hybrid claims corrected and 1 introduced, plus 1 missed hybrid recovered and 4 introduced. The paired gain is 4.8 percentage points. The sample cost crossover is 0.50 with image weighting and 0.25 with equal family weights (evidence/loop3-runtime-cases/tradeoff.py and tradeoff.txt). No cost ratio was specified for a confirmatory test.

Fusion (Go 1.26.11, system 3.3.2) and OpenWA (system 3.0.22, Node OpenSSL 3.5.10) are excluded examples from ongoing M10, without outcome labels. See evidence/loop3-runtime-cases, manuscript references 12 through 15 and the pinned source revisions.

## M13 and exploratory false assurances

Registered local synthetic Go 1.24 control (17f2099a08077f0ee15c83981cae0a71bea648f4). See evidence/loop3-m13/results.txt and verify.py. Six launches on one image. Both mixed clients agreed across all six, with hybrid on four and X25519 on the two disabled launches. P3 always chose X25519 and P6 returned alert 40 twice. No predictive sample increase.

Exploratory M9 classical outcomes gave 7 corrected and 1 introduced false hybrid claims, two-sided exact paired p = 0.0703 (evidence/loop3-m13/false_assurance.py).

## Superseded numbers (kept so earlier statements can be traced)

| Claim | Old number | Replaced by | Source |
|---|---|---|---|
| Wave-1 images with TLS up under C2 | 93 (101 TLS endpoints) | 95 after the frozen-harness rerun | SUMMARY.json `wave1.images`, `.endpoints` |
| ... choose X25519MLKEM768 when offered with X25519 (P1) | 52 | 54 after the rerun | `wave1.image_class.hybrid` |
| ... stay classical with X25519 | 30 | 30 (unchanged) | `wave1.image_class.classical_x25519` |
| ... accept only P-256 (refuse every X25519/PQ-only offer) | 11 | 11 (unchanged) | `wave1.image_class.p256_only` |
| Wave-1 by publisher (hybrid / X25519 / P-256 only) | Chainguard 7/0/0; other Docker Hub 24/5/1; Bitnami 8/12/2; Iron Bank 13/13/8 | row "Wave-1 C2 by publisher after the rerun" | `wave1.image_class_by_publisher` |
| Waves 2-5 C0 (default settings), per image | 1,808 measured: exited 1,270; no TLS on open port 276; no listener 172; error 78; no TLS 1.3 3; TLS 1.3 up 9 (2 hybrid: Portainer CE/EE) | row "C0 headline per image after the re-check" | `evidence/loop3-w25/C0-SUMMARY.md`, `results/` |

## Corrections to statements made during the work

- "21 P-256-only images" was a partial count during the run; the full count is 25 (21 Iron Bank). The CNSA count is 29 endpoints with P5 (13 also P4), not "16 hybrid + 13 pure".
- "7 MySQL/MariaDB second-client failures caused by the probe's SSLRequest bytes" was wrong. The cause was in the harness, which chose the pre-TLS step from the row override only; fixed in d0c1073.
- "Every PostgreSQL release refuses the hybrid" holds for official releases 13-18. Chainguard's PostgreSQL 19 negotiates it through Chainguard's own openssl.cnf.
