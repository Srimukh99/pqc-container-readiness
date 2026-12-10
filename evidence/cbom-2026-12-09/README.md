# CBOM tools vs handshake ground truth (run 2026-12-08/09)

Tools (see tools.json): cbomkit-theia v1.1.2 (stock, upstream tag); cbomkit-theia built from
Srimukh99/cbomkit-theia@feat/opensslconf-tls-groups (main + PR #261); cdxgen **13.2.0** (ghcr :latest at
run time; the planned v13.8.0 tag could not be pulled), run on a `docker save` tarball with `--include-crypto`.
Raw CBOMs (~690 MB) are kept on the measurement host; `cbom-claims.json` is the per-image extract used for scoring.

Scored: every image with at least one measured TLS endpoint (36 incl. synthetic and 2 controls; 21 real).
A *claim* is a structured `tlsGroups` list. "Loose" scoring also accepts groups recorded only as an
unstructured config property (cbomkit-theia's `theia:openssl:Groups`).

## Findings (hand-written)

1. **No tool made a single structured TLS-group claim on any image** (0/36; real images 0/21, 95% CI 0–15%).
   Not one wrong claim either: the tools are silent, not misleading.
2. **Default behaviour is invisible.** 15 of the 21 real images negotiate hybrid ML-KEM by default; nothing in
   any CBOM says so, because the decision comes from library defaults that no file states.
3. **Positive controls (Groups set only in openssl.cnf `[system_default_sect]`):** handshakes confirm the
   config is honoured (classical control -> classical, hybrid control -> PQ). The PR build records the value as
   the property `theia:openssl:Groups` on the `openssl.cnf` component in both cases, but emits no protocol
   component and therefore no `tlsGroups`; stock v1.1.2 and cdxgen record nothing. Loose score: PR build 2/2
   on controls, everyone else 0.
   -> Gap in PR #261 as built: groups configured without a CipherString/MinProtocol never reach `tlsGroups`.
4. **RHEL-family crypto-policy blind spot.** On UBI 9/10, AL2023, Fedora and CentOS 10 images both cbomkit-theia
   builds read `/etc/pki/tls/openssl.cnf` (they record `default_md`) but not the crypto-policy back-end it
   `.include`s (a symlink), so the policy's Groups never appear. Same blind spot as our locked v1 predictor.
5. **Robustness failures.** cbomkit-theia v1.1.2 produced no CBOM on 6 Debian-based runtime images
   (python:3.12/3.13/3.14, node:20/22/24): a plugin (Secret Detection, Certificate File or OpenSSL Config,
   varying by image) stops with "max allowable directory traversal depth reached (maybe a link cycle?)" and the
   whole scan aborts. The PR build (newer main) did not abort but ran past the 300–600 s limit on the same
   images and on mysql:lts. cdxgen failed on portainer only.

## Caveats

- cdxgen 13.2.0 may predate cdxgen's TLS-group reader; re-run with a current release before publication.
- One run per tool, arm64 host (amd64 fallback for some images), `latest` tags as of 2026-12-08.
- Some runs exceeded the timeout before being killed (host sleep/battery loss during the run).
