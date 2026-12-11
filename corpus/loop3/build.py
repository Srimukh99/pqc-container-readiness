"""Loop 3 corpus builder: merge public source lists into products, apply the written rules, freeze.

Usage:
  python -m corpus.loop3.build candidates --sources corpus/loop3/sources --out corpus/loop3/candidates.csv
  (human fills decision/reason/condition/run_args/starttls for undecided rows)
  python -m corpus.loop3.build freeze corpus/loop3/candidates.csv corpus/loop3/c4.csv
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from corpus.loop3.fetch import SourceEntry

FAMILY_KEYWORDS = {
    "database": ["postgres", "mysql", "mariadb", "mongo", "redis", "valkey", "cassandra", "couchdb", "couchbase",
                 "neo4j", "arangodb", "rethinkdb", "influxdb", "clickhouse", "cockroach", "etcd", "memcached",
                 "elasticsearch", "opensearch", "solr", "timescale", "percona", "scylla", "tidb", "vitess", "dragonfly",
                 "keydb", "questdb", "surrealdb", "yugabyte", "minio", "zookeeper"],
    "messaging": ["kafka", "rabbitmq", "nats", "pulsar", "activemq", "artemis", "redpanda", "nsq", "zeromq"],
    "iot": ["mosquitto", "emqx", "hivemq", "vernemq", "mqtt"],
    "mail": ["postfix", "dovecot", "exim", "mailu", "maddy", "stalwart"],
    "directory": ["openldap", "389-ds", "ldap", "keycloak", "dex", "authelia"],
    "dns": ["unbound", "knot", "bind9", "coredns", "powerdns", "dnsmasq"],
    "vpn": ["strongswan", "libreswan", "openvpn", "wireguard", "headscale"],
    "web": ["nginx", "httpd", "haproxy", "traefik", "envoy", "caddy", "tomcat", "jetty", "lighttpd", "varnish",
            "openresty", "kong", "apisix", "ingress", "istio", "linkerd", "wildfly", "tomee", "undertow", "registry",
            "harbor", "vault", "consul", "grafana", "prometheus", "jenkins", "gitea", "gitlab", "nextcloud", "wordpress"],
}


@dataclass
class Rules:
    exclude: dict[str, str]            # name -> reason
    s7: list[tuple[str, str]]          # (product, family)


@dataclass
class Candidate:
    product: str
    images: list[str] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)          # distinct, in order of appearance
    image_sources: list[str] = field(default_factory=list)    # parallel to images
    max_pulls: int | None = None
    protocol_family: str = "other"
    decision: str = ""
    reason: str = ""


def _fences(text: str) -> dict[str, str]:
    return {m.group(1): m.group(2) for m in re.finditer(r"```([\w-]+)\n(.*?)```", text, re.S)}


def load_rules(path: Path) -> Rules:
    f = _fences(Path(path).read_text())
    exclude = {}
    for key, why in (("exclude-os", "OS/base image"), ("exclude-runtime", "language runtime or build tool"),
                     ("exclude-cli", "CLI/tool, no server")):
        for n in f.get(key, "").split():
            exclude[n] = why
    s7 = [tuple(line.split()[:2]) for line in f.get("s7", "").splitlines() if len(line.split()) >= 2]
    return Rules(exclude, s7)


def protocol_family(product: str) -> str:
    p = product.lower()
    for fam, kws in FAMILY_KEYWORDS.items():
        if any(k in p for k in kws):
            return fam
    return "other"


def build_candidates(entries: list[SourceEntry], aliases: dict[str, str], rules: Rules) -> list[Candidate]:
    by: dict[str, Candidate] = {}
    s7fam = dict(rules.s7)
    for e in entries:
        prod = aliases.get(e.name.lower(), e.name.lower())
        c = by.setdefault(prod, Candidate(prod, protocol_family=s7fam.get(prod) or protocol_family(prod)))
        if e.source not in c.sources:
            c.sources.append(e.source)
        if e.image and e.image not in c.images:
            c.images.append(e.image)
            c.image_sources.append(e.source)
        if e.pulls is not None:
            c.max_pulls = max(c.max_pulls or 0, e.pulls)
    for c in by.values():
        if c.product in rules.exclude:
            c.decision, c.reason = "exclude", rules.exclude[c.product]
        elif UBI_BASE.match(c.product):
            c.decision, c.reason = "exclude", "OS/base image"
    return sorted(by.values(), key=lambda c: (-(c.max_pulls or 0), c.product))


COLUMNS = ["product", "images", "sources", "memberships", "max_pulls", "protocol_family", "decision", "reason",
           "condition", "run_args", "starttls"]
UBI_BASE = re.compile(r"^ubi\d*(-minimal|-micro|-init)?$")


def write_candidates(cands: list[Candidate], out: Path) -> None:
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        for c in cands:
            w.writerow({"product": c.product, "images": "|".join(c.images),
                        "sources": "|".join(c.image_sources if c.images else c.sources),
                        "memberships": "|".join(c.sources),
                        "max_pulls": c.max_pulls or "", "protocol_family": c.protocol_family,
                        "decision": c.decision, "reason": c.reason, "condition": "", "run_args": "", "starttls": ""})


def freeze(decided_csv: Path, out_csv: Path) -> str:
    """Refuse undecided rows; write included images as run rows; return the SHA-256 of the written file."""
    with open(decided_csv, newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["decision"] = (r.get("decision") or "").strip()
    blank = [r["product"] for r in rows if r["decision"] not in ("include", "exclude")]
    if blank:
        raise ValueError(f"undecided rows: {blank[:10]}{'…' if len(blank) > 10 else ''}")
    noimg = [r["product"] for r in rows if r["decision"] == "include" and not (r.get("images") or "").strip()]
    if noimg:
        raise ValueError(f"included products with no images (add an image or exclude): {noimg}")
    out = []
    for r in rows:
        if r["decision"] != "include":
            continue
        imgs = [i for i in r["images"].split("|") if i]
        srcs = r["sources"].split("|")
        if len(srcs) != len(imgs):
            raise ValueError(f"{r['product']}: sources must list one stratum per image")
        for i, img in enumerate(imgs):
            out.append({"image": img, "stratum": srcs[i] if i < len(srcs) else srcs[-1], "software": r["product"],
                        "condition": r.get("condition") or "C0", "run_args": r.get("run_args") or "",
                        "notes": f"loop 3; family={r['protocol_family']}; memberships={r.get('memberships', '')}",
                        "starttls": r.get("starttls") or ""})
    with open(out_csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["image", "stratum", "software", "condition", "run_args", "notes", "starttls"])
        w.writeheader()
        w.writerows(out)
    return hashlib.sha256(Path(out_csv).read_bytes()).hexdigest()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("candidates")
    c.add_argument("--sources", type=Path, default=Path("corpus/loop3/sources"))
    c.add_argument("--out", type=Path, default=Path("corpus/loop3/candidates.csv"))
    fz = sub.add_parser("freeze")
    fz.add_argument("decided", type=Path)
    fz.add_argument("out", type=Path)
    a = ap.parse_args()
    here = Path(__file__).parent
    if a.cmd == "candidates":
        rules = load_rules(here / "RULES.md")
        entries = [SourceEntry(**json.loads(line)) for p in sorted(a.sources.glob("*.jsonl"))
                   for line in p.read_text().splitlines() if line.strip()]
        entries += [SourceEntry("S7", name, "") for name, _ in rules.s7]
        aliases = yaml.safe_load((here / "aliases.yaml").read_text()) or {}
        cands = build_candidates(entries, aliases, rules)
        write_candidates(cands, a.out)
        print(f"{len(cands)} products; {sum(c.decision == 'exclude' for c in cands)} auto-excluded; "
              f"{sum(c.decision == '' for c in cands)} for review -> {a.out}")
    else:
        print(freeze(a.decided, a.out))


if __name__ == "__main__":
    main()
