# Corpus run summary

Images: 91. Endpoint records: 109.

## Funnel (image level)

| Outcome | Images |
|---|---|
| measured (TLS/SSH handshake) | 48 |
| listening, but no TLS (plaintext only) | 33 |
| error (pull/platform) | 7 |
| exited at start | 2 |
| no listener | 1 |

## TLS: PQ by default (endpoints)

All: 25/40 = 62% (95% CI 47–76%)

| Stratum | PQ by default |
|---|---|
| S0-control | 1/2 = 50% (95% CI 9–91%) |
| S0-synthetic | 6/13 = 46% (95% CI 23–71%) |
| S1-official | 5/7 = 71% (95% CI 36–92%) |
| S1-runtime | 10/13 = 77% (95% CI 50–92%) |
| S2-community | 1/2 = 50% (95% CI 9–91%) |
| S3-hardened | 2/3 = 67% (95% CI 21–94%) |

## SSH: PQ by default (endpoints)

All: 7/8 = 88% (95% CI 53–98%)

| Stratum | PQ by default |
|---|---|
| S0-synthetic | 5/6 = 83% (95% CI 44–97%) |
| S2-community | 2/2 = 100% (95% CI 34–100%) |

## Measured endpoints

| Image | Stratum | Port | Proto | Predicted | Observed | P1 group | P2 HRR | P2 group | Platform | Prediction reason |
|---|---|---|---|---|---|---|---|---|---|---|
| pqcr-syn/nginx-cnf-classical:test | S0-control | 443 | tls | False | False | x25519 | False | x25519 | linux/arm64 | OpenSSL 3.5.10; Groups=X25519:secp256r1 [etc/ssl/openssl.cnf] |
| pqcr-syn/nginx-cnf-hybrid:test | S0-control | 443 | tls | True | True | X25519MLKEM768 | False | x25519 | linux/arm64 | OpenSSL 3.5.10; Groups=X25519MLKEM768:X25519 [etc/ssl/openssl.cnf] |
| pqcr-syn/go124-tls:test | S0-synthetic | 443 | tls | None | True | X25519MLKEM768 | True | X25519MLKEM768 | linux/arm64 | no OpenSSL library found |
| pqcr-syn/nginx-al2023:test | S0-synthetic | 443 | tls | True | False | x25519 | False | x25519 | linux/arm64 | OpenSSL 3.5.8 default groups |
| pqcr-syn/nginx-alpine321:test | S0-synthetic | 443 | tls | False | False | x25519 | False | x25519 | linux/arm64 | OpenSSL 3.3.7 default groups |
| pqcr-syn/nginx-alpine323:test | S0-synthetic | 443 | tls | True | True | X25519MLKEM768 | True | X25519MLKEM768 | linux/arm64 | OpenSSL 3.5.10 default groups |
| pqcr-syn/nginx-bookworm:test | S0-synthetic | 443 | tls | False | False | x25519 | False | x25519 | linux/arm64 | OpenSSL 3.0.22 default groups |
| pqcr-syn/nginx-fedora:test | S0-synthetic | 443 | tls | True | True | X25519MLKEM768 | True | X25519MLKEM768 | linux/arm64 | OpenSSL 4.0.3 default groups |
| pqcr-syn/nginx-trixie-classical-override:test | S0-synthetic | 443 | tls | False | False | x25519 | False | x25519 | linux/arm64 | OpenSSL 3.5.10 default groups; nginx X25519:prime256v1 [etc/nginx/conf |
| pqcr-syn/nginx-trixie:test | S0-synthetic | 443 | tls | True | True | X25519MLKEM768 | True | X25519MLKEM768 | linux/arm64 | OpenSSL 3.5.10 default groups |
| pqcr-syn/nginx-ubi10:test | S0-synthetic | 443 | tls | True | True | X25519MLKEM768 | True | X25519MLKEM768 | linux/arm64 | OpenSSL 3.5.9 default groups |
| pqcr-syn/nginx-ubi9:test | S0-synthetic | 443 | tls | True | False | x25519 | False | x25519 | linux/arm64 | OpenSSL 3.5.9 default groups |
| pqcr-syn/nginx-ubuntu2204:test | S0-synthetic | 443 | tls | False | False | x25519 | False | x25519 | linux/arm64 | OpenSSL 3.0.2 default groups |
| pqcr-syn/nginx-ubuntu2404:test | S0-synthetic | 443 | tls | False | False | x25519 | False | x25519 | linux/arm64 | OpenSSL 3.0.13 default groups |
| pqcr-syn/nginx-ubuntu2604:test | S0-synthetic | 443 | tls | True | True | X25519MLKEM768 | True | X25519MLKEM768 | linux/arm64 | OpenSSL 3.5.5 default groups |
| pqcr-syn/sshd-al2023:test | S0-synthetic | 22 | ssh | True | False | curve25519-sha256 | – | – | linux/arm64 | OpenSSH 9.9 defaults |
| pqcr-syn/sshd-bookworm:test | S0-synthetic | 22 | ssh | True | True | sntrup761x25519-sha512 | – | – | linux/arm64 | OpenSSH 9.2 defaults |
| pqcr-syn/sshd-centos10:test | S0-synthetic | 22 | ssh | True | True | mlkem768x25519-sha256 | – | – | linux/arm64 | OpenSSH 9.9 defaults |
| pqcr-syn/sshd-trixie:test | S0-synthetic | 22 | ssh | True | True | mlkem768x25519-sha256 | – | – | linux/arm64 | OpenSSH 10.0 defaults |
| pqcr-syn/sshd-ubuntu2204:test | S0-synthetic | 22 | ssh | True | True | sntrup761x25519-sha512@openssh.com | – | – | linux/arm64 | OpenSSH 8.9 defaults |
| pqcr-syn/sshd-ubuntu2404:test | S0-synthetic | 22 | ssh | True | True | sntrup761x25519-sha512@openssh.com | – | – | linux/arm64 | OpenSSH 9.6 defaults |
| elasticsearch:9.2.0 | S1-official | 9200 | tls | False | False | x25519 | False | x25519 | linux/arm64 | OpenSSL 3.2.2 default groups |
| elasticsearch:9.2.0 | S1-official | 9300 | tls | False | False | x25519 | False | x25519 | linux/arm64 | OpenSSL 3.2.2 default groups |
| haproxy:alpine | S1-official | 8443 | tls | True | True | X25519MLKEM768 | True | X25519MLKEM768 | linux/arm64 | OpenSSL 3.5.10 default groups |
| haproxy:latest | S1-official | 8443 | tls | True | True | X25519MLKEM768 | True | X25519MLKEM768 | linux/arm64 | OpenSSL 3.5.9 default groups |
| mariadb:latest | S1-official | 3306 | tls | True | True | X25519MLKEM768 | True | X25519MLKEM768 | linux/arm64 | OpenSSL 3.5.5 default groups |
| mysql:latest | S1-official | 3306 | tls | True | True | X25519MLKEM768 | True | X25519MLKEM768 | linux/arm64 | OpenSSL 3.5.9 default groups |
| mysql:lts | S1-official | 3306 | tls | True | None | – | False | – | linux/arm64 | OpenSSL 3.5.9 default groups |
| traefik:latest | S1-official | 80 | tls | True | True | X25519MLKEM768 | True | X25519MLKEM768 | linux/arm64 | Go 1.27.4 crypto/tls default (usr/local/bin/traefik) |
| eclipse-temurin:21 | S1-runtime | 8443 | tls | False | False | x25519 | False | x25519 | linux/arm64 | Java JSSE 21.0.13.1 (hybrid only from JDK 27) |
| eclipse-temurin:25 | S1-runtime | 8443 | tls | False | True | X25519MLKEM768 | False | x25519 | linux/arm64 | Java JSSE 25.0.5.1 (hybrid only from JDK 27) |
| golang:1.23 | S1-runtime | 8443 | tls | False | False | x25519 | False | x25519 | linux/arm64 | OpenSSL 3.0.16 default groups |
| golang:1.24 | S1-runtime | 8443 | tls | True | True | X25519MLKEM768 | True | X25519MLKEM768 | linux/arm64 | OpenSSL 3.5.4 default groups |
| golang:1.25 | S1-runtime | 8443 | tls | True | True | X25519MLKEM768 | True | X25519MLKEM768 | linux/arm64 | OpenSSL 3.5.6 default groups |
| node:20 | S1-runtime | 8443 | tls | False | False | x25519 | False | x25519 | linux/arm64 | Node bundled OpenSSL 3.0.19 |
| node:22 | S1-runtime | 8443 | tls | True | True | X25519MLKEM768 | True | X25519MLKEM768 | linux/arm64 | Node bundled OpenSSL 3.5.9 |
| node:24 | S1-runtime | 8443 | tls | True | True | X25519MLKEM768 | True | X25519MLKEM768 | linux/arm64 | Node bundled OpenSSL 3.5.9 |
| node:lts-alpine | S1-runtime | 8443 | tls | True | True | X25519MLKEM768 | True | X25519MLKEM768 | linux/arm64 | Node bundled OpenSSL 3.5.9 |
| python:3.12 | S1-runtime | 8443 | tls | True | True | X25519MLKEM768 | True | X25519MLKEM768 | linux/arm64 | OpenSSL 3.5.10 default groups |
| python:3.13 | S1-runtime | 8443 | tls | True | True | X25519MLKEM768 | True | X25519MLKEM768 | linux/arm64 | OpenSSL 3.5.10 default groups |
| python:3.13-alpine | S1-runtime | 8443 | tls | True | True | X25519MLKEM768 | True | X25519MLKEM768 | linux/arm64 | OpenSSL 3.5.10 default groups |
| python:3.14 | S1-runtime | 8443 | tls | True | True | X25519MLKEM768 | True | X25519MLKEM768 | linux/arm64 | OpenSSL 3.5.10 default groups |
| gitea/gitea:latest | S2-community | 22 | ssh | True | True | mlkem768x25519-sha256 | – | – | linux/arm64 | OpenSSH 10.3 defaults |
| kong:latest | S2-community | 8443 | tls | False | False | x25519 | False | x25519 | linux/arm64 | OpenSSL 3.0.13 default groups |
| linuxserver/openssh-server:latest | S2-community | 2222 | ssh | None | True | mlkem768x25519-sha256 | – | – | linux/arm64 | no OpenSSH server |
| portainer/portainer-ce:latest | S2-community | 9443 | tls | None | True | X25519MLKEM768 | True | X25519MLKEM768 | linux/arm64 | no OpenSSL library found |
| cgr.dev/chainguard/haproxy:latest | S3-hardened | 8443 | tls | False | True | X25519MLKEM768 | True | X25519MLKEM768 | linux/arm64 | OpenSSL 4.0.4; Groups=\ [etc/ssl/openssl.cnf] |
| registry.access.redhat.com/ubi10/httpd-24:latest | S3-hardened | 8443 | tls | True | True | X25519MLKEM768 | True | X25519MLKEM768 | linux/arm64 | OpenSSL 3.5.9 default groups |
| registry.access.redhat.com/ubi9/httpd-24:latest | S3-hardened | 8443 | tls | True | False | x25519 | False | x25519 | linux/arm64 | OpenSSL 3.5.9 default groups |

## Pre-registered model (locked v1) vs handshakes

| Predicted \ Observed | PQ | classical |
|---|---|---|
| PQ | 27 | 4 |
| classical | 2 | 12 |
| no prediction | 3 | 0 |

Agreement where a prediction was made: 39/45 = 87% (95% CI 74–94%).
Cohen's kappa: 0.70.

### Misses

- pqcr-syn/nginx-ubi9:test:443 predicted True, observed False
- pqcr-syn/nginx-al2023:test:443 predicted True, observed False
- pqcr-syn/sshd-al2023:test:22 predicted True, observed False
- eclipse-temurin:25:8443 predicted False, observed True
- cgr.dev/chainguard/haproxy:latest:8443 predicted False, observed True
- registry.access.redhat.com/ubi9/httpd-24:latest:8443 predicted True, observed False
- mysql:lts:3306 predicted True, observed None

## Capable but not serving TLS (plaintext listeners with a PQ-capable stack predicted)

- caddy:alpine: ports [80]; stack predicted PQ-capable=True (Go 1.27.3 crypto/tls default (usr/bin/caddy))
- caddy:latest: ports [80]; stack predicted PQ-capable=True (Go 1.27.3 crypto/tls default (usr/bin/caddy))
- cassandra:latest: ports [7000]; stack predicted PQ-capable=True (OpenSSL 3.5.9 default groups)
- cgr.dev/chainguard/postgres:latest: ports [5432]; stack predicted PQ-capable=False (OpenSSL 4.0.4; Groups=\ [etc/ssl/openssl.cnf])
- cgr.dev/chainguard/redis:latest: ports [6379]; stack predicted PQ-capable=False (OpenSSL 4.0.4; Groups=\ [etc/ssl/openssl.cnf])
- couchdb:latest: ports [5984]; stack predicted PQ-capable=True (OpenSSL 3.5.9 default groups)
- envoyproxy/envoy:distroless-v1.36-latest: ports [10000]; stack predicted PQ-capable=None (no OpenSSL library found)
- ghost:latest: ports [2368]; stack predicted PQ-capable=True (Node bundled OpenSSL 3.5.9)
- grafana/grafana:latest: ports [3000]; stack predicted PQ-capable=True (OpenSSL 3.5.9 default groups)
- hashicorp/vault:latest: ports [8200]; stack predicted PQ-capable=True (OpenSSL 3.5.9 default groups)
- httpd:alpine: ports [80]; stack predicted PQ-capable=True (OpenSSL 3.5.10 default groups)
- httpd:latest: ports [80]; stack predicted PQ-capable=True (OpenSSL 3.5.9 default groups)
- jenkins/jenkins:lts: ports [8080, 50000]; stack predicted PQ-capable=True (OpenSSL 3.5.9 default groups)
- jetty:latest: ports [8080]; stack predicted PQ-capable=False (Java JSSE 25.0.5.1 (hybrid only from JDK 27))
- keycloak/keycloak:latest: ports [8080]; stack predicted PQ-capable=False (Java JSSE 21.0.13.1 (hybrid only from JDK 27))
- memcached:latest: ports [11211]; stack predicted PQ-capable=True (OpenSSL 3.5.10 default groups)
- mongo:latest: ports [27017]; stack predicted PQ-capable=True (OpenSSL 3.5.5 default groups)
- nats:latest: ports [4222, 6222, 8222]; stack predicted PQ-capable=None (no OpenSSL library found)
- nextcloud:latest: ports [80]; stack predicted PQ-capable=True (OpenSSL 3.5.9 default groups)
- nginx:alpine: ports [80]; stack predicted PQ-capable=True (OpenSSL 3.5.9 default groups)
- nginx:latest: ports [80]; stack predicted PQ-capable=True (OpenSSL 3.5.9 default groups)
- postgres:alpine: ports [5432]; stack predicted PQ-capable=True (OpenSSL 3.5.10 default groups)
- postgres:latest: ports [5432]; stack predicted PQ-capable=True (OpenSSL 3.5.9 default groups)
- prom/prometheus:latest: ports [9090]; stack predicted PQ-capable=True (Go 1.27.3 crypto/tls default (bin/prometheus))
- public.ecr.aws/nginx/nginx:latest: ports [80]; stack predicted PQ-capable=True (OpenSSL 3.5.9 default groups)
- rabbitmq:alpine: ports [4369, 5672, 15692, 25672]; stack predicted PQ-capable=True (OpenSSL 3.5.9 default groups)
- rabbitmq:latest: ports [4369, 5672, 15692, 25672]; stack predicted PQ-capable=True (OpenSSL 3.5.5 default groups)
- redis:alpine: ports [6379]; stack predicted PQ-capable=True (OpenSSL 3.5.10 default groups)
- redis:latest: ports [6379]; stack predicted PQ-capable=True (OpenSSL 3.5.10 default groups)
- registry:latest: ports [5000]; stack predicted PQ-capable=True (OpenSSL 3.5.9 default groups)
- tomcat:latest: ports [8080]; stack predicted PQ-capable=False (Java JSSE 25.0.5.1 (hybrid only from JDK 27))
- traefik/whoami:latest: ports [80]; stack predicted PQ-capable=None (no OpenSSL library found)
- wordpress:latest: ports [80]; stack predicted PQ-capable=True (OpenSSL 3.5.9 default groups)

## Not measured (exclusion reasons)

- atmoz/sftp:latest: error (pull/platform). CalledProcessError: Command '['docker', 'create', '--platform', 'linux/arm64', 'atmoz/sftp:latest']' returned non-zero exit status 1.
- cgr.dev/chainguard/caddy:latest: error (pull/platform). DockerError: docker pull --platform linux/arm64 failed (rc=1): Error response from daemon: error from registry: Forbidden
- cgr.dev/chainguard/nginx:latest: no listener. exit_code=0; logs_tail=2026/12/08 16:24:33 [warn] 1#1: the "user" directive makes sense only if the master process runs with super-user privileges, ignored in /
- cgr.dev/chainguard/traefik:latest: error (pull/platform). DockerError: docker pull --platform linux/arm64 failed (rc=1): Error response from daemon: error from registry: Forbidden
- minio/minio:latest: error (pull/platform). DockerError: docker pull --platform linux/arm64 failed (rc=1): Error response from daemon: pull access denied for minio/minio, repository does not exist or may 
- percona:latest: error (pull/platform). 
- public.ecr.aws/bitnami/nginx:latest: error (pull/platform). DockerError: docker pull --platform linux/arm64 failed (rc=1): Error response from daemon: failed to resolve reference "public.ecr.aws/bitnami/nginx:latest": pu
- registry.access.redhat.com/ubi10/nginx-126:latest: exited at start. exit_code=0; logs_tail=This is a S2I  rhel base image.  To use it in OpenShift, run:    oc new-app nginx:1.26~https://github.com/sclorg/nginx-container.git --co
- registry.access.redhat.com/ubi9/nginx-124:latest: exited at start. exit_code=0; logs_tail=This is a S2I  rhel base image.  To use it in OpenShift, run:    oc new-app nginx:1.24~https://github.com/sclorg/nginx-container.git --co
- registry.access.redhat.com/ubi9/postgresql-16:latest: error (pull/platform). DockerError: docker pull --platform linux/arm64 failed (rc=1): Error response from daemon: failed to resolve reference "registry.access.redhat.com/ubi9/postgres

## Notes (hand-written)

- Recovery rows: haproxy:latest, haproxy:alpine, cgr.dev/chainguard/haproxy:latest measured under C2-minimal-config
  (corpus/assets/haproxy.cfg: TLS frontend, no groups set) -> all three X25519MLKEM768. Not as-shipped results.
- C0-retry: cassandra (2 GB), couchdb (admin credentials), ghost (NODE_ENV=development), nextcloud (1 GB, 2048 pids)
  now start and listen in plaintext only.
- The shares above mix as-shipped, C2 and the two S0-control images. The paper reports as-shipped separately:
  measured 43, plaintext 33, exited 5, pull/platform error 7, no listener 1 (89 images).
- New locked-model miss: chainguard haproxy predicted classical because its openssl.cnf uses a backslash
  continuation in Groups (the v2 fix already handles it).
- Out of scope, recorded: Red Hat ubi9/ubi10 nginx S2I build images (print usage and exit); cgr.dev chainguard
  caddy/traefik (registry Forbidden); bitnami nginx and ubi9 postgresql-16 (tag not found); minio (pull denied);
  atmoz/sftp (no arm64 build, create failed); chainguard nginx (plaintext on 8080, outside the TLS sweep).
