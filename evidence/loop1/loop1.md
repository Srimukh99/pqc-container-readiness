# Loop 1: C2 server set (certificate only, no groups) - predict then measure

Images attempted: 33; outcomes: {'measured': 31, 'exited': 2}

- couchdb:latest: ['exited']
- mongo:latest: ['exited']

| Image | Port | P1 | P2 | P3 | Label | Locked v1 | Post-hoc v2 | Table (oracle) | Table (inferred) | Table (none) |
|---|---|---|---|---|---|---|---|---|---|---|
| caddy:alpine | 8443 | X25519MLKEM768 | HRR→X25519MLKEM768 | x25519 | hybrid | True | True | True (go>=1.24) | True (go>=1.24) | True (openssl>=3.5) |
| caddy:latest | 8443 | X25519MLKEM768 | HRR→X25519MLKEM768 | x25519 | hybrid | True | True | True (go>=1.24) | True (go>=1.24) | True (openssl>=3.5) |
| cgr.dev/chainguard/nginx:latest | 8443 | X25519MLKEM768 | HRR→X25519MLKEM768 | x25519 | hybrid | False | True | None (no OpenSSL version in inventory) | None (no OpenSSL version in inventory) | None (no OpenSSL version in inventory) |
| cgr.dev/chainguard/redis:latest | 6379 | X25519MLKEM768 | HRR→X25519MLKEM768 | x25519 | hybrid | False | True | None (no OpenSSL version in inventory) | None (no OpenSSL version in inventory) | None (no OpenSSL version in inventory) |
| eclipse-mosquitto:latest | 8883 | X25519MLKEM768 | HRR→X25519MLKEM768 | x25519 | hybrid | True | True | True (openssl>=3.5) | True (openssl>=3.5) | True (openssl>=3.5) |
| envoyproxy/envoy:distroless-v1.36-latest | 8443 | x25519 | x25519 | x25519 | classical | None | None | False (envoy<1.37) | None (no OpenSSL version in inventory) | None (no OpenSSL version in inventory) |
| grafana/grafana:latest | 3000 | X25519MLKEM768 | HRR→X25519MLKEM768 | x25519 | hybrid | True | True | True (go>=1.24) | None (envoy>=1.37 (no documented default)) | True (openssl>=3.5) |
| hashicorp/vault:latest | 8200 | X25519MLKEM768 | HRR→X25519MLKEM768 | x25519 | hybrid | True | True | None (no Go version in inventory) | None (no OpenSSL version in inventory) | None (no OpenSSL version in inventory) |
| httpd:alpine | 8443 | X25519MLKEM768 | HRR→X25519MLKEM768 | x25519 | hybrid | True | True | True (openssl>=3.5) | True (openssl>=3.5) | True (openssl>=3.5) |
| httpd:latest | 8443 | X25519MLKEM768 | HRR→X25519MLKEM768 | x25519 | hybrid | True | True | True (openssl>=3.5) | True (openssl>=3.5) | True (openssl>=3.5) |
| influxdb:latest | 8086 | alert 40 | alert 40 | HRR→secp256r1 | incompatible | True | True | True (go>=1.24) | None (envoy>=1.37 (no documented default)) | False (openssl<3.5) |
| jenkins/jenkins:lts | 8443 | x25519 | x25519 | x25519 | classical | True | True | False (jdk<25.0.5) | False (jdk<25.0.5) | True (openssl>=3.5) |
| jetty:latest | 8443 | X25519MLKEM768 | x25519 | x25519 | hybrid | True | True | True (jdk>=25.0.5) | True (jdk>=25.0.5) | True (openssl>=3.5) |
| keycloak/keycloak:latest | 8443 | x25519 | x25519 | x25519 | classical | False | False | None (no java version in inventory) | False (postgres) | False (el9-policy) |
| memcached:latest | 11211 | X25519MLKEM768 | HRR→X25519MLKEM768 | x25519 | hybrid | True | True | True (openssl>=3.5) | True (openssl>=3.5) | True (openssl>=3.5) |
| nats:latest | 4222 | X25519MLKEM768 | HRR→X25519MLKEM768 | x25519 | hybrid | None | True | True (go>=1.24) | True (go>=1.24) | None (no OpenSSL version in inventory) |
| nginx:alpine | 8443 | X25519MLKEM768 | HRR→X25519MLKEM768 | x25519 | hybrid | True | True | True (openssl>=3.5) | True (openssl>=3.5) | True (openssl>=3.5) |
| nginx:latest | 8443 | X25519MLKEM768 | HRR→X25519MLKEM768 | x25519 | hybrid | True | True | True (openssl>=3.5) | True (openssl>=3.5) | True (openssl>=3.5) |
| openresty/openresty:latest | 8443 | X25519MLKEM768 | HRR→X25519MLKEM768 | x25519 | hybrid | False | False | False (openssl<3.5) | False (openssl<3.5) | False (openssl<3.5) |
| postgres:alpine | 5432 | x25519 | x25519 | x25519 | classical | True | True | False (postgres) | True (go>=1.24) | True (openssl>=3.5) |
| postgres:latest | 5432 | x25519 | x25519 | x25519 | classical | True | True | False (postgres) | False (postgres) | True (openssl>=3.5) |
| prom/prometheus:latest | 9090 | X25519MLKEM768 | HRR→X25519MLKEM768 | x25519 | hybrid | True | True | True (go>=1.24) | None (envoy>=1.37 (no documented default)) | None (no OpenSSL version in inventory) |
| public.ecr.aws/nginx/nginx:latest | 8443 | X25519MLKEM768 | HRR→X25519MLKEM768 | x25519 | hybrid | True | True | None (no OpenSSL version in inventory) | None (no OpenSSL version in inventory) | None (no OpenSSL version in inventory) |
| rabbitmq:alpine | 5671 | X25519MLKEM768 | x25519 | x25519 | hybrid | True | True | None (no row for Erlang/OTP) | True (openssl>=3.5) | True (openssl>=3.5) |
| rabbitmq:latest | 5671 | X25519MLKEM768 | x25519 | x25519 | hybrid | True | True | None (no row for Erlang/OTP) | True (go>=1.24) | True (openssl>=3.5) |
| redis:alpine | 6379 | X25519MLKEM768 | HRR→X25519MLKEM768 | x25519 | hybrid | True | True | True (openssl>=3.5) | True (openssl>=3.5) | True (openssl>=3.5) |
| redis:latest | 6379 | X25519MLKEM768 | HRR→X25519MLKEM768 | x25519 | hybrid | True | True | True (openssl>=3.5) | True (openssl>=3.5) | True (openssl>=3.5) |
| registry:latest | 5000 | X25519MLKEM768 | HRR→X25519MLKEM768 | x25519 | hybrid | True | True | True (go>=1.24) | None (envoy>=1.37 (no documented default)) | True (openssl>=3.5) |
| tomcat:latest | 8443 | X25519MLKEM768 | x25519 | x25519 | hybrid | False | True | True (jdk>=25.0.5) | True (jdk>=25.0.5) | True (openssl>=3.5) |
| traefik/whoami:latest | 8443 | X25519MLKEM768 | HRR→X25519MLKEM768 | x25519 | hybrid | None | True | True (go>=1.24) | True (go>=1.24) | None (no OpenSSL version in inventory) |
| wordpress:latest | 443 | X25519MLKEM768 | HRR→X25519MLKEM768 | x25519 | hybrid | True | True | True (openssl>=3.5) | True (openssl>=3.5) | True (openssl>=3.5) |

