"""Scan a source tree for code that sets TLS/SSH groups itself. Excludes tests, vendored code and docs."""
from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

from survey.patterns import PATTERNS, SSH_LANGS, language_of

# Recall over precision: deps/, external/, spec/ hold real server code in some projects (RabbitMQ keeps its
# broker in deps/rabbit), so only unambiguous test, vendored and doc trees are excluded; reviewers mark the rest.
EXCLUDE_DIR = re.compile(r"(^|/)(test|tests|testing|testdata|vendor|third_party|thirdparty|3rdparty|docs?|examples?|"
                         r"samples?|node_modules|fixtures?|benchmarks?|mocks?|\.git)(/|$)", re.I)
EXCLUDE_FILE = re.compile(r"(_test\.go|[A-Za-z0-9]Tests?\.java|[A-Za-z0-9]IT\.java|Tests?\.kt|\.test\.[jt]s|"
                          r"\.spec\.[jt]s|_test\.py|(^|/)test_[^/]*\.py|_tests?\.rs|_SUITE\.erl)$")
MAX_BYTES = 2_000_000


@dataclass
class Hit:
    lang: str
    path: str
    line: int
    text: str
    pattern: str


def scan_tree(root: Path) -> list[Hit]:
    root = Path(root)
    hits: list[Hit] = []
    for f in sorted(root.rglob("*")):
        rel = f.relative_to(root).as_posix()
        if not f.is_file() or EXCLUDE_DIR.search(rel) or EXCLUDE_FILE.search(rel):
            continue
        lang = language_of(rel)
        if lang is None or f.stat().st_size > MAX_BYTES:
            continue
        try:
            text = f.read_text(errors="replace")
        except OSError:
            continue
        pats = PATTERNS[lang] + (PATTERNS["ssh"] if lang in SSH_LANGS else [])
        for n, line in enumerate(text.splitlines(), 1):
            for p in pats:
                if p.search(line):
                    hits.append(Hit(lang, rel, n, line.strip()[:300], p.pattern))
                    break
    return hits


def clone_at(repo_url: str, ref: str | None, dest: Path) -> tuple[Path, str]:
    """Shallow clone at `ref` (tag/branch); falls back to the default branch. Returns (path, ref actually used)."""
    dest = Path(dest)
    if dest.exists():
        used = subprocess.run(["git", "-C", str(dest), "describe", "--tags", "--always"],
                              capture_output=True, text=True).stdout.strip()
        return dest, used
    if ref:
        r = subprocess.run(["git", "clone", "-q", "--depth", "1", "--branch", ref, repo_url, str(dest)],
                           capture_output=True, text=True)
        if r.returncode == 0:
            return dest, ref
    subprocess.run(["git", "clone", "-q", "--depth", "1", repo_url, str(dest)], check=True, capture_output=True)
    head = subprocess.run(["git", "-C", str(dest), "rev-parse", "--short", "HEAD"], capture_output=True, text=True)
    return dest, f"default@{head.stdout.strip()}"
