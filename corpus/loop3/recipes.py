"""TLS-enabled condition (C2-tls) for loop 3: the smallest documented change that makes a server speak TLS.

A recipe is chosen by (product, packaging convention). The convention comes from the image's own start-up
configuration (entrypoint/cmd), read from the registry without pulling, or from its source when that is
unambiguous: Docker official = upstream, Bitnami = bitnami, Chainguard = chainguard. Iron Bank images follow
one of these or are vendor-specific ("other"). A product/convention pair with no documented recipe gets
None, and is reported as "no documented TLS recipe" rather than guessed.

Every recipe only adds a certificate (lab CA, P-256 key, from corpus/assets via harness.run_corpus.ensure_certs),
the minimum settings the image needs to start (a throwaway password), and the documented switch that turns TLS
on. No recipe sets a key-exchange group list: what the server then negotiates is what the paper measures.
Recipes are checked with a classical-only handshake before the C2 run list is frozen; the post-quantum probe
runs only after that freeze.
"""
from __future__ import annotations

COND = "C2-tls"
C = "-v {CERTS}:/certs:ro"
PW = "pqcr-lab-only"

# Postgres refuses a world-readable key: copy it to a private file first (as the image's own user).
_PG_KEY = "cp /certs/s.key /tmp/k && chmod 600 /tmp/k && { [ $(id -u) != 0 ] || chown postgres /tmp/k; }"

