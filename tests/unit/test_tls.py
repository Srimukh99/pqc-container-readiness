from pathlib import Path

from harness.probes.tls import BEGIN, END, parse_capture, probe_command

FIX = Path(__file__).parent.parent / "fixtures" / "tshark"
HRR = "cf21ad74e59a6111be1d8c021e65b891c2a211167abb8c5e079e09e2c8a8339c"
RND = "1f" * 32


def load(name):
    return (FIX / name).read_text()


def test_parse_direct_hybrid():
    o = parse_capture(load("direct_hybrid.txt"))
    assert (o.selected_group, o.hrr, o.is_tls) == (0x11EC, False, True)


def test_parse_hrr_then_hybrid():
    o = parse_capture(load("hrr_hybrid.txt"))
    assert o.hrr and o.hrr_group == 0x11EC and o.selected_group == 0x11EC


def test_parse_direct_classical():
    assert parse_capture(load("direct_x25519.txt")).selected_group == 0x001D


def test_parse_alert_only():
    o = parse_capture(load("alert_handshake_failure.txt"))
    assert o.selected_group is None and o.alert == 40


def test_classify_non_tls_output():
    assert parse_capture(f"{BEGIN}\n{END}").is_tls is False


def test_colon_separated_random_and_hex_group():
    text = f"{BEGIN}\n2\t{':'.join(HRR[i:i+2] for i in range(0, 64, 2))}\t0x11ec\t\n{END}"
    o = parse_capture(text)
    assert o.hrr and o.hrr_group == 0x11EC and o.selected_group is None


def test_probe_command_disables_verification():
    cmd = " ".join(probe_command("t", 443, "P2", 10))
    assert "-groups X25519:X25519MLKEM768" in cmd and "-verify_quiet" in cmd and "-tls1_3" in cmd


def test_probe_command_decodes_nonstandard_port_as_tls():
    assert "tcp.port==8443,tls" in " ".join(probe_command("t", 8443, "P1", 10))
