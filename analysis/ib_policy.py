"""Loop 3: Iron Bank C2 images, their crypto policy (read from the image's files, not run) against their C2 class.

Input: evidence/loop3-policy/ib-crypto-policy.txt from scripts/loop3/crypto-policy-read.sh. Per image: the crypto
policy name (/etc/crypto-policies/config), the Groups line the policy writes for OpenSSL, and whether an
openssl.cnf sets default_properties = fips=yes. Joined with the C2 class from analysis.publisher_matched.load().
Usage: python -m analysis.ib_policy POLICY.txt OUT.json RESULTS.jsonl...
"""
from __future__ import annotations

import json
import sys
from collections import Counter

from analysis.publisher_matched import load


def parse(text: str) -> dict[str, dict]:
    out, cur, f = {}, None, None
    for line in text.splitlines():
        if line.startswith("=== registry"):
            img = line[4:].split()[0]
            cur = out.setdefault(img.split("@")[0], {"policy": None, "groups": None, "fips_properties": False})
            f = None
        elif cur is None:
            continue
        elif line.startswith("--- "):
            f = line[4:].strip()
        elif f in ("/etc/crypto-policies/config", "/etc/crypto-policies/state/current") and line.strip() and not cur["policy"]:
            cur["policy"] = line.strip()
        elif f and f.endswith("opensslcnf.config") and line.strip().lower().startswith("groups"):
            cur["groups"] = line.split("=", 1)[1].strip()
        elif "fips=yes" in line.replace(" ", ""):
            cur["fips_properties"] = True
    return out


def policy_kind(p: dict) -> str:
    if p["policy"]:
        return p["policy"]
    return "openssl.cnf fips=yes, no crypto-policies" if p["fips_properties"] else "no crypto policy"


def main() -> None:
    pol = parse(open(sys.argv[1]).read())
    rows = [r for r in load(sys.argv[3:]) if r["publisher"] == "iron_bank"]
    table = Counter()
    groups_by_policy = {}
    per_image = []
    for r in rows:
        p = pol.get(r["image"], {"policy": None, "groups": None, "fips_properties": False})
        k = policy_kind(p)
        table[(k, r["class"])] += 1
        groups_by_policy.setdefault(k, Counter())[p["groups"] or "-"] += 1
        per_image.append({**r, "policy": k, "policy_groups": p["groups"], "fips_properties": p["fips_properties"]})
    out = {"images": len(rows), "class_by_policy": {f"{k} | {c}": n for (k, c), n in sorted(table.items())},
           "groups_by_policy": {k: dict(v) for k, v in groups_by_policy.items()}, "per_image": per_image}
    json.dump(out, open(sys.argv[2], "w"), indent=1)
    print(json.dumps({k: v for k, v in out.items() if k != "per_image"}, indent=1))


if __name__ == "__main__":
    main()
