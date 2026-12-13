"""Pin wave images to digests without pulling them.

`targets` writes the list the Mac resolves (scripts/loop3/resolve-digests.sh): one row per image, with its
registry kind and, for Iron Bank, the repo1 project path and branch whose hardening_manifest.yaml lists the real
tags (Iron Bank images often have no :latest). `merge` reads the Mac's results and returns image -> ref@digest.
Docker Hub is resolved with HEAD requests, which do not count against Hub's pull rate limit.
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
from pathlib import Path

HUB_HOSTS = ("docker.io/", "index.docker.io/", "registry-1.docker.io/")


def hub_repo(image: str):
    ref = image
    for h in HUB_HOSTS:
        if ref.startswith(h):
            ref = ref[len(h):]
    name, _, tag = ref.partition(":")
    first = name.split("/")[0]
    if "." in first or ":" in first or first == "localhost":
        return None
    if "/" not in name:
        name = f"library/{name}"
    return name, tag or "latest"


def targets(candidates: Path, projects: list[dict], max_wave: int = 1, min_wave: int = 1) -> list[dict]:
    p1 = {}
    for p in projects:
        path = p.get("path_with_namespace") or ""
        if path.startswith("dsop/"):
            p1[f"registry1.dso.mil/ironbank/{path[5:]}"] = (path, p.get("default_branch") or "master")
    out, seen = [], set()
    for r in csv.DictReader(open(candidates, newline="")):
        if not r.get("wave") or not (min_wave <= int(r["wave"]) <= max_wave):
            continue
        if any(i.startswith("bitnamicharts/") for i in r["images"].split("|")):
            r["images"] = "|".join(i for i in r["images"].split("|") if not i.startswith("bitnamicharts/"))
        for img in (i for i in r["images"].split("|") if i):
            if img in seen:
                continue
            seen.add(img)
            if img.startswith("registry1.dso.mil/"):
                path, branch = p1.get(img.split(":")[0], ("", ""))
                out.append({"image": img, "kind": "registry1", "repo1_path": path, "branch": branch})
            else:
                out.append({"image": img, "kind": "hub" if hub_repo(img) else "other", "repo1_path": "", "branch": ""})
    return out


def merge(results: Path):
    pinned, counts = {}, collections.Counter()
    for r in csv.DictReader(open(results, newline=""), delimiter="\t"):
        counts[r["status"]] += 1
        if r["status"] == "ok" and r.get("digest"):
            pinned[r["image"]] = f"{r['ref'] or r['image']}@{r['digest']}"
    return pinned, dict(counts)


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("targets")
    t.add_argument("--candidates", type=Path, default=Path("corpus/loop3/candidates.csv"))
    t.add_argument("--raw", type=Path, default=Path("corpus/loop3/sources/raw"))
    t.add_argument("--max-wave", type=int, default=1)
    t.add_argument("--min-wave", type=int, default=1)
    t.add_argument("--out", type=Path, default=Path("corpus/loop3/wave1-targets.tsv"))
    m = sub.add_parser("merge")
    m.add_argument("results", type=Path)
    m.add_argument("--out", type=Path, default=Path("corpus/loop3/wave1-pinned.csv"))
    a = ap.parse_args()
    if a.cmd == "targets":
        projects = []
        for f in sorted(a.raw.glob("s8-*.json")):
            try:
                projects += json.loads(f.read_text())
            except ValueError:
                pass
        rows = targets(a.candidates, projects, a.max_wave, a.min_wave)
        with open(a.out, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["image", "kind", "repo1_path", "branch"], delimiter="\t")
            w.writeheader(); w.writerows(rows)
        print(f"{len(rows)} images -> {a.out}", dict(collections.Counter(r["kind"] for r in rows)))
    else:
        pinned, counts = merge(a.results)
        with open(a.out, "w", newline="") as f:
            w = csv.writer(f); w.writerow(["image", "pinned"])
            for k in sorted(pinned): w.writerow([k, pinned[k]])
        print(counts, f"-> {a.out}")


if __name__ == "__main__":
    main()
