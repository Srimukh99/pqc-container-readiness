# CBOM tools vs handshake ground truth (run 2026-12-08/09)

Tools (see tools.json):

| Name in tables | Tool and version | Images |
|---|---|---|
| theia-stock | cbomkit-theia v1.1.2 (upstream tag) | all |
| theia-pr | cbomkit-theia main + PR #261 as of 38d8b5f | all |
| theia-fix | cbomkit-theia PR #261 incl. the groups-only fix 6002753 | 2 controls + 4 regression images |
| cdxgen-docker / cdxgen-oci | cdxgen 13.2.0 (ghcr.io/cyclonedx/cdxgen:latest at run time) | all |
| cdxgen139-docker | cdxgen 13.9.0, the latest release (npm @cdxgen/cdxgen, Nov 27 2026) | all |

cdxgen runs on a `docker save` tarball with `--include-crypto`.
Raw CBOMs (~690 MB) are kept on the measurement host; `cbom-claims.json` is the per-image extract used for scoring.

Scored: every image with at least one measured TLS endpoint (36 incl. synthetic and 2 controls; 21 real).
A *claim* is a structured `tlsGroups` list. "Loose" scoring also accepts groups recorded only as an
unstructured config property (cbomkit-theia's `theia:openssl:Groups`).

## Findings (hand-written)

1. **No released tool made a single structured TLS-group claim on any image** (0/36; real images 0/21, 95% CI
   0–15%), for cbomkit-theia v1.1.2, cbomkit-theia main + PR #261, cdxgen 13.2.0 and cdxgen 13.9.0. Not one wrong
   claim either: the tools are silent, not misleading. The only correct claims (2) come from the unreleased fixed
   build on the two controls (finding 4).
2. **Default behaviour is invisible.** 15 of the 21 real images negotiate hybrid ML-KEM by default; nothing in
   any CBOM says so, because the decision comes from library defaults that no file states.
3. **cdxgen's current release is silent too.** cdxgen 13.9.0 makes no TLS-group claim on any image, including the
   nginx image whose `ssl_ecdh_curve` sets the groups. Its TLS-group config reader (cdxgen PR #4927, for nginx,
   Apache, openssl.cnf and java.security) is on master and targeted at 13.10.0 (issue #4953); the 13.9.0 package
   contains no `tlsGroupConfig.js`. **No released cdxgen reads TLS groups.**
4. **Positive controls (Groups set only in openssl.cnf `[system_default_sect]`):** handshakes confirm the
   config is honoured (classical control -> classical, hybrid control -> PQ). The PR build records the value as
   the property `theia:openssl:Groups` on the `openssl.cnf` component in both cases, but emits no protocol
   component and therefore no `tlsGroups`; stock v1.1.2 and cdxgen record nothing. Loose score: PR build 2/2
   on controls, everyone else 0.
   -> Gap in PR #261 as built: groups configured without a CipherString/MinProtocol never reach `tlsGroups`.
   **Fixed in 6002753:** theia-fix emits `tlsGroups` [x25519, secp256r1] and [X25519MLKEM768, x25519] on the TLS 1.3
   suites of the two controls, matching both handshakes (2/2 correct, 0 wrong), with the assumed OpenSSL defaults
   recorded as `theia:openssl:assumedDefault`. On the four regression images (Debian, Ubuntu 22.04, UBI 9 nginx,
   UBI 9 httpd) its output has the same components as theia-pr: no new claims where no Groups line exists.
5. **RHEL-family crypto-policy blind spot.** On UBI 9/10, AL2023, Fedora and CentOS 10 images both cbomkit-theia
   builds read `/etc/pki/tls/openssl.cnf` (they record `default_md`) but not the crypto-policy back-end it
   `.include`s (a symlink), so the policy's Groups never appear. Same blind spot as our locked v1 predictor.
6. **Robustness failures.** cbomkit-theia v1.1.2 produced no CBOM on 6 Debian-based runtime images
   (python:3.12/3.13/3.14, node:20/22/24): a plugin (Secret Detection, Certificate File or OpenSSL Config,
   varying by image) stops with "max allowable directory traversal depth reached (maybe a link cycle?)" and the
   whole scan aborts. The PR build (newer main) did not abort but ran past the 300–600 s limit on the same
   images and on mysql:lts. cdxgen failed on portainer only.

## Caveats

- **cdxgen version (resolved).** The first run used 13.2.0 because the planned 13.8.0 image tag could not be
  pulled. The re-run with the latest release, 13.9.0, gives the same result (0 claims), and the TLS-group reader is
  in no release yet. When 13.10.0 ships, run its `cbom` command on the flattened image filesystems
  (`cbom/run_tools.py --tools cdxgen139-cbom`, with the version bumped) before publication.
- **Controls added after the main run.** The two openssl.cnf controls were built after the main scan to test
  what the tools do when a file does state the groups. They are reported as controls, not as corpus images.
- **theia-fix scope.** The fixed build was run on the controls and four regression images only, not the whole
  corpus; on images with no Groups line it cannot add claims by design.
- **Timeouts.** A few theia runs went past the timeout before being killed (host sleep and a battery shutdown
  during the run). The six failed theia-stock runs are genuine aborts (log lines in failed-logs/), not timeouts.
- **One run per tool**, arm64 host (amd64 fallback for some images), `latest` tags as of 2026-12-08.
