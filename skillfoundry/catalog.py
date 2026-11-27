"""Build a static, self-contained catalog of skill packages."""

from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any

from .lint import lint_package
from .package import _package_path, load_package
from .runner import run_conformance


def _escape(value: Any) -> str:
    return html.escape(str(value))


def _display(value: Any) -> str:
    if isinstance(value, list):
        value = ", ".join(str(item) for item in value) or "none"
    return _escape(value)


def _page(title: str, content: str) -> str:
    return f"""<!doctype html>
<html lang="en">
<head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_escape(title)}</title>
<style>
body {{ font-family: system-ui, sans-serif; max-width: 960px; margin: 2rem auto; padding: 0 1rem; background: #f5f7fa; color: #17202a; }}
article, section {{ background: white; border: 1px solid #d9e0e8; border-radius: 8px; padding: 1rem; margin: 1rem 0; }}
a {{ color: #174ea6; }}
table {{ width: 100%; border-collapse: collapse; }}
th, td {{ text-align: left; padding: .5rem; border-bottom: 1px solid #d9e0e8; overflow-wrap: anywhere; }}
pre {{ white-space: pre-wrap; overflow-wrap: anywhere; }}
</style></head>
<body>{content}</body></html>
"""


def _summary(skill: dict[str, Any]) -> str:
    return (
        f"<p>{_escape(skill['description'])}</p>"
        f"<p>Version: {_escape(skill['version'])}</p>"
        f"<p>Tags: {_display(skill['tags'])}</p>"
        f"<p>Runtimes: {_display(skill['runtimes'])}</p>"
        f"<p>Conformance: {_escape(skill['conformance']['passed'])} passed, "
        f"{_escape(skill['conformance']['failed'])} failed</p>"
        f"<p>Lint: {_escape(skill['lint']['errors'])} errors, "
        f"{_escape(skill['lint']['warnings'])} warnings</p>"
    )


def _detail(skill: dict[str, Any]) -> str:
    permissions = skill["permissions"]
    rows = [
        ("Filesystem read", permissions["filesystem"]["read"]),
        ("Filesystem write", permissions["filesystem"]["write"]),
        ("Network allow", permissions["network"]["allow"]),
        ("Environment", permissions["env"]),
        ("Commands", permissions["commands"]),
    ]
    permission_rows = "".join(
        f"<tr><th>{_escape(label)}</th><td>{_display(value)}</td></tr>"
        for label, value in rows
    )
    case_rows = "".join(
        f"<tr><td>{_escape(case['id'])}</td>"
        f"<td>{'PASS' if case['passed'] else 'FAIL'}</td>"
        f"<td>{_escape('; '.join(case['failures']))}</td></tr>"
        for case in skill["conformance"]["cases"]
    ) or '<tr><td colspan="3">No conformance cases.</td></tr>'
    return _page(skill["name"], (
        '<nav><a href="index.html">SkillFoundry Catalog</a></nav>'
        f"<h1>{_escape(skill['name'])}</h1>"
        f"<section><h2>Manifest summary</h2>{_summary(skill)}"
        f"<p>License: {_escape(skill['license'])}</p>"
        f"<p>Entry: {_escape(skill['entry'])}</p></section>"
        f"<section><h2>Permissions</h2><table><thead><tr><th>Permission</th>"
        f"<th>Allowed</th></tr></thead><tbody>{permission_rows}</tbody></table></section>"
        f"<section><h2>Conformance cases</h2><table><thead><tr><th>Case</th>"
        f"<th>Result</th><th>Details</th></tr></thead><tbody>{case_rows}</tbody></table></section>"
        f"<section><h2>SKILL.md</h2><pre>{_escape(skill['skill_md'])}</pre></section>"
    ))


def build_catalog(packages_dir: str | Path, out_dir: str | Path) -> dict[str, Any]:
    """Scan immediate subdirectories, check valid packages, and publish HTML/JSON."""
    destination = Path(out_dir)
    source = Path(packages_dir).resolve()
    skills = []
    skipped = []
    for directory in sorted(Path(packages_dir).iterdir()):
        if not directory.is_dir() or directory.resolve() == destination.resolve():
            continue
        if not directory.resolve().is_relative_to(source):
            skipped.append({"name": directory.name, "errors": ["must resolve inside the packages directory"]})
            continue
        result = load_package(directory)
        if not result.valid:
            skipped.append({"name": directory.name, "errors": [str(error) for error in result.errors]})
            continue
        package = result.package
        assert package is not None
        findings = lint_package(package)
        manifest = package.manifest
        skill_path = package.root / "SKILL.md"
        skills.append({
            **{key: manifest[key] for key in ("name", "version", "description", "tags", "permissions", "license", "entry")},
            "runtimes": [runtime["name"] for runtime in manifest["runtimes"]],
            "lint": {
                "errors": sum(item["severity"] == "error" for item in findings),
                "warnings": sum(item["severity"] == "warning" for item in findings),
                "findings": findings,
            },
            "conformance": run_conformance(package),
            "skill_md": (skill_path if skill_path.is_file() else package.entry).read_text(encoding="utf-8"),
        })

    destination.mkdir(parents=True, exist_ok=True)
    cards = []
    for skill in skills:
        filename = skill["name"] + ".html"
        _package_path(destination, filename).write_text(_detail(skill), encoding="utf-8")
        cards.append(
            f'<article><h2><a href="{_escape(filename)}">{_escape(skill["name"])}</a></h2>'
            f"{_summary(skill)}</article>"
        )
    content = "<h1>SkillFoundry Catalog</h1>" + "".join(cards)
    if skipped:
        content += '<section><h2>Skipped (invalid)</h2><ul>' + "".join(
            f"<li>{_escape(item['name'])}: {_escape('; '.join(item['errors']))}</li>"
            for item in skipped
        ) + "</ul></section>"
    summary = {"built": len(skills), "skipped": skipped, "out": str(out_dir)}
    _package_path(destination, "index.html").write_text(_page("SkillFoundry Catalog", content), encoding="utf-8")
    _package_path(destination, "catalog.json").write_text(
        json.dumps({**summary, "skills": skills}, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return summary
