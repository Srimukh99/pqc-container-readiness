# What the inventory can establish

**Independent assessment.** The strongest contribution is a measured limit on what an operator can infer from installed software. Evidence for comparative superiority remains inconclusive. Keep the predictor comparison as an explicit test of generalization. Do not pool the model development set with M9.

## Where the contribution lies

[Docker](https://docs.docker.com/reference/post-quantum-cryptography/) already describes hybrid capability testing. [CyberNative AI](https://github.com/CyberNative-AI/.github/pull/108) tests pinned images, and [Arifin and Chung](https://arxiv.org/abs/2612.10319) study how offers affect SMTP negotiation. [PKI Consortium](https://pkic.github.io/cbom/methodology/lifecycle.html) distinguishes implemented, configured and observed cryptography. Avoid a priority claim about any of those ideas.

Our contribution joins three questions. Can identical inventory evidence imply different outcomes under one offer? Can a listener accept a hybrid yet select classical? Can changing and restoring a setting identify who controls the choice? The first uses an exploratory audit, the second uses paired handshakes and targeted replication, and the third uses separate intervention experiments. They have different denominators and support different conclusions.

## How to challenge the bound

The 67 sealed eligible images yielded 54 with one distinct system ELF hash per library. Thirteen fell outside that rule. Of 27 architecture and library groups, five contained both outcomes. Their minority counts were 3, 1, 1, 2 and 2. The best possible forced classifier on those keys therefore misses 9/54. Adding regular openssl.cnf paths and hashes gives 29 groups, five mixed with 26 images from 20 families, and 8/54 unavoidable errors. A classifier may abstain or use additional features. Neither bound compares directly to the 62 answered predictions.

The two amd64 OpenSearch images share both library hashes and a configuration path and hash. Both predictors gave each image the same respective call. Neither image had process mapping evidence. Across the five stricter mixed groups, none had both outcomes supported by exact mapped path matches for both libraries. An application may bypass those files. Regular files omit symlinks, includes under other names and runtime overrides. The next mechanism test should identify the serving process, its TLS implementation and effective settings for each image before attributing this difference to policy.

## A separate prospective study proposal

This is a design calculation, not a registration. M9 had 8 layered wins and 5 library wins. Under independent pairs the two-sided exact McNemar p-value is 0.581 and the conditional Clopper–Pearson interval is 31.6% to 86.1%. Families share dependencies. The family swap result of 0.139 remains exploratory. The prior eligibility list has no unused eligible families. A new sampling frame is essential.

**Primary question.** Among new product families for which both methods answer and disagree, how often does the layered method win? Use one prespecified digest and one endpoint per independent family. Freeze the sampling frame, upstream lineage exclusions, seeded order, architecture, endpoint priority, mixed offer, control, retry budget and scoring before looking at labels. Exclude prior families and collapse forks and repackagings. Publish commitments to both predictors, candidates and predictions before mixed handshakes.

**Preferred design for overall accuracy.** Enroll 625 independent, jointly answered, scorable families. At 20% discordance and a 65% conditional win rate this corresponds to a six percentage point advantage and 91.1% power. Test once at two-sided 0.05 using the exact paired test. Report the full paired table, paired accuracy difference with a paired score interval, exact conditional interval, abstentions, false hybrid claims and all exclusions. Retain every screened family in the coverage denominator. Record failures blind to predictor identity and show worst-case assignments of missing outcomes.

**Lower measurement cost option.** Choose this design before recruitment if only conditional wins matter. Screen frozen predictions and test exactly 125 independent discordant families. At least 74 wins favor the layered method significantly. Power is 92.6% at 65% wins but only 73.7% at the M9 point estimate. To target that smaller effect, choose 210 discordant families up front (91.6% power). At 20% discordance that would require screening roughly 1,050 jointly answered families. This design alone cannot estimate absolute accuracy. Never switch designs based on outcomes.

Set a finite recruitment cap from a label-blind feasibility audit before registration. If exhausted early, report the shortfall and intervals. Do not extend after inspecting significance. If dependencies persist across upstream families, redesign around independent clusters and recalculate power before enrollment.

## Reproduction

Run python3 verify.py in the unpacked directory for an independent recount using audit.csv. Run python3 power.py to regenerate the sensitivity grid. The exact calculation sums the positive rejection tail conditional on each disagreement count and averages over a binomial disagreement count for fixed cohort size. Budgets are rounded planning points. Power assumes independent sampling and stable probabilities.

For the raw join, run analyze.py by absolute path from the lab repository root with evidence/loop3-m9 available at results commit d38f14e9ee0ff30922564c0bc3c48f95862ee114. It reads adjacent hashes.jsonl and regenerates audit.csv. The optional collect.py takes a fresh output path and requires the 67 cached images. No new TLS sessions are needed. In report.txt the fields after each mixed-group image are hybrid outcome, both mapped paths matched, layered prediction and library prediction.