UPSTREAM: dict[str, str] = {
    "postgres": f'{C} -e POSTGRES_PASSWORD={PW} --entrypoint sh -- -c "{_PG_KEY} && exec docker-entrypoint.sh '
                f'postgres -c ssl=on -c ssl_cert_file=/certs/s.crt -c ssl_key_file=/tmp/k"',
    "mysql": f"{C} -e MYSQL_ROOT_PASSWORD={PW} -- --ssl-cert=/certs/s.crt --ssl-key=/certs/s.key",
    "mariadb": f"{C} -e MARIADB_ROOT_PASSWORD={PW} -- --ssl-cert=/certs/s.crt --ssl-key=/certs/s.key",
    "percona": f"{C} -e MYSQL_ROOT_PASSWORD={PW} -- --ssl-cert=/certs/s.crt --ssl-key=/certs/s.key",
    "redis": f"{C} -- redis-server --port 0 --tls-port 6379 --tls-cert-file /certs/s.crt "
             "--tls-key-file /certs/s.key --tls-auth-clients no",
    "valkey": f"{C} -- valkey-server --port 0 --tls-port 6379 --tls-cert-file /certs/s.crt "
              "--tls-key-file /certs/s.key --tls-auth-clients no",
    "mongo": f"{C} --memory 1g -- mongod --bind_ip_all --tlsMode requireTLS --tlsCertificateKeyFile /certs/s.pem --tlsCAFile /certs/s.crt",
    "memcached": f"{C} -- memcached -Z -o ssl_chain_cert=/certs/s.crt,ssl_key=/certs/s.key",
    "nginx": f"{C} -v {{CERTS}}/nginx-tls.conf:/etc/nginx/conf.d/tls.conf:ro",
    "httpd": f'{C} --entrypoint sh -- -c "echo Include /certs/httpd-tls.conf >> /usr/local/apache2/conf/httpd.conf'
             ' && exec httpd-foreground"',
    "haproxy": f"{C} -v {{CERTS}}/haproxy.cfg:/usr/local/etc/haproxy/haproxy.cfg:ro",
    "tomcat": f"{C} --memory 1g -v {{CERTS}}/tomcat-server.xml:/usr/local/tomcat/conf/server.xml:ro",
    "tomee": f"{C} --memory 1g -v {{CERTS}}/tomcat-server.xml:/usr/local/tomee/conf/server.xml:ro",
    "rabbitmq": f"{C} --memory 1g -v {{CERTS}}/rabbitmq-tls.conf:/etc/rabbitmq/conf.d/90-tls.conf:ro",
    "vault": f"{C} --cap-add IPC_LOCK -e SKIP_SETCAP=true -v {{CERTS}}/vault-tls.json:/vault/config/tls.json:ro -- server",
    "consul": f"{C} -- agent -dev -client 0.0.0.0 -hcl 'tls {{ defaults {{ cert_file = \"/certs/s.crt\" "
              "key_file = \"/certs/s.key\" } } ports { https = 8443 grpc = -1 grpc_tls = 8503 }'",
    "keycloak": f"{C} --memory 1g -- start-dev --https-certificate-file=/certs/s.crt "
                "--https-certificate-key-file=/certs/s.key",
    "grafana": f"{C} -e GF_SERVER_PROTOCOL=https -e GF_SERVER_CERT_FILE=/certs/s.crt -e GF_SERVER_CERT_KEY=/certs/s.key",
    "elasticsearch": f"{C} --memory 2g -e discovery.type=single-node -e ES_JAVA_OPTS=-Xmx512m -e ELASTIC_PASSWORD={PW}",
    "zookeeper": f'{C} -e ALLOW_ANONYMOUS_LOGIN=yes -e "ZOO_CFG_EXTRA=secureClientPort=8443 serverCnxnFactory='
                 'org.apache.zookeeper.server.NettyServerCnxnFactory ssl.keyStore.location=/certs/s.p12 '
                 'ssl.keyStore.password=changeit ssl.keyStore.type=PKCS12 ssl.trustStore.location=/certs/s.p12 '
                 'ssl.trustStore.password=changeit ssl.trustStore.type=PKCS12 ssl.clientAuth=none"',
    "neo4j": f"{C} --memory 1g -e NEO4J_AUTH=none -e NEO4J_server_https_enabled=true "
             "-e NEO4J_dbms_ssl_policy_https_enabled=true -e NEO4J_dbms_ssl_policy_https_base__directory=/certs "
             "-e NEO4J_dbms_ssl_policy_https_private__key=s.key -e NEO4J_dbms_ssl_policy_https_public__certificate=s.crt "
             "-e NEO4J_dbms_ssl_policy_https_client__auth=NONE",
    "nats": f"{C} -v {{CERTS}}/nats-tls.conf:/tls.conf:ro -- -c /tls.conf",
    "registry": f"{C} -e REGISTRY_HTTP_TLS_CERTIFICATE=/certs/s.crt -e REGISTRY_HTTP_TLS_KEY=/certs/s.key",
    "influxdb": f"{C} -e INFLUXD_TLS_CERT=/certs/s.crt -e INFLUXD_TLS_KEY=/certs/s.key",
    "solr": f"{C} --memory 1g -e SOLR_SSL_ENABLED=true -e SOLR_SSL_KEY_STORE=/certs/s.p12 "
            "-e SOLR_SSL_KEY_STORE_PASSWORD=changeit -e SOLR_SSL_KEY_STORE_TYPE=PKCS12 -e SOLR_SSL_TRUST_STORE=/certs/s.p12 "
            "-e SOLR_SSL_TRUST_STORE_PASSWORD=changeit -e SOLR_SSL_TRUST_STORE_TYPE=PKCS12 "
            "-e SOLR_SSL_NEED_CLIENT_AUTH=false -e SOLR_SSL_WANT_CLIENT_AUTH=false",
    "jetty": f"{C} -- --module=ssl,https jetty.sslContext.keyStorePath=/certs/s.p12 "
             "jetty.sslContext.keyStorePassword=changeit jetty.sslContext.keyStoreType=PKCS12",
    "jenkins": f"{C} --memory 1g -- --httpsPort=8443 --httpsKeyStore=/certs/s.p12 --httpsKeyStorePassword=changeit",
    "etcd": f"{C} -- etcd --listen-client-urls https://0.0.0.0:2379 --advertise-client-urls https://target:2379 "
            "--cert-file /certs/s.crt --key-file /certs/s.key --data-dir /tmp/etcd",
    "minio": f'{C} --entrypoint sh -- -c "mkdir -p /tmp/m/certs && cp /certs/s.crt /tmp/m/certs/public.crt && '
             'cp /certs/s.key /tmp/m/certs/private.key && exec minio server /tmp/data --certs-dir /tmp/m/certs"',
    "mosquitto": f"{C} -v {{CERTS}}/mosquitto-tls.conf:/mosquitto/config/mosquitto.conf:ro",
    "caddy": f"{C} -v {{CERTS}}/Caddyfile:/etc/caddy/Caddyfile:ro",
    "couchdb": f'{C} -e COUCHDB_USER=admin -e COUCHDB_PASSWORD={PW} --entrypoint sh -- -c '
               '"cp /certs/couchdb-tls.ini /opt/couchdb/etc/local.d/90-tls.ini && exec /docker-entrypoint.sh '
               '/opt/couchdb/bin/couchdb"',
    "traefik": f"{C} -- --entrypoints.websecure.address=:8443 --providers.file.filename=/certs/traefik-tls.yaml "
               "--api.insecure=false",
}

_APACHE_DEBIAN = (f'{C} --entrypoint sh -- -c "a2enmod ssl >/dev/null && a2ensite default-ssl >/dev/null && '
                  "sed -i 's#/etc/ssl/certs/ssl-cert-snakeoil.pem#/certs/s.crt#; s#/etc/ssl/private/ssl-cert-snakeoil.key#/certs/s.key#' "
                  '/etc/apache2/sites-available/default-ssl.conf && exec apache2-foreground"')
for _p in ("wordpress", "nextcloud", "joomla", "drupal", "matomo", "phpmyadmin", "mediawiki", "owncloud"):
    UPSTREAM[_p] = _APACHE_DEBIAN
UPSTREAM["cassandra"] = (f"{C} --memory 2g -e MAX_HEAP_SIZE=512M -e HEAP_NEWSIZE=128M --entrypoint sh -- -c "
                         "\"sed -i '/^client_encryption_options:/,/^[a-z]/{s/^  enabled: false/  enabled: true/; "
                         "/^  #* *keystore_password:/d; s#^  keystore: .*#  keystore: /certs/s.p12\\n  keystore_password: changeit\\n  store_type: PKCS12#}' /etc/cassandra/cassandra.yaml && "
                         "exec docker-entrypoint.sh cassandra -f\"")
