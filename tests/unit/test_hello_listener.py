import importlib.util
import struct
from pathlib import Path

spec = importlib.util.spec_from_file_location("hl", Path(__file__).parents[2] / "corpus/assets/hello_listener.py")
hl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hl)


def client_hello(groups, shares, versions=(0x0304, 0x0303)):
    ext = b""
    g = b"".join(struct.pack(">H", x) for x in groups)
    ext += struct.pack(">HHH", 10, len(g) + 2, len(g)) + g
    ks = b"".join(struct.pack(">HH", x, 32) + b"\0" * 32 for x in shares)
    ext += struct.pack(">HHH", 51, len(ks) + 2, len(ks)) + ks
    sv = b"".join(struct.pack(">H", v) for v in versions)
    ext += struct.pack(">HHB", 43, len(sv) + 1, len(sv)) + sv
    body = b"\x03\x03" + b"\0" * 32 + b"\x00" + b"\x00\x02\x13\x01" + b"\x01\x00" + struct.pack(">H", len(ext)) + ext
    hs = b"\x01" + len(body).to_bytes(3, "big") + body
    return b"\x16\x03\x01" + struct.pack(">H", len(hs)) + hs


def test_parse_groups_and_key_shares():
    p = hl.parse_client_hello(client_hello([0x11EC, 0x1D, 0x17], [0x11EC, 0x1D]))
    assert p["supported_groups"] == [0x11EC, 0x1D, 0x17]
    assert p["key_share_groups"] == [0x11EC, 0x1D]
    assert p["supported_versions"] == [0x0304, 0x0303]
    assert p["offers_hybrid"] and p["sends_hybrid_share"]


def test_not_a_client_hello():
    assert hl.parse_client_hello(b"\x00\x00\x00\x08\x04\xd2\x16\x2f") is None


def test_mysql_greeting_advertises_ssl():
    g = hl.mysql_greeting()
    length = int.from_bytes(g[:3], "little")
    assert len(g) == length + 4 and g[3] == 0 and g[4] == 0x0A
    caps = hl.mysql_caps(g)
    assert caps & 0x800 and caps & 0x200     # CLIENT_SSL, CLIENT_PROTOCOL_41


def test_postgres_request_codes():
    assert hl.PG_SSL == 80877103 and hl.PG_GSS == 80877104
