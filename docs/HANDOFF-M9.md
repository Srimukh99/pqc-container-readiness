# Handoff: finish the paper's last experiment (M9)

You are taking over a research project partway through. Read this whole file before you change anything.
If you are unsure about something, ask Srimukh rather than guess. Every number in the paper must come from a
script run over files committed in this repository.

## 1. The project in one paragraph

**Paper:** "Post-quantum key exchange in container images: what CBOMs miss, and what their inventories already know",
by Srimukh Yerneni, an independent researcher in Austin, Texas.
**Repository:** github.com/Srimukh99/pqc-container-readiness. `main` = `loop3-phase1` at the time of writing.
**Targets:** an arXiv preprint (cs.CR) in late January 2027, then IEEE Communications Magazine, special issue "Post-Quantum Cryptography
for Real-World Deployment". The deadline is 15 Feb 2027; the internal target is 8 Feb. The limits are 5,500 words
and 6 figures or tables.

**Question:** which TLS 1.3 key-exchange group does the server in a container image actually negotiate
(X25519MLKEM768 hybrid, classical X25519, or P-256 only)? And can a Cryptography Bill of Materials (CBOM) predict it?

**Answer so far:** library versions alone are not enough. Four layers decide the group: the library default, the
distribution crypto policy, the server configuration and an override in the application code.

## 2. Where things stand

- **The claims ledger is the single source of truth:** `evidence/loop3-c2/CLAIMS.md`. Each row has a number, its
  type (blind / causal / validation / descriptive / post-hoc) and the script and files that produce it. Superseded
  numbers are kept in their own section.
- **Number checker:** `analysis/check_numbers.py`. It flags any number in a draft that appears in neither the ledger
  nor the evidence files you pass it:
  ```
  python -m analysis.check_numbers DRAFT.md evidence/loop3-c2/CLAIMS.md evidence/loop3-*/README.md ...
  ```
  The current draft (`evidence/MANUSCRIPT-DRAFT-v0.md`) passes: 74 numbers, all sourced. The checker only proves a
  number exists somewhere in those files, not that it supports the sentence it appears in. Check that by reading.
- **Tests:** `python -m pytest -q tests`. 277 pass.
- **The manuscript** is a Claude Doc: https://claude.ai/artifact/3M2x3t9QUBaSiSiJSdqtP5. Srimukh can export it to
  Word or Markdown for you. The repo copy is `evidence/MANUSCRIPT-DRAFT-v0.md`. One section is still marked
  **[pending]**: Finding 3, the blind test of the frozen predictor. That is M9.
- **Done and in the ledger:**
  - blind holdout 1 (50/59);
  - server-side eBPF (43/47 mechanism);
  - causal tests (PostgreSQL 18, nginx, Istio);
  - second client (129 endpoints agree, 0 disagree);
  - publisher and FIPS policy analysis;
  - layered CBOM (post-hoc, 149/162);
  - Kubernetes ingress and mesh.

## 3. The task: M9, a blind test on products never measured before

The full design is in `docs/loop3-m9-disjoint-holdout.md`. Follow it exactly. In short:

**Why it matters.** The first blind test beat "always classical" (p = 0.006). It did not beat the plain
library-version rule (p = 0.25). The predictor was then improved using products that were already measured, so
those products can't test it fairly. M9 tests the improved predictor on 33 product families it has never seen.

**Already done:**
- 33 eligible families: `corpus/loop3/m9/eligible.csv`. Exclusions and their reasons: `exclusions.csv`. Script:
  `analysis/m9_eligible.py`.
- 89 images pinned by digest: `corpus/loop3/m9/images.csv`. 7 images are unavailable: `unavailable.csv`.
- The families are:
  - zookeeper, kafka, fluent, thanos, opensearch, fluentd, dex, alertmanager, wildfly, vector, pushgateway;
  - postfix, opentelemetry, mimir, loki, apisix, activemq, victoriametrics, temporal, tempo, surrealdb, scylladb;
  - rethinkdb, pulsar, jaeger, emqx, cockroachdb, arangodb, zabbix, questdb, neuvector, exim, couchbase.

**Steps still to do, in this order. Do not reorder them.**

1. **Write one TLS recipe per family** in `corpus/loop3/recipes.py`. Each recipe is the smallest documented switch
   that turns TLS on: a lab certificate, a throwaway password if the image needs one, and the product's own TLS
   setting. **A recipe must never set a key-exchange group or curve list.** Cite the product's own documentation in
   a comment. Follow the existing patterns in that file (convention, Bitnami environment variables, flags-only
   entrypoints). Build the run list `corpus/loop3/m9/c2-m9.csv` in the format of `corpus/loop3/c2-w25.csv`.
