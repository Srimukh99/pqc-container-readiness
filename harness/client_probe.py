"""Client side of loop 3: record which key-exchange groups real clients offer (lab only).

For each row of a clients CSV (image, client, port, command): an internal Docker network, the stand-in listener
(corpus/assets/hello_listener.py, in a pinned Python image) under the alias 'target', then the client image running
its own command against it. The listener's JSON line for that port is the record. Nothing is published, nothing
leaves the network; the client's own exit is irrelevant (the listener hangs up after the ClientHello).
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import subprocess
import time
import uuid
from pathlib import Path

from harness import docker_ops as d

LISTENER_IMAGE = "python:3.13-alpine"
REPO = Path(__file__).resolve().parents[1]


def client_argv(image: str, network: str, command: str, assets: str, platform: str) -> list[str]:
    return ["run", "--rm", "--platform", platform, "--network", network, "--cap-drop", "ALL",
            "--memory", "1g", "--pids-limit", "256", "-v", f"{assets}:/lab:ro",
            "--entrypoint", "", image, "sh", "-c", command]


def first_hello(logs: str, port: int) -> dict | None:
    for line in logs.splitlines():
        try:
            j = json.loads(line)
        except ValueError:
            continue
        if j.get("port") == port:
            return j
    return None


def probe_client(row: dict, platform: str, timeout_s: int = 120) -> dict:
    net = f"pqcr-cl-{uuid.uuid4().hex[:8]}"
    assets = str(REPO / "corpus" / "assets")
    rec = {"image": row["image"], "client": row["client"], "port": int(row["port"]), "platform": platform,
           "started_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
    lid = None
    try:
        d.pull_if_missing(row["image"], platform)
        rec["digest"], rec["image_id"] = d.image_identity(row["image"])
        d.pull_if_missing(LISTENER_IMAGE, platform)
        rec["listener_image"] = f"{LISTENER_IMAGE}@{d.image_identity(LISTENER_IMAGE)[1]}"
        d.create_network(net)
        lid = d._docker("run", "-d", "--platform", platform, "--network", net, "--network-alias", d.TARGET_ALIAS,
                        "--cap-drop", "ALL", "--cap-add", "NET_BIND_SERVICE", "-v", f"{assets}:/lab:ro",
                        LISTENER_IMAGE, "python", "/lab/hello_listener.py", str(rec["port"])).strip()
        time.sleep(2)
        try:
            r = subprocess.run(["docker", *client_argv(row["image"], net, row["command"], assets, platform)],
                               capture_output=True, text=True, timeout=timeout_s)
            rec["client_output"] = (r.stdout + r.stderr)[-600:]
        except subprocess.TimeoutExpired:
            rec["client_output"] = "client timed out"
        time.sleep(1)
        hello = first_hello(d._docker("logs", lid, check=False), rec["port"])
        rec["hello"] = hello
        rec["status"] = "ok" if hello and hello.get("client_hello") else "no_client_hello"
    except d.DockerError as e:
        rec["status"], rec["error"] = "error", str(e)[:500]
    finally:
        d.cleanup(lid, net, row["image"], prune=False)
    return rec


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--clients", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--platform", default=None)
    a = ap.parse_args()
    done = set()
    if Path(a.out).exists():
        done = {(json.loads(l)["image"]) for l in open(a.out) if l.strip()}
    for row in csv.DictReader(open(a.clients)):
        if row["image"] in done:
            continue
        platform = a.platform or d.local_platform(row["image"]) or "linux/arm64"
        rec = probe_client(row, platform)
        with open(a.out, "a") as f:
            f.write(json.dumps(rec) + "\n")
        h = (rec.get("hello") or {}).get("client_hello") or {}
        print(f"{row['image']}: {rec['status']} hybrid_offered={h.get('offers_hybrid')} share={h.get('sends_hybrid_share')}",
              flush=True)


if __name__ == "__main__":
    main()
