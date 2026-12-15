"""Loop 3 M8: predictions for the eBPF observation, sealed before the run.

What each server tells the TLS library about key-exchange groups (groups_set_by), from each product's documented
behaviour, not from the wire results:
  nginx      ssl_ecdh_curve defaults to "auto" since 1.11.0 -> no group call -> library_default
  PostgreSQL <= 17: ssl_ecdh_curve (default prime256v1) applied with SSL_CTX_set_tmp_ecdh -> legacy_ecdh [prime256v1]
             >= 18: ssl_groups (default "X25519:prime256v1") applied with SSL_CTX_set1_groups_list -> app
  MySQL      the server sets its own group list (no X25519) -> app, list without X25519
  MariaDB, Redis, Valkey, MongoDB, HAProxy (no curves/groups option in our recipes) -> library_default
  RabbitMQ   TLS runs in Erlang's ssl application, not libssl -> unobserved
  Go servers (Traefik, Caddy, Consul, Vault) crypto/tls in the binary, no libssl -> unobserved; eCapture's ServerHello
             group must equal the wire P1 group
  controls   from controls-loop3.csv expectations
Agreement predictions for every observed row: Tetragon's cmd-92 group lists == bpftrace's (all origins), and
eCapture's ServerHello group == the frozen probe's P1 group.
Usage: python -m analysis.ebpf_predict corpus/loop3/ebpf/subset.csv > evidence/loop3-ebpf/PREDICTIONS.json
"""
from __future__ import annotations

import csv
import json
import re
import sys

GO = {"traefik", "caddy", "consul", "vault"}
LIB_DEFAULT = {"nginx", "mariadb", "redis", "valkey", "mongo", "mongodb", "haproxy"}
CONTROLS = {
    "pqcr-syn/nginx-trixie:test": ("library_default", None),
    "pqcr-syn/nginx-bookworm:test": ("library_default", None),
    "pqcr-syn/nginx-trixie-classical-override:test": ("app", "X25519:prime256v1"),
    "pqcr-syn/nginx-trixie-p256only:test": ("app", "prime256v1"),
}


def pg_major(image: str) -> int | None:
    name = image.split("@")[0]
    if name in ("postgres:latest", "cgr.dev/chainguard/postgres:latest"):
        return 18
    m = re.search(r"postgres(?:ql)?:(\d+)", name)
    return int(m.group(1)) if m else None


def predict(row: dict) -> dict:
    image, sw = row["image"], (row.get("software") or "").lower()
    name = image.split("@")[0]
    if name in CONTROLS:
        by, lst = CONTROLS[name]
        return {"groups_set_by": by, **({"app_group_list": lst} if lst else {}), "basis": "control expectation"}
    if sw in GO or any(g in name for g in GO):
        return {"groups_set_by": "unobserved", "ecapture_matches_wire": True, "basis": "Go crypto/tls, no libssl"}
    if "rabbitmq" in name:
        return {"groups_set_by": "unobserved", "basis": "Erlang ssl application, not libssl"}
    if "postgres" in name:
        major = pg_major(image)
        if major is None:
            return {"groups_set_by": None, "basis": "PostgreSQL major version unknown from tag: no prediction"}
        if major >= 18:
            return {"groups_set_by": "app", "app_group_list": "X25519:prime256v1", "basis": "PG18 ssl_groups default"}
        return {"groups_set_by": "legacy_ecdh", "legacy_curve": "prime256v1", "basis": "PG<=17 ssl_ecdh_curve default"}
    if "mysql" in name:
        return {"groups_set_by": "app", "list_has_x25519": False, "basis": "MySQL server sets its own group list"}
    if sw in LIB_DEFAULT or any(k in name for k in LIB_DEFAULT):
        return {"groups_set_by": "library_default", "basis": "no group option set by the product or our recipe"}
    return {"groups_set_by": None, "basis": "no rule"}


def main() -> None:
    rows = list(csv.DictReader(open(sys.argv[1])))
    out = {"rule_doc": __doc__.split("Usage:")[0].strip(), "agreement": {
        "tetragon_lists_equal_bpftrace": True, "ecapture_serverhello_equals_wire_p1": True},
        "predictions": {r["image"]: predict(r) for r in rows}}
    json.dump(out, sys.stdout, indent=1)


if __name__ == "__main__":
    main()
