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
    "monitoring": ["exporter", "alertmanager", "pushgateway", "prometheus", "loki", "tempo", "jaeger", "otel",
                   "opentelemetry", "zabbix", "thanos", "mimir", "victoriametrics", "telegraf", "fluent", "vector"],
    "web": ["nginx", "httpd", "haproxy", "traefik", "envoy", "caddy", "tomcat", "jetty", "lighttpd", "varnish",
            "openresty", "kong", "apisix", "ingress", "istio", "linkerd", "wildfly", "tomee", "undertow", "registry",
            "harbor", "vault", "consul", "grafana", "prometheus", "jenkins", "gitea", "gitlab", "nextcloud", "wordpress"],
}


@dataclass
class Rules:
    exclude: dict[str, str]            # name -> reason
    s7: list[tuple[str, str]]          # (product, family)
    patterns: list[tuple["re.Pattern[str]", str]] = field(default_factory=list)   # (regex, reason)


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
    rank: int | None = None
    wave: int | None = None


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
    patterns = []
    for line in f.get("exclude-pattern", "").splitlines():
        rx, _, why = line.partition("  ")
        if rx.strip():
            patterns.append((re.compile(rx.strip()), why.strip() or "not a network service"))
    return Rules(exclude, s7, patterns)


_VARIANT_SUFFIX = re.compile(r"-(unprivileged|oss|ce|community|server|alpine|slim|debian|ubi\d*|rhel\d*)$")


