"""Per-language patterns for code that sets TLS/SSH key-exchange groups itself (spec section 4)."""
from __future__ import annotations

import re

_C = re.compile

PATTERNS: dict[str, list[re.Pattern]] = {
    "c": [_C(r"\bSSL(?:_CTX)?_set1_(?:groups|curves)(?:_list)?\s*\("), _C(r"\bSSL(?:_CTX)?_set_tmp_ecdh\s*\("),
          _C(r"\bSSL(?:_CTX)?_set_ecdh_auto\s*\("), _C(r"\bgnutls_priority_set(?:_direct)?\s*\("),
          _C(r"\bwolfSSL(?:_CTX)?_set_groups\s*\("), _C(r"\bmbedtls_ssl_conf_(?:curves|groups)\s*\(")],
    "go": [_C(r"\bCurvePreferences\s*[:=]")],
    "java": [_C(r"\bsetNamedGroups\s*\("), _C(r"jdk\.tls\.namedGroups")],
    "rust": [_C(r"\bkx_groups\b"), _C(r"\bwith_kx_groups\s*\("), _C(r"\bnamed_groups\s*[:=(]")],
    "node": [_C(r"\becdhCurve\s*[:=]"), _C(r"\bDEFAULT_ECDH_CURVE\b")],
    "erlang": [_C(r"\{\s*(?:eccs|groups|supported_groups)\s*,"), _C(r"\b(?:eccs|groups):\s*\[")],
    "python": [_C(r"\.set_ecdh_curve\s*\(")],
    "ssh": [_C(r"\bKeyExchanges\s*[:=]"), _C(r"^\s*KexAlgorithms\s+\S", re.M), _C(r"\bKEX_(?:SERVER|DEFAULT)_KEX\b"),
            _C(r"\bsetKeyExchangeFactories\s*\(")],
    "config": [_C(r"\bssl_ecdh_curve\s+\S"), _C(r"\bssl_groups\b"), _C(r"^\s*(?:Groups|Curves|ECDHParameters)\s*=", re.M),
               _C(r"\bSSLOpenSSLConfCmd\s+(?:Curves|Groups)\b"), _C(r"\becdh[-_]curves?\s*[:=]"),
               _C(r"\btls[-_]groups\s*[:=]"), _C(r"\bcurve_preferences\s*[:=]")],
}

EXT = {
    ".c": "c", ".cc": "c", ".cpp": "c", ".cxx": "c", ".h": "c", ".hpp": "c",
    ".go": "go", ".java": "java", ".kt": "java", ".scala": "java", ".rs": "rust",
    ".js": "node", ".mjs": "node", ".cjs": "node", ".ts": "node",
    ".erl": "erlang", ".hrl": "erlang", ".ex": "erlang", ".exs": "erlang", ".py": "python",
    ".conf": "config", ".cnf": "config", ".cfg": "config", ".ini": "config", ".yaml": "config", ".yml": "config",
    ".toml": "config", ".json": "config", ".properties": "config",
}
SSH_LANGS = {"c", "go", "java", "rust", "python", "config"}  # where SSH patterns are also searched


def language_of(path: str) -> str | None:
    p = path.lower()
    if p.endswith("sshd_config") or "/sshd_config.d/" in p:
        return "config"
    dot = p.rfind(".")
    return EXT.get(p[dot:]) if dot != -1 else None
