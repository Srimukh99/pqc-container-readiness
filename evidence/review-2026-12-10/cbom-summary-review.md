# CBOM tools vs handshake ground truth

Images scored: 36.

| Tool | correct | wrong | silent | failed/missing |
|---|---|---|---|---|
| theia-stock | 0/36 = 0% (95% CI 0–10%) | 0 | 30 | 6 |
| theia-pr | 0/36 = 0% (95% CI 0–10%) | 0 | 30 | 6 |
| cdxgen-docker | 0/36 = 0% (95% CI 0–10%) | 0 | 35 | 1 |
| cdxgen-oci | 0/36 = 0% (95% CI 0–10%) | 0 | 35 | 1 |
| theia-fix | 2/36 = 6% (95% CI 2–18%) | 0 | 4 | 30 |
| cdxgen139-docker | 0/36 = 0% (95% CI 0–10%) | 0 | 35 | 1 |
| theia-rebased | 2/36 = 6% (95% CI 2–18%) | 0 | 28 | 6 |
| cbomgen | 0/36 = 0% (95% CI 0–10%) | 0 | 36 | 0 |

Same, counting groups recorded only as an unstructured config property (e.g. theia:openssl:Groups):

| Tool | correct | wrong | silent | failed/missing |
|---|---|---|---|---|
| theia-stock | 0/36 = 0% (95% CI 0–10%) | 0 | 30 | 6 |
| theia-pr | 2/36 = 6% (95% CI 2–18%) | 0 | 28 | 6 |
| cdxgen-docker | 0/36 = 0% (95% CI 0–10%) | 0 | 35 | 1 |
| cdxgen-oci | 0/36 = 0% (95% CI 0–10%) | 0 | 35 | 1 |
| theia-fix | 2/36 = 6% (95% CI 2–18%) | 0 | 4 | 30 |
| cdxgen139-docker | 0/36 = 0% (95% CI 0–10%) | 0 | 35 | 1 |
| theia-rebased | 2/36 = 6% (95% CI 2–18%) | 0 | 28 | 6 |
| cbomgen | 0/36 = 0% (95% CI 0–10%) | 0 | 36 | 0 |

## Per image

