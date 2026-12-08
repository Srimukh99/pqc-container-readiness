# cbomkit-theia PR #260: before vs. after

**Change:** `fix(pem): name post-quantum keys in PEM files instead of dropping them` ([#260](https://github.com/cbomkit/cbomkit-theia/pull/260)), by Srimukh Yerneni. Merged to `main` as `078b2af` on 8 Dec 2026.
**Compared:** `bf314b9`, the parent on `main` with #259 merged, against `078b2af`, with #260 merged. Both were built from source with Go 1.26.8 and run with `cbomkit-theia dir <corpus>`, default plugins.
**Measured:** 8 Dec 2026 · Reproduce: `evidence/pr260/run.sh`

## Result in one line

Before #260, cbomkit-theia **found** every post-quantum key file but recorded each one as an anonymous `private-key` / `pem-public-key` with no algorithm. After #260, **15 of 15** ML-KEM, ML-DSA and SLH-DSA keys are named with the correct algorithm and NIST OID. Seven existing test corpora produce identical output, and malformed or unknown keys are still not mislabeled.

## 1. Post-quantum key corpus (15 PEM files from the PR's test data)

| File | Before (`bf314b9`) | After (`078b2af`) | OID after |
|---|---|---|---|
| mldsa44_public.pem | pem-public-key | **ML-DSA-44** (public key) | 2.16.840.1.101.3.4.3.17 |
| mldsa44_seed_private.pem | private-key | **ML-DSA-44** (private key) | …3.17 |
| mldsa44_expanded_private.pem | private-key | **ML-DSA-44** | …3.17 |
| mldsa44_both_private.pem | private-key | **ML-DSA-44** | …3.17 |
| mldsa44_inconsistent_private.pem | private-key | **ML-DSA-44** | …3.17 |
| mldsa65_public.pem | pem-public-key | **ML-DSA-65** | …3.18 |
| mldsa87_public.pem | pem-public-key | **ML-DSA-87** | …3.19 |
| mlkem512_public.pem | pem-public-key | **ML-KEM-512** | 2.16.840.1.101.3.4.4.1 |
| mlkem768_public.pem | pem-public-key | **ML-KEM-768** | …4.2 |
| mlkem768_seed_private.pem | private-key | **ML-KEM-768** | …4.2 |
| mlkem768_expanded_private.pem | private-key | **ML-KEM-768** | …4.2 |
| mlkem768_both_private.pem | private-key | **ML-KEM-768** | …4.2 |
| mlkem1024_public.pem | pem-public-key | **ML-KEM-1024** | …4.3 |
| slhdsa_sha2_128s_public.pem | pem-public-key | **SLH-DSA-SHA2-128s** | 2.16.840.1.101.3.4.3.20 |
| slhdsa_sha2_128s_private.pem | private-key | **SLH-DSA-SHA2-128s** | …3.20 |

| Metric | Before | After |
|---|---|---|
| Key files detected | 15 / 15 | 15 / 15 |
| Algorithm identified | **0 / 15** | **15 / 15** |
| OID recorded | 0 / 15 | 15 / 15 |
| Key format recorded (`format: PEM`) | 0 / 15 | 15 / 15 |
| `bom-ref` on the component | no | yes |
| Scan warnings ("could not parse its key material; recording as generic secret") | one per PQC file | none |

Every OID matches the NIST CSOR assignments for FIPS 203 (ML-KEM), 204 (ML-DSA) and 205 (SLH-DSA).

The change in one component, the ML-KEM-768 private key:

```diff
- "name": "private-key",
+ "bom-ref": "…",
+ "name": "ML-KEM-768",
  "cryptoProperties": {
    "assetType": "related-crypto-material",
-   "relatedCryptoMaterialProperties": { "type": "private-key" }
+   "relatedCryptoMaterialProperties": { "type": "private-key", "format": "PEM" },
+   "oid": "2.16.840.1.101.3.4.4.2"
  }
```

**Why it matters:** a CBOM is used to answer "where is post-quantum crypto deployed, and which kind?" Before the change, an inventory could count these files but could not tell an ML-KEM-768 key from any classical key. After it, the files can be counted by algorithm and security level.

## 2. No regressions (seven existing test corpora)

Both builds scanned each of the repository's existing test corpora. The outputs were compared after normalizing random UUIDs, serial numbers and timestamps, and ordering (`norm.py`). Running the same build twice gives identical normalized output, so the comparison is meaningful.

| Corpus | Components | Before vs. after |
|---|---|---|
| certificate | 6 | identical |
| mldsa_certificate | 12 | identical |
| slhdsa_certificate | 4 | identical |
| openssl | 11 | identical |
| private_key | 2 | identical |
| secrets | 30 | identical |
| unknown_key_size | 1 | identical |

The full test suite passes on `078b2af` (`go test ./...`, 12 packages). The PR adds tests in `scanner/key/pqc_test.go` and `scanner/pem/pem_test.go`.

## 3. Negative tests (written for this report, not from the PR)

| File | Before | After | Reading |
|---|---|---|---|
| ML-KEM-768 OID with a 100-byte key (should be 1184) | pem-public-key | pem-public-key | Size check rejects it; not mislabeled |
| Unassigned OID 2.16.840.1.101.3.4.4.9 | pem-public-key | pem-public-key | Unknown algorithm stays generic |

The new code names a key only when the OID is known **and** the encoding and key sizes match FIPS 203/204/205. That avoids false "PQ" claims.

## 4. Limits of the change (honest scope)

- **Naming and OID only.** The component does not yet link to an algorithm component (`algorithmRef`) and does not set `primitive` (`kem` / `signature`), `parameterSetIdentifier` or `nistQuantumSecurityLevel`. Tools that filter on those fields will not yet see these keys as PQC. This is a natural follow-up PR.
- **Seed and expanded key not cross-checked.** `mldsa44_inconsistent_private.pem` holds a seed and an expanded key that don't match, and is still labeled ML-DSA-44. This is a documented design choice (code comment in `pqc.go`), since the check needs the full key-generation algorithm. It is a candidate for a warning property.
- **One SLH-DSA parameter set tested** (SHA2-128s). The other eleven SLH-DSA OIDs are not exercised by this corpus.
- **Composite and hybrid keys** (e.g., ML-DSA + ECDSA composites) are out of scope.

## 5. How this feeds the research

- It is a measured, reproducible before/after for the paper's tool-accuracy section. Disclose it as the author's own contribution.
- It is EB-1A evidence: a merged upstream fix plus measured effect, with the maintainer's review and approval on GitHub.
- Next: rerun on real images that ship PQ keys (e.g., Open Quantum Safe demo images) once the harness is running on the Mac.

## Files

- `run.sh`: clones upstream, builds both commits, runs every corpus, prints the regression verdicts.
- `norm.py`: the normalizer used for the regression diff.
- `negative-corpus/`: the two crafted PEM files.
- `outputs/`: raw CBOM JSON from both builds for every corpus.
