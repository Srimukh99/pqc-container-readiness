"""When was a hard-coded group list written, and when did it last change? (git log -S, the pickaxe)."""
from __future__ import annotations

import subprocess
from pathlib import Path


def deepen(repo: Path, depth: int = 5000) -> None:
    subprocess.run(["git", "-C", str(repo), "fetch", "-q", f"--deepen={depth}"], capture_output=True)


def first_and_last_change(repo: Path, path: str, needle: str) -> tuple[str | None, str | None]:
    """ISO dates of the first and the most recent commit that changed the number of occurrences of `needle` in `path`."""
    out = subprocess.run(["git", "-C", str(repo), "log", "--format=%as", "-S", needle, "--", path],
                         capture_output=True, text=True).stdout.split()
    return (out[-1], out[0]) if out else (None, None)
