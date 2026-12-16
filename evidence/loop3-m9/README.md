## Blind evaluation on unfamiliar products

We froze the revised predictor before pulling the holdout images and published its predictions before the first post-quantum probe. The source list contained 89 references to 87 distinct image digests. We counted each digest once. A classical TLS 1.3 handshake succeeded on 67 images across 30 product families. The remaining 20 did not pass this eligibility check. The results therefore describe servers that could complete the classical control in the lab.

Under the primary offer, 36 images selected the hybrid. Of the remainder, 22 were classified as classical X25519, 7 as P-256 only within the tested offers, and 2 supported the hybrid in isolation but selected a classical group when given a choice. Those last two cases show why a successful hybrid-only test cannot establish what happens during ordinary negotiation.

Both methods answered the same 62 images and abstained on 5. The revised predictor got 48 of 62 right (77.4%, Wilson 95% interval 65.6% to 86.0%, Cohen's kappa 0.543). The library rule got 45 of 62 right (72.6%). On the same 62 images, always predicting classical was correct on 29. The revised predictor beat that constant baseline in the image-level exact McNemar test (p = 0.0026).

The more informative comparison was with the library rule. Only the revised predictor was correct on 8 images, and only the library rule was correct on 5. The 13 discordant pairs fell below our prespecified minimum of 15. The comparison was underpowered (two-sided exact McNemar p = 0.581). Weighting each family equally gave the revised predictor a descriptive advantage of 10.6 percentage points. Leaving out one family at a time gave advantages from 7.5 to 12.6 percentage points. Neither calculation establishes superiority across products.

The richer model made 9 false hybrid claims compared with 15 for the library rule, while false classical claims rose from 2 to 5. In one miss the predictor identified a Go entrypoint in a Zabbix image, while the observer recorded an application call specifying P-256. The distinction between the startup program and the TLS process matters. The tracing run observed 45 of 49 eligible arm64 images. We leave mechanisms unresolved where the evidence cannot identify them.

The PostgreSQL and MySQL rules applied to none of these new families. This experiment tests transfer of the general rules. It cannot quantify the benefit of those product-specific overrides. For a migration decision, the evidence supports using inventory predictions to prioritize verification and keeping a completed handshake as the acceptance test.

## Reproduction

Run `python -m analysis.m9_score` at the repository root. The prediction seal is `f1d744ae6149c13641c8082bf3fd15b5d1b6ffde`. Frozen v4 supplied the outcomes. The separate frozen bpftrace observer ran without optional host-network capture. Three listeners were unavailable after restart and one before restart. The observer status alone cannot establish mechanism. See SCORE.json for individual diagnoses and unresolved cases. The post-hoc paired comparison is reproduced with `python analysis/review_analysis.py`.
