"""Lab-only stand-in server that records what a TLS *client* offers, then closes the connection.

It never completes a handshake: it reads the client's first TLS record (the ClientHello), prints the offered
key-exchange groups, the groups it sent key shares for and the TLS versions, as one JSON line, and hangs up.
Postgres (5432) and MySQL/MariaDB (3306) clients first speak a little of their own protocol before TLS; the
listener answers just enough of it (Postgres SSLRequest -> 'S'; MySQL v10 greeting advertising CLIENT_SSL).
Every other port is treated as TLS from the first byte. Runs on an internal Docker network only.
"""
from __future__ import annotations

import json
import socket
import struct
import sys
import threading

HYBRID = {0x11EC, 0x11EB, 0x11ED}
PG_SSL, PG_GSS = 80877103, 80877104


def parse_client_hello(data: bytes) -> dict | None:
    if len(data) < 9 or data[0] != 0x16 or data[5] != 0x01:
        return None
    p = 9 + 2 + 32
    try:
        p += 1 + data[p]                                              # session id
        p += 2 + struct.unpack(">H", data[p:p + 2])[0]                # cipher suites
        p += 1 + data[p]                                              # compression
        end = p + 2 + struct.unpack(">H", data[p:p + 2])[0]
        p += 2
        groups, shares, versions = [], [], []
        while p + 4 <= end and p + 4 <= len(data):
            et, el = struct.unpack(">HH", data[p:p + 4])
            v = data[p + 4:p + 4 + el]
            if et == 10:
                groups = [struct.unpack(">H", v[i:i + 2])[0] for i in range(2, 2 + struct.unpack(">H", v[:2])[0], 2)]
            elif et == 51:
                q = 2
                while q + 4 <= len(v):
                    g, kl = struct.unpack(">HH", v[q:q + 4])
                    shares.append(g)
                    q += 4 + kl
            elif et == 43:
                versions = [struct.unpack(">H", v[i:i + 2])[0] for i in range(1, 1 + v[0], 2)]
            p += 4 + el
    except (IndexError, struct.error):
        return None
    return {"supported_groups": groups, "key_share_groups": shares, "supported_versions": versions,
            "offers_hybrid": bool(HYBRID & set(groups)), "sends_hybrid_share": bool(HYBRID & set(shares))}


def mysql_greeting() -> bytes:
    caps = 0x0200 | 0x0800 | 0x8000 | 0x80000 | 0x0008 | 0x0001    # PROTOCOL_41 SSL SECURE_CONN PLUGIN_AUTH ...
    salt1, salt2 = b"abcdefgh", b"ijklmnopqrst\0"
    payload = (b"\x0a" + b"8.0.40-lab\0" + struct.pack("<I", 1) + salt1 + b"\0" + struct.pack("<H", caps & 0xFFFF)
               + b"\x21" + struct.pack("<H", 2) + struct.pack("<H", caps >> 16) + bytes([21]) + b"\0" * 10
               + salt2 + b"mysql_native_password\0")
    return len(payload).to_bytes(3, "little") + b"\x00" + payload


def mysql_caps(greeting: bytes) -> int:
    p = 4 + 1 + greeting[5:].index(b"\0") + 1 + 4 + 8 + 1
    lo = struct.unpack("<H", greeting[p:p + 2])[0]
    hi = struct.unpack("<H", greeting[p + 5:p + 7])[0]
    return lo | hi << 16


def _recv_exact(c: socket.socket, n: int) -> bytes:
    b = b""
    while len(b) < n:
        chunk = c.recv(n - len(b))
        if not chunk:
            break
        b += chunk
    return b


def _read_tls_record(c: socket.socket) -> bytes:
    head = _recv_exact(c, 5)
    if len(head) < 5:
        return head
    return head + _recv_exact(c, struct.unpack(">H", head[3:5])[0])


def handle(c: socket.socket, port: int) -> None:
    c.settimeout(15)
    note = None
    try:
        if port == 5432:
            for _ in range(3):
                pre = _recv_exact(c, 8)
                if len(pre) < 8:
                    break
                code = struct.unpack(">I", pre[4:8])[0]
                if code == PG_GSS:
                    c.sendall(b"N")
                    continue
                if code == PG_SSL:
                    c.sendall(b"S")
                    break
                if pre[0] == 0x16:   # direct TLS (sslnegotiation=direct)
                    data = pre + _recv_exact(c, struct.unpack(">H", pre[3:5])[0] + 5 - 8)
                    return _emit(port, data, "direct")
                note = f"postgres startup code {code}"
                break
        elif port == 3306:
            c.sendall(mysql_greeting())
            hdr = _recv_exact(c, 4)
            if len(hdr) == 4:
                _recv_exact(c, int.from_bytes(hdr[:3], "little"))
        data = _read_tls_record(c)
        _emit(port, data, note)
    except OSError as e:
        _emit(port, b"", f"socket error: {e}")
    finally:
        c.close()


def _emit(port: int, data: bytes, note: str | None) -> None:
    parsed = parse_client_hello(data)
    out = {"port": port, "client_hello": parsed, "note": note}
    if parsed is None:
        out["first_bytes"] = data[:16].hex()
    print(json.dumps(out), flush=True)


def serve(ports: list[int]) -> None:
    for port in ports:
        s = socket.socket()
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind(("0.0.0.0", port))
        s.listen(16)
        threading.Thread(target=lambda s=s, port=port: [threading.Thread(target=handle, args=(s.accept()[0], port),
                                                                         daemon=True).start() for _ in iter(int, 1)],
                         daemon=True).start()
    print(json.dumps({"listening": ports}), flush=True)
    threading.Event().wait()


if __name__ == "__main__":
    serve([int(p) for p in (sys.argv[1:] or ["443", "3306", "5432", "6379", "27017"])])
