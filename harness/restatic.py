"""Post-hoc second-pass static prediction (v2) over the corpus. Static only: no container is started.

Usage: python -m harness.restatic [--out results/predictions-v2.jsonl] [--prune]
Writes one record per (image, protocol): {"image", "protocol", "label", "reason", "platform", "image_id"}.
Resumable. NOT pre-registered: the locked predictions are in corpus.jsonl and are never edited.
"""
from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
from pathlib import Path

from harness import docker_ops as d
from harness.run_corpus import entrypoint_of, expand_run_args
from harness.run_image import REPO
from harness.static import analyze_tar, predict_v2


def facts_v2(image: str, platform: str):
    cid = subprocess.run(["docker", "create", "--platform", platform, image], capture_output=True, text=True,
                         check=True).stdout.strip()
    try:
        p = subprocess.Popen(["docker", "export", cid], stdout=subprocess.PIPE)
        facts = analyze_tar(p.stdout, follow_links=True)
        p.wait()
        return facts
    finally:
        subprocess.run(["docker", "rm", "-f", cid], capture_output=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", default=str(REPO / "corpus" / "images.csv"))
    ap.add_argument("--out", default=str(REPO / "results" / "predictions-v2.jsonl"))
    ap.add_argument("--platform", default="linux/arm64")
    ap.add_argument("--prune", action="store_true")
    a = ap.parse_args()
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    seen = {json.loads(l)["image"] for l in out.read_text().splitlines()} if out.exists() else set()
    certs = (REPO / "results" / "certs").resolve()
    for row in csv.DictReader(open(a.corpus)):
        image = row["image"]
        if image in seen:
            continue
        print(f"[v2] {image}", flush=True)
        platform = a.platform
        try:
            try:
                d.pull_if_missing(image, platform)
            except d.DockerError as e:
                if "no matching manifest" not in str(e):
                    raise
                platform = "linux/amd64"
                d.pull_if_missing(image, platform)
            ep = entrypoint_of(image, expand_run_args(row["run_args"], certs))
            facts = facts_v2(image, platform)
            ident = subprocess.run(["docker", "image", "inspect", "--format", "{{.Id}}", image],
                                   capture_output=True, text=True).stdout.strip()
            lines = [{"image": image, "protocol": k, "label": v[0], "reason": v[1], "platform": platform,
                      "image_id": ident} for k, v in predict_v2(facts, ep).items()]
        except Exception as e:
            lines = [{"image": image, "protocol": "tls", "label": None, "reason": f"error: {str(e)[:200]}"}]
        with out.open("a") as f:
            for l in lines:
                f.write(json.dumps(l, sort_keys=True) + "\n")
        if a.prune and not image.startswith("pqcr-syn/"):
            subprocess.run(["docker", "image", "rm", image], capture_output=True)
    print("restatic complete", flush=True)


if __name__ == "__main__":
    sys.exit(main())
