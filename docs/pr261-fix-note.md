**Update: Groups-only configs now reach `tlsGroups` (commit 7ffac88)**

While measuring container images against live TLS handshakes, I found a gap in this PR as it stood: a config that sets only `Groups` (no `MinProtocol`/`MaxProtocol`, no TLS 1.3 cipher suite) produced no protocol component, so the groups were recorded only as the `theia:openssl:Groups` property and never as `cipherSuite.tlsGroups`. That is the common shape of a system-wide hardening drop-in, and OpenSSL still negotiates TLS 1.3 with its default suites in that case, so the configured groups do decide the key exchange.

Two control images built from `debian:trixie` + nginx, with the group list set only in `/etc/ssl/openssl.cnf` `[system_default_sect]`:

| Control | Groups line | Handshake (OpenSSL 3.5.10 client, `*X25519MLKEM768:*X25519`) | Before this commit | After |
|---|---|---|---|---|
| classical | `X25519:secp256r1` | x25519 | property only | `tlsGroups: [x25519, secp256r1]` on the TLS 1.3 suites |
| hybrid | `X25519MLKEM768:X25519` | X25519MLKEM768 | property only | `tlsGroups: [X25519MLKEM768, x25519]` |

**Change**

- When the group list maps accurately and `MaxProtocol` is unset or `TLSv1.3`, the plugin adds a TLS 1.3 protocol component if none was configured, and OpenSSL's default TLS 1.3 suites (`TLS_AES_256_GCM_SHA384:TLS_CHACHA20_POLY1305_SHA256:TLS_AES_128_GCM_SHA256`) if no TLS 1.3 suite was configured.
- Each assumed value is recorded on the protocol component as a `theia:openssl:assumedDefault` property, so the CBOM says what came from the file and what came from OpenSSL's defaults.
- Nothing changes when `MaxProtocol` is below TLS 1.3, when the list is not accurate (`DEFAULT`, unknown groups, syntax errors), or when there is no Groups line.
- New exported helper `tls.IsTLS13Suite`.

**Tests**

- `Test_UpdateBOM_tlsGroups_groups_only` (hybrid and classical, plus no-Groups and `DEFAULT:-…` cases that must assume nothing)
- `Test_UpdateBOM_tlsGroups_min12_max_unset`
- `TestIsTLS13Suite`
- `go test ./scanner/plugins/opensslconf/ ./scanner/tls/` and `go vet` on those packages pass. CI covers the rest of the module.
- End to end: an image built from this branch, run on the two control images, gives the "After" column above. On four images with no Groups line (Debian and Ubuntu 22.04 nginx, UBI 9 nginx and httpd) the output has the same components as before, so nothing is added where nothing is configured.

**Known limit, not in this PR:** on RHEL-family images (UBI 9/10, Amazon Linux 2023, Fedora, CentOS Stream 10), `/etc/pki/tls/openssl.cnf` pulls the crypto-policy back-end in through `.include`, and that file is a symlink into `/usr/share/crypto-policies/`. The plugin records the main file but not the included policy, so the policy's Groups never appear. Following `.include` would be a separate PR if that's welcome.
