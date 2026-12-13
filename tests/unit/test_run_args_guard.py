import csv
from pathlib import Path

import pytest

from harness.docker_ops import guard_run_args
from harness.probes.tls import probe_command, starttls_for

ROOT = Path(__file__).parent.parent.parent


BAD = [["-p", "443:443"], ["--publish=8443:8443"], ["--publish", "1:1"], ["-P"], ["--publish-all"],
       ["--network", "host"], ["--net=host"], ["--network=bridge"], ["--privileged"], ["--add-host", "x:1.2.3.4"],
       ["-p8443:8443"], ["-dp", "80:80"], ["-itP"], ["-tp8443:8443"], ["-p[::]:8443:8443"], ["-p:8443"],
       ["-v", "/var/run/docker.sock:/var/run/docker.sock"], ["--mount", "type=bind,src=/var/run/docker.sock,dst=/s"],
       ["-v", "/:/host"], ["-v", "/etc:/etc2:ro"], ["--pid=host"], ["--userns=host"], ["--ipc=host"], ["--uts=host"],
       ["--cap-add=ALL"], ["--cap-add", "SYS_ADMIN"], ["--cap-add", "NET_ADMIN"], ["--device", "/dev/sda"],
       ["--security-opt", "seccomp=unconfined"], ["--dns", "8.8.8.8"], ["--label", "--"], ["--unknown-flag"],
       ["notaflag"]]


@pytest.mark.parametrize("bad", BAD)
def test_run_args_refuses_publish_and_host_network(bad):
    with pytest.raises(ValueError):
        guard_run_args(bad + ["--", "server"], mount_root=Path("/certs"))


def test_value_flag_cannot_swallow_separator():
    with pytest.raises(ValueError):
        guard_run_args(["--label", "--", "-p", "80:80", "nginx"], mount_root=Path("/certs"))


def test_run_args_allows_command_args_after_separator():
    guard_run_args(["-e", "A=1", "-v", "/certs:/certs:ro", "--", "mysqld", "-P", "3306", "-p"], mount_root=Path("/certs"))


def test_mounts_only_from_mount_root_or_named_volume():
    guard_run_args(["-v", "/certs/nginx.conf:/etc/nginx/conf.d/x.conf:ro", "-v", "data:/data"], mount_root=Path("/certs"))
    with pytest.raises(ValueError):
        guard_run_args(["-v", "/home/user/secret:/x"], mount_root=Path("/certs"))
    with pytest.raises(ValueError):
        guard_run_args(["-v", "/certs/../etc:/x"], mount_root=Path("/certs"))
    with pytest.raises(ValueError):
        guard_run_args(["-v", "/anything:/x"])  # no mount root given: host mounts refused


def test_safe_caps_allowed_dangerous_refused():
    guard_run_args(["--cap-add", "IPC_LOCK", "--memory", "1g", "--pids-limit", "2048", "--entrypoint", "sh", "-w", "/x"])


def test_existing_corpora_pass_guard():
    from harness.run_corpus import expand_run_args
    for f in sorted((ROOT / "corpus").glob("*.csv")):
        for row in csv.DictReader(open(f, newline="")):
            guard_run_args(expand_run_args(row.get("run_args") or "", Path("/certs")), mount_root=Path("/certs"))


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
    monkeypatch.setattr(ri.d, "image_identity", lambda img: ("dig", "id"))
    monkeypatch.setattr(ri.d, "pull_if_missing", lambda *a: None)
    monkeypatch.setattr(ri.d, "exposed_ports", lambda img: [587])
    monkeypatch.setattr(ri.d, "create_network", lambda n: None)
    monkeypatch.setattr(ri.d, "run_target", lambda *a, **k: "cid")
    monkeypatch.setattr(ri.d, "container_running", lambda cid: True)
    monkeypatch.setattr(ri.d, "cleanup", lambda *a, **k: None)
    monkeypatch.setattr(ri.d, "exec_probe", lambda *a, **k: "")
    monkeypatch.setattr(ri, "parse_discovery", lambda text: {587: "220 smtp"})

    def fake_probe(probe_image, network, port, probe_s, base, starttls=None, *extra, **kw):
        seen[port] = starttls
        return ri.EndpointRecord(port=port, protocol="tls", status="ok", **base)
    monkeypatch.setattr(ri, "_probe_tls", fake_probe)
    monkeypatch.setattr(ri.time, "sleep", lambda s: None)
    ri.run_image("img", starttls="587=smtp", mount_root=None)
    assert seen == {587: "587=smtp"}


def test_override_ports_are_added_to_discovery():
    from harness.run_image import discovery_ports
    assert {3389, 1389}.issubset(set(discovery_ports([443], "3389=ldap,1389=ldap")))
    assert 443 in discovery_ports([443], None)


def test_starttls_per_port_override():
    assert starttls_for(3389, "3389=ldap,2525=smtp") == "ldap" and starttls_for(2525, "3389=ldap,2525=smtp") == "smtp"
    assert starttls_for(443, "3389=ldap") is None and starttls_for(143, "3389=ldap") == "imap"
