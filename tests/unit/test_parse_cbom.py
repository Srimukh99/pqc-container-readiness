from cbom.parse_cbom import CbomClaim, parse_cbom, score

PR_DOC = {"specVersion": "1.7", "components": [{"cryptoProperties": {"protocolProperties": {"cipherSuites": [
    {"name": "TLS_AES_256_GCM_SHA384", "tlsGroups": ["X25519MLKEM768", "x25519", "secp256r1"]}]}}}]}
CLASSICAL = {"components": [{"cryptoProperties": {"protocolProperties": {"cipherSuites": [
    {"tlsGroups": ["x25519", "secp256r1"]}]}}}]}
LIB_ONLY = {"components": [{"name": "ML-KEM-768", "cryptoProperties": {"assetType": "algorithm"}},
                           {"name": "openssl", "properties": [{"name": "note", "value": "supports X25519MLKEM768"}]}]}


def test_structured_hybrid_claim():
    c = parse_cbom(PR_DOC)
    assert c.tls_groups == {"x25519mlkem768", "x25519", "secp256r1"} and c.claims_hybrid


def test_classical_claim_is_not_silent():
    c = parse_cbom(CLASSICAL)
    assert c.tls_groups == {"x25519", "secp256r1"} and not c.claims_hybrid


def test_library_mention_is_not_a_group_claim():
    c = parse_cbom(LIB_ONLY)
    assert c.tls_groups == set() and c.mentions_hybrid


def test_empty_and_garbage_are_silent():
    assert parse_cbom({}).tls_groups == set()
    assert parse_cbom(None).tls_groups == set()


def test_score_cases():
    hyb, cls, none = parse_cbom(PR_DOC), parse_cbom(CLASSICAL), parse_cbom({})
    assert score(hyb, True) == "correct" and score(cls, False) == "correct"
    assert score(cls, True) == "wrong" and score(hyb, False) == "wrong"
    assert score(none, True) == "silent" and score(none, False) == "silent"


def test_config_property_groups_are_loose_only():
    from cbom.parse_cbom import score_loose
    doc = {"components": [{"name": "openssl.cnf", "properties": [
        {"name": "theia:openssl:Groups", "value": "X25519MLKEM768:X25519"}]}]}
    c = parse_cbom(doc)
    assert c.tls_groups == set() and c.config_groups == {"x25519mlkem768", "x25519"}
    assert score(c, True) == "silent" and score_loose(c, True) == "correct" and score_loose(c, False) == "wrong"
