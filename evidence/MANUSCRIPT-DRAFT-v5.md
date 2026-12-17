# When Containerized Services Accept Hybrid TLS but Choose X25519

**Srimukh Yerneni**
Independent researcher, Austin, Texas, USA

## Abstract

A service can accept hybrid post-quantum key exchange and still choose a classical group when a client offers both. Across 67 container images that passed a classical TLS control, 38 negotiated the hybrid when it was the only choice. Under a mixed offer, 36 selected it. A second client reproduced the discrepancy on all four affected listeners in the two images. We use this difference to show how operators can verify a migration at each TLS termination point. Server traces and reversible configuration changes locate the decision in PostgreSQL and distinguish the response of an Istio gateway from that of a sidecar. On the 62 images for which both inventory methods made a prediction, a layered method classified 48 correctly and a library rule classified 45 correctly. The paired comparison was inconclusive. The layered method made six fewer false hybrid claims but missed three more hybrid outcomes. In a separate audit of 54 images, even a rule given the architecture and exact hashes of the installed system OpenSSL libraries would make at least nine errors if required to classify every image. We propose recording capability, observed selection and evidence for the controlling setting separately so that teams can identify which connection still needs work.

## A successful test that can close the wrong ticket

Consider two results from the same Couchbase listener. A client that accepts only hybrid key exchange completes the handshake. A client that offers both the hybrid and X25519, with the hybrid first, also connects. Its connection uses X25519.

We observed this pair of outcomes on two Couchbase listeners and two EMQX listeners. The two tests answer different operational questions. Can the service accept the hybrid? Will it select the hybrid when a client also offers a classical alternative? Recording only success or failure discards the difference.

An administrator who sees the classical result needs to decide where to intervene. In a separate PostgreSQL 18 experiment the server passed its own list of permitted groups to its TLS library. The list included X25519 and prime256v1, another name for P-256. An inventory of installed libraries could not reveal the effect of that application default on its own.

A TLS 1.3 group determines how the peers establish a shared secret. The hybrid X25519MLKEM768 combines the classical X25519 mechanism with ML-KEM-768 [1]. A server can use the same authentication certificate with either key exchange. Examining the certificate alone therefore cannot answer which exchange protected a session. Our measurements concern key establishment. They do not establish post-quantum authentication or compliance with a cryptographic policy.

The practical challenge is deciding what a readiness report should describe. An image identifies a set of files. A running server selects a TLS implementation and applies configuration. A client offers a set of groups. A gateway may terminate the connection before it reaches that server. Each fact changes what the operator can conclude from a successful test.

## What an inventory can tell us

CryptoCensus provides a way to study cryptographic artifacts across Docker Hub [2]. Hidden Ciphers examines how to discover cryptographic assets in software and configuration [3]. Docker documents how to inspect a runtime and test an endpoint with a hybrid-only offer [4]. Internet measurement work examines the choices visible at public endpoints [5].

A particularly close comparison is CyberNative AI's technical note on popular container images [6]. Its authors supplied certificates and keys to pinned servers and recorded the groups they negotiated. That work already demonstrates the value of running the images. We ask how often identical system library files accompany different choices. We also ask a practical question. If an inventory predicts the outcome correctly, has it identified the setting an operator should change?

To answer it, we connect the files in an image to the calls made by the running server, test a proposed explanation by changing a setting and restoring it, and check whether a different TLS termination point changes the result. We score the prediction of hybrid use separately from our study of the mechanism. A match on one can conceal an error on the other.

## Follow the connection to its owner

Start with the process that accepts the client's TLS handshake. For that process, four sources can affect which groups are available.

* **Runtime.** A server using a Go TLS implementation can make its own choices even when the image contains a system OpenSSL library. Identify the executable before assigning a library default to it.
* **Distribution policy.** An application using the system library may inherit a policy through a configuration file or a symbolic link. An inventory that records only the name of that file can miss the actual policy.
* **Server configuration.** A directive can restrict the groups that the server accepts. PostgreSQL exposes a group setting in release 18 [7].
* **Application code.** A server can supply a group list programmatically. A default compiled into the application may leave no corresponding entry in a configuration file.

