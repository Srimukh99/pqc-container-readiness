import json
from pathlib import Path

import pytest

from corpus.loop3.fetch import (
    SourceEntry, load_user_supplied, parse_bitnami_tree, parse_chainguard, parse_cncf_landscape,
    parse_docker_namespace, parse_docker_official, parse_docker_verified, parse_redhat_catalog, pull_count,
)

FX = Path(__file__).parent.parent / "fixtures" / "loop3"


def load(name):
    return json.loads((FX / name).read_text())


def lines(name):
    return (FX / name).read_text().split()


def test_parse_docker_official_keeps_pull_count():
    e = parse_docker_official(load("dockerhub_official_page.json"))
    assert e[0].source == "S1" and e[0].image == "postgres:latest" and e[0].pulls == 10_000_000_000
    assert {x.name for x in e} == {"postgres", "alpine", "nginx"}


def test_parse_docker_verified_accepts_id_or_slug_and_string_pulls():
    e = parse_docker_verified(load("dockerhub_verified_page.json"))
    assert [x.image for x in e] == ["bitnami/redis:latest", "grafana/grafana:latest"]
    assert e[0].pulls == 1_000_000_000 and e[0].source == "S2"


def test_pull_count_parses_suffixes():
    assert pull_count("1B+") == 1_000_000_000 and pull_count("500M+") == 500_000_000
    assert pull_count(42) == 42 and pull_count(None) is None and pull_count("n/a") is None


def test_parse_bitnami_tree_maps_to_frozen_legacy_namespace():
    e = parse_bitnami_tree(lines("bitnami_paths.txt"))
    assert [x.image for x in e] == ["bitnamilegacy/postgresql:latest", "bitnamilegacy/redis:latest"]
    assert e[0].source == "S3L"


def test_parse_docker_namespace_bitnamisecure():
    e = parse_docker_namespace({"results": [{"name": "redis", "pull_count": 5}]}, "S3S", "bitnamisecure")
    assert e[0].image == "bitnamisecure/redis:latest" and e[0].source == "S3S"


def test_parse_chainguard_uses_cgr_dev():
    e = parse_chainguard(lines("chainguard_paths.txt"))
    assert e[0].image == "cgr.dev/chainguard/postgres:latest" and e[0].source == "S4"


def test_parse_cncf_landscape_keeps_graduated_and_incubating_only():
    e = parse_cncf_landscape((FX / "landscape_small.yml").read_text())
    names = {x.name for x in e}
    assert names == {"etcd", "NATS"}
    assert next(x for x in e if x.name == "etcd").homepage == "https://etcd.io"


def test_parse_redhat_catalog_keeps_public_ubi_registry_only():
    e = parse_redhat_catalog(load("redhat_catalog.json"))
    assert [x.image for x in e] == ["registry.access.redhat.com/ubi9/nginx-124:latest",
                                    "registry.access.redhat.com/ubi9/postgresql-16:latest"]


def test_user_supplied_s8_requires_terms_ack_column():
    with pytest.raises(ValueError, match="terms_read_by"):
        load_user_supplied(FX / "s8_missing_ack.csv")


def test_user_supplied_s8_ok():
    e = load_user_supplied(FX / "s8_ok.csv")
    assert len(e) == 1 and e[0].source == "S8" and isinstance(e[0], SourceEntry)


def test_parse_ironbank_projects_maps_repo1_paths_to_registry1_images():
    from corpus.loop3.fetch import parse_ironbank_projects
    e = parse_ironbank_projects([
        {"path_with_namespace": "dsop/opensource/nginx/nginx", "name": "nginx", "archived": False},
        {"path_with_namespace": "dsop/redhat/ubi/ubi9", "name": "ubi9", "archived": False},
        {"path_with_namespace": "dsop/opensource/old/thing", "name": "thing", "archived": True},
        {"path_with_namespace": "dsop/dccscr-whitelists", "name": "x", "archived": False},
    ])
    assert [x.image for x in e] == ["registry1.dso.mil/ironbank/opensource/nginx/nginx:latest",
                                    "registry1.dso.mil/ironbank/redhat/ubi/ubi9:latest"]
    assert e[0].source == "S8" and e[0].name == "nginx"


def test_load_raw_dir_dispatches_by_prefix(tmp_path):
    from corpus.loop3.fetch import load_raw_dir
    (tmp_path / "s1-p1.json").write_text(json.dumps({"results": [{"name": "redis", "pull_count": 5}]}))
    (tmp_path / "s3s-p1.json").write_text(json.dumps({"results": [{"name": "redis"}]}))
    (tmp_path / "s8-p1.json").write_text(json.dumps([{"path_with_namespace": "dsop/opensource/redis/redis7",
                                                      "name": "redis7", "archived": False}]))
    (tmp_path / "s5-p0.json").write_text("not json")  # a failed fetch must not crash the load
    got = load_raw_dir(tmp_path)
    assert sorted((e.source, e.image) for e in got) == [
        ("S1", "redis:latest"), ("S3S", "bitnamisecure/redis:latest"),
        ("S8", "registry1.dso.mil/ironbank/opensource/redis/redis7:latest")]


def test_load_raw_dir_reads_official_library_list(tmp_path):
    from corpus.loop3.fetch import load_raw_dir
    (tmp_path / "s1-library.txt").write_text("postgres\nnginx\n")
    assert sorted(e.image for e in load_raw_dir(tmp_path)) == ["nginx:latest", "postgres:latest"]


def test_registry1_catalogue_replaces_repo1_projects(tmp_path):
    import json
    from corpus.loop3.fetch import parse_registry1_repos, load_raw_dir
    repos = [{"name": "ironbank/opensource/nginx/nginx-alpine", "artifact_count": 4, "pull_count": 1200},
             {"name": "ironbank/rapidfort-bigbang-pilot/nginx", "artifact_count": 0, "pull_count": 3},
             {"name": "other/thing", "artifact_count": 2, "pull_count": 1}]
    e = parse_registry1_repos(repos)
    assert [(x.name, x.image, x.pulls) for x in e] == [
        ("nginx-alpine", "registry1.dso.mil/ironbank/opensource/nginx/nginx-alpine:latest", 1200)]
    raw = tmp_path / "raw"; raw.mkdir()
    (raw / "s8-p1.json").write_text(json.dumps([{"path_with_namespace": "dsop/opensource/nginx/1.30/nginx-alpine"}]))
    reg = tmp_path / "registry1"; reg.mkdir()
    (reg / "s8reg-p1.json").write_text(json.dumps(repos))
    got = [x.image for x in load_raw_dir(raw) if x.source == "S8"]
    assert got == ["registry1.dso.mil/ironbank/opensource/nginx/nginx-alpine:latest"]
