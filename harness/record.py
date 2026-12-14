"""One JSON record per probed endpoint, plus the headline classification."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field

from harness.probes.ssh import PQ_SSH_KEX, SshAudit
from harness.probes.tls import CNSA_GROUP, CNSA_HYBRID_GROUP, HYBRID_GROUPS, TlsObservation

AMD64_TIMEOUT_FACTOR = 3

# status values
OK, NO_LISTENER, EXITED, NO_TLS, NO_TLS13, TIMEOUT, ERROR = (
    "ok", "no_listener", "exited", "no_tls_handshake", "no_tls13", "timeout", "error")


@dataclass
class EndpointRecord:
    image: str
    digest: str | None       # registry index digest (RepoDigests), if pulled from a registry
    platform: str
    condition: str
    port: int
    protocol: str            # "tls" | "ssh" | "unknown"
    status: str
    image_id: str = ""       # local per-platform image ID
    tls: dict[str, TlsObservation] | None = None
    ssh_kex: str | None = None
    ssh_audit: SshAudit | None = None
    pq_by_default: bool | None = None
    cnsa: str | None = None  # loop 3: "cnsa_kem" | "cnsa_hybrid" | "no" | None (see classify_cnsa)
    probe_image: str = ""    # tag@image-id of the probe toolchain
    started_at: str = ""
    harness_sha: str = ""
    notes: list[str] = field(default_factory=list)
    second_client: dict | None = None   # opt-in G1: the Go crypto/tls client's view of the same endpoint
    discovery_note: str = ""    # discovery v2: e.g. listeners bound only to loopback

    def to_json(self) -> str:
        return json.dumps(asdict(self), sort_keys=True)

    @classmethod
    def from_json(cls, text: str) -> "EndpointRecord":
        from dataclasses import fields as _fields
        known = {f.name for f in _fields(cls)}
        d = {k: v for k, v in json.loads(text).items() if k in known}   # run_corpus adds corpus fields
        if d.get("tls") is not None:
            tf = {f.name for f in _fields(TlsObservation)}
            d["tls"] = {k: TlsObservation(**{a: b for a, b in v.items() if a in tf}) for k, v in d["tls"].items()}
        if d.get("ssh_audit") is not None:
            d["ssh_audit"] = SshAudit(**d["ssh_audit"])
        return cls(**d)


def classify_pq_by_default(rec: EndpointRecord) -> bool | None:
    """Headline label (spec 9.1). TLS: P1 completes and its ServerHello selects a hybrid group.
    SSH: the negotiated KEX is post-quantum. None when the outcome is unknown."""
    if rec.status != OK:
        return None
    if rec.protocol == "tls":
        p1 = (rec.tls or {}).get("P1")
        if p1 is None or p1.selected_group is None:
            return None
        return p1.selected_group in HYBRID_GROUPS
    if rec.protocol == "ssh":
        return rec.ssh_kex in PQ_SSH_KEX if rec.ssh_kex else None
    return None


def _verdict(rec: EndpointRecord, profile: str) -> str:
    """One probe's answer: 'selected:<group>' only for a completed handshake; 'refused' for a server alert;
    'incomplete' for a ServerHello without completion; 'inconclusive' for a timeout or a failed capture;
    'absent' when the probe was not run; 'no_tls' when the server never spoke TLS."""
    o = (rec.tls or {}).get(profile)
    if o is None:
        return "absent"
    if any(n.startswith(f"{profile}: probe timed out") for n in rec.notes) or not o.capture_ok:
        return "inconclusive"
    if o.selected_group is not None:
        return f"selected:{o.selected_group}" if "CONNECTION ESTABLISHED" in (o.client_log or "") else "incomplete"
    if o.outcome == "server_alert":
        return "refused"
    return "no_tls"


def classify_endpoint(rec: EndpointRecord) -> dict:
    """Classification v2 (loop 3, before publication): completed handshakes only, timeouts inconclusive,
    support (P6, hybrid offered alone) kept apart from preference (P1, hybrid offered with X25519)."""
    v = {p: _verdict(rec, p) for p in ("P1", "P3", "P6")}

    def group(x: str) -> int | None:
        return int(x.split(":")[1]) if x.startswith("selected:") else None

    g1, g3, g6 = group(v["P1"]), group(v["P3"]), group(v["P6"])
    if g1 is not None:
        preference = "hybrid" if g1 in HYBRID_GROUPS else "classical"
    else:
        preference = {"refused": "refused", "incomplete": "incomplete"}.get(v["P1"], "inconclusive")
        if v["P1"] == "no_tls" and g3 is not None:   # closed without an alert, yet P3 completed on this port
            preference = "refused"
    if g6 is not None:
        support = "yes" if g6 in HYBRID_GROUPS else "no"
    elif v["P6"] == "refused":
        support = "no"
    else:
        support = "unknown"
    if preference == "hybrid":
        cls = "hybrid_preferred"
    elif preference == "classical":
        cls = "hybrid_supported_not_preferred" if support == "yes" else \
              ("classical_x25519" if g1 == 0x1D else "classical_other")
    elif preference == "refused" and g3 == 0x17:
        cls = "p256_only"
    else:
        cls = "inconclusive"
    return {"verdicts": v, "preference": preference, "support": support, "class": cls}


def classify_cnsa(rec: EndpointRecord) -> str | None:
    """Loop 3 CNSA 2.0 key-establishment capability. Only a ServerHello that selects the probed group counts;
    a fallback after HelloRetryRequest to a classical group is "no". None when not TLS, not OK, or no P4/P5 run."""
    if rec.status != OK or rec.protocol != "tls":
        return None
    t = rec.tls or {}
    p4, p5 = t.get("P4"), t.get("P5")
    if p4 is None and p5 is None:
        return None
    if p4 is not None and p4.selected_group == CNSA_GROUP:
        return "cnsa_kem"
    if p5 is not None and p5.selected_group == CNSA_HYBRID_GROUP:
        return "cnsa_hybrid"
    answered = [p for p in (p4, p5) if p is not None and p.is_tls and p.capture_ok]
    return "no" if answered else None   # no server answer to P4/P5 (timeout, client refused group): unknown


def effective_timeouts(platform: str, start_s: int, probe_s: int) -> tuple[int, int]:
    """Emulated amd64 on Apple Silicon starts and answers slower."""
    if platform.endswith("amd64"):
        return start_s * AMD64_TIMEOUT_FACTOR, probe_s * AMD64_TIMEOUT_FACTOR
    return start_s, probe_s