These sources form a diagnostic checklist. Their precedence depends on the program and the order in which it initializes TLS. A policy file is relevant only if the process reads it and retains its effect.

## How we tested the explanation

We selected application images from Docker Hub, Bitnami, Chainguard and Iron Bank catalogs, pinned their contents by digest and started servers on internal Docker networks without published ports. We distinguish images started as shipped from the condition used for the analysis below. In the latter, we enabled TLS with product-specific startup settings, lab credentials where needed and certificates. We left group lists untouched except in the explicitly labeled intervention experiments. The project repository documents the selection rules and probe definitions [8]. We report the earlier mechanism experiments separately from the later prediction test. The populations overlap and their counts must not be added.

**Define the client before interpreting a default.** Our primary OpenSSL client sent key shares for X25519MLKEM768 and X25519, with the hybrid first. A classical control offered X25519 and P-256. A separate test offered only the hybrid. The primary offer measures a choice under specified conditions. The hybrid-only offer tests whether a connection can succeed when there is no classical alternative. A deployment whose clients send a different first flight can behave differently.

We counted a negotiated group only after the handshake completed. A timeout remained inconclusive. We describe an endpoint as P-256 only within these probes when it refused the primary offer and completed the classical control using P-256. This label leaves other untested groups open. For an image with multiple endpoints, the image-level analysis uses the most capable observed endpoint. A positive result therefore cannot establish that every listener in the image offers the same protection.

**Check the client.** We repeated the comparison using a Go client. On 129 endpoints where both clients completed the exchange, they selected the same group in every case. On 90 endpoints neither completed. We retained the noncompletions separately. The agreement check used corrected database protocol handling after an earlier client implementation failed to initiate the required protocol exchange.

**Observe the server.** Jeong and colleagues use extended Berkeley Packet Filter (eBPF) probes to identify cryptographic operations during execution [9]. We use eBPF to answer a narrower question about the origin of a server’s group list. On the earlier mechanism subset, we observed calls that set TLS groups. A call during library initialization carries a different explanation from a call made by application code after initialization. We recorded the configured group list where visible and compared the trace with a mechanism prediction sealed before observation.

In the earlier mechanism experiment, 47 of 53 images ran on the supported architecture. The original score counted 43 of 47 predictions as matches. Five correctly predicted that the observer would see no mechanism. Restricting the comparison to traces with an assigned origin left 38 matches in 42 cases. Removing the synthetic controls as well left 34 of 38. A second tracing implementation, Tetragon, agreed with bpftrace on the 42 images both could observe. Independent packet capture agreed with the probe on the 40 images for which a capture was available. These checks cover different subsets. Agreement between observers does not rule out a call that both miss.

## Testing the cause by restoring the original setting

We kept the image, library, certificate and client offers fixed. We measured the default, changed one server setting, and restored it. Table 1 reports the resulting sequence. The gateway and sidecar rows describe separate connections during the same mesh experiment.

**Table 1. Completed choices before, during and after an intervention. The last two rows share a mesh setting.**

| Endpoint | Before | Changed | Restored |
|---|---|---|---|
| PostgreSQL 18 | X25519 | Hybrid | X25519 |
| nginx 1.29 | Hybrid | P-256 only | Hybrid |
| Istio gateway | X25519 | Hybrid | X25519 |
| Istio sidecar | X25519 | X25519 | X25519 |

On both Debian and Alpine builds of PostgreSQL 18, the trace showed the application passing the configured group list. When the administrator placed the hybrid first, the primary client negotiated it. Restoring the default restored the classical result. Restricting nginx to prime256v1 changed the outcome in the opposite direction. Together, these tests show how a configuration change can enable or remove hybrid negotiation without changing the library.