TLS endpoints measured: 31; hybrid 25, classical 5, incompatible 1.

| Predictor | Predicted | Correct | Wrong | Abstained | Accuracy (95% CI) | kappa |
|---|---|---|---|---|---|---|
| Locked v1 | 28 | 20 | 8 | 3 | 20/28 (53–85%) | 0.03 |
| Post-hoc v2 | 30 | 25 | 5 | 1 | 25/30 (66–93%) | 0.21 |
| Defaults table, oracle | 24 | 22 | 2 | 7 | 22/24 (74–98%) | 0.75 |
| Defaults table, inferred | 22 | 20 | 2 | 9 | 20/22 (72–97%) | 0.69 |
| Defaults table, none | 23 | 19 | 4 | 8 | 19/23 (63–93%) | 0.40 |

Misses:
- v1 on cgr.dev/chainguard/nginx:latest:8443: predicted False, observed hybrid
- v1 on cgr.dev/chainguard/redis:latest:6379: predicted False, observed hybrid
- v1 on influxdb:latest:8086: predicted True, observed incompatible
- v2 on influxdb:latest:8086: predicted True, observed incompatible
- table-oracle on influxdb:latest:8086: predicted True, observed incompatible (row go>=1.24)
- v1 on jenkins/jenkins:lts:8443: predicted True, observed classical
- v2 on jenkins/jenkins:lts:8443: predicted True, observed classical
- v1 on openresty/openresty:latest:8443: predicted False, observed hybrid
- v2 on openresty/openresty:latest:8443: predicted False, observed hybrid
- table-oracle on openresty/openresty:latest:8443: predicted False, observed hybrid (row openssl<3.5)
- table-inferred on openresty/openresty:latest:8443: predicted False, observed hybrid (row openssl<3.5)
- v1 on postgres:alpine:5432: predicted True, observed classical
- v2 on postgres:alpine:5432: predicted True, observed classical
- table-inferred on postgres:alpine:5432: predicted True, observed classical (row go>=1.24)
- v1 on postgres:latest:5432: predicted True, observed classical
- v2 on postgres:latest:5432: predicted True, observed classical
- v1 on tomcat:latest:8443: predicted False, observed hybrid

## amd64 replication

Records: {'no_listener': 1, 'ok': 54, 'exited': 5, 'no_tls_handshake': 10}. Endpoints measured on both: 54; same label 54, different 0.
