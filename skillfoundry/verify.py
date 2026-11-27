"""Generate machine-readable and HTML verification evidence for a package."""

from __future__ import annotations

import html
import hashlib
import json
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import __version__
from .package import PackageResult, SkillPackage, _package_path, load_package


def _as_package(value: Any) -> tuple[PackageResult, Path, dict[str, Any]]:
    """Normalize supported inputs while retaining invalid-load information."""
    if isinstance(value, PackageResult):
        result = value
        if result.package is not None:
            root = result.package.root
            previous_manifest = result.package.manifest
        else:
            # PackageResult does not carry the source path when loading failed.
            # Callers that need failure evidence should pass the path directly.
            root = Path.cwd()
            previous_manifest = {}
        return result, root, previous_manifest
    if isinstance(value, SkillPackage):
        root = value.root
        return load_package(root), root, value.manifest
    root = Path(value).resolve()
    return load_package(root), root, {}


def _findings_html(findings: list[dict[str, Any]]) -> str:
    if not findings:
        return '<li class="empty">No lint findings.</li>'
    rows = []
    for finding in findings:
        severity = html.escape(str(finding.get("severity", "info")))
        rule = html.escape(str(finding.get("rule", "unknown")))
        line = f" line {html.escape(str(finding['line']))}" if "line" in finding else ""
        message = html.escape(str(finding.get("message", "")))
        rows.append(f'<li><strong>{severity.upper()}</strong> {rule}{line}: {message}</li>')
    return "".join(rows)


def _cases_html(cases: list[dict[str, Any]]) -> str:
    if not cases:
        return '<tr><td colspan="3" class="empty">No conformance cases.</td></tr>'
    rows = []
    for case in cases:
        passed = bool(case.get("passed"))
        label = "PASS" if passed else "FAIL"
        failures = "; ".join(str(item) for item in case.get("failures", []))
        rows.append(
            "<tr>"
            f"<td>{html.escape(str(case.get('id', '')))}</td>"
            f'<td class="{"pass" if passed else "fail"}">{label}</td>'
            f"<td>{html.escape(failures)}</td>"
            "</tr>"
        )
    return "".join(rows)


def _render_report(package_name: str, package_version: str, verdict: str,
                   validate: dict[str, Any], lint: dict[str, Any],
                   conformance: dict[str, Any]) -> str:
    safe_name = html.escape(package_name)
    safe_version = html.escape(package_version)
    safe_verdict = html.escape(verdict.upper())
    badge_class = "pass" if verdict == "pass" else "fail"
    validation_details = "<br>".join(html.escape(error) for error in validate["errors"]) or "No errors."
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Verification report — {safe_name}</title>
  <style>
    :root {{ color-scheme: light; font-family: system-ui, sans-serif; background: #f5f7fa; color: #17202a; }}
    body {{ max-width: 900px; margin: 2rem auto; padding: 0 1rem; }}
    h1, h2 {{ line-height: 1.2; }}
    .summary, section {{ background: white; border: 1px solid #d9e0e8; border-radius: 10px; padding: 1rem 1.25rem; margin: 1rem 0; }}
    .badge {{ display: inline-block; border-radius: 999px; padding: .35rem .75rem; color: white; font-weight: 700; }}
    .pass {{ color: #137333; }} .fail {{ color: #b3261e; }}
    .badge.pass {{ background: #137333; }} .badge.fail {{ background: #b3261e; }}
    table {{ width: 100%; border-collapse: collapse; }} th, td {{ text-align: left; padding: .55rem; border-bottom: 1px solid #e5e9ef; }}
    .empty {{ color: #5f6b76; }} ul {{ padding-left: 1.4rem; }}
  </style>
</head>
<body>
  <h1>Verification report</h1>
  <div class="summary">
    <h2>{safe_name} <small>{safe_version}</small></h2>
    <p>Verdict: <span class="badge {badge_class}">{safe_verdict}</span></p>
  </div>
  <section><h2>Validation</h2><p>{'PASS' if validate['ok'] else 'FAIL'} — {len(validate['errors'])} error(s)</p><p>{validation_details}</p></section>
  <section><h2>Lint</h2><p>{lint['errors']} error(s), {lint['warnings']} warning(s)</p><ul>{_findings_html(lint['findings'])}</ul></section>
  <section><h2>Conformance</h2><p>{conformance['passed']} passed, {conformance['failed']} failed</p>
    <table><thead><tr><th>Case</th><th>Result</th><th>Details</th></tr></thead><tbody>{_cases_html(conformance['cases'])}</tbody></table>
  </section>
</body>
</html>
"""


def verify_package(pkg: Any, out_dir: str | Path) -> dict[str, Any]:
    """Validate, lint, and run conformance; write ``evidence.json`` and HTML.

    ``pkg`` may be a loaded SkillPackage or a package path. Passing a path also
    preserves useful evidence when the package cannot be loaded.
    """
    from .lint import lint_package
    from .runner import run_conformance

    load_result, root, existing_manifest = _as_package(pkg)
    package = load_result.package
    lint_target: Any = package or SkillPackage(root, existing_manifest)
    validate = {
        "ok": load_result.valid,
        "errors": [str(error) for error in load_result.errors],
    }
    findings = lint_package(lint_target)
    lint = {
        "errors": sum(item.get("severity") == "error" for item in findings),
        "warnings": sum(item.get("severity") == "warning" for item in findings),
        "findings": findings,
    }
    conformance = run_conformance(lint_target)

    manifest = package.manifest if package else existing_manifest
    name = str(manifest.get("name") or root.name)
    version = str(manifest.get("version") or "")
    try:
        manifest_path = _package_path(root, "skill.yaml")
        manifest_hash = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
    except (OSError, ValueError):
        manifest_hash = ""

    evidence = {
        "tool": "skillfoundry",
        "tool_version": __version__,
        "generated_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "package": {
            "name": name,
            "version": version,
            "root_name": root.name,
            "manifest_sha256": manifest_hash,
        },
        "environment": {
            "python_version": platform.python_version(),
            "platform": platform.platform(),
        },
        "stages": {
            "validate": validate,
            "lint": lint,
            "conformance": {
                "passed": conformance["passed"],
                "failed": conformance["failed"],
                "cases": conformance["cases"],
            },
        },
        "verdict": "pass" if validate["ok"] and lint["errors"] == 0 and conformance["failed"] == 0 else "fail",
    }

    destination = Path(out_dir)
    destination.mkdir(parents=True, exist_ok=True)
    (destination / "evidence.json").write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (destination / "report.html").write_text(
        _render_report(name, version, evidence["verdict"], validate, lint, evidence["stages"]["conformance"]),
        encoding="utf-8",
    )
    return evidence
