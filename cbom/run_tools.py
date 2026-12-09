"""Run CBOM generators over the measured images (Mac, Docker). Raw outputs only; scoring is separate.

Tools (all run as containers against the local Docker daemon, so they see the image the way a user would):
  theia-stock  cbomkit-theia v1.1.2 (built from the upstream tag)
  theia-pr     cbomkit-theia main + PR #261 branch (built from the fork)
  cdxgen       ghcr.io/cyclonedx/cdxgen (tag recorded in tools.json)
Usage: python -m cbom.run_tools [--out results/cbom] [--only substring] [--timeout 600]
Resumable: existing output files are skipped.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path

from harness import docker_ops as d
from harness.run_image import REPO

THEIA_STOCK = ("pqcr-theia-stock", "https://github.com/cbomkit/cbomkit-theia.git#v1.1.2")
THEIA_PR = ("pqcr-theia-pr", "https://github.com/Srimukh99/cbomkit-theia.git#feat/opensslconf-tls-groups")
CDXGEN_TAGS = ["ghcr.io/cyclonedx/cdxgen:v13.8.0", "ghcr.io/cyclonedx/cdxgen:latest"]
SOCK = ["-v", "/var/run/docker.sock:/var/run/docker.sock"]


def sh(cmd: list[str], timeout: int, name: str | None = None) -> tuple[int, str, str]:
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired as e:
        if name:  # the docker CLI dies on timeout but the container keeps running; stop it
            subprocess.run(["docker", "kill", name], capture_output=True)
        return 124, (e.stdout or b"").decode() if isinstance(e.stdout, bytes) else (e.stdout or ""), "timeout"


def ensure_tools(meta: dict) -> str:
    for tag, src in (THEIA_STOCK, THEIA_PR):
        if sh(["docker", "image", "inspect", tag], 30)[0] != 0:
            rc, _, err = sh(["docker", "build", "-t", tag, src], 900)
            if rc != 0:
                raise SystemExit(f"build {tag} failed: {err[-800:]}")
        meta[tag] = src
    cdx = None
    for tag in CDXGEN_TAGS:
        if sh(["docker", "image", "inspect", tag], 30)[0] == 0 or sh(["docker", "pull", tag], 600)[0] == 0:
            cdx = tag
            break
    if not cdx:
        raise SystemExit("could not pull cdxgen")
    rc, out, _ = sh(["docker", "run", "--rm", cdx, "--version"], 120)
    meta["cdxgen"] = {"image": cdx, "version": out.strip()[-80:]}
    return cdx


def measured_images(corpus: Path) -> dict[str, str]:
    seen: dict[str, str] = {}
    for line in corpus.read_text().splitlines():
        r = json.loads(line)
        if r.get("status") == "ok":
            seen[r["image"]] = r.get("image_id", "")
    return seen


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", default=str(REPO / "results" / "corpus.jsonl"))
    ap.add_argument("--out", default=str(REPO / "results" / "cbom"))
    ap.add_argument("--only", default="")
    ap.add_argument("--timeout", type=int, default=300)
    ap.add_argument("--platform", default="linux/arm64")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    meta: dict = {}
    subprocess.run("docker ps -q --filter name=pqcr-cbom- | xargs docker kill; "
                   "docker ps -q --filter ancestor=pqcr-theia-pr --filter ancestor=pqcr-theia-stock "
                   "--filter ancestor=ghcr.io/cyclonedx/cdxgen:latest | xargs docker kill",
                   shell=True, capture_output=True)
    cdx = ensure_tools(meta)
    (out / "tools.json").write_text(json.dumps(meta, indent=1))
    for image, want_id in measured_images(Path(a.corpus)).items():
        if a.only and a.only not in image:
            continue
        safe = re.sub(r"[^A-Za-z0-9._-]", "_", image)
        platform = a.platform
        try:
            try:
                d.pull_if_missing(image, platform)
            except d.DockerError as e:
                if "no matching manifest" not in str(e):
                    raise
                platform = "linux/amd64"
                d.pull_if_missing(image, platform)
        except Exception as e:
            (out / f"{safe}.error").write_text(str(e)[:500])
            print(f"[skip] {image}: {str(e)[:100]}", flush=True)
            continue
        got_id = sh(["docker", "image", "inspect", "--format", "{{.Id}}", image], 30)[1].strip()
        (out / f"{safe}.meta.json").write_text(json.dumps({"image": image, "image_id": got_id,
                                                           "scan_image_id": want_id, "platform": platform}))
        tar_path = out / f"{safe}.image.tar"
        sh(["docker", "save", "-o", str(tar_path), image], 600)
        jobs = {
            "theia-stock": ["docker", "run", "--rm", *SOCK, THEIA_STOCK[0], "image", image],
            "theia-pr": ["docker", "run", "--rm", *SOCK, THEIA_PR[0], "image", image],
        }
        # cdxgen: scan the saved tar (no registry lookups), write to a file, short timeout, two project types
        for ptype in ("docker", "oci"):
            jobs[f"cdxgen-{ptype}"] = ["docker", "run", "--rm", "-v", f"{out.resolve()}:/work", cdx, "-t", ptype,
                                      "--include-crypto", "--spec-version", "1.6", "-o", f"/work/{safe}.cdxgen-{ptype}.out",
                                      f"/work/{tar_path.name}"]
        for tool, cmd in jobs.items():
            dest = out / f"{safe}.{tool}.json"
            if dest.exists() and dest.stat().st_size > 0:
                continue
            t0 = time.time()
            cname = f"pqcr-cbom-{tool}"
            subprocess.run(["docker", "rm", "-f", cname], capture_output=True)
            cmd = cmd[:3] + ["--name", cname] + cmd[3:]  # after "docker run --rm"
            rc, so, se = sh(cmd, 240 if tool.startswith("cdxgen") else a.timeout, name=cname)
            produced = out / f"{safe}.{tool}.out"
            if produced.exists():
                so = produced.read_text()
                produced.unlink()
            dest.write_text(so)
            (out / f"{safe}.{tool}.log").write_text(f"rc={rc} seconds={time.time() - t0:.0f}\n{se[-2000:]}")
            print(f"[{tool}] {image} rc={rc} bytes={len(so)} {time.time() - t0:.0f}s", flush=True)
        tar_path.unlink(missing_ok=True)
        if not image.startswith("pqcr-syn/"):
            subprocess.run(["docker", "image", "rm", image], capture_output=True)
    print("cbom run complete", flush=True)


if __name__ == "__main__":
    sys.exit(main())
