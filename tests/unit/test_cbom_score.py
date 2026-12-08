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
