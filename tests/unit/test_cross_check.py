from analysis.cross_check import log_group, compare_obs


def test_log_group_names():
    assert log_group("...\nNegotiated TLS1.3 group: X25519MLKEM768\nDONE") == 0x11EC
    assert log_group("Negotiated TLS1.3 group: secp256r1") == 0x17
    assert log_group("Negotiated TLS1.3 group: <NULL>") is None
    assert log_group("no such line") is None


def test_compare():
    ok = {"selected_group": 0x11EC, "client_log": "CONNECTION ESTABLISHED\nNegotiated TLS1.3 group: X25519MLKEM768"}
    bad = {"selected_group": 0x1D, "client_log": "CONNECTION ESTABLISHED\nNegotiated TLS1.3 group: X25519MLKEM768"}
    assert compare_obs(ok) == "agree" and compare_obs(bad) == "disagree"
    assert compare_obs({"selected_group": None, "client_log": "alert"}) == "no_group"


def test_peer_temp_key_lines():
    assert log_group("Peer Temp Key: X25519, 253 bits\nDONE") == 0x1D
    assert log_group("Peer Temp Key: ECDH, prime256v1, 256 bits") == 0x17
    assert log_group("Peer Temp Key: ECDH, secp384r1, 384 bits") == 0x18
    assert log_group("Peer Temp Key: X448, 448 bits") == 0x1E


def test_tls12_probe_is_out_of_scope():
    from analysis.cross_check import main
    import json, tempfile
    r = {"image": "x", "port": 1, "tls": {"T12": {"selected_group": None,
         "client_log": "CONNECTION ESTABLISHED\nPeer Temp Key: X25519, 253 bits"}}}
    with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False) as f:
        f.write(json.dumps(r) + "\n")
    assert main([f.name])["counts"] == {"tls12_out_of_scope": 1}