def canonical_product(name: str) -> str:
    """Collapse registry-mirror and packaging variants onto the upstream product name
    (mirrored-library-nginx, nginx-unprivileged -> nginx; coredns-coredns -> coredns)."""
    n = name.lower()
    n = re.sub(r"^mirrored-(library-)?", "", n)
    parts = n.split("-")
    if len(parts) % 2 == 0 and parts[: len(parts) // 2] == parts[len(parts) // 2:]:
        n = "-".join(parts[: len(parts) // 2])          # coredns-coredns -> coredns
    prev = None
    while prev != n:
        prev, n = n, _VARIANT_SUFFIX.sub("", n)
    return n


def protocol_family(product: str) -> str:
    p = product.lower()
    for fam, kws in FAMILY_KEYWORDS.items():
        if any(k in p for k in kws):
            return fam
    return "other"


_VERSIONISH = re.compile(r"^v?\d+(\.[\dx]+)*([-_.].*)?$")
GENERIC_NAMES = {"ui", "frontend", "backend", "web", "webapp", "app", "api", "server", "service", "worker", "proxy",
                 "router", "agent", "operator", "controller", "db", "database", "gateway", "core", "portal", "engine",
                 "manager", "console", "dashboard", "scheduler", "client", "admin", "auth", "infrastructure",
                 "floating", "main", "platform", "base-app"}


def entry_product(e: SourceEntry) -> str:
    """Product name for one catalogue entry. A version-only leaf (boundary/0.20) takes its parent's name; a generic
    leaf (kasten/frontend, temporalio/ui) is prefixed with its parent so unrelated vendors never merge."""
    parts = [p for p in e.image.split(":")[0].split("/") if p] if e.image else []
    leaf = e.name.lower()
    parent = parts[-2].lower() if len(parts) >= 2 else ""
    if _VERSIONISH.match(leaf) and parent:
        return canonical_product(parent)
    base = canonical_product(leaf)
    if base in GENERIC_NAMES and parent and parent not in ("library", "ironbank", "registry1.dso.mil"):
        return f"{canonical_product(parent)}-{base}"
    return base


def build_candidates(entries: list[SourceEntry], aliases: dict[str, str], rules: Rules) -> list[Candidate]:
    by: dict[str, Candidate] = {}
    s7fam = dict(rules.s7)
    for e in entries:
        base = entry_product(e)
        prod = aliases.get(e.name.lower()) or aliases.get(base, base)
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


def rule_decide(cands: list[Candidate], rules: Rules | None = None) -> None:
    """Pre-registered first pass (RULES.md 'Inclusion rule'). Every product with a public image is an application
    unless an exclude-pattern names it as an OS base, language runtime or SDK, CLI/tool, build helper or one-shot
    job. Whether an application actually listens is decided in the lab (no listener -> reported, not dropped
    silently). The family label is kept for analysis only. Human review may move rows with a written reason."""
    pats = rules.patterns if rules else []
    for c in cands:
        if c.decision:
            continue
        hit = next((why for rx, why in pats if rx.search(c.product)), None)
        if not c.images:
            c.decision, c.reason = "exclude", "no public image in any source"
        elif hit:
            c.decision, c.reason = "exclude", hit
        else:
            c.decision, c.reason = "include", f"application ({c.protocol_family})"


ANCHOR_SOURCES = {"S1", "S7"}


def _h(seed: str, name: str) -> str:
    return hashlib.sha256(f"{seed}:{name}".encode()).hexdigest()


def assign_waves(cands: list[Candidate], size: int = 500, seed: str = "loop3") -> None:
    """Pre-registered order (RULES.md 'Waves'). Anchor tier first: products published both in Iron Bank and
    elsewhere (cross-publisher comparison), Docker official images (S1) and the protocol-breadth list (S7).
    Then the rest in a seeded random order, stratified so every prefix holds federal-only and enterprise-only
    products in proportion to their pool sizes. Wave k is ranks (k-1)*size+1 .. k*size, so growing the corpus
    only ever appends; earlier picks never change."""
    inc = [c for c in cands if c.decision == "include"]
    for c in cands:
        c.rank = c.wave = None

    def anchor(c):
        m = set(c.sources)
        return ("S8" in m and len(m - {"S8"}) > 0) or bool(m & ANCHOR_SOURCES)

    anchors = sorted((c for c in inc if anchor(c)), key=lambda c: _h(seed, c.product))
    pools: dict[str, list[Candidate]] = {}
    for c in inc:
        if not anchor(c):
            pools.setdefault("federal" if "S8" in c.sources else "enterprise", []).append(c)
    keyed = []
    for pool in pools.values():
        pool.sort(key=lambda c: _h(seed, c.product))
        keyed += [((k + 0.5) / len(pool), _h(seed, c.product), c) for k, c in enumerate(pool)]
    order = anchors + [c for _, _, c in sorted(keyed, key=lambda t: (t[0], t[1]))]
    for r, c in enumerate(order, 1):
        c.rank, c.wave = r, (r - 1) // size + 1


COLUMNS = ["product", "images", "sources", "memberships", "max_pulls", "protocol_family", "decision", "reason",
           "condition", "run_args", "starttls", "rank", "wave"]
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
                        "decision": c.decision, "reason": c.reason, "condition": "", "run_args": "", "starttls": "",
                        "rank": c.rank or "", "wave": c.wave or ""})


def freeze(decided_csv: Path, out_csv: Path, s8_terms: Path | None = None, max_wave: int | None = None,
           pinned: dict[str, str] | None = None, min_wave: int = 1) -> str:
    """Refuse undecided rows; write included images (of waves 1..max_wave, or all) as run rows; return the
    SHA-256 of the written file."""
    with open(decided_csv, newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["decision"] = (r.get("decision") or "").strip()
        if max_wave is not None and r["decision"] == "include":
            w = (r.get("wave") or "").strip()
            if not w:
                raise ValueError(f"{r['product']}: included but has no wave (re-run candidates --rule-decide)")
            if int(w) > max_wave or int(w) < min_wave:
                r["decision"] = "later"
    blank = [r["product"] for r in rows if r["decision"] not in ("include", "exclude", "later")]
    if blank:
        raise ValueError(f"undecided rows: {blank[:10]}{'…' if len(blank) > 10 else ''}")
    noimg = [r["product"] for r in rows if r["decision"] == "include" and not (r.get("images") or "").strip()]
    if noimg:
        raise ValueError(f"included products with no images (add an image or exclude): {noimg}")
    s8 = [r["product"] for r in rows if r["decision"] == "include" and "S8" in (r.get("sources") or "").split("|")]
    if s8:
        ok = False
        if s8_terms and Path(s8_terms).exists():
            acks = list(csv.DictReader(open(s8_terms, newline="")))
            ok = any((a.get("terms_read_by") or "").strip() and (a.get("terms_read_on") or "").strip() for a in acks)
        if not ok:
            raise ValueError("S8 (government-hardened) images included, but no signed terms acknowledgement "
                             "(S8-TERMS.csv with terms_read_by and terms_read_on): the user must read the registry's terms first")
    out, unavailable = [], []
    for r in rows:
        if r["decision"] != "include":
            continue
        imgs = [i for i in r["images"].split("|") if i]
        srcs = r["sources"].split("|")
        if len(srcs) != len(imgs):
            raise ValueError(f"{r['product']}: sources must list one stratum per image")
        for i, img in enumerate(imgs):
            if pinned is not None:
                if img not in pinned:
                    unavailable.append({"image": img, "stratum": srcs[i], "software": r["product"]})
                    continue
                img = pinned[img]
            out.append({"image": img, "stratum": srcs[i] if i < len(srcs) else srcs[-1], "software": r["product"],
                        "condition": r.get("condition") or "C0", "run_args": r.get("run_args") or "",
                        "notes": f"loop 3; family={r['protocol_family']}; memberships={r.get('memberships', '')}",
                        "starttls": r.get("starttls") or ""})
    with open(out_csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["image", "stratum", "software", "condition", "run_args", "notes", "starttls"])
        w.writeheader()
        w.writerows(out)
    if pinned is not None:
        with open(Path(out_csv).with_name(Path(out_csv).stem + "-unavailable.csv"), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["image", "stratum", "software"])
            w.writeheader()
            w.writerows(unavailable)
    return hashlib.sha256(Path(out_csv).read_bytes()).hexdigest()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("candidates")
    c.add_argument("--sources", type=Path, default=Path("corpus/loop3/sources"))
    c.add_argument("--out", type=Path, default=Path("corpus/loop3/candidates.csv"))
    c.add_argument("--rule-decide", action="store_true", help="apply the pre-registered inclusion rule and waves")
    c.add_argument("--wave-size", type=int, default=500)
    c.add_argument("--seed", default="loop3-2026-12-12")
    fz = sub.add_parser("freeze")
    fz.add_argument("decided", type=Path)
    fz.add_argument("out", type=Path)
    fz.add_argument("--s8-terms", type=Path, default=Path("corpus/loop3/S8-TERMS.csv"))
    fz.add_argument("--max-wave", type=int, default=None, help="freeze only waves 1..N")
    fz.add_argument("--min-wave", type=int, default=1)
    fz.add_argument("--pinned", type=Path, default=None, help="image -> ref@digest CSV (resolve merge)")
    a = ap.parse_args()
    here = Path(__file__).parent
    if a.cmd == "candidates":
        rules = load_rules(here / "RULES.md")
        entries = [SourceEntry(**json.loads(line)) for p in sorted(a.sources.glob("*.jsonl"))
                   for line in p.read_text().splitlines() if line.strip()]
        from corpus.loop3.fetch import load_raw_dir
        entries += load_raw_dir(a.sources / "raw")
        entries += [SourceEntry("S7", name, "") for name, _ in rules.s7]
        aliases = yaml.safe_load((here / "aliases.yaml").read_text()) or {}
        cands = build_candidates(entries, aliases, rules)
        if a.rule_decide:
            rule_decide(cands, rules)
            assign_waves(cands, size=a.wave_size, seed=a.seed)
        write_candidates(cands, a.out)
        print(f"{len(cands)} products; {sum(c.decision == 'include' for c in cands)} included, "
              f"{sum(c.decision == 'exclude' for c in cands)} excluded, "
              f"{sum(c.decision == '' for c in cands)} undecided -> {a.out}")
    else:
        pinned = None
        if a.pinned:
            pinned = {r["image"]: r["pinned"] for r in csv.DictReader(open(a.pinned, newline=""))}
        print(freeze(a.decided, a.out, a.s8_terms, a.max_wave, pinned, a.min_wave))


if __name__ == "__main__":
    main()
