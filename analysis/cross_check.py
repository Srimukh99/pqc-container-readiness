"""Two independent readings of each handshake: the group decoded from the packet capture (tshark, ServerHello
key_share) against the group OpenSSL's own client reports ('Negotiated TLS1.3 group: ...'). Completed handshakes only.

Usage: python -m analysis.cross_check <result files...>  ->  JSON counts and every disagreement.
"""
from __future__ import annotations

import json
import re
import sys

NAME_TO_CODE = {"x25519mlkem768": 0x11EC, "secp256r1mlkem768": 0x11EB, "secp384r1mlkem1024": 0x11ED,
                "x25519": 0x1D, "x448": 0x1E, "secp256r1": 0x17, "prime256v1": 0x17, "p-256": 0x17,
                "secp384r1": 0x18, "p-384": 0x18, "secp521r1": 0x19, "p-521": 0x19,
                "mlkem512": 0x0200, "mlkem768": 0x0201, "mlkem1024": 0x0202,
                "ffdhe2048": 0x0100, "ffdhe3072": 0x0101, "ffdhe4096": 0x0102}


def log_group(log: str | None) -> int | None:
    """OpenSSL reports a hybrid or PQ group as 'Negotiated TLS1.3 group: NAME' and a classical one as
    'Peer Temp Key: X25519, 253 bits' or 'Peer Temp Key: ECDH, prime256v1, 256 bits'."""
    log = log or ""
    m = re.search(r"Negotiated TLS1\.3 group: (\S+)", log)
    if m:
        return NAME_TO_CODE.get(m.group(1).lower())
    m = re.search(r"Peer Temp Key: (?:ECDH, )?([\w-]+),", log)
    return NAME_TO_CODE.get(m.group(1).lower()) if m else None


def compare_obs(o: dict) -> str:
    cap, logg = o.get("selected_group"), log_group(o.get("client_log"))
    if cap is None and logg is None:
        return "no_group"
    if "CONNECTION ESTABLISHED" not in (o.get("client_log") or ""):
        return "not_completed"
    if logg is None:
        return "log_unparsed"
    if cap is None:
        return "capture_missing"
    return "agree" if cap == logg else "disagree"


def main(files: list[str]) -> dict:
    counts, bad = {}, []
    for f in files:
        for line in open(f):
            if not line.strip():
                continue
            r = json.loads(line)
            for prof, o in (r.get("tls") or {}).items():
                if not o:
                    continue
                # A TLS 1.2 ServerHello carries no key share (the curve is in ServerKeyExchange): nothing to compare.
                v = "tls12_out_of_scope" if prof == "T12" else compare_obs(o)
                counts[v] = counts.get(v, 0) + 1
                if v in ("disagree", "log_unparsed", "capture_missing"):
                    bad.append({"image": r["image"].split("@")[0], "port": r.get("port"), "profile": prof, "verdict": v,
                                "capture": o.get("selected_group"), "log": (re.findall(r"(?:Negotiated TLS1\.3 group|Peer Temp Key): [^\n]+",
                                                                                     o.get("client_log") or "") or [None])[0]})
    return {"counts": counts, "problems": bad}


if __name__ == "__main__":
    print(json.dumps(main(sys.argv[1:]), indent=1))
