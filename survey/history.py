"""When was a hard-coded group list written, and when did it last change? (git log -S, the pickaxe).

In a shallow clone the pickaxe credits the shallow boundary commit with introducing the needle, so dates are
reported only for complete history (unshallow first, or get None, None)."""
from __future__ import annotations

import subprocess
from pathlib import Path


def is_shallow(repo: Path) -> bool:
    out = subprocess.run(["git", "-C", str(repo), "rev-parse", "--is-shallow-repository"],
                         capture_output=True, text=True).stdout.strip()
    return out == "true"


def unshallow(repo: Path) -> bool:
    """Fetch full history. Returns True when the repo is complete afterwards."""
    if is_shallow(repo):
        subprocess.run(["git", "-C", str(repo), "fetch", "-q", "--unshallow"], capture_output=True)
    return not is_shallow(repo)


def first_and_last_change(repo: Path, path: str, needle: str, unshallow: bool = True) -> tuple[str | None, str | None]:
    """ISO dates of the first and most recent commit that changed the count of `needle` in `path` (following
    renames). (None, None) if history is incomplete or the needle never appears."""
    repo = Path(repo)
    if is_shallow(repo) and not (unshallow and globals()["unshallow"](repo)):
        return None, None
    out = subprocess.run(["git", "-C", str(repo), "log", "--follow", "--format=%as", "-S", needle, "--", path],
                         capture_output=True, text=True).stdout.split()
    return (out[-1], out[0]) if out else (None, None)
