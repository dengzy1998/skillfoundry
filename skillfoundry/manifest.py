"""Load and validate skill.yaml without a schema-validation dependency.

JSON-Schema fields are checked to be mappings; interpreting those schemas belongs
to the conformance engine. Unknown fields are preserved for future extensions.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path, PureWindowsPath
from typing import Any
from urllib.parse import urlsplit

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
_ENV_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\Z")
_HOST_LABEL = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\Z")
_COMMAND_NAME = re.compile(r"[A-Za-z0-9_.+-]+\Z")


class _UniqueKeySafeLoader(yaml.SafeLoader):
    """Safe YAML loader that rejects duplicate keys instead of hiding data."""


def _construct_unique_mapping(loader: _UniqueKeySafeLoader, node: yaml.MappingNode, deep: bool = False) -> dict[Any, Any]:
    mapping: dict[Any, Any] = {}
    for key_node, value_node in node.value:
        # YAML merges may intentionally override inherited keys. Check only
        # explicit keys for duplicates before SafeLoader expands the merges.
        if key_node.tag == "tag:yaml.org,2002:merge":
            continue
        key = loader.construct_object(key_node, deep=deep)
        try:
            duplicate = key in mapping
        except TypeError:
            raise yaml.constructor.ConstructorError(
                "while constructing a mapping", node.start_mark,
                "found an unhashable mapping key", key_node.start_mark,
            )
        if duplicate:
            raise yaml.constructor.ConstructorError(
                "while constructing a mapping", node.start_mark,
                "found a duplicate mapping key", key_node.start_mark,
            )
        mapping[key] = None
    loader.flatten_mapping(node)
    return yaml.SafeLoader.construct_mapping(loader, node, deep=deep)


_UniqueKeySafeLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,
    _construct_unique_mapping,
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
        and all(
            not any(ord(char) < 32 or char in '<>:"|?*' for char in part)
            and not part.endswith((".", " "))
            and not windows_part.is_reserved()
            for part in Path(value).parts
            for windows_part in [PureWindowsPath(part)]
        )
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
            if key in {"homepage", "repository"} and isinstance(data[key], str) and data[key].strip():
                try:
                    parsed = urlsplit(data[key])
                    host = parsed.hostname
                    port = parsed.port
                except ValueError:
                    parsed = None
                    host = None
                    port = None
                if (
                    parsed is None
                    or parsed.scheme.lower() not in {"http", "https"}
                    or not host
                    or (port is not None and not 0 <= port <= 65535)
                    or any(character.isspace() for character in data[key])
                ):
                    error(key, "must be an absolute HTTP or HTTPS URL", "format")
                elif parsed.username is not None or parsed.password is not None:
                    error(key, "must not contain embedded credentials", "secret")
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
                if isinstance(allow, list):
                    for index, host in enumerate(allow):
                        if isinstance(host, str) and not _valid_network_host(host):
                            error(
                                f"permissions.network.allow[{index}]",
                                "must be a hostname without a URL, port, or path",
                                "format",
                            )
        for key in ("env", "commands"):
            if key in permissions:
                strings(permissions[key], f"permissions.{key}")
                if isinstance(permissions[key], list):
                    for index, item in enumerate(permissions[key]):
                        if not isinstance(item, str):
                            continue
                        valid = bool(_ENV_NAME.fullmatch(item)) if key == "env" else bool(_COMMAND_NAME.fullmatch(item))
                        if not valid:
                            expected = "an environment variable name" if key == "env" else "a single executable name"
                            error(f"permissions.{key}[{index}]", f"must be {expected}", "format")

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
        data = yaml.load(path.read_text(encoding="utf-8"), Loader=_UniqueKeySafeLoader)
    except FileNotFoundError:
        return ManifestResult(errors=[ValidationError(str(path), "file not found; add skill.yaml to the package", "io")])
    except PermissionError:
        return ManifestResult(errors=[ValidationError(str(path), "cannot read file; check file permissions", "io")])
    except UnicodeError:
        return ManifestResult(errors=[ValidationError(str(path), "file must use UTF-8 text encoding", "io")])
    except OSError:
        return ManifestResult(errors=[ValidationError(str(path), "cannot read file; check that it exists and is readable", "io")])
    except yaml.YAMLError as exc:
        mark = getattr(exc, "problem_mark", None)
        location = f"line {mark.line + 1}, column {mark.column + 1}" if mark is not None else "unknown location"
        problem = getattr(exc, "problem", "")
        if problem == "found a duplicate mapping key":
            message = f"duplicate key at {location}; keep only one value for each field"
        elif problem == "found an unhashable mapping key":
            message = f"invalid mapping key at {location}; use a string field name"
        else:
            message = f"invalid YAML at {location}; check indentation, quoting, and separators"
        return ManifestResult(errors=[ValidationError(str(path), message, "yaml")])
    return validate_manifest(data)


def _valid_network_host(value: str) -> bool:
    """Accept DNS host scopes, including a leading subdomain wildcard."""
    host = value[2:] if value.startswith("*.") else value
    if not host or len(host) > 253 or any(char in value for char in "/:@?#\\"):
        return False
    return all(_HOST_LABEL.fullmatch(label) is not None for label in host.split("."))
