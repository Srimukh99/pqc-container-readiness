"""Summarize a corpus run: funnel, prevalence with Wilson CIs, predicted-vs-observed agreement.

Usage: python analysis/analyze.py evidence/<run>/corpus.jsonl > evidence/<run>/summary.md
The latest record per (image, condition, port) wins, so re-measurements replace earlier ones.
"""
import json
import math
import sys
from collections import Counter, defaultdict

HYB = {0x11EC: "X25519MLKEM768", 0x11EB: "SecP256r1MLKEM768", 0x11ED: "SecP384r1MLKEM1024", 0x1D: "x25519",
       0x17: "secp256r1", 0x18: "secp384r1"}


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"),) * 3
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, max(0, c - h), min(1, c + h)


def pct(k, n):
    p, lo, hi = wilson(k, n)
    return f"{k}/{n} = {100*p:.0f}% (95% CI {100*lo:.0f}–{100*hi:.0f}%)" if n else "0/0"


def agreement_block(ok, label_fn, title):
    out = ["", f"## {title}", ""]
    cm = Counter((label_fn(r), r["pq_by_default"]) for r in ok)
    n = sum(v for (p, o), v in cm.items() if p is not None and o is not None)
    agree = sum(v for (p, o), v in cm.items() if p is not None and p == o)
    out += ["| Predicted \\ Observed | PQ | classical |", "|---|---|---|",
            f"| PQ | {cm[(True, True)]} | {cm[(True, False)]} |",
            f"| classical | {cm[(False, True)]} | {cm[(False, False)]} |",
            f"| no prediction | {cm[(None, True)]} | {cm[(None, False)]} |", "",
            f"Agreement where a prediction was made: {pct(agree, n)}."]
    po = cm[(True, True)] + cm[(True, False)]; pc = cm[(False, True)] + cm[(False, False)]
    oo = cm[(True, True)] + cm[(False, True)]; oc2 = cm[(True, False)] + cm[(False, False)]
    if n:
        pe = (po * oo + pc * oc2) / (n * n)
        kappa = (agree / n - pe) / (1 - pe) if pe < 1 else float("nan")
        out.append(f"Cohen's kappa: {kappa:.2f}.")
    out += ["", "### Misses", ""]
    for r in ok:
        lab = label_fn(r)
        if lab is not None and lab != r["pq_by_default"]:
            out.append(f"- {r['image']}:{r['port']} predicted {lab}, observed {r['pq_by_default']}")
    return out


def load_v2(path):
    v2 = {}
    for line in open(path):
        r = json.loads(line)
        v2[(r["image"], r["protocol"])] = r
    return v2


def main(path, v2_path=None):
    v2 = load_v2(v2_path) if v2_path else None
    latest = {}
    for line in open(path):
        r = json.loads(line)
        latest[(r["image"], r.get("condition"), r.get("port"))] = r
    # if an image was re-measured, drop its older ports
    by_image = defaultdict(list)
    for r in latest.values():
        by_image[r["image"]].append(r)
    recs = []
    for img, rs in by_image.items():
        newest = max(r.get("started_at", "") for r in rs)
        recs += [r for r in rs if r.get("started_at", "") == newest or not r.get("started_at")]

    out = ["# Corpus run summary", ""]
    imgs = {r["image"]: r for r in recs}
    out.append(f"Images: {len(imgs)}. Endpoint records: {len(recs)}.")
    out += ["", "## Funnel (image level)", "", "| Outcome | Images |", "|---|---|"]
    def image_outcome(rs):
        st = {r["status"] for r in rs}
        if "ok" in st: return "measured (TLS/SSH handshake)"
        if st & {"no_tls_handshake"}: return "listening, but no TLS (plaintext only)"
        if "exited" in st: return "exited at start"
        if "no_listener" in st: return "no listener"
        return "error (pull/platform)"
    oc = Counter(image_outcome(rs) for rs in by_image.values())
    out += [f"| {k} | {v} |" for k, v in oc.most_common()]

    ok = [r for r in recs if r["status"] == "ok"]
    for proto in ("tls", "ssh"):
        rows = [r for r in ok if r["protocol"] == proto and r.get("pq_by_default") is not None]
        out += ["", f"## {proto.upper()}: PQ by default (endpoints)", "",
                f"All: {pct(sum(r['pq_by_default'] for r in rows), len(rows))}", "",
                "| Stratum | PQ by default |", "|---|---|"]
        strata = defaultdict(list)
        for r in rows:
            strata[r.get("stratum", "?")].append(r)
        for s in sorted(strata):
            v = strata[s]
            out.append(f"| {s} | {pct(sum(r['pq_by_default'] for r in v), len(v))} |")

    # per-endpoint table
    out += ["", "## Measured endpoints", "",
            "| Image | Stratum | Port | Proto | Predicted | Observed | P1 group | P2 HRR | P2 group | Platform | Prediction reason |",
            "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in sorted(ok, key=lambda r: (r.get("stratum", ""), r["image"], r["port"])):
        pred = (r.get("prediction") or {}).get(r["protocol"], {})
        tls = r.get("tls") or {}
        g = lambda k: HYB.get(tls[k]["selected_group"], hex(tls[k]["selected_group"])) if tls.get(k) and tls[k]["selected_group"] is not None else "–"
        obs = r["pq_by_default"]
        p1 = g("P1") if r["protocol"] == "tls" else r.get("ssh_kex")
        out.append(f"| {r['image']} | {r.get('stratum')} | {r['port']} | {r['protocol']} | {pred.get('label')} | {obs} | {p1} | "
                   f"{(tls.get('P2') or {}).get('hrr', '–')} | {g('P2')} | {r['platform']} | {(pred.get('reason') or '')[:70]} |")

    # agreement: pre-registered (locked) predictions, then optional post-hoc v2
    def label_v1(r):
        return (r.get("prediction") or {}).get(r["protocol"], {}).get("label")
    out += agreement_block(ok, label_v1, "Pre-registered model (locked v1) vs handshakes")
    if v2:
        def label_v2(r):
            return (v2.get((r["image"], r["protocol"])) or {}).get("label")
        out += agreement_block(ok, label_v2, "Post-hoc second pass (v2; NOT pre-registered) vs handshakes")
        flips = [r for r in ok if label_v1(r) != label_v2(r)]
        out += ["", "### Changes v1 -> v2", ""]
        out += [f"- {r['image']}:{r['port']} v1={label_v1(r)} v2={label_v2(r)} observed={r['pq_by_default']}" for r in flips]

    out += ["", "## Capable but not serving TLS (plaintext listeners with a PQ-capable stack predicted)", ""]
    for img, rs in sorted(by_image.items()):
        if image_outcome(rs).startswith("listening"):
            lab = (rs[0].get("prediction") or {}).get("tls", {})
            ports = sorted(r["port"] for r in rs if r["status"] == "no_tls_handshake")
            out.append(f"- {img}: ports {ports}; stack predicted PQ-capable={lab.get('label')} ({lab.get('reason')})")
    out += ["", "## Not measured (exclusion reasons)", ""]
    for img, rs in sorted(by_image.items()):
        o = image_outcome(rs)
        if o.startswith(("exited", "error", "no listener")):
            note = (rs[0].get("notes") or [""])[0].replace("\n", " ")[:160]
            out.append(f"- {img}: {o}. {note}")
    print("\n".join(out))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
