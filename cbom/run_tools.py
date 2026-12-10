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
THEIA_FIX = ("pqcr-theia-fix", "https://github.com/Srimukh99/cbomkit-theia.git#feat/opensslconf-tls-groups")  # PR #261 incl. groups-only fix 7ffac88
THEIA_REBASED = ("pqcr-theia-rebased", "https://github.com/Srimukh99/cbomkit-theia.git#feat/opensslconf-tls-groups")  # PR #261 rebased (7ffac88)
CBOMGEN = ("pqcr-cbomgen:1.9.3-noble", "v1.9.3")  # Debian trixie (GCC 14) build segfaults at start on every image; Ubuntu 24.04 (GCC 13) is what upstream uses
CDXGEN_TAGS = ["ghcr.io/cyclonedx/cdxgen:v13.8.0", "ghcr.io/cyclonedx/cdxgen:latest"]
# cdxgen moved to the @cdxgen/cdxgen npm package for v13; build it from npm at a pinned version.
CDXGEN_NPM = ("pqcr-cdxgen:13.9.0", "13.9.0")
ALL_TOOLS = ["theia-stock", "theia-pr", "cdxgen-docker", "cdxgen-oci", "theia-fix", "cdxgen139-docker", "cdxgen139-cbom", "theia-rebased", "cbomgen"]
DEFAULT_TOOLS = ALL_TOOLS[:4]
SOCK = ["-v", "/var/run/docker.sock:/var/run/docker.sock"]


def sh(cmd: list[str], timeout: int, name: str | None = None) -> tuple[int, str, str]:
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired as e:
        if name:  # the docker CLI dies on timeout but the container keeps running; stop it
            subprocess.run(["docker", "kill", name], capture_output=True)
        return 124, (e.stdout or b"").decode() if isinstance(e.stdout, bytes) else (e.stdout or ""), "timeout"


def ensure_cdxgen_npm(meta: dict) -> str:
    tag, ver = CDXGEN_NPM
    if sh(["docker", "image", "inspect", tag], 30)[0] != 0:
        df = f"FROM node:22-bookworm-slim\nRUN npm install -g @cdxgen/cdxgen@{ver} && cdxgen --version\nENTRYPOINT [\"cdxgen\"]\n"
        p = subprocess.run(["docker", "build", "-t", tag, "-"], input=df, capture_output=True, text=True, timeout=1200)
        if p.returncode != 0:
            raise SystemExit(f"build {tag} failed: {p.stderr[-800:]}")
    rc, out, _ = sh(["docker", "run", "--rm", tag, "--version"], 120)
    meta["cdxgen139"] = {"image": tag, "npm": f"@cdxgen/cdxgen@{ver}", "version": out.strip()[-80:]}
    return tag


CBOMGEN_DF = """FROM ubuntu:24.04
RUN apt-get update && apt-get install -y --no-install-recommends build-essential cmake git ca-certificates pkg-config \\
    libssl-dev libjson-c-dev libyaml-dev libjansson-dev libcurl4-openssl-dev libncurses-dev && rm -rf /var/lib/apt/lists/*
RUN (git clone --depth 1 --branch {ref} https://github.com/CipherIQ/cbom-generator.git /opt/cbomgen \\
     || git clone --depth 1 https://github.com/CipherIQ/cbom-generator.git /opt/cbomgen) \\
    && cd /opt/cbomgen && git log -1 --format=%H > /opt/cbomgen.commit \\
    && sed -i 's/ -Werror")/ -Wno-error")/' CMakeLists.txt \\
    && cmake -B build -DCMAKE_BUILD_TYPE=Release && cmake --build build --target cbom-generator -j4 \\
    && install -m 755 build/cbom-generator /usr/local/bin/cbom-generator
"""


