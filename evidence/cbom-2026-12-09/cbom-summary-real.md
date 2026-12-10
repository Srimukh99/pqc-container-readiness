# CBOM tools vs handshake ground truth

Images scored: 21 (synthetic excluded).

| Tool | correct | wrong | silent | failed/missing |
|---|---|---|---|---|
| theia-stock | 0/21 = 0% (95% CI 0–15%) | 0 | 15 | 6 |
| theia-pr | 0/21 = 0% (95% CI 0–15%) | 0 | 15 | 6 |
| cdxgen-docker | 0/21 = 0% (95% CI 0–15%) | 0 | 20 | 1 |
| cdxgen-oci | 0/21 = 0% (95% CI 0–15%) | 0 | 20 | 1 |
| theia-fix | 0/21 = 0% (95% CI 0–15%) | 0 | 1 | 20 |
| cdxgen139-docker | 0/21 = 0% (95% CI 0–15%) | 0 | 20 | 1 |

Same, counting groups recorded only as an unstructured config property (e.g. theia:openssl:Groups):

| Tool | correct | wrong | silent | failed/missing |
|---|---|---|---|---|
| theia-stock | 0/21 = 0% (95% CI 0–15%) | 0 | 15 | 6 |
| theia-pr | 0/21 = 0% (95% CI 0–15%) | 0 | 15 | 6 |
| cdxgen-docker | 0/21 = 0% (95% CI 0–15%) | 0 | 20 | 1 |
| cdxgen-oci | 0/21 = 0% (95% CI 0–15%) | 0 | 20 | 1 |
| theia-fix | 0/21 = 0% (95% CI 0–15%) | 0 | 1 | 20 |
| cdxgen139-docker | 0/21 = 0% (95% CI 0–15%) | 0 | 20 | 1 |

## Per image

| Image | Stratum | Handshake | theia-stock | theia-pr | cdxgen-docker | cdxgen-oci | theia-fix | cdxgen139-docker |
|---|---|---|---|---|---|---|---|---|
| eclipse-temurin:21 | S1-runtime | classical | silent (none) | silent (none) | silent (none) | silent (none) | missing (–) | silent (none) |
| eclipse-temurin:25 | S1-runtime | PQ | silent (none) | silent (none) | silent (none) | silent (none) | missing (–) | silent (none) |
| elasticsearch:9.2.0 | S1-official | classical | silent (none) | silent (none) | silent (mentions) | silent (mentions) | missing (–) | failed (–) |
| golang:1.23 | S1-runtime | classical | silent (none) | silent (none) | silent (none) | silent (none) | missing (–) | silent (none) |
| golang:1.24 | S1-runtime | PQ | silent (mentions) | silent (mentions) | silent (none) | silent (none) | missing (–) | silent (none) |
| golang:1.25 | S1-runtime | PQ | silent (mentions) | silent (mentions) | silent (none) | silent (none) | missing (–) | silent (none) |
| kong:latest | S2-community | classical | silent (none) | silent (none) | silent (none) | silent (none) | missing (–) | silent (none) |
| mariadb:latest | S1-official | PQ | silent (none) | silent (none) | silent (none) | silent (none) | missing (–) | silent (none) |
| mysql:latest | S1-official | PQ | silent (none) | silent (none) | silent (none) | silent (none) | missing (–) | silent (none) |
| node:20 | S1-runtime | classical | failed (–) | failed (–) | silent (none) | silent (none) | missing (–) | silent (none) |
| node:22 | S1-runtime | PQ | failed (–) | failed (–) | silent (none) | silent (none) | missing (–) | silent (none) |
| node:24 | S1-runtime | PQ | failed (–) | failed (–) | silent (none) | silent (none) | missing (–) | silent (none) |
| node:lts-alpine | S1-runtime | PQ | silent (none) | silent (none) | silent (none) | silent (none) | missing (–) | silent (none) |
| portainer/portainer-ce:latest | S2-community | PQ | silent (none) | silent (none) | failed (–) | failed (–) | missing (–) | silent (none) |
| python:3.12 | S1-runtime | PQ | failed (–) | failed (–) | silent (none) | silent (none) | missing (–) | silent (none) |
| python:3.13 | S1-runtime | PQ | failed (–) | failed (–) | silent (none) | silent (none) | missing (–) | silent (none) |
| python:3.13-alpine | S1-runtime | PQ | silent (none) | silent (none) | silent (none) | silent (none) | missing (–) | silent (none) |
| python:3.14 | S1-runtime | PQ | failed (–) | failed (–) | silent (none) | silent (none) | missing (–) | silent (none) |
| registry.access.redhat.com/ubi10/httpd-24:latest | S3-hardened | PQ | silent (none) | silent (none) | silent (none) | silent (none) | missing (–) | silent (none) |
| registry.access.redhat.com/ubi9/httpd-24:latest | S3-hardened | classical | silent (none) | silent (none) | silent (none) | silent (none) | silent (none) | silent (none) |
| traefik:latest | S1-official | PQ | silent (none) | silent (none) | silent (none) | silent (none) | missing (–) | silent (none) |

## Wrong claims

(none)