UPSTREAM["gitea"] = (f"{C} -e GITEA__server__PROTOCOL=https -e GITEA__server__HTTP_PORT=3443 "
                     "-e GITEA__server__CERT_FILE=/certs/s.crt -e GITEA__server__KEY_FILE=/certs/s.key")
UPSTREAM["kong"] = (f"{C} -e KONG_DATABASE=off -e KONG_SSL_CERT=/certs/s.crt -e KONG_SSL_CERT_KEY=/certs/s.key "
                    "-e \"KONG_PROXY_LISTEN=0.0.0.0:8443 ssl\"")

# TLS-terminating proxies: a web app behind one gets the proxy's key exchange, so the proxies are measured themselves.
# Istio's proxyv2 starts pilot-agent, which needs a control plane: run its Envoy on a static config instead.
UPSTREAM["envoy"] = (f"{C} --entrypoint /usr/local/bin/envoy -- -c /certs/envoy-tls.yaml")
# Ingress controllers need a Kubernetes API: run the nginx binary they ship on a whole standalone config.
UPSTREAM["ingress-nginx"] = (f"{C} --entrypoint nginx -- -c /certs/nginx-standalone.conf -g 'daemon off;'")
UPSTREAM["oauth2-proxy"] = (f"{C} -- --https-address=0.0.0.0:8443 --http-address= --tls-cert-file=/certs/s.crt "
                            "--tls-key-file=/certs/s.key --upstream=static://200 --email-domain=* --client-id=lab "
                            "--client-secret=lab --cookie-secret=0123456789abcdef0123456789abcdef")

# Bitnami images take documented environment variables (see each image's README on GitHub bitnami/containers).
BITNAMI: dict[str, str] = {
    # The key must be 0600 and the cert mount is read-only: copy it first, then the image's own entrypoint and run script.
    "postgres": f'{C} -e POSTGRESQL_PASSWORD={PW} -e POSTGRESQL_ENABLE_TLS=yes '
                f'-e POSTGRESQL_TLS_CERT_FILE=/certs/s.crt -e POSTGRESQL_TLS_KEY_FILE=/tmp/k --entrypoint sh -- -c '
                '"cp /certs/s.key /tmp/k && chmod 600 /tmp/k && exec /opt/bitnami/scripts/postgresql/entrypoint.sh '
                '/opt/bitnami/scripts/postgresql/run.sh"',
    "redis": f"{C} -e ALLOW_EMPTY_PASSWORD=yes -e REDIS_TLS_ENABLED=yes -e REDIS_TLS_PORT_NUMBER=6379 -e REDIS_TLS_PORT=6379 -e REDIS_PORT_NUMBER=0 "
             "-e REDIS_TLS_CERT_FILE=/certs/s.crt -e REDIS_TLS_KEY_FILE=/certs/s.key -e REDIS_TLS_CA_FILE=/certs/s.crt "
             "-e REDIS_TLS_AUTH_CLIENTS=no",
    "valkey": f"{C} -e ALLOW_EMPTY_PASSWORD=yes -e VALKEY_TLS_ENABLED=yes -e VALKEY_TLS_PORT_NUMBER=6379 -e VALKEY_PORT_NUMBER=0 "
              "-e VALKEY_TLS_CERT_FILE=/certs/s.crt -e VALKEY_TLS_KEY_FILE=/certs/s.key -e VALKEY_TLS_CA_FILE=/certs/s.crt "
              "-e VALKEY_TLS_AUTH_CLIENTS=no",
    "mongo": f'{C} --memory 1g -e ALLOW_EMPTY_PASSWORD=yes '
             '-e "MONGODB_EXTRA_FLAGS=--tlsMode=requireTLS --tlsCertificateKeyFile=/certs/s.pem --tlsCAFile=/certs/s.crt"',
    "mariadb": f"{C} -e ALLOW_EMPTY_PASSWORD=yes -e MARIADB_ENABLE_TLS=yes -e MARIADB_TLS_CERT_FILE=/certs/s.crt "
               "-e MARIADB_TLS_KEY_FILE=/certs/s.key -e MARIADB_TLS_CA_FILE=/certs/s.crt",
    "mysql": f"{C} -e ALLOW_EMPTY_PASSWORD=yes -e MYSQL_ENABLE_TLS=yes -e MYSQL_TLS_CERT_FILE=/certs/s.crt "
             "-e MYSQL_TLS_KEY_FILE=/certs/s.key -e MYSQL_TLS_CA_FILE=/certs/s.crt",
    "memcached": f'{C} -e "MEMCACHED_EXTRA_FLAGS=-Z -o ssl_chain_cert=/certs/s.crt,ssl_key=/certs/s.key"',
    "nginx": f"{C} -v {{CERTS}}/nginx-tls.conf:/opt/bitnami/nginx/conf/server_blocks/tls.conf:ro",
    "rabbitmq": f"{C} --memory 1g -e RABBITMQ_PASSWORD={PW} -e RABBITMQ_SSL_CERTFILE=/certs/s.crt "
                "-e RABBITMQ_SSL_KEYFILE=/certs/s.key -e RABBITMQ_SSL_CACERTFILE=/certs/s.crt -e RABBITMQ_SSL_VERIFY=verify_none",
    "grafana": UPSTREAM["grafana"],
    "haproxy": f"{C} -v {{CERTS}}/haproxy.cfg:/bitnami/haproxy/conf/haproxy.cfg:ro",
    "etcd": f"{C} -e ALLOW_NONE_AUTHENTICATION=yes -e ETCD_LISTEN_CLIENT_URLS=https://0.0.0.0:2379 "
            "-e ETCD_ADVERTISE_CLIENT_URLS=https://target:2379 -e ETCD_CERT_FILE=/certs/s.crt -e ETCD_KEY_FILE=/certs/s.key",
    "influxdb": f"{C} -e INFLUXDB_HTTP_HTTPS_ENABLED=true -e INFLUXDB_HTTP_HTTPS_CERTIFICATE=/certs/s.crt "
                "-e INFLUXDB_HTTP_HTTPS_PRIVATE_KEY=/certs/s.key -e INFLUXDB_ADMIN_USER_PASSWORD=" + PW,
    "openldap": f"{C} -e LDAP_ADMIN_PASSWORD={PW} -e LDAP_ENABLE_TLS=yes -e LDAP_TLS_CERT_FILE=/certs/s.crt "
                "-e LDAP_TLS_KEY_FILE=/certs/s.key -e LDAP_TLS_CA_FILE=/certs/s.crt",
    "minio": f"{C} -e MINIO_ROOT_USER=admin -e MINIO_ROOT_PASSWORD={PW} -e MINIO_SCHEME=https "
             "-v {CERTS}/s.crt:/certs/public.crt:ro -v {CERTS}/s.key:/certs/private.key:ro",
}

