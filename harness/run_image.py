"""Run one image on an isolated network, find its listeners, probe them, and write JSONL records.

Usage: python -m harness.run_image IMAGE [--platform linux/arm64] [--condition C0] [--prune]
                                   [--run-arg ARG ...] --out results/run.jsonl
"""
from __future__ import annotations

import argparse
import datetime as dt
import subprocess
import time
import uuid

from harness import docker_ops as d
from harness.probes import ssh, tls
from harness.record import EndpointRecord, classify_pq_by_default, effective_timeouts

SWEEP_PORTS = [22, 443, 8443, 5432, 3306, 6379, 5671, 8883, 9093]
DEFAULT_PROBE_IMAGE = "pqcr-probe:latest"


def _harness_sha() -> str:
    r = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else "unknown"


def discovery_command(ports: list[int]) -> list[str]:
    """Inside the probe container: print 'PORT BANNER8' for each open port (banner empty if silent)."""
    plist = " ".join(str(p) for p in ports)
    script = (
        f"for p in {plist}; do "
        f"if timeout 1 bash -c \"</dev/tcp/{d.TARGET_ALIAS}/$p\" 2>/dev/null; then "
        f"b=$(timeout 3 bash -c \"exec 3<>/dev/tcp/{d.TARGET_ALIAS}/$p; head -c 8 <&3\" 2>/dev/null | tr -cd '[:print:]'); "
        f"echo \"$p $b\"; fi; done"
    )
    return ["bash", "-c", script]


def parse_discovery(text: str) -> dict[int, str]:
    found = {}
    for line in text.splitlines():
        parts = line.strip().split(" ", 1)
        if parts and parts[0].isdigit():
            found[int(parts[0])] = parts[1] if len(parts) > 1 else ""
    return found


def run_image(image: str, *, platform: str = "linux/arm64", condition: str = "C0",
              probe_image: str = DEFAULT_PROBE_IMAGE, start_timeout_s: int = 30, probe_timeout_s: int = 10,
              extra_run_args: list[str] | None = None, prune: bool = False) -> list[EndpointRecord]:
    start_s, probe_s = effective_timeouts(platform, start_timeout_s, probe_timeout_s)
    network = f"pqcr-{uuid.uuid4().hex[:8]}"
    started = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    base = dict(image=image, platform=platform, condition=condition, probe_image=probe_image,
                started_at=started, harness_sha=_harness_sha())
    cid = None
    try:
        d.pull_if_missing(image, platform)
        digest = d.inspect_digest(image)
        ports = sorted(set(d.exposed_ports(image)) | set(SWEEP_PORTS))
        d.create_network(network)
        cid = d.run_target(image, platform, network, extra_run_args or [])

        found: dict[int, str] = {}
        deadline = time.monotonic() + start_s
        while time.monotonic() < deadline:
            if not d.container_running(cid):
                return [EndpointRecord(digest=digest, port=0, protocol="unknown", status="exited", **base)]
            found = parse_discovery(d.exec_probe(probe_image, network, discovery_command(ports), 30))
            if found:
                time.sleep(2)  # let slow servers finish binding every port
                found = parse_discovery(d.exec_probe(probe_image, network, discovery_command(ports), 30)) or found
                break
            time.sleep(2)
        if not found:
            status = "exited" if not d.container_running(cid) else "no_listener"
            return [EndpointRecord(digest=digest, port=0, protocol="unknown", status=status, **base)]

        records = []
        for port, banner in sorted(found.items()):
            if banner.startswith("SSH-"):
                rec = _probe_ssh(probe_image, network, port, probe_s, digest, base)
            else:
                rec = _probe_tls(probe_image, network, port, probe_s, digest, base)
            rec.pq_by_default = classify_pq_by_default(rec)
            records.append(rec)
        return records
    finally:
        d.cleanup(cid, network, image, prune)


def _probe_tls(probe_image, network, port, probe_s, digest, base) -> EndpointRecord:
    obs = {}
    for profile in tls.PROFILES:
        out = d.exec_probe(probe_image, network, tls.probe_command(d.TARGET_ALIAS, port, profile, probe_s), probe_s)
        obs[profile] = tls.parse_capture(out)
    if not any(o.is_tls for o in obs.values()):
        return EndpointRecord(digest=digest, port=port, protocol="unknown", status="no_tls_handshake", **base)
    return EndpointRecord(digest=digest, port=port, protocol="tls", status="ok", tls=obs, **base)


def _probe_ssh(probe_image, network, port, probe_s, digest, base) -> EndpointRecord:
    out = d.exec_probe(probe_image, network, ssh.ssh_command(d.TARGET_ALIAS, port, probe_s), probe_s * 3)
    vv, audit_json = ssh.split_output(out)
    kex = ssh.parse_kex_line(vv)
    return EndpointRecord(digest=digest, port=port, protocol="ssh", status="ok" if kex else "timeout",
                          ssh_kex=kex, ssh_audit=ssh.parse_audit(audit_json), **base)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("image")
    ap.add_argument("--platform", default="linux/arm64")
    ap.add_argument("--condition", default="C0")
    ap.add_argument("--probe-image", default=DEFAULT_PROBE_IMAGE)
    ap.add_argument("--prune", action="store_true")
    ap.add_argument("--run-arg", action="append", default=[], help="repeatable; use '--' to separate flags from command")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    recs = run_image(a.image, platform=a.platform, condition=a.condition, probe_image=a.probe_image,
                     extra_run_args=a.run_arg, prune=a.prune)
    with open(a.out, "a") as f:
        for r in recs:
            f.write(r.to_json() + "\n")
            print(f"{r.image} port={r.port} {r.protocol} {r.status} pq_by_default={r.pq_by_default}")


if __name__ == "__main__":
    main()
