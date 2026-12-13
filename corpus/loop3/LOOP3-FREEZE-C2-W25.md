# Loop 3, C2-tls run lists for waves 2-5 servers and for TLS-terminating proxies: frozen

Frozen 2026-12-13 (UTC), before any post-quantum probe ran on these images. Same method as `LOOP3-FREEZE-C2.md`: one round of classical-only validation (P3); an image is in if any endpoint completed a P3 handshake. No recipe sets a key-exchange group list.
Waves 2-5 products map to a base server by the fixed rule `base_server()` in `recipes.py` (commit dc1bfaa onward, before validation). Proxies are measured themselves because an app behind a proxy gets the proxy's key exchange.

## Waves 2-5 servers

- `corpus/loop3/c2-w25.csv`: **26 images** with TLS up, of 52 validated. sha256 `ab40cf6f284c412c7827182c237e25f4d121759130faa9740305714266748922`.

| Image (no working recipe) | Status | Last start-up message |
|---|---|---|
| `bitnamilegacy/wordpress-nginx:latest` | exited | et. Set the environment variable ALLOW_EMPTY_PASSWORD=yes to allow a blank password. This is only recommended for development environments.  |
| `kong/kong-gateway:latest` | no_tls_handshake |  |
| `registry1.dso.mil/ironbank/afdco/elasticsearch-fips:8.19.13-6060814` | exited | ava:101) at org.elasticsearch.cli.Command.main(Command.java:54) at org.elasticsearch.launcher.CliToolLauncher.main(CliToolLauncher.java:65)  |
| `registry1.dso.mil/ironbank/bitnami/mysql8:latest` | exited |  ==> Setting slow_query_log option mysql 19:47:53.29 INFO ==> Setting long_query_time option mysql 19:47:53.34 INFO ==> Installing database  |
| `registry1.dso.mil/ironbank/bitnami/postgres/postgresql11:11.22.0-debian-11-r2` | exited | resql 20:30:09.03 INFO ==> Initializing PostgreSQL database... mkdir: cannot create directory ‘/bitnami/postgresql/data’: Permission denied  |
| `registry1.dso.mil/ironbank/blackduck/blackduck/blackduck-nginx:2025.7.0_ubi9.6-5054093` | no_listener | ub webserver key and certificate. Server key and/or certificate are not present and will be re-created. Attempting to get root certificate.  |
| `registry1.dso.mil/ironbank/blackduck/blackduck/blackduck-redis:2025.7.0_ubi9.6-5193534` | no_listener | ing to start filebeat version 8.18.0 (amd64), libbeat 8.18.0 [b907b0fa1e1b7400d4e222d6b6ca9d1b77c08d97 built 2025-04-09 17:09:00 +0000 UTC]  |
| `registry1.dso.mil/ironbank/confluent/zookeeper/cp-zookeeper-5.5.x:5.5.x` | no_listener | ontainerManager.java:78) at java.base/java.util.TimerThread.mainLoop(Timer.java:556) at java.base/java.util.TimerThread.run(Timer.java:506)  |
| `registry1.dso.mil/ironbank/defenseunicorns/uds/uds-registry:latest` | exited | 1; logs_tail=2026/12/13 21:40:15 ERROR Failed to load configuration error="failed validating config: \"auth.sso.issuer\" is required value"  |
| `registry1.dso.mil/ironbank/gitlab/gitlab/gitlab-container-registry:latest` | exited | exit_code=1; logs_tail=configuration error: open /etc/docker/registry/config.yml: no such file or directory  |
| `registry1.dso.mil/ironbank/grafana/grafana-enterprise:latest` | no_listener | 13.2.5 logger=plugins.registration t=2026-12-13T20:31:23.576141009Z level=info msg="Plugin registered" pluginId=mssql pluginVersion=13.0.10  |
| `registry1.dso.mil/ironbank/hashicorp/secure-secrets-management/vault-enterprise:latest` | exited | ense check failed: no autoloaded license provided and storage is not initialized. Licenses can be obtained at https://vaultproject.io/trial  |
| `registry1.dso.mil/ironbank/hashicorp/vault-enterprise-fips:1.19.26-6060742` | exited |  no 'api_addr' value specified in config or in VAULT_API_ADDR; falling back to detection if possible, but this value should be manually set  |
| `registry1.dso.mil/ironbank/hashicorp/vault-enterprise:1.16.30-6060744` | exited |  no 'api_addr' value specified in config or in VAULT_API_ADDR; falling back to detection if possible, but this value should be manually set  |
| `registry1.dso.mil/ironbank/keysight/eggplant/dai-keycloak-server:latest` | exited | exit_code=2; logs_tail=Unknown option: 'start-dev' Try 'kc.sh start --help' for more information on the available options.  |
| `registry1.dso.mil/ironbank/opensource/haproxy/haproxy20:latest` | exited | 'set-priority-offset', but got 'return'. [ALERT] 346/211954 (1) : Error(s) found in configuration file : /usr/local/etc/haproxy/haproxy.cfg  |
| `registry1.dso.mil/ironbank/opensource/mariadb/mariadb102:latest` | no_tls_handshake |  |
| `registry1.dso.mil/ironbank/opensource/mariadb/mariadb103:latest` | exited | 6-12-13 21:37:31 0 [ERROR] Unknown/unsupported storage engine: InnoDB 2026-12-13 21:37:31 0 [ERROR] Aborting Warning: Memory not freed: 520  |
| `registry1.dso.mil/ironbank/opensource/mariadb/mariadb104:latest` | no_tls_handshake |  |
| `registry1.dso.mil/ironbank/opensource/mariadb/mariadb105:latest` | no_tls_handshake |  |
| `registry1.dso.mil/ironbank/opensource/postgres/postgresql96:latest` | no_listener | irecting log output to logging collector process < 2026-12-13 20:46:58.191 UTC > HINT: Future log output will appear in directory "pg_log".  |
| `registry1.dso.mil/ironbank/opensource/seldonio/seldon-core-1.0.1/zookeeper-3.4.8:latest` | no_tls_handshake |  |
| `registry1.dso.mil/ironbank/pivotal/rabbitmq/rabbitmq38-management:latest` | exited | exit_code=1; logs_tail=touch: cannot touch '/etc/rabbitmq/rabbitmq.conf': Permission denied  |
| `registry1.dso.mil/ironbank/synopsys/blackduck/blackduck-nginx:2024.7.0_ubi9.3` | no_listener | ub webserver key and certificate. Server key and/or certificate are not present and will be re-created. Attempting to get root certificate.  |
| `registry1.dso.mil/ironbank/synopsys/blackduck/blackduck-redis:2024.7.0_ubi9.3` | error | 2F20261213%2Fus-gov-west-1%2Fs3%2Faws4_request&X-Amz-Date=20261213T210713Z&X-Amz-Expires=1200&X-Amz-SignedHeaders=host&X-Amz-Signature=82047 |
| `registry1.dso.mil/ironbank/synopsys/seeker/seeker-nginx:latest` | exited | ervice:8082" in /etc/nginx/nginx.conf:12 nginx: [emerg] host not found in upstream "seeker-server-service:8082" in /etc/nginx/nginx.conf:12  |