CHAINGUARD: dict[str, str] = {
    "redis": f"{C} -- --port 0 --tls-port 6379 --tls-cert-file /certs/s.crt --tls-key-file /certs/s.key --tls-auth-clients no",
    "valkey": f"{C} -- --port 0 --tls-port 6379 --tls-cert-file /certs/s.crt --tls-key-file /certs/s.key --tls-auth-clients no",
    "nginx": UPSTREAM["nginx"],
    "postgres": UPSTREAM["postgres"],
    "mariadb": UPSTREAM["mariadb"],
    "mongo": f"{C} --memory 1g -- --bind_ip_all --tlsMode requireTLS --tlsCertificateKeyFile /certs/s.pem --tlsCAFile /certs/s.crt",
    "memcached": f"{C} -- -Z -o ssl_chain_cert=/certs/s.crt,ssl_key=/certs/s.key",
    "haproxy": UPSTREAM["haproxy"],
    "tomcat": UPSTREAM["tomcat"],
}

# The image's entrypoint (or, with no entrypoint, its command) is the server binary itself: pass flags only.
# With no entrypoint, a full command line replaces the image's command, so the upstream recipe applies.
BINARIES = {"mongod": "mongo", "etcd": "etcd", "nats-server": "nats", "memcached": "memcached",
            "redis-server": "redis", "valkey-server": "valkey", "kc.sh": "keycloak", "rethinkdb": "rethinkdb", "coredns": "coredns"}
BINARY: dict[str, str] = {
    "mongo": CHAINGUARD["mongo"],
    "memcached": CHAINGUARD["memcached"],
    "redis": CHAINGUARD["redis"],
    "valkey": CHAINGUARD["valkey"],
    "etcd": f"{C} -- --listen-client-urls https://0.0.0.0:2379 --advertise-client-urls https://target:2379 "
            "--cert-file /certs/s.crt --key-file /certs/s.key --data-dir /tmp/etcd",
    "nats": f"{C} -v {{CERTS}}/nats-tls.conf:/tls.conf:ro -- -c /tls.conf",
    "keycloak": f"{C} --memory 1g -- start-dev --https-certificate-file=/certs/s.crt "
                "--https-certificate-key-file=/certs/s.key",
    "rethinkdb": f"{C} -- rethinkdb --bind all --http-tls-key /certs/s.key --http-tls-cert /certs/s.crt",
    "coredns": f"{C} -- -conf /certs/Corefile",
}
# Recipes made only of settings or mounted config files that the server itself reads: packaging does not matter.
ANY_PACKAGING = {"grafana", "registry", "neo4j", "solr", "influxdb", "elasticsearch", "zookeeper",
                 "gitea", "kong", "traefik", "envoy", "ingress-nginx", "oauth2-proxy"}

TABLES = {"upstream": UPSTREAM, "bitnami": BITNAMI, "chainguard": CHAINGUARD, "binary": BINARY}


