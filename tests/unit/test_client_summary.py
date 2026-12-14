from analysis.client_summary import client_row


def test_client_row():
    rec = {"image": "postgres:17", "client": "psql (libpq)", "status": "ok",
           "hello": {"client_hello": {"supported_groups": [0x11EC, 0x1D, 0x17], "key_share_groups": [0x11EC, 0x1D],
                                      "supported_versions": [0x0304, 0x0303], "offers_hybrid": True,
                                      "sends_hybrid_share": True}}}
    r = client_row(rec)
    assert r["offers_hybrid"] and r["first_group"] == "X25519MLKEM768" and r["tls13"]
    assert r["offers_mlkem1024_or_p384hybrid"] is False