## Proxies (wave 1 and waves 2-5)

- `corpus/loop3/c2-proxies.csv`: **12 images** with TLS up, of 20 validated. sha256 `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`.

| Image (no working recipe) | Status | Last start-up message |
|---|---|---|
| `bitnamilegacy/envoy-gateway:latest` | error | tainer init: exec: "/usr/local/bin/envoy": stat /usr/local/bin/envoy: no such file or directory Run 'docker run --help' for more information |
| `bitnamilegacy/envoy-ratelimit:latest` | error | tainer init: exec: "/usr/local/bin/envoy": stat /usr/local/bin/envoy: no such file or directory Run 'docker run --help' for more information |
| `bitnamilegacy/envoy:latest` | error | tainer init: exec: "/usr/local/bin/envoy": stat /usr/local/bin/envoy: no such file or directory Run 'docker run --help' for more information |
| `rancher/nginx-ingress-controller:0.10.2` | exited | ve "uwsgi_temp_path" in /certs/nginx-standalone.conf:8 nginx: [emerg] unknown directive "uwsgi_temp_path" in /certs/nginx-standalone.conf:8  |
| `registry1.dso.mil/ironbank/ml-pipeline/kubeflow-1.0.2-versioned/envoy-metadata-grpc-34a6b3339934:latest` | exited | mTlsContext"},"name":"envoy.transport_sockets.tls"}}],"name":"tls","address":{"socket_address":{"port_value":8443,"address":"0.0.0.0"}}}]}}  |
| `registry1.dso.mil/ironbank/opensource/istio-1.5/proxyv2-1.5:latest` | exited | nvoy/source/server/server.cc:629] exiting Didn't find a registered implementation for name: 'envoy.filters.network.http_connection_manager'  |
| `registry1.dso.mil/ironbank/opensource/kubeflow/metadata-envoy:latest` | exited | mTlsContext"},"name":"envoy.transport_sockets.tls"}}],"name":"tls","address":{"socket_address":{"port_value":8443,"address":"0.0.0.0"}}}]}}  |
| `registry1.dso.mil/ironbank/rancher-federal/rke2/nginx-ingress-controller:latest` | exited | exit_code=133; logs_tail=rosetta error: failed to open elf at /lib64/ld-linux-x86-64.so.2  |

Recipes: `corpus/loop3/recipes.py` sha256 `241dbdf36d9b53954069ea87b54cb1311c5f8792986f60fdd56fa329001a1a1d`.
