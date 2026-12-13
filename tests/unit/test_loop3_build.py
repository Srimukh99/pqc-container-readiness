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


def test_waves_are_deterministic_prefix_stable_and_put_anchor_products_first():
    from corpus.loop3.build import Candidate, assign_waves
    def mk():
        c = [Candidate(f"fed{i}", [f"r/fed{i}"], ["S8"], ["S8"], decision="include") for i in range(60)]
        c += [Candidate(f"ent{i}", [f"d/ent{i}"], ["S2"], ["S2"], decision="include") for i in range(40)]
        c += [Candidate("nginx", ["nginx", "r/nginx"], ["S1", "S8"], ["S1", "S8"], decision="include"),
              Candidate("alpine", ["alpine"], ["S1"], ["S1"], decision="exclude")]
        return c
    a, b = mk(), mk()
    assign_waves(a, size=20, seed="s")
    assign_waves(b, size=30, seed="s")
    first = lambda cs, n: [c.product for c in sorted((c for c in cs if c.rank), key=lambda c: c.rank) if c.rank <= n]
    assert first(a, 20) == first(b, 20)                      # growing the wave keeps the earlier picks
    nginx = next(c for c in a if c.product == "nginx")
    assert nginx.rank == 1 and nginx.wave == 1               # anchor tier (cross-publisher) first
    w1 = [c for c in a if c.wave == 1]
    assert len(w1) == 20
    fed = sum(c.product.startswith("fed") for c in w1); ent = sum(c.product.startswith("ent") for c in w1)
    assert abs(fed / (fed + ent) - 0.6) <= 0.1               # random fill is proportional to pool sizes
    assert next(c for c in a if c.product == "alpine").wave is None


def test_freeze_takes_only_requested_waves(tmp_path):
    import csv
    from corpus.loop3.build import COLUMNS, freeze
    p = tmp_path / "d.csv"
    with open(p, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS); w.writeheader()
        for i, wave in enumerate([1, 1, 2]):
            w.writerow({"product": f"p{i}", "images": f"x/p{i}", "sources": "S2", "memberships": "S2",
                        "protocol_family": "other", "decision": "include", "reason": "application (other)",
                        "rank": i + 1, "wave": wave})
    out = tmp_path / "c4.csv"
    freeze(p, out, max_wave=1)
    assert [r["image"] for r in csv.DictReader(open(out))] == ["x/p0", "x/p1"]


def test_entry_product_uses_parent_for_version_names_and_vendor_for_generic_names():
    from corpus.loop3.build import entry_product
    from corpus.loop3.fetch import SourceEntry
    E = lambda n, img: SourceEntry("S8", n, img)
    assert entry_product(E("0.20", "registry1.dso.mil/ironbank/hashicorp/boundary/0.20:latest")) == "boundary"
    assert entry_product(E("2026", "registry1.dso.mil/ironbank/x/acme-suite/2026:latest")) == "acme-suite"
    assert entry_product(E("frontend", "registry1.dso.mil/ironbank/veeam/kasten/frontend:latest")) == "kasten-frontend"
    assert entry_product(E("ui", "temporalio/ui:latest")) == "temporalio-ui"
    assert entry_product(E("nginx-unprivileged", "nginxinc/nginx-unprivileged:latest")) == "nginx"
    assert entry_product(E("postgres", "postgres:latest")) == "postgres"


def test_more_tools_excluded():
    from corpus.loop3.build import Candidate, rule_decide, load_rules
    from pathlib import Path
    rules = load_rules(Path("corpus/loop3/RULES.md"))
    names = ["pause", "hadolint", "istioctl", "renovate", "rockylinux10-minimal", "azul-zulu", "flyway"]
    c = [Candidate(n, [f"x/{n}"], ["S8"], ["S8"]) for n in names]
    rule_decide(c, rules)
    assert all(x.decision == "exclude" for x in c), [(x.product, x.decision) for x in c]


def test_freeze_uses_pinned_refs_and_lists_unavailable(tmp_path):
    import csv
    from corpus.loop3.build import COLUMNS, freeze
    p = tmp_path / "d.csv"
    with open(p, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS); w.writeheader()
        w.writerow({"product": "a", "images": "x/a:latest|y/a:latest", "sources": "S2|S3L", "memberships": "S2|S3L",
                    "protocol_family": "web", "decision": "include", "reason": "application (web)", "rank": 1, "wave": 1})
    out = tmp_path / "c4.csv"
    freeze(p, out, max_wave=1, pinned={"x/a:latest": "x/a:1.2@sha256:aa"})
    assert [r["image"] for r in csv.DictReader(open(out))] == ["x/a:1.2@sha256:aa"]
    un = list(csv.DictReader(open(tmp_path / "c4-unavailable.csv")))
    assert [(r["image"], r["software"]) for r in un] == [("y/a:latest", "a")]


def test_freeze_min_wave_skips_earlier_waves(tmp_path):
    import csv
    from corpus.loop3.build import COLUMNS, freeze
    p = tmp_path / "d.csv"
    with open(p, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS); w.writeheader()
        for i, wave in enumerate([1, 2, 3]):
            w.writerow({"product": f"p{i}", "images": f"x/p{i}", "sources": "S2", "memberships": "S2",
                        "protocol_family": "other", "decision": "include", "reason": "application (other)",
                        "rank": i + 1, "wave": wave})
    out = tmp_path / "c.csv"
    freeze(p, out, max_wave=5, min_wave=2)
    assert [r["image"] for r in csv.DictReader(open(out))] == ["x/p1", "x/p2"]
