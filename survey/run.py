"""Part A driver.

  scan:     python -m survey.run scan --repos survey/repos.csv --out evidence/loop3/survey
            (clones each product at its shipped ref, writes hits.jsonl and review.csv)
  finalize: python -m survey.run finalize --review evidence/loop3/survey/review.csv --products corpus/loop3/c4.csv \
                --out evidence/loop3/survey
            (refuses while any review row lacks a verdict; writes classes.csv, predictions-survey.json, SHA256SUMS)

review.csv verdicts: own_list (the code sets this list by default; fill `lists` and `hybrid`), not_default (the code
sets groups only when configured), false_positive.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from dataclasses import asdict
from pathlib import Path

from survey.classify import classify, predict_from_class
from survey.history import deepen, first_and_last_change
from survey.scan import clone_at, scan_tree

REVIEW_COLS = ["product", "lang", "path", "line", "text", "verdict", "lists", "hybrid", "notes"]
VERDICTS = {"own_list", "not_default", "false_positive"}


def finalize(review_csv: Path, products: list[str], out: Path) -> dict[str, str]:
    with open(review_csv, newline="") as f:
        rows = list(csv.DictReader(f))
    bad = [r for r in rows if (r.get("verdict") or "").strip() not in VERDICTS]
    if bad:
        raise ValueError(f"{len(bad)} review rows have no valid verdict (own_list | not_default | false_positive)")
    classes: dict[str, str] = {}
    for p in products:
        mine = [r for r in rows if r["product"] == p]
        own = [r for r in mine if r["verdict"] == "own_list"]
        classes[p] = classify({
            "lists": [r["lists"] for r in own],
            "hybrid": any((r.get("hybrid") or "").lower() in ("yes", "true", "1") for r in own),
            "configurable_only": any(r["verdict"] == "not_default" for r in mine),
        })
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "classes.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["product", "class"])
        w.writerows(sorted(classes.items()))
    (out / "predictions-survey.json").write_text(
        json.dumps({p: predict_from_class(c) for p, c in sorted(classes.items())}, indent=1) + "\n")
    sums = [f"{hashlib.sha256((out / n).read_bytes()).hexdigest()}  {n}" for n in ("classes.csv", "predictions-survey.json")]
    (out / "SHA256SUMS").write_text("\n".join(sums) + "\n")
    return classes


def scan(repos_csv: Path, out: Path, cache: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    cache.mkdir(parents=True, exist_ok=True)
    with open(repos_csv, newline="") as f:
        repos = list(csv.DictReader(f))  # product,repo_url,ref
    with open(out / "hits.jsonl", "w") as hj, open(out / "review.csv", "w", newline="") as rv:
        w = csv.DictWriter(rv, fieldnames=REVIEW_COLS + ["ref_used", "first_seen", "last_changed"])
        w.writeheader()
        for r in repos:
            try:
                path, used = clone_at(r["repo_url"], r.get("ref") or None, cache / r["product"])
            except Exception as e:  # noqa: BLE001 - record and continue
                w.writerow({"product": r["product"], "verdict": "", "notes": f"clone failed: {e}"})
                continue
            hits = scan_tree(path)
            if hits:
                deepen(path)
            for h in hits:
                hj.write(json.dumps({"product": r["product"], "ref": used, **asdict(h)}) + "\n")
                needle = h.text[:60]
                first, last = first_and_last_change(path, h.path, needle)
                w.writerow({"product": r["product"], "lang": h.lang, "path": h.path, "line": h.line, "text": h.text,
                            "verdict": "", "ref_used": used, "first_seen": first or "", "last_changed": last or ""})
            print(f"{r['product']}: {len(hits)} hits @ {used}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scan")
    s.add_argument("--repos", type=Path, default=Path("survey/repos.csv"))
    s.add_argument("--out", type=Path, default=Path("evidence/loop3/survey"))
    s.add_argument("--cache", type=Path, default=Path(".cache/loop3-repos"))
    fz = sub.add_parser("finalize")
    fz.add_argument("--review", type=Path, required=True)
    fz.add_argument("--products", type=Path, required=True, help="c4.csv (software column) or a one-per-line list")
    fz.add_argument("--out", type=Path, default=Path("evidence/loop3/survey"))
    a = ap.parse_args()
    if a.cmd == "scan":
        scan(a.repos, a.out, a.cache)
    else:
        if a.products.suffix == ".csv":
            prods = sorted({r["software"] for r in csv.DictReader(open(a.products, newline=""))})
        else:
            prods = [p for p in a.products.read_text().split() if p]
        classes = finalize(a.review, prods, a.out)
        print(f"{len(classes)} products classified -> {a.out}")


if __name__ == "__main__":
    main()
