"""Part A driver.

  scan:     python -m survey.run scan --repos survey/repos.csv --out evidence/loop3/survey
            (clones each product at its shipped ref, writes hits.jsonl and review.csv)
  finalize: python -m survey.run finalize --review evidence/loop3/survey/review.csv --products corpus/loop3/c4.csv \
                --out evidence/loop3/survey
            (refuses while any review row lacks a verdict; writes classes.csv, predictions-survey.json, SHA256SUMS)

review.csv verdicts: own_list (the code sets this list by default; put the list, in order, in `lists`, and check
`protocol` = tls|ssh), not_default (the code sets groups only when configured), false_positive.
Dates: `first_seen`/`last_changed` date the `needle` (the list literal when it is on the hit line, else the call-site
text) with git log --follow -S on full history. Re-date with `redate` after editing `needle` to the real list literal.
"""
from __future__ import annotations

import argparse
import re
import csv
import hashlib
import json
from dataclasses import asdict
from pathlib import Path

from survey.classify import classify, predict_from_class
from survey.history import first_and_last_change, unshallow
from survey.scan import clone_at, scan_tree

REVIEW_COLS = ["product", "lang", "protocol", "path", "line", "text", "verdict", "lists", "hybrid", "needle", "notes"]
LITERAL = re.compile(r"""["']([^"']*(?:X25519|x25519|P-?256|P-?384|P-?521|prime256v1|secp\d+r1|MLKEM|mlkem|curve25519|sntrup)[^"']*)["']""")
VERDICTS = {"own_list", "not_default", "false_positive"}


def _scan_status(rows: list[dict]) -> str:
    if not rows:
        return "not_scanned"
    refs = {(r.get("ref_used") or "") for r in rows}
    return "default_branch" if any(x.startswith("default@") for x in refs) else "scanned_at_tag"


def finalize(review_csv: Path, products: list[str], out: Path) -> dict[str, str]:
    """Classify every product. Refuses unreviewed rows and own_list rows without the list text. Products with
    no review rows are 'not_scanned'; a scan of the default branch (shipped tag missing) never predicts."""
    with open(review_csv, newline="") as f:
        rows = list(csv.DictReader(f))
    bad = [r for r in rows if (r.get("verdict") or "").strip() not in VERDICTS]
    if bad:
        raise ValueError(f"{len(bad)} review rows have no valid verdict (own_list | not_default | false_positive)")
    empty = [r["product"] for r in rows if r["verdict"].strip() == "own_list" and not (r.get("lists") or "").strip()]
    if empty:
        raise ValueError(f"own_list rows need the list text in `lists`: {sorted(set(empty))}")
    classes: dict[str, str] = {}
    table = []
    for p in products:
        mine = [r for r in rows if r["product"] == p]
        status = _scan_status(mine)

        def cls_for(proto: str) -> str:
            own = [r for r in mine if r["verdict"].strip() == "own_list" and (r.get("protocol") or "tls") == proto]
            return classify({"lists": [r["lists"] for r in own],
                             "configurable_only": any(r["verdict"].strip() == "not_default"
                                                      and (r.get("protocol") or "tls") == proto for r in mine)})
        tls_cls = "not_scanned" if status == "not_scanned" else cls_for("tls")
        ssh_cls = "not_scanned" if status == "not_scanned" else cls_for("ssh")
        classes[p] = tls_cls
        table.append([p, tls_cls, ssh_cls, status])
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "classes.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["product", "class", "ssh_class", "scan_status"])
        w.writerows(sorted(table))
    pred = {p: (None if st != "scanned_at_tag" else predict_from_class(c)) for p, c, _, st in table}
    (out / "predictions-survey.json").write_text(json.dumps(dict(sorted(pred.items())), indent=1) + "\n")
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
            complete = unshallow(path) if hits else True
            for h in hits:
                hj.write(json.dumps({"product": r["product"], "ref": used, **asdict(h)}) + "\n")
                lit = LITERAL.search(h.text)
                needle = lit.group(1) if lit else h.text[:60]   # date the list literal when it is on the line
                first, last = first_and_last_change(path, h.path, needle) if complete else (None, None)
                proto = "ssh" if re.search(r"kex|KeyExchange|sntrup|curve25519-sha256", h.text, re.I) else "tls"
                w.writerow({"product": r["product"], "lang": h.lang, "protocol": proto, "path": h.path,
                            "line": h.line, "text": h.text, "verdict": "", "needle": needle, "ref_used": used,
                            "first_seen": first or "", "last_changed": last or "",
                            "notes": "" if complete else "history incomplete (shallow); dates omitted"})
            print(f"{r['product']}: {len(hits)} hits @ {used}")


def redate(review_csv: Path, cache: Path) -> int:
    """Recompute first_seen/last_changed from the (reviewer-edited) needle column. Returns rows dated."""
    with open(review_csv, newline="") as f:
        rows = list(csv.DictReader(f))
        cols = list(rows[0].keys()) if rows else []
    n = 0
    for r in rows:
        repo = cache / r["product"]
        if r.get("needle") and repo.exists() and unshallow(repo):
            r["first_seen"], r["last_changed"] = (x or "" for x in first_and_last_change(repo, r["path"], r["needle"]))
            n += 1
    with open(review_csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    return n


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scan")
    s.add_argument("--repos", type=Path, default=Path("survey/repos.csv"))
    s.add_argument("--out", type=Path, default=Path("evidence/loop3/survey"))
    s.add_argument("--cache", type=Path, default=Path(".cache/loop3-repos"))
    rd = sub.add_parser("redate")
    rd.add_argument("--review", type=Path, required=True)
    rd.add_argument("--cache", type=Path, default=Path(".cache/loop3-repos"))
    fz = sub.add_parser("finalize")
    fz.add_argument("--review", type=Path, required=True)
    fz.add_argument("--products", type=Path, required=True, help="c4.csv (software column) or a one-per-line list")
    fz.add_argument("--out", type=Path, default=Path("evidence/loop3/survey"))
    a = ap.parse_args()
    if a.cmd == "scan":
        scan(a.repos, a.out, a.cache)
    elif a.cmd == "redate":
        print(f"{redate(a.review, a.cache)} rows re-dated")
    else:
        if a.products.suffix == ".csv":
            prods = sorted({r["software"] for r in csv.DictReader(open(a.products, newline=""))})
        else:
            prods = [p for p in a.products.read_text().split() if p]
        classes = finalize(a.review, prods, a.out)
        print(f"{len(classes)} products classified -> {a.out}")


if __name__ == "__main__":
    main()
