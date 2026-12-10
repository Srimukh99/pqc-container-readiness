"""Versioned defaults table applied to an existing CBOM/SBOM (reviewer: "score what tools do emit").

Question: a CBOM tool already records package and runtime versions. If a consumer applies a small, documented
table of library, runtime, distribution-policy and application defaults to *that inventory alone*, how often does
the result match the handshake? Every claim is marked "assumed" with the table row that produced it.

Inputs per image: the cdxgen 13.9.0 CBOM (results/cbom/<safe>.cdxgen139-docker.json), optionally the fixed
cbomkit-theia CBOM (<safe>.theia-rebased.json) for groups a file states, and the service name (nginx, mysql, ...),
which an operator knows. Output: results/defaults-resolver.json and a markdown summary on stdout.

The table rows come from vendor documentation, cited per row; they were NOT fitted to our handshakes, but they were
written after the handshakes were seen, so the agreement reported is in-sample. The out-of-sample test is the
second snapshot.
Usage: python -m cbom.defaults_resolver --corpus results/corpus-with-controls.jsonl --cbom results/cbom
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

HYBRID_TLS = ["X25519MLKEM768", "x25519"]  # head of the default list; only the first group matters here
CLASSICAL_TLS = ["x25519", "secp256r1"]

# (row id, description, source) - every assumption cites one of these
ROWS = {
    "openssl>=3.5": ("OpenSSL 3.5+ default groups put X25519MLKEM768 first",
                     "OpenSSL 3.5.0 release notes / CHANGES.md (Apr 2025)"),
    "openssl<3.5": ("OpenSSL 3.0-3.4 implement no ML-KEM", "OpenSSL 3.5.0 release notes"),
    "go>=1.24": ("Go crypto/tls enables X25519MLKEM768 by default from 1.24", "Go 1.24 release notes"),
    "go<1.24": ("Go before 1.24 has no ML-KEM by default", "Go 1.24 release notes"),
    "jdk>=25.0.5": ("JDK 25.0.5 backports hybrid TLS 1.3 groups, enabled and most preferred (JDK-8314323)",
                    "Oracle JDK 25.0.5 release notes; OpenJDK 25.0.5 backports"),
    "jdk<25.0.5": ("JDK 21 and 25 before 25.0.5 have no hybrid group", "JEP 527; JDK 25.0.5 release notes"),
    "node>=22.20|24": ("Node.js 22.20.0+ and 24.x bundle OpenSSL 3.5", "Node.js v22.20.0 and v24 release notes"),
    "node<22.20": ("Node.js 20.x and 22 before 22.20 bundle OpenSSL 3.0", "Node.js release notes"),
    "el10-policy": ("RHEL 10 DEFAULT crypto policy lists the ML-KEM hybrids first",
                    "crypto-policies el10 opensslcnf back-end (DEFAULT)"),
    "el9-policy": ("RHEL 9 / Amazon Linux 2023 DEFAULT policy lists no hybrid group",
                   "crypto-policies el9 / amzn2023 opensslcnf back-end (DEFAULT)"),
    "mysql<26": ("MySQL 9.x set_ecdh() fixes groups to P-256, P-384, P-521",
                 "mysql-server include/dh_ecdh_config.h, tag mysql-9.7.4, lines 296-319"),
    "mysql>=26": ("MySQL 26 set_ecdh() default puts the ML-KEM hybrids first when tls_kex is empty",
                  "MySQL 26.10 source, include/dh_ecdh_config.h"),
    "openssh>=8.5": ("OpenSSH 8.5+ servers support sntrup761x25519 (10.0+: mlkem768x25519)",
                     "OpenSSH 8.5 and 10.0 release notes"),
    "el9-ssh-policy": ("RHEL 9 / AL2023 DEFAULT sshd policy lists no PQ KEX", "crypto-policies opensshserver back-end"),
    "stated": ("Groups stated in a configuration file (fixed cbomkit-theia tlsGroups)", "the image's own file"),
    "postgres": ("PostgreSQL sets its own group list: ssl_groups default X25519:prime256v1 (18), "
                 "ssl_ecdh_curve prime256v1 before 18", "PostgreSQL 18 documentation, ssl_groups"),
    "influxdb2": ("InfluxDB 2 sets Go CurvePreferences to P-521, P-384, P-256 in its server code (no X25519, no hybrid)",
                  "influxdb cmd/influxd/launcher/launcher.go"),
    "envoy<1.37": ("Envoy sets its own ECDH curves (default X25519, P-256); hybrid groups recognised only from "
                   "1.37.6 builds", "Envoy TlsParameters.ecdh_curves; HashiCorp Consul PQ TLS compatibility table"),
}
# Service names that mean "an OpenSSL-linked server with no group list of its own" (layers 1-3 decide).
OPENSSL_SERVERS = {"nginx", "httpd", "haproxy", "redis", "mongo", "memcached", "mosquitto", "mariadb", "python",
                   "kong", "sshd", "wordpress"}
JAVA_SERVERS = {"java", "elasticsearch", "tomcat", "jetty", "keycloak", "jenkins"}
GO_SERVERS = {"go", "traefik", "portainer", "caddy", "vault", "registry", "grafana", "prometheus",
              "nats", "gitea", "consul", "chronograf", "kapacitor", "telegraf", "nats-streaming"}
ERLANG_SERVERS = {"rabbitmq", "couchdb"}


def ver(s: str | None) -> tuple[int, ...] | None:
    """Upstream version from a package version string: '1:3.5.9-1.el9_9' -> (3,5,9); 'v1.27.4' -> (1,27,4)."""
    if not s:
        return None
    s = s.split(":", 1)[-1].lstrip("v")
    m = re.match(r"(\d+)\.(\d+)(?:\.(\d+))?(?:\.(\d+))?", s)
    return tuple(int(x) for x in m.groups() if x is not None) if m else None


def inventory(cbom: dict) -> dict:
    """The versions a consumer can read from cdxgen's own components."""
    inv: dict = {"openssl": [], "crypto_policies": None, "go": [], "java": [], "node": [], "mysql": [], "openssh": [],
                 "postgres": [], "envoy": [], "erlang": [], "influxdb": [], "servers": set()}
    for c in cbom.get("components", []):
        n, v = (c.get("name") or ""), c.get("version")
        if not v or v == "None":
            continue
        purl = c.get("purl") or ""
        if n in ("openssl", "openssl-libs", "libssl3", "libssl3t64", "libssl") or re.match(r"openssl-\d+(\.\d+)?-libssl$", n):
            inv["openssl"].append(ver(v))
        elif n == "crypto-policies":
            inv["crypto_policies"] = v
        elif n == "stdlib" and str(v).startswith("v1."):
            inv["go"].append(ver(v))
        elif n == "go" and re.match(r"1\.\d+", str(v)):
            inv["go"].append(ver(v))
        elif n == "java":
            inv["java"].append(ver(v))
        elif n in ("node", "nodejs"):
            inv["node"].append(ver(v))
        elif n.startswith("mysql-community-server"):
            inv["mysql"].append(ver(v))
        elif n in ("influxdb2", "influxdb") and not purl.startswith("pkg:golang"):
            inv["influxdb"].append(ver(v))
        elif n in ("openssh-server", "openssh"):
            inv["openssh"].append(ver(v))
        elif (re.match(r"postgresql(-?\d+)?(-server)?$", n) or n == "postgres") and "arch=source" not in (c.get("purl") or ""):
            # a Debian "source" entry is the origin of a client library (libpq), not an installed server
            inv["postgres"].append(ver(v))
        elif n == "envoy" and not purl.startswith("pkg:golang"):  # a Go module named envoy is not the proxy
            inv["envoy"].append(ver(v))
        elif n in ("erlang", "erlang-base", "erts", "esl-erlang", "rabbitmq-server", "couchdb"):
            inv["erlang"].append(ver(v))
        for srv in ("nginx", "httpd", "apache2", "haproxy", "redis-server", "redis", "mongodb-org-server",
                    "memcached", "mosquitto", "mariadb-server", "openresty"):
            if n == srv:
                inv["servers"].add(srv)
    for k in ("openssl", "go", "java", "node", "mysql", "openssh", "postgres", "envoy", "erlang", "influxdb"):
        inv[k] = sorted({x for x in inv[k] if x})
    inv["servers"] = sorted(inv["servers"])
    return inv