2. **Check each recipe with the classical-only probe (P3)** on the frozen harness. If a recipe doesn't bring TLS up,
   fix the recipe, or drop the family and list it with the reason. Never look at the post-quantum probes (P1, P6) at
   this stage.
3. **Freeze predictor v2** on a new branch, `freeze/loop3-predictor-v2`:
   - `harness.static.predict_v2` with `analyze_tar(follow_links=True)`;
   - the application rules in `analysis/cbom_layers.app_rule`;
   - the two M6 rules: (a) a Go server's own crypto/tls decides the group, not the image's OpenSSL policy;
     (b) `fips=yes` in `openssl.cnf` with no Groups line means classical X25519.

   Record the freeze commit in the M9 doc.
4. **Seal the predictions.** Run predictor v2 and the library-only rule side by side over all M9 images, write
   `evidence/loop3-m9/PREDICTIONS.jsonl` with its SHA256SUMS, commit, and **push before any post-quantum probe
   runs.** The pushed commit is the proof of blindness.
5. **Run** on the frozen harness `freeze/loop3-harness-v4` (3cb3e5e): controls first, then all M9 images under
   condition C2, with the eBPF observer (`harness/ebpf_observe.py`, frozen at `freeze/loop3-ebpf-v1`, d9d5f99) on
   the arm64 images.
6. **Score** with a new `analysis/m9_score.py`, modelled on the scoring in `evidence/loop3-holdout/`:
   - accuracy, Cohen's kappa, Wilson CIs;
   - exact McNemar against always-classical and against the library rule;
   - results per family, and every miss with its cause.

   **Do not change the predictor because of the misses.** Report them.
7. **Record** every number in `CLAIMS.md` as type "blind". Write the result into Finding 3 of the draft, then run
   `check_numbers.py`.

**Pass mark, decided in advance:** at least 15 discordant images between the two predictors. That is enough for an
exact McNemar test to reach p < 0.05 on a 4:1 split. If there are fewer, report it as underpowered. Do not add images
after you have seen results. Either outcome is publishable:
- If predictor v2 beats the library rule, the paper's headline is that "inventories can predict key exchange if they read the policy
  and application layers."
- If it doesn't, the paper says inventories cannot predict this without a runtime check.

## 4. How the measurements run (Srimukh's Mac, Apple silicon, Docker Desktop)

- The repo is cloned on the Mac under `/Users/srimukhyerneni/go/...`.
- **Runner:** `loop3-run/pjobs/NN-name.job` names a script in `loop3-run/bin/`, which must be `chmod +x`.
  `scripts/loop3/runner.command` picks up job files and writes `loop3-run/done/NN-name.rc0` (or `.rcN`) when a job
  finishes. Logs go to `loop3-run/logs/`.
- The runner shell runs under Rosetta (x86). Use `arch -arm64 /usr/bin/python3` and `arch -arm64 /usr/bin/git`.
- Iron Bank (`registry1.dso.mil`) images need Srimukh's own `docker login`. **He types the password himself.**
- Kubernetes is switched OFF in Docker Desktop. M9 doesn't need it.
- On this machine the amd64 Iron Bank images run under emulation. A native x86 rerun on Srimukh's laptop is a
  separate, later task.

## 5. Rules you must not break

- **Isolated local lab only:**
  - Docker `--internal` networks, no published ports;
  - never scan the internet;
  - never touch any live government, .gov or .mil system.

  Pulling images from registries is the only outside traffic.
- Recipes never set key-exchange groups. The only exceptions are the labelled causal tests M4 and Istio, which are
  already done.
- **Never edit committed evidence.** If a number was wrong, add a correction and move the old value to the ledger's
  superseded section.
- Predictions are sealed and pushed before measurement. Rules are frozen before scoring.
- **Commit as Srimukh.** Add no co-author or AI attribution trailers:
  ```
  git -c user.name=Srimukh99 -c user.email=29664221+Srimukh99@users.noreply.github.com commit ...
  ```
- **Never delete Docker volumes, images or files without asking Srimukh first.** To clear something out, move it
  instead (`mv`).
- Stop only processes you started.
- Ask Srimukh before reporting anything to upstream projects.

## 6. Still open after M9 (not part of this handoff unless Srimukh asks)

- Finish the remaining **[pending]** items in the draft and do the final read against the ledger.
- Write a reproducibility guide and archive the repository on Zenodo with a DOI.
- Rerun Iron Bank on native x86 (Srimukh's laptop).
- Get a review from a human expert, and post the arXiv preprint.