def ensure_cbomgen(meta: dict) -> str:
    tag, ref = CBOMGEN
    if sh(["docker", "image", "inspect", tag], 30)[0] != 0:
        p = subprocess.run(["docker", "build", "-t", tag, "-"], input=CBOMGEN_DF.format(ref=ref),
                           capture_output=True, text=True, timeout=2400)
        if p.returncode != 0:
            raise SystemExit(f"build {tag} failed: {p.stderr[-1500:]}")
    rc, out, err = sh(["docker", "run", "--rm", tag, "sh", "-c",
                       "cat /opt/cbomgen.commit; cbom-generator --version; cbom-generator --help"], 120)
    meta["cbomgen"] = {"image": tag, "info": (out + err)[:6000]}
    print(meta["cbomgen"]["info"][:3000], flush=True)
    return tag


def ensure_tools(meta: dict, tools: list[str]) -> str:
    builds = [(THEIA_STOCK, "theia-stock"), (THEIA_PR, "theia-pr"), (THEIA_FIX, "theia-fix"),
              (THEIA_REBASED, "theia-rebased")]
    for (tag, src), tool in builds:
        if tool not in tools:
            continue
        if sh(["docker", "image", "inspect", tag], 30)[0] != 0:
            rc, _, err = sh(["docker", "build", "-t", tag, src], 900)
            if rc != 0:
                raise SystemExit(f"build {tag} failed: {err[-800:]}")
        meta[tag] = src
    if not any(t.startswith("cdxgen-") for t in tools):
        return ""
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
    if corpus.suffix == ".csv":  # an image list: scan every image (used to predict before measuring)
        import csv
        return {row["image"]: "" for row in csv.DictReader(corpus.open())}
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
    ap.add_argument("--keep", action="store_true", help="keep pulled images (predict-then-measure on the same image)")
    ap.add_argument("--tools", default=",".join(DEFAULT_TOOLS), help="comma list of " + ",".join(ALL_TOOLS))
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    meta: dict = {}
    subprocess.run("docker ps -q --filter name=pqcr-cbom- | xargs docker kill; "
                   "docker ps -q --filter ancestor=pqcr-theia-pr --filter ancestor=pqcr-theia-stock "
                   "--filter ancestor=ghcr.io/cyclonedx/cdxgen:latest | xargs docker kill",
                   shell=True, capture_output=True)
    tools = [t.strip() for t in a.tools.split(",") if t.strip()]
    unknown = set(tools) - set(ALL_TOOLS)
    if unknown:
        raise SystemExit(f"unknown tools: {sorted(unknown)}")
    cdx = ensure_tools(meta, tools)
    cdx139 = ensure_cdxgen_npm(meta) if any(t.startswith("cdxgen139") for t in tools) else ""
    cbomgen = ensure_cbomgen(meta) if "cbomgen" in tools else ""
    old = json.loads((out / "tools.json").read_text()) if (out / "tools.json").exists() else {}
    (out / "tools.json").write_text(json.dumps({**old, **meta}, indent=1))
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
        if any(t.startswith("cdxgen") and not t.endswith("-cbom") for t in tools):
            sh(["docker", "save", "-o", str(tar_path), image], 600)
        jobs = {
            "theia-stock": ["docker", "run", "--rm", *SOCK, THEIA_STOCK[0], "image", image],
            "theia-pr": ["docker", "run", "--rm", *SOCK, THEIA_PR[0], "image", image],
            "theia-fix": ["docker", "run", "--rm", *SOCK, THEIA_FIX[0], "image", image],
            "theia-rebased": ["docker", "run", "--rm", *SOCK, THEIA_REBASED[0], "image", image,
                              "--spec-version", "1.7"],
        }
        # cdxgen: scan the saved tar (no registry lookups), write to a file, short timeout, two project types
        for ptype in ("docker", "oci"):
            jobs[f"cdxgen-{ptype}"] = ["docker", "run", "--rm", "-v", f"{out.resolve()}:/work", cdx, "-t", ptype,
                                      "--include-crypto", "--spec-version", "1.6", "-o", f"/work/{safe}.cdxgen-{ptype}.out",
                                      f"/work/{tar_path.name}"]
        jobs["cdxgen139-docker"] = ["docker", "run", "--rm", "-v", f"{out.resolve()}:/work", cdx139, "-t", "docker",
                                    "--include-crypto", "--spec-version", "1.7", "-o",
                                    f"/work/{safe}.cdxgen139-docker.out", f"/work/{tar_path.name}"]
        # cdxgen's `cbom` command is where its config readers (tlsGroupConfig: nginx, Apache, openssl.cnf,
        # java.security) run; it scans a directory, so give it the image's flattened filesystem.
        fs_tar = out / f"{safe}.rootfs.tar"
        if ("cdxgen139-cbom" in tools or "cbomgen" in tools) and not (
                out / f"{safe}.cbomgen.json").exists():
            cid = sh(["docker", "create", "--platform", platform, image], 120)[1].strip()
            if cid:
                sh(["sh", "-c", f"docker export {cid} > '{fs_tar}'"], 900)
                subprocess.run(["docker", "rm", "-f", cid], capture_output=True)
        jobs["cdxgen139-cbom"] = ["docker", "run", "--rm", "-v", f"{out.resolve()}:/work", "--entrypoint", "sh", cdx139,
                                  "-c", f"mkdir -p /tmp/fs && tar -xf /work/{fs_tar.name} -C /tmp/fs 2>/dev/null; "
                                        f"cbom -o /work/{safe}.cdxgen139-cbom.out /tmp/fs"]
        # cbom-generator scans directories: give it the flattened image filesystem, as a rootfs (--cross-arch)
        # with service discovery and its enterprise plugins; fall back to a plain path scan if that yields nothing.
        P = "/tmp/fs"
        paths = f"{P}/etc {P}/usr {P}/opt {P}/lib {P}/bin {P}/sbin"
        jobs["cbomgen"] = ["docker", "run", "--rm", "-v", f"{out.resolve()}:/work", "--entrypoint", "sh", cbomgen,
                           "-c", f"mkdir -p {P} && tar -xf /work/{fs_tar.name} -C {P} 2>/dev/null; "
                                 f"cbom-generator --cross-arch --rootfs-prefix {P} --discover-services --plugin-dir /opt/cbomgen/plugins/ubuntu "
                                 f"--no-personal-data --cyclonedx-spec=1.7 --threads 4 -o /work/{safe}.cbomgen.out "
                                 f"--pqc-report /work/{safe}.cbomgen.pqc.txt {paths} 2>&1 | tail -40; "
                                 f"[ -s /work/{safe}.cbomgen.out ] || (cd /opt/cbomgen && cbom-generator --cross-arch "
                                 f"--rootfs-prefix {P} --plugin-dir plugins/ubuntu --cyclonedx-spec=1.7 "
                                 f"-o /work/{safe}.cbomgen.out {paths} 2>&1 | tail -20); "
                                 f"[ -s /work/{safe}.cbomgen.out ] || cbom-generator --discover-services "
                                 f"--plugin-dir /opt/cbomgen/plugins/ubuntu --cyclonedx-spec=1.7 "
                                 f"-o /work/{safe}.cbomgen.out {paths} 2>&1 | tail -20"]
        jobs = {k: v for k, v in jobs.items() if k in tools}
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
            console = so
            if produced.exists():
                so = produced.read_text()
                produced.unlink()
            dest.write_text(so)
            tail = console[-3000:] if tool == "cbomgen" else ""
            (out / f"{safe}.{tool}.log").write_text(f"rc={rc} seconds={time.time() - t0:.0f}\n{se[-2000:]}\n--- stdout tail ---\n{tail}")
            print(f"[{tool}] {image} rc={rc} bytes={len(so)} {time.time() - t0:.0f}s", flush=True)
        tar_path.unlink(missing_ok=True)
        fs_tar.unlink(missing_ok=True)
        if not image.startswith("pqcr-syn/") and not a.keep:
            subprocess.run(["docker", "image", "rm", image], capture_output=True)
    print("cbom run complete", flush=True)


if __name__ == "__main__":
    sys.exit(main())
