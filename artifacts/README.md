# Archived CBOMs

- `cboms-main.tar.zst`: every CBOM from the main run (`results/cbom/`: cbomkit-theia v1.1.2, the PR #261 builds,
  cdxgen 13.2.0 and 13.9.0, cbom-generator 1.9.3, the rebased patch), the rebased-patch end-to-end check
  (`results/cbom-rebased/`), and the crashing GCC-14 cbom-generator outputs (`cbomgen-arm64-segfault/`).
- `cboms-loop1.tar.zst`: CBOMs for the 33 loop-1 server images (`results/cbom-c2/`).
Extract with `zstd -d -c FILE | tar -x`, then re-run e.g. `python -m cbom.defaults_resolver --corpus
evidence/loop1/corpus.jsonl --cbom results/cbom-c2 --conditions C2-minimal-config`.
Raw packet captures were never retained: the harness parses each ServerHello in memory and stores the parsed fields
(selected group, HRR, alert, client log) in the corpus records under `evidence/`.
