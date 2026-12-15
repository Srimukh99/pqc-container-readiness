"""Run one image on an isolated network, find its listeners, probe them, and write JSONL records.

Usage: python -m harness.run_image IMAGE [--platform linux/arm64] [--condition C0] [--prune]
                                   [--run-arg ARG ...] --out results/run.jsonl
"""
from __future__ import annotations

import argparse
import datetime as dt
import subprocess
import json
import time
import uuid
from pathlib import Path

from harness import docker_ops as d
from harness.probes import ssh, tls
from harness.record import (EndpointRecord, ERROR, EXITED, NO_LISTENER, NO_TLS, NO_TLS13, OK, TIMEOUT,
                            classify_cnsa, classify_pq_by_default, effective_timeouts)

SWEEP_PORTS = [22, 443, 2222, 5432, 3306, 6379, 5671, 8200, 8443, 8444, 8883, 9093, 9200, 9443,
               25, 587, 465, 143, 993, 110, 995, 389, 636, 5222, 853]  # loop 3: mail, LDAP, XMPP, DoT
DEFAULT_PROBE_IMAGE = "pqcr-probe:latest"
REPO = Path(__file__).resolve().parent.parent


def _harness_sha() -> str:
    pinned = REPO / "HARNESS_COMMIT"  # written when the tree is copied without .git history
    if pinned.exists():
        return pinned.read_text().strip()
    head = REPO / ".git" / "HEAD"   # read directly: the git binary may be unusable (e.g. under Rosetta)
    if head.is_file():
        ref = head.read_text().strip()
        if not ref.startswith("ref: "):
            return ref
        f = REPO / ".git" / ref[5:]
        if f.is_file():
            return f.read_text().strip()
        packed = REPO / ".git" / "packed-refs"
        if packed.is_file():
            for line in packed.read_text().splitlines():
                if line.endswith(" " + ref[5:]):
                    return line.split()[0]
    try:
        r = subprocess.run(["git", "-C", str(REPO), "describe", "--always", "--dirty"], capture_output=True, text=True)
        return r.stdout.strip() if r.returncode == 0 else "unknown"
    except OSError:
        return "unknown"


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


def discovery_ports(exposed: list[int], starttls: str | None) -> list[int]:
    """Ports to sweep: EXPOSEd ports, the standard sweep, and any port named in a per-port STARTTLS override."""
    extra = set()
    if starttls and "=" in starttls:
        extra = {int(kv.split("=", 1)[0]) for kv in starttls.replace(" ", "").split(",") if "=" in kv}
    return sorted(set(exposed) | set(SWEEP_PORTS) | extra)


GO_PROBE_IMAGE = "pqcr-goprobe:test"   # synthetic/goprobe: Go crypto/tls client, independent of OpenSSL


def second_client_mode(port: int, starttls: str | None) -> str | None:
    """How the Go probe reaches TLS on this endpoint; None when it cannot (other STARTTLS protocols)."""
    if starttls in (None, "none"):
        return "none"
    return starttls if starttls in ("postgres", "mysql") else None


def parse_second_client(text: str) -> dict:
    for line in reversed(text.strip().splitlines()):
        try:
            return json.loads(line)
        except ValueError:
            continue
    return {"error": f"unparsed output: {text.strip()[:200]}"}


def ports_to_probe(netns: dict[int, str], sweep: list[int]) -> list[int]:
    """Every port the target listens on beyond loopback, plus the fixed sweep (a fallback when the read fails)."""
    return sorted({p for p, scope in netns.items() if scope == "any"} | set(sweep))


