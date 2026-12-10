# Defaults table applied to cdxgen 13.9.0 inventories

| Set | endpoints | correct | wrong | no claim |
|---|---|---|---|---|
| all labeled | 44 | 42 | 1 | 1 |
| non-synthetic (off-the-shelf + runtime) | 23 | 22 | 0 | 1 |
| TLS, all | 36 | 34 | 1 | 1 |
| SSH, all | 8 | 8 | 0 | 0 |

| Image | Proto | Observed | Assumed | Row | Inventory used |
|---|---|---|---|---|---|
| pqcr-syn/nginx-bookworm:test | tls | False | False | openssl<3.5 | {"openssl": ["3.0.22"]} |
| pqcr-syn/nginx-trixie:test | tls | True | True | openssl>=3.5 | {"openssl": ["3.5.10"]} |
| pqcr-syn/nginx-trixie-classical-override:test | tls | False | True | openssl>=3.5 | {"openssl": ["3.5.10"]} |
| pqcr-syn/nginx-alpine321:test | tls | False | False | openssl<3.5 | {"openssl": ["3.3.7"]} |
| pqcr-syn/nginx-alpine323:test | tls | True | True | openssl>=3.5 | {"openssl": ["3.5.10"]} |
| pqcr-syn/sshd-bookworm:test | ssh | True | True | openssh>=8.5 | {"openssl": ["3.0.22"], "openssh": ["9.2"]} |
| pqcr-syn/sshd-trixie:test | ssh | True | True | openssh>=8.5 | {"openssl": ["3.5.9"], "openssh": ["10.0"]} |
| pqcr-syn/go124-tls:test | tls | True | True | go>=1.24 | {"go": ["1.24.13"]} |
| pqcr-syn/nginx-ubuntu2204:test | tls | False | False | openssl<3.5 | {"openssl": ["3.0.2"]} |
| pqcr-syn/nginx-ubuntu2404:test | tls | False | False | openssl<3.5 | {"openssl": ["3.0.13"]} |
| pqcr-syn/nginx-ubuntu2604:test | tls | True | True | openssl>=3.5 | {"openssl": ["3.5.5"], "go": ["1.27.3"]} |
| pqcr-syn/sshd-ubuntu2204:test | ssh | True | True | openssh>=8.5 | {"openssl": ["3.0.2"], "openssh": ["8.9"]} |
| pqcr-syn/sshd-ubuntu2404:test | ssh | True | True | openssh>=8.5 | {"openssl": ["3.0.13"], "openssh": ["9.6"]} |
| pqcr-syn/nginx-ubi9:test | tls | False | False | el9-policy | {"openssl": ["3.5.9"], "crypto_policies": "20260714-1.git65b74f7.el9"} |
| pqcr-syn/nginx-ubi10:test | tls | True | True | el10-policy | {"openssl": ["3.5.9"], "crypto_policies": "20260811-1.git4dcd294.el10"} |
| pqcr-syn/nginx-al2023:test | tls | False | False | el9-policy | {"openssl": ["3.5.8"], "crypto_policies": "20260224-1.gitea0f072.amzn2023.0.6"} |
| pqcr-syn/nginx-fedora:test | tls | True | True | openssl>=3.5 | {"openssl": ["4.0.3"], "crypto_policies": "20260713-2.gitc42da77.fc45"} |
| pqcr-syn/sshd-centos10:test | ssh | True | True | openssh>=8.5 | {"openssl": ["3.5.9"], "crypto_policies": "20260811-1.git4dcd294.el10", "openssh": ["9.9"]} |
| pqcr-syn/sshd-al2023:test | ssh | False | False | el9-ssh-policy | {"openssl": ["3.5.8"], "crypto_policies": "20260224-1.gitea0f072.amzn2023.0.6", "openssh": ["9.9"]} |
| traefik:latest | tls | True | True | go>=1.24 | {"openssl": ["3.5.9"], "go": ["1.27.4"]} |
| python:3.12 | tls | True | True | openssl>=3.5 | {"openssl": ["3.5.10"], "openssh": ["10.0"]} |
| python:3.13 | tls | True | True | openssl>=3.5 | {"openssl": ["3.5.10"], "openssh": ["10.0"]} |
| python:3.13-alpine | tls | True | True | openssl>=3.5 | {"openssl": ["3.5.10"]} |
| python:3.14 | tls | True | True | openssl>=3.5 | {"openssl": ["3.5.10"], "openssh": ["10.0"]} |
| node:20 | tls | False | False | node<22.20 | {"openssl": ["3.0.19"], "node": ["20.20.2"], "openssh": ["9.2"]} |
| node:22 | tls | True | True | node>=22.20|24 | {"openssl": ["3.0.22"], "node": ["22.24.0"], "openssh": ["9.2"]} |
| node:24 | tls | True | True | node>=22.20|24 | {"openssl": ["3.0.22"], "node": ["24.24.0"], "openssh": ["9.2"]} |
| node:lts-alpine | tls | True | True | node>=22.20|24 | {"openssl": ["3.5.10"], "node": ["26.15.0"]} |
| eclipse-temurin:21 | tls | False | False | jdk<25.0.5 | {"openssl": ["3.5.5"], "go": ["1.27.3"], "java": ["21.0.13.1"]} |
| eclipse-temurin:25 | tls | True | True | jdk>=25.0.5 | {"openssl": ["3.5.5"], "go": ["1.27.3"], "java": ["25.0.5.1"]} |
| golang:1.23 | tls | False | False | go<1.24 | {"openssl": ["3.0.16"], "go": ["1.23.12"], "openssh": ["9.2"]} |
| golang:1.24 | tls | True | True | go>=1.24 | {"openssl": ["3.5.4"], "go": ["1.24.13"], "openssh": ["10.0"]} |
| golang:1.25 | tls | True | True | go>=1.24 | {"openssl": ["3.5.6"], "go": ["1.25.14"], "openssh": ["10.0"]} |
| registry.access.redhat.com/ubi9/httpd-24:latest | tls | False | False | el9-policy | {"openssl": ["3.5.9"], "crypto_policies": "20260714-1.git65b74f7.el9"} |
| registry.access.redhat.com/ubi10/httpd-24:latest | tls | True | True | el10-policy | {"openssl": ["3.5.9"], "crypto_policies": "20260811-1.git4dcd294.el10"} |
| gitea/gitea:latest | ssh | True | True | openssh>=8.5 | {"openssl": ["3.5.9"], "go": ["1.27.4"], "openssh": ["10.3"]} |
| portainer/portainer-ce:latest | tls | True | True | go>=1.24 | {"go": ["1.26.11"]} |
| mysql:latest | tls | True | True | mysql>=26 | {"openssl": ["0.10.74", "3.5.9"], "crypto_policies": "20260714-1.git65b74f7.0.1.el9", "go": ["1.24.6"], "mysql": ["26.10.0.1"]} |
| mysql:lts | tls | None | False | mysql<26 | {"openssl": ["0.10.74", "3.5.9"], "crypto_policies": "20260714-1.git65b74f7.0.1.el9", "go": ["1.24.6"], "mysql": ["9.7.4.1"]} |
| mariadb:latest | tls | True | True | openssl>=3.5 | {"openssl": ["3.5.5"], "go": ["1.24.6", "1.27.3"]} |
| elasticsearch:9.2.0 | tls | False | None | no cdxgen CBOM (tool failed) | {} |
| kong:latest | tls | False | False | openssl<3.5 | {"openssl": ["3.0.13"]} |
| linuxserver/openssh-server:latest | ssh | True | True | openssh>=8.5 | {"openssl": ["3.5.10"], "openssh": ["10.3"]} |
| pqcr-syn/nginx-cnf-classical:test | tls | False | False | stated | {"openssl": ["3.5.10"]} |
| pqcr-syn/nginx-cnf-hybrid:test | tls | True | True | stated | {"openssl": ["3.5.10"]} |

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
