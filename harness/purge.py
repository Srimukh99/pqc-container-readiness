"""Drop records that must be re-measured, so a resumed run_corpus redoes them.

Removes records of images whose corpus run_args carry docker flags without '--' (these hit the
flag-parsing bug fixed in bf18a1f+1) and of images that failed only because no arm64 build existed.
Usage: python -m harness.purge [--out results/corpus.jsonl]
"""
import argparse
import csv
import json
from pathlib import Path

from harness.run_image import REPO


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(REPO / "results" / "corpus.jsonl"))
    a = ap.parse_args()
    rows = list(csv.DictReader(open(REPO / "corpus" / "images.csv")))
    redo = {r["image"] for r in rows if r["run_args"].strip() and "--" not in r["run_args"].split()}
    out = Path(a.out)
    kept, dropped = [], 0
    for line in out.read_text().splitlines():
        r = json.loads(line)
        bad_flags = r["image"] in redo
        no_arm64 = r.get("status") == "error" and "no matching manifest" in " ".join(r.get("notes") or [])
        if bad_flags or no_arm64:
            dropped += 1
        else:
            kept.append(line)
    out.write_text("\n".join(kept) + ("\n" if kept else ""))
    print(f"dropped {dropped} records for re-measurement; kept {len(kept)}")


if __name__ == "__main__":
    main()
