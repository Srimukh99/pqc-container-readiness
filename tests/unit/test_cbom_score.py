import json

from cbom.score import main

DOC_H = {"components": [{"cryptoProperties": {"protocolProperties": {"cipherSuites": [{"tlsGroups": ["X25519MLKEM768"]}]}}}]}


def test_score_table(tmp_path):
    rec = {"image": "a:1", "condition": "C0", "port": 443, "protocol": "tls", "status": "ok", "pq_by_default": True,
           "stratum": "S1"}
    c = tmp_path / "c.jsonl"; c.write_text(json.dumps(rec) + "\n")
    d = tmp_path / "cbom"; d.mkdir()
    (d / "a_1.theia-pr.json").write_text(json.dumps(DOC_H))
    (d / "a_1.theia-stock.json").write_text("{}")
    out = main(str(c), str(d))
    assert "| theia-pr | 1/1 = 100%" in out
    assert "| theia-stock | 0/1 = 0%" in out and "| 0 | 1 | 0 |" in out
    assert "| 0 | 0 | 1 |" in out


def test_extra_tool_scored_only_where_run(tmp_path):
    recs = [{"image": i, "condition": "C0", "port": 443, "protocol": "tls", "status": "ok", "pq_by_default": True,
             "stratum": "S1"} for i in ("a:1", "b:1")]
    c = tmp_path / "c.jsonl"; c.write_text("".join(json.dumps(r) + "\n" for r in recs))
    d = tmp_path / "cbom"; d.mkdir()
    (d / "a_1.theia-fix.json").write_text(json.dumps(DOC_H))
    full = main(str(c), str(d))
    assert "| theia-fix |" in full and "cdxgen139-docker" not in full
    only = main(str(c), str(d), only="theia-fix")
    assert "Images scored: 1." in only and "| theia-fix | 1/1 = 100%" in only
