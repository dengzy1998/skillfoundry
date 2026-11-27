"""Load and validate skill.yaml without a schema-validation dependency.

JSON-Schema fields are checked to be mappings; interpreting those schemas belongs
to the conformance engine. Unknown fields are preserved for future extensions.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path, PureWindowsPath
from typing import Any

import yaml


RUNTIMES = frozenset({"claude-code", "codex", "cursor", "generic"})
_NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")
# SemVer 2.0.0: numeric prerelease identifiers cannot have leading zeroes.
_NUM = r"(?:0|[1-9][0-9]*)"
_PRE = rf"(?:{_NUM}|[0-9]*[A-Za-z-][0-9A-Za-z-]*)"
_SEMVER = re.compile(
    rf"{_NUM}\.{_NUM}\.{_NUM}(?:-{_PRE}(?:\.{_PRE})*)?"
    r"(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?\Z"
)


@dataclass(frozen=True)
class ValidationError:
    """A machine-readable error with a human-readable field location."""

    path: str
    message: str
    code: str = "invalid"

    def __str__(self) -> str:
        return f"{self.path}: {self.message}"


@dataclass
class ManifestResult:
    """Validated, normalized data, or errors (invalid data is never returned)."""

    manifest: dict[str, Any] | None = None
    errors: list[ValidationError] = field(default_factory=list)

    @property
    def valid(self) -> bool:
        return self.manifest is not None and not self.errors


def is_package_path(value: str) -> bool:
    """Accept portable relative paths without parent traversal or drive roots."""
    windows = PureWindowsPath(value)
    return (
        bool(value.strip())
        and "\x00" not in value
        and "\\" not in value
        and not Path(value).is_absolute()
        and not windows.drive
        and ".." not in Path(value).parts
    )


def validate_manifest(data: Any) -> ManifestResult:
    """Validate a decoded YAML value, applying defaults without mutating it.

    Only name, version, and description are required. Optional fields, when
    present, must have the documented type; explicit null is not omission.
    License identifiers are nonempty strings: no bundled SPDX registry is used.
    """
    errors: list[ValidationError] = []

    def error(path: str, message: str, code: str = "type") -> None:
        errors.append(ValidationError(path, message, code))

    def string(value: Any, path: str) -> bool:
        if not isinstance(value, str) or not value.strip():
            error(path, "must be a nonempty string")
            return False
        return True

    def strings(value: Any, path: str) -> None:
        if not isinstance(value, list):
            error(path, "must be a list of strings")
            return
        for i, item in enumerate(value):
            string(item, f"{path}[{i}]")

    def mapping(value: Any, path: str) -> bool:
        if not isinstance(value, dict):
            error(path, "must be an object")
            return False
        if any(not isinstance(key, str) for key in value):
            error(path, "object keys must be strings")
            return False
        return True

    if not mapping(data, "skill.yaml"):
        return ManifestResult(errors=errors)

    normalized = dict(data)
    for key in ("name", "version", "description"):
        if key not in data:
            error(key, "is required", "required")
        elif string(data[key], key):
            if key == "name" and not _NAME.fullmatch(data[key]):
                error(key, "must be kebab-case (lowercase letters and digits)", "format")
            if key == "version" and not _SEMVER.fullmatch(data[key]):
                error(key, "must be a SemVer 2.0.0 version", "format")

    for key in ("license", "homepage", "repository", "entry"):
        if key in data:
            string(data[key], key)
    if isinstance(data.get("entry"), str) and not is_package_path(data["entry"]):
        error("entry", "must be a relative path inside the package", "path")
    for key in ("authors", "tags"):
        if key in data:
            strings(data[key], key)
    for key in ("inputs", "outputs"):
        if key in data:
            mapping(data[key], key)

    if "runtimes" in data:
        if not isinstance(data["runtimes"], list):
            error("runtimes", "must be a list")
        else:
            for i, runtime in enumerate(data["runtimes"]):
                path = f"runtimes[{i}]"
                if not mapping(runtime, path):
                    continue
                if "name" not in runtime:
                    error(f"{path}.name", "is required", "required")
                elif string(runtime["name"], f"{path}.name"):
                    if runtime["name"] not in RUNTIMES:
                        error(f"{path}.name", f"must be one of {', '.join(sorted(RUNTIMES))}", "choice")
                if "min_version" in runtime:
                    string(runtime["min_version"], f"{path}.min_version")

    permissions = data.get("permissions", {})
    if mapping(permissions, "permissions"):
        filesystem = permissions.get("filesystem", {})
        if mapping(filesystem, "permissions.filesystem"):
            for key in ("read", "write"):
                if key in filesystem:
                    strings(filesystem[key], f"permissions.filesystem.{key}")
        network = permissions.get("network", {})
        if mapping(network, "permissions.network"):
            allow = network.get("allow", "none")
            if allow != "none":
                strings(allow, "permissions.network.allow")
        for key in ("env", "commands"):
            if key in permissions:
                strings(permissions[key], f"permissions.{key}")

        if not errors:
            normalized["permissions"] = {
                **permissions,
                "filesystem": {"read": [], "write": [], **filesystem},
                "network": {"allow": "none", **network},
                "env": permissions.get("env", []),
                "commands": permissions.get("commands", []),
            }

    normalized.setdefault("license", "MIT")
    normalized.setdefault("entry", "SKILL.md")
    for key in ("authors", "runtimes", "tags"):
        normalized.setdefault(key, [])
    for key in ("inputs", "outputs"):
        normalized.setdefault(key, {})
    return ManifestResult(manifest=None if errors else normalized, errors=errors)


def load_manifest(path: str | Path) -> ManifestResult:
    """Read a manifest file and return validation, YAML, or filesystem errors."""
    path = Path(path)
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError) as exc:
        return ManifestResult(errors=[ValidationError(str(path), str(exc), "io")])
    except yaml.YAMLError as exc:
        return ManifestResult(errors=[ValidationError(str(path), str(exc), "yaml")])
    return validate_manifest(data)
