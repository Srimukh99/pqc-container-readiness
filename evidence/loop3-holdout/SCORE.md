# C2 holdout: blind prediction test, scored

Predictions sealed in commit 1d85340 before any handshake. Scored by `analysis/score_predictions.py` (`SCORE.json`). 59 images, 59 TLS endpoints, every image reached TLS.

| Unit | n | Predictor correct | Always-classical correct | Cohen's kappa | McNemar exact p |
|---|---|---|---|---|---|
| Image (= endpoint here) | 59 | 50 | 33 | 0.702 | 0.006 |

**Against a stronger baseline** (the naive inventory rule, system OpenSSL >= 3.5 means hybrid): 47/59. The predictor beats it only on the 3 MySQL images (3 vs 0 discordant, McNemar exact p = 0.25), and there for the wrong reason (it read the crypto-policy group list; MySQL's own setting is what produced P-256 only). **By product:** 14 of 15 products predicted correctly on every release; the exception is PostgreSQL. Images of one product are not independent, so the image-level p-value overstates the evidence. The honest reading: the library version predicts most outcomes, and the residual errors are application overrides that neither the rule nor the predictor sees.

Discordant pairs (vs always-classical): the predictor was right where the baseline was wrong on 26 images; the reverse on 9.

**Measured:** 26 hybrid, 23 classical with X25519, 10 P-256 only.

## Every miss (9)

All misses are one product, PostgreSQL, and all point the same way: the image's OpenSSL 3.5 would offer the hybrid, but PostgreSQL sets its own key-exchange group (through release 17 `ssl_ecdh_curve`, a single group, default prime256v1; from release 18 `ssl_groups`, default `X25519:prime256v1`, which still leaves out the hybrid; source: PostgreSQL documentation for `ssl_groups`, https://postgresqlco.nf/doc/en/param/ssl_groups/). The measured classes match these defaults exactly: P-256 only for 13-17, X25519 for 18. This is the application-override cause stated in the holdout design before measuring.

| Image | Predicted hybrid | Measured | Prediction's reason |
|---|---|---|---|
| `postgres:13` | True | P-256 only | OpenSSL 3.5.1 default groups |
| `postgres:14` | True | P-256 only | OpenSSL 3.5.7 default groups |
| `postgres:15` | True | P-256 only | OpenSSL 3.5.9 default groups |
| `postgres:16-alpine` | True | P-256 only | OpenSSL 3.5.10 default groups |
| `postgres:16` | True | P-256 only | OpenSSL 3.5.9 default groups |
| `postgres:17-alpine` | True | P-256 only | OpenSSL 3.5.10 default groups |
| `postgres:17` | True | P-256 only | OpenSSL 3.5.9 default groups |
| `postgres:18-alpine` | True | X25519 | OpenSSL 3.5.10 default groups |
| `postgres:18` | True | X25519 | OpenSSL 3.5.9 default groups |

## Release by release

| Product | Release (measured class) |
|---|---|
| caddy | 2-alpine: hybrid |
| eclipse-mosquitto | 2.0: hybrid |
| haproxy | 2.6: hybrid; 2.8: hybrid; 3.0: hybrid; 3.2: hybrid; 3.2-alpine: hybrid; 3.3: hybrid |
| httpd | 2.4-alpine: hybrid |
| mariadb | 10.11: X25519; 10.6: X25519; 11.4: X25519; 11.8: X25519; 12: X25519 |
| memcached | 1.6-alpine: hybrid |
| mongo | 6.0: X25519; 7.0: X25519; 8.0: X25519; 8.2: X25519 |
| mysql | 8.0: P-256 only; 8.4: P-256 only; 9: P-256 only |
| nginx | 1.25: X25519; 1.26: X25519; 1.26-alpine: X25519; 1.27: X25519; 1.28: hybrid; 1.28-alpine: hybrid; 1.29: hybrid; 1.29-alpine: hybrid |
| postgres | 13: P-256 only; 14: P-256 only; 15: P-256 only; 16: P-256 only; 16-alpine: P-256 only; 17: P-256 only; 17-alpine: P-256 only; 18: X25519; 18-alpine: X25519 |
| rabbitmq | 3.13: X25519; 4.0: X25519; 4.1: X25519; 4.2: X25519 |
| redis | 6.2: X25519; 7.2: X25519; 7.4: X25519; 7.4-alpine: hybrid; 8-alpine: hybrid |
| tomcat | 10.1: hybrid; 9: hybrid |
| traefik | v2.11: hybrid; v3.3: X25519; v3.4: hybrid; v3.5: hybrid; v3.6: hybrid |
| valkey | 7.2: hybrid; 8.0: hybrid; 8.1: hybrid; 9: hybrid |
