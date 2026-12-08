# Second-pass predictor, CBOM scoring and paper Implementation Plan

> **For agentic workers:** Implement this plan task-by-task (inline). Steps use checkbox (`- [ ]`) syntax for tracking. Native execution, one review at the end (user preference).

**Goal:** Close the five corpus-run misses with a separately labelled second-pass predictor, score CBOM tools against handshake ground truth, recover excluded images, and draft the paper.

**Architecture:** Keep the locked predictor (commit c3df680) untouched as `predict_v1`. Add `predict_v2` in `harness/static.py` with three named fixes (F1 symlinks, F2 `\` continuations, F3 Go binary search). Analysis reports v1 and v2 side by side. CBOM tools run on the Mac against the same images, outputs are parsed into "claimed groups / claimed KEX" and scored against `corpus.jsonl`.

**Tech Stack:** Python 3, pytest, Docker Desktop (arm64, amd64 fallback), cbomkit-theia v1.1.2 and PR build, cdxgen 13.8.0, tshark, ssh-audit.

**Spec:** docs/superpowers/specs/2026-12-07-pqc-container-readiness-design.md

## Global Constraints

- Locked predictions (c3df680) are never edited. v2 is labelled "post-hoc, not pre-registered" everywhere it appears.
- Latest record per image wins; no deletion of v1 results.
- No Claude co-author or Claude-Session lines on commits (user standing preference).
- Mac constraints: Terminal is click-only; launch `.command` files via Finder; transfer files with uniquely named tgz plus `device_commit_files` with `force`.
- Headline label "PQ by default" = P1 ServerHello selects a hybrid group.

## Review Focus

- Symlink loops or absolute symlinks escaping the image root (resolve inside the tar, never the host).
- `\` continuation inside a comment line or at EOF.
- Go binary false positives (a Go binary that is not the server).
- CBOM tool emits no group at all vs emits wrong group: score "silent" separately from "wrong".
- Image digest drift between the scan and the CBOM run (pin by digest from corpus.jsonl).

## Prior-art check (done 2026-12-08)

No one has the exact combination (execute container images, live PQ handshake ground truth, a four-layer static prediction model, CBOM tool scoring). Closest work to cite and position against:

| Work | What it does | Gap we fill |
|---|---|---|
| arXiv 2606.16473, PQ readiness of the Internet 2026 | Active scan of 32,011 live domains, 49.3% hybrid X25519MLKEM768 | No containers, no SSH, no static comparison, no CBOM |
| arXiv 2609.07849, "Nothing Breaks" | Declared vs delivered PQ posture on sshd and nginx, includes a CycloneDX CBOM as a static artifact, tests ssh-audit, testssl, sslyze | Small configs, not a corpus of real images; no CBOM tool scored per image. MUST cite and distinguish |
| CBOMbench (Egli, Uni Bern 2025) | cbomkit vs cdxgen vs an LLM on 100 Java repos | Explicitly has no ground truth and does not look at TLS groups or images. We supply ground truth |
| CryptoCensus (SBSeg 2026), Hidden Ciphers (arXiv 2608.04857) | Docker Hub static census; Go source detection | Never execute images; no handshake truth |
| arXiv 2605.01454 PQC Validator | PQ validation in cloud-native 5G core | Different target (5G NFs), not a general image corpus |

Residual risk: "Nothing Breaks" shares the declared-vs-delivered framing. Our differentiator is scale (89 images, strata, Wilson CIs) and per-tool CBOM scoring. Re-run this search the week before submission.

---

### Task 1: predict_v2 with three fixes (TDD)

**Files:**
- Modify: `harness/static.py` (add `resolve_member`, `join_continuations`, `find_go_binaries`, `predict_v2`; keep `predict` as v1)
- Test: `tests/unit/test_static.py`, fixtures under `tests/fixtures/static/`

**Interfaces:**
- Produces: `predict_v2(facts: StaticFacts) -> Prediction` with field `version="v2"`; `join_continuations(text: str) -> str`.

- [ ] **Step 1: Failing tests** `test_symlink_policy_followed` (tar with `/etc/crypto-policies/back-ends/opensslcnf.config` -> `/usr/share/crypto-policies/DEFAULT/opensslcnf.txt`, expects classical for UBI9/AL2023 policy without a hybrid group), `test_symlink_loop_terminates`, `test_absolute_symlink_stays_in_image`, `test_continuation_joined` (Chainguard openssl.cnf `Groups = \` split across lines), `test_continuation_in_comment_ignored`, `test_go_binary_outside_bin` (`/server` with buildinfo go1.24).
- [ ] **Step 2:** `pytest tests/unit/test_static.py -k "symlink or continuation or go_binary" -v` → FAIL.
- [ ] **Step 3:** Implement the three helpers. `resolve_member` follows up to 8 hops inside the tar index, absolute targets re-rooted at image root. `find_go_binaries` scans any ELF executable member under 200 MB for buildinfo magic.
- [ ] **Step 4:** Same command → PASS; then full `pytest tests/unit -q` stays at 46+ passing.
- [ ] **Step 5:** Commit `Add predict_v2 (symlinks, continuations, Go binaries); v1 unchanged`.

### Task 2: Re-run static step on existing results and report both versions

**Files:**
- Create: `harness/restatic.py` (re-export tars via `docker export` for the 43 measured plus plaintext images, call `predict_v2`, write `evidence/corpus-2026-12-08/predictions-v2.jsonl`)
- Modify: `analysis/analyze.py` (confusion matrix and kappa for v1 and v2, per-fix attribution table)

**Interfaces:** Consumes `predict_v2`; produces v2 jsonl keyed by image digest.

- [ ] **Step 1:** Test `test_analyze_reports_both_versions` with a 3-image fixture.
- [ ] **Step 2:** Run → FAIL. **Step 3:** Implement. **Step 4:** Run → PASS.
- [ ] **Step 5:** Run on the Mac (`run-restatic.command`), commit results. Expected: nginx-ubi9, nginx-al2023, sshd-al2023, ubi9 httpd flip to correct; Chainguard fixed; Temurin 25 unchanged until Task 3.

### Task 3: Explain Temurin 25 PQ (investigation, no code unless needed)

- [ ] **Step 1:** In the Temurin 25 image read `java -XshowSettings:all`, `conf/security/java.security` (`jdk.tls.namedGroups`), `java -version` build string.
- [ ] **Step 2:** Check OpenJDK 25 release notes and JEP list for hybrid ML-KEM in TLS 1.3 (confirm via web, cite). Record the finding in `docs/verification-log.md`.
- [ ] **Step 3:** If the default group list contains X25519MLKEM768, add a Java rule to `predict_v2` with a test; label it a corrected fact, not a model change. Commit.

### Task 4: CBOM scoring harness

**Files:**
- Create: `cbom/run_tools.py`, `cbom/parse_cbom.py`, `cbom/score.py`, `tests/unit/test_parse_cbom.py`, `tests/fixtures/cbom/*.json`
- Mac launcher: `run-cbom.command`

**Interfaces:**
- `parse_cbom(doc: dict, tool: str) -> CbomClaim` with `groups: set[int] | None`, `kex: set[str] | None`, `silent: bool`.
- `score(claim, record) -> Literal["correct","wrong","silent"]`.

Tools: cbomkit-theia v1.1.2 stock, cbomkit-theia with PR #260 and #261 build, cdxgen 13.8.0 (`-t container`). Images referenced by digest from corpus.jsonl.

- [ ] **Step 1:** Fixture tests for each tool's output shape (cdxgen `tlsGroupConfig`, theia 1.6/1.7 `tlsGroups`), plus empty-CBOM case → `silent`.
- [ ] **Step 2:** Run → FAIL. **Step 3:** Implement parser and scorer. **Step 4:** PASS.
- [ ] **Step 5:** Run tools on the Mac across all measured images; commit raw CBOMs under `evidence/cbom-2026-12-xx/`. Report per tool: correct / wrong / silent counts with Wilson CIs, and specifically whether each tool resolves the RHEL crypto-policy symlinks.
- [ ] **Step 6:** Add PQ-key images (Open Quantum Safe) as a small positive control for PR #260.

### Task 5: Recover excluded images

**Files:** Modify `corpus/images.csv`, `harness/run_corpus.py` run args; add `corpus/assets/haproxy.cfg`.

- [ ] HAProxy: mount a minimal TLS config. Chainguard nginx: correct listening port. Drop the two Red Hat S2I images (document as out of scope). Cassandra and Elasticsearch: `--memory 2g`. Investigate Traefik answering TLS on port 80 and mysql:lts handshake with no recorded group (compare `client_log` vs capture).
- [ ] Re-run only these via `rerun-fixed.command`; append, never overwrite. Update the funnel in `analysis/analyze.py` output.

### Task 6: Hardening before publication (from open review items)

- [ ] Pin synthetic bases by digest; keep pcaps for every measured endpoint; cross-check capture groups against `client_log`. Commit.

### Task 7: Paper draft

**Files:** Create `paper/main.md` (outline first, then sections), `paper/refs.bib`.

- [ ] Outline: intro, background (four-layer model), related work (table above), method, results (v1 locked vs v2, CBOM scoring, exclusions), threat to validity, artifact availability.
- [ ] Draft results and method first (data in hand), then related work and intro.
- [ ] Milestones: arXiv by about Jan 27 2027; IEEE ComMag by about Feb 11 (deadline Feb 15 2027). Endorsement replies from the emails sent are tracked separately.

### Task 8: Final verification and single review

- [ ] `pytest tests -q` all green; re-run `analysis/analyze.py` and check numbers in the paper against it; one fresh reviewer over the whole branch; push.

## Execution order and cost

Cheap and cloud-only first: Tasks 1, 2 (static re-run needs the Mac for `docker export`), 3 (web plus one Mac command). Mac-heavy: 4, 5, 6 (about an hour of Docker time). Writing: 7 can start in parallel after Task 2.
