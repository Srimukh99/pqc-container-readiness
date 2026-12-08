from pathlib import Path

from harness.probes.ssh import parse_audit, parse_kex_line, split_output, ssh_command

FIX = Path(__file__).parent.parent / "fixtures" / "ssh"


def load(name):
    return (FIX / name).read_text()


def test_kex_mlkem():
    assert parse_kex_line(load("vv_openssh10.txt")) == "mlkem768x25519-sha256"


def test_kex_sntrup():
    assert parse_kex_line(load("vv_openssh92.txt")) == "sntrup761x25519-sha512@openssh.com"


def test_kex_missing_returns_none():
    assert parse_kex_line("ssh: connect to host t port 22: Connection refused") is None


def test_audit_pq_offered():
    a = parse_audit(load("audit_openssh10.json"))
    assert "mlkem768x25519-sha256" in a.pq_offered and a.banner.startswith("SSH-2.0-OpenSSH_10")


def test_audit_garbage_is_empty():
    a = parse_audit("not json")
    assert a.banner is None and a.kex_offered is None and a.audit_ok is False


def test_split_output_roundtrip():
    vv, audit = split_output("---SSHVV---\ndebug1: kex: algorithm: x\n---AUDIT---\n{\"a\":1}\n---END---\n")
    assert "kex: algorithm: x" in vv and audit == '{"a":1}'


def test_ssh_command_is_noninteractive():
    cmd = " ".join(ssh_command("t", 22, 10))
    assert "BatchMode=yes" in cmd and "ssh-audit -j -t 10" in cmd and " -T " not in cmd
