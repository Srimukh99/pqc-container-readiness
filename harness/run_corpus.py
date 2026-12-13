"""Run the whole corpus: for each image, static prediction (no execution) then live handshakes.

Usage: python -m harness.run_corpus [--corpus corpus/images.csv] [--out results/corpus.jsonl]
                                    [--only S1-official] [--prune] [--limit N]
Resumable: images already present in --out are skipped.
"""
from __future__ import annotations

import argparse
import csv
import json
import shlex
import subprocess
import sys
from pathlib import Path

from harness import docker_ops as d
from harness.run_image import REPO, run_image
from harness.static import analyze_tar, predict

PY_SERVER = ("import ssl,http.server as h;s=h.HTTPServer(('',8443),h.SimpleHTTPRequestHandler);"
             "c=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);c.load_cert_chain('/certs/s.crt','/certs/s.key');"
             "s.socket=c.wrap_socket(s.socket,server_side=True);s.serve_forever()")
SLOW_START = {"java", "go", "elasticsearch", "keycloak", "cassandra", "jenkins", "tomcat", "jetty", "gitea", "nextcloud"}
NODE_SERVER = ("const f=require('fs');require('https').createServer({key:f.readFileSync('/certs/s.key'),"
               "cert:f.readFileSync('/certs/s.crt')},(q,r)=>r.end('ok')).listen(8443)")


def ensure_certs(probe_image: str, certs: Path) -> Path:
    certs.mkdir(parents=True, exist_ok=True)
    if not (certs / "s.p12").exists():
        subprocess.run(["docker", "run", "--rm", "-v", f"{certs}:/out", "--entrypoint", "bash", probe_image, "-c",
                        "openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes -days 365 "
                        "-subj /CN=target -keyout /out/s.key -out /out/s.crt && "
                        "openssl pkcs12 -export -in /out/s.crt -inkey /out/s.key -out /out/s.p12 "
                        "-passout pass:changeit && chmod 644 /out/*"], check=True)
    if not (certs / "s.pem").exists():  # cert + key in one file, for HAProxy's `crt`
        (certs / "s.pem").write_bytes((certs / "s.crt").read_bytes() + (certs / "s.key").read_bytes())
    for asset in (REPO / "corpus" / "assets").iterdir():
        (certs / asset.name).write_bytes(asset.read_bytes())
    return certs


def expand_run_args(raw: str, certs: Path) -> list[str]:
    if not raw:
        return []
    args = shlex.split(raw)
    return [a.replace("{CERTS}", str(certs)).replace("{PY}", PY_SERVER).replace("{NODE}", NODE_SERVER) for a in args]


def entrypoint_of(image: str, run_args: list[str]) -> list[str]:
    out = subprocess.run(["docker", "image", "inspect", "--format", "{{json .Config.Entrypoint}}|{{json .Config.Cmd}}",
                          image], capture_output=True, text=True, check=True).stdout.strip()
    ep, cmd = (json.loads(x) or [] for x in out.split("|", 1))
    if "--" in run_args:
        cmd = run_args[run_args.index("--") + 1:]
    return list(ep) + list(cmd)


def image_created(image: str) -> str | None:
    """Build date recorded in the image config (local inspect, no registry call): for 'stale images stay classical'."""
    r = subprocess.run(["docker", "image", "inspect", "--format", "{{.Created}}", image], capture_output=True, text=True)
    return r.stdout.strip() or None if r.returncode == 0 else None


def resolve_platform(image: str, preferred: str) -> str:
    """Pull for the preferred platform; when the image has no build for it (an error, or Docker quietly storing
    the only build it has, as with most Iron Bank images), run that build emulated. Recorded in each record."""
    try:
        d.pull_if_missing(image, preferred)
    except d.DockerError as e:
        if "no matching manifest" not in str(e) and "does not match the specified platform" not in str(e):
            raise
        d.pull_if_missing(image, "linux/amd64")
        return "linux/amd64"
    actual = d.local_platform(image)
    ok = bool(actual) and all(actual.split("/", 1)) and "/" in actual   # "os/arch"; a chart artifact has neither
    return actual if ok and actual != preferred else preferred


def static_facts(image: str, platform: str):
    cid = subprocess.run(["docker", "create", "--platform", platform, image], capture_output=True, text=True,
                         check=True).stdout.strip()
    try:
        p = subprocess.Popen(["docker", "export", cid], stdout=subprocess.PIPE)
        facts = analyze_tar(p.stdout)
        p.wait()
        return facts
    finally:
        subprocess.run(["docker", "rm", "-f", cid], capture_output=True)