An unsuccessful change also taught us something. On the tested PostgreSQL 16 and 17 builds, supplying a hybrid group or X25519 to the older single-curve setting prevented startup. We had predicted that X25519 would work. The startup logs and the legacy curve call explain why that prediction failed. A server that cannot start is an availability failure and supplies no negotiated group.

### A runtime setting can reverse the result

We tested a documented Go 1.24 switch [10] on a synthetic server. Six fresh launches used the same image and generated a fresh P-256 certificate each time. The sequence was default, disabled, default, explicitly enabled, disabled, default. On both launches with GODEBUG=tlsmlkem=0, OpenSSL and Go clients selected X25519 under mixed offers. On all four other launches, both selected X25519MLKEM768. The classical control succeeded every time. A hybrid-only offer elicited a server alert on both disabled launches and succeeded otherwise.

An operator who checks only the binary version would see no change through either reversal. Record the effective startup environment alongside the image digest. These repeated interventions test one build and contribute no independent observations to the accuracy comparison.

### The gateway can hide the backend

In a local Kubernetes deployment, we placed the same nginx backend behind different TLS termination points. An ingress could negotiate the hybrid with its client even while the backend was configured for P-256 only. The external handshake alone could not establish the group's identity on a later connection.

In Istio 1.31, putting the hybrid first in `meshConfig.tlsDefaults.ecdhCurves` moved the gateway to hybrid key exchange. Restoring the setting returned the gateway to X25519. The observed sidecar connection remained on X25519 throughout. An operator who verified only the gateway would have closed a migration task that was still open for the internal connection.

Istio documents the scope of this setting and reports broader default support starting in release 1.32 [11]. Our test verifies the behavior of the earlier release. It makes no prediction about a particular newer installation. We tested the gateway and sidecar independently. We did not follow a single request through both.

For deployment teams, this is a reason to draw the path before interpreting a scan. Mark each point where TLS ends. For each subsequent hop, determine whether a new TLS connection exists and who initiates it. Record an unobserved hop as unknown.

## When a correct prediction suggests the wrong fix

In the first holdout we committed predictions before measuring 59 official images. The prediction target was binary. Would the server choose the hybrid under the primary client offer? Predicting the exact classical group is a separate task.

The predictor was correct on 50 of 59 images. Always predicting classical was correct on 33. The exact paired McNemar test gave p = 0.006. A stronger comparator used the system OpenSSL version, falling back to Go versions when OpenSSL was absent. It was correct on 47 of 59. Against that comparator, the paired result was p = 0.25. This test therefore leaves the advantage over a library rule uncertain.

The three additional correct answers were all MySQL images. The predictor inferred a classical outcome from the distribution policy. Server observations showed that MySQL set its own list. A team following the prediction's explanation could have edited the policy file and left the controlling application setting intact. This is the operational cost of a correct answer for the wrong reason.

All nine misses were PostgreSQL images. Several releases of a single product can repeat the same implementation decision. The image-level test treats those observations as independent pairs and can overstate the strength of the evidence across products. The first holdout is informative about these images and much less informative about generalization to new server families.

### What the tools actually reported

A cryptography bill of materials (CBOM) records cryptographic assets and their relationships. We asked a narrow question of the evaluated tool outputs. Did they contain a structured claim that could be scored against the server's key exchange? A tool may still provide useful inventory information while remaining silent on this question.

The dedicated evaluation included 36 images, of which 21 were real application images. On that real subset, the stock cbomkit-theia evaluation yielded 15 silent results and 6 failed or missing results. The cdxgen Docker evaluation yielded 20 silent results and 1 failed or missing result. Neither produced a scorable structured group claim on this subset. A failed extraction cannot establish what a successfully generated inventory would have contained.

### What a richer inventory might predict

