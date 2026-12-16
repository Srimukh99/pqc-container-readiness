"""Static predictions from pinned local images. No target is started.

Usage: python -m analysis.m9_seal LAB_DIR STAGING_DIR
LAB_DIR holds ordered attempts.json listing {"revision":..., "directory":...}
for each P3 batch. Export outputs only after all exclusions are reviewed.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys

from analysis.m9_predict import predict_image
from harness.run_corpus import expand_run_args, entrypoint_of

FREEZE = "6a4a6ccd7949e8510908a53d57eb7c50e3317d61"
V4 = "3cb3e5ee0a57892c13c2bdb6f3de5ed875ec8342"
BASE = "corpus/loop3/m9/"


def command(*args):
    return subprocess.check_output(args, text=True).strip()


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_record(x):
    if x["digest"] != x["image"].split("@")[1]:
        raise ValueError("digest mismatch")
    passed = False
    for result in x.get("results", []):
        tls = result.get("tls") or {}
        if set(tls) - {"P3"} or result["harness_sha"] != V4 or result["image"] != x["image"]:
            raise ValueError("unexpected P3 provenance")
        obs = tls.get("P3", {})
        if (obs.get("capture_ok") and obs.get("selected_group") in (29, 23)
                and "CONNECTION ESTABLISHED" in (obs.get("client_log") or "")
                and not any(n.startswith("P3: probe timed out") for n in result["notes"])):
            passed = True
    if passed != x["passed"]:
        raise ValueError("P3 mismatch " + x["image"])


def attempts(lab):
    entries = {}
    aliases = {}
    for row in csv.DictReader(open(BASE + "images.csv")):
        aliases.setdefault(row["digest"], []).append(row["ref"])
    for batch in json.loads((lab / "attempts.json").read_text()):
        revision = command("git", "rev-parse", batch["revision"])
        rows = csv.DictReader(io.StringIO(command("git", "show", revision + ":" + BASE + "c2-m9.csv")))
        by_image = {r["image"]: r for r in rows}
        for line in (lab / batch["directory"] / "p3.jsonl").read_text().splitlines():
            x = json.loads(line)
            validate_record(x)
            digest = x["digest"]
            if x["image"] != aliases[digest][0] + "@" + digest:
                raise ValueError("not first pinned reference")
            if digest in entries and entries[digest][0]["passed"]:
                raise ValueError("repeat after success")
            entries[digest] = (x, by_image[x["image"]], revision, batch["directory"])
    if set(entries) != set(aliases):
        raise ValueError(f"unfinished P3: {len(aliases)-len(entries)} remaining")
    return entries, aliases


def static(row, platform, certs):
    image = row["image"]
    identity = command("docker", "image", "inspect", "--format", "{{.Os}}/{{.Architecture}} {{.Id}}", image)
    arch, image_id = identity.split()
    if arch != platform:
        raise ValueError("platform mismatch")
    args = expand_run_args(row["run_args"], certs)
    argv = entrypoint_of(image, args)
    if "--entrypoint" in args:
        argv = [args[args.index("--entrypoint")+1]] + (args[args.index("--")+1:] if "--" in args else [])
    cid = command("docker", "create", "--network", "none", "--platform", platform, image, "/bin/true")
    try:
        with subprocess.Popen(["docker", "export", cid], stdout=subprocess.PIPE) as p:
            result = predict_image(p.stdout, image, row["software"], argv)
            while p.stdout.read(1024*1024):
                pass
            if p.wait() != 0:
                raise RuntimeError("incomplete export")
    finally:
        command("docker", "rm", cid)
    return dict(result, image_id=image_id, platform=arch, freeze=FREEZE)


def main(lab, staging):
    subprocess.run(["git", "diff", "--exit-code", FREEZE, "--", "analysis/m9_predict.py",
                    "analysis/cbom_layers.py", "harness/static.py"], check=True)
    entries, aliases = attempts(lab)
    staging.mkdir(exist_ok=True)
    for digest, (x, row, revision, directory) in entries.items():
        path = staging / (digest.split(":")[1] + ".json")
        if path.exists():
            cached = json.loads(path.read_text())
            if cached["revision"] != revision or cached["image"] != x["image"]:
                raise ValueError("stale prediction")
            continue
        print("Static export", x["image"], flush=True)
        record = static(row, x["platform"], lab / directory / "certs")
        record.update(image=x["image"], family=x["family"], digest=digest,
                      aliases=aliases[digest], p3_pass=x["passed"], revision=revision)
        with path.open("x") as f:
            print(json.dumps(record, sort_keys=True), file=f)
    out = staging / "PREDICTIONS.jsonl"
    with out.open("x") as f:
        for digest in aliases:
            f.write((staging / (digest.split(":")[1] + ".json")).read_text())
    with (staging / "SHA256SUMS").open("x") as f:
        print(sha(out), " " + out.name, file=f)


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
