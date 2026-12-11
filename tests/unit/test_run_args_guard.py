import csv
from pathlib import Path

import pytest

from harness.docker_ops import guard_run_args
from harness.probes.tls import probe_command, starttls_for

ROOT = Path(__file__).parent.parent.parent


@pytest.mark.parametrize("bad", [["-p", "443:443"], ["--publish=8443:8443"], ["--publish", "1:1"], ["-P"],
                                 ["--publish-all"], ["--network", "host"], ["--net=host"], ["--network=bridge"],
                                 ["--privileged"], ["--add-host", "x:1.2.3.4"], ["-p8443:8443"]])
def test_run_args_refuses_publish_and_host_network(bad):
    with pytest.raises(ValueError):
        guard_run_args(bad + ["--", "server"])


def test_run_args_allows_command_args_after_separator():
    guard_run_args(["-e", "A=1", "-v", "/c:/certs:ro", "--", "mysqld", "-P", "3306", "-p"])


def test_existing_corpora_pass_guard():
    from harness.run_corpus import expand_run_args
    for f in sorted((ROOT / "corpus").glob("*.csv")):
        for row in csv.DictReader(open(f, newline="")):
            guard_run_args(expand_run_args(row.get("run_args") or "", Path("/certs")))


def test_starttls_row_override_beats_port_map():
    assert starttls_for(587, None) == "smtp" and starttls_for(3389, "ldap") == "ldap"
    assert starttls_for(443, None) is None and starttls_for(5432, None) == "postgres"
    assert starttls_for(143, None) == "imap" and starttls_for(389, None) == "ldap" and starttls_for(5222, None) == "xmpp"


def test_starttls_rejects_unknown_protocol():
    with pytest.raises(ValueError):
        starttls_for(25, "gopher")


def test_probe_command_decodes_starttls_on_nonstandard_port():
    script = probe_command("target", 3389, "P1", 5, "ldap")[2]
    assert "-starttls ldap" in script and "-d tcp.port==3389,ldap" in script


def test_run_image_passes_row_starttls_to_probe(monkeypatch):
    import harness.run_image as ri
    seen = {}

    def fake_probe(probe_image, network, port, probe_s, base, starttls=None):
        seen["starttls"] = starttls
        return "rec"
    monkeypatch.setattr(ri, "_probe_tls", fake_probe)
    import inspect
    src = inspect.getsource(ri.run_image)
    assert "_probe_tls(probe_image, network, port, probe_s, base, starttls)" in src


def test_starttls_per_port_override():
    assert starttls_for(3389, "3389=ldap,2525=smtp") == "ldap" and starttls_for(2525, "3389=ldap,2525=smtp") == "smtp"
    assert starttls_for(443, "3389=ldap") is None and starttls_for(143, "3389=ldap") == "imap"
