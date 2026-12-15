from harness.ebpf_observe import parse_procs, pick_tls_process, parse_server_hellos, summarize_tetragon, tetragon_policy, mapped_libs, summarize_ig, only_target, parse_events, render, summarize_events

MAPS = """aaaab000-aaaac000 r-xp 00000000 00:2a 123 /usr/sbin/nginx
ffff8000-ffff9000 r-xp 00000000 00:2a 456 /usr/lib/aarch64-linux-gnu/libssl.so.3
ffff9000-ffffa000 r-xp 00000000 00:2a 789 /usr/lib/aarch64-linux-gnu/libcrypto.so.3
ffffa000-ffffb000 r--p 00000000 00:2a 456 /usr/lib/aarch64-linux-gnu/libssl.so.3"""


def test_mapped_libs():
    assert mapped_libs(MAPS) == {"ssl": "/usr/lib/aarch64-linux-gnu/libssl.so.3",
                                 "crypto": "/usr/lib/aarch64-linux-gnu/libcrypto.so.3"}
    assert mapped_libs("x r-xp 0 0 1 /bin/traefik") == {}


def test_render_dynamic_and_static():
    t = "uprobe:{LIBSSL}:a uprobe:{LIBCRYPTO}:b"
    assert render(t, 42, mapped_libs(MAPS), "/usr/sbin/nginx") == \
        "uprobe:/proc/42/root/usr/lib/aarch64-linux-gnu/libssl.so.3:a uprobe:/proc/42/root/usr/lib/aarch64-linux-gnu/libcrypto.so.3:b"
    assert render(t, 7, {}, "/usr/bin/node") == "uprobe:/proc/7/root/usr/bin/node:a uprobe:/proc/7/root/usr/bin/node:b"


def test_parse_and_summarize_app_list():
    out = ("Attaching 14 probes...\nEV\tready\t0\t-\t-\nEV\tctx_new\t9\tnginx\t-\n"
           "EV\tctx_groups_list@lib\t9\tnginx\t?*X25519MLKEM768 / ?*X25519\nEV\tctx_groups_list\t9\tnginx\tprime256v1\n")
    evs = parse_events(out)
    s = summarize_events(evs)
    assert s["ready"] and s["groups_set_by"] == "app" and s["app_group_lists"] == ["prime256v1"] and s["library_default_lists"] == ["?*X25519MLKEM768 / ?*X25519"] and s["ctx_new"] == 1


def test_parse_nids_and_legacy():
    nids = "EV\tctx_groups_nids\t5\tmysqld\t2 \\x9f\\x01\\x00\\x00\\xcb\\x02\\x00\\x00\\x00\\x00\\x00\\x00\n"
    assert parse_events(nids)[0]["value"] == "prime256v1:secp384r1"
    legacy = "EV\tec_key_curve\t3\tpostgres\t415\nEV\tctx_tmp_ecdh\t3\tpostgres\t-\n"
    s = summarize_events(parse_events(legacy))
    assert s["groups_set_by"] == "legacy_ecdh" and s["legacy_curves"] == ["prime256v1"]


def test_config_and_default():
    conf = "EV\tconf_load\t1\tnginx\t/etc/ssl/openssl.cnf\nEV\tconf_cmd\t1\tnginx\tGroups=X25519:secp256r1\n"
    s = summarize_events(parse_events(conf))
    assert s["groups_set_by"] == "config" and s["conf_groups"] == ["X25519:secp256r1"]
    assert s["config_files"] == ["/etc/ssl/openssl.cnf"]
    d = "EV\tctx_new\t1\tredis\t-\nEV\tctx_groups_list@lib\t1\tredis\tdefault\n"
    assert summarize_events(parse_events(d))["groups_set_by"] == "library_default"
    c = "EV\tconf_cmd\t1\tx\tGroups=P-256\nEV\tctx_groups_list@conf\t1\tx\tP-256\n"
    assert summarize_events(parse_events(c))["groups_set_by"] == "config"
    assert summarize_events(parse_events("EV\tready\t0\t-\t-\n"))["groups_set_by"] == "unobserved"