def run_image(image: str, *, platform: str = "linux/arm64", condition: str = "C0",
              probe_image: str = DEFAULT_PROBE_IMAGE, start_timeout_s: int = 30, probe_timeout_s: int = 10,
              extra_run_args: list[str] | None = None, prune: bool = False,
              starttls: str | None = None, mount_root=None,
              profiles: tuple[str, ...] | None = None) -> list[EndpointRecord]:
    start_s, probe_s = effective_timeouts(platform, start_timeout_s, probe_timeout_s)
    network = f"pqcr-{uuid.uuid4().hex[:8]}"
    probe_id = d.image_identity(probe_image)[1]  # raises if the probe image is missing: never measure blind
    base = dict(image=image, platform=platform, condition=condition, probe_image=f"{probe_image}@{probe_id}",
                started_at=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                harness_sha=_harness_sha(), digest=None)
    cid = None
    try:
        d.pull_if_missing(image, platform)
        base["digest"], base["image_id"] = d.image_identity(image)
        ports = discovery_ports(d.exposed_ports(image), starttls)
        d.create_network(network)
        cid = d.run_target(image, platform, network, extra_run_args or [], mount_root)

        # Discovery v2 (M2): read the target's own listening sockets from its network namespace, and wait until the
        # set of reachable open ports is unchanged for two reads, instead of stopping 2 s after the first listener.
        found: dict[int, str] = {}
        netns: dict[int, str] = {}
        deadline = time.monotonic() + start_s
        while time.monotonic() < deadline:
            if not d.container_running(cid):
                return [EndpointRecord(port=0, protocol="unknown", status=EXITED, notes=[d.exit_info(cid)], **base)]
            netns = d.listening_ports(probe_image, cid)
            now = parse_discovery(d.exec_probe(probe_image, network, discovery_command(ports_to_probe(netns, ports)), 30))
            if now and set(now) == set(found):
                break
            found = now or found
            time.sleep(3)
        loopback = sorted(p for p, sc in netns.items() if sc == "loopback")
        if loopback:
            base = {**base, "discovery_note": f"loopback-only listeners (not reachable, not probed): {loopback}"}
        if not found:
            status = EXITED if not d.container_running(cid) else NO_LISTENER
            return [EndpointRecord(port=0, protocol="unknown", status=status, notes=[d.exit_info(cid)], **base)]

        records = []
        for port, banner in sorted(found.items()):
            rec = (_probe_ssh(probe_image, network, port, probe_s, base) if banner.startswith("SSH-")
                   else _probe_tls(probe_image, network, port, probe_s, base, starttls, profiles))
            rec.pq_by_default = classify_pq_by_default(rec)
            rec.cnsa = classify_cnsa(rec)
            records.append(rec)
        return records
    except d.DockerError as e:
        if "probe container failed" in str(e):
            raise
        return [EndpointRecord(port=0, protocol="unknown", status=ERROR, notes=[str(e)], **base)]
    finally:
        d.cleanup(cid, network, image, prune)


def _probe_tls(probe_image, network, port, probe_s, base, starttls: str | None = None,
               profiles: tuple[str, ...] | None = None) -> EndpointRecord:
    obs, notes = {}, []
    for profile in (profiles or tuple(tls.PROFILES)):
        if profile == "G1":
            continue
        cmd = tls.probe_command(d.TARGET_ALIAS, port, profile, probe_s, tls.starttls_for(port, starttls))
        out = d.exec_probe(probe_image, network, cmd, probe_s)
        if out == d.PROBE_TIMEOUT:
            notes.append(f"{profile}: probe timed out")
        obs[profile] = tls.parse_capture("" if out == d.PROBE_TIMEOUT else out, port)
        if out != d.PROBE_TIMEOUT and obs[profile].client_timed_out and obs[profile].selected_group is None:
            notes.append(f"{profile}: probe timed out")
        if not obs[profile].capture_ok:
            notes.append(f"{profile}: capture did not start")
    second = None
    if profiles and "G1" in profiles:   # opt-in second client: Go crypto/tls, P1-like offer, completed handshake
        mode = second_client_mode(port, tls.starttls_for(port, starttls))   # the resolved protocol, as P1 used
        second = ({"skipped": f"STARTTLS {starttls} not supported by the Go probe"} if mode is None else
                  parse_second_client(d.exec_probe(GO_PROBE_IMAGE, network, [d.TARGET_ALIAS, str(port), mode], probe_s)))
        obs.pop("G1", None)
    base = {**base, "second_client": second} if second is not None else base
    core = {k: o for k, o in obs.items() if k in ("P1", "P2", "P3")}   # the headline profiles
    timed_out = {n.split(":", 1)[0] for n in notes if n.endswith("probe timed out")}
    if core and set(core) <= timed_out:   # every headline probe timed out: inconclusive, never "no TLS"
        return EndpointRecord(port=port, protocol="unknown", status=TIMEOUT, tls=obs, notes=notes, **base)
    if any(not o.capture_ok for o in core.values()):
        return EndpointRecord(port=port, protocol="unknown", status=ERROR, tls=obs, notes=notes, **base)
    if not any(o.is_tls for o in obs.values()):
        return EndpointRecord(port=port, protocol="unknown", status=NO_TLS, notes=notes, **base)
    if all(o.outcome == tls.SERVER_ALERT and o.alert == tls.ALERT_PROTOCOL_VERSION for o in obs.values()):
        return EndpointRecord(port=port, protocol="tls", status=NO_TLS13, tls=obs, notes=notes, **base)
    return EndpointRecord(port=port, protocol="tls", status=OK, tls=obs, notes=notes, **base)


def _probe_ssh(probe_image, network, port, probe_s, base) -> EndpointRecord:
    out = d.exec_probe(probe_image, network, ssh.ssh_command(d.TARGET_ALIAS, port, probe_s), probe_s * 3)
    if out == d.PROBE_TIMEOUT:
        return EndpointRecord(port=port, protocol="ssh", status=TIMEOUT, **base)
    vv, audit_json = ssh.split_output(out)
    kex = ssh.parse_kex_line(vv)
    return EndpointRecord(port=port, protocol="ssh", status=OK if kex else TIMEOUT,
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
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    with open(a.out, "a") as f:
        for r in recs:
            f.write(r.to_json() + "\n")
            print(f"{r.image} port={r.port} {r.protocol} {r.status} pq_by_default={r.pq_by_default}")


if __name__ == "__main__":
    main()
