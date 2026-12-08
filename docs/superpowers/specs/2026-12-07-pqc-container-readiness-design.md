# Capable but Classical: design for the PQC container-readiness study

Date: 2026-12-07
Author: Srimukh Yerneni (Independent Researcher, Austin, TX)
Status: draft for approval
Background research: `reports/PQC container readiness paper design.md`

## 1. Intent and why

Measure whether the server software people actually ship in container images negotiates post-quantum (hybrid ML-KEM) key exchange out of the box. Explain why when it doesn't. Then use live handshakes as the answer key to test the CBOM inventory tools that organizations rely on to find exactly this gap.

Why it matters to Srimukh:
- **Career.** It makes him the person with hard data on where container PQC migration actually stands.
- **EB-1A.**
  - The paper supports the scholarly-articles criterion.
  - The fixes it drives in tools and images support original contributions of major significance.
  - Press coverage of the findings supports the published-material criterion.
  - Being credible in this niche supports the judging criterion.
- **Macher.** It gives a defensible public dataset behind its PQC readiness work.

Why it matters to the field:
- Network scans already show PQ-TLS reaching about half of popular domains, but almost entirely through CDNs.
- Self-managed origin servers lag at about 4–10%.
- Nobody has opened up the software operators ship to explain that gap.

## 2. The unexplored path (where this research lives)

| Already done (avoid competing) | Unexplored (this study) |
|---|---|
| Counting X25519MLKEM768 on top domains from the network (Wickramasinghe et al., Bitsight, F5, Cloudflare Radar) | **Why** self-managed stacks lag: resolve library → distro policy → server directive → runtime inside the image |
| Inventorying certs, keys and libraries in Docker Hub images without running them (CryptoCensus, ChimangoScan) | **Run the image** and check the prediction against live handshakes |
| CBOM accuracy on synthetic source code (Hidden Ciphers) | CBOM accuracy for **image-level** tools (cbomkit-theia, cdxgen) against **handshake ground truth** |
| Advertised SSH KEX from internet scans (Bitsight SSH) | Effective SSH KEX after `sshd_config.d/` drop-ins and `+ - ^` modifiers, tied to OpenSSH version |
| — | **HelloRetryRequest behavior across implementations**: OpenSSL tuple servers vs Go and BoringSSL when the client leads with a classical key share. This is an interop result nobody has published. |
| — | **Matched pairs**: the same nginx, postgres or sshd across Docker official, Bitnami, Chainguard, UBI, Docker Hardened Images, Iron Bank and ECR Public. It isolates build lineage from the software. |
| — | **CycloneDX encoding gap**: CBOM can carry `tlsGroups` but has no field for SSH key exchange in a cipher suite, and no way to say "effective by default". This becomes a proposed spec change. |
| — | **Living tracker**: re-run monthly and publish the results. This turns a snapshot into a dataset others cite. |

Novelty sentence (to be frozen after reading the CryptoCensus PDF):
> Prior work measures what servers negotiate from the network, or inventories what crypto assets images contain. We predict what an image will negotiate from its software and configuration, verify the prediction by running it, and use that handshake ground truth to evaluate image-level CBOM tools.

## 3. Goals, non-goals, anti-goals

**Goals**
- **G1 (RQ1).** Out-of-the-box hybrid-KEX prevalence for TLS and SSH across about 250 real images, broken down by base, runtime and registry lineage, with Wilson 95% confidence intervals.
- **G2 (RQ2).** A four-layer prediction model, pre-registered before any handshake runs, plus agreement statistics (confusion matrix and κ) against handshakes. Plus a taxonomy of the root causes of "capable but classical".
- **G3 (RQ3).** Scores for cbomkit-theia v1.1.2 (stock), cbomkit-theia at a frozen PR #261 commit, and cdxgen 13.8.0. Metrics: coverage, precision, recall, silent-miss rate, false-PQ-claim rate and SSH coverage.
- **G4 (impact).**
  - An effective-defaults rule contributed back to cdxgen and cbomkit-theia, plus the SSH reader for cdxgen #4953.
  - Issues filed with image maintainers.
  - A CycloneDX proposal for SSH KEX encoding.
- **G5 (artifact).** Open data and scripts with a Zenodo DOI. Every table can be regenerated with one command.

**Non-goals**
- Internet scanning of third-party hosts. Every handshake targets a container Srimukh started himself.
- Evaluating commercial CBOM products.
- Claims about how images are deployed in production. The object of study is the shipped artifact, run out of the box.
- PQ signatures and certificates. This study covers key exchange only.

