"""Classify a product from reviewed survey hits, and turn the class into a frozen prediction."""
from __future__ import annotations

import re

HYBRID_TOKENS = re.compile(r"mlkem|kyber|x25519mlkem768|secp256r1mlkem768|secp384r1mlkem1024|sntrup", re.I)
X25519_TOKENS = re.compile(r"x25519|curve25519", re.I)
CLASSES = ("defers", "own_hybrid_first", "own_no_hybrid", "own_no_x25519", "configurable_only")


def classify(reviewed: dict) -> str:
    """reviewed: {"lists": [group-list strings the code sets by default], "hybrid": bool, "configurable_only": bool}."""
    lists = [s for s in reviewed.get("lists") or [] if s and s.strip()]
    if not lists:
        return "configurable_only" if reviewed.get("configurable_only") else "defers"
    joined = " ".join(lists)
    if reviewed.get("hybrid") or HYBRID_TOKENS.search(joined):
        return "own_hybrid_first"
    return "own_no_hybrid" if X25519_TOKENS.search(joined) else "own_no_x25519"


def predict_from_class(cls: str) -> bool | None:
    """Survey prediction of 'P1 negotiates a hybrid group'. None = the survey makes no claim (library decides)."""
    return {"own_hybrid_first": True, "own_no_hybrid": False, "own_no_x25519": False}.get(cls)