We then studied a separate question using 179 TLS-enabled images. We combined extracted facts with rules developed after seeing measurements. The library comparator used the system OpenSSL version where available and otherwise used Go version evidence. The richer method followed configuration links, read policy and server settings, interpreted runtime versions, and added application-specific rules. It could decline to predict. This retrospective comparison reuses known outcomes, including images from the earlier holdout.

**Table 2. Retrospective decisions on 179 images. A false hybrid claim predicts hybrid for a classical outcome.**

| Method | Correct | False hybrid | False classical | Unknown |
|---|---:|---:|---:|---:|
| Library | 128 | 37 | 3 | 11 |
| Runtime and config | 145 | 19 | 7 | 8 |
| With app rules | 149 | 7 | 6 | 17 |

Changing the set of images a method answers can make its accuracy look better. We therefore compared the 159 images on which both the library rule and the full method answered. The library rule was correct on 123 and the full method on 146. The full method corrected 29 errors and introduced 6. The full method also made more false classical claims on this common subset, increasing them from 3 to 6.

The direction of error matters. A false hybrid claim can cause an operator to stop testing too soon. Of the library rule's 37 false hybrid claims, the richer method corrected 27, declined to answer 4 and repeated 6. A separate image that the library rule had classified correctly became a false hybrid claim. The net reduction therefore reflects both better decisions and a change in coverage.

These figures describe what we learned by examining known cases. They do not estimate prospective accuracy on unseen products. We next evaluated the frozen rules on a separate TLS-enabled cohort.

## What transferred to the next cohort

We excluded product families in earlier TLS-enabled measurement lists and earlier project loops using a scripted family-name rule. We selected server products with a documented TLS setting in a fixed catalog order. We froze the predictor before the new image pulls. We validated startup using a classical-only offer and published the predictions and inclusion list before the new post-quantum probes.

The source list contained 89 references to 87 distinct digests. We kept the first reference per digest. Of these, 67 images across 30 families completed the classical control. The other 20 did not meet that criterion. A failed launch, an unsupported protocol and an incomplete handshake all prevent inclusion. None establishes a classical-only outcome. The resulting sample covers 49 native arm64 images and 18 amd64 images run under emulation.

The split applies to TLS-enabled runs. A subsequent audit found that earlier as-shipped runs had already included 29 of the 67 digests. Three had completed the mixed-offer handshake in that condition. We retain the planned analysis and report exclusions separately below. The seal establishes the order of the new predictions and measurements. It cannot establish that every product was previously unseen.

### Capability and selection on the same listener

Table 3 pairs offers on the same listener. The mixed offer included both hybrid and X25519 key shares. A hybrid-only failure means that the test did not establish hybrid support. Other client offers might produce a different outcome.

**Table 3. TLS listener outcomes by client offer. Each row counts listeners.**

| Mixed offer | Hybrid alone completed | Hybrid alone did not complete |
|---|---:|---:|
| Hybrid selected | 40 | 0 |
| X25519 selected | 4 | 31 |
| P-256 only under the probes | 0 | 7 |

Arifin and Chung distinguish support from selection on inbound SMTP by varying the client offer [12]. Our container study connects this distinction to pinned software and the configuration an operator can change. The four exceptions came from the Couchbase and EMQX images in the opening example. In total, 44 of 82 classified listeners completed the hybrid-only test, while 40 selected the hybrid under the mixed offer. Fourteen images had multiple classified listeners. Within each of those images, the listeners agreed on whether the mixed offer selected the hybrid. Choosing the best observed endpoint therefore did not change the binary outcome in this cohort. The listener counts are descriptive because listeners in an image can share a TLS stack.

**A targeted second-client check.** After scoring, we repeated both offers with Go 1.25.14 on all four exceptional listeners. We verified the outgoing groups and key shares in the first client message. On each listener we used fresh connections in the order mixed, hybrid alone, hybrid alone, mixed. All eight mixed offers selected X25519. All eight hybrid-only offers completed with X25519MLKEM768. The hybrid and classical nginx controls behaved as expected. The two clients thus agreed on the contrast. These 16 handshakes repeat observations on two selected images and add no independent products to the comparison.

