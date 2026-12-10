"""Reduce a CBOM (any generator) to what it claims about TLS key-exchange groups, and score the claim.

A *claim* is a structured `tlsGroups` list on a protocol cipher suite. Free-text mentions of a hybrid name
(e.g. a library note or an ML-KEM algorithm component) are recorded separately and never scored as a claim.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

HYBRID = {"x25519mlkem768", "secp256r1mlkem768", "secp384r1mlkem1024"}
_MENTION = re.compile(r"x25519mlkem768|secp256r1mlkem768|secp384r1mlkem1024|mlkem768x25519|sntrup761x25519|ml-?kem", re.I)


@dataclass
class CbomClaim:
    tls_groups: set[str] = field(default_factory=set)
    config_groups: set[str] = field(default_factory=set)  # e.g. theia:openssl:Groups property (unstructured)
    mentions_hybrid: bool = False

    @property
    def claims_hybrid(self) -> bool:
        return bool(self.tls_groups & HYBRID)


def parse_cbom(doc) -> CbomClaim:
    claim = CbomClaim()

    def walk(o) -> None:
        if isinstance(o, dict):
            for k, v in o.items():
                if k == "tlsGroups" and isinstance(v, list):
                    claim.tls_groups |= {str(g).lower() for g in v}
                elif k == "properties" and isinstance(v, list):
                    for p in v:
                        if isinstance(p, dict) and str(p.get("name", "")).lower().endswith(":groups"):
                            claim.config_groups |= {g.strip().lower() for g in str(p.get("value", "")).split(":") if g.strip()}
                    walk(v)
                else:
                    walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
        elif isinstance(o, str) and _MENTION.search(o):
            claim.mentions_hybrid = True

    walk(doc)
    return claim


def score(claim: CbomClaim, observed_pq: bool) -> str:
    """'correct' / 'wrong' when the CBOM states groups, 'silent' when it states none."""
    if not claim.tls_groups:
        return "silent"
    return "correct" if claim.claims_hybrid == observed_pq else "wrong"


def score_loose(claim: CbomClaim, observed_pq: bool) -> str:
    """As score(), but also accepts groups recorded as an unstructured config property."""
    groups = claim.tls_groups or claim.config_groups
    if not groups:
        return "silent"
    return "correct" if bool(groups & HYBRID) == observed_pq else "wrong"
