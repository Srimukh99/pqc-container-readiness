from harness import run_image as ri
from harness.probes import tls


def test_probe_tls_runs_only_requested_profiles(monkeypatch):
    sent = []
    monkeypatch.setattr(ri.d, "exec_probe", lambda img, net, cmd, t: sent.append(cmd) or "")
    base = dict(image="x", platform="linux/arm64", condition="C2-tls-validate", probe_image="p@sha256:1",
                started_at="t", harness_sha="h", digest=None)
    ri._probe_tls("p", "n", 8443, 5, base, None, profiles=("P3",))
    assert len(sent) == 1 and tls.PROFILES["P3"] in " ".join(map(str, sent[0]))
