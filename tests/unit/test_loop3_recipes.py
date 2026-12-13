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