**Anti-goals** (failure even if the paper is accepted)
- Overclaiming, such as "first PQ readiness study" or "first CBOM accuracy evaluation".
- Results that can't be reproduced from the published artifact.
- A paper that reads as an advertisement for Macher, or as an attack on the tools Srimukh contributes to.
- AI-written prose presented as his own. AI help is disclosed in the acknowledgments, and the final text is in his voice.

## 4. Constraints

- **Deadlines.**
  - arXiv preprint by **Wed 2027-01-27**.
  - IEEE Communications Magazine special issue by **Thu 2027-02-11**. The hard deadline is 02-15, with no extension.
- **Magazine limits.**
  - 5,500 words in total, including references and bio.
  - 6 figures and tables combined.
  - 15 references.
  - No equations.
  - Tutorial style.
  - No product advertising.
- **arXiv.** Needs a personal endorsement from an established cs.CR author.
- **Compute.**
  - Scans run on Srimukh's laptop with Docker. Claude cannot pull images from the cloud workspace.
  - Claude writes the scripts, analyzes uploaded outputs and helps draft.
- **Time.** About 10 weeks, alongside his day job, the holidays and family. Harness runtime is about 20 hours. Disk space is the binding limit, so prune each image after it is scanned.
- **Competing interest.** Srimukh authored cbomkit-theia PR #261. Stock v1.1.2 is the primary arm, the PR arm is labelled secondary, labels and metrics are frozen before any tool runs, and the paper carries a disclosure statement.

## 5. Approaches considered

| | Headline | Trade-off | Decision |
|---|---|---|---|
| **A** | Readiness gap and its causes; CBOM accuracy second | Fits the CFP's "real-world deployment" and "inventory tooling" topics; tutorial value; less exposed to COI | **Chosen** (Srimukh: "go with your recommendation, keep building") |
| B | CBOM tools miss defaults | Sharper, but partly predictable from tool source ("working as designed"); puts his own PR at the center | Kept as contribution 3; can be split out for SCORED or DTRAP if the magazine rejects |
| C | Internet-wide origin scan | Crowded, ethically heavier, can't see configs | Rejected |

Authorship (my call; Srimukh can override): **first author**. Recruit one academic co-author if the arXiv endorsement or reviewer credibility needs it. Send endorsement requests in week 1 either way.

## 6. The design

### 6.1 Expected-behavior model (pre-registered as Table 1)
There are four layers. Each layer can override the ones before it.
1. **Library version**
   - OpenSSL 3.5 and later default to `?*X25519MLKEM768 / ?*X25519:...`, which triggers a HelloRetryRequest upgrade. OpenSSL 3.4 and earlier have no ML-KEM.
   - OpenSSH 10.0 and later prefer mlkem768x25519-sha256. OpenSSH 9.0–9.9 prefer sntrup761x25519.
2. **Distro policy.** Debian, Ubuntu and Alpine pass through the library's default. RHEL, UBI and AL2023 crypto-policies write their own `Groups` (RHEL 10.1+ is hybrid by default; RHEL 9 and AL2023 need `DEFAULT:PQ`). FIPS variants are a separate stratum.
3. **Server directive.** nginx `ssl_ecdh_curve`, Apache `SSLOpenSSLConfCmd Groups` (and EC PARAMETERS in the cert), HAProxy `curves`, and `sshd_config` `KexAlgorithms` with `.d` drop-ins.
4. **Runtime.**
   - Go 1.24 and later: hybrid.
   - Node 22 and later: hybrid, via bundled OpenSSL 3.5.
   - Node 20: classical.
   - Java 21 and 25: classical.
   - rustls with aws-lc-rs and Caddy: hybrid.

### 6.2 Corpus
- **Real images (about 250):** stratified, with every image enumerated within its stratum. Pinned by per-platform digest and timestamped.
  - **S1:** Docker Hub official images with TLS or SSH listeners.
  - **S2:** top community and verified-publisher images by `pull_count`.
  - **S3:** vendor-hardened lines (Bitnami, Chainguard, UBI, Docker Hardened Images, Iron Bank).
  - **S4:** ECR Public.
  - **Matched pairs:** nginx, httpd, haproxy, postgres, redis, rabbitmq, an sshd image, and Go, Node, Java and Python test servers, across registries.
