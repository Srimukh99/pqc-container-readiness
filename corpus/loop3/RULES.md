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

`python -m corpus.loop3.build candidates --rule-decide` applies these rules:

- A product is **included** when its canonical name matches a server-family keyword in `build.FAMILY_KEYWORDS` (web, database, messaging, iot, mail, directory, dns, vpn, monitoring) and it has at least one public image.
- Every other product is **excluded**, with the reason recorded.

Canonical names collapse registry mirrors and packaging variants (see `build.canonical_product`). Human review may then move individual rows, but only with a written reason in the `reason` column. Every change is visible in git history before the freeze.
