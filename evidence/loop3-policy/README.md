# Why Iron Bank images accept only P-256: their crypto policy

**Method.** We read each of the 59 Iron Bank C2 images' crypto-policy files without running the image
(`scripts/loop3/crypto-policy-read.sh`: `docker create` + `docker cp`). The images are the same digests measured in
the C2 rerun. Raw output: `ib-crypto-policy.txt` (SHA256SUMS). Parser and join with the C2 classes:
`analysis/ib_policy.py` → `IB-POLICY.json`. Reading files works the same under emulation, so this needs no native
x86 hardware.

**Policies set.**

| Policy | Images |
|---|---|
| FIPS | 39 |
| FIPS:STIG | 5 |
| DEFAULT | 2 |
| `fips=yes` in openssl.cnf, no crypto-policies package | 7 |
| none | 6 |

**The Groups line each policy writes for OpenSSL, against the measured class.**

| Policy Groups line | P-256 only | classical X25519 | hybrid |
|---|---|---|---|
| NIST curves only (`secp256r1:secp521r1:secp384r1` + ffdhe; the FIPS policy on RHEL 9 bases) | **20** | 4 | 8 |
| includes hybrids (newer FIPS and FIPS:STIG policies) | 0 | 1 | 7 |
| includes X25519 (DEFAULT) | 0 | 1 | 0 |
| no Groups line | 1 | 15 | 2 |

**Reading.**
- 20 of the 21 Iron Bank P-256-only images run under a policy that lists only NIST curves. OpenSSL loads the policy
  through `openssl.cnf`, so every OpenSSL-linked server inherits it: no X25519, and no hybrid.
- The 12 images under that same policy that do not end P-256 only bypass it or override it:
  - 9 are Go servers, whose `crypto/tls` does not read OpenSSL's policy: CoreDNS, Grafana, grafana-plugins, Vault,
    MinIO, etcd, Traefik and Consul chose the hybrid; registry-v2 chose X25519.
  - Kong and the two OpenLDAP images set their own groups and chose X25519.
- Newer policies already list the hybrids, so the same mechanism also adds post-quantum key exchange. Of the 8
  images whose policy lists hybrids, 7 chose the hybrid.

**Consequence.** On Iron Bank, the distribution layer, not the library and not the product, decides most results.
A file inventory can see this layer, because the policy and its Groups line are in a file.
