# Defaults table on cdxgen 13.9.0 inventories (evidence/cbom-2026-12-09/corpus-with-controls.jsonl; conditions ['C0', 'C1-runtime', 'S0-control'])

Unit: endpoint. 'incompatible' (server refuses a client offering hybrid + X25519) counts as not hybrid.

| Service hint | Set | Endpoints | Correct | Wrong | No claim | Correct, 95% CI | Images correct |
|---|---|---|---|---|---|---|---|
| oracle | all | 46 | 43 | 1 | 2 | 82–98% | 43/45 |
| oracle | non-synthetic | 25 | 23 | 0 | 2 | 75–98% | 23/24 |
| oracle | TLS | 38 | 35 | 1 | 2 | 79–97% | 35/37 |
| oracle | SSH | 8 | 8 | 0 | 0 | 68–100% | 8/8 |
| inferred | all | 46 | 43 | 1 | 2 | 82–98% | 43/45 |
| inferred | non-synthetic | 25 | 23 | 0 | 2 | 75–98% | 23/24 |
| inferred | TLS | 38 | 35 | 1 | 2 | 79–97% | 35/37 |
| inferred | SSH | 8 | 8 | 0 | 0 | 68–100% | 8/8 |
| none | all | 46 | 37 | 5 | 4 | 67–89% | 37/45 |
| none | non-synthetic | 25 | 18 | 4 | 3 | 52–86% | 18/24 |
| none | TLS | 38 | 29 | 5 | 4 | 61–87% | 29/37 |
| none | SSH | 8 | 8 | 0 | 0 | 68–100% | 8/8 |

