# Which TLS Connection Gets Post-Quantum Protection? Lessons from Container Images

**Srimukh Yerneni**  
Independent researcher, Austin, Texas, USA

## Abstract

A database administrator upgrades a container to a release that includes hybrid post-quantum key exchange. How can the administrator tell whether clients benefit? In an isolated experiment, PostgreSQL 18 negotiated classical X25519, switched to the hybrid X25519MLKEM768 when we changed its server group list, and returned to X25519 when we restored the default. The library and certificate remained the same. We combined client handshakes with server-side tracing to locate the decision and repeated the experiment at a Kubernetes gateway, where a change at the edge left the mesh connection classical. In an initial blind evaluation of 59 images, an inventory-based predictor classified 50 correctly, compared with 47 for a library-version rule. All of the predictor's advantage came from one product, and it attributed the outcome to the wrong mechanism. On unfamiliar products, the revised predictor got 48 of 62 answered cases right compared with 45 for the library rule. Too few predictions differed to establish an advantage. We show how operators can separate a library capability, a prediction about a configured server, and an observation on a particular connection. This distinction helps teams decide what to change and where to verify the result.

## Why the database chose X25519

Imagine an operator reviewing a migration report. An updated container now includes a cryptographic library that implements hybrid key exchange. The report marks the service ready. A client that offers the hybrid still connects using classical X25519. Who owns the next change?

We reproduced that mismatch with PostgreSQL 18. The server supplied its own list of permitted groups to the TLS library. The list contained X25519 and prime256v1, another name for P-256. The hybrid never appeared on it. Upgrading a library underneath that setting would leave the administrator with the same question about the application's choices.

A TLS 1.3 group determines how the peers establish a shared secret. The hybrid X25519MLKEM768 combines the classical X25519 mechanism with ML-KEM-768 [1]. A server can use the same authentication certificate with either key exchange. Examining the certificate alone therefore cannot answer which exchange protected a session. Our measurements concern key establishment. They do not establish post-quantum authentication or compliance with a cryptographic policy.

The practical challenge is deciding what a readiness report should describe. An image identifies a set of files. A running server selects a TLS implementation and applies configuration. A client offers a set of groups. A gateway may terminate the connection before it reaches that server. Each fact changes what the operator can conclude from a successful test.

## What an inventory can tell us

CryptoCensus provides a way to study cryptographic artifacts across Docker Hub [2]. Hidden Ciphers examines how to discover cryptographic assets in software and configuration [3]. Docker documents how to inspect a runtime and test an endpoint with a hybrid-only offer [4]. Internet measurement work examines the choices visible at public endpoints [5].

A particularly close comparison is CyberNative AI's technical note on popular container images [6]. Its authors supplied certificates and keys to pinned servers and recorded the groups they negotiated. That work already demonstrates the value of running the images. We ask a further question. If an inventory predicts the outcome correctly, has it identified the setting an operator should change?

To answer it, we connect the files in an image to the calls made by the running server, test a proposed explanation by changing a setting and restoring it, and check whether a different TLS termination point changes the result. We score the prediction of hybrid use separately from our study of the mechanism. A match on one can conceal an error on the other.

## Follow the connection to its owner

Start with the process that accepts the client's TLS handshake. For that process, four sources can affect which groups are available.

* **Runtime.** A server using a Go TLS implementation can make its own choices even when the image contains a system OpenSSL library. Identify the executable before assigning a library default to it.
* **Distribution policy.** An application using the system library may inherit a policy through a configuration file or a symbolic link. An inventory that records only the name of that file can miss the actual policy.
* **Server configuration.** A directive can restrict the groups that the server accepts. PostgreSQL exposes a group setting in release 18 [7].
* **Application code.** A server can supply a group list programmatically. A default compiled into the application may leave no corresponding entry in a configuration file.

These sources form a diagnostic checklist. Their precedence depends on the program and the order in which it initializes TLS. A policy file is relevant only if the process reads it and retains its effect.

## How we tested the explanation

We selected application images from publisher catalogs, pinned their contents by digest and started servers on internal Docker networks without published ports. We distinguish images started as shipped from the condition used for the analysis below. In the latter, we enabled TLS with product-specific startup settings, lab credentials where needed and certificates. We left group lists untouched except in the explicitly labeled intervention experiments. The repository contains the selection rules, probe definitions, records and scoring code [8].

