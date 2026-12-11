"""Thin wrappers around the docker CLI. Failures are loud; nothing is left behind on the network."""
from __future__ import annotations

import json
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


def pull_if_missing(image: str, platform: str) -> None:
    r = subprocess.run(["docker", "image", "inspect", "--format", "{{.Os}}/{{.Architecture}}", image],
                       capture_output=True, text=True)
    if r.returncode != 0 or r.stdout.strip() != platform:  # missing, or present for another platform
        _docker("pull", "--platform", platform, image)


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


_FORBIDDEN_FLAGS = ("-p", "--publish", "-P", "--publish-all", "--network", "--net", "--privileged", "--add-host")


def guard_run_args(args: list[str]) -> None:
    """Lab isolation (loop 3 safety boundary): a target may never publish ports, join another network, run
    privileged, or be given extra host routes. Only the docker-flag part (before '--') is checked."""
    flags = args[: args.index("--")] if "--" in args else list(args)
    for a in flags:
        name = a.split("=", 1)[0]
        if name in _FORBIDDEN_FLAGS or (a.startswith("-p") and not a.startswith("--") and len(a) > 2 and a[2].isdigit()):
            raise ValueError(f"run argument {a!r} is not allowed: targets run only on the internal lab network")


def run_target(image: str, platform: str, network: str, extra_args: list[str]) -> str:
    """Start the target detached with no published ports. extra_args: run flags, then '--', then the command."""
    # extra_args = docker run flags, optionally followed by '--' and a command override
    guard_run_args(extra_args)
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


def cleanup(cid: str | None, network: str, image: str, prune: bool) -> None:
    if cid:
        _docker("rm", "-f", cid, check=False)
    leftovers = _docker("ps", "-aq", "--filter", f"network={network}", check=False).split()
    if leftovers:
        _docker("rm", "-f", *leftovers, check=False)
    _docker("network", "rm", network, check=False)
    if prune:
        _docker("image", "rm", image, check=False)
