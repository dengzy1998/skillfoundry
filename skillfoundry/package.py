"""Locate a skill package and check its on-disk structure."""

from __future__ import annotations

import os
import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path, PureWindowsPath
from typing import Any

from .manifest import ValidationError, is_package_path, load_manifest
from .secret_scan import SecretScanError, scan_files


ARCHIVE_OMITTED_DIRS = frozenset({".git", "__pycache__", ".pytest_cache", "evidence"})
_ARCHIVE_OMITTED_SUFFIXES = frozenset({".pyc"})


def _package_path(root: Path, value: str) -> Path:
    """Resolve a portable package path, rejecting lexical and symlink escapes."""
    if not isinstance(value, str) or not is_package_path(value):
        raise ValueError(f"unsafe package path: {value!r}")
    path = root / value
    try:
        inside = path.resolve().is_relative_to(root.resolve())
    except (OSError, RuntimeError) as exc:
        raise ValueError("path cannot be resolved; check for a symlink loop") from exc
    if not inside:
        raise ValueError(f"path must resolve inside the package: {value}")
    return path


@dataclass
class SkillPackage:
    root: Path
    manifest: dict[str, Any]

    @property
    def entry(self) -> Path:
        return self.root / self.manifest["entry"]


@dataclass
class PackageResult:
    package: SkillPackage | None = None
    errors: list[ValidationError] = field(default_factory=list)
    warnings: list[ValidationError] = field(default_factory=list)

    @property
    def valid(self) -> bool:
        return self.package is not None and not self.errors


def load_package(path: str | Path) -> PackageResult:
    """Load exactly the supplied package directory; optional folders may be absent."""
    try:
        root = Path(path).resolve()
    except (OSError, RuntimeError):
        return PackageResult(errors=[ValidationError(str(path), "package path cannot be resolved; check for a symlink loop", "structure")])
    if not root.is_dir():
        return PackageResult(errors=[ValidationError(str(root), "package must be an existing directory", "structure")])

    try:
        manifest_path = _package_path(root, "skill.yaml")
    except ValueError as exc:
        return PackageResult(errors=[ValidationError("skill.yaml", str(exc), "structure")])
    if manifest_path.exists() and not manifest_path.is_file():
        return PackageResult(errors=[ValidationError("skill.yaml", "must be a regular UTF-8 file", "structure")])
    result = load_manifest(manifest_path)
    errors = list(result.errors)
    warnings: list[ValidationError] = []
    if result.manifest is not None:
        entry = root / result.manifest["entry"]
        try:
            resolved_entry = entry.resolve()
        except (OSError, RuntimeError):
            errors.append(ValidationError("entry", "cannot be resolved; check for a symlink loop", "structure"))
            resolved_entry = None
        if resolved_entry is not None and not resolved_entry.is_relative_to(root):
            errors.append(ValidationError("entry", "must resolve inside the package", "structure"))
        elif resolved_entry is not None and not entry.is_file():
            errors.append(ValidationError("entry", f"file does not exist: {result.manifest['entry']}", "structure"))
        elif resolved_entry is not None:
            try:
                content = entry.read_text(encoding="utf-8")
            except UnicodeError:
                errors.append(ValidationError("entry", "must be a UTF-8 text file", "instructions"))
            except OSError:
                errors.append(ValidationError("entry", "cannot be read; check file permissions", "io"))
            else:
                if not content.strip():
                    errors.append(ValidationError("entry", "instruction file is empty; add the skill procedure", "instructions"))
                else:
                    first_line = next((line.strip() for line in content.splitlines() if line.strip()), "")
                    if not re.fullmatch(r"#\s+\S.*", first_line):
                        warnings.append(
                            ValidationError("entry", "start the instruction file with a level-one title such as `# Skill name`", "instruction-title")
                        )
                    body = "\n".join(line for line in content.splitlines() if not re.fullmatch(r"\s*#.*", line))
                    body = re.sub(r"<!--.*?-->", "", body, flags=re.S)
                    if not body.strip():
                        warnings.append(
                            ValidationError("entry", "add at least one procedure or expected result after the title", "instruction-body")
                        )

    for name in ("tools", "fixtures", "tests", "examples"):
        directory = root / name
        if directory.exists() or directory.is_symlink():
            try:
                resolved_directory = directory.resolve()
            except (OSError, RuntimeError):
                errors.append(ValidationError(name, "cannot be resolved; check for a symlink loop", "structure"))
                continue
            if not resolved_directory.is_relative_to(root):
                errors.append(ValidationError(name, "must resolve inside the package", "structure"))
            elif not directory.is_dir():
                errors.append(ValidationError(name, "must be a directory", "structure"))

    standard_entry = root / "SKILL.md"
    if standard_entry.is_symlink():
        try:
            standard_entry_inside = standard_entry.resolve().is_relative_to(root)
        except (OSError, RuntimeError):
            standard_entry_inside = False
        if not standard_entry_inside and not any(error.path == "entry" for error in errors):
            errors.append(ValidationError("SKILL.md", "must resolve inside the package", "structure"))

    files, layout_errors = collect_package_files(root)
    errors.extend(layout_errors)
    try:
        secret_findings = scan_files(root, files)
    except SecretScanError as exc:
        errors.append(ValidationError(exc.path, "cannot scan file; check file permissions and retry", "io"))
        secret_findings = []
    for finding in secret_findings:
        errors.append(
            ValidationError(
                finding.path,
                f"possible {finding.kind} detected at line {finding.line}; remove it or replace it with a non-sensitive placeholder",
                "secret",
            )
        )

    if errors:
        return PackageResult(errors=_unique_errors(errors), warnings=warnings)
    assert result.manifest is not None
    return PackageResult(package=SkillPackage(root, result.manifest), warnings=warnings)