**Define the client before interpreting a default.** Our primary OpenSSL client sent key shares for X25519MLKEM768 and X25519, with the hybrid first. A classical control offered X25519 and P-256. A separate test offered only the hybrid. The primary offer measures a choice under specified conditions. The hybrid-only offer tests whether a connection can succeed when there is no classical alternative. A deployment whose clients send a different first flight can behave differently.

We counted a negotiated group only after the handshake completed. A timeout remained inconclusive. We describe an endpoint as P-256 only within these probes when it refused the primary offer and completed the classical control using P-256. This label leaves other untested groups open. For an image with multiple endpoints, the image-level analysis uses the most capable observed endpoint. A positive result therefore cannot establish that every listener in the image offers the same protection.

**Check the client.** We repeated the comparison using a Go client. On 129 endpoints where both clients completed the exchange, they selected the same group in every case. On 90 endpoints neither completed. We retained the noncompletions separately. The agreement check used corrected database protocol handling after an earlier client implementation failed to initiate the required protocol exchange.

**Observe the server.** We used extended Berkeley Packet Filter (eBPF) tracing to observe calls that set TLS groups. A call during library initialization carries a different explanation from a call made by application code after initialization. We recorded the configured group list where visible and compared the trace with a mechanism prediction sealed before observation.

Of 53 selected images, 47 could be observed on the supported architecture. The predicted mechanism matched in 43 of 47. A second tracing implementation, Tetragon, agreed with bpftrace on the 42 images both could observe. Independent packet capture agreed with the probe on the 40 images for which a capture was available. These checks cover different subsets. Agreement between observers does not rule out a call that both miss.

## What changed when we changed one setting?

We kept the image, library, certificate and client offers fixed. We measured the default, changed one server setting, and restored it. Table 1 reports the resulting sequence. The gateway and sidecar rows describe separate connections during the same mesh experiment.

**Table 1. Reversing a setting identifies the connection it controls.**

| TLS endpoint | Default | Intervention | Observed with change | Restored |
|---|---|---|---|---|
| PostgreSQL 18 on Debian and Alpine | X25519 | Put the hybrid first in the server group list | Hybrid | X25519 |
| nginx 1.29 | Hybrid | Restrict the server to prime256v1 | P-256 only | Hybrid |
| Istio ingress gateway | X25519 | Put the hybrid first in mesh TLS defaults | Hybrid | X25519 |
| Istio sidecar mutual TLS | X25519 | Apply the same mesh change | X25519 | X25519 |

For PostgreSQL, the trace showed the application passing the configured group list. When the administrator placed the hybrid first, the primary client negotiated it. Restoring the default restored the classical result. The nginx experiment changed the outcome in the opposite direction. Together, these tests show how a configuration change can enable or remove hybrid negotiation without changing the library.

An unsuccessful change also taught us something. On the tested PostgreSQL 16 and 17 builds, supplying a hybrid group or X25519 to the older single-curve setting prevented startup. We had predicted that X25519 would work. The startup logs and the legacy curve call explain why that prediction failed. A server that cannot start is an availability failure and supplies no negotiated group.

### The gateway can hide the backend

In a local Kubernetes deployment, we placed the same nginx backend behind different TLS termination points. An ingress could negotiate the hybrid with its client even while the backend was configured for P-256 only. The external handshake alone could not establish the group's identity on a later connection.

The Istio experiment goes further. Changing a mesh setting moved the gateway to hybrid key exchange and restoring it returned the gateway to X25519. The observed sidecar connection remained on X25519 throughout. An operator who verified only the gateway would have closed a migration task that was still open for the internal connection.

For deployment teams, this is a reason to draw the path before interpreting a scan. Mark each point where TLS ends. For each subsequent hop, determine whether a new TLS connection exists and who initiates it. Record an unobserved hop as unknown.

## When a correct prediction suggests the wrong fix

In the first blind test we committed predictions before measuring 59 official images. The prediction target was binary. Would the server choose the hybrid under the primary client offer? Predicting the exact classical group is a separate task.

The predictor was correct on 50 of 59 images. Always predicting classical was correct on 33. The exact paired McNemar test gave p = 0.006. A stronger comparator used the system OpenSSL version, falling back to Go versions when OpenSSL was absent. It was correct on 47 of 59. Against that comparator, the paired result was p = 0.25. The blind test therefore leaves the advantage over a library rule uncertain.

The three additional correct answers were all MySQL images. The predictor inferred a classical outcome from the distribution policy. Server observations showed that MySQL set its own list. A team following the prediction's explanation could have edited the policy file and left the controlling application setting intact. This is the operational cost of a correct answer for the wrong reason.

