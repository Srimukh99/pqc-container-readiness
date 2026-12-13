from corpus.loop3.recipes import convention, recipe


def test_convention_from_image_config_and_source():
    assert convention("bitnamilegacy/redis:latest@sha256:a", "S3L", None) == "bitnami"
    assert convention("registry1.dso.mil/ironbank/bitnami/postgres:16@sha256:a", "S8",
                      {"Entrypoint": ["/opt/bitnami/scripts/postgresql/entrypoint.sh"]}) == "bitnami"
    assert convention("registry1.dso.mil/ironbank/opensource/postgres/postgresql:16@sha256:a", "S8",
                      {"Entrypoint": ["docker-entrypoint.sh"], "Cmd": ["postgres"]}) == "upstream"
    assert convention("postgres:latest@sha256:a", "S1", None) == "upstream"
    assert convention("cgr.dev/chainguard/redis:latest@sha256:a", "S4", None) == "chainguard"
    assert convention("registry1.dso.mil/ironbank/blackduck/rabbitmq:1@sha256:a", "S8",
                      {"Entrypoint": ["/opt/blackduck/rabbitmq/bin/docker-entrypoint.sh"]}) == "other"


def test_recipes_turn_tls_on_with_minimum_settings():
    a, cond = recipe("postgres", "upstream")
    assert cond == "C2-tls" and "POSTGRES_PASSWORD" in a and "ssl=on" in a
    a, _ = recipe("postgres", "bitnami")
    assert "POSTGRESQL_ENABLE_TLS=yes" in a and "/certs/s.crt" in a
    a, _ = recipe("redis", "bitnami")
    assert "REDIS_TLS_ENABLED=yes" in a and "ALLOW_EMPTY_PASSWORD=yes" in a
    assert recipe("nginx", "upstream")[0].count("nginx-tls.conf") == 1


def test_unknown_combinations_are_reported_not_guessed():
    assert recipe("postgres", "other") is None
    assert recipe("no-such-product", "upstream") is None


def test_build_c2_rows_and_report(tmp_path):
    import csv, json
    from corpus.loop3.recipes import build_c2
    corpus = tmp_path / "c4.csv"
    with open(corpus, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["image", "stratum", "software", "condition", "run_args", "notes", "starttls"])
        w.writeheader()
        w.writerow({"image": "postgres:latest@sha256:a", "stratum": "S1", "software": "postgres", "condition": "C0"})
        w.writerow({"image": "registry1.dso.mil/ironbank/x/pg:1@sha256:b", "stratum": "S8", "software": "postgres", "condition": "C0"})
        w.writerow({"image": "registry1.dso.mil/ironbank/y/odd:1@sha256:c", "stratum": "S8", "software": "postgres", "condition": "C0"})
        w.writerow({"image": "todo:latest@sha256:d", "stratum": "S2", "software": "todo-app", "condition": "C0"})
    cfg = tmp_path / "cfg.jsonl"
    cfg.write_text(
        json.dumps({"image": "registry1.dso.mil/ironbank/x/pg:1@sha256:b",
                    "image_config": {"config": {"Entrypoint": ["docker-entrypoint.sh"], "Cmd": ["postgres"]}}}) + "\n" +
        json.dumps({"image": "registry1.dso.mil/ironbank/y/odd:1@sha256:c",
                    "image_config": {"linux/amd64": {"config": {"Entrypoint": ["/opt/vendor/start.sh"]}}}}) + "\n")
    rows, report = build_c2(corpus, cfg, families={"postgres": "database", "todo-app": "other"})
    assert [(r["image"][:12], r["condition"]) for r in rows] == [("postgres:lat", "C2-tls"), ("registry1.ds", "C2-tls")]
    assert report == [{"image": "registry1.dso.mil/ironbank/y/odd:1@sha256:c", "software": "postgres",
                       "convention": "other", "reason": "no documented TLS recipe for this packaging"}]


def test_binary_entrypoints_and_packaging_independent_recipes():
    assert convention("registry1.dso.mil/ironbank/x/mongodb-server:1@sha256:a", "S8", {"Entrypoint": ["mongod"]}) == "binary"
    assert convention("registry1.dso.mil/ironbank/x/etcd:1@sha256:a", "S8", {"Cmd": ["/usr/local/bin/etcd"]}) == "upstream"
    assert "--tlsMode requireTLS" in recipe("mongo", "binary")[0] and "mongod" not in recipe("mongo", "binary")[0]
    assert "--cert-file" in recipe("etcd", "binary")[0]
    assert recipe("grafana", "other") is not None          # settings only: works for any packaging


