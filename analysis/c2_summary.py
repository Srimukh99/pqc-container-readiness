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


ORDER = ["hybrid_preferred", "hybrid_supported_not_preferred", "classical_x25519", "classical_other", "p256_only",
         "inconclusive"]


def classify_v2(recs: list[dict]) -> str:
    """Image class from the shared harness classifier (completed handshakes only, timeouts inconclusive,
    support vs preference). Best endpoint wins."""
    from harness.record import EndpointRecord, classify_endpoint
    return min((classify_endpoint(EndpointRecord.from_json(json.dumps(r)))["class"] for r in recs), key=ORDER.index)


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
    classes_v2 = {i: classify_v2(rs) for i, rs in by_img.items()}
    eps = [r for rs in by_img.values() for r in rs]
    out = {"images": len(by_img), "endpoints": len(eps),
           "image_class": dict(collections.Counter(classes.values())),
           "image_class_v2": dict(collections.Counter(classes_v2.values())),
           "image_class_by_publisher": {p: dict(collections.Counter(c for i, c in classes.items() if publisher(i) == p))
                                        for p in sorted({publisher(i) for i in classes})},
           "endpoint_cnsa": {"mlkem1024_P4": sum(_sel(r, "P4") == 0x0202 for r in eps),
                             "secp384r1mlkem1024_P5": sum(_sel(r, "P5") == 0x11ED for r in eps),
                             "either": sum(_sel(r, "P4") == 0x0202 or _sel(r, "P5") == 0x11ED for r in eps)},
           "p256_only_images": sorted(i.split("@")[0] for i, c in classes.items() if c == "p256_only")}
    return out


def p7_check(p256_images: set[str], files: list[str]) -> dict:
    """For each P-256-only image: did it accept SecP256r1MLKEM768 (0x11EB) under the opt-in probe P7?"""
    seen = collections.defaultdict(set)
    for f in files:
        for line in open(f):
            if line.strip():
                r = json.loads(line)
                seen[r["image"].split("@")[0]].add(_sel(r, "P7"))
    covered = [i for i in p256_images if i in seen]
    return {"p256_only": len(p256_images), "covered_by_P7": len(covered),
            "accept_secp256r1mlkem768": sum(0x11EB in seen[i] for i in covered),
            "pick_p256": sum(P256 in seen[i] for i in covered)}


if __name__ == "__main__":
    if len(sys.argv) > 2 or sys.argv[1].endswith(".jsonl"):   # explicit result files, e.g. the holdout
        print(json.dumps(summarize(sys.argv[1:]), indent=1))
        sys.exit(0)
    d = sys.argv[1]
    groups = {"wave1": f"{d}/results-c2-w[0-9].jsonl", "waves2_5": f"{d}/results-c2-w25-w*.jsonl",
              "proxies": f"{d}/results-c2-px-w*.jsonl"}
    out = {k: summarize(sorted(glob.glob(g))) for k, g in groups.items()}
    p256 = {x for v in out.values() for x in v["p256_only_images"]}
    out["p7_check"] = p7_check(p256, sorted(glob.glob(f"{d}/results-c2-p7-w*.jsonl")))
    print(json.dumps(out, indent=1))