All nine misses were PostgreSQL images. Several releases of a single product can repeat the same implementation decision. The image-level test treats those observations as independent pairs and can overstate the strength of the evidence across products. The first holdout is informative about these images and much less informative about generalization to new server families.

### What the tools actually reported

A cryptography bill of materials (CBOM) records cryptographic assets and their relationships. We asked a narrow question of the evaluated tool outputs. Did they contain a structured claim that could be scored against the server's key exchange? A tool may still provide useful inventory information while remaining silent on this question.

The dedicated evaluation included 36 images, of which 21 were real application images. On that real subset, the stock cbomkit-theia evaluation yielded 15 silent results and 6 failed or missing results. The cdxgen Docker evaluation yielded 20 silent results and 1 failed or missing result. Neither produced a scorable structured group claim on this subset. A failed extraction cannot establish what a successfully generated inventory would have contained.

### What a richer inventory might predict

We then studied a separate question using 179 TLS-enabled images. We combined extracted facts with rules developed after seeing measurements. The library comparator used the system OpenSSL version where available and otherwise used Go version evidence. The richer method followed configuration links, read policy and server settings, interpreted runtime versions, and added application-specific rules. It could decline to predict. This retrospective comparison reuses known outcomes, including images from the earlier holdout.

**Table 2. Retrospective predictions on the same 179 images. A false hybrid claim means the report predicted hybrid and the measured outcome was classical.**

| Evidence used | Answered | Correct | False hybrid | False classical | Unknown |
|---|---:|---:|---:|---:|---:|
| Library rule | 168 | 128 | 37 | 3 | 11 |
| Runtime and configuration analysis | 171 | 145 | 19 | 7 | 8 |
| With application rules | 162 | 149 | 7 | 6 | 17 |

Changing the set of images a method answers can make its accuracy look better. We therefore compared the 159 images on which both the library rule and the full method answered. The library rule was correct on 123 and the full method on 146. The full method corrected 29 errors and introduced 6. The full method also made more false classical claims on this common subset, increasing them from 3 to 6.

The direction of error matters. A false hybrid claim can cause an operator to stop testing too soon. Of the library rule's 37 false hybrid claims, the richer method corrected 27, declined to answer 4 and repeated 6. A separate image that the library rule had classified correctly became a false hybrid claim. The net reduction therefore reflects both better decisions and a change in coverage.

These figures describe what we learned by examining known cases. They do not estimate prospective accuracy on unseen products. We next tested how much of the improvement carried over to unfamiliar products.

## Blind evaluation on unfamiliar products

We froze the revised predictor before pulling the holdout images and published its predictions before the first post-quantum probe. The source list contained 89 references to 87 distinct image digests. We counted each digest once. A classical TLS 1.3 handshake succeeded on 67 images across 30 product families. The remaining 20 did not pass this eligibility check. The results therefore describe servers that could complete the classical control in the lab.

Under the primary offer, 36 images selected the hybrid. Of the remainder, 22 were classified as classical X25519, 7 as P-256 only within the tested offers, and 2 supported the hybrid in isolation but selected a classical group when given a choice. Those last two cases show why a successful hybrid-only test cannot establish what happens during ordinary negotiation.

