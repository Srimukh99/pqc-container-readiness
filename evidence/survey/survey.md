# Application-level TLS group lists in 40 server codebases (2026-12-10)

Repos: `repos.txt`; commits: `clones.txt` (default branch, shallow, cloned 2026-12-10); search: `grep.sh`
(OpenSSL group/curve APIs, Go `CurvePreferences`, JSSE `setNamedGroups`/`jdk.tls.namedGroups`, Envoy `ecdh_curves`,
Erlang `supported_groups`, Node `ecdhCurve`, and the products' own option names), raw hits in `hits/`. Each hit was read
to decide what group list the server uses when its operator sets none. InfluxDB 2 is read at `main-2.x` 8f07a7e (the
measured line; the default branch is the Rust v3 rewrite). MySQL's LTS line is read at tag mysql-9.7.4.

| Default server group list | Products |
|---|---|
| Library or runtime default (the product sets no list unless configured) | nginx, OpenResty, Kong, Apache httpd, HAProxy, Redis, Memcached, MongoDB (`SSL_CTX_set_ecdh_auto`), MariaDB, Mosquitto, Traefik, Docker Registry, Vault, Grafana, Prometheus (exporter-toolkit), Consul agent, Chronograf, Kapacitor, Tomcat (JSSE unless `jdk.tls.namedGroups`), Jetty, Jenkins (Winstone), Elasticsearch, Solr, ZooKeeper, Cassandra, Flink, Keycloak, Neo4j, Kibana, RabbitMQ and CouchDB (Erlang/OTP default, which lists the ML-KEM hybrids first: `tls_v1.erl` `groups(default) -> default_pqc_hybrid_groups() ++ ec_groups()`) |
| Product sets its own list, hybrid first | Caddy (`values.go` defaultCurves: X25519MLKEM768, X25519, P-256), NATS (`ciphersuites.go` defaultCurvePreferences: X25519MLKEM768 first), Envoy main (`server_context_config_impl.cc` DEFAULT_CURVES: X25519MLKEM768:X25519:P-256:P-384; 1.36 measured classical), MySQL trunk/26.x (`dh_ecdh_config.h` default_groups) |
| Product sets its own list without a hybrid | PostgreSQL (`libpq.h` DEFAULT_SSL_GROUPS "X25519:prime256v1"), MySQL 9.7 LTS and Percona Server (`dh_ecdh_config.h`: P-256, P-384, P-521), InfluxDB 2 (`launcher.go`: P-521, P-384, P-256), ArangoDB (`SslServerOptions.h` ecdhCurve "prime256v1"), RethinkDB (`command_line.cc`: "prime256v1" unless --tls-ecdh-curve) |

Totals: 40 products; 31 defer to the library or runtime; 9 set their own default list, 4 with a hybrid first and 5
without any hybrid. Of those 5, four exclude X25519 as well (MySQL 9.7/Percona, InfluxDB 2, ArangoDB, RethinkDB), so a
client offering only X25519MLKEM768 and X25519 gets a handshake failure.

## Predictions for the loop 2 blind set, from this survey (before measurement)
- arangodb:latest: incompatible (P-256 only).
- rethinkdb:latest: incompatible (P-256 only).
- Every other loop 2 image: library or runtime default.
