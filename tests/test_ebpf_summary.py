from analysis.ebpf_predict import predict
from analysis.ebpf_summary import ecapture_agrees, score_mechanism, tetragon_agrees


def rec(**kw):
    base = {"status": "observed", "events": [], "wire": [{"port": 443, "selected": {"P1": None, "P3": 23, "P6": None}}]}
    base.update(kw)
    return base


def test_predict_rules():
    assert predict({"image": "postgres:16@sha256:x", "software": "postgres"})["groups_set_by"] == "legacy_ecdh"
    assert predict({"image": "postgres:latest@sha256:x", "software": "postgres"})["app_group_list"] == "X25519:prime256v1"
    assert predict({"image": "registry1.dso.mil/ironbank/opensource/postgres/postgresql:latest@x", "software": "postgres"})["groups_set_by"] is None
    assert predict({"image": "mysql:8.0@x", "software": "mysql"})["list_has_x25519"] is False
    assert predict({"image": "traefik:latest@x", "software": "traefik"})["groups_set_by"] == "unobserved"
    assert predict({"image": "nginx:1.25@x", "software": "nginx"})["groups_set_by"] == "library_default"
    assert predict({"image": "pqcr-syn/nginx-trixie-p256only:test", "software": "nginx"})["app_group_list"] == "prime256v1"


def test_score_mechanism():
    pred = {"groups_set_by": "app", "app_group_list": "prime256v1"}
    assert score_mechanism(rec(observed={"groups_set_by": "app", "app_group_lists": ["prime256v1"]}), pred) == "match"
    assert score_mechanism(rec(observed={"groups_set_by": "app", "app_group_lists": ["X25519"]}), pred) == "miss"
    assert score_mechanism(rec(observed={"groups_set_by": "app", "app_group_lists": ["X25519:P-256"]}),
                           {"groups_set_by": "app", "list_has_x25519": False}) == "miss"
    assert score_mechanism(rec(status="skipped_not_arm64"), pred) is None


def test_agreement_checks():
    evs = [{"kind": "ctx_groups_list", "origin": "lib", "value": "D"}, {"kind": "ctx_groups_list", "origin": "", "value": "prime256v1"}]
    assert tetragon_agrees(rec(events=evs, tetragon={"group_lists_in_order": ["D", "prime256v1"], "other_group_calls": []}))
    assert not tetragon_agrees(rec(events=evs, tetragon={"group_lists_in_order": ["D"], "other_group_calls": []}))
    ec = {"server_hello_groups": [{"port": 443, "group": 23, "hrr": True}, {"port": 443, "group": 23, "hrr": False}]}
    assert ecapture_agrees(rec(ecapture=ec)) is True
    assert ecapture_agrees(rec(ecapture={"server_hello_groups": [{"port": 443, "group": 29, "hrr": False}]})) is False


def test_ecapture_no_capture():
    assert ecapture_agrees(rec(ecapture={"server_hello_groups": []})) == "no_capture"
