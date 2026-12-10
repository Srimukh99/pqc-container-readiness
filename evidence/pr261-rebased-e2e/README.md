# PR #261 after rebase onto upstream main (fix commit 7ffac88): end-to-end check, 2026-12-09

Built from Srimukh99/cbomkit-theia@feat/opensslconf-tls-groups, run with `image <img> --spec-version 1.7|1.6`.

| Image | 1.7 tlsGroups on TLS 1.3 suites | assumedDefault props | 1.6 |
|---|---|---|---|
| nginx-cnf-classical (Groups = X25519:secp256r1) | [x25519, secp256r1] | 2 | no protocol component |
| nginx-cnf-hybrid (Groups = X25519MLKEM768:X25519) | [X25519MLKEM768, x25519] | 2 | no protocol component |
| nginx-trixie (no Groups) | none | 0 | none |
| nginx-ubuntu2204 (no Groups) | none | 0 | none |

Handshakes: classical control -> x25519, hybrid control -> X25519MLKEM768. Full test suite and go vet passed in
golang:1.26 on the same branch (results/theia-tests.log on the measurement host).
