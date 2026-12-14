from harness import docker_ops as d
from harness.probes import tls

PROC = """  sl  local_address rem_address   st tx_queue rx_queue tr tm->when retrnsmt   uid  timeout inode
   0: 00000000:1F90 00000000:0000 0A 00000000:00000000 00:00000000 00000000   999        0 1 1
   1: 0100007F:0CEA 00000000:0000 0A 00000000:00000000 00:00000000 00000000   999        0 2 1
   2: 0B00A8C0:1F90 0C00A8C0:D431 01 00000000:00000000 00:00000000 00000000   999        0 3 1
  sl  local_address                         remote_address                        st tx_queue rx_queue
   0: 00000000000000000000000000000000:20FB 00000000000000000000000000000000:0000 0A 00000000:00000000
   1: 00000000000000000000000001000000:1A0B 00000000000000000000000000000000:0000 0A 00000000:00000000
"""


def test_parse_proc_net_listeners():
    ports = d.parse_proc_net_tcp(PROC)
    assert ports == {8080: "any", 3306: "loopback", 8443: "any", 6667: "loopback"}


def test_handshake_completion_flag():
    ok = tls.TlsObservation(0x11EC, False, None, None, True, tls.SERVER_HELLO, True,
                            "Connecting to 1.2.3.4\nCONNECTION ESTABLISHED\nProtocol version: TLSv1.3")
    bad = tls.TlsObservation(0x11EC, False, None, 51, True, tls.SERVER_HELLO, True, "error: alert 51")
    assert ok.completed is True and bad.completed is False


def test_ports_to_probe_merges_netns_and_sweep_and_drops_loopback():
    from harness.run_image import ports_to_probe
    assert ports_to_probe({8080: "any", 3306: "loopback"}, [443, 8080]) == [443, 8080]
    assert ports_to_probe({}, [443]) == [443]


def test_record_carries_discovery_note():
    from harness.record import EndpointRecord
    r = EndpointRecord(image="x", digest=None, platform="p", condition="C0", port=0, protocol="tls", status="ok",
                       discovery_note="loopback-only listeners (not reachable, not probed): [6667]")
    assert '"discovery_note"' in r.to_json()
