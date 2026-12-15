"""Loop 3 rerun: the C0 discovery re-check (harness v4) against the first C0 run, per image.

Re-checked: the 713 C0 images that stayed up but showed no listener or no TLS on the old discovery
(corpus/loop3/rerun/c0-discovery-*.csv). Each image's best status in the first run is set against its best status in
the v4 re-check. When an image's v4 result is an image-download error, a separate retry pass replaces it. Images whose
download still failed are reported as unavailable, never as results. Newly found TLS servers are classified with
classify_v2. Headline C0 counts are recomputed with the re-checked images' v4 status.
Usage: python -m analysis.disc_compare FIRST_DIR... --v4 V4.jsonl... [--retry RETRY.jsonl...] --out PREFIX
"""
from __future__ import annotations

import argparse
import csv
import glob
import json
from collections import Counter, defaultdict

from analysis.c2_summary import classify_v2

RANK = {"ok": 0, "no_tls13": 1, "timeout": 2, "no_tls_handshake": 3, "no_listener": 4, "exited": 5, "error": 6}
LISTS = ("corpus/loop3/rerun/c0-discovery-wave1.csv", "corpus/loop3/rerun/c0-discovery-w25.csv")
CORPORA = {"wave1": "corpus/loop3/c4-wave1.csv", "waves2_5": "corpus/loop3/c4-wave2-5.csv"}


def load(paths: list[str], c0_only: bool = True) -> dict[str, list[dict]]:
    by: dict[str, list[dict]] = defaultdict(list)
    for p in paths:
        for line in open(p):
            if not line.strip():
                continue
            r = json.loads(line)
            if "status" not in r or (c0_only and r.get("condition") != "C0"):
                continue
            by[r["image"]].append(r)
    return by


def best(recs: list[dict]) -> str:
    return min((r["status"] for r in recs), key=lambda s: RANK.get(s, 9))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("first", nargs="+")
    ap.add_argument("--v4", nargs="+", required=True)
    ap.add_argument("--retry", nargs="*", default=[])
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    first_files = [f for d in a.first for f in glob.glob(f"{d}/**/*.jsonl", recursive=True)]
    first, v4, retry = load(first_files), load(a.v4), load(a.retry)
    rechecked = set()
    for lst in LISTS:
        rechecked |= {r["image"] for r in csv.DictReader(open(lst))}
    final: dict[str, list[dict]] = {}
    for img in rechecked:
        recs = v4.get(img, [])
        if (not recs or best(recs) == "error") and retry.get(img):
            recs = retry[img]
        final[img] = recs
    changes, trans = [], Counter()
    for img in sorted(rechecked):
        f = best(first[img]) if img in first else "missing"
        n = best(final[img]) if final[img] else "missing"
        n = "unavailable" if n == "error" else n
        trans[(f, n)] += 1
        if f != n:
            row = {"image": img.split("@")[0], "first": f, "v4": n}
            if n == "ok":
                row["class"] = classify_v2(final[img])
                row["ports"] = sorted({r["port"] for r in final[img] if r["status"] == "ok"})
            changes.append(row)
    headline = {}
    for name, path in CORPORA.items():
        imgs = [r["image"] for r in csv.DictReader(open(path))]
        c = Counter()
        for img in imgs:
            if img in rechecked:
                s = best(final[img]) if final[img] else "missing"
                c["unavailable" if s == "error" else s] += 1
            else:
                c[best(first[img]) if img in first else "missing"] += 1
        headline[name] = {"images": len(imgs), "status": dict(c)}
    out = {"rechecked": len(rechecked), "transitions": {f"{k[0]} -> {k[1]}": v for k, v in sorted(trans.items())},
           "changes": changes, "headline_c0": headline,
           "newly_tls": [c for c in changes if c["v4"] == "ok"]}
    json.dump(out, open(a.out + ".json", "w"), indent=1)
    print(json.dumps({k: v for k, v in out.items() if k not in ("changes",)}, indent=1))


if __name__ == "__main__":
    main()
