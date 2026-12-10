# Review follow-ups, 2026-12-10

Answers to an independent review of the paper draft (rev 14). Paper revision 2 cites these files.

- `reconcile.md` (from `analysis/reconcile.py`): every count in the paper - funnel, per-endpoint P1/P2/P3 table,
  prevalence split by category, locked/post-hoc agreement on the pre-registered set and on post-lock images.
- `mechanisms.md`: RHEL/AL2023/UBI10 crypto-policy files, MySQL 9.7.4 and 26.10 `set_ecdh()` (source copy
  `mysql-9.7.4-dh_ecdh_config.h`), and the pre-registration timing from GitHub's push log. Raw log: `review-diag.log`.
- `cbom-summary-review.md` (from `cbom/score.py`): all tools on 36 images, incl. the rebased cbomkit-theia patch
  (`theia-rebased`) and CipherIQ cbom-generator 1.9.3 (`cbomgen`, built on Ubuntu 24.04; the Debian trixie/GCC 14
  build segfaulted at start on every image). Run log: `review.log`; tool builds: `tools.json`.
- `defaults-resolver.md/.json` (from `cbom/defaults_resolver.py`): the 15-row defaults table applied to cdxgen 13.9.0
  inventories. In-sample.
- `samples/`: a cbom-generator CBOM showing its SSH component (ciphers only, no KEX).
