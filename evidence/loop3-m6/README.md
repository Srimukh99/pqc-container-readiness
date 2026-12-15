# Loop 3 M6: a CBOM key-exchange claim, layer by layer, against live handshakes

**Question.** What does a CBOM that states "this server negotiates hybrid post-quantum key exchange by default" get
right, as each of the four layers is added? Released CBOM tools make no such claim at all
(`evidence/cbom-2026-12-09`).

**Method.**
- **Data:** 179 C2 images (frozen-harness rerun plus holdout), each scored against its measured class
  (`hybrid_preferred` = yes). Script: `analysis/cbom_layers.py`; output: `LAYERS.json`.
- **Claims may be "unknown".** Coverage counts claims that are not unknown.
- **v1 claims** come from the static model as it was frozen, embedded in each record.
- **v2 claims** come from `harness.restatic` (`results-restatic-c2.jsonl`). It follows symlinks, so the
  crypto-policy back-ends are read; joins continuation lines; and applies the Java 25.0.5 backport. No container
  is run.
- **Application rules:** PostgreSQL up to 18, and MySQL 8.0-9.4, set their own lists, so the claim is classical.
  A release that the image tag does not reveal is unknown.

| Claim built from | Covered | Correct | Wrongly "post-quantum" | Wrongly "classical" | Unknown |
|---|---|---|---|---|---|
| Released CBOM tools (cbomkit-theia, cdxgen) | 0 | 0 | 0 | 0 | 179 |
| Library version only | 168 | 128 (76%) | 37 | 3 | 11 |
| + configuration files (v1 parser) | 170 | 122 (72%) | 36 | 12 | 9 |
| + application rules (v1 parser) | 161 | 130 (81%) | 20 | 11 | 18 |
| + configuration files (v2 parser) | 171 | 145 (85%) | 19 | 7 | 8 |
| **+ application rules (v2 parser)** | **162** | **149 (92%)** | **7** | **6** | **17** |

## Why the v1 configuration layer made things worse

Three parser gaps account for the difference:
- **Iron Bank.** The crypto-policy back-end is a symlink, so the v1 parser read "default groups" and missed the
  NIST-only Groups line. This gave 17 false "post-quantum" claims (see `evidence/loop3-policy/`).
- **Chainguard.** The `openssl.cnf` `Groups` value is continued over several lines with backslashes. v1 read an
  empty list and made false "classical" claims.
- **Java.** v1 lacked the 25.0.5 backport of hybrid TLS.

## The 13 errors left with v2 plus application rules

Each points to a further layer rule:
- **TLS stack selection.** Go servers (Grafana, Vault, Consul) on an OpenSSL policy image were judged by OpenSSL's
  policy, but Go ignores it. One Go server (InfluxDB) sets its own P-256-only list.
- **FIPS without a policy file.** Three Iron Bank Alpine-based images set `default_properties = fips=yes` with no
  Groups line, and negotiated X25519, not the hybrid.
- **Unread application settings:** CouchDB and HAProxy, plus Java products (Solr, Elasticsearch), whose JDK
  settings v2 does not read.

## Not blind

The v2 parser fixes and the application rules were written after these images were measured. This table shows what
each layer contributes, not how well the approach predicts new images. That test is the product-disjoint holdout:
predictor v2 is frozen first, and the holdout's products are drawn by rule from products none of these rules were
written from.
