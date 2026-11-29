"""Reusable, deny-by-default permission profiles.

The manifest permission block describes what a skill declares.  This module is
the small policy layer applications can use before executing an operation.  A
profile only grants the exact scopes listed in its definition; an omitted
operation, an unknown operation, an absolute path, and a path traversal are
denied.
"""

from __future__ import annotations

from dataclasses import dataclass
import fnmatch
import re
from pathlib import PurePosixPath
from typing import Any, Mapping


PermissionAction = str
_ACTIONS = frozenset({"filesystem.read", "filesystem.write", "network", "env", "command"})
_ACTION_ALIASES = {
    "read": "filesystem.read",
    "write": "filesystem.write",
    "fs.read": "filesystem.read",
    "fs.write": "filesystem.write",
    "filesystem.read": "filesystem.read",
    "filesystem.write": "filesystem.write",
    "network": "network",
    "env": "env",
    "command": "command",
    "commands": "command",
}
_ENV_NAME = re.compile(r"[A-Z_][A-Z0-9_]*\Z")
_COMMAND_NAME = re.compile(r"[A-Za-z0-9_.+-]+\Z")


@dataclass(frozen=True)
class PermissionProfile:
    """An immutable permission policy with explicit scopes.

    Filesystem scopes are portable, relative POSIX globs.  Network scopes are
    hostnames (``*.example.test`` matches subdomains); ``*`` is reserved for
    the deliberately broad admin profile.  Environment variables and commands
    are exact names.  Every tuple defaults to empty, which means deny.
    """

    name: str
    description: str
    filesystem_read: tuple[str, ...] = ()
    filesystem_write: tuple[str, ...] = ()
    network: tuple[str, ...] = ()
    env: tuple[str, ...] = ()
    commands: tuple[str, ...] = ()

    @property
    def permissions(self) -> dict[str, Any]:
        """Return a manifest-compatible permissions block."""
        allow: str | list[str] = list(self.network) if self.network else "none"
        return {
            "filesystem": {
                "read": list(self.filesystem_read),
                "write": list(self.filesystem_write),
            },
            "network": {"allow": allow},
            "env": list(self.env),
            "commands": list(self.commands),
        }

    def allows(self, action: PermissionAction, target: str) -> bool:
        """Return whether *target* is in this profile's declared scope."""
        if validate_profile(self):
            return False
        action = _ACTION_ALIASES.get(action, "")
        if not isinstance(target, str) or not target:
            return False
        if action in {"filesystem.read", "filesystem.write"}:
            if not _safe_relative_path(target):
                return False
            patterns = self.filesystem_read if action.endswith("read") else self.filesystem_write
            return any(_path_matches(target, pattern) for pattern in patterns)
        if action == "network":
            host = target.lower().rstrip(".")
            if "/" in host or "://" in host or not _valid_host(host):
                return False
            return any(_host_matches(host, pattern) for pattern in self.network)
        if action == "env":
            return bool(_ENV_NAME.fullmatch(target)) and target in self.env
        if action == "command":
            return bool(_COMMAND_NAME.fullmatch(target)) and target in self.commands
        return False


def _safe_relative_path(value: str) -> bool:
    """Reject absolute, traversal, drive-qualified, and malformed paths."""
    if not value or "\x00" in value or "\\" in value:
        return False
    path = PurePosixPath(value)
    return not path.is_absolute() and ".." not in path.parts and path.parts[0:1] == ("workspace",)


def _path_matches(value: str, pattern: str) -> bool:
    if not _safe_relative_path(value) or not isinstance(pattern, str):
        return False
    if not _safe_relative_path(pattern.replace("*", "x").replace("?", "x")):
        return False
    # fnmatch treats ** as a useful recursive glob and keeps matching portable.
    return fnmatch.fnmatchcase(value, pattern)


