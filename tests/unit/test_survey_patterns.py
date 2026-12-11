from pathlib import Path

import pytest

from survey.patterns import PATTERNS, language_of
from survey.scan import scan_tree

FX = Path(__file__).parent.parent / "fixtures" / "survey"


@pytest.mark.parametrize("lang,line", [
    ("c", 'SSL_CTX_set1_groups_list(ctx, "P-256:P-384")'),
    ("c", "SSL_CTX_set1_curves(ctx, nids, 3);"),
    ("c", "SSL_CTX_set_tmp_ecdh(ctx, ecdh);"),
    ("c", 'gnutls_priority_set_direct(session, "NORMAL:-CURVE-ALL:+CURVE-SECP256R1", NULL)'),
    ("go", "CurvePreferences: []tls.CurveID{tls.CurveP521, tls.CurveP384}"),
    ("java", 'params.setNamedGroups(new String[]{"secp256r1"})'),
    ("java", 'System.setProperty("jdk.tls.namedGroups", "secp256r1")'),
    ("rust", "kx_groups: vec![&X25519]"),
    ("node", "ecdhCurve: 'prime256v1'"),
    ("erlang", "{eccs, [secp256r1]}"),
    ("erlang", "{groups, [x25519]}"),
    ("python", "ctx.set_ecdh_curve('prime256v1')"),
    ("ssh", 'KeyExchanges: []string{"curve25519-sha256"}'),
    ("ssh", "KexAlgorithms curve25519-sha256"),
    ("config", "ssl_ecdh_curve X25519:prime256v1;"),
    ("config", "Groups = P-256"),
])
def test_pattern_matches(lang, line):
    assert any(p.search(line) for p in PATTERNS[lang])


@pytest.mark.parametrize("line", ["// pick a curve later", "tls.Config{MinVersion: tls.VersionTLS13}", "groups := []string{}"])
def test_pattern_does_not_match_unrelated(line):
    assert not any(p.search(line) for ps in PATTERNS.values() for p in ps)


def test_language_of():
    assert language_of("a/b.go") == "go" and language_of("x.hrl") == "erlang" and language_of("n.conf") == "config"
    assert language_of("README.md") is None


def test_scanner_ignores_vendored_and_test_paths():
    hits = scan_tree(FX / "vendored_and_tests")
    paths = {h.path for h in hits}
    assert paths == {"server/tls.go", "internal/ssl.c"}
    h = next(h for h in hits if h.path == "server/tls.go")
    assert h.lang == "go" and h.line == 2 and "CurveP256" in h.text


def test_clone_at_falls_back_to_default_branch(tmp_path):
    import subprocess
    from survey.scan import clone_at
    src = tmp_path / "src"
    src.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(src)], check=True)
    (src / "a.go").write_text("CurvePreferences: x\n")
    subprocess.run(["git", "-C", str(src), "-c", "user.name=t", "-c", "user.email=t@t", "add", "."], check=True)
    subprocess.run(["git", "-C", str(src), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x"], check=True)
    path, used = clone_at(f"file://{src}", "v9.9.9", tmp_path / "dst")
    assert used.startswith("default@") and (path / "a.go").exists()
