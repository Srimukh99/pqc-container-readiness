# CBOM tools vs handshake ground truth

Images scored: 6.

| Tool | correct | wrong | silent | failed/missing |
|---|---|---|---|---|
| theia-stock | 0/6 = 0% (95% CI 0–39%) | 0 | 6 | 0 |
| theia-pr | 0/6 = 0% (95% CI 0–39%) | 0 | 6 | 0 |
| cdxgen-docker | 0/6 = 0% (95% CI 0–39%) | 0 | 6 | 0 |
| cdxgen-oci | 0/6 = 0% (95% CI 0–39%) | 0 | 6 | 0 |
| theia-fix | 2/6 = 33% (95% CI 10–70%) | 0 | 4 | 0 |
| cdxgen139-docker | 0/6 = 0% (95% CI 0–39%) | 0 | 6 | 0 |

Same, counting groups recorded only as an unstructured config property (e.g. theia:openssl:Groups):

| Tool | correct | wrong | silent | failed/missing |
|---|---|---|---|---|
| theia-stock | 0/6 = 0% (95% CI 0–39%) | 0 | 6 | 0 |
| theia-pr | 2/6 = 33% (95% CI 10–70%) | 0 | 4 | 0 |
| cdxgen-docker | 0/6 = 0% (95% CI 0–39%) | 0 | 6 | 0 |
| cdxgen-oci | 0/6 = 0% (95% CI 0–39%) | 0 | 6 | 0 |
| theia-fix | 2/6 = 33% (95% CI 10–70%) | 0 | 4 | 0 |
| cdxgen139-docker | 0/6 = 0% (95% CI 0–39%) | 0 | 6 | 0 |

## Per image

| Image | Stratum | Handshake | theia-stock | theia-pr | cdxgen-docker | cdxgen-oci | theia-fix | cdxgen139-docker |
|---|---|---|---|---|---|---|---|---|
| pqcr-syn/nginx-cnf-classical:test | S0-control | classical | silent (none) | silent (prop:secp256r1,x25519) | silent (none) | silent (none) | correct (secp256r1,x25519) | silent (none) |
| pqcr-syn/nginx-cnf-hybrid:test | S0-control | PQ | silent (none) | silent (prop:x25519,x25519mlkem768) | silent (none) | silent (none) | correct (x25519,x25519mlkem768) | silent (none) |
| pqcr-syn/nginx-trixie:test | S0-synthetic | PQ | silent (none) | silent (none) | silent (none) | silent (none) | silent (none) | silent (none) |
| pqcr-syn/nginx-ubi9:test | S0-synthetic | classical | silent (none) | silent (none) | silent (none) | silent (none) | silent (none) | silent (none) |
| pqcr-syn/nginx-ubuntu2204:test | S0-synthetic | classical | silent (none) | silent (none) | silent (none) | silent (none) | silent (none) | silent (none) |
| registry.access.redhat.com/ubi9/httpd-24:latest | S3-hardened | classical | silent (none) | silent (none) | silent (none) | silent (none) | silent (none) | silent (none) |

## Wrong claims

(none)
