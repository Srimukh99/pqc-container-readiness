"""Score sealed static predictions against measured handshakes, with an 'always classical' baseline.

Only the sealed prediction files count (evidence/*/predictions-batch*.jsonl); the copy embedded in a result
record is ignored, because it can differ from what was sealed. Truth is per TLS endpoint with status ok:
hybrid if P1 selected X25519MLKEM768; classical if P1 selected any other group, or P1 failed but P3 completed
(P-256-only servers). McNemar's exact test compares the predictor with the baseline on the same endpoints.
"""
from __future__ import annotations

import glob
import json
import math
import sys

HYBRID = 0x11EC


def truth(r: dict) -> bool | None:
    if r.get("status") != "ok" or r.get("protocol") != "tls":
        return None
    t = r.get("tls") or {}
    g1 = (t.get("P1") or {}).get("selected_group")
    if g1:
        return g1 == HYBRID
    return False if (t.get("P3") or {}).get("selected_group") else None


def _mcnemar_exact(b: int, c: int) -> float:
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * p)


def _kappa(pairs: list[tuple[bool, bool]]) -> float | None:
    n = len(pairs)
    if not n:
        return None
    po = sum(a == b for a, b in pairs) / n
    pa = sum(a for a, _ in pairs) / n
    pb = sum(b for _, b in pairs) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return None if pe == 1 else round((po - pe) / (1 - pe), 3)


def score(records: list[dict], sealed: dict) -> dict:
    pairs, b, c, unpredicted = [], 0, 0, 0
    for r in records:
        tr = truth(r)
        if tr is None:
            continue
        pred = sealed.get((r["image"], "tls"))
        if pred is None:
            unpredicted += 1
            continue
        pairs.append((pred, tr))
        p_ok, base_ok = pred == tr, (tr is False)
        b += p_ok and not base_ok
        c += base_ok and not p_ok
    return {"n": len(pairs), "correct": sum(p == t for p, t in pairs),
            "baseline_correct": sum(t is False for _, t in pairs), "discordant": (b, c),
            "mcnemar_p": round(_mcnemar_exact(b, c), 4), "kappa": _kappa(pairs),
            "unpredicted_endpoints": unpredicted}


def _v(x: str | None) -> tuple[int, ...]:
    import re
    return tuple(int(n) for n in re.findall(r"\d+", x or "")[:3])


def library_baseline(static: dict) -> bool:
    """A stronger baseline than 'always classical', the naive inventory rule: hybrid iff the system OpenSSL is >= 3.5.
    Go >= 1.24 counts only when the image has no OpenSSL (Go helpers such as gosu are not the TLS server)."""
    ssl = static.get("system_openssl")
    if ssl:
        return _v(ssl) >= (3, 5)
    return any(_v(g) >= (1, 24) for g in (static.get("go_binaries") or {}).values())


def compare(records: list[dict], sealed: dict) -> dict:
    """Per image (first classifiable TLS endpoint): predictor vs the library-version baseline, and per product."""
    first = {}
    for r in records:
        if truth(r) is not None and r["image"] not in first:
            first[r["image"]] = r
    b = c = lib_ok = 0
    prod = {}
    for img, r in first.items():
        tr, pred = truth(r), sealed.get((img, "tls"))
        lib = library_baseline(r.get("static") or {})
        lib_ok += lib == tr
        b += pred == tr and lib != tr
        c += lib == tr and pred != tr
        key = r.get("software") or img.split("@")[0].rsplit(":", 1)[0]
        d = prod.setdefault(key, {"images": 0, "all_correct": True})
        d["images"] += 1
        d["all_correct"] &= pred == tr
    return {"n": len(first), "library_baseline_correct": lib_ok, "discordant_vs_library": (b, c),
            "mcnemar_p_vs_library": round(_mcnemar_exact(b, c), 4),
            "products": len(prod), "products_all_correct": sum(d["all_correct"] for d in prod.values()),
            "by_product": prod}


def load_sealed(pattern: str) -> dict:
    out = {}
    for f in glob.glob(pattern):
        for line in open(f):
            if line.strip():
                p = json.loads(line)
                out[(p["image"], p["protocol"])] = p["label"]
    return out


def main(argv: list[str]) -> None:
    sealed = load_sealed(argv[1])
    recs = [json.loads(l) for f in argv[2:] for l in open(f) if l.strip()]
    s = score(recs, sealed)
    by_image = {}
    for r in recs:
        if truth(r) is not None:
            by_image.setdefault(r["image"], []).append(r)
    s_img = score([rs[0] for rs in by_image.values()], sealed)
    print(json.dumps({"per_endpoint": s, "per_image_first_endpoint": s_img, "vs_library_baseline": compare(recs, sealed)},
                     indent=1))


if __name__ == "__main__":
    main(sys.argv)