def _valid_host(host: str) -> bool:
    return bool(host) and len(host) <= 253 and all(
        label and len(label) <= 63 and re.fullmatch(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?", label)
        for label in host.split(".")
    )


def _host_matches(host: str, pattern: str) -> bool:
    pattern = pattern.lower().rstrip(".")
    if pattern == "*":
        return True
    if pattern.startswith("*."):
        suffix = pattern[2:]
        return host.endswith("." + suffix) and host != suffix
    return host == pattern


def validate_profile(profile: PermissionProfile | Mapping[str, Any]) -> tuple[str, ...]:
    """Return validation errors for a profile; an empty tuple means valid."""
    if isinstance(profile, Mapping):
        errors: list[str] = []
        if not isinstance(profile.get("name"), str):
            errors.append("name must be a string")
        if not isinstance(profile.get("description"), str):
            errors.append("description must be a string")
        fields = ("filesystem_read", "filesystem_write", "network", "env", "commands")
        values: dict[str, tuple[Any, ...]] = {}
        for field_name in fields:
            value = profile.get(field_name, ())
            if not isinstance(value, (list, tuple)):
                errors.append(f"{field_name} must be a list")
                values[field_name] = ()
            else:
                values[field_name] = tuple(value)
        if errors:
            return tuple(errors)
        profile = PermissionProfile(
            name=profile["name"],
            description=profile["description"],
            filesystem_read=values["filesystem_read"],
            filesystem_write=values["filesystem_write"],
            network=values["network"],
            env=values["env"],
            commands=values["commands"],
        )
    if not isinstance(profile, PermissionProfile):
        return ("profile must be a PermissionProfile or mapping",)
    errors: list[str] = []
    if not isinstance(profile.name, str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", profile.name):
        errors.append("name must be kebab-case")
    if not isinstance(profile.description, str) or not profile.description.strip():
        errors.append("description must be nonempty")
    for field_name, patterns in (("filesystem_read", profile.filesystem_read), ("filesystem_write", profile.filesystem_write)):
        if not isinstance(patterns, (tuple, list)):
            errors.append(f"{field_name} must be a list")
            continue
        for pattern in patterns:
            if not isinstance(pattern, str) or not pattern:
                errors.append(f"{field_name} contains an invalid scope")
                continue
            if pattern.startswith("/") or "\\" in pattern or ".." in PurePosixPath(pattern).parts:
                errors.append(f"{field_name} scope must be relative and cannot traverse")
            if not pattern.startswith("workspace/"):
                errors.append(f"{field_name} scope must stay under workspace/")
    if not isinstance(profile.network, (tuple, list)):
        errors.append("network must be a list")
        network: tuple[Any, ...] = ()
    else:
        network = profile.network
    for host in network:
        valid_pattern = (
            isinstance(host, str)
            and (
                host == "*"
                or (host.startswith("*.") and _valid_host(host[2:]))
                or ("*" not in host and _valid_host(host))
            )
        )
        if not valid_pattern:
            errors.append("network contains an invalid hostname")
    if not isinstance(profile.env, (tuple, list)):
        errors.append("env must be a list")
        env: tuple[Any, ...] = ()
    else:
        env = profile.env
    for variable in env:
        if not isinstance(variable, str) or not _ENV_NAME.fullmatch(variable):
            errors.append("env contains an invalid variable name")
    if not isinstance(profile.commands, (tuple, list)):
        errors.append("commands must be a list")
        commands: tuple[Any, ...] = ()
    else:
        commands = profile.commands
    for command in commands:
        if not isinstance(command, str) or not _COMMAND_NAME.fullmatch(command):
            errors.append("commands contains an invalid executable name")
    return tuple(errors)


def authorize(profile: str | PermissionProfile, action: PermissionAction, target: str) -> bool:
    """Evaluate one operation against a named or supplied profile.

    Unknown profiles and malformed custom profiles fail closed by returning
    ``False``.  Callers can use :func:`validate_profile` for diagnostics.
    """
    try:
        selected = get_profile(profile) if isinstance(profile, str) else profile
    except KeyError:
        return False
    return not validate_profile(selected) and selected.allows(action, target)


_PROFILES: dict[str, PermissionProfile] = {
    "read-only-analyst": PermissionProfile(
        "read-only-analyst", "Inspect input data without changing files or using external services.",
        filesystem_read=("workspace/input/**",),
    ),
    "contributor": PermissionProfile(
        "contributor", "Read project inputs and write generated artifacts in the output area.",
        filesystem_read=("workspace/**",), filesystem_write=("workspace/output/**",), commands=("python3",),
    ),
    "maintainer": PermissionProfile(
        "maintainer", "Maintain project files and run local checks with explicitly listed service hosts.",
        filesystem_read=("workspace/**",), filesystem_write=("workspace/src/**", "workspace/tests/**", "workspace/docs/**"),
        network=("github.com", "pypi.org", "*.python.org"), env=("CI", "GITHUB_ACTIONS"), commands=("python3", "git"),
    ),
    "admin": PermissionProfile(
        "admin", "Broad workspace administration; host system and unlisted services remain out of scope.",
        filesystem_read=("workspace/**",), filesystem_write=("workspace/**",), network=("*",),
        env=("CI", "GITHUB_ACTIONS", "HOME"), commands=("python3", "git", "gh"),
    ),
}

for _profile in _PROFILES.values():
    assert not validate_profile(_profile), f"invalid built-in permission profile: {_profile.name}"


def list_profiles() -> tuple[PermissionProfile, ...]:
    """Return built-in profiles in least-to-most privilege order."""
    return tuple(_PROFILES.values())


def get_profile(name: str) -> PermissionProfile:
    """Return a built-in profile or raise ``KeyError``."""
    return _PROFILES[name]


__all__ = [
    "PermissionProfile", "authorize", "get_profile", "list_profiles", "validate_profile",
]
