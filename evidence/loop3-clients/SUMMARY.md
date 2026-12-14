# Client side: which key-exchange groups real clients offer

43 clients (frozen list `corpus/loop3/clients/clients.csv`), each run with its defaults, only TLS required, against a stand-in listener that records the ClientHello (`corpus/assets/hello_listener.py`). Numbers from `python -m analysis.client_summary evidence/loop3-clients/results/results-clients.jsonl` (`SUMMARY.json`). All 43 produced a ClientHello.

**Offer X25519MLKEM768 and send a hybrid key share: 29 of 43.** No client offers ML-KEM-1024 or SecP384r1MLKEM1024 (0 of 43).

| Client (image) | Offers the hybrid | First group offered |
|---|---|---|
| psql / libpq (postgres 13-18, Debian and Alpine) | 8 of 8 | X25519MLKEM768 |
| mysql client (mysql 8.0, 8.4) | 0 of 2 | P-256 (no X25519 offered at all) |
| mysql client (mysql 9) | 0 of 1 | X25519 |
| mariadb client (10.6-12) | 0 of 5 | X25519 |
| redis-cli (6.2, 7.2, 7.4 Debian) | 0 of 3 | X25519 |
| redis-cli (8 Debian, 7.4-alpine, 8-alpine) | 3 of 3 | X25519MLKEM768 |
| valkey-cli (7.2-9) | 4 of 4 | X25519MLKEM768 |
| mongosh (mongo 6.0-8.2; Node runtime with its own OpenSSL) | 4 of 4 | X25519MLKEM768 |
| curl (curlimages/curl) | 1 of 1 | X25519MLKEM768 |
| Python ssl (3.11-3.14 slim) | 4 of 4 | X25519MLKEM768 |
| Node tls | 22 and 24 yes; 20 no | X25519MLKEM768 / X25519 |
| Java JSSE (Temurin; what JDBC drivers use) | 25 yes; 21 no | X25519MLKEM768 / X25519 |
| Go crypto/tls (what pgx and go-redis use) | 1.24 and 1.25 yes; 1.23 no | X25519MLKEM768; Go 1.23 offers the withdrawn draft X25519Kyber768Draft00 (0x6399), which no measured server accepts |

## Client against server (same products, servers from the C2 holdout, `evidence/loop3-holdout/SCORE.md`)

| Product | Client offers the hybrid | Server picks | Result for a default connection |
|---|---|---|---|
| PostgreSQL 13-17 | yes | P-256 only | classical (P-256); the server is the blocker |
| PostgreSQL 18 | yes | X25519 | classical (X25519); the server is the blocker |
| MySQL 8.0, 8.4, 9 | no | P-256 only | classical on both sides |
| MariaDB 10.6-12 | no | X25519 | classical on both sides |
| MongoDB 6.0-8.2 | yes (mongosh) | X25519 | classical; the server is the blocker |
| Redis 7.4-alpine, 8-alpine | yes | hybrid | **post-quantum** |
| Redis 6.2-7.4 Debian | no | X25519 | classical on both sides |
| Valkey 7.2-9 | yes | hybrid | **post-quantum** |

**Reading:** for the most-used databases, the client side is mostly ready and the server is what keeps the connection classical (PostgreSQL, MongoDB). MySQL and MariaDB are classical on both sides; the MySQL 8.x client does not even offer X25519. Only Valkey, and Redis on Alpine, give a post-quantum connection with default settings on both ends. No client offers the CNSA 2.0 groups.