| Image | Port | Proto | Observed | Oracle | Inferred (service) | None |
|---|---|---|---|---|---|---|
| pqcr-syn/nginx-bookworm:test | 443 | tls | classical | False (openssl<3.5) | False (openssl<3.5) [nginx] | False (openssl<3.5) |
| pqcr-syn/nginx-trixie:test | 443 | tls | hybrid | True (openssl>=3.5) | True (openssl>=3.5) [nginx] | True (openssl>=3.5) |
| pqcr-syn/nginx-trixie-classical-override:test | 443 | tls | classical | True (openssl>=3.5) | True (openssl>=3.5) [nginx] | True (openssl>=3.5) |
| pqcr-syn/nginx-alpine321:test | 443 | tls | classical | False (openssl<3.5) | False (openssl<3.5) [nginx] | False (openssl<3.5) |
| pqcr-syn/nginx-alpine323:test | 443 | tls | hybrid | True (openssl>=3.5) | True (openssl>=3.5) [nginx] | True (openssl>=3.5) |
| pqcr-syn/sshd-bookworm:test | 22 | ssh | hybrid | True (openssh>=8.5) | True (openssh>=8.5) [nginx] | True (openssh>=8.5) |
| pqcr-syn/sshd-trixie:test | 22 | ssh | hybrid | True (openssh>=8.5) | True (openssh>=8.5) [nginx] | True (openssh>=8.5) |
| pqcr-syn/go124-tls:test | 443 | tls | hybrid | True (go>=1.24) | True (go>=1.24) [go] | None (no OpenSSL version in inventory) |
| pqcr-syn/nginx-ubuntu2204:test | 443 | tls | classical | False (openssl<3.5) | False (openssl<3.5) [nginx] | False (openssl<3.5) |
| pqcr-syn/nginx-ubuntu2404:test | 443 | tls | classical | False (openssl<3.5) | False (openssl<3.5) [nginx] | False (openssl<3.5) |
| pqcr-syn/nginx-ubuntu2604:test | 443 | tls | hybrid | True (openssl>=3.5) | True (openssl>=3.5) [nginx] | True (openssl>=3.5) |
| pqcr-syn/sshd-ubuntu2204:test | 22 | ssh | hybrid | True (openssh>=8.5) | True (openssh>=8.5) [nginx] | True (openssh>=8.5) |
| pqcr-syn/sshd-ubuntu2404:test | 22 | ssh | hybrid | True (openssh>=8.5) | True (openssh>=8.5) [nginx] | True (openssh>=8.5) |
| pqcr-syn/nginx-ubi9:test | 443 | tls | classical | False (el9-policy) | False (el9-policy) [nginx] | False (el9-policy) |
| pqcr-syn/nginx-ubi10:test | 443 | tls | hybrid | True (el10-policy) | True (el10-policy) [nginx] | True (el10-policy) |
| pqcr-syn/nginx-al2023:test | 443 | tls | classical | False (el9-policy) | False (el9-policy) [nginx] | False (el9-policy) |
| pqcr-syn/nginx-fedora:test | 443 | tls | hybrid | True (openssl>=3.5) | True (openssl>=3.5) [nginx] | True (openssl>=3.5) |
| pqcr-syn/sshd-centos10:test | 22 | ssh | hybrid | True (openssh>=8.5) | True (openssh>=8.5) [nginx] | True (openssh>=8.5) |
| pqcr-syn/sshd-al2023:test | 22 | ssh | classical | False (el9-ssh-policy) | False (el9-ssh-policy) [nginx] | False (el9-ssh-policy) |
| traefik:latest | 80 | tls | hybrid | True (go>=1.24) | True (openssl>=3.5) [nginx] | True (openssl>=3.5) |
| python:3.12 | 8443 | tls | hybrid | True (openssl>=3.5) | True (openssl>=3.5) [nginx] | True (openssl>=3.5) |
| python:3.13 | 8443 | tls | hybrid | True (openssl>=3.5) | True (openssl>=3.5) [nginx] | True (openssl>=3.5) |
| python:3.13-alpine | 8443 | tls | hybrid | True (openssl>=3.5) | True (openssl>=3.5) [nginx] | True (openssl>=3.5) |
| python:3.14 | 8443 | tls | hybrid | True (openssl>=3.5) | True (openssl>=3.5) [nginx] | True (openssl>=3.5) |
| node:20 | 8443 | tls | classical | False (node<22.20) | False (node<22.20) [node] | False (openssl<3.5) |
| node:22 | 8443 | tls | hybrid | True (node>=22.20|24) | True (node>=22.20|24) [node] | False (openssl<3.5) |
| node:24 | 8443 | tls | hybrid | True (node>=22.20|24) | True (node>=22.20|24) [node] | False (openssl<3.5) |
| node:lts-alpine | 8443 | tls | hybrid | True (node>=22.20|24) | True (node>=22.20|24) [node] | True (openssl>=3.5) |
| eclipse-temurin:21 | 8443 | tls | classical | False (jdk<25.0.5) | False (jdk<25.0.5) [java] | True (openssl>=3.5) |
| eclipse-temurin:25 | 8443 | tls | hybrid | True (jdk>=25.0.5) | True (jdk>=25.0.5) [java] | True (openssl>=3.5) |
| golang:1.23 | 8443 | tls | classical | False (go<1.24) | False (go<1.24) [go] | False (openssl<3.5) |
| golang:1.24 | 8443 | tls | hybrid | True (go>=1.24) | True (go>=1.24) [go] | True (openssl>=3.5) |
| golang:1.25 | 8443 | tls | hybrid | True (go>=1.24) | True (go>=1.24) [go] | True (openssl>=3.5) |
| registry.access.redhat.com/ubi9/httpd-24:latest | 8443 | tls | classical | False (el9-policy) | False (el9-policy) [nginx] | False (el9-policy) |
| registry.access.redhat.com/ubi10/httpd-24:latest | 8443 | tls | hybrid | True (el10-policy) | True (el10-policy) [nginx] | True (el10-policy) |
| gitea/gitea:latest | 22 | ssh | hybrid | True (openssh>=8.5) | True (openssh>=8.5) [go] | True (openssh>=8.5) |
| portainer/portainer-ce:latest | 9443 | tls | hybrid | True (go>=1.24) | True (go>=1.24) [go] | None (no OpenSSL version in inventory) |
| mysql:latest | 3306 | tls | hybrid | True (mysql>=26) | True (mysql>=26) [mysql] | False (el9-policy) |
| mysql:lts | 3306 | tls | incompatible | False (mysql<26) | False (mysql<26) [mysql] | False (el9-policy) |
| mariadb:latest | 3306 | tls | hybrid | True (openssl>=3.5) | True (openssl>=3.5) [nginx] | True (openssl>=3.5) |
| elasticsearch:9.2.0 | 9200 | tls | classical | None (no cdxgen CBOM (tool failed)) | None (no cdxgen CBOM (tool failed)) [] | None (no cdxgen CBOM (tool failed)) |
| elasticsearch:9.2.0 | 9300 | tls | classical | None (no cdxgen CBOM (tool failed)) | None (no cdxgen CBOM (tool failed)) [] | None (no cdxgen CBOM (tool failed)) |
| kong:latest | 8443 | tls | classical | False (openssl<3.5) | False (openssl<3.5) [nginx] | False (openssl<3.5) |
| linuxserver/openssh-server:latest | 2222 | ssh | hybrid | True (openssh>=8.5) | True (openssh>=8.5) [nginx] | True (openssh>=8.5) |
| pqcr-syn/nginx-cnf-classical:test | 443 | tls | classical | False (stated) | False (stated) [nginx] | False (stated) |
| pqcr-syn/nginx-cnf-hybrid:test | 443 | tls | hybrid | True (stated) | True (stated) [nginx] | True (stated) |

