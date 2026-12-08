from pathlib import Path

from harness.probes.tls import BEGIN, END, parse_capture, probe_command

FIX = Path(__file__).parent.parent / "fixtures" / "tshark"
HRR = "cf21ad74e59a6111be1d8c021e65b891c2a211167abb8c5e079e09e2c8a8339c"
RND = "1f" * 32


def load(name):
    return (FIX / name).read_text()


def test_parse_direct_hybrid():
    o = parse_capture(load("direct_hybrid.txt"), 443)
    assert (o.selected_group, o.hrr, o.is_tls) == (0x11EC, False, True)


def test_parse_hrr_then_hybrid():
    o = parse_capture(load("hrr_hybrid.txt"), 443)
    assert o.hrr and o.hrr_group == 0x11EC and o.selected_group == 0x11EC


def test_parse_direct_classical():
    assert parse_capture(load("direct_x25519.txt"), 443).selected_group == 0x001D


def test_parse_alert_only():
    o = parse_capture(load("alert_handshake_failure.txt"), 443)
    assert o.selected_group is None and o.alert == 40


def test_classify_non_tls_output():
    assert parse_capture(f"{BEGIN}\n{END}", 443).is_tls is False


def test_colon_separated_random_and_hex_group():
    text = f"{BEGIN}\n443\t2\t{':'.join(HRR[i:i+2] for i in range(0, 64, 2))}\t\t0x11ec\t\n{END}"
    o = parse_capture(text, 443)
    assert o.hrr and o.hrr_group == 0x11EC and o.selected_group is None


def test_probe_command_disables_verification():
    cmd = " ".join(probe_command("t", 443, "P2", 10))
    assert "-groups X25519:X25519MLKEM768" in cmd and "-verify_quiet" in cmd and "-tls1_3" in cmd


def test_probe_command_decodes_nonstandard_port_as_tls():
    assert "tcp.port==8443,tls" in " ".join(probe_command("t", 8443, "P1", 10))


def test_client_hello_only_is_not_tls():
    o = parse_capture(load("client_hello_only.txt"), 443)
    assert o.is_tls is False and o.selected_group is None and o.outcome == "no_server_tls"


def test_server_alert_protocol_version():
    o = parse_capture(load("alert_protocol_version.txt"), 443)
    assert o.is_tls and o.outcome == "server_alert" and o.alert == 70


def test_capture_failed_marker():
    assert parse_capture(f"CAPTURE_FAILED\n{BEGIN}\n{END}", 443).capture_ok is False


def test_client_log_kept():
    o = parse_capture(f"---SCLIENT---\nProtocol version: TLSv1.3\n---SCLIENT-END---\n{BEGIN}\n{END}", 443)
    assert "TLSv1.3" in o.client_log


def test_hrr_outcome_label():
    assert parse_capture(load("hrr_hybrid.txt"), 443).outcome == "hrr+server_hello"


def test_starttls_postgres_has_no_port_override():
    cmd = " ".join(probe_command("t", 5432, "P1", 10, "postgres"))
    assert "-starttls postgres" in cmd and "tcp.port==5432,tls" not in cmd