### How often a positive prediction was right

The frozen predictor inferred a likely runtime from the executable, startup arguments and image contents. It used runtime version evidence, followed configuration links and applied policy or application rules where applicable. The comparator used the system OpenSSL version or, when that was unavailable, Go version evidence. Both methods could abstain. The prediction target was whether the mixed offer selected the hybrid.

**Table 4. Inventory decisions against observed mixed-offer outcomes on 67 images. Both methods abstained on the same five images.**

| Inventory decision | Observed hybrid | Observed classical |
|---|---:|---:|
| Layered predicts hybrid | 28 | 9 |
| Layered predicts classical | 5 | 20 |
| Library predicts hybrid | 31 | 15 |
| Library predicts classical | 2 | 14 |
| Both abstain | 3 | 2 |

Of 37 images the layered method would have cleared for hybrid use, 9 selected a classical group. The library rule would have cleared 46, including 15 classical outcomes. Pairing the decisions shows how this happened. On the 29 classical images, the layered method corrected seven false assurances and introduced one (exploratory two-sided exact McNemar p = 0.0703). On the 33 hybrid images, it recovered one missed hybrid and lost four.

For an operator, the trade is six fewer false assurances at the cost of three additional missed hybrids. In an exploratory calculation, assume each type of error carries a fixed cost and correct answers cost nothing. The layered method had lower total cost on this sample whenever a false assurance cost more than half as much as a missed hybrid. Giving every family equal weight reduced that threshold to one quarter. Actual operating costs were not measured.

The layered predictor was correct on 48 of 62 answered images (77.4%, Wilson 95% interval 65.6% to 86.0%, Cohen’s kappa 0.543). The library rule got 45 of 62 right (72.6%). Counting abstentions as unanswered, the two methods delivered correct answers on 48 and 45 of the 67 eligible images. Always predicting classical was correct on 29 of the 62 paired images. The image-level exact McNemar comparison of the layered predictor with this constant baseline gave p = 0.0026.

Against the library rule, the layered method gained 4.8 percentage points. It won 8 comparisons and lost 5. The 13 disagreements fell below the prespecified minimum of 15 (two-sided exact McNemar p = 0.581). Assuming independent images, the exact 95% binomial interval for its 61.5% share of wins spans 31.6% to 86.1%. Either method could have the advantage on new products.

### How much depends on the product mix

The layered method had higher accuracy in 7 families, lower accuracy in 4 and the same accuracy in 19. Giving each family equal weight produced an advantage of 10.6 percentage points. Leaving out one family at a time gave advantages from 7.5 to 12.6 points. In an exploratory test that swapped the two method labels together within each family, the two-sided probability was 0.139. For the always-classical baseline the analogous result was 0.075. Both checks assume that swapping the methods for an entire family under the null leaves the joint distribution unchanged. Shared libraries can also link different families.

In a separate post-hoc check, excluding the three digests with earlier completed mixed offers left 47 versus 44 correct among 60 answered images and the same 8 versus 5 discordant pairs. Excluding every previously run digest left 27 versus 22 correct among 35 answered images. The latter comparison had only 9 discordant pairs and remains exploratory. Neither exclusion replaces the original cohort.

### What even exact library hashes miss

Could a more precise inventory resolve the errors? After scoring, we found 54 images with one distinct SHA-256 hash each for libssl and libcrypto among regular shared objects in system library directories. Grouping by architecture and both hashes gave 27 groups. Five groups containing 27 images included both outcomes. In one group, three images chose hybrid and three chose classical. Any deterministic rule given only that group identity must give all six the same answer and miss at least three.