## Table rows

- `openssl>=3.5`: OpenSSL 3.5+ default groups put X25519MLKEM768 first (OpenSSL 3.5.0 release notes / CHANGES.md (Apr 2025))
- `openssl<3.5`: OpenSSL 3.0-3.4 implement no ML-KEM (OpenSSL 3.5.0 release notes)
- `go>=1.24`: Go crypto/tls enables X25519MLKEM768 by default from 1.24 (Go 1.24 release notes)
- `go<1.24`: Go before 1.24 has no ML-KEM by default (Go 1.24 release notes)
- `jdk>=25.0.5`: JDK 25.0.5 backports hybrid TLS 1.3 groups, enabled and most preferred (JDK-8314323) (Oracle JDK 25.0.5 release notes; OpenJDK 25.0.5 backports)
- `jdk<25.0.5`: JDK 21 and 25 before 25.0.5 have no hybrid group (JEP 527; JDK 25.0.5 release notes)
- `node>=22.20|24`: Node.js 22.20.0+ and 24.x bundle OpenSSL 3.5 (Node.js v22.20.0 and v24 release notes)
- `node<22.20`: Node.js 20.x and 22 before 22.20 bundle OpenSSL 3.0 (Node.js release notes)
- `el10-policy`: RHEL 10 DEFAULT crypto policy lists the ML-KEM hybrids first (crypto-policies el10 opensslcnf back-end (DEFAULT))
- `el9-policy`: RHEL 9 / Amazon Linux 2023 DEFAULT policy lists no hybrid group (crypto-policies el9 / amzn2023 opensslcnf back-end (DEFAULT))
- `mysql<26`: MySQL 9.x set_ecdh() fixes groups to P-256, P-384, P-521 (mysql-server include/dh_ecdh_config.h, tag mysql-9.7.4, lines 296-319)
- `mysql>=26`: MySQL 26 set_ecdh() default puts the ML-KEM hybrids first when tls_kex is empty (MySQL 26.10 source, include/dh_ecdh_config.h)
- `openssh>=8.5`: OpenSSH 8.5+ servers support sntrup761x25519 (10.0+: mlkem768x25519) (OpenSSH 8.5 and 10.0 release notes)
- `el9-ssh-policy`: RHEL 9 / AL2023 DEFAULT sshd policy lists no PQ KEX (crypto-policies opensshserver back-end)
- `stated`: Groups stated in a configuration file (fixed cbomkit-theia tlsGroups) (the image's own file)
- `postgres`: PostgreSQL sets its own group list: ssl_groups default X25519:prime256v1 (18), ssl_ecdh_curve prime256v1 before 18 (PostgreSQL 18 documentation, ssl_groups)
- `influxdb2`: InfluxDB 2 sets Go CurvePreferences to P-521, P-384, P-256 in its server code (no X25519, no hybrid) (influxdb cmd/influxd/launcher/launcher.go)
- `envoy<1.37`: Envoy sets its own ECDH curves (default X25519, P-256); hybrid groups recognised only from 1.37.6 builds (Envoy TlsParameters.ecdh_curves; HashiCorp Consul PQ TLS compatibility table)