def convention(image: str, stratum: str, config: dict | None) -> str:
    ep = " ".join((config or {}).get("Entrypoint") or []) + " " + " ".join((config or {}).get("Cmd") or [])
    if "/opt/bitnami/" in ep or image.startswith(("bitnamilegacy/", "bitnamisecure/", "bitnami/")):
        return "bitnami"
    if image.startswith("cgr.dev/") or stratum == "S4":
        return "chainguard"
    first = ((config or {}).get("Entrypoint") or [None])[0]
    if first and first.rsplit("/", 1)[-1] in BINARIES:
        return "binary"
    if not (config or {}).get("Entrypoint"):
        cmd0 = ((config or {}).get("Cmd") or [None])[0]
        if cmd0 and cmd0.rsplit("/", 1)[-1] in BINARIES:
            return "upstream"   # the recipe's full command line replaces the image's command
    if stratum == "S1" or "docker-entrypoint.sh" in ep and "/opt/" not in ep:
        return "upstream"
    if config and not ep.strip():
        return "upstream"   # no entrypoint: the image's command line is the server binary's (Iron Bank rebuilds)
    return "other"


def recipe(software: str, conv: str) -> tuple[str, str] | None:
    args = TABLES.get(conv, {}).get(software)
    if not args and software in ANY_PACKAGING:
        args = UPSTREAM.get(software)
    return (args, COND) if args else None


SERVER_FAMILIES = {"web", "database", "messaging", "directory", "dns", "mail", "iot", "vpn"}


def _config_of(raw) -> dict | None:
    if not raw:
        return None
    if "config" in raw:
        return raw["config"]
    for v in raw.values():   # an index: one config per platform; packaging is the same across them
        if isinstance(v, dict) and "config" in v:
            return v["config"]
    return None


def build_c2(corpus_csv, configs_jsonl, families: dict[str, str]):
    """C2 rows for the server products of a frozen C0 run list, plus a report of images with no recipe."""
    import csv
    import json
    cfg = {}
    if configs_jsonl:
        for line in open(configs_jsonl):
            if line.strip():
                r = json.loads(line)
                cfg[r["image"]] = _config_of(r.get("image_config"))
    rows, report = [], []
    for r in csv.DictReader(open(corpus_csv, newline="")):
        if families.get(r["software"]) not in SERVER_FAMILIES:
            continue
        conv = convention(r["image"], r["stratum"], cfg.get(r["image"]))
        got = recipe(r["software"], conv)
        if not got and base_server(r["software"]):
            got = recipe(base_server(r["software"]), conv)
        if not got:
            report.append({"image": r["image"], "software": r["software"], "convention": conv,
                           "reason": "no documented TLS recipe for this packaging"})
            continue
        rows.append({**r, "condition": got[1], "run_args": got[0],
                     "notes": f"loop 3 C2-tls; convention={conv}"})
    return rows, report


# Waves 2-5 name products the way their publishers do (redis8, edb-postgres-advanced-17, vault-enterprise-fips).
# Fixed before validation: a product maps to the base server named by its LAST name part that has a recipe, unless
# any part marks a tool, operator, helper or a different product that merely mentions the server.
_ALIAS = {"postgresql": "postgres", "mongodb": "mongo", "pg": "postgres"}
_NOT_SERVER = {"operator", "init", "agent", "plugin", "adapter", "exporter", "sidecar", "controller", "cli", "client",
               "backup", "migrate", "migration", "webhook", "ops", "manager", "sentinel", "metrics", "tools", "tool",
               "base", "chart", "dump", "reaper", "template", "provisioner", "upgrader", "console", "box", "k6",
               "alloy", "auth", "schema", "fdw", "jdbc", "logstash", "fluentd", "mcp", "gremlin", "zabbix", "nifi",
               "proxy", "bootstrap", "setup", "job", "test", "tests", "ui", "admin", "logs", "loader", "importer"}


_PROXIES = {"proxyv2": "envoy", "istio-proxyv2": "envoy", "envoy": "envoy", "ingress-nginx": "ingress-nginx",
            "nginx-ingress": "ingress-nginx", "oauth2-proxy": "oauth2-proxy"}


def base_server(software: str) -> str | None:
    import re
    stem = re.sub(r"[-_]?\d+(\.\d+)*x?$", "", software.lower())
    for name in (software.lower(), stem):
        if name in _PROXIES:
            return _PROXIES[name]
    keys = set(UPSTREAM) | set(BITNAMI) | set(CHAINGUARD) | set(BINARY)
    raw = [t for t in re.split(r"[-_.]", software.lower()) if t]
    parts = [re.sub(r"\d+(\.\d+)*x?$", "", t) for t in raw]
    if any(t in _NOT_SERVER for t in raw + parts):
        return None
    hits = [_ALIAS.get(t, t) for t in parts if _ALIAS.get(t, t) in keys]
    return hits[-1] if hits else None




