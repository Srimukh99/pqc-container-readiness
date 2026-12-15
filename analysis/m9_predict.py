"""M9 binary hybrid prediction. No runtime measurements as input."""
import posixpath
import re

from analysis.cbom_layers import app_rule, claim_library
from harness.static import analyze_tar, join_continuations, openssl_groups, predict_v2


def predict_image(stream, ref, family, argv):
    return predict_facts(analyze_tar(stream, follow_links=True), ref, family, argv)


def predict_facts(facts, ref, family, argv):
    # evidence/loop3-policy/README.md (M6): identify the Go server, not a helper.
    # Prefer exact executable names. Also handle a wrapper launching the family binary.
    candidates = [posixpath.basename(a) for a in argv if not a.startswith("-")] + [family]
    paths = sorted(facts.go_binaries)
    server = next((p for name in candidates for p in paths
                   if posixpath.basename(p) == name), None)
    label, reason = predict_v2(facts, [server] if server else argv)["tls"]
    source = "harness/static.py:predict_v2"
    if server:
        version = facts.go_binaries[server]
        label = tuple(map(int, version.split(".")[:2])) >= (1, 24)
        reason = f"Go {version} crypto/tls default ({server})"
        source = "evidence/loop3-policy/README.md"
    elif reason.startswith(("OpenSSL ", "no OpenSSL library")):
        configs = {p: join_continuations(t) for p, t in facts.configs.items()}
        if openssl_groups(configs)[0] is None:
            for path, body in configs.items():
                if posixpath.basename(path) != "openssl.cnf":
                    continue
                if any(re.search(r"^\s*default_properties\s*=.*\bfips\s*=\s*yes\b",
                                 line.split("#")[0], re.I) for line in body.splitlines()):
                    label, reason = False, f"fips=yes without Groups, classical X25519 ({path})"
                    source = "evidence/loop3-policy/README.md"
                    break
    override = app_rule(ref, family)
    if override != "defer":
        label, reason = override, f"application rule for {ref}"
        source = "analysis/cbom_layers.py:app_rule"
    return dict(v2=label, reason=reason, source=source,
                library=claim_library(facts.to_dict()), library_source="analysis/cbom_layers.py:claim_library")
