"""Compare two skill packages and render a readable change report."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml

from .package import SkillPackage


_METADATA_FIELDS = ("description", "license", "entry", "homepage", "repository")
_PERMISSION_FIELDS = {
    "filesystem_read": ("filesystem", "read"),
    "filesystem_write": ("filesystem", "write"),
    "network_allow": ("network", "allow"),
    "env": (None, "env"),
    "commands": (None, "commands"),
}


def _json_equal(left: Any, right: Any) -> bool:
    """Compare JSON-like values without treating booleans as integers."""
    if isinstance(left, bool) or isinstance(right, bool):
        return type(left) is type(right) and left == right
    if isinstance(left, list) and isinstance(right, list):
        return len(left) == len(right) and all(_json_equal(a, b) for a, b in zip(left, right))
    if isinstance(left, dict) and isinstance(right, dict):
        return left.keys() == right.keys() and all(_json_equal(left[key], right[key]) for key in left)
    return left == right


def _schema_diff(old: Any, new: Any) -> dict[str, Any]:
    """Return changes to top-level schema properties and required fields."""
    old = old if isinstance(old, dict) else {}
    new = new if isinstance(new, dict) else {}
    old_properties = old.get("properties", {})
    new_properties = new.get("properties", {})
    old_properties = old_properties if isinstance(old_properties, dict) else {}
    new_properties = new_properties if isinstance(new_properties, dict) else {}
    old_names = set(old_properties)
    new_names = set(new_properties)
    old_required = set(old.get("required", [])) if isinstance(old.get("required", []), list) else set()
    new_required = set(new.get("required", [])) if isinstance(new.get("required", []), list) else set()
    type_changes = []
    for name in sorted(old_names & new_names):
        old_type = old_properties[name].get("type") if isinstance(old_properties[name], dict) else None
        new_type = new_properties[name].get("type") if isinstance(new_properties[name], dict) else None
        if not _json_equal(old_type, new_type):
            type_changes.append({"property": name, "old": old_type, "new": new_type})
    return {
        "added_properties": sorted(new_names - old_names),
        "removed_properties": sorted(old_names - new_names),
        "required_added": sorted(new_required - old_required),
        "required_removed": sorted(old_required - new_required),
        "type_changes": type_changes,
    }


def _permission_values(manifest: dict[str, Any], key: str) -> set[str]:
    permissions = manifest.get("permissions", {})
    if not isinstance(permissions, dict):
        return set()
    parent, leaf = _PERMISSION_FIELDS[key]
    if parent is None:
        values = permissions.get(leaf, [])
    else:
        group = permissions.get(parent, {})
        values = group.get(leaf, []) if isinstance(group, dict) else []
    if key == "network_allow" and values == "none":
        return set()
    return set(values) if isinstance(values, list) else set()


def _conformance_cases(root: Path) -> dict[str, dict[str, Any]]:
    """Load case mappings from an optional conformance file."""
    cases_path = root / "tests" / "conformance.yaml"
    if not cases_path.is_file():
        return {}
    try:
        raw_cases = yaml.safe_load(cases_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, yaml.YAMLError):
        return {}
    if isinstance(raw_cases, dict):
        raw_cases = raw_cases.get("cases", [])
    if not isinstance(raw_cases, list):
        return {}
    return {
        str(case.get("id", index + 1)): case
        for index, case in enumerate(raw_cases)
        if isinstance(case, dict)
    }


def _package_files(root: Path) -> set[str]:
    """Return relative file paths, excluding generated and repository data."""
    paths: set[str] = set()
    for directory, directories, filenames in os.walk(root, followlinks=False):
        directories[:] = [name for name in directories if name not in {".git", "__pycache__"}]
        current = Path(directory)
        for filename in filenames:
            if filename.endswith(".pyc"):
                continue
            path = current / filename
            if path.is_file():
                paths.add(path.relative_to(root).as_posix())
    return paths


def _empty_schema_diff(diff: dict[str, Any]) -> bool:
    return not any(diff.values())


def _permission_summary(diff: dict[str, Any], direction: str) -> str:
    labels = {
        "filesystem_read": ("filesystem read", "entry"),
        "filesystem_write": ("filesystem write", "entry"),
        "network_allow": ("network", "host"),
        "env": ("environment", "variable"),
        "commands": ("commands", "command"),
    }
    pieces = []
    for key, (label, unit) in labels.items():
        count = len(diff["permissions"][key][direction])
        if count:
            sign = "+" if direction == "added" else "-"
            pieces.append(f"{label} {sign}{count} {unit if count == 1 else unit + 's'}")
    state = "widened" if direction == "added" else "narrowed"
    return f"permissions {state} ({', '.join(pieces)})"


def _summary(diff: dict[str, Any]) -> str:
    if not diff["changed"]:
        return "no differences"
    parts = []
    if diff["name"]["changed"]:
        parts.append("name changed")
    if diff["version"]["changed"]:
        parts.append("version changed")
    if diff["metadata"]:
        count = len(diff["metadata"])
        parts.append(f"metadata changed ({count} {'field' if count == 1 else 'fields'})")
    if diff["runtimes"]["added"] or diff["runtimes"]["removed"]:
        parts.append(
            f"runtimes +{len(diff['runtimes']['added'])}/-{len(diff['runtimes']['removed'])}"
        )
    if diff["tags"]["added"] or diff["tags"]["removed"]:
        parts.append(f"tags +{len(diff['tags']['added'])}/-{len(diff['tags']['removed'])}")
    if diff["permissions"]["widened"]:
        parts.append(_permission_summary(diff, "added"))
    if diff["permissions"]["narrowed"]:
        parts.append(_permission_summary(diff, "removed"))
    if not _empty_schema_diff(diff["contract"]["inputs"]) or not _empty_schema_diff(diff["contract"]["outputs"]):
        parts.append("contract changed")
    conformance = diff["conformance"]
    if conformance["added_cases"]:
        count = len(conformance["added_cases"])
        parts.append(f"{count} {'case' if count == 1 else 'cases'} added")
    if conformance["removed_cases"]:
        count = len(conformance["removed_cases"])
        parts.append(f"{count} {'case' if count == 1 else 'cases'} removed")
    if conformance["changed_cases"]:
        count = len(conformance["changed_cases"])
        parts.append(f"{count} {'case' if count == 1 else 'cases'} changed")
    if diff["files"]["added"]:
        count = len(diff["files"]["added"])
        parts.append(f"{count} {'file' if count == 1 else 'files'} added")
    if diff["files"]["removed"]:
        count = len(diff["files"]["removed"])
        parts.append(f"{count} {'file' if count == 1 else 'files'} removed")
    old = diff["name"]["old"] or "(unnamed)"
    old_version = diff["version"]["old"] or "(unknown version)"
    new = diff["name"]["new"] or "(unnamed)"
    new_version = diff["version"]["new"] or "(unknown version)"
    return f"{old} {old_version} -> {new} {new_version}: {', '.join(parts)}"


def diff_packages(old: SkillPackage, new: SkillPackage) -> dict[str, Any]:
    """Compare package metadata, declared permissions, contracts, cases, and files."""
    old_manifest = old.manifest
    new_manifest = new.manifest
    metadata = [
        {"field": field, "old": old_manifest.get(field), "new": new_manifest.get(field)}
        for field in _METADATA_FIELDS
        if old_manifest.get(field) != new_manifest.get(field)
    ]
    runtimes = {
        "added": sorted(
            {runtime["name"] for runtime in new_manifest.get("runtimes", [])}
            - {runtime["name"] for runtime in old_manifest.get("runtimes", [])}
        ),
        "removed": sorted(
            {runtime["name"] for runtime in old_manifest.get("runtimes", [])}
            - {runtime["name"] for runtime in new_manifest.get("runtimes", [])}
        ),
    }
    tags = {
        "added": sorted(set(new_manifest.get("tags", [])) - set(old_manifest.get("tags", []))),
        "removed": sorted(set(old_manifest.get("tags", [])) - set(new_manifest.get("tags", []))),
    }
    permissions: dict[str, Any] = {}
    for key in _PERMISSION_FIELDS:
        old_values = _permission_values(old_manifest, key)
        new_values = _permission_values(new_manifest, key)
        permissions[key] = {"added": sorted(new_values - old_values), "removed": sorted(old_values - new_values)}
    permissions["widened"] = any(permissions[key]["added"] for key in _PERMISSION_FIELDS)
    permissions["narrowed"] = any(permissions[key]["removed"] for key in _PERMISSION_FIELDS)
    # Filesystem write is a declared surface too, so both directions use all five groups.
    contract = {
        key: _schema_diff(old_manifest.get(key, {}), new_manifest.get(key, {}))
        for key in ("inputs", "outputs")
    }
    old_cases = _conformance_cases(old.root)
    new_cases = _conformance_cases(new.root)
    conformance = {
        "added_cases": sorted(new_cases.keys() - old_cases.keys()),
        "removed_cases": sorted(old_cases.keys() - new_cases.keys()),
        "changed_cases": sorted(
            case_id
            for case_id in old_cases.keys() & new_cases.keys()
            if not _json_equal(old_cases[case_id], new_cases[case_id])
        ),
    }
    old_files = _package_files(old.root)
    new_files = _package_files(new.root)
    files = {"added": sorted(new_files - old_files), "removed": sorted(old_files - new_files)}
    result: dict[str, Any] = {
        "name": {"old": old_manifest.get("name"), "new": new_manifest.get("name")},
        "version": {"old": old_manifest.get("version"), "new": new_manifest.get("version")},
        "metadata": metadata,
        "runtimes": runtimes,
        "tags": tags,
        "permissions": permissions,
        "contract": contract,
        "conformance": conformance,
        "files": files,
    }
    result["name"]["changed"] = result["name"]["old"] != result["name"]["new"]
    result["version"]["changed"] = result["version"]["old"] != result["version"]["new"]
    result["changed"] = any(
        (
            result["name"]["changed"],
            result["version"]["changed"],
            bool(metadata),
            bool(runtimes["added"] or runtimes["removed"]),
            bool(tags["added"] or tags["removed"]),
            permissions["widened"],
            permissions["narrowed"],
            not _empty_schema_diff(contract["inputs"]),
            not _empty_schema_diff(contract["outputs"]),
            bool(conformance["added_cases"] or conformance["removed_cases"] or conformance["changed_cases"]),
            bool(files["added"] or files["removed"]),
        )
    )
    result["summary"] = _summary(result)
    return result


def format_diff(diff: dict[str, Any]) -> str:
    """Render a package diff as a readable plain-text report."""
    if not diff["changed"]:
        return "No differences.\n"
    lines = [
        f"{diff['name']['old']} {diff['version']['old']} -> "
        f"{diff['name']['new']} {diff['version']['new']}"
    ]
    if diff["metadata"]:
        lines.append("Metadata:")
        for item in diff["metadata"]:
            old = "(none)" if item["old"] is None else str(item["old"])
            new = "(none)" if item["new"] is None else str(item["new"])
            lines.append(f"  {item['field']}: {old} -> {new}")
    for section, key in (("Runtimes", "runtimes"), ("Tags", "tags")):
        values = diff[key]
        if values["added"] or values["removed"]:
            lines.append(f"{section}:")
            lines.extend(f"  + {value}" for value in values["added"])
            lines.extend(f"  - {value}" for value in values["removed"])
    permission_labels = {
        "filesystem_read": "filesystem read",
        "filesystem_write": "filesystem write",
        "network_allow": "network allow",
        "env": "env",
        "commands": "commands",
    }
    permission_changes = [
        (key, value)
        for key, value in diff["permissions"].items()
        if key in permission_labels and (value["added"] or value["removed"])
    ]
    if permission_changes:
        lines.append("Permissions:")
        for key, values in permission_changes:
            for value in values["added"]:
                lines.append(f"  {permission_labels[key]}: + {value}")
            for value in values["removed"]:
                lines.append(f"  {permission_labels[key]}: - {value}")
    contract_lines = []
    for key in ("inputs", "outputs"):
        schema = diff["contract"][key]
        if _empty_schema_diff(schema):
            continue
        contract_lines.append(f"  {key}:")
        for name in schema["added_properties"]:
            contract_lines.append(f"    property: + {name}")
        for name in schema["removed_properties"]:
            contract_lines.append(f"    property: - {name}")
        for name in schema["required_added"]:
            contract_lines.append(f"    required: + {name}")
        for name in schema["required_removed"]:
            contract_lines.append(f"    required: - {name}")
        for change in schema["type_changes"]:
            contract_lines.append(f"    type: {change['property']}: {change['old']} -> {change['new']}")
    if contract_lines:
        lines.append("Contract:")
        lines.extend(contract_lines)
    conformance = diff["conformance"]
    if conformance["added_cases"] or conformance["removed_cases"] or conformance["changed_cases"]:
        lines.append("Conformance:")
        lines.extend(f"  case: + {case_id}" for case_id in conformance["added_cases"])
        lines.extend(f"  case: - {case_id}" for case_id in conformance["removed_cases"])
        lines.extend(f"  case: changed {case_id}" for case_id in conformance["changed_cases"])
    if diff["files"]["added"] or diff["files"]["removed"]:
        lines.append("Files:")
        lines.extend(f"  + {path}" for path in diff["files"]["added"])
        lines.extend(f"  - {path}" for path in diff["files"]["removed"])
    lines.append(f"Summary: {diff['summary']}")
    return "\n".join(lines) + "\n"
