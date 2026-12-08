import json
import subprocess
import sys

REC = {"image": "a", "condition": "C0", "port": 443, "protocol": "tls", "status": "ok", "pq_by_default": False,
       "stratum": "S1", "platform": "linux/arm64", "started_at": "t",
       "prediction": {"tls": {"label": True, "reason": "x"}}, "tls": {}}


def test_analyze_reports_both_versions(tmp_path):
    c = tmp_path / "c.jsonl"; c.write_text(json.dumps(REC) + "\n")
    v = tmp_path / "v2.jsonl"; v.write_text(json.dumps({"image": "a", "protocol": "tls", "label": False, "reason": "y"}) + "\n")
    out = subprocess.run([sys.executable, "analysis/analyze.py", str(c), str(v)], capture_output=True, text=True, check=True).stdout
    assert "locked v1" in out and "second pass (v2" in out
    assert "a:443 v1=True v2=False observed=False" in out