def infer_service(inv: dict) -> str:
    """Guess which process terminates TLS from the inventory alone (no operator knowledge)."""
    if inv["mysql"]:
        return "mysql"
    if inv["postgres"]:
        return "postgres"
    if inv["envoy"]:
        return "envoy"
    if inv["influxdb"]:
        return "influxdb"
    if inv["erlang"]:
        return "rabbitmq"
    if inv["java"]:
        return "java"
    if inv["node"]:
        return "node"
    if inv["servers"]:
        return "nginx"
    if inv["go"] and not inv["openssl"]:
        return "go"
    if inv["go"] and inv["openssl"]:
        return "go"  # a Go server image that also ships a system libssl
    return "nginx" if inv["openssl"] else ""


def stated_groups(theia: dict | None) -> list[str] | None:
    if not theia:
        return None
    for c in theia.get("components", []):
        pp = (c.get("cryptoProperties") or {}).get("protocolProperties") or {}
        for cs in pp.get("cipherSuites") or []:
            if cs.get("tlsGroups"):
                return [g.split("@")[0] if isinstance(g, str) else g for g in cs["tlsGroups"]]
    return None


def resolve(service: str, proto: str, inv: dict, stated: list[str] | None) -> tuple[bool | None, str]:
    """(pq_by_default, row id). None = the table has no row for what the inventory shows."""
    policy = inv["crypto_policies"] or ""
    el10 = ".el10" in policy
    el9 = ".el9" in policy or "amzn2023" in policy
    if proto == "ssh":
        if el9:
            return False, "el9-ssh-policy"
        if inv["openssh"]:
            return inv["openssh"][-1] >= (8, 5), "openssh>=8.5"
        return None, "no openssh version in inventory"
    if service == "postgres":
        return False, "postgres"
    if service == "influxdb":
        return False, "influxdb2"
    if service == "envoy":
        if inv["envoy"] and inv["envoy"][-1] >= (1, 37):
            return None, "envoy>=1.37 (no documented default)"
        return False, "envoy<1.37"
    if service in ERLANG_SERVERS:
        return None, "no row for Erlang/OTP"
    if service == "mysql" and inv["mysql"]:
        return (True, "mysql>=26") if inv["mysql"][-1] >= (26,) else (False, "mysql<26")
    if service in JAVA_SERVERS:
        if not inv["java"]:
            return None, "no java version in inventory"
        j = inv["java"][-1]
        return (j >= (25, 0, 5) and j[0] < 26) or j >= (27,), ("jdk>=25.0.5" if j >= (25, 0, 5) else "jdk<25.0.5")
    if service in GO_SERVERS:
        if not inv["go"]:
            return None, "no Go version in inventory"
        return (True, "go>=1.24") if inv["go"][-1] >= (1, 24) else (False, "go<1.24")
    if service == "node":
        if not inv["node"]:
            return None, "no node version in inventory"
        n = inv["node"][-1]
        ok = n >= (24,) or (n[0] == 22 and n >= (22, 20))
        return ok, ("node>=22.20|24" if ok else "node<22.20")
    # OpenSSL-based servers: stated groups > distribution policy > library default
    if stated:
        return stated[0].upper().startswith(("X25519MLKEM", "SECP256R1MLKEM", "SECP384R1MLKEM")), "stated"
    if el10:
        return True, "el10-policy"
    if el9:
        return False, "el9-policy"
    if not inv["openssl"]:
        return None, "no OpenSSL version in inventory"
    return (True, "openssl>=3.5") if inv["openssl"][-1] >= (3, 5) else (False, "openssl<3.5")


