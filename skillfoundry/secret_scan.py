"""Detect likely credential material without returning the matched value."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


@dataclass(frozen=True)
class SecretFinding:
    """A safe-to-display location and category for a possible secret."""

    path: str
    line: int
    kind: str


class SecretScanError(ValueError):
    """Fail closed when a file cannot be scanned, without exposing OS details."""

    def __init__(self, path: str):
        self.path = path
        super().__init__(f"{path}: cannot scan file; check file permissions and retry")


_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("private key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    ("AWS access key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("GitHub token", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})\b")),
    ("Slack token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{20,}\b")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("Stripe live key", re.compile(r"\b(?:sk|rk)_live_[A-Za-z0-9]{16,}\b")),
    ("OpenAI API key", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{32,}\b")),
    ("JWT", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b")),
    ("bearer token", re.compile(r"(?i)\bBearer\s+([A-Za-z0-9._~+/-]{20,}={0,2})")),
    ("URL credentials", re.compile(r"(?i)\b[a-z][a-z0-9+.-]*://[^/\s:@]+:([^/\s@]{12,})@")),
    (
        "credential assignment",
        re.compile(
            r"(?i)\b(?:[A-Z0-9_-]*(?:API[_-]?KEY|ACCESS[_-]?TOKEN|SECRET|PASSWORD|CREDENTIAL|TOKEN)[A-Z0-9_-]*)"
            r"['\"]?\s*[:=]\s*(['\"]?)([A-Za-z0-9_+/%=-]{12,})"
        ),
    ),
    (
        "credential URL parameter",
        re.compile(r"(?i)[?&](?:access[_-]?token|api[_-]?key|token|secret|password)=([^&#\s]{12,})"),
    ),
)
_PLACEHOLDER_PARTS = (
    "example",
    "placeholder",
    "redacted",
    "changeme",
    "change_me",
    "your_",
    "your-",
    "dummy",
    "fake",
    "sample",
    "replace_me",
    "not-a-secret",
)
_KNOWN_EXAMPLE_KEYS = {"AKIAIOSFODNN7EXAMPLE"}
_ENV_EXAMPLE_SUFFIXES = (".example", ".sample", ".template", ".dist", ".defaults")


def _is_placeholder(value: str) -> bool:
    normalized = value.lower()
    return (
        value in _KNOWN_EXAMPLE_KEYS
        or any(marker in normalized for marker in _PLACEHOLDER_PARTS)
        or (len(value) >= 16 and len(set(value)) <= 2)
        or value.startswith(("$", "${"))
    )


def scan_text(path: str, text: str) -> list[SecretFinding]:
    """Return likely-secret locations only; never include values in findings."""
    findings: list[SecretFinding] = []
    for line_number, line in enumerate(text.splitlines(), 1):
        line_findings: set[str] = set()
        for kind, pattern in _PATTERNS:
            for match in pattern.finditer(line):
                if kind == "credential assignment":
                    value = match.group(2).strip("'\"")
                elif kind in {"credential URL parameter", "bearer token", "URL credentials"}:
                    value = match.group(1)
                else:
                    value = match.group(0)
                if not _is_placeholder(value):
                    line_findings.add(kind)
        findings.extend(SecretFinding(path, line_number, kind) for kind in sorted(line_findings))
    return findings


def scan_files(root: Path, files: Iterable[Path]) -> list[SecretFinding]:
    """Scan text files in a package without loading large files into memory."""
    findings: list[SecretFinding] = []
    for path in files:
        relative = path.relative_to(root).as_posix()
        basename = path.name.lower()
        if basename.startswith(".env") and not basename.endswith(_ENV_EXAMPLE_SUFFIXES):
            findings.append(SecretFinding(relative, 1, "environment file"))
        try:
            with path.open("rb") as source:
                if b"\x00" in source.read(8192):
                    continue
                source.seek(0)
                for line_number, raw_line in enumerate(source, 1):
                    try:
                        line = raw_line.replace(b"\x00", b"").decode("utf-8")
                    except UnicodeError:
                        continue
                    findings.extend(
                        SecretFinding(relative, line_number, item.kind)
                        for item in scan_text(relative, line)
                    )
        except OSError:
            raise SecretScanError(relative) from None
    return findings
