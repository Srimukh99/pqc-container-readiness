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
    # Support versus preference: the hybrid alone. A server that completes this but picks X25519 under P1
    # supports the hybrid without preferring it (cf. "Who Chooses Post-Quantum?", arXiv 2612.10319).
    "P6": "X25519MLKEM768",
}
# Opt-in only (never in a default run): does the server still accept TLS 1.2? A client held to 1.2 can never get
# the hybrid, so this is where harvest-now-decrypt-later exposure lingers. Library default curves, no group list.
# P7: the NIST-curve hybrid SecP256r1MLKEM768 (0x11EB), the one a FIPS-constrained server can choose. Run on the
# servers that refuse X25519 (P-256-only), to tell "no PQ at all" from "PQ only via the NIST hybrid".
OPTIONAL_PROFILES = {"T12": None, "P7": "*SecP256r1MLKEM768:*secp256r1"}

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
    "frame.time_relative",   # wire cost of the handshake (hybrid shares are ~1.1 KB larger)
    "tls.handshake.length",  # whole message size; a frame length would see only the last TCP segment
    "tcp.segment.count",     # >1 when the ClientHello was split across segments (fragmentation risk)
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
    client_hello_bytes: int | None = None    # our ClientHello message, header included
    client_hello_segments: int | None = None # TCP segments it took
    server_hello_bytes: int | None = None    # the ServerHello message (carries the server key share)
    server_hello_ms: float | None = None     # ClientHello -> ServerHello, inside the lab (not a WAN latency)

    @property
    def client_timed_out(self) -> bool:
        """The probe's `timeout` killed openssl s_client (exit 124): the server never finished answering."""
        return "S_CLIENT_RC=124" in (self.client_log or "")

    @property
    def completed(self) -> bool:
        """The client finished the handshake (openssl s_client -brief prints CONNECTION ESTABLISHED)."""
        return "CONNECTION ESTABLISHED" in (self.client_log or "")


# Protocols openssl s_client -starttls supports, by default port; a corpus row can override (non-default ports).
STARTTLS_PORTS = {5432: "postgres", 3306: "mysql", 25: "smtp", 587: "smtp", 143: "imap", 110: "pop3",
                  389: "ldap", 5222: "xmpp", 21: "ftp", 119: "nntp", 4190: "sieve", 24: "lmtp"}
# tshark dissector to hand the plaintext phase to, so STARTTLS on any port is decoded.
STARTTLS_DISSECTOR = {"postgres": "pgsql", "mysql": "mysql", "smtp": "smtp", "imap": "imap", "pop3": "pop",
                      "ldap": "ldap", "xmpp": "xmpp", "ftp": "ftp", "nntp": "nntp", "sieve": "managesieve",
                      "lmtp": "smtp"}


IMPLICIT_TLS_PORTS = {443, 465, 636, 853, 993, 995, 5671, 6697, 8443, 8883, 9093, 9443}


def starttls_for(port: int, row_override: str | None) -> str | None:
    """STARTTLS protocol for this endpoint: the corpus row's value wins over the port map.
    row_override is per-port ("587=smtp,3389=ldap,5432=none") or a single protocol. A single value applies only
    to ports that are neither in the port map nor implicit-TLS ports, so it cannot hijack 993 or 143 on a mail
    image. 'none' disables STARTTLS for that port."""
    if row_override and "=" in row_override:
        per = dict(kv.split("=", 1) for kv in row_override.replace(" ", "").split(",") if kv)
        if str(port) in per:
            v = per[str(port)]
            if v == "none":
                return None
            if v not in STARTTLS_DISSECTOR:
                raise ValueError(f"unsupported STARTTLS protocol {v!r}; one of {sorted(STARTTLS_DISSECTOR)}")
            return v
        row_override = None
    elif row_override and (port in STARTTLS_PORTS or port in IMPLICIT_TLS_PORTS):
        if row_override not in STARTTLS_DISSECTOR:
            raise ValueError(f"unsupported STARTTLS protocol {row_override!r}; one of {sorted(STARTTLS_DISSECTOR)}")
        row_override = None
    if row_override:
        if row_override not in STARTTLS_DISSECTOR:
            raise ValueError(f"unsupported STARTTLS protocol {row_override!r}; one of {sorted(STARTTLS_DISSECTOR)}")
        return row_override
    return STARTTLS_PORTS.get(port)


def probe_command(host: str, port: int, profile: str, timeout_s: int, starttls: str | None = None) -> list[str]:
    """Argv run inside the probe container: start a capture, wait until it is live, handshake, dump fields.
    With starttls (a key of STARTTLS_DISSECTOR) the handshake runs inside that protocol; tshark is told to
    decode the port as that protocol, whose dissector hands off to TLS."""
    groups = PROFILES[profile] if profile in PROFILES else OPTIONAL_PROFILES[profile]
    offer = f"-groups {shlex.quote(groups)} -tls1_3" if groups else "-tls1_2"
    st = f"-starttls {starttls} " if starttls else ""
    decode = f"-d tcp.port=={port},{STARTTLS_DISSECTOR[starttls]} " if starttls else f"-d tcp.port=={port},tls "
    fields = " ".join(f"-e {f}" for f in TSHARK_FIELDS)
    script = (
        f"dumpcap -i eth0 -f 'tcp port {port}' -w /tmp/c.pcap -q 2>/tmp/d.err & TP=$!; "
        f"ok=0; for i in $(seq 100); do grep -q 'Capturing on' /tmp/d.err 2>/dev/null && {{ ok=1; break; }}; sleep 0.1; done; "
        f"[ $ok = 1 ] || echo {CAPTURE_FAILED}; "
        f"timeout {timeout_s} openssl s_client -connect {shlex.quote(host)}:{port} "
        f"{st}{offer} -brief -verify_quiet </dev/null >/tmp/o.txt 2>&1; echo \"S_CLIENT_RC=$?\" >>/tmp/o.txt; "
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
    ch_bytes = ch_t = sh_t = ch_segs = sh_bytes = None
    saw_sh = False   # a real ServerHello, with or without a key share (TLS 1.2 has none)
    for line in body.splitlines():
        if not line.strip():
            continue
        cols = (line.split("\t") + [""] * 9)[:9]
        src = _ints(cols[0])
        t = float(cols[6]) if cols[6].strip() else None
        hs_len = dict(zip(_ints(cols[1]), _ints(cols[7])))   # handshake type -> body length
        if src and src[0] != server_port:
            if 1 in hs_len and ch_bytes is None:
                ch_bytes, ch_t = hs_len[1] + 4, t
                ch_segs = (_ints(cols[8]) or [1])[0]
            continue
        if not src:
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
                saw_sh = True
                if sh_t is None:
                    sh_t, sh_bytes = t, (hs_len[2] + 4 if 2 in hs_len else None)
    if selected is not None or saw_sh:
        outcome = HRR_THEN_SERVER_HELLO if hrr else SERVER_HELLO
    elif alert is not None:
        outcome = SERVER_ALERT
    else:
        outcome = NO_SERVER_TLS
    ms = round((sh_t - ch_t) * 1000, 2) if sh_t is not None and ch_t is not None else None
    return TlsObservation(selected, hrr, hrr_group, alert, outcome != NO_SERVER_TLS, outcome, capture_ok, client_log,
                          ch_bytes, ch_segs, sh_bytes, ms)
