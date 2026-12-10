"""Score CBOM generators against handshake ground truth.

Usage: python -m cbom.score <corpus.jsonl> <cbom_dir> [--exclude-synthetic]
Per image the observed label is: PQ if every measured TLS endpoint negotiated a hybrid group in profile P1.
Outcomes per (image, tool): correct / wrong (states groups, contradicts the handshake) / silent (states no
groups) / failed (no parsable CBOM).
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from analysis.analyze import pct
from cbom.parse_cbom import parse_cbom, score, score_loose

TOOLS = ["theia-stock", "theia-pr", "cdxgen-docker", "cdxgen-oci"]
EXTRA_TOOLS = ["theia-fix", "cdxgen139-docker", "cdxgen139-cbom", "theia-rebased", "cbomgen"]


def observed_by_image(corpus: Path) -> dict[str, dict]:
    latest: dict = {}
    for line in corpus.read_text().splitlines():
        r = json.loads(line)
        latest[(r["image"], r.get("condition"), r.get("port"))] = r
    per = defaultdict(list)
    for r in latest.values():
        if r["status"] == "ok" and r["protocol"] == "tls" and r.get("pq_by_default") is not None:
            per[r["image"]].append(r)
    return {img: {"pq": all(r["pq_by_default"] for r in rs), "mixed": len({r["pq_by_default"] for r in rs}) > 1,
                  "stratum": rs[0].get("stratum", "")} for img, rs in per.items()}


def load(cbom_dir: Path, image: str, tool: str):
    f = cbom_dir / f"{re.sub(r'[^A-Za-z0-9._-]', '_', image)}.{tool}.json"
    if not f.exists():
        return "missing"
    try:
        return json.loads(f.read_text())
    except json.JSONDecodeError:
        return "failed"


def main(corpus: str, cbom_dir: str, exclude_synthetic: bool = False, only: str = "") -> str:
    # Score the extra tools only where they ran at all, so a partial re-run is not counted as "missing".
    tools = TOOLS + [t for t in EXTRA_TOOLS if any(Path(cbom_dir).glob(f"*.{t}.json"))]
    obs = observed_by_image(Path(corpus))
    if only:  # restrict to the images that tool was run on
        obs = {k: v for k, v in obs.items()
               if (Path(cbom_dir) / f"{re.sub(r'[^A-Za-z0-9._-]', '_', k)}.{only}.json").exists()}
    rows = []
    res: dict[str, Counter] = {t: Counter() for t in tools}
    loose: dict[str, Counter] = {t: Counter() for t in tools}
    wrong: list[str] = []
    for img, o in sorted(obs.items()):
        if exclude_synthetic and o["stratum"].startswith("S0"):
            continue
        line = [img, o["stratum"], "PQ" if o["pq"] else "classical"]
        for t in tools:
            doc = load(Path(cbom_dir), img, t)
            if doc in ("missing", "failed"):
                outcome, shown = doc, "–"
                loose[t][outcome] += 1
            else:
                c = parse_cbom(doc)
                outcome = score(c, o["pq"])
                loose[t][score_loose(c, o["pq"])] += 1
                shown = ",".join(sorted(c.tls_groups)) or (
                    "prop:" + ",".join(sorted(c.config_groups)) if c.config_groups else
                    ("mentions" if c.mentions_hybrid else "none"))
                if outcome == "wrong":
                    wrong.append(f"- {t} on {img}: states {shown}, handshake {'PQ' if o['pq'] else 'classical'}")
            res[t][outcome] += 1
            line.append(f"{outcome} ({shown[:40]})")
        rows.append("| " + " | ".join(line) + " |")
    out = ["# CBOM tools vs handshake ground truth", "",
           f"Images scored: {len(rows)}{' (synthetic excluded)' if exclude_synthetic else ''}.", "",
           "| Tool | correct | wrong | silent | failed/missing |", "|---|---|---|---|---|"]
    for t in tools:
        c = res[t]
        n = sum(c.values())
        out.append(f"| {t} | {pct(c['correct'], n)} | {c['wrong']} | {c['silent']} | {c['failed'] + c['missing']} |")
    out += ["", "Same, counting groups recorded only as an unstructured config property (e.g. theia:openssl:Groups):", "",
            "| Tool | correct | wrong | silent | failed/missing |", "|---|---|---|---|---|"]
    for t in tools:
        c = loose[t]
        n = sum(c.values())
        out.append(f"| {t} | {pct(c['correct'], n)} | {c['wrong']} | {c['silent']} | {c['failed'] + c['missing']} |")
    out += ["", "## Per image", "", "| Image | Stratum | Handshake | " + " | ".join(tools) + " |",
            "|---|---|---|" + "---|" * len(tools)] + rows
    out += ["", "## Wrong claims", ""] + (wrong or ["(none)"])
    return "\n".join(out)


if __name__ == "__main__":
    only = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--only-images-with=")), "")
    print(main(sys.argv[1], sys.argv[2], "--exclude-synthetic" in sys.argv, only))
