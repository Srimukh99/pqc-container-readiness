"""Tests for the final-review fix pass (findings 2-12)."""
import csv
import os
import subprocess
from pathlib import Path

import pytest

from corpus.loop3.build import Candidate, build_candidates, freeze, load_rules, write_candidates
from corpus.loop3.fetch import SourceEntry, parse_redhat_catalog
from harness.probes.tls import TlsObservation, starttls_for
from harness.record import EndpointRecord, classify_cnsa
from survey.classify import classify, predict_from_class
from survey.history import first_and_last_change
from survey.run import finalize
from survey.scan import scan_tree

FX = Path(__file__).parent.parent / "fixtures"
RULES = Path(__file__).parent.parent.parent / "corpus" / "loop3" / "RULES.md"


# 2: shallow history must not report dates
def _commit(repo, text, date):
    (repo / "t.c").write_text(text)
    env = {**os.environ, "GIT_AUTHOR_DATE": f"{date}T12:00:00Z", "GIT_COMMITTER_DATE": f"{date}T12:00:00Z"}
    for args in (["add", "."], ["commit", "-qm", date]):
        subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", *args], check=True, env=env)


def test_history_refuses_to_date_in_shallow_clone(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    subprocess.run(["git", "init", "-q", str(src)], check=True)
    _commit(src, "a P-256\n", "2015-01-01")
    _commit(src, "a P-256\nb\n", "2015-02-01")
    _commit(src, "a P-256\nb\nc\n", "2015-04-01")
    dst = tmp_path / "dst"
    subprocess.run(["git", "clone", "-q", "--depth", "1", f"file://{src}", str(dst)], check=True)
    first, last = first_and_last_change(dst, "t.c", "P-256", unshallow=False)
    assert first is None and last is None
    first, last = first_and_last_change(dst, "t.c", "P-256", unshallow=True)
    assert first == "2015-01-01"


# 4: real server code in deps/ and external/ is scanned; only real test dirs are excluded
def test_scanner_keeps_deps_external_and_testable_names():
    paths = {h.path for h in scan_tree(FX / "survey" / "realpaths")}
    assert "deps/rabbit/src/rabbit_ssl.erl" in paths and "external/core/tls.c" in paths
    assert "src/main/java/SslContextTestable.java" in paths and "src/test/java/FooTest.java" not in paths


# 5: hybrid must be FIRST to predict True; SSH lists never drive the TLS prediction
def test_hybrid_later_is_its_own_class_with_no_prediction():
    assert classify({"lists": ["X25519:X25519MLKEM768"]}) == "own_hybrid_later"
    assert predict_from_class("own_hybrid_later") is None
    assert classify({"lists": ["X25519MLKEM768:X25519"]}) == "own_hybrid_first"


def _review(path, rows):
    cols = ["product", "lang", "path", "line", "text", "verdict", "lists", "hybrid", "protocol", "notes", "ref_used"]
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, "") for c in cols})


def test_ssh_list_does_not_drive_tls_class(tmp_path):
    _review(tmp_path / "r.csv", [
        {"product": "gitea", "verdict": "own_list", "protocol": "ssh", "lists": "mlkem768x25519-sha256", "ref_used": "v1"},
        {"product": "gitea", "verdict": "own_list", "protocol": "tls", "lists": "P-256:P-384", "ref_used": "v1"}])
    rows = {r["product"]: r for r in csv.DictReader(open(_fin(tmp_path, ["gitea"]) / "classes.csv"))}
    assert rows["gitea"]["class"] == "own_no_x25519" and rows["gitea"]["ssh_class"] == "own_hybrid_first"


def _fin(tmp_path, prods):
    finalize(tmp_path / "r.csv", prods, tmp_path)
    return tmp_path


# 6: not scanned / default branch are visible and never predict
def test_not_scanned_and_default_branch_flagged(tmp_path):
    _review(tmp_path / "r.csv", [{"product": "influxdb", "verdict": "own_list", "protocol": "tls",
                                  "lists": "P-521:P-384", "ref_used": "default@abc123"}])
    finalize(tmp_path / "r.csv", ["influxdb", "missing"], tmp_path)
    rows = {r["product"]: r for r in csv.DictReader(open(tmp_path / "classes.csv"))}
    assert rows["missing"]["class"] == "not_scanned" and rows["influxdb"]["scan_status"] == "default_branch"
    import json
    pred = json.loads((tmp_path / "predictions-survey.json").read_text())
    assert pred["missing"] is None and pred["influxdb"] is None


def test_own_list_without_lists_is_refused(tmp_path):
    _review(tmp_path / "r.csv", [{"product": "x", "verdict": "own_list", "protocol": "tls", "lists": "", "ref_used": "v1"}])
    with pytest.raises(ValueError, match="lists"):
        finalize(tmp_path / "r.csv", ["x"], tmp_path)


