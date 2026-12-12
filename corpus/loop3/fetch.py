"""Loop 3 source fetchers. Public lists only; no credentials, no logins.

Every network call is a plain HTTPS GET of a public list (registry catalogue, GitHub). Nothing here
connects to a server under study or to any live system. Run on the user's Mac when a host is not
reachable from the cloud workspace (the CLI prints the URL it could not fetch).
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
import sys
import time
import urllib.request
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

import yaml

UA = "pqc-container-readiness-research/1.0 (+https://github.com/Srimukh99/pqc-container-readiness)"
NOW = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass
class SourceEntry:
    source: str
    name: str
    image: str
    pulls: int | None = None
    homepage: str | None = None
    fetched_at: str = NOW


def pull_count(v) -> int | None:
    """Docker Hub gives ints (v2) or strings like '1B+', '500M+', '10K+' (search API)."""
    if v is None:
        return None
    if isinstance(v, int):
        return v
    s = str(v).strip().rstrip("+").upper()
    mult = {"K": 10**3, "M": 10**6, "B": 10**9}
    try:
        return int(float(s[:-1]) * mult[s[-1]]) if s and s[-1] in mult else int(s)
    except (ValueError, IndexError):
        return None


def parse_docker_official(payload: dict) -> list[SourceEntry]:
    return [SourceEntry("S1", r["name"], f"{r['name']}:latest", pull_count(r.get("pull_count")))
            for r in payload.get("results", [])]


def parse_docker_verified(payload: dict) -> list[SourceEntry]:
    out = []
    for r in payload.get("results", []):
        repo = r.get("id") or r.get("slug") or r.get("name")
        if not repo or "/" not in repo:
            continue
        out.append(SourceEntry("S2", repo.split("/")[-1], f"{repo}:latest", pull_count(r.get("pull_count"))))
    return out


def parse_bitnami_tree(paths: list[str]) -> list[SourceEntry]:
    """Bitnami stopped publishing docker.io/bitnami on 2025-08-28; the catalogue was moved, unmaintained,
    to docker.io/bitnamilegacy. S3L = that frozen catalogue (source list from bitnami/containers on GitHub)."""
    out = []
    for p in paths:
        parts = p.strip("/").split("/")
        if len(parts) == 2 and parts[0] == "bitnami" and "." not in parts[1]:
            out.append(SourceEntry("S3L", parts[1], f"bitnamilegacy/{parts[1]}:latest"))
    return out


def parse_docker_namespace(payload: dict, source: str, namespace: str) -> list[SourceEntry]:
    """Docker Hub v2 /v2/repositories/<namespace>/ page (used for bitnamisecure = S3S)."""
    return [SourceEntry(source, r["name"], f"{namespace}/{r['name']}:latest", pull_count(r.get("pull_count")))
            for r in payload.get("results", [])]


def parse_chainguard(paths: list[str]) -> list[SourceEntry]:
    out = []
    for p in paths:
        parts = p.strip("/").split("/")
        if len(parts) == 2 and parts[0] == "images":
            out.append(SourceEntry("S4", parts[1], f"cgr.dev/chainguard/{parts[1]}:latest"))
    return out


def parse_redhat_catalog(payload: dict) -> list[SourceEntry]:
    out = []
    for r in payload.get("data", []):
        reg, repo = r.get("registry", ""), r.get("repository", "")
        if reg == "registry.access.redhat.com" and repo.startswith("ubi"):
            # ubi9/nginx-124 -> product nginx (strip the RHEL stream version so it merges with upstream)
            name = re.sub(r"-\d+$", "", repo.split("/")[-1]) if "/" in repo else repo
            out.append(SourceEntry("S5", name, f"{reg}/{repo}:latest"))
    return out


def parse_cncf_landscape(yaml_text: str) -> list[SourceEntry]:
    d = yaml.safe_load(yaml_text) or {}
    out = []
    for cat in d.get("landscape") or []:
        for sc in cat.get("subcategories") or []:
            for it in sc.get("items") or []:
                if it.get("project") in ("graduated", "incubating"):
                    out.append(SourceEntry("S6", it["name"], "", None, it.get("homepage_url")))
    return out


def parse_ironbank_projects(projects: list[dict]) -> list[SourceEntry]:
    """Iron Bank (DoD hardened images): repo1.dso.mil project dsop/<vendor>/.../<name> is published as
    registry1.dso.mil/ironbank/<vendor>/.../<name>. Metadata only; pulling needs the user's own account (S8 rule)."""
    out = []
    for p in projects:
        path = p.get("path_with_namespace") or ""
        parts = path.split("/")
        if p.get("archived") or len(parts) < 3 or parts[0] != "dsop":
            continue
        out.append(SourceEntry("S8", parts[-1], f"registry1.dso.mil/ironbank/{'/'.join(parts[1:])}:latest"))
    return out


