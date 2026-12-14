"""Headline numbers for the TLS-enabled condition (C2), computed only from committed evidence.

Usage: python -m analysis.c2_summary evidence/loop3-c2/results  ->  prints JSON. Every C2 number quoted in the
paper or the README must come from this output (see evidence/loop3-c2/CLAIMS.md).

Per image (its best TLS endpoint): hybrid if any endpoint picked X25519MLKEM768 under P1; classical_x25519 if P1
picked X25519; p256_only if P1 failed everywhere and P3 completed with P-256; classical_other for any other P1 group.
CNSA per endpoint: accepts ML-KEM-1024 (P4) and/or SecP384r1MLKEM1024 (P5).
"""
from __future__ import annotations

import collections
import glob
import json
import sys

HYB, X25519, P256 = 0x11EC, 0x1D, 0x17


def _sel(r, p):
    return ((r.get("tls") or {}).get(p) or {}).get("selected_group")


def classify(recs: list[dict]) -> str:
    p1 = {_sel(r, "P1") for r in recs} - {None}
    if HYB in p1:
        return "hybrid"
    if X25519 in p1:
        return "classical_x25519"
    if p1:
        return "classical_other"
    if any(_sel(r, "P3") == P256 for r in recs):
        return "p256_only"
    return "unclassified"


def publisher(image: str) -> str:
    if image.startswith("registry1.dso.mil/"):
        return "iron_bank"
    if image.startswith(("bitnami", "docker.io/bitnami")):
        return "bitnami"
    if image.startswith("cgr.dev/"):
        return "chainguard"
    return "docker_hub_other"


def summarize(files: list[str]) -> dict:
    by_img = collections.defaultdict(list)
    for f in files:
        for line in open(f):
            if line.strip():
                r = json.loads(line)
                if r.get("status") == "ok" and r.get("protocol") == "tls" and "P1" in (r.get("tls") or {}):
                    by_img[r["image"]].append(r)
    classes = {i: classify(rs) for i, rs in by_img.items()}
    eps = [r for rs in by_img.values() for r in rs]
    out = {"images": len(by_img), "endpoints": len(eps),
           "image_class": dict(collections.Counter(classes.values())),
           "image_class_by_publisher": {p: dict(collections.Counter(c for i, c in classes.items() if publisher(i) == p))
                                        for p in sorted({publisher(i) for i in classes})},
           "endpoint_cnsa": {"mlkem1024_P4": sum(_sel(r, "P4") == 0x0202 for r in eps),
                             "secp384r1mlkem1024_P5": sum(_sel(r, "P5") == 0x11ED for r in eps),
                             "either": sum(_sel(r, "P4") == 0x0202 or _sel(r, "P5") == 0x11ED for r in eps)},
           "p256_only_images": sorted(i.split("@")[0] for i, c in classes.items() if c == "p256_only")}
    return out


if __name__ == "__main__":
    d = sys.argv[1]
    groups = {"wave1": f"{d}/results-c2-w[0-9].jsonl", "waves2_5": f"{d}/results-c2-w25-w*.jsonl",
              "proxies": f"{d}/results-c2-px-w*.jsonl"}
    print(json.dumps({k: summarize(sorted(glob.glob(g))) for k, g in groups.items()}, indent=1))
