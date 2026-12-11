from harness.probes.tls import TlsObservation
from harness.record import EndpointRecord, classify_pq_by_default, effective_timeouts
from harness.run_image import discovery_command, parse_discovery


def obs(g, hrr=False):
    return TlsObservation(g, hrr, None, None, True)


def rec(**kw):
    base = dict(image="i", digest="d", platform="linux/arm64", condition="C0", port=443, protocol="tls", status="ok")
    base.update(kw)
    return EndpointRecord(**base)


def test_pq_by_default_tls_uses_p1_only():
    r = rec(tls={"P1": obs(0x11EC), "P2": obs(0x001D), "P3": obs(0x001D)})
    assert classify_pq_by_default(r) is True


def test_pq_by_default_false_for_classical_p1():
    assert classify_pq_by_default(rec(tls={"P1": obs(0x001D)})) is False


def test_pq_by_default_none_when_not_ok():
    assert classify_pq_by_default(rec(status="timeout")) is None


def test_pq_by_default_ssh():
    assert classify_pq_by_default(rec(protocol="ssh", port=22, ssh_kex="mlkem768x25519-sha256")) is True
    assert classify_pq_by_default(rec(protocol="ssh", port=22, ssh_kex="curve25519-sha256")) is False


def test_amd64_scales_timeouts():
    assert effective_timeouts("linux/amd64", 30, 10) == (90, 30)
    assert effective_timeouts("linux/arm64", 30, 10) == (30, 10)


def test_record_roundtrips_json():
    r = rec(tls={"P1": obs(0x11EC), "P2": obs(0x11EC, hrr=True)})
    assert EndpointRecord.from_json(r.to_json()) == r


def test_parse_discovery():
    assert parse_discovery("22 SSH-2.0-\n443 \nnoise\n") == {22: "SSH-2.0-", 443: ""}


def test_discovery_targets_alias():
    assert "/dev/tcp/target/$p" in " ".join(discovery_command([22, 443]))


def test_pq_by_default_none_without_server_hello():
    nohello = TlsObservation(None, False, None, 40, True, "server_alert")
    assert classify_pq_by_default(rec(tls={"P1": nohello})) is None


def test_run_target_splits_flags_and_command(monkeypatch):
    from harness import docker_ops
    seen = {}
    monkeypatch.setattr(docker_ops, "_docker", lambda *a, **k: seen.setdefault("args", a) and "cid")
    docker_ops.run_target("img", "linux/arm64", "net", ["-e", "A=1"])
    args = seen["args"]
    assert args[args.index("img") - 2:args.index("img")] == ("-e", "A=1") and args[-1] == "img"


# --- loop 3: CNSA 2.0 key-establishment labels (P4 = ML-KEM-1024 only, P5 = SecP384r1MLKEM1024 only) ---
from harness.probes.tls import CNSA_GROUP, PROFILES  # noqa: E402
from harness.record import classify_cnsa  # noqa: E402


def obs_full(selected=None, hrr=False, hrr_group=None, alert=None):
    return TlsObservation(selected, hrr, hrr_group, alert, True)


def test_profiles_include_cnsa_probes_and_keep_p1():
    assert PROFILES["P1"] == "*X25519MLKEM768:*X25519"
    assert PROFILES["P4"] == "*MLKEM1024" and PROFILES["P5"] == "*SecP384r1MLKEM1024" and CNSA_GROUP == 0x0202


def test_cnsa_label_requires_mlkem1024_selected():
    assert classify_cnsa(rec(tls={"P4": obs_full(selected=0x0202)})) == "cnsa_kem"
    assert classify_cnsa(rec(tls={"P4": obs_full(hrr=True, hrr_group=0x001D, selected=0x001D)})) == "no"


def test_cnsa_hybrid_when_only_p5_succeeds():
    assert classify_cnsa(rec(tls={"P4": obs_full(alert=40), "P5": obs_full(selected=0x11ED)})) == "cnsa_hybrid"


def test_cnsa_no_and_unknown():
    assert classify_cnsa(rec(tls={"P4": obs_full(alert=40), "P5": obs_full(alert=40)})) == "no"
    assert classify_cnsa(rec(status="timeout")) is None and classify_cnsa(rec(protocol="ssh")) is None
    assert classify_cnsa(rec(tls={"P1": obs_full(selected=0x11EC)})) is None   # loop 1/2 records: no P4/P5


def test_headline_label_unchanged_by_new_profiles():
    r = rec(tls={"P1": obs_full(selected=0x11EC), "P4": obs_full(alert=40), "P5": obs_full(alert=40)})
    assert classify_pq_by_default(r) is True


def test_record_roundtrip_keeps_cnsa_field():
    r = rec(tls={"P4": obs_full(selected=0x0202)}, cnsa="cnsa_kem")
    assert EndpointRecord.from_json(r.to_json()).cnsa == "cnsa_kem"
