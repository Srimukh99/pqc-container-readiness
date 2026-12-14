from harness import run_image as ri


def test_second_client_mode():
    assert ri.second_client_mode(5432, "postgres") == "postgres"
    assert ri.second_client_mode(3306, "mysql") == "mysql"
    assert ri.second_client_mode(443, None) == "none"
    assert ri.second_client_mode(25, "smtp") is None          # not supported by the Go probe: skipped, not guessed


def test_parse_second_client():
    assert ri.parse_second_client('{"curve":"X25519MLKEM768","curve_id":4588,"version":"TLS 1.3"}\n')["curve_id"] == 4588
    assert ri.parse_second_client("garbage") == {"error": "unparsed output: garbage"}
