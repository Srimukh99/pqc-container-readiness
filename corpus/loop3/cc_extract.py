"""Stream the CryptoCensus dataset archive and list the images with a PQC-capable library.

Replicates classify.library_pqc_capable from github.com/CristhianKapelinski/cryptocensus @1d47ff6 (OpenSSL
library package >= 3.5, or any package naming oqs) and analyze.aggregate's rule (only ok images count).
Writes cryptocensus801.csv and checks the paper's numbers (801 of 11,962). Stdlib only."""
import csv
import json
import re
import sys
import tarfile

_OPENSSL_PKG = re.compile(r"^(openssl|libssl\d*|libcrypto\d*)(-dev|-libs)?$")


def capable(name, version):
    n, v = (name or "").lower(), (version or "").strip()
    if "oqs" in n:
        return True
    if _OPENSSL_PKG.match(n):
        try:
            parts = v.split(":")[-1].replace("~", ".").replace("-", ".").split(".")
            major = int(parts[0])
            minor = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 0
            return (major, minor) >= (3, 5)
        except (ValueError, IndexError):
            return False
    return False


archive, out = sys.argv[1], sys.argv[2]
ok = 0
rows = []
with tarfile.open(archive, "r:gz") as tf:
    for m in tf:
        if not (m.isfile() and m.name.startswith("records/") and m.name.endswith(".json")):
            continue
        h = tf.extractfile(m)
        if h is None:
            continue
        try:
            im = json.load(h)
        except ValueError:
            continue
        if not im.get("ok"):
            continue
        ok += 1
        libs = [l for l in im.get("libraries", []) if capable(l.get("name"), l.get("version"))]
        if libs:
            rows.append({"reference": im["reference"], "digest": im.get("digest") or "",
                         "capable_libs": ";".join(sorted({f"{l['name']}={l['version']}" for l in libs})),
                         "all_openssl": ";".join(sorted({f"{l['name']}={l['version']}" for l in im.get("libraries", [])
                                                         if _OPENSSL_PKG.match((l.get('name') or '').lower())})),
                         "files_scanned": im.get("files_scanned", 0)})
rows.sort(key=lambda r: r["reference"])
with open(out, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["reference", "digest", "capable_libs", "all_openssl", "files_scanned"])
    w.writeheader()
    w.writerows(rows)
uniq = len({r["reference"] for r in rows})
print(f"ok images: {ok} (paper: 11,962)  pqc-capable images: {uniq} (paper: 801)")
print("REPRODUCED" if (ok, uniq) == (11962, 801) else "MISMATCH — check before use")