- **Synthetic controls (about 50):** {nginx, httpd, haproxy, sshd, Go, Java} × {OpenSSL 3.0, 3.3, 3.5 unpatched, 3.5 patched} × {no directive, `auto`, list with PQ, list without PQ, DEFAULT-modified list, crypto-policy include}. These validate the harness and fill every cell of the confusion matrix.
- **Architecture:** amd64 primary, plus a 10–20% arm64 subsample.

### 6.3 Static pipeline (no execution)
- **Flatten:** `crane export`.
- **Package inventory:** Syft (syft-json and CycloneDX) plus a direct read of the dpkg, apk and rpm databases (including distro revisions, for backports).
- **Binaries:** `strings` on libssl for the version banner, and `go version -m` on every ELF.
- **Config resolvers:**
  - openssl.cnf along the `system_default` chain, including crypto-policy includes
  - nginx and Apache, including the cert's EC PARAMETERS
  - HAProxy
  - sshd_config with drop-ins, first-match semantics and `+ - ^`
  - `java.security`
- **Output:** one predicted label per listener: PQ-default, capable-disabled-by-config, library-only, not-capable, or unknown.

### 6.4 Dynamic ground truth
- **Isolation:** each image runs on an `--internal` Docker network with `--cap-drop ALL`, a memory cap and a pids limit. Ports come from `ExposedPorts`, with an `ss -ltn` fallback.
- **Run conditions:**
  - **C0:** the image's default run.
  - **C1:** the minimal documented TLS enablement (self-signed cert, vendor flags, no group tuning).
- **TLS probes:** a pinned toolchain container (OpenSSL 3.5.10 or 3.6.5, testssl.sh 3.2, sslscan ≥2.2.2, ssh-audit 3.9.0, tshark) sends three profiles:
  - **P1 PQ-first:** sends the X25519MLKEM768 and X25519 key shares.
  - **P2 PQ-offered, classical share:** sends only an X25519 key share. This exposes the HelloRetryRequest upgrade and the CVE-2026-2673 signature.
  - **P3 classical control.**
- **Ground truth:** the ServerHello `key_share` group from the pcap. A HelloRetryRequest is identified by the fixed RFC 8446 random.
- **SSH probes:**
  - the OpenSSH 10.6p2 client's `kex:` line from `ssh -vv`
  - `ssh-audit -j` for the advertised list
  - `sshd -T` where a shell exists

### 6.5 CBOM evaluation
- **Unit:** image digest × endpoint × protocol.
- **Labels:**
  - **L1:** PQ accepted.
  - **L2:** PQ negotiated by default.
  - **L3:** PQ disabled by explicit config.
- **Normaliser:** maps cdxgen properties and cbomkit-theia `tlsGroups` into one label space. It is frozen and git-tagged before any tool runs.
- **Metrics:** coverage, precision and recall (conditional on a claim), silent-miss rate, false-PQ-claim rate, SSH coverage and version-capture rate.
- **Reference upper bound:** the study's own four-layer predictor.
- **Root causes:** attributed by citing tool source lines.

### 6.6 Statistics
- Wilson 95% confidence intervals.
- Fisher's exact test with Holm correction for registry comparisons.
- Cohen's κ for prediction against handshake.
- Image-level bootstrap for tool precision and recall, and McNemar's test for paired tool comparisons.
- Report the number of distinct base digests.
- 10% time-separated relabel; 10% drift re-pull at the end of January.

### 6.7 Outputs
1. **arXiv technical report** (about 10–12 pages, full tables).
2. **IEEE Communications Magazine article** (≤5,500 words). The exhibits:
   - Fig 1: decision layers
   - Fig 2: pipeline
   - Table 1: model
   - Fig 3: prevalence with confidence intervals
   - Fig 4: capability → config → negotiated flow
   - Table 2: tool metrics
