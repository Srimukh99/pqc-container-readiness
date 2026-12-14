"""Client side: what each measured client offers in its ClientHello (evidence/loop3-clients/results)."""
from __future__ import annotations

import json
import sys

NAMES = {0x11EC: "X25519MLKEM768", 0x11EB: "SecP256r1MLKEM768", 0x11ED: "SecP384r1MLKEM1024", 0x1D: "X25519",
         0x17: "P-256", 0x18: "P-384", 0x19: "P-521", 0x1E: "X448", 0x0202: "MLKEM1024", 0x0201: "MLKEM768",
         0x0200: "MLKEM512"}


def client_row(rec: dict) -> dict:
    ch = ((rec.get("hello") or {}).get("client_hello")) or {}
    g = ch.get("supported_groups") or []
    return {"image": rec["image"], "client": rec["client"], "status": rec.get("status"),
            "offers_hybrid": bool(ch.get("offers_hybrid")), "sends_hybrid_share": bool(ch.get("sends_hybrid_share")),
            "first_group": NAMES.get(g[0], hex(g[0])) if g else None,
            "offers_mlkem1024_or_p384hybrid": bool({0x0202, 0x11ED} & set(g)),
            "tls13": 0x0304 in (ch.get("supported_versions") or []),
            "groups": [NAMES.get(x, hex(x)) for x in g]}


if __name__ == "__main__":
    rows = [client_row(json.loads(l)) for f in sys.argv[1:] for l in open(f) if l.strip()]
    print(json.dumps({"clients": len(rows), "ok": sum(r["status"] == "ok" for r in rows),
                      "offer_hybrid": sum(r["offers_hybrid"] for r in rows),
                      "send_hybrid_share": sum(r["sends_hybrid_share"] for r in rows),
                      "offer_cnsa": sum(r["offers_mlkem1024_or_p384hybrid"] for r in rows),
                      "rows": rows}, indent=1))
