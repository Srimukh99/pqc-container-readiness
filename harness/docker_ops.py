"""Thin wrappers around the docker CLI. Failures are loud; nothing is left behind on the network."""
from __future__ import annotations

import json
from pathlib import Path
import os
import subprocess
import uuid

TARGET_ALIAS = "target"
PROBE_TIMEOUT = "__PROBE_TIMEOUT__"


class DockerError(RuntimeError):
    pass


def _docker(*args: str, timeout: int | None = None, check: bool = True) -> str:
    r = subprocess.run(["docker", *args], capture_output=True, text=True, timeout=timeout)
    if check and r.returncode != 0:
        raise DockerError(f"docker {' '.join(args[:3])} failed (rc={r.returncode}): {r.stderr.strip()[:500]}")
    return r.stdout


def create_network(name: str) -> None:
    _docker("network", "create", "--internal", name)


PULL_TIMEOUT_S = 1800   # one image may not hold the corpus hostage (huge GPU images, a full Docker disk)


def pull_if_missing(image: str, platform: str) -> None:
    r = subprocess.run(["docker", "image", "inspect", "--format", "{{.Os}}/{{.Architecture}}", image],
                       capture_output=True, text=True)
    if r.returncode != 0 or r.stdout.strip() != platform:  # missing, or present for another platform
        try:
            _docker("pull", "--platform", platform, image, timeout=PULL_TIMEOUT_S)
        except subprocess.TimeoutExpired:
            raise DockerError(f"docker pull timed out after {PULL_TIMEOUT_S}s: {image}")


