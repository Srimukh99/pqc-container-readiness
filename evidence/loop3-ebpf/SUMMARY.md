# Loop 3 M8: server-side eBPF observation

Status: {'observed': 47, 'skipped_not_arm64': 6}  
Mechanism vs sealed prediction: {'match': 43, 'miss': 4, 'None': 6}  
Tetragon agrees with bpftrace: {'True': 42, 'None': 11}  
eCapture agrees with the wire: {'True': 40, 'None': 6, 'no_capture': 7}

| image | status | groups set by | app list / legacy / config | predicted | mech | tetragon | ecapture | wire |
|---|---|---|---|---|---|---|---|---|
| pqcr-syn/nginx-trixie:test | observed | library_default |  | library_default | match | True | True | [29, 4588] |
| pqcr-syn/nginx-bookworm:test | observed | library_default |  | library_default | match | True | True | [29] |
| pqcr-syn/nginx-trixie-classical-override:test | observed | app | X25519:prime256v1 | app | match | True | True | [29] |
| pqcr-syn/nginx-trixie-p256only:test | observed | app | prime256v1 | app | match | True | True | [23] |
| nginx:latest | observed | library_default |  | library_default | match | True | True | [29, 4588] |
| nginx:1.29 | observed | library_default |  | library_default | match | True | True | [29, 4588] |
| nginx:1.27 | observed | library_default |  | library_default | match | True | True | [29] |
| nginx:1.25 | observed | library_default |  | library_default | match | True | True | [29] |
| nginx:1.29-alpine | observed | library_default |  | library_default | match | True | True | [29, 4588] |
| nginx:1.26-alpine | observed | library_default |  | library_default | match | True | True | [29] |
| cgr.dev/chainguard/nginx:latest | observed | config | MLKEM1024:SecP384r1MLKEM1024 /     X25519MLKEM768:SecP256r1MLKEM768 /     *secp384r1 /     secp521r1 /     x25519:secp256r1 | library_default | miss | True | True | [29, 4588] |
| bitnamilegacy/nginx:latest | observed | library_default |  | library_default | match | True | True | [29] |
| registry1.dso.mil/ironbank/nginx:1.27.5 | error | None |  | library_default | None | None | None | [] |
| registry1.dso.mil/ironbank/opensource/nginx/nginx:latest | observed | config | *?SecP256r1MLKEM768:?p256_mlkem768:?X25519MLKEM768:?x25519_mlkem768:?SecP384r1MLKEM1024:?p384_mlkem1024/*?secp256r1:?secp521r1:?secp384r1:?ffdhe2048:?ffdhe3072:?ffdhe4096:?ffdhe6144:?ffdhe8192 | library_default | miss | True | True | [23, 4588] |
| postgres:13 | observed | legacy_ecdh | prime256v1 | legacy_ecdh | match | True | True | [23] |
| postgres:14 | observed | legacy_ecdh | prime256v1 | legacy_ecdh | match | True | True | [23] |
| postgres:15 | observed | legacy_ecdh | prime256v1 | legacy_ecdh | match | True | True | [23] |
| postgres:16 | observed | legacy_ecdh | prime256v1 | legacy_ecdh | match | True | True | [23] |
| postgres:17 | observed | legacy_ecdh | prime256v1 | legacy_ecdh | match | True | True | [23] |
| postgres:18 | observed | app | X25519:prime256v1 | app | match | True | True | [29] |
| postgres:latest | observed | app | X25519:prime256v1 | app | match | True | True | [29] |
| postgres:18-alpine | observed | app | X25519:prime256v1 | app | match | True | True | [29] |
| postgres:16-alpine | observed | legacy_ecdh | prime256v1 | legacy_ecdh | match | True | True | [23] |
| cgr.dev/chainguard/postgres:latest | observed | config | MLKEM1024:SecP384r1MLKEM1024 /     X25519MLKEM768:SecP256r1MLKEM768 /     *secp384r1 /     secp521r1 /     x25519:secp256r1 | app | miss | True | True | [29, 4588] |
| registry1.dso.mil/ironbank/bitnami/postgres:16.6.0 | skipped_not_arm64 | None |  | legacy_ecdh | None | None | None | [] |
| mysql:8.0 | observed | app | prime256v1:secp384r1:secp521r1; *X25519:secp256r1:X448:secp521r1:secp384r1:ffdhe2048:ffdhe3072:ffdhe4096:ffdhe6144:ffdhe8192 | app | match | True | True | [23] |
| mysql:8.4 | observed | app | prime256v1:secp384r1:secp521r1; *X25519:secp256r1:X448:secp521r1:secp384r1:ffdhe2048:ffdhe3072:ffdhe4096:ffdhe6144:ffdhe8192 | app | match | True | True | [23] |
| mysql:9 | observed | app | prime256v1:secp384r1:secp521r1; *X25519:secp256r1:X448:secp521r1:secp384r1:ffdhe2048:ffdhe3072:ffdhe4096:ffdhe6144:ffdhe8192 | app | match | True | True | [23] |
| mysql:latest | observed | app | ?X25519MLKEM768:?secp384r1MLKEM1024:?secp256r1MLKEM768:?MLKEM512:?MLKEM768/?X25519:?secp384r1:?secp256r1:?secp521r1; *X25519:secp256r1:X448:secp521r1:secp384r1:ffdhe2048:ffdhe3072:ffdhe4096:ffdhe6144:ffdhe8192 | app | miss | True | True | [29, 4588] |
| bitnamilegacy/mysql:latest | observed | app | prime256v1:secp384r1:secp521r1 | app | match | True | True | [23] |
| mariadb:10.6 | observed | library_default |  | library_default | match | True | True | [29] |
| mariadb:11.4 | observed | library_default |  | library_default | match | True | True | [29] |
| mariadb:11.8 | observed | library_default |  | library_default | match | True | True | [29] |
| mariadb:12 | observed | library_default |  | library_default | match | True | True | [29] |
| redis:latest | observed | library_default |  | library_default | match | True | no_capture | [29, 4588] |
| redis:7.4 | observed | library_default |  | library_default | match | True | no_capture | [29] |
| redis:8-alpine | observed | library_default |  | library_default | match | True | no_capture | [29, 4588] |
| redis:7.4-alpine | observed | library_default |  | library_default | match | True | no_capture | [29, 4588] |
| valkey/valkey:9 | observed | library_default |  | library_default | match | True | no_capture | [29, 4588] |
| valkey/valkey:8.0 | observed | library_default |  | library_default | match | True | no_capture | [29, 4588] |
| registry1.dso.mil/ironbank/opensource/valkey-io/valkey:latest | skipped_not_arm64 | None |  | library_default | None | None | None | [] |
| mongo:8.0 | observed | library_default |  | library_default | match | True | True | [29] |
| mongo:7.0 | observed | library_default |  | library_default | match | True | True | [29] |
| mongo:6.0 | observed | library_default |  | library_default | match | True | True | [29] |
| registry1.dso.mil/ironbank/mongodb:6.0.23 | error | None |  | library_default | None | None | None | [] |
| rabbitmq:latest | observed | unobserved |  | unobserved | match | None | no_capture | [29, 4588] |
| haproxy:3.2 | observed | library_default |  | library_default | match | True | True | [29, 4588] |
| traefik:latest | observed | unobserved |  | unobserved | match | None | True | [29, 4588] |
| caddy:latest | observed | unobserved |  | unobserved | match | None | True | [29, 4588] |
| consul:1.15.4 | observed | unobserved |  | unobserved | match | None | True | [29] |
| vault:1.13.3 | observed | unobserved |  | unobserved | match | None | True | [29] |
| registry1.dso.mil/ironbank/hashicorp/consul:1.22.7-6055525 | skipped_not_arm64 | None |  | unobserved | None | None | None | [] |
| registry1.dso.mil/ironbank/opensource/traefik/traefik:latest | skipped_not_arm64 | None |  | unobserved | None | None | None | [] |
