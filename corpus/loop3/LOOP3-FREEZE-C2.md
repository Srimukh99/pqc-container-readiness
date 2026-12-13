# Loop 3, C2-tls (TLS enabled) run list for wave 1: frozen

Frozen 2026-12-13 (UTC), before any post-quantum probe ran under C2.

- `corpus/loop3/c2-wave1.csv`: **95 images** whose recipe brought TLS up, out of 140 wave-1 server images with a documented recipe. sha256 `8e42dc316de665d2d726d8db9ef22688ee1eaa01815062bf6a51004e0bebc449`.
- Recipes: `corpus/loop3/recipes.py` at this commit, sha256 `3760b3d605aa2314dfaa5769f5cad8d8689812cc813246d4c5dc688cdc5a91a4`. No recipe sets a key-exchange group list.
- Validation: classical-only probe P3 (`X25519:secp256r1`), three rounds (draft, draft2, draft3). An image counts as TLS up if any endpoint completed a P3 handshake. Recipe fixes between rounds came only from the images' own error messages (round 3: commit 802f3db).
- Full run: probes P1–P6 with the handshake size and timing fields, results under `results-c2-*`.

## Images without a working recipe (45)

These are reported in the paper as "no working TLS recipe", with the reason. Two of them are findings in their own right: an image that speaks TLS but not TLS 1.3, and an image whose shipped TLS group setting its own OpenSSL rejects.

| Image | Status | Reason |
|---|---|---|
| `bitnamilegacy/elasticsearch:latest` | exited | exited during start-up: exited |
| `bitnamilegacy/gitea:latest` | exited | exited during start-up: exited |
| `bitnamilegacy/influxdb:latest` | exited | exited during start-up: exited |
| `bitnamilegacy/mongodb-sharded:latest` | exited | cluster-only image: needs a sharding role |
| `bitnamilegacy/neo4j:latest` | no_tls_handshake | started but no TLS handshake on the expected port |
| `bitnamilegacy/postgresql-repmgr:latest` | exited | replication-manager image: needs a replication setup |
| `bitnamilegacy/redis-cluster:latest` | exited | cluster-only image: needs several nodes |
| `bitnamilegacy/solr:latest` | exited | exited during start-up: exited |
| `bitnamilegacy/valkey-cluster:latest` | exited | exited during start-up: exited |
| `bitnamilegacy/zookeeper:latest` | exited, no_tls_handshake | started but no TLS handshake on the expected port |
| `bitnamisecure/postgresql:latest` | exited | image ships a TLS group setting its OpenSSL rejects (finding) |
| `cassandra:latest` | exited, no_tls_handshake | Cassandra TLS context fails with a PKCS12 lab keystore |
| `cgr.dev/chainguard/mongodb:latest` | exited, no_listener | started but opened no port |
| `jenkins:2.60.3` | exited | exited during start-up (HTTPS keystore not accepted) |
| `percona:latest` | no_tls13 | speaks TLS but not TLS 1.3 (finding) |
| `registry1.dso.mil/ironbank/afdco/bitnami/postgresql-repmgr:17.4.0-5215165` | exited | replication-manager image: needs a replication setup |
| `registry1.dso.mil/ironbank/afdco/gitea/gitea:latest` | no_listener | started but opened no port |
| `registry1.dso.mil/ironbank/afdco/malcolm/postgresql:latest` | exited | vendor image cannot set data-directory permissions |
| `registry1.dso.mil/ironbank/bitnami/influxdb:2.7.11-debian-12-r10` | no_tls_handshake | started but no TLS handshake on the expected port |
| `registry1.dso.mil/ironbank/bitnami/postgresql-repmgr:17.5.0` | exited | replication-manager image: needs a replication setup |
| `registry1.dso.mil/ironbank/bitnami/zookeeper:3.9.3.1` | exited, no_tls_handshake | started but no TLS handshake on the expected port |
| `registry1.dso.mil/ironbank/budibase/couchdb:latest` | exited | exited during start-up: exited |
| `registry1.dso.mil/ironbank/elastic/elasticsearch/elasticsearch:latest` | exited | exited during start-up: exited |
| `registry1.dso.mil/ironbank/keysight/eggplant/keycloak-server:latest` | exited | vendor Keycloak build whose entrypoint already runs start |
| `registry1.dso.mil/ironbank/neo4j-enterprise/neo4j:latest` | exited | needs a commercial licence acceptance (not done) |
| `registry1.dso.mil/ironbank/opensource/adhoc/nats-server:latest` | exited | NATS release older than the handshake_first setting |
| `registry1.dso.mil/ironbank/opensource/apache/cassandra:latest` | exited, no_tls_handshake | Cassandra TLS context fails with a PKCS12 lab keystore |
| `registry1.dso.mil/ironbank/opensource/apache/zookeeper:latest` | exited | image Java runtime older than the bundled server (broken image) |
| `registry1.dso.mil/ironbank/opensource/debian/zookeeper:3.9.5-6054984` | exited | exited during start-up: exited |
| `registry1.dso.mil/ironbank/opensource/eclipse/jetty:10.0.15-6054402` | exited | exited during start-up (HTTPS keystore not accepted) |
| `registry1.dso.mil/ironbank/opensource/elastic/elasticsearch:latest` | error | does not start under amd64 emulation |
| `registry1.dso.mil/ironbank/opensource/go-gitea/gitea:latest` | no_tls_handshake | started but no TLS handshake on the expected port |
| `registry1.dso.mil/ironbank/opensource/goharbor/registry:latest` | exited | exited during start-up: exited |
| `registry1.dso.mil/ironbank/opensource/harness/minio:latest` | error | does not start under amd64 emulation |
| `registry1.dso.mil/ironbank/opensource/harness/mongo:latest` | exited | exited during start-up: exited |
| `registry1.dso.mil/ironbank/opensource/percona/mongodb-server:latest` | exited, no_listener | started but opened no port |
| `registry1.dso.mil/ironbank/opensource/rabbitmq:latest` | exited | exited during start-up: exited |
| `registry1.dso.mil/ironbank/opensource/wordpress/wordpress:latest` | exited | Iron Bank WordPress without Debian Apache |
| `registry1.dso.mil/ironbank/radiantone/zookeeper:latest` | exited, no_tls_handshake | vendor start script fails |
| `registry1.dso.mil/ironbank/rapidfort-bigbang-pilot/gitea:latest` | no_tls_handshake | started but no TLS handshake on the expected port |
| `registry1.dso.mil/ironbank/rapidfort-bigbang-pilot/postgresql:16.16-6057055` | exited | image missing a shared library (broken image) |
| `registry1.dso.mil/ironbank/rapidfort/keycloak:latest` | exited | vendor Keycloak build whose entrypoint already runs start |
| `registry1.dso.mil/ironbank/sentar/codevalor/nginx:latest` | exited | vendor nginx needs its own key passphrase file |
| `registry1.dso.mil/ironbank/sentar/missionvalor/nginx:latest` | exited | vendor nginx needs its own key passphrase file |
| `zookeeper:latest` | no_tls_handshake | started but no TLS handshake on the expected port |
