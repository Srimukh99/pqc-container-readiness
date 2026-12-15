"""Build a trustedCertEntry separately from the lab private-key entry.

Use the already pinned ZooKeeper JRE, offline, with only the public cert mounted.
"""
import csv
from pathlib import Path
import subprocess
import sys
import uuid

root = Path(sys.argv[1]).resolve()
public = root / "s.crt"
out = root / "m9-trust.p12"
assert public.is_file() and not out.exists()
ref = next(r["image"] for r in csv.DictReader(open("corpus/loop3/m9/c2-m9.csv"))
           if r["image"].startswith("zookeeper:latest@"))
network = "pqcr-" + uuid.uuid4().hex[:8]
subprocess.run(["docker", "network", "create", "--internal", network], check=True)
try:
    data = subprocess.check_output([
        "docker", "run", "--pull=never", "--rm", "--network", network,
        "--cap-drop", "ALL", "-v", f"{public}:/lab.crt:ro", "--entrypoint", "sh", ref,
        "-ec", "keytool -importcert -noprompt -alias lab -file /lab.crt -keystore /tmp/lab.p12 "
        "-storetype PKCS12 -storepass changeit >&2 && keytool -list -keystore /tmp/lab.p12 "
        "-storepass changeit | grep trustedCertEntry >&2 && cat /tmp/lab.p12"])
    assert data.startswith(b"0") and len(data) > 256
    with out.open("xb") as f:
        f.write(data)
finally:
    subprocess.run(["docker", "network", "rm", network], check=True)
