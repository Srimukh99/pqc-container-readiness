"""Loop 3 M9: products eligible for the product-disjoint holdout, by a fixed rule (docs/loop3-m9-disjoint-holdout.md).

Excluded: every software family measured in any C2 list (wave 1, waves 2-5, proxies, holdout) or in loops 1-2
(corpus/c2.csv, corpus/images.csv), and packaging that is not a TLS server of its own (exporters, operators,
plugins, sidecar tools, init images). Eligible: 'include' products of the frozen Loop 3 universe
(corpus/loop3/candidates.csv) in a server protocol family, kept in the universe's seeded rank order, one row per
family. A fixed list of forks, repackagings and non-servers (corpus/loop3/m9/exclusions.csv, each with its reason)
is removed after. Output: corpus/loop3/m9/eligible.csv (family, product, rank, images).
"""
from __future__ import annotations

import csv
import re
from pathlib import Path

SERVER_FAMILIES = {"web", "database", "messaging", "directory", "mail", "monitoring", "dns", "iot", "vpn"}
NOT_A_SERVER = re.compile(r"(exporter|operator|plugin|init|agent|sidecar|csi|cleaner|dump|renderer|box|template|"
                          r"auth-forward|adapter|indexer|ingress-controller|kubernetes-ingress|console|bridge|"
                          r"alb-|provider-|-k8s|chart|cli|client|tools?$|webhook|controller)")
SUFFIX = re.compile(r"[-_]?(openjdk\d*|alpine|ubi\d*|enterprise|server|native|fips|hsm|latest|management|all|ee|"
                    r"oss|community|\d+(\.\d+)*)$")


def family(product: str) -> str:
    """The server a product is: base_server() when it names a known server (a vendor repackaging of PostgreSQL is
    PostgreSQL), else the first name token after dropping vendor prefixes (gitlab-rails, gitlab-pages -> gitlab)."""
    from corpus.loop3.recipes import base_server
    b = base_server(product)
    if b:
        return b
    p = re.sub(r"^(cp-|bitnami-|p1-|enterprise-|cloud-native-|kube-)", "", product.lower())
    return re.split(r"[-_.]", p)[0] or p


def measured_families(repo: Path) -> set[str]:
    out = set()
    for f in ["corpus/loop3/c2-wave1.csv", "corpus/loop3/c2-w25.csv", "corpus/loop3/c2-proxies.csv",
              "corpus/loop3/holdout/c2-holdout.csv", "corpus/c2.csv", "corpus/images.csv"]:
        p = repo / f
        if not p.exists():
            continue
        for r in csv.DictReader(open(p)):
            sw = r.get("software") or r.get("product") or ""
            if sw:
                out.add(family(sw))
    return out


def eligible(repo: Path) -> list[dict]:
    measured = measured_families(repo)
    seen = set(measured)
    rows = []
    for r in csv.DictReader(open(repo / "corpus/loop3/candidates.csv")):
        if r["decision"] != "include" or r["protocol_family"] not in SERVER_FAMILIES:
            continue
        fam = family(r["product"])
        tokens = {family(t) for t in re.split(r"[-_.]", r["product"].lower()) if len(t) > 2}
        if fam in seen or tokens & seen or NOT_A_SERVER.search(r["product"].lower()):
            continue
        seen.add(fam)
        rows.append({"family": fam, "product": r["product"], "rank": int(r["rank"] or 0), "images": r["images"]})
    return sorted(rows, key=lambda x: x["rank"])


def main() -> None:
    repo = Path(__file__).resolve().parents[1]
    excl = {r["family"] for r in csv.DictReader(open(repo / "corpus/loop3/m9/exclusions.csv"))}
    rows = [r for r in eligible(repo) if r["family"] not in excl]
    out = repo / "corpus/loop3/m9/eligible.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    w = csv.DictWriter(open(out, "w"), fieldnames=["family", "product", "rank", "images"])
    w.writeheader()
    w.writerows(rows)
    print(len(rows), [r["family"] for r in rows])


if __name__ == "__main__":
    main()
