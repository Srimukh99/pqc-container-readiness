"""TLS 1.3 probe profiles and the ServerHello / HelloRetryRequest capture parser."""
from __future__ import annotations

import shlex
from dataclasses import dataclass

# OpenSSL 3.5 group-list syntax: '*' marks a group that gets a key share.
PROFILES: dict[str, str] = {
    "P1": "*X25519MLKEM768:*X25519",  # PQ-first: both key shares (what modern stock clients send)
    "P2": "X25519:X25519MLKEM768",    # offers the hybrid, key share for X25519 only -> tests HRR upgrade
    "P3": "X25519:secp256r1",         # classical control
}

HYBRID_GROUPS = {0x11EC, 0x11EB, 0x11ED}  # X25519MLKEM768, SecP256r1MLKEM768, SecP384r1MLKEM1024

# RFC 8446 section 4.1.3: a HelloRetryRequest is a ServerHello with this fixed random.
HRR_RANDOM = "cf21ad74e59a6111be1d8c021e65b891c2a211167abb8c5e079e09e2c8a8339c"

TSHARK_FIELDS = [
    "tls.handshake.type",
    "tls.handshake.random",
    "tls.handshake.extensions_key_share_group",
    "tls.alert_message.desc",
]

BEGIN, END = "---TSHARK---", "---END---"


@dataclass
class TlsObservation:
    selected_group: int | None
    hrr: bool
    hrr_group: int | None
    alert: int | None
    is_tls: bool


def probe_command(host: str, port: int, profile: str, timeout_s: int) -> list[str]:
    """Argv run inside the probe container: capture, handshake, then dump the capture's TLS fields."""
    groups = PROFILES[profile]
    fields = " ".join(f"-e {f}" for f in TSHARK_FIELDS)
    script = (
        f"tshark -i eth0 -f 'tcp port {port}' -w /tmp/c.pcap -q >/dev/null 2>&1 & TP=$!; sleep 1; "
        f"timeout {timeout_s} openssl s_client -connect {shlex.quote(host)}:{port} "
        f"-groups {shlex.quote(groups)} -tls1_3 -brief -verify_quiet </dev/null >/tmp/o.txt 2>&1; "
        f"sleep 1; kill -INT $TP; wait $TP 2>/dev/null; "
        f"echo {BEGIN}; tshark -r /tmp/c.pcap -d tcp.port=={port},tls -Y tls -T fields "
        f"-E separator=/t {fields} 2>/dev/null; echo {END}"
    )
    return ["bash", "-c", script]


def _ints(field: str) -> list[int]:
    out = []
    for v in field.split(","):
        v = v.strip()
        if v:
            out.append(int(v, 16) if v.lower().startswith("0x") else int(v))
    return out


def parse_capture(text: str) -> TlsObservation:
    """Read the ServerHello group, HRR and alert from tshark field output."""
    body = text.split(BEGIN, 1)[-1].split(END, 1)[0]
    lines = [l for l in body.splitlines() if l.strip()]
    selected = hrr_group = alert = None
    hrr = False
    for line in lines:
        cols = (line.split("\t") + ["", "", "", ""])[:4]
        types = _ints(cols[0])
        random = cols[1].replace(":", "").lower().split(",")
        groups = _ints(cols[2])
        alerts = _ints(cols[3])
        if alerts and alert is None:
            alert = alerts[0]
        if 2 in types:  # ServerHello (or HRR)
            group = groups[-1] if groups else None
            if HRR_RANDOM in random:
                hrr, hrr_group = True, group
            else:
                selected = group
    return TlsObservation(selected, hrr, hrr_group, alert, bool(lines))
