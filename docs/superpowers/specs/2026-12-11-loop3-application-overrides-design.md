# Loop 3 design: application overrides at scale (draft for approval)

The full text is in the Claude Doc "Loop 3 research plan: application overrides at scale" (https://claude.ai/artifact/X2aovtJjr6KX2ZxnMSZeai).

Hard rule: measure only images we download and run ourselves in an isolated Docker lab. No connection, scan or handshake to any live system: government (.gov/.mil or any agency), production, cloud or third-party hosts. No internet-wide scans. Government-hardened images only if they are publicly downloadable and their terms permit local research use, as approved by the user. No offensive testing. Every upstream report is approved by the user before it is filed.

Scope:
- Part A: survey of about 300 server code bases for hard-coded TLS and SSH group lists, plus git history.
- Part B: about 400 images (Docker Official, Verified Publishers, Bitnami, Chainguard, Red Hat UBI, CNCF, protocol breadth, optional government-hardened), measured with TLS, STARTTLS and SSH probes.
- Part C: CBOM tools scored at scale.

Corpus rules, classifications and predictions are pre-registered before the first handshake. Target submission is 8 Feb 2027.
