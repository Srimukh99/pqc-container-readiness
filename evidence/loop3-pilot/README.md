# Loop 3 pilot (2026-12-12), declared before the freeze

Purpose: test the lab pipeline end to end on Iron Bank (Registry1 login, pinned pull, Intel emulation, isolated network, port discovery, static prediction). The pilot used five wave-5 Iron Bank servers, chosen so that wave 1 stays unmeasured until it is frozen. These products are excluded from blind accuracy statistics.

| Product | Outcome at default settings (C0) |
|---|---|
| haproxy24 | first attempt failed on chip type (single-arch Intel image); fixed in `harness.run_corpus.resolve_platform` |
| rabbitmq39 | first attempt pinned a signature tag; fixed in the resolver; the newest image artifact has no tag |
| cockroachdb | starts, then exits: needs a start command and certificates |
| tomcat10-openjdk17 | listens on 8080 with plain HTTP; no TLS by default |
| envoy-distroless | exits without a config file |

Lesson: at default settings most hardened server images do not serve TLS. That is a finding in itself, and it means a TLS-enabled condition (C1) is needed for server products.
