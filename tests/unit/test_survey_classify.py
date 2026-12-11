import csv
import json
import os
import subprocess

import pytest

from survey.classify import classify, predict_from_class
from survey.history import first_and_last_change
from survey.run import finalize


def test_classify_no_x25519_when_list_has_only_nist_curves():
    assert classify({"lists": ["P-256:P-384:P-521"], "hybrid": False}) == "own_no_x25519"


def test_classify_no_hybrid_with_x25519():
    assert classify({"lists": ["X25519:prime256v1"], "hybrid": False}) == "own_no_hybrid"


def test_classify_hybrid_first():
    assert classify({"lists": ["X25519MLKEM768:X25519"], "hybrid": True}) == "own_hybrid_first"


def test_classify_defers_and_configurable():
    assert classify({"lists": [], "hybrid": False}) == "defers"
    assert classify({"lists": [], "hybrid": False, "configurable_only": True}) == "configurable_only"


def test_predict_from_class():
    assert predict_from_class("own_no_hybrid") is False and predict_from_class("own_no_x25519") is False
    assert predict_from_class("own_hybrid_first") is True
    assert predict_from_class("defers") is None and predict_from_class("configurable_only") is None


def _commit(repo, text, date):
    (repo / "tls.c").write_text(text)
    env = {**os.environ, "GIT_AUTHOR_DATE": f"{date}T12:00:00Z", "GIT_COMMITTER_DATE": f"{date}T12:00:00Z"}
    subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", "add", "."], check=True, env=env)
    subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", date],
                   check=True, env=env)


def test_history_dates_on_fixture_repo(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    _commit(tmp_path, 'set("P-256");\n', "2020-01-01")
    _commit(tmp_path, 'set("P-256");\nother();\n', "2021-01-01")
    _commit(tmp_path, 'set("P-384");\n', "2023-06-01")
    first, last = first_and_last_change(tmp_path, "tls.c", "P-256")
    assert first == "2020-01-01" and last == "2023-06-01"


def _review(path, rows):
    cols = ["product", "lang", "path", "line", "text", "verdict", "lists", "hybrid", "notes", "ref_used"]
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, "v1" if c == "ref_used" else "") for c in cols})


def test_finalize_refuses_unreviewed_rows(tmp_path):
    _review(tmp_path / "review.csv", [{"product": "postgres", "verdict": ""}])
    with pytest.raises(ValueError, match="verdict"):
        finalize(tmp_path / "review.csv", ["postgres"], tmp_path)


def test_finalize_writes_classes_and_predictions(tmp_path):
    _review(tmp_path / "review.csv", [
        {"product": "postgres", "verdict": "own_list", "lists": "X25519:prime256v1", "hybrid": "no"},
        {"product": "postgres", "verdict": "false_positive"},
        {"product": "rethinkdb", "verdict": "own_list", "lists": "prime256v1", "hybrid": "no"},
        {"product": "caddy", "verdict": "own_list", "lists": "X25519MLKEM768:X25519", "hybrid": "yes"},
        {"product": "nats", "verdict": "not_default"},
    ])
    finalize(tmp_path / "review.csv", ["postgres", "rethinkdb", "caddy", "nats", "nginx"], tmp_path)
    classes = {r["product"]: r["class"] for r in csv.DictReader(open(tmp_path / "classes.csv"))}
    assert classes == {"postgres": "own_no_hybrid", "rethinkdb": "own_no_x25519", "caddy": "own_hybrid_first",
                       "nats": "configurable_only", "nginx": "not_scanned"}
    pred = json.loads((tmp_path / "predictions-survey.json").read_text())
    assert pred["postgres"] is False and pred["caddy"] is True and pred["nginx"] is None
