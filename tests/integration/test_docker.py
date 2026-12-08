"""Docker-backed tests. Run on the Mac: pytest -m integration -v"""
import pytest

from harness.run_image import run_image
from tests.conftest import docker_run

pytestmark = pytest.mark.integration

# Pre-registered predictions (spec 6.1). Do not edit after the first run: record deviations as findings.
SMOKE_TABLE = [
    ("nginx-bookworm", "tls", False, False),                   # OpenSSL 3.0: no ML-KEM
    ("nginx-trixie", "tls", True, True),                       # OpenSSL 3.5 default tuple -> HRR upgrade
    ("nginx-alpine321", "tls", False, False),                  # OpenSSL 3.3
    ("nginx-alpine323", "tls", True, True),                    # OpenSSL 3.5
    ("nginx-trixie-classical-override", "tls", False, False),  # ssl_ecdh_curve X25519:prime256v1
    ("sshd-bookworm", "ssh", True, None),                      # OpenSSH 9.2: sntrup761x25519
    ("sshd-trixie", "ssh", True, None),                        # OpenSSH 10.0: mlkem768x25519
    ("go124-tls", "tls", True, None),                          # Go 1.24 default; P2 HRR recorded, not asserted
]


def test_probe_image_has_pq_toolchain(probe_image):
    kv = dict(l.split("=", 1) for l in docker_run(probe_image, ["verify.sh"]).splitlines() if "=" in l)
    assert kv["OPENSSL_VERSION"].startswith(("3.5", "3.6", "4."))
    assert int(kv["OPENSSH_VERSION"].split(".")[0]) >= 10
    assert kv["SSH_AUDIT_VERSION"] == "3.9.0"
    assert kv["MLKEM_KEM"] == "yes"


def test_exited_target_records_status(probe_image):
    recs = run_image("busybox:1.37", probe_image=probe_image, extra_run_args=["true"], start_timeout_s=15)
    assert [r.status for r in recs] == ["exited"]


def test_plain_http_port_is_skipped(probe_image):
    recs = run_image("nginx:1.27-alpine", probe_image=probe_image)
    assert recs and all(r.status in ("no_tls_handshake", "no_listener") for r in recs)
    assert not any(r.protocol == "tls" for r in recs)


@pytest.mark.parametrize("name,proto,pq,hrr", SMOKE_TABLE)
def test_smoke_prediction(probe_image, built_synthetic, name, proto, pq, hrr):
    ok = [r for r in run_image(f"pqcr-syn/{name}:test", probe_image=probe_image) if r.status == "ok"]
    assert len(ok) == 1, ok
    r = ok[0]
    assert r.protocol == proto and r.pq_by_default is pq, r
    if hrr is not None:
        assert r.tls["P2"].hrr is hrr, r.tls["P2"]