def test_second_round_recipes():
    assert convention("registry1.dso.mil/ironbank/x/coredns:1@sha256:a", "S8", {"Entrypoint": ["/coredns"]}) == "binary"
    assert "Corefile" in recipe("coredns", "binary")[0]
    for prod in ("gitea", "kong", "traefik"):
        assert recipe(prod, "other") is not None          # settings-only: any packaging
    assert "LDAP_ENABLE_TLS=yes" in recipe("openldap", "bitnami")[0]
    for prod in ("wordpress", "nextcloud", "joomla", "drupal", "matomo", "phpmyadmin", "mediawiki"):
        assert "a2enmod ssl" in recipe(prod, "upstream")[0]
    assert "client_encryption_options" in recipe("cassandra", "upstream")[0]


def test_every_shell_recipe_parses():
    import shlex, subprocess
    from corpus.loop3 import recipes as r
    for table in (r.UPSTREAM, r.BITNAMI, r.CHAINGUARD, r.BINARY):
        for name, raw in table.items():
            a = shlex.split(raw.replace("{CERTS}", "/x"))
            if "--entrypoint" in a and "-c" in a:
                script = a[a.index("-c") + 1]
                res = subprocess.run(["sh", "-n", "-c", script], capture_output=True, text=True)
                assert res.returncode == 0, (name, script, res.stderr)


def test_round3_fixes_from_validation_logs():
    from corpus.loop3 import recipes as r
    assert "POSTGRESQL_TLS_KEY_FILE=/tmp/k" in r.BITNAMI["postgres"]            # key must be 0600, mount is read-only
    for t in (r.UPSTREAM, r.CHAINGUARD, r.BINARY):
        assert "--tlsCAFile /certs/s.crt" in t["mongo"]                       # MongoDB SERVER-72839
    assert "--tlsCAFile=/certs/s.crt" in r.BITNAMI["mongo"]
    for t in (r.UPSTREAM, r.BINARY):
        assert "--data-dir /tmp/etcd" in t["etcd"]                            # image user cannot write its cwd
    assert "SKIP_SETCAP=true" in r.UPSTREAM["vault"]
    assert "grpc_tls" in r.UPSTREAM["consul"]
    assert "keystore_password: changeit" in r.UPSTREAM["cassandra"]
    assert "REDIS_TLS_PORT=6379" in r.BITNAMI["redis"]                         # older libredis.sh name
    assert "ALLOW_ANONYMOUS_LOGIN=yes" in r.UPSTREAM["zookeeper"]
    for t in (r.UPSTREAM, r.BITNAMI, r.CHAINGUARD, r.BINARY):
        assert not any("groups" in v.lower() or "curves" in v.lower() for v in t.values())


def test_vendor_product_names_map_to_base_server():
    from corpus.loop3.recipes import base_server
    assert base_server("redis8") == "redis"
    assert base_server("edb-postgres-advanced-17") == "postgres"
    assert base_server("tomcat10-openjdk17") == "tomcat"
    assert base_server("percona-server-mongodb") == "mongo"
    assert base_server("wordpress-nginx") == "nginx"
    assert base_server("vault-enterprise-fips") == "vault"
    for tool in ("elasticsearch-dump", "consul-template", "cp-schema-registry", "nifi-registry", "minio-console",
                 "nats-box", "grafana-k6", "cassandra-reaper", "mongodb-enterprise-operator", "keycloak-provisioner",
                 "blackduck-postgres-upgrader", "fluentd-elasticsearch", "zabbix-server-mysql", "etcd-manager"):
        assert base_server(tool) is None, tool


def test_tls_terminating_proxies_have_recipes():
    from corpus.loop3 import recipes as r
    assert r.base_server("proxyv2-1.8") == "envoy" and r.base_server("istio-proxyv2") == "envoy"
    assert r.base_server("ingress-nginx") == "ingress-nginx" and r.base_server("nginx-ingress") == "ingress-nginx"
    assert r.base_server("oauth2-proxy") == "oauth2-proxy"
    assert "envoy-tls.yaml" in r.UPSTREAM["envoy"]
    assert "nginx-standalone.conf" in r.UPSTREAM["ingress-nginx"]
    assert "--tls-cert-file=/certs/s.crt" in r.UPSTREAM["oauth2-proxy"]


def test_proxy_recipes_apply_to_any_packaging():
    from corpus.loop3.recipes import recipe
    for sw in ("envoy", "ingress-nginx", "oauth2-proxy"):
        assert recipe(sw, "other") and recipe(sw, "upstream")