# M9 stays outside the original dispatch tables so the eligible draw is unchanged.
def m9_metrics(family, ref):
    bitnami = "bitnami" in ref
    # https://prometheus.io/docs/alerting/latest/https/
    # https://github.com/prometheus/pushgateway#tls-and-basic-authentication
    if family in ("alertmanager", "pushgateway"):
        entry = f" --entrypoint {family}" if bitnami else ""
        config = " --config.file=/certs/m9-alert.yml --storage.path=/tmp/data" if family == "alertmanager" else ""
        return C + entry + " -- --web.config.file=/certs/m9-web.yml" + config
    # https://thanos.io/tip/components/query.md/
    if family == "thanos":
        return C + (" --entrypoint thanos" if bitnami else "") + " -- query --http.config=/certs/m9-web.yml"
    # https://docs.victoriametrics.com/victoriametrics/ and https://docs.victoriametrics.com/vmalert.html
    if family == "victoriametrics":
        prefix = " --entrypoint vmalert -- -datasource.url=http://127.0.0.1:8428 -notifier.blackhole" if "vmalert" in ref else " -- -storageDataPath=/tmp/data"
        return C + prefix + " -tls -tlsCertFile=/certs/s.crt -tlsKeyFile=/certs/s.key"
    # https://grafana.com/docs/loki/latest/configure/
    # https://grafana.com/docs/mimir/latest/configure/configuration-parameters/
    # https://grafana.com/docs/tempo/latest/configuration/network/tls/
    if family in ("mimir", "loki", "tempo"):
        if family == "tempo":
            return C + " -- -config.file=/certs/m9-tempo.yml"
        cfg = " -config.file=/etc/loki/local-config.yaml" if family == "loki" else ""
        if family == "loki" and ref.startswith("registry1."):
            cfg = " -config.file=/certs/m9-loki.yaml"
        return C + " -w /tmp --" + cfg + " -server.http-tls-cert-path=/certs/s.crt -server.http-tls-key-path=/certs/s.key"




def m9_db(family, ref):
    if family == "arangodb":
        # https://docs.arango.ai/arangodb/stable/components/arangodb-server/options/
        flags = "--server.endpoint ssl://0.0.0.0:8529 --ssl.keyfile /certs/s.pem"
        if "bitnami" in ref:
            return f"{C} --entrypoint arangod -- --database.directory /tmp/m9 --server.authentication false {flags}"
        return f"{C} -e ARANGO_ROOT_PASSWORD={PW} -- arangod {flags}"
    if family == "rethinkdb":
        # https://rethinkdb.com/docs/config-file/ (admin HTTPS, 8080)
        return (f"{C} --entrypoint rethinkdb -- --bind all --http-tls-key /certs/s.key "
                "--http-tls-cert /certs/s.crt")
    if family == "scylladb":
        # https://docs.scylladb.com/manual/stable/operating-scylla/security/client-node-encryption.html
        return (f"{C} --memory 1536m --entrypoint scylla -- --options-file /certs/m9-scylla.yaml "
                "--developer-mode 1 --overprovisioned --smp 1 --memory 450M")
    if family == "couchbase":
        # https://docs.couchbase.com/server/current/manage/manage-security/manage-console-access.html
        return C  # Built-in HTTPS console on 18091, node-generated certificate.
    if family == "cockroachdb":
        # https://www.cockroachlabs.com/docs/stable/create-security-certificates-custom-ca
        # Use Cockroach's own lab CA and node identity for the DB Console (8080).
        return ("--entrypoint sh -- -ec 'cd /tmp && mkdir certs && "
                "cockroach cert create-ca --certs-dir=certs --ca-key=ca.key && "
                "cockroach cert create-node localhost 127.0.0.1 --certs-dir=certs --ca-key=ca.key && "
                "exec cockroach start-single-node --certs-dir=certs --advertise-addr=localhost "
                "--http-addr=0.0.0.0:8080 --store=type=mem,size=640MiB'")
    if family == "questdb":
        # https://questdb.com/docs/configuration/tls/ (Enterprise only, verify edition with P3)
        return (f"{C} -e QDB_TLS_ENABLED=true -e QDB_TLS_CERT_PATH=/certs/s.crt "
                "-e QDB_TLS_PRIVATE_KEY_PATH=/certs/s.key")
    if family == "surrealdb":
        # https://surrealdb.com/docs/reference/server/environment-variables
        return C + (" --entrypoint surreal" if ref.startswith("registry1.") else "") + " -- start --bind 0.0.0.0:8000 --web-crt /certs/s.crt --web-key /certs/s.key memory"
    if family == "zabbix":
        # https://www.zabbix.com/documentation/8.0/en/manual/concepts/proxy/proxy_params
        # Passive proxy. Certificate authentication can require a client certificate.
        return (f"{C} -v {{CERTS}}:/var/lib/zabbix/enc:ro -e ZBX_PROXYMODE=1 "
                "-e ZBX_SERVER_HOST=0.0.0.0/0 -e ZBX_TLSACCEPT=cert -e ZBX_TLSCAFILE=s.crt "
                "-e ZBX_TLSCERTFILE=s.crt -e ZBX_TLSKEYFILE=s.key")
    if family == "neuvector":
        # https://open-docs.neuvector.com/next/deploying/production/details/
        return "-e CTRL_SERVER_IP=127.0.0.1"  # Manager HTTPS defaults to 8443.
    if family == "temporal":
        # https://github.com/temporalio/temporal/blob/main/config/development-sqlite.yaml
        # https://github.com/temporalio/temporal/blob/main/docker/config_template.yaml
        return f"{C} --entrypoint temporal-server -- --root / --config certs --env m9-temporal start"
    return None



