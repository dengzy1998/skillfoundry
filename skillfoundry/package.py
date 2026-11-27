"""Locate a skill package and check its on-disk structure."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .manifest import ValidationError, is_package_path, load_manifest


def _package_path(root: Path, value: str) -> Path:
    """Resolve a portable package path, rejecting lexical and symlink escapes."""
    if not isinstance(value, str) or not is_package_path(value):
        raise ValueError(f"unsafe package path: {value!r}")
    path = root / value
    if not path.resolve().is_relative_to(root.resolve()):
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

    @property
    def valid(self) -> bool:
        return self.package is not None and not self.errors


def load_package(path: str | Path) -> PackageResult:
    """Load exactly the supplied package directory; optional folders may be absent."""
    root = Path(path).resolve()
    if not root.is_dir():
        return PackageResult(errors=[ValidationError(str(root), "package must be an existing directory", "structure")])

    try:
        manifest_path = _package_path(root, "skill.yaml")
    except ValueError as exc:
        return PackageResult(errors=[ValidationError("skill.yaml", str(exc), "structure")])
    result = load_manifest(manifest_path)
    errors = list(result.errors)
    if result.manifest is not None:
        entry = root / result.manifest["entry"]
        if not entry.resolve().is_relative_to(root):
            errors.append(ValidationError("entry", "must resolve inside the package", "structure"))
        elif not entry.is_file():
            errors.append(ValidationError("entry", f"file does not exist: {result.manifest['entry']}", "structure"))

    for name in ("tools", "fixtures", "tests", "examples"):
        directory = root / name
        if directory.exists() or directory.is_symlink():
            if not directory.resolve().is_relative_to(root):
                errors.append(ValidationError(name, "must resolve inside the package", "structure"))
            elif not directory.is_dir():
                errors.append(ValidationError(name, "must be a directory", "structure"))

    if (root / "SKILL.md").is_symlink() and not (root / "SKILL.md").resolve().is_relative_to(root):
        if not any(error.path == "entry" for error in errors):
            errors.append(ValidationError("SKILL.md", "must resolve inside the package", "structure"))

    if errors:
        return PackageResult(errors=errors)
    assert result.manifest is not None
    return PackageResult(package=SkillPackage(root, result.manifest))
