"""TLS 1.3 probe profiles and the ServerHello / HelloRetryRequest capture parser."""
from __future__ import annotations

import shlex
from dataclasses import dataclass

# OpenSSL 3.5 group-list syntax: '*' marks a group that gets a key share; without any '*',
# only the leftmost group gets one (SSL_CTX_set1_curves.pod, openssl-3.5).
PROFILES: dict[str, str] = {
    "P1": "*X25519MLKEM768:*X25519",  # PQ-first: both key shares (what modern stock clients send)
    "P2": "X25519:X25519MLKEM768",    # offers the hybrid, key share for X25519 only -> tests HRR upgrade
    "P3": "X25519:secp256r1",         # classical control
    # Loop 3: CNSA 2.0 key establishment (ML-KEM-1024, draft-becker-cnsa2-tls-profile). Capability only.
    "P4": "*MLKEM1024",               # pure ML-KEM-1024 (0x0202): what a CNSA 2.0 client offers
    "P5": "*SecP384r1MLKEM1024",      # hybrid with ML-KEM-1024 (0x11ED)
}

HYBRID_GROUPS = {0x11EC, 0x11EB, 0x11ED}  # X25519MLKEM768, SecP256r1MLKEM768, SecP384r1MLKEM1024
MLKEM_GROUPS = {0x0200, 0x0201, 0x0202}   # pure MLKEM512, MLKEM768, MLKEM1024
CNSA_GROUP = 0x0202                        # MLKEM1024
CNSA_HYBRID_GROUP = 0x11ED                 # SecP384r1MLKEM1024

# RFC 8446 section 4.1.3: a HelloRetryRequest is a ServerHello with this fixed random.
HRR_RANDOM = "cf21ad74e59a6111be1d8c021e65b891c2a211167abb8c5e079e09e2c8a8339c"
ALERT_PROTOCOL_VERSION = 70

TSHARK_FIELDS = [
    "tcp.srcport",
    "tls.handshake.type",
    "tls.handshake.random",
    "tls.handshake.extensions_key_share_group",
    "tls.handshake.extensions_key_share_selected_group",  # HRR carries only the selected group
    "tls.alert_message.desc",
]

BEGIN, END = "---TSHARK---", "---END---"
CLIENT_BEGIN, CLIENT_END = "---SCLIENT---", "---SCLIENT-END---"
CAPTURE_FAILED = "CAPTURE_FAILED"

# outcome values
SERVER_HELLO, HRR_THEN_SERVER_HELLO, SERVER_ALERT, NO_SERVER_TLS = (
    "server_hello", "hrr+server_hello", "server_alert", "no_server_tls")


@dataclass
class TlsObservation:
    selected_group: int | None
    hrr: bool
    hrr_group: int | None
    alert: int | None        # alert sent by the server
    is_tls: bool             # the server spoke TLS (ServerHello or alert)
    outcome: str = NO_SERVER_TLS
    capture_ok: bool = True
    client_log: str = ""     # tail of openssl s_client output, kept as evidence


STARTTLS_PORTS = {5432: "postgres", 3306: "mysql"}


def probe_command(host: str, port: int, profile: str, timeout_s: int, starttls: str | None = None) -> list[str]:
    """Argv run inside the probe container: start a capture, wait until it is live, handshake, dump fields.
    With starttls ('postgres' | 'mysql') the handshake runs inside that protocol and tshark's own
    dissector hands off to TLS, so no port override is applied."""
    groups = PROFILES[profile]
    st = f"-starttls {starttls} " if starttls else ""
    decode = "" if starttls else f"-d tcp.port=={port},tls "
    fields = " ".join(f"-e {f}" for f in TSHARK_FIELDS)
    script = (
        f"dumpcap -i eth0 -f 'tcp port {port}' -w /tmp/c.pcap -q 2>/tmp/d.err & TP=$!; "
        f"ok=0; for i in $(seq 100); do grep -q 'Capturing on' /tmp/d.err 2>/dev/null && {{ ok=1; break; }}; sleep 0.1; done; "
        f"[ $ok = 1 ] || echo {CAPTURE_FAILED}; "
        f"timeout {timeout_s} openssl s_client -connect {shlex.quote(host)}:{port} "
        f"{st}-groups {shlex.quote(groups)} -tls1_3 -brief -verify_quiet </dev/null >/tmp/o.txt 2>&1; "
        f"sleep 0.5; kill -INT $TP 2>/dev/null; "
        f"for i in $(seq 50); do kill -0 $TP 2>/dev/null || break; sleep 0.1; done; kill -9 $TP 2>/dev/null; "
        f"echo {CLIENT_BEGIN}; tail -c 1500 /tmp/o.txt; echo; echo {CLIENT_END}; "
        f"echo {BEGIN}; tshark -r /tmp/c.pcap {decode}-Y tls -T fields "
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


def parse_capture(text: str, server_port: int) -> TlsObservation:
    """Read what the *server* sent: ServerHello group, HelloRetryRequest and alerts."""
    capture_ok = CAPTURE_FAILED not in text.split(BEGIN, 1)[0]
    client_log = text.split(CLIENT_BEGIN, 1)[-1].split(CLIENT_END, 1)[0].strip() if CLIENT_BEGIN in text else ""
    body = text.split(BEGIN, 1)[-1].split(END, 1)[0]
    selected = hrr_group = alert = None
    hrr = False
    for line in body.splitlines():
        if not line.strip():
            continue
        cols = (line.split("\t") + [""] * 6)[:6]
        src = _ints(cols[0])
        if not src or src[0] != server_port:
            continue  # client-sent record (our own ClientHello or alert)
        types = _ints(cols[1])
        randoms = cols[2].replace(":", "").lower().split(",")
        groups = _ints(cols[3])
        hrr_sel = _ints(cols[4])
        alerts = _ints(cols[5])
        if alerts and alert is None:
            alert = alerts[0]
        if 2 in types:  # ServerHello, or a HelloRetryRequest (also type 2)
            if HRR_RANDOM in randoms:
                hrr = True
                hrr_group = (hrr_sel or groups or [None])[0]
            else:
                selected = (groups or [None])[0]
    if selected is not None:
        outcome = HRR_THEN_SERVER_HELLO if hrr else SERVER_HELLO
    elif alert is not None:
        outcome = SERVER_ALERT
    else:
        outcome = NO_SERVER_TLS
    return TlsObservation(selected, hrr, hrr_group, alert, outcome != NO_SERVER_TLS, outcome, capture_ok, client_log)