def m9_services(family, ref):
    """M9 server listeners. All configs are mounted with the lab certificate."""
    if family == "postfix":
        # https://www.postfix.org/TLS_README.html#server_enable (wrapper mode per service)
        # https://www.postfix.org/postconf.1.html
        return (f'{C} --user 0 --entrypoint sh -- -ec "postconf -e myhostname=target.lab inet_interfaces=all '
                'smtpd_tls_cert_file=/certs/s.crt smtpd_tls_key_file=/certs/s.key && '
                "postconf -M '465/inet=465 inet n - n - - smtpd -o smtpd_tls_wrappermode=yes "
                "-o smtpd_tls_security_level=encrypt' && exec postfix start-fg\"")
    if family == "exim":
        # https://www.exim.org/exim-html-current/doc/html/spec_html/ch-starting_the_daemon_and_the_use_of_network_interfaces.html
        return f"{C} --user 0 --entrypoint sh -- -ec 'exec $(command -v exim || command -v exim4) -C /certs/exim.conf -bdf'"
    if family == "apisix":
        # https://apisix.apache.org/docs/apisix/deployment-modes/#standalone
        # https://apisix.apache.org/docs/apisix/FAQ/ (fallback_sni)
        return C + (" --user 0" if "bitnami" in ref or "dcs-apisix" in ref else "") + " --entrypoint sh -- /certs/m9-apisix.sh"
    if family == "fluent":
        # https://docs.fluentbit.io/manual/administration/transport-security
        binary = "fluent-bit" if "bitnamilegacy/" in ref else "/fluent-bit/bin/fluent-bit"
        return f"{C} --entrypoint {binary} -- -c /certs/m9-bit.conf"
    if family == "fluentd":
        # https://docs.fluentd.org/configuration/transport-section
        return f"{C} --entrypoint fluentd -- -c /certs/m9-fluentd.conf"
    if family == "vector":
        # https://vector.dev/docs/reference/configuration/sources/http_server/
        return f"{C} -- --config /certs/m9-vector.yaml"
    if family == "dex":
        # https://github.com/dexidp/dex/blob/master/examples/config-dev.yaml
        return f"{C} --entrypoint dex -- serve /certs/m9-dex.yaml"
    if family == "opentelemetry":
        # https://opentelemetry.io/docs/collector/configuration/
        return f"{C} -- --config=/certs/m9-otel.yaml"
    if family == "jaeger":
        if "jaeger-query" in ref:
            # https://www.jaegertracing.io/docs/1.76/deployment/cli/
            return (f"{C} -e SPAN_STORAGE_TYPE=memory -- "
                    "--query.http.tls.enabled --query.http.tls.cert=/certs/s.crt --query.http.tls.key=/certs/s.key")
        # https://github.com/jaegertracing/jaeger/blob/main/cmd/jaeger/config.yaml
        # Jaeger v2 uses the OpenTelemetry Collector OTLP receiver.
        return f"{C} -- --config=/certs/m9-jaeger.yaml"
    return None




