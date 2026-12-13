from harness.probes import tls


def _cap(rows):
    body = "\n".join("\t".join(r) for r in rows)
    return f"{tls.BEGIN}\n{body}\n{tls.END}"


def test_handshake_size_and_time_are_recorded():
    rows = [
        # srcport, types, random, keyshare groups, hrr sel, alert, time, frame len
        ["41000", "1", "", "0x11ec,0x001d", "", "", "0.000100", "1630"],           # client hello (hybrid share)
        ["443", "2,8,11,15,20", "aa", "0x11ec", "", "", "0.012600", "2900"],       # server flight
    ]
    o = tls.parse_capture(_cap(rows), 443)
    assert o.selected_group == 0x11EC
    assert o.client_hello_bytes == 1630
    assert o.server_flight_bytes == 2900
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