def test_pidns_filter():
    out = ("EV\tready\t0\t-\t-\nEV\tctx_groups_list\t9/4026532001\tnginx\tprime256v1\n"
           "EV\tctx_groups_list\t77/4026532999\tother\tX25519\n")
    evs = parse_events(out)
    assert evs[1]["pid"] == 9 and evs[1]["pidns"] == 4026532001
    keep, dropped = only_target(evs, 4026532001)
    assert dropped == 1 and summarize_events(keep)["app_group_lists"] == ["prime256v1"]


def test_summarize_ig():
    out = ('{"proc":{"comm":"nginx","pid":9},"operation":"SSL_do_handshake","libname":"libssl.so.3","buf":"zz"}\n'
           'not json\n{"proc":{"comm":"nginx"},"operation":"SSL_write","libname":"libssl.so.3"}\n')
    s = summarize_ig(out)
    assert s["events"] == 2 and s["operations"] == {"SSL_do_handshake": 1, "SSL_write": 1}
    assert s["libraries"] == {"libssl.so.3": 2} and s["comms"] == ["nginx"] and "zz" not in str(s)


def test_tetragon_policy_and_summary():
    pol = tetragon_policy("pqcr-x", "/proc/5/root/usr/lib/libssl.so.3")
    assert pol.count('path: "/proc/5/root/usr/lib/libssl.so.3"') == 3 and pol.count('type: "string"') == 2 and 'values: ["92"]' in pol
    lines = [
        '{"process_exec":{}}',
        '{"process_uprobe":{"process":{"docker":"abc123def456789"},"symbol":"SSL_CTX_ctrl","args":[{"int_arg":92},{"string_arg":"DEFAULT"}]}}',
        '{"process_uprobe":{"process":{"docker":"abc123def456789"},"symbol":"SSL_CTX_ctrl","args":[{"int_arg":92},{"string_arg":"prime256v1"}]}}',
        '{"process_uprobe":{"process":{"docker":"zzz999"},"symbol":"SSL_CTX_ctrl","args":[{"int_arg":92},{"string_arg":"X25519"}]}}',
        '{"process_uprobe":{"process":{"docker":"abc123def456789"},"symbol":"SSL_CTX_ctrl","args":[{"int_arg":4}]}}',
        '{"process_uprobe":{"process":{"docker":"abc123def456789"},"symbol":"SSL_CONF_cmd","args":[{"string_arg":"P-256"}]}}',
    ]
    s = summarize_tetragon(lines, "abc123def456789aaaa")
    assert s["group_lists_in_order"] == ["DEFAULT", "prime256v1"] and s["foreign_events_dropped"] == 1
    assert s["other_group_calls"] == ["SSL_CTX_ctrl:cmd4"] and s["conf_directives"] == ["P-256"]


def test_parse_server_hellos():
    t = "443\t4588\t\n443\t\t0x0017\n\n5432\t29\t\n"
    assert parse_server_hellos(t) == [{"port": 443, "group": 4588, "hrr": False},
                                      {"port": 443, "group": 23, "hrr": True}, {"port": 5432, "group": 29, "hrr": False}]


def test_survey_parse_and_pick():
    out = ("P 100 /usr/bin/dumb-init\nG 0\nP 101 /bin/consul\nG 1\n"
           "P 200 /usr/sbin/nginx\nL /usr/lib/aarch64-linux-gnu/libssl.so.3\nL /usr/lib/aarch64-linux-gnu/libcrypto.so.3\nG 0\n")
    procs = parse_procs(out)
    assert [p["pid"] for p in procs] == [100, 101, 200] and procs[1]["go"] and procs[2]["libs"]["ssl"].endswith("libssl.so.3")
    assert pick_tls_process(procs)["pid"] == 200
    assert pick_tls_process(procs[:2])["pid"] == 101
    assert pick_tls_process(procs[:1])["pid"] == 100 and pick_tls_process([]) is None
