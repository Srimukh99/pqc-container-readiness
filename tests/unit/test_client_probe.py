from harness import client_probe as cp


def test_client_run_argv_is_isolated_and_mounts_assets():
    argv = cp.client_argv("postgres:17", "net1", "psql -c 1", "/repo/corpus/assets", "linux/arm64")
    assert argv[:2] == ["run", "--rm"] and "--network" in argv and argv[argv.index("--network") + 1] == "net1"
    assert "-p" not in argv and "--publish" not in argv
    assert "/repo/corpus/assets:/lab:ro" in argv
    assert argv[-3:] == ["sh", "-c", "psql -c 1"]
    assert "--entrypoint" in argv


def test_pick_hello_for_port():
    logs = '{"listening": [5432]}\n{"port": 5432, "client_hello": {"offers_hybrid": true}, "note": null}\n'
    assert cp.first_hello(logs, 5432)["client_hello"]["offers_hybrid"] is True
    assert cp.first_hello(logs, 3306) is None
