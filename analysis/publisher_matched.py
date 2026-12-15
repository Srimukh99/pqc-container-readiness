"""Loop 3: is Iron Bank less post-quantum-ready than other publishers, or does it just carry different products?

Inputs: C2 records (TLS switched on, no group set) from the frozen-harness rerun (wave 1, waves 2-5) and the
holdout. Unit = image, class from classify_v2 over its completed handshakes.
  1. per publisher: n, class counts, Wilson 95% intervals for the P-256-only and hybrid shares
  2. product-matched: products that Iron Bank AND at least one other publisher ship; per product and publisher the
     classes, and the pooled P-256-only share inside matched products only, Iron Bank vs the rest (Fisher exact)
  3. base clusters: images grouped by (OS id, OS version, system OpenSSL); each cluster counted once (its most
     common class), so one shared base does not count many times
Usage: python -m analysis.publisher_matched OUT_PREFIX RESULTS.jsonl...
"""
from __future__ import annotations

import json
import math
import re
import sys
from collections import Counter, defaultdict

from analysis.c2_summary import classify_v2, publisher

CLASSES = ("hybrid_preferred", "classical_x25519", "p256_only")


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def fisher_two_sided(a: int, b: int, c: int, d: int) -> float:
    """Exact two-sided p for the 2x2 table [[a, b], [c, d]] (sum of tables no more likely than the observed)."""
    n, r1, c1 = a + b + c + d, a + b, a + c
    lf = lambda x: math.lgamma(x + 1)
    def p(x):
        return math.exp(lf(r1) + lf(n - r1) + lf(c1) + lf(n - c1) - lf(n) - lf(x) - lf(r1 - x) - lf(c1 - x)
                        - lf(n - r1 - c1 + x))
    obs = p(a)
    lo, hi = max(0, r1 + c1 - n), min(r1, c1)
    return min(1.0, sum(p(x) for x in range(lo, hi + 1) if p(x) <= obs * (1 + 1e-9)))


def base_key(rec: dict) -> str:
    st = rec.get("static") or {}
    osr = st.get("os_release") or ""
    oid = (re.search(r'^ID="?([^"\n]+)', osr, re.M) or [None, "?"])[1]
    ver = (re.search(r'^VERSION_ID="?([^"\n]+)', osr, re.M) or [None, "?"])[1]
    return f"{oid} {ver} / OpenSSL {st.get('system_openssl') or 'none'}"


def load(paths):
    by = defaultdict(list)
    for p in paths:
        for line in open(p):
            if line.strip():
                r = json.loads(line)
                if str(r.get("condition", "")).startswith("C2"):
                    by[r["image"]].append(r)
    out = []
    for img, recs in by.items():
        ok = [r for r in recs if r.get("status") == "ok"]
        if not ok:
            continue
        cls = classify_v2(ok)
        if cls not in CLASSES:
            continue
        out.append({"image": img.split("@")[0], "publisher": publisher(img), "product": (recs[0].get("software") or "?").lower(),
                    "class": cls, "base": base_key(recs[0])})
    return out


def summarize(rows: list[dict]) -> dict:
    pub = defaultdict(Counter)
    for r in rows:
        pub[r["publisher"]][r["class"]] += 1
    per_pub = {}
    for p, c in sorted(pub.items()):
        n = sum(c.values())
        per_pub[p] = {"n": n, **{k: c[k] for k in CLASSES},
                      "p256_share_ci95": [round(x, 3) for x in wilson(c["p256_only"], n)],
                      "hybrid_share_ci95": [round(x, 3) for x in wilson(c["hybrid_preferred"], n)]}
    prod = defaultdict(lambda: defaultdict(list))
    for r in rows:
        prod[r["product"]][r["publisher"]].append(r["class"])
    matched = {k: v for k, v in prod.items() if "iron_bank" in v and len(v) > 1}
    ib = [c for v in matched.values() for c in v["iron_bank"]]
    rest = [c for v in matched.values() for p, cs in v.items() if p != "iron_bank" for c in cs]
    a, b = sum(c == "p256_only" for c in ib), sum(c != "p256_only" for c in ib)
    c_, d = sum(c == "p256_only" for c in rest), sum(c != "p256_only" for c in rest)
    clusters = defaultdict(list)
    for r in rows:
        clusters[(r["publisher"], r["base"])].append(r["class"])
    cl_pub = defaultdict(Counter)
    for (p, _), cs in clusters.items():
        cl_pub[p][Counter(cs).most_common(1)[0][0]] += 1
    return {
        "images": len(rows),
        "per_publisher": per_pub,
        "matched_products": {k: {p: dict(Counter(cs)) for p, cs in v.items()} for k, v in sorted(matched.items())},
        "matched_pooled": {"iron_bank": {"n": len(ib), "p256_only": a, "ci95": [round(x, 3) for x in wilson(a, len(ib))]},
                           "others": {"n": len(rest), "p256_only": c_, "ci95": [round(x, 3) for x in wilson(c_, len(rest))]},
                           "fisher_p": round(fisher_two_sided(a, b, c_, d), 4)},
        "base_clusters": {p: {"clusters": sum(c.values()), **dict(c)} for p, c in sorted(cl_pub.items())},
        "bases": {f"{p} | {b}": dict(Counter(cs)) for (p, b), cs in sorted(clusters.items())},
    }


def main() -> None:
    s = summarize(load(sys.argv[2:]))
    json.dump(s, open(sys.argv[1] + ".json", "w"), indent=1)
    print(json.dumps({k: v for k, v in s.items() if k != "bases"}, indent=1))


if __name__ == "__main__":
    main()
