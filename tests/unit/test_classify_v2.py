from harness.probes.tls import TlsObservation, SERVER_HELLO, SERVER_ALERT, NO_SERVER_TLS
from harness.record import EndpointRecord, classify_endpoint

DONE = "CONNECTION ESTABLISHED\nProtocol version: TLSv1.3"


def ob(sel=None, outcome=SERVER_HELLO, log=DONE, alert=None):
    return TlsObservation(sel, False, None, alert, outcome != NO_SERVER_TLS, outcome, True, log)


def rec(notes=(), **obs):
    return EndpointRecord(image="i", digest=None, platform="p", condition="C2", port=443, protocol="tls",
                          status="ok", tls=obs, notes=list(notes))


def test_prefers_hybrid():
    c = classify_endpoint(rec(P1=ob(0x11EC), P3=ob(0x1D), P6=ob(0x11EC)))
    assert c["class"] == "hybrid_preferred" and c["preference"] == "hybrid" and c["support"] == "yes"


def test_supports_but_does_not_prefer():
    c = classify_endpoint(rec(P1=ob(0x1D), P3=ob(0x1D), P6=ob(0x11EC)))
    assert c["class"] == "hybrid_supported_not_preferred"


def test_classical_x25519_when_p6_refused():
    c = classify_endpoint(rec(P1=ob(0x1D), P3=ob(0x1D), P6=ob(None, SERVER_ALERT, "alert 40", 40)))
    assert c["class"] == "classical_x25519" and c["support"] == "no"


def test_support_unknown_without_p6():
    c = classify_endpoint(rec(P1=ob(0x1D), P3=ob(0x1D)))
    assert c["class"] == "classical_x25519" and c["support"] == "unknown"


def test_p256_only():
    c = classify_endpoint(rec(P1=ob(None, SERVER_ALERT, "alert", 40), P3=ob(0x17), P6=ob(None, SERVER_ALERT, "a", 40)))
    assert c["class"] == "p256_only"


def test_server_hello_without_completion_does_not_count():
    c = classify_endpoint(rec(P1=ob(0x11EC, log="error: verify failed"), P3=ob(0x1D)))
    assert c["preference"] == "incomplete" and c["class"] == "inconclusive"


def test_timeout_is_inconclusive_not_refused():
    c = classify_endpoint(rec(["P1: probe timed out"], P1=ob(None, NO_SERVER_TLS, ""), P3=ob(0x1D)))
    assert c["preference"] == "inconclusive" and c["class"] == "inconclusive"


def test_silent_close_counts_as_refusal_when_classical_completes_on_same_port():
    c = classify_endpoint(rec(P1=ob(None, NO_SERVER_TLS, ""), P3=ob(0x17)))
    assert c["preference"] == "refused" and c["class"] == "p256_only"


def test_from_json_ignores_extra_corpus_fields():
    import json
    r = rec(P1=ob(0x11EC))
    d = json.loads(r.to_json())
    d.update(corpus_notes="x", prediction={}, static={}, entrypoint=[], image_created=None)
    assert EndpointRecord.from_json(json.dumps(d)).image == "i"


def test_all_core_probes_timed_out_is_timeout_not_no_tls(monkeypatch):
    from harness import run_image as ri
    from harness import docker_ops as d
    monkeypatch.setattr(d, "exec_probe", lambda *a, **k: d.PROBE_TIMEOUT)
    rec = ri._probe_tls("probe", "net", 443, 5, dict(image="i", digest=None, platform="p", condition="C0"),
                        None, ("P1", "P2", "P3"))
    assert rec.status == "timeout"


def test_client_timeout_exit_code_is_recorded_and_detected():
    from harness.probes import tls as t
    cmd = t.probe_command("target", 443, "P1", 5)[2]
    assert "S_CLIENT_RC=$?" in cmd
    text = f"{t.CLIENT_BEGIN}\nConnecting to 1.2.3.4\nS_CLIENT_RC=124\n{t.CLIENT_END}\n{t.BEGIN}\n{t.END}"
    assert t.parse_capture(text, 443).client_timed_out is True
    text2 = f"{t.CLIENT_BEGIN}\nCONNECTION ESTABLISHED\nS_CLIENT_RC=0\n{t.CLIENT_END}\n{t.BEGIN}\n{t.END}"
    assert t.parse_capture(text2, 443).client_timed_out is False


def test_hanging_server_becomes_timeout(monkeypatch):
    from harness import run_image as ri
    from harness import docker_ops as d
    from harness.probes import tls as t
    hung = f"{t.CLIENT_BEGIN}\nConnecting to 1.2.3.4\nS_CLIENT_RC=124\n{t.CLIENT_END}\n{t.BEGIN}\n{t.END}"
    monkeypatch.setattr(d, "exec_probe", lambda *a, **k: hung)
    rec = ri._probe_tls("probe", "net", 443, 5, dict(image="i", digest=None, platform="p", condition="C0"),
                        None, ("P1", "P2", "P3"))
    assert rec.status == "timeout"
