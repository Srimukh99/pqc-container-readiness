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