Adding the smaller outcome count in each group gives a minimum of nine errors in 54 images, even if the rule designer sees every outcome. Matching also on paths and hashes of regular openssl.cnf files still leaves eight unavoidable errors. Two OpenSearch images in the same group chose different outcomes. We lack process mappings for that pair. These files describe what the image contains. The application may use another TLS implementation or supply its own settings. The bound applies only to these features and images and allows no abstentions.

### Which process owns the connection?

Two disagreements from a separate, ongoing family screen illustrate a limit of runtime prediction. We selected these cases after examining the predictions and checked the source revisions recorded in the images. Neither case enters the accuracy estimates above.

In Fusion, the system libcrypto banner read OpenSSL 3.3.2 and the server executable contained Go 1.26.11 build metadata. The application starts an HTTP listener with ListenAndServe [13]. In OpenWA, the system library reported OpenSSL 3.0.22. We queried the packaged Node.js executable in isolation. It reported OpenSSL 3.5.10 with shared OpenSSL disabled. Even this more precise inventory leaves the public connection unresolved. The application starts without HTTPS options, and its deployment guide directs operators to terminate TLS at a proxy [14].

We excluded both under the direct-listener rule [15]. A proxy could select either group. An operator should identify and test that proxy before assigning a readiness label to the connection.

### Where the explanation ran out

The new server-side observation run completed for 45 of 49 native images. Only 8 yielded an origin classification. The other 37 completed runs supplied no such attribution, and 4 images lacked a listener at one of the required stages. Origin labels reflect the calls visible to the observer. Even a library-default label does not rule out an unobserved override. We therefore cannot transfer the earlier tracing success rate to this cohort.

The repeat handshakes provide a separate consistency check. Across matching image and port pairs where the primary probe completed in both runs, all 48 selected the same group. These repeated connections check consistency on the observable subset. They cannot identify the cause.

One Zabbix image illustrates the distinction. The model relied on a Go entrypoint, while the observer recorded an application call specifying P-256. Inventory analysis can identify a startup program without identifying the process that handles TLS. The frozen PostgreSQL and MySQL rules were never activated in this cohort, so this experiment cannot estimate their individual value.

## A readiness record an operator can verify

For the PostgreSQL case, a migration ticket could read as follows.

**Scope.** Direct client connection to the PostgreSQL 18 listener in the lab.

**Capability.** The same build completed hybrid key exchange after a change to the application’s group list.

**Selection.** With both key shares present, the default configuration selected X25519.

**Evidence and owner.** A server trace showed the application setting its group list. Changing and restoring that setting changed and restored the result. The database operator owns this check. The observation leaves gateways and sidecars unverified.

In an operational record, include the image digest, configuration revision, client build, endpoint and observation time. Keep a predicted outcome separate from a measured one. Record whether the cause was inferred from files, observed in a process or tested by intervention. A failure to obtain an inventory and an inventory with no relevant claim require different follow-up.

Prioritize checks where an incorrect claim would end a migration prematurely. Begin with services whose library supports the hybrid but whose application defaults are unknown. Test each termination point with the client profile that matters to users. Where a policy intentionally restricts the allowed groups, involve the policy owner before changing it. A classical result by itself does not establish a policy violation.

## Limits and conclusion

These results describe selected, runnable images in a controlled lab. Startup failures, architecture availability and TLS enablement affect which images enter the analysis. Publisher populations contain different products and releases. A comparison between catalogs cannot by itself establish the effect of hardening. Likewise, an observed call is evidence for a mechanism, while a controlled change establishes a narrower causal claim for the tested build and setting.

A hybrid-only handshake would have given the migration engineer a reassuring answer on four listeners that selected X25519 when given a choice. For a release decision, record the group under the intended client offer, repeat the check at each TLS termination point and identify who controls the setting before proposing a fix. Use the inventory to prioritize verification. When the application serves HTTP behind a proxy, move the check to the proxy. When it serves TLS itself, test the group that the intended client actually negotiates.

## Acknowledgment and disclosure