def collect_package_files(root: Path) -> tuple[list[Path], list[ValidationError]]:
    """List files that would ship and report unsafe or non-portable entries."""
    root = root.resolve()
    files: list[Path] = []
    errors: list[ValidationError] = []
    portable_names: dict[str, str] = {}

    def visit(directory: Path) -> None:
        try:
            entries = sorted(os.scandir(directory), key=lambda item: item.name)
        except OSError:
            relative = directory.relative_to(root).as_posix() or "."
            errors.append(ValidationError(relative, "directory cannot be read; check file permissions", "io"))
            return
        for entry in entries:
            path = Path(entry.path)
            relative = path.relative_to(root).as_posix()
            if any(part in ARCHIVE_OMITTED_DIRS for part in Path(relative).parts):
                continue
            if path.suffix in _ARCHIVE_OMITTED_SUFFIXES:
                continue
            if not is_package_path(relative):
                errors.append(ValidationError(relative, "path is not portable; use relative names with forward slashes", "path"))
                continue
            normalized = unicodedata.normalize("NFC", relative).casefold()
            previous = portable_names.get(normalized)
            if previous is not None and previous != relative:
                errors.append(
                    ValidationError(relative, f"collides with `{previous}` on a case-insensitive filesystem", "path")
                )
                continue
            portable_names[normalized] = relative

            if entry.is_symlink():
                link = os.readlink(path)
                lexical_target = os.path.normpath(str(Path(relative).parent / link))
                if (
                    Path(link).is_absolute()
                    or PureWindowsPath(link).drive
                    or "\\" in link
                    or not is_package_path(lexical_target)
                ):
                    errors.append(ValidationError(relative, "unsafe archive symlink: use a relative target inside the package", "symlink"))
                    continue
                try:
                    target = path.resolve()
                except (OSError, RuntimeError):
                    errors.append(ValidationError(relative, "unsafe archive symlink: target cannot be resolved", "symlink"))
                    continue
                if not target.is_relative_to(root):
                    errors.append(ValidationError(relative, "unsafe archive symlink: target must stay inside the package", "symlink"))
                elif target.is_dir():
                    errors.append(ValidationError(relative, "directory symlinks are not supported; include real files instead", "symlink"))
                elif not target.is_file():
                    errors.append(ValidationError(relative, "symlink must point to an existing package file", "symlink"))
                else:
                    files.append(path)
            elif entry.is_dir(follow_symlinks=False):
                visit(path)
            elif entry.is_file(follow_symlinks=False):
                files.append(path)
            else:
                errors.append(ValidationError(relative, "special files cannot be included in a package", "path"))

    visit(root)
    files.sort(key=lambda item: item.relative_to(root).as_posix())
    included = {path.resolve() for path in files if not path.is_symlink()}
    for path in files:
        if path.is_symlink() and path.resolve() not in included:
            errors.append(ValidationError(path.relative_to(root).as_posix(), "symlink target is excluded from the package", "symlink"))
    return files, _unique_errors(errors)


def _unique_errors(errors: list[ValidationError]) -> list[ValidationError]:
    seen: set[tuple[str, str, str]] = set()
    unique: list[ValidationError] = []
    for error in errors:
        marker = (error.path, error.message, error.code)
        if marker not in seen:
            seen.add(marker)
            unique.append(error)
    return unique