def parse_registry1_repos(repos: list[dict]) -> list[SourceEntry]:
    """Iron Bank as actually published on Registry1 (Harbor project 'ironbank'), with Registry1's pull counts.
    Repositories with no artifacts are skipped. Fetched read-only with the user's own login (S8 rule)."""
    out = []
    for r in repos:
        name = r.get("name") or ""
        if not name.startswith("ironbank/") or not r.get("artifact_count"):
            continue
        out.append(SourceEntry("S8", name.rsplit("/", 1)[-1], f"registry1.dso.mil/{name}:latest",
                               pulls=r.get("pull_count")))
    return out


def load_raw_dir(raw: Path) -> list[SourceEntry]:
    """Parse catalogue pages fetched on the Mac (fetch-loop3-lists.command), by file-name prefix."""
    out: list[SourceEntry] = []
    reg = sorted((Path(raw).parent / "registry1").glob("*.json"))
    for f in reg:   # Registry1's own catalogue supersedes repo1 project paths (which differ from image names)
        try:
            out += parse_registry1_repos(json.loads(f.read_text()))
        except ValueError:
            pass
    lib = Path(raw) / "s1-library.txt"   # complete official list from github.com/docker-library/official-images
    if lib.exists():
        out += [SourceEntry("S1", n, f"{n}:latest") for n in lib.read_text().split() if n]
    for f in sorted(Path(raw).glob("*.json")):
        try:
            payload = json.loads(f.read_text())
        except ValueError:
            continue
        key = f.name.split("-")[0]
        if key == "s1":
            out += parse_docker_official(payload)
        elif key == "s2":
            out += parse_docker_verified(payload)
        elif key == "s3s":
            out += parse_docker_namespace(payload, "S3S", "bitnamisecure")
        elif key == "s5":
            out += parse_redhat_catalog(payload)
        elif key == "s8" and not reg:
            out += parse_ironbank_projects(payload if isinstance(payload, list) else [])
    return out


S8_REQUIRED = ("image", "terms_url", "terms_read_by", "terms_read_on")


def load_user_supplied(path: Path) -> list[SourceEntry]:
    """S8 government-hardened images: only from a list the user wrote after reading the registry's terms."""
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    cols = set(rows[0].keys()) if rows else set()
    missing = [c for c in S8_REQUIRED if c not in cols]
    if missing:
        raise ValueError(f"S8 list must have columns {S8_REQUIRED}; missing {missing}")
    out = []
    for r in rows:
        if not all((r.get(c) or "").strip() for c in S8_REQUIRED):
            raise ValueError(f"S8 row incomplete (every row needs terms_read_by and terms_read_on): {r}")
        out.append(SourceEntry("S8", r["image"].split("/")[-1].split(":")[0], r["image"], None, r["terms_url"]))
    return out


# ---- network side (thin; parsers above are what the tests cover) ----

def _get_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def _paged_docker(url: str, max_pages: int) -> list[dict]:
    out, page = [], 0
    while url and page < max_pages:
        payload = _get_json(url)
        out.append(payload)
        url, page = payload.get("next"), page + 1
        time.sleep(1.0)
    return out