Anthropic Claude and OpenAI Codex assisted with measurement code, analysis and manuscript drafting. Codex generated and revised text throughout this article, assisted with the literature review and produced the additional sensitivity and repeatability analyses. The author has contributed changes to cbomkit-theia, one of the evaluated projects. The stock-tool results above exclude the author's experimental modification.

## Author biography

Srimukh Yerneni is an independent researcher in Austin, Texas, USA. His research examines how cryptographic inventories and runtime measurements can inform post-quantum migration in containerized services.

## References

1. IETF, [RFC 10024, Post-Quantum Traditional (PQ/T) Hybrid Key Agreement Mechanisms for TLS 1.3](https://www.rfc-editor.org/rfc/rfc10024.html), 2026. Accessed on Dec. 15, 2026.
2. C. Kapelinski and D. Kreutz, [CryptoCensus, Cryptographic Posture and Post-Quantum Readiness of Docker Hub, research artifact](https://zenodo.org/records/22664939), 2026. Accessed on Dec. 15, 2026.
3. C. Näther and E. Hirsch, [Hidden Ciphers and Where to Find Them, Static Discovery and Assessment of Cryptographic Assets in Software](https://arxiv.org/abs/2608.04857), arXiv, 2026. Accessed on Dec. 15, 2026.
4. Docker, [Post-quantum key exchange at Docker](https://docs.docker.com/reference/post-quantum-cryptography/). Accessed on Dec. 15, 2026.
5. N. Wickramasinghe, F. Li, S. Jha and A. Shaghaghi, [Mind the Gap, Policy vs Reality in Post-Quantum TLS Deployment](https://arxiv.org/abs/2607.29005), arXiv, 2026. Accessed on Dec. 15, 2026.
6. CyberNative AI, [Note on post-quantum key exchange in popular TLS server images](https://github.com/CyberNative-AI/.github/pull/108), technical note, 2026. Accessed on Dec. 15, 2026.
7. PostgreSQL Global Development Group, [PostgreSQL 18, Connections and Authentication](https://www.postgresql.org/docs/18/runtime-config-connection.html). Accessed on Dec. 15, 2026.
8. S. Yerneni, [Container readiness measurement code and evidence](https://github.com/Srimukh99/pqc-container-readiness/tree/f1d744ae6149c13641c8082bf3fd15b5d1b6ffde), project repository, 2026. Accessed on Dec. 15, 2026.
9. S. Jeong et al., [Randomness-Anchored Runtime Discovery of Cryptographic Operations on Linux Using eBPF](https://opencryptology.org/2026/2345), Open Cryptology, report 2026/2345. Accessed on Dec. 16, 2026.
10. Go Authors, [Go 1.24 release notes, crypto/tls](https://go.dev/doc/go1.24#cryptotls), 2025.
11. J. Maertens, M. Connors and F. Herrera, [Istio PQC Update](https://istio.io/latest/blog/2026/pqc-update/), Dec. 9, 2026. Accessed on Dec. 16, 2026.
12. M. S. Arifin and T. Chung, [Who Chooses Post-Quantum? Hybrid Key Exchange on Inbound SMTP](https://arxiv.org/abs/2612.10319), arXiv, 2026. Accessed on Dec. 16, 2026.
13. Fusion, [Go HTTP server initialization](https://github.com/0x2E/fusion/blob/424fc446c8c5cf0651b2cd389996ea0a3c644a5b/backend/cmd/fusion/main.go#L49-L70), pinned source revision.
14. OpenWA, [TLS deployment guidance](https://github.com/rmyndharis/OpenWA/blob/50fa8df1692ce26773baa6afe7888212e058545a/README.md#L330-L332), pinned deployment guide.
15. S. Yerneni, [Prospective comparison among prediction disagreements](https://github.com/Srimukh99/pqc-container-readiness/blob/41364b42653c82b1fae216822a98db2036443d64/study/m10/PROTOCOL.md), registered protocol, 2026.
