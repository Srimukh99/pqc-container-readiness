# Capable but Classical: post-quantum key exchange in container images

Does the server software that ships in popular container images actually negotiate hybrid post-quantum key exchange (X25519MLKEM768 for TLS, mlkem768x25519 / sntrup761x25519 for SSH) out of the box? And do Cryptography Bills of Materials (CBOMs) tell you?

This repository holds the measurement harness, every raw result, and every analysis script behind the paper *Post-quantum key exchange in container images: what CBOMs miss, and what their inventories already know* (arXiv preprint in preparation, cs.CR).

## What we did

- **122 container images** (official and widely pulled Docker Hub images plus controls), each started on an isolated Docker network and probed with **live TLS 1.3 and SSH handshakes**. Three TLS probes separate hybrid, classical-only and incompatible servers.
- **CBOMs for the same images** from cbomkit-theia (stock and with a CycloneDX 1.7 `tlsGroups` patch, PQCA PR #261), cdxgen 13.x and CipherIQ cbom-generator, scored against the handshakes.
- **Every non-hybrid result traced to its cause**: library default, distribution crypto policy, server configuration, or an application overriding the library, confirmed in source code.
- **A pre-registered blind test**: 23 further images chosen by a fixed rule from Docker Hub's top 100, with predictions hashed and pushed (commit `f30bd89`) before the first handshake.

## Headline findings

- The CBOM tools made **no key-exchange claims** on any of the 36 TLS and 8 SSH images measured; the inventory never says which groups a server will offer.
- Shipping OpenSSL 3.5 is not enough. Several widely used servers **hardcode their own group lists** that leave out hybrids, and some exclude X25519 as well: PostgreSQL 18, MySQL 9.7, InfluxDB 2, ArangoDB, RethinkDB. Java servers depend on whether the JDK has the 25.0.5 backport, and distribution policy decides the result on RHEL-family images.
- In the blind test, predictions from versions alone missed application-level overrides; a survey of the application's own source predicted them correctly.

Results, per-endpoint tables and scoring: `evidence/` (main study, `loop1/`, `loop2/` blind test, `survey/`). Analysis code: `analysis/`. Archived CBOMs with checksums: `artifacts/`.

## Run (macOS or Linux with Docker)

```bash
python3 -m venv .venv && . .venv/bin/activate && pip install pytest
pytest                                   # unit tests, no Docker
bash synthetic/build.sh                  # build the probe image and smoke-corpus images
pytest -m integration -v                 # probe image, runner and smoke predictions
python -m harness.run_image nginx:1.27 --out results/run.jsonl
```

Every target runs on an internal Docker network with no published ports. Probing and packet capture happen inside the `pqcr-probe` container.