# 7: CNSA "no" needs a server answer to P4/P5; otherwise unknown
def _rec(tls):
    return EndpointRecord(image="i", digest="d", platform="p", condition="C0", port=443, protocol="tls",
                          status="ok", tls=tls)


def test_cnsa_unknown_when_probe_got_no_server_answer():
    silent = TlsObservation(None, False, None, None, False)
    assert classify_cnsa(_rec({"P4": silent, "P5": silent})) is None
    refused = TlsObservation(None, False, None, 40, True)
    assert classify_cnsa(_rec({"P4": refused, "P5": refused})) == "no"


# 8: a capture failure on P4/P5 must not turn the endpoint into ERROR
def test_cnsa_capture_failure_does_not_error_endpoint(monkeypatch):
    import harness.run_image as ri
    ok = TlsObservation(0x11EC, False, None, None, True, "server_hello")
    bad = TlsObservation(None, False, None, None, False, "no_server_tls", capture_ok=False)
    monkeypatch.setattr(ri.d, "exec_probe", lambda *a, **k: "x")
    monkeypatch.setattr(ri.tls, "parse_capture", lambda out, port, _seq=iter([ok, ok, ok, bad, bad, bad]): next(_seq))
    rec = ri._probe_tls("probe", "net", 443, 5, dict(image="i", digest="d", platform="p", condition="C0"))
    assert rec.status == "ok" and any("P4" in n for n in rec.notes)


# 9: a single-value override does not hijack mapped or implicit-TLS ports; per-port 'none' disables
def test_single_override_only_for_unmapped_ports():
    assert starttls_for(3389, "ldap") == "ldap"
    assert starttls_for(993, "smtp") is None and starttls_for(143, "smtp") == "imap"
    assert starttls_for(5432, "5432=none") is None


# 10: stratum memberships survive the merge
def test_memberships_survive_merge(tmp_path):
    c = build_candidates([SourceEntry("S6", "etcd", ""), SourceEntry("S4", "etcd", "cgr.dev/chainguard/etcd:latest")],
                         {}, load_rules(RULES))
    write_candidates(c, tmp_path / "c.csv")
    row = next(csv.DictReader(open(tmp_path / "c.csv")))
    assert row["memberships"] == "S6|S4" and row["sources"] == "S4"


# 11: freeze refuses include-without-images and stray whitespace decisions
def test_freeze_refuses_include_without_images(tmp_path):
    p = tmp_path / "d.csv"
    p.write_text("product,images,sources,memberships,max_pulls,protocol_family,decision,reason,condition,run_args,starttls\n"
                 "etcd,,S6,S6,,database,include,,,,\n")
    with pytest.raises(ValueError, match="no images"):
        freeze(p, tmp_path / "c4.csv")


def test_freeze_accepts_padded_decision(tmp_path):
    p = tmp_path / "d.csv"
    p.write_text("product,images,sources,memberships,max_pulls,protocol_family,decision,reason,condition,run_args,starttls\n"
                 "nginx,nginx:latest,S1,S1,,web, include ,,,,\n")
    freeze(p, tmp_path / "c4.csv")
    assert len(list(csv.DictReader(open(tmp_path / "c4.csv")))) == 1


# 12: Red Hat names merge with upstream; UBI base images excluded
def test_redhat_names_strip_version_and_ubi_bases_excluded():
    e = parse_redhat_catalog({"data": [{"registry": "registry.access.redhat.com", "repository": "ubi9/nginx-124"},
                                       {"registry": "registry.access.redhat.com", "repository": "ubi9"},
                                       {"registry": "registry.access.redhat.com", "repository": "ubi9-minimal"}]})
    assert e[0].name == "nginx"
    c = {x.product: x for x in build_candidates(e, {}, load_rules(RULES))}
    assert c["ubi9"].decision == "exclude" and c["ubi9-minimal"].decision == "exclude"


def test_sweep_covers_mail_ldap_xmpp_dot():
    from harness.run_image import SWEEP_PORTS
    assert {25, 587, 465, 143, 993, 389, 636, 5222, 853} <= set(SWEEP_PORTS)


def test_freeze_refuses_iron_bank_without_terms_ack(tmp_path):
    p = tmp_path / "d.csv"
    p.write_text("product,images,sources,memberships,max_pulls,protocol_family,decision,reason,condition,run_args,starttls\n"
                 "nginx,registry1.dso.mil/ironbank/opensource/nginx/nginx:latest,S8,S8,,web,include,,,,\n")
    with pytest.raises(ValueError, match="terms"):
        freeze(p, tmp_path / "c4.csv")
    ack = tmp_path / "S8-TERMS.csv"
    ack.write_text("registry,terms_url,terms_read_by,terms_read_on\nregistry1.dso.mil,https://x,Srimukh Yerneni,2026-12-12\n")
    freeze(p, tmp_path / "c4.csv", s8_terms=ack)