def done_images(out: Path) -> set[tuple[str, str]]:
    if not out.exists():
        return set()
    seen = set()
    for line in out.read_text().splitlines():
        try:
            r = json.loads(line)
            seen.add((r["image"], r["condition"]))
        except (json.JSONDecodeError, KeyError):
            continue
    return seen


def done_images_all(paths) -> set[tuple[str, str]]:
    seen: set[tuple[str, str]] = set()
    for p in paths:
        seen |= done_images(Path(p))
    return seen


def claim(claims_dir: Path, image: str, cond: str) -> bool:
    """Atomically claim (image, condition) for this worker, so parallel workers never measure the same target."""
    import hashlib, os
    Path(claims_dir).mkdir(parents=True, exist_ok=True)
    name = hashlib.sha256(f"{image}|{cond}".encode()).hexdigest()[:32]
    try:
        os.close(os.open(Path(claims_dir) / name, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
        return True
    except FileExistsError:
        return False


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", default=str(REPO / "corpus" / "images.csv"))
    ap.add_argument("--out", default=str(REPO / "results" / "corpus.jsonl"))
    ap.add_argument("--platform", default="linux/arm64")
    ap.add_argument("--probe-image", default="pqcr-probe:latest")
    ap.add_argument("--only", default=None, help="stratum prefix, e.g. S1")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--prune", action="store_true", help="remove each non-synthetic image after scanning")
    ap.add_argument("--profiles", default=None, help="comma list, e.g. P3 for classical-only recipe validation")
    ap.add_argument("--claims", default=None, help="shared claims directory for parallel workers")
    ap.add_argument("--also-done", nargs="*", default=[], help="other results files whose targets count as done")
    a = ap.parse_args()

    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    certs = ensure_certs(a.probe_image, (REPO / "results" / "certs").resolve())
    seen = done_images_all([out, *a.also_done])
    rows = [r for r in csv.DictReader(open(a.corpus)) if not a.only or r["stratum"].startswith(a.only)]
    if a.limit:
        rows = rows[: a.limit]
    for i, row in enumerate(rows, 1):
        image, cond = row["image"], row["condition"] or "C0"
        if (image, cond) in seen:
            continue
        if a.claims and not claim(Path(a.claims), image, cond):
            continue
        print(f"[{i}/{len(rows)}] {image} ({row['stratum']}, {cond})", flush=True)
        run_args = expand_run_args(row["run_args"], certs)
        meta = {"stratum": row["stratum"], "software": row["software"], "corpus_notes": row["notes"]}
        try:
            platform = resolve_platform(image, a.platform)
            ep = entrypoint_of(image, run_args)
            facts = static_facts(image, platform)
            pred = predict(facts, ep)
            meta.update(static=facts.to_dict(), entrypoint=ep, image_created=image_created(image),
                        prediction={k: {"label": v[0], "reason": v[1]} for k, v in pred.items()})
            slow = row["software"] in SLOW_START or cond == "C1-runtime"
            recs = run_image(image, platform=platform, condition=cond, probe_image=a.probe_image,
                             extra_run_args=run_args, start_timeout_s=120 if slow else 45,
                             starttls=(row.get("starttls") or None), mount_root=certs,
                             profiles=tuple(a.profiles.split(",")) if a.profiles else None)
            lines = [{**json.loads(r.to_json()), **meta} for r in recs]
        except Exception as e:  # record and continue; never stop the batch for one image
            lines = [{"image": image, "condition": cond, "status": "error", "port": 0, "protocol": "unknown",
                      "notes": [f"{type(e).__name__}: {str(e)[:500]}"], **meta}]
        with out.open("a") as f:
            for l in lines:
                f.write(json.dumps(l, sort_keys=True) + "\n")
                print(f"    port={l.get('port')} {l.get('protocol')} {l.get('status')} "
                      f"pq={l.get('pq_by_default')} predicted={meta.get('prediction', {})}", flush=True)
        if a.prune and not image.startswith("pqcr-syn/"):
            subprocess.run(["docker", "image", "rm", image], capture_output=True)
    print("corpus run complete", flush=True)


if __name__ == "__main__":
    sys.exit(main())
