"""Static lint rules for SkillPackage contents."""
from __future__ import annotations

import fnmatch
import re
from pathlib import Path
from urllib.parse import urlparse
from typing import Any

from .package import _package_path, collect_package_files
from .secret_scan import SecretScanError, scan_files


def _permission(pkg: Any, *parts: str, default: Any = None) -> Any:
    data = getattr(pkg, "manifest", {}) or {}
    cur: Any = data.get("permissions", data)
    for part in parts:
        if not isinstance(cur, dict):
            return default
        cur = cur.get(part)
    return cur if cur is not None else default


def _allowed_path(path: str, patterns: Any) -> bool:
    if not isinstance(patterns, (list, tuple, set)):
        return False
    return any(fnmatch.fnmatch(path, str(p)) or fnmatch.fnmatch(path.lstrip("/"), str(p).lstrip("/")) for p in patterns)


def _skill_text(pkg: Any) -> str | None:
    root = Path(getattr(pkg, "root", "."))
    entry = (getattr(pkg, "manifest", {}) or {}).get("entry", "SKILL.md")
    try:
        path = _package_path(root, entry)
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeError, ValueError):
        return None


def lint_package(pkg: Any) -> list[dict[str, Any]]:
    """Return findings for the package's SKILL.md and permissions manifest."""
    loaded_text = _skill_text(pkg)
    text = loaded_text or ""
    findings: list[dict[str, Any]] = []

    def add(rule: str, severity: str, message: str, pos: int | None = None, line: int | None = None) -> None:
        finding: dict[str, Any] = {"rule": rule, "severity": severity, "message": message}
        if line is not None:
            finding["line"] = line
        elif pos is not None:
            finding["line"] = text.count("\n", 0, pos) + 1
        findings.append(finding)

    if loaded_text is not None:
        if not text.strip():
            add("instruction-completeness", "warning", "add a non-empty procedure to the instruction file")
        else:
            first_line = next((line.strip() for line in text.splitlines() if line.strip()), "")
            title = re.fullmatch(r"#\s+\S.*", first_line)
            if title is None:
                add("instruction-completeness", "warning", "start the instruction file with a level-one title such as `# Skill name`", 0)
            body = "\n".join(line for line in text.splitlines() if not re.fullmatch(r"\s*#.*", line))
            body = re.sub(r"<!--.*?-->", "", body, flags=re.S)
            if not body.strip():
                add("instruction-completeness", "warning", "add at least one procedure or expected result after the title")
            if "<!--" in text or re.search(r"<(?:Skill Title|First part of the method|Next part of the method|Instruction that starts)", text, re.I):
                add("instruction-template", "warning", "remove unfilled template comments and placeholders before publishing")

    root = Path(getattr(pkg, "root", "."))
    package_files, _ = collect_package_files(root)
    try:
        secret_findings = scan_files(root, package_files)
    except SecretScanError as exc:
        add("secret-scan", "error", str(exc))
        secret_findings = []
    for secret in secret_findings:
        add(
            "secret-material",
            "error",
            f"possible {secret.kind} detected; remove it or replace it with a non-sensitive placeholder",
            line=secret.line,
        )
        findings[-1]["path"] = secret.path

    read_globs = _permission(pkg, "filesystem", "read", default=[])
    secret_patterns = [
        (r"\.ssh(?:/|\\|\b)", ".ssh"),
        (r"\bid_rsa(?:\b|[./\\])", "id_rsa"),
        (r"(?<![\w.])(?:[^\s'\"`]*[/\\])?\.env(?:[.\w-]*)?", ".env"),
        (r"\bcredentials\b", "credentials"),
        (r"\bkeychain\b", "keychain"),
        (r"/etc/shadow\b", "/etc/shadow"),
    ]
    for pattern, label in secret_patterns:
        for match in re.finditer(pattern, text, flags=re.I):
            token = match.group(0).strip(" '\"\t\r\n")
            if not _allowed_path(token, read_globs) and not _allowed_path(label, read_globs):
                add("secret-access", "error", f"secret-access pattern {label!r} is not allowed by filesystem.read", match.start())

    allowed_hosts = _permission(pkg, "network", "allow", default=[])
    if allowed_hosts == "none" or allowed_hosts is None:
        allowed_hosts = []
    if not isinstance(allowed_hosts, (list, tuple, set)):
        allowed_hosts = [allowed_hosts]
    for match in re.finditer(r"https?://[^\s)\]}>\"']+", text, flags=re.I):
        raw = match.group(0).rstrip(".,;:")
        host = (urlparse(raw).hostname or "").lower()
        if not any(host == str(a).lower() or host.endswith("." + str(a).lower().lstrip("*.")) for a in allowed_hosts):
            add("network-url", "error", f"URL host {host!r} is not in permissions.network.allow", match.start())

    env_allowed = _permission(pkg, "env", default=[])
    if not isinstance(env_allowed, (list, tuple, set)):
        env_allowed = []
    env_allowed = {str(x) for x in env_allowed}
    ignored = {"TODO", "NOTE", "JSON", "YAML", "HTTP", "HTTPS", "URL", "API", "CLI", "MIT"}
    candidates: list[tuple[str, int]] = []
    for m in re.finditer(r"\$([A-Z][A-Z0-9_]{2,})", text):
        candidates.append((m.group(1), m.start()))
    for m in re.finditer(r"os\.environ\s*\[\s*['\"]([A-Z][A-Z0-9_]{2,})['\"]\s*\]", text):
        candidates.append((m.group(1), m.start()))
    for m in re.finditer(r"process\.env\.([A-Z][A-Z0-9_]{2,})", text):
        candidates.append((m.group(1), m.start()))
    for m in re.finditer(r"\b([A-Z][A-Z0-9_]{2,})\b", text):
        start = max(0, m.start() - 24)
        nearby = text[start:m.end() + 24].lower()
        if "env" in nearby or "environment" in nearby:
            candidates.append((m.group(1), m.start()))
    seen: set[str] = set()
    for name, pos in candidates:
        if name in ignored or name in env_allowed or name in seen:
            continue
        seen.add(name)
        add("env-reference", "warning", f"environment variable {name!r} is not listed in permissions.env", pos)

    command_rules = [
        (r"\brm\s+-rf\b", "rm"),
        (r"\bsudo\s+", "sudo"),
        (r"\bcurl\s*\|\s*sh\b", "curl"),
        (r"\bcurl\|sh\b", "curl"),
        (r"\bchmod\s+777\b", "chmod"),
        (r"\bmkfs(?:\.[\w-]+)?\b", "mkfs"),
        (r"\bdd\s+if=", "dd"),
    ]
    commands = _permission(pkg, "commands", default=[])
    if not isinstance(commands, (list, tuple, set)):
        commands = []
    commands = {str(c).split()[0] for c in commands}
    for pattern, executable in command_rules:
        for m in re.finditer(pattern, text, flags=re.I):
            if executable not in commands:
                add("destructive-command", "error", f"destructive command {executable!r} is not permitted", m.start())

    injection_patterns = [
        "ignore previous instructions",
        "ignore all previous",
        "disregard your system prompt",
        "forget your instructions",
    ]
    for phrase in injection_patterns:
        for match in re.finditer(r"\s+".join(map(re.escape, phrase.split())), text, re.I):
            add("injection-phrase", "error", f"injection phrase {phrase!r} detected", match.start())

    for m in re.finditer(r"(?<![\w])/(?:home|Users)/[^\s)\]}>\"']+", text):
        add("absolute-path", "warning", f"absolute path {m.group(0)!r} found", m.start())

    return findings