def load_cbom(path: Path):
    try:
        return json.loads(path.read_text())
    except Exception:
        return None


def predict(image: str, proto: str, software: str, cbom_dir: Path, mode: str):
    safe = re.sub(r"[^A-Za-z0-9._-]", "_", image)
    cbom = load_cbom(cbom_dir / f"{safe}.cdxgen139-docker.json")
    theia = load_cbom(cbom_dir / f"{safe}.theia-rebased.json")
    if cbom is None:
        return None, "no cdxgen CBOM (tool failed)", {}, ""
    inv = inventory(cbom)
    service = {"oracle": software, "inferred": infer_service(inv), "none": ""}[mode]
    pred, row = resolve(service, proto, inv, stated_groups(theia))
    return pred, row, inv, service


def wilson(k: int, n: int, z: float = 1.96) -> str:
    if not n:
        return "–"
    import math
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return f"{100 * max(0, c - h):.0f}–{100 * min(1, c + h):.0f}%"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", default="results/corpus.jsonl",
                    help="measured records (jsonl), or an image list (csv) to write predictions only")
    ap.add_argument("--cbom", default="results/cbom")
    ap.add_argument("--conditions", default="C0,C1-runtime",
                    help="comma list; controls (S0-control) are always kept apart")
    ap.add_argument("--out", default="results/defaults-resolver.json")
    a = ap.parse_args()
    cbom_dir = Path(a.cbom)
    if a.corpus.endswith(".csv"):  # predict before measuring
        import csv
        preds = []
        for row in csv.DictReader(open(a.corpus)):
            for mode in ("oracle", "inferred", "none"):
                pred, rowid, inv, svc = predict(row["image"], "tls", row["software"], cbom_dir, mode)
                preds.append({"image": row["image"], "mode": mode, "service": svc, "assumed": pred, "row": rowid})
        Path(a.out).write_text(json.dumps(preds, indent=1))
        print(f"wrote {len(preds)} predictions to {a.out}")
        return
    conds = set(a.conditions.split(","))
    eps = []
    for line in open(a.corpus):
        r = json.loads(line)
        if r.get("status") != "ok" or r.get("condition") not in conds:
            continue
        if r.get("stratum") == "S0-control" and "S0-control" not in conds:
            continue
        obs = r.get("pq_by_default")
        eps.append({"image": r["image"], "port": r.get("port"), "protocol": r["protocol"],
                    "stratum": r.get("stratum"), "condition": r.get("condition"), "software": r.get("software"),
                    "observed": "hybrid" if obs else ("classical" if obs is False else "incompatible")})
    rows = []
    for e in eps:
        for mode in ("oracle", "inferred", "none"):
            pred, rowid, inv, svc = predict(e["image"], e["protocol"], e["software"] or "", cbom_dir, mode)
            rows.append({**e, "mode": mode, "service": svc, "assumed": pred, "row": rowid,
                         "inventory": {k: (v if isinstance(v, (str, type(None))) else
                                           [".".join(map(str, x)) if isinstance(x, tuple) else x for x in v])
                                       for k, v in inv.items()}})
    Path(a.out).write_text(json.dumps(rows, indent=1))

    def outcome(x):
        if x["assumed"] is None:
            return "none"
        ok = x["assumed"] == (x["observed"] == "hybrid")
        return "correct" if ok else "wrong"

    out = [f"# Defaults table on cdxgen 13.9.0 inventories ({a.corpus}; conditions {sorted(conds)})", "",
           "Unit: endpoint. 'incompatible' (server refuses a client offering hybrid + X25519) counts as not hybrid.",
           "", "| Service hint | Set | Endpoints | Correct | Wrong | No claim | Correct, 95% CI | Images correct |",
           "|---|---|---|---|---|---|---|---|"]
    for mode in ("oracle", "inferred", "none"):
        for name, filt in [("all", lambda x: True),
                           ("non-synthetic", lambda x: not str(x["stratum"]).startswith("S0")),
                           ("TLS", lambda x: x["protocol"] == "tls"), ("SSH", lambda x: x["protocol"] == "ssh")]:
            xs = [x for x in rows if x["mode"] == mode and filt(x)]
            if not xs:
                continue
            o = [outcome(x) for x in xs]
            imgs = {}
            for x, oc in zip(xs, o):
                imgs.setdefault((x["image"], x["protocol"]), []).append(oc)
            ic = sum(all(v == "correct" for v in vs) for vs in imgs.values())
            out.append(f"| {mode} | {name} | {len(xs)} | {o.count('correct')} | {o.count('wrong')} | "
                       f"{o.count('none')} | {wilson(o.count('correct'), len(xs))} | {ic}/{len(imgs)} |")
    out += ["", "| Image | Port | Proto | Observed | Oracle | Inferred (service) | None |", "|---|---|---|---|---|---|---|"]
    by = {}
    for x in rows:
        by.setdefault((x["image"], x["port"], x["protocol"], x["observed"]), {})[x["mode"]] = x
    for (img, port, proto, obs), m in by.items():
        f = lambda x: f"{x['assumed']} ({x['row']})"
        out.append(f"| {img} | {port} | {proto} | {obs} | {f(m['oracle'])} | {f(m['inferred'])} [{m['inferred']['service']}] "
                   f"| {f(m['none'])} |")
    out += ["", "## Table rows", ""] + [f"- `{k}`: {d} ({s})" for k, (d, s) in ROWS.items()]
    print("\n".join(out))


if __name__ == "__main__":
    main()
