"""Check every number in a manuscript against the claims ledger and the evidence files it cites.

Pulls each number out of the manuscript: plain numbers of two or more digits, "N of M", "N/M", percentages,
p-values and kappa. Each is looked for in the ledger (evidence/loop3-c2/CLAIMS.md) and in the evidence README and
SUMMARY files named on the command line. A number found nowhere is listed with its sentence. That is a claim with no
recorded source, to fix in the text or in the ledger. Numbers inside link targets, versions (1.29, v3.7), hashes,
dates and reference markers are skipped.
Usage: python -m analysis.check_numbers MANUSCRIPT.md EVIDENCE_FILE...  (exit 1 if any number is unsourced)
"""
from __future__ import annotations

import re
import sys

SKIP_LINE = re.compile(r"^\s*(\d+\.\s+.*(arxiv|doi|github\.com|eprint|https?://)|!\[)", re.I)
TOKEN = re.compile(r"(?<![\w.:/-])(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)(?:\s*(?:of|/)\s*(\d{1,3}(?:,\d{3})+|\d+))?(%)?(?![\w.:/-]*[a-f]{3})")
VERSIONISH = re.compile(r"(v\d|\d+\.\d+\.\d+|release \d+|OpenSSL \d|Go \d|PostgreSQL \d|MySQL \d|Istio \d|nginx \d|"
                        r"Traefik|Python \d|RHEL \d|Java \d|ID \d|\[\d+\]|TLS ?1\.\d|20\d\d|0x[0-9a-f]+)", re.I)


def norm(x: str) -> str:
    return x.replace(",", "")


def numbers(text: str):
    for line in text.splitlines():
        if SKIP_LINE.search(line):
            continue
        clean = re.sub(r"\]\([^)]*\)", "]", line)       # link targets
        clean = re.sub(r"`[^`]*`", "", clean)             # code spans (paths, settings)
        clean = re.sub(r"#\d+|ePrint \d+/\d+", "", clean)    # pull-request and ePrint numbers
        for m in TOKEN.finditer(clean):
            a, b, pct = m.group(1), m.group(2), m.group(3)
            window = clean[max(0, m.start() - 14):m.end() + 3]
            if not b and not pct and (len(norm(a)) < 2 or VERSIONISH.search(window)):
                continue
            if re.fullmatch(r"(19|20)\d\d", norm(a)) and not b:
                continue
            yield (norm(a), norm(b) if b else None, pct, clean.strip()[:160])


def found(n: tuple, corpus: str) -> bool:
    a, b, pct, _ = n
    if b:
        pat = rf"(?<!\d){re.escape(a)}\s*(?:of|/|out of)\s*{re.escape(b)}(?!\d)"
        if re.search(pat, corpus):
            return True
        return bool(re.search(rf"(?<!\d){a}(?!\d)", corpus) and re.search(rf"(?<!\d){b}(?!\d)", corpus))
    return bool(re.search(rf"(?<![\d.]){re.escape(a)}(?![\d])", corpus))


def main() -> int:
    text = open(sys.argv[1]).read()
    corpus = "\n".join(open(p).read() for p in sys.argv[2:]).replace(",", "")
    seen, missing = set(), []
    for n in numbers(text):
        key = n[:3]
        if key in seen:
            continue
        seen.add(key)
        if not found(n, corpus):
            missing.append(n)
    print(f"{len(seen)} distinct numbers checked; {len(missing)} with no source")
    for a, b, pct, ctx in missing:
        print(f"  {a}{' of ' + b if b else ''}{pct or ''}  ::  {ctx}")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
