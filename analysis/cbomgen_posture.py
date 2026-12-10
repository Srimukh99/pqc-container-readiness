"""cbom-generator posture claims vs handshakes (paper Section 4.3).

Usage: python analysis/cbomgen_posture.py evidence/cbom-2026-12-09/corpus-with-controls.jsonl results/cbom
  (results/cbom = the extracted artifacts/cboms-main.tar.zst)
Prints: SSH components and their cbom:pqc:status per SSH image; the image-level cbom:pqc:readiness_score for hybrid vs
classical TLS images, with the AUC and a percentile-bootstrap 95% interval.
"""
import json
import random
import re
import sys
from pathlib import Path


def walk(o, name, acc):
    if isinstance(o, dict):
        if o.get("name") == name:
            acc.append(o.get("value"))
        for v in o.values():
            walk(v, name, acc)
    elif isinstance(o, list):
        for v in o:
            walk(v, name, acc)


def auc(h, c):
    return sum((x > y) + 0.5 * (x == y) for x in h for y in c) / (len(h) * len(c))


def main(corpus, cbom_dir):
    obs = {}
    for line in open(corpus):
        r = json.loads(line)
        if r["status"] == "ok" and r["pq_by_default"] is not None:
            obs.setdefault((r["image"], r["protocol"]), r["pq_by_default"])
    print("## SSH posture labels")
    wrong = total = 0
    for (img, proto), pq in sorted(obs.items()):
        if proto != "ssh":
            continue
        doc = json.loads((Path(cbom_dir) / f"{re.sub(r'[^A-Za-z0-9._-]', '_', img)}.cbomgen.json").read_text())
        status = None
        for c in doc.get("components", []):
            pp = (c.get("cryptoProperties") or {}).get("protocolProperties") or {}
            if pp.get("type") == "ssh":
                status = {p["name"]: p["value"] for p in c.get("properties", [])}.get("cbom:pqc:status")
        print(f"- {img}: handshake {'hybrid' if pq else 'classical'}, cbom-generator status {status}")
        if status:
            total += 1
            wrong += bool(pq and status == "TRANSITIONAL")
    print(f"\nTRANSITIONAL labels on hybrid-negotiating SSH images: {wrong} of {total} SSH components\n")
    h, c = [], []
    for (img, proto), pq in obs.items():
        if proto != "tls":
            continue
        f = Path(cbom_dir) / f"{re.sub(r'[^A-Za-z0-9._-]', '_', img)}.cbomgen.json"
        if not f.exists():
            continue
        acc = []
        walk(json.loads(f.read_text()), "cbom:pqc:readiness_score", acc)
        if acc:
            (h if pq else c).append(float(acc[0]))
    rng = random.Random(1)
    boots = sorted(auc([rng.choice(h) for _ in h], [rng.choice(c) for _ in c]) for _ in range(5000))
    print(f"## Readiness score: hybrid n={len(h)} mean {sum(h) / len(h):.1f}; classical n={len(c)} mean "
          f"{sum(c) / len(c):.1f}; max {max(h + c):.1f}; AUC {auc(h, c):.2f} "
          f"(bootstrap 95% {boots[125]:.2f}-{boots[4875]:.2f})")


if __name__ == "__main__":
    main(*sys.argv[1:3])
