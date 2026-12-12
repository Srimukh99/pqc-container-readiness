# Loop 3 corpus: selection rules (written before any loop 3 handshake)

Design: `docs/superpowers/specs/2026-12-11-loop3-application-overrides-design.md`.

## Safety boundary (applies to everything below)

- We measure only images that we download and run ourselves, on the user's Mac, on an internal Docker network with no published ports.
- No connection, scan or handshake goes to any system we did not start. That includes government or military systems, production or cloud services, and third-party hosts. There is no internet-wide scanning.
- Source lists are fetched only as public catalogue pages and public GitHub repositories, with no credentials.
- S8 (government-hardened images) comes only from a CSV the user writes after reading that registry's terms of use. The CSV must have the columns `image,terms_url,terms_read_by,terms_read_on`.

## Sources

| Key | Source | Rule |
|---|---|---|
| S1 | Docker Official Images | every image whose default process is a network server with native TLS or SSH |
| S2 | Docker Hub Verified Publishers | the top 150 by pull count that are servers |
| S3L | Bitnami legacy catalogue (`bitnamilegacy/*`) | every server application. These images were frozen when Bitnami stopped publishing on 2025-08-28 and act as a "frozen supply chain" stratum |
| S3S | Bitnami Secure free tier (`bitnamisecure/*`) | every server application |
| S4 | Chainguard free images (`cgr.dev/chainguard/*`) | every server image |
| S5 | Red Hat UBI images on registry.access.redhat.com | every server image |
| S6 | CNCF graduated and incubating projects | every project that ships an official server image |
| S7 | Protocol breadth (fixed list below) | every listed product that has a public image |
| S8 | Government-hardened public images (user-supplied) | only rows the user has cleared under the safety boundary |

## S7 protocol-breadth products

```s7
mosquitto iot
emqx iot
hivemq-ce iot
vernemq iot
strongswan vpn
libreswan vpn
openvpn vpn
postfix mail
dovecot mail
exim mail
openldap directory
389-ds directory
unbound dns
knot dns
bind9 dns
coredns dns
kafka messaging
pulsar messaging
nats messaging
rabbitmq messaging
haproxy web
traefik web
envoy web
caddy web
nginx web
```

## Exclusions

```exclude-os
alpine ubuntu debian centos fedora rockylinux almalinux oraclelinux amazonlinux archlinux busybox photon clearlinux opensuse mageia sl wolfi-base static glibc-dynamic chainguard-base ubi ubi-minimal ubi-micro ubi-init scratch
```

```exclude-runtime
python node golang openjdk eclipse-temurin amazoncorretto ibmjava sapmachine ruby php perl rust gcc clojure groovy elixir erlang haskell julia swift dotnet aspnet-runtime jdk jre pypy jruby mono gradle maven buildpack-deps composer bash hylang r-base kotlin zig dart crystal nim
```

```exclude-cli
docker hello-world curl git kubectl helm crane cosign apko melange chainctl grype dive ko hugo wait-for-it min-toolkit-debug swarm docker-dind openscap malcontent dfc hollywood cinc-auditor
```

Also excluded:

- servers that provide TLS only through a separate reverse proxy
- images that need a paid licence or special authorisation to pull
- images whose default process is not a network listener (agents, jobs, build tools)

## Units and de-duplication

A **product** (for example `postgres`) can have several **images**, one per publisher. Products are merged using `corpus/loop3/aliases.yaml`.

Each product is assigned a protocol family: web, database, messaging, iot, mail, directory, dns, vpn or other.

## Inclusion rule (pre-registered first pass)

The aim is to cover at least 90% of the general-purpose applications federal and enterprise organisations run in containers. Iron Bank (the DoD-accredited catalogue) stands for federal use; Docker official/verified, Bitnami, Chainguard, Red Hat and the CNCF landscape stand for enterprise use.

`python -m corpus.loop3.build candidates --rule-decide` applies these rules:

