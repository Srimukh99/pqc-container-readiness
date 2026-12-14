# Loop 3, wave 1: corpus freeze (2026-12-12)

Frozen and pushed **before any prediction or handshake** on these images. Later additions (predictions, the TLS-enabled C1 condition, later waves) are frozen as their own dated, hashed records; nothing here is edited afterwards.

## What is frozen

| File | SHA-256 |
|---|---|
| `RULES.md` (inclusion rule, exclusions, wave order, seed `loop3-2026-12-12`) | `feb977ec8779f903a71c242a2ae24732e7ea8c5bf2e4fe8231a33007b3b3b083` |
| `candidates.csv` (2,760 products, decisions, ranks, waves) | `5e2360ca6235824369c643aa0223348602b8c5052ce278d33b7434c62a930940` |
| `wave1-pinned.csv` (image → tag@digest, resolved without pulling) | `58e01b10b35897be0899068c8ccef9c8070c650283a4787a480a3db05e888812` |
| `c4-wave1.csv` (**the run list**: 805 images, 465 products, condition C0) | `a57508b640d8d5bf78ef0122892dd5b31ed92a05471348a13d56a92d6f5b4cde` |
| `c4-wave1-unavailable.csv` (80 wave-1 images that could not be pinned) | `2236394a8d09bd32fd66ce5101a0c80d9581d5c392be0d6d89126eb63ef2846e` |

## Wave 1

- **500 products** are drawn by the pre-registered rule: an anchor tier, then a seeded random fill stratified by federal versus enterprise. Of these, **465 have at least one downloadable image**. The other 35 count against coverage.
- **805 of 885 images are pinned.** The other 80 are reported, not dropped:
  - 41 were refused by the registry: Bitnami legacy names that were never published, and restricted Iron Bank repositories.
  - 39 are Iron Bank repositories with no tagged image artifact.
- By source: Iron Bank 493, Bitnami legacy 121, Docker official 99, Docker verified 61, Bitnami secure 19, Chainguard 12.
- Condition C0 means default settings. Most hardened server images do not serve TLS by default (see `evidence/loop3-pilot/`), so a TLS-enabled condition (C1) for server products will be frozen separately before it is measured.

## Safety

- Isolated local lab only: Docker `--internal` networks, no published ports.
- No internet scanning, and no connection to any .gov/.mil or other live system.
- Iron Bank images are pulled with the researcher's own Registry1 account; the terms were acknowledged on 2026-12-12 (`S8-TERMS.csv`).

## Declared pilot

Five wave-5 Iron Bank servers (`evidence/loop3-pilot/`) were measured to test the pipeline. They are not in wave 1 and are excluded from blind accuracy statistics.

## Erratum (2026-12-13, found during measurement; the frozen files are unchanged)

- **Helm charts in the run list:** three wave-1 entries from `bitnamicharts/` are Helm chart artifacts, not container images. Docker cannot run them. They are reported as "not a container image", count against coverage, and are excluded from all TLS statistics.
- **Docker Hub pull limit:** between 03:36Z and about 04:07Z, Docker Hub pulls failed on the anonymous pull limit. The researcher then signed in to Docker Hub. Images whose only record is a pull-limit error are re-run once, under the same frozen run list and predictions. The failed attempts are kept in `results-wave1-c0-pull-errors.jsonl` for the record.
- **Rule for future waves:** entries whose publisher namespace is `bitnamicharts` are excluded as non-images.
- **Harness commit in records (corrected 2026-12-14):** 520 of the 864 wave-1 C0 records carry `harness_sha: "unknown"`, not only batch 1 as first written; 477 of the 864 ran amd64 images under emulation on an arm64 Mac. Original note: wave-1 batch-1 C0 records written before this fix carry `harness_sha: "unknown"`, because the git binary fails under the Mac's Rosetta Terminal. The commit those workers ran is logged in `loop3-run/logs/measure-parallel.log`: 53315dd, from 2026-12-13T02:56Z; the first 8 records came from 29fe739. Records written after the fix carry the commit themselves.
