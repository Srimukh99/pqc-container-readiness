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
    discovery_note: str = ""    # discovery v2: e.g. listeners bound only to loopback

    def to_json(self) -> str:
        return json.dumps(asdict(self), sort_keys=True)

    @classmethod
    def from_json(cls, text: str) -> "EndpointRecord":
        d = json.loads(text)
        if d.get("tls") is not None:
            d["tls"] = {k: TlsObservation(**v) for k, v in d["tls"].items()}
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
