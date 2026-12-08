"""Thin wrappers around the docker CLI."""
from __future__ import annotations

import json
import subprocess

TARGET_ALIAS = "target"


def _docker(*args: str, timeout: int | None = None, check: bool = True) -> str:
    r = subprocess.run(["docker", *args], capture_output=True, text=True, timeout=timeout)
    if check and r.returncode != 0:
        raise RuntimeError(f"docker {' '.join(args[:3])} failed: {r.stderr.strip()}")
    return r.stdout


def create_network(name: str) -> None:
    _docker("network", "create", "--internal", name)


def pull_if_missing(image: str, platform: str) -> None:
    if subprocess.run(["docker", "image", "inspect", image], capture_output=True).returncode != 0:
        _docker("pull", "--platform", platform, image)


def inspect_digest(image: str) -> str | None:
    out = _docker("image", "inspect", "--format", "{{json .RepoDigests}} {{.Id}}", image)
    digests, image_id = out.strip().rsplit(" ", 1)
    repo = json.loads(digests) or []
    return repo[0] if repo else image_id


def exposed_ports(image: str) -> list[int]:
    out = _docker("image", "inspect", "--format", "{{json .Config.ExposedPorts}}", image).strip()
    ports = json.loads(out) if out and out != "null" else {}
    return sorted(int(p.split("/")[0]) for p, _ in ports.items() if p.endswith("/tcp"))


def run_target(image: str, platform: str, network: str, extra_args: list[str]) -> str:
    """Start the target detached with no published ports. extra_args: run flags, then '--', then the command."""
    flags, cmd = (extra_args[: extra_args.index("--")], extra_args[extra_args.index("--") + 1:]) \
        if "--" in extra_args else ([], list(extra_args))
    return _docker(
        "run", "-d", "--platform", platform, "--network", network, "--network-alias", TARGET_ALIAS,
        "--cap-drop", "ALL", "--cap-add", "CHOWN", "--cap-add", "SETUID", "--cap-add", "SETGID",
        "--cap-add", "NET_BIND_SERVICE", "--cap-add", "DAC_OVERRIDE", "--cap-add", "SYS_CHROOT",
        "--memory", "512m", "--pids-limit", "256", *flags, image, *cmd,
    ).strip()


def container_running(cid: str) -> bool:
    out = _docker("inspect", "--format", "{{.State.Running}}", cid, check=False)
    return out.strip() == "true"


def exec_probe(probe_image: str, network: str, argv: list[str], timeout_s: int) -> str:
    """Run one probe in a throwaway probe container on the target's network."""
    r = subprocess.run(
        ["docker", "run", "--rm", "--network", network, "--cap-add", "NET_RAW", "--cap-add", "NET_ADMIN",
         probe_image, *argv],
        capture_output=True, text=True, timeout=timeout_s + 60,
    )
    return r.stdout


def cleanup(cid: str | None, network: str, image: str, prune: bool) -> None:
    if cid:
        _docker("rm", "-f", cid, check=False)
    _docker("network", "rm", network, check=False)
    if prune:
        _docker("image", "rm", image, check=False)
