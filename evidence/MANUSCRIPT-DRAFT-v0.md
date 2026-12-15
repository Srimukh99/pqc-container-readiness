# Post-quantum key exchange in container images: what CBOMs miss, and what their inventories already know

Dec 15, 2026 · @Srimukh

## Draft status

This is draft v0 for the IEEE Communications Magazine special issue "Post-Quantum Cryptography for Real-World Deployment". The deadline is 15 February 2027 and the target is 8 February. The limits are 5,500 words and six figures or tables.

**Every number comes from the claims ledger** (`evidence/loop3-c2/CLAIMS.md`) or from an evidence file named beside it, in the repository [Srimukh99/pqc-container-readiness](https://github.com/Srimukh99/pqc-container-readiness), branch `loop3-phase1`. Numbers marked **\[pending\]** wait on runs still going:

- the causal test (M4) is done and in Finding 2;
- the review's other items: a product-disjoint holdout, a publisher-matched comparison, a CBOM evaluation, a Kubernetes slice and native x86 for Iron Bank.

The eBPF check (freeze `d9d5f99`) and the C0 discovery re-check are done and in the text.

The human expert review is the author's step and is not done yet.

## Abstract

Whether a container's TLS server negotiates hybrid post-quantum key exchange is decided at four layers: the library default, the distribution's crypto policy, the server's configuration and the application's own group list. A Cryptography Bill of Materials (CBOM) records none of them as a key-exchange claim.

We ran live TLS 1.3 handshakes in an isolated lab against images from Docker Hub, Bitnami, Chainguard and the U.S. Department of Defense's Iron Bank. Of 95 first-wave servers with TLS switched on by a minimal recipe, 54 chose X25519MLKEM768, 30 stayed with X25519 and 11 accepted only P-256. Of the 25 P-256-only images across all lists, 21 are Iron Bank images, and none accepts the P-256 hybrid.

Applications override their libraries. Every official PostgreSQL release we tested (13-18) refuses the hybrid that the psql client offers. A sealed blind prediction from each image's inventory got 50 of 59 images right, against 33 for an always-classical baseline; all nine misses are PostgreSQL. Server-side eBPF tracing of 47 images confirms the mechanism inside the process: the server's own calls matched the sealed prediction for 43, and two independent tracers agreed on every image both could see.

No released CBOM tool made a structured key-exchange claim for any of the 36 images we scored. We give operators a five-step check that works today.

## Introduction

The first step in a post-quantum migration is an inventory. On 2 December 2026 the NSA advised owners of National Security Systems to accelerate their move to post-quantum cryptography, and to begin by inventorying cryptographic dependencies \[1\]. For most services those dependencies arrive inside a container image: a TLS library, a server that links it, and a base distribution that configures it.

Vendors now say the move has started at the image layer:

- Chainguard says post-quantum key exchange is on by default in its images \[2\].
- Docker says its Hardened Images on current bases use hybrid key exchange, while Docker Hub image pulls do not yet \[3\].
- A public note found that 13 of the 15 most-pulled TLS server images negotiate X25519MLKEM768 when given only a certificate and key \[4\].

Inventories tell a different story. CryptoCensus scanned 11,962 Docker Hub images: one in fifteen includes a library that supports post-quantum algorithms, but none holds a post-quantum key or certificate \[5\].

**Both views miss the layer where the decision is made.** A library that supports X25519MLKEM768 does not mean the server offers it. The application, the distribution policy or a configuration file can remove it, and a file-based inventory cannot see a default that no file states. Internet-scale studies measure what public endpoints negotiate \[6\]. They cannot see the images that operators deploy behind them.

This article measures that layer directly. We started containers in an isolated lab, enabled TLS with the smallest documented change, and recorded what each server negotiated. We then asked which layer made the decision, and whether the image's inventory could have predicted it. There are three findings:

1. Hardened federal images are the least ready: most P-256-only servers we found are Iron Bank images.
2. Applications override their libraries, and PostgreSQL is the clearest case.
3. Inventories already hold enough to predict the result, yet CBOM tools make no key-exchange claim at all.

We end with a checklist operators can run today.

## What prior work has not shown

No prior study measures what container images negotiate, attributes the result to the layer that decided it, and tests that attribution. Internet-scale studies see the negotiated group but not who chose it. Inventory studies see the libraries but not the negotiation. Our contribution is the measured gap between the two, attributed, tested causally and quantified across publishers.

| Work | Population | Method | Sees what is negotiated | Attributes it to a layer | Container images |
| --- | --- | --- | --- | --- | --- |
| [Mind the Gap](https://arxiv.org/abs/2607.29005) (Wickramasinghe, Jha, Shaghaghi, Li) | 1M web domains, 3 rounds | active scans from 11 vantage points | yes | by who manages the domain (provider or owner), not by configuration layer | no |
| [Dubey and Varshney](https://arxiv.org/abs/2606.16473) | 32,011 domains | browser, OpenSSL and packet inspection | yes | no | no |
| [Delgado, ePrint 2026/866](https://eprint.iacr.org/2026/866) | 29 scenarios; 1,000 public targets | multi-surface evidence: passive, active, certificates, registries | yes | separates evidence surfaces, not server layers | no |
| [Ibrahim et al., ePrint 2026/834](https://eprint.iacr.org/2026/834) | live endpoints | black-box TLS record inspection | yes | no | no |
| [CryptoCensus](https://sol.sbc.org.br/index.php/sbseg_estendido/article/view/44497) (Kapelinski, Kreutz) | 11,962 Docker Hub images | static scan of keys, certificates and libraries | no | no | yes (static) |
| [CyberNative note](https://github.com/CyberNative-AI/.github/pull/108) | 15 popular TLS server images | handshake with only a certificate and key | yes | no | yes |
| CBOM tools (cbomkit-theia, cdxgen) | any image | static inventory | no key-exchange claim (0 of 36 here) | no | yes (static) |
| **This work** | 2,613 images at default settings; 179 with TLS switched on | handshakes, two clients, server-side eBPF, crypto-policy files, causal tests, sealed blind predictions | yes | yes: library, distribution policy, configuration, application | yes |

The one layer-level fact the field already knows, that an application can set its own TLS groups, is where our study starts. What it adds is how often each layer decides the outcome, in which publishers' images, and whether an inventory can predict it.

## Four layers decide the key exchange

A server's key-exchange groups are set up to four times, and the last setting wins. OpenSSL installs its own default when the server creates a TLS context. A system configuration file, such as a distribution crypto policy, can replace it. Then the server's own configuration, and finally the application's compiled-in choice, can replace that again.

*Diagram: The last layer to set the groups wins; two of the four are in no file (Figure 1 · four layers that set a TLS server's key-exchange groups)*

Two of the four layers are written in no file. A library's default list and an application's compiled-in list exist only in code, so a scanner that reads an image's files can record the library version but not the groups that version will offer. Each non-hybrid result in loops 1 and 2 was traced to one of these layers and confirmed in source code (`evidence/loop1/`, `evidence/loop2/`).

## How we measured

**Corpus.** The universe is 2,760 products from public catalogues fetched on 12 December 2026:

- Iron Bank's Registry1 catalogue;
- Docker official and verified images;
- Bitnami, Chainguard and the CNCF landscape.

A pre-registered rule removed OS bases, runtimes, SDKs and tools, which left 2,353 applications. A fixed seed ordered them into waves of 500. Wave 1 pins 805 images by digest; waves 2-5 add 1,808 more (`corpus/loop3/RULES.md`).

**Two conditions.** C0 runs each image as shipped. C2 turns TLS on with the smallest documented change: a lab certificate, a throwaway password where needed, and the product's own TLS switch. No recipe sets a key-exchange group.

**Probes.** Each TLS endpoint receives fixed ClientHellos from OpenSSL:

- hybrid preferred (P1);
- classical only (P3);
- hybrid alone (P6);
- ML-KEM-1024 (P4) and SecP384r1MLKEM1024 (P5) for CNSA 2.0.

A group counts only when the handshake completes. A probe that times out is inconclusive, never "no TLS".

**Isolation.** Every target runs on an internal Docker network with no published ports. Nothing connects to a live or government system. Iron Bank images were pulled with the author's own Registry1 account.

**Validation.**

| Check | Result | Source |
| --- | --- | --- |
| Packet capture vs OpenSSL log, every Loop 3 TLS 1.3 probe | 796 agree, 0 disagree | `evidence/CROSS-CHECK.md` |
| Known-answer and negative controls | 6/6 and 5/5 pass | `evidence/loop3-controls/` |
| Second client (Go crypto/tls), all C2 servers | 129 same group, 0 different, 0 unexplained failures | `evidence/loop3-rerun/g1/` |
| Frozen-harness rerun of all C2 and holdout servers | identical except 2 Grafana servers newly found | `evidence/loop3-rerun/COMPARISON.md` |
| Server-side eBPF (bpftrace, Cilium Tetragon, eCapture) | 47 images: mechanism = sealed prediction 43/47; Tetragon = bpftrace 42/42; eCapture = probes 40/40, 0 disagree | `evidence/loop3-ebpf/` |

The harness and its classifier were frozen on a branch before each rerun. Predictions were sealed on GitHub before any image in their batch was measured.

## Finding 1: hardened federal images are the least ready

With TLS switched on and no group set, Iron Bank images are the most likely to refuse anything but P-256. Of the 25 P-256-only images across all C2 lists, 21 are Iron Bank images (`CLAIMS.md`). Chainguard's 7 first-wave servers all chose the hybrid.

*Chart: P-256-only servers cluster in the Iron Bank-heavy lists (Figure 2 · frozen-harness rerun, evidence/loop3-rerun/v3 (wave 1) and evidence/loop3-c2 (waves 2-5); classify\_v2)*

**They cannot take even the hybrid built on their own curve.** A P-256-only server could in principle accept SecP256r1MLKEM768, which pairs P-256 with ML-KEM-768. We offered it to all 25 (probe P7), and all 25 picked plain P-256. The one Iron Bank image that accepted it, grafana-plugins, already chose X25519MLKEM768.

**CNSA 2.0 support is thin.** In wave 1, 29 of 101 TLS endpoints accept SecP384r1MLKEM1024, and 13 of those also accept pure ML-KEM-1024. In the Iron Bank-heavy waves 2-5 the count is 1 of 26.

**It is not the product mix.** Restricted to the 17 products that Iron Bank and another publisher both ship, 8 of 31 Iron Bank images accept only P-256, against 8 of 85 elsewhere (Fisher exact p = 0.033). PostgreSQL is P-256 only everywhere up to release 17; leaving it out, the split is 7 of 28 against 0 of 73. Across all images, the P-256-only share is 21 of 59 for Iron Bank (95% CI 25-48%) and 11 of 90 for other Docker Hub images (7-21%) (`evidence/loop3-c2/PUBLISHER-MATCHED.json`).

**It is the distribution layer.** We read the crypto-policy files from all 59 Iron Bank images. 44 run a FIPS policy, which on RHEL 9 bases writes an OpenSSL Groups line of NIST curves only. 20 of the 21 Iron Bank P-256-only images run under that line. Of the 12 images under the same line that escaped it, 9 are Go servers, whose TLS stack ignores OpenSSL's policy, and 3 set their own groups (`evidence/loop3-policy/`).

The mechanism already holds its own fix. Newer FIPS and FIPS:STIG policies list the hybrids, and 7 of the 8 images under such a policy chose X25519MLKEM768. An operator who deploys the older-policy images as shipped gets no post-quantum key exchange, and no X25519 either.

## Finding 2: the application overrides the library

PostgreSQL never chose the hybrid in our tests, even on images whose OpenSSL offers it first. The server sets its own key-exchange groups, and the application layer is applied last.

**What PostgreSQL does.** Up to release 17, the setting `ssl_ecdh_curve` takes a single curve, by default prime256v1, so those servers accept only P-256. Release 18 renamed it `ssl_groups` and changed the default to `X25519:prime256v1` \[7\], so 18 negotiates classical X25519. Neither default contains the hybrid.

**What it costs.** psql offers X25519MLKEM768 in all 8 client versions we tested, and every PostgreSQL server refuses it (`evidence/loop3-clients/SUMMARY.md`). Both ends ship a post-quantum-capable OpenSSL, and the connection is still classical. Of the default client-server pairs we tested, only Valkey 7.2-9 and Redis on Alpine ended post-quantum.

**MySQL does the same.** Releases 8.0, 8.4 and 9 set their own group list, which leaves out X25519, and those servers accept only P-256. The current release sets a list with the hybrid first.

**Seeing it from inside the server.** The handshake shows the outcome but not who chose it. To show the mechanism we traced the server process with eBPF while the same probes ran. The trace records every call that sets groups and tags each by origin: the library's own default, a configuration directive, or the application. Development pilots of the tracer show:

- PostgreSQL 16 makes the legacy single-curve call with prime256v1.
- PostgreSQL 18 sets `X25519:prime256v1` itself.
- MySQL 8.4 sets `prime256v1:secp384r1:secp521r1`, overriding a crypto-policy list that had X25519 first.
- nginx and Redis make no call and keep OpenSSL's default.

Cilium Tetragon, a separate eBPF implementation, recorded the same calls. On the frozen tracer, run against predictions sealed before it ran, 43 of 47 traced images matched. PostgreSQL 13-17 made the legacy prime256v1 call (6 of 6), PostgreSQL 18 set X25519:prime256v1 itself (3 of 3), and MySQL 8.0, 8.4 and 9 set P-256, P-384 and P-521.

The four misses are themselves findings. The current `mysql:latest` sets its own list with the hybrid first and negotiates X25519MLKEM768: the override can help as well as hurt. Chainguard's nginx and its PostgreSQL 19 take a post-quantum-first list from Chainguard's own `openssl.cnf`. The fourth, an Iron Bank nginx image, takes its list from a crypto policy. Tetragon agreed with bpftrace on all 42 images both could hook, and the ServerHellos eCapture captured matched the probes on all 40 it recorded (`evidence/loop3-ebpf/`).

**Changing the setting changes the outcome.** To test cause rather than correlation, we held the image, library, certificate and probes fixed and changed one server setting, then reverted it, with predictions sealed first (`evidence/loop3-m4/`).

| Server | Default | One setting changed | Reverted |
| --- | --- | --- | --- |
| PostgreSQL 18 (Debian, Alpine) | X25519 | `ssl_groups` with the hybrid first: **X25519MLKEM768** | X25519 |
| nginx 1.29 | X25519MLKEM768 | `ssl_ecdh_curve prime256v1`: **P-256 only** | X25519MLKEM768 |
| PostgreSQL 16, 17 | P-256 only | hybrid or X25519: **server refuses to start** | P-256 only |

The eBPF trace showed the server passing exactly the configured list in each run. The last row is a stronger result than we predicted: before release 18, PostgreSQL's setting builds a single elliptic-curve key, so it can name only NIST curves. No configuration gives PostgreSQL 13-17 post-quantum key exchange, or even X25519; upgrading is the only route.

**A blind test of the idea.** Before measuring 59 official images, we sealed a prediction for each from its inventory: library version, distribution policy and the product's known group setting. The predictor got 50 of 59 right; always guessing classical gets 33 (Cohen's kappa 0.702, exact McNemar p = 0.006). All 9 misses are PostgreSQL, and the predictor is fully right on 14 of 15 products. A naive rule that only reads the library version (OpenSSL 3.5 or later means hybrid) gets 47 (McNemar p = 0.25 against the predictor) (`evidence/loop3-holdout/SCORE.md`). The library is the starting point, and the application decides.

## Finding 3: inventories know, CBOMs don't say

No released CBOM tool made a structured key-exchange claim for any of the 36 images we scored against live handshakes. That includes 21 real images; with zero claims in 21, the 95% confidence interval for a tool's claim rate is 0-15%. The tools were cbomkit-theia v1.1.2 and its main branch, and cdxgen 13.2.0 and 13.9.0 (`evidence/cbom-2026-12-09/README.md`).

The tools were silent, not wrong: none made a false claim. But silence on the default is a real gap. 15 of the 21 real images negotiate hybrid ML-KEM by default, and no CBOM says so, because a library default is written in no file.

**Configuration-file settings can be read, but were not reported.** Our two positive controls set the groups only in `openssl.cnf`, and their handshakes followed that line. One unreleased cbomkit-theia build recorded the line as a property on the config file, but no tool turned it into a key-exchange claim. A fix that emits the groups for TLS 1.3 matched both handshakes, 2 of 2. It is in an open upstream pull request \[8\].

**The facts a prediction needs are already in an inventory:**

- the library and its version;
- the distribution's policy file;
- the product and its version.

From those, plus each product's documented group setting, the sealed predictor got 50 of 59 blind images right (Finding 2). What a CBOM lacks is the rule that turns them into a claim. For PostgreSQL and MySQL, that rule is the product's compiled-in default, which must be looked up once per product and release.

**A layered claim, scored.** We built that claim layer by layer and scored it on the 179 images with TLS switched on (`evidence/loop3-m6/`). A claim may say "unknown".

| Claim built from | Correct of those answered | Wrongly "post-quantum" | Unknown |
| --- | --- | --- | --- |
| Released CBOM tools | none answered | 0 | 179 |
| Library version only | 128 of 168 (76%) | 37 | 11 |
| + configuration and crypto policy | 145 of 171 (85%) | 19 | 8 |
| + application rules | 149 of 162 (92%) | 7 | 17 |

Each layer removes a class of false "post-quantum" claims, most of them Iron Bank images whose crypto policy a library-only claim cannot see. These rules were written after the measurement, so this table shows what each layer contributes; the frozen version is tested blind on new products **\[pending\]**.

This matches the wider census of Docker Hub. Post-quantum-capable libraries are common, and post-quantum keys and claims are absent \[5\]. Library presence is not key exchange: an inventory has to say what the server will negotiate, or say that it does not know.

## Validity and limits

The findings hold for images in a lab. They do not show what a particular deployment negotiates.

- **Default and minimal configurations only.** C2 changes nothing but the TLS switch. An operator who sets a group list gets what they set. Our point is what they get when they set nothing.
- **Most images do not serve TLS as shipped.** At C0, after a re-check with a more patient discovery, 23 of 805 first-wave images and 12 of 1,808 in waves 2-5 had TLS 1.3 up; 502 and 1,283 exited at start without companion services. C2 is where the comparison is made. The re-check found 8 more TLS servers and relabelled 64 hanging ports as inconclusive rather than "no TLS".
- **Emulated Intel images.** Most Iron Bank images have no ARM build and ran under emulation on an ARM Mac. Emulation changes speed, not the bytes a server sends, and every group in our results comes from a completed handshake. eBPF cannot trace emulated processes, so the server-side check covers native images only. A rerun on native x86 hardware is planned.
- **Selection.** The corpus is drawn by a fixed rule and seed from public catalogues, not from what is deployed most. Pull counts are not usage.
- **Front layers in Kubernetes.** In a cluster, clients get the groups of whichever layer terminates TLS, not the application's. We put the same nginx image behind four front layers in a local cluster (`evidence/loop3-k8s/`). ingress-nginx and Traefik chose the hybrid by default, even in front of a P-256-only application. Istio 1.31's ingress gateway and its sidecar mutual TLS stayed with classical X25519, even in front of a hybrid-capable one. Istio's mesh-wide setting `meshConfig.tlsDefaults.ecdhCurves`, set to X25519MLKEM768 first, turned the hybrid on at the gateway and off again when reverted, but left sidecar-to-sidecar traffic classical. A CBOM of the application image therefore describes only clients that reach the container directly.
- **A point in time.** Images, bases and defaults change with each release. Raw records, digests and code are published so that the measurement can be repeated.

## Operator checklist

Five checks find which layer decides a service's key exchange. Each takes minutes and needs only OpenSSL 3.5 or later on the testing side.

1. **Handshake with the running service, not its inventory.** From inside your own network, connect to each TLS port with `openssl s_client -tls1_3 -groups X25519MLKEM768` and read the negotiated group. Docker documents the same check for its own endpoints \[3\]. A library version in an SBOM or CBOM does not answer this.
2. **Look for the application's own group setting.** Check PostgreSQL `ssl_groups` (`ssl_ecdh_curve` before 18), MySQL's TLS group options, nginx `ssl_ecdh_curve` and HAProxy `curves`. If the setting exists and omits the hybrid, the library default does not apply.
3. **Read the distribution policy.** On RHEL-family bases, including many Iron Bank images, check the system crypto policy and any `Groups` line in `openssl.cnf`.
4. **Test both ends.** A client that offers the hybrid gains nothing against a server that refuses it, as with psql and PostgreSQL. Test the client libraries that call your services too.
5. **For CNSA 2.0, test the P-384 hybrid explicitly.** Offer SecP384r1MLKEM1024 on its own. In our first wave only 29 of 101 TLS endpoints accepted it.

In Kubernetes, check the layer that terminates TLS, not only the image. On Istio 1.31, `meshConfig.tlsDefaults.ecdhCurves: [X25519MLKEM768, X25519]` made the ingress gateway negotiate the hybrid in our test. Mesh-internal mutual TLS stayed classical whatever we set.

Keep base images current: OpenSSL 3.5 or later and Go 1.24 or later offer the hybrid first by default. Rebuild after base updates. Where the application sets its own list, add the hybrid there: on PostgreSQL 18, `ssl_groups = 'X25519MLKEM768:X25519:prime256v1'` made it negotiate X25519MLKEM768 in our test. PostgreSQL 17 and earlier cannot do this and must be upgraded.

## Conclusion

Shipping a post-quantum-capable library is necessary but not enough. In the images we measured, the application's own group list and the distribution's policy overrode the library for widely used servers such as PostgreSQL and MySQL. Two of the four layers are written in no file. Hardened federal images, the ones built for the most sensitive deployments, were the least ready. An inventory already holds the facts to predict the result, so the next step for CBOM tools is to state what a server will negotiate, or to say that they cannot tell. Until then, the only reliable answer is a handshake.

## References

Each source below was opened on 14 December 2026. \[1\] still needs the primary NSA document, and \[6\] needs its peer-reviewed venue confirmed.

1. NSA advisory of 2 December 2026 on accelerating post-quantum migration, as reported in [Docker and the move to post-quantum cryptography](https://www.docker.com/?p=96595) (Docker, 4 December 2026) and by [Snyk](https://snyk.io/blog/nsa-post-quantum-cryptography-inventory-cbom/). **Primary NSA URL to add.**
2. Chainguard, [PQC readiness](https://www.chainguard.dev/solutions/pqc-readiness).
3. Docker documentation, [Post-quantum key exchange at Docker](https://docs.docker.com/reference/post-quantum-cryptography/).
4. CyberNative AI, [Note: 13 of 15 popular TLS server images negotiate post-quantum key exchange with only a cert and key](https://github.com/CyberNative-AI/.github/pull/108), GitHub, 18 October 2026.
5. C. Kapelinski and D. Kreutz, [CryptoCensus: Cryptographic Posture and Post-Quantum Readiness of Docker Hub](https://sol.sbc.org.br/index.php/sbseg_estendido/article/view/44497), SBSeg 2026 (extended proceedings).
6. [Mind the Gap: Policy vs Reality in Post-Quantum TLS Deployment](https://arxiv.org/abs/2607.29005), arXiv:2607.29005; and V. M. Dubey and G. Varshney, [Measurement Study of Post-Quantum Readiness of Internet: 2026](https://arxiv.org/abs/2606.16473), arXiv:2606.16473. **Venue of the first to confirm.**
7. PostgreSQL 18 documentation, [Connections and Authentication: SSL](https://www.postgresql.org/docs/18/runtime-config-connection.html) (`ssl_groups`).
8. cbomkit-theia [pull request #261](https://github.com/cbomkit/cbomkit-theia/pull/261) (the author's; see Statements).
9. Data, code and raw records: [github.com/Srimukh99/pqc-container-readiness](https://github.com/Srimukh99/pqc-container-readiness); Zenodo DOI to add on release.

## Figures, tables and statements

| Item | Content | State |
| --- | --- | --- |
| Figure 1 | Four layers that set the groups | drawn |
| Figure 2 | C2 classes by publisher | drawn |
| Table 1 | Validation checks | drawn |
| Figure 3 | eBPF trace: who set the groups, for each product, against sealed predictions | data ready: `evidence/loop3-ebpf/SUMMARY.json` |
| Figure 4 | Client-server matrix: which default pairs end post-quantum | to draw from `evidence/loop3-clients/` |
| Table 2 | Operator checklist (may stay as a list) | drawn |

**AI-use statement (draft).** An AI assistant (Anthropic's Claude) helped write measurement code, run analyses and draft text under the author's direction. The author checked every number against the claims ledger and the raw records, and takes responsibility for the content. Wording to be matched to IEEE's current author policy before submission.

**Conflict of interest (draft).** The author has contributed pull requests to cbomkit-theia, one of the tools evaluated (#251, #254 and #260 merged; #261 open, including the fix described in Finding 3). Any other affiliations and interests: for the author to complete.