Both methods answered the same 62 images and abstained on 5. The revised predictor got 48 of 62 right (77.4%, Wilson 95% interval 65.6% to 86.0%, Cohen's kappa 0.543). The library rule got 45 of 62 right (72.6%). On the same 62 images, always predicting classical was correct on 29. The revised predictor beat that constant baseline in the image-level exact McNemar test (p = 0.0026).

The more informative comparison was with the library rule. Only the revised predictor was correct on 8 images, and only the library rule was correct on 5. The 13 discordant pairs fell below our prespecified minimum of 15. The comparison was underpowered (two-sided exact McNemar p = 0.581). Weighting each family equally gave the revised predictor a descriptive advantage of 10.6 percentage points. Leaving out one family at a time gave advantages from 7.5 to 12.6 percentage points. Neither calculation establishes superiority across products.

The richer model made 9 false hybrid claims compared with 15 for the library rule, while false classical claims rose from 2 to 5. In one miss the predictor identified a Go entrypoint in a Zabbix image, while the observer recorded an application call specifying P-256. The distinction between the startup program and the TLS process matters. The tracing run observed 45 of 49 eligible arm64 images. We leave mechanisms unresolved where the evidence cannot identify them.

The PostgreSQL and MySQL rules applied to none of these new families. This experiment tests transfer of the general rules. It cannot quantify the benefit of those product-specific overrides. For a migration decision, the evidence supports using inventory predictions to prioritize verification and keeping a completed handshake as the acceptance test.

## A readiness record an operator can verify

Consider a migration ticket for a database behind a gateway. A single checkbox for the image discards the information needed to resolve a failure. Table 3 gives a more useful record based on the PostgreSQL intervention.

**Table 3. Example record for a direct connection before the setting change.**

| Field | Example entry |
|---|---|
| Scope | Direct PostgreSQL 18 server listener in the isolated lab |
| Capability | The tested build can complete hybrid key exchange after a group-list change |
| Client offer | Hybrid and X25519 key shares, hybrid first |
| Observed result | Completed with X25519 under the default configuration |
| Evidence for cause | Application group-setting call, confirmed by change and restoration |
| Owner and next check | Database operator verifies the server setting and repeats the handshake |
| Outside this observation | Any gateway, sidecar or other client profile |

In an operational record, include the image digest, configuration revision, client build, endpoint and observation time. Keep a predicted outcome separate from a measured one. Record whether the cause was inferred from files, observed in a process or tested by intervention. A failure to obtain an inventory and an inventory with no relevant claim require different follow-up.

Prioritize checks where an incorrect claim would end a migration prematurely. Begin with services whose library supports the hybrid but whose application defaults are unknown. Test each termination point with the client profile that matters to users. Where a policy intentionally restricts the allowed groups, involve the policy owner before changing it. A classical result by itself does not establish a policy violation.

## Limits and conclusion

These results describe selected, runnable images in a controlled lab. Startup failures, architecture availability and TLS enablement affect which images enter the analysis. Publisher populations contain different products and releases. A comparison between catalogs cannot by itself establish the effect of hardening. Likewise, an observed call is evidence for a mechanism, while a controlled change establishes a narrower causal claim for the tested build and setting.

The blind comparison on unfamiliar products was underpowered. We cannot establish that inventory enrichment outperforms a library check or that the methods are equivalent. The clearest result is a distinction an operator can act on. In PostgreSQL the application controlled the choice. In the mesh the same administrative change reached the gateway and left another connection unchanged. And in the blind test a prediction could be correct while pointing to the wrong owner. A useful inventory should help an operator locate the next check. A useful migration report should say which connection was verified, what it negotiated, and what evidence supports the explanation.

## Acknowledgment and disclosure

The author used Anthropic Claude and OpenAI Codex for assistance with measurement code, analysis and manuscript drafting. Codex also assisted with the literature comparison and revision. The author has contributed changes to cbomkit-theia, one of the evaluated projects. The stock-tool results above exclude the author's experimental modification.

## Author biography

Srimukh Yerneni is an independent researcher in Austin, Texas, USA. His research examines how cryptographic inventories and runtime measurements can inform post-quantum migration in containerized services.

## References

1. IETF, [RFC 10024, Post-Quantum Traditional (PQ/T) Hybrid Key Agreement Mechanisms for TLS 1.3](https://www.rfc-editor.org/rfc/rfc10024.html), 2026. Accessed on Dec. 15, 2026.
2. C. Kapelinski and D. Kreutz, [CryptoCensus, Cryptographic Posture and Post-Quantum Readiness of Docker Hub, research artifact](https://zenodo.org/records/22664939), 2026. Accessed on Dec. 15, 2026.
3. C. Näther and E. Hirsch, [Hidden Ciphers and Where to Find Them, Static Discovery and Assessment of Cryptographic Assets in Software](https://arxiv.org/abs/2608.04857), arXiv, 2026. Accessed on Dec. 15, 2026.
4. Docker, [Post-quantum key exchange at Docker](https://docs.docker.com/reference/post-quantum-cryptography/). Accessed on Dec. 15, 2026.
5. [Mind the Gap, Policy vs Reality in Post-Quantum TLS Deployment](https://arxiv.org/abs/2607.29005), arXiv, 2026. Accessed on Dec. 15, 2026.
6. CyberNative AI, [Note on post-quantum key exchange in popular TLS server images](https://github.com/CyberNative-AI/.github/pull/108), technical note, 2026. Accessed on Dec. 15, 2026.
7. PostgreSQL Global Development Group, [PostgreSQL 18, Connections and Authentication](https://www.postgresql.org/docs/18/runtime-config-connection.html). Accessed on Dec. 15, 2026.
8. S. Yerneni, [Container readiness measurement code and evidence](https://github.com/Srimukh99/pqc-container-readiness/tree/f1d744ae6149c13641c8082bf3fd15b5d1b6ffde), project repository, 2026. Accessed on Dec. 15, 2026.