| Image | Stratum | Handshake | theia-stock | theia-pr | cdxgen-docker | cdxgen-oci | theia-fix | cdxgen139-docker | theia-rebased | cbomgen |
|---|---|---|---|---|---|---|---|---|---|---|
| eclipse-temurin:21 | S1-runtime | classical | silent (none) | silent (none) | silent (none) | silent (none) | missing (–) | silent (none) | silent (none) | silent (mentions) |
| eclipse-temurin:25 | S1-runtime | PQ | silent (none) | silent (none) | silent (none) | silent (none) | missing (–) | silent (none) | silent (none) | silent (mentions) |
| elasticsearch:9.2.0 | S1-official | classical | silent (none) | silent (none) | silent (mentions) | silent (mentions) | missing (–) | failed (–) | silent (none) | silent (mentions) |
| golang:1.23 | S1-runtime | classical | silent (none) | silent (none) | silent (none) | silent (none) | missing (–) | silent (none) | silent (none) | silent (mentions) |
| golang:1.24 | S1-runtime | PQ | silent (mentions) | silent (mentions) | silent (none) | silent (none) | missing (–) | silent (none) | silent (mentions) | silent (mentions) |
| golang:1.25 | S1-runtime | PQ | silent (mentions) | silent (mentions) | silent (none) | silent (none) | missing (–) | silent (none) | silent (mentions) | silent (mentions) |
| kong:latest | S2-community | classical | silent (none) | silent (none) | silent (none) | silent (none) | missing (–) | silent (none) | silent (none) | silent (mentions) |
| mariadb:latest | S1-official | PQ | silent (none) | silent (none) | silent (none) | silent (none) | missing (–) | silent (none) | silent (none) | silent (mentions) |
| mysql:latest | S1-official | PQ | silent (none) | silent (none) | silent (none) | silent (none) | missing (–) | silent (none) | silent (none) | silent (mentions) |
| node:20 | S1-runtime | classical | failed (–) | failed (–) | silent (none) | silent (none) | missing (–) | silent (none) | failed (–) | silent (mentions) |
| node:22 | S1-runtime | PQ | failed (–) | failed (–) | silent (none) | silent (none) | missing (–) | silent (none) | failed (–) | silent (mentions) |
| node:24 | S1-runtime | PQ | failed (–) | failed (–) | silent (none) | silent (none) | missing (–) | silent (none) | failed (–) | silent (mentions) |
| node:lts-alpine | S1-runtime | PQ | silent (none) | silent (none) | silent (none) | silent (none) | missing (–) | silent (none) | silent (none) | silent (none) |
| portainer/portainer-ce:latest | S2-community | PQ | silent (none) | silent (none) | failed (–) | failed (–) | missing (–) | silent (none) | silent (none) | silent (none) |
| pqcr-syn/go124-tls:test | S0-synthetic | PQ | silent (none) | silent (none) | silent (none) | silent (none) | missing (–) | silent (none) | silent (none) | silent (none) |
| pqcr-syn/nginx-al2023:test | S0-synthetic | classical | silent (none) | silent (none) | silent (none) | silent (none) | missing (–) | silent (none) | silent (none) | silent (mentions) |
| pqcr-syn/nginx-alpine321:test | S0-synthetic | classical | silent (none) | silent (none) | silent (none) | silent (none) | missing (–) | silent (none) | silent (none) | silent (mentions) |
| pqcr-syn/nginx-alpine323:test | S0-synthetic | PQ | silent (none) | silent (none) | silent (none) | silent (none) | missing (–) | silent (none) | silent (none) | silent (none) |
| pqcr-syn/nginx-bookworm:test | S0-synthetic | classical | silent (none) | silent (none) | silent (none) | silent (none) | missing (–) | silent (none) | silent (none) | silent (mentions) |
| pqcr-syn/nginx-cnf-classical:test | S0-control | classical | silent (none) | silent (prop:secp256r1,x25519) | silent (none) | silent (none) | correct (secp256r1,x25519) | silent (none) | correct (secp256r1,x25519) | silent (mentions) |
| pqcr-syn/nginx-cnf-hybrid:test | S0-control | PQ | silent (none) | silent (prop:x25519,x25519mlkem768) | silent (none) | silent (none) | correct (x25519,x25519mlkem768) | silent (none) | correct (x25519,x25519mlkem768) | silent (mentions) |
| pqcr-syn/nginx-fedora:test | S0-synthetic | PQ | silent (none) | silent (none) | silent (none) | silent (none) | missing (–) | silent (none) | silent (none) | silent (mentions) |
| pqcr-syn/nginx-trixie-classical-override:test | S0-synthetic | classical | silent (none) | silent (none) | silent (none) | silent (none) | missing (–) | silent (none) | silent (none) | silent (mentions) |
| pqcr-syn/nginx-trixie:test | S0-synthetic | PQ | silent (none) | silent (none) | silent (none) | silent (none) | silent (none) | silent (none) | silent (none) | silent (mentions) |
| pqcr-syn/nginx-ubi10:test | S0-synthetic | PQ | silent (none) | silent (none) | silent (none) | silent (none) | missing (–) | silent (none) | silent (none) | silent (mentions) |
| pqcr-syn/nginx-ubi9:test | S0-synthetic | classical | silent (none) | silent (none) | silent (none) | silent (none) | silent (none) | silent (none) | silent (none) | silent (mentions) |
| pqcr-syn/nginx-ubuntu2204:test | S0-synthetic | classical | silent (none) | silent (none) | silent (none) | silent (none) | silent (none) | silent (none) | silent (none) | silent (mentions) |
| pqcr-syn/nginx-ubuntu2404:test | S0-synthetic | classical | silent (none) | silent (none) | silent (none) | silent (none) | missing (–) | silent (none) | silent (none) | silent (mentions) |
| pqcr-syn/nginx-ubuntu2604:test | S0-synthetic | PQ | silent (none) | silent (none) | silent (none) | silent (none) | missing (–) | silent (none) | silent (none) | silent (mentions) |
| python:3.12 | S1-runtime | PQ | failed (–) | failed (–) | silent (none) | silent (none) | missing (–) | silent (none) | failed (–) | silent (mentions) |
| python:3.13 | S1-runtime | PQ | failed (–) | failed (–) | silent (none) | silent (none) | missing (–) | silent (none) | failed (–) | silent (mentions) |
| python:3.13-alpine | S1-runtime | PQ | silent (none) | silent (none) | silent (none) | silent (none) | missing (–) | silent (none) | silent (none) | silent (none) |
| python:3.14 | S1-runtime | PQ | failed (–) | failed (–) | silent (none) | silent (none) | missing (–) | silent (none) | failed (–) | silent (mentions) |
| registry.access.redhat.com/ubi10/httpd-24:latest | S3-hardened | PQ | silent (none) | silent (none) | silent (none) | silent (none) | missing (–) | silent (none) | silent (none) | silent (mentions) |
| registry.access.redhat.com/ubi9/httpd-24:latest | S3-hardened | classical | silent (none) | silent (none) | silent (none) | silent (none) | silent (none) | silent (none) | silent (none) | silent (mentions) |
| traefik:latest | S1-official | PQ | silent (none) | silent (none) | silent (none) | silent (none) | missing (–) | silent (none) | silent (none) | silent (none) |

## Wrong claims

(none)
