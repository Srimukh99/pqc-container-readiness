"""Run with frozen v4 as PYTHONPATH. P3 only, no static analysis, no pruning."""
import csv
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from harness import run_image as harness
from harness.record import _verdict
from harness.run_corpus import expand_run_args, resolve_platform

repo = Path(__file__).resolve().parents[1]
v4 = Path(harness.__file__).resolve().parents[1]
assert subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=v4).strip() == b"3cb3e5ee0a57892c13c2bdb6f3de5ed875ec8342"
subprocess.run(["git", "diff", "--exit-code", "HEAD", "--", "harness"], cwd=v4, check=True)
root = Path(sys.argv[1]).resolve()
certs = root / "certs"
certs.mkdir(parents=True, exist_ok=True)
for path in list((repo / "corpus/loop3/m9/assets").iterdir()) + [v4 / "results/certs" / name for name in ("s.pem","s.crt","s.key","s.p12")]:
    dest = certs / path.name
    if not dest.exists():
        shutil.copyfile(path, dest)
    assert dest.read_bytes() == path.read_bytes()
rows = {}
with (repo / "corpus/loop3/m9/c2-m9.csv").open() as f:
    for r in csv.DictReader(f):
        args = expand_run_args(r["run_args"], certs)
        harness.d.guard_run_args(args, certs)
        digest = r["image"].split("@")[1]
        if digest in rows:
            assert rows[digest]["run_args"] == r["run_args"]
        rows.setdefault(digest, r)
print("Preflight passed", len(rows), "unique digests", flush=True)
if "--check" in sys.argv:
    sys.exit()
# V4 also discovers SSH banners. Refuse any such endpoint before a non-TLS exchange.
def no_ssh(*args, **kwargs):
    raise RuntimeError("SSH banner: skipped outside P3 scope")


harness._probe_ssh = no_ssh
# Retain local diagnostics for the target we started. Never publish raw container logs.
cleanup = harness.d.cleanup


def with_logs(cid, network, image, prune):
    try:
        if cid:
            path = root / (image.split("@")[1].split(":")[1] + ".log")
            with path.open("ab") as log:
                subprocess.run(["docker", "logs", "--tail", "180", cid], stdout=log,
                               stderr=subprocess.STDOUT, timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        print("Container log unavailable", flush=True)
    finally:
        cleanup(cid, network, image, prune)


harness.d.cleanup = with_logs
out = root / "p3.jsonl"
done = {json.loads(s)["digest"] for s in out.read_text().splitlines()} if out.exists() else set()
# Only retry explicitly selected failures. Never repeat a completed positive.
if "--retry" in sys.argv:
    previous = {}
    for source in sys.argv[sys.argv.index("--retry")+1].split(","):
        for x in map(json.loads, Path(source).read_text().splitlines()):
            previous[x["digest"]] = x
    families = set(sys.argv[sys.argv.index("--retry")+2:])
    rows = {k:v for k,v in rows.items() if k in previous and not previous[k]["passed"]
            and previous[k]["family"] in families}
for i, (digest, r) in enumerate(sorted(rows.items(), key=lambda pair: pair[1]["image"].startswith("registry1.")), 1):
    if digest in done:
        continue
    if shutil.disk_usage(root).free < 18 * 1024**3:
        sys.exit("Disk reserve reached")
    image = r["image"]
    print(i, len(rows), image.split("@")[0], flush=True)
    record = dict(digest=digest, image=image, family=r["software"], passed=False)
    try:
        platform = resolve_platform(image, "linux/arm64")
        record["platform"] = platform
        results = harness.run_image(image, platform=platform, condition=r["condition"],
                    extra_run_args=expand_run_args(r["run_args"], certs), mount_root=certs,
                    profiles=("P3",), starttls=r["starttls"] or None, start_timeout_s=90, prune=False)
        assert all(set(x.tls or {}) <= {"P3"} for x in results)
        record["passed"] = any(_verdict(x, "P3").startswith("selected:") for x in results)
        record["results"] = [json.loads(x.to_json()) for x in results]
    except (harness.d.DockerError, subprocess.SubprocessError, RuntimeError) as e:
        record["error"] = str(e).split("?", 1)[0][:240]
    print("pass" if record["passed"] else record.get("error", "review"), flush=True)
    with out.open("a") as f:
        print(json.dumps(record), file=f, flush=True)
        os.fsync(f.fileno())