- Every product with a public image is **included** as an application, unless one of the patterns below matches its canonical name.
- A matched product is **excluded**: OS base images, language runtimes and SDKs, CLIs and tools, build/CI helpers, and one-shot jobs. None of these run a network service by default.
- Whether an included application actually listens is decided in the lab. An image with no listener is reported in the "no listener" row, never silently dropped.
- The server-family label (web, database, messaging…) is kept only for analysis.
- Human review may move rows, but only with a written reason in the `reason` column.

Coverage is reported at the end as included-and-measured ÷ applications in the universe, with the reasons for every shortfall (pull failure, licence key needed, no listener, crash). The target is at least 90%.

Each line below is a regex, two spaces, then the reason:

```exclude-pattern
^(pause|hadolint|dockerfile|renovate|cypress|flyway|liquibase|azul-zulu|zulu|rakudo-star|sonar-scanner|semgrep|checkov|kaniko|buildah|podman|mc|s3cmd|rclone)$  CLI/tool, no server
ctl$  CLI/tool, no server
^(rockylinux|almalinux|oraclelinux|centos|fedora)\d.*$  OS/base image
^(alpine|ubuntu|debian|centos|fedora|rocky|alma|oracle|amazonlinux|busybox|photon|opensuse|wolfi|distroless|scratch|base|ubi)([-_.]?\d.*|[-_](minimal|micro|init|base|core|stig.*))?$  OS/base image
^(python|py|pypy|node|nodejs|golang|go|openjdk|jdk|jre|java|temurin|corretto|dotnet|dotnet-sdk|dotnet-runtime|aspnetcore-runtime|aspnet|php|ruby|perl|rust|gcc|clang|r-base|erlang|elixir|swift|julia|kotlin|scala|lua|tcl|mono)([-_.]?\d.*|[-_.](alpine|slim|runtime|composer|pipenv|fips|stig|minimal|full|devel|jdk|jre)([-_.].*)?)?$  language runtime or SDK
(^|[-_])(devel|sdk|toolchain|compiler|builder|build|buildpack|buildkit|kaniko|stig-venv|venv)([-_.]|$)  build tool or SDK image
(^|[-_])(cli|tools?|utils?|toolkit|toolbox|debug|shell)$  CLI/tool, no server
^(aws-cli|azure-cli|gcloud|kubectl|helm|kustomize|terraform|packer|ansible|jq|yq|curl|wget|git|git-lfs|skopeo|crane|cosign|syft|grype|trivy|oras|vault-cli|k10tools|kanister-tools)$  CLI/tool, no server
(^|[-_])(pipeline|pipeline-runner|runner|pre-receive|ci|cimg|jenkins-agent|inbound-agent|actions-runner)([-_]|$)  build/CI helper
(^|[-_])(startupapicheck|init|migrate|migrations|migrator|job|hook|upgrade|bootstrap|installer|setup|seed|cleanup|backup-job)$  one-shot job
(^|[-_])(test|tests|e2e|example|sample|demo|hello-world)$  test or demo image
```


## Waves (pre-registered order)

The included products are measured in waves of 500 (`--wave-size 500`, seed `loop3-2026-12-12`). Growing the corpus only adds the next wave; earlier picks never change.

1. **Anchor tier first:** products published both in Iron Bank and elsewhere (same software, different publishers), Docker official images (S1), and the protocol-breadth list (S7). Within the tier the order is seeded random.
2. **Everything else:** seeded random order, stratified so that every prefix holds federal-only and enterprise-only products in proportion to their pool sizes. Each wave is then a random sample of the remaining universe, so its results generalise to the whole catalogue with stated error bars.

`freeze --max-wave N` writes only waves 1..N. Wave 1 is the first measured set; later waves are frozen as their own pre-registered additions.

## Change before freeze (2026-12-12): Iron Bank source

S8 now comes from Registry1's own repository list (Harbor project `ironbank`, 2,658 repositories, fetched read-only with the user's login; `sources/registry1/`), not from repo1 project paths. Repo1 paths do not match published image names: version folders are dropped and some vendor folders differ, so 232 of 452 wave-1 Iron Bank references did not exist. Repositories with no artifacts are skipped. Registry1's pull counts are kept as a federal-usage measure. The waves were redrawn with the same seed and rules. Nothing had been frozen or measured.
