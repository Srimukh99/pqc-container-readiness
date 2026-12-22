# Post-quantum key exchange in container images

**[Findings](#findings) · [Evidence ledger](evidence/loop3-c2/CLAIMS.md) · [Reproduce the study](#run-it) · [Repository map](#repository-map)**

A container can include a library that supports hybrid post-quantum key exchange. Does the server actually use it? This study compares what three cryptography bill of materials (CBOM) tools report with what servers negotiate in live connections.

| Evidence | Question it answers |
| --- | --- |
| **Image inventory** | Which libraries and certificates did the scanner identify? |
| **TLS 1.3 handshake** | Did the client and server agree on `X25519MLKEM768`? |
| **SSH handshake** | Did they select a hybrid group such as `mlkem768x25519` or `sntrup761x25519`? |

> **Key finding from the first two studies**  
> None of the three tools reported which key exchange a server would negotiate. A missing inventory entry therefore leaves the runtime result unknown.

This repository holds the measurement harness, the corpus rules, every raw result and the analysis code behind the paper *Post-quantum key exchange in container images: what CBOMs miss, and what their inventories already know* by Srimukh Yerneni (independent researcher, Austin, Texas). An arXiv preprint (cs.CR) is planned for late January 2027.

## Status (15 December 2026)

| Study | What it covers | State |
|---|---|---|
| Loop 1 | 122 popular Docker Hub images and controls; live TLS 1.3 and SSH handshakes; CBOMs from three tools scored against them | Done: `evidence/loop1/`, `evidence/corpus-*` |
| Loop 2 | Pre-registered blind test: 23 images chosen by rule from Docker Hub's top 100, with predictions pushed before the first handshake (`f30bd89`) | Done: `evidence/loop2/` |
| Loop 3 | 2,613 images from Iron Bank, Docker official and verified, Bitnami, Chainguard and CNCF at default settings; 179 with TLS switched on; second client, server-side eBPF, crypto-policy files, causal tests, Kubernetes | Done, except the product-disjoint blind holdout (M9): `corpus/loop3/m9/` |

**Every number in the paper, this README and the docs is in one file: [`evidence/loop3-c2/CLAIMS.md`](evidence/loop3-c2/CLAIMS.md).** Each row gives the number, its type (blind, causal, validation, descriptive or post-hoc) and the script and committed files that produce it. Superseded numbers are kept there with their replacements. `python -m analysis.check_numbers DRAFT.md evidence/loop3-c2/CLAIMS.md ...` lists any number in a draft that has no source; the current draft (`evidence/MANUSCRIPT-DRAFT-v0.md`) has none.

## Findings

From loops 1 and 2:
- **CBOMs are silent on key exchange.** The released CBOM tools made no key-exchange claims for any image measured. An inventory lists libraries and certificates, but not the groups a server will offer.
- **Four layers decide the outcome:** library default, distribution policy, server configuration and application override.

From loop 3 (numbers and sources in the ledger):
- **Blind:** a predictor built from the four layers, sealed before measurement, scored 50 of 59 on a held-out set, against 33 of 59 for always guessing classical (McNemar exact p = 0.006). Server-side eBPF matched the sealed mechanism prediction for 43 of 47 observed images.
- **Causal:** changing one setting and reverting it flips the negotiated group as predicted: PostgreSQL 18 (ssl_groups), nginx (ssl_ecdh_curve) and the Istio 1.31 ingress gateway (meshConfig.tlsDefaults.ecdhCurves). The Istio sidecar stays on X25519.
- **Distribution policy:** Iron Bank images accept only P-256 more often than Docker Hub images (21 of 59 against 11 of 90); 20 of the 21 run under a FIPS crypto policy whose Groups line lists only NIST curves.
- **Where TLS ends matters:** ingress-nginx and Traefik serve the hybrid even in front of a P-256-only application; Istio serves X25519.
- **A CBOM can carry the answer:** adding configuration and application layers to the library inventory lifts correct key-exchange claims to 149 of 162 (post-hoc rules, so this is not evidence of predictive power; M9 tests it blind).
- **Measurement checks:** a second TLS client (Go) agreed on all 129 endpoints both completed; Tetragon agreed with bpftrace 42 of 42; eCapture packet captures agreed with the probes 40 of 40.

**Next:** M9, a blind test of the frozen predictor on 89 images from 33 product families not used to build it (`docs/loop3-m9-disjoint-holdout.md`).

## Loop 3: what is being measured

**Corpus.** The universe is 2,760 products from public catalogues fetched on 12 December 2026: Iron Bank's Registry1 catalogue of 2,658 repositories, Docker official and verified images, Bitnami (legacy and secure), Chainguard, the CNCF landscape and a protocol-breadth list.
- A pre-registered rule keeps every application and excludes OS bases, language runtimes, SDKs, CLIs, build helpers and one-shot jobs, each with a recorded reason. This leaves 2,353 applications.
- These are ordered once with a fixed seed into waves of 500: cross-publisher products first, then a random fill stratified by federal versus enterprise. Growing the corpus only ever appends a wave.
- Rules and seed: `corpus/loop3/RULES.md`.

**Wave 1.** 500 products, frozen on 12 December 2026 before any prediction or handshake (commit `796d82a`, branch `freeze/loop3-wave1`).
- 805 images are pinned to registry digests, across 465 products.
- 80 images that could not be pinned are listed with reasons in `corpus/loop3/c4-wave1-unavailable.csv`.
- Details and errata: `corpus/loop3/LOOP3-FREEZE-WAVE1.md`.

**Blindness.** Static predictions are sealed on GitHub in batches, and each batch is sealed before any of its images is measured. Batch 1 (504 images) was sealed in `29fe739`: see `evidence/loop3-wave1/`.

**Two conditions.**
- **C0, default settings:** what the image does as shipped. Running now.
- **C2, TLS enabled:** the smallest documented change that turns TLS on, meaning a lab certificate, a throwaway password where the image needs one, and the product's own TLS switch. **No recipe sets a key-exchange group list.** Recipes are checked with a classical-only handshake, then frozen before the post-quantum probe runs. Recipes: `corpus/loop3/recipes.py`.

**Probes.** Each endpoint receives five TLS ClientHellos:
- hybrid first (P1);
- hybrid offered with only an X25519 share (P2);
- classical only (P3);
- ML-KEM-1024 (P4) and SecP384r1MLKEM1024 (P5) for CNSA 2.0 capability.

An independent cross-check with testssl.sh covers a random 10% of endpoints and every disagreement.

## Safety boundary

- **Isolated lab only.** Every target runs on an internal Docker network with no published ports. All probing and packet capture happen inside the `pqcr-probe` container.
- **No live systems.** There is no internet scanning, and nothing connects to any .gov or .mil system or any other live service.
- **Iron Bank:** images are pulled with the researcher's own Registry1 account, after acknowledging its terms (`corpus/loop3/S8-TERMS.csv`).
- **Run arguments:** allow-listed (`harness/docker_ops.guard_run_args`). Privileged mode, the Docker socket and host mounts outside the lab's certificate folder are refused.

## What each record contains

One JSON line per endpoint holds:
- the image digest and the platform it ran on (native arm64 or emulated amd64);
- the probe image digest and the harness commit;
- the start time;
- for every probe, the selected group and the probe's raw client log;
- the CNSA capability result;
- the sealed prediction and the static library facts.

Failed attempts are kept, never deleted, and listed in the errata.

## Repository map

| Path | Contents |
|---|---|
| `harness/` | Runner, probes (`probes/tls.py`), Docker wrappers and argument guard, static analyzer (`static.py`, `restatic.py`) |
| `corpus/` | Loops 1–2 run lists; `loop3/` holds the catalogue snapshot, rules, candidates, waves, pins, recipes and freeze records |
| `survey/` | Source-code survey: finds hard-coded group lists per language and dates them with git history |
| `cbom/` | CBOM tool runs and scoring |
| `evidence/` | Results and write-ups per study (`loop1/`, `loop2/`, `loop3-pilot/`, `loop3-wave1/`, `survey/`, …) |
| `analysis/` | Analysis scripts behind the paper's tables |
| `artifacts/` | Archived CBOMs with checksums |
| `scripts/loop3/` | Mac-side helpers: digest resolution, Iron Bank catalogue, job runner |
| `tests/` | Unit tests (no Docker needed) and integration tests |

## Run it

On macOS or Linux, with Docker and Python 3.12 or later:

```bash
python3 -m venv .venv && . .venv/bin/activate && pip install pytest
pytest tests/unit                          # 277 tests, no Docker needed
bash synthetic/build.sh                    # build the probe image and smoke-test images
python -m harness.run_image nginx:1.27 --out results/run.jsonl
```

Loop 3, from a frozen run list:

```bash
python -m corpus.loop3.build candidates --sources corpus/loop3/sources --rule-decide   # rebuild candidates and waves from sources/
python -m harness.restatic --corpus corpus/loop3/c4-wave1.csv --out results/predictions.jsonl --prune
python -m harness.run_corpus --corpus corpus/loop3/c4-wave1-batch1.csv --out results/c0.jsonl \
    --claims results/claims --prune                          # start several of these in parallel to share work
```

## Disclosures

- The author has contributed fixes to PQCA cbomkit-theia: merged PRs #251, #254 and #260; #261, which adds `tlsGroups`, is open. Cbomkit-theia is one of the CBOM tools evaluated here.
- No funding was received.
- Parts of the harness, analysis code and documentation were drafted with an AI assistant (Anthropic's Claude) and reviewed by the author. All measurements come from the harness in this repository.
