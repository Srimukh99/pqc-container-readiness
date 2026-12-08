"""One JSON record per probed endpoint, plus the headline classification."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field

from harness.probes.ssh import PQ_SSH_KEX, SshAudit
from harness.probes.tls import HYBRID_GROUPS, TlsObservation

AMD64_TIMEOUT_FACTOR = 3


@dataclass
class EndpointRecord:
    image: str
    digest: str | None
    platform: str
    condition: str
    port: int
    protocol: str  # "tls" | "ssh" | "unknown"
    status: str    # "ok" | "no_listener" | "exited" | "no_tls_handshake" | "timeout"
    tls: dict[str, TlsObservation] | None = None
    ssh_kex: str | None = None
    ssh_audit: SshAudit | None = None
    pq_by_default: bool | None = None
    probe_image: str = ""
    started_at: str = ""
    harness_sha: str = ""
    notes: list[str] = field(default_factory=list)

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
    """Headline label (spec 9.1): P1 selects a hybrid group for TLS; negotiated KEX is PQ for SSH."""
    if rec.status != "ok":
        return None
    if rec.protocol == "tls" and rec.tls and "P1" in rec.tls:
        return rec.tls["P1"].selected_group in HYBRID_GROUPS
    if rec.protocol == "ssh":
        return rec.ssh_kex in PQ_SSH_KEX if rec.ssh_kex else None
    return None


def effective_timeouts(platform: str, start_s: int, probe_s: int) -> tuple[int, int]:
    """Emulated amd64 on Apple Silicon starts and answers slower."""
    if platform.endswith("amd64"):
        return start_s * AMD64_TIMEOUT_FACTOR, probe_s * AMD64_TIMEOUT_FACTOR
    return start_s, probe_s
