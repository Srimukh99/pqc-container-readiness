"""Loop 3: what a key-exchange claim in a CBOM gets right, layer by layer, against live handshakes.

For every C2 image (frozen-harness rerun + holdout), three inventory-only claims of "negotiates the hybrid by default":
  L      library default only: the system OpenSSL version (>= 3.5 -> yes), else the newest Go toolchain (>= 1.24 -> yes)
  L+C    + configuration files: the static model (harness.static) that also reads openssl.cnf / crypto-policy Groups
  L+C+A  + the application layer: a per-product rule table (PostgreSQL <= 17 P-256 and 18 X25519, MySQL 8.0-9 a list
         without X25519); unknown when the product release cannot be read from the tag
Released CBOM tools make no such claim (evidence/cbom-2026-12-09): all unknown.
A claim may be "unknown". Scored against the measured class (hybrid_preferred = yes): coverage, accuracy on the
covered, false "post-quantum" claims, false "classical" claims.
NOT blind: the application rules were written after these products were measured. The blind tests are the holdout
(evidence/loop3-holdout) and the product-disjoint holdout. This table shows what each layer adds.
  L+C v2, L+C v2+A  the same with the v2 static pass (symlinks followed, continuation lines joined, Java backport):
         --v2 evidence/loop3-m6/results-restatic-c2.jsonl
Usage: python -m analysis.cbom_layers OUT.json [--v2 RESTATIC.jsonl] RESULTS.jsonl...
"""
from __future__ import annotations

import json
import re
import sys
from collections import defaultdict

from analysis.c2_summary import classify_v2


def ver(s: str | None) -> tuple[int, ...] | None:
    m = re.match(r"(\d+)\.(\d+)", s or "")
    return (int(m.group(1)), int(m.group(2))) if m else None


def claim_library(static: dict) -> bool | None:
    v = ver(static.get("system_openssl"))
    if v:
        return v >= (3, 5)
    gos = [ver(x) for x in (static.get("go_binaries") or {}).values()]
    gos = [g for g in gos if g]
    if gos:
        return max(gos) >= (1, 24)
    return None


def app_rule(image: str, software: str) -> bool | None | str:
    """False/True = the application decides; 'defer' = no application rule (fall back to L+C); None = unknown."""
    name = image.split("@")[0]
    sw = (software or "").lower()
    if "postgres" in sw or "postgres" in name:
        m = re.search(r":(\d+)", name)
        if m and int(m.group(1)) <= 18:
            return False   # <= 17: one NIST curve; 18: X25519:prime256v1
        return None        # 'latest' or a release past 18: unknown from the tag
    if "mysql" in sw or "mysql" in name:
        m = re.search(r":(\d+)\.?(\d*)", name)
        if m and int(m.group(1)) in (8, 9) and (m.group(1) == "8" or m.group(2) in ("", "0", "1", "2", "3", "4")):
            return False
        return None
    return "defer"


def score(pairs: list[tuple[bool | None, bool]]) -> dict:
    cov = [(p, o) for p, o in pairs if p is not None]
    return {"images": len(pairs), "covered": len(cov), "unknown": len(pairs) - len(cov),
            "correct": sum(p == o for p, o in cov), "false_pq_claims": sum(p and not o for p, o in cov),
            "false_classical_claims": sum((not p) and o for p, o in cov)}


def main() -> None:
    args = sys.argv[2:]
    v2 = {}
    if args and args[0] == "--v2":
        for line in open(args[1]):
            if line.strip():
                x = json.loads(line)
                if x.get("protocol") == "tls":
                    v2[x["image"]] = x.get("label")
        args = args[2:]
    by = defaultdict(list)
    for path in args:
        for line in open(path):
            if line.strip():
                r = json.loads(line)
                if str(r.get("condition", "")).startswith("C2"):
                    by[r["image"]].append(r)
    variants = {"released_tools": [], "L": [], "L+C": [], "L+C+A": [], "L+C v2": [], "L+C v2+A": []}
    for img, recs in by.items():
        ok = [r for r in recs if r.get("status") == "ok"]
        if not ok:
            continue
        cls = classify_v2(ok)
        if cls not in ("hybrid_preferred", "classical_x25519", "p256_only"):
            continue
        obs = cls == "hybrid_preferred"
        st = recs[0].get("static") or {}
        lc = ((recs[0].get("prediction") or {}).get("tls") or {}).get("label")
        a = app_rule(img, recs[0].get("software"))
        variants["released_tools"].append((None, obs))
        variants["L"].append((claim_library(st), obs))
        variants["L+C"].append((lc, obs))
        variants["L+C+A"].append((lc if a == "defer" else a, obs))
        if v2:
            l2 = v2.get(img)
            variants["L+C v2"].append((l2, obs))
            variants["L+C v2+A"].append((l2 if a == "defer" else a, obs))
    out = {k: score(v) for k, v in variants.items() if v}
    json.dump(out, open(sys.argv[1], "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
