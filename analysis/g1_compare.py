"""Loop 3 rerun: second client (Go crypto/tls, P1-like offer) against the OpenSSL P1 probe, per endpoint.

P1 counts only when its handshake completed. Categories: agree (both completed, same group); both_no_handshake (P1 chose no group and the Go client failed: a
port without TLS, or no shared group); go_failed_p1_ok (a disagreement to explain); go_ok_p1_none; disagree_group.
Usage: python -m analysis.g1_compare evidence/loop3-rerun/g1/results-g1-w*.jsonl > OUT.json
"""
from __future__ import annotations

import json
import sys
from collections import Counter


def category(rec: dict) -> str | None:
    sc = rec.get("second_client")
    if sc is None:
        return None
    if "skipped" in sc:
        return "skipped_starttls"
    o = (rec.get("tls") or {}).get("P1") or {}
    p1 = o.get("selected_group") if "CONNECTION ESTABLISHED" in (o.get("client_log") or "") else None  # completed only
    g = None if sc.get("error") else sc.get("curve_id")
    if g is None and p1 is None:
        return "both_no_handshake"
    if g is None:
        return "go_failed_p1_ok"
    if p1 is None:
        return "go_ok_p1_none"
    return "agree" if g == p1 else "disagree_group"


def main() -> None:
    recs = [json.loads(l) for f in sys.argv[1:] for l in open(f) if l.strip()]
    c, notes = Counter(), []
    for r in recs:
        k = category(r)
        if k is None:
            continue
        c[k] += 1
        if k in ("go_failed_p1_ok", "go_ok_p1_none", "disagree_group"):
            sc = r["second_client"]
            notes.append({"image": r["image"].split("@")[0], "port": r["port"], "category": k,
                          "p1_group": ((r.get("tls") or {}).get("P1") or {}).get("selected_group"),
                          "go_group": sc.get("curve_id"), "go_error": (sc.get("error") or "")[:80]})
    json.dump({"records": len(recs), "images": len({r["image"] for r in recs}), "categories": dict(c),
               "to_explain": notes}, sys.stdout, indent=1)


if __name__ == "__main__":
    main()