def _clone(repo: str, dest: Path) -> None:
    if not dest.exists():
        subprocess.run(["git", "clone", "-q", "--depth", "1", "--filter=blob:none", "--no-checkout",
                        f"https://github.com/{repo}", str(dest)], check=True)


def _git_ls(repo: str, subdir: str, dest: Path) -> list[str]:
    _clone(repo, dest)
    return subprocess.run(["git", "-C", str(dest), "ls-tree", "--name-only", "HEAD", f"{subdir}/"],
                          capture_output=True, text=True, check=True).stdout.split()


def _git_file(repo: str, path: str, dest: Path) -> str:
    _clone(repo, dest)
    return subprocess.run(["git", "-C", str(dest), "show", f"HEAD:{path}"],
                          capture_output=True, text=True, check=True).stdout


def _redhat_all(page_size: int = 500, max_pages: int = 20) -> list[SourceEntry]:
    """All pages of the Red Hat catalogue for the public registry; fails loudly if the total is not reached."""
    out, total, page = [], None, 0
    while page < max_pages:
        payload = _get_json("https://catalog.redhat.com/api/containers/v1/repositories?filter=registry=="
                            f"registry.access.redhat.com&page_size={page_size}&page={page}")
        total = payload.get("total", total)
        data = payload.get("data", [])
        if not data:
            break
        out.extend(parse_redhat_catalog({"data": data}))
        page += 1
        if total is not None and page * page_size >= total:
            break
        time.sleep(1.0)
    if total is not None and page * page_size < total:
        raise RuntimeError(f"Red Hat catalogue truncated: {page * page_size} of {total}")
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=Path("corpus/loop3/sources"))
    ap.add_argument("--cache", type=Path, default=Path(".cache/loop3-src"))
    ap.add_argument("--s8", type=Path, help="user-supplied government-hardened image list (CSV)")
    ap.add_argument("--only", nargs="*", help="subset of S1 S2 S3L S3S S4 S5 S6 S8")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    a.cache.mkdir(parents=True, exist_ok=True)
    want = set(a.only or ["S1", "S2", "S3L", "S3S", "S4", "S5", "S6", "S8"])
    jobs = {
        "S1": lambda: [e for p in _paged_docker(
            "https://hub.docker.com/v2/repositories/library/?page_size=100&ordering=pull_count", 3)
            for e in parse_docker_official(p)],
        "S2": lambda: [e for i in range(1, 7) for e in parse_docker_verified(_get_json(
            f"https://hub.docker.com/api/search/v4?badges=verified_publisher&type=image&size=25&from={(i - 1) * 25}"
            "&order=desc&sort=pull_count"))],
        "S3L": lambda: parse_bitnami_tree(_git_ls("bitnami/containers", "bitnami", a.cache / "bitnami")),
        "S3S": lambda: [e for p in _paged_docker(
            "https://hub.docker.com/v2/repositories/bitnamisecure/?page_size=100", 3)
            for e in parse_docker_namespace(p, "S3S", "bitnamisecure")],
        "S4": lambda: parse_chainguard(_git_ls("chainguard-images/images", "images", a.cache / "chainguard")),
        "S5": lambda: _redhat_all(),
        "S6": lambda: parse_cncf_landscape(_git_file("cncf/landscape", "landscape.yml", a.cache / "landscape")),
        "S8": lambda: load_user_supplied(a.s8) if a.s8 else [],
    }
    log = [f"# Loop 3 source fetch {NOW}", ""]
    for key in sorted(want):
        try:
            entries = jobs[key]()
        except Exception as e:  # noqa: BLE001 - report and continue; the user re-runs on the Mac
            log.append(f"- {key}: NOT FETCHED ({type(e).__name__}: {e}); run on the Mac")
            print(f"{key}: could not fetch here: {e}", file=sys.stderr)
            continue
        with open(a.out / f"{key}.jsonl", "w") as f:
            for e in entries:
                f.write(json.dumps(asdict(e)) + "\n")
        log.append(f"- {key}: {len(entries)} entries")
    (a.out / "FETCHED.md").write_text("\n".join(log) + "\n")
    print("\n".join(log))


if __name__ == "__main__":
    main()
