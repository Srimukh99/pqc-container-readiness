import csv
from pathlib import Path

import pytest

from corpus.loop3.build import build_candidates, freeze, load_rules, protocol_family
from corpus.loop3.fetch import SourceEntry

FX = Path(__file__).parent.parent / "fixtures" / "loop3"
RULES = Path(__file__).parent.parent.parent / "corpus" / "loop3" / "RULES.md"


def e(src, image, name=None, pulls=None):
    return SourceEntry(src, name or image.split("/")[-1].split(":")[0], image, pulls)


def test_builder_merges_aliases_into_one_product():
    c = build_candidates([e("S1", "postgres:latest"), e("S3L", "bitnamilegacy/postgresql:latest"),
                          e("S4", "cgr.dev/chainguard/postgres:latest")], {"postgresql": "postgres"}, load_rules(RULES))
    assert len(c) == 1 and c[0].product == "postgres" and len(c[0].images) == 3
    assert c[0].sources == ["S1", "S3L", "S4"]


def test_builder_drops_excluded_categories():
    c = build_candidates([e("S1", "alpine:latest"), e("S1", "golang:latest"), e("S4", "cgr.dev/chainguard/curl:latest")],
                         {}, load_rules(RULES))
    assert all(x.decision == "exclude" for x in c) and all(x.reason for x in c)


def test_builder_leaves_servers_undecided_for_human_review():
    c = build_candidates([e("S1", "nginx:latest", pulls=5)], {}, load_rules(RULES))
    assert c[0].decision == "" and c[0].protocol_family == "web" and c[0].max_pulls == 5


def test_s7_list_is_read_from_rules():
    r = load_rules(RULES)
    assert ("mosquitto", "iot") in r.s7 and ("openldap", "directory") in r.s7


def test_cncf_entry_without_image_keeps_product():
    c = build_candidates([SourceEntry("S6", "etcd", "", None, "https://etcd.io")], {}, load_rules(RULES))
    assert c[0].product == "etcd" and c[0].images == [] and c[0].sources == ["S6"]


def test_protocol_family_keywords():
    assert protocol_family("postgres") == "database" and protocol_family("emqx") == "iot"
    assert protocol_family("unknownthing") == "other"


def test_freeze_refuses_undecided_rows(tmp_path):
    with pytest.raises(ValueError, match="undecided"):
        freeze(FX / "candidates_one_blank.csv", tmp_path / "c4.csv")


def test_freeze_writes_run_rows_and_returns_sha(tmp_path):
    src = tmp_path / "decided.csv"
    src.write_text((FX / "candidates_one_blank.csv").read_text().replace("web,,,,,", "web,exclude,proxy only,,,"))
    sha = freeze(src, tmp_path / "c4.csv")
    rows = list(csv.DictReader(open(tmp_path / "c4.csv")))
    assert len(sha) == 64 and [r["image"] for r in rows] == ["postgres:latest", "bitnamilegacy/postgresql:latest"]
    assert rows[1]["stratum"] == "S3L" and rows[0]["software"] == "postgres" and rows[0]["condition"] == "C2-minimal-config"


def test_mirrored_and_variant_names_collapse_to_upstream_product():
    from corpus.loop3.build import canonical_product
    assert canonical_product("mirrored-library-nginx") == "nginx"
    assert canonical_product("mirrored-coredns-coredns") == "coredns"
    assert canonical_product("coredns-coredns") == "coredns"
    assert canonical_product("nginx-unprivileged") == "nginx"
    assert canonical_product("grafana-oss") == "grafana"
    assert canonical_product("redis") == "redis"


def test_monitoring_servers_are_a_family():
    assert protocol_family("postgres-exporter") == "monitoring" or protocol_family("postgres-exporter") == "database"
    assert protocol_family("node-exporter") == "monitoring" and protocol_family("loki") == "monitoring"
    assert protocol_family("alertmanager") == "monitoring" and protocol_family("pushgateway") == "monitoring"


def test_rule_decide_includes_server_families_and_records_reasons():
    from corpus.loop3.build import Candidate, rule_decide
    c = [Candidate("nginx", ["nginx:latest"], ["S1"], ["S1"], protocol_family="web"),
         Candidate("todo-app", ["x/todo-app:latest"], ["S2"], ["S2"], protocol_family="other"),
         Candidate("alpine", ["alpine:latest"], ["S1"], ["S1"], decision="exclude", reason="OS/base image"),
         Candidate("etcd", [], ["S6"], [], protocol_family="database")]
    rule_decide(c)
    d = {x.product: (x.decision, x.reason) for x in c}
    assert d["nginx"] == ("include", "application (web)")
    assert d["todo-app"] == ("include", "application (other)")
    assert d["alpine"] == ("exclude", "OS/base image")
    assert d["etcd"][0] == "exclude" and "no public image" in d["etcd"][1]


def test_application_rule_keeps_enterprise_apps_and_drops_non_services():
    from corpus.loop3.build import Candidate, rule_decide, load_rules
    from pathlib import Path
    rules = load_rules(Path("corpus/loop3/RULES.md"))
    names = {"jira": "include", "mattermost": "include", "sonarqube-9": "include", "synapse": "include",
             "kube-controller-manager": "include", "apm": "include", "node-agent": "include", "python310-pipenv": "exclude", "nodejs-composer": "exclude",
             "python315": "exclude", "nodejs-24": "exclude", "openjdk25-devel": "exclude", "golang-1.26": "exclude",
             "debian-13.x": "exclude", "dotnet-sdk-10.0": "exclude", "aws-cli": "exclude",
             "pipeline-runner": "exclude", "pre-receive": "exclude", "cert-manager-startupapicheck": "exclude",
             "k10tools": "exclude", "php83": "exclude", "python39-stig-venv": "exclude"}
    cands = [Candidate(n, [f"x/{n}:latest"], ["S8"], ["S8"], protocol_family="other") for n in names]
    rule_decide(cands, rules)
    got = {c.product: c.decision for c in cands}
    assert got == names, {k: (got[k], v) for k, v in names.items() if got[k] != v}
    assert all(c.reason for c in cands)
