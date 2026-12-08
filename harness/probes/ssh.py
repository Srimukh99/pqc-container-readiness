"""SSH key-exchange probe (OpenSSH client + ssh-audit) and parsers."""
from __future__ import annotations

import json
import re
import shlex
from dataclasses import dataclass, field

PQ_SSH_KEX = {
    "mlkem768x25519-sha256",
    "mlkem768nistp256-sha256",
    "sntrup761x25519-sha512",
    "sntrup761x25519-sha512@openssh.com",
}

SSHVV, AUDIT, END = "---SSHVV---", "---AUDIT---", "---END---"
_KEX = re.compile(r"debug1: kex: algorithm: (\S+)")


@dataclass
class SshAudit:
    banner: str | None
    kex_offered: list[str] | None = None  # None = audit failed (unknown), [] = server offered nothing
    pq_offered: list[str] | None = None
    audit_ok: bool = False


def ssh_command(host: str, port: int, timeout_s: int) -> list[str]:
    h = shlex.quote(host)
    script = (
        f"echo {SSHVV}; timeout {timeout_s + 5} ssh -vv -o BatchMode=yes -o StrictHostKeyChecking=no "
        f"-o UserKnownHostsFile=/dev/null -o ConnectTimeout={timeout_s} -p {port} probe@{h} true 2>&1; "
        f"echo {AUDIT}; timeout {timeout_s + 5} ssh-audit -j -t {timeout_s} -p {port} {h} 2>/dev/null; echo; echo {END}"
    )
    return ["bash", "-c", script]


def parse_kex_line(stderr: str) -> str | None:
    m = _KEX.search(stderr)
    return m.group(1) if m else None


def parse_audit(json_text: str) -> SshAudit:
    try:
        data = json.loads(json_text)
    except (json.JSONDecodeError, TypeError):
        return SshAudit(None)
    if not isinstance(data, dict) or "kex" not in data:
        return SshAudit(None)
    banner = (data.get("banner") or {}).get("raw")
    kex = [k.get("algorithm") for k in data.get("kex") or [] if k.get("algorithm")]
    return SshAudit(banner, kex, [k for k in kex if k in PQ_SSH_KEX], audit_ok=True)


def split_output(text: str) -> tuple[str, str]:
    """Split the combined ssh_command output into (ssh -vv log, ssh-audit JSON)."""
    vv = text.split(SSHVV, 1)[-1].split(AUDIT, 1)[0]
    audit = text.split(AUDIT, 1)[-1].split(END, 1)[0].strip()
    return vv, audit