3. **Zenodo artifact.**
4. **Upstream work:** effective-defaults PRs to cdxgen and cbomkit-theia, the cdxgen SSH reader (#4953), image-maintainer issues, and a CycloneDX SSH-KEX proposal.
5. **Monthly tracker re-run**, published.
6. **Press pitch** when the preprint posts.

### 6.8 Repository layout (`pqc-container-readiness`, public on GitHub)
```
corpus/        images.csv, strata, digests
harness/       Dockerfile (probe toolchain), run.sh, probes/, static/
model/         predictor + Table 1 source
normaliser/    tool-output -> label mapping (frozen tag)
analysis/      notebooks/scripts -> tables & figures (make all)
paper/         arxiv/ and commag/ LaTeX
docs/          specs, protocol, disclosures log
```

## 7. Schedule (summary; the full table is in the research report)
- **W1, Dec 8–13:**
  - toolchain container and smoke tests
  - read CryptoCensus in full
  - verify the flagged facts
  - ORCID; endorsement requests
- **W2, Dec 14–20:** enumerate and pin the corpus, build the synthetic images, write the static pipeline. **Pre-registration tag.**
- **W3–W5, Dec 21–Jan 10:** static run, dynamic runs C0 and C1, SSH, tool runs. Outputs frozen.
- **W6, Jan 11–17:** analysis, figures, maintainer disclosures.
- **W7–W8, Jan 18–31:** arXiv report. **Post by Jan 27.** arm64 subsample and drift re-pull.
- **W9–W10, Feb 1–11:** condense to the magazine format and submit.
- **Fallback:** if the scans slip, protect the arXiv date and move the magazine submission to IEEE S&P (regular submission) or DTRAP.

## 8. Facts to verify before anything enters the manuscript
- RFC numbers for hybrid TLS and SSH ML-KEM, versus the IETF drafts.
- CVE-2026-2673 fix versions and distro backports.
- IANA codepoints 0x11EC, 0x11EB, 0x11ED.
- Whether CycloneDX 1.6 has `tlsGroups` (cbomkit-theia emits 1.6). This affects how PR #261 is described.
- CryptoCensus's depth of config parsing.
- arXiv IDs and venues of the cited preprints.
- The OpenSSL FIPS provider and hybrid groups.
- RHEL, UBI and AL2023 package versions and policy names. Read these from the images during the static run.

## 9. Decisions settled after review (Claude's calls; Srimukh can override)

1. **Headline metric: "PQ by default."** In C0 the server selects a hybrid group (0x11EC, 0x11EB or 0x11ED) when probed with **P1**.
   - P1 is what modern stock clients send: Chrome, Firefox, Go and curl on OpenSSL 3.5 all send hybrid plus X25519 key shares.
   - **P2** (does the server pull a classical-share client up to hybrid with an HRR) is a separate, secondary property, reported per implementation. Go, BoringSSL and rustls are expected to fail P2 and still count as PQ by default.
   - **Denominator:** images with a TLS or SSH listener in C0. Images whose TLS is off in C0 appear in the exclusion funnel as "TLS off by default", which is a finding in itself, and are reported separately under C1.
2. **Machine.** Srimukh's MacBook Air on Apple Silicon (arm64).
   - **linux/arm64 is the primary architecture** because it runs natively. linux/amd64 is a 10–20% subsample under emulation, with longer timeouts.
   - tshark runs **inside the probe container on the same Docker network**, so no host packet capture or `nsenter` is needed. Listener discovery uses `ExposedPorts` plus a TCP connect sweep from the probe container.
   - Images are pulled, scanned and pruned in batches of 10.
3. **Registries.** The core matched pairs use free, live artifacts: Docker Official, Chainguard free tier (`:latest`), Red Hat UBI (registry.access.redhat.com), Docker Hardened Images (if the free tier allows pulls after login) and ECR Public.
   - Bitnami is **excluded**. Its versioned tags moved to a paid catalog, and `bitnamilegacy` is no longer a shipped artifact.
   - Iron Bank is **optional**, only if Srimukh registers a free Platform One account.
   - Only derived data is published (SBOMs, configs, handshake logs, pcaps). Images themselves are never redistributed.
4. **C1 scope.** C1 is capped to the matched-pair images and the database/broker strata, about 60 images. The recipes are scripted and checked on the synthetic controls first. Statistics for C1 use n≈60.
5. **Upstream work.**
   - Before the W5 freeze, the only upstream action is **filing issues**.
   - The effective-defaults PRs, the cdxgen SSH reader (#4953), the CycloneDX proposal and the tracker come **after the tool outputs are frozen**: built in W6–W8 if time allows, otherwise after submission. They are kept strictly separate from the measured tool arms.
   - The PR #261 arm is frozen at the PR head commit on the W5 freeze date, and that SHA is recorded.
   - The study's own SSH resolver lives in `harness/static/`, and the cdxgen port reuses it afterward.
6. **Repo visibility.** The repo is public from the W2 pre-registration tag, and a Zenodo snapshot of that tag provides an outside timestamp.

## 10. Left to the builder
- Exact image list within each stratum, following the rules above.
- Script language (Python 3.12 plus bash proposed) and file formats.
- Probe timeouts and retries.
- Figure styling.
