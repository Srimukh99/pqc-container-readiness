"""Loop 1 analysis: predict-then-measure on the C2 server set, and the amd64 replication.

Usage: python analysis/loop1.py results/corpus.jsonl results/predictions-v2-c2.jsonl \
           results/predictions-defaults-c2.json results/corpus-amd64.jsonl > evidence/loop1/loop1.md
Outcome per endpoint: hybrid / classical / incompatible (P1 refused). 'incompatible' counts as not hybrid.
"""
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reconcile import code  # noqa: E402


def wilson(k, n, z=1.96):
    if not n:
        return "–"
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return f"{100 * max(0, c - h):.0f}–{100 * min(1, c + h):.0f}%"


def kappa(pairs):
    pairs = [(p, o) for p, o in pairs if p is not None]
    n = len(pairs)
    if not n:
        return float("nan")
    a = sum(p == o for p, o in pairs) / n
    pp = sum(p for p, _ in pairs) / n
    po = sum(o for _, o in pairs) / n
    pe = pp * po + (1 - pp) * (1 - po)
    return (a - pe) / (1 - pe) if pe < 1 else float("nan")


def label(r):
    return {True: "hybrid", False: "classical", None: "incompatible"}[r["pq_by_default"]]


def main(corpus, v2c2, defaults, amd64=None):
    recs = [json.loads(l) for l in open(corpus)]
    import csv
    import os
    listfile = os.environ.get("PREREG", str(Path(__file__).resolve().parent.parent / "corpus" / "c2.csv"))
    rows_csv = list(csv.DictReader(open(listfile)))
    prereg = {(row["image"], row["condition"]) for row in rows_csv}
    c2 = [r for r in recs if (r["image"], r.get("condition")) in prereg]
    status = defaultdict(set)
    for r in c2:
        status[r["image"]].add(r["status"])
    ok = [r for r in c2 if r["status"] == "ok"]
    v2 = {(j["image"], j["protocol"]): j["label"] for j in map(json.loads, open(v2c2))}
    dpred = defaultdict(dict)
    for j in json.load(open(defaults)):
        dpred[j["image"]][j["mode"]] = (j["assumed"], j["row"], j["service"])
    out = [f"# Predict then measure: {listfile}", ""]
    sc = Counter("measured" if "ok" in s else sorted(s)[0] for s in status.values())
    out += [f"Images attempted: {len(status)}; outcomes: {dict(sc)}", ""]
    for img, s in sorted(status.items()):
        if "ok" not in s:
            out.append(f"- {img}: {sorted(s)}")
    out += ["", "| Image | Port | P1 | P2 | P3 | Label | Locked v1 | Post-hoc v2 | Table (oracle) | Table (inferred) | Table (none) |",
            "|---|---|---|---|---|---|---|---|---|---|---|"]
    rows = []
    for r in sorted(ok, key=lambda r: (r["image"], r["port"])):
        if r["protocol"] != "tls":
            continue
        t = r.get("tls") or {}
        v1 = (r.get("prediction") or {}).get("tls", {}).get("label")
        p2 = v2.get((r["image"], "tls"))
        d = dpred.get(r["image"], {})
        rows.append((r, v1, p2, d))
        f = lambda m: f"{d[m][0]} ({d[m][1]})" if m in d else "–"
        out.append(f"| {r['image']} | {r['port']} | {code(t.get('P1'))} | {code(t.get('P2'))} | {code(t.get('P3'))} | "
                   f"{label(r)} | {v1} | {p2} | {f('oracle')} | {f('inferred')} | {f('none')} |")
    obs = [r["pq_by_default"] is True for r, *_ in rows]
    out += ["", f"TLS endpoints measured: {len(rows)}; hybrid {sum(obs)}, classical "
                f"{sum(r['pq_by_default'] is False for r, *_ in rows)}, incompatible "
                f"{sum(r['pq_by_default'] is None for r, *_ in rows)}.", "",
            "| Predictor | Claims | Correct | Wrong | Abstained | Accuracy on claims (95% CI) | Correct of all endpoints (95% CI) | kappa |",
            "|---|---|---|---|---|---|---|---|"]

    def block(name, preds):
        pairs = [(p, o) for p, o in zip(preds, obs)]
        made = [(p, o) for p, o in pairs if p is not None]
        c = sum(p == o for p, o in made)
        out.append(f"| {name} | {len(made)} | {c} | {len(made) - c} | {len(pairs) - len(made)} | "
                   f"{c}/{len(made)} ({wilson(c, len(made))}) | {c}/{len(pairs)} ({wilson(c, len(pairs))}) | {kappa(made):.2f} |")
    block("Baseline: always hybrid", [True for _ in rows])
    block("Locked v1", [v for _, v, _, _ in rows])
    block("Post-hoc v2", [v for _, _, v, _ in rows])
    for m in ("oracle", "inferred", "none"):
        block(f"Defaults table, {m}", [d.get(m, (None,))[0] for *_, d in rows])
    def mcnemar(a, b):
        """Exact two-sided McNemar on endpoints where both predictors claim."""
        both = [(x == o, y == o) for x, y, o in zip(a, b, obs) if x is not None and y is not None]
        n01 = sum(1 for x, y in both if x and not y)
        n10 = sum(1 for x, y in both if y and not x)
        n = n01 + n10
        p = min(1.0, 2 * sum(math.comb(n, k) for k in range(0, min(n01, n10) + 1)) / 2 ** n) if n else 1.0
        return len(both), n01, n10, p
    preds = {"table-oracle": [d.get("oracle", (None,))[0] for *_, d in rows],
             "table-inferred": [d.get("inferred", (None,))[0] for *_, d in rows],
             "post-hoc v2": [v for _, _, v, _ in rows], "locked v1": [v for _, v, _, _ in rows],
             "always hybrid": [True for _ in rows]}
    out += ["", "Paired comparisons (exact McNemar, endpoints where both claim; first right & second wrong vs reverse):"]
    for a_, b_ in [("table-oracle", "post-hoc v2"), ("table-oracle", "always hybrid"), ("table-inferred", "always hybrid"),
                   ("post-hoc v2", "always hybrid"), ("table-oracle", "locked v1")]:
        n, n01, n10, p = mcnemar(preds[a_], preds[b_])
        out.append(f"- {a_} vs {b_}: n={n}, {n01} vs {n10}, p={p:.3f}")
    out += ["", "Finding the servers that are NOT hybrid (the ones an operator must act on):",
            "| Predictor | Non-hybrid found | Missed | Abstained on them | False alarms (hybrid flagged) |", "|---|---|---|---|---|"]
    for k, v in preds.items():
        tp = sum(1 for p_, o in zip(v, obs) if p_ is False and not o)
        fn = sum(1 for p_, o in zip(v, obs) if p_ is True and not o)
        ab = sum(1 for p_, o in zip(v, obs) if p_ is None and not o)
        fp = sum(1 for p_, o in zip(v, obs) if p_ is False and o)
        out.append(f"| {k} | {tp} of {tp + fn + ab} | {fn} | {ab} | {fp} |")
    wrong = []
    for r, v1, p2, d in rows:
        o = r["pq_by_default"] is True
        for name, p in [("v1", v1), ("v2", p2)] + [(f"table-{m}", d.get(m, (None,))[0]) for m in ("oracle", "inferred")]:
            if p is not None and p != o:
                wrong.append(f"- {name} on {r['image']}:{r['port']}: predicted {p}, observed {label(r)}"
                             + (f" (row {d[name[6:]][1]})" if name.startswith("table") else ""))
    out += ["", "Misses:", *wrong]
    if amd64 and Path(amd64).exists():
        arm = {(r["image"], r["condition"], r["port"], r["protocol"]): r for r in recs if r["status"] == "ok"}
        am = [json.loads(l) for l in open(amd64)]
        same = diff = 0
        lines = []
        for r in am:
            if r["status"] != "ok":
                continue
            k = (r["image"], r["condition"], r["port"], r["protocol"])
            if k not in arm:
                continue
            a, b = arm[k]["pq_by_default"], r["pq_by_default"]
            if a == b:
                same += 1
            else:
                diff += 1
                lines.append(f"- {r['image']}:{r['port']} arm64 {a} vs amd64 {b}")
        st = Counter(r["status"] for r in am)
        out += ["", "## amd64 replication", "", f"Records: {dict(st)}. Endpoints measured on both: {same + diff}; "
                f"same label {same}, different {diff}.", *lines]
    print("\n".join(out))


if __name__ == "__main__":
    main(*sys.argv[1:5])