def m9_java(family, ref):
    """M9 broker and JVM recipes. Packaging-specific paths are checked at P3."""
    import shlex

    def shell(cmd):
        return f"{C} --entrypoint sh -- -ec " + shlex.quote(cmd)

    if family == "zookeeper":
        # https://zookeeper.apache.org/doc/current/zookeeperAdmin.html#sc_configuration
        # https://github.com/bitnami/containers/blob/main/bitnami/zookeeper/README.md
        if "bitnami" in ref:
            return (f"{C} -e ALLOW_ANONYMOUS_LOGIN=yes -e ZOO_TLS_CLIENT_ENABLE=yes "
                    "-e ZOO_TLS_CLIENT_KEYSTORE_TYPE=PKCS12 -e ZOO_TLS_CLIENT_TRUSTSTORE_TYPE=PKCS12 "
                    "-e ZOO_TLS_PORT_NUMBER=8443 -e ZOO_TLS_CLIENT_KEYSTORE_FILE=/certs/s.p12 "
                    "-e ZOO_TLS_CLIENT_KEYSTORE_PASSWORD=changeit -e ZOO_TLS_CLIENT_TRUSTSTORE_FILE=/certs/m9-trust.p12 "
                    "-e ZOO_TLS_CLIENT_TRUSTSTORE_PASSWORD=changeit -e ZOO_TLS_CLIENT_AUTH=none")
        if "/debian/zookeeper:" in ref:
            return "-e ZOO_DATA_DIR=/tmp/zkdata -e ZOO_DATA_LOG_DIR=/tmp/zklog " + UPSTREAM["zookeeper"].replace("ssl.trustStore.location=/certs/s.p12", "ssl.trustStore.location=/certs/m9-trust.p12")
        return UPSTREAM["zookeeper"].replace("ssl.trustStore.location=/certs/s.p12",
                                             "ssl.trustStore.location=/certs/m9-trust.p12")
    if family == "kafka":
        # https://kafka.apache.org/40/configuration/broker-configs/
        # https://kafka.apache.org/39/operations/kraft/
        base = "/opt/bitnami/kafka" if "bitnami" in ref else "/opt/kafka"
        return ("--memory 2g -e 'KAFKA_HEAP_OPTS=-Xms128m -Xmx512m' " if ref.startswith("registry1.") else "") + shell('cd "${KAFKA_HOME:-' + base + '}" && '
                     'bin/kafka-storage.sh format -t "$(bin/kafka-storage.sh random-uuid)" '
                     '-c /certs/m9-kafka.properties && exec bin/kafka-server-start.sh /certs/m9-kafka.properties')
    if family == "pulsar":
        # https://pulsar.apache.org/docs/next/security-tls-transport/
        if ref.startswith("registry1."):
            return "--memory 3g -e 'PULSAR_MEM=-Xms128m -Xmx512m -XX:MaxDirectMemorySize=256m' -e 'JAVA_TOOL_OPTIONS=-XX:ActiveProcessorCount=2' " + shell("cd /pulsar && printf '\nwebServicePortTls=8443\ntlsCertificateFilePath=/certs/s.crt\ntlsKeyFilePath=/certs/s.key\n' >> conf/standalone.conf && exec bin/pulsar standalone --no-functions-worker")
        return "--memory 2g -e 'PULSAR_MEM=-Xms256m -Xmx768m -XX:MaxDirectMemorySize=512m' " + shell("cd /pulsar && printf '\\nwebServicePortTls=8443\\ntlsCertificateFilePath=/certs/s.crt"
                     "\\ntlsKeyFilePath=/certs/s.key\\ntlsTrustCertsFilePath=/certs/s.crt\\n' "
                     ">> conf/standalone.conf && exec bin/pulsar standalone --no-functions-worker")
    if family == "activemq":
        # https://artemis.apache.org/components/artemis/documentation/latest/configuring-transports.html
        # https://artemis.apache.org/components/artemis/documentation/latest/docker.html
        if "artemis" in ref:
            return f"{C} -v {{CERTS}}/m9-artemis.xml:/var/lib/artemis-instance/etc-override/broker.xml:ro"
        # https://activemq.apache.org/components/classic/documentation/how-do-i-use-ssl
        if ref.startswith("registry1."):
            return shell("exec /apache-activemq/bin/activemq console xbean:file:/certs/m9-activemq.xml")
        return shell('exec "${ACTIVEMQ_HOME:-/opt/apache-activemq}/bin/activemq" console xbean:file:/certs/m9-activemq.xml')
    if family == "wildfly":
        # https://docs.wildfly.org/26/WildFly_Elytron_Security.html (applicationKS, applicationSSC)
        base = "/opt/bitnami/wildfly" if "bitnami" in ref else "/opt/jboss/wildfly"
        return shell('cd "${JBOSS_HOME:-' + base + '}" && '
                     'keytool -importkeystore -noprompt -srckeystore /certs/s.p12 -srcstoretype PKCS12 '
                     '-srcstorepass changeit -destkeystore standalone/configuration/application.keystore '
                     '-deststoretype JKS -deststorepass password -destkeypass password && '
                     'exec bin/standalone.sh -b 0.0.0.0')
    if family == "opensearch":
        # https://docs.opensearch.org/latest/install-and-configure/install-opensearch/docker/
        # https://github.com/bitnami/containers/blob/main/bitnami/opensearch/README.md
        if "bitnami" in ref:
            return (f"{C} --memory 2g -e OPENSEARCH_SECURITY_NODES_DN=CN=target -e OPENSEARCH_SECURITY_ADMIN_DN=CN=admin -e OPENSEARCH_SECURITY_ADMIN_CERT_LOCATION=/certs/s.crt -e OPENSEARCH_SECURITY_ADMIN_KEY_LOCATION=/certs/s.key -e OPENSEARCH_ENABLE_SECURITY=yes -e OPENSEARCH_ENABLE_REST_TLS=yes "
                    f"-e OPENSEARCH_PASSWORD={PW}Z9! -e OPENSEARCH_KEYSTORE_LOCATION=/certs/s.p12 "
                    "-e OPENSEARCH_TRUSTSTORE_LOCATION=/certs/m9-trust.p12 -e OPENSEARCH_KEYSTORE_PASSWORD=changeit "
                    "-e OPENSEARCH_TRUSTSTORE_PASSWORD=changeit")
        # Vendor demo security plugin generates its own lab TLS configuration.
        if "malcolm/opensearch" in ref:
            return ("--memory 2g --user 1000 --entrypoint /usr/share/opensearch/opensearch-docker-entrypoint.sh "
                    f"-e discovery.type=single-node -e 'OPENSEARCH_JAVA_OPTS=-Xms512m -Xmx512m' "
                    f"-e OPENSEARCH_INITIAL_ADMIN_PASSWORD={PW}Z9! -- opensearch")
        return f"--memory 2g -e 'OPENSEARCH_JAVA_OPTS=-Xms512m -Xmx512m' -e discovery.type=single-node -e OPENSEARCH_INITIAL_ADMIN_PASSWORD={PW}Z9!"
    if family == "emqx":
        # https://docs.emqx.com/en/emqx/latest/network/emqx-mqtt-tls.html
        return (f"{C} -e EMQX_LISTENERS__SSL__DEFAULT__SSL_OPTIONS__CERTFILE=/certs/s.crt "
                "-e EMQX_LISTENERS__SSL__DEFAULT__SSL_OPTIONS__KEYFILE=/certs/s.key")
    return None
