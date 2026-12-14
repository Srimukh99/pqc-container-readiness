# Loop 3, client side: what do the clients offer?

A server that prefers the hybrid protects a connection only if the client offers it. This list (frozen 2026-12-14, before any run) holds the command-line clients shipped in the official images of the measured servers, plus the default TLS stacks of the four runtimes most database drivers use (Python ssl, Node tls, Java JSSE, Go crypto/tls). Each client connects, inside an internal Docker network, to a stand-in listener (`corpus/assets/hello_listener.py`) that records the ClientHello (offered groups, key-share groups, TLS versions) and hangs up. Postgres and MySQL/MariaDB pre-TLS steps are answered just enough to reach TLS. No real server, no internet. Client settings are defaults: only TLS is required (sslmode=require, --ssl-mode=REQUIRED, --tls), never a group list.

Image digests are recorded in each result. `clients.csv`: image, client, port, command.
