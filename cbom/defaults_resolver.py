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
}


def ver(s: str | None) -> tuple[int, ...] | None:
    """Upstream version from a package version string: '1:3.5.9-1.el9_9' -> (3,5,9); 'v1.27.4' -> (1,27,4)."""
    if not s:
        return None
    s = s.split(":", 1)[-1].lstrip("v")
    m = re.match(r"(\d+)\.(\d+)(?:\.(\d+))?(?:\.(\d+))?", s)
    return tuple(int(x) for x in m.groups() if x is not None) if m else None


def inventory(cbom: dict) -> dict:
    """The versions a consumer can read from cdxgen's own components."""
    inv: dict = {"openssl": [], "crypto_policies": None, "go": [], "java": [], "node": [], "mysql": [], "openssh": []}
    for c in cbom.get("components", []):
        n, v = (c.get("name") or ""), c.get("version")
        if not v or v == "None":
            continue
        if n in ("openssl", "openssl-libs", "libssl3", "libssl3t64", "libssl"):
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
        elif n in ("openssh-server", "openssh"):
            inv["openssh"].append(ver(v))
    for k in ("openssl", "go", "java", "node", "mysql", "openssh"):
        inv[k] = sorted({x for x in inv[k] if x})
    return inv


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
    if service == "mysql" and inv["mysql"]:
        return (True, "mysql>=26") if inv["mysql"][-1] >= (26,) else (False, "mysql<26")
    if service in ("java", "elasticsearch", "tomcat", "jetty", "keycloak"):
        if not inv["java"]:
            return None, "no java version in inventory"
        j = inv["java"][-1]
        return (j >= (25, 0, 5) and j[0] < 26) or j >= (27,), ("jdk>=25.0.5" if j >= (25, 0, 5) else "jdk<25.0.5")
    if service in ("go", "traefik", "portainer", "caddy"):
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


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", default="results/corpus-with-controls.jsonl")
    ap.add_argument("--cbom", default="results/cbom")
    ap.add_argument("--out", default="results/defaults-resolver.json")
    a = ap.parse_args()
    rows, seen = [], set()
    for line in open(a.corpus):
        r = json.loads(line)
        if r.get("status") != "ok" or r.get("condition") == "C2-minimal-config":
            continue
        key = (r["image"], r["protocol"])
        if key in seen:
            continue
        seen.add(key)
        safe = re.sub(r"[^A-Za-z0-9._-]", "_", r["image"])
        try:
            cbom = json.loads((Path(a.cbom) / f"{safe}.cdxgen139-docker.json").read_text())
        except Exception:
            cbom = None
        try:
            theia = json.loads((Path(a.cbom) / f"{safe}.theia-rebased.json").read_text())
        except Exception:
            theia = None
        if cbom is None:
            pred, row, inv = None, "no cdxgen CBOM (tool failed)", {}
        else:
            inv = inventory(cbom)
            pred, row = resolve(r.get("software") or "", r["protocol"], inv, stated_groups(theia))
        rows.append({"image": r["image"], "protocol": r["protocol"], "stratum": r.get("stratum"),
                     "observed": r.get("pq_by_default"), "assumed": pred, "row": row,
                     "inventory": {k: (v if isinstance(v, str) or v is None else [".".join(map(str, x)) for x in v])
                                   for k, v in inv.items()}})
    Path(a.out).write_text(json.dumps(rows, indent=1))
    lab = [x for x in rows if x["observed"] is not None]

    def score(xs):
        c = sum(1 for x in xs if x["assumed"] is not None and x["assumed"] == x["observed"])
        w = sum(1 for x in xs if x["assumed"] is not None and x["assumed"] != x["observed"])
        s = sum(1 for x in xs if x["assumed"] is None)
        return c, w, s
    out = ["# Defaults table applied to cdxgen 13.9.0 inventories", "",
           "| Set | endpoints | correct | wrong | no claim |", "|---|---|---|---|---|"]
    for name, xs in [("all labeled", lab),
                     ("non-synthetic (off-the-shelf + runtime)",
                      [x for x in lab if x["stratum"] not in ("S0-synthetic", "S0-control")]),
                     ("TLS, all", [x for x in lab if x["protocol"] == "tls"]),
                     ("SSH, all", [x for x in lab if x["protocol"] == "ssh"])]:
        c, w, s = score(xs)
        out.append(f"| {name} | {len(xs)} | {c} | {w} | {s} |")
    out += ["", "| Image | Proto | Observed | Assumed | Row | Inventory used |", "|---|---|---|---|---|---|"]
    for x in rows:
        inv = {k: v for k, v in x["inventory"].items() if v}
        out.append(f"| {x['image']} | {x['protocol']} | {x['observed']} | {x['assumed']} | {x['row']} | "
                   f"{json.dumps(inv)[:160]} |")
    out += ["", "## Table rows", ""] + [f"- `{k}`: {d} ({s})" for k, (d, s) in ROWS.items()]
    print("\n".join(out))


if __name__ == "__main__":
    main()