def local_platform(image: str) -> str | None:
    """os/arch of the locally stored image, or None if it is not present."""
    r = subprocess.run(["docker", "image", "inspect", "--format", "{{.Os}}/{{.Architecture}}", image],
                       capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 and r.stdout.strip() else None


def image_identity(image: str) -> tuple[str | None, str]:
    """(repo digest = registry index digest if pulled, local image ID = per-platform config digest)."""
    out = _docker("image", "inspect", "--format", "{{json .RepoDigests}} {{.Id}}", image)
    digests, image_id = out.strip().rsplit(" ", 1)
    repo = json.loads(digests) or []
    return (repo[0] if repo else None), image_id


def exposed_ports(image: str) -> list[int]:
    out = _docker("image", "inspect", "--format", "{{json .Config.ExposedPorts}}", image).strip()
    ports = json.loads(out) if out and out != "null" else {}
    return sorted(int(p.split("/")[0]) for p in ports if p.endswith("/tcp"))


# Lab isolation (loop 3 safety boundary). ALLOW-LIST: any docker-run flag not listed here is refused.
_VALUE_FLAGS = {"-e", "--env", "--env-file", "-v", "--volume", "--mount", "--tmpfs", "-u", "--user", "-w", "--workdir",
                "--entrypoint", "--hostname", "--shm-size", "--ulimit", "--memory", "--memory-swap", "--pids-limit",
                "--cap-add", "--cpus"}
_SAFE_CAPS = {"IPC_LOCK", "NET_BIND_SERVICE", "CHOWN", "SETUID", "SETGID", "DAC_OVERRIDE", "FOWNER", "KILL", "SETPCAP",
              "SYS_CHROOT", "SYS_RESOURCE", "AUDIT_WRITE", "FSETID"}


def _check_mount_source(src: str, mount_root: Path | None) -> None:
    if not src.startswith("/"):            # named volume (no host path)
        if "/" in src or "\\" in src or src.startswith("."):
            raise ValueError(f"mount source {src!r} must be a named volume or a path under the lab's certs folder")
        return
    if mount_root is None:
        raise ValueError(f"host mount {src!r} refused: no lab mount root configured")
    p = Path(os.path.normpath(src))
    root = Path(os.path.normpath(str(mount_root)))
    if p != root and root not in p.parents:
        raise ValueError(f"host mount {src!r} refused: only files under {root} may be mounted")
    if "docker.sock" in src:
        raise ValueError("mounting the Docker socket is never allowed")


def guard_run_args(args: list[str], mount_root: Path | None = None) -> None:
    """Lab isolation: allow only the docker-run flags in _VALUE_FLAGS (with checks), each taking one value;
    everything before '--' must parse as such flags. Refuses published ports, host namespaces, extra networks,
    privileged mode, devices, unsafe capabilities, the Docker socket and host mounts outside the certs folder."""
    flags = args[: args.index("--")] if "--" in args else list(args)
    i = 0
    while i < len(flags):
        tok = flags[i]
        name, eq, val = tok.partition("=")
        if name not in _VALUE_FLAGS or not name.startswith("-"):
            raise ValueError(f"run argument {tok!r} is not allowed: targets run only on the internal lab network")
        if not eq:
            if i + 1 >= len(flags):
                raise ValueError(f"run argument {tok!r} needs a value")
            val = flags[i + 1]
            i += 1
        if val.startswith("-") and name not in ("-e", "--env"):
            raise ValueError(f"run argument {name} has a flag-like value {val!r}")
        if name in ("-v", "--volume"):
            _check_mount_source(val.split(":", 1)[0], mount_root)
        elif name == "--mount":
            kv = dict(x.split("=", 1) for x in val.split(",") if "=" in x)
            if kv.get("type", "volume") == "bind":
                _check_mount_source(kv.get("src") or kv.get("source") or "", mount_root)
            elif "docker.sock" in val:
                raise ValueError("mounting the Docker socket is never allowed")
        elif name == "--cap-add" and val.upper() not in _SAFE_CAPS:
            raise ValueError(f"capability {val!r} is not allowed in the lab")
        i += 1
    if "--" in args:
        idx = args.index("--")
        if idx > 0 and args[idx - 1] in _VALUE_FLAGS and "=" not in args[idx - 1]:
            raise ValueError("a value-taking flag cannot consume the '--' separator")


def run_target(image: str, platform: str, network: str, extra_args: list[str], mount_root: Path | None = None) -> str:
    """Start the target detached with no published ports. extra_args: run flags, then '--', then the command."""
    # extra_args = docker run flags, optionally followed by '--' and a command override
    guard_run_args(extra_args, mount_root)
    flags, cmd = (extra_args[: extra_args.index("--")], extra_args[extra_args.index("--") + 1:]) \
        if "--" in extra_args else (list(extra_args), [])
    return _docker(
        "run", "-d", "--platform", platform, "--network", network, "--network-alias", TARGET_ALIAS,
        "--cap-drop", "ALL", "--cap-add", "CHOWN", "--cap-add", "SETUID", "--cap-add", "SETGID",
        "--cap-add", "NET_BIND_SERVICE", "--cap-add", "DAC_OVERRIDE", "--cap-add", "SYS_CHROOT",
        "--cap-add", "FOWNER", "--cap-add", "KILL", "--cap-add", "SETPCAP",
        "--memory", "512m", "--pids-limit", "256", *flags, image, *cmd,
    ).strip()


def container_running(cid: str) -> bool:
    return _docker("inspect", "--format", "{{.State.Running}}", cid, check=False).strip() == "true"


def exit_info(cid: str) -> str:
    code = _docker("inspect", "--format", "{{.State.ExitCode}}", cid, check=False).strip()
    r = subprocess.run(["docker", "logs", "--tail", "30", cid], capture_output=True, text=True)
    return f"exit_code={code}; logs_tail={(r.stdout + r.stderr)[-1500:]}"


def exec_probe(probe_image: str, network: str, argv: list[str], timeout_s: int) -> str:
    """Run one probe in a named throwaway container on the target's network.
    Raises DockerError if the probe container itself cannot start; returns PROBE_TIMEOUT on timeout."""
    name = f"pqcr-probe-{uuid.uuid4().hex[:8]}"
    try:
        r = subprocess.run(
            ["docker", "run", "--rm", "--name", name, "--network", network,
             "--cap-add", "NET_RAW", "--cap-add", "NET_ADMIN", probe_image, *argv],
            capture_output=True, text=True, timeout=timeout_s + 60,
        )
    except subprocess.TimeoutExpired:
        _docker("rm", "-f", name, check=False)
        return PROBE_TIMEOUT
    if r.returncode in (125, 126, 127):
        raise DockerError(f"probe container failed (rc={r.returncode}): {r.stderr.strip()[:500]}")
    return r.stdout


def parse_proc_net_tcp(text: str) -> dict[int, str]:
    """Listening TCP ports from /proc/net/tcp and tcp6 (state 0A): port -> 'any' or 'loopback'."""
    out: dict[int, str] = {}
    for line in text.splitlines():
        f = line.split()
        if len(f) < 4 or f[3] != "0A" or ":" not in f[1]:
            continue
        addr, port = f[1].rsplit(":", 1)
        loop = addr in ("0100007F", "00000000000000000000000001000000") or addr.endswith("0100007F")
        p = int(port, 16)
        if out.get(p) != "any":
            out[p] = "loopback" if loop else "any"
    return out


def listening_ports(probe_image: str, cid: str, timeout_s: int = 30) -> dict[int, str]:
    """Ports the target itself listens on, read from inside its network namespace (no tools needed in the target)."""
    try:
        r = subprocess.run(["docker", "run", "--rm", "--network", f"container:{cid}", probe_image,
                            "cat", "/proc/net/tcp", "/proc/net/tcp6"], capture_output=True, text=True, timeout=timeout_s)
    except subprocess.TimeoutExpired:
        return {}
    return parse_proc_net_tcp(r.stdout)


def cleanup(cid: str | None, network: str, image: str, prune: bool) -> None:
    if cid:
        _docker("rm", "-f", cid, check=False)
    leftovers = _docker("ps", "-aq", "--filter", f"network={network}", check=False).split()
    if leftovers:
        _docker("rm", "-f", *leftovers, check=False)
    _docker("network", "rm", network, check=False)
    if prune:
        _docker("image", "rm", image, check=False)
