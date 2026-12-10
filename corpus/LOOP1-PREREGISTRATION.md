# Loop 1 pre-registration (2026-12-10)

Committed and pushed before any C2 handshake of these images.

- **Images**: `corpus/c2.csv` - 30 images from the original 89 that served no TLS as shipped, plus 3 new images,
  each started with a TLS configuration that sets a certificate and **no group list** (condition C2-minimal-config).
  Configurations: `corpus/assets/`.
- **Predictors, frozen at this commit**:
  1. the locked v1 analyzer (`harness/static.py::predict`, unchanged since c3df680), recorded by the harness per endpoint;
  2. the post-hoc v2 analyzer (`predict_v2`), written to `results/predictions-v2-c2.jsonl` before measurement;
  3. the defaults table (`cbom/defaults_resolver.py`, 17 rows) applied to cdxgen 13.9.0 inventories, in three modes
     (service hint: oracle = the `software` column; inferred = from the inventory alone; none), written to
     `results/predictions-defaults-c2.json` before measurement.
  Rows added in this commit from documentation, before measurement: PostgreSQL (`ssl_groups` default
  X25519:prime256v1 -> predicts classical despite OpenSSL 3.5) and Envoy < 1.37 (default curves X25519, P-256 ->
  predicts classical). No row for Erlang/OTP (RabbitMQ, CouchDB): the table abstains.
  One in-sample fix made before this commit: a Debian `arch=source` package entry (libpq's source) is not a server.
- **Outcome**: as in the paper - hybrid / classical / incompatible (P1 fails), endpoint level; image level also reported.
- **Primary analysis**: agreement of each predictor with the handshake on the C2 images (out of sample for v2 and the
  defaults table), with Wilson 95% intervals; then an amd64 replication of every measured non-synthetic image
  (`corpus/amd64.csv`), comparing labels across architectures.
