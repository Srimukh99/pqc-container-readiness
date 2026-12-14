from harness.probes import tls


def _cap(rows):
    body = "\n".join("\t".join(r) for r in rows)
    return f"{tls.BEGIN}\n{body}\n{tls.END}"


def test_handshake_size_and_time_are_recorded():
    rows = [
        # srcport, types, random, keyshare groups, hrr sel, alert, time, hs lengths, tcp segments
        ["41000", "1", "", "0x11ec,0x001d", "", "", "0.000100", "1531", "2"],        # hybrid CH split over 2 segments
        ["443", "2,8,11,15,20", "aa", "0x11ec", "", "", "0.012600", "1178,10,800,90,48", ""],
    ]
    o = tls.parse_capture(_cap(rows), 443)
    assert o.selected_group == 0x11EC
    assert o.client_hello_bytes == 1535          # handshake body + 4-byte header, whole message not last packet
    assert o.client_hello_segments == 2
    assert o.server_hello_bytes == 1182
    assert abs(o.server_hello_ms - 12.5) < 0.01


def test_old_six_column_rows_still_parse():
    o = tls.parse_capture(_cap([["443", "2", "aa", "0x001d", "", ""]]), 443)
    assert o.selected_group == 0x001D and o.client_hello_bytes is None


def test_image_created_date_is_read_locally(monkeypatch):
    from harness import run_corpus as rc
    class R: returncode = 0; stdout = "2024-03-01T10:00:00.123Z\n"
    monkeypatch.setattr(rc.subprocess, "run", lambda *a, **k: R())
    assert rc.image_created("x") == "2024-03-01T10:00:00.123Z"


def test_hybrid_only_profile_separates_support_from_preference():
    assert tls.PROFILES["P6"] == "X25519MLKEM768"
    cmd = " ".join(tls.probe_command("target", 443, "P6", 5))
    assert "-groups X25519MLKEM768 " in cmd


def test_hello_retry_is_not_counted_as_server_hello():
    hrr_random = tls.HRR_RANDOM if hasattr(tls, "HRR_RANDOM") else None
    if hrr_random is None:
        import pytest; pytest.skip("no HRR constant")
    rows = [
        ["41000", "1", "", "0x001d", "", "", "0.0001", "300", ""],
        ["443", "2", hrr_random, "", "0x11ec", "", "0.0010", "84", ""],
        ["41000", "1", "", "0x11ec", "", "", "0.0020", "1531", "2"],
        ["443", "2,8", "aa", "0x11ec", "", "", "0.0050", "1178,10", ""],
    ]
    o = tls.parse_capture(_cap(rows), 443)
    assert o.hrr and o.server_hello_bytes == 1182


def test_tls12_probe_is_opt_in_and_offers_only_tls12():
    assert "T12" not in tls.PROFILES                 # never part of a default run
    cmd = tls.probe_command("target", 443, "T12", 5)[2]
    assert "-tls1_2" in cmd and "-tls1_3" not in cmd and "-groups" not in cmd


def test_tls12_answer_is_recorded_from_client_log():
    o = tls.parse_capture(_cap([["443", "2", "aa", "", "", "", "0.001", "80", ""]]), 443)
    assert o.selected_group is None                  # TLS 1.2 ServerHello carries no key_share
    assert o.is_tls and o.outcome == tls.SERVER_HELLO   # but it is a ServerHello: the server accepted TLS 1.2


def test_p7_fips_hybrid_probe_is_opt_in():
    assert "P7" not in tls.PROFILES
    cmd = tls.probe_command("target", 443, "P7", 5)[2]
    assert "SecP256r1MLKEM768" in cmd and "-tls1_3" in cmd
